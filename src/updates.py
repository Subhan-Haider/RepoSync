"""Signed full-package updates for the Windows x64 desktop installation."""
import base64,hashlib,json,os,platform,shutil,sys,time,urllib.request,urllib.error,urllib.parse
from pathlib import Path
from semver import Version
from nacl.exceptions import BadSignatureError
from nacl.signing import VerifyKey
from release_key import PUBLIC_KEY
import github

REPO='Subhan-Haider/RepoSync'
BASE='https://api.github.com/repos/'+REPO+'/releases'
KEY=VerifyKey(base64.b64decode(PUBLIC_KEY))
FILE='RepoSync-Setup.exe'

def verify(raw,sig,version):
    KEY.verify(raw,sig)
    m=json.loads(raw)
    if (m['product']!=REPO or m['file']!=FILE or m['version']!=version or
            Version.parse(version)<=Version.parse(github.VERSION) or not 0<m['size']<1024**3):
        raise ValueError('Incompatible update manifest')
    return m

def check_file(path,m,sig):
    if path.stat().st_size!=m['size']:
        raise ValueError('Incomplete installer')
    data=path.read_bytes()
    if hashlib.sha256(data).hexdigest()!=m['sha256']:
        raise ValueError('Installer checksum mismatch')
    KEY.verify(data,sig)

def releases(rows,beta):
    found=[]
    for r in rows:
        if r['draft'] or not r['tag_name'].startswith('v'):
            continue
        try:
            v=Version.parse(r['tag_name'][1:])
        except ValueError:
            continue
        if v>Version.parse(github.VERSION) and (beta or not (r['prerelease'] or v.prerelease)):
            found.append((v,r))
    return sorted(found,key=lambda x:x[0],reverse=True)

class Feed:
    def __init__(self,db,token,account):
        self.db,self.token,self.account=db,token,account
        self.opener=urllib.request.build_opener(github.NoRedirect)

    def get(self,suffix,binary=False):
        headers={'User-Agent':'RepoSync','Accept':'application/octet-stream' if binary else 'application/vnd.github+json'}
        if self.token:
            headers['Authorization']='Bearer '+self.token
        try:
            return self.opener.open(urllib.request.Request(BASE+suffix,headers=headers),timeout=35)
        except urllib.error.HTTPError as e:
            if e.code in (403,429):
                until=max(time.time()+int(e.headers.get('Retry-After',60)),int(e.headers.get('X-RateLimit-Reset',0)))
                self.db.save('rate',dict(id=self.account,until=until))
            if not binary or e.code!=302:
                raise
            url=e.headers['Location']
            u=urllib.parse.urlsplit(url)
            if u.scheme!='https' or u.hostname not in ('release-assets.githubusercontent.com','objects.githubusercontent.com') or u.username:
                raise ValueError('Unexpected release host')
            return self.opener.open(url,timeout=35)

    def asset(self,name):
        return self.get('/assets/'+str(int(self.assets[name])),True)

    def small(self,name):
        with self.asset(name) as f:
            data=f.read(262145)
        if len(data)>262144:
            raise ValueError('Unexpected metadata size')
        return data

    def latest(self,beta):
        if sys.platform!='win32' or platform.machine().lower() not in ('amd64','x86_64') or sys.maxsize<=2**32:
            raise ValueError('Windows x64 required')
        rows=[]
        for page in range(1,101):
            with self.get(f'?per_page=100&page={page}') as f:
                batch=json.load(f)
            rows.extend(batch)
            if len(batch)<100:
                break
        for v,r in releases(rows,beta):
            self.assets={a['name']:a['id'] for a in r['assets'] if a['state']=='uploaded'}
            # Older Branchport installers target a different installation.
            if FILE not in self.assets and 'Branchport-Setup.exe' in self.assets:
                continue
            if not {'update.json','update.json.sig',FILE,FILE+'.sig'}<=self.assets.keys():
                raise ValueError('Release is missing signed update files. Will retry.')
            raw=self.small('update.json')
            sig=self.small('update.json.sig')
            m=verify(raw,sig,str(v))
            if m['platform']=='win-x64' and m['minimum_build']<=sys.getwindowsversion().build:
                return m
        return None

    def download(self,m,progress,cancel):
        root=self.db.root/'Updates'/m['version']
        root.mkdir(parents=True,exist_ok=True)
        dest=root/FILE
        sig=self.small(FILE+'.sig')
        if dest.exists():
            try:
                check_file(dest,m,sig)
                return dest,sig
            except (ValueError, BadSignatureError):
                dest.unlink()
        (root/'download.part').unlink(missing_ok=True)
        if shutil.disk_usage(root).free<m['size']*5:
            raise OSError('Insufficient space for installer and staging')
        part=root/'download.part'
        count=0
        start=time.monotonic()
        with self.asset(FILE) as f,part.open('xb') as out:
            while chunk:=f.read(131072):
                if cancel.is_set():
                    raise InterruptedError('Download interrupted')
                count+=len(chunk)
                if count>m['size']:
                    raise ValueError('Unexpected installer size')
                out.write(chunk)
                progress(count,m['size'],count/max(.001,time.monotonic()-start))
        check_file(part,m,sig)
        part.replace(dest)
        return dest,sig

def connected_feed(db):
    public=Feed(db,None,'updates-public')
    if db.get('rate',public.account,{}).get('until',0)<=time.time():
        try:
            with public.get('?per_page=1') as f:
                f.read()
            return public
        except urllib.error.HTTPError as e:
            if e.code not in (401,403,404,429):
                raise
    allowed=[a for r in db.rows('repo') if r['name'].casefold()==REPO.casefold() for a in r['accounts']]
    for account in sorted(db.rows('account'),key=lambda a:a['id'] not in allowed):
        if db.get('rate',account['id'],{}).get('until',0)>time.time():
            continue
        try:
            if account.get('device'):
                token=github.access(account)
            else:
                login=account['id']
                if not github.re.fullmatch('[a-zA-Z0-9-]+',login):
                    continue
                cred=github.run('credential','fill',stdin=f'protocol=https\nhost=github.com\nusername={login}\n\n')
                token=dict(s.split('=',1) for s in cred.splitlines() if '=' in s).get('password')
                if not token:
                    continue
            feed=Feed(db,token,account['id'])
            with feed.get('?per_page=1') as f:
                f.read()
            return feed
        except (RuntimeError,urllib.error.HTTPError):
            continue
    raise RuntimeError('Connect GitHub with read access to RepoSync. Check account expiry and API limits.')

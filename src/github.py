import json,re,time,urllib.request,urllib.error
from core import run,now
import vault

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args):
        return None

def access(profile):
    if profile.get('expires') and time.time()>=profile['expires']:
        raise RuntimeError('GitHub access expired. Select Connect GitHub to renew.')
    return vault.read(profile['id'])

def refresh(db,account):
    profile=db.get('account',account,dict(id=account))
    if profile.get('device'):
        token=access(profile)
    else:
        # Previously connected v1.1 accounts can keep using their existing credentials.
        cred=run('credential','fill',stdin=f'protocol=https\nhost=github.com\nusername={account}\n\n')
        token=dict(s.split('=',1) for s in cred.splitlines() if '=' in s)['password']
    def api(path):
        req=urllib.request.Request('https://api.github.com/'+path,headers={
            'Authorization':'Bearer '+token,'User-Agent':'Branchport','Accept':'application/vnd.github+json'})
        try:
            with urllib.request.build_opener(NoRedirect).open(req,timeout=35) as response:
                return json.load(response)
        except urllib.error.HTTPError as err:
            if err.code==401:
                raise RuntimeError('GitHub authorization expired or was revoked. Select Connect GitHub again.') from None
            if err.code in (403,429):
                reset=max(int(time.time())+int(err.headers.get('Retry-After',60)),int(err.headers.get('X-RateLimit-Reset',0)))
                db.save('rate',dict(id=account,until=reset))
            raise
    user=api('user')
    if user['login'].lower()!=account.lower() or (profile.get('device') and profile['github_id']!=user['id']):
        raise ValueError('Selected account does not match')
    found={}
    def pages(path,key=None):
        page=1
        while True:
            data=api(f'{path}?per_page=100&page={page}')
            batch=data[key] if key else data
            yield from batch
            if len(batch)<100:
                return
            page+=1
    # Device authorization can list public projects before any app installation.
    # Merge both sources by stable repository ID so a project appears only once.
    for r in pages('user/repos'):
        found[r['id']]=r
    if profile.get('device'):
        installed=0
        for installation in pages('user/installations','installations'):
            if not installation.get('suspended_at'):
                installed+=1
                for r in pages(f"user/installations/{int(installation['id'])}/repositories",'repositories'):
                    found[r['id']]=r
        profile['installations']=installed
    for i,r in found.items():
        old=db.get('repo',i,{})
        name=r['full_name']
        if old.get('name')!=name:
            db.log('Catalog',name,'Renamed' if old else 'New',old.get('name',''))
        accounts=set(old.get('accounts',[]))
        accounts.add(account)
        old.update(id=i,name=name,owner=r['owner']['login'],url=r['html_url'],
            description=r['description'] or '',language=r['language'] or '',size=r['size'],
            visibility=r['visibility'],created=r['created_at'],updated=r['updated_at'],
            default=r['default_branch'],accounts=sorted(accounts),seen=now(),
            organization=r['owner'].get('type')=='Organization',
            archived=r.get('archived',False),fork=r.get('fork',False))
        db.save('repo',old)
    for r in db.rows('repo'):
        if account in r['accounts'] and r['id'] not in found:
            r['accounts'].remove(account)
            db.save('repo',r)
            db.log('Catalog',r['name'],'Unavailable',account)
    profile.update(last=now(),count=len(found),error='')
    db.save('account',profile)

VERSION='1.7.2'

def check_version(db,account,inbox):
    # Only use a device account which can already see the private release project.
    profile=db.get('account',account,{})
    if not profile.get('device') or db.get('release_check',account,{}).get('next',0)>time.time():
        return
    if not any(r['name'].casefold()=='subhan-haider/branchport' and account in r['accounts'] for r in db.rows('repo')):
        return
    state=dict(id=account,next=time.time()+21600)
    try:
        url='https://api.github.com/repos/Subhan-Haider/Branchport/releases?per_page=30'
        req=urllib.request.Request(url,headers={'User-Agent':'Branchport','Authorization':'Bearer '+access(profile)})
        with urllib.request.build_opener(NoRedirect).open(req,timeout=12) as response:
            releases=json.load(response)
        versions=[tuple(map(int,item['tag_name'].lstrip('v').split('.'))) for item in releases
                  if not item.get('draft') and re.fullmatch(r'v?[0-9]+[.][0-9]+[.][0-9]+',item['tag_name'])]
        latest=max(versions,default=(0,))
        if latest>tuple(map(int,VERSION.split('.'))):
            version='.'.join(map(str,latest))
            if db.get('release_check','latest',{}).get('version')!=version:
                inbox.post('version','Branchport '+version,'Open GitHub Releases to review this version.')
                db.save('release_check',dict(id='latest',version=version))
    except Exception as e:
        if isinstance(e,urllib.error.HTTPError) and e.code in (403,429):
            until=max(int(time.time())+int(e.headers.get('Retry-After',60)),int(e.headers.get('X-RateLimit-Reset',0)))
            db.save('rate',dict(id=account,until=until))
        db.log('Release check',account,'Failed',str(e))
    db.save('release_check',state)

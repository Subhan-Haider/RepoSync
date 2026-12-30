import shutil
from platform_paths import mounts,volume_for,system_env
from transfer import budget,throttle
import ctypes, json, os, re, sqlite3, subprocess, threading, uuid
from pathlib import Path
from datetime import datetime

def now():
    return datetime.now().astimezone().isoformat(timespec='seconds')

class Store:
    def __init__(self, root):
        self.root = Path(root)
        self.root.mkdir(exist_ok=True, parents=True)
        self.lock = threading.RLock()
        self.inventory_revision = 0
        self.db = sqlite3.connect(self.root/'library.db', check_same_thread=False)
        self.db.executescript("""
        pragma journal_mode=WAL;
        create table if not exists items(kind text,id text,data text, primary key(kind,id));
        create table if not exists events(time text,kind text,name text,status text,detail text);
        """)
    def rows(self,k,newest_first=False):
        with self.lock:
            query='select data from items where kind=?'
            if newest_first:
                query+=' order by rowid desc'
            return [json.loads(x[0]) for x in self.db.execute(query,(k,))]
    def get(self,k,i,default=None):
        with self.lock:
            row=self.db.execute('select data from items where kind=? and id=?',(k,str(i))).fetchone()
            return json.loads(row[0]) if row else default
    def save(self,k,item):
        with self.lock,self.db:
            if k in ('dest','repo'): self.inventory_revision += 1
            self.db.execute('replace into items values(?,?,?)',(k,str(item['id']),json.dumps(item)))
    def insert_missing(self,entries,*,updates=()):
        with self.lock,self.db:
            self.inventory_revision += 1
            self.db.executemany('insert into items values(?,?,?) on conflict(kind,id) do nothing',
                                ((k,str(item['id']),json.dumps(item)) for k,item in entries))
            self.db.executemany('update items set data=? where kind=? and id=?',
                                ((json.dumps(item),k,str(item['id'])) for k,item in updates))
    def remove(self,k,i):
        with self.lock,self.db:
            if k=='dest':
                self.inventory_revision += 1
                self.db.execute("replace into items select 'forgotten-copy',id,data from items where kind='dest' and id=?",(str(i),))
            self.db.execute('delete from items where kind=? and id=?',(k,str(i)))
    def log(self,*args):
        with self.lock,self.db:
            self.db.execute('insert into events values(?,?,?,?,?)',(now(),*args))
    def history(self,n=500):
        with self.lock:
            return list(self.db.execute('select * from events order by rowid desc limit ?',(n,)))

def volumes():
    if os.name!='nt':return mounts()
    result={}
    api=ctypes.windll.kernel32
    for letter in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ':
        root=letter+':\\'
        buf=ctypes.create_unicode_buffer(128)
        if api.GetDriveTypeW(root) in (2,3) and api.GetVolumeNameForVolumeMountPointW(root,buf,128):
            result[buf.value]=root
    return result

def location(path):
    p=Path(path)
    if not p.is_absolute() or '..' in p.parts or any(':' in s or s.endswith((' ','.')) for s in p.parts[1:]):
        raise ValueError('Choose an absolute local folder')
    if os.name!='nt':
        check(p)
        return dict(volume=volume_for(p,volumes()),path=str(p))
    for key,drive in volumes().items():
        if drive.lower()==p.anchor.lower():
            check(p)
            return dict(volume=key,path=str(p))
    raise ValueError('Volume unavailable')

def check(p):
    for part in [p,*p.parents]:
        if part.is_symlink() or (part.is_junction() if hasattr(part,'is_junction') else
                os.name=='nt' and part.exists() and part.lstat().st_file_attributes & 0x400):
            raise ValueError('Linked paths are unsupported')
    return p

def resolve(d):
    drives=volumes()
    drive=drives.get(d['volume'])
    if not drive:
        raise OSError('Drive offline')
    p=Path(d['path'])
    if not p.is_absolute() or '..' in p.parts or any(':' in s or s.endswith((' ','.')) for s in p.parts[1:]):
        raise ValueError('Unsafe stored path')
    if os.name!='nt':
        if volume_for(p,drives)!=d['volume']:
            raise OSError('Destination volume changed')
        return check(p)
    return check(Path(drive)/p.relative_to(p.anchor))

def copy_marker(p):
    current=check(p/'.git'/'RepoSync-id')
    return current if current.exists() else check(p/'.git'/'branchport-id')

def run(*args,cwd=None,stdin=None,timeout=1800,anonymous=False,github_token=None):
    env={k:v for k,v in system_env().items() if not k.startswith(('GIT_','GCM_'))}
    env.update(GIT_TERMINAL_PROMPT='0',GCM_INTERACTIVE='never',GCM_CREDENTIAL_STORE='wincred')
    if github_token:
        import base64
        header=base64.b64encode(('x-access-token:'+github_token).encode()).decode()
        env.update(GIT_CONFIG_COUNT='1',GIT_CONFIG_KEY_0='http.https://github.com/.extraHeader',
                   GIT_CONFIG_VALUE_0='Authorization: Basic '+header)
    exe=Path(shutil.which('git') or '/usr/bin/git') if os.name!='nt' else Path(os.environ['ProgramFiles'])/'Git/cmd/git.exe'
    if not exe.exists() and os.name=='nt':
        exe=Path(os.environ['LOCALAPPDATA'])/'Programs/Git/cmd/git.exe'
    if not exe.exists():
        raise RuntimeError('Install Git and make it available on PATH')
    if hasattr(os,'add_dll_directory') and getattr(__import__('sys'),'frozen',False):
        ctypes.windll.kernel32.SetDllDirectoryW(None)
    options=['-c','credential.helper=manager']
    if os.name!='nt':
        options=[]
        env.pop('GCM_CREDENTIAL_STORE',None)
    if anonymous:
        env.update(GIT_CONFIG_GLOBAL=os.devnull,GIT_CONFIG_NOSYSTEM='1')
        options=['-c','http.followRedirects=false','-c','protocol.allow=never','-c','protocol.https.allow=always']
        if os.name=='nt':
            options.extend(['-c','http.sslBackend=schannel'])
    if os.name=='nt' and cwd and copy_marker(Path(cwd)).is_file():
        options.extend(['-c','safe.directory='+Path(cwd).resolve().as_posix()])
    network=any(arg in ('clone','fetch','push') for arg in args)
    with throttle(env,network) as proxy:
        with subprocess.Popen([exe,'-c','core.hooksPath='+os.devnull,'-c','credential.helper=',
            *options,*proxy,'-c','core.fsmonitor=false',*args],cwd=cwd,stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,stderr=subprocess.PIPE,encoding='utf8',errors='replace',
            env=env,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)) as proc:
            try:
                budget.attach(proc)
                stdout,stderr=proc.communicate(stdin or '',timeout=timeout if not proxy else max(timeout,86400))
            except BaseException:
                proc.kill()
                proc.communicate()
                raise
    if proc.returncode:
        if any(x in stderr.lower() for x in ('no space left','not enough space','disk full')):
            raise OSError(28,'Insufficient disk space')
        if github_token:
            raise RuntimeError('GitHub transfer failed. Check your connection, app installation and Contents permission.')
        raise RuntimeError(stderr.strip()[-900:] or 'Git operation failed')
    return stdout.strip()

def uid():
    return uuid.uuid4().hex

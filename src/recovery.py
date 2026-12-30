"""Portable download inventory. Never store credentials, commands or absolute paths."""
import base64, json, os, re, tempfile
import github, vault
from nacl.secret import SecretBox
from nacl.exceptions import CryptoError
from pathlib import Path
from core import check, copy_marker, location, resolve, volumes
from automatic import key as path_key
from sync import validate_name

FILE = 'RepoSync-recovery.json'
FORMAT = 'RepoSync/encrypted-downloads/2'
TEXT = ('default','description','language','updated','created','tags','category','license')
FLAGS = ('favorite','fork','archived','organization','imported')
PROGRESS = ('branch','tracked','hash','first','last')

def unpack(path):
    with check(path).open('rb') as f:
        raw = f.read(32*1024*1024+1)
    if len(raw)>32*1024*1024:
        raise ValueError('Recovery file exceeds 32 MiB')
    data = json.loads(raw)
    if data.get('format')=='RepoSync/downloads/1' and isinstance(data.get('copies'),list):
        return data['copies'],False
    if data.get('format') != FORMAT:
        raise ValueError('Unknown recovery format')
    try:
        raw=SecretBox(vault.recovery_key()).decrypt(base64.b64decode(data['sealed'],validate=True))
    except (CryptoError,ValueError,KeyError) as exc:
        raise ValueError('Recovery file damaged or encrypted for another account. Original left unchanged.') from exc
    return json.loads(raw),True

def read(path):
    return unpack(path)[0]

def write(root, rows, removed):
    path = check(root/FILE)
    if path.exists():
        previous,encrypted = unpack(path)
        ids = {x['id'] for x in rows}
        unknown = [x for x in previous if x['id'] not in ids and x['id'] not in removed]
        if unknown and not any(x['id'] in ids or x['id'] in removed for x in previous):
            raise ValueError('Recover the existing library first: '+str(path))
        # Keep skipped copies recoverable while updating verified entries.
        rows = sorted(rows+unknown,key=lambda x:x['id'])
        if encrypted and previous == rows:
            return
    elif not rows:
        return
    raw=json.dumps(rows,ensure_ascii=False,separators=(',',':')).encode()
    sealed=SecretBox(vault.recovery_key(create=True)).encrypt(raw)
    payload=json.dumps(dict(format=FORMAT,sealed=base64.b64encode(sealed).decode())).encode()
    if len(payload)>32*1024*1024:
        raise ValueError('Recovery file exceeds 32 MiB')
    temp = None
    try:
        with tempfile.NamedTemporaryFile(dir=root,delete=False) as f:
            temp = Path(f.name)
            f.write(payload)
            f.flush()
            os.fsync(f.fileno())
        os.replace(temp,path)
    finally:
        if temp:
            temp.unlink(missing_ok=True)

def snapshot(db):
    with db.lock:
        repos = {r['id']:r for r in db.rows('repo')}
        profiles = {a['id']:{k:a[k] for k in ('id','login','github_id','expires','name') if k in a}
                    for a in db.rows('account') if a.get('device') and a.get('github_id')}
        destinations = db.rows('dest')
        removed = {d['id']:d for d in db.rows('forgotten-copy')}
    drives = volumes()
    groups = {}
    for d in destinations+list(removed.values()):
        if d['volume'] not in drives:
            continue
        p = Path(d['path'])
        root = p.parent.parent
        if root == p.parent or not p.is_absolute() or '..' in p.parts:
            continue
        rows = groups.setdefault((d['volume'],str(root)),[])
        if d['id'] in removed:
            continue
        r = repos.get(d['repo'])
        if not r:
            continue
        repo = {k:r[k] for k in ('id','name','visibility','size',*TEXT,*FLAGS) if k in r}
        repo['profiles']=[profiles[a] for a in r.get('accounts',[]) if a in profiles]
        progress = {k:d[k] for k in PROGRESS if d.get(k)}
        rows.append(dict(id=d['id'],folder=p.relative_to(root).as_posix(),repo=repo,**progress))
    for (volume,path),rows in groups.items():
        try:
            root = resolve(dict(volume=volume,path=path))
            if not root.is_dir():
                continue
            write(root,sorted(rows,key=lambda x:x['id']),removed)
            for i,d in removed.items():
                if d['volume']==volume and str(Path(d['path']).parent.parent)==path:
                    db.remove('forgotten-copy',i)
        except Exception as exc:
            db.log('Recovery',path,'Failed',str(exc))

def restore(db,root):
    root = check(Path(root))
    existing = {d['id']:d for d in db.rows('dest')}
    ids = set(existing)
    paths = {path_key(d) for d in existing.values()}
    volume = location(root)['volume']
    entries, pending, skipped = [], [], []
    repos = {}
    restored = 0
    rows,encrypted=unpack(root/FILE)
    available={}
    for item in rows:
        r = item['repo']
        i, name, folder = item['id'], r['name'], item['folder']
        validate_name(name)
        validate_name(folder)
        if not re.fullmatch('[0-9a-f]{32}',i) or type(r['id']) is not int:
            raise ValueError('Invalid recovery ID')
        p = check(root/folder)
        key = path_key(dict(volume=volume,path=str(p)))
        current = existing.get(i)
        same_copy = current and current['repo']==r['id'] and path_key(current)==key
        if not same_copy and (i in ids or key in paths):
            skipped.append(folder)
            continue
        present = p.exists()
        if present:
            marker = copy_marker(p)
            if not marker.is_file() or marker.read_text()!=i:
                skipped.append(folder)
                continue
        if r['id'] not in repos:
            repo = dict(id=r['id'],name=name,owner=name.split('/')[0],accounts=[],
                        url='https://github.com/'+name,visibility=r.get('visibility','private'),
                        size=int(r.get('size',0)))
            repo.update({k:str(r.get(k) or '') for k in TEXT})
            repo.update({k:r.get(k) is True for k in FLAGS})
            repos[r['id']] = repo
        repo = repos[r['id']]
        for profile in r.get('profiles',[]) if encrypted else []:
            login=profile['id']
            if login not in available:
                account=db.get('account',login) or dict(profile,device=True,last='')
                try:
                    available[login]=bool(account.get('device') and account.get('github_id')==profile['github_id']
                                          and github.access(account))
                except RuntimeError:
                    available[login]=False
                if available[login]:
                    entries.append(('account',account))
            if available[login] and login not in repo['accounts']:
                repo['accounts'].append(login)
        if same_copy:
            skipped.append(folder)
            continue
        d = dict(id=i,repo=r['id'],status='Recovered' if present else 'Pending',
                 retry=False,requested=False,volume=volume,path=str(p))
        if present:
            d.update({k:str(item[k]) for k in PROGRESS if item.get(k)})
            d['origin'] = 'https://github.com/'+folder+'.git'
        else:
            d['awaiting_resume']=True
            if tracked := item.get('tracked') or item.get('branch'):
                d['tracked'] = str(tracked)
            pending.append(i)
        ids.add(i)
        paths.add(key)
        entries.append(('dest',d))
        restored += 1
    with db.lock:
        updates = []
        for repo in repos.values():
            current = db.get('repo',repo['id'])
            if current is None:
                entries.append(('repo',repo))
            else:
                accounts = list(dict.fromkeys(current['accounts'] + repo['accounts']))
                if accounts != current['accounts']:
                    updates.append(('repo',dict(current,accounts=accounts)))
        db.insert_missing(entries,updates=updates)
    return restored,pending,skipped

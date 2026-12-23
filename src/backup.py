import hashlib
from sync import *

def digest(p):
    with p.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()

def verify(b):
    p=resolve(b)
    if digest(p)!=b['sha256']:
        raise ValueError('Checksum mismatch')
    run('bundle','list-heads',p)
    return p

def backup(db,d,base,keep=0):
    p=owned(d)
    folder=resolve(base)/'Branchport'/str(d['repo'])
    check(folder).mkdir(parents=True,exist_ok=True)
    file=folder/(uid()+'.bundle')
    if folder.is_relative_to(p):
        raise ValueError('Choose a backup root outside the source repository')
    run('bundle','create',file,'--all',cwd=p)
    run('bundle','verify',file,cwd=p)
    b=dict(id=file.stem,repo=d['repo'],source=d['id'],base=base['id'],date=now(),
           size=file.stat().st_size,sha256=digest(file),heads=run('bundle','list-heads',file),**location(file))
    db.save('backup',b)
    if keep:
        versions=sorted([v for v in db.rows('backup') if v['source']==d['id'] and v['base']==base['id']
                         and not v.get('expired')],key=lambda v:v['date'],reverse=True)
        for v in versions[keep:]:
            old=verify(v)
            if old.parent==folder and old.name==v['id']+'.bundle':
                old.unlink()
                v['expired']=True
                db.save('backup',v)
                db.log('Backup',str(d['repo']),'Expired',str(old))
    return b

def restore(b,base):
    file=verify(b)
    path=Path(base)/('Restored-'+b['id'])
    location(path)
    if path.exists():
        raise ValueError('Restore folder already exists')
    run('clone','--',file,path)
    run('fsck','--full',cwd=path)
    return path

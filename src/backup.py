import hashlib
from tempfile import TemporaryDirectory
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
    folder=resolve(base)/'RepoSync'/str(d['repo'])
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
        versions=sorted([v for v in db.rows('backup',newest_first=True) if v['source']==d['id']
                         and v['base']==base['id'] and v['id']!=b['id'] and not v.get('expired')],
                        key=lambda v:datetime.fromisoformat(v['date']).timestamp(),reverse=True)
        remaining=keep-1
        for v in versions:
            old=folder/(v['id']+'.bundle')
            try:
                if resolve(v)!=old or old.parent!=folder:
                    continue
                old.stat()
                if remaining:
                    remaining-=1
                    continue
                verify(v)
                old.unlink()
                status='Expired'
            except FileNotFoundError:
                status='Missing'
            except (OSError,ValueError,RuntimeError) as error:
                db.log('Backup',str(d['repo']),'Prune skipped',f'{old}: {error}')
                continue
            v['expired']=True
            db.save('backup',v)
            db.log('Backup',str(d['repo']),status,str(old))
    return b

def restore(b,base):
    file=verify(b)
    path=Path(base)/('Restored-'+b['id'])
    destination=location(path)
    if path.exists():
        raise ValueError('Restore folder already exists')
    with TemporaryDirectory(dir=path.parent,prefix='.RepoSync-restore-') as staging:
        restored=Path(staging)/'repository'
        run('clone','--',file,restored)
        refs=run('bundle','list-heads',file).splitlines()
        if any(line.endswith(' refs/remotes/origin/HEAD') for line in refs):
            run('update-ref','--no-deref','-d','refs/remotes/origin/HEAD',cwd=restored)
        run('fetch','--update-head-ok','--refmap=','origin','+refs/*:refs/*',cwd=restored)
        run('fsck','--full',cwd=restored)
        if resolve(destination)!=path:
            raise OSError('Volume changed')
        if path.exists():
            raise ValueError('Restore folder already exists')
        restored.rename(path)
    return path

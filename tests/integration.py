import sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from backup import *
import reports
from unittest.mock import patch

with tempfile.TemporaryDirectory(dir='.',ignore_cleanup_errors=True) as tmp:
    root=Path(tmp).resolve()
    print(volumes())
    db=Store(root)
    src=root/'source'
    run('init','-b','main',src)
    def commit(p,value):
        (p/'README.md').write_text(value)
        run('add','.',cwd=p)
        run('-c','user.name=Test','-c','user.email=test@example.org','commit','-m',value,cwd=p)
    commit(src,'first')
    r=dict(id=42,name='local/test',default='main',accounts=['test'],description='=1+2')
    db.save('repo',r)
    ds=[target(r,root/i) for i in ['one','two']]
    for d in ds:
        synchronize(d,r,'test',str(src))
        db.save('dest',d)
    base=dict(id='disk',**location(root))
    b=backup(db,ds[0],base)
    commit(src,'second')
    imported=dict(r,imported=True,visibility='public',accounts=[])
    synchronize(ds[0],imported,'',str(src),check_only=True)
    assert ds[0]['status']=='Update available' and ds[0]['behind']==1
    assert (owned(ds[0])/'README.md').read_text()=='first'
    print('check-only kept the previous working tree')
    for d in ds:
        synchronize(d,imported,'',str(src))
        assert (owned(d)/'README.md').read_text()=='second'
    print('two copies fast forwarded')
    p=owned(ds[0])
    (p/'README.md').write_text('dirty')
    for case in ['dirty','ahead','diverged','branch']:
        try:
            synchronize(ds[0],r,'test',str(src))
            assert False
        except Conflict as e:
            print(case,e)
        if case=='dirty': commit(p,'third')
        if case=='ahead': commit(src,'fourth')
        if case=='diverged': run('checkout','-b','side',cwd=p)
    assert (restore(b,root)/'README.md').read_text()=='first'
    resolve(b).write_bytes(b'broken')
    try:
        verify(b)
        assert False
    except ValueError: print('corruption detected')
    reports.export(db,root)
    for ext in ['csv','xlsx']:
        path=str(root/('repositories.'+ext))
        assert len(reports.read(path))==2 and reports.merge(db,path)==2
    with patch('core.volumes',return_value={}):
        try:
            resolve(ds[0])
            assert False
        except OSError: print('offline')
    db.db.close()
    print('PASS')

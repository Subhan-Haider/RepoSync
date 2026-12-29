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
    run('checkout','-b','feature',cwd=src)
    commit(src,'feature')
    feature=run('rev-parse','HEAD',cwd=src)
    run('checkout','main',cwd=src)
    r=dict(id=42,name='local/test',default='main',accounts=['test'],description='=1+2',category='=category',tags="'-tag")
    db.save('repo',r)
    ds=[target(r,root/i) for i in ['one','two']]
    synchronize(ds[0],r,'test',str(src),check_only=True)
    assert not resolve(ds[0]).exists() and ds[0]['status']=='Pending' and not ds[0].get('first')
    for d in ds:
        synchronize(d,r,'test',str(src))
        db.save('dest',d)
    legacy=dict(ds[0])
    legacy.pop('tracked')
    synchronize(legacy,dict(r,default='feature'),'test',str(src))
    assert legacy['tracked']=='main' and legacy['status']=='Synced'
    base=dict(id='disk',**location(root))
    b=backup(db,ds[0],base)
    retention=dict(id='retention',**location(root/'retention'))
    with patch('backup.now',return_value='2026-01-01T00:00:00+00:00'),patch('backup.uid',side_effect=['a'*32,'b'*32,'c'*32]):
        older=backup(db,ds[0],retention,2)
        recent=backup(db,ds[0],retention,2)
        newest=backup(db,ds[0],retention,2)
    assert not resolve(older).exists() and db.get('backup',older['id'])['expired']
    assert verify(recent).exists() and verify(newest).exists()
    verify(newest).unlink()
    replacement=backup(db,ds[0],retention,2)
    assert db.get('backup',newest['id'])['expired']
    assert verify(recent).exists() and verify(replacement).exists()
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
    recovered=restore(b,root)
    assert (recovered/'README.md').read_text()=='first'
    assert run('rev-parse','refs/remotes/origin/feature',cwd=recovered)==feature
    resolve(b).write_bytes(b'broken')
    try:
        verify(b)
        assert False
    except ValueError: print('corruption detected')
    reports.export(db,root)
    for ext in ['csv','xlsx']:
        path=str(root/('repositories.'+ext))
        assert len(reports.read(path))==2 and reports.merge(db,path)==2
        restored=db.get('repo',r['id'])
        assert restored['category']==r['category'] and restored['tags']==r['tags']
    custom=root/'custom.csv'
    custom.write_text("id,category,tags\n42,'=literal,''literal\n",encoding='utf8')
    assert reports.merge(db,str(custom))==1
    restored=db.get('repo',r['id'])
    assert restored['category']=="'=literal" and restored['tags']=="''literal"
    with patch('core.volumes',return_value={}):
        try:
            resolve(ds[0])
            assert False
        except OSError: print('offline')
    db.db.close()
    print('PASS')

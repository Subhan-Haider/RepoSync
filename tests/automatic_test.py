"""Use a local Git origin, isolated library, two accounts and a simulated drive."""
import sys,tempfile,time
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from PySide6.QtWidgets import QApplication
from worker import Worker
from sync import *
from auto_settings import DownloadSettings
import automatic

app=QApplication([])
with tempfile.TemporaryDirectory(dir='.',ignore_cleanup_errors=True) as tmp:
    root=Path(tmp).resolve()
    db=Store(root)
    src=root/'source'
    run('init','-b','main',src)
    def commit(text):
        (src/'file').write_text(text)
        run('add','file',cwd=src)
        run('-c','user.name=Test','-c','user.email=test@example.org','commit','-m',text,cwd=src)
    commit('first')
    for a in ('one','two'):
        db.save('account',dict(id=a,last=now(),scanned=time.time()))
    def repo(i,name,**kwargs):
        r=dict(id=i,name='team/'+name,default='main',visibility='public',accounts=['one','two'])
        r.update(kwargs)
        db.save('repo',r)
        return r
    repo(1,'old')
    db.save('config',dict(id=1,reports=False))
    dialog=DownloadSettings(None,db)
    assert not dialog.enabled.isChecked()
    dialog.enabled.setChecked(True)
    dialog.folders=[location(root/f) for f in ('local','drive')]
    dialog.exclude.setText('ignore*, other/*')
    dialog.interval.setValue(5)
    dialog.save()
    cfg=automatic.settings(db)
    assert cfg['seconds']==300
    for key in ('fork','organization'):
        assert not automatic.eligible(cfg,dict(accounts=['one'],visibility='public',**{key:True}))
    repo(2,'ignore-this')
    repo(3,'secret',visibility='private')
    r=repo(4,'new')
    for a in ('one','two'):
        automatic.discover(db,a)
    assert len(db.rows('dest'))==2
    db.db.close()
    db=Store(root)
    real=volumes()
    notices=[]
    # Run scheduler ticks deterministically without starting a competing worker.
    with patch('worker.threading.Thread.start'):
        w=Worker(db)
    w.downloaded.connect(notices.append)
    with patch('worker.volumes',return_value={}):
        w.schedule()
        assert w.jobs.empty() and all(d['status']=='Offline' for d in db.rows('dest'))
    w.schedule()
    assert w.jobs.qsize()==2
    w.pending.clear()
    first,second=[w.jobs.get() for _ in range(2)]
    with patch('worker.synchronize',side_effect=OSError('offline')):
        try:
            w.execute(*first)
        except OSError:
            pass
        else:
            raise AssertionError('failure expected')
    failed=db.get('dest',first[1])
    assert failed['next']>time.time()
    failed['next']=0
    db.save('dest',failed)
    def local(d,r,account,**opts):
        synchronize(d,r,account,str(src))
    with patch('worker.synchronize',local):
        w.perform(second)
        w.schedule()
        assert w.jobs.get_nowait()==first
        w.pending.clear()
        w.perform(first)
        assert not db.rows('task')
        assert len(notices)==2
        commit('second')
        for d in db.rows('dest'):
            assert (owned(d)/'file').read_text()=='first'
            d['next']=0
            db.save('dest',d)
        w.schedule()
        assert w.jobs.empty()
        automatic.configure(db,dict(cfg,sync=True))
        w.schedule()
        assert w.jobs.qsize()==2
        for _ in range(2):
            job=w.jobs.get()
            w.perform(job)
            assert (owned(db.get('dest',job[1]))/'file').read_text()=='second'
        repo(5,'occupied')
        automatic.discover(db,'one')
        d=next(x for x in db.rows('dest') if x['repo']==5)
        p=resolve(d)
        p.mkdir()
        (p/'file').write_text('mine')
        try:
            w.execute('Sync',d['id'],'')
        except Conflict:
            pass
        assert (p/'file').read_text()=='mine' and db.get('dest',d['id'])['status']=='Review'
    db.db.close()
    print('PASS baseline, exclusions, multi-account deduplication, restart, drive return, retry, notifications, sync and existing files')

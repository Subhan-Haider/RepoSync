"""Exercise the real scheduler using a local Git origin and simulated USB arrival."""
import sys,tempfile,time
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from worker import Worker
from sync import *
from PySide6.QtCore import QCoreApplication

def wait_for(fn):
    end=time.time()+30
    while not fn():
        if time.time()>end:raise AssertionError(db.history())
        time.sleep(.1)

app=QCoreApplication([])
with tempfile.TemporaryDirectory(dir='.',ignore_cleanup_errors=True) as tmp:
    root=Path(tmp).resolve()
    db=Store(root)
    src=root/'source'
    run('init','-b','main',src)
    def commit(text):
        (src/'file').write_text(text)
        run('add','file',cwd=src)
        run('-c','user.name=Test','-c','user.email=test@example.org','commit','-m',text,cwd=src)
    commit('one')
    db.save('account',dict(id='test',next=time.time()+600))
    db.save('config',dict(id=1,interval=300,paused=True,hours=1))
    db.save('base',dict(id='base',**location(root/'backups')))
    r=dict(id=9,name='local/test',default='main',accounts=['test'])
    db.save('repo',r)
    d=target(r,root/'drive')
    db.save('dest',d)
    real=volumes()
    connected=dict(real)
    def local(d,r,account,push=False):
        return synchronize(d,r,account,str(src))
    with patch('background.state',return_value=''),patch('worker.synchronize',local),patch('worker.volumes',lambda:dict(connected)),patch('core.volumes',lambda:dict(connected)):
        w=Worker(db)
        try:
            w.add('Sync',d['id'])
            w.add('Sync',d['id'],'manual')
            assert len(w.pending)==1
            w.paused=False
            wait_for(lambda:db.rows('backup'))
            commit('two')
            connected.clear()
            wait_for(lambda:db.rows('dest')[0]['status']=='Offline')
            connected.update(real)
            wait_for(lambda:db.rows('dest')[0]['status']=='Synced')
            assert (owned(d)/'file').read_text()=='two'
            print('PASS pause, deduplication, scheduled backup, simulated drive removal, automatic reconnect sync')
        finally:
            w.stop=True
            w.thread.join()

    # Upgrade a queued scheduled sync, then request a manual sync during an active check.
    with patch('worker.threading.Thread.start'):
        w=Worker(db)
    w.add('Sync',d['id'])
    w.add('Sync',d['id'],'manual')
    assert w.jobs.qsize()==1 and db.get('task','Sync:'+d['id'])['extra']=='manual'
    with patch.object(w,'execute',return_value='') as execute:
        w.perform(w.jobs.get_nowait())
        execute.assert_called_once_with('Sync',d['id'],'manual')
    w.add('Sync',d['id'])
    def request_manual(k,i,extra):
        assert extra==''
        w.add(k,i,'manual')
    with patch.object(w,'execute',side_effect=request_manual):
        w.perform(w.jobs.get_nowait())
    assert w.jobs.qsize()==1 and db.get('task','Sync:'+d['id'])['extra']=='manual'
    with patch.object(w,'execute',return_value='') as execute:
        w.perform(w.jobs.get_nowait())
        execute.assert_called_once_with('Sync',d['id'],'manual')
    assert not w.pending and not db.rows('task')

    db.save('account',dict(id='expired',device=True,expires=1))
    db.save('account',dict(id='test',device=True,expires=0))
    db.save('repo',dict(r,accounts=['expired','test']))
    def transfer(d,r,account,**kwargs):
        assert account=='test' and kwargs['token']=='test-token'
        d.update(status='Synced')
    with patch('worker.github.access',return_value='test-token') as access,patch('worker.synchronize',side_effect=transfer):
        w.execute('Sync',d['id'],'manual')
        assert access.call_args.args[0]['id']=='test'
    db.db.close()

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
            db.db.close()

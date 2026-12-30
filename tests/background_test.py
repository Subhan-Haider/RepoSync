"""Isolated background recovery and policy tests. No registry changes or real GitHub accounts."""
import subprocess,sys,tempfile,threading,time
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from app import QApplication,Window,Store,location,BackgroundSettings
from worker import Worker
from transfer import budget
import background

app=QApplication([])
def wait(predicate):
    end=time.monotonic()+20
    while not predicate():
        if time.monotonic()>end:
            raise AssertionError(db.history())
        time.sleep(.05)

with tempfile.TemporaryDirectory(dir='.') as tmp,patch('vault.recovery_key',return_value=bytes(32)):
    downloads=Path(tmp).resolve()/'downloads'
    downloads.mkdir()
    db=Store(tmp)
    db.save('config',dict(id=1,parallel=2,paused=True,reports=False))
    w=Window(db)
    try:
        settings=BackgroundSettings(w)
        assert settings.values()['parallel']==2 and settings.values()['close_tray']
        settings.flags['background'].setChecked(False)
        assert not settings.values()['close_tray']
        assert len([a for a in w.menu.actions() if not a.isSeparator()])==9
        assert w.tray_state=='Paused'
        for i in range(3):
            d=dict(id=str(i),repo=1,status='Pending',**location(downloads/'sample'/str(i)))
            db.save('dest',d)
            w.worker.add('Sync',str(i),'manual')
            w.worker.add('Sync',str(i))
        assert len(db.rows('task'))==3
    finally:
        w.worker.stop=True
        w.worker.thread.join()
        db.db.close()
    db=Store(tmp)
    db.save('config',dict(id=1,parallel=2,reports=False))
    db.save('account',dict(id='sample'))
    db.save('repo',dict(id=1,accounts=['sample'],name='sample/project'))
    mode=['Offline']
    entered=[]
    release=threading.Event()
    def transfer(d,r,account,**kwargs):
        entered.append(d['id'])
        assert release.wait(10)
        d.update(status='Synced',last='now',first='now')
    with patch('background.state',lambda cfg:mode[0]),patch('worker.synchronize',transfer):
        worker=Worker(db)
        try:
            wait(lambda:len(worker.pending)==3)
            assert not entered
            mode[0]='Metered connection'
            worker.wake.set()
            wait(lambda:worker.hold==mode[0])
            assert not entered
            mode[0]=''
            worker.wake.set()
            wait(lambda:len(entered)==2)
            time.sleep(.4)
            assert len(entered)==2
            release.set()
            wait(lambda:not worker.pending)
            assert sorted(entered)==['0','1','2'] and not db.rows('task')
        finally:
            release.set()
            worker.stop=True
            worker.thread.join()
    assert (downloads/'RepoSync-recovery.json').is_file()
    db.db.close()
with patch('background.winreg.CreateKey') as key,patch('background.winreg.SetValueEx') as save:
    background.startup(True)
    assert '--tray' in save.call_args.args[-1]
    assert key.call_args.args[0]==background.winreg.HKEY_CURRENT_USER
with patch('background.subprocess.Popen') as start:
    guard=background.supervise(None,True)
    assert '--watch' in start.call_args.args[0]
    guard.poll.return_value=None
    background.supervise(guard,False)
    guard.terminate.assert_called_once()
for code in [0,1]:
    child=subprocess.Popen([sys.executable,'-c',f'import time;time.sleep(.5);exit({code})'],
                           creationflags=subprocess.CREATE_NO_WINDOW)
    with patch('background.time.monotonic',side_effect=[0,31]),patch('background.time.sleep'),patch('background.subprocess.Popen') as restart:
        background.watch(child.pid)
        assert restart.called==bool(code)
    child.wait()
budget.configure({'cpu':50,'bandwidth':128})
start=time.monotonic()
budget.pace(16384)
assert time.monotonic()-start>=.11
budget.configure({})
print('PASS tray, settings, startup command, crash helper lifecycle, durable queue, offline and metered recovery, concurrency and pacing')

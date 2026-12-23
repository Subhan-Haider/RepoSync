import sys,tempfile,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from core import Store
from notifications import Inbox,quiet,grouped,classify
from toasts import actions,xml
from PySide6.QtWidgets import QApplication
app=QApplication([])
with tempfile.TemporaryDirectory(dir='.') as tmp:
    db=Store(tmp)
    inbox=Inbox(db)
    n=inbox.post('sync','owner/repo',dest=dict(id='a',path='C:/repo'))
    assert inbox.count()==1
    assert inbox.post('sync','owner/repo',dest=dict(id='a',path='C:/repo')) is None
    assert 'Open Folder' in xml(n,False)
    inbox.mark(n['id'])
    assert inbox.count()==0
    inbox.mark(n['id'],True)
    inbox.delete(n['id'])
    assert not inbox.history()
    db.save('notifications_config',dict(id=1,quiet=True,start='22:00',end='07:00'))
    assert quiet(inbox.settings(),'23:00') and quiet(inbox.settings(),'06:00')
    assert not quiet(inbox.settings(),'12:00')
    notes=[inbox.post('sync',str(i)) for i in range(20)]
    assert len(list(grouped(notes)))==1
    assert classify('Sync',OSError(28,'disk full'))=='storage'
    db.db.close()
    db=Store(tmp)
    assert Inbox(db).count()==20
    db.db.close()
print('PASS notification persistence, grouping, quiet hours, actions and errors')

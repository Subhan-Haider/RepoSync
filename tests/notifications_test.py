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

from app import Window
from inbox_ui import Center
from unittest.mock import patch
with tempfile.TemporaryDirectory(dir='.') as tmp:
    db=Store(tmp)
    db.save('config',dict(id=1,paused=True,notify=False))
    w=Window(db)
    try:
        version=w.inbox.post('version','RepoSync update')
        with patch('desktop_ui.webbrowser.open') as browser,patch.object(w.updates,'show') as settings:
            w.notice_action(version,'release')
            browser.assert_called_once_with('https://github.com/Subhan-Haider/RepoSync/releases')
            settings.assert_not_called()
        w.inbox.delete(version['id'])
        folders=[Path(tmp).resolve()/str(i)/'Reports' for i in range(3)]
        for folder in folders:
            w.worker.execute('Export',str(folder),'')
        center=Center(w)
        center.show()
        app.processEvents()
        assert center.direct.text()=='Open folder'
        center.table.setCurrentCell(1,0)
        center.reload()
        assert center.selected()['path']==str(folders[1])
        with patch('os.startfile') as launch:
            center.direct.click()
            launch.assert_called_once_with(str(folders[1]))
            assert not center.selected()['unread']
            w.inbox.post('reports',path=str(folders[0]/'missing'))
            center.reload()
            center.table.setCurrentCell(0,0)
            with patch('desktop_ui.QMessageBox.warning') as warning:
                center.open_selected()
                warning.assert_called_once()
                assert launch.call_count==1
        center.close()
        print('PASS historical report folder, selection, read state and unavailable path')
    finally:
        w.worker.stop=True
        w.worker.thread.join()
        db.db.close()

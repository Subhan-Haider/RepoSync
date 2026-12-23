import os,sys,tempfile,json
from pathlib import Path
os.environ['QT_QPA_PLATFORM']='offscreen'
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from app import QApplication,Window,Store,QPushButton
from onboarding import preferences,Guide

app=QApplication([])
with tempfile.TemporaryDirectory() as tmp:
    db=Store(tmp)
    file=Path(tmp)/'setup-options.json'
    assert preferences(db,file)
    assert not db.get('config',1)['notify'] and not db.get('updates',1)['check']
    file.write_text(json.dumps(dict(notify=True,background=True,sync=True,updates=True,startup=False)))
    assert preferences(db,file)
    assert not file.exists()
    assert db.get('config',1)['interval']==900 and db.get('updates',1)['auto']
    assert not db.get('config',1)['startup']
    win=Window(db)
    try:
        guide=Guide(win)
        guide.show()
        for n in range(5):
            app.processEvents()
            assert not guide.grab().isNull()
            next(b for b in guide.findChildren(QPushButton) if b.text()==('Next' if n<4 else 'Finish')).click()
        assert not preferences(db,file)
        assert db.get('config',1)['interval']==900
    finally:
        win.worker.stop=True
        win.worker.thread.join()
        db.db.close()
print('PASS onboarding and setup preferences')

"""Check the account footer without signing out any real user."""
import sys,tempfile,time
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from app import QApplication,Store,Window,QFontDatabase
app=QApplication([])
app.setStyle('Fusion')
QFontDatabase.addApplicationFont(str(Path(__file__).resolve().parents[1]/'src/fonts/Inter.ttf'))
with tempfile.TemporaryDirectory(dir='.') as root:
    db=Store(root)
    db.save('config',dict(id=1,reports=False,paused=True))
    live='--live' in sys.argv
    account=dict(id='octocat',login='octocat',github_id=583231,last='',device=True)
    db.save('account',account)
    w=Window(db)
    try:
        assert w.settings_connect.isHidden()
        assert w.sign_in.isHidden() and not w.sign_out.isHidden()
        assert w.account.text()=='@'+account['login']
        original=w.account.icon().cacheKey()
        if live:
            end=time.monotonic()+12
            while w.account.request and time.monotonic()<end:
                app.processEvents()
                time.sleep(.02)
            assert original!=w.account.icon().cacheKey(), 'Avatar unavailable'
            w.grab()
            w.account.parentWidget().grab().copy(0,665,206,165).save('dist/sidebar.png')
        with patch('vault.delete') as remove,patch.object(w,'ask',return_value=False) as confirm:
            w.sign_out.click()
            remove.assert_not_called()
            confirm.return_value=True
            w.sign_out.click()
            remove.assert_called_once_with(account['id'])
            assert not w.settings_connect.isHidden()
            assert not db.rows('account') and w.sign_out.isHidden() and not w.sign_in.isHidden()
        print('PASS saved profile, cancelled logout, confirmed logout and Connect GitHub restoration')
    finally:
        w.worker.stop=True
        w.worker.thread.join()
        db.db.close()

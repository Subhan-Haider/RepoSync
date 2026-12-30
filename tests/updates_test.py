from pathlib import Path
import sys,json,hashlib,tempfile,unittest,os
from types import SimpleNamespace
from unittest.mock import Mock,patch
os.environ['QT_QPA_PLATFORM']='offscreen'
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import updates,update_ui,core
from nacl.signing import SigningKey
from nacl.exceptions import BadSignatureError
from PySide6.QtWidgets import QApplication,QWidget
from PySide6.QtCore import QTimer

class Tests(unittest.TestCase):
    def test_signed_out_rate_limit(self):
        with tempfile.TemporaryDirectory() as d,patch('urllib.request.build_opener') as opener:
            db=core.Store(d)
            try:
                feed=updates.Feed(db)
                request=opener.return_value.open
                request.side_effect=updates.urllib.error.HTTPError(updates.BASE,429,'Limited',{},None)
                for _ in range(2):
                    with self.assertRaisesRegex(RuntimeError,'Try again later'):
                        feed.get('')
                request.assert_called_once()
                self.assertFalse(request.call_args.args[0].has_header('Authorization'))
            finally:
                db.db.close()

    @unittest.skipUnless(sys.platform=='win32','Windows updater')
    @patch.object(updates.github,'VERSION','1.0.0')
    def test_legacy_installer(self):
        import io
        feed=updates.Feed(None)
        asset=dict(name='Branchport-Setup.exe',id=1,state='uploaded')
        rows=[dict(tag_name='v1.10.1',draft=False,prerelease=False,assets=[asset])]
        with patch.object(feed,'get',return_value=io.StringIO(json.dumps(rows))):
            self.assertIsNone(feed.latest(False))
        asset['name']=updates.FILE
        with patch.object(feed,'get',return_value=io.StringIO(json.dumps(rows))):
            with self.assertRaisesRegex(ValueError,'missing signed'):
                feed.latest(False)

    @unittest.skipUnless(sys.platform=='win32','Windows updater')
    @patch.object(updates.github,'VERSION','1.0.0')
    def test_incomplete_newer_release(self):
        import io
        assets=[dict(name=name,id=i,state='uploaded') for i,name in enumerate(
            ('update.json','update.json.sig',updates.FILE,updates.FILE+'.sig'),1)]
        rows=[dict(tag_name='v2.1.0',draft=False,prerelease=False,assets=[]),
              dict(tag_name='v2.0.0',draft=False,prerelease=False,assets=assets)]
        manifest=dict(version='2.0.0',product=updates.REPO,file=updates.FILE,size=1,
                      platform='win-x64',minimum_build=1)
        key=SigningKey.generate()
        raw=json.dumps(manifest).encode()
        feed=updates.Feed(None)
        with patch.object(feed,'get',return_value=io.StringIO(json.dumps(rows))), \
             patch.object(feed,'small',side_effect=[raw,key.sign(raw).signature]),patch.object(updates,'KEY',key.verify_key):
            self.assertEqual(feed.latest(False),manifest)

    @unittest.skipUnless(sys.platform=='win32','Windows updater')
    def test_package_modes(self):
        with tempfile.TemporaryDirectory() as d,patch.object(sys,'executable',str(Path(d)/'RepoSync.exe')), \
             patch.object(sys,'frozen',True,create=True),patch.object(sys,'argv',['RepoSync.exe']), \
             patch('update_ui.ctypes.windll.kernel32.GetCurrentPackageFullName',return_value=122) as package:
            self.assertEqual(update_ui.install_mode(),'store')
            package.return_value=15700
            self.assertEqual(update_ui.install_mode(),'managed')
            for name in ('Setup.exe','installed.files'):
                (Path(d)/name).touch()
            self.assertEqual(update_ui.install_mode(),'installed')
            (Path(d)/'machine.install').touch()
            self.assertEqual(update_ui.install_mode(),'shared')
            sys.argv.append('--portable')
            self.assertEqual(update_ui.install_mode(),'portable')

    def test_manual_install_and_retained_download(self):
        app=QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as d:
            w=QWidget()
            w.db=core.Store(d)
            w.worker=SimpleNamespace(hold='Metered connection',pending={'sync'},active=set(),
                                     has_transient_jobs=Mock(return_value=False))
            w.quit=Mock()
            w.ask=Mock(return_value=False)
            manager=update_ui.Manager(w)
            manager.mode='installed'
            manifest=dict(version='2.0.0',notes='Notes',size=1,sha256='fixture')
            package=(Path(d)/updates.FILE,b'fixture')
            manager.release,manager.package=manifest,package
            manager.complete((None,None,'Offline'))
            self.assertEqual(manager.package,package)
            self.assertEqual(manager.percent,100)
            manager.cfg['available']=False
            manager.complete((manifest,None,None))
            self.assertEqual(manager.package,package)
            manager.update_now()
            w.quit.assert_called_once()
            w.worker.has_transient_jobs.return_value=True
            manager.install=False
            w.quit.reset_mock()
            manager.update_now()
            w.ask.assert_called_once()
            w.quit.assert_not_called()
            manager.mode='managed'
            with patch('update_ui.subprocess.Popen') as launch:
                manager.handoff()
                launch.assert_not_called()
            w.db.db.close()

    def test_automatic_download_preference(self):
        app=QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as d:
            w=QWidget()
            w.db=core.Store(d)
            manager=update_ui.Manager(w)
            manager.cfg.update(auto=True,download=False,available=False)
            with patch.object(updates,'Feed') as feed:
                feed.return_value.latest.return_value=dict(version='2.0.0',notes='Notes')
                feed.return_value.download.return_value=(Path(d)/updates.FILE,b'fixture')
                manager.check()
                manager.download_thread.join()
                app.processEvents()
                feed.return_value.download.assert_not_called()
                manager.check(download=True)
                manager.download_thread.join()
                app.processEvents()
                feed.return_value.download.assert_called_once()
            w.db.db.close()

    def test_expired_account(self):
        with tempfile.TemporaryDirectory() as d,patch('urllib.request.build_opener') as opener:
            db=core.Store(d)
            try:
                db.save('account',dict(id='old',device=True,expires=1))
                repo=dict(accounts=['old','other'])
                self.assertEqual(updates.github.check_accounts(db,repo),[])
                db.save('account',dict(id='other',device=True,expires=0))
                self.assertEqual(updates.github.check_accounts(db,repo),['other'])
                feed=updates.Feed(db)
                feed.get('?per_page=100&page=1')
                feed.get('/assets/1',True)
                self.assertEqual(opener.return_value.open.call_count,2)
                for call in opener.return_value.open.call_args_list:
                    self.assertFalse(call.args[0].has_header('Authorization'))
            finally:
                db.db.close()

    @patch.object(updates.github,'VERSION','1.0.0')
    def test_channels(self):
        rows=[dict(tag_name='v'+v,draft=False,prerelease=False)
              for v in ('0.9.1','1.0.0','1.1.0','1.10.0','2.0.0-beta.1')]
        self.assertEqual([str(v) for v,r in updates.releases(rows,False)],['1.10.0','1.1.0'])
        self.assertEqual(str(updates.releases(rows,True)[0][0]),'2.0.0-beta.1')

    @patch.object(updates.github,'VERSION','1.0.0')
    def test_signature(self):
        k=SigningKey.generate()
        data=b'test artifact'
        raw=json.dumps(dict(version='2.0.0',product=updates.REPO,file=updates.FILE,
                            size=len(data),sha256=hashlib.sha256(data).hexdigest())).encode()
        with tempfile.TemporaryDirectory() as d,patch.object(updates,'KEY',k.verify_key):
            sig=k.sign(raw).signature
            m=updates.verify(raw,sig,'2.0.0')
            with self.assertRaises(BadSignatureError):
                updates.verify(raw+b' ',sig,'2.0.0')
            p=Path(d)/updates.FILE
            p.write_bytes(data)
            updates.check_file(p,m,k.sign(data).signature)
            with self.assertRaises(BadSignatureError):
                updates.check_file(p,m,sig)
            p.write_bytes(data[::-1])
            with self.assertRaises(ValueError):
                updates.check_file(p,m,k.sign(data).signature)

    def test_dialog(self):
        app=QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as d:
            w=QWidget()
            w.db=core.Store(d)
            manager=update_ui.Manager(w)
            QTimer.singleShot(100,lambda:manager.dialog.reject())
            manager.show()
            w.db.db.close()

if __name__=='__main__':
    unittest.main()

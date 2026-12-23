from pathlib import Path
import sys,json,hashlib,tempfile,unittest,os
from unittest.mock import patch
os.environ['QT_QPA_PLATFORM']='offscreen'
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import updates,update_ui,core
from nacl.signing import SigningKey
from nacl.exceptions import BadSignatureError
from PySide6.QtWidgets import QApplication,QWidget
from PySide6.QtCore import QTimer

class Tests(unittest.TestCase):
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

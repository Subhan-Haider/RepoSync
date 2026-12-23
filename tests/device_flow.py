"""Deterministic device grant tests. No live credentials, browser, or network."""
from pathlib import Path
import sys,threading,time,tempfile,json
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from PySide6.QtWidgets import QApplication
import device,github,connect
from core import Store

class Clock:
    def __init__(self):
        self.delays=[]
    def wait(self,seconds):
        self.delays.append(seconds)
        return False
    def is_set(self):
        return False

start=dict(user_code='ABCD-1234',device_code='test-device',verification_uri=device.VERIFY,expires_in=900,interval=5)
user=dict(login='Sample',id=123,name='Sample User')
grant=dict(access_token='fixture-access',expires_in=28800)
def exchange(responses,clock=None):
    with patch('device.request',side_effect=responses):
        return device.authorize(clock or Clock(),lambda *_:None,lambda *_:None)
clock=Clock()
profile,token=exchange([start,dict(error='authorization_pending'),dict(error='slow_down'),device.Retry(12),grant,user],clock)
assert clock.delays==[5,5,10,12]
assert token==grant['access_token'] and profile['id']=='sample' and 'fixture-access' not in json.dumps(profile)
for reason in ['device_flow_disabled','expired_token','access_denied','incorrect_device_code']:
    try:
        exchange([start,dict(error=reason)])
        raise AssertionError(reason)
    except RuntimeError as e:
        assert str(e)==device.ERRORS[reason]
stop=threading.Event()
stop.set()
assert exchange([start],stop) is None
try:
    exchange([dict(start,verification_uri='https://example.org/')])
    raise AssertionError('Unexpected verification page')
except RuntimeError:
    pass

with tempfile.TemporaryDirectory(dir='.') as root:
    db=Store(root)
    db.save('account',profile)
    repo=dict(id=3,full_name='Sample/notes',owner={'login':'Sample'},html_url='https://github.com/Sample/notes',
              description='',language='',size=1,visibility='private',created_at='',updated_at='',default_branch='main')
    import io
    class API:
        def open(self,req,timeout):
            assert req.get_header('Authorization')=='Bearer fixture-access'
            body={'user':user,'user/repos':[dict(repo,id=4,visibility='public',full_name='Sample/open')],
                  'user/installations':{'installations':installations},
                  'user/installations/42/repositories':{'repositories':[repo]}}[req.full_url.split('?')[0].split('.com/')[1]]
            return io.BytesIO(json.dumps(body).encode())
    with patch('vault.read',return_value=token),patch('urllib.request.build_opener',return_value=API()):
        installations=[]
        github.refresh(db,'sample')
        assert db.get('repo',4)['accounts']==['sample']
        assert db.get('account','sample')['installations']==0
        installations.append({'id':42})
        github.refresh(db,'sample')
    assert db.get('account','sample')['count']==2
    assert db.get('repo',3)['accounts']==['sample']
    assert token not in str(list(db.db.iterdump()))
    db.db.close()

app=QApplication([])
class Clipboard:
    data=None
    def setMimeData(self,data):
        self.data=data
    def ownsClipboard(self):
        return self.data is not None
    def text(self):
        return self.data.text() if self.data else ''
    def clear(self):
        self.data=None
clip=Clipboard()
clipboard_patch=patch('connect.QApplication.clipboard',return_value=clip)
clipboard_patch.start()
def until(predicate):
    limit=time.time()+5
    while not predicate() and time.time()<limit:
        app.processEvents()
        time.sleep(.02)
    assert predicate()
with patch('device.request',side_effect=[dict(error='device_flow_disabled'),dict(start,interval=1),grant,user]), patch('connect.QDesktopServices.openUrl',return_value=True) as launched,patch('vault.save') as saved:
    dlg=connect.Connect(None)
    dlg.show()
    until(dlg.retry.isVisible)
    dlg.retry.click()
    def browser(url):
        assert clip.text()==start['user_code']
        return True
    launched.side_effect=browser
    until(dlg.copy.isVisible)
    assert dlg.code.text()==start['user_code']
    assert clip.text()==start['user_code']
    assert 'Code copied' in dlg.hint.text()
    clip.clear()
    dlg.copy.click()
    assert clip.text()==start['user_code']
    assert launched.call_args.args[0].toString()==device.VERIFY
    until(lambda:dlg.profile is not None)
    saved.assert_called_once_with('sample',token)
    assert not dlg.isVisible()
    assert not clip.text()
with patch('device.request',return_value=start),patch('connect.QDesktopServices.openUrl'),patch('vault.save') as saved:
    dlg=connect.Connect(None)
    dlg.show()
    until(dlg.copy.isVisible)
    clip.data.setText('new clipboard contents')
    dlg.reject()
    assert clip.text()=='new clipboard contents'
    assert dlg.stop.is_set() and not saved.called
clipboard_patch.stop()
print('PASS device polling, throttling, cancellation, errors, retry, verified profile, installed repositories and dialog')

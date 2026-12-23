"""Offline discovery, library and privacy regression checks in a temporary database."""
import sys,tempfile,time
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from app import QApplication,Window,Store,QFontDatabase
from sync import synchronize,Conflict
import public,reports

for url in ['http://github.com/user/project','https://github.com.example/user/project',
            'https://user@github.com/a/b','https://github.com/a/..',
            'https://github.com/a/b/tree/main','https://github.com/a/b?secret=y']:
    try:
        public.repository_name(url)
        raise AssertionError(url)
    except ValueError:
        pass
assert public.repository_name('https://github.com/owner/name.git/')=='owner/name'
data=dict(id=345,full_name='sample/project',private=True,visibility='private',
          owner=dict(login='sample',type='Organization'),description='Temporary fixture',
          language='Python',size=42,created_at='2025',updated_at='2026',
          default_branch='main',fork=True,archived=False,stargazers_count=100)
try:
    public.metadata(data)
    raise AssertionError('Accepted private data')
except ValueError:
    pass
data.update(private=False,visibility='public')
app=QApplication([])
app.setQuitOnLastWindowClosed(False)
assert QFontDatabase.addApplicationFont(str(Path(__file__).resolve().parents[1]/'src/fonts/Inter.ttf'))>=0
with tempfile.TemporaryDirectory(dir='.',ignore_cleanup_errors=True) as tmp:
    db=Store(tmp)
    db.save('config',dict(id=1,reports=False,notify=False))
    w=Window(db)
    try:
        w.nav.setCurrentRow(2)
        with patch('public.api',return_value=dict(items=[data],total_count=1,incomplete_results=False)):
            w.find_public()
            until=time.time()+5
            while not w.found.rowCount() and time.time()<until:
                app.processEvents()
                time.sleep(.03)
        assert w.found.rowCount()==1
        w.found.selectAll()
        w.add_public(False)
        assert w.repos.rowCount()==1 and not w.repos.isRowHidden(0)
        w.nav.setCurrentRow(1)
        w.resize(1080,700)
        assert not w.grab().isNull()
        assert w.repos.horizontalScrollBar().maximum()==0
        w.select_visible.click()
        assert w.repos.ids()==[345] and w.download_button.isEnabled()
        w.visibility.setCurrentIndex(2)
        assert not w.repos.ids() and not w.download_button.isEnabled()
        w.visibility.setCurrentIndex(0)
        w.repos.selectAll()
        w.toggle_flag('favorite')
        w.group.setCurrentIndex(4)
        assert not w.repos.isRowHidden(0)
        w.group.setCurrentIndex(1)
        assert w.repos.isRowHidden(0)
        w.group.setCurrentIndex(2)
        assert not w.repos.isRowHidden(0)
        r=db.get('repo',345)
        assert r['accounts']==[] and r['imported'] and r['fork']
        try:
            synchronize({},r,'',push=True)
            raise AssertionError('Allowed push')
        except Conflict:
            pass
        reports.export(db,tmp)
        for extension in ('xlsx','csv'):
            report=reports.read(str(Path(tmp)/('repositories.'+extension)))[0]
            assert report['status']=='Available' and report['owner']=='sample'
        w.cfg['dark']=True
        w.theme()
        assert w.stack.count()==10
        print('PASS anonymous search UI, categories, favorites, public inventory, invalid URLs, private and push guards')
    finally:
        w.worker.stop=True
        w.worker.thread.join()
        db.db.close()

"""Exercise all workspace views and filters without network or real account data."""
import json,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from app import QApplication,Window,Store,QFontDatabase
app=QApplication([])
app.setStyle('Fusion')
QFontDatabase.addApplicationFont(str(Path(__file__).resolve().parents[1]/'src/fonts/Inter.ttf'))
with tempfile.TemporaryDirectory(dir='.') as tmp:
    db=Store(tmp)
    db.save('config',dict(id=1,paused=True,reports=False))
    w=Window(db)
    try:
        assert w.stack.count()==10
        for i in range(10):
            w.nav.setCurrentRow(i)
            assert not w.grab().isNull()
        for i in range(10):
            db.save('repo',dict(id=i,name=f'example/sample{i}',owner='example',visibility='public',
                language='Python' if i<5 else 'Ruby',accounts=[],size=1024,updated='2026-01-01',default='main',description=''))
        db.save('dest',dict(id='a',repo=1,path='X:/test',volume='test',status='Offline',first='2026-01-01'))
        db.log('Sync','example/sample1','Failed','Offline')
        db.log('Catalog','example/sample2','New','')
        w.render()
        for (value,_),page in zip(w.overview.tiles,[1,4,5,6]):
            w.nav.setCurrentRow(0)
            value.parentWidget().click()
            assert w.stack.currentIndex()==page
        assert w.overview.tiles[0][0].text()=='10'
        assert w.overview.tiles[1][0].text()=='1'
        assert sum(n for _,n in w.overview.bar.parts)==10
        w.dest_search.setText('absent')
        assert w.dest.isRowHidden(0)
        w.dest_search.clear()
        assert not w.dest.isRowHidden(0)
        w.event_state.setCurrentText('Failed')
        assert w.event_count.text().startswith('1 of 2')
        w.event_search.setText('sample2')
        assert w.event_count.text().startswith('0 of 2')
        w.event_search.clear()
        for dark in (True,False):
            w.theme_mode.setCurrentIndex(2 if dark else 1)
            app.processEvents()
            assert db.get('config',1)['dark']==dark
            assert (w.search.palette().base().color().lightness()<130)==dark
            w.save()
            for size in [(1080,700),(1318,820)]:
                w.resize(*size)
                for i in range(10):
                    w.nav.setCurrentRow(i)
                    assert not w.grab().isNull()
                    assert w.stack.currentIndex()==i
                    assert w.sync_all.isHidden()==(i not in (0,3))
                    assert all(action.isHidden()==(key!=i) for key,action in w.page_buttons.items())
        from unittest.mock import patch
        with patch('app.winreg.QueryValueEx',return_value=(0,4)),patch('app.winreg.OpenKey'):
            w.theme_mode.setCurrentIndex(0)
            assert w.cfg['dark'] and db.get('config',1)['theme']=='system'
            with patch('app.winreg.QueryValueEx',return_value=(1,4)):
                w.system_theme_changed()
                app.processEvents()
                assert not w.cfg['dark']
        db.save('account',dict(id='example',last=''))
        w.interval.setValue(60)
        w.flags['notify_only'].setChecked(True)
        with patch.object(w.worker,'add') as enqueue,patch.object(w.worker.wake,'set') as wake:
            w.save()
            enqueue.assert_not_called()
            wake.assert_called_once()
        assert db.get('config',1)['notify_only']

        manifest=Path(tmp)/'recover.json'
        existing=db.get('repo',1)
        recovered=dict(existing,id=101,name='example/recovered')
        data=dict(repo=[dict(existing,name='example/replacement'),recovered,dict(id=102,name='invalid')],
                  dest=[],base=[],backup=[])
        manifest.write_text(json.dumps(data),encoding='utf8')
        with patch('app.QFileDialog.getOpenFileName',return_value=(str(manifest),'')),patch.object(w,'ask',return_value=True):
            try:
                w.recover()
            except ValueError:
                pass
            else:
                raise AssertionError('Invalid manifest accepted')
            assert db.get('repo',101) is None
            data['repo'].pop()
            manifest.write_text(json.dumps(data),encoding='utf8')
            w.recover()
        assert db.get('repo',101)==recovered and db.get('repo',1)==existing

        downloads=Path(tmp).resolve()/'downloads'
        downloads.mkdir()
        (downloads/'RepoSync-recovery.json').write_text('unreadable recovery inventory')
        with patch.object(w.worker,'add') as enqueue,patch.object(w,'restore_downloads') as recover:
            w.download([101],str(downloads))
            recover.assert_not_called()
            added=next(d for d in db.rows('dest') if d['repo']==101)
            assert Path(added['path'])==downloads/'example/recovered'
            enqueue.assert_called_once_with('Sync',added['id'],'manual')
        print('PASS ten pages, light/dark, two sizes, dashboard values and filters')
    finally:
        w.worker.stop=True
        w.worker.thread.join()
        db.db.close()

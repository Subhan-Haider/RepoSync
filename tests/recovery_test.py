import sys, tempfile, json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import recovery
from unittest.mock import patch
from nacl.utils import random
from core import Store
from sync import target, owned

with tempfile.TemporaryDirectory() as tmp, patch('vault.recovery_key',return_value=random(32)), patch('vault.read',return_value='sample-token'):
    base=Path(tmp).resolve()
    root=base/'downloads'
    root.mkdir()
    db=Store(base/'old')
    fresh=Store(base/'new')
    try:
        copies=[]
        db.save('account',dict(id='secret-account',login='secret-account',github_id=22,device=True,expires=0))
        for i,name in enumerate(['done','pending','conflict'],1):
            r=dict(id=i,name='demo/'+name,default='main',visibility='public',
                   imported=True,accounts=['secret-account'],favorite=True,tags='work')
            db.save('repo',r)
            d=target(r,root)
            if i!=2:
                git=Path(d['path'])/'.git'
                git.mkdir(parents=True)
                (git/'RepoSync-id').write_text(d['id'] if i==1 else 'unrelated')
                d.update(branch='main',hash='abcd',last='2026-01-01')
            db.save('dest',d)
            copies.append(d)
        recovery.snapshot(db)
        file=root/recovery.FILE
        assert all(s not in file.read_bytes() for s in [b'secret-account',b'demo/done',b'sample-token'])
        assert 'sample-token' not in json.dumps(recovery.read(file))
        original=file.read_bytes()
        with patch('vault.recovery_key',return_value=random(32)):
            recovery.snapshot(db)
            assert file.read_bytes()==original
            try:
                recovery.restore(fresh,root)
            except ValueError:
                pass
            else:
                raise AssertionError('Wrong key accepted')
        file.unlink()
        recovery.snapshot(db)
        for reason in ('missing','expired'):
            other=Store(base/reason)
            try:
                with patch('vault.read',side_effect=RuntimeError('missing')) as lookup, patch('github.expired',return_value=reason=='expired'):
                    recovery.restore(other,root)
                    assert not other.rows('account') and not other.get('repo',1)['accounts']
                    assert lookup.call_count==(1 if reason=='missing' else 0)
            finally:
                other.db.close()
        moved=root.rename(base/'moved')
        count,pending,skipped=recovery.restore(fresh,moved)
        assert count==2 and skipped==['demo/conflict'] and pending==[copies[1]['id']]
        assert fresh.get('account','secret-account')['github_id']==22
        assert fresh.get('repo',1)['accounts']==['secret-account']
        assert owned(fresh.get('dest',copies[0]['id']))==moved/'demo/done'
        assert fresh.get('repo',1)['favorite'] and fresh.get('repo',1)['tags']=='work'
        assert fresh.get('dest',pending[0])['awaiting_resume']
        assert not fresh.rows('task') and recovery.restore(fresh,moved)[0]==0
        file=moved/recovery.FILE
        data=dict(format='RepoSync/downloads/1',copies=recovery.read(file))
        data['copies'][0]['folder']='../escape'
        file.write_text(json.dumps(data))
        try:
            recovery.restore(fresh,moved)
        except ValueError:
            pass
        else:
            raise AssertionError('Accepted invalid path')
        print('PASS portable recovery, conflict detection, missing downloads and traversal')
    finally:
        db.db.close()
        fresh.db.close()

"""Optional network smoke test. Downloads a public example into a temporary directory."""
import sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import public
from core import Store,run
from sync import target,synchronize,owned

with tempfile.TemporaryDirectory(dir='.',ignore_cleanup_errors=True) as tmp:
    root=Path(tmp).resolve()
    db=Store(root)
    r=public.lookup(db,'https://github.com/octocat/Hello-World.git')
    print(r['name'],r['visibility'],r['default'])
    public.remember(db,r)
    d=target(r,root)
    synchronize(d,r,'')
    print(d['status'],run('remote','get-url','origin',cwd=owned(d)))
    branches=run('branch','-r',cwd=owned(d)).splitlines()
    other=next((b.strip()[7:] for b in branches if ' -> ' not in b and b.strip()!='origin/'+r['default']),None)
    if other:
        synchronize(d,r,'',switch=other)
        assert d['branch']==other
        synchronize(d,r,'',switch=r['default'])
        print('Switched',other,'and back')
    found,total,_=public.search(db,dict(name='Hello-World user:octocat',language='',topic='',stars=1,since='',sort='stars',page=1))
    assert any(item['id']==r['id'] for item in found)
    print('PASS live public search and full clone')
    db.db.close()

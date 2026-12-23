"""Offline API contract checks. No credentials or network required."""
import sys,json,io,tempfile
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import github
from core import Store

def response(i):
    return dict(id=i,full_name=f'user/project{i}',owner=dict(login='user'),html_url='https://github.com/user/project'+str(i),
        description=None,language=None,size=20,visibility='private',created_at='2020',updated_at='2026',default_branch='main')
batch=[response(i) for i in range(105)]
class API:
    def open(self,req,timeout):
        if req.full_url.endswith('/user'):
            data={'login':'user'}
        else:
            page=int(req.full_url.split('page=')[-1])
            data=batch[(page-1)*100:page*100]
        return io.BytesIO(json.dumps(data).encode())
with tempfile.TemporaryDirectory(dir='.') as tmp, patch('github.run',return_value='password=test'),patch('urllib.request.build_opener',return_value=API()):
    db=Store(tmp)
    github.refresh(db,'user')
    assert len(db.rows('repo'))==105
    batch[0]['full_name']='user/renamed'
    batch.pop()
    github.refresh(db,'user')
    assert db.get('repo',0)['name']=='user/renamed'
    assert db.get('repo',104)['accounts']==[]
    db.db.close()
    print('PASS pagination, rename, lost access')

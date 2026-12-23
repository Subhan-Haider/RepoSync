import json,re,time,urllib.request,urllib.error
from core import run,now

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args):
        return None

def refresh(db,account,login=False):
    if not re.fullmatch('[A-Za-z0-9-]{1,39}',account):
        raise ValueError('Enter your GitHub username')
    if login:
        run('credential-manager','github','login','--browser','--username',account,timeout=300)
    cred=run('credential','fill',stdin=f'protocol=https\nhost=github.com\nusername={account}\n\n')
    token=dict(s.split('=',1) for s in cred.splitlines() if '=' in s)['password']
    def api(path):
        req=urllib.request.Request('https://api.github.com/'+path,headers={
            'Authorization':'Bearer '+token,'User-Agent':'Branchport','Accept':'application/vnd.github+json'})
        try:
            with urllib.request.build_opener(NoRedirect).open(req,timeout=35) as response:
                return json.load(response)
        except urllib.error.HTTPError as err:
            if err.code in (403,429):
                reset=max(int(time.time())+int(err.headers.get('Retry-After',60)),int(err.headers.get('X-RateLimit-Reset',0)))
                db.save('rate',dict(id=account,until=reset))
            raise
    if api('user')['login'].lower()!=account.lower():
        raise ValueError('Selected account does not match')
    found={}
    page=1
    while True:
        batch=api(f'user/repos?per_page=100&sort=full_name&page={page}')
        for r in batch:
            found[r['id']]=r
        if len(batch)<100:
            break
        page+=1
    for i,r in found.items():
        old=db.get('repo',i,{})
        name=r['full_name']
        if old.get('name')!=name:
            db.log('Catalog',name,'Renamed' if old else 'New',old.get('name',''))
        accounts=set(old.get('accounts',[]))
        accounts.add(account)
        old.update(id=i,name=name,owner=r['owner']['login'],url=r['html_url'],
            description=r['description'] or '',language=r['language'] or '',size=r['size'],
            visibility=r['visibility'],created=r['created_at'],updated=r['updated_at'],
            default=r['default_branch'],accounts=sorted(accounts),seen=now(),
            organization=r['owner'].get('type')=='Organization',
            archived=r.get('archived',False),fork=r.get('fork',False))
        db.save('repo',old)
    for r in db.rows('repo'):
        if account in r['accounts'] and r['id'] not in found:
            r['accounts'].remove(account)
            db.save('repo',r)
            db.log('Catalog',r['name'],'Unavailable',account)
    db.save('account',dict(id=account,last=now()))

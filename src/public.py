"""Anonymous GitHub access. Never forward account credentials to imported URLs."""
import json
import re
import time
from datetime import date
from urllib import request, error, parse
from github import NoRedirect
from core import now

NAME = re.compile(r'[a-zA-Z0-9-]{1,39}/[a-zA-Z0-9_.-]{1,100}')

def repository_name(url):
    match = re.fullmatch(r'https://github\.com/([^/?#]+)/([^/?#]+)/?', url.strip(), re.I)
    if not match:
        raise ValueError('Use https://github.com/owner/repository or its .git URL.')
    name = '/'.join(match.groups()).removesuffix('.git')
    if not NAME.fullmatch(name) or name.split('/')[1] in ('.','..'):
        raise ValueError('Invalid owner or repository name.')
    return name

def api(db, path):
    bucket = 'public:' + ('search' if path.startswith('search/') else 'core')
    remaining = db.get('rate', bucket, {}).get('until', 0) - time.time()
    if remaining > 0:
        raise ValueError(f'GitHub rate limit. Retry in {int(remaining)+1} seconds.')
    req = request.Request('https://api.github.com/' + path, headers={
        'User-Agent':'Branchport', 'Accept':'application/vnd.github+json'})
    try:
        response = request.build_opener(NoRedirect).open(req, timeout=30)
    except error.HTTPError as exc:
        if exc.code in (403,429):
            until = max(time.time()+int(exc.headers.get('Retry-After',60)),
                        int(exc.headers.get('X-RateLimit-Reset',0)))
            db.save('rate',dict(id=bucket,until=until))
            raise ValueError('GitHub limited access. Retry after '+time.strftime('%H:%M:%S',time.localtime(until)))
        if exc.code in (301,302,404):
            raise ValueError('No public repository at this address. Check for a rename or use your authorized account.')
        raise
    with response:
        if response.headers.get('X-RateLimit-Remaining')=='0':
            db.save('rate',dict(id=bucket,until=int(response.headers.get('X-RateLimit-Reset',time.time()+60))))
        return json.load(response)

def metadata(r):
    name = r['full_name']
    if r['private'] or r['visibility']!='public' or not NAME.fullmatch(name):
        raise ValueError('Only public repositories can be imported.')
    return dict(id=r['id'],name=name,owner=r['owner']['login'],url='https://github.com/'+name,
                description=r['description'] or '',language=r['language'] or '',size=r['size'],
                visibility='public',created=r['created_at'],updated=r['updated_at'],
                default=r['default_branch'],fork=r['fork'],archived=r['archived'],
                stars=r['stargazers_count'],license=(r.get('license') or {}).get('spdx_id','Unknown'),
                organization=r['owner']['type']=='Organization',seen=now())

def lookup(db,url):
    return metadata(api(db,'repos/'+repository_name(url)))

def search(db, filters):
    terms = ['is:public','fork:true',f"stars:>={int(filters['stars'])}"]
    if filters['name']:
        terms.extend([filters['name'],'in:name'])
    for key in ('topic','language'):
        if filters[key]:
            terms.append(key+':"'+filters[key].replace('"','')+'"')
    if filters['since']:
        terms.append('pushed:>='+date.fromisoformat(filters['since']).isoformat())
    params = dict(q=' '.join(terms),per_page=25,page=filters['page'],order='desc')
    if filters['sort']:
        params['sort']=filters['sort']
    result=api(db,'search/repositories?'+parse.urlencode(params))
    return [metadata(r) for r in result['items']],min(1000,result['total_count']),result['incomplete_results']

def remember(db,r):
    old=db.get('repo',r['id'],{'accounts':[]})
    old.update(r)
    old['imported']=True
    db.save('repo',old)
    db.log('Catalog',r['name'],'Imported',r['url'])
    return old

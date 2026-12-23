"""Durable discovery checkpoints and one destination per repository and root."""
from fnmatch import fnmatchcase
from pathlib import Path
from core import uid
from sync import validate_name

def settings(db):
    return db.get('automatic',1,{})

def key(folder):
    path=Path(folder['path'])
    return folder['volume'],str(path.relative_to(path.anchor)).casefold()

def root_key(d):
    return key(dict(d,path=str(Path(d['path']).parent.parent)))

def eligible(cfg,r):
    if not cfg.get('enabled') or not r['accounts']:
        return False
    if not cfg.get('public' if r['visibility']=='public' else 'private'):
        return False
    if (r.get('organization') and not cfg.get('organization')) or (r.get('fork') and not cfg.get('fork')):
        return False
    name=r['name'].casefold()
    return not any(fnmatchcase(name if '/' in pat else name.split('/')[-1],pat)
                   for pat in map(str.strip,cfg.get('exclude','').casefold().split(',')) if pat)

def catalog(db,account):
    return {r['id']:r for r in db.rows('repo') if account in r['accounts']}

def configure(db,cfg):
    with db.lock:
        old=settings(db)
        cfg=dict(cfg,id=1,seen=old.get('seen',{}))
        if cfg['enabled'] and not old.get('enabled'):
            cfg['seen']={a['id']:list(catalog(db,a['id'])) for a in db.rows('account') if a.get('last')}
        db.save('automatic',cfg)

def discover(db,account):
    with db.lock:
        cfg=settings(db)
        if not cfg.get('enabled'):
            return
        repos=catalog(db,account)
        seen=cfg['seen']
        fresh=repos.keys()-set(seen.get(account,repos))
        if not fresh and account in seen and len(seen[account])==len(repos):
            return
        destinations=db.rows('dest')
        paths={key(d) for d in destinations}
        assigned={(d['repo'],root_key(d)) for d in destinations}
        for i in sorted(fresh):
            r=repos[i]
            if not eligible(cfg,r):
                continue
            try:
                validate_name(r['name'])
            except ValueError as e:
                db.log('Download',r['name'],'Skipped',str(e))
                continue
            for root in cfg['folders']:
                pair=(i,key(root))
                d=dict(id=uid(),repo=i,status='Pending',automatic=True,volume=root['volume'],
                       path=str(Path(root['path'])/r['name']))
                if pair in assigned or key(d) in paths:
                    continue
                db.save('dest',d)
                assigned.add(pair)
                paths.add(key(d))
                db.log('Download',r['name'],'Queued',d['path'])
        # Advance only after all destination records have been committed.
        seen[account]=list(repos)
        db.save('automatic',cfg)

def allowed(cfg,d,r):
    if not eligible(cfg,r):
        return False
    if d.get('last'):
        return cfg.get('sync',False)
    return any(key(root)==root_key(d) for root in cfg['folders'])

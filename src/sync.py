from core import *
from pathlib import PureWindowsPath

class Conflict(Exception):
    pass

def validate_name(name):
    def reserved(s):
        if hasattr(os.path,'isreserved'):
            return os.path.isreserved(s)
        return PureWindowsPath(s).is_reserved()
    if not re.fullmatch(r'[\w.-]+/[\w.-]+',name) or any((os.name=='nt' and reserved(s)) or s.endswith('.') or s.casefold()=='.git' for s in name.split('/')):
        raise ValueError('Invalid repository path')

def target(r,base):
    validate_name(r['name'])
    path=Path(base)/r['name']
    if path.exists():
        raise ValueError(f'Folder already exists: {path}')
    return dict(id=uid(),repo=r['id'],status='Pending',**location(path))

def owned(d):
    p=resolve(d)
    marker=copy_marker(p)
    if not marker.is_file() or marker.read_text()!=d['id']:
        raise Conflict('Unrecognized folder. Choose a new destination.')
    return p

def synchronize(d,r,account,remote=None,push=False,switch='',check_only=False,token=None):
    public=r.get('imported',False)
    if public and (push or r['visibility']!='public'):
        raise Conflict('Imported repositories are public and read-only. Use an authorized account for private projects.')
    p=resolve(d)
    url=remote or 'https://github.com/'+r['name']+'.git'
    def git(*args,cwd=p):
        auth=token if args[0] in ('clone','fetch','push') else None
        return run('-c','credential.username='+account,*args,cwd=cwd,anonymous=(public or bool(token)) and not remote,github_token=auth)
    if not p.exists():
        if d.get('first'):
            raise Conflict('Previously downloaded folder missing. Review before replacing.')
        if check_only:
            d.update(status='Pending',behind=0)
            return
        p.parent.mkdir(parents=True,exist_ok=True)
        tracked = d.get('tracked')
        if tracked:
            git('check-ref-format','refs/heads/'+tracked,cwd=p.parent)
        temp=p.with_name('.RepoSync-'+uid())
        branch_option = ['--branch='+tracked] if tracked else []
        git('clone','--origin','origin',*branch_option,'--',url,str(temp),cwd=p.parent)
        if tracked and git('branch','--show-current',cwd=temp)!=tracked:
            raise Conflict('Remote branch '+tracked+' is unavailable.')
        (temp/'.git'/'RepoSync-id').write_text(d['id'])
        if resolve(d)!=p:
            raise OSError('Volume changed')
        temp.rename(p)
        d['first']=now()
    owned(d)
    if not d.get('first'):
        d['first']=now()
    d['path']=str(p)
    branch=git('branch','--show-current')
    if git('status','--porcelain','--untracked-files=normal'):
        if git('ls-files','--unmerged'):
            raise Conflict('Unresolved merge conflict. Review the affected files before syncing.')
        raise Conflict('Local edits. Commit or move them before retrying.')
    if any((p/'.git'/flag).exists() for flag in ['MERGE_HEAD','REBASE_HEAD','rebase-merge','rebase-apply','CHERRY_PICK_HEAD','REVERT_HEAD','BISECT_LOG']):
        raise Conflict('Finish the active Git operation first.')
    expected=d.get('tracked')
    if not expected:
        original=git('for-each-ref','--format=%(symref)','refs/remotes/origin/HEAD')
        expected=original.removeprefix('refs/remotes/origin/')
        if not expected and d.get('last'):
            expected=d.get('branch')
        expected=expected or r['default']
        d['tracked']=expected
    d['branch']=branch
    if branch!=expected and not switch:
        raise Conflict('Expected branch '+expected+'. Review your checkout.')
    origin=git('remote','get-url','origin')
    if origin!=url:
        if not remote and not public and origin==d.get('origin'):
            git('remote','set-url','origin',url)
        else:
            raise Conflict('Unexpected origin URL')
    d['origin']=url
    git('fetch','--prune','--tags','origin')
    if switch:
        if switch.startswith('-') or not switch:
            raise Conflict('Invalid branch')
        git('check-ref-format','--branch',switch)
        newref='refs/remotes/origin/'+switch
        git('show-ref','--verify',newref)
        if branch!=switch:
            if git('branch','--list',switch):
                git('checkout','--no-overwrite-ignore',switch,'--')
            else:
                git('checkout','--no-overwrite-ignore','--track','-b',switch,newref)
        branch=d['branch']=d['tracked']=switch
    ref='refs/remotes/origin/'+branch
    if not git('branch','--list'):
        if not git('branch','-r'):
            d.update(status='Empty',last=now())
            return
        if check_only:
            d.update(status='Update available',behind=int(git('rev-list','--count',ref)))
            return
        git('checkout','--no-overwrite-ignore','-b',branch,ref)
    ahead,behind=map(int,git('rev-list','--left-right','--count','HEAD...'+ref).split())
    d['behind']=behind
    d['hash']=git('rev-parse','HEAD')
    if ahead:
        if behind or not push:
            raise Conflict(f'{ahead} local, {behind} remote commits. Review before continuing.')
        if git('remote','get-url','--push','--all','origin')!=url:
            raise Conflict('Unexpected push URL')
        git('push','origin','HEAD:refs/heads/'+branch)
    elif behind:
        if check_only:
            d['status']='Update available'
            return
        git('merge','--ff-only','--no-overwrite-ignore',ref)
    d.update(hash=git('rev-parse','HEAD'),last=now(),status='Synced',behind=0)

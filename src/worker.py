from notifications import Inbox,classify
from concurrent.futures import ThreadPoolExecutor
import background
from transfer import budget
import queue,time
from PySide6.QtCore import QObject,Signal
import automatic,github,reports,backup,public,recovery
from sync import *

DURABLE_TASKS=('Sync','Refresh','Backup','Check')

class Worker(QObject):
    changed=Signal()
    progress=Signal(str,int,int)
    message=Signal(str,str)
    results=Signal(str,object)
    update_notice=Signal(str)
    downloaded=Signal(str)
    finished=Signal()
    def __init__(self,db):
        super().__init__()
        self.db=db
        self.inbox=Inbox(db)
        self.scanned_drives=False
        self.jobs=queue.Queue()
        self.pending=set()
        self.hold=''
        self.errors=set()
        self.active=set()
        self.wake=threading.Event()
        self.stop=False
        self.paused=db.get('config',1,{}).get('paused',False)
        self.queue_lock=threading.Lock()
        self.total=0
        self.dirty=False
        self.drives={}
        self.first_scan=True
        self.thread=threading.Thread(target=self.loop)
        self.thread.start()

    def add(self,k,i='',extra=''):
        job=(k,i,extra)
        with self.queue_lock:
            if k=='Sync' and extra=='manual' and ('Sync',i,'') in self.pending:
                key=k+':'+str(i)
                task=self.db.get('task',key,{})
                self.db.save('task',dict(task,id=key,kind=k,target=i,extra='manual',due=0))
                return
            if job in self.pending or (k=='Sync' and ('Sync',i,'' if extra else 'manual') in self.pending):
                return
            if k in DURABLE_TASKS:
                key=k+':'+str(i)
                item=self.db.get('task',key,{})
                if item.get('due',0)>time.time() and not extra:
                    return
                if any(j[:2]==(k,i) for j in self.pending):
                    return
                self.db.save('task',dict(item,id=key,kind=k,target=i,extra=extra,due=0))
            self.pending.add(job)
            self.total+=1
            self.jobs.put(job)

    def has_transient_jobs(self):
        with self.queue_lock:
            return any(kind not in DURABLE_TASKS for kind,_,_ in self.pending)

    def schedule(self):
        db=self.db
        cfg=db.get('config',1,{})
        drives=volumes()
        online=drives.keys()-self.drives.keys()
        arrival=self.scanned_drives
        if self.scanned_drives:
            for volume in online:
                self.inbox.post('connected',drives[volume])
            for volume in self.drives.keys()-drives.keys():
                self.inbox.post('removed',self.drives[volume])
        self.scanned_drives=True
        if self.drives!=drives:
            self.drives=drives
            self.changed.emit()
        if self.paused or self.hold=='On battery':
            return
        t=time.time()
        for task in db.rows('task'):
            k,i=task['kind'],task['target']
            if task.get('due',0)>t:
                continue
            if k=='Refresh':
                if t<db.get('rate',i,{}).get('until',0):
                    continue
                obj=db.get('account',i)
            else:
                obj=db.get('dest',i)
                if obj and obj['volume'] not in drives:
                    continue
            if not obj:
                db.remove('task',task['id'])
            else:
                self.add(k,i,task['extra'])
        auto=automatic.settings(db)
        interval=cfg.get('interval',0)
        for a in db.rows('account'):
            due=(self.first_scan and a.get('device')) or (interval and t>=a.get('next',0))
            if auto.get('enabled') and t>=a.get('scanned',0)+auto['seconds']:
                due=True
            if due and t>=db.get('rate',a['id'],{}).get('until',0):
                self.add('Refresh',a['id'])
        self.first_scan=False
        for d in db.rows('dest'):
            if d.get('awaiting_resume'):
                continue
            if d['id'] in self.active:
                continue
            if d['volume'] not in drives:
                if d['status']!='Offline':
                    d.update(status='Offline',retry=True)
                    db.save('dest',d)
                    self.dirty=True
                continue
            if d['volume'] in online and d['status']=='Offline' and d.get('requested'):
                self.add('Sync',d['id'],'manual')
            elif d.get('automatic'):
                if (d['status']!='Review' and automatic.allowed(auto,d,db.get('repo',d['repo']))
                        and (t>=d.get('next',0) or d['status'] in ('Offline','Running'))):
                    self.add('Sync',d['id'])
            elif (interval and t>=d.get('next',0)) or (cfg.get('usb',True) and d['volume'] in online and (interval or (arrival and cfg.get('arrival_enabled')))) or d['status']=='Running' or (d.get('retry') and d.get('requested')):
                self.add('Sync',d['id'])
            if cfg.get('hours') and d.get('last') and t>=d.get('backupNext',0):
                self.add('Backup',d['id'])

    def execute(self,k,i,extra):
        db=self.db
        cfg=db.get('config',1,{})
        if k=='Lookup':
            self.results.emit(k,public.lookup(db,i))
        elif k=='Search':
            filters=json.loads(i)
            self.results.emit(k,(filters,*public.search(db,filters)))
        elif k=='Refresh':
            try:
                if time.time()<db.get('rate',i,{}).get('until',0):
                    raise ValueError('GitHub rate limit. Waiting for reset.')
                existing=db.get('account',i,{})
                known=set(automatic.catalog(db,i)) if existing.get('last') else None
                github.refresh(db,i)
                if known is not None:
                    for rid,repo in automatic.catalog(db,i).items():
                        if rid not in known:
                            self.inbox.post('new',repo['name'])
                automatic.discover(db,i)
                self.changed.emit()
            except Exception as err:
                a=db.get('account',i)
                if a:
                    a['error']=str(err)
                    db.save('account',a)
                raise
            finally:
                a=db.get('account',i)
                if a:
                    a['scanned']=time.time()
                    a['next']=time.time()+max(300,cfg.get('interval',0))
                    db.save('account',a)
        elif k=='Export':
            reports.export(db,i)
            self.inbox.post('reports',path=str(i))
        elif k=='Import':
            return str(reports.merge(db,i))+' rows matched'
        elif k=='Verify':
            return str(backup.verify(db.get('backup',i)))
        elif k=='Restore':
            return str(backup.restore(db.get('backup',i),extra))
        elif k=='Inspect':
            p=owned(db.get('dest',i))
            if extra=='README':
                file=next(x for x in p.iterdir() if x.name.lower().startswith('readme') and x.is_file())
                with check(file).open('rb') as f:
                    content=f.read(250000).decode('utf8','replace')
            else:
                content=run(*{'Branches':['branch','-avv'],'Tags':['tag'],'Commits':['log','--all','--oneline','-100'],
                    'Review':['status','-sb']}[extra],cwd=p)
                if extra=='Review':
                    content+='\n'+run('diff','HEAD','--stat',cwd=p)+'\n'+run('log','--left-right','--oneline','-80','HEAD...@{u}',cwd=p)
                    content+='\n'+run('diff','--stat','HEAD','@{u}',cwd=p)
            self.message.emit(extra,content or 'No entries')
        else:
            d=db.get('dest',i)
            if not d:
                return
            r=db.get('repo',d['repo'])
            if k=='Backup':
                d['backupNext']=time.time()+max(1,cfg.get('hours',0))*3600
                db.save('dest',d)
                bases=db.rows('base')
                if not bases:
                    raise ValueError('Add a backup folder first')
                errors=[]
                for base in bases:
                    try:
                        b=backup.backup(db,d,base,cfg.get('keep',0))
                        db.log(k,r['name'],'Saved',b['path'])
                    except Exception as e:
                        errors.append(str(e))
                if errors:
                    raise ValueError('\n'.join(errors))
                self.inbox.post('backup',r['name'],dest=d,path=b['path'])
            else:
                auto=automatic.settings(db)
                managed=d.get('automatic') and k=='Sync' and not extra
                if managed and not automatic.allowed(auto,d,r):
                    return 'Automatic download paused'
                fresh_copy=not d.get('last')
                initial=d.get('automatic') and fresh_copy
                previous=d.get('hash')
                if k=='Sync' and extra=='manual':
                    d.pop('awaiting_resume',None)
                old_status=d['status']
                d.update(status='Running',error='',requested=bool(extra) or d.get('requested',False))
                db.save('dest',d)
                try:
                    accounts=github.check_accounts(db,r)
                    if k=='Check' and not accounts and r.get('visibility')=='public':
                        r=dict(r,imported=True)
                    if managed and not accounts:
                        raise RuntimeError('Waiting for a connected GitHub account')
                    account=accounts[d.get('attempts',0)%len(accounts)] if accounts else None
                    if not account and not r.get('imported'):
                        raise Conflict('Reconnect or refresh your GitHub account')
                    opts={}
                    if k=='Switch':opts['switch']=extra
                    if k=='Check' or (k=='Sync' and not extra and cfg.get('notify_only') and (previous or d.get('first')) and not d['requested']):
                        opts['check_only']=True
                    profile=db.get('account',account,{})
                    if profile.get('device') and not r.get('imported'):
                        opts['token']=github.access(profile)
                    synchronize(d,r,account or '',push=k=='Push',**opts)
                    if d['status']=='Update available' and old_status!=d['status']:
                        self.inbox.post('update',r['name'],str(d.get('behind',0))+' new commits',d)
                        self.update_notice.emit(r['name']+' has new commits. Select Sync to update.')
                    elif previous and previous!=d.get('hash') and k=='Sync':
                        self.update_notice.emit(r['name']+' updated to '+d['hash'][:8])
                    d.update(retry=False,requested=False,attempts=0)
                    if k=='Sync' and d['status'] in ('Synced','Empty'):
                        if fresh_copy:
                            self.inbox.post('download',r['name'],dest=d,desktop=not initial or auto.get('notify',True))
                        elif extra or previous!=d.get('hash'):
                            self.inbox.post('sync',r['name'],dest=d)
                    if k=='Sync' and initial and d['status'] in ('Synced','Empty') and auto.get('notify'):
                        self.downloaded.emit(r['name']+' downloaded to '+d['path'])
                except Exception as e:
                    if managed:
                        d['attempts']=d.get('attempts',0)+1
                    offline=d['volume'] not in volumes()
                    d.update(status='Offline' if offline else 'Review' if isinstance(e,Conflict) else 'Error',
                             error=str(e),retry=offline)
                    raise
                finally:
                    d['next']=time.time()+max(cfg.get('interval',0),30)
                    if d.get('automatic'):
                        delay=auto.get('seconds',300)
                        if d.get('attempts'):
                            delay=min(3600,30*2**min(7,d['attempts']-1))
                        d['next']=time.time()+delay
                    db.save('dest',d)
                return d['path']+' '+d.get('hash','')
        return ''

    def perform(self,job):
        k,i,extra=job
        key=k+':'+str(i)
        name=str(i)
        failure=None
        with self.queue_lock:
            if k=='Sync' and self.db.get('task',key,{}).get('extra')=='manual':
                extra='manual'
        try:
            d=self.db.get('dest',i)
            if d:
                name=self.db.get('repo',d['repo'])['name']
            self.progress.emit(k+'   '+name,self.total-len(self.pending),self.total)
            detail=self.execute(k,i,extra)
            self.db.log(k,name,'OK',detail or '')
            self.errors.discard(key)
        except Exception as e:
            failure=e
            self.errors.add(key)
            if k in ('Sync','Check','Switch','Push','Refresh','Backup','Export'):
                self.inbox.post(classify(k,e),name,str(e),self.db.get('dest',i))
        finally:
            with self.queue_lock:
                task=self.db.get('task',key)
                followup=k=='Sync' and extra!='manual' and task and task.get('extra')=='manual'
                if followup:
                    task.update(due=0,attempts=0)
                    self.db.save('task',task)
                    if failure:
                        self.db.log(k,name,'Retry',str(failure))
                elif failure and task and not isinstance(failure,(Conflict,ValueError)):
                    attempts=task.get('attempts',0)+1
                    delay=min(3600,30*2**min(7,attempts-1))
                    if k=='Refresh':
                        delay=max(delay,self.db.get('rate',i,{}).get('until',0)-time.time())
                    task.update(due=time.time()+delay,attempts=attempts,extra='manual' if extra=='manual' else '')
                    self.db.save('task',task)
                    self.db.log(k,name,'Retry',f'{failure} (in {int(delay)} s)')
                else:
                    self.db.remove('task',key)
                    if failure:
                        self.db.log(k,name,'Failed',str(failure))
                if failure and (k not in ('Sync','Refresh','Backup') or (extra and not task)):
                    self.message.emit(k+' failed',str(failure))
                self.active.discard(i)
                self.pending.discard(job)
                self.dirty=True
                if followup:
                    manual=(k,i,'manual')
                    self.pending.add(manual)
                    self.total+=1
                    self.jobs.put(manual)
                if not self.pending:
                    self.total=0
                    self.progress.emit('Queue finished',0,0)

    def loop(self):
        pool=ThreadPoolExecutor(max_workers=6,thread_name_prefix='Git')
        cfg={}
        waiting=None
        deferred=[]
        tick=0
        report=0
        retry_report=0
        revision, checkpoint, refresh = -1, 0, 0
        while not self.stop:
            try:
                current = self.db.inventory_revision
                if time.time()>=refresh or (current!=revision and time.time()>=checkpoint):
                    revision=current
                    checkpoint=time.time()+2
                    refresh=time.time()+60
                    try:
                        recovery.snapshot(self.db)
                    except Exception as exc:
                        self.db.log('Recovery','Inventory','Failed',str(exc))
                if time.time()>tick or self.wake.is_set():
                    cfg=self.db.get('config',1,{})
                    tick=time.time()+5
                    budget.configure(cfg)
                    hold=background.state(cfg)
                    if hold!=self.hold or self.wake.is_set():
                        self.db.log('Background','Scheduler',hold or 'Resumed','')
                        if self.hold=='Offline' and not hold:
                            self.inbox.post('online')
                            for task in self.db.rows('task'):
                                if task['kind']!='Backup' and task['target'] not in self.active:
                                    task['due']=0
                                    self.db.save('task',task)
                        self.hold=hold
                        self.wake.clear()
                        self.changed.emit()
                    if not self.hold and deferred:
                        if any(job[0]=='Sync' for job in deferred):
                            self.inbox.post('resumed')
                        for item in deferred:
                            self.jobs.put(item)
                        deferred.clear()
                    self.schedule()
                    self.errors.discard('Scheduler')
                if (self.dirty and (not self.pending or time.time()>report)) or (retry_report and time.time()>=retry_report):
                    self.dirty=False
                    report=time.time()+60
                    self.changed.emit()
                    auto=automatic.settings(self.db)
                    enabled=self.db.get('config',1,{}).get('reports',True) or (auto.get('enabled') and auto.get('reports'))
                    if enabled and time.time()>=retry_report:
                        retry_report=time.time()+60
                        try:
                            reports.export(self.db,self.db.root/'Reports')
                        except Exception as e:
                            self.inbox.post(classify('Export',e),detail=str(e))
                            raise
                        self.inbox.post('reports',path=str(self.db.root/'Reports'))
                        retry_report=0
                    elif not enabled:
                        retry_report=0
                if self.paused or self.hold=='On battery' or len(self.active)>=cfg.get('parallel',1):
                    time.sleep(.25)
                    continue
                if waiting is None:
                    try:
                        waiting=self.jobs.get(timeout=.5)
                    except queue.Empty:
                        continue
                k,i,extra=waiting
                if self.hold and k in ('Sync','Refresh','Check','Push','Switch','Lookup','Search'):
                    deferred.append(waiting)
                    waiting=None
                    continue
                if k=='Sync':
                    self.active.add(i)
                    pool.submit(self.perform,waiting)
                elif self.active:
                    time.sleep(.1)
                    continue
                else:
                    self.perform(waiting)
                waiting=None
            except Exception as e:
                self.errors.add('Scheduler')
                self.db.log('System','Worker','Failed',str(e))
                self.changed.emit()
                time.sleep(1)
        pool.shutdown(wait=True)
        try:
            recovery.snapshot(self.db)
        except Exception as exc:
            self.db.log('Recovery','Inventory','Failed',str(exc))
        self.finished.emit()

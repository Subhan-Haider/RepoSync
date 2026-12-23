"""Persistent inbox and short-lived desktop delivery queue, shared by UI and workers."""
import time,queue,json,hashlib
from datetime import datetime
from core import uid

# Title, preference, severity and destination page.
EVENTS={
    'installed':('Branchport updated','version','info',9),
    'new':('New repository detected','new','info',1),
    'download':('Repository downloaded','download','success',4),
    'update':('Repository update available','update','info',3),
    'sync':('Synchronization completed','sync','success',3),
    'failure':('Synchronization failed','failure','error',3),
    'connected':('Drive connected','usb','info',5),
    'removed':('Drive disconnected','usb','warning',5),
    'backup':('Backup completed','backup','success',6),
    'backup_error':('Backup failed','backup_error','error',6),
    'conflict':('Git conflict detected','failure','error',3),
    'review':('Working copy needs review','failure','warning',3),
    'storage':('Insufficient storage space','storage','error',4),
    'logout':('GitHub account disconnected','account','warning',9),
    'expired':('GitHub authorization expired','account','error',9),
    'online':('Internet connection restored','network','info',3),
    'resumed':('Pending downloads resumed','network','info',3),
    'reports':('CSV, Excel and JSON updated','reports','success',7),
    'version':('Branchport update available','version','info',9),
    'refresh_error':('GitHub refresh failed','failure','error',9),
    'report_error':('Inventory update failed','reports','error',7),
}
COLORS={'info':'#4778DB','success':'#168466','warning':'#C57413','error':'#D04242'}

def quiet(cfg,clock=None):
    if cfg.get('dnd'):
        return True
    if not cfg.get('quiet'):
        return False
    t=clock or datetime.now().strftime('%H:%M')
    start,end=cfg.get('start','22:00'),cfg.get('end','07:00')
    return start<=t<end if start<end else t>=start or t<end

def classify(kind,error):
    text=str(error).lower()
    if getattr(error,'winerror',0) in (39,112) or getattr(error,'errno',0)==28 or any(
            x in text for x in ('no space left','not enough space','disk full','insufficient disk')):
        return 'storage'
    if 'expired' in text or 'revoked' in text or 'credential not found' in text:
        return 'expired'
    if kind=='Backup':
        return 'backup_error'
    if kind=='Refresh':
        return 'refresh_error'
    if kind=='Export':
        return 'report_error'
    if 'conflict' in text or 'merge_head' in text or 'diverged' in text or 'local, ' in text and '0 remote' not in text:
        return 'conflict'
    if type(error).__name__=='Conflict':
        return 'review'
    return 'failure'

class Inbox:
    def __init__(self,db):
        self.db=db
        self.desktop=queue.SimpleQueue()
        self.revision=0
        self.last={}
        with db.lock,db.db:
            db.db.execute('''CREATE TABLE IF NOT EXISTS notifications(
                id TEXT PRIMARY KEY, stamp REAL, unread INTEGER, fingerprint TEXT, data TEXT)''')
            db.db.execute('CREATE INDEX IF NOT EXISTS notices_time ON notifications(stamp DESC)')
            db.db.execute('CREATE INDEX IF NOT EXISTS notices_key ON notifications(fingerprint,stamp DESC)')
        self.prune()

    def settings(self):
        return self.db.get('notifications_config',1,{})

    def prune(self):
        days=self.settings().get('days',90)
        if days:
            self.change('DELETE FROM notifications WHERE stamp<?',(time.time()-86400*days,))

    def change(self,sql,args=()):
        with self.db.lock,self.db.db:
            if self.db.db.execute(sql,args).rowcount:
                self.revision+=1

    def mark(self,key=None,unread=False):
        self.change('UPDATE notifications SET unread=?'+(' WHERE id=?' if key else ''),
                    (int(unread),key) if key else (int(unread),))

    def delete(self,key=None):
        self.change('DELETE FROM notifications'+(' WHERE id=?' if key else ''),(key,) if key else ())

    def count(self):
        with self.db.lock:
            return self.db.db.execute('SELECT count(*) FROM notifications WHERE unread=1').fetchone()[0]

    def history(self,limit=0):
        with self.db.lock:
            rows=self.db.db.execute('SELECT data,unread FROM notifications ORDER BY stamp DESC LIMIT ?',(limit or -1,)).fetchall()
        return [dict(json.loads(data),unread=bool(unread)) for data,unread in rows]

    def post(self,event,name='',detail='',dest=None,path='',desktop=True):
        cfg=self.settings()
        title,option,level,page=EVENTS[event]
        if not cfg.get(option,True) or (cfg.get('important') and level not in ('error','warning') and event!='version'):
            return
        desktop=desktop and self.db.get('config',1,{}).get('notify',True) and not quiet(cfg)
        save=cfg.get('inapp',True)
        if not desktop and not save:
            return
        d=dest or {}
        stamp=time.time()
        note=dict(id=uid(),event=event,title=title,level=level,page=page,name=name,detail=str(detail)[:2000],
                  dest=d.get('id'),path=path or d.get('path',''),stamp=stamp)
        fingerprint=hashlib.sha256(json.dumps([event,name,note['path'],note['detail']]).encode()).hexdigest()
        ttl=600 if level=='error' else 300 if event in ('reports','update','review') else 15
        with self.db.lock,self.db.db:
            previous=self.db.db.execute('SELECT id FROM notifications WHERE fingerprint=? AND stamp>? LIMIT 1',
                                        (fingerprint,stamp-ttl)).fetchone()
            if previous or self.last.get(fingerprint,0)>stamp-ttl:
                return
            if len(self.last)>1000:
                self.last={k:v for k,v in self.last.items() if v>stamp-600}
            self.last[fingerprint]=stamp
            if save:
                self.db.db.execute('INSERT INTO notifications VALUES(?,?,1,?,?)',
                                   (note['id'],stamp,fingerprint,json.dumps(note)))
                self.revision+=1
        if desktop:
            self.desktop.put(note)
        return note

def grouped(notes):
    groups={}
    for note in notes:
        category=note['event']
        groups.setdefault(category,[]).append(note)
    for event,batch in groups.items():
        if len(batch)==1:
            yield batch[0]
            continue
        label={'sync':'synchronizations completed','download':'repositories downloaded','new':'repositories detected',
               'backup':'backups completed','failure':'synchronizations failed','update':'repository updates available'}
        yield dict(batch[-1],title=str(len(batch))+' '+label.get(event,'events · '+batch[-1]['title']),
                   name=', '.join(n['name'] for n in batch[:3] if n['name'])[:150],detail='',path='',dest=None,summary=True)

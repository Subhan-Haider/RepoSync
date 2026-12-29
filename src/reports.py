import csv,json,os
from pathlib import Path
import openpyxl
from core import uid,location

fields='name id url owner description path destinations branch default visibility language created updated hash last status backup count first size category tags imported fork license favorite archived'.split()

def safe(x):
    if isinstance(x,str) and (x.startswith("'") or x.lstrip().startswith(('=','+','-','@'))):
        return "'"+x
    return x

def unescape(x):
    # RepoSync exports prefix formula-like text and literal leading apostrophes.
    if x.startswith("'") and safe(x[1:])==x:
        return x[1:]
    return x

def export(db,root):
    root=Path(root)
    root.mkdir(parents=True,exist_ok=True)
    def write(name,fn):
        tmp=root/(uid()+Path(name).suffix)
        fn(tmp)
        tmp.replace(root/name)
    def table(name,rows):
        def output(p):
            with p.open('w',encoding='utf-8-sig',newline='') as f:
                csv.writer(f).writerows([safe(x) for x in row] for row in rows)
        write(name,output)
    data={k:db.rows(k) for k in ('repo','dest','base','backup')}
    backups={b['source'] for b in data['backup'] if not b.get('expired')}
    records=[]
    grouped={}
    for d in data['dest']:
        grouped.setdefault(d['repo'],[]).append(d)
    for r in data['repo']:
        ds=grouped.get(r['id'],[])
        for d in ds or [{}]:
            rec={**r,**d,'id':r['id'],'destinations':' | '.join(x['path'] for x in ds),
                 'count':len(ds),'backup':'Saved' if d.get('id') in backups else '',
                 'status':d.get('status','Available') if r['accounts'] or r.get('imported') else 'Unavailable'}
            records.append({k:rec.get(k,'') for k in fields})
    for name,obj in [('repositories',records),('backup-manifest',data)]:
        write(name+'.json',lambda p:p.write_text(json.dumps(obj,indent=2),encoding='utf8'))
    rows=[fields]+[list(x.values()) for x in records]
    table('repositories.csv',rows)
    book=openpyxl.Workbook(write_only=True)
    sheet=book.create_sheet('Repositories')
    sheet.freeze_panes='C2'
    for row in rows:
        sheet.append([safe(x) for x in row])
    write('repositories.xlsx',book.save)
    history=db.history(-1)
    for k in ('Sync','Backup'):
        table(k.lower()+'-history.csv',[['Time','Type','Repository','Status','Detail']]+[x for x in history if x[1]==k])
    write('README.txt',lambda p:p.write_text('RepoSync inventory. Size in KiB. One row per destination. Keep manifest private. Git bundles contain committed history only. Import CSV or XLSX to merge categories, tags and new paths for known IDs.'))

def read(path):
    if path.lower().endswith('.csv'):
        with open(path,encoding='utf-8-sig',newline='') as f:
            return list(csv.DictReader(f))
    book=openpyxl.load_workbook(path,read_only=True,data_only=True)
    try:
        rows=book.active.values
        keys=next(rows)
        return [dict(zip(keys,row)) for row in rows]
    finally:
        book.close()

def merge(db,path):
    from sync import target
    known={d['path'].lower() for d in db.rows('dest')}
    count=0
    for row in read(path):
        r=db.get('repo',int(row['id']))
        if not r:
            continue
        metadata={k:str(row.get(k) or '') for k in ('category','tags')}
        if list(row)==fields:
            metadata={k:unescape(value) for k,value in metadata.items()}
        r.update(metadata)
        db.save('repo',r)
        p=Path(row.get('path') or '.')
        if p.is_absolute() and str(p).lower() not in known and not p.exists():
            dest=target(r,p.parent.parent)
            if Path(dest['path'])==p:
                db.save('dest',dest)
                known.add(str(p).lower())
        count+=1
    return count

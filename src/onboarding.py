"""Apply explicit setup choices before starting workers and offer optional guidance."""
import json
from PySide6.QtWidgets import QDialog,QVBoxLayout,QStackedWidget,QHBoxLayout,QLabel,QPushButton
from workspace import Toggle, caption

def preferences(db, path):
    # Only the installing account receives setup choices. Other users opt in individually.
    choice={}
    if path.is_file():
        choice=json.loads(path.read_text(encoding='utf-8-sig'))
    cfg=db.get('config',1,dict(id=1))
    fresh=not db.rows('config') and not db.rows('account') and not db.rows('dest')
    if fresh:
        cfg.update(background=False,notify=False,interval=0,usb=False,reports=False)
    if choice:
        for field in ('startup','notify','background'):
            if type(choice.get(field)) is bool:
                cfg[field]=choice[field]
        if type(choice.get('sync')) is bool:
            cfg['interval']=(cfg.get('interval') or 900) if choice['sync'] else 0
    if fresh or choice:
        db.save('config',cfg)
    if fresh or type(choice.get('updates')) is bool:
        enabled=choice.get('updates') is True
        update=db.get('updates',1,dict(id=1))
        update.update(check=enabled,download=enabled,auto=enabled,idle=True)
        db.save('updates',update)
    if choice:
        path.unlink(missing_ok=True)
    return not db.get('welcome',1,{}).get('done')

class Guide(QDialog):
    def __init__(self,w):
        super().__init__(w)
        self.setWindowTitle('Welcome to Branchport')
        self.setMinimumWidth(540)
        layout=QVBoxLayout(self)
        layout.setContentsMargins(24,22,24,20)
        layout.setSpacing(14)
        indicator=caption('')
        layout.addWidget(indicator)
        pages=QStackedWidget()
        layout.addWidget(pages)
        def page(title,body,actions):
            from PySide6.QtWidgets import QWidget
            panel=QWidget()
            pages.addWidget(panel)
            box=QVBoxLayout(panel)
            box.setContentsMargins(0,0,0,0)
            box.setSpacing(12)
            box.addWidget(caption(title,'section'))
            text=QLabel(body)
            text.setWordWrap(True)
            box.addWidget(text)
            for name,action in actions:
                b=QPushButton(name)
                b.clicked.connect(lambda checked=False,fn=action:fn())
                box.addWidget(b)
            box.addStretch()
            return box
        page('Welcome to Branchport','Keep GitHub projects on your computer and external drives. Every step is optional. Changes take effect when you save them. Reopen this guide from Settings.',[])
        page('Connect GitHub','Approve access in your browser. You can also explore public projects without signing in.',[('Connect GitHub',w.connect_account)])
        def folder():
            path=w.pick()
            if path:
                w.default.setText(path)
                w.cfg['default']=path
                w.db.save('config',w.cfg)
                current.setText(path)
        box=page('Choose where projects go','Choose a default download folder. Automatic downloads have their own list of one or more destinations.',[('Choose download folder',folder),('Configure automatic downloads',w.configure_downloads)])
        current=caption(w.cfg.get('default') or 'Ask when downloading')
        current.setWordWrap(True)
        box.insertWidget(3,current)
        box=page('Synchronization and reports','Adjust the interval later in Synchronization. Reconnecting a configured drive can resume pending work.',[])
        def option(label,key,widget,default):
            flag=Toggle(label)
            flag.setChecked(bool(w.cfg.get(key,default)))
            def change(on):
                value=(w.cfg.get(key) or 900) if on and key=='interval' else (0 if key=='interval' else on)
                w.cfg[key]=value
                if key=='usb':w.cfg['arrival_enabled']=on
                w.db.save('config',w.cfg)
                if key=='interval':
                    widget.setValue(value)
                else:
                    widget.setChecked(value)
                w.worker.wake.set()
            flag.toggled.connect(change)
            box.insertWidget(box.count()-1,flag)
        option('Enable scheduled sync (default 15 minutes)','interval',w.interval,0)
        option('Sync when a configured USB drive connects','usb',w.usb,True)
        option('Refresh CSV, Excel and JSON reports','reports',w.flags['reports'],True)
        from inbox_ui import Preferences
        page('Background and updates','Choose what runs when you close the window and which notifications you receive.',[
            ('Background and startup',w.configure_background),
            ('Notifications',lambda:Preferences(w).exec()),('Software updates',w.updates.show)])
        row=QHBoxLayout()
        layout.addLayout(row)
        skip=QPushButton('Skip setup')
        row.addWidget(skip)
        skip.clicked.connect(self.reject)
        row.addStretch()
        back=QPushButton('Back')
        forward=QPushButton('Next')
        forward.setObjectName('primary')
        row.addWidget(back)
        row.addWidget(forward)
        def move(i):
            if i==pages.count():
                self.accept()
                return
            pages.setCurrentIndex(i)
            indicator.setText(f'GETTING STARTED     {i+1} / {pages.count()}')
            back.setEnabled(i>0)
            forward.setText('Finish' if i==pages.count()-1 else 'Next')
        back.clicked.connect(lambda:move(pages.currentIndex()-1))
        forward.clicked.connect(lambda:move(pages.currentIndex()+1))
        move(0)
        self.finished.connect(lambda _:w.db.save('welcome',dict(id=1,done=True)))

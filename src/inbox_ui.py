from datetime import datetime
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QHBoxLayout,QGridLayout,QPushButton,
    QTimeEdit,QSpinBox,QTableWidget,QTableWidgetItem,QHeaderView,QAbstractItemView,QLabel)
from PySide6.QtGui import QColor,QIcon,QPixmap,QPainter
from PySide6.QtCore import Qt,QTime,QTimer
from workspace import Toggle,caption,card,search
from library_view import FilterBox
from notifications import COLORS
from toasts import actions

BELL='M5 10a7 7 0 0 1 14 0v4l2 4H3l2-4z M10 21q2 2 4 0'

def control(layout,title,fn,primary=False):
    b=QPushButton(title)
    b.setAutoDefault(False)
    b.clicked.connect(lambda:fn())
    if primary:
        b.setObjectName('primary')
    layout.addWidget(b)
    return b

def line(layout):
    row=QHBoxLayout()
    layout.addLayout(row)
    return row

class Preferences(QDialog):
    def __init__(self,w):
        super().__init__(w)
        self.setWindowTitle('Notifications')
        self.setMinimumWidth(585)
        layout=QVBoxLayout(self)
        layout.setContentsMargins(18,16,18,16)
        cfg=w.worker.inbox.settings()
        cfg['desktop']=w.cfg.get('notify',True)
        self.flags={}
        for title,items in [
            ('Delivery',[('desktop','Desktop notifications'),('inapp','In-app notifications'),('sound','Sound'),
                         ('important','Important only'),('dnd','Do Not Disturb'),('quiet','Quiet hours')]),
            ('Events',[('new','New repositories'),('download','Downloads'),('update','Available updates'),
                       ('sync','Successful syncs'),('failure','Sync failures and conflicts'),('usb','Drive changes'),
                       ('backup','Completed backups'),('backup_error','Backup failures'),('storage','Storage warnings'),
                       ('version','Branchport releases'),('reports','Inventory exports'),('network','Network and retries'),
                       ('account','Account access')])]:
            panel=card(layout,title)
            grid=QGridLayout()
            grid.setHorizontalSpacing(20)
            grid.setVerticalSpacing(3)
            panel.addLayout(grid)
            for i,(key,label) in enumerate(items):
                flag=Toggle(label)
                flag.setChecked(cfg.get(key,key not in ('important','dnd','quiet')))
                grid.addWidget(flag,i//2,i%2)
                self.flags[key]=flag
            if title=='Delivery':
                row=line(panel)
                row.addWidget(caption('Silence desktop alerts from'))
                self.times={}
                for key,value in [('start','22:00'),('end','07:00')]:
                    if key=='end':
                        row.addWidget(caption('to'))
                    clock=QTimeEdit(QTime.fromString(cfg.get(key,value),'HH:mm'))
                    clock.setDisplayFormat('HH:mm')
                    clock.setEnabled(self.flags['quiet'].isChecked())
                    self.flags['quiet'].toggled.connect(clock.setEnabled)
                    self.times[key]=clock
                    row.addWidget(clock)
        row=line(layout)
        row.addWidget(caption('Keep history for','body'))
        self.days=QSpinBox()
        self.days.setRange(0,3650)
        self.days.setSpecialValueText('Forever')
        self.days.setSuffix(' days')
        self.days.setValue(cfg.get('days',90))
        row.addWidget(self.days)
        row.addStretch()
        control(row,'Cancel',self.reject)
        control(row,'Save changes',self.save,True)

    def save(self):
        w=self.parent()
        cfg={k:v.isChecked() for k,v in self.flags.items()}
        cfg.update({k:v.time().toString('HH:mm') for k,v in self.times.items()})
        if self.days.value() and self.days.value()<w.worker.inbox.settings().get('days',90) and not w.ask('Remove older notifications now?'):
            return
        w.cfg['notify']=cfg.pop('desktop')
        w.db.save('config',w.cfg)
        w.db.save('notifications_config',dict(cfg,id=1,days=self.days.value()))
        w.worker.inbox.prune()
        self.accept()

class Center(QDialog):
    def __init__(self,w):
        super().__init__(w)
        self.setWindowTitle('Notification center')
        self.inbox=w.worker.inbox
        self.resize(900,565)
        layout=QVBoxLayout(self)
        layout.setContentsMargins(18,16,18,16)
        layout.setSpacing(12)
        row=line(layout)
        self.title=caption('Notifications','section')
        row.addWidget(self.title)
        row.addStretch()
        control(row,'Mark all as read',self.mark_all)
        control(row,'Clear history',self.clear)
        control(row,'Settings',lambda:Preferences(w).exec())
        row=line(layout)
        self.search=search('Search repositories, folders and messages')
        row.addWidget(self.search,1)
        self.filter=FilterBox()
        self.filter.addItems(['Recent','All history','Unread','Read','Errors','Warnings','Success','Information'])
        row.addWidget(self.filter)
        self.table=QTableWidget(0,3)
        self.table.setHorizontalHeaderLabels(['Received','Notification','Repository or location'])
        self.table.setWordWrap(False)
        self.table.setTextElideMode(Qt.ElideMiddle)
        self.table.horizontalHeader().setDefaultAlignment(Qt.AlignLeft|Qt.AlignVCenter)
        self.table.setColumnWidth(0,166)
        self.table.setColumnWidth(1,265)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.verticalHeader().hide()
        self.table.verticalHeader().setDefaultSectionSize(46)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setShowGrid(False)
        layout.addWidget(self.table,1)
        self.details=caption('','body')
        self.details.setWordWrap(True)
        self.details.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.details.setMaximumHeight(72)
        layout.addWidget(self.details)
        row=line(layout)
        self.toggle=control(row,'Mark read',self.flip)
        self.remove=control(row,'Delete',self.delete)
        row.addStretch()
        self.open=control(row,'View details',self.activate)
        self.direct=control(row,'Open folder',self.open_selected,True)
        self.direct.setToolTip('Open the selected notification target  ·  Enter')
        self.search.textChanged.connect(self.reload)
        self.filter.currentIndexChanged.connect(self.reload)
        self.table.itemSelectionChanged.connect(self.selection)
        self.table.cellActivated.connect(lambda *_:self.open_selected())
        self.timer=QTimer(self)
        self.timer.timeout.connect(lambda:self.reload() if self.rev!=self.inbox.revision else None)
        self.timer.start(1000)
        self.reload()

    def selected(self):
        i=self.table.currentRow()
        return self.notes[i] if 0<=i<len(self.notes) else None

    def reload(self,*args):
        current=self.selected() if hasattr(self,'notes') else None
        self.rev=self.inbox.revision
        mode=self.filter.currentIndex()
        term=self.search.text().casefold().strip()
        self.notes=[]
        for note in self.inbox.history(50 if mode==0 and not term else 0):
            if mode in (2,3) and note['unread']!=(mode==2):
                continue
            if mode>=4 and note['level']!=['error','warning','success','info'][mode-4]:
                continue
            if any(term in note[k].casefold() for k in ['title','name','detail','path']):
                self.notes.append(note)
        self.title.setText(f'Notifications  ·  {self.inbox.count()} unread')
        self.table.blockSignals(True)
        self.table.setRowCount(0)
        self.table.setRowCount(len(self.notes))
        icons={}
        selected=0
        for row,n in enumerate(self.notes):
            if current and current['id']==n['id']:
                selected=row
            date=datetime.fromtimestamp(n['stamp']).strftime('%b %d, %Y  %H:%M')
            for col,value in enumerate([date,n['title'],n['name'] or n['path'] or n['detail']]):
                item=QTableWidgetItem(value)
                item.setToolTip(value)
                if col==1:
                    font=item.font()
                    font.setBold(n['unread'])
                    item.setFont(font)
                    colors=({'info':'#91BAFF','success':'#65D7AC','warning':'#FFC076','error':'#FF9191'}
                            if self.parent().cfg.get('dark') else COLORS)
                    level=n['level']
                    if level not in icons:
                        dot=QPixmap(16,16)
                        dot.fill(Qt.transparent)
                        painter=QPainter(dot)
                        painter.setRenderHint(QPainter.Antialiasing)
                        painter.setPen(Qt.NoPen)
                        painter.setBrush(QColor(colors[level]))
                        painter.drawEllipse(4,4,8,8)
                        painter.end()
                        icons[level]=QIcon(dot)
                    item.setIcon(icons[level])
                    item.setData(Qt.AccessibleTextRole,level+' '+value+(' unread' if n['unread'] else ' read'))
                self.table.setItem(row,col,item)
        if self.notes:
            self.table.setCurrentCell(selected,0)
        self.table.blockSignals(False)
        self.selection()

    def target(self,n):
        codes=dict(actions(n))
        if 'folder' in codes:
            return 'folder','Open folder'
        if 'repo' in codes:
            return 'repo','Open repository'
        if 'release' in codes:
            return 'release','View release'
        return 'open','Go to page'

    def open_selected(self):
        n=self.selected()
        if not n:
            return
        action,_=self.target(n)
        if action!='folder':
            self.accept()
        self.parent().notice_action(n,action)
        self.reload()

    def selection(self):
        n=self.selected()
        self.direct.setVisible(bool(n))
        if n:
            self.direct.setText(self.target(n)[1])
        for b in (self.toggle,self.remove,self.open):
            b.setEnabled(bool(n))
        self.toggle.setText('Mark read' if not n or n['unread'] else 'Mark unread')
        self.details.setText('\n'.join(filter(None,[n['name'],n['path'],n['detail'] or ('' if n['path'] else n['title'])])) if n else
                             'Select a notification for details.' if self.notes else 'No notifications here.')

    def flip(self):
        n=self.selected()
        self.inbox.mark(n['id'],not n['unread'])
        self.reload()

    def delete(self):
        self.inbox.delete(self.selected()['id'])
        self.reload()

    def clear(self):
        if self.parent().ask('Permanently delete all saved notifications?'):
            self.inbox.delete()
            self.reload()

    def mark_all(self):
        self.inbox.mark()
        self.reload()

    def activate(self):
        n=self.selected()
        if n:
            self.accept()
            self.parent().notice_action(n,'details')

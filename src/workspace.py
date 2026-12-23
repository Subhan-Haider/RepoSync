"""Shared desktop workspace components and dashboard summaries."""
from collections import Counter
from datetime import datetime
from PySide6.QtCore import Qt, QRect, QSize
from PySide6.QtGui import QPainter,QColor,QFontMetrics
from PySide6.QtWidgets import (QSizePolicy,QFrame,QLabel,QVBoxLayout,QHBoxLayout,QGridLayout,
    QMenu,QPushButton,QStyledItemDelegate,QStyle,QWidget,QLineEdit,QProgressBar,QCheckBox)
from library_view import PATHS, COLORS, SEARCH, icon, size_text

def caption(text,kind='muted'):
    widget=QLabel(text)
    widget.setTextFormat(Qt.PlainText)
    widget.setObjectName(kind)
    return widget

def card(parent,title='',symbol=None):
    frame=QFrame()
    frame.setObjectName('card')
    parent.addWidget(frame)
    layout=QVBoxLayout(frame)
    layout.setContentsMargins(14,12,14,12)
    layout.setSpacing(9)
    if title:
        line=QHBoxLayout()
        if symbol is not None:
            mark=QLabel()
            mark.setPixmap(icon(PATHS[symbol],'#4778DB').pixmap(18,18))
            line.addWidget(mark)
        line.addWidget(caption(title,'section'))
        line.addStretch()
        layout.addLayout(line)
    return layout

def menu_button(title,actions):
    button=QPushButton(title)
    button.setCursor(Qt.PointingHandCursor)
    menu=QMenu(button)
    for name,fn in actions:
        menu.addAction(name,fn)
    button.setMenu(menu)
    return button

def search(placeholder):
    field=QLineEdit()
    field.setPlaceholderText(placeholder)
    field.setClearButtonEnabled(True)
    field.setFixedHeight(36)
    field.addAction(icon(SEARCH),QLineEdit.LeadingPosition)
    return field

def bind(table,*rules):
    def update():
        n=len(table.ids())
        for widget,count in rules:
            widget.setEnabled(n==count if count else n>0)
    table.itemSelectionChanged.connect(update)
    update()

class Toggle(QCheckBox):
    def __init__(self,text):
        super().__init__(text)
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumHeight(26)
        self.setMinimumWidth(self.fontMetrics().horizontalAdvance(text)+58)

    def hitButton(self,pos):
        return self.rect().contains(pos)

    def paintEvent(self,event):
        p=QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        if not self.isEnabled():p.setOpacity(.48)
        x,y=self.width()-37,self.height()//2
        p.setPen(self.palette().text().color())
        p.drawText(QRect(0,0,x-6,self.height()),Qt.AlignVCenter|Qt.AlignLeft,self.text())
        p.setPen(QColor('#4778DB') if self.hasFocus() else Qt.NoPen)
        p.setBrush(QColor('#4778DB') if self.isChecked() else QColor('#677487' if self.palette().window().color().lightness()<130 else '#a8b3c3'))
        p.drawRoundedRect(x,y-10,35,20,10,10)
        p.setPen(Qt.NoPen)
        p.setBrush(Qt.white)
        p.drawEllipse(x+(17 if self.isChecked() else 3),y-7,14,14)
        p.end()

class LanguageBar(QWidget):
    def __init__(self):
        super().__init__()
        self.parts=[]
        self.setFixedHeight(10)

    def paintEvent(self,event):
        painter=QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        total=sum(n for _,n in self.parts)
        x=0
        for name,n in self.parts:
            width=self.width()*n/total
            painter.setBrush(QColor(COLORS.get(name,'#a6b2c4')))
            painter.setPen(Qt.NoPen)
            painter.drawRoundedRect(int(x),0,max(1,int(width)-2),10,3,3)
            x+=width
        painter.end()

class Dashboard:
    def __init__(self,v,row,button,nav):
        tiles=QHBoxLayout()
        tiles.setSpacing(10)
        v.addLayout(tiles)
        self.tiles=[]
        for name,page in [('Repositories',1),('Downloaded',4),('Connected drives',5),('Backup storage',6)]:
            tile=QPushButton()
            tile.setObjectName('summaryTile')
            tile.setCursor(Qt.PointingHandCursor)
            tile.setToolTip('Open '+nav.item(page).text())
            tile.clicked.connect(lambda checked=False,index=page:nav.setCurrentRow(index))
            tile.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Fixed)
            tiles.addWidget(tile,1)
            c=QVBoxLayout(tile)
            c.setContentsMargins(14,11,14,11)
            c.setSpacing(3)
            mark=QLabel()
            mark.setObjectName('summaryIcon')
            mark.setAlignment(Qt.AlignCenter)
            mark.setFixedSize(28,28)
            mark.setPixmap(icon(PATHS[page],'#5485DE').pixmap(17,17))
            row(c,caption(name,'summaryTitle'),None,mark)
            value=caption('0','summaryValue')
            detail=caption('','summaryDetail')
            c.addWidget(value)
            c.addWidget(detail)
            for child in tile.findChildren(QLabel):
                child.setAttribute(Qt.WA_TransparentForMouseEvents)
            tile.setFixedHeight(c.sizeHint().height()+4)
            tile.setAccessibleName(name)
            self.tiles.append((value,detail))
        panels=QHBoxLayout()
        panels.setSpacing(12)
        v.addLayout(panels)
        left=card(panels)
        left.setSpacing(7)
        row(left,caption('Sync status','section'),None,button('Manage',lambda:nav.setCurrentRow(3)))
        self.state=caption('','body')
        left.addWidget(self.state)
        self.health=QProgressBar()
        self.health.setFixedHeight(8)
        self.health.setTextVisible(False)
        left.addWidget(self.health)
        self.stats=caption('')
        self.storage=caption('')
        left.addWidget(self.stats)
        left.addWidget(self.storage)
        right=card(panels)
        self.total=caption('')
        self.explore=button('Explore public repositories',lambda:nav.setCurrentRow(2))
        row(right,caption('Languages','section'),None,self.total)
        self.bar=LanguageBar()
        right.addWidget(self.bar)
        legend=QGridLayout()
        legend.setHorizontalSpacing(16)
        legend.setVerticalSpacing(8)
        right.addLayout(legend)
        right.addWidget(self.explore)
        self.legend=[]
        for i in range(6):
            item=caption('','body')
            item.setTextFormat(Qt.RichText)
            legend.addWidget(item,i//2,i%2)
            self.legend.append(item)
        panels.setStretch(0,1)
        panels.setStretch(1,1)

    def render(self,repos,copies,backups,drives):
        from html import escape
        downloaded=[d for d in copies if d.get('first')]
        distinct=len({d['repo'] for d in downloaded})
        private=sum(r['visibility']=='private' for r in repos.values())
        public=sum(r['visibility']=='public' for r in repos.values())
        values=[(len(repos),f'{private} private   ·   {public} public'),
                (distinct,f'{len(copies)} destinations'),
                (len(drives),f"{len(set(d['volume'] for d in copies)-drives.keys())} offline with copies"),
                (size_text(sum(b['size'] for b in backups)/1024),f'{len(backups)} saved versions')]
        for (value,sub),(number,detail) in zip(self.tiles,values):
            value.setText(str(number))
            sub.setText(detail)
            value.parentWidget().setAccessibleDescription(f"{number}, {detail}")
        synced=[d for d in copies if d['status']=='Synced']
        bad={d['repo'] for d in copies if d['status'] in ('Review','Offline','Error')}
        self.state.setText(f'{len(synced)} of {len(copies)} copies up to date' if copies else 'Download a repository to start syncing.')
        self.health.setRange(0,max(1,len(copies)))
        self.health.setValue(len(synced))
        self.stats.setText(f"{len(downloaded)} downloaded    ·    {len(copies)-len(downloaded)} pending    ·    {len(bad)} need attention")
        self.storage.setText('Estimated local storage    '+size_text(sum(repos[d['repo']]['size'] for d in downloaded)))
        counts=Counter(r['language'] or 'Unspecified' for r in repos.values())
        parts=counts.most_common(5)
        if len(counts)>5:
            parts.append(('Other',len(repos)-sum(n for _,n in parts)))
        self.total.setText(f'{len(repos):,} repositories' if counts else 'No repositories yet')
        self.explore.setVisible(not parts)
        self.bar.setVisible(bool(parts))
        self.bar.parts=parts
        self.bar.update()
        for i,item in enumerate(self.legend):
            if i>=len(parts):
                item.clear()
                continue
            name,n=parts[i]
            color=COLORS.get(name,'#a6b2c4')
            item.setText(f'<span style="color:{color}">●</span>&nbsp; {escape(name)} &nbsp;<span style="color:#8491a4">{n}</span>')

class Cells(QStyledItemDelegate):
    def paint(self,p,o,index):
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        box=o.rect
        p.setClipRect(box)
        dark=o.palette.base().color().lightness()<130
        selected=bool(o.state & QStyle.State_Selected)
        if selected or o.state & QStyle.State_MouseOver:
            p.fillRect(box,QColor(('#253857' if dark else '#eaf0fd') if selected else ('#222939' if dark else '#f7f9fc')))
        p.setPen(QColor('#2b3348' if dark else '#edf0f3'))
        p.drawLine(box.bottomLeft(),box.bottomRight())
        value=str(index.data() or '—')
        heading=index.model().headerData(index.column(),Qt.Horizontal)
        x=box.left()+11
        y=box.center().y()
        ink=o.palette.text().color()
        muted=QColor('#a0adc7' if dark else '#687384')
        font=o.font
        font.setPixelSize(13)
        def line(text,cy,color=ink,bold=False,size=13):
            font.setBold(bold)
            font.setPixelSize(size)
            p.setFont(font)
            p.setPen(color)
            rect=QRect(x,cy-10,max(0,box.right()-x-6),20)
            p.drawText(rect,Qt.AlignVCenter|Qt.AlignLeft,QFontMetrics(font).elidedText(text,Qt.ElideRight,rect.width()))
        if heading in ('Time','Updated','Created','First download','Last success','Last refresh'):
            try:
                value=datetime.fromisoformat(value).astimezone().strftime('%b %d, %Y' if heading=='Updated' else '%b %d, %Y  ·  %H:%M')
            except ValueError:
                pass
            line(value,y,muted)
        elif heading in ('Result','State','Access') and len(value)<21:
            color='#8290a5'
            if value in ('OK','Synced','Online','Connected','Saved'):color='#25aa81'
            if value in ('Review','Error','Failed','Offline','Reconnect'):color='#df8051'
            if value in ('Running','New','Update available'):color='#4778db'
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(color))
            p.drawEllipse(x,y-4,8,8)
            x+=15
            line(value,y)
        elif heading=='Repository' and value.count('/')==1 and box.height()>=46:
            owner,name=value.split('/',1)
            line(name,y-8,ink,True)
            line(owner,y+9,muted,False,11)
        elif heading=='Language' and value!='—':
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(COLORS.get(value,'#8290a5')))
            p.drawEllipse(x,y-4,9,9)
            x+=16
            line(value,y)
        else:
            if heading=='Stars' and value.isdigit():value=f'{int(value):,}'
            line(value,y,muted if heading in ('Details','Path','Folder','Volume ID','Bundle','Description') else ink,heading in ('Mount','GitHub account'))
        p.restore()

def configure(table,headers):
    table.setItemDelegate(Cells(table))
    table.setMouseTracking(True)
    table.horizontalHeader().setMinimumHeight(36)
    table.verticalHeader().setDefaultSectionSize(50 if headers.startswith('Repository|') else 42)
    first=headers.split('|')[0]
    table.empty={
        'Time':'No activity yet. Completed tasks will appear here.',
        'Mount':'No local drives detected.',
        'Backup root':'Choose a folder for your backups.',
        'GitHub account':'Connect GitHub to load your repositories.'
    }.get(first,'')
    if first=='Repository':
        table.empty=('Search GitHub to discover public repositories.' if 'Stars' in headers else
                     'Your saved versions will appear here.' if 'Bundle' in headers else
                     'Download a repository to manage its local copies.')
    widths={'Time':175,'Task':108,'Repository':195,'Result':104,'State':132,'Branch':100,
            'Last success':175,'First download':175,'Details':118,'Mount':120,'Free GiB':115,
            'Copies':90,'Created':175,'MiB':88,'GitHub account':205,'Profile name':168,'Last refresh':180,
            'Stars':90,'Language':112,'Source':88,'Updated':117}
    for i,heading in enumerate(headers.split('|')[:-1]):
        table.setColumnWidth(i,widths.get(heading,145))

    table.setColumnWidth(len(headers.split('|'))-1,90)
    symbol={'Time':8,'Mount':5,'Backup root':4,'GitHub account':9}.get(first,2 if 'Stars' in headers else 6 if 'Bundle' in headers else 4)
    table.empty_icon=icon(PATHS[symbol],'#8491a4')


class Navigation(QStyledItemDelegate):
    sections={0:'WORKSPACE',3:'SYNC & STORAGE',7:'MANAGEMENT'}

    def sizeHint(self,option,index):
        return QSize(174,36+(32 if index.row() in self.sections else 0))

    def paint(self,p,o,index):
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        rect=o.rect.adjusted(0,1,-1,-1)
        dark=o.palette.window().color().lightness()<130
        muted=QColor('#ADB9CB' if dark else '#627084')
        selected=bool(o.state & QStyle.State_Selected)
        font=o.font
        if index.row() in self.sections:
            font.setPixelSize(10)
            font.setWeight(font.Weight.DemiBold)
            font.setLetterSpacing(font.SpacingType.AbsoluteSpacing,1)
            p.setFont(font)
            p.setPen(muted)
            p.drawText(rect.adjusted(11,3,0,-34),Qt.AlignVCenter,self.sections[index.row()])
            rect.adjust(0,32,0,0)
        active=QColor('#ACCAFF' if dark else '#2858B3')
        p.setPen(Qt.NoPen)
        if selected or o.state & QStyle.State_MouseOver:
            p.setBrush(QColor(('#263B5D' if dark else '#E5EDFD') if selected else ('#272D36' if dark else '#EDF0F5')))
            p.drawRoundedRect(rect,6,6)
        if selected:
            p.setBrush(QColor('#699AFF' if dark else '#4778DB'))
            p.drawRoundedRect(rect.left()+2,rect.center().y()-8,3,17,1.5,1.5)
        if o.state & QStyle.State_HasFocus and self.parent().hasFocus():
            p.setBrush(Qt.NoBrush)
            p.setPen(active)
            p.drawRoundedRect(rect.adjusted(1,1,-1,-1),5,5)
        index.data(Qt.DecorationRole).paint(p,QRect(rect.left()+12,rect.center().y()-8,17,17))
        font.setPixelSize(13)
        font.setLetterSpacing(font.SpacingType.AbsoluteSpacing,0)
        font.setWeight(font.Weight.DemiBold if selected else font.Weight.Medium)
        p.setFont(font)
        p.setPen(active if selected else o.palette.text().color())
        p.drawText(rect.adjusted(39,0,-2,0),Qt.AlignVCenter,index.data())
        p.restore()

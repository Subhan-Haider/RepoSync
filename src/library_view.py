"""Repository table presentation. Keep raw item values for sorting and exports."""
from datetime import datetime
from PySide6.QtCore import Qt,QRect,QSize
from PySide6.QtGui import QColor,QIcon,QPixmap,QPainter,QPen,QFontMetrics
from PySide6.QtWidgets import QStyledItemDelegate,QStyle,QHeaderView,QMenu,QAbstractItemView,QComboBox
from PySide6.QtSvg import QSvgRenderer

PATHS=[
'M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z',
'M5 19V5q0-2 2-2h12v14H7a2 2 0 0 0 0 4h12v-4 M9 7h6',
'M4 10a8 8 0 0 1 15-2l1 2m0-6v6h-6 M20 14a8 8 0 0 1-15 2l-1-2m0 6v-6h6',
'M3 7q0-2 2-2h5l2 3h7q2 0 2 2v7q0 2-2 2H5q-2 0-2-2z',
'M3 14l3-10h12l3 10v5H3z M3 14h18M16 16.5h1',
'M4 12a8 8 0 1 0 2-5L3 10m0-6v6h6 M12 7v5l3 2',
'M5 3h10l4 4v14H5z M9 16v-3m3 3V9m3 7v-5',
'M2 12h5l3-8 4 16 3-8h5',
'M4 6h5m4 0h7M4 12h10m4 0h2M4 18h3m4 0h9 M9 6a2 2 0 1 0 4 0a2 2 0 1 0-4 0 M14 12a2 2 0 1 0 4 0a2 2 0 1 0-4 0 M7 18a2 2 0 1 0 4 0a2 2 0 1 0-4 0',
'M12 3a9 9 0 1 0 0 18a9 9 0 1 0 0-18 M15.5 8.5l-2 5-5 2 2-5z']
PATHS.insert(2,PATHS.pop())
SEARCH='M10 3a7 7 0 1 0 0 14a7 7 0 1 0 0-14 M15 15l6 6'
DOWNLOAD='M12 3v12m-5-5 5 5 5-5 M4 15v5h16v-5'
REFRESH=PATHS[3]

def icon(path,color='#687689'):
    svg=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path d="{path}" fill="none" stroke="{color}" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round"/></svg>'
    image=QPixmap(48,48)
    image.fill(Qt.transparent)
    painter=QPainter(image)
    QSvgRenderer(svg.encode()).render(painter)
    painter.end()
    return QIcon(image)

COLORS={'Python':'#3776ab','JavaScript':'#dfbb26','TypeScript':'#3178c6','HTML':'#e34c26',
        'CSS':'#7652aa','Rust':'#ba7956','C++':'#e85688','C#':'#288b32','Java':'#b07219',
        'Kotlin':'#a16aff','Go':'#00a8c6','Swift':'#f05138','Dart':'#00b4ab','Ruby':'#b72b22',
        'PHP':'#777bb4','Shell':'#78ac49','Roff':'#dfa333','C':'#6f7781'}

def size_text(value):
    n=float(value)
    for unit in ('KB','MB','GB','TB'):
        if n<1024 or unit=='TB':
            return (f'{n:.1f}'.removesuffix('.0')+' '+unit)
        n/=1024

class RepositoryCells(QStyledItemDelegate):
    def paint(self,p,o,index):
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        r=o.rect
        p.setClipRect(r)
        dark=o.palette.base().color().lightness()<130
        selected=bool(o.state & QStyle.State_Selected)
        muted=QColor('#a0adc7' if dark else '#687384')
        ink=o.palette.text().color()
        border=QColor('#2b3348' if dark else '#edf0f3')
        if selected:
            p.fillRect(r,QColor('#243959' if dark else '#eff5ff'))
        elif o.state & QStyle.State_MouseOver:
            p.fillRect(r,QColor('#202a3d' if dark else '#f8faff'))
        p.setPen(border)
        p.drawLine(r.bottomLeft(),r.bottomRight())
        col=index.column()
        text=index.data() or ''
        x,y=r.x()+12,r.center().y()
        def write(value,left,cy,sz=13,bold=False,color=ink):
            font=o.font
            font.setPixelSize(sz)
            font.setBold(bold)
            p.setFont(font)
            p.setPen(color)
            box=QRect(left,cy-11,max(0,r.right()-left-6),22)
            p.drawText(box,Qt.AlignVCenter|Qt.AlignLeft,QFontMetrics(font).elidedText(value,Qt.ElideRight,box.width()))
        if col==0:
            box=QRect(x+1,y-7,15,15)
            p.setPen(QPen(QColor('#4778db' if selected else '#a3afbf'),1))
            p.setBrush(QColor('#4778db') if selected else Qt.NoBrush)
            p.drawRoundedRect(box,4,4)
            if selected:
                p.setPen(QPen(Qt.white,2))
                p.drawLine(x+4,y,x+7,y+3)
                p.drawLine(x+7,y+3,x+13,y-3)
            owner,_,name=text.partition('/')
            source=index.siblingAtColumn(10).data()
            if source!='original':
                owner+='  ·  '+source.capitalize()
            if index.siblingAtColumn(11).data()=='Yes':
                name='★  '+name
            write(name,x+30,y-8,13,True)
            write(owner,x+30,y+10,11,False,muted)
        elif col==1:
            public=text=='public'
            width=94 if text=='Unavailable' else 65
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(('#153b37' if dark else '#eaf7f1') if public else ('#30394d' if dark else '#f1f3f6')))
            p.drawRoundedRect(QRect(x,y-10,width,21),10,10)
            write(text.capitalize(),x+10,y,12,False,QColor('#299f7a' if dark else '#187354') if public else muted)
        elif col==2 and text:
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(COLORS.get(text,'#9da9b9')))
            p.drawEllipse(x,y-4,9,9)
            write(text,x+16,y)
        else:
            if col==4:
                text=size_text(text)
            if col==5:
                try:
                    text=datetime.fromisoformat(text).astimezone().strftime('%b %d, %Y').replace(' 0',' ')
                except ValueError:
                    pass
            write(text or '-',x,y,13,False,muted if col in (3,4,5) else ink)
        p.restore()

class FilterBox(QComboBox):
    def paintEvent(self,event):
        super().paintEvent(event)
        p=QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(self.palette().text().color() if self.isEnabled() else self.palette().placeholderText().color(),1.5))
        x,y=self.width()-15,self.height()//2
        p.drawLine(x-4,y-2,x,y+2)
        p.drawLine(x,y+2,x+4,y-2)
        p.end()

def configure(table):
    table.setItemDelegate(RepositoryCells(table))
    table.verticalHeader().setDefaultSectionSize(54)
    table.setSelectionMode(QAbstractItemView.MultiSelection)
    table.setMouseTracking(True)
    table.setHorizontalScrollMode(QAbstractItemView.ScrollPerPixel)
    header=table.horizontalHeader()
    header.setStretchLastSection(False)
    header.setMinimumHeight(38)
    header.setMinimumSectionSize(70)
    header.setSectionResizeMode(0,QHeaderView.Stretch)
    header.moveSection(6,3)
    for j,width in enumerate([280,112,120,76,88,123,85,140,150,340,140,100,110]):
        if j:
            table.setColumnWidth(j,width)
        table.setColumnHidden(j,j>=7)
    table.horizontalHeaderItem(0).setText('Repository')
    table.horizontalHeaderItem(4).setText('Size')
    table.horizontalHeaderItem(6).setText('Branch')

def columns_menu(table,parent):
    menu=QMenu('Columns',parent)
    for j in range(1,table.columnCount()):
        action=menu.addAction(table.horizontalHeaderItem(j).text())
        action.setCheckable(True)
        action.setChecked(not table.isColumnHidden(j))
        action.toggled.connect(lambda on,col=j:table.setColumnHidden(col,not on))
    return menu

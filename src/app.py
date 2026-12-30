from desktop_ui import DesktopUI
from inbox_ui import Preferences
import design
import update_ui,github,onboarding,recovery
import background
from background_ui import BackgroundSettings
from auto_settings import DownloadSettings,TITLE
import automatic
import sys,os,difflib,shutil,webbrowser
from platform_paths import library_root,open_folder,launch_tool
if os.name=='nt':
    import winreg
from PySide6.QtWidgets import *
from PySide6.QtGui import *
from PySide6.QtCore import *
from worker import Worker
from sync import *
import backup
import library_view as library
import workspace as ui
from connect import Connect
from sidebar_profile import ProfileButton
import vault
from explorer import Explorer, GROUPS
from datetime import timedelta

def label(text,kind=''):
    l=QLabel(text)
    l.setTextFormat(Qt.PlainText)
    l.setObjectName(kind)
    return l

def button(text,fn,primary=False):
    b=QPushButton(text)
    b.setCursor(Qt.PointingHandCursor)
    b.clicked.connect(lambda:fn())
    if primary:
        b.setObjectName('primary')
    return b

def row(parent,*widgets):
    h=QHBoxLayout()
    parent.addLayout(h)
    for w in widgets:
        if w is None:h.addStretch()
        else:h.addWidget(w)
    return h

class Number(QTableWidgetItem):
    def __lt__(self,other):
        return float(self.text())<float(other.text())

class Grid(QTableWidget):
    def __init__(self,headers):
        super().__init__(0,len(headers))
        self.setHorizontalHeaderLabels(headers)
        self.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.verticalHeader().hide()
        self.verticalHeader().setDefaultSectionSize(34)
        self.horizontalHeader().setStretchLastSection(True)
        self.horizontalHeader().setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        self.setSortingEnabled(True)
        self.sortItems(0)
        self.setShowGrid(False)
        self.setAlternatingRowColors(False)
        self.setWordWrap(False)
        for j in range(len(headers)):
            self.setColumnWidth(j,220 if j==0 else 145)
    def paintEvent(self,event):
        super().paintEvent(event)
        if getattr(self,'loading',False) and not self.rowCount():
            design.skeleton(self.viewport())
            return
        if getattr(self,'empty','') and (not self.rowCount() or getattr(self,'no_matches',False)):
            p=QPainter(self.viewport())
            p.setPen(self.palette().placeholderText().color())
            rect=self.viewport().rect()
            if rect.height()>115 and hasattr(self,'empty_icon'):
                self.empty_icon.paint(p,rect.center().x()-14,rect.center().y()-33,28,28)
                rect.translate(0,17)
            p.drawText(rect,Qt.AlignCenter,self.empty)
            p.end()

    def ids(self):
        return [self.item(i.row(),0).data(Qt.UserRole) for i in self.selectionModel().selectedRows() if not self.isRowHidden(i.row())]
    def fill(self,rows):
        if rows==getattr(self,'last_rows',None):
            return
        self.last_rows=rows
        chosen=set(self.ids())
        self.setSortingEnabled(False)
        self.clearSelection()
        self.setRowCount(len(rows))
        for i,(key,*values) in enumerate(rows):
            for j,v in enumerate(values):
                item=(Number if type(v) in (int,float) else QTableWidgetItem)(str(v))
                item.setToolTip(str(v))
                item.setData(Qt.UserRole,key)
                if v in ('Synced','OK','Online','Saved'):item.setForeground(QColor('#168466'))
                if v in ('Error','Review','Failed','Offline','Unavailable'):item.setForeground(QColor('#BA5928'))
                self.setItem(i,j,item)
                if key in chosen:item.setSelected(True)
        self.setSortingEnabled(True)

class Window(QMainWindow,Explorer,DesktopUI):
    def __init__(self,db):
        super().__init__()
        self.db=db
        self.cfg=db.get('config',1,{'id':1})
        self.worker=Worker(db)
        self.updates=update_ui.Manager(self)
        self.worker.changed.connect(self.render)
        self.worker.progress.connect(self.progress)
        self.worker.message.connect(self.show_text)
        self.worker.finished.connect(QApplication.quit)
        self.setWindowTitle('RepoSync   /   Repository manager')
        self.resize(1330,830)
        self.setMinimumSize(760,500)
        self.resize(self.size().boundedTo(self.screen().availableGeometry().size()-QSize(20,50)))
        pix=QPixmap(64,64)
        pix.fill(Qt.transparent)
        painter=QPainter(pix)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setBrush(QColor('#4778DB'))
        painter.setPen(Qt.NoPen)
        painter.drawRoundedRect(2,2,60,60,15,15)
        painter.setPen(QPen(Qt.white,4))
        painter.drawLine(22,16,22,48)
        painter.drawLine(22,37,43,22)
        for x,y in [(22,16),(22,48),(43,22)]:painter.drawEllipse(QPoint(x,y),5,5)
        painter.end()
        self.setWindowIcon(QIcon(pix))
        self.tray=QSystemTrayIcon(self.windowIcon(),self)
        self.menu=QMenu()
        self.guard=None
        self.tray_state=''
        self.menu.addAction('Open Application',self.reveal)
        self.menu.addSeparator()
        self.menu.addAction('Sync All Repositories',self.all)
        self.menu.addAction('Check for New Repositories',self.check_new)
        self.pause_action=self.menu.addAction('Pause Automatic Sync',self.pause)
        self.resume_action=self.menu.addAction('Resume Automatic Sync',self.pause)
        self.menu.addSeparator()
        self.menu.addAction('View Active Downloads',self.view_jobs)
        self.menu.addAction('View Notifications',self.view_notifications)
        self.menu.addAction('Settings',lambda:self.open_page(9))
        self.menu.addSeparator()
        self.menu.addAction('Exit Application',self.quit)
        self.menu.aboutToShow.connect(self.tray_update)
        self.tray_timer=QTimer(self)
        self.tray_timer.timeout.connect(self.tray_update)
        self.tray_timer.start(1500)
        self.tray.setContextMenu(self.menu)
        self.tray.activated.connect(lambda reason:self.reveal() if reason==QSystemTrayIcon.Trigger else None)
        self.tray.show()

        root=QWidget()
        scroll=QScrollArea()
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setWidgetResizable(True)
        scroll.setWidget(root)
        self.setCentralWidget(scroll)
        layout=QHBoxLayout(root)
        layout.setContentsMargins(0,0,0,0)
        self.sidebar=sidebar=QFrame()
        sidebar.setObjectName('rail')
        sidebar.setFixedWidth(216)
        sidebar.setVisible(not self.cfg.get("collapsed",False))
        layout.addWidget(sidebar)
        rail=QVBoxLayout(sidebar)
        rail.setContentsMargins(12,18,12,14)
        rail.setSpacing(6)
        mark=QLabel()
        mark.setPixmap(pix.scaled(34,34,Qt.KeepAspectRatio,Qt.SmoothTransformation))
        row(rail,mark,label('RepoSync','brand'),None)
        rail.addSpacing(10)
        quick=button('Quick search',self.palette_search)
        quick.setObjectName('railSearch')
        quick.setToolTip('Quick search  ·  Ctrl+K')
        quick.setAccessibleName('Quick search, Control K')
        quick.setIcon(library.icon(library.SEARCH))
        rail.addWidget(quick)
        shortcut=label('Ctrl+K','railKey')
        shortcut.setAttribute(Qt.WA_TransparentForMouseEvents)
        shortcut_layout=QHBoxLayout(quick)
        shortcut_layout.setContentsMargins(0,0,8,0)
        shortcut_layout.addStretch()
        shortcut_layout.addWidget(shortcut,0,Qt.AlignVCenter)
        self.nav=QListWidget()
        self.nav.setObjectName('railNav')
        names=['Dashboard','Repositories','Synchronization','Destinations','USB & drives','Backup & recovery','Reports & exports','Activity history','Settings']
        names.insert(2,'Explore GitHub')
        self.nav.addItems(names)
        self.nav.setItemDelegate(ui.Navigation(self.nav))
        self.nav.setMouseTracking(True)
        self.nav.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.nav.setAccessibleName('Workspace pages')
        self.nav.setIconSize(QSize(17,17))
        self.nav.setFrameShape(QFrame.NoFrame)
        self.nav.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.nav.setMinimumHeight(210)
        rail.addWidget(self.nav,1)

        publishing=button('Publishing center',self.publish_center)
        publishing.setIcon(library.icon('M12 16V3m-6 6 6-6 6 6M4 15v5h16v-5'))
        publishing.setToolTip('Review and publish branch commits  ·  Ctrl+Shift+P')
        publishing.setObjectName('railTool')
        rail.addWidget(publishing)
        rail.addSpacing(8)
        divider=QFrame()
        divider.setObjectName('railDivider')
        divider.setFixedHeight(1)
        rail.addWidget(divider)
        self.account=ProfileButton(self)
        self.account.clicked.connect(lambda: webbrowser.open('https://github.com/'+self.account.account_id))

        self.sign_in=button('Connect GitHub',self.connect_account,True)
        self.sign_out=button('Log out',lambda:self.disconnect(self.account.account_id))
        self.sign_out.setText('')
        self.sign_out.setObjectName('railExit')
        self.sign_out.setAccessibleName('Log out')
        self.sign_out.setToolTip('Log out of GitHub')
        self.sign_out.setFixedSize(30,30)
        footer=row(rail,self.account,self.sign_out)
        footer.setStretch(0,1)
        footer.setSpacing(2)
        rail.addWidget(self.sign_in)


        body=QVBoxLayout()
        body.setContentsMargins(20,17,20,12)
        body.setSpacing(12)
        layout.addLayout(body,1)
        self.title=label('Dashboard','heading')
        self.pauser=button('Pause',self.pause)
        self.sync_all=button('Sync all',self.all,True)
        self.library_count=label('','muted')
        self.import_button=button('+  Import Repository',self.import_url)
        self.download_button=button('Download',self.download,True)
        self.download_button.setIcon(library.icon(library.DOWNLOAD,'white'))
        collapse=button('',self.toggle_sidebar)
        collapse.setIcon(library.icon('M3 4h18v16H3z M9 4v16'))
        collapse.setAccessibleName('Toggle navigation')
        collapse.setToolTip('Toggle navigation  ·  Ctrl+B')
        header=row(body,collapse,self.title,self.library_count,None,self.pauser,self.sync_all,self.import_button,self.download_button)
        self.stack=QStackedWidget()
        self.stack.setMinimumSize(806,478)
        body.addWidget(self.stack,1)
        self.status=label('Ready','muted')
        self.bar=QProgressBar()
        self.bar.setFixedSize(144,5)
        self.bar.hide()
        self.bar.setTextVisible(False)
        row(body,self.status,None,self.bar)
        self.nav.currentRowChanged.connect(lambda i:(self.stack.setCurrentIndex(i),self.title.setText(names[i])))
        self.build()
        self.build_explorer(row,button,label)
        self.page_buttons={
            4:button('+  Add destination',lambda:self.nav.setCurrentRow(1),True),
            6:button('Back up all',self.backup_all,True),
            7:button('Generate reports',lambda:self.worker.add('Export',str(self.db.root/'Reports')),True),
            9:button('Save settings',self.save,True)}
        for action in self.page_buttons.values():header.addWidget(action)
        self.setup_desktop(header)
        self.theme_mode.currentIndexChanged.connect(self.change_theme)
        QApplication.styleHints().colorSchemeChanged.connect(self.system_theme_changed)
        self.theme_icons=[(self.sign_out,'M10 4H4v16h6 M9 12h12m-5-5 5 5-5 5'),(collapse,'M3 4h18v16H3z M9 4v16'),(quick,library.SEARCH),
                          (publishing,'M12 16V3m-6 6 6-6 6 6M4 15v5h16v-5')]
        self.sync_all.setIcon(library.icon(library.REFRESH,'white'))
        self.nav.currentRowChanged.connect(self.page_actions)
        explore=self.stack.widget(9)
        self.stack.removeWidget(explore)
        self.stack.insertWidget(2,explore)
        self.nav.setCurrentRow(0)
        self.theme()
        self.render()
        if self.worker.paused:self.pauser.setText('Resume')
    def page(self,desc):
        w=QWidget()
        self.stack.addWidget(w)
        v=QVBoxLayout(w)
        v.setContentsMargins(0,0,0,0)
        v.setSpacing(10)
        if desc:v.addWidget(label(desc,'muted'))
        return v
    def grid(self,v,headers):
        g=Grid(headers.split('|'))
        if not headers.startswith("Owner /"):ui.configure(g,headers)
        v.addWidget(g,1)
        return g
    def build(self):
        v=self.page('')
        self.overview=ui.Dashboard(v,row,button,self.nav)
        row(v,label('Recent activity','section'),None,button('View history',lambda:self.nav.setCurrentRow(8)))
        self.recent=self.grid(v,'Time|Task|Repository|Result|Details')
        v=self.page('')
        self.group=library.FilterBox()
        self.group.addItems(GROUPS)
        self.group.currentIndexChanged.connect(self.filter)
        self.membership={}
        self.search=QLineEdit()
        self.search.setPlaceholderText('Search repositories, languages or tags')
        self.search.addAction(library.icon(library.SEARCH),QLineEdit.LeadingPosition)
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self.filter)
        self.visibility=library.FilterBox()
        self.visibility.addItems(['All','public','private','internal','Multiple copies','Unavailable'])
        self.visibility.currentIndexChanged.connect(self.filter)
        self.visibility.setItemText(0,'All visibility')
        for j in (1,2,3):self.visibility.setItemText(j,self.visibility.itemText(j).capitalize())
        refresh=button('Refresh',self.refresh)
        refresh.setToolTip('Refresh GitHub')
        refresh.setIcon(library.icon(library.REFRESH))
        for field in (self.search,self.group,self.visibility,refresh):field.setFixedHeight(36)
        row(v,self.search,self.group,self.visibility,refresh)
        self.access_note=label('','muted')
        self.access_note.setWordWrap(True)
        self.access_link=button('Manage access',lambda:webbrowser.open('https://github.com/apps/RepoSync-desktop/installations/new'))
        access_row=row(v,self.access_note,self.access_link)
        access_row.setStretch(0,1)
        self.select_visible=QPushButton('Select all')
        self.select_visible.setCursor(Qt.PointingHandCursor)
        self.select_visible.clicked.connect(self.select_rows)
        self.selection_note=label('','muted')
        self.reset_filters=button('Reset filters',lambda:(self.search.clear(),self.group.setCurrentIndex(0),self.visibility.setCurrentIndex(0)))
        self.more=QPushButton('Actions')
        self.more.setCursor(Qt.PointingHandCursor)
        self.actions_menu=QMenu(self.more)
        self.more.setMenu(self.actions_menu)
        self.columns=QPushButton('Columns')
        self.columns.setCursor(Qt.PointingHandCursor)
        row(v,self.select_visible,self.selection_note,None,self.reset_filters,self.columns,self.more)
        self.repos=self.grid(v,'Owner / name|Visibility|Language|Copies|Size KiB|Updated|Default branch|Category|Tags|Description|Source|Favorite|License')
        library.configure(self.repos)
        self.columns.setMenu(library.columns_menu(self.repos,self.columns))
        self.single_actions=[self.actions_menu.addAction('Repository details',lambda:self.details(self.selected(self.repos)))]
        self.repos.setToolTip('Double-click a repository for details. Right-click for actions.')
        for title,fn in [('Favorite / unfavorite',lambda:self.toggle_flag('favorite')),
                         ('Archive / unarchive',lambda:self.toggle_flag('local_archive')),
                         ('Categorize',self.categorize),('Open on GitHub',self.browse),
                         ('View releases',lambda:self.browse('/releases'))]:
            action=self.actions_menu.addAction(title,fn)
            if title in ('Open on GitHub','View releases'):self.single_actions.append(action)
        self.repos.itemSelectionChanged.connect(self.selection_changed)
        self.repos.setContextMenuPolicy(Qt.CustomContextMenu)
        self.repos.customContextMenuRequested.connect(self.repo_menu)
        self.empty_note=label('','muted')
        self.empty_note.setAlignment(Qt.AlignCenter)
        v.addWidget(self.empty_note,1)
        v=self.page('')
        schedule=ui.card(v)
        self.interval=QSpinBox()
        self.interval.setRange(0,604800)
        self.interval.setSuffix(' seconds')
        self.interval.setSpecialValueText('Manual only')
        self.interval.setValue(self.cfg.get('interval',0))
        presets=library.FilterBox()
        presets.addItems(['Choose interval','Manual','30 seconds','1 minute','5 minutes','15 minutes','Hourly'])
        presets.activated.connect(lambda i:self.interval.setValue([0,0,30,60,300,900,3600][i]))
        row(schedule,label('Sync schedule','section'),None,presets,self.interval,button('Apply schedule',self.save,True))
        schedule.addWidget(label('Checks run in the tray. Pausing lets the current task finish. Local edits always stop an update.','muted'))
        sync_now=button('Sync selected',lambda:self.tasks(self.sync,'Sync'))
        checks=button('Check updates',lambda:self.tasks(self.sync,'Check'))
        review=ui.menu_button('Review',[('Review changes',lambda:self.inspect(self.sync,'Review')),
            ('Open terminal',lambda:self.open_copy(self.sync,'Terminal')),('Push local commits',self.push)])
        row(v,label('Working copies','section'),None,review,checks,sync_now)
        self.sync=self.grid(v,'Repository|State|Branch|Last success|Details|Folder')
        ui.bind(self.sync,(review,1),(sync_now,0),(checks,0))

        v=self.page('')
        self.dest_search=ui.search('Search repositories, branches and folders')
        self.dest_search.textChanged.connect(self.filter_destinations)
        row(v,self.dest_search)
        edit=ui.menu_button('Open in',[(name,lambda checked=False,t=tool:self.open_copy(self.dest,t))
            for name,tool in [('Open folder','Explorer'),('VS Code','Code'),('Terminal','Terminal')]])
        inspect=ui.menu_button('Git tools',[(k,lambda checked=False,t=k:self.inspect(self.dest,t))
            for k in ['README','Branches','Tags','Commits','Review']]+[('Switch branch',self.switch_branch)])
        change=button('Change folder',self.change)
        remove=button('Remove',self.remove)
        row(v,label('Local copies','section'),None,edit,inspect,change,remove)
        row(v,button('Recover download folder…',self.recover_folder),label('Encrypted recovery on this computer using your OS account.','muted'),None)
        self.dest=self.grid(v,'Repository|State|Branch|First download|Path')
        ui.bind(self.dest,(edit,1),(inspect,1),(change,1),(remove,0))
        v.addWidget(label('Changing a folder creates a new copy. Removing a destination keeps your files.','muted'))

        v=self.page('')
        arrival=ui.card(v)
        self.usb=ui.Toggle('Sync on arrival')
        self.usb.setChecked(self.cfg.get('usb',True))
        row(arrival,label('Drive detection','section'),None,self.usb,button('Save',self.save,True))
        arrival.addWidget(label('With scheduled sync enabled, RepoSync recognizes a returning drive even when its letter changes.','muted'))
        self.drive_summary=label('','muted')
        row(v,label('Storage volumes','section'),None,self.drive_summary)
        self.disks=self.grid(v,'Mount|State|Copies|Free GiB|Capacity GiB|Volume ID')
        self.disks.cellDoubleClicked.connect(lambda *_:self.open_drive())

        v=self.page('')
        forget=button('Forget folder',self.forget)
        row(v,label('Backup folders','section'),None,forget,button('+  Add folder',self.add_base))
        self.bases=self.grid(v,'Backup root|State')
        self.bases.setMaximumHeight(118)
        self.bases.setMinimumHeight(80)
        self.bases.setColumnWidth(0,510)
        ui.bind(self.bases,(forget,1))
        self.hours=QSpinBox()
        self.keep=QSpinBox()
        for spin,key,special in [(self.hours,'hours','Manual'),(self.keep,'keep','Unlimited')]:
            spin.setRange(0,9999)
            spin.setSpecialValueText(special)
            spin.setValue(self.cfg.get(key,0))
            spin.setMinimumWidth(114)
        policy=ui.card(v)
        row(policy,label('Every (hours)'),self.hours,None,label('Versions per copy and folder'),self.keep,None,button('Apply policy',self.save))
        verify=button('Verify',lambda:self.tasks(self.versions,'Verify'))
        compare=button('Compare two',self.compare)
        restore=button('Restore…',self.restore)
        row(v,label('Saved versions','section'),None,verify,compare,restore)
        self.versions=self.grid(v,'Repository|Created|MiB|State|Bundle')
        self.versions.sortItems(1,Qt.DescendingOrder)
        ui.bind(self.versions,(verify,0),(compare,2),(restore,1))
        v.addWidget(label('Backups include committed Git history. Save working changes, submodules and LFS files separately.','muted'))

        v=self.page('')
        reports=ui.card(v,'Repository inventory',7)
        reports.addWidget(label('Generate CSV, Excel and JSON inventories with activity logs and a backup manifest.','muted'))
        self.report_summary=label('','muted')
        reports.addWidget(self.report_summary)
        self.report_path=QLineEdit(str(self.db.root/'Reports'))
        self.report_path.setReadOnly(True)
        self.report_path.setCursorPosition(0)
        row(reports,self.report_path,button('Open folder',self.folder),button('Export copy…',self.export))
        transfers=QHBoxLayout()
        transfers.setSpacing(14)
        v.addLayout(transfers)
        for title,desc,action,fn,symbol in [
            ('Import inventory','Merge categories, tags and unused destination paths for known repositories.','Import CSV or Excel',self.import_data,4),
            ('Recover configuration','Restore missing repository and backup records from a trusted RepoSync manifest.','Choose manifest',self.recover,6)]:
            panel=ui.card(transfers,title,symbol)
            note=label(desc,'muted')
            note.setWordWrap(True)
            panel.addWidget(note)
            panel.addStretch()
            row(panel,button(action,fn),None)
        transfers.setStretch(0,1)
        transfers.setStretch(1,1)
        v.addWidget(label('Inventories include private repository metadata. Export only to locations you trust.','muted'))
        v.addStretch()

        v=self.page('')
        self.event_search=ui.search('Search tasks, repositories or details')
        self.event_kind=library.FilterBox()
        self.event_kind.addItem('All tasks')
        self.event_state=library.FilterBox()
        self.event_state.addItem('All results')
        self.event_count=label('','muted')
        row(v,self.event_search,self.event_kind,self.event_state)
        row(v,self.event_count,None,label('Double-click a row for details','muted'))
        self.events=self.grid(v,'Time|Task|Repository|Result|Details')
        self.event_search.textChanged.connect(self.filter_events)
        self.event_kind.currentIndexChanged.connect(self.filter_events)
        self.event_state.currentIndexChanged.connect(self.filter_events)
        for grid in [self.events,self.recent]:
            grid.sortItems(0,Qt.DescendingOrder)
            grid.cellDoubleClicked.connect(lambda r,c,g=grid:self.show_text('Activity',g.item(r,4).text()))

        v=self.page('')
        profile=button('View profile',lambda:webbrowser.open('https://github.com/'+self.selected(self.accounts)))
        disconnect=button('Disconnect',self.disconnect)
        self.settings_connect=button('Connect GitHub',self.connect_account)
        row(v,label('GitHub accounts','section'),None,profile,disconnect,self.settings_connect)
        self.accounts=self.grid(v,'GitHub account|Profile name|Last refresh|Access')
        self.accounts.setMaximumHeight(124)
        self.accounts.setMinimumHeight(80)
        ui.bind(self.accounts,(profile,1),(disconnect,1))
        self.accounts.setToolTip('Access tokens are stored in the system credential store.')
        paths=ui.card(v)
        self.default=QLineEdit(self.cfg.get('default',''))
        self.default.setPlaceholderText('Choose a folder when downloading')
        row(paths,label('Default download folder','body'),self.default,button('Browse',self.choose_default))
        self.download_state=label('','muted')
        row(paths,label(TITLE,'body'),None,self.download_state,button('Configure…',self.configure_downloads))
        self.refresh_download_state()
        prefs=QHBoxLayout()
        prefs.setSpacing(14)
        v.addLayout(prefs)
        self.flags={}
        for title,symbol,options in [
            ('Application',9,[]),
            ('Repositories',1,[('reports','Update reports automatically',True),('notify_only','Ask before applying scheduled updates',False),('push','Allow pushes with confirmation',False)])]:
            panel=ui.card(prefs,title,symbol)
            if title=='Application':
                row(panel,button('Background && Startup',self.configure_background),button('Notifications',lambda:Preferences(self).exec()))
                self.background_state=label('','muted')
                panel.addWidget(self.background_state)
                self.theme_mode=library.FilterBox()
                self.theme_mode.setAccessibleName('Theme')
                for text,value in [('Use system setting','system'),('Light','light'),('Dark','dark')]:
                    self.theme_mode.addItem(text,value)
                self.theme_mode.setCurrentIndex(max(0,self.theme_mode.findData(self.cfg.get('theme','system'))))
                row(panel,label('Theme','body'),None,self.theme_mode)
            for key,text,default in options:
                box=ui.Toggle(text)
                box.setChecked(self.cfg.get(key,default))
                self.flags[key]=box
                panel.addWidget(box)
        prefs.setStretch(0,1)
        prefs.setStretch(1,1)
        self.tray_update()
        if os.name=='nt':
            row(panel,button('Getting started',lambda:onboarding.Guide(self).exec()))
        row(v,label('RepoSync   ·   '+github.VERSION,'muted'),None,button('Software Updates',self.updates.show) if os.name=='nt' else button('GitHub Releases',lambda:webbrowser.open('https://github.com/Subhan-Haider/RepoSync/releases')),button('Quit RepoSync',self.quit))
        v.addStretch()

    def configure_background(self):
        dialog=BackgroundSettings(self)
        if dialog.exec():
            changes=dialog.values()
            if changes['startup'] or self.cfg.get('startup'):
                background.startup(changes['startup'])
            self.guard=background.supervise(self.guard,changes['recover'])
            self.cfg.update(changes)
            self.db.save('config',self.cfg)
            self.worker.wake.set()
            self.tray_update()
            self.status.setText('Background settings saved')

    def check_new(self):
        if not self.db.rows('account'):
            self.open_page(9)
        else:
            self.refresh()

    def open_page(self,index):
        self.nav.setCurrentRow(index)
        self.reveal()

    def view_jobs(self):
        self.reveal()
        dialog=QDialog(self)
        dialog.setWindowTitle('Active downloads')
        dialog.resize(740,360)
        layout=QVBoxLayout(dialog)
        summary=label('','section')
        layout.addWidget(summary)
        grid=self.grid(layout,'Repository|State|Folder')
        grid.empty='No pending downloads.'
        def fill():
            rows=[]
            for item in self.db.rows('task'):
                if item['kind']!='Sync':
                    continue
                d=self.db.get('dest',item['target'])
                if not d:
                    continue
                name=self.db.get('repo',d['repo'])['name']
                state='Running' if d['id'] in self.worker.active else 'Retry' if item.get('due') else 'Queued'
                rows.append((d['id'],name,state,d['path']))
            for d in self.db.rows('dest'):
                if d['status'] in ('Offline','Pending') and not d.get('last') and all(x[0]!=d['id'] for x in rows):
                    rows.append((d['id'],self.db.get('repo',d['repo'])['name'],d['status'],d['path']))
            grid.fill(rows)
            summary.setText(f'{len(rows)} transfers  ·  '+self.tray_state)
        timer=QTimer(dialog)
        timer.timeout.connect(fill)
        timer.start(1500)
        fill()
        dialog.exec()
        timer.stop()
        dialog.deleteLater()

    def tray_update(self):
        paused=self.worker.paused
        self.pause_action.setEnabled(not paused)
        self.resume_action.setEnabled(paused)
        state=('Paused' if paused else self.worker.hold or ('Synchronizing' if self.worker.pending else
               'Error' if self.worker.errors else 'Idle'))
        self.background_state.setText(state+('  ·  Starts with Windows' if self.cfg.get('startup') else ''))
        if state!=self.tray_state:
            self.tray_state=state
            pix=self.windowIcon().pixmap(64,64)
            paint=QPainter(pix)
            paint.setRenderHint(QPainter.Antialiasing)
            paint.setPen(QPen(Qt.white,3))
            paint.setBrush(QColor({'Idle':'#168466','Synchronizing':'#52BEFF','Offline':'#777F89',
                                  'Error':'#CF4242'}.get(state,'#EDAB32')))
            paint.drawEllipse(QPoint(51,51),11,11)
            paint.end()
            self.tray.setIcon(QIcon(pix))
            self.tray.setToolTip('RepoSync · '+state)
        request=getattr(self,'reveal_file',None)
        if request and request.is_file():
            request.unlink(missing_ok=True)
            self.reveal()

    def nativeEvent(self,eventType,message):
        if os.name!='nt':return super().nativeEvent(eventType,message)
        from ctypes.wintypes import MSG
        msg=MSG.from_address(int(message))
        if msg.message==0x1A and hasattr(self,'theme_mode'):
            self.system_theme_changed()
        if msg.message==0x218 and msg.wParam in (7,18) and hasattr(self,'worker'):
            if self.cfg.get('resume',True):
                self.worker.wake.set()
            elif not self.worker.paused:
                self.pause()
        return super().nativeEvent(eventType,message)

    def refresh_download_state(self):
        cfg=automatic.settings(self.db)
        self.download_state.setText(f"On  ·  {cfg['seconds']//60} min" if cfg.get('enabled') else 'Off')

    def configure_downloads(self):
        if DownloadSettings(self,self.db).exec():
            self.refresh_download_state()
            self.status.setText('Automatic download settings saved')

    def filter_events(self,*args):
        term=self.event_search.text().casefold().strip()
        count=0
        for i in range(self.events.rowCount()):
            values=[self.events.item(i,j).text() for j in range(5)]
            match=(not self.event_kind.currentIndex() or self.event_kind.currentText()==values[1]) and (
                not self.event_state.currentIndex() or self.event_state.currentText()==values[3]) and term in ' '.join(values).casefold()
            self.events.setRowHidden(i,not match)
            count+=int(match)
        self.event_count.setText(f'{count} of {self.events.rowCount()} recent events')
        self.events.empty='No matching events' if not count and self.events.rowCount() else 'No activity yet.'
        self.events.no_matches=not count
        self.events.viewport().update()

    def filter_destinations(self,*args):
        term=self.dest_search.text().casefold().strip()
        visible=0
        for i in range(self.dest.rowCount()):
            match=any(term in self.dest.item(i,j).text().casefold() for j in range(5))
            self.dest.setRowHidden(i,not match)
            visible+=int(match)
        self.dest.no_matches=not visible
        self.dest.empty='No matching copies' if self.dest.rowCount() else 'Download a repository to manage its local copies.'
        self.dest.viewport().update()
        self.dest.itemSelectionChanged.emit()

    def change_theme(self,*args):
        self.cfg['theme']=self.theme_mode.currentData()
        self.theme()
        self.db.save('config',self.cfg)
        self.status.setText('Theme saved')

    def system_theme_changed(self,*args):
        if self.theme_mode.currentData()=='system':
            QTimer.singleShot(0,self.theme)

    def theme(self):
        mode=self.theme_mode.currentData()
        dark=mode=='dark'
        if mode=='system':
            dark=QApplication.styleHints().colorScheme()==Qt.ColorScheme.Dark
        if mode=='system' and os.name=='nt':
            try:
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER,r'Software\Microsoft\Windows\CurrentVersion\Themes\Personalize') as key:
                    dark=winreg.QueryValueEx(key,'AppsUseLightTheme')[0]==0
            except OSError:
                pass
        self.cfg['dark']=dark
        light=not dark
        design.apply(self,light)
        from inbox_ui import BELL
        color='#606B7B' if light else '#BEC9D9'
        for button,path in self.theme_icons+[(self.bell,BELL)]:
            button.setIcon(library.icon(path,color))
    def render(self):
        db=self.db
        rs={r['id']:r for r in db.rows('repo')}
        ds=db.rows('dest')
        bs=[b for b in db.rows('backup') if not b.get('expired')]
        drives=self.worker.drives
        accounts=db.rows('account')
        active={a['id'] for a in accounts}
        issues=[]
        for a in accounts:
            if a.get('error'):
                issues.append('@'+a['id']+' · Refresh failed. '+a['error'])
            elif a.get('installations')==0:
                issues.append(f"@{a['id']} · {a['count']} repositories available. Install RepoSync on GitHub for private repository access, then refresh.")
            elif a.get('count')==0:
                issues.append('@'+a['id']+' · No repositories returned. Check the repository selection on GitHub.')
        self.access_note.setText('\n'.join(issues))
        self.access_note.setVisible(bool(issues))
        self.access_link.setVisible(bool(issues))
        self.account.display(accounts[-1] if accounts else None)
        self.settings_connect.setVisible(not accounts)
        self.sign_in.setVisible(not accounts)
        self.sign_out.setVisible(bool(accounts))
        self.accounts.fill([(a['id'],'@'+a.get('login',a['id']),a.get('name',''),a['last'],a.get('error') or ('Reconnect' if a.get('expires') and a['expires']<=datetime.now().timestamp() else 'Connected')) for a in accounts])
        counts={}
        for d in ds:counts[d['repo']]=counts.get(d['repo'],0)+1
        cutoff=(datetime.now().astimezone()-timedelta(days=30)).isoformat()
        recent={d['repo'] for d in ds if d.get('first','') >= cutoff}
        self.membership={i:self.groups(r,active,recent) for i,r in rs.items()}
        self.search_index={i:' '.join(str(r.get(field,'') or '') for field in ('name','language','category','tags','description')).casefold() for i,r in rs.items()}
        self.repos.blockSignals(True)
        self.repos.fill([(i,r['name'],r['visibility'] if active.intersection(r['accounts']) or r.get('imported') else 'Unavailable',
            r['language'],counts.get(i,0),r['size'],r['updated'],r['default'],r.get('category',''),r.get('tags',''),r['description'],
            ('Imported ' if r.get('imported') else '')+('fork' if r.get('fork') else 'original'),
            'Yes' if r.get('favorite') else '',r.get('license','')) for i,r in rs.items()])
        self.repos.blockSignals(False)
        self.filter()
        def display(d):
            if os.name!='nt':return d['path']
            return drives[d['volume']]+d['path'][3:] if d['volume'] in drives else d['path']
        data=[(d['id'],rs[d['repo']]['name'],d['status'],d.get('branch','')) for d in ds]
        self.dest.fill([(*x,d.get('first',''),display(d)) for x,d in zip(data,ds)])
        self.sync.fill([(*x,d.get('last',''),d.get('error') or (str(d['behind'])+' new commits' if d.get('behind') else ''),display(d)) for x,d in zip(data,ds)])
        bases=db.rows('base')
        state=lambda b:'Online' if b['volume'] in drives else 'Offline'
        self.bases.fill([(b['id'],display(b),state(b)) for b in bases])
        self.versions.fill([(b['id'],rs[b['repo']]['name'],b['date'],round(b['size']/1048576,3),state(b),display(b)) for b in bs])
        disks=[]
        for key in drives.keys()|{d['volume'] for d in ds+bases}:
            capacity='-'
            try:
                usage=shutil.disk_usage(drives[key])
                free=str(round(usage.free/2**30,1))
                capacity=str(round(usage.total/2**30,1))
            except (OSError,KeyError):free='-'
            disks.append((key,drives.get(key,'-'),'Online' if key in drives else 'Offline',sum(d['volume']==key for d in ds),free,capacity,key))
        self.disks.fill(disks)
        events=[(i,*x) for i,x in enumerate(db.history())]
        self.events.fill(events)
        self.recent.fill(events[:12])
        for combo,field,title in [(self.event_kind,2,'All tasks'),(self.event_state,4,'All results')]:
            old=combo.currentText()
            combo.blockSignals(True)
            combo.clear()
            combo.addItems([title,*sorted({event[field] for event in events})])
            combo.setCurrentText(old)
            combo.blockSignals(False)
        self.filter_events()
        self.filter_destinations()
        self.drive_summary.setText(f'{len(drives)} online   ·   {len(disks)-len(drives)} offline')
        files=[self.db.root/'Reports'/('repositories.'+ext) for ext in ('csv','xlsx','json')]
        available=[f for f in files if f.is_file()]
        self.report_summary.setText('No inventory yet. Choose Generate reports to create one.' if not available else
            f'{len(available)} of 3 formats saved    ·    Last export '+datetime.fromtimestamp(max(f.stat().st_mtime for f in available)).strftime('%b %d, %Y  %H:%M'))
        self.overview.render(rs,ds,bs,drives)

    def filter(self,*args):
        g=self.repos
        term=self.search.text().casefold()
        vis=['All','public','private','internal','Multiple copies','Unavailable'][self.visibility.currentIndex()]
        for i in range(g.rowCount()):
            ok=vis in ('All',g.item(i,1).text()) or vis=='Multiple copies' and int(g.item(i,3).text())>1
            g.setRowHidden(i,not self.membership[g.item(i,0).data(Qt.UserRole)][self.group.currentIndex()] or not ok or term not in self.search_index[g.item(i,0).data(Qt.UserRole)])
        self.reset_filters.setVisible(bool(term or self.group.currentIndex() or self.visibility.currentIndex()))
        self.visible_rows=sum(not g.isRowHidden(i) for i in range(g.rowCount()))
        self.library_count.setText(f'{self.visible_rows:,} of {g.rowCount():,}' if self.visible_rows!=g.rowCount() else f'{g.rowCount():,}')
        self.empty_note.setText('No matches. Try another search or filter.' if g.rowCount() else 'Connect GitHub or import a repository to get started.')
        self.empty_note.setVisible(not self.visible_rows)
        self.repos.setVisible(bool(self.visible_rows))
        self.selection_changed()

    def page_actions(self,index):
        for w in [self.pauser,self.sync_all]:w.setVisible(index in (0,3))
        for key,action in self.page_buttons.items():action.setVisible(index==key)
        self.import_button.setVisible(index in (1,2))
        for w in [self.library_count,self.download_button]:w.setVisible(index==1)

    def repo_menu(self,pos):
        index=self.repos.indexAt(pos)
        if index.isValid():
            if not self.repos.selectionModel().isRowSelected(index.row()):
                self.repos.clearSelection()
                self.repos.selectRow(index.row())
            self.actions_menu.popup(self.repos.viewport().mapToGlobal(pos))

    def select_rows(self,checked=False):
        if not self.repos.ids():self.repos.selectAll()
        else:self.repos.clearSelection()

    def selection_changed(self):
        count=len(self.repos.ids())
        visible=getattr(self,'visible_rows',0)
        self.select_visible.setEnabled(bool(visible))
        self.select_visible.setText('Clear selection' if count else 'Select all')
        self.selection_note.setText(f'{count} selected' if count else '')
        self.more.setEnabled(bool(count))
        self.download_button.setEnabled(bool(count))
        self.download_button.setText(f'Download ({count})' if count else 'Download')
        for action in self.single_actions:action.setEnabled(count==1)

    def progress(self,title,n,total):
        self.status.setText(title[:75])
        if not total and self.isVisible():self.render()
        self.bar.setVisible(bool(total))
        self.bar.setRange(0,max(total,1))
        self.bar.setValue(n if total else 1)
        self.status.setToolTip(title)
        self.found.loading=bool(total and title.startswith('Search '))
        self.found.viewport().update()
    def show_text(self,title,text):
        dialog=QDialog(self)
        dialog.setAttribute(Qt.WA_DeleteOnClose)
        dialog.setWindowTitle(title)
        v=QVBoxLayout(dialog)
        area=QPlainTextEdit()
        area.setPlainText(text)
        area.setReadOnly(True)
        v.addWidget(area)
        dialog.resize(740,440)
        dialog.show()
    def ask(self,text):
        return QMessageBox.question(self,'RepoSync',text,QMessageBox.Yes|QMessageBox.No,QMessageBox.No)==QMessageBox.Yes
    def selected(self,g,many=False):
        ids=g.ids()
        if not ids or not many and len(ids)!=1:raise ValueError('Select rows first' if many else 'Select exactly one row')
        return ids if many else ids[0]
    def idle(self):
        if self.worker.pending:raise ValueError('Wait for the current queue to finish')
    def connect_account(self):
        dialog=Connect(self)
        if dialog.exec() and dialog.profile:
            profile=dialog.profile
            self.db.save('account',profile)
            self.render()
            self.nav.setCurrentRow(9)
            self.status.setText('Connected as @'+profile['login']+(' · Resume to load repositories' if self.worker.paused else ''))
            self.worker.add('Refresh',profile['id'],'authorized')
        dialog.deleteLater()
    def disconnect(self,account_id=None):
        self.idle()
        a=account_id or self.selected(self.accounts)
        if self.ask('Log out of @'+a+' in RepoSync? This removes its RepoSync credential on this computer. Your repositories and GitHub browser session stay intact.'):
            if self.db.get('account',a).get('device'):
                vault.delete(a)
            self.db.remove('account',a)
            self.inbox.post('logout','@'+a)
            self.render()
    def refresh(self):
        if not self.db.rows('account'):return self.connect_account()
        for a in self.db.rows('account'):self.worker.add('Refresh',a['id'])
    def all(self):
        if self.db.rows('account'):self.refresh()
        if not self.db.rows('dest'):self.nav.setCurrentRow(1)
        self.tasks(self.dest,'Sync',True)
    def tasks(self,g,k,all_rows=False):
        ids=[d['id'] for d in self.db.rows('dest')] if all_rows else self.selected(g,True)
        if k=='Check':
            blocked={}
            for i in ids:
                repo=self.db.get('repo',self.db.get('dest',i)['repo'])
                if repo.get('visibility')!='public' and not github.check_accounts(self.db,repo):
                    blocked[i]=repo
            if blocked:
                if self.ask(f'{len(blocked)} private or internal copies need GitHub access. Connect GitHub now?'):
                    self.connect_account()
                ids=[i for i in ids if i not in blocked or github.check_accounts(self.db,blocked[i])]
        for i in ids:
            if k=='Sync':
                d=self.db.get('dest',i)
                if d and d['status']!='Running':
                    d.update(requested=True,retry=True)
                    self.db.save('dest',d)
            self.worker.add(k,i,'manual' if k=='Sync' else '')
    def pause(self):
        self.worker.paused=not self.worker.paused
        self.pauser.setText('Resume' if self.worker.paused else 'Pause')
        if not self.worker.paused and any(j[0]=='Sync' for j in self.worker.pending):
            self.inbox.post('resumed')
        self.cfg['paused']=self.worker.paused
        self.db.log('Background','Scheduler','Paused' if self.worker.paused else 'Resumed','User action')
        self.tray_update()
        self.db.save('config',self.cfg)
    def pick(self):
        return QFileDialog.getExistingDirectory(self,'Choose folder',self.cfg.get('default',''))
    def download(self,ids=None,base=None):
        ids=ids or self.selected(self.repos,True)
        base=base or self.pick()
        if not base:return
        root=Path(base)
        if ((root/recovery.FILE).is_file()
                and not any(Path(d['path']).parent.parent==root for d in self.db.rows('dest'))
                and recovery.read(root/recovery.FILE)):
            self.idle()
            self.restore_downloads(root)
            return
        errors=[]
        known={(x['volume'],os.path.normcase(x['path'][2:] if os.name=='nt' else x['path'])) for x in self.db.rows('dest')}
        for i in ids:
            try:
                d=target(self.db.get('repo',i),base)
                if (d['volume'],os.path.normcase(d['path'][2:] if os.name=='nt' else d['path'])) in known:raise ValueError('Already configured: '+d['path'])
                d.update(requested=True,retry=True)
                self.db.save('dest',d)
                self.worker.add('Sync',d['id'],'manual')
            except Exception as e:errors.append(str(e))
        self.nav.setCurrentRow(3)
        self.render()
        if errors:self.show_text('Skipped', '\n'.join(errors))
    def change(self):
        self.idle()
        d=self.db.get('dest',self.selected(self.dest))
        base=self.pick()
        if base and self.ask('Replace the mapping? Existing files stay in place.'):
            new=target(self.db.get('repo',d['repo']),base)
            if any(x['path'].lower()==new['path'].lower() for x in self.db.rows('dest')):raise ValueError('Already configured')
            self.db.save('dest',new)
            self.db.remove('dest',d['id'])
            self.worker.add('Sync',new['id'],'manual')
            self.render()
    def remove(self):
        self.idle()
        ids=self.selected(self.dest,True)
        if self.ask('Stop managing these copies? All files stay in place.'):
            for i in ids:self.db.remove('dest',i)
            self.worker.dirty=True
            self.render()
    def categorize(self):
        ids=self.selected(self.repos,True)
        cat,ok=QInputDialog.getText(self,'Organize','Category')
        if not ok:return
        tags,ok=QInputDialog.getText(self,'Organize','Tags separated by commas')
        if ok:
            for i in ids:
                r=self.db.get('repo',i)
                r.update(category=cat,tags=tags)
                self.db.save('repo',r)
            self.worker.dirty=True
            self.render()
    def browse(self,suffix=''):
        r=self.db.get('repo',self.selected(self.repos))
        webbrowser.open('https://github.com/'+r['name']+suffix)
    def inspect(self,g,k):
        self.worker.add('Inspect',self.selected(g),k)
    def open_copy(self,g,tool):
        p=owned(self.db.get('dest',self.selected(g)))
        if tool=='Explorer':open_folder(p)
        elif os.name!='nt':launch_tool(p,tool)
        elif tool=='Terminal':subprocess.Popen([os.environ['COMSPEC'],'/d'],cwd=p,creationflags=subprocess.CREATE_NEW_CONSOLE)
        else:
            code=next((x/'Microsoft VS Code/Code.exe' for x in [Path(os.environ['LOCALAPPDATA'])/'Programs',Path(os.environ['ProgramFiles'])] if (x/'Microsoft VS Code/Code.exe').exists()),None)
            if not code:raise ValueError('VS Code installation not found')
            subprocess.Popen([code,p])
    def push(self):
        i=self.selected(self.sync)
        if self.db.get('repo',self.db.get('dest',i)['repo']).get('imported'):raise ValueError('Imported projects are read-only. No commits will be published.')
        if not self.cfg.get('push'):raise ValueError('Enable pushes in Settings first')
        if self.ask('Publish checked-out branch commits from '+self.db.get('dest',i)['path']+' to GitHub?'):
            self.worker.add('Push',i)
    def add_base(self):
        p=self.pick()
        if p:
            b=location(p)
            if any(resolve(x)==Path(p) for x in self.db.rows('base') if x['volume']==b['volume']):raise ValueError('Already configured')
            self.db.save('base',dict(id=uid(),**b))
            self.worker.dirty=True
            self.render()
    def forget(self):
        self.idle()
        self.db.remove('base',self.selected(self.bases))
        self.worker.dirty=True
        self.render()
    def backup_all(self):
        if not self.db.rows('base') or not self.db.rows('dest'):raise ValueError('Add both a destination and a backup folder first')
        self.tasks(self.dest,'Backup',True)
    def compare(self):
        ids=self.selected(self.versions,True)
        if len(ids)!=2:raise ValueError('Select two backups')
        a,b=[self.db.get('backup',i) for i in ids]
        self.show_text('Reference differences','\n'.join(difflib.unified_diff(a['heads'].splitlines(),b['heads'].splitlines(),a['date'],b['date'])) or 'Identical references')
    def restore(self):
        i=self.selected(self.versions)
        p=self.pick()
        if p:self.worker.add('Restore',i,p)
    def folder(self):
        p=self.db.root/'Reports'
        p.mkdir(exist_ok=True)
        open_folder(p)
    def export(self):
        p=self.pick()
        if p and self.ask('Write inventory files into this folder? Existing reports with matching names will be replaced.'):self.worker.add('Export',p)
    def import_data(self):
        p,_=QFileDialog.getOpenFileName(self,'Import inventory','','Inventory (*.xlsx *.csv)')
        if p and self.ask('Merge tags and new paths from this trusted inventory?'):self.worker.add('Import',p)
    def recover_folder(self):
        self.idle()
        base=self.pick()
        if base:self.restore_downloads(Path(base))
    def restore_downloads(self,root):
        if not self.ask('Restore copies and reuse available GitHub sign-ins from this trusted folder?\n'+str(root)):return
        before={a['id'] for a in self.db.rows('account')}
        count,pending,skipped=recovery.restore(self.db,root)
        restored={a['id'] for a in self.db.rows('account')}-before
        for login in restored:
            self.worker.add('Refresh',login,'authorized')
        self.render()
        self.nav.setCurrentRow(4)
        ready=[i for i in pending if (r:=self.db.get('repo',self.db.get('dest',i)['repo'])).get('imported') or github.check_accounts(self.db,r)]
        if ready and self.ask(f'Restart {len(ready)} available missing or unfinished downloads? Existing copies will be left alone.'):
            for i in ready:
                self.worker.add('Sync',i,'manual')
        self.show_text('Folder recovery',f'{count} mappings restored. {len(pending)} missing or unfinished. {len(skipped)} existing or conflicting entries skipped.\n{len(restored)} saved accounts restored for verification. Reconnect missing or expired accounts.\nUse Synchronization → Sync selected for pending copies.\n'+'\n'.join(skipped))
    def recover(self):
        self.idle()
        p,_=QFileDialog.getOpenFileName(self,'Recover trusted RepoSync manifest','','Manifest (*.json)')
        if p and Path(p).name==recovery.FILE:
            return self.restore_downloads(Path(p).parent)
        if not p or not self.ask('Recover missing entries from your own trusted manifest? Reconnect GitHub afterwards.'):return
        data=json.loads(Path(p).read_text(encoding='utf8'))
        entries=[]
        for k in ['repo','dest','base','backup']:
            for obj in data[k]:
                if k=='repo':
                    if not isinstance(obj['id'],int) or not re.fullmatch(r'[\w.-]+/[\w.-]+',obj['name']):raise ValueError('Invalid repository')
                else:
                    if not re.fullmatch('[0-9a-f]{32}',obj['id']):raise ValueError('Invalid ID')
                    if not Path(obj['path']).is_absolute() or '..' in Path(obj['path']).parts:raise ValueError('Invalid path')
                    if k=='dest':obj.update(requested=False,retry=False,status='Recovered')
                entries.append((k,obj))
        self.db.insert_missing(entries)
        self.render()
    def choose_default(self):
        p=self.pick()
        if p:self.default.setText(p)
    def save(self):
        if 0<self.interval.value()<30:raise ValueError('Choose at least 30 seconds')
        if self.keep.value() and self.keep.value()!=self.cfg.get('keep') and not self.ask('After successful backups, delete older verified versions beyond this limit?'):return
        old=self.cfg.get('interval')
        self.cfg.update({k:b.isChecked() for k,b in self.flags.items()})
        self.cfg.update(default=self.default.text(),usb=self.usb.isChecked(),arrival_enabled=self.usb.isChecked(),interval=self.interval.value(),keep=self.keep.value(),hours=self.hours.value())
        self.db.save('config',self.cfg)
        if old!=self.cfg['interval']:
            self.worker.wake.set()
        self.theme()
        self.status.setText('Settings saved')
    def reveal(self):
        self.showNormal()
        self.raise_()
        self.activateWindow()
    def closeEvent(self,event):
        event.ignore()
        if self.cfg.get('background',True) and self.cfg.get('close_tray',True) and self.tray.isSystemTrayAvailable():
            self.hide()
        else:
            self.quit()
    def changeEvent(self,e):
        super().changeEvent(e)
        if e.type()==QEvent.WindowStateChange and self.isMinimized() and self.cfg.get("background",True) and self.tray.isSystemTrayAvailable():QTimer.singleShot(0,self.hide)
    def quit(self):
        self.updates.visible=self.isVisible()
        self.updates.stop.set()
        self.save_columns()
        self.guard=background.supervise(self.guard,False)
        self.menu.setEnabled(False)
        self.worker.stop=True
        self.status.setText('Finishing current operation…')
        self.setEnabled(False)

if __name__=='__main__':
    if os.name!='nt':os.umask(0o077)
    if os.name=='nt' and '--watch' in sys.argv:
        background.watch(int(sys.argv[sys.argv.index('--watch')+1]))
        sys.exit()
    if sys.platform=='darwin' and getattr(sys,'frozen',False):
        import certifi
        os.environ.setdefault('SSL_CERT_FILE',certifi.where())
    app=QApplication(sys.argv)
    app.setApplicationName('RepoSync')
    app.setStyle('Fusion')
    QFontDatabase.addApplicationFont(str(Path(__file__).parent/'fonts'/'Inter.ttf'))
    app.setFont(QFont('Inter',10))
    app.setQuitOnLastWindowClosed(False)
    smoke='--smoke' in sys.argv
    root=Path.cwd()/'smoke-data' if smoke else library_root()
    if '--portable' in sys.argv and not smoke:
        root=Path(sys.executable if getattr(sys,'frozen',False) else __file__).resolve().parent/'Data'
    session=root if smoke else library_root()
    session.mkdir(parents=True,exist_ok=True)
    request=session/'reveal.request'
    desktop=QLockFile(str(session/'desktop.lock'))
    desktop.setStaleLockTime(0)
    if not desktop.tryLock(100):
        if '--tray' not in sys.argv:
            request.touch()
        sys.exit()
    request.unlink(missing_ok=True)
    db=Store(root)
    lock=QLockFile(str(root/'app.lock'))
    lock.setStaleLockTime(0)
    if not lock.tryLock(100):
        if '--tray' not in sys.argv:
            QMessageBox.information(None,'RepoSync','This library is open in another version. Exit it from the tray first.')
        sys.exit()
    def error(t,e,tb):
        if smoke:
            import traceback
            (root/'error.txt').write_text(''.join(traceback.format_exception(t,e,tb))+'\n'+str(e))
            os._exit(2)
        QMessageBox.warning(None,'RepoSync',str(e))
    sys.excepthook=error
    guide=False
    if not smoke and os.name=='nt' and getattr(sys,'frozen',False) and '--portable' not in sys.argv:
        guide=onboarding.preferences(db,root/'setup-options.json')
    w=Window(db)
    w.reveal_file=request
    if not smoke:
        if '--recovered' in sys.argv:
            db.log('Background','Application','Recovered','Restarted after unexpected exit')
        w.guard=background.supervise(None,w.cfg.get('recover',False))
        hidden=w.cfg.get('background',True) and ('--tray' in sys.argv or w.cfg.get('minimized',False))
        w.winId()
        if not hidden or not w.tray.isSystemTrayAvailable():
            w.show()
            if guide and '--tray' not in sys.argv:
                QTimer.singleShot(200,lambda:onboarding.Guide(w).exec())
        if '--updated' in sys.argv:
            import re
            uid=sys.argv[sys.argv.index('--updated')+1]
            if re.fullmatch('[a-f0-9]{32}',uid):
                stage=Path(sys.executable).parent/('.update-'+uid)
                if stage.is_dir():
                    (stage/'started').touch()
                    w.updates.log('Installed',github.VERSION)
                    if w.updates.cfg.get('installed',True):
                        w.inbox.post('installed','RepoSync '+github.VERSION)
        if '--rollback' in sys.argv:
            w.updates.cfg['auto']=False
            db.save('updates',w.updates.cfg)
            w.updates.status='Update failed. Previous version restored. Automatic installation paused.'
            w.updates.log('Rollback',w.updates.status)
    if smoke:
        if os.name!='nt':
            import vault
            vault.store()  # Load the bundled backend without reading any credential.
            run('version')
            BackgroundSettings(w).values()
        for i in range(10):
            w.nav.setCurrentRow(i)
            w.grab().save(str(root/f'page{i}.png'))
        w.grab().save(str(root/'settings.png'))
        w.nav.setCurrentRow(0)
        w.grab().save(str(root/'dashboard.png'))
        w.worker.add('Export',str(root/'Reports'))
        QTimer.singleShot(2500,w.quit)
    app.exec()
    background.supervise(w.guard,False)
    w.worker.stop=True
    w.worker.thread.join()
    w.updates.stop.set()
    if hasattr(w.updates,'download_thread'):
        w.updates.download_thread.join()
    try:
        w.updates.handoff()
    except Exception as exc:
        w.updates.log('Install failed',str(exc))
    db.db.close()
    lock.unlock()
    desktop.unlock()

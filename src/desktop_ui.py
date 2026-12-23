"""Keyboard, context, inbox and repository workflows for the desktop shell."""
import os,time,webbrowser
from pathlib import Path
from datetime import datetime
from PySide6.QtWidgets import (QMessageBox,QDialog,QVBoxLayout,QListWidget,QAbstractItemView,QMenu,QPlainTextEdit,
                               QApplication,QPushButton,QLabel,QComboBox)
from PySide6.QtGui import QShortcut,QKeySequence
from PySide6.QtCore import Qt,QTimer
import workspace as ui
import library_view as library
from sync import owned
from toasts import Desktop,actions
from inbox_ui import Center,Preferences,BELL,line,control

class DesktopUI:
    def setup_desktop(self,header):
        self.inbox=self.worker.inbox
        self.bell=control(header,'',self.view_notifications)
        self.bell.setIcon(library.icon(BELL))
        self.bell.setAccessibleName('Notification center')
        self.delivery=Desktop(self,self.inbox)
        self.delivery.activated.connect(self.notice_action,Qt.QueuedConnection)
        self.delivery.failed.connect(self.toast_error)
        self.seen_revision=-1
        self.next_prune=time.monotonic()+3600
        self.update_bell()
        self.tray_timer.timeout.connect(self.update_bell)
        self.shortcuts=[]
        for key,fn in [('Ctrl+K',self.palette_search),('Ctrl+B',self.toggle_sidebar),
                       ('Ctrl+Shift+N',self.view_notifications),('Ctrl+,',lambda:self.open_page(9)),
                       ('Ctrl+F',self.focus_search),('Ctrl+Shift+P',self.publish_center),
                       ('Ctrl+I',self.import_url),('F5',self.refresh)]:
            shortcut=QShortcut(QKeySequence(key),self)
            shortcut.activated.connect(fn)
            self.shortcuts.append(shortcut)
        self.repos.cellDoubleClicked.connect(lambda row,col:self.details(self.repos.item(row,0).data(Qt.UserRole)))
        self.row_commands(self.dest,[('Open folder',lambda:self.open_copy(self.dest,'Explorer')),
                           ('View history',lambda:self.inspect(self.dest,'Commits')),('Change folder',self.change)])
        self.row_commands(self.sync,[('Review changes',lambda:self.inspect(self.sync,'Review')),
                          ('Check updates',lambda:self.tasks(self.sync,'Check')),('Sync now',lambda:self.tasks(self.sync,'Sync')),
                          ('Publishing center',self.publish_center)])
        self.row_commands(self.found,[('Open GitHub',self.open_public),('Add to library',lambda:self.add_public(False)),
                                      ('Download',lambda:self.add_public(True))])
        self.row_commands(self.disks,[('Open drive',self.open_drive)])
        self.row_commands(self.versions,[('Verify backup',lambda:self.worker.add('Verify',self.selected(self.versions))),
                                         ('Restore to folder…',self.restore)])
        for table in (self.events,self.recent):
            self.row_commands(table,[('View details',lambda t=table:self.show_text('Activity',t.item(t.currentRow(),4).text()))])
        for table in (self.repos,self.sync,self.dest,self.disks,self.versions,self.found,self.events):
            table.setHorizontalScrollMode(QAbstractItemView.ScrollPerPixel)
            table.horizontalHeader().setSectionsMovable(True)
        self.layout_timer=QTimer(self)
        self.layout_timer.setSingleShot(True)
        self.layout_timer.timeout.connect(self.save_columns)
        self.tables=[self.repos,self.sync,self.dest,self.disks,self.versions,self.found,self.events]
        from PySide6.QtCore import QByteArray
        for i,t in enumerate(self.tables):
            h=t.horizontalHeader()
            state=self.db.get('columns',i,{})
            if state.get('count')==t.columnCount():
                h.restoreState(QByteArray.fromBase64(state['value'].encode()))
            h.sectionResized.connect(lambda *_:self.layout_timer.start(400))
            h.sectionMoved.connect(lambda *_:self.layout_timer.start(400))
        for j,a in enumerate(self.columns.menu().actions(),1):
            a.setChecked(not self.repos.isColumnHidden(j))
            a.toggled.connect(lambda *_:self.layout_timer.start(400))

    def save_columns(self):
        for i,t in enumerate(self.tables):
            data=bytes(t.horizontalHeader().saveState().toBase64()).decode()
            if self.db.get('columns',i,{}).get('value')!=data:
                self.db.save('columns',dict(id=i,count=t.columnCount(),value=data))

    def open_drive(self):
        path=self.worker.drives.get(self.selected(self.disks))
        if not path:
            raise ValueError('Reconnect this drive first.')
        os.startfile(path)

    def row_commands(self,table,commands):
        def menu(pos):
            target=table.indexAt(pos)
            if not target.isValid():
                return
            if not table.selectionModel().isRowSelected(target.row()):
                table.selectRow(target.row())
            popup=QMenu(table)
            for name,fn in commands:
                popup.addAction(name,lambda checked=False,call=fn:call())
            popup.addSeparator()
            popup.addAction('Copy value',lambda:QApplication.clipboard().setText(str(target.data())))
            popup.exec(table.viewport().mapToGlobal(pos))
            popup.deleteLater()
        table.setContextMenuPolicy(Qt.CustomContextMenu)
        table.customContextMenuRequested.connect(menu)

    def update_bell(self):
        if time.monotonic()>=self.next_prune:
            self.next_prune=time.monotonic()+3600
            self.inbox.prune()
        if self.seen_revision!=self.inbox.revision:
            self.seen_revision=self.inbox.revision
            count=self.inbox.count()
            self.bell.setText(str(count) if count else '')
            self.bell.setToolTip(f'Notifications  ·  {count} unread  ·  Ctrl+Shift+N')
            self.bell.setAccessibleName(f'Notifications, {count} unread')

    def toast_error(self,text):
        self.db.log('Notifications','Windows','Failed',text)
        self.status.setText('Windows could not deliver a notification. Check Windows notification settings.')

    def view_notifications(self):
        self.reveal()
        dlg=Center(self)
        dlg.exec()
        dlg.deleteLater()
        self.update_bell()

    def notice_action(self,n,action):
        if action=='dismiss':
            return
        if n.get('summary'):
            if self.inbox.settings().get('inapp',True):
                self.view_notifications()
            else:
                self.open_page(8)
            return
        if action=='folder' and n['event']=='reports':
            folder=Path(n['path'])
            if not folder.is_absolute() or not folder.is_dir():
                QMessageBox.warning(QApplication.activeModalWidget() or self,'Folder unavailable',f'This report folder is missing or offline.\n\n{folder}\n\nReconnect the drive or generate new reports.')
                return
            os.startfile(str(folder))
            self.inbox.mark(n['id'])
            self.update_bell()
            return
        self.inbox.mark(n['id'])
        self.update_bell()
        if n['event'] in ('version','installed'):
            self.updates.show()
            return
        d=self.db.get('dest',n['dest']) if n['dest'] else None
        if action=='details':
            dlg=QDialog(self)
            dlg.setWindowTitle('Notification details')
            dlg.resize(610,300)
            layout=QVBoxLayout(dlg)
            layout.addWidget(ui.caption(n['title'],'section'))
            layout.addWidget(ui.caption(datetime.fromtimestamp(n['stamp']).strftime('%c')))
            text=QPlainTextEdit()
            text.setReadOnly(True)
            text.setPlainText('\n'.join(filter(None,[n['name'],n['path'],n['detail']])))
            layout.addWidget(text)
            row=line(layout)
            for code,label in actions(n):
                if code!='details':
                    control(row,label,lambda c=code:(dlg.accept(),self.notice_action(n,c)))
            row.addStretch()
            control(row,'Go to page',lambda:(dlg.accept(),self.notice_action(n,'open')),True)
            self.reveal()
            dlg.exec()
            return
        if action=='release':
            webbrowser.open('https://github.com/Subhan-Haider/Branchport/releases')
            return
        if action=='folder' and d:
            os.startfile(owned(d))
            return
        if action=='repo' or n['page']==1:
            self.locate(n['name'])
            return
        self.open_page(n['page'])
        if d:
            self.render()
            self.select_id(self.sync,d['id'])
            self.dest_search.clear()
            self.select_id(self.dest,d['id'])
            if action in ('sync','retry'):
                self.worker.add('Sync',d['id'],'manual')
            elif action=='resolve':
                self.worker.add('Inspect',d['id'],'Review')

    def select_id(self,table,key):
        table.clearSelection()
        for row in range(table.rowCount()):
            item=table.item(row,0)
            if item.data(Qt.UserRole)==key:
                table.selectRow(row)
                table.scrollToItem(item)
                break

    def toggle_sidebar(self):
        self.sidebar.setVisible(self.sidebar.isHidden())
        self.cfg['collapsed']=self.sidebar.isHidden()
        self.db.save('config',self.cfg)

    def focus_search(self):
        box={1:self.search,2:self.query,4:self.dest_search,8:self.event_search}.get(self.nav.currentRow())
        if box:
            box.setFocus()
            box.selectAll()
        else:
            self.palette_search()

    def locate(self,name):
        self.open_page(1)
        self.group.setCurrentIndex(0)
        self.visibility.setCurrentIndex(0)
        self.search.setText(name)
        for row in range(self.repos.rowCount()):
            if self.repos.item(row,0).text()==name:
                self.repos.clearSelection()
                self.repos.selectRow(row)
                self.repos.scrollToItem(self.repos.item(row,0))
                break

    def palette_search(self):
        dlg=QDialog(self)
        dlg.setWindowTitle('Quick search')
        dlg.resize(610,440)
        layout=QVBoxLayout(dlg)
        field=ui.search('Find repositories, pages or commands')
        layout.addWidget(field)
        results=QListWidget()
        layout.addWidget(results)
        layout.addWidget(ui.caption('Enter to open    ·    Esc to close    ·    Ctrl+B to toggle navigation'))
        items=[(self.nav.item(i).text(),lambda i=i:self.open_page(i)) for i in range(self.nav.count())]
        items.extend([('Connect another GitHub account',self.connect_account),('Publishing center',self.publish_center),('Notifications',self.view_notifications),
                      ('Import repository',self.import_url),('Background and startup',self.configure_background),
                      ('Automatic downloads',self.configure_downloads),('View active downloads',self.view_jobs)])
        items.extend((r['name'],lambda n=r['name']:self.locate(n)) for r in self.db.rows('repo'))
        matches=[]
        def filter_items():
            term=field.text().casefold().strip()
            matches[:]=[item for item in items if term in item[0].casefold()][:100]
            results.clear()
            results.addItems([item[0] for item in matches])
            results.setCurrentRow(0)
        def choose():
            if results.currentRow()>=0:
                dlg.accept()
                matches[results.currentRow()][1]()
        field.textChanged.connect(filter_items)
        field.returnPressed.connect(choose)
        results.itemActivated.connect(lambda *_:choose())
        for key,delta in [('Down',1),('Up',-1)]:
            shortcut=QShortcut(QKeySequence(key),field)
            shortcut.setContext(Qt.WidgetShortcut)
            shortcut.activated.connect(lambda step=delta:results.setCurrentRow(max(0,min(results.count()-1,results.currentRow()+step))))
        filter_items()
        field.setFocus()
        dlg.exec()
        dlg.deleteLater()

    def details(self,key):
        r=self.db.get('repo',key)
        if not r:
            return
        dlg=QDialog(self)
        dlg.setWindowTitle('Repository details')
        dlg.resize(630,385)
        layout=QVBoxLayout(dlg)
        layout.addWidget(ui.caption(r['name'],'section'))
        layout.addWidget(ui.caption('   ·   '.join([r['visibility'].capitalize(),r.get('language') or 'No language',
            'Fork' if r.get('fork') else 'Original',r['default'],library.size_text(r['size'])])))
        area=QPlainTextEdit()
        area.setReadOnly(True)
        paths=[d['status']+'    '+d['path'] for d in self.db.rows('dest') if d['repo']==key]
        area.setPlainText((r.get('description') or 'No description')+'\n\nUpdated   '+r['updated']+
            '\nLicense   '+(r.get('license') or 'See repository')+'\n\nLocal copies\n'+('\n'.join(paths) or 'No downloads yet.'))
        layout.addWidget(area)
        row=line(layout)
        control(row,'Open GitHub',lambda:webbrowser.open('https://github.com/'+r['name']))
        control(row,'Releases',lambda:webbrowser.open('https://github.com/'+r['name']+'/releases'))
        row.addStretch()
        control(row,'Download…',lambda:(dlg.accept(),self.download([key])),True)
        dlg.exec()

    def publish_center(self):
        dlg=QDialog(self)
        dlg.setWindowTitle('Publishing center')
        dlg.setMinimumWidth(560)
        layout=QVBoxLayout(dlg)
        layout.setContentsMargins(20,20,20,20)
        layout.addWidget(ui.caption('Publish a local branch','section'))
        choices=library.FilterBox()
        choices.setAccessibleName('Local branch to publish')
        choices.setMinimumHeight(36)
        layout.addWidget(choices)
        chosen=self.sync.ids()
        for d in self.db.rows('dest'):
            r=self.db.get('repo',d['repo'])
            if d.get('last') and not r.get('imported'):
                choices.addItem(r['name']+'  /  '+d.get('branch','')+'    '+d['path'],d['id'])
                if d['id'] in chosen:
                    choices.setCurrentIndex(choices.count()-1)
        if not choices.count():
            choices.addItem('No local branches available')
            choices.setEnabled(False)
        available=choices.isEnabled()
        hint='Review committed changes before pushing. GitHub enforces write access.'
        if not available:
            hint='Download a connected repository first. Imported projects are read-only.'
        elif not self.cfg.get('push'):
            hint='To publish, enable confirmed pushes in Settings. Review is still available.'
        layout.addWidget(ui.caption(hint))
        row=line(layout)
        def go(push):
            self.select_id(self.sync,choices.currentData())
            if self.sync.ids()!=[choices.currentData()]:
                raise ValueError('This local copy is no longer available.')
            dlg.accept()
            self.open_page(3)
            if push:
                self.push()
            else:
                self.inspect(self.sync,'Review')
        control(row,'Review changes',lambda:go(False)).setEnabled(available)
        control(row,'GitHub Releases',lambda:webbrowser.open('https://github.com/'+self.db.get('repo',
            self.db.get('dest',choices.currentData())['repo'])['name']+'/releases')).setEnabled(available)
        row.addStretch()
        control(row,'Push branch…',lambda:go(True),True).setEnabled(available and bool(self.cfg.get('push')))
        dlg.exec()

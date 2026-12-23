"""Public discovery and library actions shared by the main Qt window."""
import json
import webbrowser
from datetime import datetime,timedelta,timezone
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QLineEdit,QComboBox,QSpinBox,QInputDialog,QLabel,
                                QDialog,QVBoxLayout,QDialogButtonBox)
import public
import workspace as ui
from library_view import FilterBox

GROUPS=['All repositories','My GitHub Repositories','Organization Repositories',
        'Imported Public Repositories','Favorites','Recently Downloaded','Archived Projects']

class Explorer:
    def build_explorer(self,row,button,label):
        self.worker.results.connect(self.public_results)
        self.worker.update_notice.connect(self.notify_update)
        self.explore_data={}
        self.explore_filters={}
        v=self.page('')
        self.query=ui.search('Search public repositories')
        self.query.returnPressed.connect(self.find_public)
        self.language=QLineEdit()
        self.language.setPlaceholderText('Language')
        self.topic=QLineEdit()
        self.topic.setPlaceholderText('Topic')
        fields=row(v,self.query,self.language,self.topic,button('Search',self.find_public,True))
        for i,weight in enumerate([3,1,1]):fields.setStretch(i,weight)
        self.stars=QSpinBox()
        self.stars.setRange(0,10000000)
        self.stars.setPrefix('Min stars   ')
        self.fresh=FilterBox()
        self.fresh.addItems(['Any push date','Last week','Last month','Last year'])
        self.order=FilterBox()
        self.order.addItems(['Best match','Most stars','Most forks','Recently updated'])
        open_link=button('Open GitHub',self.open_public)
        row(v,self.stars,self.fresh,self.order,None,open_link)
        self.found=self.grid(v,'Repository|Stars|Language|Source|Updated|Description')
        self.found.horizontalHeader().setSortIndicator(-1,Qt.AscendingOrder)
        self.found.itemSelectionChanged.connect(self.describe)
        self.found.cellDoubleClicked.connect(lambda *_:self.open_public())
        self.about=label('Search by name, topic or language, or import a GitHub URL.','muted')
        self.about.setWordWrap(True)
        self.about.setMaximumHeight(72)
        self.about.setTextInteractionFlags(Qt.TextSelectableByMouse)
        v.addWidget(self.about)
        self.previous=button('Previous',lambda:self.turn(-1))
        self.next_page=button('Next',lambda:self.turn(1))
        self.previous.setEnabled(False)
        self.next_page.setEnabled(False)
        self.page_info=label('','muted')
        add=button('Add to library',lambda:self.add_public(False))
        download=button('Download selected',lambda:self.add_public(True),True)
        row(v,self.previous,self.page_info,self.next_page,None,add,download)
        ui.bind(self.found,(add,0),(download,0),(open_link,1))

    def notify_update(self,text):
        self.db.log('Notification','Repository','Update',text)
        self.status.setText(text)
        if self.cfg.get('notify',True):
            self.tray.showMessage('Branchport',text)

    def import_url(self):
        url,ok=QInputDialog.getText(self,'Import Repository','Public GitHub URL')
        if ok:
            public.repository_name(url)
            self.worker.add('Lookup',url.strip())

    def find_public(self):
        days=[0,7,30,365][self.fresh.currentIndex()]
        since=(datetime.now(timezone.utc).date()-timedelta(days=days)).isoformat() if days else ''
        filters=dict(page=1,name=self.query.text().strip(),language=self.language.text().strip(),
                     topic=self.topic.text().strip(),stars=self.stars.value(),since=since,
                     sort=['','stars','forks','updated'][self.order.currentIndex()])
        self.worker.add('Search',json.dumps(filters))

    def turn(self,delta):
        f=dict(self.explore_filters)
        f['page']+=delta
        self.worker.add('Search',json.dumps(f))

    def public_results(self,kind,data):
        if kind=='Lookup':
            r=data
            dlg=QDialog(self)
            dlg.setWindowTitle('Import Repository')
            dlg.setMinimumWidth(460)
            layout=QVBoxLayout(dlg)
            for text in [r['name'],r['description'] or 'No description',
                         'Owner    '+r['owner']+'     ·     Public     ·     '+(r['language'] or 'Unknown language'),
                         ('Fork' if r['fork'] else 'Original')+'     ·     License    '+r['license'],
                         'Review the original license before using or sharing code.']:
                l=QLabel()
                l.setTextFormat(Qt.PlainText)
                l.setText(text)
                l.setWordWrap(True)
                layout.addWidget(l)
            choices=QDialogButtonBox(QDialogButtonBox.Cancel)
            choices.addButton('Add to library',QDialogButtonBox.ActionRole).clicked.connect(lambda:dlg.done(1))
            choices.addButton('Choose folder…',QDialogButtonBox.ActionRole).clicked.connect(lambda:dlg.done(2))
            choices.rejected.connect(dlg.reject)
            layout.addWidget(choices)
            result=dlg.exec()
            if result:
                self.add_records([r],result==2)
            return
        filters,records,total,partial=data
        self.explore_filters=filters
        self.explore_data={r['id']:r for r in records}
        self.found.clearSelection()
        self.found.fill([(r['id'],r['name'],r['stars'],r['language'],'Fork' if r['fork'] else 'Original',
                          r['updated'][:10],r['description']) for r in records])
        page=filters['page']
        self.page_info.setText(f'Page {page} of {max(1,(total+24)//25)}'+(' · Partial results' if partial else ''))
        self.previous.setEnabled(page>1)
        self.next_page.setEnabled(page*25<total)
        self.about.setText('Select rows to review or download.' if records else 'No matches. Try fewer filters.')

    def describe(self):
        ids=self.found.ids()
        if len(ids)==1 and ids[0] in self.explore_data:
            r=self.explore_data[ids[0]]
            self.about.setText(f"{r['name']}   ·   Public   ·   {r['license']}   ·   {r['default']}\n"+r['description'][:240])
        elif ids:
            self.about.setText(f'{len(ids)} selected. Review each project’s license before reuse.')

    def open_public(self):
        webbrowser.open(self.explore_data[self.selected(self.found)]['url'])

    def add_public(self,download):
        self.add_records([self.explore_data[i] for i in self.selected(self.found,True)],download)

    def add_records(self,records,download):
        base=self.pick() if download else None
        if download and not base:
            return
        for r in records:
            public.remember(self.db,r)
        self.search.clear()
        self.visibility.setCurrentIndex(0)
        self.group.setCurrentIndex(3)
        self.worker.dirty=True
        self.render()
        self.nav.setCurrentRow(1)
        if download:
            self.download([r['id'] for r in records],base)

    def toggle_flag(self,key):
        ids=self.selected(self.repos,True)
        records=[self.db.get('repo',i) for i in ids]
        value=not all(r.get(key) for r in records)
        for r in records:
            r[key]=value
            self.db.save('repo',r)
        self.worker.dirty=True
        self.render()

    def switch_branch(self):
        i=self.selected(self.dest)
        branch,ok=QInputDialog.getText(self,'Switch branch','Remote branch name (see Branches for available names)')
        if ok and branch.strip():
            self.worker.add('Switch',i,branch.strip())

    def groups(self,r,active,recent):
        return [True,r['owner'].lower() in active,r.get('organization'),r.get('imported'),
                r.get('favorite'),r['id'] in recent,r.get('archived') or r.get('local_archive')]

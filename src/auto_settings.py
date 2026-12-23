from PySide6.QtWidgets import (QDialog,QVBoxLayout,QHBoxLayout,QGridLayout,QPushButton,
    QLineEdit,QListWidget,QFileDialog,QMessageBox,QSpinBox)
from core import location,resolve
import automatic
from workspace import Toggle,caption,card

TITLE='Automatically Download New Repositories'

class DownloadSettings(QDialog):
    def __init__(self,parent,db):
        super().__init__(parent)
        self.db=db
        self.setAcceptDrops(True)
        cfg=automatic.settings(db)
        self.setWindowTitle('Automatic downloads')
        self.setMinimumWidth(590)
        main=QVBoxLayout(self)
        main.setContentsMargins(22,20,22,20)
        main.setSpacing(12)
        self.enabled=Toggle(TITLE)
        self.enabled.setChecked(cfg.get('enabled',False))
        main.addWidget(self.enabled)
        main.addWidget(caption('Watch all connected accounts. Existing repositories are skipped.'))
        panel=card(main)
        panel.setSpacing(8)
        grid=QGridLayout()
        panel.addLayout(grid)
        self.flags={}
        for i,(key,name,default) in enumerate([
                ('public','Public repositories',True),('private','Private repositories',False),
                ('organization','Include organizations',False),('fork','Include forks',False),
                ('sync','Keep copies in sync',False),('notify','Notify on download',True)]):
            toggle=Toggle(name)
            toggle.setChecked(cfg.get(key,default))
            self.flags[key]=toggle
            grid.addWidget(toggle,i//2,i%2)
        self.flags['reports']=Toggle('Update CSV, Excel and JSON inventories')
        self.flags['reports'].setChecked(cfg.get('reports',True))
        panel.addWidget(self.flags['reports'])
        timing=QHBoxLayout()
        panel.addLayout(timing)
        timing.addWidget(caption('Check GitHub every','body'))
        timing.addStretch()
        self.interval=QSpinBox()
        self.interval.setRange(1,1440)
        self.interval.setSuffix(' min')
        self.interval.setValue(cfg.get('seconds',900)//60)
        timing.addWidget(self.interval)
        self.exclude=QLineEdit(cfg.get('exclude',''))
        self.exclude.setPlaceholderText('Exclude by name or owner, e.g. demo-*, team/*')
        panel.addWidget(self.exclude)
        actions=QHBoxLayout()
        main.addLayout(actions)
        actions.addWidget(caption('Destination folders','section'))
        actions.addStretch()
        self.folders=cfg.get('folders',[])
        self.paths=QListWidget()
        self.paths.setFixedHeight(92)
        self.paths.setToolTip('Drop local folders here or choose Add folder')
        for folder in self.folders:
            try:
                self.paths.addItem(str(resolve(folder)))
            except (ValueError,OSError):
                self.paths.addItem(folder['path']+'  ·  Unavailable')
        for title,fn in [('Remove',self.remove),('Add folder…',self.browse)]:
            b=QPushButton(title)
            b.clicked.connect(fn)
            b.setAutoDefault(False)
            actions.addWidget(b)
        main.addWidget(self.paths)
        main.addWidget(caption('Drop folders here. Offline drives wait in the queue.'))
        footer=QHBoxLayout()
        main.addLayout(footer)
        footer.addStretch()
        cancel=QPushButton('Cancel')
        cancel.clicked.connect(self.reject)
        footer.addWidget(cancel)
        save=QPushButton('Save downloads')
        save.setObjectName('primary')
        save.clicked.connect(self.save)
        footer.addWidget(save)

    def dragEnterEvent(self,event):
        if event.mimeData().hasUrls() and all(u.isLocalFile() for u in event.mimeData().urls()):
            event.acceptProposedAction()

    def dropEvent(self,event):
        from pathlib import Path
        for url in event.mimeData().urls():
            if url.isLocalFile() and Path(url.toLocalFile()).is_dir():
                self.add_folder(url.toLocalFile())
        event.acceptProposedAction()

    def browse(self):
        path=QFileDialog.getExistingDirectory(self,'Choose a download folder')
        self.add_folder(path)

    def add_folder(self,path):
        if path:
            try:
                folder=location(path)
                if automatic.key(folder) not in map(automatic.key,self.folders):
                    self.folders.append(folder)
                    self.paths.addItem(path)
            except (ValueError,OSError) as e:
                QMessageBox.warning(self,'Folder unavailable',str(e))

    def remove(self):
        i=self.paths.currentRow()
        if i>=0:
            self.paths.takeItem(i)
            self.folders.pop(i)

    def save(self):
        cfg={k:w.isChecked() for k,w in self.flags.items()}
        if self.enabled.isChecked() and (not self.folders or not (cfg['public'] or cfg['private'])):
            QMessageBox.warning(self,'Automatic downloads','Choose a visibility and at least one folder.')
            return
        automatic.configure(self.db,dict(cfg,enabled=self.enabled.isChecked(),folders=self.folders,
            exclude=self.exclude.text(),seconds=self.interval.value()*60))
        self.accept()

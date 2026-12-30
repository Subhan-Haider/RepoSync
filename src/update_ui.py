import ctypes,os,sys,threading,time,subprocess,shutil
from pathlib import Path
from datetime import datetime
from PySide6.QtCore import QObject,Signal,QTimer
from PySide6.QtWidgets import QDialog,QVBoxLayout,QGridLayout,QSpinBox,QProgressBar,QPlainTextEdit,QMessageBox
from inbox_ui import line,control
from library_view import FilterBox
from workspace import Toggle,caption
import updates,github

def install_mode():
    if os.name!='nt' or not getattr(sys,'frozen',False):
        return 'source'
    length=ctypes.c_uint32()
    # A packaged process needs a buffer for its package name.
    if ctypes.windll.kernel32.GetCurrentPackageFullName(ctypes.byref(length),None)==122:
        return 'store'
    if '--portable' in sys.argv:
        return 'portable'
    root=Path(sys.executable).parent
    # Only the Setup installer creates both of these files.
    if not all((root/name).is_file() for name in ('Setup.exe','installed.files')):
        return 'managed'
    return 'shared' if (root/'machine.install').is_file() else 'installed'

class Manager(QObject):
    done=Signal(object)
    progress=Signal(int,int,float)
    def __init__(self,w):
        super().__init__(w)
        self.w=w
        self.db=w.db
        self.mode=install_mode()
        self.cfg=self.db.get('updates',1,dict(id=1))
        self.running=False
        self.stop=threading.Event()
        self.release=self.package=None
        self.status='Ready to check'
        self.percent=0
        self.install=False
        self.next=0
        self.offline=False
        self.errors=0
        self.done.connect(self.complete)
        self.progress.connect(self.advance)
        self.clock=QTimer(self)
        self.clock.timeout.connect(self.tick)
        if self.mode in ('portable','installed','shared') and '--smoke' not in sys.argv:
            self.clock.start(5000)
        self.dialog=None
        self.requested=False
        self.visible=True

    def log(self,state,detail=''):
        self.db.log('Update',github.VERSION,state,detail)

    def tick(self):
        if self.stop.is_set() or self.running or self.mode in ('store','managed'):
            return
        hold=self.w.worker.hold
        if self.offline and not hold:
            self.next=0
        self.offline=bool(hold)
        if self.package and self.install:
            self.w.quit()
            return
        if (self.package and self.mode!='shared' and self.cfg.get('auto') and self.cfg.get('idle',True)
                and time.time()>self.cfg.get('later',0) and not self.dialog and not self.w.isVisible()
                and not self.w.worker.pending and not self.w.worker.active):
            self.install=True
            self.w.quit()
            return
        if not hold and self.cfg.get('check',True) and time.time()>=self.next:
            self.check()

    def check(self,download=False,now=False):
        if self.running or self.stop.is_set() or self.mode in ('store','managed'):
            return
        if self.install:
            return
        self.running=True
        self.requested=now
        self.status='Checking GitHub…'
        self.percent=0
        cfg=self.cfg.copy()
        def run():
            try:
                feed=updates.Feed(self.db)
                m=feed.latest(cfg.get('beta',False))
                package=None
                if m and (download or cfg.get('download',True)):
                    package=feed.download(m,self.progress.emit,self.stop)
                self.done.emit((m,package,None))
            except Exception as e:
                self.done.emit((None,None,str(e) or type(e).__name__))
        self.download_thread=threading.Thread(target=run,daemon=True)
        self.download_thread.start()

    def advance(self,n,total,speed):
        self.percent=int(100*n/total)
        self.status=f'Downloading  {n/1048576:.1f} / {total/1048576:.1f} MB   ·   {speed/1048576:.2f} MB/s'

    def complete(self,result):
        self.running=False
        m,package,error=result
        if error:
            self.requested=False
            self.errors+=1
            self.next=time.time()+min(3600,60*2**min(6,self.errors-1))
            self.status=f'{error} A verified installer is still ready.' if self.package else error
            self.percent=100 if self.package else 0
            self.log('Failed',error)
            return
        self.errors=0
        self.next=time.time()+self.cfg.get('hours',6)*3600
        if package is None and m and self.release and all(
                m.get(key)==self.release.get(key) for key in ('version','sha256','size')):
            package=self.package
        self.release,self.package=m,package
        if m:
            self.cfg['notes']=m['notes']
        self.cfg['last']=datetime.now().strftime('%Y-%m-%d %H:%M')
        self.cfg['latest']=m['version'] if m else github.VERSION
        if m and self.cfg.get('available',True) and self.cfg.get('announced')!=m['version']:
            self.w.inbox.post('version','RepoSync '+m['version'],'Open Software Updates in Settings.')
            self.cfg['announced']=m['version']
        self.db.save('updates',self.cfg)
        self.status='Verified and ready to install' if package else 'Update available' if m else 'Up to date'
        self.percent=100 if package else 0
        self.log(self.status,self.cfg['latest'])
        if self.requested and package:
            self.install_now()

    def handoff(self):
        if self.mode in ('store','managed'):
            return
        if not self.package or not (self.install or self.cfg.get('auto') and self.cfg.get('exit') and time.time()>self.cfg.get('later',0)):
            return
        if not getattr(sys,'frozen',False):
            raise RuntimeError('Install updates from a packaged build.')
        if self.mode=='shared' and not self.install:
            return
        path,sig=self.package
        updates.check_file(path,self.release,sig)
        exe=Path(sys.executable)
        if shutil.disk_usage(exe.parent).free<self.release['size']*5:
            raise RuntimeError('Insufficient space to stage update')
        if self.mode=='shared':
            subprocess.Popen([str(path)],env=dict(os.environ,PYINSTALLER_RESET_ENVIRONMENT='1'))
            self.log('Administrator approval required',self.release['version'])
            return
        marker=path.parent/f'handoff-{os.getpid()}'
        marker.unlink(missing_ok=True)
        args=[str(path),'/upgrade',str(os.getpid()),str(exe.parent),
              'portable' if self.mode=='portable' else 'installed','window' if self.visible else 'tray']
        child=subprocess.Popen(args,env=dict(os.environ,PYINSTALLER_RESET_ENVIRONMENT='1'))
        for _ in range(200):
            if marker.exists():
                self.log('Installing',self.release['version'])
                return
            if child.poll() is not None:
                break
            time.sleep(.05)
        raise RuntimeError('Installer could not start. Current installation retained.')

    def show(self):
        if os.name!='nt':
            import webbrowser
            webbrowser.open('https://github.com/Subhan-Haider/RepoSync/releases')
            return
        if self.mode=='store':
            QMessageBox.information(self.w,'Software Updates','Update RepoSync from the Microsoft Store or the MSIX distribution channel you used to install it.')
            return
        if self.mode=='managed':
            QMessageBox.information(self.w,'Software Updates','Install a newer package from the same source you used to install RepoSync.')
            return
        if self.dialog:
            self.dialog.raise_()
            return
        dlg=self.dialog=QDialog(self.w)
        dlg.setWindowTitle('Software Updates')
        dlg.setMinimumWidth(620)
        layout=QVBoxLayout(dlg)
        layout.setContentsMargins(20,18,20,18)
        layout.setSpacing(10)
        info=caption('','section')
        layout.addWidget(info)
        meta=caption('')
        layout.addWidget(meta)
        status=caption('','body')
        status.setWordWrap(True)
        layout.addWidget(status)
        bar=QProgressBar()
        layout.addWidget(bar)
        row=line(layout)
        check=control(row,'Check for Updates',self.check)
        download=control(row,'Download in Background',lambda:(self.check(True),dlg.accept()))
        install=control(row,'Update Now',self.update_now,True)
        row.addStretch()
        grid=QGridLayout()
        layout.addLayout(grid)
        def save(key,value):
            self.cfg[key]=value
            if key=='beta':
                self.install=False
                self.release=self.package=None
                self.cfg.pop('latest',None)
                self.next=0
                self.status='Channel changed. Check for updates.'
            self.db.save('updates',self.cfg)
            if key in ('hours','check','download','auto'):
                self.next=0
        for i,(key,title,default) in enumerate([
            ('check','Automatically check',True),('download','Automatically download',True),
            ('auto','Automatically install',False),('idle','Install when idle in tray',True),
            ('exit','Install on exit',False),('available','Notify when available',True),
            ('installed','Notify after installation',True)]):
            flag=Toggle(title)
            flag.setChecked(self.cfg.get(key,default))
            flag.toggled.connect(lambda on,k=key:save(k,on))
            grid.addWidget(flag,i//2,i%2)
        row=line(layout)
        row.addWidget(caption('Channel'))
        channel=FilterBox()
        channel.addItems(['Stable','Beta'])
        channel.setCurrentIndex(int(self.cfg.get('beta',False)))
        channel.currentIndexChanged.connect(lambda i:save('beta',bool(i)))
        row.addWidget(channel)
        row.addStretch()
        row.addWidget(caption('Check every'))
        hours=QSpinBox()
        hours.setRange(1,168)
        hours.setSuffix(' hours')
        hours.setValue(self.cfg.get('hours',6))
        hours.valueChanged.connect(lambda n:save('hours',n))
        row.addWidget(hours)
        details=QPlainTextEdit()
        details.setReadOnly(True)
        details.setMaximumHeight(132)
        layout.addWidget(details)
        row=line(layout)
        history=[False]
        def switch(value):
            history[0]=value
            refresh()
        control(row,'View Release Notes',lambda:switch(False))
        control(row,'View Update History',lambda:switch(True))
        row.addStretch()
        def later():
            self.install=self.requested=False
            save('later',time.time()+86400)
            dlg.accept()
        control(row,'Remind Me Later',later)
        control(row,'Close',dlg.accept)
        def refresh():
            m=self.release or {}
            info.setText('RepoSync '+github.VERSION+'     ·     Latest '+self.cfg.get('latest','Unknown'))
            meta.setText('Last check  '+self.cfg.get('last','Never')+(f"     ·     {m['date']}    {m['size']/1048576:.1f} MB" if m else ''))
            status.setText(self.status)
            bar.setVisible(self.running or bool(self.package))
            bar.setRange(0,0 if self.running and not self.percent else 100)
            bar.setValue(self.percent)
            channel.setEnabled(not self.running)
            check.setEnabled(not self.running)
            download.setEnabled(bool(m and not self.package and not self.running))
            install.setEnabled(bool(m and not self.running))
            install.setText('Restart and Install' if self.package else 'Update Now')
            text=m.get('notes',self.cfg.get('notes','No release notes available yet.'))
            if history[0]:
                with self.db.lock:
                    text='\n'.join('   '.join(row) for row in self.db.db.execute("select time,name,status,detail from events where kind='Update' order by rowid desc")) or 'No update history yet.'
            if text!=details.toPlainText():
                details.setPlainText(text)
        timer=QTimer(dlg)
        timer.timeout.connect(refresh)
        timer.start(400)
        refresh()
        dlg.exec()
        timer.stop()
        dlg.deleteLater()
        self.dialog=None

    def update_now(self):
        if self.mode in ('store','managed'):
            return
        if self.package:
            self.install_now()
        else:
            self.check(True,True)

    def install_now(self):
        self.requested=False
        if self.w.worker.has_transient_jobs() and not self.w.ask(
                'Restart and install the update? Queued one-time actions may need to be started again.'):
            return
        self.install=True
        self.tick()

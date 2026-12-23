import ctypes,os,time
from datetime import datetime,timedelta,timezone
from xml.etree import ElementTree as ET
from PySide6.QtCore import QObject,Signal,QTimer
if os.name=='nt':
    import winreg
    from winrt.windows.ui.notifications import ToastNotificationManager,ToastNotification,ToastActivatedEventArgs
    from winrt.windows.data.xml.dom import XmlDocument
from notifications import grouped,quiet

APP='Branchport.Desktop'

def actions(note):
    if note.get('summary'):
        return [('details','View Details')]
    event=note['event']
    result=[]
    if event=='reports' and note.get('path'):
        result.append(('folder','Open Folder'))
    if event in ('new','download','sync','update','conflict','review','failure'):
        result.append(('repo','Open Repository'))
    if note.get('dest') and event in ('sync','download','update','review','conflict'):
        result.append(('folder','Open Folder'))
    if event=='update':
        result.append(('sync','Sync Now'))
    if event=='failure' and note.get('dest'):
        result.append(('retry','Retry Download'))
    if event in ('review','conflict'):
        result.append(('resolve','Resolve Conflict'))
    if event=='version':
        result.append(('release','View Release'))
    return result+[('details','View Details')]

def xml(note,sound):
    root=ET.Element('toast',launch='open')
    binding=ET.SubElement(ET.SubElement(root,'visual'),'binding',template='ToastGeneric')
    ET.SubElement(binding,'text').text=note['title']
    body=note['name'] or note['detail'] or note['path']
    if body:
        ET.SubElement(binding,'text').text=body[:180]
    buttons=ET.SubElement(root,'actions')
    for action,label in actions(note):
        ET.SubElement(buttons,'action',content=label,arguments=action,activationType='foreground')
    ET.SubElement(buttons,'action',content='Dismiss',arguments='dismiss',activationType='system')
    if not sound:
        ET.SubElement(root,'audio',silent='true')
    return ET.tostring(root,encoding='unicode')

class Desktop(QObject):
    activated=Signal(object,str)
    failed=Signal(str)
    def __init__(self,parent,inbox):
        super().__init__(parent)
        self.inbox=inbox
        self.live={}
        self.batch=[]
        self.started=0
        self.notifier=None
        self.timer=QTimer(self)
        self.timer.timeout.connect(self.poll)
        self.timer.start(1500)

    def poll(self):
        now=time.monotonic()
        while not self.inbox.desktop.empty():
            if not self.batch:
                self.started=now
            self.batch.append(self.inbox.desktop.get())
        for key,(expires,toast,tokens) in list(self.live.items()):
            if now>=expires:
                toast.remove_activated(tokens[0])
                toast.remove_failed(tokens[1])
                del self.live[key]
        if not self.batch or now-self.started<2 or (self.parent().worker.pending and now-self.started<60):
            return
        batch,self.batch=self.batch,[]
        cfg=self.inbox.settings()
        if quiet(cfg) or not self.parent().cfg.get('notify',True):
            return
        for note in grouped(batch):
            try:
                self.send(note,cfg.get('sound',True))
            except Exception as e:
                self.failed.emit(str(e))

    def send(self,note,sound):
        if os.name!='nt':
            tray=self.parent().tray
            if tray.isSystemTrayAvailable() and tray.supportsMessages():
                tray.showMessage(note['title'],note['name'] or note['detail'] or note['path'])
            return
        if not self.notifier:
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER,'Software\\Classes\\AppUserModelId\\'+APP) as key:
                winreg.SetValueEx(key,'DisplayName',0,winreg.REG_SZ,'Branchport')
                winreg.SetValueEx(key,'ShowInSettings',0,winreg.REG_DWORD,1)
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP)
            self.notifier=ToastNotificationManager.create_toast_notifier(APP)
        doc=XmlDocument()
        doc.load_xml(xml(note,sound))
        toast=ToastNotification(doc)
        toast.tag=note['id'][:16]
        toast.expiration_time=datetime.now(timezone.utc)+timedelta(hours=12)
        def activate(sender,args):
            try:
                action=ToastActivatedEventArgs._from(args).arguments
            except Exception:
                action='open'
            self.activated.emit(note,action)
        tokens=(toast.add_activated(activate),toast.add_failed(lambda sender,args:self.failed.emit(str(args.error_code))))
        self.live[toast.tag]=(time.monotonic()+43200,toast,tokens)
        self.notifier.show(toast)

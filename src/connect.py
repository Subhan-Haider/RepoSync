"""One cancelable browser authorization session per dialog."""
import queue, threading, time
from PySide6.QtCore import Qt,QTimer,QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QApplication,QDialog,QLabel,QPushButton,QVBoxLayout,QHBoxLayout
import device,vault

class Connect(QDialog):
    def __init__(self,parent):
        super().__init__(parent)
        self.setWindowTitle('Connect GitHub')
        self.setFixedWidth(462)
        self.profile=None
        self.stop=threading.Event()
        self.timer=QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.finished.connect(self.finish)
        layout=QVBoxLayout(self)
        layout.setContentsMargins(28,26,28,24)
        layout.setSpacing(14)
        def text(value,style=''):
            widget=QLabel(value)
            widget.setTextFormat(Qt.PlainText)
            widget.setWordWrap(True)
            widget.setObjectName(style)
            layout.addWidget(widget)
            return widget
        text('Connect your GitHub account','heading')
        text('Copy this code and enter it at github.com/login/device. Review the permissions on GitHub, then return here.','muted')
        self.code=text('','metric')
        self.code.setAlignment(Qt.AlignCenter)
        self.code.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.code.setStyleSheet('border:1px solid #E8EAED;border-radius:8px;padding:14px;letter-spacing:3px')
        self.status=text('')
        self.clock=text('','muted')
        buttons=QHBoxLayout()
        layout.addLayout(buttons)
        def action(title,fn):
            b=QPushButton(title)
            b.setAutoDefault(False)
            b.clicked.connect(fn)
            buttons.addWidget(b)
            return b
        action('Cancel',self.reject)
        buttons.addStretch()
        self.copy=action('Copy Code',self.copy_code)
        self.open_button=action('Open GitHub',self.open_browser)
        self.retry=action('Retry',self.start)
        for b in (self.open_button,self.retry):
            b.setObjectName('primary')
        self.start()

    def start(self):
        self.stop.set()
        self.stop=threading.Event()
        self.events=queue.Queue()
        self.deadline=None
        self.clock.hide()
        self.code.hide()
        self.copy.hide()
        self.open_button.hide()
        self.retry.hide()
        self.status.setText('Requesting a secure code from GitHub…')
        threading.Thread(target=self.exchange,args=(self.stop,self.events),daemon=True).start()
        self.timer.start(150)

    @staticmethod
    def exchange(stop,events):
        try:
            result=device.authorize(stop,lambda code,end:events.put(('code',(code,end))),
                                    lambda msg:events.put(('status',msg)))
            if result and not stop.is_set():
                events.put(('done',result))
        except RuntimeError as e:
            events.put(('error',str(e)))
        except Exception:
            events.put(('error','Unable to complete the request. Check your connection and retry.'))

    def finish(self,*args):
        self.stop.set()
        self.timer.stop()

    def tick(self):
        if self.deadline:
            left=max(0,int(self.deadline-time.monotonic()))
            self.clock.setText(f'Code expires in {left//60}:{left%60:02d}')
        try:
            kind,data=self.events.get_nowait()
        except queue.Empty:
            return
        if kind=='code':
            code,self.deadline=data
            self.code.setText(code)
            for w in (self.code,self.copy,self.open_button,self.clock):
                w.show()
            self.status.setText('Waiting for approval on GitHub…')
            self.adjustSize()
            self.open_browser()
        elif kind=='status':
            self.status.setText(data)
        elif kind=='done':
            profile,token=data
            try:
                vault.save(profile['id'],token)
            except RuntimeError as err:
                self.fail(str(err))
                return
            self.profile=profile
            self.accept()
        else:
            self.fail(data)

    def fail(self,message):
        self.finish()
        for w in (self.code,self.clock,self.copy,self.open_button):
            w.hide()
        self.status.setText(message)
        self.retry.show()
        self.adjustSize()

    def open_browser(self):
        if not QDesktopServices.openUrl(QUrl(device.VERIFY)):
            self.status.setText('Open https://github.com/login/device in your browser.')

    def copy_code(self):
        QApplication.clipboard().setText(self.code.text())
        self.status.setText('Code copied. Approve Branchport on GitHub.')

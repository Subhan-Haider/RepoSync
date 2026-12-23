from PySide6.QtWidgets import (QDialog,QVBoxLayout,QHBoxLayout,QGridLayout,QPushButton,QSpinBox)
from workspace import Toggle,caption,card

class BackgroundSettings(QDialog):
    def __init__(self,parent):
        super().__init__(parent)
        self.setWindowTitle('Background & Startup')
        self.setMinimumWidth(610)
        main=QVBoxLayout(self)
        main.setContentsMargins(22,20,22,20)
        main.setSpacing(12)
        cfg=parent.cfg
        self.flags={}
        for title,options in [
            ('Background & Startup',[('background','Run in background',True),('startup','Start with Windows',False),
                ('minimized','Start minimized',False),('close_tray','Close to system tray',True),
                ('recover','Recover after a crash',False),('resume','Resume after sleep',True)]),
            ('Power and network',[('metered','Pause on metered Wi-Fi or data',False),
                ('battery','Pause on battery',False),('notify','Background notifications',True)])]:
            panel=card(main,title)
            grid=QGridLayout()
            grid.setHorizontalSpacing(22)
            panel.addLayout(grid)
            for i,(key,text,default) in enumerate(options):
                box=Toggle(text)
                box.setChecked(cfg.get(key,default))
                self.flags[key]=box
                grid.addWidget(box,i//2,i%2)
        self.flags['background'].toggled.connect(self.dependencies)
        self.dependencies(self.flags['background'].isChecked())
        panel=card(main,'Git transfer limits')
        self.numbers={}
        for key,title,minimum,maximum,value,suffix in [
                ('parallel','Simultaneous downloads',1,6,1,''),
                ('cpu','Git CPU limit',5,100,100,' %'),
                ('bandwidth','Shared GitHub transfer speed',0,1048576,0,' KiB/s')]:
            row=QHBoxLayout()
            panel.addLayout(row)
            row.addWidget(caption(title,'body'))
            row.addStretch()
            box=QSpinBox()
            box.setRange(minimum,maximum)
            box.setSuffix(suffix)
            if not minimum:
                box.setSpecialValueText('Unlimited')
            box.setValue(cfg.get(key,value))
            box.setMinimumWidth(155)
            self.numbers[key]=box
            row.addWidget(box)
        main.addWidget(caption('Windows sign-in starts silently. Pause and Exit let active transfers finish.'))
        row=QHBoxLayout()
        main.addLayout(row)
        row.addStretch()
        for title,fn in [('Cancel',self.reject),('Save changes',self.accept)]:
            b=QPushButton(title)
            b.clicked.connect(fn)
            row.addWidget(b)
        b.setObjectName('primary')

    def dependencies(self,on):
        for name in ('startup','close_tray','minimized','recover'):
            self.flags[name].setEnabled(on)

    def values(self):
        return {**{k:w.isEnabled() and w.isChecked() for k,w in self.flags.items()},
                **{k:w.value() for k,w in self.numbers.items()}}

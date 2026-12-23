"""Sidebar identity. Only the public avatar is requested, without credentials."""
from PySide6.QtCore import Qt, QUrl, QSize
from PySide6.QtGui import QIcon, QColor, QPainter, QPainterPath, QPixmap
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkRequest
from PySide6.QtWidgets import QPushButton

class ProfileButton(QPushButton):
    def __init__(self, parent):
        super().__init__(parent)
        self.account_id = None
        self.setCursor(Qt.PointingHandCursor)
        self.setObjectName('identity')
        self.setIconSize(QSize(32,32))
        self.network = QNetworkAccessManager(self)
        self.network.finished.connect(self.loaded)
        self.request = None

    def display(self, account):
        self.setVisible(bool(account))
        key = account['id'] if account else None
        if key == self.account_id:
            return
        self.account_id = key
        old, self.request = self.request, None
        if old is not None:
            old.abort()
        if not account:
            self.setText('')
            self.setIcon(QIcon())
            return
        login = account.get('login') or key
        self.setText(self.fontMetrics().elidedText('@'+login, Qt.ElideRight, 118))
        self.setToolTip((account.get('name') or login)+'  ·  @'+login+'\nOpen GitHub profile')
        self.draw_avatar(login[0].upper())
        uid = account.get('github_id')
        url = QUrl('https://avatars.githubusercontent.com/')
        url.setPath('/u/'+str(uid) if isinstance(uid,int) else '/'+login)
        url.setQuery('s=96')
        req = QNetworkRequest(url)
        req.setTransferTimeout(10000)
        req.setAttribute(QNetworkRequest.RedirectPolicyAttribute,QNetworkRequest.SameOriginRedirectPolicy)
        self.request = self.network.get(req)

    def loaded(self, reply):
        reply.deleteLater()
        if reply is not self.request:
            return
        self.request = None
        picture = QPixmap()
        if reply.bytesAvailable() <= 1048576 and picture.loadFromData(reply.readAll()):
            self.draw_avatar('',picture)

    def draw_avatar(self, initial, picture=None):
        tile=QPixmap(96,96)
        tile.fill(Qt.transparent)
        painter=QPainter(tile)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setRenderHint(QPainter.SmoothPixmapTransform)
        path=QPainterPath()
        path.addEllipse(0,0,96,96)
        painter.setClipPath(path)
        if picture is None:
            painter.fillRect(tile.rect(),QColor('#EAF0FD'))
            painter.setPen(QColor('#315DAE'))
            font=self.font()
            font.setPixelSize(42)
            painter.setFont(font)
            painter.drawText(tile.rect(),Qt.AlignCenter,initial)
        else:
            painter.drawPixmap(tile.rect(),picture)
        painter.end()
        self.setIcon(QIcon(tile))

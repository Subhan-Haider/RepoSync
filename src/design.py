from pathlib import Path
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QPalette,QColor,QPainter
import library_view as library

SPACE=(4,8,12,16,20,24)
RADIUS=6
ACCENT='#4778DB'
MUTED='#606B7B'
def skeleton(view):
    p=QPainter(view)
    for i in range(5):
        for start,width in [(12,.32),(.4*view.width(),.16),(.65*view.width(),.23)]:
            p.fillRect(int(start),16+i*42,int(view.width()*width),10,view.palette().alternateBase())
    p.end()

def apply(window,light):
        icons=(Path(__file__).resolve().parent / "icons").as_posix()
        mode="light" if light else "dark"
        bg,rail,card,ink,muted,line,alt=('#FFFFFF','#F7F8FA','#FFFFFF','#202124',MUTED,'#E1E5EB','#FAFAFA') if light else ('#121417','#181B20','#20242A','#F0F3F7','#B6C0CE','#39414C','#262B33')
        selected='#EAF0FD' if light else '#253857'
        emphasis='#315DAE' if light else '#B1CDFF'
        field=card if light else '#191D23'
        thumb='#B8C2D0' if light else '#606D80'
        app_palette=QApplication.style().standardPalette()
        for role,color in [(QPalette.AlternateBase,alt),(QPalette.PlaceholderText,muted),(QPalette.Window,bg),(QPalette.WindowText,ink),(QPalette.Text,ink),
                           (QPalette.ToolTipBase,card),(QPalette.ToolTipText,ink),(QPalette.Link,emphasis),(QPalette.Base,card),(QPalette.Button,card),(QPalette.ButtonText,ink),
                           (QPalette.Highlight,ACCENT),(QPalette.HighlightedText,'#ffffff')]:
            app_palette.setColor(role,QColor(color))
        QApplication.setPalette(app_palette)
        for index,path in enumerate(library.PATHS):
            window.nav.item(index).setIcon(library.icon(path,muted))
        QApplication.instance().setStyleSheet(f'''
        QWidget {{color:{ink}; font:10pt "Inter";background:{bg}}}
        QFrame#rail,QFrame#rail QListWidget,QMenu {{background:{rail};border:none}}
        QLabel,QCheckBox {{background:transparent}}
        QFrame#rail {{border-right:1px solid {line}}}
        QPushButton:disabled {{color:{muted};background:{alt}}}
        QScrollBar:horizontal {{height:10px;background:{alt}}}
        QScrollBar:vertical {{width:10px;background:{alt}}}
        QScrollBar::handle {{background:{thumb};border-radius:4px;min-width:25px;min-height:25px}}
        QScrollBar::add-line,QScrollBar::sub-line {{width:0;height:0}}
        QLabel#brand,QLabel#section {{font-size:11pt;font-weight:650}}
        QLabel#metric,QLabel#heading {{font-size:15pt;font-weight:650}}
        QLabel#muted {{color:{muted};font-size:9.5pt}}
        QListWidget,QFrame#card,QTableWidget,QTextEdit,QPlainTextEdit,QLineEdit,QComboBox,QAbstractSpinBox,QPushButton {{
          background:{card};border:1px solid {line};border-radius:{RADIUS}px;padding:6px;alternate-background-color:{alt}}}
        QTableWidget {{padding:0px}}
        QPushButton {{padding:6px 10px;font-weight:500}}
        QPushButton#identity {{background:transparent;border:none;text-align:left;padding:6px 3px}}
        QPushButton#identity:hover {{background:{selected}}}
        QPushButton:hover,QMenu::item:selected {{background:{selected};color:{emphasis}}}
        QPushButton#primary {{background:#3765C5;color:white;border:1px solid #3765C5}}
        QPushButton#primary:disabled {{background:{selected};color:{muted}}}
        QPushButton::menu-indicator {{subcontrol-position:right center;right:6px}}
        QPushButton:has-menu {{padding-right:22px}}
        QMenu {{padding:5px;border:1px solid {line}}}
        QMenu::item {{padding:7px 22px 7px 28px}}
        FilterBox::drop-down {{border:0;width:22px;background:transparent}}
        FilterBox::down-arrow {{image:none;width:0px;height:0px}}
        FilterBox {{padding-right:20px}}
        QPushButton:focus,QTableWidget:focus,QAbstractSpinBox:focus,QLineEdit:focus,QComboBox:focus {{border-color:{ACCENT}}}
        QListWidget {{outline:0}}
        QPushButton#primary:hover {{background:#3967BD}}
        QListWidget::item {{padding:7px 9px;margin:1px;border-radius:5px}}
        QListWidget::item:selected,QTableWidget::item:selected {{background:{selected};color:{emphasis}}}
        QListWidget::item:hover:!selected {{background:{card}}}
        QHeaderView::section {{background:{alt};color:{muted};border:none;padding:7px;text-align:left}}
        QTableWidget::item {{padding-left:6px;border-bottom:1px solid {line}}}
        QProgressBar {{background:{alt};color:{ink};border-radius:4px;text-align:center}}
        QProgressBar::chunk {{background:{ACCENT};border-radius:4px}}
        QLabel#body {{font-weight:500}}
        QFrame#card {{border-radius:{RADIUS}px}}
        QFrame#card QLabel {{background:transparent}}
        QCheckBox {{spacing:8px;min-height:22px}}
        QCheckBox::indicator {{width:16px;height:16px}}
        QLineEdit,QSpinBox,FilterBox {{min-height:19px}}
        QTableWidget {{outline:none}}
        QMenu::item {{padding:7px 22px}}
        QToolTip {{color:{ink};background:{card};border:1px solid {line};padding:5px}}
        QLabel#deviceCode {{font-size:16pt;font-weight:650;border:1px solid {line};border-radius:{RADIUS}px;padding:12px;letter-spacing:3px}}
        QFrame#rail QListWidget {{border:0;padding:0}}
        QLabel#railCaption {{color:{muted};font-size:8pt;font-weight:600;padding:4px 8px}}
        QFrame#railDivider {{background:{line};border:none}}
        QListWidget#railNav {{background:transparent;outline:0}}
        QLabel#railKey {{color:{muted};background:{rail};border:1px solid {line};border-radius:4px;font-size:8pt;padding:2px 4px}}
        QPushButton#railExit {{background:transparent;border:1px solid transparent;padding:2px}}
        QPushButton#railExit:hover,QPushButton#railExit:focus {{background:{selected};border-color:{line}}}
        QPushButton#railSearch {{text-align:left;background:{card};padding:8px 10px}}
        QPushButton#railTool {{text-align:left;background:transparent;border:1px solid transparent;padding:7px 10px}}
        QPushButton#railTool:hover {{background:{selected};border-color:{line}}}
        QPushButton#summaryTile {{background:{card};border:1px solid {line};border-radius:7px;padding:0}}
        QPushButton#summaryTile:hover,QPushButton#summaryTile:focus {{border-color:{ACCENT};background:{alt}}}
        QPushButton#summaryTile:pressed {{background:{selected}}}
        QLabel#summaryIcon {{background:{selected};border-radius:6px}}
        QLabel#summaryTitle {{font-size:9.5pt;font-weight:550;color:{muted}}}
        QLabel#summaryValue {{font-size:18pt;font-weight:650;color:{ink}}}
        QLabel#summaryDetail {{font-size:9pt;color:{muted}}}
        QAbstractSpinBox {{padding:5px 25px 5px 8px;min-height:20px}}
        QAbstractSpinBox::up-button,QAbstractSpinBox::down-button {{
          subcontrol-origin:border; width:22px; height:13px; margin:2px 2px 0 0;
          border:0; border-radius:4px; background:transparent;
        }}
        QAbstractSpinBox::up-button {{subcontrol-position:top right}}
        QAbstractSpinBox::down-button {{subcontrol-position:bottom right;margin:0 2px 2px 0}}
        QAbstractSpinBox::up-button:hover,QAbstractSpinBox::down-button:hover {{background:{selected}}}
        QAbstractSpinBox::up-button:pressed,QAbstractSpinBox::down-button:pressed {{background:{ACCENT}}}
        QAbstractSpinBox::up-arrow {{image:url("{icons}/up-{mode}.svg");width:14px;height:14px}}
        QAbstractSpinBox::down-arrow {{image:url("{icons}/down-{mode}.svg");width:14px;height:14px}}
        QTimeEdit {{min-height:20px}}
        QLineEdit,QPlainTextEdit,QAbstractSpinBox,QComboBox {{background:{field};placeholder-text-color:{muted}}}
        QAbstractSpinBox QLineEdit {{background:transparent;border:none;padding:0}}
        QComboBox QAbstractItemView {{background:{card};color:{ink};border:1px solid {line};selection-background-color:{selected};selection-color:{emphasis}}}
        QHeaderView,QTableCornerButton::section {{background:{alt};border:none}}
        QMenu::separator {{height:1px;background:{line};margin:4px 8px}}
        QMenu::item:disabled,QAbstractSpinBox:disabled,QComboBox:disabled {{color:{muted};background:{alt}}}
        QDialog QPushButton:default {{border-color:{emphasis}}}
        ''')

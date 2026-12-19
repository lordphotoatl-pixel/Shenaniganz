"""Shared frameless 'windowless' chrome for Shenaniganz apps.

apply(win, title, ...) turns any top-level QMainWindow or QWidget into a
frameless, translucent, rounded window with a custom drag title bar
(minimize / maximize / close) and edge resizing. Theme colors are passed in
so each app keeps its own look.
"""
from PySide6.QtWidgets import (QWidget, QFrame, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QGraphicsDropShadowEffect, QMainWindow, QMenuBar, QStatusBar, QSizePolicy)
from PySide6.QtCore import Qt, QObject, QEvent
from PySide6.QtGui import QColor, QPixmap, QCursor

GRIP = 8  # px edge band for resizing


def _css(bg, fg, line, close):
    return f"""
QFrame#chromeRoot {{ background:{bg}; border:1px solid {line}; border-radius:16px; }}
QWidget#chromeBar {{ background:transparent; }}
QFrame#chromeHair {{ background:{line}; border:none; max-height:1px; min-height:1px; }}
QLabel#chromeTitle {{ color:{fg}; font-weight:700; font-size:13px; letter-spacing:.3px; background:transparent; }}
QPushButton#chromeBtn, QPushButton#chromeClose {{ background:transparent; border:none; color:{fg};
    font-size:14px; border-radius:8px; }}
QPushButton#chromeBtn:hover {{ background: rgba(127,127,127,0.20); }}
QPushButton#chromeClose:hover {{ background:{close}; color:#ffffff; }}
"""


class _Bar(QWidget):
    def __init__(self, win, title, icon, fg, maximizable):
        super().__init__()
        self.win = win
        self.setObjectName("chromeBar")
        self.setFixedHeight(46)
        h = QHBoxLayout(self); h.setContentsMargins(14, 8, 8, 8); h.setSpacing(8)
        if icon:
            px = QPixmap(icon)
            if not px.isNull():
                lb = QLabel(); lb.setPixmap(px.scaled(20, 20, Qt.KeepAspectRatio, Qt.SmoothTransformation))
                lb.setStyleSheet("background:transparent"); h.addWidget(lb)
        t = QLabel(title); t.setObjectName("chromeTitle"); h.addWidget(t)
        h.addStretch()
        mn = QPushButton("\u2013"); mn.setObjectName("chromeBtn"); mn.setFixedSize(34, 26)
        mn.clicked.connect(win.showMinimized); h.addWidget(mn)
        if maximizable:
            mx = QPushButton("\u25a2"); mx.setObjectName("chromeBtn"); mx.setFixedSize(34, 26)
            mx.clicked.connect(self._toggle_max); h.addWidget(mx)
        cl = QPushButton("\u2715"); cl.setObjectName("chromeClose"); cl.setFixedSize(34, 26)
        cl.clicked.connect(win.close); h.addWidget(cl)
        self._maximizable = maximizable

    def _toggle_max(self):
        self.win.showNormal() if self.win.isMaximized() else self.win.showMaximized()

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton and not self.win.isMaximized():
            hnd = self.win.windowHandle()
            if hnd:
                hnd.startSystemMove()

    def mouseDoubleClickEvent(self, e):
        if self._maximizable:
            self._toggle_max()


class _Resizer(QObject):
    """Edge-resize for a frameless top-level, via startSystemResize."""
    def __init__(self, win):
        super().__init__(win)
        self.win = win
        win.setMouseTracking(True)

    def _edge(self, gp):
        r = self.win.geometry()
        x = gp.x() - r.x(); y = gp.y() - r.y()
        w = r.width(); h = r.height(); m = GRIP + 4
        edge = Qt.Edge(0)
        if x <= m: edge |= Qt.LeftEdge
        if x >= w - m: edge |= Qt.RightEdge
        if y <= m: edge |= Qt.TopEdge
        if y >= h - m: edge |= Qt.BottomEdge
        return edge

    def eventFilter(self, o, e):
        try:
            if self.win.isMaximized():
                return False
        except RuntimeError:
            return False  # window being torn down
        t = e.type()
        if t == QEvent.MouseMove:
            edge = self._edge(e.globalPosition().toPoint())
            cur = {int(Qt.LeftEdge): Qt.SizeHorCursor, int(Qt.RightEdge): Qt.SizeHorCursor,
                   int(Qt.TopEdge): Qt.SizeVerCursor, int(Qt.BottomEdge): Qt.SizeVerCursor,
                   int(Qt.LeftEdge | Qt.TopEdge): Qt.SizeFDiagCursor,
                   int(Qt.RightEdge | Qt.BottomEdge): Qt.SizeFDiagCursor,
                   int(Qt.RightEdge | Qt.TopEdge): Qt.SizeBDiagCursor,
                   int(Qt.LeftEdge | Qt.BottomEdge): Qt.SizeBDiagCursor}.get(int(edge))
            if cur is not None:
                self.win.setCursor(cur)
            else:
                self.win.unsetCursor()
        elif t == QEvent.MouseButtonPress and e.button() == Qt.LeftButton:
            edge = self._edge(e.globalPosition().toPoint())
            if int(edge):
                hnd = self.win.windowHandle()
                if hnd:
                    hnd.startSystemResize(edge)
                    return True
        return False


def apply(win, title, icon=None, bg="#0c0f0e", fg="#e8f0ea", line="#1e2b22",
          close="#e0463c", maximizable=False, margin=12):
    """Wrap a top-level window in frameless chrome. Returns the root QFrame."""
    menubar = win.findChild(QMenuBar) if isinstance(win, QMainWindow) else None
    statusbar = win.findChild(QStatusBar) if isinstance(win, QMainWindow) else None

    if isinstance(win, QMainWindow):
        body = win.takeCentralWidget()
    else:
        body = QWidget()
        old = win.layout()
        if old is not None:
            body.setLayout(old)
        else:
            body = None

    root = QFrame(); root.setObjectName("chromeRoot")
    v = QVBoxLayout(root); v.setContentsMargins(0, 0, 0, 0); v.setSpacing(0)
    v.addWidget(_Bar(win, title, icon, fg, maximizable))
    if menubar is not None:
        menubar.setParent(root); menubar.setStyleSheet("background:transparent")
        v.addWidget(menubar)
    hair = QFrame(); hair.setObjectName("chromeHair"); v.addWidget(hair)
    if body is not None:
        body.setParent(root); v.addWidget(body, 1)
    if statusbar is not None:
        statusbar.setParent(root); v.addWidget(statusbar)

    sh = QGraphicsDropShadowEffect(root); sh.setBlurRadius(46); sh.setOffset(0, 10)
    sh.setColor(QColor(0, 0, 0, 170)); root.setGraphicsEffect(sh)

    outer = QWidget()
    o = QVBoxLayout(outer); o.setContentsMargins(margin, margin, margin, margin + 2); o.setSpacing(0)
    o.addWidget(root)

    if isinstance(win, QMainWindow):
        win.setCentralWidget(outer)
    else:
        lay = QVBoxLayout(win); lay.setContentsMargins(0, 0, 0, 0); lay.setSpacing(0)
        lay.addWidget(outer)

    win.setWindowFlag(Qt.FramelessWindowHint, True)
    win.setAttribute(Qt.WA_TranslucentBackground, True)
    win.setStyleSheet((win.styleSheet() or "") + _css(bg, fg, line, close))
    rz = _Resizer(win); win.installEventFilter(rz); win._chrome_rz = rz
    return root

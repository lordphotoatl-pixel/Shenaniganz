"""Peek: capture card viewer. Double-click to launch (needs Python 3)."""
import math, os, subprocess, sys, time, traceback


def popup(title, text):
    import tkinter as tk
    from tkinter import messagebox
    root = tk.Tk(); root.withdraw()
    messagebox.showinfo(title, text)
    root.destroy()


try:
    import PySide6
except ImportError:
    popup("Peek", "First launch: press OK to download the video engine (PySide6).\n"
                       "It can take a few minutes. Peek opens when it's done.")
    exe = sys.executable.replace("pythonw.exe", "python.exe")
    if subprocess.call([exe, "-m", "pip", "install", "PySide6"]) != 0:
        popup("Peek", "The download failed. Check your internet, then run:\npip install PySide6")
        sys.exit(1)

from PySide6.QtCore import Qt, QTimer, QPointF, QRectF, QSizeF, QStandardPaths, QSettings
import base64 as _b64
from PySide6.QtGui import QIcon
PEEK_LOGO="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"
_IMPORT_ORIG=1  # keep below
from PySide6.QtGui import QColor, QCursor, QPainter, QShortcut, QKeySequence, QFont
from PySide6.QtWidgets import (QApplication, QWidget, QFrame, QLabel, QPushButton, QComboBox,
    QSlider, QVBoxLayout, QHBoxLayout, QGraphicsView, QGraphicsScene)
from PySide6.QtMultimedia import QMediaDevices, QCamera, QMediaCaptureSession, QAudioSource, QAudioSink
from PySide6.QtMultimediaWidgets import QGraphicsVideoItem
from PySide6.QtOpenGLWidgets import QOpenGLWidget

PINK, LIME = "#ff3d8b", "#c6ff3d"
STYLE = f"""
QWidget {{ color: white; font: 12px 'Segoe UI'; }}
QFrame#glass {{ background: rgba(12,12,14,135); border: 1px solid rgba(255,255,255,45); border-radius: 18px; }}
QComboBox, QPushButton {{ background: rgba(255,255,255,28); border: 1px solid rgba(255,255,255,45);
  border-radius: 13px; padding: 7px 12px; font-weight: 600; }}
QPushButton:hover {{ background: {LIME}; color: black; }}
QPushButton#go {{ background: {PINK}; color: white; }}
QComboBox QAbstractItemView {{ background: #18181b; selection-background-color: {PINK}; }}
QSlider::groove:horizontal {{ height: 4px; background: rgba(255,255,255,60); }}
QSlider::handle:horizontal {{ width: 14px; margin: -5px 0; border-radius: 7px; background: {PINK}; }}
"""


class Eyes(QWidget):
    message = "Plug in your capture card, then press Start."

    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), QColor("#09090a"))
        cx, cy = self.width() / 2 + 120, self.height() / 2 - 40
        mouse = self.mapFromGlobal(QCursor.pos())
        squash = 0.1 if time.time() % 4 < 0.15 else 1.0
        p.setPen(Qt.NoPen)
        for x in (cx - 70, cx + 70):
            p.setBrush(QColor("white")); p.drawEllipse(QPointF(x, cy), 58, 68 * squash)
            a = math.atan2(mouse.y() - cy, mouse.x() - x)
            pupil = QPointF(x + 22 * math.cos(a), cy + 28 * squash * math.sin(a))
            for color, r in ((PINK, 30), ("black", 24)):
                p.setBrush(QColor(color)); p.drawEllipse(pupil, r, r * squash)
            p.setBrush(QColor("white")); p.drawEllipse(pupil + QPointF(8, -9 * squash), 7, 7 * squash)
        p.setPen(QColor("white")); p.setFont(QFont("Segoe UI", 12))
        p.drawText(QRectF(cx - 260, cy + 100, 520, 80), Qt.AlignHCenter | Qt.TextWordWrap, self.message)


class App(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Peek")
        _p=__import__("PySide6.QtGui",fromlist=["QPixmap"]).QPixmap(); _p.loadFromData(_b64.b64decode(PEEK_LOGO)); self.setWindowIcon(QIcon(_p)); self.resize(1280, 720); self.setMinimumSize(640, 520)
        self.camera = self.source = self.sink = None
        self.frames = 0; self.pinned_off = False; self.started = 0
        self.settings = QSettings("Shenaniganz", "Peek")

        scene = QGraphicsScene(self)
        self.video = QGraphicsVideoItem(); scene.addItem(self.video)
        self.view = QGraphicsView(scene, self)
        self.view.setViewport(QOpenGLWidget())
        self.view.setFrameShape(QFrame.NoFrame); self.view.setBackgroundBrush(QColor("black"))
        self.view.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.view.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.session = QMediaCaptureSession(self); self.session.setVideoOutput(self.video)
        self.video.videoSink().videoFrameChanged.connect(self.count)
        self.eyes = Eyes(self)

        self.side = QFrame(self, objectName="glass"); side = QVBoxLayout(self.side)
        title = QLabel("Peek"); title.setStyleSheet(f"font-size:28px;font-weight:900;color:{PINK}")
        self.stats = QLabel("Not running"); self.stats.setStyleSheet(f"color:{LIME}")
        side.addWidget(title); side.addWidget(self.stats)

        def combo(name):
            box = QComboBox(); box.setMinimumContentsLength(18)
            box.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
            side.addWidget(QLabel(name)); side.addWidget(box)
            return box
        self.cams, self.formats = combo("Video"), combo("Resolution and FPS")
        self.mics, self.outs = combo("Audio input"), combo("Speakers")
        self.fit = combo("Picture"); self.fit.addItems(["Fit", "Fill", "Stretch"])
        side.addWidget(QLabel("Volume"))
        self.volume = QSlider(Qt.Horizontal); self.volume.setRange(0, 100); self.volume.setValue(100)
        side.addWidget(self.volume)
        side.addWidget(QLabel("Screenshots save to"))
        self.folder_lbl = QLabel(self._save_dir()); self.folder_lbl.setWordWrap(True); self.folder_lbl.setStyleSheet("color:#8ecbff;font-size:11px")
        side.addWidget(self.folder_lbl)
        frow = QHBoxLayout()
        _ch = QPushButton("Change\u2026"); _ch.clicked.connect(self.change_folder); frow.addWidget(_ch)
        _op = QPushButton("Open"); _op.clicked.connect(self.open_folder); frow.addWidget(_op)
        side.addLayout(frow); side.addStretch()

        self.bar = QFrame(self, objectName="glass"); bar = QHBoxLayout(self.bar)
        for text, action in (("Start", self.start), ("Stop", self.stop), ("Mute", self.mute),
                             ("Screenshot", self.shot), ("Float", self.float_window),
                             ("Full screen", self.full), ("Hide", self.hide_panels)):
            b = QPushButton(text); b.clicked.connect(action); bar.addWidget(b)
            if text == "Start": b.setObjectName("go")
            if text == "Mute": self.mute_button = b
        self.muted = False

        self.cams.currentIndexChanged.connect(self.load_formats)
        self.formats.activated.connect(self.restart); self.mics.activated.connect(self.restart)
        self.outs.activated.connect(self.restart)
        self.fit.currentIndexChanged.connect(self.layout_video)
        self.volume.valueChanged.connect(self.set_volume)
        for key, action in (("F", self.full), ("H", self.hide_panels), ("M", self.mute),
                            ("Esc", self.showNormal)):
            QShortcut(QKeySequence(key), self, activated=action)

        self.devices = QMediaDevices(self)
        self.devices.videoInputsChanged.connect(self.load_devices)
        self.devices.audioInputsChanged.connect(self.load_devices)
        self.devices.audioOutputsChanged.connect(self.load_devices)
        self.load_devices()
        QTimer(self, interval=50, timeout=self.tick).start()
        QTimer(self, interval=1000, timeout=self.show_fps).start()

    def load_devices(self):
        for box, items in ((self.cams, QMediaDevices.videoInputs()),
                           (self.mics, QMediaDevices.audioInputs()),
                           (self.outs, QMediaDevices.audioOutputs())):
            old = box.currentText()
            box.blockSignals(True); box.clear()
            for d in items: box.addItem(d.description(), d)
            i = box.findText(old)
            if i < 0:  # first run: prefer something that looks like a capture card
                words = ("acer", "capture", "hdmi", "usb video", "cam link", "elgato", "avermedia",
                         "digital audio interface")
                hits = [n for n, d in enumerate(items) if any(w in d.description().lower() for w in words)]
                i = hits[0] if hits and box is not self.outs else 0
            box.setCurrentIndex(i); box.blockSignals(False)
        self.load_formats()

    def load_formats(self):
        dev = self.cams.currentData(); self.formats.clear()
        if not dev: return
        found = {}
        for f in dev.videoFormats():
            key = (f.resolution().width(), f.resolution().height(), round(f.maxFrameRate()))
            found.setdefault(key, f)
        for key in sorted(found, key=lambda k: (k[1], k[0], k[2]), reverse=True):
            self.formats.addItem("%d × %d at %d fps" % key, found[key])
        keys = sorted(found, key=lambda k: (k[1], k[0], k[2]), reverse=True)
        good = [k for k in keys if k[1] <= 1080 and k[2] <= 125]
        if good:  # start at the biggest size up to 1080p, with its highest frame rate
            self.formats.setCurrentIndex(keys.index(good[0]))

    def start(self):
        self.stop()
        dev = self.cams.currentData()
        if not dev:
            self.eyes.message = "No capture card found. Plug it in, then press Start."; return
        self.camera = QCamera(dev, self)
        if self.formats.currentData(): self.camera.setCameraFormat(self.formats.currentData())
        self.camera.errorOccurred.connect(self.camera_error)
        self.session.setCamera(self.camera); self.camera.start()
        mic, out = self.mics.currentData(), self.outs.currentData()
        if mic and out:
            fmt = mic.preferredFormat()
            self.source = QAudioSource(mic, fmt, self); self.sink = QAudioSink(out, fmt, self)
            self.source.setBufferSize(fmt.bytesForDuration(20000))
            self.sink.setBufferSize(fmt.bytesForDuration(40000))
            self.speaker = self.sink.start(); self.mic = self.source.start()
            self.mic.readyRead.connect(self.pipe_audio)
            self.set_volume()
        self.eyes.hide(); self.started = time.time(); self.pinned_off = False

    def pipe_audio(self):
        data = self.mic.readAll()  # drop anything that doesn't fit so delay never builds up
        self.speaker.write(data.left(self.sink.bytesFree()))

    def camera_error(self, _, text):
        self.stop()
        self.eyes.message = f"Could not open the card. Close OBS or other apps using it. ({text})"

    def stop(self):
        if self.camera: self.camera.stop(); self.camera.deleteLater()
        for a in (self.source, self.sink):
            if a: a.stop(); a.deleteLater()
        self.camera = self.source = self.sink = None
        self.stats.setText("Not running"); self.eyes.show()
        self.eyes.message = "Press Start to begin."

    def restart(self):
        if self.camera: self.start()

    def set_volume(self):
        if self.sink: self.sink.setVolume(0 if self.muted else self.volume.value() / 100)

    def mute(self):
        self.muted = not self.muted
        self.mute_button.setText("Unmute" if self.muted else "Mute"); self.set_volume()

    def count(self, _): self.frames += 1

    def show_fps(self):
        if self.camera: self.stats.setText(f"{self.frames} fps")
        self.frames = 0

    def _save_dir(self):
        d = self.settings.value("folder", os.path.join(os.path.expanduser("~"), "Shenaniganz", "Peek"))
        os.makedirs(d, exist_ok=True); return d

    def change_folder(self):
        from PySide6.QtWidgets import QFileDialog
        d = QFileDialog.getExistingDirectory(self, "Choose save folder", self._save_dir())
        if d:
            self.settings.setValue("folder", d); self.folder_lbl.setText(d)

    def open_folder(self):
        from PySide6.QtGui import QDesktopServices
        from PySide6.QtCore import QUrl
        QDesktopServices.openUrl(QUrl.fromLocalFile(self._save_dir()))

    def shot(self):
        image = self.video.videoSink().videoFrame().toImage()
        if not self.camera or image.isNull(): return
        folder = self._save_dir()
        image.save(os.path.join(folder, f"peek-{int(time.time())}.png"))
        self.stats.setText("Saved to " + folder)

    def full(self):
        self.showNormal() if self.isFullScreen() else self.showFullScreen()

    def float_window(self):
        on = not bool(self.windowFlags() & Qt.WindowStaysOnTopHint)
        self.showNormal(); self.setWindowFlag(Qt.WindowStaysOnTopHint, on)
        if on: self.resize(640, 520)
        self.show()

    def hide_panels(self):
        self.pinned_off = True; self.started = 0

    def mouseDoubleClickEvent(self, _): self.full()

    def layout_video(self):
        w, h = self.width(), self.height()
        self.view.setGeometry(0, 0, w, h); self.view.setSceneRect(0, 0, w, h)
        self.video.setSize(QSizeF(w, h))
        self.video.setAspectRatioMode([Qt.KeepAspectRatio, Qt.KeepAspectRatioByExpanding,
                                       Qt.IgnoreAspectRatio][self.fit.currentIndex()])

    def resizeEvent(self, _):
        self.layout_video(); self.eyes.setGeometry(self.rect())
        self.side.setGeometry(12, 12, 240, self.height() - 24)

    def tick(self):
        if self.eyes.isVisible(): self.eyes.update()
        if QApplication.activePopupWidget(): return
        m = self.mapFromGlobal(QCursor.pos()); inside = self.rect().contains(m)
        always = (not self.camera or time.time() - self.started < 2.5) and not self.pinned_off
        left = always or (inside and m.x() < (260 if self.side.isVisible() else 30))
        low = always or (inside and m.y() > self.height() - (90 if self.bar.isVisible() else 30))
        self.side.setVisible(left); self.bar.setVisible(low)
        self.bar.adjustSize()
        x = max(264, (self.width() + 252 - self.bar.width()) // 2) if left else (self.width() - self.bar.width()) // 2
        self.bar.move(max(0, min(x, self.width() - self.bar.width())), self.height() - self.bar.height() - 12)


def crash(kind, value, tb):
    popup("Peek error", "".join(traceback.format_exception(kind, value, tb))[-1500:])


if __name__ == "__main__":
    sys.excepthook = crash
    app = QApplication(sys.argv); app.setStyleSheet(STYLE)
    window = App(); window.show()
    QTimer.singleShot(int(os.environ.get("TONE_TEST_MS", "0")) or 2**31 - 1, app.quit)
    sys.exit(app.exec())

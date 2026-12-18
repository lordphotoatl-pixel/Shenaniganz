"""Tone Eyes: capture card viewer. Double-click to launch (needs Python 3)."""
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
    popup("Tone Eyes", "First launch: press OK to download the video engine (PySide6).\n"
                       "It can take a few minutes. Tone Eyes opens when it's done.")
    exe = sys.executable.replace("pythonw.exe", "python.exe")
    if subprocess.call([exe, "-m", "pip", "install", "PySide6"]) != 0:
        popup("Tone Eyes", "The download failed. Check your internet, then run:\npip install PySide6")
        sys.exit(1)

from PySide6.QtCore import Qt, QTimer, QPointF, QRectF, QSizeF, QStandardPaths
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
        self.setWindowTitle("Tone Eyes"); self.resize(1280, 720); self.setMinimumSize(640, 520)
        self.camera = self.source = self.sink = None
        self.frames = 0; self.pinned_off = False; self.started = 0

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
        title = QLabel("Tone Eyes"); title.setStyleSheet(f"font-size:28px;font-weight:900;color:{PINK}")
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
        side.addWidget(self.volume); side.addStretch()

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

    def shot(self):
        image = self.video.videoSink().videoFrame().toImage()
        if not self.camera or image.isNull(): return
        folder = QStandardPaths.writableLocation(QStandardPaths.PicturesLocation)
        image.save(os.path.join(folder, f"tone-eyes-{int(time.time())}.png"))
        self.stats.setText("Screenshot saved to Pictures")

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
    popup("Tone Eyes error", "".join(traceback.format_exception(kind, value, tb))[-1500:])


if __name__ == "__main__":
    sys.excepthook = crash
    app = QApplication(sys.argv); app.setStyleSheet(STYLE)
    window = App(); window.show()
    QTimer.singleShot(int(os.environ.get("TONE_TEST_MS", "0")) or 2**31 - 1, app.quit)
    sys.exit(app.exec())

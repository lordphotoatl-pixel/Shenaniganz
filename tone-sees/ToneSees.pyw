"""Tone Sees: capture card viewer. Double-click to launch (needs Python 3)."""
import math, os, subprocess, sys, time, traceback


def popup(title, text):
    import tkinter as tk
    from tkinter import messagebox
    root = tk.Tk(); root.withdraw()
    messagebox.showinfo(title, text)
    root.destroy()


try:
    import PySide6, imageio_ffmpeg
except ImportError:
    popup("Tone Sees", "First launch: press OK to download the video engine (PySide6 and FFmpeg).\n"
                       "It can take a few minutes. Tone Sees opens when it's done.")
    exe = sys.executable.replace("pythonw.exe", "python.exe")
    if subprocess.call([exe, "-m", "pip", "install", "PySide6", "imageio-ffmpeg"]) != 0:
        popup("Tone Sees", "The download failed. Check your internet, then run:\npip install PySide6 imageio-ffmpeg")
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
        self.setWindowTitle("Tone Sees"); self.resize(1280, 720); self.setMinimumSize(640, 520)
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
        title = QLabel("Tone Sees"); title.setStyleSheet(f"font-size:28px;font-weight:900;color:{PINK}")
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
        image.save(os.path.join(folder, f"tone-sees-{int(time.time())}.png"))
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


# ---- Tone Sees: streaming, recording, extra sources and chat ----
import json, queue, socket, ssl, threading, urllib.parse, urllib.request
import imageio_ffmpeg
from PySide6.QtCore import Signal, QSettings
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import (QDialog, QFormLayout, QLineEdit, QCheckBox, QTextBrowser,
    QMenu, QDialogButtonBox, QScrollArea, QMessageBox)
from PySide6.QtMultimedia import QScreenCapture, QVideoSink

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
QUIET = getattr(subprocess, "CREATE_NO_WINDOW", 0)
SITES = {"Twitch": "rtmp://live.twitch.tv/app/", "YouTube": "rtmp://a.rtmp.youtube.com/live2/",
         "Kick": "", "Instagram": "", "TikTok": ""}


def pick_encoder():
    gpu = ("h264_videotoolbox",) if sys.platform == "darwin" else ("h264_nvenc", "h264_qsv", "h264_amf")
    for name in gpu:  # graphics card first: much lighter
        test = [FFMPEG, "-v", "error", "-f", "lavfi", "-i", "color=s=640x360", "-frames:v", "1",
                "-c:v", name, "-f", "null", "-"]
        if subprocess.run(test, capture_output=True, creationflags=QUIET).returncode == 0:
            return [name]
    return ["libx264", "-preset", "veryfast"]


class Output:
    """One FFmpeg process, fed frames on its own thread so the preview never stalls."""
    def __init__(self, size, audio, encoder, target):
        cmd = [FFMPEG, "-y", "-v", "error", "-thread_queue_size", "64", "-f", "rawvideo",
               "-pix_fmt", "bgra", "-s", "%dx%d" % size, "-use_wallclock_as_timestamps", "1", "-i", "-"]
        if audio and os.name == "nt":                     # Windows mics by name
            for name in audio:
                cmd += ["-thread_queue_size", "512", "-f", "dshow", "-i", f"audio={name}"]
        elif audio and sys.platform == "darwin":          # macOS mics by index (0, 1...)
            audio = audio[:2]
            for i in range(len(audio)):
                cmd += ["-thread_queue_size", "512", "-f", "avfoundation", "-i", f":{i}"]
        else:
            audio = []
            cmd += ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
        if len(audio) == 2:
            cmd += ["-filter_complex", "[1:a][2:a]amix=inputs=2:normalize=0[a]", "-map", "0:v", "-map", "[a]"]
        else:
            cmd += ["-map", "0:v", "-map", "1:a"]
        cmd += ["-c:v", *encoder, "-b:v", "6000k", "-maxrate", "6000k", "-bufsize", "12000k",
                "-pix_fmt", "yuv420p", "-r", "30", "-g", "60", "-c:a", "aac", "-b:a", "160k",
                "-ar", "48000", "-flags", "+global_header", "-shortest", *target]
        self.log = os.path.join(os.path.expanduser("~"), "tone-sees-%d.log" % id(self))
        with open(self.log, "wb") as log:
            self.proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=log, creationflags=QUIET)
        self.frames, self.dropped = queue.Queue(maxsize=3), 0
        self.thread = threading.Thread(target=self.pump, daemon=True); self.thread.start()

    def pump(self):
        try:
            while (data := self.frames.get()) is not None:
                self.proc.stdin.write(data)
            self.proc.stdin.close()
        except OSError:
            pass

    def send(self, data):
        try: self.frames.put_nowait(data)
        except queue.Full: self.dropped += 1

    def close(self):
        while self.thread.is_alive():
            try: self.frames.put(None, timeout=0.2); break
            except queue.Full: pass
        try: self.proc.wait(5)
        except subprocess.TimeoutExpired: self.proc.kill()


# ---- overlays, watermark and logo ----
import base64
from PySide6.QtGui import QIcon, QFontMetrics
from PySide6.QtWidgets import (QListWidget, QFontComboBox, QSpinBox, QColorDialog, QFileDialog,
    QGraphicsPixmapItem)

LOGO = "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"
SPOTS = ["Top left", "Top", "Top right", "Left", "Middle", "Right", "Bottom left", "Bottom", "Bottom right"]


def logo():
    p = QPixmap(); p.loadFromData(base64.b64decode(LOGO)); return p


def paint_overlays(p, items, w, h):
    for o in items:
        image = None
        if o["kind"] == "image":
            image = QImage(o["path"])
            if image.isNull(): continue
            image = image.scaledToWidth(max(1, w * o["size"] // 100), Qt.SmoothTransformation)
            bw, bh = image.width(), image.height()
        else:
            font = QFont(o["font"]); font.setPixelSize(max(8, h * o["size"] // 100)); font.setBold(True)
            m = QFontMetrics(font); bw, bh = m.horizontalAdvance(o["text"]) + 8, m.height()
        spot, gap = SPOTS.index(o["spot"]), 24
        x = [gap, (w - bw) // 2, w - bw - gap][spot % 3]
        y = [gap, (h - bh) // 2, h - bh - gap][spot // 3]
        p.setOpacity(o["opacity"] / 100)
        if image: p.drawImage(x, y, image)
        else:
            p.setFont(font); area = QRectF(x, y, bw, bh)
            p.setPen(QColor("black")); p.drawText(area.translated(2, 2), Qt.AlignCenter, o["text"])
            p.setPen(QColor(o["color"])); p.drawText(area, Qt.AlignCenter, o["text"])
    p.setOpacity(1)


class Editor(QDialog):
    def __init__(self, studio):
        super().__init__(studio)
        self.studio = studio; self.setWindowTitle("Overlays"); self.resize(420, 480)
        self.setStyleSheet("QDialog, QListWidget { background:#121214 } QLineEdit, QSpinBox { background:#27272a; padding:5px }")
        box = QVBoxLayout(self); self.list = QListWidget(); box.addWidget(self.list)
        row = QHBoxLayout(); box.addLayout(row)
        for name, action in (("Add text", self.add_text), ("Add watermark", self.add_image), ("Delete", self.delete)):
            b = QPushButton(name); b.clicked.connect(action); row.addWidget(b)
        form = QFormLayout(); box.addLayout(form)
        self.text = QLineEdit(); self.font_box = QFontComboBox(); self.color = QPushButton("Pick color")
        self.spot = QComboBox(); self.spot.addItems(SPOTS)
        self.size = QSpinBox(); self.size.setRange(2, 60); self.alpha = QSpinBox(); self.alpha.setRange(5, 100)
        for label, widget in (("Text", self.text), ("Font", self.font_box), ("Color", self.color),
                              ("Position", self.spot), ("Size %", self.size), ("Opacity %", self.alpha)):
            form.addRow(label, widget)
        self.list.currentRowChanged.connect(self.show_item)
        self.text.textEdited.connect(lambda v: self.change("text", v))
        self.font_box.currentFontChanged.connect(lambda f: self.change("font", f.family()))
        self.spot.currentTextChanged.connect(lambda v: self.change("spot", v))
        self.size.valueChanged.connect(lambda v: self.change("size", v))
        self.alpha.valueChanged.connect(lambda v: self.change("opacity", v))
        self.color.clicked.connect(self.pick_color)
        self.loading = False; self.fill(0)

    def item(self):
        i = self.list.currentRow()
        return self.studio.overlays[i] if 0 <= i < len(self.studio.overlays) else None

    def fill(self, row):
        self.list.clear()
        for o in self.studio.overlays:
            self.list.addItem(o["text"] if o["kind"] == "text" else "Image: " + os.path.basename(o["path"]))
        self.list.setCurrentRow(min(row, len(self.studio.overlays) - 1))

    def show_item(self, _):
        o = self.item()
        if not o: return
        self.loading = True
        self.text.setText(o.get("text", "")); self.font_box.setCurrentFont(QFont(o.get("font", "Arial")))
        self.spot.setCurrentText(o["spot"]); self.size.setValue(o["size"]); self.alpha.setValue(o["opacity"])
        for w in (self.text, self.font_box, self.color): w.setEnabled(o["kind"] == "text")
        self.loading = False

    def change(self, key, value):
        o = self.item()
        if not o or self.loading: return
        o[key] = value
        if key == "text": self.list.currentItem().setText(value)
        self.studio.save_overlays()

    def pick_color(self):
        if self.item():
            c = QColorDialog.getColor(QColor(self.item()["color"]), self)
            if c.isValid(): self.change("color", c.name())

    def add(self, **o):
        self.studio.overlays.append(o); self.studio.save_overlays(); self.fill(len(self.studio.overlays) - 1)

    def add_text(self):
        self.add(kind="text", text="Your text", font="Arial", color="#ffffff", spot="Top left", size=6, opacity=100)

    def add_image(self):
        path, _ = QFileDialog.getOpenFileName(self, "Pick an image", "", "Images (*.png *.jpg *.jpeg *.webp)")
        if path: self.add(kind="image", path=path, spot="Bottom right", size=12, opacity=35)

    def delete(self):
        i = self.list.currentRow()
        if self.item():
            del self.studio.overlays[i]; self.studio.save_overlays(); self.fill(i)


class Studio(App):
    chat = Signal(str, str)

    def __init__(self):
        self.live = self.record = None
        self.extras, self.messages, self.chat_on = [], [], True
        super().__init__()
        self.setWindowTitle("Tone Sees"); self.resize(1400, 800); self.setMinimumSize(1100, 600)
        self.saved = QSettings("Tone", "ToneSees"); self.encoder = None; self.readers = False
        self.panel = QFrame(self, objectName="glass"); box = QVBoxLayout(self.panel)
        box.addWidget(QLabel("CHAT"))
        self.chatbox = QTextBrowser(); self.chatbox.setStyleSheet("background:transparent;border:0")
        self.chatbox.document().setMaximumBlockCount(150); box.addWidget(self.chatbox)
        self.chat.connect(self.add_chat)
        row = self.bar.layout()
        for i in reversed(range(row.count())):  # drop Float and Hide to keep the bar short
            if row.itemAt(i).widget().text() in ("Float", "Hide"):
                row.takeAt(i).widget().deleteLater()
        for text, action in (("Add source", self.add_source), ("Setup", self.setup),
                             ("Record", self.toggle_record), ("Go Live", self.toggle_live)):
            b = QPushButton(text); b.clicked.connect(action); row.addWidget(b)
            if text == "Record": self.rec_button = b
            if text == "Go Live": self.live_button = b; b.setObjectName("go")
        QShortcut(QKeySequence("C"), self, activated=self.toggle_chat)
        self.overlays = json.loads(self.saved.value("overlays", "[]"))
        self.layer = QGraphicsPixmapItem(); self.layer.setZValue(1); self.view.scene().addItem(self.layer)
        self.setWindowIcon(QIcon(logo()))
        side = self.side.layout()
        badge = QLabel(); badge.setPixmap(logo().scaled(64, 64, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        side.insertWidget(0, badge)
        edit = QPushButton("Overlays and watermark"); edit.clicked.connect(lambda: Editor(self).show())
        side.insertWidget(side.count() - 1, edit)
        QTimer(self, interval=33, timeout=self.compose).start()
        self.layout_video()

    # chat column sits beside the video, never on top of it
    def toggle_chat(self):
        self.chat_on = not self.chat_on; self.panel.setVisible(self.chat_on); self.layout_video()

    def layout_video(self):
        super().layout_video()
        if hasattr(self, "panel"):
            w, h = self.width() - (244 if self.chat_on else 0), self.height()
            self.view.setGeometry(0, 0, w, h); self.view.setSceneRect(0, 0, w, h)
            self.video.setSize(QSizeF(w, h))
            self.panel.setGeometry(self.width() - 232, 12, 220, h - 90)
            self.draw_layer()

    def save_overlays(self):
        self.saved.setValue("overlays", json.dumps(self.overlays)); self.draw_layer()

    def draw_layer(self):  # your own preview of the overlays
        if not hasattr(self, "layer"): return
        tall = self.saved.value("vertical", "false") == "true"
        w, h = (720, 1280) if tall else (1280, 720)
        image = QImage(w, h, QImage.Format_ARGB32_Premultiplied); image.fill(Qt.transparent)
        p = QPainter(image); paint_overlays(p, self.overlays, w, h); p.end()
        area = self.view.sceneRect(); scale = min(area.width() / w, area.height() / h)
        self.layer.setPixmap(QPixmap.fromImage(image)); self.layer.setScale(scale)
        self.layer.setPos((area.width() - w * scale) / 2, (area.height() - h * scale) / 2)

    def add_chat(self, site, text):
        from html import escape
        self.messages = (self.messages + [f"{site}  {text}"])[-6:]
        self.chatbox.append(f"<b style='color:{LIME}'>{escape(site)}</b> {escape(text)}")

    def add_source(self):
        menu = QMenu(self)
        for d in QMediaDevices.videoInputs():
            menu.addAction("Camera: " + d.description(), lambda d=d: self.attach(QCamera(d, self)))
        for s in QApplication.screens():
            def screen(s=s):
                cap = QScreenCapture(self); cap.setScreen(s); self.attach(cap)
            menu.addAction("Screen: " + s.name(), screen)
        menu.addAction("Remove added sources", self.clear_sources)
        menu.exec(QCursor.pos())

    def attach(self, source):
        if len(self.extras) >= 3: return
        session, sink = QMediaCaptureSession(self), QVideoSink(self)
        session.setVideoSink(sink)
        (session.setCamera if isinstance(source, QCamera) else session.setScreenCapture)(source)
        source.start()
        thumb = QLabel(self); thumb.setFixedSize(176, 99); thumb.show()
        thumb.move(264 + 186 * len(self.extras), 12)
        self.extras.append((source, session, sink, thumb)); self.eyes.hide()

    def clear_sources(self):
        for source, session, sink, thumb in self.extras:
            source.stop(); thumb.deleteLater(); session.deleteLater()
        self.extras = []
        if not self.camera: self.eyes.show()

    def compose(self):
        out = self.live or self.record
        images = [sink.videoFrame().toImage() for _, _, sink, _ in self.extras]
        for image, extra in zip(images, self.extras):
            if not image.isNull():
                extra[3].setPixmap(QPixmap.fromImage(image.scaled(176, 99, Qt.KeepAspectRatio)))
        if not out: return
        w, h = self.size_out
        canvas = QImage(w, h, QImage.Format_ARGB32); canvas.fill(QColor("black"))
        p = QPainter(canvas)
        main = self.video.videoSink().videoFrame().toImage() if self.camera else QImage()
        if main.isNull() and images: main = images.pop(0)
        if not main.isNull():
            fill = Qt.KeepAspectRatioByExpanding if h > w else Qt.KeepAspectRatio
            main = main.scaled(w, h, fill)
            p.drawImage((w - main.width()) // 2, (h - main.height()) // 2, main)
        y = 20
        for image in images:
            if image.isNull(): continue
            small = image.scaledToWidth(w // 4)
            p.drawImage(w - small.width() - 20, y, small); y += small.height() + 12
        if self.saved.value("overlay", "true") == "true":
            p.setFont(QFont("Segoe UI", 13, QFont.Bold))
            for n, line in enumerate(self.messages):
                box = QRectF(20, h - 40 - 30 * (len(self.messages) - n), min(520, w - 40), 28)
                p.fillRect(box, QColor(0, 0, 0, 140)); p.setPen(QColor("white"))
                p.drawText(box.adjusted(8, 0, -8, 0), Qt.AlignVCenter, line)
        paint_overlays(p, self.overlays, w, h)
        p.end()
        data = bytes(canvas.constBits())
        for o in (self.live, self.record):
            if not o: continue
            if o.proc.poll() is None: o.send(data)
            else: self.failed(o)

    def failed(self, o):
        which = "Stream" if o is self.live else "Recording"
        self.toggle_live() if o is self.live else self.toggle_record()
        QMessageBox.warning(self, "Tone Sees", f"{which} stopped. Details are in:\n{o.log}")

    def begin(self, target):
        if not (self.camera or self.extras):
            popup("Tone Sees", "Press Start or Add source first."); return None
        if not (self.live or self.record):
            self.size_out = (720, 1280) if self.saved.value("vertical", "false") == "true" else (1280, 720)
        self.encoder = self.encoder or pick_encoder()
        voice = self.saved.value("voice", "None")
        audio = [n for n in (self.mics.currentText(), voice) if n and n != "None"]
        return Output(self.size_out, list(dict.fromkeys(audio)), self.encoder, target)

    def toggle_record(self):
        if self.record:
            self.record.close(); self.record = None
        else:
            folder = QStandardPaths.writableLocation(QStandardPaths.MoviesLocation)
            os.makedirs(folder, exist_ok=True)
            path = os.path.join(folder, time.strftime("tone-sees-%Y%m%d-%H%M%S.mp4"))
            self.record = self.begin(["-movflags", "+frag_keyframe+empty_moov", path])
        self.rec_button.setText("Stop recording" if self.record else "Record")

    def toggle_live(self):
        if self.live:
            self.live.close(); self.live = None
        else:
            urls = []
            for site in SITES:
                server, key = self.saved.value(site + "/server", SITES[site]), self.saved.value(site + "/key", "")
                if self.saved.value(site + "/on", "false") == "true" and server and key:
                    urls.append(f"[f=flv:onfail=ignore]{server.rstrip('/')}/{key}")
            if not urls:
                self.setup(); return
            self.live = self.begin(["-f", "tee", "|".join(urls)])
            if self.live: self.start_chat()
        self.live_button.setText("End stream" if self.live else "Go Live")

    def setup(self):
        dialog = QDialog(self); dialog.setWindowTitle("Tone Sees setup"); dialog.resize(520, 620)
        dialog.setStyleSheet("QDialog, QScrollArea, #page { background:#121214 } QLineEdit { background:#27272a; padding:5px }")
        page = QWidget(objectName="page"); form = QFormLayout(page); fields = {}
        def text(key, label, default="", secret=False):
            e = QLineEdit(self.saved.value(key, default))
            if secret: e.setEchoMode(QLineEdit.Password)
            fields[key] = e; form.addRow(label, e)
        def check(key, label, default="false"):
            c = QCheckBox(label); c.setChecked(self.saved.value(key, default) == "true")
            fields[key] = c; form.addRow(c)
        for site, url in SITES.items():
            check(site + "/on", "Stream to " + site)
            text(site + "/server", "Server URL", url); text(site + "/key", "Stream key", secret=True)
        text("twitch_chat", "Twitch chat: channel name")
        text("yt_video", "YouTube chat: video ID"); text("yt_api", "YouTube API key", secret=True)
        text("tiktok_chat", "TikTok chat: @username")
        voice = QComboBox(); voice.addItems(["None"] + [d.description() for d in QMediaDevices.audioInputs()])
        voice.setCurrentText(self.saved.value("voice", "None")); form.addRow("Your microphone", voice)
        check("overlay", "Show chat on the viewers' video", "true")
        check("vertical", "Vertical 9:16 (TikTok / Instagram)")
        scroll = QScrollArea(); scroll.setWidget(page); scroll.setWidgetResizable(True)
        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.accepted.connect(dialog.accept); buttons.rejected.connect(dialog.reject)
        layout = QVBoxLayout(dialog); layout.addWidget(scroll); layout.addWidget(buttons)
        if dialog.exec():
            for key, w in fields.items():
                value = ("true" if w.isChecked() else "false") if isinstance(w, QCheckBox) else w.text().strip()
                self.saved.setValue(key, value)
            self.saved.setValue("voice", voice.currentText()); self.draw_layer()

    def start_chat(self):
        if self.readers: return  # readers keep running; restart the app to change channels
        for reader, key in ((self.twitch, "twitch_chat"), (self.youtube, "yt_video"), (self.tiktok, "tiktok_chat")):
            value = self.saved.value(key, "")
            if value:
                self.readers = True
                threading.Thread(target=self.guard, args=(reader, value), daemon=True).start()

    def guard(self, reader, value):
        try: reader(value)
        except Exception as error:
            self.chat.emit("!", f"{reader.__name__} chat stopped: {type(error).__name__}")

    def twitch(self, channel):
        raw = socket.create_connection(("irc.chat.twitch.tv", 6697))
        sock = ssl.create_default_context().wrap_socket(raw, server_hostname="irc.chat.twitch.tv")
        sock.sendall(f"NICK justinfan4821\r\nJOIN #{channel.lower().lstrip('#')}\r\n".encode())
        for line in sock.makefile("r", encoding="utf-8", errors="replace"):
            if line.startswith("PING"): sock.sendall(b"PONG :tmi.twitch.tv\r\n")
            elif " PRIVMSG " in line:
                name = line[1:line.find("!")]
                self.chat.emit("Twitch", f"{name}: {line.split(' :', 1)[1].strip()}")

    def youtube(self, video):
        key = self.saved.value("yt_api", "")
        def get(path, **q):
            url = f"https://www.googleapis.com/youtube/v3/{path}?" + urllib.parse.urlencode({**q, "key": key})
            return json.load(urllib.request.urlopen(url, timeout=20))
        room = get("videos", part="liveStreamingDetails", id=video)["items"][0]["liveStreamingDetails"]["activeLiveChatId"]
        token = ""
        while True:
            data = get("liveChat/messages", liveChatId=room, part="snippet,authorDetails", pageToken=token)
            for m in data["items"]:
                self.chat.emit("YouTube", f"{m['authorDetails']['displayName']}: {m['snippet'].get('displayMessage', '')}")
            token = data["nextPageToken"]
            time.sleep(max(10, data["pollingIntervalMillis"] / 1000))  # saves daily API quota

    def tiktok(self, user):
        from TikTokLive import TikTokLiveClient
        from TikTokLive.events import CommentEvent
        client = TikTokLiveClient(unique_id="@" + user.lstrip("@"))
        @client.on(CommentEvent)
        async def comment(event):
            self.chat.emit("TikTok", f"{event.user.nickname}: {event.comment}")
        client.run()

    def closeEvent(self, event):
        for o in (self.live, self.record):
            if o: o.close()
        event.accept()


def crash(kind, value, tb):
    popup("Tone Sees error", "".join(traceback.format_exception(kind, value, tb))[-1500:])


if __name__ == "__main__":
    sys.excepthook = crash
    if os.name == "nt":  # show our logo in the taskbar, not Python's
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Tone.ToneSees")
    app = QApplication(sys.argv); app.setStyleSheet(STYLE)
    window = Studio(); window.show()
    QTimer.singleShot(int(os.environ.get("TONE_TEST_MS", "0")) or 2**31 - 1, app.quit)
    sys.exit(app.exec())

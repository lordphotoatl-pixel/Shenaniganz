"""Holler: capture card viewer. Double-click to launch (needs Python 3)."""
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
    popup("Holler", "First launch: press OK to download the video engine (PySide6 and FFmpeg).\n"
                       "It can take a few minutes. Holler opens when it's done.")
    exe = sys.executable.replace("pythonw.exe", "python.exe")
    if subprocess.call([exe, "-m", "pip", "install", "PySide6", "imageio-ffmpeg"]) != 0:
        popup("Holler", "The download failed. Check your internet, then run:\npip install PySide6 imageio-ffmpeg")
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


from PySide6.QtWidgets import QDialog, QVBoxLayout, QLabel, QFormLayout, QDialogButtonBox, QKeySequenceEdit

class KeysDialog(QDialog):
    def __init__(self, parent, title, items):
        super().__init__(parent); self.setWindowTitle(title); self.setMinimumWidth(320)
        lay=QVBoxLayout(self); form=QFormLayout(); self.edits=[]
        for label,cur in items:
            e=QKeySequenceEdit(); e.setKeySequence(QKeySequence(cur)); e.setMaximumSequenceLength(1)
            self.edits.append(e); form.addRow(label,e)
        lay.addLayout(form)
        tip=QLabel("Click a field and press the key you want."); tip.setStyleSheet("color:#888;font-size:11px")
        lay.addWidget(tip)
        bb=QDialogButtonBox(QDialogButtonBox.Save|QDialogButtonBox.Cancel)
        bb.accepted.connect(self.accept); bb.rejected.connect(self.reject); lay.addWidget(bb)
    def values(self):
        out=[]
        for e in self.edits:
            t=e.keySequence().toString() or ""
            out.append(t.split("+")[-1] if t else "")
        return out

class App(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Holler"); self.resize(1280, 720); self.setMinimumSize(640, 520)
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
        self.settings = QSettings("Shenaniganz", "Holler")

        self.side = QFrame(self, objectName="glass"); side = QVBoxLayout(self.side)
        title = QLabel("Holler"); title.setStyleSheet(f"font-size:28px;font-weight:900;color:{PINK}")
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
                             ("Full screen", self.full), ("Hide", self.hide_panels), ("Keys", self.open_keys)):
            b = QPushButton(text); b.clicked.connect(action); bar.addWidget(b)
            if text == "Start": b.setObjectName("go")
            if text == "Mute": self.mute_button = b
        self.muted = False

        self.cams.currentIndexChanged.connect(self.load_formats)
        self.formats.activated.connect(self.restart); self.mics.activated.connect(self.restart)
        self.outs.activated.connect(self.restart)
        self.fit.currentIndexChanged.connect(self.layout_video)
        self.volume.valueChanged.connect(self.set_volume)
        from PySide6.QtCore import QSettings as _QS
        self.keys_cfg = _QS("Shenaniganz", "Holler")
        self.keymap = {"full": self.keys_cfg.value("k_full","F") or "F", "hide": self.keys_cfg.value("k_hide","H") or "H",
                       "mute": self.keys_cfg.value("k_mute","M") or "M", "chat": self.keys_cfg.value("k_chat","C") or "C"}
        self._scuts = []
        self._apply_shortcuts()

        self.devices = QMediaDevices(self)
        self.devices.videoInputsChanged.connect(self.load_devices)
        self.devices.audioInputsChanged.connect(self.load_devices)
        self.devices.audioOutputsChanged.connect(self.load_devices)
        self.load_devices()
        QTimer(self, interval=50, timeout=self.tick).start()
        QTimer(self, interval=1000, timeout=self.show_fps).start()

    def _apply_shortcuts(self):
        from PySide6.QtGui import QShortcut
        for sc in getattr(self, "_scuts", []): sc.setParent(None)
        self._scuts = []
        pairs = [(self.keymap["full"], self.full), (self.keymap["hide"], self.hide_panels),
                 (self.keymap["mute"], self.mute), ("Esc", self.showNormal)]
        if hasattr(self, "toggle_chat"): pairs.append((self.keymap["chat"], self.toggle_chat))
        for key, action in pairs:
            if key: self._scuts.append(QShortcut(QKeySequence(key), self, activated=action))

    def open_keys(self):
        items = [("Full screen", self.keymap["full"]), ("Hide panels", self.keymap["hide"]), ("Mute", self.keymap["mute"])]
        if hasattr(self, "toggle_chat"): items.append(("Toggle chat", self.keymap["chat"]))
        d = KeysDialog(self, "Holler shortcut keys", items)
        if d.exec():
            v = d.values(); order = ["full","hide","mute"] + (["chat"] if hasattr(self,"toggle_chat") else [])
            for k, nv in zip(order, v):
                if nv: self.keymap[k] = nv
            for k in ("full","hide","mute","chat"): self.keys_cfg.setValue("k_"+k, self.keymap[k])
            self._apply_shortcuts()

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
        d = self.settings.value("folder", os.path.join(os.path.expanduser("~"), "Shenaniganz", "Holler"))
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
        image.save(os.path.join(folder, f"holler-{int(time.time())}.png"))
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


# ---- Holler: streaming, recording, extra sources and chat ----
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
        self.log = os.path.join(os.path.expanduser("~"), "holler-%d.log" % id(self))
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
        self.setWindowTitle("Holler"); self.resize(1400, 800); self.setMinimumSize(1100, 600)
        self.saved = QSettings("Shenaniganz", "Holler"); self.encoder = None; self.readers = False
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
        # chat toggle is bound via _apply_shortcuts (rebindable in Keys)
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
        QMessageBox.warning(self, "Holler", f"{which} stopped. Details are in:\n{o.log}")

    def begin(self, target):
        if not (self.camera or self.extras):
            popup("Holler", "Press Start or Add source first."); return None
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
            path = os.path.join(folder, time.strftime("holler-%Y%m%d-%H%M%S.mp4"))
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
        dialog = QDialog(self); dialog.setWindowTitle("Holler setup"); dialog.resize(520, 620)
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
    popup("Holler error", "".join(traceback.format_exception(kind, value, tb))[-1500:])


if __name__ == "__main__":
    sys.excepthook = crash
    if os.name == "nt":  # show our logo in the taskbar, not Python's
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Shenaniganz.Holler")
    app = QApplication(sys.argv); app.setStyleSheet(STYLE)
    window = Studio(); window.show()
    QTimer.singleShot(int(os.environ.get("TONE_TEST_MS", "0")) or 2**31 - 1, app.quit)
    sys.exit(app.exec())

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
    window = Studio()
    import chrome; chrome.apply(window, "Holler", bg="#0e0e10", fg="#e9eef2", line="#242428")
    window.show()
    QTimer.singleShot(int(os.environ.get("TONE_TEST_MS", "0")) or 2**31 - 1, app.quit)
    sys.exit(app.exec())

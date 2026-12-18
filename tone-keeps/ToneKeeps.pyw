"""Tone Keeps: a lightweight background clipper. Double-click to launch (needs Python 3)."""
import base64, os, subprocess, sys, time, traceback, collections, threading


def popup(title, text):
    from PySide6.QtWidgets import QApplication, QMessageBox
    app = QApplication.instance() or QApplication([])
    QMessageBox.information(None, title, text)


try:
    import PySide6, imageio_ffmpeg
except ImportError:
    import tkinter.messagebox as mb
    mb.showinfo("Tone Keeps", "First launch: press OK to download the engine (PySide6 and FFmpeg).\n"
                              "It can take a few minutes. Tone Keeps opens when it's done.")
    exe = sys.executable.replace("pythonw.exe", "python.exe")
    if subprocess.call([exe, "-m", "pip", "install", "PySide6", "imageio-ffmpeg"]) != 0:
        mb.showinfo("Tone Keeps", "Download failed. Check your internet, then run:\npip install PySide6 imageio-ffmpeg")
        sys.exit(1)

import imageio_ffmpeg
from PySide6.QtCore import Qt, QTimer, QRect, QPoint, Signal, QObject, QSettings
from PySide6.QtGui import QColor, QPainter, QGuiApplication, QKeySequence, QImage, QIcon, QPixmap, QFont, QAction
from PySide6.QtWidgets import (QApplication, QWidget, QLabel, QPushButton, QComboBox, QSpinBox,
    QVBoxLayout, QHBoxLayout, QSystemTrayIcon, QMenu, QFrame, QSlider)

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
QUIET = getattr(subprocess, "CREATE_NO_WINDOW", 0)
PINK, LIME, INK = "#ff3d8b", "#c6ff3d", "#0a0a0c"
LOGO = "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"


def logo():
    p = QPixmap(); p.loadFromData(base64.b64decode(LOGO)); return p


STYLE = f"""
QWidget {{ color: #f5f5f7; font: 13px 'Segoe UI'; }}
QFrame#card {{ background: {INK}; border: 1px solid rgba(255,255,255,40); border-radius: 20px; }}
QLabel#title {{ font-size: 24px; font-weight: 900; }}
QComboBox, QSpinBox, QPushButton {{ background: rgba(255,255,255,26); border: 1px solid rgba(255,255,255,45);
  border-radius: 12px; padding: 8px 12px; font-weight: 600; }}
QPushButton:hover {{ background: {LIME}; color: black; }}
QPushButton#rec {{ background: {PINK}; color: white; border: 0; }}
QComboBox QAbstractItemView {{ background: #18181b; selection-background-color: {PINK}; }}
QSlider::groove:horizontal {{ height: 4px; background: rgba(255,255,255,55); border-radius: 2px; }}
QSlider::handle:horizontal {{ width: 16px; margin: -7px 0; border-radius: 8px; background: {PINK}; }}
"""


class Recorder(QObject):
    """Rolling screen buffer. Always recording to a ring of short segments on disk;
    saving a clip just copies the last N seconds, so nothing heavy runs until you ask."""
    status = Signal(str)

    def __init__(self, folder):
        super().__init__()
        self.folder = folder; self.proc = None; self.audio = None; self.seconds = 120

    def encoder(self):
        names = ("h264_videotoolbox",) if sys.platform == "darwin" else ("h264_nvenc", "h264_qsv", "h264_amf")
        for name in names:
            test = [FFMPEG, "-v", "error", "-f", "lavfi", "-i", "color=s=320x240", "-frames:v", "1",
                    "-c:v", name, "-f", "null", "-"]
            if subprocess.run(test, capture_output=True, creationflags=QUIET).returncode == 0:
                return [name]
        return ["libx264", "-preset", "ultrafast"]

    def start(self, audio):
        self.stop()
        self.buffer = os.path.join(self.folder, "_buffer")
        os.makedirs(self.buffer, exist_ok=True)
        for f in os.listdir(self.buffer):
            try: os.remove(os.path.join(self.buffer, f))
            except OSError: pass
        if os.name == "nt":                                  # Windows screen grab
            inputs = ["-f", "gdigrab", "-framerate", "30", "-i", "desktop"]
        elif sys.platform == "darwin":                       # macOS screen grab
            inputs = ["-f", "avfoundation", "-capture_cursor", "1",
                      "-framerate", "30", "-i", "Capture screen 0"]
        else:                                                # Linux / test
            inputs = ["-f", "lavfi", "-i", "testsrc=size=1280x720:rate=30"]
        amap = ["-an"]
        if audio and os.name == "nt":                        # Windows mic by name
            inputs += ["-f", "dshow", "-i", f"audio={audio}"]
            amap = ["-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "160k"]
        elif audio and sys.platform == "darwin":             # macOS mic by index (default 0)
            inputs += ["-f", "avfoundation", "-i", ":0"]
            amap = ["-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "160k"]
        cmd = [FFMPEG, "-y", "-v", "error", *inputs, "-c:v", *self.encoder(), "-b:v", "8000k",
               "-pix_fmt", "yuv420p", *amap, "-f", "segment", "-segment_time", "4",
               "-segment_wrap", str(self.seconds // 4 + 2), "-reset_timestamps", "1",
               os.path.join(self.buffer, "seg%03d.ts")]
        self.audio = audio
        self.proc = subprocess.Popen(cmd, stderr=subprocess.DEVNULL, creationflags=QUIET)
        self.status.emit("Recording")

    def stop(self):
        if self.proc:
            self.proc.terminate()
            try: self.proc.wait(4)
            except subprocess.TimeoutExpired: self.proc.kill()
        self.proc = None; self.status.emit("Off")

    def running(self):
        return self.proc is not None and self.proc.poll() is None

    def save_clip(self, seconds):
        if not self.running():
            self.status.emit("Press Start first"); return
        segs = sorted(f for f in os.listdir(self.buffer) if f.endswith(".ts"))
        if not segs:
            self.status.emit("Give it a few seconds"); return
        # newest segments by modified time, enough to cover the window
        segs = sorted(segs, key=lambda f: os.path.getmtime(os.path.join(self.buffer, f)))
        keep = segs[-(seconds // 4 + 1):]
        listfile = os.path.join(self.buffer, "list.txt")
        with open(listfile, "w") as fh:
            for s in keep: fh.write(f"file '{os.path.join(self.buffer, s)}'\n")
        out = os.path.join(self.folder, time.strftime("clip-%Y%m%d-%H%M%S.mp4"))
        cmd = [FFMPEG, "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", listfile,
               "-c", "copy", "-movflags", "+faststart", out]
        def run():
            ok = subprocess.run(cmd, creationflags=QUIET).returncode == 0
            self.status.emit("Saved " + os.path.basename(out) if ok else "Clip failed")
        threading.Thread(target=run, daemon=True).start()
        self.status.emit("Saving clip...")


class Overlay(QWidget):
    """The always-on-top bar: record dot top-right, mic toggle, clip button."""
    def __init__(self, app):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.app = app; self.setAttribute(Qt.WA_TranslucentBackground); self.drag = None
        self.resize(300, 56)
        screen = QGuiApplication.primaryScreen().geometry()
        self.move(screen.width() - 320, 24)
        row = QHBoxLayout(self); row.setContentsMargins(14, 6, 14, 6); row.setSpacing(10)
        self.dot = QLabel("●"); self.dot.setStyleSheet("color:#777;font-size:18px")
        self.clip = QPushButton("Clip"); self.clip.clicked.connect(app.save_clip)
        self.mic = QPushButton("Mic"); self.mic.setCheckable(True); self.mic.clicked.connect(app.toggle_mic)
        self.rec = QPushButton("Rec"); self.rec.clicked.connect(app.toggle_record)
        for w in (self.dot, self.rec, self.clip, self.mic): row.addWidget(w)

    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.Antialiasing)
        p.setBrush(QColor(10, 10, 12, 230)); p.setPen(QColor(255, 255, 255, 40))
        p.drawRoundedRect(self.rect().adjusted(1, 1, -1, -1), 18, 18)

    def mousePressEvent(self, e): self.drag = e.globalPosition().toPoint() - self.pos()
    def mouseMoveEvent(self, e):
        if self.drag: self.move(e.globalPosition().toPoint() - self.drag)
    def mouseReleaseEvent(self, e): self.drag = None


class Preview(QLabel):
    """The other window: a small live thumbnail of what's being captured."""
    def __init__(self, folder):
        super().__init__(None)
        self.setWindowTitle("Tone Keeps - preview"); self.resize(360, 210)
        self.setWindowIcon(QIcon(logo())); self.setStyleSheet(f"background:{INK}")
        self.setAlignment(Qt.AlignCenter); self.setText("No preview yet")
        self.folder = folder
        QTimer(self, interval=500, timeout=self.refresh).start()

    def refresh(self):
        buf = os.path.join(self.folder, "_buffer")
        if not self.isVisible() or not os.path.isdir(buf): return
        segs = [f for f in os.listdir(buf) if f.endswith(".ts")]
        if not segs: return
        newest = max(segs, key=lambda f: os.path.getmtime(os.path.join(buf, f)))
        tmp = os.path.join(buf, "preview.jpg")
        subprocess.run([FFMPEG, "-y", "-v", "error", "-sseof", "-1", "-i", os.path.join(buf, newest),
                        "-frames:v", "1", "-vf", "scale=360:-1", tmp],
                       creationflags=QUIET, timeout=4, stderr=subprocess.DEVNULL)
        if os.path.exists(tmp):
            self.setPixmap(QPixmap(tmp).scaled(self.width(), self.height(), Qt.KeepAspectRatio, Qt.SmoothTransformation))


class Keeps(QObject):
    def __init__(self):
        super().__init__()
        self.app = QApplication.instance()
        self.settings = QSettings("Shenaniganz", "ToneKeeps")
        self.folder = self.settings.value("folder", os.path.join(
            os.path.expanduser("~"), "Videos", "Tone Keeps"))
        os.makedirs(self.folder, exist_ok=True)
        self.rec = Recorder(self.folder); self.rec.status.connect(self.on_status)
        self.rec.seconds = int(self.settings.value("buffer", 120))
        self.mic_name = self.settings.value("mic", "")
        self.overlay = Overlay(self); self.preview = Preview(self.folder)
        self.panel = self.build_panel()
        self.tray = self.build_tray()
        self.register_hotkeys()
        self.panel.show(); self.overlay.show()

    def build_panel(self):
        win = QWidget(); win.setWindowTitle("Tone Keeps"); win.setWindowIcon(QIcon(logo()))
        win.resize(420, 300); win.setStyleSheet(STYLE)
        wrap = QVBoxLayout(win); card = QFrame(objectName="card"); wrap.addWidget(card)
        box = QVBoxLayout(card); box.setContentsMargins(22, 20, 22, 20); box.setSpacing(12)
        head = QHBoxLayout()
        badge = QLabel(); badge.setPixmap(logo().scaled(40, 40, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        t = QLabel("Tone Keeps", objectName="title")
        head.addWidget(badge); head.addWidget(t); head.addStretch()
        box.addLayout(head)
        self.status = QLabel("Off"); self.status.setStyleSheet(f"color:{LIME};font-weight:700")
        box.addWidget(self.status)
        self.mic_box = QComboBox(); self.mic_box.addItem("No microphone", "")
        try:
            from PySide6.QtMultimedia import QMediaDevices
            for d in QMediaDevices.audioInputs(): self.mic_box.addItem(d.description(), d.description())
            i = self.mic_box.findData(self.mic_name)
            if i >= 0: self.mic_box.setCurrentIndex(i)
        except Exception: pass
        self.mic_box.currentIndexChanged.connect(lambda: setattr(self, "mic_name", self.mic_box.currentData()))
        box.addWidget(QLabel("Microphone")); box.addWidget(self.mic_box)
        box.addWidget(QLabel("Clip length (seconds back)"))
        self.secs = QSlider(Qt.Horizontal); self.secs.setRange(10, 120); self.secs.setValue(min(60, self.rec.seconds))
        self.secs_label = QLabel("60s"); self.secs.valueChanged.connect(lambda v: self.secs_label.setText(f"{v}s"))
        r = QHBoxLayout(); r.addWidget(self.secs); r.addWidget(self.secs_label); box.addLayout(r)
        row = QHBoxLayout()
        self.rec_btn = QPushButton("Start recording", objectName="rec"); self.rec_btn.clicked.connect(self.toggle_record)
        clip_btn = QPushButton("Save clip  (F9)"); clip_btn.clicked.connect(self.save_clip)
        prev_btn = QPushButton("Preview"); prev_btn.clicked.connect(lambda: self.preview.setVisible(not self.preview.isVisible()))
        for b in (self.rec_btn, clip_btn, prev_btn): row.addWidget(b)
        box.addLayout(row)
        hint = QLabel("F9 saves a clip · F10 starts/stops · drag the bar anywhere")
        hint.setStyleSheet("color:#888;font-size:11px"); box.addWidget(hint)
        return win

    def build_tray(self):
        tray = QSystemTrayIcon(QIcon(logo())); tray.setToolTip("Tone Keeps")
        menu = QMenu()
        for name, fn in (("Show window", self.panel.show), ("Save clip", self.save_clip),
                         ("Start/stop", self.toggle_record), ("Quit", self.quit)):
            act = QAction(name, menu); act.triggered.connect(fn); menu.addAction(act)
        tray.setContextMenu(menu); tray.activated.connect(
            lambda r: self.panel.show() if r == QSystemTrayIcon.Trigger else None)
        tray.show(); return tray

    def register_hotkeys(self):
        # global hotkeys on Windows via RegisterHotKey; falls back to in-app shortcuts
        self.hotkeys = False
        if os.name == "nt":
            try:
                import ctypes, ctypes.wintypes
                self.user32 = ctypes.windll.user32
                self.user32.RegisterHotKey(None, 1, 0, 0x78)  # F9
                self.user32.RegisterHotKey(None, 2, 0, 0x79)  # F10
                threading.Thread(target=self.hotkey_loop, daemon=True).start()
                self.hotkeys = True
            except Exception: pass
        if not self.hotkeys:
            from PySide6.QtGui import QShortcut
            QShortcut(QKeySequence("F9"), self.panel, activated=self.save_clip)
            QShortcut(QKeySequence("F10"), self.panel, activated=self.toggle_record)

    def hotkey_loop(self):
        import ctypes
        msg = ctypes.wintypes.MSG()
        while self.user32.GetMessageA(ctypes.byref(msg), None, 0, 0):
            if msg.message == 0x0312:
                (self.save_clip if msg.wParam == 1 else self.toggle_record)()

    def on_status(self, text):
        self.status.setText(text)
        on = self.rec.running()
        self.overlay.dot.setStyleSheet(f"color:{'#ff3b30' if on else '#777'};font-size:18px")
        self.rec_btn.setText("Stop recording" if on else "Start recording")

    def toggle_record(self):
        if self.rec.running(): self.rec.stop()
        else:
            self.settings.setValue("mic", self.mic_name)
            self.rec.start(self.mic_name)

    def toggle_mic(self):
        if not self.mic_name and self.mic_box.count() > 1:
            self.mic_box.setCurrentIndex(1)
        self.mic_name = self.mic_box.currentData() if self.overlay.mic.isChecked() else ""
        if self.rec.running(): self.rec.start(self.mic_name)

    def save_clip(self):
        self.settings.setValue("buffer", self.rec.seconds)
        self.rec.save_clip(self.secs.value())

    def quit(self):
        self.rec.stop(); self.app.quit()


def crash(kind, value, tb):
    popup("Tone Keeps error", "".join(traceback.format_exception(kind, value, tb))[-1500:])


if __name__ == "__main__":
    sys.excepthook = crash
    if os.name == "nt":
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Shenaniganz.ToneKeeps")
    app = QApplication(sys.argv); app.setQuitOnLastWindowClosed(False); app.setStyleSheet(STYLE)
    keeps = Keeps()
    QTimer.singleShot(int(os.environ.get("TONE_TEST_MS", "0")) or 2**31 - 1, app.quit)
    sys.exit(app.exec())

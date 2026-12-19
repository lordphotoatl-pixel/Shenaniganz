"""Stash: a lightweight background clipper. Double-click to launch (needs Python 3)."""
import base64, os, subprocess, sys, time, traceback, collections, threading


def popup(title, text):
    from PySide6.QtWidgets import QApplication, QMessageBox
    app = QApplication.instance() or QApplication([])
    QMessageBox.information(None, title, text)


try:
    import PySide6, imageio_ffmpeg
except ImportError:
    import tkinter.messagebox as mb
    mb.showinfo("Stash", "First launch: press OK to download the engine (PySide6 and FFmpeg).\n"
                              "It can take a few minutes. Stash opens when it's done.")
    exe = sys.executable.replace("pythonw.exe", "python.exe")
    if subprocess.call([exe, "-m", "pip", "install", "PySide6", "imageio-ffmpeg"]) != 0:
        mb.showinfo("Stash", "Download failed. Check your internet, then run:\npip install PySide6 imageio-ffmpeg")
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
        self.setWindowTitle("Stash - preview"); self.resize(360, 210)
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


from PySide6.QtWidgets import QDialog, QVBoxLayout, QLabel, QFormLayout, QDialogButtonBox, QKeySequenceEdit

def _vk(name):
    name=(name or "").strip().upper()
    if len(name)==1 and name.isalnum(): return ord(name)
    if name.startswith("F") and name[1:].isdigit():
        k=int(name[1:])
        if 1<=k<=24: return 0x6F+k
    return {"SPACE":0x20,"ENTER":0x0D,"RETURN":0x0D,"TAB":0x09,"INSERT":0x2D,"DELETE":0x2E,
            "HOME":0x24,"END":0x23,"UP":0x26,"DOWN":0x28,"LEFT":0x25,"RIGHT":0x27}.get(name.replace(" ",""),0x78)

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

class Keeps(QObject):
    def __init__(self):
        super().__init__()
        self.app = QApplication.instance()
        self.settings = QSettings("Shenaniganz", "Stash")
        self.keys = {"save": self.settings.value("key_save","F9") or "F9", "rec": self.settings.value("key_rec","F10") or "F10"}
        self._scuts = []
        self.folder = self.settings.value("folder", os.path.join(
            os.path.expanduser("~"), "Videos", "Stash"))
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
        win = QWidget(); win.setWindowTitle("Stash"); win.setWindowIcon(QIcon(logo()))
        win.resize(420, 300); win.setStyleSheet(STYLE)
        wrap = QVBoxLayout(win); card = QFrame(objectName="card"); wrap.addWidget(card)
        box = QVBoxLayout(card); box.setContentsMargins(22, 20, 22, 20); box.setSpacing(12)
        head = QHBoxLayout()
        badge = QLabel(); badge.setPixmap(logo().scaled(40, 40, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        t = QLabel("Stash", objectName="title")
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
        self.clip_btn = QPushButton(f"Save clip  ({self.keys['save']})"); self.clip_btn.clicked.connect(self.save_clip)
        prev_btn = QPushButton("Preview"); prev_btn.clicked.connect(lambda: self.preview.setVisible(not self.preview.isVisible()))
        keys_btn = QPushButton("⌨ Keys"); keys_btn.clicked.connect(self.open_keys)
        for b in (self.rec_btn, self.clip_btn, prev_btn, keys_btn): row.addWidget(b)
        box.addLayout(row)
        self.hint = QLabel("F9 saves a clip · F10 starts/stops · drag the bar anywhere")
        self.hint.setStyleSheet("color:#888;font-size:11px"); box.addWidget(self.hint)
        fr = QHBoxLayout()
        flbl = QLabel("Clips save to:"); flbl.setStyleSheet("color:#aaa;font-size:11px"); fr.addWidget(flbl)
        self.folder_lbl = QLabel(self.folder); self.folder_lbl.setStyleSheet("color:#8ecbff;font-size:11px")
        self.folder_lbl.setTextInteractionFlags(Qt.TextSelectableByMouse); fr.addWidget(self.folder_lbl, 1)
        cb = QPushButton("Change…"); cb.clicked.connect(self.change_folder); fr.addWidget(cb)
        ob = QPushButton("Open"); ob.clicked.connect(self.open_folder); fr.addWidget(ob)
        box.addLayout(fr)
        return win

    def change_folder(self):
        from PySide6.QtWidgets import QFileDialog
        d = QFileDialog.getExistingDirectory(self.panel, "Choose where clips are saved", self.folder)
        if d:
            self.folder = d; self.settings.setValue("folder", d); os.makedirs(d, exist_ok=True)
            if getattr(self, "rec", None):
                self.rec.folder = d; self.rec.buffer = os.path.join(d, "_buffer"); os.makedirs(self.rec.buffer, exist_ok=True)
            self.folder_lbl.setText(d)

    def open_folder(self):
        from PySide6.QtGui import QDesktopServices
        from PySide6.QtCore import QUrl
        os.makedirs(self.folder, exist_ok=True); QDesktopServices.openUrl(QUrl.fromLocalFile(self.folder))

    def build_tray(self):
        tray = QSystemTrayIcon(QIcon(logo())); tray.setToolTip("Stash")
        menu = QMenu()
        for name, fn in (("Show window", self.panel.show), ("Save clip", self.save_clip),
                         ("Start/stop", self.toggle_record), ("Shortcut keys…", self.open_keys), ("Quit", self.quit)):
            act = QAction(name, menu); act.triggered.connect(fn); menu.addAction(act)
        tray.setContextMenu(menu); tray.activated.connect(
            lambda r: self.panel.show() if r == QSystemTrayIcon.Trigger else None)
        tray.show(); return tray

    def register_hotkeys(self):
        # global hotkeys on Windows via RegisterHotKey; falls back to in-app shortcuts. re-callable.
        from PySide6.QtGui import QShortcut
        for sc in self._scuts: sc.setParent(None)
        self._scuts = []
        save, rec = self.keys["save"], self.keys["rec"]
        if getattr(self, "user32", None):
            for i in (1, 2):
                try: self.user32.UnregisterHotKey(None, i)
                except Exception: pass
        registered = False
        if os.name == "nt":
            try:
                import ctypes, ctypes.wintypes
                self.user32 = ctypes.windll.user32
                self.user32.RegisterHotKey(None, 1, 0, _vk(save))
                self.user32.RegisterHotKey(None, 2, 0, _vk(rec))
                if not getattr(self, "_hk_thread", False):
                    threading.Thread(target=self.hotkey_loop, daemon=True).start(); self._hk_thread = True
                registered = True
            except Exception: pass
        if not registered:
            self._scuts = [QShortcut(QKeySequence(save), self.panel, activated=self.save_clip),
                           QShortcut(QKeySequence(rec), self.panel, activated=self.toggle_record)]
        if hasattr(self, "clip_btn"): self.clip_btn.setText(f"Save clip  ({save})")
        if hasattr(self, "hint"): self.hint.setText(f"{save} saves a clip · {rec} starts/stops · drag the bar anywhere")

    def open_keys(self):
        d = KeysDialog(self.panel, "Stash shortcut keys",
                       [("Save clip", self.keys["save"]), ("Start / stop", self.keys["rec"])])
        if d.exec():
            v = d.values()
            if v[0]: self.keys["save"] = v[0]
            if v[1]: self.keys["rec"] = v[1]
            self.settings.setValue("key_save", self.keys["save"]); self.settings.setValue("key_rec", self.keys["rec"])
            self.register_hotkeys()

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
    popup("Stash error", "".join(traceback.format_exception(kind, value, tb))[-1500:])


if __name__ == "__main__":
    sys.excepthook = crash
    if os.name == "nt":
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Shenaniganz.Stash")
    app = QApplication(sys.argv); app.setQuitOnLastWindowClosed(False); app.setStyleSheet(STYLE)
    keeps = Keeps()
    QTimer.singleShot(int(os.environ.get("TONE_TEST_MS", "0")) or 2**31 - 1, app.quit)
    sys.exit(app.exec())

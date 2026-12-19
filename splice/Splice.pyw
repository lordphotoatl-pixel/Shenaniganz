"""Splice: a lightweight clip editor. Trim, join, caption, export. Double-click to launch."""
import base64, os, sys, subprocess, threading, traceback


def popup(title, text):
    from PySide6.QtWidgets import QApplication, QMessageBox
    QApplication.instance() or QApplication([]); QMessageBox.information(None, title, text)


try:
    import PySide6, imageio_ffmpeg
except ImportError:
    import tkinter.messagebox as mb
    mb.showinfo("Splice", "First launch: press OK to install what Splice needs.\nIt can take a few minutes.")
    exe = sys.executable.replace("pythonw.exe", "python.exe")
    if os.system(f'"{exe}" -m pip install PySide6 imageio-ffmpeg') != 0:
        mb.showinfo("Splice", "Install failed. Run:\npip install PySide6 imageio-ffmpeg")
        sys.exit(1)

import imageio_ffmpeg
from PySide6.QtCore import Qt, QTimer, QUrl, QStandardPaths
from PySide6.QtGui import QColor, QIcon, QPixmap, QShortcut, QKeySequence
from PySide6.QtWidgets import (QApplication, QWidget, QLabel, QPushButton, QVBoxLayout, QHBoxLayout,
    QFrame, QListWidget, QListWidgetItem, QSlider, QFileDialog, QLineEdit)
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput
from PySide6.QtMultimediaWidgets import QVideoWidget

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
QUIET = getattr(subprocess, "CREATE_NO_WINDOW", 0)
ORANGE, INK, LINE = "#ffb03a", "#0a0a0c", "rgba(255,255,255,45)"
LOGO = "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"


def logo():
    p = QPixmap(); p.loadFromData(base64.b64decode(LOGO)); return p


def probe_duration(path):
    try:
        out = subprocess.run([FFMPEG, "-v", "error", "-i", path, "-f", "null", "-"],
                             capture_output=True, text=True, creationflags=QUIET, timeout=30)
        return None  # ffmpeg has no easy duration on null; player reports it instead
    except Exception:
        return None


STYLE = f"""
QWidget {{ color:#f3f3f5; font:13px 'Segoe UI'; }}
QFrame#card {{ background:{INK}; border:1px solid {LINE}; border-radius:16px; }}
QListWidget {{ background:rgba(255,255,255,14); border:1px solid {LINE}; border-radius:12px; padding:6px; }}
QListWidget::item:selected {{ background:{ORANGE}; color:black; border-radius:6px; }}
QPushButton {{ background:rgba(255,255,255,26); border:1px solid {LINE}; border-radius:11px; padding:8px 12px; font-weight:600; }}
QPushButton:hover {{ background:#c6ff3d; color:black; }}
QPushButton#go {{ background:{ORANGE}; color:black; border:0; font-weight:800; }}
QLineEdit {{ background:rgba(255,255,255,20); border:1px solid {LINE}; border-radius:8px; padding:5px; }}
QSlider::groove:horizontal {{ height:4px; background:rgba(255,255,255,55); }}
QSlider::handle:horizontal {{ width:14px; margin:-6px 0; border-radius:7px; background:{ORANGE}; }}
"""


def fmt(ms):
    s = int(ms / 1000); return f"{s//60:02d}:{s%60:02d}"


class Splice(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Splice"); self.setWindowIcon(QIcon(logo()))
        self.resize(960, 600); self.setStyleSheet(STYLE)
        self.clips = []  # each: {path, start_ms, end_ms, dur_ms}
        main = QHBoxLayout(self)

        # left: clip list
        left = QFrame(objectName="card"); lv = QVBoxLayout(left); left.setFixedWidth(300)
        head = QHBoxLayout()
        badge = QLabel(); badge.setPixmap(logo().scaled(34, 34, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        t = QLabel("Splice"); t.setStyleSheet("font-size:22px;font-weight:900")
        head.addWidget(badge); head.addWidget(t); head.addStretch(); lv.addLayout(head)
        self.list = QListWidget(); self.list.currentRowChanged.connect(self.load_clip); lv.addWidget(self.list)
        r1 = QHBoxLayout()
        for lbl, fn in (("Add", self.add_clips), ("Remove", self.remove), ("↑", self.up), ("↓", self.down)):
            b = QPushButton(lbl); b.clicked.connect(fn); r1.addWidget(b)
        lv.addLayout(r1); main.addWidget(left)

        # right: preview + trim + export
        right = QFrame(objectName="card"); rv = QVBoxLayout(right)
        self.video = QVideoWidget(); self.video.setStyleSheet("background:black;border-radius:10px")
        rv.addWidget(self.video, 1)
        self.player = QMediaPlayer(); self.audio = QAudioOutput(); self.player.setAudioOutput(self.audio)
        self.player.setVideoOutput(self.video)
        self.player.positionChanged.connect(self.on_pos); self.player.durationChanged.connect(self.on_dur)

        self.scrub = QSlider(Qt.Horizontal); self.scrub.sliderMoved.connect(self.player.setPosition)
        rv.addWidget(self.scrub)
        bar = QHBoxLayout()
        self.play_btn = QPushButton("Play"); self.play_btn.clicked.connect(self.play_pause)
        self.pos_lbl = QLabel("00:00"); self.trim_lbl = QLabel("trim: —")
        sets = QPushButton("Set start"); sets.clicked.connect(self.set_start)
        sete = QPushButton("Set end"); sete.clicked.connect(self.set_end)
        bar.addWidget(self.play_btn); bar.addWidget(self.pos_lbl); bar.addStretch()
        bar.addWidget(sets); bar.addWidget(sete); bar.addWidget(self.trim_lbl); rv.addLayout(bar)

        cap = QHBoxLayout()
        cap.addWidget(QLabel("Caption:")); self.caption = QLineEdit(); self.caption.setPlaceholderText("optional text burned on the whole video")
        cap.addWidget(self.caption); rv.addLayout(cap)
        mus = QHBoxLayout()
        self.music = ""
        self.music_btn = QPushButton("Add music"); self.music_btn.clicked.connect(self.pick_music)
        self.export_btn = QPushButton("Export video", objectName="go"); self.export_btn.clicked.connect(self.export)
        self.status = QLabel("Add clips to begin."); self.status.setStyleSheet("color:#8e8e93")
        mus.addWidget(self.music_btn); mus.addStretch(); mus.addWidget(self.export_btn)
        rv.addLayout(mus); rv.addWidget(self.status); main.addWidget(right, 1)

        QShortcut(QKeySequence(Qt.Key_Space), self, activated=self.play_pause)

    # ---- clip management ----
    def add_clips(self):
        paths, _ = QFileDialog.getOpenFileNames(self, "Add clips", "", "Video (*.mp4 *.mov *.mkv *.avi *.webm)")
        for p in paths:
            self.clips.append({"path": p, "start_ms": 0, "end_ms": 0, "dur_ms": 0})
            self.list.addItem(QListWidgetItem(os.path.basename(p)))
        if paths and self.list.currentRow() < 0: self.list.setCurrentRow(0)
        self.status.setText(f"{len(self.clips)} clip(s).")

    def remove(self):
        i = self.list.currentRow()
        if i >= 0: del self.clips[i]; self.list.takeItem(i)

    def up(self): self.move(-1)
    def down(self): self.move(1)
    def move(self, d):
        i = self.list.currentRow(); j = i + d
        if 0 <= i < len(self.clips) and 0 <= j < len(self.clips):
            self.clips[i], self.clips[j] = self.clips[j], self.clips[i]
            it = self.list.takeItem(i); self.list.insertItem(j, it); self.list.setCurrentRow(j)

    def load_clip(self, i):
        if 0 <= i < len(self.clips):
            self.player.setSource(QUrl.fromLocalFile(self.clips[i]["path"]))
            self.update_trim()

    # ---- playback ----
    def play_pause(self):
        if self.player.playbackState() == QMediaPlayer.PlayingState:
            self.player.pause(); self.play_btn.setText("Play")
        else:
            self.player.play(); self.play_btn.setText("Pause")

    def on_pos(self, ms):
        self.scrub.setValue(ms); self.pos_lbl.setText(fmt(ms))

    def on_dur(self, ms):
        self.scrub.setRange(0, ms)
        i = self.list.currentRow()
        if 0 <= i < len(self.clips):
            self.clips[i]["dur_ms"] = ms
            if self.clips[i]["end_ms"] == 0: self.clips[i]["end_ms"] = ms
            self.update_trim()

    def set_start(self):
        i = self.list.currentRow()
        if 0 <= i < len(self.clips): self.clips[i]["start_ms"] = self.player.position(); self.update_trim()

    def set_end(self):
        i = self.list.currentRow()
        if 0 <= i < len(self.clips): self.clips[i]["end_ms"] = self.player.position(); self.update_trim()

    def update_trim(self):
        i = self.list.currentRow()
        if 0 <= i < len(self.clips):
            c = self.clips[i]; self.trim_lbl.setText(f"trim: {fmt(c['start_ms'])} – {fmt(c['end_ms'] or c['dur_ms'])}")

    def pick_music(self):
        p, _ = QFileDialog.getOpenFileName(self, "Background music", "", "Audio (*.mp3 *.wav *.m4a *.aac)")
        if p: self.music = p; self.music_btn.setText("Music ✓")

    # ---- export ----
    def export(self):
        if not self.clips: self.status.setText("Add a clip first."); return
        _d = os.path.join(os.path.expanduser("~"), "Shenaniganz", "Splice"); os.makedirs(_d, exist_ok=True)
        out, _ = QFileDialog.getSaveFileName(self, "Export to",
            os.path.join(_d, "splice.mp4"), "MP4 (*.mp4)")
        if not out: return
        self.export_btn.setEnabled(False); self.status.setText("Exporting…")
        threading.Thread(target=self._render, args=(out, list(self.clips), self.caption.text(), self.music), daemon=True).start()

    def _render(self, out, clips, caption, music):
        try:
            tmp = out + ".parts"; os.makedirs(tmp, exist_ok=True); parts = []
            for n, c in enumerate(clips):
                seg = os.path.join(tmp, f"seg{n:03d}.mp4")
                a = max(0, c["start_ms"]) / 1000.0
                b = (c["end_ms"] or c["dur_ms"]) / 1000.0
                cmd = [FFMPEG, "-y", "-v", "error"]
                if a: cmd += ["-ss", f"{a:.3f}"]
                cmd += ["-i", c["path"]]
                if b > a: cmd += ["-t", f"{b-a:.3f}"]
                # normalize so clips always join cleanly
                cmd += ["-vf", "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:-1:-1:color=black,fps=30,format=yuv420p",
                        "-c:v", "libx264", "-preset", "veryfast", "-c:a", "aac", "-ar", "48000", "-ac", "2", seg]
                if subprocess.run(cmd, creationflags=QUIET).returncode != 0:
                    raise RuntimeError(f"clip {n+1} failed to process")
                parts.append(seg)
            listf = os.path.join(tmp, "list.txt")
            with open(listf, "w") as f:
                for p in parts: f.write(f"file '{p}'\n")
            joined = os.path.join(tmp, "joined.mp4")
            if subprocess.run([FFMPEG, "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", listf,
                               "-c", "copy", joined], creationflags=QUIET).returncode != 0:
                raise RuntimeError("joining clips failed")
            # caption / music pass
            if caption or music:
                cmd = [FFMPEG, "-y", "-v", "error", "-i", joined]
                if music: cmd += ["-i", music]
                vf = []
                if caption:
                    safe = caption.replace("'", "").replace(":", " ").replace("\\", "")
                    vf = ["-vf", f"drawtext=text='{safe}':fontcolor=white:fontsize=48:box=1:boxcolor=black@0.5:boxborderw=10:x=(w-text_w)/2:y=h-120"]
                cmd += vf
                if music:
                    cmd += ["-filter_complex", "[0:a][1:a]amix=inputs=2:duration=first:weights=1 0.35[a]", "-map", "0:v", "-map", "[a]"]
                cmd += ["-c:v", "libx264", "-preset", "veryfast", "-c:a", "aac", "-shortest", out]
                if subprocess.run(cmd, creationflags=QUIET).returncode != 0:
                    raise RuntimeError("caption/music pass failed")
            else:
                os.replace(joined, out)
            for p in os.listdir(tmp):
                try: os.remove(os.path.join(tmp, p))
                except OSError: pass
            try: os.rmdir(tmp)
            except OSError: pass
            self.status.setText(f"Exported to {out}")
        except Exception as e:
            self.status.setText(f"Export failed: {e}")
        finally:
            self.export_btn.setEnabled(True)


def crash(k, v, tb):
    popup("Splice error", "".join(traceback.format_exception(k, v, tb))[-1500:])


if __name__ == "__main__":
    sys.excepthook = crash
    if os.name == "nt":
        import ctypes; ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Shenaniganz.Splice")
    app = QApplication(sys.argv); app.setStyleSheet(STYLE)
    w = Splice(); w.show()
    QTimer.singleShot(int(os.environ.get("TONE_TEST_MS", "0")) or 2**31 - 1, app.quit)
    sys.exit(app.exec())

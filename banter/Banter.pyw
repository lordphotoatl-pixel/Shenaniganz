"""Banter: a multitrack podcast recorder. Every voice on its own track. Double-click to launch."""
import base64, os, sys, time, wave, threading, traceback


def popup(title, text):
    from PySide6.QtWidgets import QApplication, QMessageBox
    QApplication.instance() or QApplication([]); QMessageBox.information(None, title, text)


try:
    import PySide6, sounddevice, numpy, imageio_ffmpeg
except ImportError:
    import tkinter.messagebox as mb
    mb.showinfo("Banter", "First launch: press OK to install what Banter needs.\nIt can take a few minutes.")
    exe = sys.executable.replace("pythonw.exe", "python.exe")
    if os.system(f'"{exe}" -m pip install PySide6 sounddevice numpy imageio-ffmpeg') != 0:
        mb.showinfo("Banter", "Install failed. Run:\npip install PySide6 sounddevice numpy imageio-ffmpeg")
        sys.exit(1)

import numpy as np, sounddevice as sd, imageio_ffmpeg
from PySide6.QtCore import Qt, QTimer, QSettings
from PySide6.QtGui import QColor, QPainter, QIcon, QPixmap, QFont, QShortcut, QKeySequence
from PySide6.QtWidgets import (QApplication, QWidget, QLabel, QPushButton, QVBoxLayout, QHBoxLayout,
    QFrame, QCheckBox, QSpinBox)

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
PURPLE, INK, LINE = "#a855f7", "#0a0a0c", "rgba(255,255,255,45)"
LOGO = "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22MpLCxk3br1Nahs5h9SAkmScLlc3HXXPTz//AupmzyCd999F6fTac1EPPjn7HYnX3wxieLiYqt1zm6307fvGRlTyv5rFCDZMhWnZcuWlj9P38Dly5ej65plEaLRKD179qRdu3YZdf30LzZ+/Hi+/nomBQW1rMNp164teXl5AMycOZPFixeRlZVlVehEUSQSieD3+zj//GHcdts/GDXqUnJzc48IoCSrd04++ugjLr74b4RCIR555GHq1avHLbfcyqOP/vNP+9u09fD5vNx33/08+OCDJBIJRowYzjPPPJXRz5DJNHazdesWvvtuQYZrOe20PhY0fqysgHisSKCGodOoUcOMkqthGGzdug1JkmtM6Dbo3r0bTqcj4xdJ5++zZ3+LJClomm7N/1MUxaqOzZgxPWPVS5po2a5dO7744nMmTPiMv//9WnJz8zKGTx35purs319MVVUVkBwUWVJSgq7/eu3/91nHOIlEgt279xKPxwGoV6/eYTGLtELousa338610ktBEOjQoQOFhbWPaf/AMQ0pa9WqxcH0rJKS/VZffLJA5KZVq5aH7PlL35jy8rKMgxEEgaqqKmKxGNFolI0bN2U0U6ZN7aOPPkLPnr3QNI3du/fwySefsnHjhtQ0cfGIHMOBAwfyxReTaNKkCR9+OB4QeOedt7nuuuutgOuP3LaawzC8Xh+vv/4ab7/9Fl6vly1btjBmzBgrMD44I0gSUuz88MMPVrdxeqZAmzZtLLr5sXAD4rEw/8kgTMDr9WTcmkRCJRqNWbhCOso9mCxaUyhutyejoVNRZNavT24BicfjVFRUIkmidfvD4RAtWzanSZOmLFiwAE3TGDCgPz/99AOXX34FwWDQms13sL9VVZW+fftRr15dHn30n1x99dWMHj0al8vF3/52MQ6H/Q8tfkgLMRQKMXz4+XzzzUyuv/56ZFlmwYIFnH/+CFatWn3Yvob0OdlsNnbv3sO6desy3EmzZk0xDP2/0wIcDCAlSRbiIebNZlMOYe6mb3KLFs3RNNUq87rdLn75ZQezZs3G6/VhGOZBKZeJx+PjtddeY8yYB6328zp16vD+++/x9ttv0bx5knaenuiVjr4VReH5559n2LDhvPTSy9hsdiZO/IJzzhnCzTffSigUPioewOEuhCTJPP3000yY8Bnt27dH0zRef/0Nhg+/gC1btuD1en81w0jiERE2b96Scanq129g7T78r4kB0jN3g8HQIbV3j8d1CNkizeI53C8xcOBAbLYDNyPZhOnkySefZu3aNbRvn6zipUu2breb9evX8+GHH/Lzz6tYvnyldbt1XWfUqFF8++0cHn74IRo3bkx5ebnViOJyuYjFYkydOjXFMk6SVGbNmsXmzZsPW/Q5un1HAa699mpuu+1WAIqLi7nlllu5+eZbrJnDvwYqpc80kUiwd+/ejLPKzc21YqpjEQgeUwtQUrI/IwOw2WzUqlUrA8KNRGIUFxcfdl+faZr069eXvn3PoLo6kKrWJelbu3fv4uabb0VRbNYNTvcbptOpUCjERx99lDGG7t1330XXdR566EFmzJjO008/Sdu2bQiFQpSXl2MYRupQJWtwtM/n+9NDndOopWmaPP74v3j99f9Ys4p/y60cgNV1ysrKDlIw6XdbpeOuAGlefFFRkSXMdITftGlTq0Mm2TMYsfza4elSTu677168Xi/RaNTax+P3+1mxYgXz5s3LKI3WJFY6HE5mzJjJtm3bLFLplClTOO200/j008+oW7cOd999N99+O4dx495nxIjhZGdnU1lZSVVVgHg8nkEMPTB1XMqYNl5zvnDNQdPp57jdXr76aprVMZzk/Es1zupoF2InK6vHc6u5eGw6gQxsNjubN2+xPnBaQ3v06I6i2DIOdcGChVRWVhzC3E2b9T59TuWf/3zM2vVns9ms5UyH2wWQzjCcTgc7d+7k/ffHWYrRr19/Nm/exGWXXcYbb7yZ2jUsc/HFI5kw4TO++24er7/+Hy655GJatGiB0+kkFotRWVlBIBCgurqacDiSUg7tkKLRgeXSBolEss/RMEzWrl3NSy+9jCAIXHPNNTRp0oRQKPQH5gIeekmOJVn0GFUDTUQxSQEbPHgQhYWFFsjjcrmYMmUylZVV2O12JEli79499Op1Mi1aNM8Ag9I3yTRNevbsgcPh5Ouvv7amcddc+36kmjzA1q1bGDhwIAUFBbRv3x6v18fs2bM444wzqF27NsOGDUsNpPLTvHlzunbtwrBhw7jgghH07duXHj160LJlC+rWrYvP58+gmKUXUKmqmppqoiMIyWzF4XCRnZ1cXdOt20l06NCRLl26kJ+fx969e/nuuwVHTewQxeRewlNOOZVBgwZapJoffviBqVMn43T+XoLI4auB8rGalmGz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"
RATE = 48000


def logo():
    p = QPixmap(); p.loadFromData(base64.b64decode(LOGO)); return p


STYLE = f"""
QWidget {{ color:#f3f3f5; font:13px 'Segoe UI'; }}
QFrame#card {{ background:{INK}; border:1px solid {LINE}; border-radius:18px; }}
QFrame#track {{ background:rgba(255,255,255,14); border:1px solid {LINE}; border-radius:14px; }}
QPushButton {{ background:rgba(255,255,255,26); border:1px solid {LINE}; border-radius:12px; padding:9px 14px; font-weight:600; }}
QPushButton:hover {{ background:#c6ff3d; color:black; }}
QPushButton#rec {{ background:{PURPLE}; color:white; border:0; font-size:15px; }}
QCheckBox {{ font-weight:600; }}
"""


class Meter(QWidget):
    def __init__(self):
        super().__init__(); self.level = 0.0; self.setFixedHeight(10); self.setMinimumWidth(120)
    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.Antialiasing)
        p.setBrush(QColor(255, 255, 255, 22)); p.setPen(Qt.NoPen)
        p.drawRoundedRect(self.rect(), 5, 5)
        w = int(self.width() * min(1.0, self.level))
        col = QColor(PURPLE) if self.level < 0.9 else QColor("#ff3b30")
        p.setBrush(col); p.drawRoundedRect(0, 0, w, self.height(), 5, 5)


class Track:
    """One input device recording to its own WAV, with a live peak for the meter."""
    def __init__(self, index, name):
        self.index, self.name = index, name
        self.peak = 0.0; self.stream = self.wav = None

    def _cb(self, indata, frames, t, status):
        self.peak = float(np.abs(indata).max()) if indata.size else 0.0
        if self.wav:
            self.wav.writeframes((indata[:, 0] * 32767).astype("<i2").tobytes())

    def start(self, path):
        self.wav = wave.open(path, "wb"); self.wav.setnchannels(1); self.wav.setsampwidth(2); self.wav.setframerate(RATE)
        self.stream = sd.InputStream(device=self.index, channels=1, samplerate=RATE,
                                     dtype="float32", callback=self._cb); self.stream.start()

    def monitor(self):  # levels only, no file (before recording)
        self.stream = sd.InputStream(device=self.index, channels=1, samplerate=RATE,
                                     dtype="float32", callback=self._cb); self.stream.start()

    def stop(self):
        if self.stream: self.stream.stop(); self.stream.close(); self.stream = None
        if self.wav: self.wav.close(); self.wav = None
        self.peak = 0.0


class Banter(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Banter"); self.setWindowIcon(QIcon(logo()))
        self.resize(520, 560); self.setStyleSheet(STYLE)
        self.settings = QSettings("Shenaniganz", "Banter")
        self.folder = self.settings.value("folder", os.path.join(os.path.expanduser("~"), "Documents", "Banter"))
        self.recording = False; self.start_ts = 0; self.markers = []; self.rows = []

        wrap = QVBoxLayout(self); card = QFrame(objectName="card"); wrap.addWidget(card)
        box = QVBoxLayout(card); box.setContentsMargins(22, 20, 22, 20); box.setSpacing(12)
        head = QHBoxLayout()
        badge = QLabel(); badge.setPixmap(logo().scaled(40, 40, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        t = QLabel("Banter"); t.setStyleSheet("font-size:26px;font-weight:900")
        self.clock = QLabel("00:00"); self.clock.setStyleSheet(f"color:{PURPLE};font-weight:800;font-size:18px")
        head.addWidget(badge); head.addWidget(t); head.addStretch(); head.addWidget(self.clock)
        box.addLayout(head)
        box.addWidget(QLabel("Pick who's recording — each gets its own track:"))

        self.tracks_box = QVBoxLayout(); box.addLayout(self.tracks_box)
        self.build_tracks()

        row = QHBoxLayout()
        self.rec_btn = QPushButton("● Record", objectName="rec"); self.rec_btn.clicked.connect(self.toggle)
        self.mark_btn = QPushButton("Marker  (M)"); self.mark_btn.clicked.connect(self.mark); self.mark_btn.setEnabled(False)
        row.addWidget(self.rec_btn); row.addWidget(self.mark_btn); box.addLayout(row)
        self.status = QLabel("Ready"); self.status.setStyleSheet("color:#8e8e93"); box.addWidget(self.status)
        fr = QHBoxLayout()
        fl = QLabel("Voice tracks save to:"); fl.setStyleSheet("color:#8e8e93;font-size:11px"); fr.addWidget(fl)
        self.folder_lbl = QLabel(self.folder); self.folder_lbl.setStyleSheet("color:#8ecbff;font-size:11px"); fr.addWidget(self.folder_lbl, 1)
        cb = QPushButton("Change…"); cb.clicked.connect(self.change_folder); fr.addWidget(cb)
        ob = QPushButton("Open"); ob.clicked.connect(self.open_folder); fr.addWidget(ob)
        box.addLayout(fr)
        hint = QLabel("Each voice gets its own track. M drops a marker you can find later.")
        hint.setStyleSheet("color:#8e8e93;font-size:11px"); box.addWidget(hint)

        QShortcut(QKeySequence("M"), self, activated=self.mark)
        QShortcut(QKeySequence("Ctrl+R"), self, activated=self.toggle)
        QTimer(self, interval=60, timeout=self.tick).start()

    def build_tracks(self):
        self.rows = []
        try:
            devs = sd.query_devices()
        except Exception as e:
            self.tracks_box.addWidget(QLabel(f"No audio devices found. ({e})")); return
        seen = set()
        for i, d in enumerate(devs):
            if d["max_input_channels"] < 1 or d["name"] in seen: continue
            seen.add(d["name"])
            tile = QFrame(objectName="track"); r = QHBoxLayout(tile); r.setContentsMargins(12, 8, 12, 8)
            cb = QCheckBox(d["name"][:34]); meter = Meter()
            r.addWidget(cb); r.addStretch(); r.addWidget(meter)
            self.tracks_box.addWidget(tile)
            self.rows.append((Track(i, d["name"]), cb, meter))
        if not self.rows:
            self.tracks_box.addWidget(QLabel("No microphones detected. Plug one in and reopen Banter."))

    def change_folder(self):
        from PySide6.QtWidgets import QFileDialog
        d = QFileDialog.getExistingDirectory(self, "Choose where voice tracks are saved", self.folder)
        if d:
            self.folder = d; self.settings.setValue("folder", d)
            import os as _os; _os.makedirs(d, exist_ok=True); self.folder_lbl.setText(d)

    def open_folder(self):
        import os as _os; _os.makedirs(self.folder, exist_ok=True)
        from PySide6.QtGui import QDesktopServices
        from PySide6.QtCore import QUrl
        QDesktopServices.openUrl(QUrl.fromLocalFile(self.folder))

    def tick(self):
        for track, cb, meter in self.rows:
            if track.stream:
                meter.level = meter.level * 0.6 + track.peak * 0.4; meter.update()
            elif cb.isChecked() and not self.recording:
                try: track.monitor()
                except Exception: pass
            elif not cb.isChecked() and track.stream and not self.recording:
                track.stop(); meter.level = 0; meter.update()
        if self.recording:
            s = int(time.time() - self.start_ts); self.clock.setText(f"{s//60:02d}:{s%60:02d}")

    def toggle(self):
        if self.recording: self.stop()
        else: self.start()

    def start(self):
        armed = [(t, cb, m) for t, cb, m in self.rows if cb.isChecked()]
        if not armed:
            self.status.setText("Tick at least one track first."); return
        self.session = os.path.join(self.folder, time.strftime("session-%Y%m%d-%H%M%S"))
        os.makedirs(self.session, exist_ok=True)
        for track, cb, meter in self.rows:
            track.stop()  # drop monitor streams
        ok = 0
        for track, cb, meter in armed:
            safe = "".join(c for c in track.name if c.isalnum() or c in " -_")[:30].strip() or f"track{track.index}"
            try: track.start(os.path.join(self.session, safe + ".wav")); ok += 1
            except Exception as e: self.status.setText(f"{track.name}: {e}")
        if not ok: return
        self.recording = True; self.start_ts = time.time(); self.markers = []
        self.rec_btn.setText("■ Stop"); self.mark_btn.setEnabled(True)
        self.status.setText(f"Recording {ok} track(s)…")

    def stop(self):
        self.recording = False
        for track, cb, meter in self.rows:
            track.stop(); meter.level = 0; meter.update()
        if self.markers:
            with open(os.path.join(self.session, "markers.txt"), "w") as f:
                for s in self.markers: f.write(f"{s//60:02d}:{s%60:02d}\n")
        self.rec_btn.setText("● Record"); self.mark_btn.setEnabled(False)
        self.clock.setText("00:00")
        self.status.setText(f"Saved to {self.session}")
        self.export_mp3()

    def mark(self):
        if self.recording:
            s = int(time.time() - self.start_ts); self.markers.append(s)
            self.status.setText(f"Marker at {s//60:02d}:{s%60:02d}")

    def export_mp3(self):
        """Mix the tracks down to one MP3 for easy sharing (originals stay separate)."""
        wavs = [f for f in os.listdir(self.session) if f.endswith(".wav")]
        if not wavs: return
        out = os.path.join(self.session, "mixdown.mp3")
        cmd = [FFMPEG, "-y", "-v", "error"]
        for w in wavs: cmd += ["-i", os.path.join(self.session, w)]
        if len(wavs) > 1:
            cmd += ["-filter_complex", f"amix=inputs={len(wavs)}:normalize=0"]
        cmd += ["-b:a", "192k", out]
        def run():
            import subprocess
            subprocess.run(cmd, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        threading.Thread(target=run, daemon=True).start()


def crash(k, v, tb):
    popup("Banter error", "".join(traceback.format_exception(k, v, tb))[-1500:])


if __name__ == "__main__":
    sys.excepthook = crash
    if os.name == "nt":
        import ctypes; ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Shenaniganz.Banter")
    app = QApplication(sys.argv); app.setStyleSheet(STYLE)
    w = Banter(); w.show()
    QTimer.singleShot(int(os.environ.get("TONE_TEST_MS", "0")) or 2**31 - 1, app.quit)
    sys.exit(app.exec())

# Blip — Shenaniganz audiogram maker  |  PySide6
# Audio clip in, animated waveform video out. Great for podcast soundbites.
# Run:   pip install PySide6 pillow numpy opencv-python-headless imageio-ffmpeg
# Build: pyinstaller --onefile --noconsole --name Blip --collect-all imageio_ffmpeg Blip.pyw
import sys, os, subprocess
import numpy as np
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QLabel, QPushButton,
    QVBoxLayout, QHBoxLayout, QFrame, QComboBox, QLineEdit, QFileDialog, QColorDialog,
    QProgressBar, QSizePolicy)
from PySide6.QtGui import QPixmap, QImage, QColor
from PySide6.QtCore import Qt
from PIL import Image, ImageDraw, ImageFont
import imageio_ffmpeg

INK="#0b0b0d"; PANEL="#141417"; LINE="#26262b"; TEXT="#f3f3f5"; DIM="#9a9aa3"; ACCENT="#ffcf3a"
SR=44100; NBARS=56
SIZES={"Square 1080":(1080,1080),"Portrait 1080×1350":(1080,1350),"Story 1080×1920":(1080,1920)}

def _ff(): return imageio_ffmpeg.get_ffmpeg_exe()
def decode(path):
    raw=subprocess.run([_ff(),"-v","error","-i",path,"-f","s16le","-ac","1","-ar",str(SR),"-"],
                       capture_output=True).stdout
    s=np.frombuffer(raw,np.int16).astype(np.float32)/32768.0
    return s if len(s) else np.zeros(SR,np.float32)

def _band_setup(nbars):
    win=2048; bins=np.fft.rfftfreq(win,1/SR)
    edges=np.logspace(np.log10(40),np.log10(SR/2*0.9),nbars+1)
    idx=np.clip(np.digitize(bins,edges)-1,0,nbars-1)
    counts=np.bincount(idx,minlength=nbars).astype(np.float32); counts[counts==0]=1
    return win,np.hanning(win),idx,counts

def bands_for(samples,fps,nbars):
    win,hann,idx,counts=_band_setup(nbars); hop=SR/fps
    frames=max(1,int(len(samples)/SR*fps)); out=np.zeros((frames,nbars),np.float32)
    for i in range(frames):
        c=int(i*hop); seg=samples[c:c+win]
        if len(seg)<win: seg=np.pad(seg,(0,win-len(seg)))
        mag=np.abs(np.fft.rfft(seg*hann))
        out[i]=np.bincount(idx,weights=mag,minlength=nbars)/counts
    out=np.log1p(out*4); out/=(out.max()+1e-6)
    for i in range(1,frames): out[i]=np.maximum(out[i],out[i-1]*0.80)
    return out

def hx(c): c=c.lstrip("#"); return (int(c[0:2],16),int(c[2:4],16),int(c[4:6],16))
def _base(size,title,bg):
    W,H=size; im=Image.new("RGB",(W,H),bg); d=ImageDraw.Draw(im)
    if title:
        try: font=ImageFont.truetype("arialbd.ttf",int(H*0.045))
        except Exception:
            try: font=ImageFont.truetype("DejaVuSans-Bold.ttf",int(H*0.045))
            except Exception: font=ImageFont.load_default()
        tw=d.textlength(title,font=font); d.text(((W-tw)/2,H*0.08),title,fill=(243,243,245),font=font)
    return np.array(im)
def _draw(base,row,bar,progress):
    import cv2
    W=base.shape[1]; H=base.shape[0]; fr=base.copy(); n=len(row)
    span=int(W*0.80); bw=max(2,int(span/n*0.6)); gap=(span-bw*n)//max(1,n-1); x0=(W-span)//2; cy=H//2; maxh=int(H*0.28)
    for b in range(n):
        h=int(row[b]*maxh)+3; x=x0+b*(bw+gap)
        cv2.rectangle(fr,(x,cy-h),(x+bw,cy+h),bar,-1)
    pw=int(span*progress); cv2.rectangle(fr,(x0,int(H*0.85)),(x0+pw,int(H*0.85)+6),bar,-1)
    cv2.rectangle(fr,(x0,int(H*0.85)),(x0+span,int(H*0.85)+6),bar,1)
    return fr

def preview(path,size,title,bg,bar,nbars=NBARS):
    s=decode(path); b=bands_for(s,15,nbars); row=b[int(len(b)*0.45)] if len(b) else np.zeros(nbars)
    return Image.fromarray(_draw(_base(size,title,bg),row,bar,0.45))

def render(path,out,size,fps,title,bg,bar,nbars=NBARS,cb=None):
    s=decode(path); band=bands_for(s,fps,nbars); base=_base(size,title,bg); W,H=size; n=len(band)
    p=subprocess.Popen([_ff(),"-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(fps),
        "-i","-","-i",path,"-c:v","libx264","-pix_fmt","yuv420p","-c:a","aac","-shortest",out],stdin=subprocess.PIPE)
    for i in range(n):
        fr=_draw(base,band[i],bar,i/max(1,n-1))
        p.stdin.write(fr.tobytes())
        if cb and i%8==0: cb(int(i/n*100))
    p.stdin.close(); p.wait()
    if cb: cb(100)

QSS="""
QWidget{color:#c8f0d0;font-family:'JetBrains Mono','Consolas','Courier New',monospace;font-size:13px;background:transparent;}
QMainWindow,QWidget#root{background:#070a08;}
QLabel{background:transparent;}
QLabel#word{font-weight:700;font-size:16px;letter-spacing:2px;color:#39d353;}
QLabel#sec{color:#5f8a69;font-size:10px;font-weight:700;letter-spacing:1px;}
QFrame#panel{background:#0c110d;border-right:1px solid #1d3a24;}
QPushButton{border:1px solid #1d3a24;border-radius:8px;padding:9px 14px;font-weight:700;background:#0c1a10;color:#c8f0d0;}
QPushButton#primary{background:#39d353;color:#04120a;border:0;font-weight:700;}
QComboBox,QLineEdit{background:#040605;border:1px solid #1d3a24;border-radius:7px;padding:7px 9px;color:#c8f0d0;}
QProgressBar{background:#1d3a24;border:none;border-radius:6px;height:8px;text-align:center;color:transparent;}
QProgressBar::chunk{background:#39d353;border-radius:6px;}
"""

class Blip(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Blip — Shenaniganz"); self.resize(1100,760); self.setMinimumSize(900,600)
        self.audio=""; self.bg=(13,13,15); self.bar=hx(ACCENT)
        self._build()
    def _build(self):
        cen=QWidget(); cen.setObjectName("root"); self.setCentralWidget(cen); root=QVBoxLayout(cen); root.setContentsMargins(0,0,0,0); root.setSpacing(0)
        top=QWidget(); tl=QHBoxLayout(top); tl.setContentsMargins(18,10,18,10)
        dot=QLabel("\u25cf"); dot.setStyleSheet(f"color:{ACCENT};font-size:15px"); tl.addWidget(dot)
        w=QLabel("BLIP"); w.setObjectName("word"); tl.addWidget(w); tl.addSpacing(10)
        o=QPushButton("Open Audio"); o.clicked.connect(self.open_audio); tl.addWidget(o)
        tl.addStretch()
        self.exp=QPushButton("Export MP4"); self.exp.setObjectName("primary"); self.exp.clicked.connect(self.export); tl.addWidget(self.exp)
        root.addWidget(top); hr=QFrame(); hr.setFixedHeight(1); hr.setStyleSheet(f"background:{LINE}"); root.addWidget(hr)

        body=QHBoxLayout(); body.setContentsMargins(0,0,0,0); body.setSpacing(0); root.addLayout(body,1)
        panel=QFrame(); panel.setObjectName("panel"); panel.setFixedWidth(250); body.addWidget(panel)
        pl=QVBoxLayout(panel); pl.setContentsMargins(18,16,18,16); pl.setSpacing(6)
        def sec(t): L=QLabel(t); L.setObjectName("sec"); pl.addSpacing(8); pl.addWidget(L)
        sec("TITLE"); self.title=QLineEdit(); self.title.setPlaceholderText("Episode 12 — the big one")
        self.title.textChanged.connect(self._preview); pl.addWidget(self.title)
        sec("SIZE"); self.size=QComboBox(); self.size.addItems(SIZES.keys()); self.size.currentIndexChanged.connect(self._preview); pl.addWidget(self.size)
        sec("COLORS")
        cw=QHBoxLayout()
        self.bgb=QPushButton("Background"); self.bgb.clicked.connect(self.pick_bg); cw.addWidget(self.bgb)
        self.barb=QPushButton("Bars"); self.barb.clicked.connect(self.pick_bar); cw.addWidget(self.barb); pl.addLayout(cw)
        self.fname=QLabel("No audio loaded"); self.fname.setObjectName("sec"); self.fname.setWordWrap(True); pl.addSpacing(8); pl.addWidget(self.fname)
        pl.addStretch()
        self.bar_=QProgressBar(); self.bar_.setValue(0); pl.addWidget(self.bar_)

        right=QWidget(); rl=QVBoxLayout(right); rl.setContentsMargins(16,16,16,16)
        self.view=QLabel("Open an audio clip to preview the audiogram"); self.view.setAlignment(Qt.AlignCenter)
        self.view.setStyleSheet("background:#040605;border:1px solid #1d3a24;border-radius:12px;color:#5f8a69")
        self.view.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Expanding); rl.addWidget(self.view,1)
        body.addWidget(right,1)

    def open_audio(self):
        p,_=QFileDialog.getOpenFileName(self,"Open audio","","Audio (*.mp3 *.wav *.m4a *.aac *.ogg *.flac)")
        if p: self.audio=p; self.fname.setText(os.path.basename(p)); self._preview()
    def pick_bg(self):
        c=QColorDialog.getColor(QColor(*self.bg),self,"Background")
        if c.isValid(): self.bg=(c.red(),c.green(),c.blue()); self._preview()
    def pick_bar(self):
        c=QColorDialog.getColor(QColor(*self.bar),self,"Bars")
        if c.isValid(): self.bar=(c.red(),c.green(),c.blue()); self._preview()
    def _preview(self):
        if not self.audio: return
        try:
            im=preview(self.audio, SIZES[self.size.currentText()], self.title.text(), self.bg, self.bar)
        except Exception as e:
            self.view.setText("Preview failed: %s"%e); return
        d=im.convert("RGBA").tobytes("raw","RGBA")
        px=QPixmap.fromImage(QImage(d,im.width,im.height,QImage.Format_RGBA8888))
        self.view.setPixmap(px.scaled(self.view.size(),Qt.KeepAspectRatio,Qt.SmoothTransformation))
    def resizeEvent(self,e):
        super().resizeEvent(e); self._preview()
    def export(self):
        if not self.audio: self.fname.setText("Open an audio clip first."); return
        import os as _o; _d=_o.path.join(_o.path.expanduser("~"),"Shenaniganz","Blip"); _o.makedirs(_d,exist_ok=True)
        out,_=QFileDialog.getSaveFileName(self,"Export MP4",_o.path.join(_d,"audiogram.mp4"),"MP4 (*.mp4)")
        if not out: return
        self.exp.setEnabled(False); self.exp.setText("Rendering\u2026")
        try:
            render(self.audio,out,SIZES[self.size.currentText()],30,self.title.text(),self.bg,self.bar,
                   cb=lambda v:(self.bar_.setValue(v),QApplication.processEvents()))
            self.fname.setText("Saved: "+os.path.basename(out))
        except Exception as e:
            self.fname.setText("Export failed: %s"%e)
        self.exp.setEnabled(True); self.exp.setText("Export MP4")

if __name__=="__main__":
    app=QApplication(sys.argv); app.setStyle("Fusion"); app.setStyleSheet(QSS)
    _w=Blip(); _w.show(); sys.exit(app.exec())

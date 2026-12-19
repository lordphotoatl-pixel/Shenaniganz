# Slate — Shenaniganz self-tape studio  |  PySide6
# Record audition tapes with a teleprompter + framing guides. Clean export.
# Run:   pip install PySide6 pillow numpy opencv-python-headless sounddevice imageio-ffmpeg
# Build: pyinstaller --onefile --noconsole --name Slate --collect-all imageio_ffmpeg Slate.pyw
import sys, os, time, wave, tempfile, subprocess
import numpy as np
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QLabel, QPushButton,
    QVBoxLayout, QHBoxLayout, QFrame, QPlainTextEdit, QSlider, QFileDialog, QComboBox, QSizePolicy)
from PySide6.QtGui import QPixmap, QImage
from PySide6.QtCore import Qt, QTimer
from PIL import Image, ImageDraw, ImageFont
import imageio_ffmpeg
try:
    import cv2
except Exception:
    cv2=None
try:
    import sounddevice as sd
except Exception:
    sd=None

INK="#faf8f3"; PANEL="#f3efe7"; LINE="#e7e3da"; TEXT="#1c1a17"; DIM="#8a8578"; ACCENT="#e23744"
AR=44100

def _font(px):
    for n in ("arialbd.ttf","DejaVuSans-Bold.ttf","Arial.ttf"):
        try: return ImageFont.truetype(n,px)
        except Exception: pass
    return ImageFont.load_default()

QSS=f"""
QWidget{{background:{INK};color:{TEXT};font-family:'Inter','Segoe UI','Arial',sans-serif;font-size:13px;}}
QLabel{{background:transparent;}}
QLabel#word{{font-family:'Georgia','Times New Roman',serif;font-size:22px;font-weight:600;letter-spacing:-.5px;color:{TEXT};}}
QLabel#sec{{color:{DIM};font-size:10px;font-weight:700;letter-spacing:1px;}}
QFrame#panel{{background:{PANEL};border-left:1px solid {LINE};}}
QPushButton{{border:none;border-radius:999px;padding:8px 16px;font-weight:600;background:#ece8df;color:{TEXT};}}
QPushButton#rec{{background:{ACCENT};color:#ffffff;font-weight:700;}}
QPushButton#chip{{background:transparent;color:{DIM};padding:7px 12px;font-size:12px;border-radius:999px;border:1px solid {LINE};}}
QPushButton#chip:checked{{background:{TEXT};color:#faf8f3;border:0;}}
QPlainTextEdit,QComboBox{{background:#ffffff;border:1px solid {LINE};border-radius:9px;padding:7px 9px;color:{TEXT};}}
QSlider::groove:horizontal{{height:4px;background:{LINE};border-radius:2px;}}
QSlider::handle:horizontal{{width:14px;height:14px;margin:-6px 0;border-radius:7px;background:{TEXT};}}
QSlider::sub-page:horizontal{{background:{ACCENT};border-radius:2px;}}
"""

class Slate(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Slate — Shenaniganz"); self.resize(1240,780); self.setMinimumSize(1000,640)
        self.cap=None; self.W=1280; self.H=720
        self.guides=True; self.prompt_on=True; self.playing=False
        self.scroll=0.0; self.speed=40; self.fsize=42
        self.prompt_img=None; self.recording=False
        self.vw=None; self.tmpdir=None; self.vpath=None; self.apath=None; self.astream=None; self.abuf=[]; self.t0=0
        self._build()
        self.timer=QTimer(self); self.timer.timeout.connect(self._tick); self.timer.start(33)
        self._open_cam()

    def _build(self):
        cen=QWidget(); self.setCentralWidget(cen); root=QVBoxLayout(cen); root.setContentsMargins(0,0,0,0); root.setSpacing(0)
        top=QWidget(); tl=QHBoxLayout(top); tl.setContentsMargins(18,10,18,10)
        dot=QLabel("\u25cf"); dot.setStyleSheet(f"color:{ACCENT};font-size:15px"); tl.addWidget(dot)
        w=QLabel("Slate"); w.setObjectName("word"); tl.addWidget(w); tl.addSpacing(14)
        self.gb=QPushButton("Framing guides"); self.gb.setObjectName("chip"); self.gb.setCheckable(True); self.gb.setChecked(True)
        self.gb.clicked.connect(lambda:setattr(self,"guides",self.gb.isChecked())); tl.addWidget(self.gb)
        self.pb=QPushButton("Teleprompter"); self.pb.setObjectName("chip"); self.pb.setCheckable(True); self.pb.setChecked(True)
        self.pb.clicked.connect(lambda:setattr(self,"prompt_on",self.pb.isChecked())); tl.addWidget(self.pb)
        tl.addStretch()
        self.clock=QLabel("00:00"); self.clock.setObjectName("sec"); tl.addWidget(self.clock); tl.addSpacing(8)
        self.rb=QPushButton("\u25cf Record"); self.rb.setObjectName("rec"); self.rb.clicked.connect(self.toggle_rec); tl.addWidget(self.rb)
        root.addWidget(top); hr=QFrame(); hr.setFixedHeight(1); hr.setStyleSheet(f"background:{LINE}"); root.addWidget(hr)

        body=QHBoxLayout(); body.setContentsMargins(0,0,0,0); body.setSpacing(0); root.addLayout(body,1)
        vwrap=QWidget(); vl=QVBoxLayout(vwrap); vl.setContentsMargins(16,16,8,16)
        self.view=QLabel("Starting camera\u2026"); self.view.setAlignment(Qt.AlignCenter)
        self.view.setStyleSheet("background:#111;border:1px solid #e7e3da;border-radius:12px;color:#777")
        self.view.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Expanding); vl.addWidget(self.view,1)
        body.addWidget(vwrap,1)

        panel=QFrame(); panel.setObjectName("panel"); panel.setFixedWidth(330); body.addWidget(panel)
        pl=QVBoxLayout(panel); pl.setContentsMargins(18,16,18,16); pl.setSpacing(6)
        def sec(t): L=QLabel(t); L.setObjectName("sec"); pl.addSpacing(8); pl.addWidget(L)
        sec("SCRIPT")
        self.script=QPlainTextEdit(); self.script.setPlaceholderText("Paste your sides / lines here\u2026")
        self.script.textChanged.connect(self._mk_prompt); pl.addWidget(self.script,1)
        sec("PROMPTER")
        pw=QHBoxLayout()
        self.play=QPushButton("\u25b6 Scroll"); self.play.clicked.connect(self.toggle_scroll); pw.addWidget(self.play)
        rz=QPushButton("Reset"); rz.clicked.connect(lambda:setattr(self,"scroll",0.0)); pw.addWidget(rz); pl.addLayout(pw)
        sec("SPEED"); self.sp=QSlider(Qt.Horizontal); self.sp.setRange(10,120); self.sp.setValue(self.speed)
        self.sp.valueChanged.connect(lambda v:setattr(self,"speed",v)); pl.addWidget(self.sp)
        sec("TEXT SIZE"); self.fs=QSlider(Qt.Horizontal); self.fs.setRange(24,80); self.fs.setValue(self.fsize)
        self.fs.valueChanged.connect(self._set_fs); pl.addWidget(self.fs)
        self.msg=QLabel(""); self.msg.setObjectName("sec"); self.msg.setWordWrap(True); pl.addWidget(self.msg)

    # ---- camera
    def _open_cam(self):
        if cv2 is None: self.view.setText("Camera engine missing"); return
        try:
            self.cap=cv2.VideoCapture(0)
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH,1280); self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT,720)
            if not self.cap.isOpened(): self.cap=None; self.view.setText("No camera found \u2014 connect one and reopen Slate")
        except Exception:
            self.cap=None; self.view.setText("No camera found")

    def _set_fs(self,v): self.fsize=v; self._mk_prompt()
    def toggle_scroll(self):
        self.playing=not self.playing; self.play.setText(("\u2759\u2759 Pause") if self.playing else "\u25b6 Scroll")
    def _mk_prompt(self):
        txt=self.script.toPlainText().strip()
        if not txt: self.prompt_img=None; return
        W=self.W; font=_font(self.fsize); pad=int(W*0.08); maxw=W-2*pad
        words=txt.replace("\n"," \n ").split(" "); lines=[]; cur=""
        dummy=ImageDraw.Draw(Image.new("RGB",(10,10)))
        for wd in words:
            if wd=="\n": lines.append(cur); cur=""; continue
            t=(cur+" "+wd).strip()
            if dummy.textlength(t,font=font)<=maxw: cur=t
            else: lines.append(cur); cur=wd
        if cur: lines.append(cur)
        lh=int(self.fsize*1.6); H=len(lines)*lh+int(self.H*0.42)+40
        img=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(img); y=20
        for ln in lines:
            tw=d.textlength(ln,font=font); d.text(((W-tw)/2,y),ln,fill=(255,255,255,255),font=font); y+=lh
        self.prompt_img=np.array(img)

    def _compose(self, frame_rgb):
        h,w,_=frame_rgb.shape; f=frame_rgb
        if self.prompt_on and self.prompt_img is not None:
            band=int(h*0.42); f=f.copy(); f[:band]=(f[:band]*0.32).astype(np.uint8)
            pi=self.prompt_img
            if pi.shape[1]!=w:
                scale=w/pi.shape[1]; import cv2 as _c; pi=_c.resize(pi,(w,int(pi.shape[0]*scale)))
            top=int(self.scroll); sl=pi[top:top+band]
            if sl.shape[0]>0:
                a=sl[:,:,3:4].astype(np.float32)/255.0; reg=f[:sl.shape[0]]
                f[:sl.shape[0]]=(reg*(1-a)+sl[:,:,:3]*a).astype(np.uint8)
        if self.guides:
            import cv2 as _c; g=(255,255,255)
            for i in (1,2):
                _c.line(f,(w*i//3,0),(w*i//3,h),g,1); _c.line(f,(0,h*i//3),(w,h*i//3),g,1)
            _c.rectangle(f,(int(w*.06),int(h*.06)),(int(w*.94),int(h*.94)),g,1)   # safe area
            _c.line(f,(0,int(h*.17)),(w,int(h*.17)),(255,77,106),1)                # headroom
        return f

    def _synthetic(self):
        g=np.zeros((self.H,self.W,3),np.uint8); g[:]= (40,42,48)
        import cv2 as _c
        _c.circle(g,(self.W//2,int(self.H*0.55)),180,(90,95,110),-1)
        _c.circle(g,(self.W//2,int(self.H*0.30)),95,(110,118,135),-1)
        return g

    def _tick(self):
        frame=None
        if self.cap is not None:
            ok,bgr=self.cap.read()
            if ok:
                import cv2 as _c; frame=_c.cvtColor(bgr,_c.COLOR_BGR2RGB)
                if self.recording and self.vw is not None: self.vw.write(bgr)
        if frame is None:
            if self.cap is None: return
            frame=self._synthetic()
        if self.playing and self.prompt_img is not None:
            self.scroll+=self.speed/30.0
            if self.scroll>self.prompt_img.shape[0]: self.scroll=0.0
        comp=self._compose(frame)
        if self.recording:
            self.clock.setText(time.strftime("%M:%S",time.gmtime(time.time()-self.t0)))
        im=Image.fromarray(comp); d=im.convert("RGBA").tobytes("raw","RGBA")
        px=QPixmap.fromImage(QImage(d,im.width,im.height,QImage.Format_RGBA8888))
        self.view.setPixmap(px.scaled(self.view.size(),Qt.KeepAspectRatio,Qt.SmoothTransformation))

    # ---- recording
    def toggle_rec(self):
        if not self.recording: self._start_rec()
        else: self._stop_rec()
    def _start_rec(self):
        if self.cap is None: self.msg.setText("No camera to record."); return
        import cv2 as _c
        self.tmpdir=tempfile.mkdtemp(prefix="slate_"); self.vpath=os.path.join(self.tmpdir,"v.mp4")
        self.vw=_c.VideoWriter(self.vpath,_c.VideoWriter_fourcc(*"mp4v"),30,(self.W,self.H))
        self.abuf=[]; self.apath=None
        if sd is not None:
            try:
                self.apath=os.path.join(self.tmpdir,"a.wav")
                self.astream=sd.InputStream(samplerate=AR,channels=1,dtype="int16",
                    callback=lambda indata,frames,t,s:self.abuf.append(indata.copy()))
                self.astream.start()
            except Exception: self.astream=None; self.apath=None
        self.recording=True; self.t0=time.time(); self.rb.setText("\u25a0 Stop")
        self.msg.setText("Recording\u2026" + ("" if self.apath else "  (no mic found — video only)"))
    def _stop_rec(self):
        self.recording=False; self.rb.setText("\u25cf Record")
        if self.vw is not None: self.vw.release(); self.vw=None
        if self.astream is not None:
            try: self.astream.stop(); self.astream.close()
            except Exception: pass
            self.astream=None
            if self.abuf and self.apath:
                data=np.concatenate(self.abuf,axis=0)
                w=wave.open(self.apath,"wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(AR); w.writeframes(data.tobytes()); w.close()
        import os as _o; _d=_o.path.join(_o.path.expanduser("~"),"Shenaniganz","Slate"); _o.makedirs(_d,exist_ok=True)
        out,_=QFileDialog.getSaveFileName(self,"Save tape",_o.path.join(_d,"selftape.mp4"),"MP4 (*.mp4)")
        if not out: self.msg.setText("Discarded."); return
        self._mux(out)
    def _mux(self,out):
        ff=imageio_ffmpeg.get_ffmpeg_exe()
        if self.apath and os.path.exists(self.apath):
            cmd=[ff,"-v","error","-y","-i",self.vpath,"-i",self.apath,"-c:v","libx264","-pix_fmt","yuv420p","-c:a","aac","-shortest",out]
        else:
            cmd=[ff,"-v","error","-y","-i",self.vpath,"-c:v","libx264","-pix_fmt","yuv420p",out]
        try: subprocess.run(cmd,check=True); self.msg.setText("Saved: "+os.path.basename(out))
        except Exception as e: self.msg.setText("Export failed: %s"%e)

    def closeEvent(self,e):
        try:
            if self.cap is not None: self.cap.release()
        except Exception: pass
        super().closeEvent(e)

if __name__=="__main__":
    app=QApplication(sys.argv); app.setStyle("Fusion"); app.setStyleSheet(QSS)
    Slate().show(); sys.exit(app.exec())

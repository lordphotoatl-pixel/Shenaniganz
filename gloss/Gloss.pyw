# Gloss — Shenaniganz photo editor  |  PySide6
# Open a photo, adjust with live sliders + filters, export PNG/JPG.
# Run:   pip install PySide6 pillow ;  python Gloss.pyw
# Build: pyinstaller --onefile --noconsole --name Gloss Gloss.pyw
import sys, os
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QLabel, QPushButton,
    QVBoxLayout, QHBoxLayout, QSlider, QFileDialog, QFrame, QGridLayout, QSizePolicy)
from PySide6.QtGui import QPixmap, QImage
from PySide6.QtCore import Qt, QTimer
from PIL import Image, ImageEnhance, ImageFilter, ImageOps, ImageDraw

INK="#0b0b0d"; PANEL="#141417"; LINE="#26262b"; TEXT="#f3f3f5"; DIM="#9a9aa3"; ACCENT="#ff7a5c"
FILTERS=["Original","B&W","Sepia","Vivid","Cool","Warm","Faded"]
def clip(v): return 0 if v<0 else 255 if v>255 else int(v)

QSS=f"""
QWidget{{background:{INK};color:{TEXT};font-family:'Archivo','Segoe UI','Arial',sans-serif;font-size:13px;}}
QLabel{{background:transparent;}}
QLabel#word{{font-family:'Archivo Black','Arial Black';font-size:15px;}}
QLabel#sec{{color:{DIM};font-size:10px;font-weight:700;}}
QFrame#panel{{background:{PANEL};border-right:1px solid {LINE};}}
QPushButton{{border:none;border-radius:9px;padding:8px 14px;font-weight:700;background:{LINE};color:{TEXT};}}
QPushButton#primary{{background:{ACCENT};color:#0b0b0d;font-family:'Archivo Black','Arial Black';}}
QPushButton#chip{{background:{LINE};color:{DIM};padding:6px 8px;font-size:11px;}}
QPushButton#chip:checked{{background:{ACCENT};color:#0b0b0d;}}
QSlider::groove:horizontal{{height:4px;background:{LINE};border-radius:2px;}}
QSlider::handle:horizontal{{width:14px;height:14px;margin:-6px 0;border-radius:7px;background:{TEXT};}}
QSlider::sub-page:horizontal{{background:{ACCENT};border-radius:2px;}}
"""

def pil2pix(im):
    im=im.convert("RGBA"); d=im.tobytes("raw","RGBA")
    return QPixmap.fromImage(QImage(d, im.width, im.height, QImage.Format_RGBA8888))

class Gloss(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Gloss — Shenaniganz"); self.resize(1180,760); self.setMinimumSize(940,600)
        self.src=None; self.base=None; self.filter="Original"
        self.defaults=dict(brightness=100,contrast=100,color=100,sharpness=100,warmth=0,blur=0,vignette=0)
        self.p=dict(self.defaults); self.sliders={}
        self._timer=QTimer(self); self._timer.setSingleShot(True); self._timer.timeout.connect(self.render)
        self._build()

    def _build(self):
        cen=QWidget(); self.setCentralWidget(cen); root=QVBoxLayout(cen); root.setContentsMargins(0,0,0,0); root.setSpacing(0)
        top=QWidget(); tl=QHBoxLayout(top); tl.setContentsMargins(18,10,18,10)
        dot=QLabel("\u25cf"); dot.setStyleSheet(f"color:{ACCENT};font-size:15px"); tl.addWidget(dot)
        w=QLabel("GLOSS"); w.setObjectName("word"); tl.addWidget(w); tl.addSpacing(10)
        b=QPushButton("Open"); b.clicked.connect(self.open_img); tl.addWidget(b)
        s=QPushButton("Save As"); s.setObjectName("primary"); s.clicked.connect(self.save_img); tl.addWidget(s)
        tl.addStretch(); r=QPushButton("Reset"); r.clicked.connect(self.reset); tl.addWidget(r)
        root.addWidget(top); hr=QFrame(); hr.setFixedHeight(1); hr.setStyleSheet(f"background:{LINE}"); root.addWidget(hr)

        body=QHBoxLayout(); body.setContentsMargins(0,0,0,0); body.setSpacing(0); root.addLayout(body,1)
        panel=QFrame(); panel.setObjectName("panel"); panel.setFixedWidth(270); body.addWidget(panel)
        pl=QVBoxLayout(panel); pl.setContentsMargins(18,16,18,16); pl.setSpacing(4)
        def sec(t): L=QLabel(t); L.setObjectName("sec"); pl.addSpacing(8); pl.addWidget(L)
        sec("ADJUST")
        for lbl,key,lo,hi in [("Brightness","brightness",20,200),("Contrast","contrast",20,200),
            ("Saturation","color",0,200),("Sharpness","sharpness",0,300),
            ("Warmth","warmth",-60,60),("Blur","blur",0,80),("Vignette","vignette",0,100)]:
            pl.addWidget(QLabel(lbl))
            sl=QSlider(Qt.Horizontal); sl.setRange(lo,hi); sl.setValue(self.defaults[key])
            sl.valueChanged.connect(lambda v,k=key:self._slide(k,v)); pl.addWidget(sl); self.sliders[key]=sl
        sec("FILTERS")
        fg=QGridLayout(); fg.setSpacing(5); pl.addLayout(fg); self.fbtns=[]
        for i,name in enumerate(FILTERS):
            fb=QPushButton(name); fb.setObjectName("chip"); fb.setCheckable(True); fb.setChecked(name=="Original")
            fb.clicked.connect(lambda _=0,n=name:self._set_filter(n)); fg.addWidget(fb,i//2,i%2); self.fbtns.append((name,fb))
        sec("TRANSFORM")
        tg=QHBoxLayout(); pl.addLayout(tg)
        for txt,fn in [("\u27f2",lambda:self._rot(90)),("\u27f3",lambda:self._rot(-90)),
                       ("\u21cb",lambda:self._flip("h")),("\u21c5",lambda:self._flip("v"))]:
            tb=QPushButton(txt); tb.clicked.connect(fn); tg.addWidget(tb)
        pl.addStretch()

        self.view=QLabel("Open a photo to start"); self.view.setAlignment(Qt.AlignCenter)
        self.view.setStyleSheet(f"background:#0f0f12;color:{DIM}"); self.view.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Expanding)
        body.addWidget(self.view,1)

    def _slide(self,k,v): self.p[k]=v; self._timer.start(40)
    def _set_filter(self,n):
        self.filter=n
        for name,b in self.fbtns: b.setChecked(name==n)
        self._timer.start(10)
    def reset(self):
        self.p=dict(self.defaults); self.filter="Original"
        for k,s in self.sliders.items(): s.blockSignals(True); s.setValue(self.defaults[k]); s.blockSignals(False)
        for name,b in self.fbtns: b.setChecked(name=="Original")
        if self.base is not None: self.render()
    def _rot(self,d):
        if self.base is not None: self.base=self.base.rotate(d,expand=True); self.render()
    def _flip(self,a):
        if self.base is not None: self.base=(ImageOps.mirror if a=="h" else ImageOps.flip)(self.base); self.render()

    def open_img(self):
        path,_=QFileDialog.getOpenFileName(self,"Open image","","Images (*.png *.jpg *.jpeg *.bmp *.webp *.tiff)")
        if not path: return
        try: im=ImageOps.exif_transpose(Image.open(path)).convert("RGB")
        except Exception as e: self.view.setText("Couldn't open: %s"%e); return
        self.src=im; self.base=im.copy(); self.reset(); self.render()
    def save_img(self):
        if self.base is None: return
        path,_=QFileDialog.getSaveFileName(self,"Save As","gloss.png","PNG (*.png);;JPEG (*.jpg)")
        if not path: return
        out=self.process(self.base)
        if path.lower().endswith((".jpg",".jpeg")): out=out.convert("RGB")
        out.save(path)

    def render(self):
        if self.base is None: return
        vw=max(self.view.width(),50); vh=max(self.view.height(),50)
        scale=min(vw/self.base.width, vh/self.base.height, 1.0)
        pv=self.base if scale>=1 else self.base.resize((max(1,int(self.base.width*scale)),max(1,int(self.base.height*scale))),Image.LANCZOS)
        self.view.setPixmap(pil2pix(self.process(pv)))

    def process(self,im):
        p=self.p; f=self.filter
        if f=="B&W": im=ImageOps.grayscale(im).convert("RGB")
        elif f=="Sepia": im=ImageOps.colorize(ImageOps.grayscale(im),(38,24,10),(255,228,180))
        elif f=="Vivid": im=ImageEnhance.Color(im).enhance(1.5); im=ImageEnhance.Contrast(im).enhance(1.12)
        elif f=="Cool": im=self._warm(im,-28)
        elif f=="Warm": im=self._warm(im,28)
        elif f=="Faded":
            im=ImageEnhance.Contrast(im).enhance(0.82); im=ImageEnhance.Color(im).enhance(0.85)
            im=Image.blend(im,Image.new("RGB",im.size,(230,226,216)),0.08)
        if p["warmth"]: im=self._warm(im,p["warmth"])
        im=ImageEnhance.Brightness(im).enhance(p["brightness"]/100)
        im=ImageEnhance.Contrast(im).enhance(p["contrast"]/100)
        im=ImageEnhance.Color(im).enhance(p["color"]/100)
        if p["sharpness"]!=100: im=ImageEnhance.Sharpness(im).enhance(p["sharpness"]/100)
        if p["blur"]>0: im=im.filter(ImageFilter.GaussianBlur(p["blur"]/10))
        if p["vignette"]>0: im=self._vignette(im,p["vignette"]/100)
        return im
    def _warm(self,im,amt):
        r,g,b=im.split(); r=r.point(lambda v:clip(v+amt)); b=b.point(lambda v:clip(v-amt))
        return Image.merge("RGB",(r,g,b))
    def _vignette(self,im,s):
        w,h=im.size; m=Image.new("L",(w,h),0)
        ImageDraw.Draw(m).ellipse([-w*0.12,-h*0.12,w*1.12,h*1.12],fill=255)
        m=m.filter(ImageFilter.GaussianBlur(min(w,h)*0.16))
        return Image.composite(im,ImageEnhance.Brightness(im).enhance(1-0.65*s),m)
    def resizeEvent(self,e):
        super().resizeEvent(e); self._timer.start(60)

if __name__=="__main__":
    app=QApplication(sys.argv); app.setStyle("Fusion"); app.setStyleSheet(QSS)
    Gloss().show(); sys.exit(app.exec())

# Gloss — Shenaniganz photo editor  |  PySide6  |  Photoshop-style pro workspace
# Tool rail + options bar + docked panels (Adjustments / Layers / History / Swatches).
# Run:   pip install PySide6 pillow numpy onnxruntime ;  python Gloss.pyw
# Build: pyinstaller --onefile --noconsole --name Gloss --add-data "u2netp.onnx;." Gloss.pyw
import sys, os
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QLabel, QPushButton,
    QVBoxLayout, QHBoxLayout, QSlider, QFileDialog, QFrame, QGridLayout, QSizePolicy,
    QScrollArea, QToolButton, QButtonGroup, QComboBox, QStatusBar)
from PySide6.QtGui import QPixmap, QImage, QPainter, QPen, QColor, QIcon, QAction
from PySide6.QtCore import Qt, QTimer, QSize
from PIL import Image, ImageEnhance, ImageFilter, ImageOps, ImageDraw
import numpy as np
try:
    import onnxruntime as _ort
except Exception:
    _ort=None

CANVAS="#1e1e1e"; MENUBG="#1b1b1b"; BAR="#2b2b2b"; RAIL="#282828"; PANEL="#323232"
HEAD="#3a3a3a"; LINE="#161616"; EDGE="#484848"; TEXT="#cfcfcf"; DIM="#8c8c8c"
SEL="#4a4a4a"; FIELD="#1f1f1f"
FILTERS=["Original","B&W","Sepia","Vivid","Cool","Warm","Faded"]
TOOLS=[("move","Move  (V)"),("marquee","Rectangular Marquee  (M)"),("lasso","Lasso  (L)"),
       ("crop","Crop  (C)"),("eyedrop","Eyedropper  (I)"),("brush","Brush  (B)"),
       ("eraser","Eraser  (E)"),("bucket","Paint Bucket  (G)"),("text","Type  (T)"),
       ("zoom","Zoom  (Z)"),("hand","Hand  (H)")]
def clip(v): return 0 if v<0 else 255 if v>255 else int(v)

def ticon(kind,col=TEXT,sz=22):
    pm=QPixmap(sz,sz); pm.fill(Qt.transparent); p=QPainter(pm); p.setRenderHint(QPainter.Antialiasing)
    pen=QPen(QColor(col)); pen.setWidthF(1.5); pen.setJoinStyle(Qt.RoundJoin); p.setPen(pen); p.setBrush(Qt.NoBrush)
    a,b,c=4,sz-4,sz//2
    if kind=="move":
        p.drawLine(c,a,c,b); p.drawLine(a,c,b,c)
        for x,y,dx,dy in[(c,a,-3,4),(c,a,3,4),(c,b,-3,-4),(c,b,3,-4),(a,c,4,-3),(a,c,4,3),(b,c,-4,-3),(b,c,-4,3)]:
            p.drawLine(x,y,x+dx,y+dy)
    elif kind=="marquee":
        pen.setStyle(Qt.DashLine); p.setPen(pen); p.drawRect(a,a,b-a,b-a)
    elif kind=="lasso":
        p.drawArc(a,a-1,b-a,b-a,40*16,290*16); p.drawLine(c-1,b-2,c+3,b)
    elif kind=="crop":
        p.drawLine(a+1,a+3,a+1,b); p.drawLine(a+1,a+3,b,a+3); p.drawLine(b-1,b-3,b-1,a); p.drawLine(b-1,b-3,a,b-3)
    elif kind=="eyedrop":
        p.drawLine(a+1,b-1,c+1,c-1); p.drawLine(c+1,c-1,b-2,a+2); p.drawLine(b-4,a,b,a+4)
    elif kind=="brush":
        p.drawLine(a+2,b-2,c+2,c); p.drawLine(c+1,c+1,b-2,a+3); p.drawLine(a+2,b-2,a+4,b)
    elif kind=="eraser":
        p.drawRect(a,c-1,b-a-3,c-a+2); p.drawLine(a+3,c-1,c+2,a+2); p.drawLine(b-3,c+(b-a)//2-2,b-3,a+2)
    elif kind=="bucket":
        p.drawLine(a+2,c,c+2,a); p.drawLine(c+2,a,b-2,c); p.drawLine(a+2,c,c,b-2); p.drawLine(c,b-2,b-2,c); p.drawLine(b,c,b,b-3)
    elif kind=="text":
        p.drawLine(a+1,a+2,b-1,a+2); p.drawLine(c,a+2,c,b)
    elif kind=="zoom":
        p.drawEllipse(a,a,b-a-3,b-a-3); p.drawLine(b-4,b-4,b,b)
    elif kind=="hand":
        p.drawArc(a+2,c-2,b-a-4,b-a,0,180*16)
        for i in range(4): p.drawLine(a+4+i*3,c-1,a+4+i*3,a+3)
    p.end(); return QIcon(pm)

QSS=f"""
QMainWindow,QWidget{{background:{CANVAS};color:{TEXT};font-family:'Segoe UI','Arial',sans-serif;font-size:12px;}}
QMenuBar{{background:{MENUBG};color:{TEXT};padding:2px;}}
QMenuBar::item{{padding:4px 9px;background:transparent;}}
QMenuBar::item:selected{{background:{SEL};}}
QMenu{{background:{BAR};color:{TEXT};border:1px solid {LINE};}}
QMenu::item{{padding:5px 20px;}}
QMenu::item:selected{{background:{SEL};}}
QFrame#bar{{background:{BAR};border-bottom:1px solid {LINE};}}
QFrame#rail{{background:{RAIL};border-right:1px solid {LINE};}}
QFrame#pcard{{background:{PANEL};border:1px solid {LINE};border-radius:3px;}}
QLabel#phead{{background:{HEAD};color:{TEXT};font-weight:600;padding:5px 9px;font-size:11px;}}
QLabel#sec{{color:{DIM};font-size:11px;}}
QLabel#tab{{background:{CANVAS};color:{TEXT};border:1px solid {LINE};border-bottom:2px solid {EDGE};padding:4px 12px;font-size:11px;}}
QToolButton{{background:{RAIL};border:1px solid transparent;border-radius:3px;padding:4px;}}
QToolButton:hover{{background:#333;}}
QToolButton:checked{{background:{SEL};border:1px solid {EDGE};}}
QPushButton{{background:#3a3a3a;border:1px solid {EDGE};border-radius:3px;padding:5px 11px;color:{TEXT};}}
QPushButton:hover{{background:#444;}}
QPushButton#chip{{background:#2c2c2c;border:1px solid {EDGE};padding:4px 6px;font-size:11px;color:{DIM};}}
QPushButton#chip:checked{{background:{SEL};color:{TEXT};}}
QComboBox{{background:{FIELD};border:1px solid {EDGE};border-radius:3px;padding:3px 8px;color:{TEXT};}}
QSlider::groove:horizontal{{height:3px;background:#1b1b1b;border-radius:1px;}}
QSlider::handle:horizontal{{width:11px;height:11px;margin:-5px 0;border-radius:2px;background:#b8b8b8;border:1px solid #6a6a6a;}}
QSlider::sub-page:horizontal{{background:#6f6f6f;border-radius:1px;}}
QScrollArea{{border:none;background:{PANEL};}}
QStatusBar{{background:{MENUBG};color:{DIM};}}
"""

def _model_path():
    base=getattr(sys,"_MEIPASS",os.path.dirname(os.path.abspath(__file__)))
    for cc in (os.path.join(base,"u2netp.onnx"),os.path.join(base,"_internal","u2netp.onnx"),
              os.path.join(os.path.dirname(sys.executable),"u2netp.onnx")):
        if os.path.exists(cc): return cc
    return os.path.join(base,"u2netp.onnx")
_SESS=None
def _bg_session():
    global _SESS
    if _SESS is None:
        if _ort is None: raise RuntimeError("engine missing")
        so=_ort.SessionOptions(); so.intra_op_num_threads=2
        _SESS=_ort.InferenceSession(_model_path(),so,providers=["CPUExecutionProvider"])
    return _SESS
def cut_out(im,feather=2):
    im=im.convert("RGB"); W,H=im.size; s=_bg_session()
    inp=im.resize((320,320),Image.LANCZOS); a=np.asarray(inp).astype(np.float32)/255.0
    a=(a-np.array([.485,.456,.406],np.float32))/np.array([.229,.224,.225],np.float32); a=a.transpose(2,0,1)[None]
    out=s.run(None,{s.get_inputs()[0].name:a})[0][0,0]; out=(out-out.min())/(out.max()-out.min()+1e-8)
    mask=Image.fromarray((out*255).astype("uint8")).resize((W,H),Image.LANCZOS)
    if feather: mask=mask.filter(ImageFilter.GaussianBlur(feather))
    r=im.convert("RGBA"); r.putalpha(mask); return r

def pil2pix(im):
    im=im.convert("RGBA"); d=im.tobytes("raw","RGBA")
    return QPixmap.fromImage(QImage(d,im.width,im.height,QImage.Format_RGBA8888))

class ColorChips(QWidget):
    def __init__(self):
        super().__init__(); self.setFixedSize(38,38)
        bg=QFrame(self); bg.setGeometry(12,12,24,24); bg.setStyleSheet(f"background:#1a1a1a;border:1px solid {EDGE}")
        fg=QFrame(self); fg.setGeometry(0,0,24,24); fg.setStyleSheet(f"background:#dcdcdc;border:1px solid {LINE}")

class Gloss(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Gloss"); self.resize(1280,800); self.setMinimumSize(1040,660)
        self.src=None; self.base=None; self.filter="Original"
        self.defaults=dict(brightness=100,contrast=100,color=100,sharpness=100,warmth=0,blur=0,vignette=0)
        self.p=dict(self.defaults); self.sliders={}; self.history=["New"]
        self._timer=QTimer(self); self._timer.setSingleShot(True); self._timer.timeout.connect(self.render)
        self._build()

    def _build(self):
        self.setStyleSheet(QSS); self._menus()
        cen=QWidget(); self.setCentralWidget(cen); root=QVBoxLayout(cen); root.setContentsMargins(0,0,0,0); root.setSpacing(0)
        bar=QFrame(); bar.setObjectName("bar"); bar.setFixedHeight=None; bar.setMinimumHeight(34); bar.setMaximumHeight(34)
        bl=QHBoxLayout(bar); bl.setContentsMargins(10,0,10,0); bl.setSpacing(10)
        self.toolname=QLabel("Move"); self.toolname.setStyleSheet("font-weight:600"); bl.addWidget(self.toolname)
        sv=QFrame(); sv.setFixedSize(1,18); sv.setStyleSheet(f"background:{EDGE}"); bl.addWidget(sv)
        bl.addWidget(QLabel("Mode:")); mode=QComboBox(); mode.addItems(["Normal","Multiply","Screen","Overlay"]); mode.setFixedWidth(110); bl.addWidget(mode)
        bl.addWidget(QLabel("Opacity:")); op=QComboBox(); op.addItems(["100%","75%","50%","25%"]); op.setFixedWidth(70); bl.addWidget(op)
        bl.addStretch(); root.addWidget(bar)
        body=QHBoxLayout(); body.setContentsMargins(0,0,0,0); body.setSpacing(0); root.addLayout(body,1)
        body.addWidget(self._rail()); body.addWidget(self._canvas(),1); body.addWidget(self._panels())
        sb=QStatusBar(); self.setStatusBar(sb); self.zlabel=QLabel("33.3%"); sb.addWidget(self.zlabel)
        self.dims=QLabel("   2100 px × 1500 px (300 ppi)"); sb.addWidget(self.dims)

    def _menus(self):
        mb=self.menuBar()
        spec=[("File",[("Open…",self.open_img),("Save As…",self.save_img),(None,None),("Exit",self.close)]),
              ("Edit",[("Reset Adjustments",self.reset)]),
              ("Image",[("Remove Background",self.cutout)]),
              ("Layer",[]),("Select",[]),
              ("Filter",[(n,(lambda _=0,x=n:self._set_filter(x))) for n in FILTERS]),
              ("View",[("Fit on Screen",self.render)]),("Window",[]),("Help",[])]
        for name,items in spec:
            m=mb.addMenu(name)
            for it in items:
                if it[0] is None: m.addSeparator()
                else:
                    act=QAction(it[0],self); act.triggered.connect(it[1]); m.addAction(act)

    def _rail(self):
        r=QFrame(); r.setObjectName("rail"); r.setFixedWidth(46); v=QVBoxLayout(r); v.setContentsMargins(6,8,6,8); v.setSpacing(4)
        self.tgroup=QButtonGroup(self); self.tgroup.setExclusive(True)
        for i,(kind,name) in enumerate(TOOLS):
            bt=QToolButton(); bt.setCheckable(True); bt.setIcon(ticon(kind)); bt.setIconSize(QSize(20,20)); bt.setToolTip(name)
            bt.setFixedSize(32,30); bt.clicked.connect(lambda _=0,n=name:self.toolname.setText(n.split("  ")[0]))
            if i==0: bt.setChecked(True)
            self.tgroup.addButton(bt); v.addWidget(bt,0,Qt.AlignHCenter)
        v.addStretch(); v.addWidget(ColorChips(),0,Qt.AlignHCenter); return r

    def _canvas(self):
        wrap=QWidget(); wv=QVBoxLayout(wrap); wv.setContentsMargins(0,0,0,0); wv.setSpacing(0)
        tabrow=QWidget(); tabrow.setStyleSheet(f"background:{MENUBG}"); tr=QHBoxLayout(tabrow); tr.setContentsMargins(8,4,8,0); tr.setSpacing(0)
        self.tab=QLabel("Untitled-1 @ 33.3% (RGB/8)   ×"); self.tab.setObjectName("tab"); tr.addWidget(self.tab); tr.addStretch(); wv.addWidget(tabrow)
        self.view=QLabel("Open an image  —  File ▸ Open"); self.view.setAlignment(Qt.AlignCenter)
        self.view.setStyleSheet(f"background:{CANVAS};color:{DIM}"); self.view.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Expanding)
        wv.addWidget(self.view,1); return wrap

    def _pcard(self,title):
        card=QFrame(); card.setObjectName("pcard"); c=QVBoxLayout(card); c.setContentsMargins(0,0,0,0); c.setSpacing(0)
        h=QLabel(title); h.setObjectName("phead"); c.addWidget(h)
        bodyw=QWidget(); bl=QVBoxLayout(bodyw); bl.setContentsMargins(9,8,9,9); bl.setSpacing(5); c.addWidget(bodyw)
        card.blay=bl; return card

    def _panels(self):
        host=QScrollArea(); host.setWidgetResizable(True); host.setFixedWidth(252)
        inner=QWidget(); inner.setStyleSheet(f"background:{PANEL}"); v=QVBoxLayout(inner); v.setContentsMargins(8,8,8,8); v.setSpacing(8)
        adj=self._pcard("Adjustments"); al=adj.blay
        for lbl,key,lo,hi in [("Brightness","brightness",20,200),("Contrast","contrast",20,200),
            ("Saturation","color",0,200),("Sharpness","sharpness",0,300),("Warmth","warmth",-60,60),
            ("Blur","blur",0,80),("Vignette","vignette",0,100)]:
            row=QHBoxLayout(); L=QLabel(lbl); L.setObjectName("sec"); L.setFixedWidth(72); row.addWidget(L)
            sl=QSlider(Qt.Horizontal); sl.setRange(lo,hi); sl.setValue(self.defaults[key])
            sl.valueChanged.connect(lambda v2,k=key:self._slide(k,v2)); row.addWidget(sl); self.sliders[key]=sl; al.addLayout(row)
        fg=QGridLayout(); fg.setSpacing(4); self.fbtns=[]
        for i,n in enumerate(FILTERS):
            fb=QPushButton(n); fb.setObjectName("chip"); fb.setCheckable(True); fb.setChecked(n=="Original")
            fb.clicked.connect(lambda _=0,x=n:self._set_filter(x)); fg.addWidget(fb,i//3,i%3); self.fbtns.append((n,fb))
        al.addSpacing(2); al.addLayout(fg)
        cb=QPushButton("Remove Background"); cb.clicked.connect(self.cutout); al.addSpacing(4); al.addWidget(cb); v.addWidget(adj)
        lay=self._pcard("Layers"); lr=QHBoxLayout(); th=QFrame(); th.setFixedSize(34,26); th.setStyleSheet(f"background:#555;border:1px solid {LINE}")
        eye=QLabel("◉"); eye.setStyleSheet(f"color:{DIM}"); lr.addWidget(eye); lr.addWidget(th); lr.addWidget(QLabel("  Background")); lr.addStretch()
        lay.blay.addLayout(lr); v.addWidget(lay)
        hist=self._pcard("History"); self.hlay=hist.blay; self._refresh_history(); v.addWidget(hist)
        sw=self._pcard("Swatches"); sg=QGridLayout(); sg.setSpacing(3)
        for i,cc in enumerate(["#111111","#555555","#aaaaaa","#ffffff","#b24a3a","#c98a3a","#9aa83a","#4a7a52","#3a6ea8","#5a4a8a"]):
            s=QFrame(); s.setFixedSize(18,18); s.setStyleSheet(f"background:{cc};border:1px solid {LINE}"); sg.addWidget(s,i//5,i%5)
        sw.blay.addLayout(sg); v.addWidget(sw); v.addStretch(); host.setWidget(inner); return host

    def _refresh_history(self):
        while self.hlay.count():
            it=self.hlay.takeAt(0)
            if it.widget(): it.widget().deleteLater()
        for h in self.history[-6:]:
            L=QLabel("  "+h); L.setStyleSheet("padding:2px"); self.hlay.addWidget(L)
    def _log(self,s): self.history.append(s); self._refresh_history()

    def _slide(self,k,v): self.p[k]=v; self._timer.start(40)
    def _set_filter(self,n):
        self.filter=n
        for name,b in self.fbtns: b.setChecked(name==n)
        if n!="Original": self._log(n)
        self._timer.start(10)
    def reset(self):
        self.p=dict(self.defaults); self.filter="Original"
        for k,s in self.sliders.items(): s.blockSignals(True); s.setValue(self.defaults[k]); s.blockSignals(False)
        for name,b in self.fbtns: b.setChecked(name=="Original")
        if self.base is not None: self.render()
    def open_img(self):
        path,_=QFileDialog.getOpenFileName(self,"Open","","Images (*.png *.jpg *.jpeg *.bmp *.webp *.tiff)")
        if not path: return
        try: im=ImageOps.exif_transpose(Image.open(path)).convert("RGB")
        except Exception as e: self.view.setText("Couldn't open: %s"%e); return
        self.src=im; self.base=im.copy(); self.history=["Open"]; self._refresh_history()
        self.dims.setText(f"   {im.width} px × {im.height} px (72 ppi)")
        self.tab.setText(os.path.basename(path)+" @ 33.3% (RGB/8)   ×"); self.reset(); self.render()
    def save_img(self):
        if self.base is None: return
        import os as _o; _d=_o.path.join(_o.path.expanduser("~"),"Shenaniganz","Gloss"); _o.makedirs(_d,exist_ok=True)
        path,_=QFileDialog.getSaveFileName(self,"Save As",_o.path.join(_d,"gloss.png"),"PNG (*.png);;JPEG (*.jpg)")
        if not path: return
        out=self.process(self.base)
        if path.lower().endswith((".jpg",".jpeg")):
            if out.mode=="RGBA":
                bg=Image.new("RGB",out.size,(255,255,255)); bg.paste(out,mask=out.getchannel("A")); out=bg
            else: out=out.convert("RGB")
        out.save(path); self._log("Export")
    def cutout(self):
        if self.base is None: return
        try: self.base=cut_out(self.base); self._log("Remove Background")
        except Exception as e: self.view.setText("Cut out unavailable: %s"%e); return
        self.render()
    def render(self):
        if self.base is None: return
        vw=max(self.view.width(),50); vh=max(self.view.height(),50)
        scale=min(vw/self.base.width,vh/self.base.height,1.0)
        pv=self.base if scale>=1 else self.base.resize((max(1,int(self.base.width*scale)),max(1,int(self.base.height*scale))),Image.LANCZOS)
        self.zlabel.setText(f"{int(scale*100)}%"); self.view.setPixmap(pil2pix(self.process(pv)))
    def process(self,im):
        p=self.p; f=self.filter; alpha=None
        if im.mode=="RGBA": alpha=im.getchannel("A"); im=im.convert("RGB")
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
        if alpha is not None: im=im.convert("RGBA"); im.putalpha(alpha)
        return im
    def _warm(self,im,amt):
        r,g,b=im.split(); r=r.point(lambda v:clip(v+amt)); b=b.point(lambda v:clip(v-amt)); return Image.merge("RGB",(r,g,b))
    def _vignette(self,im,s):
        w,h=im.size; m=Image.new("L",(w,h),0); ImageDraw.Draw(m).ellipse([-w*0.12,-h*0.12,w*1.12,h*1.12],fill=255)
        m=m.filter(ImageFilter.GaussianBlur(min(w,h)*0.16)); return Image.composite(im,ImageEnhance.Brightness(im).enhance(1-0.65*s),m)
    def resizeEvent(self,e): super().resizeEvent(e); self._timer.start(60)

if __name__=="__main__":
    app=QApplication(sys.argv); app.setStyle("Fusion"); app.setStyleSheet(QSS)
    Gloss().show(); sys.exit(app.exec())

# Doodle — Shenaniganz graphics editor  |  PySide6  |  Photoshop-style pro workspace
# Tool rail (brush, eraser, shapes, fill, type, eyedropper) + docked panels + transparent canvas.
# Run:   pip install PySide6 pillow numpy onnxruntime ;  python Doodle.pyw
# Build: pyinstaller --onefile --noconsole --name Doodle --add-data "u2netp.onnx;." Doodle.pyw
import sys, os
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QLabel, QPushButton,
    QVBoxLayout, QHBoxLayout, QGridLayout, QFrame, QSlider, QScrollArea, QFileDialog,
    QColorDialog, QInputDialog, QToolButton, QButtonGroup, QComboBox, QStatusBar, QSizePolicy)
from PySide6.QtGui import QPixmap, QImage, QColor, QPainter, QPen, QIcon, QAction
from PySide6.QtCore import Qt, QSize
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import numpy as np
try:
    import onnxruntime as _ort
except Exception:
    _ort=None

CANVAS="#1e1e1e"; MENUBG="#1b1b1b"; BAR="#2b2b2b"; RAIL="#282828"; PANEL="#323232"
HEAD="#3a3a3a"; LINE="#161616"; EDGE="#484848"; TEXT="#cfcfcf"; DIM="#8c8c8c"; SEL="#4a4a4a"; FIELD="#1f1f1f"
# icon_kind, canvas tool name, tooltip
DTOOLS=[("brush","Brush","Brush  (B)"),("eraser","Eraser","Eraser  (E)"),("line","Line","Line  (U)"),
        ("rect","Rect","Rectangle  (M)"),("ellipse","Ellipse","Ellipse  (O)"),("bucket","Fill","Paint Bucket  (G)"),
        ("text","Text","Type  (T)"),("eyedrop","Pick","Eyedropper  (I)")]
SWATCHES=["#ffffff","#0b0b0d","#ff3d8b","#4c8dff","#c6ff3d","#ffb03a","#a855f7","#22d3ee","#ff7a5c","#3dd6a0"]

def ticon(kind,col=TEXT,sz=22):
    pm=QPixmap(sz,sz); pm.fill(Qt.transparent); p=QPainter(pm); p.setRenderHint(QPainter.Antialiasing)
    pen=QPen(QColor(col)); pen.setWidthF(1.5); pen.setJoinStyle(Qt.RoundJoin); p.setPen(pen); p.setBrush(Qt.NoBrush)
    a,b,c=4,sz-4,sz//2
    if kind=="brush":
        p.drawLine(a+2,b-2,c+2,c); p.drawLine(c+1,c+1,b-2,a+3); p.drawLine(a+2,b-2,a+4,b)
    elif kind=="eraser":
        p.drawRect(a,c-1,b-a-3,c-a+2); p.drawLine(a+3,c-1,c+2,a+2); p.drawLine(b-3,c+(b-a)//2-2,b-3,a+2)
    elif kind=="line":
        p.drawLine(a+1,b-1,b-1,a+1)
    elif kind=="rect":
        p.drawRect(a,a+2,b-a,b-a-4)
    elif kind=="ellipse":
        p.drawEllipse(a,a+2,b-a,b-a-4)
    elif kind=="bucket":
        p.drawLine(a+2,c,c+2,a); p.drawLine(c+2,a,b-2,c); p.drawLine(a+2,c,c,b-2); p.drawLine(c,b-2,b-2,c); p.drawLine(b,c,b,b-3)
    elif kind=="text":
        p.drawLine(a+1,a+2,b-1,a+2); p.drawLine(c,a+2,c,b)
    elif kind=="eyedrop":
        p.drawLine(a+1,b-1,c+1,c-1); p.drawLine(c+1,c-1,b-2,a+2); p.drawLine(b-4,a,b,a+4)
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
QComboBox{{background:{FIELD};border:1px solid {EDGE};border-radius:3px;padding:3px 8px;color:{TEXT};}}
QSlider::groove:horizontal{{height:3px;background:#1b1b1b;border-radius:1px;}}
QSlider::handle:horizontal{{width:11px;height:11px;margin:-5px 0;border-radius:2px;background:#b8b8b8;border:1px solid #6a6a6a;}}
QSlider::sub-page:horizontal{{background:#6f6f6f;border-radius:1px;}}
QScrollArea{{border:none;background:{CANVAS};}}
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

class Canvas(QLabel):
    def __init__(self, app):
        super().__init__(); self.app=app; self.setMouseTracking(True)
        self.W,self.H=1000,620; self.img=Image.new("RGBA",(self.W,self.H),(0,0,0,0))
        self.undo=[]; self.last=None; self.start=None; self._checker(); self.refresh()
    def _checker(self):
        c=Image.new("RGBA",(self.W,self.H),(28,28,32,255)); d=ImageDraw.Draw(c); s=12
        for y in range(0,self.H,s):
            for x in range(0,self.W,s):
                if (x//s+y//s)%2==0: d.rectangle([x,y,x+s,y+s],fill=(36,36,42,255))
        self.checker=c
    def new(self,w,h):
        self.W,self.H=max(16,w),max(16,h); self.img=Image.new("RGBA",(self.W,self.H),(0,0,0,0))
        self.undo=[]; self._checker(); self.refresh()
    def load(self,im):
        self.W,self.H=im.size; self.img=im.convert("RGBA"); self.undo=[]; self._checker(); self.refresh()
    def refresh(self,overlay=None):
        view=self.checker.copy(); view.alpha_composite(self.img)
        if overlay is not None: view.alpha_composite(overlay)
        self.setPixmap(pil2pix(view)); self.resize(self.W,self.H)
        if hasattr(self.app,"_update_dims"): self.app._update_dims()
    def push(self):
        self.undo.append(self.img.copy())
        if len(self.undo)>25: self.undo.pop(0)
    def do_undo(self):
        if self.undo: self.img=self.undo.pop(); self.refresh()
    def clear(self):
        self.push(); self.img=Image.new("RGBA",(self.W,self.H),(0,0,0,0)); self.refresh()
    def _xy(self,e): p=e.position(); return int(p.x()), int(p.y())
    def mousePressEvent(self,e):
        x,y=self._xy(e); t=self.app.tool; col=self.app.color; sz=self.app.size
        if t=="Pick":
            if 0<=x<self.W and 0<=y<self.H:
                px=self.img.getpixel((x,y))
                if px[3]>0: self.app.set_color(QColor(px[0],px[1],px[2]))
            return
        if t=="Fill":
            self.push()
            try: ImageDraw.floodfill(self.img,(x,y),col,thresh=40)
            except Exception: pass
            self.refresh(); return
        if t=="Text":
            txt,ok=QInputDialog.getText(self,"Doodle","Text:")
            if ok and txt:
                self.push(); d=ImageDraw.Draw(self.img)
                try: font=ImageFont.truetype("arialbd.ttf",max(12,sz*3))
                except Exception:
                    try: font=ImageFont.truetype("DejaVuSans-Bold.ttf",max(12,sz*3))
                    except Exception: font=ImageFont.load_default()
                d.text((x,y),txt,fill=col,font=font); self.refresh()
            return
        self.push(); self.start=(x,y); self.last=(x,y)
        if t in ("Brush","Eraser"): self._dab(x,y)
    def mouseMoveEvent(self,e):
        if not (e.buttons() & Qt.LeftButton): return
        x,y=self._xy(e); t=self.app.tool; col=self.app.color; sz=self.app.size
        if t in ("Brush","Eraser") and self.last:
            d=ImageDraw.Draw(self.img); c=(0,0,0,0) if t=="Eraser" else col
            d.line([self.last,(x,y)],fill=c,width=sz); r=sz//2
            d.ellipse([x-r,y-r,x+r,y+r],fill=c); self.last=(x,y); self.refresh()
        elif t in ("Line","Rect","Ellipse") and self.start:
            ov=Image.new("RGBA",(self.W,self.H),(0,0,0,0)); self._shape(ImageDraw.Draw(ov),self.start,(x,y),col,sz,t); self.refresh(ov)
    def mouseReleaseEvent(self,e):
        t=self.app.tool
        if t in ("Line","Rect","Ellipse") and self.start:
            x,y=self._xy(e); self._shape(ImageDraw.Draw(self.img),self.start,(x,y),self.app.color,self.app.size,t); self.refresh()
        self.start=None; self.last=None
    def _dab(self,x,y):
        d=ImageDraw.Draw(self.img); r=self.app.size//2
        c=(0,0,0,0) if self.app.tool=="Eraser" else self.app.color
        d.ellipse([x-r,y-r,x+r,y+r],fill=c); self.refresh()
    def _shape(self,d,aa,bb,col,w,t):
        x0,y0=aa; x1,y1=bb
        if t=="Line": d.line([x0,y0,x1,y1],fill=col,width=w)
        else:
            box=[min(x0,x1),min(y0,y1),max(x0,x1),max(y0,y1)]
            (d.rectangle if t=="Rect" else d.ellipse)(box,outline=col,width=w)

class Doodle(QMainWindow):
    def __init__(self):
        super().__init__(); self.setWindowTitle("Doodle"); self.resize(1280,800); self.setMinimumSize(1040,660)
        self.tool="Brush"; self.color=(255,255,255,255); self.size=8
        self._build()
    def _build(self):
        self.setStyleSheet(QSS); self._menus()
        cen=QWidget(); self.setCentralWidget(cen); root=QVBoxLayout(cen); root.setContentsMargins(0,0,0,0); root.setSpacing(0)
        bar=QFrame(); bar.setObjectName("bar"); bar.setMinimumHeight(34); bar.setMaximumHeight(34)
        bl=QHBoxLayout(bar); bl.setContentsMargins(10,0,10,0); bl.setSpacing(10)
        self.toolname=QLabel("Brush"); self.toolname.setStyleSheet("font-weight:600"); bl.addWidget(self.toolname)
        sv=QFrame(); sv.setFixedSize(1,18); sv.setStyleSheet(f"background:{EDGE}"); bl.addWidget(sv)
        bl.addWidget(QLabel("Size:")); self.sizes=QSlider(Qt.Horizontal); self.sizes.setRange(1,120); self.sizes.setValue(self.size); self.sizes.setFixedWidth(140)
        self.sizes.valueChanged.connect(self._set_size); bl.addWidget(self.sizes)
        self.sizelbl=QLabel("8 px"); self.sizelbl.setFixedWidth(40); bl.addWidget(self.sizelbl)
        bl.addStretch(); root.addWidget(bar)
        body=QHBoxLayout(); body.setContentsMargins(0,0,0,0); body.setSpacing(0); root.addLayout(body,1)
        body.addWidget(self._rail()); body.addWidget(self._canvas(),1); body.addWidget(self._panels())
        sb=QStatusBar(); self.setStatusBar(sb); self.zlabel=QLabel("100%"); sb.addWidget(self.zlabel)
        self.dims=QLabel("   1000 px × 620 px"); sb.addWidget(self.dims)
    def _menus(self):
        mb=self.menuBar()
        spec=[("File",[("New…",self.new_canvas),("Open…",self.open_img),("Export PNG…",self.export),(None,None),("Exit",self.close)]),
              ("Edit",[("Undo",lambda:self.canvas.do_undo()),("Clear Canvas",lambda:self.canvas.clear())]),
              ("Image",[("Remove Background",self.cutout)]),
              ("Layer",[]),("Select",[]),("Filter",[]),("View",[]),("Window",[]),("Help",[])]
        for name,items in spec:
            m=mb.addMenu(name)
            for it in items:
                if it[0] is None: m.addSeparator()
                else:
                    act=QAction(it[0],self); act.triggered.connect(it[1]); m.addAction(act)
    def _rail(self):
        r=QFrame(); r.setObjectName("rail"); r.setFixedWidth(46); v=QVBoxLayout(r); v.setContentsMargins(6,8,6,8); v.setSpacing(4)
        self.tgroup=QButtonGroup(self); self.tgroup.setExclusive(True)
        for i,(kind,tool,tip) in enumerate(DTOOLS):
            bt=QToolButton(); bt.setCheckable(True); bt.setIcon(ticon(kind)); bt.setIconSize(QSize(20,20)); bt.setToolTip(tip)
            bt.setFixedSize(32,30); bt.clicked.connect(lambda _=0,t=tool,nm=tip:self._set_tool(t,nm))
            if i==0: bt.setChecked(True)
            self.tgroup.addButton(bt); v.addWidget(bt,0,Qt.AlignHCenter)
        v.addStretch()
        self.chip=QPushButton(); self.chip.setFixedSize(30,30); self.chip.setToolTip("Foreground colour")
        self.chip.setStyleSheet(f"background:#ffffff;border:1px solid {LINE};border-radius:2px")
        self.chip.clicked.connect(self.pick_color); v.addWidget(self.chip,0,Qt.AlignHCenter); return r
    def _canvas(self):
        wrap=QWidget(); wv=QVBoxLayout(wrap); wv.setContentsMargins(0,0,0,0); wv.setSpacing(0)
        tabrow=QWidget(); tabrow.setStyleSheet(f"background:{MENUBG}"); tr=QHBoxLayout(tabrow); tr.setContentsMargins(8,4,8,0); tr.setSpacing(0)
        self.tab=QLabel("Untitled-1 @ 100% (RGBA/8)   ×"); self.tab.setObjectName("tab"); tr.addWidget(self.tab); tr.addStretch(); wv.addWidget(tabrow)
        self.canvas=Canvas(self)
        sa=QScrollArea(); sa.setWidget(self.canvas); sa.setAlignment(Qt.AlignCenter); sa.setWidgetResizable(False); wv.addWidget(sa,1); return wrap
    def _pcard(self,title):
        card=QFrame(); card.setObjectName("pcard"); c=QVBoxLayout(card); c.setContentsMargins(0,0,0,0); c.setSpacing(0)
        h=QLabel(title); h.setObjectName("phead"); c.addWidget(h)
        bodyw=QWidget(); bl=QVBoxLayout(bodyw); bl.setContentsMargins(9,8,9,9); bl.setSpacing(6); c.addWidget(bodyw)
        card.blay=bl; return card
    def _panels(self):
        host=QWidget(); host.setFixedWidth(254); host.setStyleSheet(f"background:{PANEL};border-left:1px solid {LINE}")
        v=QVBoxLayout(host); v.setContentsMargins(8,8,8,8); v.setSpacing(8)
        col=self._pcard("Color"); self.bigchip=QFrame(); self.bigchip.setFixedHeight(28); self.bigchip.setStyleSheet(f"background:#ffffff;border:1px solid {LINE};border-radius:2px")
        col.blay.addWidget(self.bigchip)
        sg=QGridLayout(); sg.setSpacing(4)
        for i,cc in enumerate(SWATCHES):
            s=QPushButton(); s.setFixedHeight(20); s.setStyleSheet(f"background:{cc};border:1px solid {LINE};border-radius:2px")
            s.clicked.connect(lambda _=0,x=cc:self.set_hex(x)); sg.addWidget(s,i//5,i%5)
        col.blay.addLayout(sg)
        cz=QPushButton("Custom…"); cz.clicked.connect(self.pick_color); col.blay.addWidget(cz); v.addWidget(col)
        lay=self._pcard("Layers"); lr=QHBoxLayout(); th=QFrame(); th.setFixedSize(34,26); th.setStyleSheet(f"background:#555;border:1px solid {LINE}")
        eye=QLabel("◉"); eye.setStyleSheet(f"color:{DIM}"); lr.addWidget(eye); lr.addWidget(th); lr.addWidget(QLabel("  Layer 1")); lr.addStretch(); lay.blay.addLayout(lr); v.addWidget(lay)
        act=self._pcard("Actions")
        for lbl,fn in [("Remove Background",self.cutout),("Undo",lambda:self.canvas.do_undo()),("Clear Canvas",lambda:self.canvas.clear())]:
            bb=QPushButton(lbl); bb.clicked.connect(fn); act.blay.addWidget(bb)
        v.addWidget(act); v.addStretch(); return host
    def _update_dims(self):
        if hasattr(self,"dims"): self.dims.setText(f"   {self.canvas.W} px × {self.canvas.H} px")
    def _set_size(self,v): self.size=v; self.sizelbl.setText(f"{v} px")
    def _set_tool(self,t,tip):
        self.tool=t; self.toolname.setText(tip.split("  ")[0])
    def set_hex(self,c):
        c=c.lstrip("#"); self.color=(int(c[0:2],16),int(c[2:4],16),int(c[4:6],16),255)
        self.chip.setStyleSheet(f"background:#{c};border:1px solid {LINE};border-radius:2px")
        self.bigchip.setStyleSheet(f"background:#{c};border:1px solid {LINE};border-radius:2px")
    def set_color(self,qc):
        self.color=(qc.red(),qc.green(),qc.blue(),255)
        self.chip.setStyleSheet(f"background:{qc.name()};border:1px solid {LINE};border-radius:2px")
        self.bigchip.setStyleSheet(f"background:{qc.name()};border:1px solid {LINE};border-radius:2px")
    def pick_color(self):
        qc=QColorDialog.getColor(QColor(*self.color[:3]),self,"Pick colour")
        if qc.isValid(): self.set_color(qc)
    def new_canvas(self):
        s,ok=QInputDialog.getText(self,"Doodle","Canvas size W x H:",text=f"{self.canvas.W}x{self.canvas.H}")
        if ok and s:
            try: w,h=[int(v) for v in s.lower().replace(" ","").split("x")]; self.canvas.new(w,h)
            except Exception: pass
    def cutout(self):
        try: self.canvas.push(); self.canvas.img=cut_out(self.canvas.img); self.canvas.refresh()
        except Exception: pass
    def open_img(self):
        p,_=QFileDialog.getOpenFileName(self,"Open","","Images (*.png *.jpg *.jpeg *.bmp *.webp)")
        if p:
            try: self.canvas.load(Image.open(p)); self.tab.setText(os.path.basename(p)+" @ 100% (RGBA/8)   ×")
            except Exception: pass
    def export(self):
        import os as _o; _d=_o.path.join(_o.path.expanduser("~"),"Shenaniganz","Doodle"); _o.makedirs(_d,exist_ok=True)
        p,_=QFileDialog.getSaveFileName(self,"Export PNG",_o.path.join(_d,"doodle.png"),"PNG (*.png)")
        if p: self.canvas.img.save(p)

if __name__=="__main__":
    app=QApplication(sys.argv); app.setStyle("Fusion"); app.setStyleSheet(QSS)
    Doodle().show(); sys.exit(app.exec())

# Doodle — Shenaniganz graphics editor  |  PySide6
# Transparent canvas: brush, eraser, shapes, text, fill, eyedropper, undo, PNG export.
# Run:   pip install PySide6 pillow ;  python Doodle.pyw
# Build: pyinstaller --onefile --noconsole --name Doodle Doodle.pyw
import sys
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QLabel, QPushButton,
    QVBoxLayout, QHBoxLayout, QGridLayout, QFrame, QSlider, QScrollArea, QFileDialog,
    QColorDialog, QInputDialog)
from PySide6.QtGui import QPixmap, QImage, QColor
from PySide6.QtCore import Qt
from PIL import Image, ImageDraw, ImageFont

INK="#0b0b0d"; PANEL="#141417"; LINE="#26262b"; TEXT="#f3f3f5"; DIM="#9a9aa3"; ACCENT="#3dd6a0"
TOOLS=["Brush","Eraser","Line","Rect","Ellipse","Fill","Text","Pick"]
SWATCHES=["#ffffff","#0b0b0d","#ff3d8b","#4c8dff","#c6ff3d","#ffb03a","#a855f7","#22d3ee","#ff7a5c","#3dd6a0"]

QSS=f"""
QWidget{{background:{INK};color:{TEXT};font-family:'Archivo','Segoe UI','Arial',sans-serif;font-size:13px;}}
QLabel{{background:transparent;}}
QLabel#word{{font-family:'Archivo Black','Arial Black';font-size:15px;}}
QLabel#sec{{color:{DIM};font-size:10px;font-weight:700;}}
QFrame#panel{{background:{PANEL};border-right:1px solid {LINE};}}
QPushButton{{border:none;border-radius:9px;padding:8px 12px;font-weight:700;background:{LINE};color:{TEXT};}}
QPushButton#primary{{background:{ACCENT};color:#0b0b0d;font-family:'Archivo Black','Arial Black';}}
QPushButton#tool{{background:{LINE};color:{DIM};padding:7px;font-size:12px;}}
QPushButton#tool:checked{{background:{ACCENT};color:#0b0b0d;}}
QSlider::groove:horizontal{{height:4px;background:{LINE};border-radius:2px;}}
QSlider::handle:horizontal{{width:14px;height:14px;margin:-6px 0;border-radius:7px;background:{TEXT};}}
QSlider::sub-page:horizontal{{background:{ACCENT};border-radius:2px;}}
QScrollArea{{border:none;background:#0f0f12;}}
"""

def pil2pix(im):
    im=im.convert("RGBA"); d=im.tobytes("raw","RGBA")
    return QPixmap.fromImage(QImage(d, im.width, im.height, QImage.Format_RGBA8888))

class Canvas(QLabel):
    def __init__(self, app):
        super().__init__(); self.app=app; self.setMouseTracking(True)
        self.W,self.H=1000,620
        self.img=Image.new("RGBA",(self.W,self.H),(0,0,0,0))
        self.undo=[]; self.last=None; self.start=None
        self._checker(); self.refresh()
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
            ov=Image.new("RGBA",(self.W,self.H),(0,0,0,0)); self._shape(ImageDraw.Draw(ov),self.start,(x,y),col,sz,t)
            self.refresh(ov)
    def mouseReleaseEvent(self,e):
        t=self.app.tool
        if t in ("Line","Rect","Ellipse") and self.start:
            x,y=self._xy(e); self._shape(ImageDraw.Draw(self.img),self.start,(x,y),self.app.color,self.app.size,t); self.refresh()
        self.start=None; self.last=None
    def _dab(self,x,y):
        d=ImageDraw.Draw(self.img); r=self.app.size//2
        c=(0,0,0,0) if self.app.tool=="Eraser" else self.app.color
        d.ellipse([x-r,y-r,x+r,y+r],fill=c); self.refresh()
    def _shape(self,d,a,b,col,w,t):
        x0,y0=a; x1,y1=b
        if t=="Line": d.line([x0,y0,x1,y1],fill=col,width=w)
        else:
            box=[min(x0,x1),min(y0,y1),max(x0,x1),max(y0,y1)]
            (d.rectangle if t=="Rect" else d.ellipse)(box,outline=col,width=w)

class Doodle(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Doodle — Shenaniganz"); self.resize(1240,800); self.setMinimumSize(960,640)
        self.tool="Brush"; self.color=(255,255,255,255); self.size=8
        self._build()
    def _build(self):
        cen=QWidget(); self.setCentralWidget(cen); root=QVBoxLayout(cen); root.setContentsMargins(0,0,0,0); root.setSpacing(0)
        top=QWidget(); tl=QHBoxLayout(top); tl.setContentsMargins(18,10,18,10)
        dot=QLabel("\u25cf"); dot.setStyleSheet(f"color:{ACCENT};font-size:15px"); tl.addWidget(dot)
        w=QLabel("DOODLE"); w.setObjectName("word"); tl.addWidget(w); tl.addSpacing(10)
        for txt,fn in [("New",self.new_canvas),("Open",self.open_img)]:
            b=QPushButton(txt); b.clicked.connect(fn); tl.addWidget(b)
        ex=QPushButton("Export PNG"); ex.setObjectName("primary"); ex.clicked.connect(self.export); tl.addWidget(ex)
        tl.addStretch()
        u=QPushButton("Undo"); u.clicked.connect(lambda:self.canvas.do_undo()); tl.addWidget(u)
        cl=QPushButton("Clear"); cl.clicked.connect(lambda:self.canvas.clear()); tl.addWidget(cl)
        root.addWidget(top); hr=QFrame(); hr.setFixedHeight(1); hr.setStyleSheet(f"background:{LINE}"); root.addWidget(hr)

        body=QHBoxLayout(); body.setContentsMargins(0,0,0,0); body.setSpacing(0); root.addLayout(body,1)
        panel=QFrame(); panel.setObjectName("panel"); panel.setFixedWidth(210); body.addWidget(panel)
        pl=QVBoxLayout(panel); pl.setContentsMargins(16,14,16,14); pl.setSpacing(5)
        def sec(t): L=QLabel(t); L.setObjectName("sec"); pl.addSpacing(6); pl.addWidget(L)
        sec("TOOLS")
        tg=QGridLayout(); tg.setSpacing(5); pl.addLayout(tg); self.tbtns=[]
        for i,t in enumerate(TOOLS):
            tb=QPushButton(t); tb.setObjectName("tool"); tb.setCheckable(True); tb.setChecked(t=="Brush")
            tb.clicked.connect(lambda _=0,n=t:self._set_tool(n)); tg.addWidget(tb,i//2,i%2); self.tbtns.append((t,tb))
        sec("SIZE")
        self.ssize=QSlider(Qt.Horizontal); self.ssize.setRange(1,120); self.ssize.setValue(self.size)
        self.ssize.valueChanged.connect(lambda v:setattr(self,"size",v)); pl.addWidget(self.ssize)
        sec("COLOR")
        self.chip=QLabel(); self.chip.setFixedHeight(26); self.chip.setStyleSheet(f"background:#ffffff;border-radius:6px"); pl.addWidget(self.chip)
        sw=QGridLayout(); sw.setSpacing(5); pl.addLayout(sw)
        for i,c in enumerate(SWATCHES):
            s=QPushButton(); s.setFixedHeight(22); s.setStyleSheet(f"background:{c};border:1px solid {LINE};border-radius:4px")
            s.clicked.connect(lambda _=0,col=c:self.set_hex(col)); sw.addWidget(s,i//5,i%5)
        cust=QPushButton("Custom\u2026"); cust.clicked.connect(self.pick_color); pl.addWidget(cust)
        pl.addStretch()

        self.canvas=Canvas(self)
        sa=QScrollArea(); sa.setWidget(self.canvas); sa.setAlignment(Qt.AlignCenter); body.addWidget(sa,1)

    def _set_tool(self,n):
        self.tool=n
        for t,b in self.tbtns: b.setChecked(t==n)
    def set_hex(self,c):
        c=c.lstrip("#"); self.color=(int(c[0:2],16),int(c[2:4],16),int(c[4:6],16),255)
        self.chip.setStyleSheet(f"background:#{c};border-radius:6px")
    def set_color(self,qc):
        self.color=(qc.red(),qc.green(),qc.blue(),255)
        self.chip.setStyleSheet(f"background:{qc.name()};border-radius:6px")
    def pick_color(self):
        qc=QColorDialog.getColor(QColor(*self.color[:3]),self,"Pick colour")
        if qc.isValid(): self.set_color(qc)
    def new_canvas(self):
        s,ok=QInputDialog.getText(self,"Doodle","Canvas size W x H:",text=f"{self.canvas.W}x{self.canvas.H}")
        if ok and s:
            try: w,h=[int(v) for v in s.lower().replace(" ","").split("x")]; self.canvas.new(w,h)
            except Exception: pass
    def open_img(self):
        p,_=QFileDialog.getOpenFileName(self,"Open image","","Images (*.png *.jpg *.jpeg *.bmp *.webp)")
        if p:
            try: self.canvas.load(Image.open(p))
            except Exception: pass
    def export(self):
        p,_=QFileDialog.getSaveFileName(self,"Export PNG","doodle.png","PNG (*.png)")
        if p: self.canvas.img.save(p)

if __name__=="__main__":
    app=QApplication(sys.argv); app.setStyle("Fusion"); app.setStyleSheet(QSS)
    Doodle().show(); sys.exit(app.exec())

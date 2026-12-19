"""Flaunt - model comp card maker + editor (Shenaniganz)."""
import sys, os
from io import BytesIO
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QLabel, QLineEdit,
    QPushButton, QListWidget, QListWidgetItem, QVBoxLayout, QHBoxLayout, QGridLayout,
    QFileDialog, QComboBox, QSlider, QFrame, QScrollArea)
from PySide6.QtGui import QPixmap
from PySide6.QtCore import Qt, QSize
from PIL import Image, ImageEnhance, ImageDraw
import render

ACCENT="#ff2e88"; BG="#0d0d0f"; CARD="#17171a"; CARD2="#1f1f23"; FG="#f3f3f5"; MUT="#8a8a90"; LINE="#2a2a2e"
WOMEN=["HEIGHT","BUST","WAIST","HIPS","DRESS","SHOE","HAIR","EYES"]
MEN  =["HEIGHT","CHEST","WAIST","INSEAM","SUIT","SHOE","HAIR","EYES"]

def pil2px(im):
    b=BytesIO(); im.save(b,"PNG"); px=QPixmap(); px.loadFromData(b.getvalue()); return px

QSS="""
*{font-family:'Segoe UI';color:#1c1a17;font-size:13px;}
QMainWindow,QWidget#root,QWidget,QScrollArea{background:#faf8f3;}
QLineEdit,QComboBox{background:#ffffff;border:1px solid #e7e3da;border-radius:9px;padding:7px 10px;color:#1c1a17;}
QLineEdit:focus{border:1px solid #1c1a17;}
QPushButton{background:#ece8df;border:1px solid #e7e3da;border-radius:999px;padding:9px 16px;color:#1c1a17;font-weight:600;}
QPushButton:hover{border:1px solid #1c1a17;}
QPushButton#primary{background:#1c1a17;border:0;color:#faf8f3;font-weight:700;}
QListWidget{background:#fffdf8;border:1px solid #e7e3da;border-radius:14px;padding:6px;}
QListWidget::item{padding:9px;border-radius:9px;color:#1c1a17;}
QListWidget::item:selected{background:#1c1a17;color:#faf8f3;}
QLabel#h{color:#8a8578;font-size:10px;font-weight:700;letter-spacing:2px;}
QFrame#card{background:#ffffff;border:1px solid #e7e3da;border-radius:14px;}
QSlider::groove:horizontal{height:4px;background:#e7e3da;border-radius:2px;}
QSlider::handle:horizontal{width:16px;margin:-7px 0;border-radius:8px;background:#1c1a17;}
QSlider::sub-page:horizontal{background:#8a8578;border-radius:2px;}
"""

class Flaunt(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Flaunt — Shenaniganz"); self.resize(1380, 880)
        self.presets=render.PRESETS; self.pi=0; self.side="front"; self.gender="women"
        self.bases=[]; self.photos=[]; self.adj=[]; self.sel=-1; self.fields={}
        self.content=dict(model="Avery Reese", channel="Shenaniganz Mgmt",
            contact="SHENANIGANZ MGMT   ·   404 555 0199   ·   @averyreese")
        self.build(); self.on_stats(); self.refresh()

    def build(self):
        self.setStyleSheet(QSS)
        root=QWidget(); root.setObjectName("root"); self.setCentralWidget(root)
        H=QHBoxLayout(root); H.setContentsMargins(16,16,16,16); H.setSpacing(14)
        # ---- left: presets
        L=QVBoxLayout(); L.setSpacing(8)
        logo=QLabel("Flaunt"); logo.setStyleSheet("font-family:Georgia,serif;font-size:24px;font-weight:600;letter-spacing:-.5px;")
        L.addWidget(logo)
        h=QLabel("STYLE PRESETS"); h.setObjectName("h"); L.addWidget(h)
        self.plist=QListWidget(); self.plist.setFixedWidth(206)
        for p in self.presets: self.plist.addItem(QListWidgetItem(p["name"]))
        self.plist.setCurrentRow(0); self.plist.currentRowChanged.connect(self.pick_preset)
        L.addWidget(self.plist,1); H.addLayout(L)
        # ---- center: preview
        M=QVBoxLayout(); M.setSpacing(10)
        tog=QHBoxLayout(); self.bf=QPushButton("Front"); self.bb=QPushButton("Back")
        self.bf.setObjectName("primary")
        self.bf.clicked.connect(lambda:self.set_side("front")); self.bb.clicked.connect(lambda:self.set_side("back"))
        tog.addStretch(); tog.addWidget(self.bf); tog.addWidget(self.bb); tog.addStretch(); M.addLayout(tog)
        fr=QFrame(); fr.setObjectName("card"); fl=QVBoxLayout(fr); fl.setContentsMargins(18,18,18,18)
        self.prev=QLabel(); self.prev.setAlignment(Qt.AlignCenter); self.prev.setMinimumSize(440,680)
        fl.addWidget(self.prev); M.addWidget(fr,1)
        ex=QHBoxLayout()
        b1=QPushButton("Export image"); b1.clicked.connect(self.export_png)
        b2=QPushButton("Export print PDF"); b2.setObjectName("primary"); b2.clicked.connect(self.export_pdf)
        ex.addWidget(b1); ex.addWidget(b2); M.addLayout(ex); H.addLayout(M,1)
        # ---- right: inspector
        sc=QScrollArea(); sc.setWidgetResizable(True); sc.setFixedWidth(336); sc.setFrameShape(QFrame.NoFrame)
        iw=QWidget(); R=QVBoxLayout(iw); R.setSpacing(9)
        def hd(t): x=QLabel(t); x.setObjectName("h"); R.addWidget(x)
        hd("NAME"); self.e_name=QLineEdit(self.content["model"]); self.e_name.textChanged.connect(self.on_name); R.addWidget(self.e_name)
        hd("CARD TYPE"); self.gsel=QComboBox(); self.gsel.addItems(["Women","Men"]); self.gsel.currentTextChanged.connect(self.on_gender); R.addWidget(self.gsel)
        hd("STATS"); g=QGridLayout(); g.setSpacing(6)
        defs=["5'9\"","34\"","24\"","35\"","4","8.5","Brown","Hazel"]
        for i in range(8):
            lab=QLabel(WOMEN[i]); lab.setObjectName("h"); e=QLineEdit(defs[i]); e.textChanged.connect(self.on_stats)
            g.addWidget(lab,(i//2)*2,i%2); g.addWidget(e,(i//2)*2+1,i%2); self.fields[i]=(lab,e)
        R.addLayout(g)
        hd("CONTACT"); self.e_con=QLineEdit(self.content["contact"]); self.e_con.textChanged.connect(self.on_con); R.addWidget(self.e_con)
        hd("PHOTOS  ·  1st = front, rest = back")
        self.photolist=QListWidget(); self.photolist.setFixedHeight(116); self.photolist.currentRowChanged.connect(self.sel_photo); R.addWidget(self.photolist)
        ab=QPushButton("Add photos"); ab.clicked.connect(self.add_photos); R.addWidget(ab)
        hd("ADJUST SELECTED PHOTO  ·  Gloss")
        self.sl={}
        for k in ("Brightness","Contrast","Saturation"):
            lb=QLabel(k); lb.setObjectName("h"); R.addWidget(lb)
            s=QSlider(Qt.Horizontal); s.setRange(40,160); s.setValue(100); s.valueChanged.connect(self.on_adjust); self.sl[k]=s; R.addWidget(s)
        R.addStretch(); sc.setWidget(iw); H.addWidget(sc)

    # ---- state
    def cur(self):
        p=dict(self.presets[self.pi]); p.update(self.content); p["photos"]=self.photos; return p
    def render_side(self):
        p=self.cur(); return render.render_front(p) if self.side=="front" else render.render_back(p)
    def refresh(self):
        im=self.render_side()
        px=pil2px(im).scaled(QSize(max(self.prev.width(),300),max(self.prev.height(),300)), Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.prev.setPixmap(px)
    def resizeEvent(self,e): self.refresh(); super().resizeEvent(e)
    # ---- handlers
    def pick_preset(self,i): self.pi=max(0,i); self.refresh()
    def set_side(self,s):
        self.side=s; self.bf.setObjectName("primary" if s=="front" else ""); self.bb.setObjectName("primary" if s=="back" else "")
        self.bf.setStyleSheet(""); self.bb.setStyleSheet(""); self.setStyleSheet(QSS); self.refresh()
    def on_name(self,t): self.content["model"]=t or "Name"; self.refresh()
    def on_con(self,t): self.content["contact"]=t; self.refresh()
    def on_gender(self,t):
        self.gender="men" if t=="Men" else "women"; labs=WOMEN if self.gender=="women" else MEN
        for i in range(8): self.fields[i][0].setText(labs[i])
        self.on_stats()
    def on_stats(self):
        labs=WOMEN if self.gender=="women" else MEN
        self.content["stats"]=[(labs[i], self.fields[i][1].text()) for i in range(8)]; self.refresh()
    def add_photos(self):
        fns,_=QFileDialog.getOpenFileNames(self,"Add photos","","Images (*.png *.jpg *.jpeg *.webp)")
        for fn in fns:
            try: im=Image.open(fn).convert("RGB")
            except Exception: continue
            self.bases.append(im); self.photos.append(im.copy()); self.adj.append({"Brightness":100,"Contrast":100,"Saturation":100})
            self.photolist.addItem(QListWidgetItem(os.path.basename(fn)))
        if self.photos and self.sel<0: self.photolist.setCurrentRow(0)
        self.refresh()
    def sel_photo(self,i):
        self.sel=i
        if 0<=i<len(self.adj):
            a=self.adj[i]
            for k,s in self.sl.items(): s.blockSignals(True); s.setValue(a[k]); s.blockSignals(False)
    def on_adjust(self):
        i=self.sel
        if not (0<=i<len(self.bases)): return
        a={k:s.value() for k,s in self.sl.items()}; self.adj[i]=a
        im=self.bases[i]
        im=ImageEnhance.Brightness(im).enhance(a["Brightness"]/100)
        im=ImageEnhance.Contrast(im).enhance(a["Contrast"]/100)
        im=ImageEnhance.Color(im).enhance(a["Saturation"]/100)
        self.photos[i]=im; self.refresh()
    # ---- export
    def export_png(self):
        import os as _o; _d=_o.path.join(_o.path.expanduser("~"),"Shenaniganz","Flaunt"); _o.makedirs(_d,exist_ok=True)
        fn,_=QFileDialog.getSaveFileName(self,"Export image",_o.path.join(_d,f"{self.content['model']}_{self.side}.png"),"PNG (*.png);;JPEG (*.jpg)")
        if fn: self.render_side().convert("RGB").save(fn)
    def _page(self,side):
        p=self.cur(); card=render.render_front(p) if side=="front" else render.render_back(p)
        B=int(0.125*300); cv=card.resize((render.W+2*B, render.H+2*B))  # fill bleed
        d=ImageDraw.Draw(cv); Ln=26; off=9
        for (x,y,sx,sy) in [(B,B,-1,-1),(B+render.W,B,1,-1),(B,B+render.H,-1,1),(B+render.W,B+render.H,1,1)]:
            d.line([(x+sx*off,y),(x+sx*(off+Ln),y)],fill=(0,0,0),width=3)
            d.line([(x,y+sy*off),(x,y+sy*(off+Ln))],fill=(0,0,0),width=3)
        return cv.convert("RGB")
    def export_pdf(self):
        import os as _o; _d=_o.path.join(_o.path.expanduser("~"),"Shenaniganz","Flaunt"); _o.makedirs(_d,exist_ok=True)
        fn,_=QFileDialog.getSaveFileName(self,"Export print PDF",_o.path.join(_d,f"{self.content['model']}_flaunt.pdf"),"PDF (*.pdf)")
        if not fn: return
        pages=[self._page("front"), self._page("back")]
        pages[0].save(fn,"PDF",resolution=300.0,save_all=True,append_images=pages[1:])

if __name__=="__main__":
    app=QApplication(sys.argv); app.setStyle("Fusion"); app.setStyleSheet(QSS)
    Flaunt().show(); sys.exit(app.exec())

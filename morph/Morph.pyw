# Morph — Shenaniganz batch converter + resizer  |  PySide6
# Drop images in, pick a format and size, export the whole batch.
# Run:   pip install PySide6 pillow ;  python Morph.pyw
# Build: pyinstaller --onefile --noconsole --name Morph Morph.pyw
import sys, os
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QLabel, QPushButton,
    QVBoxLayout, QHBoxLayout, QFrame, QComboBox, QLineEdit, QSlider, QCheckBox,
    QListWidget, QListWidgetItem, QFileDialog, QProgressBar, QSizePolicy)
from PySide6.QtCore import Qt
from PIL import Image, ImageOps

INK="#070a08"; PANEL="#0c110d"; LINE="#1d3a24"; TEXT="#c8f0d0"; DIM="#5f8a69"; ACCENT="#39d353"
FORMATS={"PNG":".png","JPG":".jpg","WEBP":".webp","BMP":".bmp","TIFF":".tiff"}
MODES=["Keep original","Max dimension","Percentage","Exact W×H"]

QSS=f"""
QWidget{{background:{INK};color:{TEXT};font-family:'JetBrains Mono','Consolas','Courier New',monospace;font-size:13px;}}
QLabel{{background:transparent;}}
QLabel#word{{font-weight:700;font-size:16px;letter-spacing:2px;color:#39d353;}}
QLabel#sec{{color:{DIM};font-size:10px;font-weight:700;letter-spacing:1px;}}
QFrame#panel{{background:{PANEL};border-right:1px solid {LINE};}}
QPushButton{{border:1px solid {LINE};border-radius:8px;padding:8px 14px;font-weight:700;background:#0c1a10;color:{TEXT};}}
QPushButton#primary{{background:#39d353;color:#04120a;border:0;font-weight:700;}}
QComboBox,QLineEdit{{background:#040605;border:1px solid {LINE};border-radius:7px;padding:7px 9px;color:{TEXT};}}
QListWidget{{background:#040605;border:1px solid {LINE};border-radius:10px;padding:5px;}}
QListWidget::item{{padding:7px;border-radius:6px;}}
QCheckBox{{spacing:7px;}}
QSlider::groove:horizontal{{height:4px;background:{LINE};border-radius:2px;}}
QSlider::handle:horizontal{{width:14px;height:14px;margin:-6px 0;border-radius:3px;background:#39d353;}}
QSlider::sub-page:horizontal{{background:#39d353;border-radius:2px;}}
QProgressBar{{background:{LINE};border:none;border-radius:6px;height:8px;text-align:center;color:transparent;}}
QProgressBar::chunk{{background:#39d353;border-radius:6px;}}
"""

class Morph(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Morph — Shenaniganz"); self.resize(1060,720); self.setMinimumSize(880,560)
        self.files=[]; self.outdir=""
        self._build()

    def _build(self):
        cen=QWidget(); self.setCentralWidget(cen); root=QVBoxLayout(cen); root.setContentsMargins(0,0,0,0); root.setSpacing(0)
        top=QWidget(); tl=QHBoxLayout(top); tl.setContentsMargins(18,10,18,10)
        dot=QLabel("\u25cf"); dot.setStyleSheet(f"color:{ACCENT};font-size:15px"); tl.addWidget(dot)
        w=QLabel("MORPH"); w.setObjectName("word"); tl.addWidget(w); tl.addSpacing(10)
        a=QPushButton("Add Files"); a.clicked.connect(self.add_files); tl.addWidget(a)
        c=QPushButton("Clear"); c.clicked.connect(self.clear); tl.addWidget(c)
        tl.addStretch()
        self.outbtn=QPushButton("Output folder\u2026"); self.outbtn.clicked.connect(self.pick_out); tl.addWidget(self.outbtn)
        root.addWidget(top); hr=QFrame(); hr.setFixedHeight(1); hr.setStyleSheet(f"background:{LINE}"); root.addWidget(hr)

        body=QHBoxLayout(); body.setContentsMargins(0,0,0,0); body.setSpacing(0); root.addLayout(body,1)
        panel=QFrame(); panel.setObjectName("panel"); panel.setFixedWidth(250); body.addWidget(panel)
        pl=QVBoxLayout(panel); pl.setContentsMargins(18,16,18,16); pl.setSpacing(6)
        def sec(t): L=QLabel(t); L.setObjectName("sec"); pl.addSpacing(8); pl.addWidget(L)
        sec("FORMAT")
        self.fmt=QComboBox(); self.fmt.addItems(FORMATS.keys()); pl.addWidget(self.fmt)
        self.qlabel=QLabel("JPG / WEBP quality"); self.qlabel.setObjectName("sec"); pl.addWidget(self.qlabel)
        self.q=QSlider(Qt.Horizontal); self.q.setRange(40,100); self.q.setValue(90); pl.addWidget(self.q)
        sec("RESIZE")
        self.mode=QComboBox(); self.mode.addItems(MODES); self.mode.currentIndexChanged.connect(self._mode); pl.addWidget(self.mode)
        rw=QHBoxLayout(); self.d1=QLineEdit(); self.d1.setPlaceholderText("W"); self.d2=QLineEdit(); self.d2.setPlaceholderText("H")
        rw.addWidget(self.d1); rw.addWidget(self.d2); pl.addLayout(rw)
        self.keep=QCheckBox("Keep aspect ratio"); self.keep.setChecked(True); pl.addWidget(self.keep)
        self.hint=QLabel(""); self.hint.setObjectName("sec"); self.hint.setWordWrap(True); pl.addWidget(self.hint)
        pl.addStretch()
        self.go=QPushButton("Convert All"); self.go.setObjectName("primary"); self.go.clicked.connect(self.convert); pl.addWidget(self.go)
        self.bar=QProgressBar(); self.bar.setValue(0); pl.addWidget(self.bar)

        right=QWidget(); rl=QVBoxLayout(right); rl.setContentsMargins(16,16,16,16)
        self.count=QLabel("No files yet \u2014 Add Files or drop images here"); self.count.setObjectName("sec"); rl.addWidget(self.count)
        self.list=QListWidget(); self.list.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Expanding); rl.addWidget(self.list,1)
        body.addWidget(right,1)
        self.setAcceptDrops(True); self._mode()

    # drag & drop
    def dragEnterEvent(self,e):
        if e.mimeData().hasUrls(): e.acceptProposedAction()
    def dropEvent(self,e):
        paths=[u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()]
        self._add([p for p in paths if p.lower().endswith((".png",".jpg",".jpeg",".bmp",".webp",".tiff",".gif"))])

    def _mode(self):
        m=self.mode.currentText()
        self.d1.setEnabled(m in("Max dimension","Percentage","Exact W×H"))
        self.d2.setEnabled(m=="Exact W×H")
        self.keep.setEnabled(m=="Exact W×H")
        hints={"Keep original":"Export at original size.","Max dimension":"Longest side ≤ W px.",
               "Percentage":"Scale to W%% of original.","Exact W×H":"Resize to exact W×H."}
        self.hint.setText(hints[m])
    def add_files(self):
        fs,_=QFileDialog.getOpenFileNames(self,"Add images","","Images (*.png *.jpg *.jpeg *.bmp *.webp *.tiff *.gif)")
        self._add(fs)
    def _add(self,fs):
        for f in fs:
            if f and f not in self.files:
                self.files.append(f); self.list.addItem(QListWidgetItem("  "+os.path.basename(f)))
        self.count.setText(f"{len(self.files)} file(s) ready")
    def clear(self):
        self.files=[]; self.list.clear(); self.count.setText("No files yet"); self.bar.setValue(0)
    def pick_out(self):
        d=QFileDialog.getExistingDirectory(self,"Output folder")
        if d: self.outdir=d; self.outbtn.setText("Out: "+os.path.basename(d))

    def _resize(self,im):
        m=self.mode.currentText(); W,H=im.size
        try:
            if m=="Max dimension":
                mx=int(self.d1.text() or 0)
                if mx>0:
                    s=min(mx/W, mx/H, 1.0) if False else mx/max(W,H)
                    im=im.resize((max(1,int(W*s)),max(1,int(H*s))), Image.LANCZOS)
            elif m=="Percentage":
                pct=float(self.d1.text() or 100)/100.0
                im=im.resize((max(1,int(W*pct)),max(1,int(H*pct))), Image.LANCZOS)
            elif m=="Exact W×H":
                tw=int(self.d1.text() or W); th=int(self.d2.text() or H)
                if self.keep.isChecked():
                    im=ImageOps.contain(im,(tw,th),Image.LANCZOS)
                else:
                    im=im.resize((max(1,tw),max(1,th)), Image.LANCZOS)
        except Exception:
            pass
        return im
    def convert(self):
        if not self.files: self.count.setText("Add some files first."); return
        out=self.outdir or (os.path.dirname(self.files[0]))
        os.makedirs(out, exist_ok=True)
        fmt=self.fmt.currentText(); ext=FORMATS[fmt]; qual=self.q.value()
        done=0; fail=0; n=len(self.files)
        for i,f in enumerate(self.files):
            try:
                im=ImageOps.exif_transpose(Image.open(f))
                im=self._resize(im)
                name=os.path.splitext(os.path.basename(f))[0]+ext
                dest=os.path.join(out,name)
                if fmt in("JPG","BMP"):
                    if im.mode in("RGBA","P","LA"):
                        bg=Image.new("RGB",im.size,(255,255,255))
                        bg.paste(im.convert("RGBA"),mask=im.convert("RGBA").getchannel("A")); im=bg
                    else: im=im.convert("RGB")
                if fmt=="JPG": im.save(dest,"JPEG",quality=qual)
                elif fmt=="WEBP": im.save(dest,"WEBP",quality=qual)
                else: im.save(dest)
                done+=1
            except Exception:
                fail+=1
            self.bar.setValue(int((i+1)/n*100)); QApplication.processEvents()
        self.count.setText(f"Done: {done} converted"+(f", {fail} failed" if fail else "")+f"  →  {out}")

if __name__=="__main__":
    app=QApplication(sys.argv); app.setStyle("Fusion"); app.setStyleSheet(QSS)
    _w=Morph(); _w.show(); sys.exit(app.exec())

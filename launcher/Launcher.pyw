# Shenaniganz Launcher  |  PySide6  |  one window to open every Shenaniganz app
# Local username/password (no email) — salted + PBKDF2-hashed on this PC.
# Run:   pip install PySide6 ;  python Launcher.pyw
# Build: pip install pyinstaller PySide6
#        pyinstaller --onefile --noconsole --icon assets/launcher.ico --name Shenaniganz --add-data "assets;assets" Launcher.pyw
import os, sys, json, hashlib, hmac, subprocess
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QLabel, QLineEdit,
    QPushButton, QVBoxLayout, QHBoxLayout, QGridLayout, QFrame, QScrollArea,
    QStackedWidget, QFileDialog, QMessageBox, QSizePolicy)
from PySide6.QtGui import QPixmap, QIcon, QFontDatabase
from PySide6.QtCore import Qt, QSize

# ---- paths ----
APP_DIR   = os.path.dirname(os.path.abspath(sys.argv[0]))
if getattr(sys, "frozen", False):                        # running as a PyInstaller .exe/.app
    RES_DIR = sys._MEIPASS                                # bundled data (assets) lives here
    RUN_DIR = os.path.dirname(os.path.abspath(sys.executable))
else:
    RES_DIR = APP_DIR; RUN_DIR = APP_DIR
ASSETS    = os.environ.get("SHENANIGANZ_ASSETS", os.path.join(RES_DIR, "assets"))
APPS_ROOT = os.path.dirname(RUN_DIR) or RUN_DIR          # app folders live beside the launcher
CFG_DIR   = os.path.join(os.path.expanduser("~"), ".shenaniganz")
os.makedirs(CFG_DIR, exist_ok=True)
AUTH, CONFIG = os.path.join(CFG_DIR,"auth.json"), os.path.join(CFG_DIR,"config.json")

def load(p,d):
    try:
        with open(p) as f: return json.load(f)
    except Exception: return d
def save(p,d):
    with open(p,"w") as f: json.dump(d,f,indent=2)

def hash_pw(pw, salt=None):
    if salt is None: salt=os.urandom(16)
    return salt.hex(), hashlib.pbkdf2_hmac("sha256",pw.encode(),salt,200_000).hex()
def verify_pw(pw,s,h):
    x=hashlib.pbkdf2_hmac("sha256",pw.encode(),bytes.fromhex(s),200_000).hex()
    return hmac.compare_digest(x,h)

# slug, Name, tagline, accent, status
APPS=[
 ("peek","Peek","See your capture card, no lag","#4c8dff","live"),
 ("holler","Holler","Stream everywhere at once","#c6ff3d","live"),
 ("stash","Stash","Clip the last moment, instantly","#ff3d8b","live"),
 ("gloss","Gloss","Edit photos, no bloat","#ff7a5c","live"),
 ("doodle","Doodle","Make graphics on a clear canvas","#3dd6a0","live"),
 ("flaunt","Flaunt","Comp cards for models","#e8b43a","live"),
 ("morph","Morph","Batch convert & resize","#b06cff","live"),
 ("booked","Booked","Casting tracker","#e0a92e","live"),
 ("splice","Splice","Finish your clips, fast","#ffb03a","beta"),
 ("banter","Banter","Record a podcast, cleanly","#a855f7","beta"),
 ("blip","Blip","Audiograms","#e8d23a","beta"),
 ("slate","Slate","Self-tape studio","#ec5a5a","beta"),
 ("mimic","Mimic","Dub subtitles out loud","#22d3ee","soon"),
]
DISCORD="https://discord.gg/hqwed4yHhb"
INK="#070a08"; PANEL="#0c110d"; CARD="#0a0f0b"; LINE="#1d3a24"; TEXT="#c8f0d0"; DIM="#5f8a69"; PINK="#39d353"

QSS=f"""
QWidget{{background:{INK};color:{TEXT};font-family:'JetBrains Mono','Consolas','Courier New',monospace;font-size:14px;}}
QLabel{{background:transparent;}}
QLabel#wordmark{{font-weight:700;font-size:18px;letter-spacing:2px;color:#39d353;}}
QLabel#h1{{font-weight:700;font-size:24px;}}
QLabel#authTitle{{font-weight:700;font-size:22px;letter-spacing:1px;}}
QLabel#sub,QLabel#muted{{color:{DIM};}}
QLabel#field{{color:{DIM};font-size:10px;font-weight:700;letter-spacing:1px;}}
QFrame#card,QFrame#authCard{{background:{PANEL};border:1px solid {LINE};border-radius:10px;}}
QFrame#tile{{background:{CARD};border:1px solid {LINE};border-radius:10px;}}
QFrame#tile:hover{{border:1px solid #39d353;}}
QLabel#name{{font-weight:700;font-size:16px;}}
QLabel#tag{{color:{DIM};font-size:12px;}}
QLineEdit{{background:#040605;border:1px solid {LINE};border-radius:8px;padding:9px 12px;color:{TEXT};}}
QLineEdit:focus{{border:1px solid #39d353;}}
QPushButton{{border:none;border-radius:8px;padding:10px 16px;font-weight:700;}}
QPushButton#ghost{{background:transparent;border:1px solid {LINE};color:{TEXT};}}
QPushButton#ghost:hover{{border:1px solid #39d353;}}
QPushButton#primary{{background:#39d353;color:#04120a;font-weight:700;}}
QPushButton#discord{{background:#5865f2;color:white;}}
QPushButton#link{{background:transparent;color:{DIM};border:none;padding:4px;}}
QScrollArea,QScrollArea>QWidget>QWidget{{background:{INK};border:none;}}
QScrollBar:vertical{{background:{INK};width:10px;margin:0;}}
QScrollBar::handle:vertical{{background:{LINE};border-radius:5px;min-height:30px;}}
QScrollBar::add-line,QScrollBar::sub-line{{height:0;}}
"""

def pm(slug,size):
    p=os.path.join(ASSETS,slug+".png")
    img=QPixmap(p)
    if img.isNull(): img=QPixmap(size,size); img.fill(Qt.transparent)
    return img.scaled(size,size,Qt.KeepAspectRatio,Qt.SmoothTransformation)

class Launcher(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Shenaniganz")
        self.resize(1200,780); self.setMinimumSize(980,640)
        ico=os.path.join(ASSETS,"launcher.png")
        if os.path.exists(ico): self.setWindowIcon(QIcon(ico))
        self.cfg=load(CONFIG,{"apps_dir":APPS_ROOT,"last_user":""})
        self.users=load(AUTH,{}); self.user=None
        self.stack=QStackedWidget(); self.setCentralWidget(self.stack)
        self.build_auth("login" if self.users else "create")

    # ---------------- AUTH ----------------
    def build_auth(self, mode):
        self.mode=mode
        page=QWidget(); outer=QVBoxLayout(page); outer.addStretch()
        col=QVBoxLayout(); col.setAlignment(Qt.AlignHCenter)
        logo=QLabel(); logo.setPixmap(pm("mascot",88)); logo.setAlignment(Qt.AlignHCenter)
        col.addWidget(logo)
        wm=QLabel("SHENANIGANZ"); wm.setObjectName("wordmark"); wm.setAlignment(Qt.AlignHCenter)
        col.addWidget(wm)
        sub=QLabel("Create your profile" if mode=="create" else "Welcome back")
        sub.setObjectName("sub"); sub.setAlignment(Qt.AlignHCenter); col.addSpacing(2); col.addWidget(sub)
        col.addSpacing(16)

        card=QFrame(); card.setObjectName("authCard"); card.setFixedWidth(340)
        cl=QVBoxLayout(card); cl.setContentsMargins(28,24,28,24); cl.setSpacing(6)
        def field(lbl, pwd=False):
            L=QLabel(lbl); L.setObjectName("field"); cl.addWidget(L)
            e=QLineEdit();
            if pwd: e.setEchoMode(QLineEdit.Password)
            cl.addWidget(e); cl.addSpacing(8); return e
        self.e_user=field("USERNAME")
        if mode=="login": self.e_user.setText(self.cfg.get("last_user",""))
        self.e_pass=field("PASSWORD",True)
        self.e_conf=field("CONFIRM PASSWORD",True) if mode=="create" else None
        self.err=QLabel(""); self.err.setStyleSheet("color:#ff6b6b;font-size:12px;"); self.err.setWordWrap(True)
        cl.addWidget(self.err)
        act=QPushButton("Create profile" if mode=="create" else "Log in"); act.setObjectName("primary")
        act.clicked.connect(self.do_create if mode=="create" else self.do_login)
        cl.addSpacing(6); cl.addWidget(act)
        swap=QPushButton("Already have a profile?  Log in" if mode=="create" else "New here?  Create a profile")
        swap.setObjectName("link"); swap.setCursor(Qt.PointingHandCursor)
        swap.clicked.connect(lambda: self.build_auth("login" if mode=="create" else "create"))
        cl.addWidget(swap, alignment=Qt.AlignHCenter)
        (self.e_conf or self.e_pass).returnPressed.connect(act.click)

        col.addWidget(card, alignment=Qt.AlignHCenter)
        wrap=QHBoxLayout(); wrap.addStretch(); wrap.addLayout(col); wrap.addStretch()
        outer.addLayout(wrap); outer.addStretch()
        self._set_page(page); self.e_user.setFocus()

    def do_create(self):
        u=self.e_user.text().strip(); p=self.e_pass.text(); c=self.e_conf.text()
        if len(u)<2: return self.err.setText("Pick a username (2+ characters).")
        if u in self.users: return self.err.setText("That username is taken.")
        if len(p)<4: return self.err.setText("Password needs 4+ characters.")
        if p!=c: return self.err.setText("Passwords don't match.")
        s,h=hash_pw(p); self.users[u]={"salt":s,"hash":h}; save(AUTH,self.users)
        self.cfg["last_user"]=u; save(CONFIG,self.cfg); self.user=u; self.show_home()
    def do_login(self):
        u=self.e_user.text().strip(); p=self.e_pass.text(); rec=self.users.get(u)
        if not rec or not verify_pw(p,rec["salt"],rec["hash"]):
            return self.err.setText("Wrong username or password.")
        self.cfg["last_user"]=u; save(CONFIG,self.cfg); self.user=u; self.show_home()

    # ---------------- HOME ----------------
    def show_home(self):
        page=QWidget(); v=QVBoxLayout(page); v.setContentsMargins(0,0,0,0); v.setSpacing(0)
        # top bar
        bar=QWidget(); bl=QHBoxLayout(bar); bl.setContentsMargins(20,14,20,14)
        m=QLabel(); m.setPixmap(pm("mascot",28)); bl.addWidget(m)
        wm=QLabel("SHENANIGANZ"); wm.setObjectName("wordmark"); bl.addWidget(wm)
        bl.addStretch()
        hi=QLabel(f"Hi, {self.user}"); hi.setObjectName("muted"); bl.addWidget(hi)
        d=QPushButton("Discord"); d.setObjectName("discord"); d.setCursor(Qt.PointingHandCursor)
        d.clicked.connect(lambda: self._open(DISCORD)); bl.addWidget(d)
        lo=QPushButton("Log out"); lo.setObjectName("ghost"); lo.setCursor(Qt.PointingHandCursor)
        lo.clicked.connect(lambda: self.build_auth("login")); bl.addWidget(lo)
        v.addWidget(bar)
        line=QFrame(); line.setFixedHeight(1); line.setStyleSheet(f"background:{LINE};"); v.addWidget(line)
        # header row
        hd=QWidget(); hl=QHBoxLayout(hd); hl.setContentsMargins(26,16,26,6)
        h1=QLabel("Your apps"); h1.setObjectName("h1"); hl.addWidget(h1)
        live=sum(1 for a in APPS if a[4]=="live")
        cnt=QLabel(f"   {len(APPS)} installed · {live} ready"); cnt.setObjectName("muted"); hl.addWidget(cnt)
        hl.addStretch()
        fb=QPushButton("Apps folder…"); fb.setObjectName("ghost"); fb.setCursor(Qt.PointingHandCursor)
        fb.clicked.connect(self.pick_folder); hl.addWidget(fb)
        v.addWidget(hd)
        # grid
        scroll=QScrollArea(); scroll.setWidgetResizable(True)
        inner=QWidget(); g=QGridLayout(inner); g.setContentsMargins(22,10,22,22); g.setSpacing(16)
        for i,app in enumerate(APPS): g.addWidget(self._tile(*app), i//3, i%3)
        for c in range(3): g.setColumnStretch(c,1)
        scroll.setWidget(inner); v.addWidget(scroll)
        self._set_page(page)

    def _tile(self, slug, name, tag, acc, status):
        t=QFrame(); t.setObjectName("tile"); t.setMinimumHeight(210)
        l=QVBoxLayout(t); l.setContentsMargins(18,16,18,16); l.setSpacing(4)
        top=QHBoxLayout()
        ic=QLabel(); ic.setPixmap(pm(slug,54)); top.addWidget(ic); top.addStretch()
        chipcol={"live":"#c6ff3d","beta":"#4c8dff","soon":DIM}[status]
        chip=QLabel(status.upper()); chip.setStyleSheet(
            f"color:{chipcol};background:rgba(255,255,255,20);border-radius:10px;padding:3px 9px;font-size:10px;font-weight:700;")
        top.addWidget(chip, alignment=Qt.AlignTop); l.addLayout(top)
        nm=QLabel(name); nm.setObjectName("name"); l.addSpacing(8); l.addWidget(nm)
        tg=QLabel(tag); tg.setObjectName("tag"); tg.setWordWrap(True); l.addWidget(tg)
        l.addStretch()
        if status=="soon":
            b=QPushButton("Coming soon"); b.setObjectName("ghost"); b.setEnabled(False)
        else:
            b=QPushButton("Launch" if status=="live" else "Open (beta)")
            b.setStyleSheet(f"background:{acc};color:#04120a;border-radius:8px;padding:10px;"
                            "font-weight:700;font-family:'JetBrains Mono','Consolas',monospace;")
            b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(lambda _=0,s=slug,n=name: self.launch(s,n))
        l.addWidget(b)
        return t

    # ---------------- launching ----------------
    def _roots(self):
        roots=[]
        cfg=self.cfg.get("apps_dir")
        if cfg: roots.append(cfg)
        roots.append(APPS_ROOT)
        la=os.environ.get("LOCALAPPDATA")
        if la:
            roots.append(os.path.join(la,"Shenaniganz"))
            roots.append(os.path.join(la,"Programs"))
        pf=os.environ.get("PROGRAMFILES")
        if pf: roots.append(os.path.join(pf,"Shenaniganz"))
        out=[]
        for r in roots:
            if r and r not in out: out.append(r)
        return out
    def _candidates(self, slug, name):
        out=[]
        for base in self._roots():
            # installer layout is {base}\Name\Name.exe; also try {base}\slug\... and {base} itself
            for root in (os.path.join(base,name), os.path.join(base,slug), base):
                out += [os.path.join(root,name,name+".exe"), os.path.join(root,name+".exe"),
                        os.path.join(root,"dist",name,name+".exe"), os.path.join(root,"dist",name+".exe"),
                        os.path.join(root,"releases",name+".exe"),
                        os.path.join(root,name+".pyw"), os.path.join(root,slug+".pyw"),
                        os.path.join(root,name+".py"), os.path.join(root,slug+".py")]
        return out
    def launch(self, slug, name):
        for path in self._candidates(slug,name):
            if os.path.exists(path):
                try:
                    if path.endswith((".py",".pyw")):
                        pyw=os.path.join(os.path.dirname(sys.executable),"pythonw.exe")
                        exe=pyw if os.path.exists(pyw) else sys.executable
                        subprocess.Popen([exe,path],cwd=os.path.dirname(path))
                    else:
                        subprocess.Popen([path],cwd=os.path.dirname(path))
                    return
                except Exception as ex:
                    return QMessageBox.critical(self,"Shenaniganz",f"Couldn't launch {name}.\n\n{ex}")
        QMessageBox.information(self,"Shenaniganz",
            f"{name} isn't installed yet.\n\nLooked in:\n" + "\n".join(self._roots()) +
            f"\n\nInstall {name} from shenaiganz.com, or use “Apps folder…” to point me where your apps live.")
    def pick_folder(self):
        d=QFileDialog.getExistingDirectory(self,"Where do your Shenaniganz apps live?")
        if d:
            self.cfg["apps_dir"]=d; save(CONFIG,self.cfg)
            QMessageBox.information(self,"Shenaniganz","Apps folder set to:\n"+d)
    def _open(self,url):
        import webbrowser; webbrowser.open(url)
    def _set_page(self,w):
        while self.stack.count(): self.stack.removeWidget(self.stack.widget(0))
        self.stack.addWidget(w); self.stack.setCurrentWidget(w)

if __name__=="__main__":
    app=QApplication(sys.argv); app.setStyle("Fusion"); app.setStyleSheet(QSS)
    w=Launcher(); w.show(); sys.exit(app.exec())

# Booked — Shenaniganz casting tracker  |  PySide6
# Track auditions, callbacks and bookings. Saves locally, no account.
# Run:   pip install PySide6 ;  python Booked.pyw
# Build: pyinstaller --onefile --noconsole --name Booked Booked.pyw
import sys, os, json, uuid
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QLabel, QPushButton,
    QVBoxLayout, QHBoxLayout, QFrame, QComboBox, QLineEdit, QPlainTextEdit, QDateEdit,
    QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView, QSizePolicy)
from PySide6.QtCore import Qt, QDate
from PySide6.QtGui import QColor

INK="#faf8f3"; PANEL="#f3efe7"; LINE="#e7e3da"; TEXT="#1c1a17"; DIM="#8a8578"; ACCENT="#1c1a17"
TYPES=["Film","TV","Commercial","Theater","Print","Voiceover","Other"]
STATUSES=["Submitted","Audition","Callback","Booked","Pass"]
SCOLOR={"Submitted":"#8a8578","Audition":"#3a5fb0","Callback":"#a8741f","Booked":"#3f7a4a","Pass":"#c0444f"}

def store_path():
    base=os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
    d=os.path.join(base,"Shenaniganz"); os.makedirs(d,exist_ok=True)
    return os.path.join(d,"booked.json")

QSS=f"""
QWidget{{background:{INK};color:{TEXT};font-family:'Inter','Segoe UI','Arial',sans-serif;font-size:13px;}}
QLabel{{background:transparent;}}
QLabel#word{{font-family:'Georgia','Times New Roman',serif;font-size:23px;font-weight:600;letter-spacing:-.5px;color:{TEXT};}}
QLabel#sec{{color:{DIM};font-size:10px;font-weight:700;letter-spacing:1px;}}
QFrame#panel{{background:{PANEL};border-left:1px solid {LINE};}}
QPushButton{{border:none;border-radius:999px;padding:8px 16px;font-weight:600;background:#ece8df;color:{TEXT};}}
QPushButton#primary{{background:{ACCENT};color:#faf8f3;font-weight:700;}}
QPushButton#chip{{background:transparent;color:{DIM};padding:6px 13px;font-size:12px;border-radius:999px;}}
QPushButton#chip:checked{{background:{TEXT};color:#faf8f3;}}
QPushButton#danger{{background:transparent;color:#c0444f;}}
QComboBox,QLineEdit,QDateEdit,QPlainTextEdit{{background:#ffffff;border:1px solid {LINE};border-radius:9px;padding:7px 9px;color:{TEXT};}}
QTableWidget{{background:#fffdf8;border:1px solid {LINE};border-radius:12px;gridline-color:{LINE};}}
QHeaderView::section{{background:transparent;color:{DIM};border:none;border-bottom:1px solid {LINE};padding:9px 8px;font-weight:700;font-size:11px;letter-spacing:1px;}}
QTableWidget::item{{padding:8px 6px;}}
QTableWidget::item:selected{{background:#f0ece2;color:{TEXT};}}
"""

class Booked(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Booked — Shenaniganz"); self.resize(1200,760); self.setMinimumSize(980,600)
        self.rows=self._load(); self.filter="All"; self.search=""; self.editing=None
        self._build(); self.refresh()

    def _load(self):
        try: return json.load(open(store_path()))
        except Exception: return []
    def _save(self):
        try: json.dump(self.rows, open(store_path(),"w"), indent=2)
        except Exception: pass

    def _build(self):
        cen=QWidget(); self.setCentralWidget(cen); root=QVBoxLayout(cen); root.setContentsMargins(0,0,0,0); root.setSpacing(0)
        top=QWidget(); tl=QHBoxLayout(top); tl.setContentsMargins(18,10,18,10)
        w=QLabel("Booked"); w.setObjectName("word"); tl.addWidget(w)
        sub=QLabel("Your castings, in order"); sub.setStyleSheet(f"color:{DIM};font-size:13px"); tl.addWidget(sub); tl.addSpacing(14)
        self.fbtns=[]
        for s in ["All"]+STATUSES:
            b=QPushButton(s); b.setObjectName("chip"); b.setCheckable(True); b.setChecked(s=="All")
            b.clicked.connect(lambda _=0,n=s:self._filter(n)); tl.addWidget(b); self.fbtns.append((s,b))
        tl.addStretch()
        self.sb=QLineEdit(); self.sb.setPlaceholderText("Search project / role\u2026"); self.sb.setFixedWidth(220)
        self.sb.textChanged.connect(self._searched); tl.addWidget(self.sb)
        nb=QPushButton("New"); nb.setObjectName("primary"); nb.clicked.connect(self.new_entry); tl.addWidget(nb)
        root.addWidget(top)
        self.stats=QLabel(""); self.stats.setObjectName("sec"); self.stats.setContentsMargins(20,0,0,8); root.addWidget(self.stats)
        hr=QFrame(); hr.setFixedHeight(1); hr.setStyleSheet(f"background:{LINE}"); root.addWidget(hr)

        body=QHBoxLayout(); body.setContentsMargins(0,0,0,0); body.setSpacing(0); root.addLayout(body,1)
        self.table=QTableWidget(0,5); self.table.setHorizontalHeaderLabels(["Project","Role","Type","Date","Status"])
        self.table.verticalHeader().setVisible(False); self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers); self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.horizontalHeader().setSectionResizeMode(0,QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(1,QHeaderView.Stretch)
        for c in (2,3,4): self.table.horizontalHeader().setSectionResizeMode(c,QHeaderView.ResizeToContents)
        self.table.cellClicked.connect(self._pick)
        tw=QWidget(); twl=QVBoxLayout(tw); twl.setContentsMargins(16,16,8,16); twl.addWidget(self.table); body.addWidget(tw,1)

        # editor panel
        panel=QFrame(); panel.setObjectName("panel"); panel.setFixedWidth(320); body.addWidget(panel)
        pl=QVBoxLayout(panel); pl.setContentsMargins(18,16,18,16); pl.setSpacing(6)
        def sec(t): L=QLabel(t); L.setObjectName("sec"); pl.addSpacing(6); pl.addWidget(L)
        self.ptitle=QLabel("New entry"); self.ptitle.setObjectName("word"); pl.addWidget(self.ptitle)
        sec("PROJECT"); self.e_proj=QLineEdit(); pl.addWidget(self.e_proj)
        sec("ROLE"); self.e_role=QLineEdit(); pl.addWidget(self.e_role)
        sec("TYPE"); self.e_type=QComboBox(); self.e_type.addItems(TYPES); pl.addWidget(self.e_type)
        sec("DATE"); self.e_date=QDateEdit(); self.e_date.setCalendarPopup(True); self.e_date.setDisplayFormat("yyyy-MM-dd"); self.e_date.setDate(QDate.currentDate()); pl.addWidget(self.e_date)
        sec("STATUS"); self.e_status=QComboBox(); self.e_status.addItems(STATUSES); pl.addWidget(self.e_status)
        sec("CASTING / LOCATION"); self.e_loc=QLineEdit(); pl.addWidget(self.e_loc)
        sec("NOTES"); self.e_notes=QPlainTextEdit(); self.e_notes.setFixedHeight(90); pl.addWidget(self.e_notes)
        pl.addStretch()
        bw=QHBoxLayout()
        self.saveb=QPushButton("Save"); self.saveb.setObjectName("primary"); self.saveb.clicked.connect(self.save_entry); bw.addWidget(self.saveb,1)
        self.delb=QPushButton("Delete"); self.delb.setObjectName("danger"); self.delb.clicked.connect(self.delete_entry); bw.addWidget(self.delb)
        pl.addLayout(bw)

    # ---- data ops
    def new_entry(self):
        self.editing=None; self.ptitle.setText("New entry")
        self.e_proj.clear(); self.e_role.clear(); self.e_type.setCurrentIndex(0)
        self.e_date.setDate(QDate.currentDate()); self.e_status.setCurrentIndex(0); self.e_loc.clear(); self.e_notes.clear()
        self.table.clearSelection()
    def save_entry(self):
        if not self.e_proj.text().strip():
            self.ptitle.setText("Project needed"); return
        rec=dict(project=self.e_proj.text().strip(), role=self.e_role.text().strip(),
                 type=self.e_type.currentText(), date=self.e_date.date().toString("yyyy-MM-dd"),
                 status=self.e_status.currentText(), loc=self.e_loc.text().strip(),
                 notes=self.e_notes.toPlainText().strip())
        if self.editing:
            rec["id"]=self.editing
            for i,r in enumerate(self.rows):
                if r.get("id")==self.editing: self.rows[i]=rec; break
        else:
            rec["id"]=uuid.uuid4().hex; self.rows.append(rec)
        self._save(); self.refresh(); self.new_entry()
    def delete_entry(self):
        if not self.editing: return
        self.rows=[r for r in self.rows if r.get("id")!=self.editing]
        self._save(); self.refresh(); self.new_entry()
    def _pick(self,row,_c):
        rid=self.table.item(row,0).data(Qt.UserRole)
        r=next((x for x in self.rows if x.get("id")==rid), None)
        if not r: return
        self.editing=rid; self.ptitle.setText("Edit entry")
        self.e_proj.setText(r.get("project","")); self.e_role.setText(r.get("role",""))
        self.e_type.setCurrentText(r.get("type","Film")); self.e_status.setCurrentText(r.get("status","Submitted"))
        self.e_loc.setText(r.get("loc","")); self.e_notes.setPlainText(r.get("notes",""))
        d=QDate.fromString(r.get("date",""),"yyyy-MM-dd"); self.e_date.setDate(d if d.isValid() else QDate.currentDate())

    # ---- view
    def _filter(self,n):
        self.filter=n
        for s,b in self.fbtns: b.setChecked(s==n)
        self.refresh()
    def _searched(self,t): self.search=t.lower(); self.refresh()
    def refresh(self):
        shown=[r for r in self.rows
               if (self.filter=="All" or r.get("status")==self.filter)
               and (self.search in (r.get("project","")+" "+r.get("role","")).lower())]
        shown.sort(key=lambda r:r.get("date",""), reverse=True)
        self.table.setRowCount(len(shown))
        for i,r in enumerate(shown):
            vals=[r.get("project",""),r.get("role",""),r.get("type",""),r.get("date",""),r.get("status","")]
            for c,v in enumerate(vals):
                it=QTableWidgetItem(v)
                if c==0: it.setData(Qt.UserRole, r.get("id"))
                if c==4: it.setForeground(QColor(SCOLOR.get(v,"#ffffff")))
                self.table.setItem(i,c,it)
        counts={s:sum(1 for r in self.rows if r.get("status")==s) for s in STATUSES}
        self.stats.setText("   ".join(f"{s} {counts[s]}" for s in STATUSES)+f"      ·   {len(self.rows)} total")

if __name__=="__main__":
    app=QApplication(sys.argv); app.setStyle("Fusion"); app.setStyleSheet(QSS)
    Booked().show(); sys.exit(app.exec())

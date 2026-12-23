#!/usr/bin/env python3
"""walk_s1571.py -- S1571_OTHERDOC_READ walk on a made-up root.
    python3 -B walk_s1571.py --live <the app folder> [--files <folder with asset_register.py and otherdoc_read.py>] --mode kit|control
The real app runs on a fresh made-up database (every outside door pointed at made-up paths -- no live data read or written). The
reader and the server's text reading are stood in (made-up texts); the kit's own selftest proves the text reading on the box.
Prints 'FAILS <n> of <m>'; exit 0 = all green."""
import json, os, re, shutil, sqlite3, sys, tempfile
def opt(k, d=None):
    return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
LIVE, FILES, MODE = opt("--live", "/root/assetapp"), opt("--files"), opt("--mode", "kit")
work = tempfile.mkdtemp(prefix="walk_s1571_")
APP = os.path.join(work, "app"); os.makedirs(APP)
for f in os.listdir(LIVE):
    p = os.path.join(LIVE, f)
    if os.path.isfile(p) and re.fullmatch(r"[A-Za-z0-9_]+\.(py|js|json)", f):
        shutil.copy(p, os.path.join(APP, f))
shutil.copy(os.path.join(FILES, "otherdoc_read.py"), os.path.join(APP, "otherdoc_read.py"))     # the runner itself, both modes
if MODE == "kit":
    shutil.copy(os.path.join(FILES, "asset_register.py"), os.path.join(APP, "asset_register.py"))
for d in ("uploads", "key", "fin", "shared"):
    os.makedirs(os.path.join(work, d))
open(os.path.join(work, "key", "k"), "w").write("made-up\n")
db_path = os.path.join(work, "assets.db")
UP = os.path.join(work, "uploads")
os.environ.update(ASSETS_DB=db_path, ASSETS_UPLOADS=UP, SHARED_LIB_DIR=os.path.join(work, "shared"),
                  SCANAPP_ANTHROPIC_KEY_FILE=os.path.join(work, "key", "k"), SCANAPP_ANTHROPIC_URL="https://made-up.invalid/v1",
                  CLINIC_PORTAL_DIR=os.path.join(work, "no"), FINANCE_LOCAL_URL="http://127.0.0.1:9",
                  FINANCE_RENEWALS_STATE=os.path.join(work, "fin", "s.json"), READER_WATCH_STATE=os.path.join(work, "r.json"),
                  READER_WATCH_STUB=os.path.join(work, "r.l"), READER_WATCH_ALL_OFF=os.path.join(work, "off"),
                  FINANCE_DB_FOR_STOCK=os.path.join(work, "n1"), FINANCE_DB_FOR_SCANS=os.path.join(work, "n2"),
                  SPINE_DB_FOR_SCANS=os.path.join(work, "n3"), OTHERDOC_ALL_OFF=os.path.join(work, "ALL_OFF"))
os.chdir(APP)
sys.path.insert(0, APP)
import asset_register as A                                   # noqa: E402
import otherdoc_read as O                                    # noqa: E402
R = []
def ok(name, cond, extra=""):
    R.append((bool(cond), name)); print(("PASS " if cond else "FAIL ") + name + ((" -- " + str(extra)) if (extra and not cond) else ""))
U = {"owner": {"id": 1, "username": "manoj", "display_name": "Dr Manoj", "role": "owner", "active": 1}}
A.current_user = lambda: U["owner"]
c = A.app.test_client()
con = sqlite3.connect(db_path); con.row_factory = sqlite3.Row
if "page_of" not in [r_[1] for r_ in con.execute("PRAGMA table_info(bills)")]:      # the live table's column (a fresh one lacks it)
    con.execute("ALTER TABLE bills ADD COLUMN page_of INTEGER"); con.commit()
O._con(db_path).close()
TEXT = {}                                                    # file -> the made-up text this server "reads"
CALLS = []
O.ocr = lambda path: {"engine": "made-up", "text": TEXT.get(os.path.basename(path), "")}
O.reader_ready = lambda con_: ""
O._APP["m"] = A
class FakeReader:
    def __init__(self, real):
        self.real = real
    def __getattr__(self, k):
        return getattr(self.real, k)
    def available(self, *a, **k):
        return True
    def read_bill(self, path, bid=None, db_path=None):
        CALLS.append(bid)
        sup = READ.get(bid)
        _c = sqlite3.connect(db_path)                        # as the real reader: every try leaves its claude_reading row
        _c.execute("INSERT OR REPLACE INTO claude_reading(bill_id, at, ok) VALUES(?, '2026-12-23', ?)", (bid, 1 if sup else 0))
        _c.commit(); _c.close()
        if sup is None:
            return None
        return ({"vendor": sup, "bill_no": "MU/%d" % bid, "bill_date": "2026-12-23", "total_amount": 5929},
                [{"name": "Made-up film 8x10", "qty": 1, "amount": 5929}])
A.CLAUDE = FakeReader(A.CLAUDE)
A._claude_on = lambda: True
READ = {}
def add(stamp, lane, kind, status="captured", vendor=None, subgroup=None, text=None, age_min=30, dup=None):
    f = "%s.pdf" % stamp
    open(os.path.join(UP, f), "wb").write(b"%PDF-1.4 made-up")
    cur = con.execute("INSERT INTO bills(kind, vendor, source_stored, created_at) VALUES(?,?,?, datetime('now', ?))",
                      (kind, vendor, f, "-%d minutes" % age_min))
    bid = cur.lastrowid
    con.execute("UPDATE bills SET stamp_no=?, lane=?, status=?, subgroup=?, dup_of=?, ocr_status='failed' WHERE id=?",
                (stamp, lane, status, subgroup, dup, bid))
    con.commit()
    if text is not None:
        TEXT[f] = text
    return bid
for i in range(3):
    add("H-%d" % i, "clinic", "Consumable", status="approved", vendor="JUGNU MEDICOS", text=None)
BILL = "JUGNU MEDICOS  GSTIN 09ABCDE1234F1Z5  TAX INVOICE  Bill No JM/1  Qty 1  Rate 5929  Total 5929"
p1 = add("Z-901", "other_doc", "Document", text=BILL)                                      # Jugnu, unsorted -> read and moved
p2 = add("Z-902", "other_doc", "Document", text="Patient name  UHID 1234  Diagnosis fracture  Total 500")   # private
p3 = add("Z-903", "other_doc", "Document", text="Minutes of the meeting held in the clinic about the new building plan")
p4 = add("Z-904", "other_doc", "Document", subgroup="personal", text=BILL)                # a person's section: never a candidate
p5 = add("Z-905", "other_doc", "Document", text="NEW SUPPLIER CO  GSTIN 09ZZZZZ9999Z1Z9  Invoice  Total 100")   # unknown supplier
p6 = add("Z-906", "other_doc", "Document", subgroup="construction", text=BILL)            # sorted: read, never moved
p7 = add("Z-907", "other_doc", "Document", text=BILL, age_min=1)                          # just scanned: waits
p8 = add("Z-908", "other_doc", "Document", text=BILL)
con.execute("INSERT INTO claude_reading(bill_id, at, ok) VALUES(?, '2026-12-23', 0)", (p8,)); con.commit()   # already tried
p9 = add("Z-909", "other_doc", "Document", status="rejected", text=BILL)
p10 = add("Z-910", "other_doc", "Document", text=BILL)                                    # a bill the reader cannot read
READ.update({p1: "JUGNU MEDICOS", p5: "NEW SUPPLIER CO", p6: "JUGNU MEDICOS"})
def where(stamp):
    """'Where it sits' for one paper, from the app's own function (as the All papers list and the recent scans draw it)."""
    with A.app.test_request_context("/bills"):
        A.g.user = U["owner"]
        b = con.execute("SELECT * FROM bills WHERE stamp_no=?", (stamp,)).fetchone()
        w = A._s737_where_fn(con, True)(b)
    return str(w[0])
def where_new_clinic():
    if not con.execute("SELECT 1 FROM bills WHERE stamp_no='C-950'").fetchone():
        add("C-950", "clinic", "Consumable", text=None, age_min=1)
    return where("C-950")
w1 = where("Z-901")
ok("before: no false 'Read failed' on an Other document paper", "Read failed" not in w1, w1)
ok("before: says it is being checked", "being checked" in w1, w1)
ok("a clinic paper with nothing read still says 'Read failed'", "Read failed" in where_new_clinic(), where_new_clinic())
# the switch
con.execute("INSERT OR REPLACE INTO settings(key, value) VALUES('odr.on','off')"); con.commit()
O.PER_TICK = 50
O.tick()
ok("odr.on off: nothing judged", con.execute("SELECT COUNT(*) FROM otherdoc_gate").fetchone()[0] == 0)
con.execute("DELETE FROM settings WHERE key='odr.on'"); con.commit()
open(os.path.join(work, "ALL_OFF"), "w").write("x")
O.tick()
ok("ALL_OFF: nothing judged", con.execute("SELECT COUNT(*) FROM otherdoc_gate").fetchone()[0] == 0)
os.remove(os.path.join(work, "ALL_OFF"))
sw = sys.modules.get("switches")
ok("odr.on on the Switches card (ON when absent)", sw is not None and any(r_[0] == "odr.on" and r_[4] == "on" for r_ in sw.REGISTRY))
# the run
O.tick()
G = {r["bill_id"]: dict(r) for r in con.execute("SELECT * FROM otherdoc_gate")}
B = {r["id"]: dict(r) for r in con.execute("SELECT id, lane, kind, status, vendor, total_amount, ocr_status FROM bills")}
ok("Z-901 judged a bill", G.get(p1, {}).get("verdict") == "bill", G.get(p1))
ok("Z-901 read: supplier filled", B[p1]["vendor"] == "JUGNU MEDICOS", B[p1])
ok("Z-901 amount filled", B[p1]["total_amount"] == 5929, B[p1])
ok("Z-901 moved to Clinic (Jugnu's papers go there)", B[p1]["lane"] == "clinic" and G[p1]["moved_to"] == "clinic", (B[p1], G.get(p1)))
ok("Z-901 kind and status as the lane button sets them", (B[p1]["kind"], B[p1]["status"]) == A._lane_kind_status("clinic"), B[p1])
au = con.execute("SELECT detail FROM bill_audit WHERE bill_id=? AND action='relane'", (p1,)).fetchone()
ok("Z-901 the move audited as the lane button's, via S1571", au is not None and "S1571" in au[0] and '"from": "other_doc"' in au[0], au and au[0])
ok("Z-901 ocr_status read", B[p1]["ocr_status"] == "read", B[p1])
ok("Z-902 kept private", G.get(p2, {}).get("verdict") == "private", G.get(p2))
ok("Z-902 never sent to the reader", p2 not in CALLS)
ok("Z-902 untouched", B[p2]["lane"] == "other_doc" and not B[p2]["vendor"])
ok("Z-903 not a bill, not sent", G.get(p3, {}).get("verdict") == "not_bill" and p3 not in CALLS, G.get(p3))
ok("Z-904 (a person's section) never judged, never sent", p4 not in G and p4 not in CALLS)
ok("Z-905 an unknown supplier: read, stays on Other document", B[p5]["vendor"] == "NEW SUPPLIER CO" and B[p5]["lane"] == "other_doc", B[p5])
ok("Z-906 sorted: read, never moved", B[p6]["vendor"] == "JUGNU MEDICOS" and B[p6]["lane"] == "other_doc", B[p6])
ok("Z-907 just scanned: waits for its own reading step", p7 not in G)
ok("Z-908 already put to the reader: left alone", p8 not in G and p8 not in CALLS)
ok("Z-909 set aside: left alone", p9 not in G)
ok("Z-910 the reader gave nothing: try 1", G.get(p10, {}).get("tries") == 1, G.get(p10))
ok("S1571's test: a gate 'bill' is asked", A._s601_asked(p10) is True)
ok("S1571's test: a private paper is not", A._s601_asked(p2) is False)
ok("S1571's test: a person's section is not, even marked 'bill'",
   (con.execute("INSERT OR REPLACE INTO otherdoc_gate(bill_id, verdict) VALUES(?, 'bill')", (p4,)), con.commit(), A._s601_asked(p4))[2] is False)
con.execute("DELETE FROM otherdoc_gate WHERE bill_id=?", (p4,)); con.commit()
n_calls = len(CALLS)
O.tick(); O.tick(); O.tick()
G = {r["bill_id"]: dict(r) for r in con.execute("SELECT * FROM otherdoc_gate")}
ok("Z-910 tried at most 3 times", G[p10]["tries"] == 3 and CALLS.count(p10) == 3, (G[p10], CALLS.count(p10)))
ok("again: nothing read twice", len(CALLS) == n_calls + 2, (n_calls, len(CALLS)))
ok("the moved paper still read once", CALLS.count(p1) == 1)
w = where("Z-902"); ok("Z-902 says 'kept private'", "kept private" in w, w)
w = where("Z-903"); ok("Z-903 says 'not a bill'", "not a bill" in w, w)
ok("no 'Read failed' left on any Other document paper", "Read failed" not in "".join(where(s_) for s_ in ("Z-902", "Z-903", "Z-905", "Z-910")))
r = c.get("/bills/%d" % p1); ok("Z-901's page 200", r.status_code == 200)
ok("the scan app's healthz 200", c.get("/healthz").status_code == 200)
ok("judge: a GSTIN bill", O.judge("ACME STORES GSTIN 09ABCDE1234F1Z5 Invoice", set())[0] == "bill")
ok("judge: joined words (TAXINVOICE TOTALAMOUNT)", O.judge("MADEUP TRADERS TAXINVOICE Bill No 77 Qty1 TOTALAMOUNT 100", set())[0] == "bill")
ok("judge: a CV is private", O.judge("Curriculum Vitae  name  experience  total years 10  amount", set())[0] == "private")
ok("judge: too little text", O.judge("x 1", set())[0] == "cannot")
ok("usual lane: one paper is not enough", O.usual_lane(con, "NEW SUPPLIER CO", 0) == "")
n = sum(1 for g_, _ in R if not g_)
print("FAILS %d of %d" % (n, len(R)))
con.close()
shutil.rmtree(work, ignore_errors=True)
sys.exit(0 if n == 0 else 1)

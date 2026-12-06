#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1109_app.py -- S1109_SEP29_READINGS on the REAL scan app: the app folder and the shared folder copied into a scratch folder,
with the given asset_register.py / claude_reader.py / scan_checks_s441.py (TO -- or the live files for the control), on a fresh database
the app makes itself. Made-up rows only (dated 2031, made-up dealers); the reader's answer is made up in the process (nothing leaves it).
The scratch is removed.

    python3 -B walk_s1109_app.py --live <the app folder> --shared <the shared folder> --files <folder holding the files to test> [--expect-red]
"""
import datetime, json, os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


LIVE, FILES, SHARED = opt("--live", "/root/assetapp"), opt("--files"), opt("--shared", "/root/shared")
EXPECT_RED = "--expect-red" in ARGS
APP_FILES = ("asset_register.py", "claude_reader.py", "sorting_desk.py")
PARTS = ("clinic_papers", "sorting_desk", "asset_machine", "stationery", "batteries", "xray_costs", "procroom")
# green on the live files too: the app loads, a true double is still caught, a true look-alike still asked, a real dealer kept
GREEN_BOTH = ("A0",)

if "--inner" not in ARGS:
    work = tempfile.mkdtemp(prefix="s1109app_")
    try:
        app = os.path.join(work, "app")
        os.makedirs(app)
        for f in os.listdir(LIVE):
            p = os.path.join(LIVE, f)
            if os.path.isfile(p) and re.fullmatch(r"[A-Za-z0-9_]+\.(py|js|json)", f):
                shutil.copy(p, os.path.join(app, f))
        for f in APP_FILES:
            p = os.path.join(FILES, f)
            if os.path.isfile(p):
                shutil.copy(p, os.path.join(app, f))
        shutil.copytree(SHARED, os.path.join(work, "shared"), ignore=shutil.ignore_patterns("*.pyc", "__pycache__", "*.bak_*"))
        p = os.path.join(FILES, "scan_checks_s441.py")
        if os.path.isfile(p):
            shutil.copy(p, os.path.join(work, "shared", "scan_checks_s441.py"))
        for d in ("uploads", "key"):
            os.makedirs(os.path.join(work, d))
        open(os.path.join(work, "key", "anthropic.key"), "w").write("made-up-walk-key\n")
        fin, spn = os.path.join(work, "finance.db"), os.path.join(work, "spine.db")
        for p_ in (fin, spn):
            sqlite3.connect(p_).close()
        _f = sqlite3.connect(fin)
        _f.execute("CREATE TABLE purchase_bill(id INTEGER PRIMARY KEY, supplier TEXT)")
        _f.execute("CREATE TABLE purchase_scan_link(asset_bill_id INTEGER)")
        _f.executemany("INSERT INTO purchase_bill(supplier) VALUES(?)", [("WALK DRUGDEAL BAREILLY",), ("WALK KEDARNATH PHARMACEUTICAL",), ("WALK SHIVAZFORM FORMULATIONS",)])
        _f.commit(); _f.close()
        env = dict(os.environ, ASSETS_DB=os.path.join(work, "assets.db"), ASSETS_UPLOADS=os.path.join(work, "uploads"),
                   SHARED_LIB_DIR=os.path.join(work, "shared"),
                   SCANAPP_ANTHROPIC_KEY_FILE=os.path.join(work, "key", "anthropic.key"),
                   SCANAPP_ANTHROPIC_URL="https://made-up.invalid/v1", CLINIC_PORTAL_DIR=os.path.join(work, "noportal"),
                   FINANCE_LOCAL_URL="http://127.0.0.1:9", FINANCE_DB_FOR_SCANS=fin, SPINE_DB_FOR_SCANS=spn,
                   READER_WATCH_STATE=os.path.join(work, "rw_state.json"), READER_WATCH_STUB=os.path.join(work, "rw_sent.jsonl"),
                   READER_WATCH_ALL_OFF=os.path.join(work, "_off", "ALL_OFF"))
        for k in ("SARVAM_API_KEY", "ANTHROPIC_API_KEY"):
            env.pop(k, None)
        r = subprocess.run([sys.executable, "-B", os.path.abspath(__file__), "--inner", app, work] + ARGS, env=env, cwd=work,
                           capture_output=True, text=True, timeout=600)
        sys.stdout.write(r.stdout)
        for l in r.stderr.splitlines():
            if "S1101" in l or "S1091" in l or "NOT mounted" in l or "Traceback" in l:
                print("  stderr: " + l[:200])
        if r.returncode not in (0, 1) or os.environ.get("S1109_WALK_DEBUG"):
            print(r.stderr[-3000:])
        bad = [l for l in r.stderr.splitlines() if re.search(r"S1091 (start settle failed|clear|triple)|S1101 (held|sweep|NOT mounted)|S1106 (recognise|estimate)|S1109 guard", l)]
        if bad and r.returncode == 0 and not EXPECT_RED:
            print("RED   Z1 the app wrote an S1091/S1101 failure: " + bad[0][:200])
            sys.exit(1)
        sys.exit(r.returncode)
    finally:
        shutil.rmtree(work, ignore_errors=True)
# ------------------------------------------------------------------------------------------------ inside the scratch process
APPD = ARGS[ARGS.index("--inner") + 1]
WORK = ARGS[ARGS.index("--inner") + 2]
NODE_MODS = opt("--node")
_me = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") not in (_me, os.path.abspath("."))]   # never the kit's own copies
sys.path.insert(0, APPD)
RES = {}


def ck(name, fn, detail=None):
    try:
        ok = bool(fn())
        d = "" if ok or detail is None else detail()
    except Exception as e:                                           # noqa: BLE001
        ok, d = False, repr(e)
    RES[name.split(" ")[0]] = ok
    print(("GREEN " if ok else "RED   ") + name + ((" -- " + str(d)[:300]) if (d and not ok) else ""))


def safe(fn, *a, **k):
    try:
        return fn(*a, **k) if fn else None
    except Exception as e:                                           # noqa: BLE001
        print("  (call failed: %r)" % e)
        return None


import asset_register as ar                                          # noqa: E402
from flask import g                                                  # noqa: E402

S = ar.S441
SD = sys.modules.get("sorting_desk")
cr = sys.modules.get("claude_reader")
mods = {m: sys.modules.get(m) for m in PARTS}
ck("A0 the real app loads with its parts mounted and the shared checks", lambda: all(mods.values()) and S is not None and SD is not None,
   lambda: [m for m, x in mods.items() if x is None])
dbp = os.environ["ASSETS_DB"]
db = sqlite3.connect(dbp, timeout=20)
db.row_factory = sqlite3.Row
db.execute("CREATE TABLE IF NOT EXISTS claude_reading(bill_id INTEGER PRIMARY KEY, at TEXT, model TEXT, ok INTEGER NOT NULL DEFAULT 0, doc_kind TEXT, data TEXT, error TEXT)")
S.ensure(db)
SD.ensure(db)
db.execute("INSERT OR REPLACE INTO settings(key, value) VALUES('desk.floor', '2000-01-01')")
db.commit()
N = [0]
TODAY = datetime.date.today().isoformat() + " 09:00:00"
open(os.path.join(WORK, "uploads", "walk.pdf"), "wb").write(b"%PDF-1.4 made-up walk paper\n")


def mk(vendor, no, amt, kind="Consumable", dk=None, lane="clinic", status="draft", **kw):
    N[0] += 1
    cur = db.execute("INSERT INTO bills(kind, vendor, bill_no, bill_date, total_amount, status, lane, doc_kind, created_at, submitted_at, "
                     "stamp_no, ocr_status, source_stored, scanned_by) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                     (kind, vendor, no, kw.pop("date", None), amt, status, lane, dk, TODAY, TODAY, "B-%05d" % (93000 + N[0]), "read", "walk.pdf",
                      "walker%d" % N[0]))
    i = cur.lastrowid
    for k, v in kw.items():
        db.execute("UPDATE bills SET %s=? WHERE id=?" % k, (v, i))
    db.commit()
    return i


def rd(i, kind, data=None):
    db.execute("INSERT OR REPLACE INTO claude_reading(bill_id, at, model, ok, doc_kind, data) VALUES(?,?,?,?,?,?)",
               (i, "2031-03-12 18:01", "walk", 1, kind, json.dumps(dict(data or {}, doc_kind=kind))))
    db.commit()


def row(i):
    return db.execute("SELECT * FROM bills WHERE id=?", (i,)).fetchone()


def person(i, act="desk_saved", who="Walk Shavez"):
    db.execute("INSERT INTO bill_audit(bill_id, at, who, action, detail) VALUES(?,?,?,?,?)", (i, "2031-03-13 10:00", who, act, "{}"))
    db.commit()


# ================================================================================================ S1109: the reader guard and the 29-Sep pass
FIN = os.environ["FINANCE_DB_FOR_SCANS"]


def names(i):
    return [r[0] for r in db.execute("SELECT item_name FROM bill_items WHERE bill_id=? ORDER BY id", (i,)).fetchall()]


def additem(i, nm, q=None):
    db.execute("INSERT INTO bill_items(bill_id, item_name, quantity) VALUES(?,?,?)", (i, nm, q))
    db.commit()


def rdata(i):
    r = db.execute("SELECT data FROM claude_reading WHERE bill_id=?", (i,)).fetchone()
    return json.loads(r[0]) if r and r[0] else None


def rnames(i):
    return [x.get("name") for x in ((rdata(i) or {}).get("items") or [])]


def audits(i, act):
    return db.execute("SELECT COUNT(*) FROM bill_audit WHERE bill_id=? AND action=?", (i, act)).fetchone()[0]


# nothing ever leaves the process (F-2010 c): every reader door stubbed before the first fill
def _no_network(*a, **k):
    raise RuntimeError("walk: no network")


ar.CLAUDE._post = _no_network
ar.CLAUDE.read_summary = lambda *a, **k: None
ar.CLAUDE.read_pharmacy = lambda *a, **k: None
ar.CLAUDE.read_bill = lambda *a, **k: None
ar.CLAUDE.check_scan = lambda *a, **k: None
ar._s618_lie = lambda *a, **k: None
ar.CLAUDE.available = lambda p: False
PATH = os.path.join(WORK, "uploads", "walk.pdf")
REAL = ["MEG QCS", "BIO D3 MAX", "Q2-7 CAP 1*10", "D.F.O 4X GEL", "C2CAL-Z", "XQ-10 TAB", "M-TRI 16 MG TAB 10X10", "V-FER 500 TAB", "SU-MAG",
        "ZIX ROD CAP 10'S", "KT-ROS DT"]
JUNK = ["3096065", "1.00", " 12 ", "5,000", "10/10"]
ck("G5 a number-only name is caught; every short real name of the 06-Dec compare list is kept",
   lambda: all(ar.s1109_number_name(x) for x in JUNK) and not any(ar.s1109_number_name(x) for x in REAL)
   and ar.s1109_junk_name("33BRC-06") and not any(ar.s1109_junk_name(x) for x in REAL))

# ---- the guard, after every reading ------------------------------------------------------------------------------------------------------
g1 = mk("WALK GUNINA", "GP-1", 852, kind="Pharmacy", lane="pharmacy", status="captured", ocr_status=None)
db.execute("UPDATE bills SET vendor=NULL, total_amount=NULL WHERE id=?", (g1,)); db.commit()
safe(ar._bg_extract, g1, PATH, _reading=({"vendor": "WALK GUNINA"}, [{"name": "3096065", "qty": 10}, {"name": "BIO D3 MAX", "qty": 5}]))
ck("G1 a reading handed to the fill: the number line never saved, the real one saved, audited",
   lambda: names(g1) == ["BIO D3 MAX"] and audits(g1, "s1109_number_line") == 1, lambda: (names(g1), audits(g1, "s1109_number_line")))

g2 = mk("WALK DEEPAM", "DP-2", 900, kind="Pharmacy", lane="pharmacy", status="captured")
db.execute("UPDATE bills SET vendor=NULL WHERE id=?", (g2,)); db.commit()
ar._s550_claude_before_s1109 = lambda bid, path: ({"vendor": "WALK DEEPAM"}, [{"name": "1.00", "qty": 5}, {"name": "MEG QCS"},
                                                                               {"name": "D.F.O 4X GEL"}, {"name": "Q2-7 CAP 1*10"}])
safe(ar._bg_extract, g2, PATH)
ck("G2 the reader's own road: the number line dropped before the fill, the three short real names kept",
   lambda: names(g2) == ["MEG QCS", "D.F.O 4X GEL", "Q2-7 CAP 1*10"], lambda: names(g2))

g3 = mk("WALK SARVAM", "SV-3", 700, kind="Pharmacy", lane="pharmacy", status="captured")
additem(g3, "1.00", 12); additem(g3, "MEG QCS", 2)
rd(g3, "tax_invoice", {"items": [{"name": "1.00", "qty": 12}, {"name": "MEG QCS", "qty": 2}]})
safe(getattr(ar, "_s1109_after", None), g3)
ck("G3 a fill by any road (Sarvam's too): the number line out of bill_items AND the stored reading",
   lambda: names(g3) == ["MEG QCS"] and rnames(g3) == ["MEG QCS"], lambda: (names(g3), rnames(g3)))

g4 = mk("WALK EMPTY", None, None, kind="Pharmacy", lane="pharmacy", status="captured")
db.execute("UPDATE bills SET vendor=NULL, total_amount=NULL WHERE id=?", (g4,)); db.commit()
for _ in range(3):
    rd(g4, "tax_invoice", {"items": [{"name": "3096065"}]})
    safe(ar._bg_extract, g4, PATH, _reading=({}, [{"name": "3096065"}]))
okrow = db.execute("SELECT ok FROM claude_reading WHERE bill_id=?", (g4,)).fetchone()
ck("G4 a paper left with no items: its reading marked to be read again -- at most twice, never a loop",
   lambda: names(g4) == [] and audits(g4, "s1109_read_again") == 2 and row(g4)["ocr_status"] == "empty",
   lambda: (names(g4), audits(g4, "s1109_read_again"), row(g4)["ocr_status"], okrow and okrow[0]))

# ---- the 29-Sep pass -------------------------------------------------------------------------------------------------------------------
b60 = mk("WALK KEDAR", "K-60", 500, kind="Pharmacy", lane="pharmacy", status="captured", stamp_no="B-0060")
additem(b60, "MEG QCS", 2); rd(b60, "tax_invoice", {"items": [{"name": "MEG QCS", "qty": 2}]})
b75 = mk("WALK DEEPAM PHARMA", "A0001575", 3000, kind="Pharmacy", lane="pharmacy", status="captured", stamp_no="B-0075")
for nm, q in (("1.00", 5), ("33BRC-06", 10), ("ZYLORIC 100", 3)):
    additem(b75, nm, q)
rd(b75, "tax_invoice", {"items": [{"name": "1.00", "qty": 5}, {"name": "33BRC-06", "qty": 10}, {"name": "ZYLORIC 100", "qty": 3}]})
b86 = mk("CUNINA PHARMACEUTICALS PVT. LTD.", "GPPL-26-72975", 25578, kind="Pharmacy", lane="pharmacy", status="captured", stamp_no="B-0086")
additem(b86, "3096065", 10); additem(b86, "3096065", 5)
rd(b86, "tax_invoice", {"items": [{"name": "3096065", "qty": 10}, {"name": "3096065", "qty": 5}]})
b100 = mk("WALK ELECTRICALS", "E-2023", 4100, kind="Pharmacy", lane="pharmacy", status="captured", stamp_no="B-0100")
b102 = mk("WALK LATER", "L-102", 300, kind="Pharmacy", lane="pharmacy", status="captured", stamp_no="B-0102")
additem(b102, "1.00", 4)
B = (b60, b75, b86, b100, b102)


def snap():
    return [(tuple(row(i)[k] for k in ("vendor", "lane", "kind", "status")), names(i), rdata(i)) for i in B]


S0 = snap()
LOG = os.path.join(os.path.dirname(os.environ["ASSETS_DB"]), "s1109_before.json")
p1 = safe(getattr(ar, "s1109_pass", None), "check", fin_db=FIN) or {}
ck("P01 check: the batch's 8 junk lines listed (items and reading), B-0086's supplier and B-0100's move named, NOTHING written",
   lambda: len(p1["lines"]) == 8 and all(("B-0075" in l or "B-0086" in l) for l in p1["lines"]) and "GUNINA" in p1["gunina"]
   and "Clinic lane" in p1["desk"] and snap() == S0 and not os.path.exists(LOG), lambda: p1)
RD = {"answer": [{"name": "BIO D3 MAX", "qty": 10}, {"name": "BIO D3 MAX", "qty": 5}]}
ar._s550_claude_before_s1109 = lambda bid, path: (({"vendor": "x"}, RD["answer"]) if RD["answer"] else None)
p2 = safe(getattr(ar, "s1109_pass", None), "apply", fin_db=FIN) or {}
ck("P02 apply: junk out of both stores; B-0086 read again (BIO D3 MAX x2) under Marg's spelling; B-0100 a clinic draft on the desk; "
   "B-0060 and B-0102 untouched",
   lambda: names(b75) == ["ZYLORIC 100"] and rnames(b75) == ["ZYLORIC 100"] and names(b86) == ["BIO D3 MAX", "BIO D3 MAX"]
   and row(b86)["vendor"] == "GUNINA PHARMACEUTICALS PVT LTD" and str(p2.get("reread", "")).startswith("read again")
   and (row(b100)["lane"], row(b100)["kind"], row(b100)["status"]) == ("clinic", "Consumable", "draft")
   and audits(b100, "relane") == 1 and names(b60) == ["MEG QCS"] and names(b102) == ["1.00"] and row(b86)["bill_date"] is None,
   lambda: (names(b75), rnames(b75), names(b86), row(b86)["vendor"], p2.get("reread"), tuple(row(b100)[k] for k in ("lane", "kind", "status"))))
S2 = snap()
p3 = safe(getattr(ar, "s1109_pass", None), "apply", fin_db=FIN) or {}
ck("P03 a second apply changes nothing (no reader call either)", lambda: p3.get("changed") == 0 and p3.get("reread") == "-" and snap() == S2,
   lambda: p3)
u1 = safe(getattr(ar, "s1109_undo", None))
ck("P04 undo: every line, the reading, the supplier and the lane put back exactly as before",
   lambda: u1 and snap() == S0 and not os.path.exists(LOG), lambda: (u1, snap(), S0))
RD["answer"] = None
p5 = safe(getattr(ar, "s1109_pass", None), "apply", fin_db=FIN) or {}
ck("P05 the reader still cannot name B-0086's lines: they stay gone, said so; undo puts them back",
   lambda: names(b86) == [] and "could not name" in str(p5.get("reread")) and safe(ar.s1109_undo) and snap() == S0,
   lambda: (names(b86), p5.get("reread"), snap() == S0))
_f = sqlite3.connect(FIN); _f.execute("INSERT INTO purchase_scan_link(asset_bill_id) VALUES(?)", (b100,)); _f.commit(); _f.close()
p6 = safe(getattr(ar, "s1109_pass", None), "check", fin_db=FIN) or {}
ck("P06 B-0100 paired with a Marg bill is never moved -- said so", lambda: p6.get("desk", "").startswith("not moved"), lambda: p6.get("desk"))

reds = [k for k, v in RES.items() if not v]
if EXPECT_RED:
    must = [k for k in RES if k not in GREEN_BOTH]
    red_must = [k for k in must if not RES[k]]
    both_bad = [k for k in GREEN_BOTH if k in RES and not RES[k]]
    if len(red_must) >= 11 and not both_bad:
        print("CONTROL: %d went red as they must" % len(red_must))
        sys.exit(0)
    print("CONTROL FAILED: red %s, green-both red %s" % (red_must, both_bad))
    sys.exit(1)
print("WALK: %d green, %d red" % (len(RES) - len(reds), len(reds)))
sys.exit(0 if not reds else 1)

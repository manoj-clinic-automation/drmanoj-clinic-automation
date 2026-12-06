#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1106_app.py -- S1106_PAPER_KIND on the REAL scan app: the app folder and the shared folder copied into a scratch folder,
with the given asset_register.py / claude_reader.py / scan_checks_s441.py (TO -- or the live files for the control), on a fresh database
the app makes itself. Made-up rows only (dated 2031, made-up dealers); the reader's answer is made up in the process (nothing leaves it).
The scratch is removed.

    python3 -B walk_s1106_app.py --live <the app folder> --shared <the shared folder> --files <folder holding the files to test> [--expect-red]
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
GREEN_BOTH = ("A0", "N1", "N2", "N3", "N4")

if "--inner" not in ARGS:
    work = tempfile.mkdtemp(prefix="s1106app_")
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
        if r.returncode not in (0, 1) or os.environ.get("S1106_WALK_DEBUG"):
            print(r.stderr[-3000:])
        bad = [l for l in r.stderr.splitlines() if re.search(r"S1091 (start settle failed|clear|triple)|S1101 (held|sweep|NOT mounted)|S1106 (recognise|estimate)", l)]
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


# ---- 1. the kind from the reading (rule 4) --------------------------------------------------------------------------------------------
e1 = mk("WALK YUVIKA SURG", None, None)
rd(e1, "estimate")
safe(getattr(ar, "_s1106_estimate", None), e1)
ck("K01 a clinic paper read as an estimate: doc_kind 'estimate' written by the system, its kind (Consumable) kept",
   lambda: row(e1)["doc_kind"] == "estimate" and row(e1)["kind"] == "Consumable", lambda: (row(e1)["doc_kind"], row(e1)["kind"]))
e2 = mk("WALK YUVIKA SURG", None, None, kind="Pharmacy", lane="pharmacy", status="captured")
rd(e2, "quotation")
safe(getattr(ar, "_s1106_estimate", None), e2)
ck("K02 a pharmacy paper read as an estimate or quotation: kind 'Estimate' (never 'Pharmacy'), doc_kind 'estimate'",
   lambda: row(e2)["kind"] == "Estimate" and row(e2)["doc_kind"] == "estimate", lambda: (row(e2)["kind"], row(e2)["doc_kind"]))
e3 = mk("WALK YUVIKA SURG", None, None)
rd(e3, "estimate")
person(e3)
safe(getattr(ar, "_s1106_estimate", None), e3)
ck("N1 a paper a person saved on the desk keeps what the person chose", lambda: (row(e3)["doc_kind"] or "") == "", lambda: row(e3)["doc_kind"])
e4 = mk("WALK YUVIKA SURG", "YS-1", 640, dk="bill")
rd(e4, "estimate")
safe(getattr(ar, "_s1106_estimate", None), e4)
ck("N2 a paper with its own kind (bill) is never re-kinded by the reading", lambda: row(e4)["doc_kind"] == "bill", lambda: row(e4)["doc_kind"])
e5 = mk("WALK BILL CO", "BC-1", 800)
rd(e5, "tax_invoice")
safe(getattr(ar, "_s1106_estimate", None), e5)
ck("N3 a paper read as a bill stays as it was", lambda: (row(e5)["doc_kind"] or "") == "", lambda: row(e5)["doc_kind"])

# ---- 2. a Marg dealer's summary recognised in every lane (rule 6) ----------------------------------------------------------------------
CALLS = {"pharmacy": 0}
RAW = {"is_summary": True, "dealer": "WALK DRUGDEAL BAREILLY", "period_from": "2031-02-01", "period_to": "2031-02-28", "as_on": None,
       "continued": False, "lines": [{"kind": "bill", "no": "RT-1", "date": "2031-02-03", "amount": 1557}], "total_bills": 1557,
       "closing": 1557, "opening": None, "handwritten": False}
PH = {"answer": "summary"}


def fake_read_bill(path, bid=None, db_path=None):
    r = db.execute("SELECT vendor, total_amount FROM bills WHERE id=?", (bid,)).fetchone()
    rd(bid, "other", {"vendor": r["vendor"], "total_amount": r["total_amount"]})
    return {"vendor": r["vendor"], "total_amount": r["total_amount"]}, []


def fake_read_pharmacy(path, bid=None, db_path=None):
    CALLS["pharmacy"] += 1
    if PH["answer"] == "summary":
        out = dict(cr.clean_summary(dict(RAW)), recognised=True)
    else:
        out = {"doc_kind": "bill", "vendor": "WALK DRUGDEAL", "bill_no": None, "total_amount": 1557, "items": []}
    rd(bid, out["doc_kind"], out)
    return out


def _no_network(*a, **k):
    raise RuntimeError("no network in the walk")


ar.CLAUDE._post = _no_network                                        # nothing ever leaves the process
ar.CLAUDE.read_summary = lambda path, bid=None, db_path=None: dict(cr.clean_summary(dict(RAW)))
ar.CLAUDE.check_scan = lambda *a, **k: None
ar._s618_lie = lambda *a, **k: None
ar.CLAUDE.read_bill = fake_read_bill
ar.CLAUDE.read_pharmacy = fake_read_pharmacy
ar.CLAUDE.available = lambda p: True
ar._s601_asked = lambda bid: True
s1 = mk("WALK DRUGDEAL", None, 1557)
res1 = safe(ar._s550_claude, s1, os.path.join(WORK, "uploads", "walk.pdf"))
ck("K03 a Marg dealer's month summary scanned on the Clinic lane moves BY ITSELF to the Pharmacy lane as a Summary",
   lambda: row(s1)["lane"] == "pharmacy" and row(s1)["kind"] == "Summary" and row(s1)["doc_kind"] == "summary" and row(s1)["status"] == "captured",
   lambda: dict(row(s1)))
ck("K04 ... audited by the server ('relane' + 'summary', recognised (S754)), and the reading returned is the summary's",
   lambda: db.execute("SELECT COUNT(*) FROM bill_audit WHERE bill_id=? AND who LIKE 'server (S1106%' AND action IN ('relane','summary')", (s1,)).fetchone()[0] == 2
   and isinstance(res1, tuple) and db.execute("SELECT doc_kind FROM claude_reading WHERE bill_id=?", (s1,)).fetchone()[0] == "summary",
   lambda: res1)
PH["answer"] = "bill"
s2 = mk("WALK DRUGDEAL", None, 900)
safe(ar._s550_claude, s2, "x")
ck("K05 the recogniser says 'a bill': the paper stays on its lane and its first reading is put back exactly",
   lambda: row(s2)["lane"] == "clinic" and json.loads(db.execute("SELECT data FROM claude_reading WHERE bill_id=?", (s2,)).fetchone()[0]).get("total_amount") == 900
   and db.execute("SELECT doc_kind FROM claude_reading WHERE bill_id=?", (s2,)).fetchone()[0] == "other", lambda: dict(row(s2)))
PH["answer"] = "summary"
c0 = CALLS["pharmacy"]
s3 = mk("WALK CLINIC SUPPLIER", None, 500)
safe(ar._s550_claude, s3, "x")
s4 = mk("WALK DRUGDEAL", "INV-77", 500)
safe(ar._s550_claude, s4, "x")
ck("K06 a clinic supplier's paper, and a Marg dealer's paper with a bill number: no second reading, nothing moves",
   lambda: CALLS["pharmacy"] == c0 and row(s3)["lane"] == "clinic" and row(s4)["lane"] == "clinic", lambda: (CALLS, row(s3)["lane"], row(s4)["lane"]))
s5 = mk("WALK DRUGDEAL", None, 700)
person(s5, "relane", "Walk Shavez")
safe(ar._s550_claude, s5, "x")
ck("K07 a paper a person has placed is never moved by the recogniser", lambda: row(s5)["lane"] == "clinic", lambda: row(s5)["lane"])
db.execute("INSERT OR REPLACE INTO settings(key, value) VALUES('read.summary_every_lane', 'off')")
db.commit()
s6 = mk("WALK DRUGDEAL", None, 710)
safe(ar._s550_claude, s6, "x")
ck("K08 the way back: read.summary_every_lane = off -- nothing moves", lambda: row(s6)["lane"] == "clinic", lambda: row(s6)["lane"])
db.execute("DELETE FROM settings WHERE key='read.summary_every_lane'")
db.commit()
s7 = mk("WALK KEDARNATH PHARMACEUTICAL", None, 300, lane="lab_purchase", kind="Lab", status="captured")
safe(ar._s550_claude, s7, "x")
ck("K09 the NK Pathology lane is left alone (its suppliers are chosen by a person)", lambda: row(s7)["lane"] == "lab_purchase",
   lambda: dict(row(s7)))
c1 = CALLS["pharmacy"]
safe(ar._s550_claude, s2, "x")
ck("K10 the recogniser's 'no' is recorded: reading the same paper again never asks it twice", lambda: CALLS["pharmacy"] == c1 and row(s2)["lane"] == "clinic",
   lambda: (CALLS, c1))
s8 = mk("WALK DRUGDEAL", None, 640)
person(s8, "s441_answer", "Walk Reception")
safe(ar._s550_claude, s8, "x")
ck("K11 reception's 'stay' (an S441 lane answer) is a person's decision: never moved", lambda: row(s8)["lane"] == "clinic", lambda: row(s8)["lane"])
mk("WALK KEDARNATH PHARMACEUTICAL", "KN-1", 999, status="approved")
s9 = mk("WALK KEDARNATH PHARMACEUTICAL", None, 820)
c2 = CALLS["pharmacy"]
safe(ar._s550_claude, s9, "x")
ck("K12 a Marg dealer the owner already accepts on the clinic lane: no second reading, never moved",
   lambda: row(s9)["lane"] == "clinic" and CALLS["pharmacy"] == c2, lambda: (row(s9)["lane"], CALLS))
s10 = mk("WALK DRUGDEAL", None, 660, subgroup="personal")
safe(ar._s550_claude, s10, "x")
ck("K13 a paper in a personal section is never sent to the recogniser", lambda: row(s10)["lane"] == "clinic" and CALLS["pharmacy"] == c2,
   lambda: (row(s10)["lane"], CALLS))
e6 = mk("WALK YUVIKA SURG", None, None, status="approved")
rd(e6, "estimate")
safe(getattr(ar, "_s1106_estimate", None), e6)
ck("N6 an ACCEPTED paper is never re-kinded by a reading", lambda: (row(e6)["doc_kind"] or "") == "", lambda: row(e6)["doc_kind"])

# ---- 3. the desk (rule 4, rule 5) ---------------------------------------------------------------------------------------------------------
ch = mk("WALK GLOVE CO", None, None, dk="challan", challan_state="awaiting")
es = mk("WALK GLOVE CO", None, None)
rd(es, "estimate", {"vendor": "WALK GLOVE CO"})
bl = mk("WALK GLOVE CO", "GC-9", 1200)
rd(bl, "tax_invoice", {"vendor": "WALK GLOVE CO", "bill_no": "GC-9", "total_amount": 1200, "items": [{"name": "gloves"}]})
nr = mk("WALK DRUGDEAL", None, 1557)
rd(nr, "other", {"vendor": "WALK DRUGDEAL", "total_amount": 1557})
nx = mk("WALK DRUGDEAL", None, 900, subgroup="xray")
rd(nx, "other", {"vendor": "WALK DRUGDEAL", "total_amount": 900})
ns = mk("WALK CORNER SHOP", None, 120)
rd(ns, "other", {"vendor": "WALK CORNER SHOP", "total_amount": 120})
USER = {"role": "owner", "display_name": "Walk Owner", "username": "walkowner", "id": 1}
LJ, PJ = {}, {}
with ar.app.test_request_context("/desk"):
    g.user = USER
    L = safe(SD.list_json, db, True) or {"papers": []}
    byid = {p["id"]: p for p in L["papers"]}
    order = [p["id"] for p in L["papers"]]
    for i in (es, bl, nr, nx, ns):
        PJ[i] = safe(SD.paper_json, db, SD._row(db, i), True) or {}
    PAGE = safe(SD.desk_page) or ""
    LJ = L
ck("D01 the list: an estimate reads 'estimate slip — not a bill', never 'a bill — this supplier has open challans'",
   lambda: byid[es]["hint"] == "estimate slip — not a bill" and "covers" not in byid[es]["why"], lambda: byid.get(es))
ck("N4 the list: a real bill of a supplier with open challans still reads 'a bill — this supplier has open challans'",
   lambda: byid[bl]["hint"] == "a bill — this supplier has open challans", lambda: byid.get(bl))
ck("D02 the list: a paper not read reads 'not read — look at the paper' and comes first; the estimate before the rest",
   lambda: byid[nr]["hint"] == "not read — look at the paper" and order.index(nr) < order.index(es) < order.index(bl), lambda: (order, byid.get(nr)))
ck("D03 the estimate's card: no covers box (no challans offered)", lambda: PJ[es]["covers"] == [] and PJ[bl]["covers"] != [],
   lambda: (PJ[es].get("covers"), PJ[bl].get("covers")))
ck("D04 the card of a paper not read: flagged not read, no suggestion, no suggested place",
   lambda: PJ[nr]["flags"].get("notread") is True and PJ[nr]["hints"] == [] and not (PJ[nr].get("dest_line") or "").startswith("Suggested"),
   lambda: (PJ[nr].get("flags"), PJ[nr].get("hints"), PJ[nr].get("dest")))
ck("D08 a paper not read carries no hint line (here: the X-ray size hint)", lambda: PJ[nx]["flags"].get("notread") and PJ[nx]["hints"] == [],
   lambda: (PJ[nx].get("flags"), PJ[nx].get("hints")))
ck("D09 a slip with only a clinic supplier's name and an amount is read, not 'not read' (its suggestions kept)",
   lambda: not PJ[ns]["flags"].get("notread") and byid.get(ns, {}).get("hint") != "not read — look at the paper", lambda: (PJ[ns].get("flags"), byid.get(ns)))
ck("D05 a read bill's card is not flagged not read", lambda: not PJ[bl]["flags"].get("notread"), lambda: PJ[bl].get("flags"))
with ar.app.test_request_context("/desk/api/save", method="POST"):
    g.user = USER
    r1 = safe(SD.save, db, nr, {"id": nr, "dest": "pharmacy_summary", "kind": "dealer_summary", "vendor": "WALK DRUGDEAL", "total_amount": "1557"})
    db.commit()
ck("D06 the fallback door: the paper goes to the Pharmacy lane as a Summary (never a Pharmacy bill), audited, read again",
   lambda: row(nr)["lane"] == "pharmacy" and row(nr)["kind"] == "Summary" and row(nr)["doc_kind"] == "summary" and row(nr)["status"] == "captured"
   and "summary" in (r1 or {}).get("message", "") and db.execute("SELECT 1 FROM bill_audit WHERE bill_id=? AND action='summary' AND detail LIKE '%S1106%'", (nr,)).fetchone(),
   lambda: (dict(row(nr)), r1))
o2 = mk("WALK OTHER CO", "OC-1", 250)
with ar.app.test_request_context("/desk/api/save", method="POST"):
    g.user = USER
    r2 = safe(SD.save, db, o2, {"id": o2, "dest": "others", "kind": "dealer_summary", "vendor": "WALK OTHER CO", "bill_no": "OC-1", "total_amount": "250"})
    db.commit()
ck("D07 a stray 'dealer summary' kind with another place is ignored, the Save goes through as before",
   lambda: r2 is not None and row(o2)["subgroup"] == "others" and (row(o2)["doc_kind"] or "") in ("", "bill"), lambda: (r2, dict(row(o2))))

# ---- 4. the lane question only for a bill (A-D219) -------------------------------------------------------------------------------------
NOW = datetime.datetime.now() + datetime.timedelta(hours=2)
lq1 = mk("WALK SHIVAZFORM FORMULATIONS", "KP-1", 450)
lq2 = mk("WALK SHIVAZFORM FORMULATIONS", None, 4500, dk=None)
rd(lq2, "summary", {"is_summary": True})
S.run_pass(db, only=lq1, now=NOW)
S.run_pass(db, only=lq2, now=NOW)
lq = lambda i: db.execute("SELECT 1 FROM scan_question WHERE bill_id=? AND kind='lane'", (i,)).fetchone()
ck("N5 a BILL of a Marg dealer on the clinic lane is still asked 'pharmacy / stay'", lambda: lq(lq1) is not None)
ck("L01 a STATEMENT of a Marg dealer on the clinic lane is never asked (it moves)", lambda: lq(lq2) is None)

# ---- 5. the papers already read: check / apply / undo -------------------------------------------------------------------------------
h1 = mk("WALK YUVIKA SURG", None, None, kind="Pharmacy", lane="pharmacy", status="captured")
rd(h1, "estimate")
h2 = mk("WALK DRUGDEAL", None, 1880)
rd(h2, "other", {"vendor": "WALK DRUGDEAL", "total_amount": 1880})
snapc = [tuple(row(i)) for i in (h1, h2)]
hc = safe(getattr(ar, "s1106_heal", None), apply=False) or {}
ck("H01 check: the estimates and the summaries to read again are listed, nothing written",
   lambda: row(h1)["stamp_no"] in hc["estimates"] and row(h2)["stamp_no"] in hc["summaries"] and [tuple(row(i)) for i in (h1, h2)] == snapc, lambda: hc)
ha = safe(getattr(ar, "s1106_heal", None), apply=True) or {}
ck("H02 apply: the estimate marked; the summary read again and moved by the recogniser",
   lambda: row(h1)["kind"] == "Estimate" and row(h2)["lane"] == "pharmacy" and row(h2)["kind"] == "Summary" and row(h2)["stamp_no"] in ha["moved"],
   lambda: (ha, dict(row(h1)), dict(row(h2))))
hb = safe(getattr(ar, "s1106_heal", None), apply=False) or {}
ck("H03 a second check finds nothing more", lambda: not hb["estimates"] and not hb["summaries"], lambda: hb)
nu = safe(getattr(ar, "s1106_undo", None))
ck("H04 undo: every estimate mark and every move put back as it was",
   lambda: row(h1)["kind"] == "Pharmacy" and (row(h1)["doc_kind"] or "") == "" and row(h2)["lane"] == "clinic" and row(h2)["kind"] == "Consumable"
   and row(s1)["lane"] == "clinic" and row(e2)["kind"] == "Pharmacy", lambda: (nu, dict(row(h1)), dict(row(h2))))

# ---- 6. the desk page in a browser (jsdom) ---------------------------------------------------------------------------------------------
if NODE_MODS and shutil.which("node") and os.path.isdir(os.path.join(NODE_MODS, "jsdom")) and PAGE:
    PJ2 = {str(k): v for k, v in PJ.items()}
    js = r"""
const {JSDOM} = require(process.argv[2] + '/jsdom');
const fs = require('fs');
const html = fs.readFileSync(process.argv[3], 'utf8');
const data = JSON.parse(fs.readFileSync(process.argv[4], 'utf8'));
const out = {posted: null};
const dom = new JSDOM(html, {runScripts: 'dangerously', url: 'http://walk.invalid/scanapp/desk', beforeParse(w) {
  w.fetch = function(u, o) {
    if (o && o.method === 'POST') { out.posted = JSON.parse(o.body); return Promise.resolve({ok: true, status: 200, json: () => Promise.resolve({ok: false, error: 'walk'})}); }
    let body = {ok: true, papers: [], total: 0};
    const m = String(u).match(/\/paper\/(\d+)/);
    if (m) { body = data.papers[m[1]]; } else if (/\/api\/list/.test(u)) { body = data.list; } else if (/suppliers/.test(u)) { body = {ok: true, list: []}; }
    return Promise.resolve({ok: true, status: 200, json: () => Promise.resolve(body)});
  };
  w.confirm = () => true; w.scrollTo = () => {};
}});
const w = dom.window, d = w.document;
const wait = (ms) => new Promise(r => setTimeout(r, ms));
(async () => {
  await wait(300);
  const open = async (id) => { const b = d.querySelector('[data-id="' + id + '"]'); if (b) { b.click(); } await wait(300); };
  await open(data.nr);
  out.nr_flag = (d.getElementById('flags') || {}).textContent || '';
  out.nr_door = !!d.querySelector('#groups [data-d="pharmacy_summary"]');
  out.nr_kind = !!d.querySelector('#kinds [data-k="dealer_summary"]');
  const door = d.querySelector('#groups [data-d="pharmacy_summary"]'); if (door) { door.click(); await wait(100); }
  const k = d.querySelector('#kinds [data-k="dealer_summary"]'); out.kind_on = !!(k && /\bon\b/.test(k.className));
  const sv = d.getElementById('save'); if (sv) { sv.disabled = false; sv.click(); await wait(200); }
  await open(data.bl);
  out.bl_door = !!d.querySelector('#groups [data-d="pharmacy_summary"]');
  out.bl_kind = !!d.querySelector('#kinds [data-k="dealer_summary"]');
  out.bl_flag = (d.getElementById('flags') || {}).textContent || '';
  process.stdout.write(JSON.stringify(out));
  process.exit(0);
})();
"""
    jp, hp, dp = os.path.join(WORK, "w.js"), os.path.join(WORK, "page.html"), os.path.join(WORK, "data.json")
    open(jp, "w").write(js)
    open(hp, "w").write(PAGE if isinstance(PAGE, str) else PAGE.get_data(as_text=True))
    json.dump({"list": LJ, "papers": PJ2, "nr": nr, "bl": bl}, open(dp, "w"))
    pr = subprocess.run(["node", jp, NODE_MODS, hp, dp], capture_output=True, text=True, timeout=60)
    try:
        JS = json.loads(pr.stdout or "{}")
    except ValueError:
        JS = {"err": (pr.stdout + pr.stderr)[-400:]}
    ck("J01 the desk in a browser: a paper not read shows 'Not read — look at the paper', the door and the dealer-summary kind",
       lambda: "Not read — look at the paper" in JS["nr_flag"] and JS["nr_door"] and JS["nr_kind"], lambda: JS)
    ck("J02 ... the door chosen marks the dealer-summary kind too, and the Save sends dest pharmacy_summary",
       lambda: JS["kind_on"] and JS["posted"] and JS["posted"]["dest"] == "pharmacy_summary", lambda: JS)
    ck("J03 a read bill: no door, no dealer-summary kind, no not-read flag",
       lambda: not JS["bl_door"] and not JS["bl_kind"] and "Not read" not in JS["bl_flag"], lambda: JS)
else:
    print("  (no node / jsdom here: the browser checks J01-J03 are not run)")

reds = [k for k, v in RES.items() if not v]
if EXPECT_RED:
    must = [k for k in RES if k not in GREEN_BOTH]
    red_must = [k for k in must if not RES[k]]
    both_bad = [k for k in GREEN_BOTH if k in RES and not RES[k]]
    if len(red_must) >= 13 and not both_bad:
        print("CONTROL: %d went red as they must" % len(red_must))
        sys.exit(0)
    print("CONTROL FAILED: red %s, green-both red %s" % (red_must, both_bad))
    sys.exit(1)
print("WALK: %d green, %d red" % (len(RES) - len(reds), len(reds)))
sys.exit(0 if not reds else 1)

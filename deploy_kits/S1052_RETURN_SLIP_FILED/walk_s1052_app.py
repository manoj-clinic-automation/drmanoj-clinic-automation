#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1052_app.py -- S1052_RETURN_SLIP_FILED on the REAL scan app: the app folder copied into a scratch folder with the given asset_register.py
and claude_reader.py (TO -- or the live files for the control), on a fresh database the app makes itself. Made-up rows only (dated 2031); the
reader's answer is made up in the process (nothing leaves it). The scratch is removed.

    python3 -B walk_s1052_app.py --live <the app folder> --shared <the shared folder> --files <folder holding the files to test> [--expect-red]
"""
import io, json, os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


LIVE, FILES = opt("--live", "/root/assetapp"), opt("--files")
EXPECT_RED = "--expect-red" in ARGS
KIT_FILES = ("asset_register.py", "claude_reader.py")
PARTS = ("clinic_papers", "sorting_desk", "asset_machine", "stationery", "batteries", "xray_costs", "procroom")
GREEN_BOTH = ("A0", "R0", "P2c", "P3", "P4", "P5", "P6", "P7", "P9")   # the app loads; a bill, a statement, a credit note, an ordinary edit, a dealer's link,
#                                                                      a clinic-lane paper and a person's way back: as before (nothing marks them)

if "--inner" not in ARGS:
    work = tempfile.mkdtemp(prefix="s1052app_")
    try:
        app = os.path.join(work, "app")
        os.makedirs(app)
        for f in os.listdir(LIVE):
            p = os.path.join(LIVE, f)
            if os.path.isfile(p) and re.fullmatch(r"[A-Za-z0-9_]+\.(py|js|json)", f):
                shutil.copy(p, os.path.join(app, f))
        for f in KIT_FILES:
            p = os.path.join(FILES, f)
            if os.path.isfile(p):
                shutil.copy(p, os.path.join(app, f))
        SHARED = opt("--shared")
        if SHARED:
            shutil.copytree(SHARED, os.path.join(work, "shared"), ignore=shutil.ignore_patterns("*.pyc", "__pycache__"))
        for d in ("uploads", "key"):
            os.makedirs(os.path.join(work, d))
        open(os.path.join(work, "key", "anthropic.key"), "w").write("made-up-walk-key\n")
        fin, spn = os.path.join(work, "finance.db"), os.path.join(work, "spine.db")
        for p_ in (fin, spn):
            sqlite3.connect(p_).close()
        env = dict(os.environ, ASSETS_DB=os.path.join(work, "assets.db"), ASSETS_UPLOADS=os.path.join(work, "uploads"),
                   SHARED_LIB_DIR=os.path.join(work, "shared" if SHARED else "noshared"),
                   SCANAPP_ANTHROPIC_KEY_FILE=os.path.join(work, "key", "anthropic.key"),
                   SCANAPP_ANTHROPIC_URL="https://made-up.invalid/v1", CLINIC_PORTAL_DIR=os.path.join(work, "noportal"),
                   FINANCE_LOCAL_URL="http://127.0.0.1:9", FINANCE_DB_FOR_SCANS=fin, SPINE_DB_FOR_SCANS=spn,
                   READER_WATCH_STATE=os.path.join(work, "rw_state.json"), READER_WATCH_STUB=os.path.join(work, "rw_sent.jsonl"),
                   READER_WATCH_ALL_OFF=os.path.join(work, "_off", "ALL_OFF"))
        for k in ("SARVAM_API_KEY", "ANTHROPIC_API_KEY"):
            env.pop(k, None)
        env["S1052_FINANCE"] = opt("--finance", "") or ""
        r = subprocess.run([sys.executable, "-B", os.path.abspath(__file__), "--inner", app, work] + ARGS, env=env, cwd=work,
                           capture_output=True, text=True, timeout=600)
        sys.stdout.write(r.stdout)
        for l in r.stderr.splitlines():
            if "NOT mounted" in l or "S973" in l or "S1052" in l or "NOT installed" in l:
                print("  stderr: " + l[:200])
        if r.returncode not in (0, 1) or os.environ.get("S973_WALK_DEBUG"):
            print(r.stderr[-3000:])
        sys.exit(r.returncode)
    finally:
        shutil.rmtree(work, ignore_errors=True)

# ------------------------------------------------------------------------------------------------ inside the scratch process
APPD = ARGS[ARGS.index("--inner") + 1]
WORK = ARGS[ARGS.index("--inner") + 2]
_me = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") not in (_me, os.path.abspath("."))]   # never the kit's own copies (F-1415)
sys.path.insert(0, APPD)
RES = {}


def ck(name, fn, detail=None):
    try:
        ok = bool(fn())
        d = "" if ok or detail is None else detail()
    except Exception as e:                                           # noqa: BLE001
        ok, d = False, repr(e)
    RES[name.split(" ")[0]] = ok
    print(("GREEN " if ok else "RED   ") + name + ((" -- " + str(d)[:400]) if (d and not ok) else ""))


import asset_register as ar                                          # noqa: E402

mods = {m: sys.modules.get(m) for m in PARTS}
ck("A0 the real app loads with its seven parts mounted", lambda: all(mods.values()), lambda: [m for m, x in mods.items() if x is None])
cr = sys.modules.get("claude_reader") or __import__("claude_reader")
cp = mods["clinic_papers"]
dbp = os.environ["ASSETS_DB"]
db = sqlite3.connect(dbp, timeout=20)
db.row_factory = sqlite3.Row
db.execute("INSERT INTO users(username, display_name, role, password_hash, active) VALUES('walk_own_s1052','Walk owner','owner','x',1)")
db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('desk.floor','2031-01-01')")
db.execute("CREATE TABLE IF NOT EXISTS claude_reading(bill_id INTEGER PRIMARY KEY, at TEXT, model TEXT, ok INTEGER NOT NULL DEFAULT 0, doc_kind TEXT, data TEXT, error TEXT)")
db.commit()
epoch = (db.execute("SELECT value FROM settings WHERE key='auth_epoch'").fetchone() or [""])[0]
own = ar.app.test_client()
with own.session_transaction() as ss:
    ss["uid"] = db.execute("SELECT id FROM users WHERE username='walk_own_s1052'").fetchone()[0]
    ss["epoch"] = epoch
N = [0]
D = "Walk Dealer1052"


def mk(no, amt=None, lane="pharmacy", kind="Pharmacy", status="captured", dk=None, sub=None, vendor=None):
    N[0] += 1
    f = os.path.join(os.environ["ASSETS_UPLOADS"], "walk1052_%d.pdf" % N[0])
    open(f, "wb").write(b"%PDF-1.4 made-up walk paper\n")
    cur = db.execute("INSERT INTO bills(kind, vendor, bill_no, bill_date, total_amount, status, lane, subgroup, doc_kind, created_at, stamp_no, source_stored) "
                     "VALUES(?,?,?,?,?,?,?,?,?,?,?,?)", (kind, vendor, no, None, amt, status, lane, sub, dk, "2031-03-12 06:00:00",
                                                         "B-%04d" % (10520 + N[0]), "walk1052_%d.pdf" % N[0]))
    db.commit()
    return cur.lastrowid, f


def row(i):
    return db.execute("SELECT * FROM bills WHERE id=?", (i,)).fetchone()


def items(i):
    return [tuple(r) for r in db.execute("SELECT item_name, quantity, batch FROM bill_items WHERE bill_id=? ORDER BY id", (i,))]


SENT = []
ANSWER = [None]


def fake_post(body, key):
    try:
        SENT.append("".join(c.get("text", "") for m in body.get("messages") or [] for c in m.get("content") or [] if isinstance(c, dict)))
    except Exception:                                                # noqa: BLE001
        SENT.append("")
    return 200, {"content": [{"type": "text", "text": json.dumps(ANSWER[0])}], "stop_reason": "end_turn"}, ""


cr._post_before_s783 = fake_post
cr._block = lambda path: ({"type": "text", "text": "made-up page"}, None)
SV = {"doc_kind": "stock_voucher", "is_summary": False, "voucher_type": "ISSUE", "vendor": "SANJEEVNI MEDICOS", "bill_no": "L 000045",
      "bill_date": "2031-03-12", "total_amount": 840,
      "items": [{"name": "KNEE IMMOBILIZER L UNISON", "qty": 1, "batch": "K1"}, {"name": "WALKTAB 10", "qty": "2:5", "batch": "W9"}]}
CNA = {"doc_kind": "credit_note", "is_summary": False, "vendor": D, "bill_no": "CN-973", "bill_date": "2031-03-12", "total_amount": 500,
       "against_no": "WD-803", "items": [{"name": "WALKITEM", "qty": 1, "rate": 500, "amount": 500}]}
BILL = {"doc_kind": "tax_invoice", "is_summary": False, "vendor": D, "bill_no": "WD-900", "bill_date": "2031-03-10", "total_amount": 1410,
        "items": [{"name": "WALKITEM", "qty": 2, "rate": 705, "amount": 1410}]}
STMT = {"is_summary": True, "dealer": D, "period_from": "2031-02-01", "period_to": "2031-02-28", "as_on": None, "continued": False,
        "lines": [{"kind": "bill", "no": "WD-1", "date": "2031-02-03", "amount": 100}], "total_bills": 100, "closing": 100, "opening": None, "handwritten": False}
SANJ = "SELECT id FROM bills WHERE kind='Pharmacy' AND status='captured'"    # scan_register.py's / purchase_app._s452_scan_rows' own selection


def intake(answer, **kw):
    i, f = mk(kw.pop("no", None), **kw)
    ANSWER[0] = answer
    ar._bg_extract(i, f)
    return i


def link_post(no, answer, vendor=None):
    """reception's / Amir's scan link: POST /intake/submit with lane=pharmacy and the number (no reading thread: the walk reads it next)."""
    before = ar._reader_on
    ar._reader_on = lambda: False
    try:
        data = {"lane": "pharmacy", "bill_no": no, "bill": (io.BytesIO(b"%PDF-1.4 made-up link scan " + no.encode()), "v.pdf")}
        if vendor:
            data["vendor"] = vendor
        r = own.post("/intake/submit", data=data, content_type="multipart/form-data")
    finally:
        ar._reader_on = before
    i = db.execute("SELECT MAX(id) FROM bills").fetchone()[0]
    marked = row(i)["kind"]
    ANSWER[0] = answer
    ar._bg_extract(i, os.path.join(os.environ["ASSETS_UPLOADS"], row(i)["source_stored"]))
    return r.status_code, i, marked



SLIP = {"doc_kind": "stock_voucher", "is_summary": False, "voucher_type": "RETURN", "vendor": None, "bill_no": "R-0012", "bill_date": "2031-03-12",
        "total_amount": None, "items": [{"name": "WALKMED H 40", "qty": 3, "batch": "W31", "expiry": "9/33"}]}
SV = {"doc_kind": "stock_voucher", "is_summary": False, "voucher_type": "ISSUE", "vendor": "SANJEEVNI MEDICOS", "bill_no": "L 000045",
      "bill_date": "2031-03-12", "total_amount": 840, "items": [{"name": "KNEE IMMOBILIZER L UNISON", "qty": 1, "batch": "K1"}]}
BILL = {"doc_kind": "tax_invoice", "is_summary": False, "vendor": D, "bill_no": "WD-900", "bill_date": "2031-03-10", "total_amount": 1410,
        "items": [{"name": "WALKITEM", "qty": 2, "rate": 705, "amount": 1410}]}
SANJ = "SELECT id FROM bills WHERE kind='Pharmacy' AND status='captured'"    # scan_register.asset_scans' own selection


def intake(answer, **kw):
    i, f = mk(kw.pop("no", None), **kw)
    ANSWER[0] = answer
    ar._bg_extract(i, f)
    return i


def unmarked(no, answer, vendor=None):
    """a slip scanned BEFORE this kit: read (the reading kept), the row left 'Pharmacy' as the live R-0001 is."""
    i, _ = mk(no, vendor=vendor)
    db.execute("INSERT OR REPLACE INTO claude_reading(bill_id, at, model, ok, doc_kind, data) VALUES(?,?,?,1,?,?)",
               (i, "2031-03-12 07:00", "walk", "stock_voucher", json.dumps(answer)))
    db.commit()
    return i


def s1052_audit(i):
    return db.execute("SELECT who FROM bill_audit WHERE bill_id=? AND action='kind' AND who LIKE 'server (S973%' AND who LIKE '%S1052%'", (i,)).fetchone()


c0 = cr.clean_pharmacy(dict(SLIP, bill_no="R 12")) or {}
ck("R0 the reader keeps a return slip as one: stock voucher RETURN, R-0012, no seller, no amount (S1017, unchanged)",
   lambda: c0.get("doc_kind") == "stock_voucher" and c0.get("voucher_type") == "RETURN" and c0.get("bill_no") == "R-0012"
   and c0.get("vendor") is None and c0.get("total_amount") is None, lambda: c0)
ck("P0 the kit is in the app (KIT_S1052) and the start ran its heal", lambda: getattr(ar, "KIT_S1052", "") == "S1052_RETURN_SLIP_FILED")

p1 = intake(SLIP)
r1 = row(p1)
ck("P1 a signed return slip scanned on the pharmacy lane: kind 'Stock voucher', R-0012, no seller, no amount, its line kept -- off Sanjeevni's bill selection",
   lambda: r1["kind"] == "Stock voucher" and r1["doc_kind"] == "stock_voucher" and r1["bill_no"] == "R-0012" and not r1["vendor"]
   and r1["total_amount"] is None and r1["status"] == "captured" and len(items(p1)) == 1 and p1 not in [x[0] for x in db.execute(SANJ)]
   and s1052_audit(p1) is not None, lambda: (dict(r1), items(p1)))

p2 = unmarked("R-0001", dict(SLIP, bill_no="R-0001"))
n2 = ar._s973_heal(who="server (S973 start)")
ck("P2 a slip scanned before the kit (read, still 'Pharmacy' -- the live R-0001) is filed by the start's heal",
   lambda: row(p2)["kind"] == "Stock voucher" and row(p2)["bill_no"] == "R-0001" and s1052_audit(p2) is not None
   and (s1052_audit(p2)[0] == "server (S973 start; S1052 slip)"), lambda: (n2, dict(row(p2))))
p7m = unmarked("L000058", dict(SV, bill_no="L000058"))
ar._s973_heal(who="server (S973 start)")
ck("P2c a Marg voucher filed by the same start call carries S973's own label, never S1052's (the undo touches only the slips)",
   lambda: row(p7m)["kind"] == "Stock voucher" and s1052_audit(p7m) is None
   and db.execute("SELECT 1 FROM bill_audit WHERE bill_id=? AND who='server (S973 start)'", (p7m,)).fetchone() is not None, lambda: dict(row(p7m)))
ck("P2b the kit's start heal is the block's last act (the module runs it at import)",
   lambda: '_s973_heal(who="server (S973 start)")' in open(os.path.join(APPD, "asset_register.py")).read().split("S1052_RETURN_SLIP_FILED")[-1])

p8 = unmarked("R-0013", dict(SLIP, bill_no="R-0013"))
own.post("/desk/api/save", json={})
ck("P8 ... and by the heal after any POST", lambda: row(p8)["kind"] == "Stock voucher", lambda: dict(row(p8)))

p3a = unmarked(None, dict(SLIP, bill_no="R-0000"))
p3b = unmarked("WD-77", dict(SLIP, bill_no="WD-77"))
p3c = unmarked("R-0014", dict(SLIP, bill_no="R-0014", voucher_type="ISSUE"))
ar._s973_heal()
ck("P3 no R-number (R-0000, WD-77) or not a RETURN: never filed by this kit",
   lambda: all(row(x)["kind"] == "Pharmacy" for x in (p3a, p3b, p3c)), lambda: [dict(row(x)) for x in (p3a, p3b, p3c)])

p4 = unmarked("R-0015", dict(SLIP, bill_no="R-0015"), vendor=D)
ar._s973_heal()
ck("P4 a paper with a seller on its row (a person typed one) is left as it is", lambda: row(p4)["kind"] == "Pharmacy", lambda: dict(row(p4)))

p5 = intake(dict(SLIP, bill_no="R-0016"))
db.execute("INSERT INTO bill_audit(bill_id, at, who, action, detail) VALUES(?,?,?,?,?)", (p5, "2031-03-12 08:00", "walk", "relane", "{}"))
db.execute("UPDATE bills SET kind='Pharmacy' WHERE id=?", (p5,))
db.commit()
own.post("/desk/api/save", json={})
ar._s973_heal()
ck("P5 a person's way back after the mark stands: the slip stays 'Pharmacy'", lambda: row(p5)["kind"] == "Pharmacy", lambda: dict(row(p5)))

db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('read.stock_voucher','off')")
db.commit()
p6 = intake(dict(SLIP, bill_no="R-0017"))
ar._s973_heal()
db.execute("DELETE FROM settings WHERE key='read.stock_voucher'")
db.commit()
ck("P6 with read.stock_voucher off nothing is filed (the reading is kept)",
   lambda: row(p6)["kind"] == "Pharmacy" and db.execute("SELECT doc_kind FROM claude_reading WHERE bill_id=?", (p6,)).fetchone()[0] == "stock_voucher",
   lambda: dict(row(p6)))

p7a = intake(SV)
p7b = intake(BILL)
ck("P7 a Marg stock voucher is still filed 'Stock voucher' (L000045); a dealer's bill stays 'Pharmacy' with its seller",
   lambda: row(p7a)["kind"] == "Stock voucher" and row(p7a)["bill_no"] == "L000045" and row(p7b)["kind"] == "Pharmacy" and row(p7b)["vendor"] == D,
   lambda: (dict(row(p7a)), dict(row(p7b))))

FIN = os.environ.get("S1052_FINANCE") or ""
got = None
if FIN:
    sys.path.insert(0, FIN)
    try:
        import purchase_return as PR
        got = PR.slip_scans(dbp)
    except Exception as e:                                           # noqa: BLE001
        got = repr(e)
ck("P9 Sanjeevni's returns desk still finds the slips ('Stock voucher' and 'Pharmacy' alike): R-0012, R-0001, R-0013",
   lambda: isinstance(got, list) and {"R-0012", "R-0001", "R-0013"} <= {x["rno"] for x in got}, lambda: got)

red = [k for k, v in RES.items() if not v]
if EXPECT_RED:
    must = [k for k in RES if k not in GREEN_BOTH]
    stayed = [k for k in must if RES[k]]
    bad = [k for k in GREEN_BOTH if k in RES and not RES[k]]
    print("CONTROL: %d of %d went red as they must%s%s" % (len(must) - len(stayed), len(must),
          (" -- STAYED GREEN: " + ", ".join(stayed)) if stayed else "", (" -- BROKE: " + ", ".join(bad)) if bad else ""))
    sys.exit(0 if not stayed and not bad else 1)
print("WALK: %d green, %d red%s" % (len(RES) - len(red), len(red), (" -- " + ", ".join(red)) if red else ""))
sys.exit(0 if not red else 1)

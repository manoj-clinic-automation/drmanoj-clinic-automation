#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1406.py -- kit S1406 on the REAL scan app: the live app folder copied into a scratch folder, a fresh database the app makes
itself, made-up papers (no patient). Every page and post is driven through the app; the reader is a stub. Nothing leaves the process.

    python3 -B walk_s1406.py --live <the app folder> --shared <the shared folder> [--files <folder with procroom.py>] --mode kit|control
      kit = every check green . control = the live procroom.py (00a87376): the S1406 checks red
The verdict is the LAST line: 'FAILS <n> WALK <green>/<all>'.
"""
import os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


LIVE, MODE, FILES = opt("--live", "/root/assetapp"), opt("--mode", "kit"), opt("--files")

if FILES and "--inner" not in ARGS:
    FILES = os.path.abspath(FILES)
    ARGS[ARGS.index("--files") + 1] = FILES
if "--inner" not in ARGS:
    work = tempfile.mkdtemp(prefix="s1406app_")
    try:
        app = os.path.join(work, "app")
        os.makedirs(app)
        for f in os.listdir(LIVE):
            p = os.path.join(LIVE, f)
            if os.path.isfile(p) and re.fullmatch(r"[A-Za-z0-9_]+\.(py|js|json)", f):
                shutil.copy(p, os.path.join(app, f))
        if FILES:
            shutil.copy(os.path.join(FILES, "procroom.py"), os.path.join(app, "procroom.py"))
        SHARED = opt("--shared")
        if SHARED:
            shutil.copytree(SHARED, os.path.join(work, "shared"), ignore=shutil.ignore_patterns("*.pyc", "__pycache__"))
        for d in ("uploads", "key", "fin"):
            os.makedirs(os.path.join(work, d))
        open(os.path.join(work, "key", "anthropic.key"), "w").write("made-up-walk-key\n")
        env = dict(os.environ, ASSETS_DB=os.path.join(work, "assets.db"), ASSETS_UPLOADS=os.path.join(work, "uploads"),
                   SHARED_LIB_DIR=os.path.join(work, "shared" if SHARED else "noshared"),
                   SCANAPP_ANTHROPIC_KEY_FILE=os.path.join(work, "key", "anthropic.key"),
                   SCANAPP_ANTHROPIC_URL="https://made-up.invalid/v1", CLINIC_PORTAL_DIR=os.path.join(work, "noportal"),
                   FINANCE_LOCAL_URL="http://127.0.0.1:9", FINANCE_RENEWALS_STATE=os.path.join(work, "fin", "renewals_state.json"),
                   READER_WATCH_STATE=os.path.join(work, "rw_state.json"), READER_WATCH_STUB=os.path.join(work, "rw_sent.jsonl"),
                   READER_WATCH_ALL_OFF=os.path.join(work, "_off", "ALL_OFF"), FINANCE_DB_FOR_STOCK=os.path.join(work, "fin", "finance.db"),
                   FINANCE_DB_FOR_SCANS=os.path.join(work, "fin", "none.db"), SPINE_DB_FOR_SCANS=os.path.join(work, "fin", "none2.db"))
        for k in ("SARVAM_API_KEY", "ANTHROPIC_API_KEY"):
            env.pop(k, None)
        r = subprocess.run([sys.executable, "-B", os.path.abspath(__file__), "--inner", app, work] + ARGS, env=env, cwd=work,
                           capture_output=True, text=True, timeout=600)
        sys.stdout.write(r.stdout)
        if "FAILS " not in r.stdout or os.environ.get("S1406_WALK_DEBUG"):
            print(r.stderr[-3000:])
            print("FAILS 99 WALK 0/0")
        sys.exit(0)
    finally:
        shutil.rmtree(work, ignore_errors=True)

APPD = ARGS[ARGS.index("--inner") + 1]
_me = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") not in (_me, os.path.abspath("."))]
sys.path.insert(0, APPD)
import datetime, json                                                 # noqa: E402
F = sqlite3.connect(os.environ["FINANCE_DB_FOR_STOCK"]); F.execute("CREATE TABLE slip(id INTEGER PRIMARY KEY)"); F.commit(); F.close()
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
P = sys.modules.get("procroom")
ck("A0 the real app loads; procroom.py mounted", lambda: P is not None and "s1362_stock" in ar.app.view_functions)
P.TODAY = datetime.date(2026, 12, 16)
db = sqlite3.connect(os.environ["ASSETS_DB"], timeout=20)
db.row_factory = sqlite3.Row
for u, n, role in (("walk_own", "Walk owner", "owner"), ("walk_mgr", "Walk manager", "manager")):
    db.execute("INSERT INTO users(username, display_name, role, password_hash, active) VALUES(?,?,?,'x',1)", (u, n, role))


def sset(k, v):
    db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)", (k, v)); db.commit()


sset("procroom.new_on", "on"); sset("desk.on", "on"); sset("desk.floor", "2026-11-01")
import claude_reader                                                  # noqa: E402
claude_reader.ensure(db)                                              # the reader's own table, as it makes it
epoch = (db.execute("SELECT value FROM settings WHERE key='auth_epoch'").fetchone() or [""])[0]


def client(u):
    c = ar.app.test_client()
    with c.session_transaction() as ss:
        ss["uid"] = db.execute("SELECT id FROM users WHERE username=?", (u,)).fetchone()[0]
        ss["epoch"] = epoch
    return c


C, M = client("walk_own"), client("walk_mgr")
I = {n: P.add_item(db, n, u, who="walk")[0] for n, u in (("Fibrecast bandage 5\"", "roll"), ("Fibrecast bandage 4\"", "roll"), ("Roller bandage 6\"", "roll"))}
db.commit()
N = [100]


def paper(vendor="YUVIKA SURGICALS", kind="Challan", dk="challan", no=None, total=None, items=("Glorton 5\"", "Purices 4\""), cs="awaiting", ocr="read",
          lane="pharmacy", status="captured", hand=None, at="2026-12-15 17:28:00", who="Reception"):
    N[0] += 1
    bid = db.execute("INSERT INTO bills(kind, doc_kind, challan_state, vendor, bill_no, total_amount, lane, status, ocr_status, created_at, stamp_no, submitted_by, "
                     "submitted_at, bill_date, source_stored, source_orig) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,'2026-12-14','x.pdf','x.pdf')",
                     (kind, dk, cs if dk == "challan" else None, vendor, no, total, lane, status, ocr, at, "B-%04d" % N[0], who, at)).lastrowid
    for n in items:
        db.execute("INSERT INTO bill_items(bill_id, item_name, quantity) VALUES(?,?,5)", (bid, n))
    if hand is not None:
        cols = [r[1] for r in db.execute("PRAGMA table_info(claude_reading)")]
        vals = {"bill_id": bid, "ok": 1, "doc_kind": dk or "bill", "data": json.dumps({"handwritten": hand, "items": [{"name": n, "qty": 5} for n in items]})}
        for r in db.execute("PRAGMA table_info(claude_reading)"):
            if r[3] and r[4] is None and r[1] not in vals and not r[5]:
                vals[r[1]] = ""
        ks = [k for k in vals if k in cols]
        db.execute("INSERT INTO claude_reading(%s) VALUES(%s)" % (",".join(ks), ",".join("?" * len(ks))), [vals[k] for k in ks])
    db.commit()
    return bid


def B(i):
    return db.execute("SELECT * FROM bills WHERE id=?", (i,)).fetchone()


def home(i):
    b = B(i)
    return b["lane"] == "clinic" and b["subgroup"] == "procedure" and b["doc_kind"] == "estimate" and not b["challan_state"] and b["status"] == "approved"


def stays(i, was):
    b = B(i)
    return b["lane"] == "pharmacy" and (b["kind"], b["doc_kind"], b["status"]) == was and not b["subgroup"]


ck("A1 the reader's table is there (the walk's made-up readings land)", lambda: "data" in [r[1] for r in db.execute("PRAGMA table_info(claude_reading)")])
x = paper()                                                           # B-0449's shape: reception chose Pharmacy + challan; no number, no rate
est = paper(kind="Estimate", dk="estimate")                          # B-0402's shape
hw = paper(kind="Pharmacy", dk=None, hand=True, total=900)           # nobody ticked challan; the reader says handwritten
L = {"numbered bill": (paper(kind="Pharmacy", dk=None, no="YS/0894/2026-27", total=3455), ("Pharmacy", None, "captured")),
     "numbered challan": (paper(no="YS/0900/2026-27"), ("Challan", "challan", "captured")),
     "month summary": (paper(kind="Summary", dk="summary", total=10783, items=()), ("Summary", "summary", "captured")),
     "printed, number unread": (paper(kind="Pharmacy", dk=None, total=1030, hand=False), ("Pharmacy", None, "captured")),
     "printed challan with a total": (paper(total=1030, hand=False), ("Challan", "challan", "captured")),
     "braces only": (paper(items=("KNEE BRACE L", "LS BELT XL")), ("Challan", "challan", "captured")),
     "another supplier": (paper(vendor="GUNINA PHARMA"), ("Challan", "challan", "captured")),
     "still being read": (paper(ocr="reading"), ("Challan", "challan", "captured")),
     "an old one": (paper(at="2026-11-20 10:00:00"), ("Challan", "challan", "captured"))}
pers = paper(); db.execute("INSERT INTO bill_audit(bill_id, at, who, action, detail) VALUES(?,'2026-12-15 18:00','Walk manager','relane','{}')", (pers,))
lk = paper(); db.commit()
ar._s1106_linked = lambda: {lk}
r = C.get("/procroom"); T = r.get_data(as_text=True)
ck("B1 his Procedure room page opens and says 'Yuvika challan to check — 3'", lambda: r.status_code == 200 and "Yuvika challan to check — 3" in T, lambda: (r.status_code, re.findall(r"challan to check[^<]{0,20}", T)))
ck("B2 the challan scanned under Pharmacy is home: clinic, Procedure room, filed as her earlier slips (estimate, accepted)", lambda: home(x), lambda: dict(B(x)))
ck("B3 the same for her paper read as an estimate, and for one read as handwritten with nobody's tick", lambda: home(est) and home(hw), lambda: (tuple(B(est))[:4], tuple(B(hw))[:4]))
bad = [k for k, (i, was) in L.items() if not stays(i, was)]
ck("N1 left with Pharmacy: " + ", ".join(L), lambda: not bad, lambda: bad)
ck("N2 one a person moved to Pharmacy, and one Sanjeevni linked to a Marg bill, are left alone", lambda: B(pers)["lane"] == "pharmacy" and B(lk)["lane"] == "pharmacy")
au = [dict(z) for z in db.execute("SELECT who, action, detail FROM bill_audit WHERE bill_id=?", (x,))]
ck("B4 the record says who and from where (auto_lane, the kind it was)", lambda: any(z["action"] == "auto_lane" and z["who"].startswith("system") and '"kind_from": "Challan"' in z["detail"] for z in au), lambda: au)
cons = [z["text"] for z in (C.get("/procroom/api/console").get_json(silent=True) or {}).get("lines", [])]
ck("B5 his console: '3 scanned challans to check'", lambda: any("3 scanned challans to check" in z for z in cons), lambda: cons)
ck("B6 not left on Bills awaited", lambda: not any(z["id"] in (x, est, hw) for z in sys.modules["sorting_desk"].awaiting_challans(db, True)) and home(x))
k = M.get("/procroom/check/%d" % x); K = k.get_data(as_text=True)
ck("C1 Shavez opens the check page: the words the reader saw beside a line that matched nothing; the send-back button", lambda: k.status_code == 200 and "read as “Glorton 5" in K
   and K.count("data-read=1") == 2 and "send it to Pharmacy" in K, lambda: (k.status_code, K.count("data-read=1"), "send it to Pharmacy" in K))
sv = M.post("/procroom/check/save", data={"bid": x, "order": "", "r1_item": I["Fibrecast bandage 5\""], "r1_qty": "5", "r1_place": "proc", "r2_item": I["Fibrecast bandage 4\""], "r2_qty": "5", "r2_place": "proc"})
st = {q["id"]: q["stock"] for q in P.stock_view(db, P.item_rows(db), P.counted_rows(db), P.use_rows(db))}
ck("C2 Save: both lines count, the challan is no longer waiting", lambda: home(x) and len(P.saved_lines(db, B(x))) == 2 and x not in [w["id"] for w in P.waiting_papers(db)], lambda: (sv.status_code, st))
ck("C3 once saved, no send-back button", lambda: home(x) and "send it to Pharmacy" not in M.get("/procroom/check/%d" % x).get_data(as_text=True))
bk = M.post("/procroom/check/back", data={"bid": est}); C.get("/procroom"); C.get("/procroom/api/console")
ck("C4 'Not the procedure room's': back with Pharmacy as a challan, and it does not come back here by itself", lambda: bk.status_code == 302 and stays(est, ("Challan", "challan", "captured")), lambda: (bk.status_code, dict(B(est))))
bk2 = M.post("/procroom/check/back", data={"bid": x})
ck("C5 the send-back refuses a paper whose lines are saved", lambda: bk2.status_code == 302 and home(x), lambda: bk2.status_code)
y = paper(ocr="reading", items=(), vendor=None)
hdr = {"vendor": "Yuvika Surgicals", "bill_no": None, "bill_date": "2026-12-14", "total_amount": None}
res = ar._bg_extract(y, "unused-path", _reading=(hdr, [{"name": "Glorton 5\"", "qty": 5}]))
ck("D1 right after the reading, with no page opened, a new one is already home", lambda: res == "read" and home(y), lambda: (res, dict(B(y))))
sset("procroom.challan_home", "off"); z = paper(); C.get("/procroom")
sw = sys.modules.get("switches")
ck("D2 its switch on his Switches card; OFF = left with Pharmacy", lambda: B(z)["lane"] == "pharmacy" and sw is not None and any(q[0] == "procroom.challan_home" and q[4] == "on" for q in sw.REGISTRY))
sset("procroom.challan_home", "on"); n0 = db.execute("SELECT COUNT(*) FROM bill_audit").fetchone()[0]; C.get("/procroom"); n1 = db.execute("SELECT COUNT(*) FROM bill_audit").fetchone()[0]; C.get("/procroom")
ck("D3 ON again: it comes; opening the page again writes nothing more", lambda: home(z) and n1 > n0 and db.execute("SELECT COUNT(*) FROM bill_audit").fetchone()[0] == n1)
ck("D4 the old page, the stock page (Shavez) and the desk open as before", lambda: C.get("/procroom?view=old").status_code == 200 and M.get("/procroom/stock").status_code == 200 and C.get("/desk").status_code == 200)
red = [k for k, ok in RES.items() if not ok]
print("REDS " + (",".join(red) or "-"))
print("FAILS %d WALK %d/%d" % (len(red), len(RES) - len(red), len(RES)))

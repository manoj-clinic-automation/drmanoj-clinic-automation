#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1654.py -- kit S1654 (F-2237) on the REAL scan app, carrying the S1415 walk whole (its checks must stay green) plus J1-J4: the machine's
name written JOINED on the paper. Built from walk_s1415.py; kit S1415: the live app folder copied into a scratch folder, a fresh database the app makes
itself, made-up machines and papers (no patient). Every page and post is driven through the app. Nothing leaves the process.

    python3 -B walk_s1654.py --live <the app folder> --shared <the shared folder> [--files <folder with asset_machine.py + rm.py>] --mode kit|control
      kit = every check green . control = the live files (542e2649, 8b38092a): the S1415 checks red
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
    work = tempfile.mkdtemp(prefix="s1654app_")
    try:
        app = os.path.join(work, "app")
        os.makedirs(app)
        for f in os.listdir(LIVE):
            p = os.path.join(LIVE, f)
            if os.path.isfile(p) and re.fullmatch(r"[A-Za-z0-9_]+\.(py|js|json)", f):
                shutil.copy(p, os.path.join(app, f))
        if FILES:
            for f in ("asset_machine.py", "rm.py"):
                if os.path.exists(os.path.join(FILES, f)):
                    shutil.copy(os.path.join(FILES, f), os.path.join(app, f))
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
        if "FAILS " not in r.stdout or os.environ.get("S1415_WALK_DEBUG"):
            print(r.stderr[-3000:])
            print("FAILS 99 WALK 0/0")
        sys.exit(0)
    finally:
        shutil.rmtree(work, ignore_errors=True)

APPD = ARGS[ARGS.index("--inner") + 1]
_me = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") not in (_me, os.path.abspath("."))]
sys.path.insert(0, APPD)
import datetime, html                                                 # noqa: E402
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
MA, RM = sys.modules.get("asset_machine"), sys.modules.get("rm")
ck("A0 the real app loads; asset_machine.py and rm.py mounted", lambda: MA.MOUNTED and RM.MOUNTED)
DAY = datetime.date(2026, 12, 16)
MA.TODAY = DAY
RM._today = lambda: DAY
db = sqlite3.connect(os.environ["ASSETS_DB"], timeout=20)
db.row_factory = sqlite3.Row
for u, n, role in (("walk_own", "Walk owner", "owner"), ("walk_mgr", "Walk manager", "manager")):
    db.execute("INSERT INTO users(username, display_name, role, password_hash, active) VALUES(?,?,?,'x',1)", (u, n, role))
db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('machine.on','on')")
db.commit()
epoch = (db.execute("SELECT value FROM settings WHERE key='auth_epoch'").fetchone() or [""])[0]


def client(u):
    c = ar.app.test_client()
    with c.session_transaction() as ss:
        ss["uid"] = db.execute("SELECT id FROM users WHERE username=?", (u,)).fetchone()[0]
        ss["epoch"] = epoch
    return c


C, M = client("walk_own"), client("walk_mgr")
LOC = db.execute("SELECT id FROM locations WHERE visibility='general' ORDER BY id LIMIT 1").fetchone()[0]


def mach(name, cat="Lab Equipment", serial=None, hidden=0, status="Active"):
    aid = db.execute("INSERT INTO assets(name, location_id, category, status, contract_type, kind, serial_no, hidden, created_at) VALUES(?,?,?,?,'None','Asset',?,?,?)",
                     (name, LOC, cat, status, serial, hidden, "2026-12-01 09:00:%02d" % (db.execute("SELECT COUNT(*) FROM assets").fetchone()[0] % 60))).lastrowid
    db.commit()
    return aid


VI = mach("Lab (NK) — Mini VIDAS", serial="IVD3307788")
CH = mach("Lab (NK) — Transasia Chem 7 analyser")
C5 = mach("Lab (DTH) — Transasia Chem 5 analyser")
FD = mach("X-ray — FDR detector panel (Fujifilm FDR SE Lite C35)", "Medical Equipment")
HI = mach("Lab (NK) — Hidden thing", hidden=1)
RT = mach("Lab (NK) — Old VIDAS", status="Retired")
N = [0]


def paper(lane="lab_purchase", vendor="BIOMERIEUX INDIA", total=33099, items=("AMC charges Mini VIDAS 01-12-2026 to 30-11-2027",), status="captured", sub=None, dup=None, page=None, hand=None):
    N[0] += 1
    bid = db.execute("INSERT INTO bills(kind, vendor, total_amount, lane, status, subgroup, dup_of, page_of, ocr_status, created_at, stamp_no, submitted_by, submitted_at, bill_date, "
                     "source_stored, source_orig) VALUES('Lab',?,?,?,?,?,?,?,'read',?,?,'walk','2026-12-15','2026-12-15','x.pdf','x.pdf')",
                     (vendor, total, lane, status, sub, dup, page, "2026-12-15 17:21:%02d" % N[0], "B-8%03d" % N[0])).lastrowid
    for n in items:
        db.execute("INSERT INTO bill_items(bill_id, item_name, quantity) VALUES(?,?,1)", (bid, n))
    db.commit()
    return bid


def get(c, u):
    r = c.get(u)
    return r.status_code, r.get_data(as_text=True)


def st(b):
    return db.execute("SELECT stamp_no FROM bills WHERE id=?", (b,)).fetchone()[0]


def covers(aid):
    return [dict(r) for r in db.execute("SELECT * FROM asset_cover WHERE asset_id=? AND voided_at='' ORDER BY id", (aid,))]


def val(t, n):
    m = re.search(r'<input name=%s[^>]*value="([^"]*)"' % n, t)
    return html.unescape(m.group(1)) if m else None


B = paper()
s, T = get(C, "/bills/%d" % B)
ck("P1 the AMC bill's own page has the button 'File as a machine's AMC'", lambda: s == 200 and "File as a machine's AMC" in T and "/bills/%d/cover" % B in T, lambda: s)
O = paper(vendor="GAURAV TRADERS", items=("Glucose reagent kit",))
ck("P2 an ordinary lab bill: a plain link only, no button", lambda: "File as a machine's AMC" not in get(C, "/bills/%d" % O)[1] and "/bills/%d/cover" % O in get(C, "/bills/%d" % O)[1])
bad = {"pharmacy": paper(lane="pharmacy"), "rejected": paper(status="rejected"), "copy": paper(dup=O, status="rejected"), "page": paper(page=O), "patient": paper(lane="other_doc", sub="patient_paper")}
ck("P3 none on a pharmacy paper, a rejected one, a copy, a page, a patient's; its address refuses too", lambda: "/bills/%d/cover" % B in T and
   not [k for k, i in bad.items() if "/bills/%d/cover" % i in get(C, "/bills/%d" % i)[1] or "id=s1415f" in get(C, "/bills/%d/cover" % i)[1]], lambda: [k for k, i in bad.items() if "/bills/%d/cover" % i in get(C, "/bills/%d" % i)[1]])
s, T = get(C, "/bills/%d/cover" % B)
sel = re.search(r'<option value="(\d+)" selected>([^<]*)', T)
ck("F1 the form: Mini VIDAS picked from the paper's words, AMC, the company, 01-12-2026 to 30-11-2027, 33099, 30 days", lambda: s == 200 and int(sel.group(1)) == VI and "id=s1415named" in T
   and (val(T, "provider"), val(T, "from_day"), val(T, "till_day"), val(T, "cost"), val(T, "remind_days")) == ("BIOMERIEUX INDIA", "01-12-2026", "30-11-2027", "33099", "30")
   and 'value="amc" selected' in T, lambda: (s, sel and sel.groups(), [val(T, k) for k in ("provider", "from_day", "till_day", "cost")]))
ck("F2 the list: the lab's machines first, no retired machine", lambda: T.index("Chem 5") < T.index("FDR detector") and "Old VIDAS" not in T)
t2 = paper(vendor="TRANSASIA", items=("CMC Transasia analyser",))
s, G = get(C, "/bills/%d/cover" % t2)
ck("F3 a tie between two machines picks none; CMC is seen; no dates guessed", lambda: s == 200 and not re.search(r'<option value="\d+" selected', G) and 'value="cmc" selected' in G and val(G, "till_day") == "", lambda: re.findall(r'<option value="\d+" selected[^/]*', G))
t3 = paper(vendor="BIOMERIEUX", items=("Annual maintenance, s/n IVD 3307788",), total=133099.5)
G3 = get(C, "/bills/%d/cover" % t3)[1]
ck("F4 the serial number on the paper names the machine; the amount keeps its paise", lambda: 'value="%d" selected' % VI in G3 and val(G3, "cost") == "133099.5", lambda: val(G3, "cost"))
form = dict(paper=st(B), machine=str(VI), kind="amc", provider="BioMérieux India", from_day="01-12-2026", till_day="30-11-2027", cost="33099", remind_days="30")
r = C.post("/bills/%d/cover" % B, data=dict(form, till_day="31-31-2027")); E = r.get_data(as_text=True)
ck("S1 a date not understood: nothing saved, the form comes back with what was typed", lambda: r.status_code == 200 and "id=s1415err" in E and val(E, "provider") == "BioMérieux India" and not covers(VI), lambda: r.status_code)
r0 = [C.post("/bills/%d/cover" % B, data=d) for d in (dict(form, machine=""), dict(form, machine="99999"), dict(form, till_day="01-11-2026"), dict(form, paper=st(O)), dict(form, cost="abc"), dict(form, kind="x"))]
ck("S2 no machine, a machine that is not there, an end before the start, another paper's number, a bad amount, a bad kind: each refused, nothing saved",
   lambda: all(x.status_code == 200 and "Nothing was saved" in x.get_data(as_text=True) for x in r0) and not covers(VI) and not covers(CH), lambda: [x.status_code for x in r0])
r = C.post("/bills/%d/cover" % B, data=form)
c = covers(VI)
ck("S3 Save: one cover on the machine -- AMC, till 30-11-2027, 33,099, this paper", lambda: r.status_code == 302 and "/assets/%d" % VI in r.headers["Location"] and len(c) == 1
   and (c[0]["kind"], c[0]["from_day"], c[0]["till_day"], c[0]["cost"], c[0]["bill_id"], c[0]["remind_days"]) == ("amc", "2026-12-01", "2027-11-30", 33099.0, B, 30), lambda: (r.status_code, c))
A = get(C, "/assets/%d" % VI)[1]
ck("S4 the machine's page: covered by the AMC till 30-11-2027, the paper linked", lambda: "AMC" in A and "30-11-2027" in A and st(B) in A)
ck("S5 one reminder on the Renewals list, for its end", lambda: [tuple(x) for x in db.execute("SELECT due_date, threshold_days, resolved FROM expiries WHERE entity='asset' AND entity_id=?", (VI,))] == [("2027-11-30", 30, 0)])
b = db.execute("SELECT * FROM bills WHERE id=?", (B,)).fetchone()
ck("S6 the bill itself is untouched: lane, status, amount; no spend made of it", lambda: covers(VI) and (b["lane"], b["status"], b["total_amount"]) == ("lab_purchase", "captured", 33099) and not db.execute("SELECT COUNT(*) FROM service_logs").fetchone()[0])
r = C.post("/bills/%d/cover" % B, data=form)
ck("S7 the same again (a double press): refused, still one cover", lambda: r.status_code == 200 and "already on this machine" in r.get_data(as_text=True) and len(covers(VI)) == 1)
P = get(C, "/bills/%d" % B)[1]
ck("S8 the bill's page now says it: 'AMC of Lab (NK) — Mini VIDAS till 30-11-2027', and offers one more machine with the cost left blank", lambda: "AMC of Lab (NK) — Mini VIDAS till 30-11-2027" in html.unescape(P) and "covers one more machine" in P
   and val(get(C, "/bills/%d/cover" % B)[1], "cost") == "")
H = get(M, "/bills/%d/cover" % O)
ck("G1 Shavez may file one, sees no hidden machine, and cannot post one", lambda: H[0] == 200 and "Hidden thing" not in H[1] and "Hidden thing" in get(C, "/bills/%d/cover" % O)[1]
   and "Nothing was saved" in M.post("/bills/%d/cover" % O, data=dict(form, paper=st(O), machine=str(HI))).get_data(as_text=True) and not covers(HI), lambda: H[0])


def as_reception():
    from flask import g
    from werkzeug.exceptions import HTTPException
    with ar.app.test_request_context("/bills/%d/cover" % B):
        g.user = {"id": 0, "role": "reception", "username": "walk_rec", "display_name": "Walk reception"}
        line_ = str(MA.paper_line(db.execute("SELECT * FROM bills WHERE id=?", (B,)).fetchone()))
        try:
            MA.s1415_cover(B)
            return line_, 200
        except HTTPException as e:
            return line_, e.code


ck("G2 reception: no line, no form (403)", lambda: "id=s1415f" in T and "s1415" not in as_reception()[0] and as_reception()[1] == 403, lambda: as_reception())
db.execute("UPDATE settings SET value='off' WHERE key='machine.on'"); db.commit()
ck("G3 the machine pages off: the manager has neither", lambda: "/bills/%d/cover" % O not in get(M, "/bills/%d" % O)[1] and M.get("/bills/%d/cover" % O).status_code == 302)
db.execute("UPDATE settings SET value='on' WHERE key='machine.on'"); db.commit()


def line():
    """As the finance console reads it: the file loaded by path under a private name, a read-only connection."""
    import importlib.util
    sp = importlib.util.spec_from_file_location("s1079_scanapp_rm", RM.__file__)
    mod = importlib.util.module_from_spec(sp); sp.loader.exec_module(mod)
    mod._today = lambda: DAY
    ro = sqlite3.connect("file:%s?mode=ro" % os.environ["ASSETS_DB"], uri=True); ro.row_factory = sqlite3.Row
    try:
        return str(mod.console_line(ro) or "").strip()
    finally:
        ro.close()


l0 = line()
ck("K1 his console's line (read only): 'next renewal Mini VIDAS AMC 30-11-2027'", lambda: "next renewal Mini VIDAS AMC 30" in l0 and "2027" in l0.split("next renewal")[1], lambda: l0)
cols = {x[1]: x for x in db.execute("PRAGMA table_info(renewal_item)")}


def item(what, day):
    v = {"what": what, "expires_on": day, "closed": 0, "grp": "Clinic", "source": "walk"}
    for n, x in cols.items():
        if x[3] and x[4] is None and n not in v and not x[5]:
            v[n] = 0 if "INT" in (x[2] or "").upper() else ""
    i = db.execute("INSERT INTO renewal_item(%s) VALUES(%s)" % (",".join(v), ",".join("?" * len(v))), list(v.values())).lastrowid; db.commit()
    return i


i1 = item("Arms licence renewal", "2026-12-26")
l1 = line()
ck("K2 a nearer item of the Renewals list wins", lambda: "Arms licence renewal" in l1 and "VIDAS" not in l1 and "VIDAS" in l0, lambda: l1)
db.execute("DELETE FROM renewal_item WHERE id=?", (i1,)); db.commit()


def cov(aid, kind, till):
    db.execute("INSERT INTO asset_cover(asset_id, kind, till_day, asset_created_at) SELECT id, ?, ?, created_at FROM assets WHERE id=?", (kind, till, aid)); db.commit()


cov(FD, "amc", "2026-11-30"); l2 = line()
ck("K3 an AMC that ended 16 days ago: 'renewal overdue FDR detector panel AMC'", lambda: "renewal overdue FDR detector panel AMC" in l2, lambda: l2)
cov(FD, "cmc", "2027-12-31"); l3 = line()
ck("K4 its next year filed: the old one no longer counts", lambda: "overdue FDR" not in l3 and "Mini VIDAS AMC" in l3 and "overdue FDR" in l2, lambda: l3)
cov(CH, "warranty", "2026-12-20"); cov(C5, "amc", "2026-08-01"); cov(RT, "amc", "2026-12-18"); l4 = line()
ck("K5 a warranty, an AMC ended over 60 days ago, a retired machine's: never named", lambda: l4 == l3 and "Mini VIDAS AMC" in l4, lambda: l4)
db.execute("UPDATE asset_cover SET voided_at='x' WHERE asset_id IN (?,?)", (VI, FD)); db.commit(); l5 = line()
ck("K6 a voided cover is gone from the line; the rest of the line stands", lambda: "VIDAS" not in l5 and l5.startswith("R&M: ") and "VIDAS" in l4, lambda: l5)
# ---- S1654 / F-2237: the machine's name written joined
def picked(items, vendor="BIOMERIEUX INDIA"):
    t = get(C, "/bills/%d/cover" % paper(vendor=vendor, items=items))[1]
    m = re.search(r'<option value="(\d+)" selected', t)
    return int(m.group(1)) if m else None


ck("J1 'AMC charges MiniVIDAS' (the paper of 16-Dec): Mini VIDAS picked", lambda: picked(("AMC charges MiniVIDAS 01-12-2026 to 30-11-2027",)) == VI, lambda: picked(("AMC charges MiniVIDAS",)))
ck("J2 'MINI-VIDAS' and 'Minividas' picked too", lambda: picked(("Annual maintenance MINI-VIDAS",)) == VI and picked(("CMC minividas",)) == VI)
ck("J3 one name word inside a longer word picks nothing ('Minivan', 'Fujifilmindia'), as before", lambda: picked(("AMC Minivan service",), vendor="SOMEONE") is None
   and picked(("AMC Fujifilmindia service",), vendor="SOMEONE") is None, lambda: picked(("AMC Fujifilmindia service",), vendor="SOMEONE"))
ck("J4 joined beats nothing but never breaks a tie: 'Transasia analyser CMC' still picks none", lambda: picked(("CMC Transasiaanalyser",), vendor="TRANSASIA") is None, lambda: picked(("CMC Transasiaanalyser",), vendor="TRANSASIA"))
if os.environ.get("S1415_DUMP"):
    open(os.environ["S1415_DUMP"], "w").write(get(C, "/bills/%d/cover" % t3)[1])
red = [k for k, ok in RES.items() if not ok]
print("REDS " + (",".join(red) or "-"))
print("FAILS %d WALK %d/%d" % (len(red), len(RES) - len(red), len(RES)))

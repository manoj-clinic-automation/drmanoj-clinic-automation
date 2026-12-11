#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1217_app.py -- S1217_PHARM_SCANS_IST on the REAL scan app: the live app folder copied into a scratch folder with the given
stationery.py (TO -- or the live one for the control), on a fresh database the app makes itself, and a MADE-UP slip book (finance.db
shape: slip / slip_item / xf_study, no patient, no clinic ID). Made-up rows only. Nothing leaves the process; the scratch is removed.

    python3 -B walk_s1217_app.py --live <the app folder> --shared <the shared folder> --files <folder holding stationery.py> [--expect-red]
"""
import os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]
FOUR = ("scanapp_home.py",)


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


LIVE, FILES = opt("--live", "/root/assetapp"), opt("--files")
EXPECT_RED = "--expect-red" in ARGS
GREEN_BOTH = ("A0", "A1", "H1", "H3", "H4", "H5", "H6", "H9", "H10", "H11", "H13", "H14")    # S1216 already right there; S1217 changes the IST checks only

if "--inner" not in ARGS:
    work = tempfile.mkdtemp(prefix="s1217app_")
    try:
        app = os.path.join(work, "app")
        os.makedirs(app)
        for f in os.listdir(LIVE):
            p = os.path.join(LIVE, f)
            if os.path.isfile(p) and re.fullmatch(r"[A-Za-z0-9_]+\.(py|js|json)", f):
                shutil.copy(p, os.path.join(app, f))
        for f in FOUR:
            if os.path.exists(os.path.join(FILES, f)):
                shutil.copy(os.path.join(FILES, f), os.path.join(app, f))
            else:
                sys.exit("no %s in %s" % (f, FILES))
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
                   FINANCE_DB_FOR_SCANS=os.path.join(work, "fin", "finance.db"), SPINE_DB_FOR_SCANS=os.path.join(work, "fin", "none2.db"))
        for k in ("SARVAM_API_KEY", "ANTHROPIC_API_KEY"):
            env.pop(k, None)
        r = subprocess.run([sys.executable, "-B", os.path.abspath(__file__), "--inner", app, work] + ARGS, env=env, cwd=work,
                           capture_output=True, text=True, timeout=600)
        for l in r.stderr.splitlines():                              # notes first: the verdict stays the LAST line (the installer reads it)
            if "NOT mounted" in l or "S1216" in l or "NOT opened" in l:
                print("  stderr (walk note): " + l[:200])
        sys.stdout.write(r.stdout)
        if r.returncode not in (0, 1) or os.environ.get("S1217_WALK_DEBUG"):
            print(r.stderr[-4000:])
        sys.exit(r.returncode)
    finally:
        shutil.rmtree(work, ignore_errors=True)

APPD = ARGS[ARGS.index("--inner") + 1]
WORK = ARGS[ARGS.index("--inner") + 2]
_me = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") not in (_me, os.path.abspath("."))]
sys.path.insert(0, APPD)
import datetime                                                      # noqa: E402
RES = {}


def ck(name, fn, detail=None):
    try:
        ok = bool(fn())
        d = "" if ok or detail is None else detail()
    except Exception as e:                                           # noqa: BLE001
        ok, d = False, repr(e)
    RES[name.split(" ")[0]] = ok
    print(("GREEN " if ok else "RED   ") + name + ((" -- " + str(d)[:400]) if (d and not ok) else ""))


F = sqlite3.connect(os.environ["FINANCE_DB_FOR_SCANS"])
F.executescript("CREATE TABLE purchase_scan_link(id INTEGER PRIMARY KEY, asset_bill_id INTEGER, bill_id INTEGER);")
F.commit()
import asset_register as ar                                          # noqa: E402
SH = sys.modules.get("scanapp_home")
ck("A0 the real app loads", lambda: sys.modules.get("stationery") is not None)
ck("A1 scanapp_home.py S1216 mounted from stationery.py: the home's top and Go to's groups re-bound", lambda: SH is not None and SH.MOUNTED and SH.VERSION == "S1216")
if SH is not None:
    SH.TODAY = datetime.date(2031, 3, 10)
dbp = os.environ["ASSETS_DB"]
db = sqlite3.connect(dbp, timeout=20)
db.row_factory = sqlite3.Row
for c, t in (("page_of", "INTEGER"), ("mixed", "INTEGER NOT NULL DEFAULT 0"), ("reject_reason", "TEXT"), ("approved_by", "TEXT"), ("bill_month", "TEXT")):
    try:
        db.execute("ALTER TABLE bills ADD COLUMN %s %s" % (c, t))
    except sqlite3.OperationalError:
        pass
for u, n, r in (("walk_own_s1216", "Walk owner", "owner"), ("walk_mgr_s1216", "Walk manager", "manager")):
    db.execute("INSERT INTO users(username, display_name, role, password_hash, active) VALUES(?,?,?,'x',1)", (u, n, r))
for k in ("rm.on",):
    db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES(?,'on')", (k,))
B = {}
def bill(stamp, created, kind, lane="pharmacy", **kw):
    cols = dict(stamp_no=stamp, vendor="Made-up Pharma Dealer", bill_no="MU-%s" % stamp[-3:], bill_date=created[:10], total_amount=1234.0,
                created_at=created, kind=kind, lane=lane, status="captured")
    cols.update(kw)
    cur = db.execute("INSERT INTO bills(%s) VALUES(%s)" % (",".join(cols), ",".join("?" * len(cols))), tuple(cols.values()))
    B[stamp] = cur.lastrowid
bill("B-9001", "2031-03-10 10:42:00", "Pharmacy")
bill("B-9002", "2031-03-09 17:05:00", "Pharmacy")
bill("B-9003", "2031-03-09 12:30:00", "Summary", bill_month="2031-02")
bill("B-9004", "2031-03-09 10:58:00", "Pharmacy", dup_of=None)
db.execute("UPDATE bills SET dup_of=? WHERE id=?", (B["B-9002"], B["B-9004"]))
bill("B-9005", "2031-03-09 09:40:00", "Pharmacy", status="rejected", reject_reason="blank page", approved_by="Shavez")
bill("B-9006", "2031-02-20 11:00:00", "Pharmacy")
bill("B-9007", "2031-03-10 09:00:00", "Consumable", lane="clinic")
bill("B-9008", "2031-03-09 20:00:00", "Challan")                    # UTC 20:00 on 09-03 = IST 01:30 on 10-03: today
bill("B-9009", "2031-02-28 20:00:00", "Summary", bill_month="2031-02")  # UTC 28-02 = IST 01-03: this month
db.commit()
F = sqlite3.connect(os.environ["FINANCE_DB_FOR_SCANS"])
F.execute("INSERT INTO purchase_scan_link(asset_bill_id, bill_id) VALUES(?, 77)", (B["B-9002"],))
F.commit()
F.close()
epoch = (db.execute("SELECT value FROM settings WHERE key='auth_epoch'").fetchone() or [""])[0]


def client(uname):
    c = ar.app.test_client()
    with c.session_transaction() as ss:
        ss["uid"] = db.execute("SELECT id FROM users WHERE username=?", (uname,)).fetchone()[0]
        ss["epoch"] = epoch
    return c


def html(r):
    return r.get_data(as_text=True)


def T(h):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h)).replace("&amp;", "&").replace("&#39;", "'")


own, mgr = client("walk_own_s1216"), client("walk_mgr_s1216")
from flask import request as _rq                                     # noqa: E402
_sso0 = ar._sso_user


def _walk_sso():                                                     # the reception login stood in for (S1213's way)
    k = _rq.headers.get("X-Walk-Staff")
    if k:
        return {"id": None, "username": k, "display_name": k.title(), "role": "reception", "active": 1}
    return _sso0()


ar._sso_user = _walk_sso
rec = ar.app.test_client()
H = html(own.get("/"))
tl = H[H.find("id=s1216tiles"):H.find("</div>", H.find("id=s1216tiles"))] if "id=s1216tiles" in H else ""
order = re.findall(r'data-tile="(\w+)"', tl)
ck("H1 the owner's home: six tiles first -- All scans, X-ray, Procedure room, Stationery, Vehicles, Sanjeevni -- above 'Dashboard'",
   lambda: order == ["scans", "xray", "proc", "stat", "veh", "pharm"] and 0 < H.find("id=s1216tiles") < H.find("<h2>Dashboard</h2>"), lambda: order)
ck("H2 the tiles' lines: 'N today · M on the desk' . 'films · envelopes' . 'slips · stock · month' . 'nothing to order' . 'fuel · repairs · papers' . 'pharmacy scans only · newest first'",
   lambda: all(w in T(tl) for w in ("All scans 3 today · 1 on the desk", "X-ray films · envelopes", "Procedure room slips · stock · month", "Stationery nothing to order",
                                     "Vehicles fuel · repairs · papers", "Sanjeevni pharmacy scans only · newest first")), lambda: T(tl))
ck("H3 Shavez's home has no tiles (the owner's only)", lambda: "id=s1216tiles" not in html(mgr.get("/")))
G = html(own.get("/stationery"))
pn = G[G.find("id=s838panel"):G.find("</script>", G.find("id=s838panel"))]
heads = re.findall(r"<div class=s838h>([^<]+)</div>", pn)
ck("H4 Go to: 'Go to — every page'; the five groups of the mock-up in order", lambda: "Go to — every page" in pn and "scan-app pages only (↗ = leaves the scan app)" in pn
   and heads[:5] == ["1 · Papers coming in", "2 · Clinic stock", "3 · Machines &amp; vehicles", "4 · Dealers &amp; staff", "5 · Yours only"], lambda: heads)
def grp(n):
    i = pn.find(heads[n]) if len(heads) > n else -1
    j = pn.find("<div class=s838h>", i + 5)
    return T(pn[i:j if j > 0 else len(pn)])
ck("H5 group 3 holds Repair & maintenance, Vehicles, Genset diesel, Machines, Batteries, Renewals; group 4 Sanjeevni scans, Implant stock ledger, Vendors, Sanjeevni Hub ↗",
   lambda: all(w in grp(2) for w in ("Repair & maintenance", "Vehicles", "Genset diesel", "Machines", "Renewals")) and
   all(w in grp(3) for w in ("Sanjeevni scans", "Implant stock ledger", "Vendors", "Sanjeevni Hub ↗")) and "Stationery" in grp(1), lambda: grp(2) + " || " + grp(3))
ck("H6 no notes on the rows (the mock-up's plain list)", lambda: "s838n" not in pn)
P = html(own.get("/pharmacy-scans"))
ids = [int(x) for x in re.findall(r'data-paper="(\d+)"', P)]
ck("H7 Sanjeevni — pharmacy scans, this month: the pharmacy lane only, newest first (B-9001 . B-9002 . B-9003 . B-9004 . B-9005); no clinic paper, no February paper",
   lambda: "Sanjeevni — pharmacy scans" in P and ids == [B["B-9001"], B["B-9008"], B["B-9002"], B["B-9003"], B["B-9004"], B["B-9005"], B["B-9009"]], lambda: ids)
ck("H8 by IST day: 'Today · 10-03' (with the late-night scan), 'Yesterday · 09-03', then 'Sat · 01-03'",
   lambda: 0 < P.find("Today · 10-03") < P.find('data-paper="%d"' % B["B-9008"]) < P.find("Yesterday · 09-03") < P.find("Sat · 01-03"))
def prow(b):
    i = P.find('data-paper="%d"' % B[b])
    return T(P[i:P.find("</tr>", i)])
ck("H9 Marg read from Sanjeevni's side: B-9002 matched, B-9001 waiting; the summary 'Month summary' dated 'Feb', no Marg",
   lambda: "matched" in prow("B-9002") and "waiting" in prow("B-9001") and "Feb Rs 1,234 Month summary —" in prow("B-9003"), lambda: prow("B-9003"))
ck("H10 the duplicate and the set-aside kept, greyed, tagged: 'duplicate of B-9002', 'set aside · blank page, Shavez'",
   lambda: "duplicate of B-9002" in prow("B-9004") and "set aside · blank page, Shavez" in prow("B-9005") and 'data-paper="%d" style="color:#8A8A85"' % B["B-9004"] in P,
   lambda: prow("B-9004") + " | " + prow("B-9005"))
ck("H11 the chips: 'Not matched to Marg · 1', 'Duplicates & set aside · 2'; each shows only those",
   lambda: "Not matched to Marg · 1" in T(P) and "Duplicates & set aside · 2" in T(P)
   and re.findall(r'data-paper="(\d+)"', html(own.get("/pharmacy-scans?m=this&f=aside"))) == [str(B["B-9004"]), str(B["B-9005"])]
   and re.findall(r'data-paper="(\d+)"', html(own.get("/pharmacy-scans?m=this&f=unmatched"))) == [str(B["B-9001"])])
ck("H12 Last month: B-9006 alone (B-9009, UTC 28-02, is IST 01-03: this month); All: eight pharmacy papers",
   lambda: re.findall(r'data-paper="(\d+)"', html(own.get("/pharmacy-scans?m=last"))) == [str(B["B-9006"])]
   and len(re.findall(r'data-paper="(\d+)"', html(own.get("/pharmacy-scans?m=all")))) == 8)
ck("H15 the time shown is IST: B-9001 scanned 10:42 UTC shows 16:12; B-9008 shows 01:30", lambda: "16:12 B-9001" in prow("B-9001") and "01:30 B-9008" in prow("B-9008"),
   lambda: prow("B-9001") + " | " + prow("B-9008"))
ck("H13 Shavez opens it; the reception login does not", lambda: mgr.get("/pharmacy-scans").status_code == 200 and rec.get("/pharmacy-scans", headers={"X-Walk-Staff": "walk_reception"}).status_code in (302, 403))
ck("H14 the Stationery page still draws its four sections (K1) and the sets page (K2)", lambda: "1 · Tracked by number" in G and own.get("/stationery/sets").status_code == 200)
red = [k for k, ok in RES.items() if not ok]
if EXPECT_RED:
    must = [k for k in RES if k not in GREEN_BOTH]
    wrong = [k for k in must if RES[k]] + [k for k in GREEN_BOTH if k in RES and not RES[k]]
    print("CONTROL: %d went red as they must" % len(must) if not wrong else "CONTROL WRONG: %s" % ",".join(wrong))
    sys.exit(0 if not wrong else 1)
print("WALK: %d green, %d red" % (len(RES) - len(red), len(red)))
sys.exit(0 if not red else 1)

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1238_app.py -- S1238_PROC_ORDER_YUVIKA on the REAL scan app: the live app folder copied into a scratch folder with the given
procroom.py (TO -- or the live one for the control), on a fresh database the app makes itself: a made-up product counted under its
reorder level, a made-up Yuvika with a number built at run time; no patient. With --js and node, the card's script is run under node with a
stub page and fetch (the order kept first, ONE POST to the door, 'Sent').

    python3 -B walk_s1238_app.py --live <the app folder> --shared <the shared folder> --files <folder holding procroom.py> [--expect-red] [--js]
"""
import os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]
ONE = ("procroom.py",)


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


LIVE, FILES = opt("--live", "/root/assetapp"), opt("--files")
EXPECT_RED = "--expect-red" in ARGS
GREEN_BOTH = ("A0", "P0", "C0")                                      # green on the live file too: the app, his page, no card when nothing is low

if "--inner" not in ARGS:
    work = tempfile.mkdtemp(prefix="s1238app_")
    try:
        app = os.path.join(work, "app")
        os.makedirs(app)
        for f in os.listdir(LIVE):
            p = os.path.join(LIVE, f)
            if os.path.isfile(p) and re.fullmatch(r"[A-Za-z0-9_]+\.(py|js|json)", f):
                shutil.copy(p, os.path.join(app, f))
        for f in ONE:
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
                   FINANCE_DB_FOR_SCANS=os.path.join(work, "fin", "finance.db"), SPINE_DB_FOR_SCANS=os.path.join(work, "fin", "none2.db"))
        for k in ("SARVAM_API_KEY", "ANTHROPIC_API_KEY"):
            env.pop(k, None)
        r = subprocess.run([sys.executable, "-B", os.path.abspath(__file__), "--inner", app, work] + ARGS, env=env, cwd=work,
                           capture_output=True, text=True, timeout=600)
        for l in r.stderr.splitlines():
            if "NOT mounted" in l or "S1238" in l:
                print("  stderr (walk note): " + l[:200])
        sys.stdout.write(r.stdout)
        if r.returncode not in (0, 1) or os.environ.get("S1238_WALK_DEBUG"):
            print(r.stderr[-4000:])
        sys.exit(r.returncode)
    finally:
        shutil.rmtree(work, ignore_errors=True)

APPD = ARGS[ARGS.index("--inner") + 1]
WORK = ARGS[ARGS.index("--inner") + 2]
_me = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") not in (_me, os.path.abspath("."))]
sys.path.insert(0, APPD)
import datetime, json, urllib.parse                                  # noqa: E401,E402
RES = {}


def ck(name, fn, detail=None):
    try:
        ok = bool(fn())
        d = "" if ok or detail is None else detail()
    except Exception as e:                                           # noqa: BLE001
        ok, d = False, repr(e)
    RES[name.split(" ")[0]] = ok
    print(("GREEN " if ok else "RED   ") + name + ((" -- " + str(d)[:400]) if (d and not ok) else ""))


TODAY = datetime.date.today().isoformat()
YDAY = (datetime.date.today() - datetime.timedelta(days=1)).isoformat()
F = sqlite3.connect(os.environ["FINANCE_DB_FOR_SCANS"])
F.executescript("""CREATE TABLE purchase_scan_link(id INTEGER PRIMARY KEY, asset_bill_id INTEGER, bill_id INTEGER);
CREATE TABLE clinic_day_revenue(business_date TEXT);
CREATE TABLE clinic_day_line(business_date TEXT, section TEXT, clinic_id TEXT, patient TEXT);
CREATE TABLE slip(id INTEGER PRIMARY KEY, series TEXT, day TEXT, state TEXT, slip_no INTEGER, clinic_id TEXT, no_id_name TEXT);
CREATE TABLE slip_item(id INTEGER PRIMARY KEY, slip_id INTEGER, kind TEXT, service_id INTEGER, name TEXT, side TEXT, sort INTEGER);
CREATE TABLE owner_service(id INTEGER PRIMARY KEY, name TEXT, grp TEXT);
CREATE TABLE owner_service_item(id INTEGER PRIMARY KEY, service_id INTEGER, item TEXT, qty REAL, unit TEXT, ask TEXT, sizes TEXT);
INSERT INTO owner_service(id, name, grp) VALUES(7, 'Made-up fibre slab', 'cast');""")
for sid, no, day in ((901, 61, TODAY), (902, 62, TODAY), (903, 55, YDAY)):
    F.execute("INSERT INTO slip(id, series, day, state, slip_no, clinic_id, no_id_name) VALUES(?, 'xp', ?, 'ok', ?, '', 'Made-up')", (sid, day, no))
    F.execute("INSERT INTO slip_item(slip_id, kind, service_id, name, side, sort) VALUES(?, 'proc', 7, 'Made-up fibre slab', 'R', 1)", (sid,))
F.commit()
F.close()
import asset_register as ar                                          # noqa: E402
PR = sys.modules.get("procroom")
ck("A0 the real app loads; procroom.py mounted", lambda: PR is not None and PR.MOUNTED)
ck("A1 procroom.py carries S1238 (the keep door, the order card) on top of S1236", lambda: getattr(PR, "K_S1238", "") == "S1238" and getattr(PR, "K_S1236", "") == "S1236"
   and "s1238_keep" in ar.app.view_functions)
db = sqlite3.connect(os.environ["ASSETS_DB"], timeout=20)
db.row_factory = sqlite3.Row
for u, n, r in (("walk_own_s1238", "Walk owner", "owner"), ("walk_mgr_s1238", "Walk manager", "manager")):
    db.execute("INSERT INTO users(username, display_name, role, password_hash, active) VALUES(?,?,?,'x',1)", (u, n, r))
db.commit()
epoch = (db.execute("SELECT value FROM settings WHERE key='auth_epoch'").fetchone() or [""])[0]


def client(uname):
    c = ar.app.test_client()
    with c.session_transaction() as ss:
        ss["uid"] = db.execute("SELECT id FROM users WHERE username=?", (uname,)).fetchone()[0]
        ss["epoch"] = epoch
    return c


def T(h):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h)).replace("&amp;", "&").replace("&#39;", "'")


own, mgr = client("walk_own_s1238"), client("walk_mgr_s1238")
P = own.get("/procroom")
ck("P0 his Procedure room page draws", lambda: P.status_code == 200)
ck("C0 nothing under its reorder level: no order card", lambda: "id=s1238order" not in P.get_data(as_text=True))
cur = db.execute("INSERT INTO proc_item(name, unit, how, state, brands, aliases, reorder, sort) VALUES('Made-up cast 5 inch', 'roll', 'patient', 'active', '', '', 6, 99)")
iid = cur.lastrowid
db.execute("INSERT INTO proc_count(day, item_id, qty, by_whom, at) VALUES(?, ?, 2, 'walk', ?)", (TODAY, iid, TODAY + " 09:00:00"))
db.commit()
H = own.get("/procroom").get_data(as_text=True)
ck("C1 under its level (2 of 6): 'Order from Yuvika' with '1. Made-up cast 5 inch — 10 roll' (2 x 6 - 2); no rate in it",
   lambda: "id=s1238order" in H and "1. Made-up cast 5 inch — 10 roll" in H and "procedure room order" in H
   and "₹" not in H[H.find("id=s1238text"):H.find("</textarea>", H.find("id=s1238text"))], lambda: T(H[H.find("s1238order"):H.find("s1238order") + 700]))
ck("C2 no number for Yuvika: the send button off, saying why; Copy still there", lambda: "<button type=button class=btn disabled>Send from the reception phone</button>" in H
   and "No WhatsApp number for Yuvika on the Vendors page" in H and "id=s1238copy" in H)
PHONE = "9" + "0" * 8 + "3"                                          # made up at run time (no number in the repository)
db.execute("INSERT INTO vendors(name, phone) VALUES('Yuvika Surgicals', ?)", (PHONE,))
db.commit()
H = own.get("/procroom").get_data(as_text=True)
ck("C3 with her number: the button live; its script posts kind 'procroom' to Sanjeevni's door with her number, and keeps the order first",
   lambda: "id=s1238send" in H and "kind:'procroom'" in H and ('"91%s"' % PHONE) in H and "/finance/api/supplier-msg/queue" in H and "/procroom/order/keep" in H)
r1 = own.post("/procroom/order/keep", data={"text": "made-up order", "how": "copied"})
r2 = own.post("/procroom/order/keep", data={"text": "made-up order", "how": "sent"})
ck("K1 the order kept once a day for the same text (how becomes 'sent'); listed under the card", lambda: r1.get_json()["ok"] and r2.get_json()["id"] == r1.get_json()["id"]
   and db.execute("SELECT COUNT(*), MAX(how) FROM proc_wa_order").fetchone()[:] == (1, "sent") and "Orders kept:" in own.get("/procroom").get_data(as_text=True))
ck("K2 a manager may not keep an order (the owner's door)", lambda: mgr.post("/procroom/order/keep", data={"text": "x", "how": "sent"}).status_code in (302, 403))
if "--js" in ARGS and shutil.which("node"):
    sc = [s for s in re.findall(r"<script>(.*?)</script>", H, re.S) if "s1238text" in s]
    stub = r"""
var calls=[],els={},clicks={};function el(id,o){els[id]=Object.assign({id:id,textContent:'',value:'',disabled:false,addEventListener:function(e,fn){clicks[id]=fn;}},o||{});return els[id];}
el('s1238text',{value:'Dr Manoj Agarwal Clinic — procedure room order\nDate - 12-12-2026\n\n1. Made-up cast 5 inch — 10 roll'});el('s1238send');el('s1238copy');el('s1238said');
var document={getElementById:function(id){return els[id]||null;}};var navigator={};function FormData(){this.append=function(){};}function setTimeout(fn){fn();}
function fetch(u,o){calls.push([u,o&&o.method||'GET',o&&typeof o.body==='string'?o.body:'']);var a=u.indexOf('/queue')>0?{ok:true,id:9,status:'queued'}:(u.indexOf('/status')>0?{ok:true,status:'sent'}:{ok:true,id:1});
return Promise.resolve({status:200,json:function(){return Promise.resolve(a);}});}
"""
    js = stub + sc[0] + "\nclicks['s1238send']();globalThis.setTimeout(function(){console.log(JSON.stringify({calls:calls,said:els['s1238said'].textContent}));},100);\n" if sc else ""
    out = ""
    if js:
        p = os.path.join(WORK, "s1238.js")
        open(p, "w").write(js)
        rr = subprocess.run(["node", p], capture_output=True, text=True, timeout=60)
        out = rr.stdout.strip().splitlines()[-1] if rr.stdout.strip() else rr.stderr[-300:]
    try:
        O = json.loads(out)
    except ValueError:
        O = {}
    q = [x for x in O.get("calls", []) if "/queue" in x[0]]
    ck("J1 (node) the tap: the order kept first, then ONE POST {kind procroom, vendor, her number, the message}; 'Sent from the reception phone ✓'",
       lambda: O["calls"][0][0].endswith("/procroom/order/keep") and len(q) == 1 and json.loads(q[0][2])["kind"] == "procroom"
       and json.loads(q[0][2])["to"] == "91" + PHONE and json.loads(q[0][2])["vendor"] == "Yuvika Surgicals" and "10 roll" in json.loads(q[0][2])["text"]
       and O["said"] == "Sent from the reception phone ✓", lambda: out[:500])
red = [k for k, ok in RES.items() if not ok]
if EXPECT_RED:
    must = [k for k in RES if k not in GREEN_BOTH]
    wrong = [k for k in must if RES[k]] + [k for k in GREEN_BOTH if k in RES and not RES[k]]
    print("CONTROL: %d went red as they must" % len(must) if not wrong else "CONTROL WRONG: %s" % ",".join(wrong))
    sys.exit(0 if not wrong else 1)
print("WALK: %d green, %d red" % (len(RES) - len(red), len(red)))
sys.exit(0 if not red else 1)

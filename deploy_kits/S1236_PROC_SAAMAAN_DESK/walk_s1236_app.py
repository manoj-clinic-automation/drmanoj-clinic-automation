#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1236_app.py -- S1236_PROC_SAAMAAN_DESK on the REAL scan app: the live app folder copied into a scratch folder with the given
procroom.py (TO -- or the live one for the control), on a fresh database the app makes itself and a MADE-UP slip book (finance.db:
two X-ray/Proc slips of today with a made-up procedure; no patient, no clinic ID). Nothing leaves the process; the scratch is removed.
With --js and node on the path, the desk's script (/procroom/desk.js) is also run under node with a stub desk page and a stub fetch.

    python3 -B walk_s1236_app.py --live <the app folder> --shared <the shared folder> --files <folder holding procroom.py> [--expect-red] [--js]
"""
import os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]
ONE = ("procroom.py",)


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


LIVE, FILES = opt("--live", "/root/assetapp"), opt("--files")
EXPECT_RED = "--expect-red" in ARGS
GREEN_BOTH = ("A0", "M0", "P0", "S5")                                # green on the live file too: the app, yesterday, his page, no tomorrow

if "--inner" not in ARGS:
    work = tempfile.mkdtemp(prefix="s1236app_")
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
            if "NOT mounted" in l or "S1236" in l:
                print("  stderr (walk note): " + l[:200])
        sys.stdout.write(r.stdout)
        if r.returncode not in (0, 1) or os.environ.get("S1236_WALK_DEBUG"):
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
ck("A1 procroom.py carries S1236 (the day door, the desk's script, Fill now)", lambda: getattr(PR, "K_S1236", "") == "S1236"
   and "s1236_day" in ar.app.view_functions and "s1236_js" in ar.app.view_functions)
db = sqlite3.connect(os.environ["ASSETS_DB"], timeout=20)
db.row_factory = sqlite3.Row
for u, n, r in (("walk_own_s1236", "Walk owner", "owner"), ("walk_mgr_s1236", "Walk manager", "manager")):
    db.execute("INSERT INTO users(username, display_name, role, password_hash, active) VALUES(?,?,?,'x',1)", (u, n, r))
db.execute("INSERT OR REPLACE INTO settings(key, value) VALUES('proc.morning', 'on')")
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


own, mgr = client("walk_own_s1236"), client("walk_mgr_s1236")
M0 = own.get("/procroom/morning?day=%s" % YDAY).get_data(as_text=True)
ck("M0 Kal ke procedures opens on yesterday as before (slip 55)", lambda: "Kal ke procedures" in M0 and "data-slip=\"55\"" in M0, lambda: T(M0)[:300])
P0 = own.get("/procroom")
ck("P0 his Procedure room page draws", lambda: P0.status_code == 200)
J = own.get("/procroom/morning/api/day?day=%s" % TODAY).get_json(silent=True) or {}
ck("D1 the day door: today's two slips, both 'todo', todo_n 2", lambda: J.get("ok") and J.get("slips") == {"901": "todo", "902": "todo"} and J.get("todo_n") == 2, lambda: J)
H = mgr.get("/procroom/morning?day=%s&slip=902&back=%s" % (TODAY, urllib.parse.quote("/finance/slips/desk?day=" + TODAY))).get_data(as_text=True)
ck("S1 Shavez opens 'Saamaan' from the desk: TODAY's slip 62 alone ('Saamaan — slip 62'), its ref the only one, '‹ Wapas' to the desk",
   lambda: "Saamaan — slip 62" in H and H.count("name=refs") == 1 and 'value="xp:902"' in H and "data-slip=\"61\"" not in H
   and 'href="/finance/slips/desk?day=%s"' % TODAY in H and 'name=only value="62"' in H, lambda: T(H)[:500])
r = mgr.post("/procroom/morning/save", data={"day": TODAY, "refs": "xp:902", "only": "62", "back": "/finance/slips/desk?day=" + TODAY})
ck("S2 Save: back to the desk; slip 62 saved, 61 untouched", lambda: r.status_code == 302 and r.headers.get("Location", "").endswith("/finance/slips/desk?day=" + TODAY)
   and db.execute("SELECT COUNT(*) FROM proc_use_slip WHERE slip_ref='xp:902' AND voided_at=''").fetchone()[0] == 1
   and db.execute("SELECT COUNT(*) FROM proc_use_slip WHERE slip_ref='xp:901'").fetchone()[0] == 0, lambda: r.headers.get("Location"))
J2 = mgr.get("/procroom/morning/api/day?day=%s" % TODAY).get_json(silent=True) or {}
ck("D2 the door now: 902 'filled', 901 'todo', todo_n 1", lambda: J2.get("slips") == {"901": "todo", "902": "filled"} and J2.get("todo_n") == 1, lambda: J2)
r = mgr.post("/procroom/morning/save", data={"day": TODAY, "refs": "xp:902", "only": "62", "back": "https://elsewhere.invalid/x"})
ck("S3 a 'back' to another site is never followed (the screen of that slip instead)", lambda: "elsewhere" not in r.headers.get("Location", "") and "slip=902" in r.headers.get("Location", ""),
   lambda: r.headers.get("Location"))
ck("S4 a slip not on that day: a plain line, nothing to save", lambda: "nahi mili" in T(mgr.get("/procroom/morning?day=%s&slip=903" % TODAY).get_data(as_text=True)))
ck("S5 a day after today is never opened (tomorrow falls back to yesterday)", lambda: "data-slip=\"55\"" in own.get("/procroom/morning?day=%s" % (
    datetime.date.today() + datetime.timedelta(days=1)).isoformat()).get_data(as_text=True))
db.execute("INSERT OR REPLACE INTO settings(key, value) VALUES('proc.morning', 'off')")
db.commit()
ck("G1 the door refuses a manager while the screen is off for the staff (no slips)", lambda: "slips" not in (mgr.get("/procroom/morning/api/day").get_json(silent=True) or {"slips": 1}))
db.execute("INSERT OR REPLACE INTO settings(key, value) VALUES('proc.morning', 'on')")
db.commit()
ck("G2 the door without a login: 401", lambda: ar.app.test_client().get("/procroom/morning/api/day").status_code == 401)
P = own.get("/procroom").get_data(as_text=True)
ck("F1 his page: 'Fill now' with today's slip 61 still to fill (a link to it alone) and yesterday's day (1)",
   lambda: "id=s1236fill" in P and ("slip=901" in P) and ("slip=902" not in P) and ("Slip 61" in P) and ("(1)" in T(P[P.find("id=s1236fill"):P.find("id=s1236fill") + 1500])),
   lambda: T(P[P.find("s1236fill") - 10:P.find("s1236fill") + 900]))
JS = ar.app.test_client().get("/procroom/desk.js")
ck("J0 the desk's script is served (JavaScript, no login needed, no data in it)", lambda: JS.status_code == 200 and "javascript" in JS.headers.get("Content-Type", "")
   and "/scanapp/procroom/morning/api/day" in JS.get_data(as_text=True))
if "--js" in ARGS and shutil.which("node"):
    stub = r"""
var calls=[],els={};function mk(tag){var e={tagName:tag,children:[],style:{},textContent:'',className:'',attrs:{},parentNode:null,
appendChild:function(c){c.parentNode=this;this.children.push(c);return c;},removeChild:function(c){this.children=this.children.filter(function(x){return x!==c;});},
insertBefore:function(c){c.parentNode=this;this.children.push(c);},getAttribute:function(n){return this.attrs[n];},setAttribute:function(n,v){this.attrs[n]=v;},
querySelector:function(q){var all=[];(function walk(n){n.children.forEach(function(k){all.push(k);walk(k);});})(this);
 if(q==='a.s1236')return all.filter(function(k){return k.tagName==='a'&&k.className==='s1236';})[0]||null;if(q==='.t')return all.filter(function(k){return k.className==='t';})[0]||null;return null;},
querySelectorAll:function(q){return this.children.filter(function(k){return k.className==='lr'&&k.attrs['data-sid'];});}};return e;}
var lx=mk('div');els.lx=lx;var ds=mk('select');ds.value='DAY';ds.addEventListener=function(){};els.day=ds;var miss=mk('div');var par=mk('div');par.appendChild(miss);els.missing=miss;
function row(sid){var r=mk('div');r.className='lr';r.attrs['data-sid']=sid;var t=mk('span');t.className='t';r.appendChild(t);lx.appendChild(r);return r;}
var r1=row('901'),r2=row('902'),r3=row('777');
var document={getElementById:function(id){return els[id]||null;},createElement:function(t){return mk(t);},addEventListener:function(){},hidden:false};
function MutationObserver(){this.observe=function(){};}function setInterval(){}function setTimeout(fn){return 0;}function clearTimeout(){}
function fetch(u,o){calls.push(u);return Promise.resolve({json:function(){return Promise.resolve({ok:true,day:'DAY',slips:{'901':'todo','902':'filled'},todo_n:1});}});}
"""
    end = r"""
globalThis.setTimeout(function(){var a1=r1.querySelector('a.s1236'),a2=r2.querySelector('a.s1236'),a3=r3.querySelector('a.s1236');
console.log(JSON.stringify({calls:calls,a1:a1&&[a1.textContent,a1.href],a2:a2&&[a2.textContent,a2.href],a3:!!a3,strip:par.children.filter(function(k){return k.id==='s1236strip';}).map(function(k){return k.textContent;})}));},50);
"""
    p = os.path.join(WORK, "desk.js")
    open(p, "w").write(stub + JS.get_data(as_text=True).replace("strip.id='s1236strip';", "strip.id='s1236strip';") + end)
    rr = subprocess.run(["node", p], capture_output=True, text=True, timeout=60)
    out = rr.stdout.strip().splitlines()[-1] if rr.stdout.strip() else rr.stderr[-300:]
    try:
        O = json.loads(out)
    except ValueError:
        O = {}
    ck("J1 (node) on a stub desk: 'Saamaan' on slip 901 and 'Saamaan ✓' on 902, each to that slip alone and back to the desk; nothing on 777; 'Saamaan baaki 1'",
       lambda: O["calls"] == ["/scanapp/procroom/morning/api/day?day=DAY"] and O["a1"][0] == "Saamaan" and O["a2"][0] == "Saamaan ✓"
       and O["a1"][1] == "/scanapp/procroom/morning?day=DAY&slip=901&back=" + urllib.parse.quote("/finance/slips/desk?day=DAY", safe="")
       and O["a3"] is False and O["strip"] == ["Saamaan baaki 1"], lambda: out[:600])
red = [k for k, ok in RES.items() if not ok]
if EXPECT_RED:
    must = [k for k in RES if k not in GREEN_BOTH]
    wrong = [k for k in must if RES[k]] + [k for k in GREEN_BOTH if k in RES and not RES[k]]
    print("CONTROL: %d went red as they must" % len(must) if not wrong else "CONTROL WRONG: %s" % ",".join(wrong))
    sys.exit(0 if not wrong else 1)
print("WALK: %d green, %d red" % (len(RES) - len(red), len(red)))
sys.exit(0 if not red else 1)

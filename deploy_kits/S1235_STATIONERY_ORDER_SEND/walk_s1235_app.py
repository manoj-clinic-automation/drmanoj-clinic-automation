#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1235_app.py -- S1235_STATIONERY_ORDER_SEND on the REAL scan app: the live app folder copied into a scratch folder with the given
stationery.py (TO -- or the live one for the control), on a fresh database the app makes itself. MADE-UP rows only (a made-up regular item,
Variety Stationers with a made-up number built at run time; no patient). Nothing leaves the process; the scratch is removed.
With --js and node on the path, the page's own script is also run under node with a stub page and a stub fetch (the click, the order
kept first, the door's POST, the status read) -- the cloud proof; the box runs without --js.

    python3 -B walk_s1235_app.py --live <the app folder> --shared <the shared folder> --files <folder holding stationery.py> [--expect-red] [--js]
"""
import os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]
ONE = ("stationery.py",)


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


LIVE, FILES = opt("--live", "/root/assetapp"), opt("--files")
EXPECT_RED = "--expect-red" in ARGS
GREEN_BOTH = ("A0", "O0", "K0", "K1")                                # green on the live file too: the app, the order page, the keep

if "--inner" not in ARGS:
    work = tempfile.mkdtemp(prefix="s1235app_")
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
            if "NOT mounted" in l:
                print("  stderr (walk note): " + l[:200])
        sys.stdout.write(r.stdout)
        if r.returncode not in (0, 1) or os.environ.get("S1235_WALK_DEBUG"):
            print(r.stderr[-4000:])
        sys.exit(r.returncode)
    finally:
        shutil.rmtree(work, ignore_errors=True)

APPD = ARGS[ARGS.index("--inner") + 1]
WORK = ARGS[ARGS.index("--inner") + 2]
_me = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") not in (_me, os.path.abspath("."))]
sys.path.insert(0, APPD)
import json                                                          # noqa: E402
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
F.close()
import asset_register as ar                                          # noqa: E402
ST = sys.modules.get("stationery")
ck("A0 the real app loads; stationery.py mounted", lambda: ST is not None and ST.MOUNTED)
dbp = os.environ["ASSETS_DB"]
db = sqlite3.connect(dbp, timeout=20)
db.row_factory = sqlite3.Row
db.execute("INSERT INTO users(username, display_name, role, password_hash, active) VALUES('walk_own_s1235','Walk owner','owner','x',1)")
db.execute("INSERT INTO stationery_item(name, unit, low_level, active) VALUES('Made-up A4 pack', 'pack', 5, 1)")
PHONE = "9" + "0" * 8 + "7"                                          # made up at run time (no number in the repository)
db.commit()
epoch = (db.execute("SELECT value FROM settings WHERE key='auth_epoch'").fetchone() or [""])[0]
c = ar.app.test_client()
with c.session_transaction() as ss:
    ss["uid"] = db.execute("SELECT id FROM users WHERE username='walk_own_s1235'").fetchone()[0]
    ss["epoch"] = epoch


def T(h):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h)).replace("&amp;", "&").replace("&#39;", "'")


P0 = c.get("/stationery/order")
H0 = P0.get_data(as_text=True)
ck("O0 the demand order page draws for the owner", lambda: P0.status_code == 200 and "Demand order — Variety Stationers" in H0)
ck("N1 no number for Variety on the Vendors page: the button stays off and says why ('No WhatsApp number for Variety Stationers')",
   lambda: "id=s1235send" not in H0 and "No WhatsApp number for Variety Stationers on the Vendors page" in T(H0), lambda: T(H0)[-600:])
db.execute("INSERT INTO vendors(name, phone) VALUES('Variety Stationers', ?)", (PHONE,))
db.commit()
H = c.get("/stationery/order").get_data(as_text=True)
ck("B1 with its number: the button is live ('Send from the reception phone', id s1235send) with its line",
   lambda: "<button type=button class=b1 id=s1235send>Send from the reception phone</button>" in H
   and "Goes on WhatsApp from the reception phone to Variety Stationers; the order is kept first." in H)
ck("B2 its script posts to Sanjeevni's door with kind 'stationery', the supplier and its number (91 + the ten digits)",
   lambda: "/finance/api/supplier-msg/queue" in H and "kind:'stationery'" in H and 'VEND="Variety Stationers"' in H and ('TO="91%s"' % PHONE) in H)
ck("B3 it reads the door's status (sent / failed) and keeps the order first (keep('sent'", lambda: "/finance/api/supplier-msg/status?id=" in H and "keep('sent'" in H)
iid = db.execute("SELECT id FROM stationery_item WHERE name='Made-up A4 pack'").fetchone()[0]
r = c.post("/stationery/order/keep", data={"t%d" % iid: "1", "q%d" % iid: "5", "text": "made-up order", "how": "copied"})
ck("K0 Copy still keeps the order (how 'copied')", lambda: r.get_json().get("ok") and db.execute("SELECT how FROM stk_order ORDER BY id DESC").fetchone()[0] == "copied")
r = c.post("/stationery/order/keep", data={"t%d" % iid: "1", "q%d" % iid: "5", "text": "made-up order", "how": "sent"})
ck("K1 Send keeps it too (the same order once a day; how becomes 'sent')", lambda: r.get_json().get("ok")
   and db.execute("SELECT COUNT(*), MAX(how) FROM stk_order").fetchone()[:] == (1, "sent"))
if "--js" in ARGS and shutil.which("node"):
    sc = [s for s in re.findall(r"<script>(.*?)</script>", H, re.S) if "s1235send" in s]
    stub = r"""
var calls=[],els={},clicks={};function el(id,o){els[id]=Object.assign({id:id,textContent:'',value:'',disabled:false,addEventListener:function(e,fn){clicks[id]=fn;}},o||{});return els[id];}
var row={getAttribute:function(n){return {'data-name':'Made-up A4 pack','data-lab':'0','data-num':'0'}[n];},querySelector:function(q){return q.indexOf('checkbox')>=0?{checked:true}:{value:'5'};}};
el('s1215form',{action:'/scanapp/stationery/order/keep',querySelectorAll:function(){return [row];}});el('s1215msgbox');el('s1215text');el('s1215how');el('s1215kept');el('s1215copy');el('s1215print');el('s1235send');el('s1235said');
var document={getElementById:function(id){return els[id]||null;}};var window={print:function(){}};var navigator={};function alert(m){calls.push(['alert',m]);}
function FormData(f){this.f=f;}function setTimeout(fn){fn();}
function fetch(u,o){calls.push([u,o&&o.method||'GET',o&&o.body&&typeof o.body==='string'?o.body:'']);var a=u.indexOf('/queue')>0?{ok:true,id:7,status:'queued'}:(u.indexOf('/status')>0?{ok:true,status:'sent'}:{ok:true,lines:1,word:''});
return Promise.resolve({status:200,json:function(){return Promise.resolve(a);}});}
"""
    js = stub + sc[0] + r"""
clicks['s1235send']();setTimeout(function(){},0);
globalThis.setTimeout(function(){console.log(JSON.stringify({calls:calls,said:els['s1235said'].textContent,dis:els['s1235send'].disabled}));},100);
""" if sc else ""
    out = ""
    if js:
        p = os.path.join(WORK, "s1235.js")
        open(p, "w").write(js)
        rr = subprocess.run(["node", p], capture_output=True, text=True, timeout=60)
        out = rr.stdout.strip().splitlines()[-1] if rr.stdout.strip() else rr.stderr[-300:]
    try:
        J = json.loads(out)
    except ValueError:
        J = {}
    q = [x for x in J.get("calls", []) if "/queue" in x[0]]
    ck("J1 (node) the click: the order kept first, then ONE POST to the door with kind/vendor/number/the message; 'Sent from the reception phone ✓'",
       lambda: J["calls"][0][0] == "/scanapp/stationery/order/keep" and len(q) == 1 and q[0][1] == "POST"
       and json.loads(q[0][2]) == {"kind": "stationery", "vendor": "Variety Stationers", "to": "91" + PHONE,
                                   "text": json.loads(q[0][2])["text"]} and "Made-up A4 pack — 5" in json.loads(q[0][2])["text"]
       and J["said"] == "Sent from the reception phone ✓" and J["dis"] is True, lambda: out[:600])
red = [k for k, ok in RES.items() if not ok]
if EXPECT_RED:
    must = [k for k in RES if k not in GREEN_BOTH]
    wrong = [k for k in must if RES[k]] + [k for k in GREEN_BOTH if k in RES and not RES[k]]
    print("CONTROL: %d went red as they must" % len(must) if not wrong else "CONTROL WRONG: %s" % ",".join(wrong))
    sys.exit(0 if not wrong else 1)
print("WALK: %d green, %d red" % (len(RES) - len(red), len(red)))
sys.exit(0 if not red else 1)

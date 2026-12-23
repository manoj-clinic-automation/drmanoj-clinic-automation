#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1567.py -- S1567_SLIP_PHOTO_COLLECT (NK Pathology, session 759, 23-Dec-2026): the slip photo on the collectors' pages, through the real Flask mounts on
MADE-UP databases.   python3 -B walk_s1567.py <to/> <the other live lab files> <home_frame.py>  -> CONTROL, MUTANTS, WALK n/m last. Every name and number is made up."""
import base64
import datetime as dt
import json
import os
import re
import sqlite3
import sys
import tempfile

KDIR = os.path.dirname(os.path.abspath(__file__))
MUT = (
    ("lab_slip.py", "    if not (may_collect_add(u) or may_add(u)):\n        return bad(\"This is not for this login.\", 403)\n", ""),
    ("lab_slip.py", "or who in ((r[1] or \"\").lower(), (r[2] or \"\").lower())):", "or True):"),
    ("lab_slip.py", "        body[\"cid\"] = r[0]\n", ""),
    ("lab_slip.py", "    for i in _collect_ids(c, d):\n", "    for i in []:\n"),
    ("lab_slip.py", "if(!d&&!b._sla){", "if(false){"),
    ("lab_slip.py", " if(b._slc){delete b.confirm;delete b._slc}\n", ""),
    ("lab_slip.py", "    return on() and bool(u) and (LC.may_dth(u) or LC.may_collect(u))", "    return bool(u) and (LC.may_dth(u) or LC.may_collect(u))"),
    ("lab_slip.py", "    old = [x for x in rows(c, MOST) if x[\"cid\"] == cid]\n", "    old = []\n"),
)


import shutil as _sh
NODE = _sh.which("node") or _sh.which("nodejs")
if not NODE:                                                               # the JS behaviour is proven only where a node is there (the VM); the server walks the rest
    MUT = tuple(m for m in MUT if "b._sla" not in m[1] and "b._slc" not in m[1])


def runs():
    import shutil
    import subprocess
    new, live, frame, top = [os.path.abspath(x) for x in sys.argv[1:4]] + [tempfile.mkdtemp(prefix="w1567m_")]
    say = lambda d: subprocess.run([sys.executable, "-W", "ignore", "-B", os.path.abspath(__file__), d, live, frame, "--one"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT).stdout.decode("utf-8", "replace")      # noqa: E731
    last = lambda t: ([z for z in t.splitlines() if z.startswith("ONE ")] or ["ONE none"])[-1][4:]      # noqa: E731
    r = say(new)
    print(r)
    d = os.path.join(top, "old"); shutil.copytree(new, d)
    shutil.copy(os.path.join(KDIR, "was", "lab_slip.py"), d)
    c = last(say(d))
    red = 0
    for i, (fn, a, b) in enumerate(MUT):
        d = os.path.join(top, "m%d" % i); shutil.copytree(new, d)
        s = open(os.path.join(d, fn), encoding="utf-8").read()
        if s.count(a) != 1:
            print("MUTANT %d not found (%d)" % (i, s.count(a))); continue
        open(os.path.join(d, fn), "w", encoding="utf-8").write(s.replace(a, b))
        z = last(say(d))
        if "/" in z and z.split("/")[0] != z.split("/")[1]:
            red += 1
        else:
            print("MUTANT %d is %s: %s" % (i, z, a[:80]))
    shutil.rmtree(top, ignore_errors=True)
    print("CONTROL %s" % ("red" if "/" in c and c.split("/")[0] != c.split("/")[1] else "GREEN (proves nothing) %s" % c))
    print("MUTANTS %d/%d red" % (red, len(MUT)))
    print("WALK %s" % last(r))


if "--one" not in sys.argv:
    runs()
    raise SystemExit(0)
TO, LIVE = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
TMP = tempfile.mkdtemp(prefix="w1567_")
os.makedirs(os.path.join(TMP, "dth"))
os.environ.update(HOME_FRAME=os.path.abspath(sys.argv[3]), CONSOLE_ATT_DIR=TMP, S1321_OFF=os.path.join(TMP, "no1321"), LAB_HOME=TMP, LAB_DB=os.path.join(TMP, "lab.db"), LAB_DTH_DB=os.path.join(TMP, "dth", "lab.db"),
                  LAB_KEYS=os.path.join(TMP, "none"), FIN_DB=os.path.join(TMP, "finance.db"), LAB_MASTERS_SRC=KDIR + "/made/masters_sources.json", LAB_PUSH_STUB=os.path.join(TMP, "p.jsonl"),
                  LAB_BEAT=os.path.join(TMP, "beat.json"), TILE_GRANTS_FILE=os.path.join(TMP, "grants.json"), LAB_STAFF_FRESH="0", LAB_CRIT_EVERY="0")
sys.path.insert(0, LIVE)
sys.path.insert(0, TO)
RES = []


def safe(name, fn):
    try:
        ok, why = fn()
    except Exception as ex:                                                # noqa: BLE001
        ok, why = False, "%s: %s" % (type(ex).__name__, ex)
    RES.append(bool(ok))
    print("%s %-4s %s" % ("GREEN" if ok else "RED  ", name, "" if ok else str(why)[:1200]))


IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
D0 = dt.datetime.now(IST).date()
iso = lambda k: (D0 - dt.timedelta(days=k)).isoformat()                    # noqa: E731
f = sqlite3.connect(os.environ["FIN_DB"], check_same_thread=False)
f.execute("CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT, note TEXT)")
SET = [("darpan.owners", "manoj"), ("lab.staff.on", "1"), ("lab.staff.logins", "ranjit,sukhveer,sandeep,surendra"), ("lab.journey.on", "1"), ("lab.collect.on", "1"), ("lab.journey.since", iso(25)),
       ("lab.journey.lead", "labmate"), ("lab.backlog.cut", iso(25)), ("lab.backlog.until", iso(-5)), ("lab.staff.since", iso(12)), ("lab.desk.logins", "bhawna"), ("lab.reception.logins", "shivani,alisha,shavez"),
       ("lab.dth.logins", "sandeep,surendra"), ("lab.collect.logins", "vikky,ranjit"), ("lab.centre.logins", "vikky,ranjit")]
f.executemany("INSERT INTO setting VALUES (?,?,NULL)", SET)
f.execute("CREATE TABLE patient_ref (id INTEGER PRIMARY KEY, clinic_id TEXT NOT NULL UNIQUE, name TEXT, mobile TEXT, merged_into INTEGER)")
f.commit()
WHO = {"user": "sandeep"}
fa = type(sys)("finance_app")
fa.current_user = lambda: {"user": WHO["user"]} if WHO["user"] else {}
sys.modules["finance_app"] = fa
with open(os.path.join(LIVE, "lab_reader.py"), encoding="utf-8") as fh:
    SCHEMA = re.search(r'SCHEMA = """(.*?)"""', fh.read(), re.S).group(1)
for p in (os.environ["LAB_DB"], os.environ["LAB_DTH_DB"]):
    x = sqlite3.connect(p)
    x.executescript(SCHEMA)
    have = [r[1] for r in x.execute("PRAGMA table_info(bills)")]
    for col in ("req_no", "clinic_id"):
        if col not in have:
            x.execute("ALTER TABLE bills ADD COLUMN %s TEXT" % col)
    x.executescript("CREATE TABLE IF NOT EXISTS lm_master (tbl TEXT NOT NULL, i INTEGER NOT NULL, row TEXT, PRIMARY KEY (tbl, i));CREATE TABLE IF NOT EXISTS lm_master_meta (k TEXT PRIMARY KEY, v TEXT);")
    x.commit()
    x.close()
with open(os.environ["LAB_BEAT"], "w", encoding="utf-8") as fh:
    json.dump({"received_ts": 0}, fh)
from flask import Flask                                                   # noqa: E402

import lab_door                                                           # noqa: E402
import lab_journey as J                                                   # noqa: E402

app = Flask("w1567")
lab_door.init(app, lambda: f)
cl = app.test_client()
JPG = "data:image/jpeg;base64," + base64.b64encode(b"\xff\xd8\xff\xe0" + b"made-up photo " * 200).decode()


def q(sql, *a):
    c = sqlite3.connect(os.environ["LAB_DB"])
    try:
        return c.execute(sql, a).fetchall()
    finally:
        c.close()


def as_(u):
    WHO["user"] = u


def post(u, path, body):
    as_(u)
    r = cl.post(path, data=json.dumps(body), content_type="application/json")
    return r.status_code, (r.get_json(silent=True) or {})


ST = {}


def c01():
    as_("sandeep")
    r = cl.get("/finance/lab/dth")
    h = r.get_data(as_text=True)
    i, k = h.find("स्लिप की फोटो"), h.find("cpost({a:'dth_save'")
    return r.status_code == 200 and h.count("onclick='slColF(this)'") == 1 and 0 < i < k and "function slColF" in h and "s1567no" in h, (r.status_code, h.count("slColF"), i, k)


def c02():
    s, j = post("sandeep", "/finance/lab/c/api", {"a": "dth_save", "kind": "dth_opd", "slip": "7712", "receipt": "345", "urgent": 0})
    row = q("SELECT id FROM lab_collect WHERE who='sandeep' ORDER BY id DESC LIMIT 1")
    ST["cid"] = row[0][0] if row else None
    return s == 200 and j.get("ok") and j.get("cid") == ST["cid"] and ST["cid"], (s, j, row)


def c03():
    s, j = post("sandeep", "/finance/lab/slip/do", {"a": "add", "cid": ST["cid"], "img": JPG})
    r = q("SELECT collect_id, who, sample_id, bkey FROM lab_slip WHERE gone_at IS NULL")
    ok = s == 200 and j.get("ok") and r == [(ST["cid"], "sandeep", None, None)] and len([x for x in os.listdir(os.path.join(os.environ["LAB_HOME"], "slips"))]) == 1
    return ok, (s, j, r)


def c04():
    s, j = post("vikky", "/finance/lab/slip/do", {"a": "add", "cid": ST["cid"], "img": JPG})
    s2, j2 = post("ravi", "/finance/lab/slip/do", {"a": "add", "cid": ST["cid"], "img": JPG})
    return s == 403 and s2 == 403 and len(q("SELECT 1 FROM lab_slip WHERE gone_at IS NULL")) == 1, (s, j, s2, j2)


def c05():
    s, j = post("sandeep", "/finance/lab/slip/do", {"a": "add", "cid": ST["cid"], "img": JPG})
    live_ = q("SELECT id FROM lab_slip WHERE gone_at IS NULL")
    gone = q("SELECT gone_why FROM lab_slip WHERE gone_at IS NOT NULL")
    return s == 200 and len(live_) == 1 and gone == [("replaced",)] and len(os.listdir(os.path.join(os.environ["LAB_HOME"], "slips"))) == 1, (s, live_, gone)


def c06():
    import lab_slip as SL
    c = J.con()
    try:
        before = SL.of(c, {"sid": 9901, "bkey": None})
        c.execute("UPDATE lab_collect SET sample_id=9901, bkey='labpc|26209999' WHERE id=?", (ST["cid"],))
        c.commit()
        try:
            from flask import g as _g                                     # noqa: F401
        except Exception:                                                  # noqa: BLE001
            pass
        a = SL.of(c, {"sid": 9901, "bkey": None})
        b = SL.of(c, {"sid": None, "bkey": "labpc|26209999"})
        z = SL.of(c, {"sid": 9902, "bkey": "labpc|1"})
    finally:
        c.close()
    return before is None and a and b and a["id"] == b["id"] and a["cid"] == ST["cid"] and z is None, (before, a, b, z)


def c07():
    s, j = post("sandeep", "/finance/lab/c/api", {"a": "dth_save", "kind": "dth_ipd", "ipd": "5512", "urgent": 0})
    s2, j2 = post("vikky", "/finance/lab/slip/do", {"a": "add", "sid": 1, "img": JPG})
    return s == 200 and j.get("ok") and j.get("cid") and j["cid"] != ST["cid"] and s2 == 403, (s, j, s2, j2)


def c08():
    import lab_slip as SL
    h = "<html><head><style></style></head><body><button class='big dark' onclick=\"cpost({a:'taken',id:41,q:1,wid:'j41'},this)\">सैंपल लिया</button>" \
        "<button class='big dark' onclick=\"cpost({a:'taken',id:42,q:1,wid:'j42'},this)\">सैंपल लिया</button></body></html>"
    from flask import Response
    r = SL._collect_page(Response(h, mimetype="text/html"))
    t = r.get_data(as_text=True)
    return t.count("data-c='41' onclick='slColR(this)'") == 1 and t.count("data-c='42' onclick='slColR(this)'") == 1 and t.find("data-c='41'") < t.find("id:41,") and "function slColR" in t, t[:400]


def c09():
    f.execute("UPDATE setting SET value='0' WHERE key='lab.slip.on'") if f.execute("SELECT 1 FROM setting WHERE key='lab.slip.on'").fetchone() else f.execute("INSERT INTO setting VALUES ('lab.slip.on','0',NULL)")
    f.commit()
    try:
        as_("sandeep")
        h = cl.get("/finance/lab/dth").get_data(as_text=True)
        s, j = post("sandeep", "/finance/lab/slip/do", {"a": "add", "cid": ST["cid"], "img": JPG})
    finally:
        f.execute("UPDATE setting SET value='1' WHERE key='lab.slip.on'")
        f.commit()
    return "slColF" not in h and s == 403, (h.count("slColF"), s, j)


def c10():
    import lab_slip as SL
    c = J.con()
    try:
        c.execute("UPDATE lab_slip SET at=? WHERE gone_at IS NULL", (iso(9) + " 10:00:00",))
        c.execute("UPDATE lab_collect SET kind='centre'")                 # S1569: a DTH patient's photo is kept until DTH has paid -- this check is of every other photo
        c.commit()
        d, k, left = SL.purge(c, 7)
    finally:
        c.close()
    return d >= 1 and not q("SELECT 1 FROM lab_slip WHERE gone_at IS NULL") and not os.listdir(os.path.join(os.environ["LAB_HOME"], "slips")), (d, k, left)


def c11():
    s, j = post("sandeep", "/finance/lab/c/api", {"a": "nothing"})
    js = __import__("lab_slip").JS_C
    return "cid" not in j and "b.confirm" in js and "_slc" in js, (s, j)


JS_T = r"""
var calls=[];var send=function(b){calls.push(JSON.parse(JSON.stringify(b)));return Promise.resolve({ok:true,cid:77})};
var slPick=function(cb){cb('data:img')};var slPost=function(b,ok,no){calls.push({post:b});ok({ok:true})};
var sessionStorage={getItem:function(){return null},setItem:function(){},removeItem:function(){}};
%JS%
(async function(){var out=[];
 var b={a:'dth_save',kind:'dth_opd'};var r1=await send(b);out.push(!!(r1&&r1.warn)&&calls.length===0);
 b.confirm=1;var r2=await send(b);out.push(calls.length===1&&calls[0].a==='dth_save'&&!('confirm' in calls[0]));
 calls=[];var w={dataset:{},lastChild:{}};slColF(w);var r3=await send({a:'dth_save',kind:'dth_ipd'});out.push(calls.length===2&&calls[1].post&&calls[1].post.cid===77&&calls[1].post.img==='data:img');
 calls=[];slColR({dataset:{c:'41'},lastChild:{}});await send({a:'taken',id:41});out.push(calls.length===2&&calls[1].post.cid===41);
 calls=[];await send({a:'seen',id:5});out.push(calls.length===1);
 calls=[];var b5={a:'dth_save',kind:'dth_ipd',confirm:1};_slF=null;await send(b5);out.push(calls.length===0);
 console.log(out.every(function(x){return x})?'JSOK':'JSBAD '+JSON.stringify(out))})();
"""


def c12():
    if not NODE:
        return True, ""
    import subprocess
    js = JS_T.replace("%JS%", __import__("lab_slip").JS_C)
    p = os.path.join(TMP, "t.js")
    open(p, "w", encoding="utf-8").write(js)
    o = subprocess.run([NODE, p], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=60).stdout.decode("utf-8", "replace").strip()
    return o == "JSOK", o[-300:]


for nm, fn in (("C01", c01), ("C02", c02), ("C03", c03), ("C04", c04), ("C05", c05), ("C06", c06), ("C07", c07), ("C08", c08), ("C09", c09), ("C10", c10), ("C11", c11), ("C12", c12)):
    safe(nm, fn)
print("ONE %d/%d" % (sum(RES), len(RES)))

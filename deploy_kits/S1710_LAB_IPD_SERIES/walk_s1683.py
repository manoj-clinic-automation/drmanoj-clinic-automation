#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1683.py <to> <live> [--one] -- S1683_LAB_HELD_SLIP_PHOTO (NK Pathology, session 798, 26-Dec-2026). Made-up data only (no patient of the lab):
a lab.db in Labmate's own shape (lab_reader.py's SCHEMA from <live>), the real lab pages mounted by the real lab_door.py from <to> then <live>, every
Save and photo through the real route. The 26-Dec case: reception saves a Dr Mehta slip with a photo and a balance before Labmate has its bill -> S1619
writes it 'on its way' (held); the photo must go to that entry; when the sample comes it is given its Lab No. and the card shows Slip ✓.
H01-H10. Without --one: the walk on <to>, the CONTROL (was/lab_slip.py, must go red), the MUTANTS (each must go red), then 'WALK n/m' last."""
import base64
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile

KDIR = os.path.dirname(os.path.abspath(__file__))
NODE = shutil.which("node") or shutil.which("nodejs")
MUT = (
    ("lab_slip.py", "if(j.held){var gh=", "if(false){var gh="),
    ("lab_slip.py", "slPost({a:'add',cid:j.held,img:_slip},gh,", "slPost({a:'add',cid:0,img:_slip},gh,"),
    ("lab_slip.py", "            if d is None and r.get(\"cid\"):", "            if False:"),
    ("lab_slip.py", "    if not x or x[2] or x[6] == \"cancelled\":", "    if not x:"),
    ("lab_slip.py", "    return None, \"On its way · %s\"", "    return None, \"The entry was cancelled\" or \"%s\""),
    ("lab_slip.py", "    if x[0]:\n        s = J.sample(c, x[0])", "    if False:\n        s = J.sample(c, x[0])"),
)
if not NODE:                                                               # the page's script is proven only where a node is (the PC); the box has none
    MUT = tuple(m for m in MUT if "j.held" not in m[1])


def runs():
    new, live = [os.path.abspath(x) for x in sys.argv[1:3]]
    top = tempfile.mkdtemp(prefix="w1683m_")
    say = lambda d: subprocess.run([sys.executable, "-W", "ignore", "-B", os.path.abspath(__file__), d, live, "--one"], stdout=subprocess.PIPE,      # noqa: E731
                                   stderr=subprocess.STDOUT).stdout.decode("utf-8", "replace")
    last = lambda t: ([z for z in t.splitlines() if z.startswith("ONE ")] or ["ONE none"])[-1][4:]      # noqa: E731
    red = lambda z: "/" in z and z.split("/")[0] != z.split("/")[1]      # noqa: E731
    r = say(new)
    print(r)
    d = os.path.join(top, "old")
    shutil.copytree(new, d)
    shutil.copy(os.path.join(KDIR, "was", "lab_slip.py"), d)
    c = last(say(d))
    n = 0
    for i, (fn, a, b) in enumerate(MUT):
        d = os.path.join(top, "m%d" % i)
        shutil.copytree(new, d)
        s = open(os.path.join(d, fn), encoding="utf-8").read()
        if s.count(a) != 1:
            print("MUTANT %d not found (%d)" % (i, s.count(a)))
            continue
        open(os.path.join(d, fn), "w", encoding="utf-8").write(s.replace(a, b))
        z = last(say(d))
        if red(z):
            n += 1
        else:
            print("MUTANT %d is %s: %s" % (i, z, a[:80]))
    shutil.rmtree(top, ignore_errors=True)
    print("CONTROL %s" % ("red" if red(c) else "GREEN (proves nothing) %s" % c))
    print("MUTANTS %d/%d red" % (n, len(MUT)))
    print("WALK %s" % last(r))


if "--one" not in sys.argv:
    runs()
    raise SystemExit(0)

TO, LIVE = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
TMP = tempfile.mkdtemp(prefix="w1683_")
os.makedirs(os.path.join(TMP, "dth"))
os.makedirs(os.path.join(TMP, "_off"))
os.environ.update(CONSOLE_ATT_DIR=TMP, S1321_OFF=os.path.join(TMP, "no1321"), LAB_HOME=TMP, LAB_DB=os.path.join(TMP, "lab.db"),
                  LAB_DTH_DB=os.path.join(TMP, "dth", "lab.db"), LAB_KEYS=os.path.join(TMP, "none"), FIN_DB=os.path.join(TMP, "finance.db"),
                  LAB_PUSH_STUB=os.path.join(TMP, "p.jsonl"), LAB_BEAT=os.path.join(TMP, "beat.json"), TILE_GRANTS_FILE=os.path.join(TMP, "grants.json"),
                  LAB_STAFF_FRESH="0", LAB_CRIT_EVERY="0", LAB_RPY=sys.executable)
sys.path.insert(0, LIVE)
sys.path.insert(0, TO)
RES = []


def safe(name, fn):
    try:
        ok, why = fn()
    except Exception as ex:                                                # noqa: BLE001
        ok, why = False, "%s: %s" % (type(ex).__name__, ex)
    RES.append(bool(ok))
    print("%s %-4s %s" % ("GREEN" if ok else "RED  ", name, "" if ok else str(why)[:700]))


IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
D0 = dt.datetime.now(IST).date()
FIX = dt.datetime(D0.year, D0.month, D0.day, 20, 45, tzinfo=IST)
iso = lambda k: (D0 - dt.timedelta(days=k)).isoformat()                    # noqa: E731
T = iso(0)
f = sqlite3.connect(os.environ["FIN_DB"], check_same_thread=False)
f.execute("CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT, note TEXT)")
f.executemany("INSERT INTO setting VALUES (?,?,NULL)", [
    ("darpan.owners", "manoj"), ("lab.staff.on", "1"), ("lab.staff.logins", "ranjit,sukhveer"), ("lab.journey.on", "1"), ("lab.collect.on", "1"),
    ("lab.journey.since", iso(25)), ("lab.journey.lead", "labmate"), ("lab.backlog.cut", iso(25)), ("lab.backlog.until", iso(-5)),
    ("lab.staff.since", iso(12)), ("lab.desk.logins", "bhawna"), ("lab.reception.logins", "shivani,alisha,shavez"),
    ("lab.dth.logins", "sandeep,surendra"), ("lab.urine.since", iso(20)), ("lab.report.logins", "shavez")])
f.commit()
WHO = {"user": "manoj"}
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
    x.executescript("CREATE TABLE IF NOT EXISTS lm_master (tbl TEXT NOT NULL, i INTEGER NOT NULL, row TEXT, PRIMARY KEY (tbl, i));"
                    "CREATE TABLE IF NOT EXISTS lm_master_meta (k TEXT PRIMARY KEY, v TEXT);")
    x.executemany("INSERT INTO lm_master_meta VALUES (?,?)", [("asof", T + " 05:00:00"), ("copy", "x"), ("loaded_at", T)])
    x.commit()
    x.close()
with open(os.environ["LAB_BEAT"], "w", encoding="utf-8") as fh:
    json.dump({"received_ts": 0}, fh)
from flask import Flask                                                   # noqa: E402

import lab_door                                                           # noqa: E402
import lab_journey as J                                                   # noqa: E402
import lab_staff as LS                                                    # noqa: E402

J.now = lambda: FIX
LS.now = lambda: FIX
app = Flask("w1683")
lab_door.init(app, lambda: f)
cl = app.test_client()
JPG = "data:image/jpeg;base64," + base64.b64encode(b"\xff\xd8\xff\xe0" + b"made-up photo " * 200).decode()
SLIP = "7950"                                                              # a made-up number in Dr Mehta's family (7900-7999)


def q(sql, *a):
    c = sqlite3.connect(os.environ["LAB_DB"])
    try:
        return c.execute(sql, a).fetchall()
    finally:
        c.close()


def lm_md5():
    return hashlib.md5("".join(repr(q("SELECT * FROM %s ORDER BY 1, 2" % t)) for t in ("bills", "bill_tests", "lm_master")).encode()).hexdigest()


def as_(u):
    WHO["user"] = u


def get(u, p):
    as_(u)
    r = cl.get(p)
    return r.status_code, r.get_data(as_text=True)


def post(u, p, body):
    as_(u)
    r = cl.post(p, data=json.dumps(body), content_type="application/json")
    return r.status_code, (r.get_json(silent=True) or {})


get("shivani", "/finance/lab/r")
get("sandeep", "/finance/lab/dth")
LM0 = lm_md5()
ST = {}


def h01():                                                                 # reception's Save before Labmate has the bill: on its way, no Lab No.
    s, j = post("shivani", "/finance/lab/j/api", {"a": "save", "kind": "lab", "day": T, "lab": "11", "slip": SLIP, "bal": "900"})
    ST["held"] = j.get("held")
    row = q("SELECT kind, place, state, slip_no, balance FROM lab_collect WHERE id=?", ST["held"] or 0)
    n = q("SELECT COUNT(*) FROM lab_sample WHERE slip_no=?", SLIP)[0][0]
    return s == 200 and j.get("ok") and ST["held"] and not j.get("id") and row and row[0][:4] == ("centre", "Dr Mehta", "here", SLIP) and n == 0, (s, j, row, n)


def h02():                                                                 # the photo the page now sends: to that entry, by reception
    s, j = post("shivani", "/finance/lab/slip/do", {"a": "add", "cid": ST["held"], "img": JPG})
    r = q("SELECT collect_id, who, sample_id, bkey FROM lab_slip WHERE gone_at IS NULL")
    return s == 200 and j.get("ok") and r == [(ST["held"], "shivani", None, None)], (s, j, r)


def h03():                                                                 # his Slip photos page: on its way, not 'cancelled'
    s, h = get("manoj", "/finance/lab/slip/photos")
    return s == 200 and ("On its way · Slip %s" % SLIP) in h and "The entry was cancelled" not in h, (s, re.findall(r"<b>[^<]*</b>", h)[:6])


def h04():                                                                 # the sample comes: 'आ गए → Lab No.' saves it with its entry
    body = {"a": "save", "kind": "lab", "day": T, "lab": "11", "slip": SLIP, "bal": "900", "pe": ST["held"]}
    s, j = post("shivani", "/finance/lab/j/api", body)
    if not j.get("ok") and j.get("warn"):
        body["confirm"] = 1
        s, j = post("shivani", "/finance/lab/j/api", body)
    ST["sid"] = j.get("id")
    st = q("SELECT state, sample_id FROM lab_collect WHERE id=?", ST["held"] or 0)
    return s == 200 and j.get("ok") and ST["sid"] and st == [("arrived", ST["sid"])], (s, j, st)


def h05():                                                                 # reception's card of Lab No. 11 carries the photo (Slip ✓), not 'Add slip'
    s, h = get("shivani", "/finance/lab/r")
    m = re.search(r"<button type='button' class='slb( has)?' data-s='%d'" % (ST["sid"] or -1), h)
    return s == 200 and m and m.group(1) == " has", (s, m and m.group(0))


def h06():                                                                 # his Slip photos page now names Lab No. 11
    s, h = get("manoj", "/finance/lab/slip/photos")
    return s == 200 and "Lab No. 11 · " in h and "The entry was cancelled" not in h and "On its way" not in h, (s, re.findall(r"<b>[^<]*</b>[^<]*", h)[:6])


def h07():                                                                 # a cancelled entry's photo still says so
    c = sqlite3.connect(os.environ["LAB_DB"])
    c.execute("INSERT INTO lab_collect (kind, staff, place, day, slip_no, state, who, at, cancelled_at, cancelled_by) VALUES"
              " ('centre','shivani','Dr Mehta',?,'7951','cancelled','shivani',?,?,'shivani')", (T, T + " 20:30:00", T + " 20:31:00"))
    cid = c.execute("SELECT last_insert_rowid()").fetchone()[0]
    c.execute("INSERT INTO lab_slip (sample_id, bkey, fname, who, at, collect_id) VALUES (NULL,NULL,'0123456789abcdef0123456789abcdef.jpg','shivani',?,?)",
              (T + " 20:30:30", cid))
    c.commit()
    c.close()
    s, h = get("manoj", "/finance/lab/slip/photos")
    return s == 200 and h.count("The entry was cancelled") == 1 and "Lab No. 11 · " in h, (s, re.findall(r"<b>[^<]*</b>", h)[:6])


JS_T = r"""
var calls=[],went=[],alerts=[];var location={reload:function(){went.push('reload')},set href(v){went.push(v)},get href(){return '/r'}};
var alert=function(m){alerts.push(m)};var ANS=null;
var jpost=function(b,el,cb,to){calls.push({save:b});if(cb){cb(ANS)}};
var fetch=function(){return Promise.reject()};var document={createElement:function(){return {}}};
%JS%
slPost=function(b,ok,no){calls.push({post:b});if(window_fail){no('x')}else{ok({ok:true})}};var window_fail=false;
var out=[];
_slip='data:img';ANS={ok:true,held:5,go:'/finance/lab/r?held=5'};jpost({a:'save',slip:'7950'},null);
out.push(calls.length===2&&calls[1].post&&calls[1].post.cid===5&&calls[1].post.img==='data:img'&&went.join()==='/finance/lab/r?held=5');
calls=[];went=[];_slip='data:img';ANS={ok:true,id:9};jpost({a:'save'},null);
out.push(calls.length===2&&calls[1].post.sid===9&&went.join()==='reload');
calls=[];went=[];window_fail=true;_slip='data:img';ANS={ok:true,held:6,go:'/g'};jpost({a:'save'},null);
out.push(calls.length===2&&calls[1].post.cid===6&&alerts.length===1&&went.join()==='/g');
calls=[];went=[];window_fail=false;_slip=null;ANS={ok:true,held:7,go:'/g'};jpost({a:'save'},null);
out.push(calls.length===1);
calls=[];went=[];_slip='data:img';ANS={ok:false,error:'x'};jpost({a:'save'},null);
out.push(calls.length===1&&went.join()==='reload');
console.log(out.every(function(x){return x})?'JSOK':'JSBAD '+JSON.stringify(out));
"""


def h08():                                                                 # the page's own script (node): held -> the photo to that entry, then its page
    if not NODE:
        return True, "skipped here: no node"
    import lab_slip as SL
    js = JS_T.replace("%JS%", SL.JS)
    p = os.path.join(TMP, "t.js")
    open(p, "w", encoding="utf-8").write(js)
    o = subprocess.run([NODE, p], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=60).stdout.decode("utf-8", "replace").strip()
    return o.endswith("JSOK"), o[-400:]


def h09():                                                                 # an ordinary save with a photo, as before: the photo on the sample
    s, j = post("shivani", "/finance/lab/j/api", {"a": "save", "kind": "lab", "day": T, "lab": "12", "slip": "8420", "cash": "300", "confirm": 1})
    s2, j2 = post("shivani", "/finance/lab/slip/do", {"a": "add", "sid": j.get("id") or 0, "img": JPG})
    r = q("SELECT COUNT(*) FROM lab_slip WHERE sample_id=? AND gone_at IS NULL", j.get("id") or 0)[0][0]
    return j.get("ok") and j.get("id") and not j.get("held") and s2 == 200 and r == 1, (j, j2, r)


def h10():                                                                 # Labmate's tables never written
    return lm_md5() == LM0, "Labmate's tables changed"


for nm, fn in (("H01", h01), ("H02", h02), ("H03", h03), ("H04", h04), ("H05", h05), ("H06", h06), ("H07", h07), ("H08", h08), ("H09", h09), ("H10", h10)):
    safe(nm, fn)
print("ONE %d/%d" % (sum(RES), len(RES)))

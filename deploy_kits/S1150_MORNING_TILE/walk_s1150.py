"""walk_s1150.py -- S1150_MORNING_TILE walk (S641). Device VM or the server's [3/6], on a COPY of the database (D656).
usage: python3 walk_s1150.py <finance dir> <portal dir> <finance.db copy> [<dstep_s1150.py>]
The control is the same walk on the live code (no S1150): it must go red."""
import ast
import datetime as dt
import io
import contextlib
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile

FIN, POR, DBSRC = sys.argv[1], sys.argv[2], sys.argv[3]
WORK = tempfile.mkdtemp(prefix="w1150_")
DB = os.path.join(WORK, "finance.db")
_s, _d = sqlite3.connect("file:%s?mode=ro" % DBSRC, uri=True), sqlite3.connect(DB)
_s.backup(_d)
_d.close()
_s.close()
os.environ["ASSETS_DB"] = os.path.join(WORK, "assets.db")
os.environ["FINANCE_ATTENDANCE_DB"] = os.path.join(WORK, "no_att.db")
sys.path.insert(0, FIN)
RES = []
SKIP = []
TODAY = dt.date.today()


def check(cid, ok, what):
    RES.append((cid, bool(ok), what))
    print("%s %s  %s" % ("PASS" if ok else "FAIL", cid, what))


a = sqlite3.connect(os.environ["ASSETS_DB"])
a.executescript("""CREATE TABLE settings(key TEXT PRIMARY KEY, value TEXT); CREATE TABLE assets(id INTEGER PRIMARY KEY, name TEXT, created_at TEXT);
CREATE TABLE rm_vehicle(id INTEGER PRIMARY KEY, vkey TEXT UNIQUE, name TEXT, active INTEGER DEFAULT 1);
CREATE TABLE rm_vreading(id INTEGER PRIMARY KEY, vehicle_id INTEGER, day TEXT, meter REAL, km REAL, source TEXT, by_whom TEXT, by_role TEXT, at TEXT, voided_at TEXT DEFAULT '', voided_by TEXT DEFAULT '');
CREATE TABLE rm_vfuel(id INTEGER PRIMARY KEY, vehicle_id INTEGER, day TEXT, rupees REAL, litres REAL, odometer REAL, slip_file TEXT DEFAULT '', by_whom TEXT, by_role TEXT, at TEXT, voided_at TEXT DEFAULT '', voided_by TEXT DEFAULT '');
CREATE TABLE rm_fuel(id INTEGER PRIMARY KEY, asset_id INTEGER, asset_created_at TEXT DEFAULT '', day TEXT, litres REAL, rupees REAL, tank_before INTEGER, tank_after INTEGER, source TEXT DEFAULT '', slip_file TEXT DEFAULT '', by_whom TEXT, by_role TEXT, at TEXT, voided_at TEXT DEFAULT '', voided_by TEXT DEFAULT '');
CREATE TABLE rm_job(id INTEGER PRIMARY KEY, title TEXT DEFAULT '', made_by TEXT, made_at TEXT, voided_at TEXT DEFAULT '');
CREATE TABLE rm_job_paper(id INTEGER PRIMARY KEY, job_id INTEGER, bill_id INTEGER, added_by TEXT, added_at TEXT, voided_at TEXT DEFAULT '');
INSERT INTO rm_vehicle (id, vkey, name) VALUES (1,'scooty','Scooty'),(2,'bike','Bike');
INSERT INTO rm_vfuel (vehicle_id, day, rupees, by_whom, at) VALUES (1, date('now','localtime'), 200, 'shavez', datetime('now','localtime','-1 minute'));""")
a.commit()
a.close()

# ---------------------------------------------------------------- 1. the portal: the block in the real PORTAL_HTML, parsed by Jinja
src = open(os.path.join(POR, "portal.py"), encoding="utf-8").read()
tree = ast.parse(src)
lits = {}
for node in tree.body:
    if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) and node.targets[0].id in ("HOME_HEAD", "PORTAL_HTML", "S1150_JS"):
        try:
            lits[node.targets[0].id] = ast.literal_eval(node.value) if node.targets[0].id != "PORTAL_HTML" else \
                lits["HOME_HEAD"] + ast.literal_eval(node.value.right)
        except Exception:                                                   # noqa: BLE001
            pass
has = "S1150_JS" in lits and "_s1150_add_js" in src
check("P01", has and src.find("_s1150_add_js()") < src.find('\nif __name__ == "__main__":'), "portal: the S1150 block is there, before __main__")
if has:
    ns = {"PORTAL_HTML": lits["PORTAL_HTML"]}
    blk = src[src.index("S1150_JS = r"):src.index('\nif __name__ == "__main__":')]
    exec(compile(blk, "blk", "exec"), ns)                                   # noqa: S102 -- the block's own code on the real page text
    html = ns["PORTAL_HTML"]
    import jinja2                                                           # noqa: E402
    try:
        jinja2.Environment().from_string(html)
        jok = True
    except Exception as ex:                                                 # noqa: BLE001
        jok = str(ex)
    check("P02", jok is True and html.count("/* S1150 */") == 1 and html.count("</body>") == 1, "portal: the script lands once and Jinja still parses the page (%s)" % jok)
    js = os.path.join(WORK, "s.js")
    body = lits["S1150_JS"].replace("<script>", "").replace("</script>", "")
    harness = r"""
var made=[],opened=[],relayout=0;
function El(id){this.id=id;this.children=[];this.hidden=true;this.style={};this.attrs={};this.listeners={};this.firstChild=null;}
El.prototype.insertBefore=function(n,r){this.children.unshift(n);made.push(n);};
El.prototype.appendChild=function(n){this.children.push(n);made.push(n);};
El.prototype.setAttribute=function(k,v){this.attrs[k]=v;};
El.prototype.addEventListener=function(k,f){this.listeners[k]=f;};
var tile=new El('kaamTile'),veh=new El('veh');
global.window={s1005relayout:function(){relayout++;},open:function(u){opened.push(u);}};
global.document={getElementById:function(i){return i==='kaamTile'?(MODE.tile?tile:null):null;},
 querySelectorAll:function(q){return MODE.veh?[veh]:[];},createElement:function(t){return new El(t);}};
function resp(o){return Promise.resolve({ok:true,json:function(){return Promise.resolve(o);}});}
global.fetch=function(u){return resp(u.indexOf('/api/card')>=0?MODE.card:(u.indexOf('procroom')>=0?MODE.proc:MODE.owner));};
""" + body + r"""
setTimeout(function(){var r=tile.children[0];console.log(JSON.stringify({row:r?r.textContent:null,hidden:tile.hidden,relayout:relayout,
 veh:veh.children.length?veh.children[0].textContent:null,click:r&&r.listeners.click?(r.listeners.click({preventDefault:function(){},stopPropagation:function(){}}),opened):null}));},50);
"""
    def run(mode):
        with open(js, "w") as fh:
            fh.write("var MODE=" + json.dumps(mode) + ";\n" + harness)
        try:
            out = subprocess.run(["node", js], capture_output=True, text=True, timeout=30)
            return json.loads(out.stdout.strip().splitlines()[-1]) if out.stdout.strip() else {"err": out.stderr[-200:]}
        except FileNotFoundError:
            return None
    card = {"ok": True, "card": {"open": True, "on": True, "total": 7, "done": 2, "lines": [{"done": False, "late": True}, {"done": True}]}}
    r1 = run({"tile": True, "veh": False, "card": card, "owner": {}})
    if r1 is None:
        SKIP.extend(["P03", "P04", "P05", "P06", "P07"])
    else:
        check("P03", r1.get("row", "") and "5 baaki" in r1["row"] and "1 late" in r1["row"] and r1["hidden"] is False and r1["relayout"] == 1
              and r1["click"] == ["/finance/subah"], "tile: 'Subah ki entry . 5 baaki . 1 late' drawn in the blue tile, shown, a tap opens the card (%s)" % r1)
        r2 = run({"tile": True, "veh": False, "card": {"ok": True, "card": None}, "owner": {}})
        r3 = run({"tile": True, "veh": False, "card": {"ok": True, "card": {"open": False, "on": True, "total": 0, "done": 0, "lines": []}}, "owner": {}})
        check("P04", r2.get("row") is None and r2["hidden"] is True and r3.get("row") is None, "tile: no card (not staff / holiday) -> the tile exactly as before")
        r4 = run({"tile": True, "veh": False, "card": {"ok": True, "card": dict(card["card"], done=7)}, "owner": {}})
        check("P05", r4.get("row") and "✓" in r4["row"] and "baaki" not in r4["row"], "tile: all done -> 'Subah ki entry ✓'")
        r5 = run({"tile": False, "veh": True, "card": {}, "owner": {"ok": True, "open": True, "lines": {"scooty": {"done": True}, "bike": {"done": False, "late": True}, "genset": {"done": False, "late": False}}}})
        check("P06", r5.get("veh") == "Today: Scooty ✓ · Bike ✗ · Genset ·", "his Vehicles tile: 'Today: Scooty ✓ . Bike ✗ . Genset .' (%s)" % r5.get("veh"))
        pc = {"ok": True, "card": {"open": True, "on": True, "total": 5, "done": 3, "lines": [{"done": False, "late": True, "fetch": "/scanapp/procroom/morning/api/open"}, {"done": False}]}}
        r6 = run({"tile": True, "veh": False, "card": pc, "owner": {}, "proc": {"ok": True, "open": 0}})
        r7 = run({"tile": True, "veh": False, "card": pc, "owner": {}, "proc": {"ok": True, "open": 2}})
        check("P07", r6.get("row") and "1 baaki" in r6["row"] and "late" not in r6["row"] and r7.get("row") and "2 baaki" in r7["row"] and "1 late" in r7["row"],
              "tile: the procedure line asks the Scan App's door -- 0 open counts it done (%s / %s)" % (r6.get("row"), r7.get("row")))
else:
    for c in ("P02", "P03", "P04", "P05", "P06"):
        check(c, False, "no S1150 block in portal.py")

# ---------------------------------------------------------------- 2. finance: the app with the real aaj_kaam + morning_entry
from flask import Flask, jsonify, request                                   # noqa: E402
app = Flask("walk1150")
_c = {}


def db():
    if "c" not in _c:
        c = sqlite3.connect(DB, check_same_thread=False)
        c.row_factory = sqlite3.Row
        _c["c"] = c
    return _c["c"]


def current_user():
    return {"user": request.headers.get("X-U", ""), "role": "staff"}


def require(*roles, unit="slips"):
    return ({"user": "manoj"}, None) if request.headers.get("X-U") == "manoj" else (None, (jsonify(ok=False), 403))


c = db()
c.execute("INSERT OR REPLACE INTO setting (key, value, note) VALUES ('morning.on','on','walk')")
c.execute("INSERT OR REPLACE INTO setting (key, value, note) VALUES ('morning.from',?, 'walk')", (TODAY.isoformat(),))
c.commit()
err = io.StringIO()
with contextlib.redirect_stderr(err):
    import aaj_kaam                                                         # noqa: E402
    aaj_kaam.init(app, db, require, current_user)
cl = app.test_client()
g = lambda p, w: cl.get(p, headers={"X-U": w})                              # noqa: E731
check("F01", "aaj_kaam morning box S1150" in err.getvalue() and "morning_entry mounted S1145" in err.getvalue(), "finance: the morning box and the card are mounted (%s)" % err.getvalue().strip()[:120])
t = g("/finance/aaj", "shivani").get_data(as_text=True)
check("F02", t.count("/* S1150 */") == 1 and "s1150box" in t and "/finance/subah/api/card" in t, "Aaj ka kaam's page carries the morning box script once")
import re as _re                                                           # noqa: E402
m_ = _re.search(r"<script>/\* S1150 \*/(.*?)</script>", t, _re.S)
hjs = os.path.join(WORK, "a.js")
if m_:
    with open(hjs, "w") as fh:
        fh.write(r"""
var ins=[];function El(id){this.id=id;this.children=[];this.style={};}
El.prototype.appendChild=function(n){this.children.push(n);};
El.prototype.insertBefore=function(n,r){ins.push([n,r.id]);};
var list=new El('list'),alld=new El('alldone');list.parentNode=alld.parentNode=new El('wrap');
global.location={search:'?as=alisha'};global.URLSearchParams=URLSearchParams;
global.document={getElementById:function(i){return i==='list'?list:(i==='alldone'?alld:null);},createElement:function(t){return new El(t);}};
var asked=[];global.fetch=function(u){asked.push(u);return Promise.resolve({ok:true,json:function(){return Promise.resolve({ok:true,card:{open:true,on:true,total:3,done:1,
 lines:[{done:true,hi:'Register',words:'08:16 · Shivani'},{done:false,late:true,hi:'Film',due:'09:30',day:'2026-12-08',carried:false},{done:false,hi:'Genset',day:'2026-12-05',carried:true}]}});}});};
""" + m_.group(1) + r"""
setTimeout(function(){var b=ins.length?ins[0][0]:null;console.log(JSON.stringify({asked:asked,before:ins.length?ins[0][1]:null,
 lines:b?b.children.map(function(c){return c.textContent;}):null}));},50);""")
    try:
        o = subprocess.run(["node", hjs], capture_output=True, text=True, timeout=30)
        rr = json.loads(o.stdout.strip().splitlines()[-1])
        L = rr.get("lines") or []
        check("F06", rr["asked"] == ["/finance/subah/api/card?as=reception"] and rr["before"] == "alldone" and L and "2 baaki" in L[0]
              and L[1].startswith("\u2713 Register") and L[2].startswith("! Film") and "05-12" in L[3] and "kholiye" in L[-1],
              "Aaj ka kaam: the morning box drawn at the top (owner's view of alisha -> reception's card) (%s)" % L[:2])
    except FileNotFoundError:
        SKIP.append("F06")
else:
    check("F06", False, "no S1150 script on the page")
t2 = g("/finance/aaj", "manoj")
check("F03", t2.status_code == 200, "his panel still opens")
import morning_entry as ME                                                 # noqa: E402
card_day = ME.Days(TODAY).card(TODAY)
r = g("/finance/subah/api/owner", "manoj").get_json() or {}
r2 = g("/finance/subah/api/owner", "shivani")
check("F04", r2.status_code == 403 and (not card_day or (r.get("ok") and r.get("open") and r["lines"]["scooty"]["done"] is True and "bike" in r["lines"])),
      "his Vehicles line: owner only; today's scooty fill read (%s)" % r.get("lines", {}).get("scooty"))
c3 = sqlite3.connect(DB)
c3.execute("DELETE FROM xf_count WHERE day=?", (TODAY.isoformat(),))                # an open film line, whatever the copy holds
c3.commit()
t = g("/finance/subah", "shivani").get_data(as_text=True)
i = t.find("data-key='film'")
seg = t[i:t.find("</div></div>", i)] if i >= 0 else ""
check("F05", (not card_day) or (i >= 0 and "ln ok" not in t[i - 30:i] and "1 baaki" not in seg), "the film line (open) no longer says '1 baaki'")
# ---------------------------------------------------------------- 3. the seven old lines OFF by the seed's default (nothing saved)
OFF7 = ("reception.xray_film_count", "shavez.xray_film_count", "alisha.counter_sheet", "rec.docterz_morning", "alisha.xray_photo",
        "alisha.check_blood", "shavez.procroom_morning")
cfg0 = sorted(tuple(r) for r in sqlite3.connect(DB).execute("SELECT person, doc, edited_at, edited_by FROM aaj_cfg"))
people, _m = aaj_kaam.cfg_load(sqlite3.connect("file:%s?mode=ro" % DB, uri=True))
offs = {(k, ln["id"]): bool(ln.get("on")) for k in ("reception", "shavez") for ln in people[k]["lines"] if ln["id"] in OFF7}
check("D01", len(offs) == 7 and not any(offs.values()), "the seven old lines are OFF in the two panels (%d)" % len(offs))
import aaj_seed as _SEED                                                    # noqa: E402
orig = {(p_["key"], ln["id"]): bool(ln.get("on")) for p_ in _SEED.PEOPLE for ln in p_["lines"]}
diff = [(k, ln["id"]) for k in people for ln in people[k]["lines"] if ln["id"] not in OFF7 and not people[k].get("edited")
        and bool(ln.get("on")) != orig.get((k, ln["id"]))]
check("D02", not diff and people["reception"]["on"] and people["shavez"]["on"] and not people["reception"]["edited"] and not people["shavez"]["edited"],
      "every other line as the seed has it; both lists on; both panels still UNEDITED (a later kit's line arrives ON) (%s)" % diff[:3])
cfg1 = sorted(tuple(r) for r in sqlite3.connect(DB).execute("SELECT person, doc, edited_at, edited_by FROM aaj_cfg"))
check("D03", cfg1 == cfg0, "nothing saved: aaj_cfg exactly as it was (%d rows)" % len(cfg1))
seed_film = [ln.get("on") for p_ in _SEED.PEOPLE if p_["key"] == "reception" for ln in p_["lines"] if ln["id"] == "reception.xray_film_count"]
check("D04", seed_film == [True], "the seed module itself untouched (a copy is switched, never aaj_seed.PEOPLE)")
bad = [x for x in RES if not x[1]]
print("RESULT %d/%d pass%s" % (len(RES) - len(bad), len(RES), (" (skipped, no node: %s)" % " ".join(SKIP)) if SKIP else ""))
shutil.rmtree(WORK, ignore_errors=True)
sys.exit(1 if bad else 0)

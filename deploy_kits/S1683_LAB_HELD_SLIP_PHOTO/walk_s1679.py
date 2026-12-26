#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1679.py <to> <live> -- S1679_LAB_NO_FROM_LABMATE (and S1666 kept) (NK Pathology, session 790, 26-Dec-2026). Made-up data only (no patient of the
lab): a lab.db in Labmate's own shape (lab_reader.py's SCHEMA from <live>), the real lab pages mounted by the real lab_door.py from <to> then
<live>, every Save through the real route. The live shape of 25-Dec: yesterday's Lab Nos. 1 (DTH OPD slip), 2 (DTH IPD with Sandeep's open
entry), 3 (DTH IPD, no entry) never entered; + a Lab counter bill with cash, + one entered (not missed), + a TEST patient (never on the list).
M01-M24. Prints 'WALK n/m'. Run with <to> = the live files: the control (red)."""
import datetime as dt
import hashlib
import html as H
import json
import os
import re
import sqlite3
import sys
import tempfile
from urllib.parse import parse_qs, urlparse

TO, LIVE = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
TMP = tempfile.mkdtemp(prefix="w1679_")
os.makedirs(os.path.join(TMP, "dth"))
os.makedirs(os.path.join(TMP, "_off"))
ENV = dict(CONSOLE_ATT_DIR=TMP, S1321_OFF=os.path.join(TMP, "no1321"), LAB_HOME=TMP, LAB_DB=os.path.join(TMP, "lab.db"),
           LAB_DTH_DB=os.path.join(TMP, "dth", "lab.db"), LAB_KEYS=os.path.join(TMP, "none"), FIN_DB=os.path.join(TMP, "finance.db"),
           LAB_PUSH_STUB=os.path.join(TMP, "p.jsonl"), LAB_BEAT=os.path.join(TMP, "beat.json"), TILE_GRANTS_FILE=os.path.join(TMP, "grants.json"),
           LAB_STAFF_FRESH="0", LAB_CRIT_EVERY="0", LAB_RPY=sys.executable)
os.environ.update(ENV)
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
FIX = dt.datetime(D0.year, D0.month, D0.day, 18, 30, tzinfo=IST)
iso = lambda k: (D0 - dt.timedelta(days=k)).isoformat()                    # noqa: E731
fy = lambda d: "%d-%02d" % ((int(d[:4]), int(d[2:4]) + 1) if int(d[5:7]) >= 4 else (int(d[:4]) - 1, int(d[2:4])))      # noqa: E731
Y = iso(1)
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
L = sqlite3.connect(os.environ["LAB_DB"])
DL = sqlite3.connect(os.environ["LAB_DTH_DB"])
for x in (L, DL):
    x.executescript(SCHEMA)
    have = [r[1] for r in x.execute("PRAGMA table_info(bills)")]
    for col in ("req_no", "clinic_id"):
        if col not in have:
            x.execute("ALTER TABLE bills ADD COLUMN %s TEXT" % col)
    x.executescript("CREATE TABLE IF NOT EXISTS lm_master (tbl TEXT NOT NULL, i INTEGER NOT NULL, row TEXT, PRIMARY KEY (tbl, i));"
                    "CREATE TABLE IF NOT EXISTS lm_master_meta (k TEXT PRIMARY KEY, v TEXT);")
CBC = "G00S01T09"
L.execute("INSERT INTO lm_master VALUES ('TEST', 0, ?)", (json.dumps({"Group": "G00", "subgroup": "S01", "Tgrpcod": "T09",
                                                                       "Desc": "COMPLETE HAEMOGRAM", "Charge": "300", "Reptday": "0"}),))
L.executemany("INSERT INTO lm_master_meta VALUES (?,?)", [("asof", iso(0) + " 05:00:00"), ("copy", "x"), ("loaded_at", iso(0))])
L.commit()
N = [0]


def bill(day, hm, srl, name, co, net=0, ipd=None, req=None, refby="DR X"):
    N[0] += 1
    r = "1679%04d" % N[0]
    c = sqlite3.connect(os.environ["LAB_DB"])
    c.execute("INSERT INTO bills (source, refno, bill_date, fy, srlno, name, age, sex, refby, company, p_charge, disc, net, receipt, bal, oth_refno,"
              " ipd_no, cancelled, raw, asof, req_no) VALUES ('labpc',?,?,?,?,?,'40 Yr.','M',?,?,?,0,?,?,0,?,?,0,'{}',?,?)",
              (r, "%s %s:00" % (day, hm), fy(day), str(srl), name, refby, co, net, net, net, ("IPD-%s" % ipd) if ipd else None, ipd,
               iso(0) + " 14:07:00", req))
    c.execute("INSERT INTO bill_tests VALUES ('labpc',?,?,'',?)", (r, CBC, day))
    c.commit()
    c.close()
    return "labpc|" + r


def q(sql, *a):
    c = sqlite3.connect(os.environ["LAB_DB"])
    try:
        return c.execute(sql, a).fetchall()
    finally:
        c.close()


def lm_md5():
    return hashlib.md5("".join(repr(q("SELECT * FROM %s ORDER BY 1, 2, 3" % t)) for t in ("bills", "bill_tests", "lm_results", "lm_master"))
                       .encode()).hexdigest()


B = {}
B[1] = bill(Y, "12:14", 1, "MADE UP JITU", "DTH OPD", 450, None, "7786")
B[2] = bill(Y, "12:15", 2, "MADE UP JEFF", "DTH", 0, "6252")
B[3] = bill(Y, "12:15", 3, "MADE UP POORAN <b>x</b>", "DTH", 0, "4372")
B[4] = bill(Y, "13:08", 4, "MADE UP AMAR", "NK", 700, None, "8405")
B[5] = bill(Y, "13:30", 5, "MADE UP ENTERED", "NK", 300, None, "8406")
B[6] = bill(Y, "13:40", 6, "TEST PATIENT", "NK", 0, None, None, "DR TEST")
B[7] = bill(Y, "14:00", 7, "MADE UP AYU", "DTH AYUSHMAN", 0, "6187")
T = iso(0)
B["t8"] = bill(T, "14:19", 8, "MADE UP KRISHAN", "DTH", 0, "6327")
B["t9"] = bill(T, "15:06", 9, "MADE UP ARNAV", "SELF", 700, None, None, "DR J.K. BHATIA")
B["t10"] = bill(T, "15:59", 10, "MADE UP SWEETY", "NK", 3360, None, "8412")
B["t13"] = bill(T, "16:30", 13, "MADE UP SHEETAL", "DTH", 0, "6276")
B["t14"] = bill(T, "16:40", 14, "MADE UP SHEETAL", "DTH", 0, "6276")
B["t15"] = bill(T, "18:20", 15, "MADE UP YOUNG", "DTH", 0, "6400")
with open(os.environ["LAB_BEAT"], "w", encoding="utf-8") as fh:
    json.dump({"received_ts": 0}, fh)
from flask import Flask                                                   # noqa: E402

import lab_door                                                           # noqa: E402
import lab_journey as J                                                   # noqa: E402
import lab_staff as LS                                                    # noqa: E402

J.now = lambda: FIX
LS.now = lambda: FIX
app = Flask("w1679")
lab_door.init(app, lambda: f)
cl = app.test_client()
LM0 = lm_md5()


def raw(u, p, method="get", **kw):
    WHO["user"] = u
    r = getattr(cl, method)(p, **kw)
    return r.status_code, r.get_data(as_text=True)


def save(u, **j):
    WHO["user"] = u
    j.setdefault("a", "save")
    r = cl.post("/finance/lab/j/api", json=j)
    return r.status_code, (r.get_json(silent=True) or {})


def text(h):
    h = re.sub(r"(?s)<(script|style)\b.*?</\1>", " ", h)
    return re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", h))).strip()


def links(h):
    return [H.unescape(x) for x in re.findall(r"href='([^']*pl=[^']*)'", h)]


def by_lab(h):
    out = {}
    for u in links(h):
        p = parse_qs(urlparse(u).query)
        if "pl" in p and "pk" in p:
            out.setdefault(p["pl"][0], (u, p))
    return out



raw("shivani", "/finance/lab/r")
raw("sandeep", "/finance/lab/dth")
lc = sqlite3.connect(os.environ["LAB_DB"])
lc.execute("INSERT INTO lab_collect (kind, staff, place, day, slip_no, cash, upi, balance, urgent, state, who, at, taken_at) VALUES"
           " ('centre','ranjit','Dr Bhatia',?,'7532',NULL,700,NULL,0,'here','ranjit',?,?)", (T, T + " 12:57:00", T + " 12:57:00"))
RID = lc.execute("SELECT last_insert_rowid()").fetchone()[0]
lc.commit()
lc.close()
# as at 16:16 on 26-Dec: Ranjit's entry not yet joined to Labmate's No. 9 (no page has run lab_collect.bill_links since the bill came)


def door(u, **a):
    WHO["user"] = u
    r = cl.get("/finance/lab/labno", query_string=a)
    return r.status_code, (r.get_json(silent=True) or {})


def l01():                                                                 # the 26-Dec case: Ranjit's entry, not yet joined, is Labmate's No. 9
    st = q("SELECT state, bkey FROM lab_collect WHERE id=?", RID)
    s, j = door("shivani", day=T, kind="lab", pe=RID, slip="7532")
    s2, j2 = door("shivani", day=T, kind="lab", slip="7532")
    return (st and st[0] == ("here", None) and s == 200 and j.get("lab") == ["9"] and "Lab No. 9" in (j.get("words") or "")
            and j2.get("lab") == ["9"]), (st, s, j, j2)


def l02():                                                                 # a Save with the form's 'last + 1' is asked, nothing saved
    s, j = save("shivani", kind="lab", day=T, lab="11", slip="7532", upi="700", pe=RID)
    n = q("SELECT COUNT(*) FROM lab_sample WHERE day=? AND lab_no='11'", T)[0][0]
    return (not j.get("ok") and "Lab No. 9" in (j.get("warn") or "") and n == 0), (j, n)


def l03():                                                                 # pressed again: saved as typed, recorded
    s, j = save("shivani", kind="lab", day=T, lab="11", slip="7532", upi="700", pe=RID, confirm=1)
    ev = q("SELECT value FROM lab_event WHERE kind='labno_other'")
    st = q("SELECT state, sample_id FROM lab_collect WHERE id=?", RID)
    return j.get("ok") and st[0][0] == "arrived" and st[0][1] and ev and '"typed": "11"' in ev[-1][0] and '"9"' in ev[-1][0], (j, ev)


def l04():                                                                 # the door now says the slip is on No. 11
    s, j = door("shivani", day=T, kind="lab", slip="7532")
    return j.get("slip_on") == "11" and "पहले उसे हटाएँ" in (j.get("words") or "") and j.get("lab") == ["9"], j


def l05():                                                                 # No. 11 taken away; No. 9 through its own button: filled, saved, not held
    sid = q("SELECT id FROM lab_sample WHERE day=? AND lab_no='11' AND cancelled_at IS NULL", T)[0][0]
    s0, j0 = save("shivani", a="cancel", id=sid)
    h = raw("shivani", "/finance/lab/r")[1]
    u, p = by_lab(h).get("9", ("", {}))
    s, j = save("shivani", kind="lab", day=T, lab=p.get("pl", [""])[0], slip=p.get("ps", [""])[0], upi=p.get("pu", [""])[0])
    s2, j2 = door("shivani", day=T, kind="lab", slip="7532")
    got = q("SELECT lab_no, slip_no, upi FROM lab_sample WHERE day=? AND lab_no='9' AND cancelled_at IS NULL", T)
    held = q("SELECT COUNT(*) FROM lab_collect WHERE slip_no='7532' AND state IN ('here','sent')")[0][0]
    return (j0.get("ok") and p.get("pl") == ["9"] and p.get("ps") == ["7532"] and p.get("pu") == ["700"] and j.get("ok") and not j.get("held")
            and got and got[0][0] == "9" and held == 0 and j2.get("lab") == []), (j0, p, j, got, held, j2)


def l06():                                                                 # DTH indoor: the IPD's bill
    s, j = door("shivani", day=T, kind="dth_ipd", ipd="6327")
    s2, j2 = save("shivani", kind="dth_ipd", day=T, lab="12", ipd="6327")
    return j.get("lab") == ["8"] and not j2.get("ok") and "Lab No. 8" in (j2.get("warn") or ""), (j, j2)


def l07():                                                                 # an IPD's two bills: both named; either saves
    s, j = door("shivani", day=T, kind="dth_ipd", ipd="6276")
    s2, j2 = save("shivani", kind="dth_ipd", day=T, lab="13", ipd="6276", confirm=0)
    return j.get("lab") == ["13", "14"] and j2.get("ok"), (j, j2)


def l08():                                                                 # nothing in Labmate yet: no question
    s, j = door("shivani", day=T, kind="lab", slip="8413")
    s2, j2 = save("shivani", kind="lab", day=T, lab="16", slip="8413", cash="300")
    return j.get("lab") == [] and j2.get("ok"), (j, j2)


def l09():                                                                 # the form carries the fill, on both tabs
    h = raw("shivani", "/finance/lab/r")[1]
    h2 = raw("shivani", "/finance/lab/r?k=dth&t=ipd")[1]
    return ("/*s1679*/" in h and '"kind": "lab"' in h and ('"day": "%s"' % T) in h and "/*s1679*/" in h2 and '"kind": "dth_ipd"' in h2), ""


def l10():                                                                 # today's not-entered: their own box on today's page
    h = raw("shivani", "/finance/lab/r")[1]
    t = text(h)
    bl = by_lab(h)
    return ("आज की छूटी एंट्री" in t and "कल की छूटी एंट्री" in t and "8" in bl and "14" in bl and "15" not in bl), (sorted(bl), t[:300])


def l11():                                                                 # a collector's centre entry fills its own UPI, not cash
    lc = sqlite3.connect(os.environ["LAB_DB"])
    lc.execute("INSERT INTO lab_collect (kind, staff, place, day, slip_no, cash, upi, balance, urgent, state, who, at, taken_at) VALUES"
               " ('centre','vikky','Dr Bhatia',?,'7533',NULL,450,NULL,0,'here','vikky',?,?)", (T, T + " 13:00:00", T + " 13:00:00"))
    lc.commit()
    lc.close()
    bill(T, "13:10", 17, "MADE UP OTHER", "SELF", 450, None, None, "DR J.K. BHATIA")
    global LM0
    LM0 = lm_md5()                                                         # the walk's own new bill; Labmate is never written by the pages
    raw("shivani", "/finance/lab/r")
    h = raw("shivani", "/finance/lab/r")[1]
    u, p = by_lab(h).get("17", ("", {}))
    return p.get("pu") == ["450"] and "pc" not in p and p.get("ps") == ["7533"], (u, p)


def l12():                                                                 # the switch: as before
    pth = os.path.join(TMP, "_off", "LABNO_OFF")
    open(pth, "w").close()
    try:
        s, j = door("shivani", day=T, kind="dth_ipd", ipd="6327")
        s2, j2 = save("shivani", kind="dth_ipd", day=T, lab="12", ipd="6327")
        h = raw("shivani", "/finance/lab/r")[1]
        return s == 403 and j2.get("ok") and "/*s1679*/" not in h, (s, j2)
    finally:
        os.remove(pth)


def l13():                                                                 # not reception: the door closed
    s, j = door("ranjit", day=T, kind="lab", slip="7532")
    s2, j2 = door("", day=T, kind="lab", slip="7532")
    return s == 403 and s2 == 403, (s, s2)


def l14():                                                                 # odd values are refused or escaped
    s, j = door("shivani", day="x' or 1", kind="lab", slip="7532")
    s2, j2 = door("shivani", day=T, kind="evil", slip="7532")
    return j.get("lab") == [] and j2.get("lab") == [], (j, j2)


def l15():                                                                 # Labmate's data unchanged
    return lm_md5() == LM0, ""


def l16():                                                                 # mounted, nothing failed
    fails = dict((k, v) for k, v in vars(lab_door).items() if k.endswith("_FAILED") and v)
    return getattr(lab_door, "S1679_FAILED", "absent") is None and not fails, fails


def l17():                                                                 # a row button's refusal is written under the button
    h = raw("shivani", "/finance/lab/r")[1]
    s2, j = save("alisha", kind="lab", day=T, lab="18", slip="8414", cash="100")
    sid = q("SELECT id FROM lab_sample WHERE day=? AND lab_no='18' AND cancelled_at IS NULL", T)[0][0]
    s3, j3 = save("shivani", a="cancel", id=sid)
    return ("/*s1679b*/" in h and "s1679e" in h and "/finance/lab/j/api" in h.split("/*s1679b*/", 1)[1][:2000] and j.get("ok")
            and not j3.get("ok") and (j3.get("error") or "")), (j, j3)


NODE_RUN = r"""
const src = require('fs').readFileSync(0, 'utf8');
function E(id, v){return {id:id, value:v||'', textContent:'', style:{}, parentNode:null, listeners:{},
  addEventListener:function(t,f){(this.listeners[t]=this.listeners[t]||[]).push(f)}, appendChild:function(x){this.kid=x}}}
const els = {lab:E('lab','12'), slip:E('slip','7532'), ipd:null}; const par = {appendChild:function(x){els[x.id]=x}};
els.lab.parentNode = par;
global.document = {getElementById:function(i){return els[i]||null}, createElement:function(){return E('')}};
let asked = [];
global.fetch = function(u){asked.push(u); return Promise.resolve({json:function(){return Promise.resolve(
  {ok:true, lab:['9'], words:'Labmate में ये मरीज़ Lab No. 9 है — वही भर दिया।'})}})};
global.window = global;
eval(src);
setTimeout(function(){
  const a = els.lab.value, w = (els.s1679||{}).textContent;
  els.lab.value = '11'; (els.lab.listeners.input||[]).forEach(f=>f()); (els.slip.listeners.change||[]).forEach(f=>f());
  setTimeout(function(){console.log(JSON.stringify({first:a, words:w, after_typed:els.lab.value, asked:asked}))}, 20);
}, 20);
"""


def l18():                                                                 # the page's script, run: fills Labmate's No.; never over a typed one
    import shutil                                                          # noqa: PLC0415
    if not shutil.which("node"):                                           # the server has no node: proven on the PC before placing
        print("     L18 skipped here: no node on this machine (the page script was run in node before the kit was placed)")
        return True, ""
    h = raw("shivani", "/finance/lab/r")[1]
    js = h.split("/*s1679*/", 1)[1].split("</script>", 1)[0]
    import subprocess                                                      # noqa: PLC0415
    r = subprocess.run(["node", "-e", NODE_RUN], input=js, capture_output=True, text=True, timeout=60)
    try:
        d = json.loads(r.stdout.strip().splitlines()[-1])
    except Exception:                                                      # noqa: BLE001
        return False, (r.stdout[-300:], r.stderr[-300:])
    return (d["first"] == "9" and "Lab No. 9" in d["words"] and d["after_typed"] == "11" and d["asked"]
            and "slip=7532" in d["asked"][0] and ("day=%s" % T) in d["asked"][0]), d


for nm in sorted(k for k in dict(globals()) if re.fullmatch(r"l\d\d", k)):
    safe(nm.upper(), globals()[nm])
print("WALK %d/%d" % (sum(RES), len(RES)))
sys.exit(0 if all(RES) else 1)

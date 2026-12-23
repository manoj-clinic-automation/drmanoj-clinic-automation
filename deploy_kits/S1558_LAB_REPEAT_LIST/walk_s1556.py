#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1556.py -- S1556_LAB_PHONE_REC_COPY (NK Pathology, session 756, 22-Dec-2026): the lab mobile's calls and its set-up's copy, through the real Flask mounts and the parent's real
phone_rec.py and phone_copy.py, on MADE-UP databases, sounds and numbers; the transcript and the reading are stand-ins.
  python3 -B walk_s1556.py <to/> <the other live lab files> <home_frame.py> <the folder of phone_rec.py and phone_copy.py>  -> CONTROL, MUTANTS, WALK n/m last."""
import datetime as dt
import hashlib
import html as H
import io
import json
import os
import re
import sqlite3
import sys
import tempfile
import time
import zipfile

KDIR = os.path.dirname(os.path.abspath(__file__))
MUT = (                                                                    # (file, was, broken): each must turn a check red
    ("lab_phone.py", "            if not M._key_ok():", "            if False:"),
    ("lab_phone.py", "        if left:\n            R.leave(c, key, when, left)", "        if False:\n            R.leave(c, key, when, left)"),
    ("lab_phone.py", "p[0].strftime(FMT) < start or", "False or"),
    ("lab_phone.py", "if secs is None:", "if False:"),
    ("lab_phone.py", "        if not sees(LS.user()):", "        if False:"),
    ("lab_phone.py", "        if not sees(u):", "        if False:"),
    ("lab_phone.py", "            if not r or c.execute(", "            if not r:\n                r = {'at': 'x', 'fname': c.execute('SELECT fname FROM seen').fetchone()[0]}\n            if c.execute("),
    ("lab_phone.py", "        if not LS.is_owner(u):", "        if not W.may_desk(u):"),
    ("lab_phone.py", "{LS.setting(K_TOK, \"\"): \"{{PHONE_TOKEN}}\"}", "{}"),
    ("lab_phone.py", "hmac.compare_digest(ticket(f[\"kind\"], till), f.get(\"t\") or \"\")", "True"),
    ("lab_phone.py", "AND told='' AND", "AND"),
    ("lab_phone.py", "    mirror()\n    return r", "    return r"),
    ("lab_phone.py", "        if not rec_on():\n            return no({})", "        if False:\n            return no({})"),
    ("lab_phone.py", "\"•••• \" + r[\"num\"][-4:]", "r[\"num\"]"),
    ("lab_phone.py", "m[\"m_actionList\"] = A[first:last]", "pass"),
    ("lab_msg.py", "    put(key, \"{}\")\n    return True", "    return True"),
)


def runs():
    import shutil
    import subprocess
    new, live, frame, port, top = [os.path.abspath(x) for x in sys.argv[1:5]] + [tempfile.mkdtemp(prefix="w1556m_")]
    say = lambda d: subprocess.run([sys.executable, "-W", "ignore", "-B", os.path.abspath(__file__), d, live, frame, port, "--one"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT).stdout.decode("utf-8", "replace")      # noqa: E731
    last = lambda t: ([z for z in t.splitlines() if z.startswith("ONE ")] or ["ONE none"])[-1][4:]      # noqa: E731
    r = say(new)
    print(r)
    d = os.path.join(top, "old"); shutil.copytree(new, d)
    shutil.copy(os.path.join(KDIR, "was", "lab_door.py"), d)
    c = last(say(d))
    red = 0
    for i, (fn, a, b) in enumerate(MUT):
        d = os.path.join(top, "m%d" % i); shutil.copytree(new, d)
        s = open(os.path.join(d, fn), encoding="utf-8").read()
        if s.count(a) != 1:
            print("MUTANT %d not found (%d)" % (i, s.count(a))); continue
        open(os.path.join(d, fn), "w", encoding="utf-8").write(s.replace(a, b))
        z = last(say(d))
        if "/" in z and z.split("/")[0] != z.split("/")[1]:                # a crash is no proof
            red += 1
        else:
            print("MUTANT %d is %s: %s" % (i, z, a[:80]))
    shutil.rmtree(top, ignore_errors=True)
    print("CONTROL %s" % ("red" if "/" in c and c.split("/")[0] != c.split("/")[1] else "GREEN (proves nothing) %s" % c))
    print("MUTANTS %d/%d red" % (red, len(MUT)))
    print("WALK %s" % last(r))


if "--one" not in sys.argv:                                                # the walk, its control and its mutants, each in a process of its own
    runs()
    raise SystemExit(0)
TO, LIVE, PORT = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), os.path.abspath(sys.argv[4])
OUT = os.environ.get("W1452_OUT")
TMP = tempfile.mkdtemp(prefix="w1556_")
os.makedirs(os.path.join(TMP, "dth"))
os.environ.update(HOME_FRAME=os.path.abspath(sys.argv[3]), CONSOLE_ATT_DIR=TMP, S1321_OFF=os.path.join(TMP, "no1321"), LAB_HOME=TMP, LAB_DB=os.path.join(TMP, "lab.db"), LAB_DTH_DB=os.path.join(TMP, "dth", "lab.db"),
                  LAB_KEYS=os.path.join(TMP, "none"), FIN_DB=os.path.join(TMP, "finance.db"), LAB_MASTERS_SRC=KDIR + "/made/masters_sources.json", LAB_PUSH_STUB=os.path.join(TMP, "p.jsonl"),
                  LAB_BEAT=os.path.join(TMP, "beat.json"), LAB_PHONE_REC_PY=os.path.join(PORT, "phone_rec.py"), LAB_PHONE_COPY_PY=os.path.join(PORT, "phone_copy.py"), TILE_GRANTS_FILE=os.path.join(TMP, "grants.json"), LAB_STAFF_FRESH="0", LAB_CRIT_EVERY="0")
sys.path.insert(0, LIVE)
sys.path.insert(0, TO)
RES = []


def safe(name, fn):
    try:
        ok, why = fn()
    except Exception as ex:                                                # noqa: BLE001
        ok, why = False, "%s: %s" % (type(ex).__name__, ex)
    RES.append(bool(ok))
    print("%s %-4s %s" % ("GREEN" if ok else "RED  ", name, "" if ok else str(why)[:1500]))


IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
D0 = dt.datetime.now(IST).date()
FIX = dt.datetime(D0.year, D0.month, D0.day, 16, 5, tzinfo=IST)
iso = lambda k: (D0 - dt.timedelta(days=k)).isoformat()                    # noqa: E731
fy = lambda d: "%d-%02d" % ((int(d[:4]), int(d[2:4]) + 1) if int(d[5:7]) >= 4 else (int(d[:4]) - 1, int(d[2:4])))      # noqa: E731
MOB = lambda n: "9" + "%09d" % (100000000 + n)                             # made up  # noqa: E731
f = sqlite3.connect(os.environ["FIN_DB"], check_same_thread=False)
f.execute("CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT, note TEXT)")
f.executemany("INSERT INTO setting VALUES (?,?,NULL)", [
    ("darpan.owners", "manoj"), ("lab.staff.on", "1"), ("lab.staff.logins", "ranjit,sukhveer"), ("lab.journey.on", "1"), ("lab.collect.on", "1"), ("lab.journey.since", iso(25)), ("lab.journey.lead", "labmate"),
    ("lab.backlog.cut", iso(25)), ("lab.backlog.until", iso(-5)), ("lab.staff.since", iso(12)), ("lab.desk.logins", "bhawna"), ("lab.reception.logins", "shivani,alisha,shavez")])
f.execute("CREATE TABLE patient_ref (id INTEGER PRIMARY KEY, clinic_id TEXT NOT NULL UNIQUE, name TEXT, mobile TEXT, merged_into INTEGER)")
f.executemany("INSERT INTO patient_ref (clinic_id, name, mobile) VALUES (?,?,?)", [("501", "RAKESH VERMA", MOB(1)), ("502", "SOMEONE ELSE", MOB(2)), ("503", "NO MOBILE", None), ("504", "MEENA GUPTA", MOB(4)), ("505", "PHOOL WATI", MOB(5))])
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
    x.executescript("CREATE TABLE IF NOT EXISTS lm_master (tbl TEXT NOT NULL, i INTEGER NOT NULL, row TEXT, PRIMARY KEY (tbl, i));CREATE TABLE IF NOT EXISTS lm_master_meta (k TEXT PRIMARY KEY, v TEXT);")
L.execute("CREATE TABLE admissions (id INTEGER PRIMARY KEY, fy TEXT, scheme TEXT, sno INTEGER, month TEXT, name TEXT, doctor TEXT, doa TEXT, dod TEXT, ipd TEXT, uhid TEXT, amount REAL, paid_month TEXT, source TEXT)")
ROWS = json.load(open(KDIR + "/made/lm_rows.json", encoding="utf-8")) + [["G06S01T03", "FOLLICLE STIMULATING HORMONE", 500, 0], ["G06S01T05", "LUTEINIZING HORMONE", 500, 0], ["G15S01T25", "ULTRASOUND FOLLICULAR STUDY", 800, 0], ["G08S01T88", "ANTI DS DNA OLD", 900, 0]]
J9 = lambda c, nm, ch: json.dumps({"Group": c[:3], "subgroup": c[3:6], "Tgrpcod": c[6:], "Desc": nm, "Charge": str(ch), "Reptday": "0", "booked_code": "", "TestNotInUse": "False"})      # noqa: E731
for i, (cd, nm, ch, _u) in enumerate(ROWS):
    if len(cd) == 9:
        L.execute("INSERT INTO lm_master VALUES ('TEST',?,?)", (i, J9(cd, nm, ch)))
    elif len(cd) == 6:
        L.execute("INSERT INTO lm_master VALUES ('subgroup',?,?)", (i, json.dumps({"Group": cd[:3], "Tgrpcod": cd[3:], "Desc": nm, "Charge": str(ch)})))
    else:
        L.execute("INSERT INTO lm_master VALUES ('group',?,?)", (i, json.dumps({"Gcode": cd, "Desc": nm, "Charge": str(ch)})))
for i, (cd, nm, ch) in enumerate((("G00S06T01", "A-1 +", 2870), ("G00S06T03", "A", 940), ("G00S06T04", "VD +", 1650), ("G00S06T05", "VDP", 2100), ("G00S06T06", "BHP", 2080), ("G00S06T07", "PP1", 3900),
                                  ("G00S06T08", "PP2", 6300), ("G00S06T09", "PREOPERATIVE PACKAGE", 1850), ("G00S06T12", "COMPLETE BONE HEALTH PANEL", 2950))):
    L.execute("INSERT INTO lm_master VALUES ('TEST',?,?)", (900 + i, J9(cd, nm, ch)))
    L.execute("INSERT INTO lm_master VALUES ('profile',?,?)", (i, json.dumps({"Sub_code": cd, "Test1": "G01S01T12", "Test2": "G02S01T06"})))
L.executemany("INSERT INTO lm_master_meta VALUES (?,?)", [("asof", iso(0) + " 05:00:00"), ("copy", "x"), ("loaded_at", iso(0))])
CBC, UA, CRE, TSH = "G00S01T09", "G02S01T11", "G02S01T10", "G06S02T03"
N, AN = [0], [0]


def bill(k, hm, srl, name, tests=(CBC,), co="1 NKP", net=500, bal=0, req=None, oth=None, ipd=None, ref="DR ARORA, M.D.", receipt=None, printed=None):
    N[0] += 1
    r, d = "2620%04d" % N[0], iso(k)
    L.execute("INSERT INTO bills (source, refno, bill_date, fy, srlno, name, age, sex, refby, company, p_charge, disc, net, receipt, bal, oth_refno, ipd_no, cancelled, raw, asof, req_no) VALUES ('labpc',?,?,?,?,?,'40 Yr.','M',?,?,"
              "?,0,?,?,?,?,?,0,'{}',?,?)", (r, "%s %s:00" % (d, hm) if k < 9 else d, fy(d), str(srl), name, ref, co, net, net, net - bal if receipt is None else receipt, bal, oth, ipd, iso(0) + " 15:07:00", req))
    for t in tests:
        L.execute("INSERT INTO bill_tests VALUES ('labpc',?,?,'',?)", (r, t, d))
    if printed:
        L.execute("INSERT INTO lm_report (source, refno, printed, first_print) VALUES ('labpc',?,'Y',?)", (r, d + " %s:00" % printed))
    return "labpc|" + r


def act(k, hm, key, a, net=0, receipt=0, tests=CBC, disc=0, login="AAR", gone=False):
    AN[0] += 1
    ref = key.split("|")[1] if key else ""
    b = L.execute("SELECT bill_date, srlno FROM bills WHERE refno=?", (ref,)).fetchone() if ref else ("", "")
    L.execute("INSERT INTO lm_activity (source, id, at, login, pc, act, refno, bill_date, srlno, p_charge, disc, net, receipt, bal, booked_test, gone_at) VALUES ('labpc',?,?,?,'LABPC',?,?,?,?,?,?,?,?,0,?,?)",
              (AN[0], iso(k) + " %s:00" % hm, login, a, ref, b[0], b[1], net + disc, disc, net, receipt, tests, iso(0) if gone else None))
    return "row|labpc|%d" % AN[0]


B = {}
OWNR = "Dr Manoj Agarwal"
B["ok"] = bill(0, "15:40", 1, "RAKESH VERMA", req="8201")                    # our counter; reception enters it first
B["cid"] = bill(0, "15:50", 2, "MEENA GUPTA", (TSH,), req="8202", ref=OWNR)  # clinic ID in Labmate, the name agrees
B["wrong"] = bill(0, "15:51", 3, "POOJA RANI", req="8203")                   # clinic ID of somebody else
B["dth"] = bill(0, "15:52", 5, "PHOOL WATI", (CRE,), net=200, bal=200, co="DTH AYUSHMAN", oth="IPD-5012", ipd="5012", ref=OWNR)
B["ctr"] = bill(0, "15:53", 6, "CENTRE WALA", (CRE,), req="7501")            # a collection centre's slip
B["old"] = bill(0, "09:00", 7, "SUBAH WALA", req="8204", printed="10:00")    # before he turned it on
L.executemany("UPDATE bills SET clinic_id=? WHERE refno=?", [("504", B["cid"].split("|")[1]), ("502", B["wrong"].split("|")[1]), ("505", B["dth"].split("|")[1])])
L.commit()
L.close()
DL.commit()
DL.close()


def q(sql, *a):
    c = sqlite3.connect(os.environ["LAB_DB"])
    try:
        return c.execute(sql, a).fetchall()
    finally:
        c.close()


def lm_md5():
    return hashlib.md5("".join(repr(q("SELECT * FROM %s ORDER BY 1, 2, 3" % t)) for t in ("bills", "bill_tests", "lm_master", "lm_receipt_user", "lm_report", "lm_activity", "admissions", "admissions_labmate")).encode()).hexdigest()


with open(os.environ["LAB_BEAT"], "w", encoding="utf-8") as fh:
    json.dump({"received_ts": int(time.time()) - 60}, fh)
MD0 = lm_md5()
from flask import Flask                                                   # noqa: E402

import lab_door                                                           # noqa: E402
import lab_journey as J                                                   # noqa: E402
import lab_staff as LS                                                    # noqa: E402

CLK = [FIX]
J.now = lambda: CLK[0]
LS.now = lambda: CLK[0]
app = Flask("w1554")
lab_door.init(app, lambda: f)
cl = app.test_client()
import lab_masters_page as MP_                                            # noqa: E402
MP_.seed_mka()
_c = MP_.con_ro(); _m5 = MP_.model5(_c); _c.close()
for d in _m5["m"]["pkgs"]:
    v = d["now"]; MP_._write("m_pkg", d["key"], "all", json.dumps({"tests": v["tests"], "offer": v["offer"], "mrp": v["mrp"], "group": d["section"]}), "manoj")
try:
    import lab_master as LM                                               # noqa: E402
    LM.seed()
except Exception as ex:                                                   # noqa: BLE001
    print("no test master: %s" % ex)


def raw(u, p, method="get", **kw):
    WHO["user"] = u
    r = getattr(cl, method)(p, **kw)
    return r.status_code, r.get_data(as_text=True)


def get(u, p):
    s, h = raw(u, "/finance/lab/b/" + p)
    fn = os.path.join(OUT or TMP, re.sub(r"[^a-z0-9]+", "_", p) + ".html")
    if OUT and s == 200 and h.startswith("<!doctype") and not os.path.exists(fn):
        with open(fn, "w", encoding="utf-8") as fh:
            fh.write(h)
    return s, h


def do(u="bhawna", **j):
    WHO["user"] = u
    r = cl.post("/finance/lab/b/do", json=j)
    return r.status_code, (r.get_json(silent=True) or {})


def text(h):
    h = re.sub(r"(?s)<(script|style)\b.*?</\1>", " ", h)
    return re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", h))).strip()


import struct                                                             # noqa: E402

import lab_msg as M                                                       # noqa: E402
import lab_phone as LP                                                    # noqa: E402

OWN, PG, API = "/finance/lab/messages", "/finance/lab/messages/calls", "/finance/api/lab/phone"
TOK = "ab" * 24
fput = lambda k, v: (f.execute("INSERT OR REPLACE INTO setting VALUES (?,?,NULL)", (k, v)), f.commit())      # noqa: E731
naive = lambda t: t.replace(tzinfo=None)                                   # noqa: E731


def post(u, p, **j):
    WHO["user"] = u
    r = cl.post(p, json=j)
    return r.status_code, (r.get_json(silent=True) or {})


def ph(p, data=b"-", key=None, ctype="text/plain"):
    WHO["user"] = ""
    return cl.post(API + p, data=data, headers={"X-Phone-Token": TOK if key is None else key}, content_type=ctype)


def sound(secs, n=4000):
    return b"\0\0\0\x18ftypM4A " + b"\0" * n + b"\0\0\0\x6cmvhd" + b"\0" * 12 + struct.pack(">II", 1000, secs * 1000) + b"\0" * 80


def nm(who, mins):
    return "Call recording %s_%s.m4a" % (who, (naive(CLK[0]) + dt.timedelta(minutes=mins)).strftime("%y%m%d_%H%M%S"))


def pushes(word):
    try:
        with open(os.environ["LAB_PUSH_STUB"], encoding="utf-8") as fh:
            return [z for z in map(json.loads, fh) if word in z["payload"]["title"]]
    except OSError:
        return []


F = {}
DOORS = ("/tick", "/list", "/put", "/ask", "/report", "/copy")


def t_shut():
    r = [ph(p, key=k).status_code for p in DOORS for k in ("", "x", TOK)]      # no key made yet: nothing opens
    fput("lab.msg.token", TOK)
    r += [ph(p, key=k).status_code for p in DOORS for k in ("", "x")]
    return set(r) == {401}, r


def t_setup():
    a, h = raw("manoj", OWN)
    dr = raw("bhawna", OWN)[1]
    s, j = post("manoj", PG + "/do", a="code")
    no_ = post("bhawna", PG + "/do", a="code")[0]
    go = lambda **d: cl.post(API + "/setup", data=d)                       # noqa: E731
    bad = go(code="%06d" % ((int(j["code"]) + 1) % 1000000)).get_data(as_text=True)
    p = go(code=j["code"]).get_data(as_text=True)
    again = go(code=j["code"]).get_data(as_text=True)
    forms = re.findall(r"name='kind' value='(\w+)'><input type='hidden' name='till' value='(\d+)'><input type='hidden' name='t' value='(\w+)'", p)
    out = {}
    for k, till, t in forms:
        wrong, r = go(kind=k, till=till, t="0" * 64), go(kind=k, till=till, t=t)
        out[k] = (wrong.headers.get("Content-Disposition"), r.headers.get("Content-Disposition") or "", json.loads(r.get_data(as_text=True))["macro"])
    c, k = out["calls"][2], out["copy"][2]
    ct, kt = json.dumps(c), json.dumps(k)
    kinds = [z["m_classType"] for z in c["m_actionList"]]
    chk = [a == 200, "Code for calls and nightly copy" in h, "Calls on the lab mobile" not in dr, s == 200, no_ == 403, "name='kind'" not in bad, "name='kind'" not in again, set(out) == {"calls", "copy"},
           all(z[0] is None and "attachment" in z[1] for z in out.values()), c["m_name"] == "NK calls", k["m_name"] == "NK setup copy", "/portal/" not in ct + kt, TOK in ct and TOK in kt, "SpeakTextAction" not in kinds,
           kinds.count("IfConditionAction") == kinds.count("EndIfAction") == 5, [z["m_classType"] for z in c["m_triggerList"]] == ["RegularIntervalTrigger"], API + "/put?w=3" in ct, API + "/ask" in kt and API + "/copy" in kt,
           TOK not in p, fa_tok() == TOK]
    return all(chk), (chk, kinds)


def fa_tok():
    return f.execute("SELECT value FROM setting WHERE key='lab.msg.token'").fetchone()[0]


def t_list():
    CLK[0] += dt.timedelta(minutes=10)
    F["n"] = [nm("+91 " + MOB(1)[:5] + " " + MOB(1)[5:], -2), nm("Suresh Lab", -3), nm("Dr Manoj Sir", -4), nm("Bhawna", -5), nm("Old One", -90), nm("My Opreator NK", -6)]
    r1 = ph("/tick?s=1&b=80").get_json()
    r = ph("/list?w=1", "\n".join(F["n"]).encode())
    c = LP.rec().con()
    seen = sorted(z[0] for z in c.execute("SELECT fname FROM seen")); left = c.execute("SELECT COUNT(*) FROM leftout").fetchone()[0]
    c.close()
    return r1.get("way") in ("list-1", "list-2") and r.status_code == 200 and seen == sorted(F["n"][:2]) and left == 3, (r1, r.status_code, len(seen), left)


def t_put():
    got = []
    au = lambda p, b: ph(p, b, ctype="audio/mp4").status_code              # noqa: E731
    j = ph("/tick?s=2").get_json()
    half, wrong = au("/put?w=1&k=" + j["id"], b"\0\0\0\x18ftypM4A half"), au("/put?w=1&k=" + "0" * 64, sound(30))
    first = j["file"] == F["n"][0]
    r = au("/put?w=1&k=" + j["id"], sound(95 if first else 2)); got.append(j["file"])
    j2 = ph("/tick?s=2").get_json()
    r2 = au("/put?w=1&k=" + j2["id"], sound(2 if first else 95)); got.append(j2["file"])
    j3 = ph("/tick?s=2").get_json()
    fs = os.listdir(os.path.join(TMP, "phone", "audio"))
    return half == 400 and wrong == 400 and r == r2 == 200 and sorted(got) == sorted(F["n"][:2]) and j3 == {} and len(fs) == 2 and oct(os.stat(os.path.join(TMP, "phone")).st_mode)[-3:] == "700", (half, wrong, r, r2, j3, len(fs))


def eng():
    ai = json.dumps({"kind": "patient", "summary": "Asked if the report is ready.", "result": "Told tomorrow.", "call_back": True, "complaint": True, "complaint_note": "The report is two days late."})
    return (lambda items: {k: "रिपोर्ट कब मिलेगी, मेरा नंबर %s है" % MOB(9) for k in items}), (lambda text_, secs: ai)


def t_work():
    r = LP.work(eng)
    n1 = len(pushes("Complaint"))
    LP.work(eng)
    ps = pushes("Complaint")
    m = [z[0] for z in q("SELECT st FROM lab_rec ORDER BY st")]
    return r["heard"] == 1 and r["read"] == 1 and n1 == len(ps) == 1 and ps[0]["user"] == "manoj" and MOB(9) not in json.dumps(ps) and m == ["done", "short"], (r, n1, len(ps), m)


def t_page():
    s, h = raw("manoj", PG)
    t = text(h)
    key = q("SELECT key FROM lab_rec WHERE st='done'")[0][0]

    def au(u):
        WHO["user"] = u
        return cl.get(PG + "/a/" + key)
    r = au("manoj")
    no_ = [raw(u, PG)[0] for u in ("bhawna", "shivani", "ranjit")] + [au(u).status_code for u in ("bhawna", "shivani", "ranjit")]
    full = re.findall(r"(?<!\d)[6-9]\d{9}(?!\d)", h) + re.findall(MOB(1)[:5] + " ", h)
    post("manoj", PG + "/do", a="sw", k="see", v=1)
    dr = raw("bhawna", PG)
    d2 = post("bhawna", PG + "/do", a="sw", k="rec", v=0)[0]
    post("manoj", PG + "/do", a="sw", k="see", v=0)
    miss = [w for w in ("Asked if the report is ready", "Complaint", "Promised to call back", "2 calls", "3 left alone", "1 min 35 s", "Dr Manoj Sir", "•••• " + MOB(1)[-4:]) if w not in t]
    return s == 200 and not miss and not full and r.status_code == 200 and r.get_data()[4:8] == b"ftyp" and no_ == [403] * 6 and dr[0] == 200 and "Never take" not in dr[1] and d2 == 403 and "Calls on the lab mobile" in raw("manoj", OWN)[1], (s, miss, len(full), r.status_code, no_, dr[0], d2, t[:300])


def later():
    LP.time.time = lambda: REAL() + 200


REAL = time.time


def t_names():
    k = q("SELECT key FROM lab_rec WHERE who='Suresh Lab'")[0][0]
    a = post("manoj", PG + "/do", a="skip", k=k)[0]
    gone = not q("SELECT 1 FROM lab_rec WHERE key=?", k) and not os.path.exists(os.path.join(TMP, "phone", "audio", k + ".m4a"))
    ph("/list?w=1", nm("Suresh Lab", -1).encode()); j = ph("/tick?s=2").get_json()
    b = post("manoj", PG + "/do", a="take", n="dr manoj sir")[0]
    ph("/list?w=1", F["n"][2].encode()); j2 = ph("/tick?s=2").get_json()
    return a == 200 and gone and j == {} and b == 200 and j2.get("file") == F["n"][2], (a, gone, j, b, j2)


def t_off():
    n = nm("New Caller", -1)
    ph("/list?w=1", n.encode())
    post("manoj", PG + "/do", a="sw", k="rec", v=0)
    n2 = nm("Newer Caller", 0)
    ph("/list?w=1", n2.encode()); a = ph("/tick?s=2").get_json(); b = ph("/tick?s=1").get_json(); w = LP.work(eng)
    post("manoj", PG + "/do", a="sw", k="rec", v=1)
    c = LP.rec().con(); s = c.execute("SELECT COUNT(*) FROM seen WHERE fname=?", (n2,)).fetchone()[0]; c.close()
    return a == {} and b == {} and w == {} and s == 0, (a, b, w, s)


def t_road3():
    n = nm("Third Road", -1)
    c = LP.rec().con(); c.execute("DELETE FROM seen WHERE key NOT IN (SELECT key FROM rec)"); c.close()
    r = ph("/list?w=3", n.encode()).get_data(as_text=True).split("\n")
    z = ph("/put?w=3&k=" + r[0], sound(20), ctype="audio/mp4").status_code
    no_ = ph("/list?w=3", b"ls: /storage/emulated/0/Recordings/Call: Permission denied").get_data(as_text=True)
    h = text(raw("manoj", OWN)[1])
    ph("/list?w=3", b"")
    h2 = text(raw("manoj", OWN)[1])
    return len(r[0]) == 64 and r[1] == n and z == 200 and no_ == "" and "cannot open its recordings" in h and "cannot open its recordings" not in h2, (r[1:], z, no_, h[:300])


def macros(off=False):
    a = {"m_name": "NK WhatsApp", "m_GUID": 1, "m_enabled": True, "m_actionList": [{"m_classType": "X", "headers": "k " + TOK[:20] + " " + TOK}, {"m_classType": "Y", "say": "key" + TOK + "z"}],
         "localVariables": [{"m_name": "msg", "m_type": 4, "m_stringValue": "a patient's words"}]}
    b = {"m_name": "NK calls", "m_GUID": 2, "m_enabled": not off, "m_actionList": []}
    return ("#clinic-macro-file\n%s\n#clinic-macro-file\n%s\n" % (json.dumps(a), json.dumps(b))).encode()


def t_copy():
    a = ph("/ask?s=1").get_json()
    b = ph("/report", b"chosen /data/x/files/macros\nmodel SM-A000\nandroid 14\npackage:com.whatsapp.w4b\npackage:com.secret.app\n").status_code
    c = ph("/copy?w=1", macros()).status_code
    d, e = ph("/ask?s=2").get_json(), ph("/ask?s=1").get_json()
    k = LP.cop().con(); body = [z[0] for z in k.execute("SELECT body FROM copy WHERE phone='labmobile'")]; rep = k.execute("SELECT v FROM kv WHERE k='report'").fetchone()[0]; k.close()
    h = text(raw("manoj", OWN)[1])
    return a == {"way": "copy-now"} and b == 200 and c == 200 and d == {} and e == {} and len(body) == 1 and TOK not in body[0] and "{{PHONE_TOKEN}}" in body[0] and "patient's words" not in body[0] and "secret" not in rep and "Last copied" in h, (a, b, c, d, e, len(body), h[:200])


def t_changed():
    CLK[0] = (CLK[0] + dt.timedelta(days=1)).replace(hour=2, minute=40)
    a = ph("/ask?s=1").get_json(); b = ph("/copy?w=1", macros(True)).status_code
    n0 = len(pushes("macros are different"))
    CLK[0] = CLK[0].replace(hour=9)
    ph("/ask?s=1"); ph("/ask?s=1")
    p = pushes("macros are different")
    LP.mirror()
    CLK[0] -= dt.timedelta(days=1)
    return a == {"way": "copy-now"} and b == 200 and n0 == 0 and len(p) == 1 and "NK calls" in p[0]["payload"]["body"] and p[0]["payload"]["url"] == OWN and len(q("SELECT 1 FROM lab_phone_copy")) == 2, (a, b, n0, p)


def t_apart():
    R = LP.rec()
    return R.DB.startswith(TMP) and LP.cop().DB.startswith(TMP) and "phone_rec" not in sys.modules and "phone_copy" not in sys.modules and "diagnostic laboratory" in R.PROMPT and R.OFF.startswith(TMP), (R.DB, R.OFF)


def t_missing():
    LP._M.clear(); was = LP.REC_PY; LP.REC_PY = "/none/phone_rec.py"
    a, h = raw("manoj", OWN); b = raw("manoj", PG)
    LP.REC_PY = was; LP._M.clear()
    return a == 200 and "Messages on" in h and b[0] == 200 and "cannot be read just now" in b[1], (a, b[0])


for n_, fn in (("SHUT", t_shut), ("SETUP", t_setup), ("LIST", t_list), ("PUT", t_put), ("WORK", t_work), ("PAGE", t_page), ("NAMES", t_names), ("OFF", t_off), ("ROAD3", t_road3), ("COPY", t_copy), ("CHANGED", t_changed), ("APART", t_apart), ("MISSING", t_missing)):
    safe(n_, fn)
print("ONE %d/%d" % (sum(RES), len(RES)))

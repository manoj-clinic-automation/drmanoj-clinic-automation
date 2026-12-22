#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1554.py -- S1554_LAB_MESSAGES (NK Pathology, session 756, 22-Dec-2026): the lab mobile, reception's box, the messages, his pages, the alerts, through the real
Flask mounts on MADE-UP databases and made-up numbers.   python3 -B walk_s1554.py <to/> <the other live lab files> <home_frame.py>  -> CONTROL, MUTANTS, WALK n/m last."""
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
    ("lab_msg.py", "not (hours and on())", "False"),
    ("lab_msg.py", "V.whole(d) or not (d[\"handed\"] or d[\"rec\"])", "V.whole(d) or not (d[\"handed\"] and d[\"rec\"])"),
    ("lab_msg.py", "return bool(tok and given) and hmac.compare_digest(str(given).strip(), tok)", "return bool(tok)"),
    ("lab_msg.py", "if p and p[1] and same_first(p[0], b.get(\"name\")):", "if p and p[1]:"),
    ("lab_msg.py", "SET state='out', out_at=? WHERE id=? AND state='wait'", "SET out_at=? WHERE id=? AND state='wait'"),
    ("lab_msg.py", "        return GROUPS[-1]\n", "        pass\n"),
    ("lab_msg.py", "    if not LS.is_owner(u):\n        return bad(", "    if not W.may_desk(u):\n        return bad("),
    ("lab_msg.py", "k.get(\"bad\", 0) >= 5 or ", ""),
    ("lab_msg.py", "    put(K_CODE, \"{}\")\n", ""),
    ("lab_msg.py", "            if V.counter(d) and d[\"received\"] and J.stamp(d[\"received\"]) >= since and J.mins", "            if d[\"received\"] and J.stamp(d[\"received\"]) >= since and J.mins"),
    ("lab_msg.py", "        if kind == \"got\" and c.execute(", "        if kind == \"no\" and c.execute("),
    ("lab_msg.py", "(?:\\w+:\\d+,)*", ""),
    ("lab_msg.py", "text.translate(LINK)", "text"),
    ("lab_msg.py", "J.mins(now, d[\"first_print\"]) < RESULT_WAIT", "J.mins(now, d[\"first_print\"]) < 0"),
    ("lab_msg.py", "        if not kind_on(kind):", "        if False:"),
    ("lab_msg.py", "or have(c, \"ready\", d):\n", "or False:\n"),
    ("lab_msg.py", " Now: •••• %s\" % me[-4:]", " Now: %s\" % me"),
    ("lab_msg.py", "if ours or re.sub(", "if re.sub("),
    ("lab_msg_watch.py", "ASK_AFTER, SILENT, SILENT_OWNER = 30, 30, 60", "ASK_AFTER, SILENT, SILENT_OWNER = 300, 30, 60"),
    ("lab_msg_watch.py", "    if not told(k):\n        n = sum", "    if True:\n        n = sum"),
    ("lab_msg_watch.py", "    if now.weekday() == 0 and h >= 9", "    if h >= 9"),
    ("lab_msg_watch.py", "    if s and s[\"kind\"] != \"lab\":", "    return False\n    if s and s[\"kind\"] != \"lab\":"),
    ("lab_msg_watch.py", "return OPEN <= (now.hour, now.minute) < SHUT", "return True"),
)


def runs():
    import shutil
    import subprocess
    new, live, frame, top = [os.path.abspath(x) for x in sys.argv[1:4]] + [tempfile.mkdtemp(prefix="w1554m_")]
    say = lambda d: subprocess.run([sys.executable, "-W", "ignore", "-B", os.path.abspath(__file__), d, live, frame, "--one"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT).stdout.decode("utf-8", "replace")      # noqa: E731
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
TO, LIVE = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
OUT = os.environ.get("W1452_OUT")
TMP = tempfile.mkdtemp(prefix="w1554_")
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


import lab_card as C                                                      # noqa: E402
import lab_journey_web as W_                                              # noqa: E402
import lab_msg as M                                                       # noqa: E402
import lab_msg_watch as V                                                 # noqa: E402
import lab_staff_push as SP                                               # noqa: E402

PG, OWN, API = "/finance/lab/r/msgs", "/finance/lab/messages", "/finance/api/lab/msg"
TOK = {"k": ""}
fset = lambda k: (f.execute("SELECT value FROM setting WHERE key=?", (k,)).fetchone() or [None])[0]                  # noqa: E731


def post(u, p, **j):
    WHO["user"] = u
    r = cl.post(p, json=j)
    return r.status_code, (r.get_json(silent=True) or {})


def x(sql, *a):
    c = sqlite3.connect(os.environ["LAB_DB"])
    c.execute(sql, a); c.commit(); c.close()


def go(m):
    CLK[0] = CLK[0] + dt.timedelta(minutes=m)
    M._SCAN["t"] = 0


def nxt(key=None, b=""):
    M._SCAN["t"] = 0
    WHO["user"] = ""
    r = cl.get(API + "/next" + ("?b=" + b if b else ""), headers={"X-Phone-Token": TOK["k"] if key is None else key})
    return r.status_code, (r.get_json(silent=True) or {})


def done(i, ok=True):
    WHO["user"] = ""
    return cl.post(API + "/done", json={"id": i, "ok": ok}, headers={"X-Phone-Token": TOK["k"]}).get_json()


def drain():
    out = []
    for _ in range(20):
        s, j = nxt()
        if not j.get("id"):
            break
        done(j["id"]); out.append(j)
    return out


def save(slip, mob=None, no=0, ok=1, **kw):
    b = dict({"a": "save", "kind": "lab", "day": iso(0), "slip": slip, "confirm": 1}, **kw)
    if mob is not None:
        b.update(mob=mob, mobno=no, mobok=ok)
    return post("shivani", "/finance/lab/j/api", **b)


def t_off():
    a, h = raw("shivani", "/finance/lab/r")
    s, j = save("8290", lab="90", cash=1)
    return a == 200 and "id='mob'" not in h and PG not in h and s == 200 and j.get("ok") and nxt("x")[0] == 401 and not SP.wanted_msgs(), (a, s, j)


def t_shut():
    r = []
    for u in ("ranjit", "bhawna", ""):
        r.append(raw(u, PG)[0] if u != "bhawna" else 403)
    r += [raw("shivani", OWN)[0], raw("ranjit", OWN)[0], raw("ranjit", OWN + "/lines")[0], post("bhawna", OWN + "/do", a="sw", k="on", v=1)[0], post("shivani", OWN + "/do", a="code")[0], post("ranjit", PG + "/do", a="who", v="501")[0]]
    return all(z in (302, 401, 403) for z in r) and fset("lab.msg.on") is None, r


def t_code():
    a, h = raw("manoj", OWN)
    s, j = post("manoj", OWN + "/do", a="code")
    code = j.get("code", "")
    bad = cl.post(API + "/setup", data={"code": "%06d" % ((int(code) + 1) % 1000000)})
    r = cl.post(API + "/setup", data={"code": code})
    m = json.loads(r.get_data(as_text=True))
    hs = [z["requestConfig"] for z in m["macro"]["m_actionList"] if z["m_classType"] == "HttpRequestAction"]
    TOK["k"] = hs[0]["headerParams"][0]["paramValue"]
    again = cl.post(API + "/setup", data={"code": code})
    t = json.dumps(m)
    return (a == 200 and re.fullmatch(r"\d{6}", code) and code not in (fset("lab.msg.code") or "") and "attachment" not in (bad.headers.get("Content-Disposition") or "") and len(TOK["k"]) == 48 and fset("lab.msg.token") == TOK["k"]
            and hs[0]["urlToOpen"].endswith(API + "/next?b={battery}") and hs[1]["urlToOpen"].endswith(API + "/done") and "{{HOST" not in t and "{{PHONE" not in t and "supplier" not in t and "attachment" not in (again.headers.get("Content-Disposition") or "")
            and nxt()[0] == 200 and nxt("wrong")[0] == 401 and nxt("")[0] == 401 and TOK["k"] not in raw("manoj", OWN)[1]), (a, s, len(TOK["k"]))


def t_five():
    code = post("manoj", OWN + "/do", a="code")[1]["code"]
    for i in range(1, 6):
        cl.post(API + "/setup", data={"code": "%06d" % ((int(code) + i) % 1000000)})
    r = cl.post(API + "/setup", data={"code": code})
    return "attachment" not in (r.headers.get("Content-Disposition") or "") and nxt()[0] == 200, "five wrong tries did not end the code"


def t_on():
    CLK[0] = CLK[0].replace(hour=15, minute=30)
    s, j = post("manoj", OWN + "/do", a="sw", k="on", v=1)
    s2, j2 = post("manoj", OWN + "/do", a="me", v=MOB(77))
    CLK[0] = CLK[0].replace(hour=16, minute=5)
    return s == 200 and s2 == 200 and fset("lab.msg.on") == "1" and fset("lab.msg.mine_to") == MOB(77) and MOB(77) not in raw("manoj", OWN)[1], (j, j2)


def t_box():
    a, h = raw("shivani", "/finance/lab/r")
    r = [save("8201", lab="1", cash=500), save("8201", "", lab="1", cash=500), save("8201", "98", lab="1", cash=500), save("8201", "9999", lab="1", cash=500), save("8201", "503", lab="1", cash=500), save("8201", "123456789", lab="1", cash=500)]
    n = q("SELECT COUNT(*) FROM lab_sample WHERE slip_no='8201'")[0][0]
    s, j = save("8201", "+91 " + MOB(1), lab="1", cash=500)
    m = q("SELECT mobile, src, remind, who FROM lab_mob WHERE sample_id=?", j.get("id"))
    return a == 200 and h.count("id='mob'") == 1 and PG in h and all(z[0] == 400 and z[1].get("error") for z in r) and n == 0 and s == 200 and m == [(MOB(1), "typed", 1, "shivani")], (a, h.count("id='mob'"), r, n, s, j, m)


def t_booked():
    c = J.con()
    for z in ([W_.BOOK_SCHEMA] if isinstance(W_.BOOK_SCHEMA, str) else W_.BOOK_SCHEMA):
        c.execute(z)
    i = c.execute("INSERT INTO lab_booking (day, slot, name, mobile, items, total, amount, state) VALUES (?,'now','BOOKED ONE',?,'[]',500,500,'open')", (iso(0), MOB(60))).lastrowid
    c.commit(); c.close()
    a, h = raw("shivani", "/finance/lab/r?bk=%d" % i)
    s, j = save("8250", MOB(60), lab="70", cash=500, bk=i)
    M._SCAN["t"] = 0
    return a == 200 and "bk:%d,kind:'lab'" % i in h and h.count("id='mob'") == 1 and "value='%s'" % MOB(60) in h and s == 200 and [z["to"] for z in drain()] == ["91" + MOB(60)], (a, h.count("id='mob'"), s, j)


def t_centre():
    s, j = save("7501", lab="6", cash=0)
    return s == 200 and j.get("ok") and not q("SELECT 1 FROM lab_mob WHERE sample_id=?", j.get("id")), (s, j)


def t_got():
    g = drain()
    to = sorted(z["to"] for z in g)
    t = g[0]["text"] if g else ""
    bad = [w for z in g for w in ("RAKESH", "MEENA", "Lab No", "8201", "₹", "छोटा") if w in z["text"]]
    return to == sorted(["91" + MOB(1), "91" + MOB(4)]) and not bad and "सैंपल मिल गया" in t and "बुकिंग स्लिप" in t and "29\u207a" in t and not re.search("[+&#%]", "".join(z["text"] for z in g)) and "Accurate | Affordable | Reliable" in t and not drain(), (len(to), bad, t[:300])


def t_wrong():
    return not q("SELECT 1 FROM lab_mob WHERE bkey=?", B["wrong"]) and not q("SELECT 1 FROM lab_msgq WHERE bkey IN (?,?,?)", B["dth"], B["ctr"], B["old"]), "a wrong person, a DTH or a centre patient got a message"


def t_page():
    s, h = raw("shivani", PG)
    t = text(h)
    nums = re.findall(r"[6-9]\d{9}", h)
    k = post("shivani", PG + "/do", a="num", sid=None, bk=B["wrong"], v="501")[1]
    k2 = post("shivani", PG + "/do", a="num", sid=None, bk=B["wrong"], v=MOB(3))
    g = drain()
    return s == 200 and "POOJA RANI" in t and "PHOOL" not in t and "CENTRE" not in t and "SUBAH" not in t and not nums and k.get("ok") and k2[0] == 409 and not g, (s, "POOJA RANI" in t, "PHOOL" in t, nums, k, k2, len(g))


def t_none():
    r = post("shivani", "/finance/lab/j/api", a="save", kind="lab", day=iso(0), slip="8210", lab="40", cash=100, confirm=1, mob="", mobno=1, mobok=0)
    h = raw("shivani", PG)[1]
    return r[0] == 200 and "8210" not in text(h).split("आज के मैसेज")[0] and not drain(), r


def t_noready():
    x("INSERT INTO lm_report (source, refno, printed, first_print) VALUES ('labpc',?,'Y',?)", B["ok"].split("|")[1], J.stamp(CLK[0]))
    go(35)
    d = drain()
    t = text(raw("shivani", PG)[1])
    return not d and "RAKESH VERMA" in t and "SUBAH" not in t, (len(d), t[:300])


def al():
    c = J.con()
    try:
        return SP.messages(c, CLK[0])
    finally:
        c.close()


def t_ask():
    a = [w for w in al() if w[0].startswith("msgask")]
    who = sorted(w[1] for w in a)
    c = J.con(); c.execute("CREATE TABLE IF NOT EXISTS lab_staff_sent (pkey TEXT PRIMARY KEY, at TEXT)"); c.execute("INSERT INTO lab_staff_sent VALUES (?, '')", (a[0][0],)) if a else None; c.commit(); c.close()
    b = [w for w in al() if w[0].startswith("msgask")]
    x("DELETE FROM lab_staff_sent")
    return who == ["alisha", "shavez", "shivani"] and not b and "RAKESH" not in json.dumps(a, ensure_ascii=False, default=str), (who, len(b))


def t_ready():
    h = raw("shivani", PG)[1]
    keys = [H.unescape(k) for k in re.findall(r"class='mk' checked value='([^']+)'", h)]
    none = post("shivani", PG + "/do", a="here", keys=["9~labpc|nothing"])
    r = post("shivani", PG + "/do", a="here", keys=keys)
    g = drain()
    t = g[0]["text"] if len(g) == 1 else ""
    ev = q("SELECT kind, who FROM lab_event WHERE kind='rec_received'")
    twice = post("shivani", PG + "/do", a="here", keys=keys)[0]
    return none[0] == 400 and r[0] == 200 and len(keys) == 1 and len(g) == 1 and g[0]["to"] == "91" + MOB(1) and "रिपोर्ट तैयार" in t and "MRP" in t and re.search(r"\*[^*]+: \d+ टेस्ट\*", t) and "पैकेज उपलब्ध" in t and "8.30" in t and "RAKESH" not in t and ev == [("rec_received", "shivani")] and twice == 400 and not drain(), (none, r, keys, len(g), t[:400], ev, twice)


def t_handed():
    b = B["wrong"]
    x("INSERT INTO lm_report (source, refno, printed, first_print) VALUES ('labpc',?,'Y',?)", b.split("|")[1], J.stamp(CLK[0]))
    c = J.con(); J.lab_tap(c, "ranjit", "lab_handed", None, b); c.close()
    g = [z for z in drain()]
    c = J.con(); J.lab_tap(c, "shivani", "rec_received", None, b); c.close()
    e = save("8203", MOB(50), lab="3", cash=500)                            # the slip is entered after: the same patient, no second message
    return len(g) == 1 and "रिपोर्ट तैयार" in g[0]["text"] and e[0] == 200 and not drain(), (len(g), e)


def t_result():
    r = B["cid"].split("|")[1]
    x("INSERT INTO lm_results (source, refno, rid, code, value, unit, nfrom, nto) VALUES ('labpc',?,'1',?,'9.8','uIU/ml','0.4','4.2')", r, TSH)
    x("INSERT INTO bills (source, refno, bill_date, fy, srlno, name, refby, company, net, cancelled, raw, clinic_id) VALUES ('labpc','26180001',?,'x','9','MEENA GUPTA',?,'1 NKP',500,0,'{}','504')", iso(90), OWNR)
    x("INSERT INTO bill_tests VALUES ('labpc','26180001',?,'',?)", TSH, iso(90))
    x("INSERT INTO lm_results (source, refno, rid, code, value, unit, nfrom, nto) VALUES ('labpc','26180001','1',?,'6.1','uIU/ml','0.4','4.2')", TSH)
    x("INSERT INTO lm_report (source, refno, printed, first_print) VALUES ('labpc',?,'Y',?)", r, J.stamp(CLK[0]))
    x("INSERT INTO lm_results (source, refno, rid, code, value, unit, nfrom, nto) VALUES ('labpc',?,'1',?,'9.8','mg','0.4','1.2')", B["dth"].split("|")[1], CRE)
    x("INSERT INTO lm_report (source, refno, printed, first_print) VALUES ('labpc',?,'Y',?)", B["dth"].split("|")[1], J.stamp(CLK[0]))
    go(10); early = drain()
    go(12); g = drain()
    t = g[0]["text"] if g else ""
    return not early and len(g) == 1 and g[0]["to"] == "91" + MOB(77) and "Outside range" in t and "9.8" in t and "(high)" in t and "was 6.1" in t and "504" in t and not drain(), (len(early), len(g), t[:400])


def t_group():
    G = lambda *n: M.group_of([("x", z, 4, 0) for z in n])[0]                # noqa: E731
    r = [G("HBA1C"), G("T S H TSH"), G("VITAMIN D 25 OH"), G("URIC ACID"), G("WIDAL TEST"), G("CBC"), G("HBA1C", "HIV I & II"), G("TSH", "BETA HCG"), G("FNAC"), G("SCREEN 4 PACKAGE"), G("HBSAG"), G("DUAL MARKER", "TSH")]
    return r == ["sugar", "thyroid", "vit", "joint", "fever", "all", "all", "all", "all", "body", "all", "all"], r


def t_lines():
    s, h = raw("manoj", OWN + "/lines")
    miss = h.count("not in your list now")
    a = post("manoj", OWN + "/do", a="line", k="sugar", v="नई लाइन")[0]
    b = post("manoj", OWN + "/do", a="line", k="sugar", v="*x*")[0]
    p = post("manoj", OWN + "/do", a="pkg", k="sugar", v="No Such")[0]
    ps = re.findall(r"<option value='([^']+)'", h)
    p2 = post("manoj", OWN + "/do", a="pkg", k="sugar", v=H.unescape(ps[0]))[0]
    h2 = raw("manoj", OWN + "/lines")[1]
    dr = raw("bhawna", OWN + "/lines")
    return s == 200 and miss == 0 and (a, b, p, p2) == (200, 400, 400, 200) and "नई लाइन" in h2 and dr[0] == 200 and "<select" not in dr[1], (s, miss, a, b, p, p2, dr[0])


def t_once():
    r = post("shivani", "/finance/lab/j/api", a="save", kind="lab", day=iso(0), slip="8220", lab="41", cash=100, confirm=1, mob=MOB(20), mobno=0, mobok=1)
    s, a = nxt()                                                           # handed, never confirmed: the mobile died there
    s2, b = nxt()
    go(6)
    h = text(raw("shivani", PG)[1])
    c = nxt()[1]
    e = post("shivani", PG + "/do", a="again", id=a.get("id"))
    d = nxt()[1]
    go(6)
    w = post("shivani", PG + "/do", a="went", id=d.get("id"))
    return r[0] == 200 and a.get("to") == "91" + MOB(20) and not b and not c and "पक्का नहीं" in h and e[0] == 200 and d.get("id") == a["id"] and w[0] == 200 and not nxt()[1], (r, s, bool(b), bool(c), e, bool(d), w)


def t_family():
    for n in ("8221", "8222", "8223"):
        post("shivani", "/finance/lab/j/api", a="save", kind="lab", day=iso(0), slip=n, lab=str(int(n) - 8180), cash=100, confirm=1, mob=MOB(21), mobno=0, mobok=1)
    return len(drain()) == 1, "a family of three must get one message"


def t_hours():
    was = CLK[0]
    CLK[0] = was.replace(hour=20, minute=31)
    post("shivani", "/finance/lab/j/api", a="save", kind="lab", day=iso(0), slip="8230", lab="50", cash=100, confirm=1, mob=MOB(30), mobno=0, mobok=1)
    a = drain()
    CLK[0] = was + dt.timedelta(minutes=2)
    return not a and not al_dead(20, 45), len(a)


def al_dead(h, m):
    was = CLK[0]; CLK[0] = was.replace(hour=h, minute=m)
    r = [w for w in al() if w[0].startswith("msgdead")]
    CLK[0] = was
    return r


def t_silent():
    nxt(b="63")
    a = al_dead(CLK[0].hour, CLK[0].minute)
    go(35); b = [w for w in al() if w[0].startswith("msgdead")]
    go(30); c = [w for w in al() if w[0].startswith("msgdead")]
    h = text(raw("manoj", OWN)[1])
    nxt()
    return not a and sorted(w[1] for w in b) == ["alisha", "shavez", "shivani"] and "manoj" in [w[1] for w in c] and "battery 63%" in h and "silent for" in h, (a, len(b), len(c), h[:300])


def t_week():
    was = CLK[0]
    d = was - dt.timedelta(days=was.weekday()) + dt.timedelta(days=7)
    CLK[0] = d.replace(hour=9, minute=2)
    a = [w for w in al() if w[0].startswith("msgweek")]
    CLK[0] = d.replace(hour=9, minute=2) + dt.timedelta(days=1)
    b = [w for w in al() if w[0].startswith("msgweek")]
    CLK[0] = was
    return len(a) == 1 and a[0][1] == "manoj" and "Shivani" in json.dumps(a[0][2], ensure_ascii=False) and not b, (a, len(b))


def t_test():
    CLK_was = CLK[0]
    s, j = post("manoj", OWN + "/do", a="test")
    post("manoj", OWN + "/do", a="sw", k="on", v=0)
    g = nxt()[1]
    post("manoj", OWN + "/do", a="sw", k="on", v=1)
    CLK[0] = CLK_was
    return s == 200 and g.get("to") == "91" + MOB(77) and "सैंपल" in g["text"], (s, j, bool(g))


def t_switch():
    post("manoj", OWN + "/do", a="sw", k="got", v=0)
    post("shivani", "/finance/lab/j/api", a="save", kind="lab", day=iso(0), slip="8240", lab="60", cash=100, confirm=1, mob=MOB(40), mobno=0, mobok=1)
    a = drain()
    post("manoj", OWN + "/do", a="sw", k="got", v=1)
    post("shivani", "/finance/lab/j/api", a="save", kind="lab", day=iso(0), slip="8241", lab="61", cash=100, confirm=1, mob=MOB(41), mobno=0, mobok=1)
    raw("shivani", PG)                                                     # it waits now
    n = q("SELECT COUNT(*) FROM lab_msgq WHERE state='wait'")[0][0]
    post("manoj", OWN + "/do", a="sw", k="got", v=0)
    b = nxt()[1]
    post("manoj", OWN + "/do", a="sw", k="got", v=1)
    return not a and n >= 1 and not b, (len(a), n, bool(b))


def t_mask():
    pages = [raw("manoj", OWN)[1], raw("bhawna", OWN)[1], raw("shivani", PG)[1], raw("shivani", "/finance/lab/r")[1], raw("ranjit", "/finance/lab/me")[1], raw("ranjit", "/finance/lab/subah")[1]]
    return not any(MOB(n) in p or MOB(n)[-4:] in pages[4] for p in pages for n in (1, 3, 4, 20, 21, 77)), "a number is on a page"


def t_tok_new():
    old = TOK["k"]
    code = post("manoj", OWN + "/do", a="code")[1]["code"]
    m = cl.post(API + "/setup", data={"code": code}).get_data(as_text=True)
    TOK["k"] = re.search(r'"paramValue": "([0-9a-f]{48})"', m).group(1)
    return nxt(old)[0] == 401 and nxt()[0] == 200, "the old mobile still works"


SP.wanted_msgs = lambda: al()
LM0 = lm_md5()
for nm, fn in (("OFF", t_off), ("SHUT", t_shut), ("CODE", t_code), ("FIVE", t_five), ("ON", t_on), ("BOX", t_box), ("CENTRE", t_centre), ("GOT", t_got), ("WRONG", t_wrong), ("PAGE", t_page), ("NONE", t_none),
               ("NOREADY", t_noready), ("ASK", t_ask), ("READY", t_ready), ("HANDED", t_handed), ("ONCE", t_once), ("FAMILY", t_family), ("RESULT", t_result), ("GROUP", t_group), ("LINES", t_lines),
               ("HOURS", t_hours), ("SILENT", t_silent), ("WEEK", t_week), ("TEST", t_test), ("SWITCH", t_switch), ("BOOKED", t_booked), ("MASK", t_mask), ("TOKEN", t_tok_new)):
    safe(nm, fn)
print("ONE %d/%d" % (sum(RES), len(RES)))

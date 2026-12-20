#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1425.py -- S1425_LAB_TEST_STILL_TO_COME (NK Pathology, session 728, 16-Dec-2026), through the real Flask mount on MADE-UP
databases (the scaffold of walk_s1421). python3 -B walk_s1425.py <to/ folder> <the folder with the other live lab files> -> 'WALK n/m'.
  T1 the rest given, the culture's line in Labmate empty: no question, it stays on every list by itself . T2 its result is there:
  given whole . T3 two tests outside, two labs, each marked and each back by itself . T4 our own culture: ready when its result is in
  AND printed after . T5 Labmate's result lines not here: the question as before . T6 a bill that is only the culture . T7 FNAC with a
  CBC: Dr Bhawna's . T8 a wrong test or login refused . T9 the form's own buttons, as the browser sends them . T10 the balance line
  says what the page says (F-2246) . T11 a package and a subgroup . T12 the one-time step: the named bill back, the rest only counted
  . T13 a centre's staff takes the rest, the balance as before . T14 old taps without tests read as before
  T15 "the report came" on the card is the rest, never the test awaited . L1 Labmate untouched"""
import datetime as dt
import hashlib
import html as H
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time

TO, LIVE = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
OUT = os.environ.get("W1425_OUT")
TMP = tempfile.mkdtemp(prefix="w1425_")
BEAT = os.path.join(TMP, "beat.json")
os.makedirs(os.path.join(TMP, "dth"))
os.environ.update(LAB_HOME=TMP, LAB_DB=os.path.join(TMP, "lab.db"), LAB_KEYS=os.path.join(TMP, "none"),
                  FIN_DB=os.path.join(TMP, "finance.db"), LAB_MASTERS_SRC=os.path.join(TMP, "m.json"),
                  LAB_PUSH_STUB=os.path.join(TMP, "p.jsonl"), LAB_BEAT=BEAT, LAB_STAFF_FRESH="0", LAB_CRIT_EVERY="0")
sys.path.insert(0, LIVE)
sys.path.insert(0, TO)
RES = []


def safe(name, fn):
    try:
        ok, why = fn()
    except Exception as ex:                                                # noqa: BLE001
        ok, why = False, "%s: %s" % (type(ex).__name__, ex)
    RES.append(bool(ok))
    print("%s %-4s %s" % ("GREEN" if ok else "RED  ", name, "" if ok else str(why)[:500]))


IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
D0 = dt.datetime.now(IST).date()
FIX = dt.datetime(D0.year, D0.month, D0.day, 16, 5, tzinfo=IST)
iso = lambda k: (D0 - dt.timedelta(days=k)).isoformat()                    # noqa: E731
f = sqlite3.connect(os.environ["FIN_DB"], check_same_thread=False)
f.execute("CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT, note TEXT)")
f.executemany("INSERT INTO setting VALUES (?,?,NULL)", [
    ("darpan.owners", "manoj"), ("lab.staff.on", "1"), ("lab.staff.logins", "ranjit,sukhveer"), ("lab.journey.on", "1"),
    ("lab.collect.on", "1"), ("lab.journey.since", iso(3)), ("lab.backlog.cut", iso(3)), ("lab.backlog.until", iso(-5)),
    ("lab.staff.since", iso(25)), ("lab.desk.logins", "bhawna"), ("lab.reception.logins", "shivani,alisha,shavez")])
f.commit()
WHO = {"user": "manoj"}
fa = type(sys)("finance_app")
fa.current_user = lambda: {"user": WHO["user"]} if WHO["user"] else {}
sys.modules["finance_app"] = fa
with open(os.path.join(LIVE, "lab_reader.py"), encoding="utf-8") as fh:
    SCHEMA = re.search(r'SCHEMA = """(.*?)"""', fh.read(), re.S).group(1)
L = sqlite3.connect(os.environ["LAB_DB"])
DL = sqlite3.connect(os.path.join(TMP, "dth", "lab.db"))
for x in (L, DL):
    x.executescript(SCHEMA)
    have = [r[1] for r in x.execute("PRAGMA table_info(bills)")]
    for col in ("req_no", "clinic_id"):
        if col not in have:
            x.execute("ALTER TABLE bills ADD COLUMN %s TEXT" % col)
    x.executescript("CREATE TABLE IF NOT EXISTS lm_master (tbl TEXT NOT NULL, i INTEGER NOT NULL, row TEXT, PRIMARY KEY (tbl, i));"
                    "CREATE TABLE IF NOT EXISTS lm_master_meta (k TEXT PRIMARY KEY, v TEXT);")
CODE = {}
for i, t in enumerate(("CBC", "URIC ACID", "CREATININE", "URINE R/M", "URINE CULTURE AND SENSITIVITY REPORT", "ANTI CCP", "FNAC")):
    CODE[t] = "G01S01T%02d" % (i + 1)
    L.execute("INSERT INTO lm_master VALUES ('TEST',?,?)", (i, json.dumps({"Group": "G01", "subgroup": "S01", "Tgrpcod": "T%02d" % (
        i + 1), "Desc": t, "Charge": "100", "Reptday": "2" if "CULTURE" in t else "4" if t == "ANTI CCP" else "0", "TestNotInUse": "False"})))
L.executemany("INSERT INTO lm_master_meta VALUES (?,?)", [("asof", iso(0) + " 05:00:00"), ("copy", "x"), ("loaded_at", iso(0))])
N, RN = [0], [0]


def bill(k, hm, srl, name, tests=("CBC",), co="1 NKP", net=500, bal=0, disc=0, req=None, oth=None, ipd=None, printed=False,
         ref="DR ARORA, M.D.", rcpt=()):
    """rcpt: [(days ago, amount, Labmate's mode number)] -- the lines Labmate writes in its receipt table."""
    N[0] += 1
    r = "2620%04d" % N[0]
    d = iso(k)
    L.execute("INSERT INTO bills (source, refno, bill_date, fy, srlno, name, age, sex, refby, company, p_charge, disc, net,"
              " receipt, bal, oth_refno, ipd_no, cancelled, raw, asof, req_no) VALUES ('labpc',?,?,'2026-27',?,?,'40 Yr.','M',?,?,"
              "?,?,?,?,?,?,?,0,'{}',?,?)", (r, "%s %s:00" % (d, hm), str(srl), name, ref, co, net + disc, disc, net, net - bal,
                                            bal, oth, ipd, iso(0) + " 15:07:00", req))
    for t in tests:
        L.execute("INSERT INTO bill_tests VALUES ('labpc',?,?,'',?)", (r, CODE[t], d))
    if printed:
        L.execute("INSERT INTO lm_report (source, refno, printed, first_print) VALUES ('labpc',?,'Y',?)", (r, d + " 18:00:00"))
    for dk, a, m in rcpt:
        RN[0] += 1
        L.execute("INSERT INTO lm_receipt_user VALUES ('labpc',?,?,?,?,?,'AAR',0,?)", ("R%d" % RN[0], r, iso(dk) + " 12:00:00", a,
                                                                                      str(m), iso(0)))
    return "labpc|" + r


CODE["CULTURE"] = CODE["URINE CULTURE AND SENSITIVITY REPORT"]
AID = [0]


def res(bk, **kv):
    """Labmate's result lines of a bill: every test of it has a line; the ones named here hold a value, the others are EMPTY."""
    r = bk.split("|")[1]
    c = sqlite3.connect(os.environ["LAB_DB"])
    c.execute("DELETE FROM lm_results WHERE source='labpc' AND refno=?", (r,))
    for n, (code,) in enumerate(c.execute("SELECT code FROM bill_tests WHERE source='labpc' AND refno=?", (r,)).fetchall()):
        nm = next(k for k, v in CODE.items() if v == code)
        c.execute("INSERT INTO lm_results (source, refno, rid, code, value, asof) VALUES ('labpc',?,?,?,?,?)", (
            r, str(n + 1), code, kv.get("CULTURE" if "CULTURE" in nm else nm.replace(" ", "_"), ""), iso(0)))
    c.commit()
    c.close()


def printed_at(bk, at, act="DP"):
    AID[0] += 1
    c = sqlite3.connect(os.environ["LAB_DB"])
    c.execute("INSERT INTO lm_activity (source, id, at, login, act, refno) VALUES ('labpc',?,?,'AAR',?,?)", (9000 + AID[0], at, act, bk.split("|")[1]))
    c.commit()
    c.close()


B = {}
B["cul"] = bill(1, "12:00", 1, "REST GIVEN", ("CBC", "CULTURE"), printed=True)
B["ok"] = bill(1, "12:05", 2, "ALL HELD", ("CBC", "CULTURE"), printed=True)
B["two"] = bill(1, "12:10", 3, "TWO LABS", ("CBC", "CULTURE", "ANTI CCP"), printed=True)
B["own"] = bill(1, "12:15", 4, "OWN CULTURE", ("CBC", "CULTURE"), printed=True)
B["unk"] = bill(1, "12:20", 5, "NOT HERE", ("CBC", "CULTURE"), printed=True)
B["one"] = bill(1, "12:25", 6, "ONLY CULTURE", ("CULTURE",), printed=True)
B["fn"] = bill(1, "12:30", 7, "NEEDLE TEST", ("CBC", "FNAC"), printed=True)
B["bal"] = bill(1, "12:35", 8, "OWES SOME", net=900, bal=400)
B["lost"] = bill(0, "09:00", 2, "LOST ONE", ("CBC", "CULTURE"), printed=True)
B["lost2"] = bill(0, "09:10", 3, "LOST TWO", ("CBC", "CULTURE"), printed=True)
B["came"] = bill(0, "09:20", 4, "CAME FIRST", ("CBC", "CULTURE"), printed=True)
B["ctr"] = bill(1, "12:40", 9, "CENTRE ONE", ("CBC", "CULTURE"), net=1000, printed=True, ref="DR D.S. MEHTA")
B["oldt"] = bill(1, "12:45", 10, "OLD TAPS", ("CBC", "CULTURE"), printed=True)
B["prs"] = bill(1, "12:50", 11, "PRESS CAME", ("CBC", "CULTURE"), printed=True)
B["kpt"] = bill(1, "12:52", 14, "KEPT ONE", ("CBC", "CULTURE"), printed=True)
B["on2"] = bill(1, "12:27", 13, "ONLY TWO", ("CULTURE",), printed=True)
B["unp"] = bill(1, "12:55", 12, "PAPER FIRST", ("CBC", "CULTURE"))
L.commit()
L.close()
DL.commit()
DL.close()
for _k in ("cul", "two", "own", "lost", "lost2", "came", "ctr", "oldt", "fn", "prs", "kpt"):
    res(B[_k], CBC="11.9")
res(B["ok"], CBC="11.9", CULTURE="Patient report")
res(B["one"])
res(B["unp"])
res(B["on2"])


def lm_md5():
    c = sqlite3.connect(os.environ["LAB_DB"])
    h = hashlib.md5()
    for t in ("bills", "bill_tests", "lm_master", "lm_receipt_user", "lm_report"):
        for r in c.execute("SELECT * FROM %s ORDER BY 1, 2" % t):
            h.update(repr(r).encode())
    c.close()
    return h.hexdigest()


with open(BEAT, "w", encoding="utf-8") as fh:
    json.dump({"received_ts": int(time.time()) - 60}, fh)
MD0 = lm_md5()
from flask import Flask                                                   # noqa: E402

import lab_door                                                           # noqa: E402
import lab_journey as J                                                   # noqa: E402
import lab_one_exam as _X1471                                              # noqa: E402 -- S1471: this walk speaks Labmate's names; walk_s1471 holds the cards' names
_X1471.card = lambda n, code=None: _X1471.say(n)
import lab_staff as LS                                                    # noqa: E402
import lab_look as LK                                                     # noqa: E402
import lab_journey_web as W                                               # noqa: E402

J.now = lambda: FIX
LS.now = lambda: FIX
app = Flask("w1425")
lab_door.init(app, lambda: f)
cl = app.test_client()


def get(u, p):
    WHO["user"] = u
    r = cl.get("/finance/lab/" + p)
    h = r.get_data(as_text=True)
    if OUT and r.status_code == 200 and h.startswith("<!doctype"):
        with open(os.path.join(OUT, re.sub(r"[^a-z0-9]+", "_", p) + ".html"), "w", encoding="utf-8") as fh:
            fh.write(h)
    return r.status_code, h


def api(j, u="shivani"):
    WHO["user"] = u
    r = cl.post("/finance/lab/j/api", json=j)
    return r.get_json(silent=True) or {"status": r.status_code}


def text(h):
    h = re.sub(r"(?s)<(script|style)\b.*?</\1>", " ", h)
    return re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", h))).strip()


def rep(p="r/reports"):
    return text(get("shivani", p)[1].split("id='dhoondo'")[0])



def row_of(nm, u="shivani", p="r/reports"):
    h = get(u, p)[1]
    return next((H.unescape("<div class='kr'" + x.split("<section")[0]) for x in h.split("<div class='kr'")[1:] if nm in x), "")


def it(k):
    c = J.con()
    try:
        return J.item_of(c, None, B[k])
    finally:
        c.close()


def give(k, to="मरीज़", **kw):
    return api(dict({"a": "handover", "bk": B[k], "to": to}, **kw))


def lists(nm):
    return [bool(row_of(nm, u, p)) for u, p in (("shivani", "r/reports"), ("shivani", "r"), ("ranjit", "pending"), ("bhawna", "desk"))]


CUL = "URINE CULTURE AND SENSITIVITY REPORT"


def ask(h):
    """the last word of give(...): the question the page would put"""
    m = re.search(r"give\(this,.*?,(\"[^\"]*\")\)", h)
    return json.loads(m.group(1)) if m else None


def T1():
    r = row_of("REST GIVEN")
    g = give("cul")
    r2 = row_of("REST GIVEN")
    e = [x["kind"] for x in it("cul")["events"]]
    return ask(r) == "" and "अभी बाकी URINE CULTURE · लैब में" in text(r) and g == {"ok": True, "left": CUL} and lists("REST GIVEN") == [True] * 4 and \
        "बाकी रिपोर्ट दे दी" in text(r2) and "URINE CULTURE" in text(r2) and "दी ✓" not in r2 and e[-2:] == ["handed_over", "part_left"], (text(r), ask(r), g, lists("REST GIVEN"), text(r2), e)


def T2():
    r = row_of("ALL HELD")
    g = give("ok")
    return ask(r) == "" and "अभी बाकी" not in text(r) and g == {"ok": True} and lists("ALL HELD") == [False] * 4 and it("ok")["over"], (text(r), g, lists("ALL HELD"))


def T3():
    a = api({"a": "place", "bk": B["two"], "lab": "MDC", "due": iso(-2), "tests": [CODE["CULTURE"]]}, u="ranjit")
    b = api({"a": "place", "bk": B["two"], "lab": "Agilus", "due": iso(-4), "tests": [CODE["ANTI CCP"]]}, u="ranjit")
    r, lab0 = row_of("TWO LABS"), text(row_of("TWO LABS", "ranjit", "pending"))
    d0 = it("two")
    g = give("two")
    lab = text(row_of("TWO LABS", "ranjit", "pending"))
    r2 = row_of("TWO LABS")
    bk = api({"a": "back", "bk": B["two"], "tests": [CODE["CULTURE"]]})
    r3 = row_of("TWO LABS")
    g2 = give("two")
    d4, r4 = it("two"), row_of("TWO LABS")
    mk = api({"a": "made", "bk": B["two"]}, u="ranjit")
    t5 = text(row_of("TWO LABS"))
    g3 = give("two")
    return (a.get("ok") and b.get("ok") and [x["lab"] for x in J.out_groups(d0)] == ["MDC", "Agilus"] and "URINE CULTURE · MDC में · " in text(r) and
            "ANTI CCP · Agilus में" in text(r) and "Agilus, MDC में" in lab0 and "Agilus, MDC में" in lab and "URINE CULTURE: MDC" in lab and "ANTI CCP: Agilus" in lab and "MDC रिपोर्ट" not in lab and
            g.get("left") == CUL + ", ANTI CCP" and "MDC रिपोर्ट आ गई" in r2 and "Agilus रिपोर्ट आ गई" in r2 and bk.get("ok") and "रिसेप्शन पर" in text(r3) and
            "ANTI CCP · Agilus में" in text(r3) and "URINE CULTURE · MDC" not in text(r3) and g2.get("left") == "ANTI CCP" and d4["part"] and
            d4["proc"]["lab"] == "Agilus" and "MDC" not in text(r4).split("कौन")[0] and mk.get("ok") and "तैयार — लैब से लेनी है" in t5 and g3 == {"ok": True} and
            lists("TWO LABS") == [False] * 4), (a, b, text(r), lab, g, text(r2), text(r3), g2, text(r4), t5, g3, lists("TWO LABS"))


def T4():
    g = give("own")
    s1 = it("own")["status"][0]
    res(B["own"], CBC="11.9", CULTURE="Patient report")
    s2 = it("own")["status"][0]
    printed_at(B["own"], iso(0) + " 10:00:00")                             # a print from before the rest was given says nothing
    s3 = it("own")["status"][0]
    printed_at(B["own"], iso(0) + " 18:00:00")
    d, t = it("own"), text(row_of("OWN CULTURE"))
    tab = row_of("OWN CULTURE", "ranjit", "pending?tab=rep")
    real = J.now
    J.now = lambda: real() + dt.timedelta(hours=2)
    try:
        h = api({"a": "tap", "k": "lab_handed", "bk": B["own"]}, u="ranjit")
        t2, tab2 = text(row_of("OWN CULTURE")), row_of("OWN CULTURE", "ranjit", "pending?tab=rep")
        g2 = give("own")
    finally:
        J.now = real
    return (g.get("left") == CUL and (s1, s2, s3) == ("out", "out", "out") and d["made"] and "तैयार — लैब से लेनी है" in t and tab and h.get("ok") and
            "रिसेप्शन पर" in t2 and not tab2 and g2 == {"ok": True} and lists("OWN CULTURE") == [False] * 4), (g, s1, s2, s3, t, bool(tab), h, t2, bool(tab2), g2)


def T5():
    r = row_of("NOT HERE")
    g = give("unk", part=1, what="URINE CULTURE")
    d = it("unk")
    return ask(r) == CUL[:30] and "अभी बाकी" not in r and g == {"ok": True} and d["part"] and not d["over"], (text(r), ask(r), g)


def T6():
    r = row_of("ONLY CULTURE")
    api({"a": "place", "bk": B["one"], "lab": "MDC", "due": iso(-2)})
    api({"a": "back", "bk": B["one"]})
    g = give("one")
    g2 = give("on2")                                                       # printed, nobody's tap: the paper given is the culture itself
    return g2 == {"ok": True} and it("on2")["over"] and ask(r) == "" and "कौन सा टेस्ट" not in row_of("ONLY CULTURE") and g == {"ok": True} and it("one")["over"], (text(r), g)


def T7():
    res(B["fn"], CBC="11.9", FNAC="Patient report")
    g = give("fn")
    desk = text(row_of("NEEDLE TEST", "bhawna", "desk"))
    m = api({"a": "made", "bk": B["fn"]}, u="bhawna")
    t = text(row_of("NEEDLE TEST"))
    g2 = give("fn")
    return g.get("left") == "FNAC" and "the other tests are given" in desk and m.get("ok") and "तैयार" in t and g2 == {"ok": True} and it("fn")["over"], (g, desk, m, t, g2)


def T8():
    n = lambda: len(it("oldt")["events"])                                  # noqa: E731
    a = n()
    x = [api({"a": "place", "bk": B["oldt"], "lab": "MDC", "due": iso(-2), "tests": t}) for t in (["G09S09T09"], ["'><b>"], [CODE["FNAC"]])] + \
        [api({"a": "back", "bk": B["oldt"], "tests": ["G09S09T09"]}), api({"a": "made", "bk": B["oldt"], "tests": [CODE["FNAC"]]}, u="ranjit"),
         api({"a": "back", "bk": B["oldt"], "tests": [CODE["CULTURE"]]}, u="")]
    return not any(z.get("ok") for z in x) and n() == a, (x, a, n())


def sent(h, word):
    """what the page's button with this word would send"""
    m = re.search(r'onclick="([^>]*)">%s</button>' % re.escape(word), h) or re.search(r"onclick=\"(.*?)\">%s</button>" % re.escape(word), h)
    return m.group(1) if m else ""


def T9():
    """the form in the page: one bill with one test has no ticks; with more: the slow ones ticked, the CBC folded and not ticked; node runs the code"""
    api({"a": "place", "bk": B["ctr"], "lab": "MDC", "due": iso(-2), "tests": [CODE["CULTURE"]]})
    raw = next(x for x in get("ranjit", "pending")[1].split("<div class='kr'")[1:] if "REST GIVEN" in x)
    ticks = re.findall(r"<input type='checkbox' class='(pl\w+t)' value='(\w+)'( checked)?", raw)
    js = [H.unescape(x) for x in re.findall(r'onclick="([^"]*)"', raw)]
    save = next((x for x in js if "a:'place'" in x), "")
    node = shutil.which("node")
    out = ""
    if node:
        prog = ("var got=null;function alert(x){got='ALERT '+x}function jpost(b){got=JSON.stringify(b)}function v(i){return i.slice(-1)==='d'?'2026-12-19':'MDC'}"
                "var document={querySelectorAll:function(q){return Q}};var Q=%s;(function(){%s}).call({});console.log(got);got=null;Q=[];(function(){%s}).call({});console.log(got);")
        on_ = [{"value": b} for _a, b, ck in ticks if ck]
        out = subprocess.run([node, "-e", prog % (json.dumps(on_), save, save)], capture_output=True, text=True)
        out = out.stdout + out.stderr[-200:]
        good = '"tests":["%s"]' % CODE["CULTURE"] in out and "ALERT" in out.splitlines()[-1]
    else:
        good = "tests:t" in save and "alert(" in save
    return [(b, bool(ck)) for _a, b, ck in ticks] == [(CODE["CULTURE"], True), (CODE["CBC"], False)] and good, (ticks, save, out)


def T10():
    j = json.loads(get("manoj", "api/balance_line")[1])
    t = text(get("manoj", "balances")[1])
    m = re.search(r"With the patient · (\d+) · ₹([\d,]+)", t)
    return m and j["patient_n"] == int(m.group(1)) >= 1 and j["patient_p"] == int(m.group(2).replace(",", "")) * 100 and j["n"] >= j["patient_n"], (j, m and m.groups())


def T11():
    keep = dict(J._TM["members"])
    try:
        J._TM["members"]["G00S01T99"] = ["G02S01T01", "G02S01T02"]
        x = [J._held("G02S01", {"G02S01T07"}), J._held("G02S01", {"G02S02T01"}), J._held("G00S01T99", {"G02S01T02"}), J._held("G00S01T99", {"G03S01T01"}),
             J._held("G02S01T01", {"G02S01T02"})]
    finally:
        J._TM["members"].clear()
        J._TM["members"].update(keep)
    n = [W._sn(y) for y in (CUL, "SYNOVIAL FLUID  CULTURE AND SENSITIVITY", "C-REACTIVE PROTEIN (QUANTITATIVE)", "ANTI CCP")]
    return x == [True, False, True, False, False] and n == ["URINE CULTURE", "SYNOVIAL FLUID CULTURE", "C-REACTIVE PROTEIN", "ANTI CCP"], (x, n)


def T12():
    c = J.con()
    for k in ("lost", "lost2", "came"):
        if k == "came":
            J.add_event(c, "out_back", "shivani", None, B[k])
        J.add_event(c, "handed_over", "shivani", None, B[k], value=json.dumps({"to": "मरीज़"}))      # as it was written before S1425
    c.commit()
    c.close()
    run = lambda **e: subprocess.run([sys.executable, "-B", os.path.join(HERE, "seed_s1425.py"), SEEDDIR, iso(0) + ":2", iso(0) + ":99"],  # noqa: E731
                                     capture_output=True, text=True, env=dict(os.environ, **e))
    dry, off = run(SEED_DRY="1"), not row_of("LOST ONE")
    a = run()
    b = run()
    t = text(row_of("LOST ONE"))
    return ("would go back" in dry.stdout and off and "no. 2: back on the list for Urine culture" in a.stdout and "not found" in a.stdout and "(not touched): 1 - " in a.stdout and
            "no. 3" in a.stdout and "no. 4" not in a.stdout and "already" in b.stdout and "URINE CULTURE" in t and not row_of("LOST TWO") and not row_of("CAME FIRST") and
            not re.search("LOST|CAME", a.stdout)), (dry.stdout, a.stdout, a.stderr[-400:], b.stdout, t)


def T13():
    sid = api({"a": "save", "kind": "lab", "day": iso(1), "lab": 9, "slip": 7911, "cash": 300, "balance": 700, "confirm": 1})["id"]
    g = api({"a": "handover", "sid": sid, "bk": B["ctr"], "to": "Vikki"})
    c = J.con()
    try:
        o = dict(((k[0], k[1]), v) for k, v in J.owed_left(c).items() if abs(v) > 0.5)
    finally:
        c.close()
    t = text(row_of("CENTRE ONE"))
    return g.get("left") == CUL and o == {("Vikki", sid): 700.0} and "MDC में" in t, (g, o, t)


def press(h, word):
    """the page's own button, as the browser would send it"""
    raw = next((x for x in get("shivani", "r/reports")[1].split("<div class='kr'")[1:] if h in x), "")
    for x, t in re.findall(r'onclick="([^"]*)">([^<]*)</button>', raw):
        if t == word:
            m = re.search(r"jpost\((\{.*\}),this\)", H.unescape(x))
            return json.loads(re.sub(r"([{,])(\w+):", r'\1"\2":', m.group(1)).replace("'", '"'))
    return {}


def T15():
    """'the report came' on the card means the REST came: the culture still stays; so too after 'still with us'; one paper come while
    the others are not printed yet: the others stay"""
    a = press("PRESS CAME", "रिपोर्ट आ गई")
    b = api(a)
    r = text(row_of("PRESS CAME"))
    g = give("prs")
    k = api({"a": "still", "bk": B["kpt"]})
    g2 = give("kpt")
    z = api(press("PRESS CAME", "रिपोर्ट आ गई"))
    g3 = give("prs")
    api({"a": "place", "bk": B["unp"], "lab": "MDC", "due": iso(-2), "tests": [CODE["CULTURE"]]})
    p = press("PAPER FIRST", "रिपोर्ट आ गई")
    y = api(p)
    t = text(row_of("PAPER FIRST"))
    g4 = give("unp")
    return (a.get("tests") == [CODE["CBC"]] and b.get("ok") and "रिसेप्शन पर" in r and "अभी बाकी URINE CULTURE" in r and g.get("left") == CUL and k.get("ok") and
            g2.get("left") == CUL and z.get("ok") and g3 == {"ok": True} and it("prs")["over"] and p.get("tests") == [CODE["CULTURE"]] and y.get("ok") and
            "अभी बाकी CBC" in t and g4.get("left") == "CBC" and bool(row_of("PAPER FIRST"))), (a, b, r, g, k, g2, z, g3, p, y, t, g4)


def T14():
    def ev(*ks):
        return [{"id": n + 1, "kind": k, "value": v, "at": "2026-12-16 1%d:00:00" % n, "who": "x"} for n, (k, v) in enumerate(ks)]
    mdc = '{"lab": "MDC", "due": "2026-12-19"}'
    a = J.place_of(ev(("srl_sent", mdc), ("handed_over", "{}"), ("part_left", '{"what": "CULTURE"}')))
    b = J.place_of(ev(("handed_over", "{}"), ("kept", None), ("kept_undo", None)))
    c = J.place_of(ev(("srl_sent", None)))
    d = J.place_of(ev(("srl_sent", mdc), ("out_back", None)))
    e = J.place_of(ev(("made", None), ("lab_handed", None)))
    return a["proc"]["lab"] == "MDC" and a["part"] and not a["over"] and b["over"] and not b["back"] and c["proc"]["lab"] == "Agilus" and not c["proc"]["new"] and \
        d["back"] and not d["proc"] and not d["outs"] and e["back"] and not e["made"], (a, b, c, d, e)


def L1():
    c = sqlite3.connect(os.environ["LAB_DB"])
    n = c.execute("SELECT COUNT(*) FROM bills").fetchone()[0]
    c.close()
    return n == len(B) and lm_md5() == MD0 and not [k for k in vars(lab_door) if k.endswith("_FAILED") and vars(lab_door)[k]], "changed or not mounted"


HERE = os.path.dirname(os.path.abspath(__file__))
os.environ["S1425_NOW"] = FIX.isoformat()
SEEDDIR = os.path.join(TMP, "mix")
os.makedirs(SEEDDIR)
for d in (LIVE, TO):
    for n in os.listdir(d):
        if n.endswith(".py"):
            shutil.copy(os.path.join(d, n), SEEDDIR)
for nm, fn in (("T1", T1), ("T2", T2), ("T3", T3), ("T4", T4), ("T5", T5), ("T6", T6), ("T7", T7), ("T8", T8), ("T13", T13), ("T9", T9), ("T10", T10),
               ("T11", T11), ("T12", T12), ("T14", T14), ("T15", T15), ("L1", L1)):
    safe(nm, fn)
shutil.rmtree(TMP, ignore_errors=True)
print("WALK %d/%d" % (sum(RES), len(RES)))

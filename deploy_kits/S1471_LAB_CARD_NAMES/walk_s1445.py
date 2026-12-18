#!/usr/bin/env python3
"""walk_s1445.py <to/> <folder with the other live lab files> -> 'WALK n/m' -- S1445_LAB_TESTS_PACKAGES (NK Pathology, S732).
The real pages and doors on a made-up lab.db: Labmate's real test names and charges, made-up bills, made-up bank lines.
  D1 the data step: the 53 packages read back as drawn, the four Screens' MRPs . D2 a second run writes nothing; unseed takes every row back . D3 a package missing: nothing kept
  R1 a test inside a panel charged and counted once . R2 LFT and KFT share their proteins once . R3 four lipids = the profile . R4 only-inside-a-panel: no charge, never 'without a rate'
  E1 the Estimate: A/G ratio, VLDL, T4 gone, the decided rates there, nothing else lost . E2 off: a package and a test leave it, on: back
  S1 a rate moves every MRP that has it . S2 refused, nothing written . S3 two people . S4 the test's card kept, the report time follows . S5 a cost typed, cleared . S6 a new package, its undo
  C1 the costs page = the sums, six at a loss, the EM200 . X1 patients: sugar camps, cancelled and the laptop's bills apart . X2 electricity: ICICI, one third, the average, a typed figure
  X3 AMC, a breakdown for twelve months, a new machine put aside, the DTH switch . X4 saved, refused, two people . X5 later months follow the last typed, never more than twelve
  P1 the pages, both old addresses, the old pages at ?old=1 . P2 closed to everybody else . P3 no cost in anything staff see . P4 no Labmate table, no bank line touched . P5 without the new files the old pages stand"""
import datetime as dt
import hashlib
import json
import os
import re
import sqlite3
import sys
import tempfile
import types
sys.dont_write_bytecode = True
KDIR = os.path.dirname(os.path.abspath(__file__))
TO, LIVE = [os.path.abspath(x) for x in sys.argv[1:3]]
RES = []


def check(n, fn):
    try:
        ok, why = fn()
    except Exception as ex:                                                # noqa: BLE001
        ok, why = False, "%s: %s" % (type(ex).__name__, ex)
    RES.append(bool(ok))
    print("%s %-3s %s" % ("GREEN" if ok else "RED  ", n, "" if ok else str(why)[:900]))


TMP = tempfile.mkdtemp(prefix="w1445_")
os.environ.update(LAB_HOME=TMP, LAB_DB=TMP + "/lab.db", LAB_KEYS=TMP + "/none", FIN_DB=TMP + "/f.db", LAB_MASTERS_SRC=KDIR + "/made/masters_sources.json", LAB_PUSH_STUB=TMP + "/p")
sys.path.insert(0, LIVE); sys.path.insert(0, TO)
f = sqlite3.connect(TMP + "/f.db", check_same_thread=False)
f.execute("CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT, note TEXT)"); f.execute("INSERT INTO setting VALUES ('darpan.owners','manoj',NULL)")
f.execute("CREATE TABLE icici_statement_line (account_ref TEXT, txn_date TEXT, description TEXT, withdrawal_p INTEGER)")
USER = ["manoj"]
fa = types.ModuleType("finance_app"); fa.current_user = lambda: {"user": USER[0]} if USER[0] else {}; sys.modules["finance_app"] = fa
IST = dt.timezone(dt.timedelta(hours=5, minutes=30)); TODAY = dt.datetime.now(IST).date()
ym = lambda y, m: "%04d-%02d" % (y + (m - 1) // 12, (m - 1) % 12 + 1)                                              # noqa: E731
MS = [m for m in (ym(TODAY.year, TODAY.month - k) for k in range(12, 0, -1)) if m >= "2026-04"]
# ---- the made-up database
L = sqlite3.connect(TMP + "/lab.db")
L.executescript("CREATE TABLE bills (source TEXT, refno TEXT, bill_date TEXT, srlno TEXT, name TEXT, cancelled INTEGER);CREATE TABLE bill_tests (source TEXT, refno TEXT, "
                "code TEXT, reported TEXT, asof TEXT);CREATE TABLE lm_master (tbl TEXT, i INTEGER, row TEXT);CREATE TABLE lm_master_meta (k TEXT, v TEXT);")
OLD_D = (TODAY - dt.timedelta(days=9)).isoformat()
NR = [0]


def bill(d, srl, code, src="labpc", off=0):
    NR[0] += 1
    L.execute("INSERT INTO bills VALUES (?,?,?,?,'MADE UP',?)", (src, "R%d" % NR[0], d, str(srl), off))
    L.execute("INSERT INTO bill_tests VALUES (?,?,?,'','')", (src, "R%d" % NR[0], code))


J9 = lambda c, nm, ch: json.dumps({"Group": c[:3], "subgroup": c[3:6], "Tgrpcod": c[6:], "Desc": nm, "Charge": str(ch), "Reptday": "0", "booked_code": "", "TestNotInUse": "False"})      # noqa: E731
for x, (c_, nm, ch, used) in enumerate(json.load(open(KDIR + "/made/lm_rows.json", encoding="utf-8"))):
    if re.match(r"^G\d\dS\d\dT\d\d$", c_):
        L.execute("INSERT INTO lm_master VALUES ('TEST',?,?)", (x, J9(c_, nm, ch)))
    elif len(c_) == 6:
        L.execute("INSERT INTO lm_master VALUES ('subgroup',?,?)", (x, json.dumps({"Group": c_[:3], "Tgrpcod": c_[3:], "Desc": nm, "Charge": str(ch)})))
    else:
        L.execute("INSERT INTO lm_master VALUES ('group',?,?)", (x, json.dumps({"Gcode": c_, "Desc": nm, "Charge": str(ch)})))
    if used:
        bill("2026-03-30" if TODAY < dt.date(2027, 3, 1) else OLD_D, 1, c_)
for i, (c_, nm, ch) in enumerate((("G00S06T01", "A-1 +", 2870), ("G00S06T03", "A", 940), ("G00S06T04", "VD +", 1650), ("G00S06T05", "VDP", 2100), ("G00S06T06", "BHP", 2080), ("G00S06T07", "PP1", 3900),
                                  ("G00S06T08", "PP2", 6300), ("G00S06T09", "PREOPERATIVE PACKAGE", 1850), ("G00S06T12", "COMPLETE BONE HEALTH PANEL", 2950))):
    L.execute("INSERT INTO lm_master VALUES ('TEST',?,?)", (900 + i, J9(c_, nm, ch)))
    L.execute("INSERT INTO lm_master VALUES ('profile',?,?)", (i, json.dumps({"Sub_code": c_, "Test1": "G01S01T12", "Test2": "G02S01T06", "Test3": "G07S01T01"})))
for k, m in enumerate(MS):
    for i in range(20 + k):
        bill("%s-%02d" % (m, i % 28 + 1), i + 1, ("G00S01T09", "G02S01T06", "G00S06T10", "G06S02T03")[i % 4])
    bill(m + "-05", 7003, "G02S01T06"); bill(m + "-05", 8004, "G02S01T06"); bill(m + "-06", 50, "G02S01T06", off=1); bill(m + "-07", 3, "G02S01T06", src="dth")
PATS = sum(20 + k for k in range(len(MS)))
L.commit()
BANK = dict((m, 9000 + 300 * k) for k, m in enumerate(MS[2:]))
for m, v in BANK.items():
    f.execute("INSERT INTO icici_statement_line VALUES ('1234',?,'BBPS/UPPCL-Post/X',?)", (m + "-16", v * 100)); f.execute("INSERT INTO icici_statement_line VALUES ('1234',?,'NEFT RENT',?)", (m + "-17", 5000000))
f.commit()


def q(sql, *a):
    c = sqlite3.connect(TMP + "/lab.db")
    try:
        return c.execute(sql, a).fetchall()
    finally:
        c.close()


lm_md5 = lambda: hashlib.md5(("".join(str(q("SELECT * FROM %s ORDER BY 1,2" % t)) for t in ("bills", "bill_tests", "lm_master", "lm_master_meta")) + str(f.execute(   # noqa: E731
    "SELECT * FROM icici_statement_line ORDER BY 2,3").fetchall()) + str(f.execute("SELECT * FROM setting").fetchall())).encode()).hexdigest()
M0 = lm_md5()
from flask import Flask                                                   # noqa: E402
import lab_door                                                           # noqa: E402
import lab_masters_page as P                                              # noqa: E402
OLD_PAGES = (P.rates_page.__module__, P.packs_page.__module__)
app = Flask("w1445"); lab_door.init(app, lambda: f); cl = app.test_client()
P.seed_mka()
_c = P.con_ro(); _m5 = P.model5(_c); _c.close()
for d in _m5["m"]["pkgs"]:
    v = d["now"]; P._write("m_pkg", d["key"], "all", json.dumps({"tests": v["tests"], "offer": v["offer"], "mrp": v["mrp"], "group": d["section"]}), "manoj")
for cd, v in (("G06S02T03", "350"), ("G02S02T07", "250"), ("G06S02T10", "750"), ("G01S01T19", "300"), ("G02S01T51", "600"), ("G08S01T84", "200")):
    P._write("m_rate", next(r["key"] for r in _m5["rows"] + _m5["profs"] if r["code5"] == cd), "rate", v, "manoj", None)


def est0():
    c = P.con_ro()
    try:
        return P.estimate_rates(c)
    finally:
        c.close()


try:
    import lab_costs as C
    import lab_master as LM
    import lab_test_list as TL
    _c = P.con_ro(); EST_OLD = list(P.model5(_c)["est"]); _c.close()
except Exception as ex:                                                   # noqa: BLE001
    print("the new files do not load: %r" % ex)
    C = LM = TL = None
T_, API = "/finance/lab/tests", "/finance/lab/masters/api"
E_ = T_ + "/expenses"
post = lambda j, u=API: (lambda r: (r.status_code, r.get_json(silent=True) or {}))(cl.post(u, json=j))            # noqa: E731
save = lambda **k: post(dict({"a": "ms_save", "ver": feed()["ver"], "rates": {}, "cards": {}, "costs": {}, "packs": []}, **k))      # noqa: E731
feed = lambda: cl.get(T_ + "?feed=1").get_json()                                                                  # noqa: E731
n_ans = lambda: q("SELECT COUNT(*) FROM lab_answer")[0][0]                                                        # noqa: E731
pack = lambda d, n: next((p for p in d["packs"] if p[2].replace("\u00a0", " ") == n), None)                       # noqa: E731
last = lambda kind, key: (lambda r: r[0][0] if r else None)(q("SELECT value FROM lab_answer WHERE kind=? AND key=? AND status IS NULL ORDER BY id DESC LIMIT 1", kind, key))   # noqa: E731
good = lambda: q("SELECT kind, key, field, value FROM lab_answer WHERE status IS NULL ORDER BY id")               # noqa: E731


def mast():
    c = P.con_ro()
    try:
        return LM.master(c)
    finally:
        c.close()


def ID(name):
    return next(t["id"] for t in mast()["tests"] if t["name"] == name)


def d1():
    r = LM.seed(); M = mast(); by = dict((p["name"].replace("\u00a0", " "), p) for p in M["packs"])
    bad = [(n, by.get(n) and (by[n]["tests"], by[n]["price"], by[n]["mrp"])) for n, pr, ts in TL.SEED_PACKS if n not in by or by[n]["tests"] != ts or by[n]["price"] != pr or not by[n]["ok"] or
           (by[n]["kind"] == "pkg" and by[n]["mrp"] != (LM.total(ts, M["by"])[0] if LM.total(ts, M["by"])[0] >= pr else None))]
    mr = [by["Screen %d" % i]["mrp"] for i in (1, 2, 3, 4)]
    tot = [LM.total(by[n]["tests"], M["by"])[0] for n in ("VBHP", "A 1", "PP2", "Elderly Male", "Essential 2")]
    cn = [LM.count(by[n]["tests"], M["by"]) for n in ("Screen 1", "Screen 4", "Diabetic Care Panel 4", "A 1", "VBHP")]
    rt = [M["by"][i]["rate"] for i in ("lm:G00S02T13", "lm:G00S02T14", "lm:G00S06T11", "lm:G00S06T10", "x:ft4")]
    return (not bad and len(by) == 53 == len(TL.SEED_PACKS) and r["packs"] > 10 and not r["left"] and mr == [5450, 6050, 7300, 8550] and cn == [65, 68, 19, 4, 32] and rt == [1750, 1800, 1350, 800, 350] and
            tot[1] == 1600), (bad[:3], r, mr, tot, cn, rt, len(by))


check("D1", d1)


def d2():
    g = good(); n = n_ans(); a = LM.seed(); same = n_ans() == n; u = LM.unseed(); back = good(); b = LM.seed()
    return same and a.get("again") and u > 10 and not [x for x in back if x[0] == "m_rate" and x[1] == "lm:G00S02T13"] and b["packs"] > 10 and sorted(good()) == sorted(g), (n, n_ans(), a, u, b)


check("D2", d2)


def d3():
    LM.unseed(); keep, n = TL.SEED_PACKS, n_ans()
    try:
        TL.SEED_PACKS = keep + [["No such package", 100, ["hemoglobin"]]]
        try:
            LM.seed(); red = False
        except ValueError:
            red = True
    finally:
        TL.SEED_PACKS = keep
    k = n_ans() == n; LM.seed()
    return red and k, (red, n, n_ans())


check("D3", d3)


def rules(names):
    M = mast(); ids = [next(t["id"] for t in M["tests"] if t["name"] == n) for n in names]
    return LM.total(ids, M["by"]), LM.count(ids, M["by"]), round(LM.cost(ids, M["by"])[0], 2)


def r1():
    a, b = rules(["KFT for walk-ins", "Blood urea", "Serum creatinine"]), rules(["KFT for walk-ins"])
    c = rules(["KFT for walk-ins", "KFT for DTH"]); d = rules(["Total bilirubin", "Direct bilirubin", "Indirect bilirubin"]); e = rules(["Thyroid profile (T3 T4 TSH)", "TSH"])
    return a == b == c and a[0] == (1750, 0) and a[1] == 9 and d[0] == (200, 0) and d[1] == 3 and e[0] == (750, 0) and e[1] == 3, (a, b, c, d, e)


check("R1", r1)


def r2():
    a, k, l_ = rules(["LFT for walk-ins", "KFT for walk-ins"]), rules(["KFT for walk-ins"]), rules(["LFT for walk-ins"])
    return a[0] == (1750 + 1800 - 400, 0) and a[1] == 16 and abs(a[2] - (k[2] + l_[2] - 10)) < .01, (a, k, l_)


check("R2", r2)


def r3():
    x = ["Serum cholesterol", "Serum triglycerides", "HDL cholesterol", "LDL cholesterol"]; a, b, c = rules(x), rules(x + ["VLDL cholesterol"]), rules(x[:3])
    return a == b == rules(["Lipid profile"]) and a[0] == (800, 0) and a[1] == 8 and c[0] == (750, 0) and c[1] == 3, (a, b, c)


check("R3", r3)


def r4():
    a, b = rules(["Haemoglobin", "A/G ratio", "T4 (thyroxin)", "VLDL cholesterol"]), rules(["Haemoglobin", "Serum globulin", "Indirect bilirubin"])
    M = mast(); pan = sorted(t["name"] for t in M["tests"] if t["pan"])
    return a[0] == (100, 0) and a[1] == 4 and b[0] == (400, 0) and pan == ["A/G ratio", "T4 (thyroxin)", "VLDL cholesterol"], (a, b, pan)


check("R4", r4)


def e1():
    e = est0(); cs, nm = dict((x["code"], x) for x in e), set(P.norm(x["name"]) for x in e); M = mast()
    c = P.con_ro(); now = P.model5(c)["est"]; c.close()
    pan = set(k[3:] for t in M["tests"] if t["pan"] for k in t["keys"] if k.startswith("lm:")) | set(M["m5"]["by_key"][k]["code5"] for t in M["tests"] if t["pan"] for k in t["keys"] if k in M["m5"]["by_key"])
    lost = [x["code"] for x in now if x["code"] not in cs and x["code"] not in pan]
    import lab_journey_web as W
    c = P.con_ro(); items = W.est_model(c)[0]; c.close()
    return (not lost and not any(P.norm(x) in nm for x in ("A/G ratio", "VLDL cholesterol", "T4 (thyroxin)", "T4")) and cs["G00S02T13"]["rate"] == 1750 and cs["G00S02T14"]["rate"] == 1800 and cs["G00S06T10"]["rate"] == 800 and
            any(P.norm(x["name"]) == P.norm("FT4 (free T4)") and x["rate"] == 350 for x in e) and cs["PKG:Screen 4"]["mrp"] == 8550 and len(items) >= len(e) - 5 and len(cs) == len(e)), (lost[:5], len(e), len(now), len(items))


check("E1", e1)


def e2():
    d = feed(); p = pack(d, "Screen 1"); s = pack(d, "RAM"); i = ID("GGT"); g = dict((t[0], t) for t in d["tests"])[i][6]
    r = save(packs=[{"kind": p[0], "key": p[1], "tests": p[3], "price": p[4], "on": 0}, {"kind": s[0], "key": s[1], "tests": s[3], "price": s[4], "on": 0}], cards={i: dict(g, on=0)})
    a = set(x["code"] for x in est0()); off = [pack(feed(), "Screen 1")[8], pack(feed(), "RAM")[8], pack(feed(), "Screen 2")[8]]
    r2 = save(packs=[{"kind": p[0], "key": p[1], "tests": p[3], "price": p[4], "on": 1}, {"kind": s[0], "key": s[1], "tests": s[3], "price": s[4], "on": 1}], cards={i: dict(g, on=1)})
    b = set(x["code"] for x in est0())
    return r[0] == r2[0] == 200 and off == [0, 0, 1] and b - a == {"PKG:Screen 1", "MKA:RAM", "G02S01T41"} and not a - b, (r, r2, off, b - a, a - b)


check("E2", e2)


def s1():
    i = ID("TSH"); M = mast(); n = [p for p in M["packs"] if p["kind"] == "pkg" and i in p["tests"]]
    r = save(rates={i: "400"}); M2 = mast(); at = dict((p["name"], p) for p in M2["packs"])
    ok = all(at[p["name"]]["mrp"] == p["mrp"] + 50 for p in n if p["mrp"]); back = save(rates={i: "350"})
    return r[0] == 200 and ok and len(n) > 5 and r[1]["mrp"] == len(n) and back[0] == 200 and pack(feed(), "Screen 4")[5] == 8550, (r, len(n), ok, back)


check("S1", s1)


def s2():
    n0 = n_ans(); i, g = ID("TSH"), ID("GGT"); p = pack(feed(), "Screen 1"); ok = {"kind": p[0], "key": p[1], "tests": p[3], "price": "1400"}
    bad = [save(), save(packs=[dict(ok, tests=[])]), save(packs=[dict(ok, price="")]), save(rates={i: ""}), save(rates={i: "-5"}), save(rates={"nobody": "5"}), save(rates={g: "700"}, packs=[dict(ok, tests=["nobody"])]),
           save(packs=[{"new": 1, "name": "screen-1", "tests": [i], "price": "100"}]), save(cards={i: {"v": "Bucket", "k": "Room", "w": "NK", "h": 3}}), save(costs={i: {"now": "-4"}}), save(costs={i: {"both": "4"}}),
           save(costs={"nobody": {"now": "4"}}), save(rates={g: "700"}, costs={i: {"em": "abc"}})]
    return all(x[0] == 400 and x[1].get("error") for x in bad) and n_ans() == n0, (bad, n0, n_ans())


check("S2", s2)


def s3():
    v = feed()["ver"]; i, k = ID("LDH"), ID("Serum lipase"); z = {"a": "ms_save", "ver": v, "rates": {}, "cards": {}, "costs": {}, "packs": []}; p = pack(feed(), "Screen 2")
    a = post(dict(z, rates={i: "650"}, costs={i: {"now": "40"}}, packs=[{"kind": p[0], "key": p[1], "tests": p[3], "price": p[4], "on": 0}])); n = n_ans()
    b = [post(dict(z, rates={i: "660"})), post(dict(z, costs={i: {"now": "41"}})), post(dict(z, packs=[{"kind": p[0], "key": p[1], "tests": p[3], "price": p[4], "on": 1}]))]; same = n_ans() == n
    c = post(dict(z, costs={k: {"now": "41"}})); save(packs=[{"kind": p[0], "key": p[1], "tests": p[3], "price": p[4], "on": 1}])
    return a[0] == 200 and b[0][0] == b[1][0] == b[2][0] == 409 and same and c[0] == 200, (a, b, c, same)


check("S3", s3)


def s4():
    import lab_journey as J
    i = ID("TSH"); card = {"v": "Serum", "q": "3 ml", "k": "Fridge", "f": 1, "w": "Agilus", "no": "123", "h": 24, "ok": 1, "how": "Fill it", "tell": "No food", "back": "After 2 days", "n": 3, "mem": "a, b, c", "on": 1, "pan": 0}
    g0 = dict((t[0], t) for t in feed()["tests"])[i][6]; r = save(cards={i: card}); g = dict((t[0], t) for t in feed()["tests"])[i][6]
    c = P.con_ro(); h = J.hours_of("THYROID STIMULATING HORMONE (TSH)", None, J.tat_rules(c)[0]); c.close(); n = rules(["TSH"])[1]
    pn = save(cards={i: dict(g0, pan=1)}); e = [x for x in est0() if x["code"] == "G06S02T03"]; s4_ = pack(feed(), "Screen 4")[5]; b = save(cards={i: g0})
    return r[0] == 200 and g == dict(card, h=24.0) and h == 24 and n == 3 and pn[0] == 200 and not e and s4_ == 8200 and b[0] == 200 and pack(feed(), "Screen 4")[5] == 8550, (r, g, h, n, pn, e, s4_, b)


check("S4", s4)


def s5():
    i = ID("GGT"); t = lambda: dict((x[0], x) for x in feed()["tests"])[i][7]                                     # noqa: E731
    a = t(); r = save(costs={i: {"now": "30", "em": "28.5"}}); b = t(); c = rules(["LFT for walk-ins"])[2]; r2 = save(costs={i: {"now": "", "em": ""}}); d = t()
    return a[0] == 22 and a[4] == 1 and r[0] == 200 and b[:2] == [30, 28.5] and "Typed on" in b[2] and b[4] == 0 and r2[0] == 200 and d == a and abs(c - rules(["LFT for walk-ins"])[2] - 8) < .01, (a, b, c, d)


check("S5", s5)


def s6():
    r = save(packs=[{"new": 1, "name": "Joint  Check", "tests": [ID("LDH"), ID("TSH")], "price": "700"}]); p = pack(feed(), "Joint Check"); e = dict((x["code"], x) for x in est0())
    i = q("SELECT id FROM lab_answer WHERE kind='m_pkg' AND key='Joint Check' ORDER BY id DESC LIMIT 1")[0][0]; u = post({"a": "undo", "id": i})
    x = post({"a": "pkg", "key": "Screen 2", "tests": ["TSH"], "offer": "300", "mrp": "9999"}); v = json.loads(last("m_pkg", "Screen 2"))["mrp"]
    i = q("SELECT id FROM lab_answer WHERE kind='m_pkg' AND key='Screen 2' AND status IS NULL ORDER BY id DESC LIMIT 1")[0][0]; u2 = post({"a": "undo", "id": i})
    return (r[0] == 200 and p[4] == 700 and p[5] == 1000 and e["PKG:Joint Check"]["rate"] == 700 and u[0] == 200 and pack(feed(), "Joint Check") is None and x[0] == 200 and v == 350 and u2[0] == 200 and
            pack(feed(), "Screen 2")[5] == 6050), (r, p, u, x, v, u2, pack(feed(), "Screen 2"))


check("S6", s6)


def c1():
    c = P.con_ro(); M, sh = LM.master(c), C.short(c); c.close()
    now, em = dict((x[1].replace("\u00a0", " "), x) for x in C.lines(M, sh, "now")), dict((x[1].replace("\u00a0", " "), x) for x in C.lines(M, sh, "em"))
    s = int(sh["share"] + .5); a = now["Screen 4"]; h = cl.get(T_ + "/costs").get_data(as_text=True); g = cl.get(T_ + "/costs?m=em").get_data(as_text=True)
    sh2 = dict(sh, share=196.4); loss = [x[1] for x in C.lines(M, sh2, "now") if x[0] < 0]
    rows = re.findall(r"<tr><td>(.*?)</td>", h)
    return (a[2:6] == (2950, 1062, 1863, s) and a[0] == 1863 - s and "Serum ionic calcium" in a[7] and "GGT" in a[7] and not a[6] and em["Screen 4"][3] == 987 and len(loss) == 6 and len(rows) == 53 and
            "Diabetic" in rows[0] and P.inr(1062) in h and P.inr(987) in g and P.inr(1062) not in g), (a, em["Screen 4"], len(loss), len(rows), rows[:2])


check("C1", c1)


def sheet():
    c = P.con_ro()
    try:
        return C.sheet(c)
    finally:
        c.close()


def x1():
    d, ver, ms, pats, ele, w = sheet()
    return ms == MS and [pats[m] for m in ms] == [20 + k for k in range(len(MS))] and w["patients"] == PATS, (ms, pats, w["patients"])


check("X1", x1)
DOC = lambda: json.loads(json.dumps(sheet()[0]))                                                                  # noqa: E731
row = lambda w, i, lab="NK": next(r for r in w["rows"] if r["id"] == i and r["lab"] == lab)                       # noqa: E731


def x2():
    d, ver, ms, pats, ele, w = sheet(); r = row(w, "ele"); av = round(sum(BANK.values()) / len(BANK) / 3)
    a = r["cells"] == [av, av] + [round(BANK[m] / 3) for m in MS[2:]] and r["how"][:3] == ["avg", "avg", "bank"]
    d2 = DOC(); d2["heads"][1]["v"][MS[0]] = 5000; t = row(C.work(d2, ms, pats, ele), "ele")["cells"][:3]
    d2["part"] = 2; u = row(C.work(d2, ms, pats, ele), "ele")["cells"][2]
    none = row(C.work(DOC(), ms, pats, {}), "ele")
    fixed = 70000 + 2500 + 900 + 1500 + 33099 / 12.0; sh = (fixed * len(MS) + sum(r["cells"])) / PATS
    return a and t == [5000, av, round(BANK[MS[2]] / 3)] and u == round(BANK[MS[2]] / 2) and none["cells"][0] == 0 and abs(w["share"] - sh) < .01, (r, av, t, u, none["cells"][0], w["share"], sh)


check("X2", x2)


def x3():
    d, ver, ms, pats, ele, w = sheet(); base = w["all"][0]; y = int(MS[-1][:4]); m = int(MS[-1][5:])
    d["bills"] += [{"what": "repair", "kind": "fix", "lab": "NK", "amt": 12000, "yearly": 0, "from": MS[-1]}, {"what": "old repair", "kind": "fix", "lab": "NK", "amt": 24000, "yearly": 0, "from": ym(y, m - 12)},
                   {"what": "UPS battery", "kind": "fix", "lab": "DTH", "amt": 6000, "yearly": 0, "from": ym(y, m - 11)}]
    d["new"] = [{"what": "EM200", "price": 700000, "years": 7, "lab": "NK"}]; w2 = C.work(d, ms, pats, ele)
    i = 1.07 ** (1 / 12.0) - 1; fund = 700000 * i / ((1 + i) ** 84 - 1); bal = 0.0
    for _k in range(84):
        bal = bal * (1 + i) + fund
    d["dth"] = 0; w3 = C.work(d, ms, pats, ele)
    return (row(w, "amc")["cells"][0] == 33099 / 12.0 and row(w, "new")["cells"][0] == 0 and row(w2, "fix")["cells"][0] == 1000 and row(w2, "fix", "DTH")["cells"][0] == 500 and abs(row(w2, "new")["cells"][0] - fund) < .01 and
            abs(bal - 700000) < 1 and abs(w2["all"][0] - base - 1500 - fund) < .01 and abs(w3["all"][0] - base - 1000 - fund) < .01), (row(w2, "fix"), row(w2, "new")["cells"][0], fund, w2["all"][0] - base, w3["all"][0] - base)


check("X3", x3)


def x4():
    ver = sheet()[1]; d = DOC(); d["heads"][0]["v"][MS[1]] = 72500; d["bills"].append({"what": "", "kind": "fix", "lab": "NK", "amt": "", "yearly": 0, "from": MS[0]}); n0 = n_ans()
    bad = [post({"ver": ver, "doc": z}, E_) for z in (dict(d, vials=""), dict(d, part=0), dict(d, heads=d["heads"][:1]), dict(d, bills=[{"what": "x", "kind": "fix", "lab": "NK", "amt": "", "yearly": 0, "from": MS[0]}]),
                                                      dict(d, new=[{"what": "EM200", "price": 5, "years": 0, "lab": "NK"}]), dict(d, heads=d["heads"] + [{"id": "xx", "name": "", "lab": "NK", "v": {}}]))]
    none = n_ans() == n0; ok = post({"ver": ver, "doc": d}, E_); old = post({"ver": ver, "doc": d}, E_); e = sheet(); got = row(e[5], "sal")["cells"]
    share = feed()["money"]["share"]
    return all(x[0] == 400 and x[1].get("error") for x in bad) and none and ok[0] == 200 and old[0] == 409 and got[:3] == [70000, 72500, 70000] and got[-1] == 70000 and sorted(e[0]["heads"][0]["v"]) == MS and len(e[0]["bills"]) == 1 and abs(share - e[5]["share"]) < .001, (bad, none, ok, old, got, e[0]["bills"])


check("X4", x4)


def x5():
    a, b, c = C.months(dt.date(2026, 12, 18)), C.months(dt.date(2027, 8, 2)), C.months(dt.date(2026, 4, 20))
    h = {"id": "sal", "std": 70000, "v": {"2026-06": 80000}}; v = [C.cell(h, m, a, {}, 3)[0] for m in ("2026-05", "2026-06", "2026-07", "2027-01")]
    return len(a) == 8 and a[0] == "2026-04" and a[-1] == "2026-11" and len(b) == 12 and b[0] == "2026-08" and b[-1] == "2027-07" and c == [] and v == [70000, 80000, 80000, 80000], (a, b, c, v)


check("X5", x5)


def p1():
    g = lambda p: (lambda r: (r.status_code, r.get_data(as_text=True)))(cl.get(p))                                # noqa: E731
    a, b, c, d, e = g(T_), g("/finance/lab/rates"), g("/finance/lab/packages"), g("/finance/lab/rates?old=1"), g("/finance/lab/packages?old=1")
    h, k, m = g(T_ + "/costs"), g(E_), g("/finance/lab/masters")
    js = a[1].split("<script>window.DATA=", 1)[1]
    return (all(x[0] == 200 for x in (a, b, c, d, e, h, k, m)) and all("<title>Tests and packages" in x[1] for x in (a, b, c)) and "Lab rates" in d[1] and "Change any package" in e[1] and "Only you and Dr Bhawna" in h[1] and
            "Mini VIDAS AMC" in k[1] and js.count("</script") == 1 and a[1].count("Dr Bhawna see this") >= 1 and not [x for x in vars(lab_door) if x.endswith("_FAILED") and vars(lab_door)[x]]), [(x[0], x[1][:200]) for x in (a, b, c, d, e, h, k, m)]


check("P1", p1)


def p2():
    out = []
    for u in ("ranjit", "shivani", ""):
        USER[0] = u
        out += [cl.get(x).status_code for x in (T_, T_ + "?feed=1", T_ + "/costs", E_, "/finance/lab/rates", "/finance/lab/packages?old=1")] + [post({"a": "ms_save", "ver": 0, "rates": {"x": "1"}, "cards": {}, "packs": []})[0], post({"ver": 0, "doc": {}}, E_)[0]]
    USER[0] = "bhawna"; b = [cl.get(x).status_code for x in (T_, T_ + "/costs", E_)]; USER[0] = "manoj"
    USER[0] = "ranjit"; h = cl.get("/finance/lab/packages?old=1").get_data(as_text=True); USER[0] = "manoj"
    if "₹" in h:
        return False, "the old page shows prices to staff"
    leak = [x for i, x in enumerate(out) if x not in (403, 200)] or [i for i, x in enumerate(out) if x == 200 and i % 8 != 5]
    return not leak and b == [200] * 3, (out, b)


check("P2", p2)


def p3():
    e = json.dumps(est0()); USER[0] = "shivani"; h = cl.get("/finance/lab/r/estimate").get_data(as_text=True); USER[0] = "manoj"
    return len(h) > 3000 and not re.search(r"cost to us|profit|semi-automatic|₹196", h, re.I) and '"cost' not in e, (len(h), re.findall(r".{20}(?:profit|semi-auto).{20}", h, re.I)[:3])


check("P3", p3)
check("P4", lambda: (lm_md5() == M0, "a Labmate table, the bank's lines or a setting changed"))


def p5():
    import subprocess
    code = ("import sys,types;sys.dont_write_bytecode=True;sys.path.insert(0,%r);sys.path.insert(0,%r);sys.modules['lab_master']=None;f=types.ModuleType('finance_app');f.current_user=lambda:{'user':'manoj'};"
            "sys.modules['finance_app']=f;import sqlite3,lab_door;from flask import Flask;a=Flask('x');d=sqlite3.connect(%r);lab_door.init(a,lambda:d);c=a.test_client();"
            "print([c.get(p).status_code for p in ('/finance/lab/rates','/finance/lab/packages','/finance/lab/masters','/finance/lab/tests')],b'Lab rates' in c.get('/finance/lab/rates').data)") % (LIVE, TO, TMP + "/f.db")
    r = subprocess.run([sys.executable, "-W", "ignore", "-c", code], capture_output=True, text=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
    return r.stdout.strip().endswith("[200, 200, 200, 404] True"), (r.stdout[-200:], r.stderr[-300:])


check("P5", p5)
print("WALK %d/%d" % (sum(RES), len(RES)))

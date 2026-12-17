#!/usr/bin/env python3
"""walk_s1432.py <to/> <folder with the other live lab files> -> 'WALK n/m' -- S1432_LAB_TEST_MASTER (NK Pathology, S730).
The real page and door on a made-up lab.db, made-up packages and made-up Labmate charges.
  A1 both addresses open the one page; every test of the rates page, the card, the website and the 2021 list is there once . A2 a rate saved: on every key of the test, the MRP of
  each package that has it, the Estimate . A3 'no charge' and a hint's rate . A4 add and take out tests, price, a new package; the MRP is the total . A5 refused and nothing written: no
  test, no price, a bad rate, an unknown test, a name already there, one bad among good . A6 two people: the older page is refused . A7 sample, place and report time kept; the journey's
  time follows . A8 'Widal Test typhi dot' is two tests; sync twice writes once; a package with a test without a rate keeps its MRP . A9 the full page's typed MRP and its undo follow .
  A10 the Estimate holds the tests it did not have, none twice . A11 closed to others . A12 no Labmate table touched . A13 without this file the old pages stand"""
import datetime as dt
import hashlib
import json
import os
import sqlite3
import sys
import tempfile
import types
sys.dont_write_bytecode = True
TO, LIVE = [os.path.abspath(x) for x in sys.argv[1:3]]
RES = []


def check(n, fn):
    try:
        ok, why = fn()
    except Exception as ex:                                                # noqa: BLE001
        ok, why = False, "%s: %s" % (type(ex).__name__, ex)
    RES.append(bool(ok))
    print("%s %-3s %s" % ("GREEN" if ok else "RED  ", n, "" if ok else str(why)[:700]))


TMP = tempfile.mkdtemp(prefix="w1432_")
os.environ.update(LAB_HOME=TMP, LAB_DB=TMP + "/lab.db", LAB_KEYS=TMP + "/none", FIN_DB=TMP + "/f.db", LAB_MASTERS_SRC=TMP + "/m.json", LAB_PUSH_STUB=TMP + "/p")
sys.path.insert(0, LIVE); sys.path.insert(0, TO)
f = sqlite3.connect(TMP + "/f.db", check_same_thread=False)
f.execute("CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT, note TEXT)"); f.execute("INSERT INTO setting VALUES ('darpan.owners','manoj',NULL)"); f.commit()
fa = types.ModuleType("finance_app"); fa.current_user = lambda: {"user": "manoj"}; sys.modules["finance_app"] = fa
CBC, UR, TSH, FT4, WT = "Complete Blood Count (CBC)", "Urine R & M", "TSH", "FT4 (Free T4)", "Widal Test typhi dot"
S = lambda n, k, p, c="": {"code": c or "NK" + k[:4], "name": n, "key": k, "price": p, "mrp": p, "type": "", "pkg": None, "includes": [], "includes_key": [], "fasting": "No"}   # noqa: E731
K = lambda n, k, p: {"name": n, "key": k, "rate": p, "rate_text": str(p), "labmate_code": ""}                                                                                   # noqa: E731
M = lambda n, p, m, t, s: {"pkg": n, "name": n, "offer": p, "mrp": m, "section": s, "category": "", "tests_key": t, "tests_text": "", "status": "FINAL"}                       # noqa: E731
web = [S(CBC, "complete blood count cbc", 550.0), S(UR, "urine r and m", 150.0), S(TSH, "tsh", 750.0), S(WT, "widal test typhi dot", 200.0), S("Small Biopsy", "small biopsy", 1200.0), S("Odd New Test", "odd new test", 77.0)]
card = [K("Urine R & M", "urine r and m", 150.0), K("LDH", "ldh", 600.0), K("typhi dot", "typhi dot", 450.0), K("Widal Test", "widal test typhi dot", 200.0)]
mas = [M("Screen 1", 1000.0, 4500.0, [CBC, TSH, UR], "MAIN WELLNESS"), M("Screen 2", 1200.0, 5100.0, [CBC, TSH, FT4, UR], "MAIN WELLNESS"), M("FEVER PANEL 2", 600.0, 999.0, [CBC, WT, UR], "FEVER PANELS")]
json.dump({"sources": {"card": {"rows": card}, "website": {"rows": web}, "package_master": {"rows": mas}, "tat": {"rows": []}}}, open(TMP + "/m.json", "w"))
L = sqlite3.connect(TMP + "/lab.db")
L.executescript("CREATE TABLE bills (source TEXT, refno TEXT, bill_date TEXT, srlno TEXT, name TEXT, cancelled INTEGER);CREATE TABLE bill_tests (source TEXT, refno TEXT, "
                "code TEXT, reported TEXT, asof TEXT);CREATE TABLE lm_master (tbl TEXT, i INTEGER, row TEXT);CREATE TABLE lm_master_meta (k TEXT, v TEXT);")
D = (dt.date.today() - dt.timedelta(days=9)).isoformat()
T = (("G01S01T02", "HAEMOGLOBIN", "100", 1), ("G06S02T03", "THYROID STIMULATING HORMONE (TSH)", "300", 1), ("G00S01T09", "COMPLETE HAEMOGRAM", "550", 1), ("G02S01T99", "A TEST NOBODY LISTED", "90", 1),
     ("G05S01T98", "AN OLD LAB TEST", "333", 0), ("G16S01T01", "X-RAY CHEST", "300", 0))
for x, (cd, nm, ch, used) in enumerate(T):
    L.execute("INSERT INTO lm_master VALUES ('TEST',?,?)", (x, json.dumps({"Group": cd[:3], "subgroup": cd[3:6], "Tgrpcod": cd[6:], "Desc": nm, "Charge": ch, "Reptday": "0", "booked_code": "", "TestNotInUse": "False"})))
    if used:
        L.execute("INSERT INTO bills VALUES ('labpc',?,?,'1','MADE UP',0)", ("%d" % x, D)); L.execute("INSERT INTO bill_tests VALUES ('labpc',?,?,'','')", ("%d" % x, cd))
L.commit(); L.close()


def q(sql, *a):
    c = sqlite3.connect(TMP + "/lab.db")
    try:
        return c.execute(sql, a).fetchall()
    finally:
        c.close()


lm_md5 = lambda: hashlib.md5("".join(str(q("SELECT * FROM %s ORDER BY 1,2" % t)) for t in ("bills", "bill_tests", "lm_master", "lm_master_meta")).encode()).hexdigest()   # noqa: E731
M0 = lm_md5()
from flask import Flask                                                   # noqa: E402
import lab_door                                                           # noqa: E402
import lab_masters_page as P                                              # noqa: E402
app = Flask("w1432"); lab_door.init(app, lambda: f); cl = app.test_client()
R_, K_ = "/finance/lab/rates", "/finance/lab/packages"
post = lambda j: (lambda r: (r.status_code, r.get_json() or {}))(cl.post("/finance/lab/masters/api", json=j))      # noqa: E731
feed = lambda: cl.get(R_ + "?feed=1").get_json()                                                                  # noqa: E731
n_ans = lambda: (q("SELECT COUNT(*) FROM lab_answer") if q("SELECT 1 FROM sqlite_master WHERE name='lab_answer'") else [(0,)])[0][0]                          # noqa: E731
tests = lambda d: dict((t[1], t) for t in d["tests"])                                                             # noqa: E731
pack = lambda d, k: next((p for p in d["packs"] if p[1] == k), None)                                             # noqa: E731
last = lambda kind, key: (lambda r: r[0][0] if r else None)(q("SELECT value FROM lab_answer WHERE kind=? AND key=? AND status IS NULL ORDER BY id DESC LIMIT 1", kind, key))   # noqa: E731


def est():
    c = P.con_ro()
    try:
        return P.estimate_rates(c)
    finally:
        c.close()


def a1():
    a, b = cl.get(R_), cl.get(K_); d = feed(); t = tests(d)
    last_g = len(d["groups"]) - 1
    return (a.status_code == b.status_code == 200 and b"window.DATA=" in a.data and b"window.DATA=" in b.data and b"Tests and packages" in b.data and len(t) == len(d["tests"]) and len(d["tests"]) > 195 and
            t["TSH"][4] == 300 and t["CBC (complete haemogram)"][4] == 550 and t["LDH"][4] == 600 and t["Small biopsy"][4] == 1200 and t["A TEST NOBODY LISTED"][4] == 90 and t["Odd New Test"][4] == 77 and
            t["AN OLD LAB TEST"][2] == last_g and "X-RAY CHEST" not in t and t["FT4 (free T4)"][4] is None and t["FT4 (free T4)"][5] == [350, "health plan sheet"] and t["Chikungunya"][5][0] == 1200 and
            "TSH" not in [x[1] for x in d["tests"] if x[2] >= last_g - 1]), (a.status_code, b.status_code, len(d["tests"]), [(x, t.get(x)) for x in ("TSH", "LDH", "FT4 (free T4)")])


check("A1", a1)


def a2():
    for k in ("Screen 1", "Screen 2", "FEVER PANEL 2"):
        post({"a": "pkg_ok", "key": k})
    d = feed(); t = tests(d)
    s1, s2 = json.loads(last("m_pkg", "Screen 1")), json.loads(last("m_pkg", "Screen 2"))
    r = post({"a": "ms_save", "ver": d["ver"], "rates": {t["TSH"][0]: "400"}, "cards": {}, "packs": []})
    v, w = json.loads(last("m_pkg", "Screen 1")), json.loads(last("m_pkg", "Screen 2"))
    e = dict((x["code"], x) for x in est())
    return (s1["mrp"] == 1000 and s2["mrp"] == 5100 and r[0] == 200 and r[1].get("mrp") == 1 and v["mrp"] == 1100 and v["offer"] == 1000 and w["mrp"] == 5100 and last("m_rate", "lm:G06S02T03") == "400" and
            last("m_rate", "tsh") == "400" and e["G06S02T03"]["rate"] == 400 and e["PKG:Screen 1"]["mrp"] == 1100 and tests(feed())["TSH"][4] == 400), (s1, s2, r, v, w)


check("A2", a2)


def a3():
    d = feed(); t = tests(d)
    r = post({"a": "ms_save", "ver": d["ver"], "rates": {t["FT4 (free T4)"][0]: "350", t["VLDL cholesterol"][0]: "0"}, "cards": {}, "packs": []})
    g = tests(feed()); w = json.loads(last("m_pkg", "Screen 2"))
    r2 = post({"a": "ms_save", "ver": feed()["ver"], "rates": {t["VLDL cholesterol"][0]: "250"}, "cards": {}, "packs": []})
    return r[0] == 200 and g["FT4 (free T4)"][4] == 350 and g["VLDL cholesterol"][4] == 0 and w["mrp"] == 1450 and r2[0] == 200 and tests(feed())["VLDL cholesterol"][4] == 250, (r, g["VLDL cholesterol"], w, r2)


check("A3", a3)


def a4():
    d = feed(); t = tests(d); ids = pack(d, "Screen 1")[3]
    r = post({"a": "ms_save", "ver": d["ver"], "rates": {}, "cards": {}, "packs": [{"kind": "pkg", "key": "Screen 1", "tests": [x for x in ids if x != t["TSH"][0]] + [t["LDH"][0]], "price": "1,050"},
                                                                                {"new": 1, "name": "Joint  Check", "tests": [t["LDH"][0], t["TSH"][0]], "price": "700"}]})
    v, w, e = json.loads(last("m_pkg", "Screen 1")), json.loads(last("m_pkg", "Joint Check")), dict((x["code"], x) for x in est())
    p = pack(feed(), "Joint Check")
    return (r[0] == 200 and v["mrp"] == 1300 and v["offer"] == 1050 and v["group"] == "MAIN WELLNESS" and len(v["tests"]) == 3 and w["mrp"] == 1000 and w["added"] and e["PKG:Joint Check"]["rate"] == 700 and
            p[3] == [t["LDH"][0], t["TSH"][0]] and p[6] == 1), (r, v, w, p)


check("A4", a4)


def a5():
    d = feed(); t = tests(d); n0 = n_ans(); z = {"a": "ms_save", "ver": d["ver"], "rates": {}, "cards": {}, "packs": []}
    ok = {"kind": "pkg", "key": "Screen 1", "tests": [t["TSH"][0]], "price": "300"}
    bad = [dict(z), dict(z, packs=[dict(ok, tests=[])]), dict(z, packs=[dict(ok, price="")]), dict(z, rates={t["TSH"][0]: ""}), dict(z, rates={t["TSH"][0]: "-5"}), dict(z, rates={"nobody": "5"}), dict(z, rates={t["LDH"][0]: "700"}, packs=[dict(ok, tests=["nobody"])]),
           dict(z, packs=[{"new": 1, "name": "screen-1", "tests": [t["TSH"][0]], "price": "100"}]), dict(z, cards={t["TSH"][0]: {"v": "Bucket", "k": "Room", "w": "NK", "h": 3}}), dict(z, cards={t["TSH"][0]: {"v": "EDTA", "k": "Room", "w": "NK", "h": 0}})]
    r = [post(x) for x in bad]
    return all(x[0] == 400 and x[1].get("error") for x in r) and n_ans() == n0 and tests(feed())["LDH"][4] == 600, (r, n0, n_ans())


check("A5", a5)


def a6():
    a, b = feed(), feed(); i = tests(a)["LDH"][0]
    r1 = post({"a": "ms_save", "ver": a["ver"], "rates": {i: "650"}, "cards": {}, "packs": []}); n0 = n_ans()
    r2 = post({"a": "ms_save", "ver": b["ver"], "rates": {i: "660"}, "cards": {}, "packs": []})
    r3 = post({"a": "ms_save", "ver": b["ver"], "rates": {tests(a)["Small biopsy"][0]: "1300"}, "cards": {}, "packs": []})
    return r1[0] == 200 and r2[0] == 409 and n_ans() > n0 and r3[0] == 200 and tests(feed())["LDH"][4] == 650, (r1, r2, r3)


check("A6", a6)


def a7():
    import lab_journey as J
    d = feed(); t = tests(d)
    r = post({"a": "ms_save", "ver": d["ver"], "rates": {}, "cards": {t["TSH"][0]: {"v": "Serum", "q": "3 ml", "k": "Fridge", "f": 1, "w": "Agilus", "no": "123", "h": 24, "ok": 1}}, "packs": []})
    g = tests(feed())["TSH"][6]
    c = P.con_ro(); h = J.hours_of("THYROID STIMULATING HORMONE (TSH)", None, J.tat_rules(c)[0]); c.close()
    return r[0] == 200 and g == {"v": "Serum", "q": "3 ml", "k": "Fridge", "f": 1, "w": "Agilus", "no": "123", "h": 24.0, "ok": 1} and h == 24 and tests(feed())["TSH"][4] == 400, (r, g, h)


check("A7", a7)


def a8():
    import lab_master as LM
    v = json.loads(last("m_pkg", "FEVER PANEL 2")); d = feed(); t = tests(d)
    two = pack(d, "FEVER PANEL 2")[3] == [t[x][0] for x in ("CBC (complete haemogram)", "Widal test", "Typhidot (IgG and IgM)", "Urine examination")]
    c = sqlite3.connect(TMP + "/lab.db"); c.execute("DELETE FROM lab_answer WHERE key IN ('FEVER PANEL 2','Screen 2') AND via='master'"); c.execute("DELETE FROM lab_answer WHERE key='x:ft4'"); c.commit(); c.close()
    n = [LM.sync("x"), LM.sync("x")]; w = json.loads(last("m_pkg", "Screen 2")); u = json.loads(last("m_pkg", "FEVER PANEL 2"))
    return two and v["mrp"] == 1350 and len(v["tests"]) == 4 and n == [1, 0] and w["mrp"] == 5100 and u["mrp"] == 1350 and len(u["tests"]) == 4, (two, v, n, w, u)


check("A8", a8)


def a9():
    n0 = last("m_pkg", "Screen 1")
    r = post({"a": "pkg", "key": "Screen 1", "tests": [CBC, "LDH"], "offer": "900", "mrp": "9999"}); v = json.loads(last("m_pkg", "Screen 1"))
    i = q("SELECT id FROM lab_answer WHERE kind='m_pkg' AND key='Screen 1' AND status IS NULL ORDER BY id DESC LIMIT 1")[0][0]
    u = post({"a": "undo", "id": i})
    return r[0] == 200 and v["mrp"] == 1200 and v["offer"] == 900 and u[0] == 200 and json.loads(last("m_pkg", "Screen 1"))["tests"] == json.loads(n0)["tests"], (r, v, u, n0, last("m_pkg", "Screen 1"))


check("A9", a9)


def a10():
    e = est(); nm = [P.norm(x["name"]) for x in e if x["kind"] in ("test", "profile")]
    import lab_journey_web as W
    c = P.con_ro(); it = [x["n"] for x in W.est_model(c)[0]]; c.close()
    return "small biopsy" in nm and "ldh" in nm and nm.count("ldh") == 1 and len(nm) == len(set(nm)) and "an old lab test" not in nm and "Small biopsy" in it and "LDH" in it, (it, [x for x in nm if nm.count(x) > 1])


check("A10", a10)


def a11():
    fa.current_user = lambda: {"user": "shivani"}
    n0 = n_ans(); s = (cl.get(R_).status_code, cl.get(K_).status_code, cl.get(R_ + "?feed=1").status_code, post({"a": "ms_save", "ver": 99999, "rates": {"ldh": "1"}, "cards": {}, "packs": []})[0])
    fa.current_user = lambda: {"user": "bhawna"}; b = cl.get(R_).status_code
    fa.current_user = lambda: {"user": "manoj"}
    return s == (403,) * 4 and n_ans() == n0 and b == 200, (s, b)


check("A11", a11)
check("A12", lambda: (lm_md5() == M0, "changed"))


def a13():
    o = cl.get("/finance/lab/masters?tab=packages"), cl.get("/finance/lab/masters?tab=outputs"), cl.get("/finance/lab/masters?tab=rates&show=all")
    return all(x.status_code == 200 for x in o) and lab_door.S1432_FAILED is None and [m[1] for m in lab_door.MOUNTS].index("lab_master") < [m[1] for m in lab_door.MOUNTS].index("lab_masters_page"), [x.status_code for x in o]


check("A13", a13)
import shutil                                                             # noqa: E402
shutil.rmtree(TMP, ignore_errors=True)
print("WALK %d/%d" % (sum(RES), len(RES)))

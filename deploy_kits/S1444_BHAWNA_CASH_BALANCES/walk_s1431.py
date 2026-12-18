#!/usr/bin/env python3
"""walk_s1431.py <to/> <folder with the other live lab files> [masters_sources.json] -> 'WALK n/m' -- S1431_LAB_PACKAGES (NK Pathology, S728).
The real page on a made-up lab.db and made-up packages.
  A1 the count, three sections in order, only what differs on the buttons . A2 'Your list' / 'Website' each save that side whole, the row goes, the Estimate follows .
  A3 one tap: a package, a set from the camp sheet, a set from Labmate . A4 'All n are right' takes its own group and nothing else; a list that has changed saves none .
  A5 Change: tests, price, MRP saved; the group kept; an empty list, no price, an MRP below the offer refused . A6 the finder holds every package and set; 'You set it' .
  A7 at the end 'Nothing left' . A8 closed to others, page and save . A9 Lab rates leads here; the full page answers as before . A10 no Labmate table touched"""
import datetime as dt
import hashlib
import html
import json
import os
import re
import shutil
import sqlite3
import sys
import tempfile
import types
sys.dont_write_bytecode = True
TO, LIVE = [os.path.abspath(x) for x in sys.argv[1:3]]
REAL = os.path.abspath(sys.argv[3]) if len(sys.argv) > 3 and sys.argv[3].endswith("masters_sources.json") else None
OUT = os.environ.get("W1431_OUT")
RES = []


def check(n, fn):
    try:
        ok, why = fn()
    except Exception as ex:                                                # noqa: BLE001
        ok, why = False, "%s: %s" % (type(ex).__name__, ex)
    RES.append(bool(ok))
    print("%s %-3s %s" % ("GREEN" if ok else "RED  ", n, "" if ok else str(why)[:700]))


TMP = tempfile.mkdtemp(prefix="w1431_")
os.environ.update(LAB_HOME=TMP, LAB_DB=TMP + "/lab.db", LAB_KEYS=TMP + "/none", FIN_DB=TMP + "/f.db", LAB_MASTERS_SRC=TMP + "/m.json", LAB_PUSH_STUB=TMP + "/p")
sys.path.insert(0, LIVE); sys.path.insert(0, TO)
f = sqlite3.connect(TMP + "/f.db", check_same_thread=False)
f.execute("CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT, note TEXT)"); f.execute("INSERT INTO setting VALUES ('darpan.owners','manoj',NULL)"); f.commit()
fa = types.ModuleType("finance_app"); fa.current_user = lambda: {"user": "manoj"}; sys.modules["finance_app"] = fa
CBC, FBS, PP, UR, LFT, TSH, FT4, T3 = ("Complete Blood Count (CBC)", "Fasting Blood Sugar", "Blood Sugar PP", "Urine R & M", "LIVER FUNCTION TEST", "TSH", "FT4 (Free T4)", "T3T4TSH")
W = lambda n, p, m, t: {"code": "NK" + n[-3:], "name": n, "key": n.lower(), "price": p, "mrp": m, "type": "PACKAGE", "pkg": n, "includes": t, "includes_key": t, "fasting": "No"}   # noqa: E731
M = lambda n, p, m, t, s: {"pkg": n, "name": n, "offer": p, "mrp": m, "section": s, "category": "", "tests_key": t, "tests_text": "", "status": "FINAL"}                      # noqa: E731
web = [W("Screen 4", 2500.0, 2500.0, [CBC, T3]), W("Screen 1", 1450.0, 4500.0, [CBC, T3]), W("Diabetic Panel", 950.0, 2050.0, [FBS]), W("Vitamin D Panel", 1200.0, 2300.0, ["VITAMIN D", "Calcium"]),
       W("FEVER PANEL 1", 350.0, 700.0, [CBC, UR]), W("FEVER PANEL 3", 500.0, 1100.0, [CBC, "MP", UR]), W("THYROID PANEL 4", 500.0, 1300.0, [CBC, T3])]
mas = [M("Screen 4", 2950.0, 7800.0, [CBC, FT4, TSH, UR], "MAIN WELLNESS"), M("Screen 1", 1450.0, 4500.0, [CBC, FT4, TSH], "MAIN WELLNESS"),
       M("Diabetic Panel", 950.0, 2150.0, [FBS, PP], "DIABETIC CARE PANELS"), M("Vitamin D Panel", 1200.0, 2200.0, ["VITAMIN D", "Calcium"], "DEMOGRAPHIC PANELS"),
       M("FEVER PANEL 1", 350.0, 700.0, [CBC, UR], "FEVER PANELS"), M("THYROID PANEL 4", 500.0, 1300.0, [CBC, T3], "THYROID PANELS"), M("KFT Advanced", 900.0, 2450.0, ["Creatinine", "Urea"], "ORGAN-SPECIFIC PANELS")]
SRC = {"sources": {"card": {"rows": []}, "website": {"rows": web}, "package_master": {"rows": mas}, "tat": {"rows": []}}}
if REAL:
    SRC = json.load(open(REAL, encoding="utf-8"))
json.dump(SRC, open(TMP + "/m.json", "w"))
L = sqlite3.connect(TMP + "/lab.db")
L.executescript("CREATE TABLE bills (source TEXT, refno TEXT, bill_date TEXT, srlno TEXT, name TEXT, cancelled INTEGER);CREATE TABLE bill_tests (source TEXT, refno TEXT, "
                "code TEXT, reported TEXT, asof TEXT);CREATE TABLE lm_master (tbl TEXT, i INTEGER, row TEXT);CREATE TABLE lm_master_meta (k TEXT, v TEXT);")
D = (dt.date.today() - dt.timedelta(days=9)).isoformat()
T = (("G01S01T02", "HAEMOGLOBIN", "100"), ("G01S01T12", "ESR (WGN)", "200"), ("G02S01T11", "SERUM URIC ACID", "200"), ("G00S05T15", "SCREEN 4", "3450"), ("G00S06T02", "A 1", "1640"),
     ("G00S06T05", "VDP", "2100"), ("G00S06T10", "OLD SET", "0"))
for x, (c, nm, ch) in enumerate(T):
    L.execute("INSERT INTO lm_master VALUES ('TEST',?,?)", (x, json.dumps({"Group": c[:3], "subgroup": c[3:6], "Tgrpcod": c[6:], "Desc": nm, "Charge": ch, "Reptday": "0", "booked_code": "", "TestNotInUse": "False"})))
    L.execute("INSERT INTO bills VALUES ('labpc',?,?,'1','MADE UP',0)", ("%d" % x, D)); L.execute("INSERT INTO bill_tests VALUES ('labpc',?,?,'','')", ("%d" % x, c))
for x, (c, ms) in enumerate((("G00S05T15", ["G01S01T02"]), ("G00S06T02", ["G01S01T02", "G02S01T11"]), ("G00S06T05", ["G02S01T11", "G01S01T12"]))):
    L.execute("INSERT INTO lm_master VALUES ('profile',?,?)", (90 + x, json.dumps(dict([("sub_code", c)] + [("Test%d" % (k + 1), m) for k, m in enumerate(ms)]))))
L.commit(); L.close()


def lm_md5():
    c = sqlite3.connect(TMP + "/lab.db")
    h = hashlib.md5("".join(str(c.execute("SELECT * FROM %s ORDER BY 1,2" % t).fetchall()) for t in ("bills", "bill_tests", "lm_master", "lm_master_meta")).encode()).hexdigest()
    c.close()
    return h


M0 = lm_md5()
from flask import Flask                                                   # noqa: E402
import lab_door                                                           # noqa: E402
import lab_masters_page as P                                              # noqa: E402
app = Flask("w1431"); lab_door.init(app, lambda: f); cl = app.test_client()
P.seed_mka()
U = "/finance/lab/packages"
get = lambda p=U: (lambda r: (r.status_code, r.get_data(as_text=True)))(cl.get(p))            # noqa: E731
post = lambda j: cl.post("/finance/lab/masters/api", json=j).get_json() or {}                 # noqa: E731
tx = lambda x: re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<(script|style|datalist)\b.*?</\1>", " ", x)))).strip()   # noqa: E731
top = lambda h: h.split("Change any package or set")[0]                                       # noqa: E731


def noed(h):                                                               # the page without the closed Change boxes
    return re.sub(r"(?s)<div class='ed pke'>.*?Save</button></div></div>", "", h)


def m5():
    c = P.con_ro()
    try:
        return P.model5(c)
    finally:
        c.close()


def ans(kind, key):
    c = sqlite3.connect(TMP + "/lab.db"); r = c.execute("SELECT value, who, note FROM lab_answer WHERE kind=? AND key=? ORDER BY id DESC LIMIT 1", (kind, key)).fetchone(); c.close()
    return (json.loads(r[0]), r[1], r[2]) if r else (None, None, None)


def n_ans():
    c = sqlite3.connect(TMP + "/lab.db"); r = c.execute("SELECT COUNT(*) FROM lab_answer").fetchone()[0]; c.close()
    return r


def est():
    c = P.con_ro()
    try:
        return dict((e["code"], e) for e in P.estimate_rates(c))
    finally:
        c.close()


if OUT:
    for nm, p in (("packs", U), ("more", U + "?v=more")):
        open(OUT + "/%s.html" % nm, "w", encoding="utf-8").write(get(p)[1])
if REAL:
    t = tx(noed(top(get()[1]))); print(t); print(tx(noed(get(U + "?v=more")[1]))); sys.exit(0)


def a1():
    s, h = get(); t = tx(noed(top(h)))
    two = [x["key"] for x in m5()["m"]["pkgs"] if x["two"]]
    pos = [t.find(x) for x in ("14 left", "4 differ, 4 need one tap", "Two prices", "Screen 4", "Same price, different tests", "Diabetic Panel", "Only the MRP differs", "Vitamin D Panel", "Next")]
    bs = re.findall(r"onclick=\"post\(\{a:'pkg_ok',key:&quot;([^&]+)&quot;,src:'(\w+)'\},this\)\"><i>([^<]+)</i><b>([^<]+)", h)
    return (s == 200 and [b[1:3] for b in bs] == [("master", "Your list"), ("web", "Website")] * 4 and bs[0][3].startswith("₹2,950") and len(two) == 4 and -1 not in pos and pos == sorted(pos) and "Your list ₹2,950 ✓ FT4, TSH, urine · MRP ₹7,800 Website ₹2,500 ✓ T3, T4, TSH · no urine · No MRP shown" in t and
            "Labmate charges ₹3,450" in t and "Your list FT4, TSH ✓ Website T3, T4, TSH ✓" in t and "₹1,450 in both" in t and "With sugar PP ✓ MRP ₹2,150" in t and "No sugar PP ✓ MRP ₹2,050" in t and
            "₹1,200 in both, same tests" in t and "MRP ₹2,200 ✓ Website MRP ₹2,300 ✓" in t and "Fever" not in t), (two, pos, t[:1500])


check("A1", a1)


def a2():
    a = [post({"a": "pkg_ok", "key": "Screen 4", "src": "master"}), post({"a": "pkg_ok", "key": "Screen 1", "src": "web"})]
    v, w = ans("m_pkg", "Screen 4")[0], ans("m_pkg", "Screen 1")[0]
    t, e = tx(noed(top(get()[1]))), est()
    return (all(x.get("ok") for x in a) and v["offer"] == 2950 and v["mrp"] == 7800 and v["tests"] == [CBC, FT4, TSH, UR] and v["group"] == "MAIN WELLNESS" and w["tests"] == [CBC, T3] and "12 left" in t and
            "Screen" not in t and e["PKG:Screen 4"]["rate"] == 2950), (a, v, w, t[:500])


check("A2", a2)


def a3():
    h = get(U + "?v=more")[1]; t = tx(noed(h))
    ok = ("Fever Panel 1 CBC, urine ₹350 ✓ Change" in t and "KFT Advanced Creatinine, urea · not on the website ₹900 ✓" in t and "A 1" in t and "Labmate charges ₹1,640" in t and "VDP" in t and "Screen" not in t and
          "onclick=\"post({a:'mka_ok',key:&quot;VDP&quot;},this)\"" in h and "onclick=\"post({a:'pkg_ok',key:&quot;KFT Advanced&quot;},this)\"" in h)
    a = [post({"a": "pkg_ok", "key": "KFT Advanced"}), post({"a": "mka_ok", "key": "A 1"}), post({"a": "mka_ok", "key": "VDP"})]
    t2 = tx(noed(get(U + "?v=more")[1]))
    return ok and all(x.get("ok") for x in a) and "KFT" not in t2 and "VDP" not in t2 and "A 1 " not in t2 and "RAM" in t2, (a, t[:1500], t2[:500])


check("A3", a3)


def a4():
    h = get(U + "?v=more")[1]
    al = [json.loads("{" + html.unescape(x) + "}") for x in re.findall(r"&quot;|keys:(\[.*?\])", h) if 0] or re.findall(r"armPost\(this,\{a:'pk_all',kind:'(\w+)',keys:(\[.*?\])\}\)\">All (\d+) are right", h)
    al = [(k, json.loads(html.unescape(v)), int(x)) for k, v, x in al]
    n0 = n_ans()
    bad = [post({"a": "pk_all", "kind": "pkg", "keys": ["FEVER PANEL 1", "Vitamin D Panel"]}), post({"a": "pk_all", "kind": "pkg", "keys": ["FEVER PANEL 1", "Screen 4"]}), post({"a": "pk_all", "kind": "pkg", "keys": []}),
           post({"a": "pk_all", "kind": "mka", "keys": ["FEVER PANEL 1"]})]
    n1 = n_ans()
    fv = next(x for x in al if x[0] == "pkg")
    g = post({"a": "pk_all", "kind": fv[0], "keys": fv[1]})
    v = [ans("m_pkg", k) for k in fv[1]]
    s = next(x for x in al if x[0] == "mka"); r = post({"a": "pk_all", "kind": "mka", "keys": s[1]})
    left = P._p_left(m5())
    return (len(al) == 2 and sorted(fv[1]) == ["FEVER PANEL 1", "FEVER PANEL 3"] and fv[2] == 2 and not any(x.get("ok") for x in bad) and n1 == n0 and g.get("n") == 2 and [x[0]["offer"] for x in v] and
            all(x[1] == "manoj" and x[0]["group"] == "FEVER PANELS" for x in v) and r.get("ok") and not left[2] and [d["key"] for d in left[1]] == ["THYROID PANEL 4"] and
            ans("m_mka", "RAM")[2] == "confirmed" and ans("m_mka", "RAM")[0]["rate"] == 1300), (al, bad, n0, n1, g, r, [[d["key"] for d in x] for x in left])


check("A4", a4)


def a5():
    k = "Diabetic Panel"; n0 = n_ans()
    bad = [post({"a": "pkg", "key": k, "tests": [], "offer": "950", "mrp": ""}), post({"a": "pkg", "key": k, "tests": [FBS], "offer": "", "mrp": ""}), post({"a": "pkg", "key": k, "tests": [FBS], "offer": "950", "mrp": "900"})]
    n1 = n_ans(); g = post({"a": "pkg", "key": k, "tests": [FBS, PP, "HbA1C"], "offer": "975", "mrp": "2,100"}); v = ans("m_pkg", k)[0]
    s = post({"a": "mka", "key": "RAM", "tests": ["HAEMOGLOBIN"], "rate": "1350"})
    h = get()[1]
    ed = re.search(r"(?s)<div class='it r2k'><div class='n'><b>Vitamin D Panel</b>.*?</div></div></div>", h)
    ed = ed.group(0) if ed else ""
    return (not any(x.get("ok") for x in bad) and n1 == n0 and g.get("ok") and v["offer"] == 975 and v["mrp"] == 2100 and len(v["tests"]) == 3 and v["group"] == "DIABETIC CARE PANELS" and s.get("ok") and
            ans("m_mka", "RAM")[0]["rate"] == 1350 and ed.count("type='checkbox'") == 2 and ed.count("checked") == 2 and "value='1200'" in ed and "value='2200'" in ed and "pks(this,'pkg',&quot;Vitamin D Panel&quot;)" in ed), (bad, g, v, s, ed[:900])


check("A5", a5)


def a6():
    h = get()[1].split("Change any package or set")[1]
    ks, x = re.findall(r"data-k='([^']*)'", h), m5()
    t = tx(noed(h))
    d = "-".join(reversed(P.stamp()[:10].split("-")))
    return (len(ks) == len(x["m"]["pkgs"]) + len(x["mka"]) and any("screen4" in k for k in ks) and "ram" in ks[[k.startswith("ram") for k in ks].index(True)] and ("Screen 4 You set it %s" % d) in t and
            "Thyroid Panel 4 Not confirmed yet" in t and "datalist id='alltests'" in h and "datalist id='inuse'" in h), (ks, t[:900])


check("A6", a6)


def a7():
    t0 = tx(noed(top(get()[1])))
    a = [post({"a": "pkg_ok", "key": "Vitamin D Panel", "src": "web"}), post({"a": "pkg_ok", "key": "THYROID PANEL 4"})]
    h = get()[1]; t = tx(noed(top(h)))
    return "2 left" in t0 and all(x.get("ok") for x in a) and "Nothing left" in t and "packages and sets are confirmed" in t and "Next" not in t and "Nothing left here" in tx(get(U + "?v=more")[1]), (t0[:200], a, t[:300])


check("A7", a7)


def a8():
    fa.current_user = lambda: {"user": "shivani"}
    n0 = n_ans(); s = get(); r = cl.post("/finance/lab/masters/api", json={"a": "pk_all", "kind": "pkg", "keys": ["Screen 4"]}); n1 = n_ans()
    fa.current_user = lambda: {"user": "manoj"}
    return s[0] == 403 and "Screen" not in s[1] and r.status_code == 403 and n0 == n1, (s[0], r.status_code)


check("A8", a8)


def a9():
    c = sqlite3.connect(TMP + "/lab.db"); c.execute("DELETE FROM lab_answer WHERE kind='m_pkg'"); c.commit(); c.close()
    h, g = get("/finance/lab/rates")[1], get("/finance/lab/masters?tab=packages")
    return "<a class='go' href='/finance/lab/packages'>" in h and g[0] == 200 and "Master right" in g[1] and "+ Add a package" in g[1] and "function pks" not in g[1], (g[0], re.findall(r"<a [^>]*>", h))


check("A9", a9)
check("A10", lambda: (lm_md5() == M0, "changed"))
shutil.rmtree(TMP, ignore_errors=True)
print("WALK %d/%d" % (sum(RES), len(RES)))

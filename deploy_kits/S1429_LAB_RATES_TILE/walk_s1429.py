#!/usr/bin/env python3
"""walk_s1429.py <to/> <was/> <folder with the live lab files> <tile_grants.json> <home_frame.py> -> 'WALK n/m' -- S1429_LAB_RATES_TILE (NK, S728).
The real portal.py (made-up sign-ins, no live store) and the real rates page on a made-up lab.db.
  P1 his home: 'Lab rates' beside 'Labmate activity', both in sight, the address right . P2 every other login's tiles byte for byte as before,
  Dr Bhawna's included . P3 nothing else on his home moved . R1 left to decide: the rows where two prices differ first . R2 blood group + Rh:
  the card's 80 is for each: 160, never set to 80 by the one-tap . S1 the short page: only what is left, a button for each known price, the box finds
  every test . S2 a rate corrected there is saved, the count falls, 'Nothing left' at the end . S3 what is not done at NK is in no list and not in the
  Estimate; HPV never asked . S4 closed to others . R3 a phone gets cards (the style, the column order it relies on)"""
import importlib.util
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import types
import datetime as dt
sys.dont_write_bytecode = True
TO, WAS, LIVE, GR, FR = [os.path.abspath(x) for x in (sys.argv[1:6] if sys.argv[1] != "dump" else sys.argv[2:7])]
LOGINS = ("manoj", "bhawna", "shavez", "shivani", "alisha", "ranjit", "sukhveer", "darpan", "amir", "bhati")
ROLE = dict(shavez="manager", bhawna="doctor", manoj="doctor")


def dump(code, out):
    T = tempfile.mkdtemp(prefix="w1429p_")
    W = {"u": ""}
    sso = types.ModuleType("clinic_sso"); sso.COOKIE_NAME = "clinic_sso"; sso.clear_cookie_kwargs = lambda: {"path": "/"}; sso.cookie_kwargs = lambda: {"path": "/"}
    cu = types.ModuleType("clinic_users"); cu.DEFAULT_STORE = T + "/none.json"
    sys.modules.update(clinic_sso=sso, clinic_users=cu, portal_config=types.ModuleType("portal_config"))
    sys.modules.setdefault("gspread", types.ModuleType("gspread"))
    s = importlib.util.spec_from_file_location("home_frame", FR); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); sys.modules["home_frame"] = m
    shutil.copy(code + "/portal.py", T); shutil.copy(GR, T + "/tile_grants.json"); os.environ["TILE_GRANTS_FILE"] = T + "/tile_grants.json"
    sys.path.insert(0, T)
    import portal as p
    p._usable = lambda: True; p._authed = lambda r: True; p._is_clinic_pc = lambda r: False; p._sso_ready = lambda: True
    p._sso_user = lambda r: {"user": W["u"], "role": ROLE.get(W["u"], "staff"), "iat": 1} if W["u"] else None
    res = {}
    for u in LOGINS:
        W["u"] = u
        res[u] = p.app.test_client().get("/portal?tiles=1").get_data(as_text=True)
    json.dump(res, open(out, "w")); shutil.rmtree(T, ignore_errors=True)


if sys.argv[1] == "dump":
    dump(TO, WAS if WAS.endswith(".json") else WAS)
    sys.exit(0)
RES = []


def check(n, ok, why=""):
    RES.append(bool(ok))
    print("%s %-3s %s" % ("GREEN" if ok else "RED  ", n, "" if ok else str(why)[:500]))


TMP = tempfile.mkdtemp(prefix="w1429_")
H = {}
for k, d in (("new", TO), ("old", WAS)):
    o = TMP + "/%s.json" % k
    r = subprocess.run([os.environ.get("PORTAL_PY", sys.executable), "-W", "ignore", "-B", os.path.abspath(__file__), "dump", d, o, LIVE, GR, FR], cwd=TMP, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                       env=dict(os.environ, PYTHONHASHSEED="0", TZ="Asia/Kolkata", PYTHONDONTWRITEBYTECODE="1"))
    H[k] = json.load(open(o)) if os.path.isfile(o) else {}
    if not H[k]:
        print(r.stdout.decode()[-600:])
n, old = H["new"], H["old"]
OUT = os.environ.get("W1429_OUT")
if OUT and n:
    open(OUT + "/portal.html", "w", encoding="utf-8").write(n["manoj"])
TILE = re.compile(r'\s*<a class="tile" href="/finance/lab/rates".*?</a>', re.S)
h = n.get("manoj", "")
i, j, k = h.find('<div class="kick">NK Pathology</div>'), h.find("/finance/lab/activity"), h.find("/finance/lab/rates")
e = h.find('<div class="kick">More</div>')
check("P1", 0 < i < j < k < e and "Lab rates" in h[k:k + 400] and "Correct a rate" in h[k:k + 500] and h.count(">Lab rates<") == 1, (i, j, k, e))
check("P2", n and all(n[u] == old[u] for u in LOGINS if u != "manoj") and "Lab rates" not in n["bhawna"], [u for u in LOGINS if n.get(u) != old.get(u)])
sq = lambda x: re.sub(r"\s+", "", x)                                        # noqa: E731
check("P3", h and sq(TILE.sub("", h)) == sq(old["manoj"]) and len(old["manoj"]) > 20000, (len(h), len(old.get("manoj", ""))))
# ---- the rates page
os.environ.update(LAB_HOME=TMP, LAB_DB=TMP + "/lab.db", LAB_KEYS=TMP + "/none", FIN_DB=TMP + "/f.db", LAB_MASTERS_SRC=TMP + "/m.json", LAB_PUSH_STUB=TMP + "/p")
sys.path.insert(0, LIVE); sys.path.insert(0, TO)
f = sqlite3.connect(TMP + "/f.db", check_same_thread=False)
f.execute("CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT, note TEXT)"); f.execute("INSERT INTO setting VALUES ('darpan.owners','manoj',NULL)"); f.commit()
fa = types.ModuleType("finance_app"); fa.current_user = lambda: {"user": "manoj"}; sys.modules["finance_app"] = fa
json.dump({"sources": {"card": {"rows": [{"key": "abo group", "name": "BLOOD GROUP & RH TYPING", "labmate_code": "14", "rate": 80.0}]}, "website": {"rows": []},
                       "package_master": {"rows": []}, "tat": {"rows": []}}}, open(TMP + "/m.json", "w"))
L = sqlite3.connect(TMP + "/lab.db")
L.executescript("CREATE TABLE bills (source TEXT, refno TEXT, bill_date TEXT, srlno TEXT, name TEXT, cancelled INTEGER);CREATE TABLE bill_tests (source TEXT, refno TEXT, "
                "code TEXT, reported TEXT, asof TEXT);CREATE TABLE lm_master (tbl TEXT, i INTEGER, row TEXT);CREATE TABLE lm_master_meta (k TEXT, v TEXT);")
T = (("G01S01T12", "ESR (WGN)", "200", 9), ("G06S02T10", "THYROID PROFILE", "500", 3), ("G01S01T20", "BLOOD GROUP (ABO)", "80", 2), ("G01S01T21", "RhTYPING", "80", 2),
     ("G08S01T34", "ANTINUCLEAR ANTIBODIES (IFA)", "850", 1), ("G00S01T50", "BLOOD GROUP & RH TYPING", "160", 2),
     ("G01S05T06", "Immature cells", "20", 9), ("G08S01T92", "SERUM CATCHOLAMINES", "1000", 1), ("G08S02T35", "HPV (HUMAN PAPILLOMA VIRUS) QUALITATIVE", "2000", 1), ("G02S01T61", "SERUM IRON", "350", 1))
D = (dt.date.today() - dt.timedelta(days=9)).isoformat()
for x, (c, nm, ch, b) in enumerate(T):
    L.execute("INSERT INTO lm_master VALUES ('TEST',?,?)", (x, json.dumps({"Group": c[:3], "subgroup": c[3:6], "Tgrpcod": c[6:], "Desc": nm, "Charge": ch, "Reptday": "0", "booked_code": "14" if c[:3] == "G00" else "", "TestNotInUse": "False"})))
    for y in range(b):
        L.execute("INSERT INTO bills VALUES ('labpc',?,?,'1','MADE UP',0)", ("%d_%d" % (x, y), D)); L.execute("INSERT INTO bill_tests VALUES ('labpc',?,?,'','')", ("%d_%d" % (x, y), c))
L.execute("INSERT INTO lm_master VALUES ('profile',99,?)", (json.dumps({"sub_code": "G00S01T50", "Test1": "G01S01T20", "Test2": "G01S01T21"}),))
L.commit(); L.close()
from flask import Flask                                                   # noqa: E402
import lab_door                                                           # noqa: E402
import lab_masters_page as P                                              # noqa: E402
app = Flask("w1429"); lab_door.init(app, lambda: f); cl = app.test_client()
pg = cl.get("/finance/lab/masters?tab=rates&show=left").get_data(as_text=True)
if OUT:
    open(OUT + "/rates.html", "w", encoding="utf-8").write(pg)
names = re.findall(r"<td class='code'>(G\w+)</td>", pg)
c = P.con_ro(); m = P.model5(c); c.close()
bg = next((r for r in m["profs"] if r["code5"] == "G00S01T50"), {})
check("R1", names[:2] == ["G06S02T10", "G08S01T34"] and names[2:3] == ["G01S01T12"], names)
check("R2", bg.get("card") == 160 and bg.get("state") == "same" and "G00S01T50" not in [r["code5"] for r in m["b2"]] and bg.get("lm") == 160, {k: bg.get(k) for k in ("card", "lm", "state")})
st = re.search(r"(?s)<style>(.*?)</style>", pg).group(1)
ths = re.findall(r"<th>([^<]*)</th>", pg.split("class='box rt'")[-1])[:8]
check("R3", "@media(max-width:760px)" in st and ".rt tr{display:grid" in st and st.count("{") == st.count("}") and [re.sub(r"\s+", " ", x) for x in ths] ==
      ["Code", "Test", "Bills / yr", "Labmate", "Walk-in card", "Website", "Pick — or type the right one", "Goes to"], ths)
get = lambda p: (lambda r: (r.status_code, r.get_data(as_text=True)))(cl.get(p))            # noqa: E731
post = lambda j: cl.post("/finance/lab/masters/api", json=j).get_json()                      # noqa: E731
tx = lambda x: re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<(script|style)\b.*?</\1>", " ", x))).strip()   # noqa: E731
s0, r0 = get("/finance/lab/rates")
if OUT:
    open(OUT + "/short.html", "w", encoding="utf-8").write(r0)
top = r0.split("Correct any rate")[0]
al = re.findall(r"data-k='([^']*)'", r0)
t0 = tx(top)
left = [x for x in m["rows"] + m["profs"] if x["state"] == "waiting"]
check("S1", s0 == 200 and "%d tests left" % len(left) in t0 and t0.index("THYROID PROFILE") < t0.index("One price known") < t0.index("ESR (WGN)") and "₹500 ✓ ₹750 ✓" in t0 and
      "Labmate ₹850 · Outsource list ₹1,450" in t0 and len(al) == len(m["rows"] + m["profs"]) and any("thyroidprofile" in x and "g06s02t10" in x for x in al) and
      "Nothing left" not in t0 and len(re.findall(r"<a ", r0)) == 2, (s0, t0[:600], len(al), re.findall(r"<a [^>]*>", r0)))
a = [post({"a": "rate", "key": "lm:G06S02T10", "src": "card"}), post({"a": "rate", "key": "lm:G08S01T34", "value": "1,450"})]
t1 = tx(get("/finance/lab/rates")[1].split("Correct any rate")[0])
for r in left:
    if r["code5"] not in ("G06S02T10", "G08S01T34"):
        a.append(post({"a": "rate", "key": r["key"], "value": "210" if r["code5"] == "G01S01T12" else "350"}))
r2 = get("/finance/lab/rates")[1]
c = P.con_ro(); e2 = dict((x["code"], x["rate"]) for x in P.estimate_rates(c)); m2 = P.model5(c); c.close()
check("S2", all(x and x.get("ok") for x in a) and "%d tests left" % (len(left) - 2) in t1 and "THYROID" not in t1 and "Nothing left" in tx(r2) and "have their rate" in tx(r2) and
      e2.get("G06S02T10") == 750 and e2.get("G08S01T34") == 1450 and e2.get("G01S01T12") == 210 and "You set it" in r2 and "₹210" in r2, (a, t1[:300], tx(r2)[:300], e2))
codes = [x["code5"] for x in m["rows"] + m["profs"]]
check("S3", "G01S05T06" not in codes and "G08S01T92" not in codes and "G08S02T35" in codes and "G01S05T06" not in e2 and "G08S01T92" not in e2 and "HPV" not in t0 and
      "Immature" not in r0 and m["tiles"]["left"] == len(left) == 4 and sorted(x["code5"] for x in m["b3"]) == ["G01S01T12", "G02S01T61"], (codes, m["tiles"], [x["code5"] for x in left]))
fa.current_user = lambda: {"user": "shivani"}
s4 = get("/finance/lab/rates")
check("S4", s4[0] == 403 and "THYROID" not in s4[1], s4[0])
shutil.rmtree(TMP, ignore_errors=True)
print("WALK %d/%d" % (sum(RES), len(RES)))

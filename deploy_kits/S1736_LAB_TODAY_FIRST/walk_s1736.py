#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1736.py <new> <live> [--one] [--html <dir>] -- S1736_LAB_TODAY_FIRST (NK Pathology, session 827, 30-Dec-2026). Made-up data only: a lab.db in
Labmate's own shape (lab_reader.py's SCHEMA from <live>), the real lab pages mounted by the real lab_door.py, <new> then <live>, every Save by the route.
Six patients yesterday, eight today. Without --one: the walk on <new>, the CONTROL (the live files, must go red), the MUTANTS (each red), 'WALK n/m' last.
--html <dir>: the pages written out for a look in a browser."""
import datetime as dt
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

MUT = (
    ("lab_journey_web.py", '%s</div></section>%s%s</div>%s%s" % (\n                         preview_note(u), strip, card, ttl, " bhara" if any(request.args.get(x) for x in FILLED) else "", rows, carry, other,',
     '%s</div></section>%s%s</div>%s%s" % (\n                         preview_note(u), strip, card + carry, ttl, " bhara" if any(request.args.get(x) for x in FILLED) else "", rows, "", other,'),
    ("lab_journey_web.py", "                         AAJ_CSS, script))", "                         '', script))"),
    ("lab_journey_web.py", '" bhara" if any(request.args.get(x) for x in FILLED) else ""', '""'),
    ("lab_journey_web.py", 'here = sorted((d for d in day if _here(d)), key=lambda d: -(', 'here = sorted((d for d in day if _here(d)), key=lambda d: ('),
    ("lab_bhawna_pages.py", 'for d in sorted(its, key=lambda d: -(', 'for d in sorted(its, key=lambda d: ('),
    ("lab_bhawna_pages.py", 'return (0 if red else 1, -(', 'return (0 if red else 1, ('),
    ("lab_bhawna_pages.py", 'return (0 if red else 1, -(', 'return (1, -('),
    ("lab_journey_web.py", '    its.sort(key=lambda d: -(J.as_int(d["lab_no"]) or 0))\n    return its', '    return its'),
)


def runs():
    new, live = [os.path.abspath(x) for x in sys.argv[1:3]]
    top = tempfile.mkdtemp(prefix="w1736m_")
    say = lambda d: subprocess.run([sys.executable, "-W", "ignore", "-B", os.path.abspath(__file__), d, live, "--one"], stdout=subprocess.PIPE,      # noqa: E731
                                   stderr=subprocess.STDOUT).stdout.decode("utf-8", "replace")
    last = lambda t: ([z for z in t.splitlines() if z.startswith("ONE ")] or ["ONE none"])[-1][4:]      # noqa: E731
    red = lambda z: "/" in z and z.split("/")[0] != z.split("/")[1]      # noqa: E731
    dirs = [new, live]
    for i, (fn, a, b) in enumerate(MUT):
        with open(os.path.join(new, fn), encoding="utf-8", newline="") as fh:
            s = fh.read()
        if s.count(a) != 1:
            print("MUTANT %d not found (%d)" % (i, s.count(a)))
            continue
        d = os.path.join(top, "m%d" % i)
        os.makedirs(d)
        for f2 in ("lab_journey_web.py", "lab_bhawna_pages.py"):
            shutil.copy(os.path.join(new, f2), d)
        with open(os.path.join(d, fn), "w", encoding="utf-8", newline="") as fh:
            fh.write(s.replace(a, b))
        dirs.append(d)
    with ThreadPoolExecutor(2) as ex:
        outs = list(ex.map(say, dirs))
    print(outs[0])
    for d, o in zip(dirs[2:], outs[2:]):
        if not red(last(o)):
            print("MUTANT %s is %s" % (os.path.basename(d), last(o)))
    shutil.rmtree(top, ignore_errors=True)
    print("CONTROL %s %s" % ("red" if red(last(outs[1])) else "GREEN (proves nothing)", last(outs[1])))
    print("MUTANTS %d/%d red" % (sum(1 for o in outs[2:] if red(last(o))), len(MUT)))
    print("WALK %s" % last(outs[0]))


if "--one" not in sys.argv:
    runs()
    raise SystemExit(0)

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
TO, LIVE = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
TMP = tempfile.mkdtemp(prefix="w1736_")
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
    print("%s %-4s %s" % ("GREEN" if ok else "RED  ", name, "" if ok else str(why)[:600]))


IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
D0 = dt.datetime.now(IST).date()
FIX = dt.datetime(D0.year, D0.month, D0.day, 16, 0, tzinfo=IST)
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
from flask import Flask                                                    # noqa: E402

import lab_bhawna_pages as BP                                              # noqa: E402
import lab_door                                                            # noqa: E402
import lab_journey as J                                                    # noqa: E402
import lab_journey_web as W                                                # noqa: E402
import lab_staff as LS                                                     # noqa: E402

J.now = lambda: FIX
LS.now = lambda: FIX
BP.live = lambda: True                                                      # her pages are on, as on the server
app = Flask("w1736")
lab_door.init(app, lambda: f)
cl = app.test_client()
P = "/finance/lab/r"


def get(u, p):
    WHO["user"] = u
    r = cl.get(p)
    return r.status_code, r.get_data(as_text=True)


def post(u, body):
    WHO["user"] = u
    r = cl.post("/finance/lab/j/api", data=json.dumps(body), content_type="application/json")
    return r.status_code, (r.get_json(silent=True) or {})


get("shivani", P)
c = sqlite3.connect(os.environ["LAB_DB"])
c.execute("INSERT INTO lab_book (first_no, last_no, family, since, who, at) VALUES (8401, 8500, 'Lab counter', ?, 'shivani', ?)", (iso(2), iso(2) + " 10:00:00"))
c.commit()
c.close()
SAVED = []


def put(day, lab, slip):
    j = post("shivani", {"a": "save", "kind": "lab", "day": day, "lab": str(lab), "slip": str(slip), "cash": "100", "confirm": 1})[1]
    SAVED.append(bool(j.get("ok")) or j)


for n in range(1, 7):
    put(iso(1), n, 8400 + n)
for n in range(1, 9):
    put(T, n, 8410 + n)
SAVED.append(bool(post("shivani", {"a": "save", "kind": "dth_ipd", "day": T, "lab": "9", "ipd": "71", "confirm": 1})[1].get("ok")))
TOD, YES = [str(8410 + n) for n in range(8, 0, -1)], [str(8400 + n) for n in range(6, 0, -1)]      # the latest first
slips = lambda h: re.findall(r"Slip (84\d\d)", h)                           # noqa: E731


def body(h):
    return h[h.index("<div class='bd'>"):]


def good(h, day, older):
    """the day's slips in this order, all of them inside the day's own section, before the first older one"""
    b = body(h)
    i = b.find("class='aaj")
    sec = b[i:b.find("</section>", i)]
    pi = b.find("id='pichhle'")
    return (i > 0 and slips(sec) == day and "<section><h2>" in b and (not older or pi > i + len(sec)) and "order:-1" in h and "grid-column:2" in h
            and slips(b[:i]) == [] and h.count("class='aaj") == 1), (i, pi, slips(sec), slips(b)[:20])


def l01():
    return all(x is True for x in SAVED), SAVED


def each(u):
    def go():
        s, h = get(u, P)
        ok, why = good(h, TOD, True)
        return s == 200 and ok and set(slips(h[h.index("id='pichhle'"):])) == set(YES), (s, why)
    return go


def cards(h):
    return [int(x) for x in re.findall(r"<a class='cp s-[^>]*><span class='cpa'><b>(\\d+) · ", h)]


def l06():                                                                 # Dr Bhawna's own page of the day: the latest first, whatever its stage; an urgent one above
    s, h = get("bhawna", BP.BASE)
    old = BP.day_items
    osr, BP.stage = BP.stage, lambda d, p: "given" if J.as_int(d["lab_no"]) in (5, 8) else "rec" if J.as_int(d["lab_no"]) == 3 else "lab"
    oso, BP.since_of = BP.since_of, lambda d, st: T + " 12:00:00"
    try:
        h2 = get("bhawna", BP.BASE)[1]
        q = sqlite3.connect(os.environ["LAB_DB"])
        q.execute("UPDATE lab_sample SET urgent=1 WHERE lab_no='4' AND day=?", (T,))
        q.commit()
        h3 = get("bhawna", BP.BASE)[1]
        q.execute("UPDATE lab_sample SET urgent=0 WHERE lab_no='4' AND day=?", (T,))
        q.commit()
        q.close()
    finally:
        BP.stage, BP.since_of, BP.day_items = osr, oso, old
    want = list(range(9, 0, -1))
    return s == 200 and cards(h) == want and cards(h2) == want and cards(h3) == [4, 9, 8, 7, 6, 5, 3, 2, 1], (s, cards(h), cards(h2), cards(h3))


def l10():                                                                 # yesterday's page: yesterday's on top, the latest first
    s, h = get("shivani", P + "?din=kal")
    ok, why = good(h, YES, False)
    return s == 200 and ok, (s, why)


def l11():                                                                 # the DTH tab: its own entry in the day's section, the form its own
    s, h = get("shivani", P + "?k=dth")
    i = h.index("class='aaj")
    return s == 200 and "IPD 71" in h[i:h.index("</section>", i)] and "a:'save',kind:'dth_opd'" in h, s


def l12():                                                                 # opened filled for one patient: the form stays on top on a phone
    a = {k: "class='aaj bhara'" in get("shivani", "%s?%s=1" % (P, k))[1] for k in ("pe", "bk", "pl", "held")}
    return all(a.values()) and "class='aaj'" in get("shivani", P)[1], a


def l13():                                                                 # the form and what the other kits hang on it still stand
    h = get("shivani", P)[1]
    w = {k: h.count(k) for k in ("<section><div class='cd'>", "id='slip'", "{a:'save',kind:'lab'", "/*s1679*/", "/*s1685*/", "href='#pichhle'", "id='pichhle'")}
    return all(n == 1 for n in w.values()) and "value='8419'" in h, w


def l14():                                                                 # a Save, and the new patient is the first
    put(T, 10, 8419)
    return SAVED[-1] is True and good(get("alisha", P)[1], ["8419"] + TOD, True)[0], SAVED[-1]


def l15():                                                                 # Reports: the day's own, the latest first; the older below
    old, W._here = W._here, lambda d: d["day"] == T
    try:
        s, h = get("shivani", P + "/reports")
    finally:
        W._here = old
    i, k = h.index("आज की · मरीज़"), h.index("id='purani'")
    return s == 200 and i < k and slips(h[i:k]) == TOD, (s, i, k, slips(h[i:k]))


def l16():                                                                 # Dr Bhawna's 'At reception': today's, the latest first, then the earlier days
    old, BP.stage = BP.stage, lambda d, p: "rec"
    osi, BP.since_of = BP.since_of, lambda d, s: T + " 12:00:00"
    try:
        s, h = get("bhawna", BP.RECEPTION)
    finally:
        BP.stage, BP.since_of = old, osi
    i, k = h.index("Today · "), h.index("Earlier days · ")
    return s == 200 and cards(h[i:k]) == list(range(9, 0, -1)), (s, cards(h[i:k]))


def l17():                                                                 # who may see it is as before
    a = {u: get(u, P)[1] for u in ("sandeep", "")}
    return all("class='aaj" not in h and not slips(h) for h in a.values()), {u: len(h) for u, h in a.items()}


safe("L01", l01)
safe("L06", l06)
for i, u in enumerate(("shivani", "alisha", "shavez", "manoj")):
    safe("L%02d" % (i + 2), each(u))
if "--html" in sys.argv:
    out = sys.argv[sys.argv.index("--html") + 1]
    os.makedirs(out, exist_ok=True)
    for nm, u, p in (("r", "shivani", P), ("kal", "shivani", P + "?din=kal"), ("dth", "shivani", P + "?k=dth"), ("owner", "manoj", P), ("bhawna", "bhawna", BP.BASE), ("pe", "shivani", P + "?pe=1")):
        with open(os.path.join(out, nm + ".html"), "w", encoding="utf-8") as fh:
            fh.write(get(u, p)[1])
for nm, fn in (("L10", l10), ("L11", l11), ("L12", l12), ("L13", l13), ("L15", l15), ("L16", l16), ("L14", l14), ("L17", l17)):
    safe(nm, fn)
print("ONE %d/%d" % (sum(RES), len(RES)))

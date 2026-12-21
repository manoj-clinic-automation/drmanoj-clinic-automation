#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1530.py <folder with the new lab_owner.py> <folder with the live lab_*.py and lab_reader.py> <home_frame.py>
S1530_LAB_STAFF_COUNTS (NK Pathology, session 750, 21-Dec-2026). His NK page (/finance/lab/me) through the real Flask mount (lab_door.init)
on MADE-UP databases built from lab_reader's own schema; every name and number made up. Each part in its own process.
  C1 the card: Sandeep and Surendra, today and 6 days before, morning-list taps . discharges, the 7-day total
  C2 only taps through the morning list ('staff'), only discharges not cancelled, only these days, only these logins
  C3 the setting: '-' hides the card, another login shows that login
  C4 the lab's database unreadable: the page still opens, the card says so
  C5 a staff login: the page stays closed, as before
  C6 everything else on the page: the same as the old file's
The old file is the control: it must go red on C1. Mutants of the new file must go red. Last lines: MUTANTS r/n red . WALK ok/n."""
import datetime as dt
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile

MUT = {"m1": ("WHERE via='staff' AND LOWER(who)", "WHERE LOWER(who)"),
       "m2": ("WHERE cancelled_at IS NULL AND\"", "WHERE 1=1 AND\""),
       "m3": ("ds = [(t - dt.timedelta(days=i)).isoformat() for i in range(days)]", "ds = [(t - dt.timedelta(days=i)).isoformat() for i in range(days + 3)]")}

if len(sys.argv) > 1 and sys.argv[1] == "--child":
    code, live, frame, tmp, part = sys.argv[2:7]
    os.environ.update(LAB_HOME=tmp, LAB_DB=os.path.join(tmp, "lab.db"), LAB_DTH_DB=os.path.join(tmp, "dth", "lab.db"), FIN_DB=os.path.join(tmp, "finance.db"),
                      LAB_KEYS=os.path.join(tmp, "none"), LAB_PUSH_STUB=os.path.join(tmp, "p.jsonl"), LAB_DELTA_SPAWN="0", LAB_STAFF_FRESH="0", LAB_CRIT_EVERY="0",
                      HOME_FRAME=frame, LAB_MASTERS_SRC=os.path.join(os.path.dirname(os.path.abspath(__file__)), "made", "masters_sources.json"),
                      TILE_GRANTS_FILE=os.path.join(tmp, "grants.json"), LAB_BEAT=os.path.join(tmp, "beat.json"))
    sys.path[:0] = [code, live]
    f = sqlite3.connect(os.environ["FIN_DB"], check_same_thread=False)
    who = {"user": "manoj"}
    fa = type(sys)("finance_app")
    fa.current_user = lambda: {"user": who["user"]} if who["user"] else {}
    sys.modules["finance_app"] = fa
    from flask import Flask                                                # noqa: E402
    import lab_door                                                        # noqa: E402
    import lab_owner                                                       # noqa: E402
    assert os.path.dirname(os.path.abspath(lab_owner.__file__)) == os.path.abspath(code), lab_owner.__file__
    app = Flask("w1530")
    lab_door.init(app, lambda: f)
    cl = app.test_client()
    out = {}
    if part == "staff":
        who["user"] = "sandeep"
    if part == "nodb":
        os.rename(os.environ["LAB_DB"], os.environ["LAB_DB"] + ".away")
    r = cl.get("/finance/lab/me")
    out["status"] = r.status_code
    out["html"] = r.get_data(as_text=True)
    print("PAGE " + json.dumps(out))
    sys.exit(0)

NEW, LIVE, FRAME = [os.path.abspath(x) for x in sys.argv[1:4]]
ME = os.path.abspath(__file__)
TMP = tempfile.mkdtemp(prefix="w1530_")
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
D0 = dt.datetime.now(IST).date()
iso = lambda k: (D0 - dt.timedelta(days=k)).isoformat()                    # noqa: E731
with open(os.path.join(LIVE, "lab_reader.py"), encoding="utf-8") as fh:
    SCHEMA = re.search(r'SCHEMA = """(.*?)"""', fh.read(), re.S).group(1)
sys.path[:0] = [LIVE]
import lab_staff as LS0                                                    # noqa: E402 -- its own SCHEMA (lab_answer, lab_discharge)


def base(setting=None):
    d = tempfile.mkdtemp(dir=TMP)
    os.makedirs(os.path.join(d, "dth"))
    for p in (os.path.join(d, "lab.db"), os.path.join(d, "dth", "lab.db")):
        x = sqlite3.connect(p)
        x.executescript(SCHEMA)
        for col in ("req_no", "clinic_id"):
            if col not in [r[1] for r in x.execute("PRAGMA table_info(bills)")]:
                x.execute("ALTER TABLE bills ADD COLUMN %s TEXT" % col)
        x.executescript("CREATE TABLE IF NOT EXISTS lm_master (tbl TEXT NOT NULL, i INTEGER NOT NULL, row TEXT, PRIMARY KEY (tbl, i));"
                        "CREATE TABLE IF NOT EXISTS lm_master_meta (k TEXT PRIMARY KEY, v TEXT);")
        for s in LS0.SCHEMA:
            x.execute(s)
        x.commit(); x.close()
    L = sqlite3.connect(os.path.join(d, "lab.db"))
    A = lambda w, k, via="staff", hm="10:00": L.execute("INSERT INTO lab_answer (kind, key, field, value, who, at, via) VALUES ('bill','labpc|1','x','1',?,?,?)",  # noqa: E731
                                                       (w, "%s %s:00" % (iso(k), hm), via))
    Dc = lambda w, k, n, cancelled=None: L.execute("INSERT INTO lab_discharge (ipd, fy, stamp_fy, stamp_no, who, at, cancelled_at) VALUES (?,?,?,?,?,?,?)",  # noqa: E731
                                                  (str(900 + n), "2026-27", "2026-27", n, w, "%s 11:00:00" % iso(k), cancelled))
    for _ in range(3):
        A("sandeep", 0)
    A("sandeep", 0, via="fix")                                             # not a morning-list tap
    A("sandeep", 2); A("SANDEEP", 2)                                       # the same login, any case
    A("sandeep", 8)                                                        # before the 7 days
    A("ranjit", 0); A("ranjit", 0)                                         # not watched
    A("surendra", 6)
    Dc("sandeep", 0, 1); Dc("sandeep", 0, 2, cancelled=iso(0) + " 12:00:00"); Dc("surendra", 1, 3); Dc("surendra", 7, 4)
    L.commit(); L.close()
    f = sqlite3.connect(os.path.join(d, "finance.db"))
    f.execute("CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT, note TEXT)")
    rows = [("darpan.owners", "manoj"), ("lab.staff.on", "1"), ("lab.staff.logins", "ranjit,sukhveer,sandeep,surendra"), ("lab.journey.on", "1"),
            ("lab.collect.on", "1"), ("lab.journey.since", iso(25)), ("lab.desk.logins", "bhawna"), ("lab.reception.logins", "shivani,alisha,shavez")]
    if setting is not None:
        rows.append(("lab.watch.logins", setting))
    f.executemany("INSERT INTO setting VALUES (?,?,NULL)", rows)
    f.commit(); f.close()
    return d


def page(code, part="me", setting=None):
    d = base(setting)
    p = subprocess.run([sys.executable, "-B", "-W", "ignore", ME, "--child", code, LIVE, FRAME, d, part], capture_output=True, text=True, timeout=180,
                       env=dict(os.environ, TZ="Asia/Kolkata"))
    line = [x for x in p.stdout.splitlines() if x.startswith("PAGE ")]
    if p.returncode or not line:
        raise RuntimeError((p.stderr or p.stdout)[-700:])
    return json.loads(line[-1][5:])


def card(h):
    m = re.search(r"<div class=cd id=watch>.*?</div></div>", h, re.S)
    return m.group(0) if m else ""


def cells(h):
    c = card(h)
    rows = re.findall(r"<tr[^>]*>(.*?)</tr>", c, re.S)
    return [[re.sub("<[^>]+>", "", x) for x in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", r, re.S)] for r in rows]


def walk(code):
    res = []

    def ok(name, cond, why=""):
        res.append(bool(cond)); print("%s %-4s %s" % ("GREEN" if cond else "RED  ", name, "" if cond else str(why)[:600]))
    try:
        p = page(code)
        t = cells(p["html"])
        want = [["Day", "Sandeep", "Surendra"], ["Today", "3 · 1", "–"]]
        ok("C1a", p["status"] == 200 and t[:2] == want, (p["status"], t[:2]))
        ok("C1b", len(t) == 9 and t[-1] == ["7 days", "5 · 1", "1 · 1"], t[-1:] + [len(t)])
        ok("C2", t[3][1] == "2 · –".replace(" · –", " · 0") and t[2][2] == "0 · 1" and t[7][2] == "1 · 0", t[1:8])
        ok("C2b", "Ranjit" not in card(p["html"]), "ranjit shown")
        p2 = page(code, setting="-")
        ok("C3a", p2["status"] == 200 and not card(p2["html"]), "card still there")
        p3 = page(code, setting="ranjit")
        t3 = cells(p3["html"])
        ok("C3b", t3[:2] == [["Day", "Ranjit"], ["Today", "2 · 0"]], t3[:2])
        p4 = page(code, part="nodb")
        ok("C4", p4["status"] == 200 and "Could not be read just now." in card(p4["html"]), (p4["status"], card(p4["html"])[:200]))
        p5 = page(code, part="staff")
        ok("C5", p5["status"] != 200 or "id=watch" not in p5["html"], p5["status"])
        o = page(OLDC)
        ok("C6", re.sub(r"<div class=cd id=watch>.*?</div></div>", "", p["html"], flags=re.S) == o["html"], "the rest of the page differs")
    except Exception as ex:                                                # noqa: BLE001
        ok("RUN", False, "%s: %s" % (type(ex).__name__, ex))
    return res


OLDC = os.path.join(TMP, "oldc"); os.makedirs(OLDC); shutil.copy(os.path.join(LIVE, "lab_owner.py"), OLDC)
NEWC = os.path.join(TMP, "newc"); os.makedirs(NEWC); shutil.copy(os.path.join(NEW, "lab_owner.py"), NEWC)
R = walk(NEWC)
print("-- control: the old file")
C = walk(OLDC)
red = 0
src = open(os.path.join(NEW, "lab_owner.py"), encoding="utf-8").read()
for k, (a, b) in MUT.items():
    if src.count(a) != 1:
        print("MUTANT %s not found" % k); continue
    mdir = os.path.join(TMP, k); os.makedirs(mdir)
    open(os.path.join(mdir, "lab_owner.py"), "w", encoding="utf-8").write(src.replace(a, b))
    print("-- mutant %s" % k)
    red += 0 if all(walk(mdir)) else 1
shutil.rmtree(TMP, ignore_errors=True)
print("CONTROL %s" % ("red" if not all(C) else "GREEN (proves nothing)"))
print("MUTANTS %d/%d red" % (red, len(MUT)))
print("WALK %d/%d" % (sum(R), len(R)))

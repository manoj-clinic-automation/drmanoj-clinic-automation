"""walk_s1145.py -- S1145_MORNING_ENTRIES walk (S641). Run in the device VM only, on a COPY of the database (D656).
usage: python3 walk_s1145.py <finance dir to test> <finance.db copy> [--control]
--control: the finance dir is the bundle's own (no S1145 block, no morning_entry.py) -- the mount checks must go red."""
import datetime as dt
import json
import os
import shutil
import sqlite3
import sys
import tempfile

FIN, DBSRC = sys.argv[1], sys.argv[2]
CONTROL = "--control" in sys.argv
WORK = tempfile.mkdtemp(prefix="w1145_")
DB = os.path.join(WORK, "finance.db")
_src = sqlite3.connect("file:%s?mode=ro" % DBSRC, uri=True)          # the backup API: never a torn copy of a live file
_dst = sqlite3.connect(DB)
_src.backup(_dst)
_dst.close()
_src.close()
ADB = os.path.join(WORK, "assets.db")
os.environ["ASSETS_DB"] = ADB
os.environ["FINANCE_ATTENDANCE_DB"] = os.path.join(WORK, "no_att.db")
sys.path.insert(0, FIN)

NOW = dt.datetime.now().replace(microsecond=0)
TODAY = NOW.date()
P = lambda d: (TODAY - dt.timedelta(days=d)).isoformat()                    # noqa: E731


def prevcard(d):
    x = d - dt.timedelta(days=1)
    while x.weekday() == 6:
        x -= dt.timedelta(days=1)
    return x


PREV = prevcard(TODAY)

# ---------------------------------------------------------------- a made-up assets.db in the Scan App's own shapes
a = sqlite3.connect(ADB)
a.executescript("""
CREATE TABLE settings(key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE assets(id INTEGER PRIMARY KEY, name TEXT, created_at TEXT);
CREATE TABLE rm_vehicle(id INTEGER PRIMARY KEY, vkey TEXT NOT NULL UNIQUE, name TEXT NOT NULL, active INTEGER NOT NULL DEFAULT 1, km_source TEXT);
CREATE TABLE rm_vreading(id INTEGER PRIMARY KEY, vehicle_id INTEGER NOT NULL, day TEXT NOT NULL, meter REAL, km REAL, source TEXT NOT NULL,
  by_whom TEXT, by_role TEXT, at TEXT, voided_at TEXT NOT NULL DEFAULT '', voided_by TEXT NOT NULL DEFAULT '');
CREATE TABLE rm_vfuel(id INTEGER PRIMARY KEY, vehicle_id INTEGER NOT NULL, day TEXT NOT NULL, rupees REAL NOT NULL, litres REAL, odometer REAL,
  slip_file TEXT NOT NULL DEFAULT '', by_whom TEXT, by_role TEXT, at TEXT, voided_at TEXT NOT NULL DEFAULT '', voided_by TEXT NOT NULL DEFAULT '');
CREATE TABLE rm_fuel(id INTEGER PRIMARY KEY, asset_id INTEGER NOT NULL, asset_created_at TEXT NOT NULL DEFAULT '', day TEXT NOT NULL, litres REAL NOT NULL,
  rupees REAL NOT NULL, tank_before INTEGER, tank_after INTEGER, source TEXT NOT NULL DEFAULT '', slip_file TEXT NOT NULL DEFAULT '', by_whom TEXT,
  by_role TEXT, at TEXT, voided_at TEXT NOT NULL DEFAULT '', voided_by TEXT NOT NULL DEFAULT '');
CREATE TABLE rm_job(id INTEGER PRIMARY KEY, title TEXT NOT NULL DEFAULT '', made_by TEXT, made_at TEXT, voided_at TEXT NOT NULL DEFAULT '');
CREATE TABLE rm_job_paper(id INTEGER PRIMARY KEY, job_id INTEGER NOT NULL, bill_id INTEGER NOT NULL, added_by TEXT, added_at TEXT,
  voided_at TEXT NOT NULL DEFAULT '');
""")
a.execute("INSERT INTO assets VALUES (7, 'Genset Eicher', '2026-11-20 10:00:00')")
a.execute("INSERT INTO settings VALUES ('rm.genset_asset', '7')")
a.execute("INSERT INTO rm_vehicle (id, vkey, name, km_source) VALUES (1,'scooty','Scooty','tracker'),(2,'bike','Bike','meter'),(3,'vento','Vento','odometer')")
a.commit()
a.close()

RES = []


def check(cid, ok, what):
    RES.append((cid, bool(ok), what))
    print("%s %s  %s" % ("PASS" if ok else "FAIL", cid, what))


# ---------------------------------------------------------------- the app
from flask import Flask, jsonify, request, g                               # noqa: E402

app = Flask("walk1145")
_con = {}


def db():
    if "c" not in _con:
        c = sqlite3.connect(DB, check_same_thread=False)
        c.row_factory = sqlite3.Row
        _con["c"] = c
    return _con["c"]


def current_user():
    return {"user": request.headers.get("X-U", ""), "role": "staff"}


def require(*roles, unit="slips"):
    if request.headers.get("X-U") == "manoj":
        return {"user": "manoj"}, None
    return None, (jsonify(ok=False, error="not_permitted"), 403)


c = db()
c.execute("INSERT OR REPLACE INTO setting (key, value, note) VALUES ('morning.on','on','walk')")
c.execute("INSERT OR REPLACE INTO setting (key, value, note) VALUES ('morning.from',?, 'walk')", (PREV.isoformat(),))
c.commit()

import io, contextlib                                                      # noqa: E401,E402
err = io.StringIO()
with contextlib.redirect_stderr(err):
    import aaj_kaam                                                        # noqa: E402
    aaj_kaam.init(app, db, require, current_user)
mounted = "morning_entry mounted S1145" in err.getvalue()
check("W01", mounted, "mount printed 'morning_entry mounted S1145' (stderr: %s)" % err.getvalue().strip()[:120])
rules = {r.rule for r in app.url_map.iter_rules()}
check("W02", {"/finance/subah", "/finance/subah/api/answer", "/finance/subah/strip"} <= rules, "the S1145 addresses are mounted")
AAJ = {"/finance/aaj", "/finance/aaj/api/list", "/finance/aaj/api/line", "/finance/aaj/api/tick", "/finance/aaj/api/switch"}
check("W03", {r for r in rules if r.startswith("/finance/aaj")} == AAJ, "Aaj ka kaam's own five addresses, exactly as before")
cl = app.test_client()


def get(path, who):
    return cl.get(path, headers={"X-U": who})


def post(path, who, body):
    return cl.post(path, headers={"X-U": who}, json=body)


r = get("/finance/aaj", "shivani")
check("W04", r.status_code == 200, "staff's Aaj ka kaam page still opens (not a gate): %s" % r.status_code)

if not mounted:
    for cid in ("W05", "W06", "W07", "W08", "W09", "W10", "W11", "W12", "W13", "W14", "W15", "W16", "W17", "W18", "W19", "W20", "W21", "W22",
                "W33", "W34", "W35"):
        check(cid, False, "nothing to walk -- the card is not mounted")
    bad = [x for x in RES if not x[1]]
    print("RESULT %d/%d pass" % (len(RES) - len(bad), len(RES)))
    sys.exit(1 if bad else 0)

import morning_entry as ME                                                 # noqa: E402

monday = TODAY.weekday() == 0
r = get("/finance/subah", "shivani")
t = r.get_data(as_text=True)
keys_rec = [k for k in ("register", "film", "scooty", "bike", "xray", "blood", "genset") if "data-key='%s'" % k in t]
check("W05", r.status_code == 200 and "Subah ki entry" in t and len(keys_rec) == 7 and "data-key='repair'" not in t
      and "data-key='procroom'" not in t and (("data-key='docterz'" in t) != monday),
      "reception card: its 7 lines%s, not Shavez's (%s)" % (" (no Docterz on a Monday)" if monday else " + Docterz", keys_rec))
r = get("/finance/subah", "shavez")
t = r.get_data(as_text=True)
check("W06", all("data-key='%s'" % k in t for k in ("scooty", "bike", "repair", "procroom", "genset")) and "data-key='film'" not in t
      and "data-key='blood'" not in t, "Shavez's card: scooty, bike, repair, procedures, genset only")
check("W07", t.find("data-key='genset'") > t.find("data-key='procroom'") > 0, "genset is the LAST line")

day = TODAY.isoformat()
j = post("/finance/subah/api/answer", "shivani", {"day": day, "line": "scooty", "answer": "nahi"}).get_json()
t = get("/finance/subah", "shavez").get_data(as_text=True)
seg = t[t.find("data-key='scooty'") - 30: t.find("data-key='scooty'") + 400]
check("W08", j and j.get("ok") and "ln ok" in seg and "Kal kuch nahi hua" in seg and "Shivani" in seg,
      "a shared line answered by reception closes on Shavez's card too")
j = post("/finance/subah/api/answer", "shivani", {"day": day, "line": "blood", "answer": "nahi"})
check("W09", j.status_code == 400 and j.get_json().get("error") == "no_tap", "blood report takes no 'nahi' tap (refused)")
j = post("/finance/subah/api/answer", "shivani", {"day": day, "line": "repair", "answer": "nahi"})
check("W10", j.status_code == 400 and j.get_json().get("error") == "not_on_card", "a line not on the person's card is refused")
j = post("/finance/subah/api/answer", "shavez", {"day": day, "line": "all", "answer": "nahi"}).get_json()
con = sqlite3.connect(DB)
got = sorted(con.execute("SELECT line, answer FROM morning_answer WHERE day=?", (day,)).fetchall())
check("W11", j and j.get("ok") and got == [("bike", "nahi"), ("bike", "skip"), ("genset", "nahi"), ("repair", "nahi"), ("scooty", "nahi")],
      "Shavez's one wide tap: bike petrol + meter skip, genset, repair (scooty was already done): %s" % got)
j = post("/finance/subah/api/answer", "shavez", {"day": day, "line": "genset", "answer": "nahi"})
check("W12", j.status_code == 400 and j.get_json().get("error") == "already_done", "a done line takes no second tap")

# the real entries: a fresh database copy, entries in the made-up assets.db
con.execute("DELETE FROM morning_answer")
con.execute("DELETE FROM morning_mark")
con.commit()
a = sqlite3.connect(ADB)
pc = PREV.isoformat()
a.execute("INSERT INTO rm_vfuel (vehicle_id, day, rupees, by_whom, at) VALUES (1, ?, 200, 'shavez', ?)", (pc, pc + " 17:05:00"))   # after noon: kal
a.execute("INSERT INTO rm_vfuel (vehicle_id, day, rupees, by_whom, at) VALUES (2, ?, 150, 'shavez', ?)", (pc, pc + " 09:10:00"))   # before noon: the last card's
a.execute("INSERT INTO rm_vreading (vehicle_id, day, meter, source, by_whom, at) VALUES (2, ?, 18442, 'meter', 'shivani', ?)", (day, day + " 08:01:00"))
a.execute("INSERT INTO rm_fuel (asset_id, asset_created_at, day, litres, rupees, tank_before, tank_after, by_whom, at) "
          "VALUES (7, '2026-11-20 10:00:00', ?, 10, 940, 30, 80, 'shavez', ?)", (day, day + " 04:00:00"))
a.execute("INSERT INTO rm_job (id, title, made_by, made_at) VALUES (1, 'Genset service', 'shavez', ?)", ((TODAY - dt.timedelta(days=1)).isoformat() + " 18:00:00",))
a.execute("INSERT INTO rm_job_paper (job_id, bill_id, added_by, added_at) VALUES (1, 99, 'shavez', ?)", ((TODAY - dt.timedelta(days=1)).isoformat() + " 18:00:00",))
a.commit()
a.close()
t = get("/finance/subah", "shavez").get_data(as_text=True)


def seg_of(t, k):
    i = t.find("data-key='%s' data-day='%s'" % (k, day))
    return t[i - 30: t.find("</div></div>", i) + 12] if i >= 0 else ""


check("W13", "ln ok" in seg_of(t, "scooty") and "Rs 200" in seg_of(t, "scooty"), "scooty: a fill entered after noon on the last card day counts as kal")
sb = seg_of(t, "bike")
check("W14", "ln ok" not in sb and "petrol baaki" in sb and "18,442" in sb,
      "bike: a fill entered BEFORE noon on the last card day is that card's, not today's; today's meter read")
check("W15", "ln ok" in seg_of(t, "genset") and "10 L" in seg_of(t, "genset"), "genset: a diesel refill entered this morning counts")
check("W16", "ln ok" in seg_of(t, "repair") and "1 parchi" in seg_of(t, "repair"), "repair: an R&M paper joined in the window counts")
mk = sorted(r[0] for r in con.execute("SELECT line FROM morning_mark WHERE day=?", (day,)))
check("W17", {"genset", "repair", "scooty"} <= set(mk), "the first-seen-done marks are written (%s)" % mk)

# the owner
r = get("/finance/subah", "manoj").get_data(as_text=True)
check("W18", "Last 7 mornings" in r and "as=reception" in r, "owner: a choice of the two cards and his strip")
r = get("/finance/subah?as=reception", "manoj").get_data(as_text=True)
check("W19", "Subah ki entry" in r and "data-ans" not in r and "<script>" not in r and "your view" in r, "owner's view of a card: no taps, no script")
j = post("/finance/subah/api/answer", "manoj", {"day": day, "line": "scooty", "answer": "nahi"})
check("W20", j.status_code == 403, "the owner's login writes no staff tap")
r1, r2, r3 = get("/finance/subah/strip", "manoj"), get("/finance/subah/day/%s" % day, "manoj"), get("/finance/subah/strip", "shivani")
s1 = r1.get_data(as_text=True)
check("W21", r1.status_code == 200 and all(x in s1 for x in ("Docterz", "Film count", "Genset", "Procedure kit")) and r2.status_code == 200
      and "10 L Rs 940, tank 30% → 80%" in r2.get_data(as_text=True) and r3.status_code == 403,
      "his strip + one day in English (diesel litres, rupees, tank before -> after); staff refused the strip")
# switch off
c2 = sqlite3.connect(DB)
c2.execute("UPDATE setting SET value='off' WHERE key='morning.on'")
c2.commit()
t = get("/finance/subah", "shivani").get_data(as_text=True)
j = post("/finance/subah/api/answer", "shivani", {"day": day, "line": "genset", "answer": "nahi"})
check("W22", "abhi band" in t and j.status_code == 403, "switch off: the staff card says band, a tap is refused")
c2.execute("UPDATE setting SET value='on' WHERE key='morning.on'")
c2.commit()

# the logic, with a chosen clock
dbc = sqlite3.connect(DB)
dbc.row_factory = sqlite3.Row
mon = TODAY - dt.timedelta(days=TODAY.weekday())                              # this week's Monday
m = ME.Morning(DB, dbc, now=dt.datetime.combine(mon, dt.time(8, 0)), hol={})
w = m.days.window(mon)
check("W23", w == ((mon - dt.timedelta(days=2)).isoformat() + " 12:00:00", mon.isoformat() + " 12:00:00")
      and m.days.span(mon) == [(mon - dt.timedelta(days=2)).isoformat(), (mon - dt.timedelta(days=1)).isoformat()],
      "Monday's kal = Saturday noon to Monday noon (Saturday + Sunday)")
tue = mon + dt.timedelta(days=1)
check("W24", (not m.applies("docterz", mon.isoformat())) and m.applies("docterz", tue.isoformat()), "Docterz line: none on Monday, there on Tuesday")
m.close()
m = ME.Morning(DB, dbc, now=dt.datetime.combine(tue, dt.time(8, 0)), hol={tue.isoformat(): "walk holiday"})
cd = m.card("reception")
check("W25", not cd["open"] and "chhutti" in cd.get("why", ""), "no card on a clinic holiday")
m.close()
sun = mon + dt.timedelta(days=6)
m = ME.Morning(DB, dbc, now=dt.datetime.combine(sun, dt.time(9, 0)), hol={})
check("W26", not m.card("shavez")["open"], "no card on a Sunday")
m.close()
# carried line: the floor two card days back, nothing entered for the earlier one
dbc.execute("UPDATE setting SET value=? WHERE key='morning.from'", (prevcard(PREV).isoformat(),))
dbc.commit()
m = ME.Morning(DB, dbc, now=NOW, hol={})
cd = m.card("reception")
car = [s for s in cd["lines"] if s["carried"]]
check("W27", any(s["key"] == "genset" and s["day"] == PREV.isoformat() for s in car) and all(s["key"] in ME.CARRY for s in car)
      and any(s["key"] == "bike" and s["day"] == prevcard(PREV).isoformat() and s.get("meter") for s in car)
      and not any(s["key"] == "bike" and s["day"] == PREV.isoformat() for s in car),
      "a missed day's vehicle/genset line stays on the card with its date; a past day's bike asks petrol only (%s)" % [(s["key"], s["day"]) for s in car])
m.close()
j = post("/finance/subah/api/answer", "shivani", {"day": PREV.isoformat(), "line": "genset", "answer": "nahi"}).get_json()
cd = ME.Morning(DB, dbc, now=NOW, hol={}).card("reception")
check("W28", j and j.get("ok") and not any(s["key"] == "genset" and s["day"] == PREV.isoformat() for s in cd["lines"]),
      "the carried line closes with its own day's tap")
j = post("/finance/subah/api/answer", "shivani", {"day": prevcard(PREV).isoformat(), "line": "bike", "answer": "skip"})
check("W29", j.status_code == 400 and j.get_json().get("error") == "no_tap", "no meter skip on a past day (refused as no_tap)")
m = ME.Morning(DB, dbc, now=NOW, hol={})
st, at_ = m.cell("genset", PREV, {}, ME.marks(dbc, PREV.isoformat(), PREV.isoformat()))
m.close()
check("W29b", st == "late", "his strip: a carried line answered today shows 'late' for its day, not missed (%s)" % st)
# assets.db gone
os.rename(ADB, ADB + ".gone")
t = get("/finance/subah", "shavez").get_data(as_text=True)
sg = seg_of(t, "genset")
check("W30", "assets.db not readable" in sg and "ln ok" not in sg,
      "assets.db missing: the vehicle lines say so and turn green only on a tap")
os.rename(ADB + ".gone", ADB)
# a tap from a page of another site cannot write (a form post is not JSON)
r = cl.post("/finance/subah/api/answer", headers={"X-U": "shivani"}, data={"day": day, "line": "genset", "answer": "nahi"})
check("W31", r.status_code == 400, "a form post (not JSON) writes nothing")
# the procedure door's read
j = post("/finance/subah/api/seen", "shavez", {"day": day, "line": "procroom", "open": 0}).get_json()
k = post("/finance/subah/api/seen", "shavez", {"day": day, "line": "procroom", "open": 2})
t = get("/finance/subah", "shavez").get_data(as_text=True)
check("W32", j and j.get("ok") and k.status_code == 400 and "ln ok" in seg_of(t, "procroom"), "procedures: green only when the Scan App's door said 0 open")

k1 = post("/finance/subah/api/seen", "shivani", {"day": day, "line": "procroom", "open": 0})
k2 = post("/finance/subah/api/seen", "manoj", {"day": day, "line": "procroom", "open": 0})
check("W33", k1.status_code == 403 and k2.status_code == 403, "the procedure mark: Shavez's card only (reception and the owner refused)")
r1, r2 = get("/finance/subah/day/%s" % day, "shavez"), get("/finance/subah/day/2026-13-45", "manoj")
check("W34", r1.status_code == 403 and r2.status_code == 404, "the day page: staff refused, a bad date 404 (not 500)")
# a duty line turns green on its real entry (the film count, both sizes, today)
c3 = sqlite3.connect(DB)
fl = ME.Morning(DB, dbc, now=NOW, hol={}).state("film", day, {})
if not fl["done"] and not fl.get("err"):
    c3.execute("INSERT INTO xf_count (save_id, day, size, remaining, saved_at, saved_by, void) VALUES (999901, ?, '8x10', 77, ?, 'shivani', 0)", (day, day + " 08:40:00"))
    c3.execute("INSERT INTO xf_count (save_id, day, size, remaining, saved_at, saved_by, void) VALUES (999901, ?, '11x14', 33, ?, 'shivani', 0)", (day, day + " 08:40:00"))
    c3.commit()
    t = get("/finance/subah", "shivani").get_data(as_text=True)
    sf = seg_of(t, "film")
    check("W35", "ln ok" in sf and "8×10 77" in sf and "11×14 33" in sf and "Shivani" in sf,
          "the film line turns green only from the saved count, with the counts, time and person")
else:
    check("W35", fl["done"], "the film line (already counted on this copy: %s)" % fl.get("words"))

bad = [x for x in RES if not x[1]]
print("RESULT %d/%d pass" % (len(RES) - len(bad), len(RES)))
shutil.rmtree(WORK, ignore_errors=True)
sys.exit(1 if bad else 0)

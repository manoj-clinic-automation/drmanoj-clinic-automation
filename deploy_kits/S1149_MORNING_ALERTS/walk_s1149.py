"""walk_s1149.py -- S1149_MORNING_ALERTS walk (S641). Device VM or the server's [3/6], on a COPY of the database (D656); pushes are
stubbed and counted. usage: python3 walk_s1149.py <finance dir with morning_entry.py (+ morning_push.py)> <finance.db copy>"""
import datetime as dt
import os
import shutil
import sqlite3
import sys
import tempfile

FIN, DBSRC = sys.argv[1], sys.argv[2]
WORK = tempfile.mkdtemp(prefix="w1149_")
os.environ["ASSETS_DB"] = os.path.join(WORK, "assets.db")
os.environ["FINANCE_ATTENDANCE_DB"] = os.path.join(WORK, "att.db")
_att = sqlite3.connect(os.environ["FINANCE_ATTENDANCE_DB"])
_att.execute("CREATE TABLE clinic_holiday (reg_date TEXT, note TEXT)")
_att.execute("CREATE TABLE festival_day (fest_date TEXT, name TEXT, clinic_closed INTEGER)")
_att.commit()
_att.close()
sys.path.insert(0, FIN)
RES = []


def check(cid, ok, what):
    RES.append((cid, bool(ok), what))
    print("%s %s  %s" % ("PASS" if ok else "FAIL", cid, what))


def finish():
    bad = [x for x in RES if not x[1]]
    print("RESULT %d/%d pass" % (len(RES) - len(bad), len(RES)))
    shutil.rmtree(WORK, ignore_errors=True)
    sys.exit(1 if bad else 0)


try:
    import morning_push as MP                                              # noqa: E402
    import morning_entry as ME                                             # noqa: E402
except Exception as ex:                                                     # noqa: BLE001
    for i in range(1, 26):
        check("B%02d" % i, False, "morning_push not importable: %s" % str(ex)[:80])
    finish()

a = sqlite3.connect(os.environ["ASSETS_DB"])
a.executescript("""
CREATE TABLE settings(key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE assets(id INTEGER PRIMARY KEY, name TEXT, created_at TEXT);
CREATE TABLE rm_vehicle(id INTEGER PRIMARY KEY, vkey TEXT NOT NULL UNIQUE, name TEXT NOT NULL, active INTEGER NOT NULL DEFAULT 1);
CREATE TABLE rm_vreading(id INTEGER PRIMARY KEY, vehicle_id INTEGER, day TEXT, meter REAL, km REAL, source TEXT, by_whom TEXT, by_role TEXT,
  at TEXT, voided_at TEXT NOT NULL DEFAULT '', voided_by TEXT NOT NULL DEFAULT '');
CREATE TABLE rm_vfuel(id INTEGER PRIMARY KEY, vehicle_id INTEGER, day TEXT, rupees REAL, litres REAL, odometer REAL, slip_file TEXT DEFAULT '',
  by_whom TEXT, by_role TEXT, at TEXT, voided_at TEXT NOT NULL DEFAULT '', voided_by TEXT NOT NULL DEFAULT '');
CREATE TABLE rm_fuel(id INTEGER PRIMARY KEY, asset_id INTEGER, asset_created_at TEXT DEFAULT '', day TEXT, litres REAL, rupees REAL,
  tank_before INTEGER, tank_after INTEGER, source TEXT DEFAULT '', slip_file TEXT DEFAULT '', by_whom TEXT, by_role TEXT, at TEXT,
  voided_at TEXT NOT NULL DEFAULT '', voided_by TEXT NOT NULL DEFAULT '');
CREATE TABLE rm_job(id INTEGER PRIMARY KEY, title TEXT DEFAULT '', made_by TEXT, made_at TEXT, voided_at TEXT NOT NULL DEFAULT '');
CREATE TABLE rm_job_paper(id INTEGER PRIMARY KEY, job_id INTEGER, bill_id INTEGER, added_by TEXT, added_at TEXT, voided_at TEXT NOT NULL DEFAULT '');
INSERT INTO assets VALUES (7, 'Genset', '2026-11-20 10:00:00');
INSERT INTO settings VALUES ('rm.genset_asset', '7');
INSERT INTO rm_vehicle (id, vkey, name) VALUES (1,'scooty','Scooty'),(2,'bike','Bike');
""")
a.commit()
a.close()

TODAY = dt.date.today()
while TODAY.weekday() == 6:                                                # a card day for the walk's clock
    TODAY -= dt.timedelta(days=1)
D = TODAY.isoformat()
SENT, OWNERS = [], []
PRES = {"Shivani": True, "Shavez": True}
DEAD = set()


class CC:
    @staticmethod
    def get_pusher(p):
        return "stub"

    @staticmethod
    def send(pusher, who, title, body, url, tag):
        SENT.append((tuple(who), title, body, tag))
        return (0, 1, 0) if who[0] in DEAD else (1, 0, 0)


MP.CC_MOD = CC
MP.PRESENT = lambda name: PRES.get(name, True)
MP.OWNER_PUSH = lambda who, t, b, u, tag: (OWNERS.append((t, b, u)) or (1, ""))


def fresh(frm=None):
    p = os.path.join(WORK, "f.db")
    if not os.path.exists(os.path.join(WORK, "base.db")):              # one consistent copy (the backup API), reused per scene
        src, dst = sqlite3.connect("file:%s?mode=ro" % DBSRC, uri=True), sqlite3.connect(os.path.join(WORK, "base.db"))
        src.backup(dst)
        dst.close()
        src.close()
    shutil.copy(os.path.join(WORK, "base.db"), p)
    MP.LIVE_DB = p
    c = sqlite3.connect(p)
    c.row_factory = sqlite3.Row
    # a scene of its own, whatever morning the walk runs on: no film count today, no marks or taps, the last card day's register in
    c.execute("DELETE FROM xf_count WHERE day=?", (D,))
    for t in ("morning_mark", "morning_answer", "morning_push"):
        try:
            c.execute("DELETE FROM %s" % t)
        except sqlite3.Error:
            pass
    pc = ME.Days(TODAY, {}).prev(TODAY).isoformat()
    if not c.execute("SELECT 1 FROM clinic_register_day WHERE business_date=?", (pc,)).fetchone():
        c.execute("INSERT INTO clinic_register_day (business_date, entered_by, entered_at) VALUES (?, 'shivani', ?)", (pc, D + " 08:20:00"))
    c.execute("INSERT OR REPLACE INTO setting (key, value, note) VALUES ('morning.on','on','walk')")
    c.execute("INSERT OR REPLACE INTO setting (key, value, note) VALUES ('morning.from',?,'walk')", (frm or D,))
    c.commit()
    del SENT[:]
    del OWNERS[:]
    return c


def at(hm, day=None):
    return dt.datetime.combine(day or TODAY, dt.time(int(hm[:2]), int(hm[3:])))


def rows(c):
    return {(r["line"], r["stage"]): (r["who"], r["result"]) for r in c.execute("SELECT * FROM morning_push WHERE day=?", (D,))}


c = fresh()
r = MP.sweep(c, now=at("08:50"))
check("B01", "pushed 0" in r and not SENT, "08:50: nothing is due yet, nothing sent (%s)" % r)
r = MP.sweep(c, now=at("09:35"))
pr = rows(c)
film = [s for s in SENT if "film" in s[1]]
both = [s for s in SENT if "Genset" in s[1]]
check("B02", film and film[0][0] == ("reception",) and ("film", 1) in pr, "09:35: the film count goes to reception")
check("B03", sorted(w for s in both for w in s[0]) == ["reception", "shavez"], "09:35: genset goes to both cards")
n0 = len(SENT)
MP.sweep(c, now=at("09:45"))
check("B04", len(SENT) == n0, "a stage is sent once")
MP.sweep(c, now=at("10:35"))
f2 = [s for s in SENT[n0:] if "film" in s[1]]
check("B05", f2 and f2[0][0] == ("shavez",) and ("film", 2) in rows(c), "10:35: the film count's second stage goes to Shavez")
mk = {r[0] for r in c.execute("SELECT line FROM morning_mark WHERE day=?", (D,))}
reg_done = any(s["key"] == "register" and s["done"] for s in [ME.Morning(MP.LIVE_DB, c, now=at("09:35")).state("register", D, {})])
pushed_reg = any("Register" in s[1] for s in SENT)
check("B06", reg_done and "register" in mk and not pushed_reg,
      "the sweep writes the marks; a done line is never pushed (register done: %s)" % reg_done)

c = fresh()
PRES["Shivani"] = False
MP.sweep(c, now=at("09:35"))
film = [s for s in SENT if "film" in s[1]]
check("B07", film and film[0][0] == ("shavez",) and "Shivani absent" in film[0][2], "Shivani absent: her lines go to Shavez, saying why")
c = fresh()
PRES["Shavez"] = False
MP.sweep(c, now=at("09:35"))
film = [s for s in SENT if "film" in s[1]]
check("B08", film and film[0][0] == ("alisha",) and len(OWNERS) == 1 and "Film count" in OWNERS[0][1],
      "both absent: Alisha and him")
PRES.update(Shivani=True, Shavez=True)

c = fresh()
DEAD.add("reception")
MP.sweep(c, now=at("09:35"))
fs = [s for s in SENT if "film" in s[1]]
check("B09", [s[0] for s in fs] == [("reception",), ("shavez",)] and "phone alert nahi" in fs[1][2],
      "a reception phone that took nothing: the stand-in at once")
DEAD.clear()
MP.sweep(c, now=at("11:35"))
ow = [o for o in OWNERS if o[0].startswith("Morning entries")]
check("B10", len(ow) == 1 and "Missing:" in ow[0][1] and "Film count" in ow[0][1] and "Reception's phone took no alert" in ow[0][1]
      and ow[0][2] == "/finance/subah/strip", "11:35: his message -- missing lines with the person, the dead phone named, a tap opens the strip")
MP.sweep(c, now=at("11:45"))
check("B11", len([o for o in OWNERS if o[0].startswith("Morning entries")]) == 1, "his message once a day")

c = fresh()
MP.sweep(c, now=at("10:35"))
pr = rows(c)
check("B12", ("film", 1) in pr and "passed" in pr[("film", 1)][1] and ("film", 2) in pr and not any(s[0] == ("reception",) and "film" in s[1] for s in SENT),
      "a sweep that first runs at 10:35 sends only the latest stage (no late first stage)")
c = fresh()
MP.sweep(c, now=at("13:05"))
check("B13", not SENT, "after 13:00 no staff push")
c = fresh()
ME.answer(c, D, ["scooty"], "nahi", "shivani", at("09:00"))
MP.sweep(c, now=at("09:35"))
check("B14", not any("Scooty" in s[1] for s in SENT) and any("Bike" in s[1] for s in SENT), "a line answered before its time is not pushed")
c = fresh()
MP.LIVE_DB = "/nonexistent/finance.db"
MP.sweep(c, now=at("09:35"))
check("B15", not SENT and any("not pushed" in v[1] for v in rows(c).values()), "not the live database: recorded, nothing sent")
c = fresh()
os.environ["MORNING_PUSH_ON"] = "0"
MP.sweep(c, now=at("09:35"))
check("B16", not SENT and any("off" in v[1] for v in rows(c).values()), "MORNING_PUSH_ON=0: nothing sent")
os.environ.pop("MORNING_PUSH_ON")
c = fresh()
c.execute("UPDATE setting SET value='off' WHERE key='morning.on'")
c.commit()
check("B17", MP.sweep(c, now=at("09:35")) == "off (morning.on)" and not SENT, "morning.on off: nothing at all")
# three card days running: the film line first in his message
prev = TODAY
for _ in range(2):
    prev -= dt.timedelta(days=1)
    while prev.weekday() == 6:
        prev -= dt.timedelta(days=1)
c = fresh(frm=prev.isoformat())
MP.sweep(c, now=at("11:35"))
ow = [o for o in OWNERS if o[0].startswith("Morning entries")]
check("B18", ow and ow[0][1].startswith("Missing: Film count") and "3rd day running" in ow[0][1].split(";")[0],
      "a line missed 3 card days running comes first, said so")
sun = TODAY + dt.timedelta(days=(6 - TODAY.weekday()))
c = fresh()
check("B19", MP.sweep(c, now=at("09:35", sun)) == "no card today" and not SENT, "Sunday: no card, nothing sent")
# a send that raises: the stage stays claimed, the next sweep sends nothing again, the other lines still go
c = fresh()


class Boom(CC):
    @staticmethod
    def send(pusher, who, title, body, url, tag):
        if "film" in title:
            raise RuntimeError("push road down")
        return CC.send(pusher, who, title, body, url, tag)


MP.CC_MOD = Boom
r = MP.sweep(c, now=at("09:35"))
n1 = len(SENT)
MP.CC_MOD = CC
MP.sweep(c, now=at("09:45"))
check("B20", ("film", 1) in rows(c) and "not tried" in rows(c)[("film", 1)][1] and any("Genset" in s[1] for s in SENT) and len(SENT) == n1,
      "a send that raises: recorded once, never sent again, the other lines unharmed (%s)" % r[-60:])
c = fresh()
MP.PRESENT = None
MP._PUNCH_FRESH.clear()
MP._PUNCH_FRESH[TODAY] = False
MP.sweep(c, now=at("09:35"))
film = [s for s in SENT if "film" in s[1]]
check("B21", film and film[0][0] == ("reception",) and not OWNERS, "no punch of the day yet: reception still gets its lines; him nothing")
MP.PRESENT = lambda name: PRES.get(name, True)
c = fresh()
DEAD.add("reception")
PRES["Shavez"] = False
MP.sweep(c, now=at("09:35"))
check("B22", not any(s[0] == ("shavez",) for s in SENT) and len(OWNERS) == 1,
      "dead reception phone, stand-in absent: no push to the absent; him ONE push for the whole sweep (%d)" % len(OWNERS))
DEAD.clear()
PRES["Shavez"] = True
c = fresh()
PRES.update(Shivani=False, Shavez=False)
MP.sweep(c, now=at("09:35"))
check("B23", len(OWNERS) == 1 and SENT and all(s[0] == ("alisha",) for s in SENT), "both absent: Alisha's lines, him ONE push for the sweep")
PRES.update(Shivani=True, Shavez=True)
c = fresh()
os.rename(os.environ["FINANCE_ATTENDANCE_DB"], os.environ["FINANCE_ATTENDANCE_DB"] + ".x")
r = MP.sweep(c, now=at("09:35"))
os.rename(os.environ["FINANCE_ATTENDANCE_DB"] + ".x", os.environ["FINANCE_ATTENDANCE_DB"])
check("B24", not SENT and "holiday list" in r, "holiday list unreadable: nothing pushed")
c = fresh()
c.execute("INSERT OR REPLACE INTO setting (key, value, note) VALUES ('morning.push','off','walk')")
c.commit()
MP.sweep(c, now=at("09:35"))
check("B25", not SENT, "the setting morning.push = off: nothing sent")
finish()

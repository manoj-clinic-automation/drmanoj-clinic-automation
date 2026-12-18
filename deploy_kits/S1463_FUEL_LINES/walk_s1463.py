"""walk_s1463.py <finance dir with the files to test> <finance.db> -- on a COPY of the database and a MADE-UP assets.db; nothing is sent."""
import datetime as dt
import os
import shutil
import sqlite3
import sys
import tempfile

SRC, DB0 = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
T = tempfile.mkdtemp(prefix="w1463.")
DB, ADB = os.path.join(T, "finance.db"), os.path.join(T, "assets.db")
a = sqlite3.connect("file:%s?mode=ro" % DB0, uri=True)
b = sqlite3.connect(DB)
a.backup(b)
a.close()
b.close()
os.environ.update(ASSETS_DB=ADB, FINANCE_DB=DB, FINANCE_ATTENDANCE_DB=os.path.join(T, "none.db"), MORNING_LIVE_DB=DB)
sys.path.insert(0, SRC)
P = F = 0


def chk(name, ok, why=""):
    global P, F
    P, F = P + bool(ok), F + (not ok)
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else "  -- %s" % str(why)[:260]))


def end():
    print("RESULT S1463 %d/%d" % (P, P + F))
    shutil.rmtree(T, ignore_errors=True)
    sys.exit(0 if not F else 1)


def hook(_t, v, tb):
    import traceback
    chk("the walk ran to its end", False, "%r %s" % (v, traceback.format_tb(tb)[-1]))
    end()


sys.excepthook = hook
A = sqlite3.connect(ADB)
A.executescript("""
CREATE TABLE settings(key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE assets(id INTEGER PRIMARY KEY, name TEXT, created_at TEXT);
CREATE TABLE rm_vehicle(id INTEGER PRIMARY KEY, vkey TEXT NOT NULL UNIQUE, name TEXT NOT NULL, active INTEGER NOT NULL DEFAULT 1, km_source TEXT);
CREATE TABLE rm_vreading(id INTEGER PRIMARY KEY, vehicle_id INTEGER, day TEXT, meter REAL, km REAL, source TEXT, by_whom TEXT, by_role TEXT, at TEXT, voided_at TEXT NOT NULL DEFAULT '', voided_by TEXT NOT NULL DEFAULT '');
CREATE TABLE rm_vfuel(id INTEGER PRIMARY KEY, vehicle_id INTEGER, day TEXT, rupees REAL, litres REAL, odometer REAL, slip_file TEXT NOT NULL DEFAULT '', by_whom TEXT, by_role TEXT, at TEXT, voided_at TEXT NOT NULL DEFAULT '', voided_by TEXT NOT NULL DEFAULT '');
CREATE TABLE rm_fuel(id INTEGER PRIMARY KEY, asset_id INTEGER, asset_created_at TEXT, day TEXT, litres REAL, rupees REAL, tank_before INTEGER, tank_after INTEGER, source TEXT NOT NULL DEFAULT '', slip_file TEXT NOT NULL DEFAULT '', by_whom TEXT, by_role TEXT, at TEXT, voided_at TEXT NOT NULL DEFAULT '', voided_by TEXT NOT NULL DEFAULT '');
CREATE TABLE rm_job(id INTEGER PRIMARY KEY, title TEXT NOT NULL DEFAULT '', made_by TEXT, made_at TEXT, voided_at TEXT NOT NULL DEFAULT '');
CREATE TABLE rm_job_paper(id INTEGER PRIMARY KEY, job_id INTEGER, bill_id INTEGER, added_by TEXT, added_at TEXT, voided_at TEXT NOT NULL DEFAULT '');
CREATE TABLE sj_diesel(id INTEGER PRIMARY KEY, day TEXT NOT NULL, pct INTEGER NOT NULL, by_whom TEXT, at TEXT, voided_at TEXT NOT NULL DEFAULT '', voided_by TEXT NOT NULL DEFAULT '');
INSERT INTO assets VALUES (7,'Genset','2026-11-20 10:00:00');
INSERT INTO settings VALUES ('rm.genset_asset','7');
INSERT INTO rm_vehicle(id,vkey,name,km_source) VALUES (1,'scooty','Scooty','tracker'),(2,'bike','Bike','meter');
""")
A.commit()
con = sqlite3.connect(DB)
con.row_factory = sqlite3.Row
MON = dt.date(2031, 3, 3)                                       # a Monday far from any real row
D = lambda n: (MON + dt.timedelta(days=n)).isoformat()          # noqa: E731 -- D(0) Monday ... D(5) Saturday


def sett(k, v):
    con.execute("DELETE FROM setting WHERE key=?", (k,))
    if v is not None:
        con.execute("INSERT INTO setting(key, value, note) VALUES (?,?,'walk')", (k, v))
    con.commit()


sett("morning.on", "on")
sett("morning.push", None)
sett("morning.from", D(0))
sett("morning.fuel_today", None)
import morning_entry as ME                                       # noqa: E402
import morning_push as MP                                        # noqa: E402

DUTY = lambda self, ln: (True, 0, None, ln["door"], None)        # noqa: E731 -- the other lines are not this walk's
ME.Morning.duty = DUTY


def M(n, hm="10:00"):
    return ME.Morning(DB, con, now=dt.datetime.fromisoformat("%sT%s:00" % (D(n), hm)), hol={})


def line(n, key, who="reception", hm="10:00", day=None):
    m = M(n, hm)
    try:
        return next((s for s in m.card(who)["lines"] if s["key"] == key and s["day"] == (day or D(n))), None)
    finally:
        m.close()


def page(n, who="reception", hm="10:00"):
    m = M(n, hm)
    try:
        return ME.render_card(m.card(who))
    finally:
        m.close()


def fuel(v, day, rupees, at):
    A.execute("INSERT INTO rm_vfuel(vehicle_id,day,rupees,by_whom,at) VALUES (?,?,?,?,?)", (v, day, rupees, "shivani", at))
    A.commit()


def km(day, v):
    A.execute("INSERT INTO rm_vreading(vehicle_id,day,km,source,at) VALUES (1,?,?,'tracker',?)", (day, v, day + " 23:00:00"))
    A.commit()


def tank(day, pct, at="10:00:00"):
    A.execute("INSERT INTO sj_diesel(day,pct,by_whom,at) VALUES (?,?,'sukhveer',?)", (day, pct, day + " " + at))
    A.commit()


def wipe():
    for t in ("rm_vfuel", "rm_vreading", "rm_fuel", "sj_diesel"):
        A.execute("DELETE FROM " + t)
    A.commit()
    for t in ("morning_answer", "morning_mark", "morning_push"):
        try:
            con.execute("DELETE FROM %s WHERE day>='2030'" % t)
        except sqlite3.Error:
            pass
    con.commit()


# O without the setting: the old questions, word for word
s = line(1, "scooty")
chk("O1 no setting: the old question", s["hi"] == "Scooty — kal petrol?" and line(1, "genset")["hi"] == "Genset — kal diesel bhara?", s["hi"])
chk("O2 no setting: an entry after noon is the next card's", (fuel(1, D(1), 200, D(1) + " 13:00:00"), not line(1, "scooty", hm="14:00")["done"] and line(2, "scooty")["done"])[1])
wipe()
sett("morning.fuel_today", D(1))

# S scooty and bike
s = line(1, "scooty")
chk("S1 'aaj petrol bhara?' with Haan and Nahi", s["hi"] == "Scooty — aaj petrol bhara?" and s["nahi"] and not s["done"], s["hi"])
h = page(1)
h = h[h.find("data-key='scooty' data-day='%s'" % D(1)):h.find("data-key='xray' data-day='%s'" % D(1))]
chk("S2 the page: Haan, likhiye / Nahi, for each", h.count("Haan, likhiye</a><button data-ans=nahi>Nahi</button>") == 2 and "Kal petrol nahi" not in h, h[:300])
fuel(1, D(1), 200, D(1) + " 13:20:00")
chk("S3 petrol of today entered after noon answers today", line(1, "scooty", hm="14:00")["done"])
chk("S4 and does not answer tomorrow", not line(2, "scooty")["done"])
fuel(2, D(1), 200, D(2) + " 09:25:00")
chk("S5 yesterday's petrol entered this morning answers yesterday, not today", line(2, "bike", day=D(1)) is None and not line(2, "bike")["done"])
chk("S6 the bike waits for no meter", "Meter skip" not in page(2) and "meter" not in (line(2, "bike")["words"] or ""))
ME.answer(con, D(2), ["bike"], "nahi", "shivani", dt.datetime.fromisoformat(D(2) + "T10:05:00"))
s = line(2, "bike", hm="10:10")
chk("S7 Nahi closes the bike at once", s["done"] and s["words"].startswith("Aaj nahi bhara"), s["words"])
chk("S8 on Shavez's card too, in Devanagari", "आज नहीं भरा" in line(2, "bike", "shavez", "10:10")["words"] and "बाइक" in line(2, "bike", "shavez", "10:10")["hi"])
fuel(2, D(2), 200, D(2) + " 17:00:00")
chk("S9 petrol after a Nahi: the entry stands", "Rs 200" in line(2, "bike", hm="17:30")["words"])
sett("morning.bike_meter", "on")
chk("S10 the meter's switch on: it is asked again", not line(2, "bike", hm="17:30")["done"] and "Meter skip" in page(2, hm="17:30"))
sett("morning.bike_meter", None)
s = line(3, "scooty", day=D(2))
chk("S11 a missed day stays, with its date", s is not None and s["carried"] and s["hi"].startswith("Scooty — petrol bhara? — Budhvaar"), s and s["hi"])
m = M(2, "18:00")
d = {r["key"]: r for r in m.day_detail(D(2))}
m.close()
chk("S12 his day page", "Rs 200" in d["bike"]["what"] and "meter" not in d["bike"]["what"], d["bike"]["what"])
chk("S13 the wide tap: petrol, both", M(3).card("reception")["all_keys"] == ["scooty", "bike"] and "petrol" in M(3).card("reception")["all_words"])

# P when the scooty needs petrol
wipe()
fuel(1, D(0), 200, D(0) + " 09:00:00")
km(D(0), 25)
km(D(1), 12)
km(D(2), 17)
s = line(3, "scooty")
chk("P1 29 km after Rs 200: nothing said", "chal chuki" not in s["hi"], s["hi"])
km(D(3), 2)
s = line(4, "scooty", hm="08:30")
chk("P2 31 km: the line says it, red before its hour", "31 km chal chuki" in s["hi"] and s["late"], s["hi"])
chk("P3 Shavez's in Devanagari", "31 km चल चुकी" in line(4, "scooty", "shavez")["hi"])
chk("P4 Rs 400 runs twice as far", (A.execute("UPDATE rm_vfuel SET rupees=400"), A.commit(), "chal chuki" not in line(4, "scooty")["hi"])[2])
A.execute("UPDATE rm_vfuel SET rupees=200")
A.commit()
m = M(4)
p = m.assets.petrol("scooty")
m.close()
chk("P5 the day of the fill itself is not counted", p["km"] == 31 and p["per"] == 30, p)
sent, mine = [], []
MP.PUSHER = lambda w, pay: (sent.append((w, pay["title"], pay["body"], pay["url"])), (1, 0))[1]
MP.OWNER_PUSH = lambda who, t, b, u, tag: (mine.append((t, b)), (1, ""))[1]
MP.PRESENT = lambda name: True
MP.holidays_readable = lambda: True


class CC:
    @staticmethod
    def get_pusher(p):
        return p

    @staticmethod
    def send(pusher, who, title, body, url, tag):
        n = sum(pusher(w, dict(title=title, body=body, url=url(w) if callable(url) else url))[0] for w in who)
        return n, 0, 0


MP.CC_MOD = CC
MARK0 = ME.holidays_direct
ME.holidays_direct = lambda *a: {}


def sweep(n, hm):
    sent.clear()
    mine.clear()
    return MP.sweep(con, push=True, now=dt.datetime.fromisoformat("%sT%s:00" % (D(n), hm)))


tank(D(4), 80)
sweep(4, "08:10")
who = sorted(w for w, t, b, u in sent if "petrol" in t or "पेट्रोल" in t)
chk("P6 told once: reception and Shavez", who == ["reception", "shavez"], sent)
sweep(4, "08:20")
chk("P7 not again for that fill", not [1 for x in sent if "chal" in x[2] or "चल" in x[2]], sent)
sweep(5, "08:20")
chk("P8 nor the next day", not [1 for x in sent if "chal" in x[2] or "चल" in x[2]], sent)
fuel(1, D(5), 200, D(5) + " 12:00:00")
chk("P9 a new fill ends it", "chal chuki" not in (line(5, "scooty", hm="12:30")["hi"]) and line(5, "scooty", hm="12:30")["done"])
# it learns: five fills, 40 km each
wipe()
for i in range(5):
    fuel(1, D(-40 + i * 4), 200, D(-40 + i * 4) + " 09:00:00")
    for k in range(1, 5):
        km(D(-40 + i * 4 + k), 10)
m = M(1)
p = m.assets.petrol("scooty")
m.close()
chk("P10 four measured fills teach it (40 km a fill: told at 36)", p["runs"] == 4 and abs(p["per"] - 36) < 0.01, p)
A.execute("DELETE FROM rm_vreading WHERE day IN (?,?)", (D(-39), D(-38)))
A.commit()
m = M(1)
p = m.assets.petrol("scooty")
m.close()
chk("P11 a run with two days of no tracker mail teaches nothing", p["runs"] == 3 and p["per"] == 30, p)

# G the genset
wipe()
s = line(1, "genset")
chk("G1 no reading at all: said, nothing asked", s["done"] and "abhi tak nahi aayi" in s["hi"])
tank(D(-6), 36)                                                   # last week's Tuesday
s = line(0, "genset")                                             # (Monday: before the new questions' day -> set it back)
sett("morning.fuel_today", D(0))
s = line(0, "genset")
chk("G2 Monday morning: the last reading with its date", s["done"] and s["hi"].startswith("Genset: diesel 36% (Mangalvaar"), s["hi"])
s = line(0, "genset", hm="12:30")
chk("G3 Monday noon, no reading: it says so", s["done"] and s["hi"].startswith("Genset: is Somvaar ki diesel reading nahi aayi — pichhli 36%"), s["hi"])
chk("G4 and through the week", "nahi aayi" in line(2, "genset")["hi"])
h = page(2)
seg = h[h.find("data-key='genset'"):]
seg = seg[:seg.find("class=due")]
chk("G5 no button on it", "<button" not in seg and "<a " not in seg, seg)
tank(D(2), 25)
chk("G6 25% is not low", line(2, "genset")["done"] and "25% (Budhvaar" in line(2, "genset")["hi"])
tank(D(3), 18)
s = line(3, "genset", hm="08:05")
chk("G7 18%: red before any hour, in his words", not s["done"] and s["late"] and "25% se kam, aaj bharwaiye" in s["hi"], s["hi"])
chk("G8 Shavez in Devanagari", "25% से कम, आज भरवाइए" in line(3, "genset", "shavez")["hi"])
chk("G9 the page's one button enters the diesel", "/scanapp/rm/fuel'>Diesel bhara, likhiye" in page(3))
fuel(1, D(3), 200, D(3) + " 07:00:00")
sweep(3, "08:10")
g = [x for x in sent if "diesel" in x[1].lower() or "डीज़ल" in x[1]]
chk("G10 everybody is told, and he is", sorted(x[0] for x in g) == sorted(MP.EVERYONE) and len(mine) == 1 and "18%" in mine[0][0], (g, mine))
chk("G11 reception in Roman, Sukhveer in Devanagari, to a page each can open",
    any(x[0] == "reception" and "Genset mein" in x[1] and x[3] == "/finance/subah" for x in g) and any(x[0] == "sukhveer" and "जनरेटर" in x[1] and x[3] == "/portal" for x in g))
sweep(3, "08:20")
chk("G12 once that morning", not [x for x in sent if "diesel" in x[1].lower() or "डीज़ल" in x[1]] and not mine)
sweep(4, "08:10")
chk("G13 again the next morning while it is not filled", len([x for x in sent if "diesel" in x[1].lower() or "डीज़ल" in x[1]]) == len(MP.EVERYONE))
A.execute("INSERT INTO rm_fuel(asset_id,asset_created_at,day,litres,rupees,by_whom,at) VALUES (7,'2026-11-20 10:00:00',?,12,1100,'shavez',?)", (D(4), D(4) + " 11:00:00"))
A.commit()
s = line(4, "genset", hm="11:10")
chk("G14 a diesel entry clears it", s["done"] and "diesel bhar diya, 12 L" in s["hi"], s["hi"])
sweep(5, "08:10")
chk("G15 and no more alerts", not [x for x in sent if "diesel" in x[1].lower() or "डीज़ल" in x[1]], sent)
m = M(3, "20:00")
w = {r["key"]: r for r in m.day_detail(D(3))}["genset"]
m.close()
chk("G16 his day page says it", "18% on Thu" in w["what"] and "not filled" in w["what"], w)
tank(D(5), 12, "15:00:00")
tank(D(5), 60, "18:00:00")
chk("G17 a newer reading of 25 or more clears it", line(5, "genset", hm="18:10")["done"] and "60%" in line(5, "genset", hm="18:10")["hi"])
A.execute("DELETE FROM sj_diesel WHERE pct=60")
A.commit()
sett("morning.push", "off")
con.execute("DELETE FROM morning_push WHERE day=?", (D(5),))
con.commit()
sweep(5, "19:00")
chk("G18 the pushes' own switch off: nothing is sent", not sent and not mine, (sent, mine))
sett("morning.push", None)
m = M(5, "19:00")
m.assets.con.close()
m.assets.con = None
m.assets.err = "assets.db not readable"
s = m.state("genset", D(5), {})
m.close()
chk("G19 the store not readable: said, never a tick", not s["done"] and s["err"], s)
n = len([1 for x in (line(5, "genset", hm="19:00"),) if x]) + len([k for k in M(5).card("reception")["lines"] if k["key"] == "genset" and k["carried"]])
chk("G20 one genset line, no past day of it", n == 1, n)
chk("G21 her home points to the card in the new words", "Petrol bhara ya nahi? Card par Haan / Nahi" in open(os.path.join(SRC, "reception_home.py"), encoding="utf-8").read())
end()

#!/usr/bin/env python3
"""walk_s1546.py NEW_DIR FINANCE_DIR PORTAL_DIR ATT_CORE DB_COPY -- S1546's walk. Made-up staff and punches, a COPY of the database (written to). One made-up day for
each line of his list; the doors through a small Flask app; the real readers once on the copy ('live shape'). Prints WALK n/m; exit 1 on any red."""
import csv, datetime as dt, os, shutil, sqlite3, sys, tempfile   # noqa: E401
new, fin, portal, core, db = sys.argv[1:6]
T = tempfile.mkdtemp(prefix="w1546_")
shutil.copy(core, T + "/att_core.py")
open(T + "/att_config.py", "w").write("STAFF_MASTER=%r\nPUNCH_CSV=%r\nEXCLUDE_IDS=set()\nGRACE_MIN=10\nFLAG_LATE_ON_SUNDAY=False\nEARLY_THRESHOLD_MIN=30\n" % (T + "/staff.csv", T + "/p.csv"))
os.environ.update(CONSOLE_ATT_DIR=T, FINANCE_ATTENDANCE_DB=T + "/sr.db", COVER_PORTAL_DIR=portal, FINANCE_DB=db, AAJ_DUTIES_JSON=fin + "/aaj_duties.json")
sys.path[:0] = [new, T, fin]
import cover as C   # noqa: E402
ST = [(1, "Alisha A", "12:00", "21:00"), (2, "Shivani B", "08:00", "16:00"), (3, "Shavez C", "09:30", "20:00"), (4, "Sukhveer D", "08:00", "17:00"), (5, "Ranjeet E", "09:00", "18:00"),
      (6, "Awdhesh F", "10:00", "19:00"), (7, "Amir G", "10:00", "18:00"), (8, "Darpan H", "09:00", "21:00")]
with open(T + "/staff.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow("user_id name department base_salary allowed_offs wd_start wd_end sun_start sun_end active timing_note".split())
    for u, n, a, b in ST:
        w.writerow([u, n, "", "", "", a, b, "09:00", "14:00", "Y", ""])
sr = sqlite3.connect(T + "/sr.db")
sr.executescript("CREATE TABLE daily_register(reg_date TEXT,staff_id INT,absence_type TEXT,leave_kind TEXT);CREATE TABLE leave_sanction(staff_id INT,status TEXT,from_date TEXT,to_date TEXT);"
                 "CREATE TABLE festival_day(fest_date TEXT,clinic_closed INT);CREATE TABLE clinic_holiday(reg_date TEXT);")
con = sqlite3.connect(db); con.row_factory = sqlite3.Row
DAY = "2026-12-22"; ALL = {1: "11:50", 2: "07:58", 3: "09:20", 4: "07:55", 5: "08:50", 6: "09:55", 7: "10:01", 8: "08:59"}   # noqa: E702
n = bad = 0
def ok(name, c, got=""):
    global n, bad
    n += 1
    if not c:
        bad += 1; print("  RED %s %s" % (name, got))   # noqa: E702
def day(at, gone=(), out=(), d=DAY, leave=(), extra=()):
    with open(T + "/p.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["user_id", "datetime"])   # noqa: E702
        for u, t in ALL.items():
            if u not in gone:
                w.writerow([u, "%s %s:00" % (d, t)])
        for u, t in out:
            w.writerow([u, "%s %s:00" % (d, t)])
        for r in extra:
            w.writerow(r)
    sr.execute("DELETE FROM daily_register"); sr.executemany("INSERT INTO daily_register VALUES (?,?,'','manoj')", [(d, u) for u in leave]); sr.commit()   # noqa: E702
    C.NOW = lambda: dt.datetime.fromisoformat("%s %s:00" % (d, at))
    C.SILENT = lambda: False
    return C.NOW()
def who(now):
    return {a["who"]: a for a in C.assign(con, now)}
def to(now):
    return {k: a["to"] for k, a in who(now).items()}
for t in ("cover_item", "cover_give", "cover_told", "cover_abs", "home_tick"):
    con.execute("DROP TABLE IF EXISTS " + t)
con.execute("DELETE FROM setting WHERE key LIKE 'cover.%'"); con.execute("DELETE FROM petty_available WHERE day=?", (DAY,)); con.commit()   # noqa: E702
W0 = {k: getattr(C.Work, k) for k in ("duty", "morning", "xray", "blood", "slips", "orders", "docterz")}
N = dict(duty=1, morning=1, xray=(5, 4), blood=3, slips=(9, "2026-12-19"), orders=2, docterz=2)
def stub():
    C.Work.duty = lambda s, k: N["duty"]; C.Work.morning = lambda s, k: N["morning"]   # noqa: E702
    for k in ("xray", "blood", "slips", "orders", "docterz"):
        setattr(C.Work, k, (lambda k: lambda s: N[k])(k))
stub()
# ---- his table, line by line
ok("all in: nobody", to(day("13:00")) == {})
ok("Alisha 11:59 not yet", to(day("11:59", (1,))) == {})
ok("Alisha 12:00 -> Shivani", to(day("12:00", (1,))) == {"alisha": "shivani"})
ok("Alisha, Shivani gone home -> Shavez", to(day("16:30", (1,), [(2, "16:05")])) == {"alisha": "shavez"}, to(day("16:30", (1,), [(2, "16:05")])))
ok("Shivani 8:59 not yet", to(day("08:59", (2, 3, 6, 7))) == {})
ok("Shivani 9:00 -> Shavez, not in yet", to(day("09:00", (2, 3, 6, 7))) == {"shivani": "shavez"})
ok("Shivani and Alisha -> Shavez", to(day("12:30", (1, 2))) == {"alisha": "shavez", "shivani": "shavez"})
ok("Shavez 10:29 not yet", to(day("10:29", (3,))) == {})
ok("Shavez 10:30 -> Shivani", to(day("10:30", (3,))) == {"shavez": "shivani"})
a = who(day("11:00", (2, 3)))
ok("Shivani and Shavez -> Alisha, told", {k: v["to"] for k, v in a.items()} == {"shivani": "alisha", "shavez": "alisha"} and all(v["tell"] for v in a.values()), a)
a = who(day("12:30", (1, 2, 3)))
ok("all three: nobody, told", all(v["to"] is None and v["tell"] for v in a.values()) and len(a) == 3, a)
ok("Sukhveer 8:59 not yet", "sukhveer" not in to(day("08:59", (4,))))
ok("Sukhveer 9:00 -> Ranjit", to(day("09:00", (4,), )).get("sukhveer") == "ranjit")
ok("Awdhesh -> Shavez", to(day("11:00", (6,))) == {"awdhesh": "shavez"})
a = who(day("11:00", (3, 6)))
ok("Awdhesh, Shavez absent -> Bhati, told", a["awdhesh"]["to"] == "bhati" and a["awdhesh"]["tell"])
con.execute("INSERT INTO petty_available (day,status,by_whom,at) VALUES (?,'no','x','x')", (DAY,))
a = who(day("11:00", (3, 6)))
ok("Bhati said no -> nobody, Bhati told of", a["awdhesh"]["to"] is None and a["bhati"]["tell"] and a["bhati"]["to"] is None, a)
con.execute("DELETE FROM petty_available WHERE day=?", (DAY,)); con.commit()   # noqa: E702
a = who(day("10:00", (8,)))
ok("Darpan 1 h late: waits, told", a["darpan"]["to"] is None and a["darpan"]["tell"])
ok("Amir on a day he does not usually come: not absent", "amir" not in to(day("12:00", (7,))))
wk = [(7, "%s 10:00:00" % (dt.date(2026, 12, 22) - dt.timedelta(days=7 * i))) for i in (1, 2, 3)]
ok("Amir on his usual day: told", who(day("12:00", (7,), extra=wk))["amir"]["tell"])
# ---- when absence is and is not read
ok("leave marked: at once", to(day("08:10", (1, 3, 5, 6, 7, 8), leave=(1,))) == {"alisha": "shivani"})
ok("a punch beats the leave", to(day("13:00", leave=(1,))) == {})
ok("no punch of the day by anyone: nobody", to(day("13:00", tuple(ALL))) == {})
now = day("13:00", (1,)); C.SILENT = lambda: True   # noqa: E702
ok("machine silent: nobody new", to(now) == {})
sr.execute("INSERT INTO festival_day VALUES (?,1)", (DAY,)); sr.commit()   # noqa: E702
ok("closed day: nobody", to(day("13:00", (1,), leave=(1,))) == {})
sr.execute("DELETE FROM festival_day"); sr.commit()   # noqa: E702
ok("Sunday: one hour after the Sunday duty", to(day("09:59", (1,), d="2026-12-20")) == {} and to(day("10:00", (1,), d="2026-12-20")) == {"alisha": "shivani"})
now = day("13:00", (1,)); s = open(T + "/staff.csv").read(); open(T + "/staff.csv", "a").write("9,Alisha Z,,,,12:00,21:00,,,Y,\n")   # noqa: E702
ok("two of a name: never a guess", to(now) == {})
open(T + "/staff.csv", "w").write(s)
# ---- the doors
from flask import Flask   # noqa: E402
import types   # noqa: E402
sys.modules["bhawna_home"] = types.SimpleNamespace(_db=lambda: con)         # her evening's store asks the finance app's own connection
app = Flask("w"); U = {"u": ""}   # noqa: E702
C.init(app, lambda: con, lambda *r, **k: (({"user": U["u"]}, None) if U["u"] == "manoj" else (None, "no")), lambda: {"user": U["u"]})
cl = app.test_client()
def get(u, p):
    U["u"] = u; r = cl.get("/finance/cover" + p); return r.status_code, (r.get_json(silent=True) or {})   # noqa: E702
def post(u, p, b):
    U["u"] = u; r = cl.post("/finance/cover" + p, json=b); return r.status_code, (r.get_json(silent=True) or {})   # noqa: E702
now = day("13:00", (1,))
ok("off at install: Shivani sees nothing", get("shivani", "/api/box")[1]["boxes"] == [])
b = get("manoj", "/api/box?as=shivani")[1]
ok("off: his preview shows it and says so", len(b["boxes"]) == 1 and b["note"])
ok("off: the sweep does nothing", C.sweep(con, now).startswith("off") and not C._q(con, "SELECT 1 FROM cover_abs"))
ok("staff cannot open his page or switch", get("shivani", "/api/state")[0] == 403 and post("shivani", "/api/set", {"on": True})[0] == 403 and cl.get("/finance/cover").status_code == 302)
ok("nobody signed in: nothing", get("", "/api/box")[1].get("boxes") == [] and get("", "/api/state")[0] == 403)
ok("he switches it on", post("manoj", "/api/set", {"on": True})[1]["on"] is True)
P = []; C.PUSH = lambda t, b, tag: (P.append(t), (1, ""))[1]   # noqa: E702
b = get("shivani", "/api/box")[1]["boxes"]
K = [x["k"] for x in b[0]["items"]]
ok("Alisha's work, midday", K == ["missed", "xray_today", "blood", "orders"] and b[0]["title"] == "Alisha ka kaam" and "aayi" in b[0]["why"] and b[0]["foot"], K)
ok("nobody else has it", get("shavez", "/api/box")[1]["boxes"] == [] and get("ranjit", "/api/box")[1]["boxes"] == [])
C.sweep(con, now); N["blood"] = 0; now = day("13:10", (1,)); C.sweep(con, now)   # noqa: E702
x = {i["k"]: i for i in get("shivani", "/api/box")[1]["boxes"][0]["items"]}
ok("a line at nothing: done with its time", x["blood"]["state"] == "done" and x["blood"]["at"] == "13:10", x["blood"])
ok("who had it is kept", con.execute("SELECT by_whom FROM cover_item WHERE k='blood'").fetchone()[0] == "shivani")
N["blood"] = 2; C.sweep(con, now)   # noqa: E702
ok("it comes back: open again", {i["k"]: i for i in get("shivani", "/api/box")[1]["boxes"][0]["items"]}["blood"]["state"] == "open")
ok("tick before the evening refused", post("shivani", "/api/tick", {"who": "alisha", "k": "tubes"})[0] == 409)
now = day("20:10", (1,), [(2, "16:05")])
K = [i["k"] for i in get("shavez", "/api/box")[1]["boxes"][0]["items"]]
ok("the night, at Shavez", K[-4:] == ["tubes", "charge", "stmt", "night_docterz"], K)
ok("Shivani has left: nothing with her, no tick from her", get("shivani", "/api/box")[1]["boxes"] == [] and post("shivani", "/api/tick", {"who": "alisha", "k": "tubes"})[0] == 403)
ok("Shavez ticks", post("shavez", "/api/tick", {"who": "alisha", "k": "tubes"})[1].get("ok") is True)
ok("it stands under who did it", con.execute("SELECT by_whom FROM cover_item WHERE k='tubes'").fetchone()[0] == "shavez" and con.execute("SELECT login FROM home_tick").fetchone()[0] == "alisha")
ok("a line that is not Alisha's evening cannot be ticked", post("shavez", "/api/tick", {"who": "alisha", "k": "blood"})[0] == 403)
now = day("20:20", (), [(2, "16:05")])
ok("Alisha punches in: all goes back", get("shavez", "/api/box")[1]["boxes"] == [])
now = day("12:30", (1, 2)); b = get("shavez", "/api/box")[1]["boxes"]   # noqa: E702
ks = [i["k"] for z in b for i in z["items"]]
ok("two absent at one cover: a shared line once", len(b) == 2 and ks.count("missed") == 1 and ks.count("orders") == 1, ks)
now = day("11:00", (3,)); b = get("shivani", "/api/box")[1]["boxes"][0]   # noqa: E702
ok("Shavez's work with the Marg reports", [i["k"] for i in b["items"]][:3] == ["sale", "stock", "slips"] and "aaye" in b["why"], b)
ok("nothing told yet for one absent", P == [], P)
now = day("11:00", (2, 3)); C.sweep(con, now); C.sweep(con, now)   # noqa: E702
ok("both absent: told once", P == ["Shivani and Shavez are absent"], P)
now = day("11:05", (8,)); C.sweep(con, now); C.sweep(con, now)   # noqa: E702
ok("Darpan: told once", P[1:] == ["Darpan is absent"], P)
N["orders"] = None; now = day("13:00", (1,))   # noqa: E702
ok("a count that cannot be read is never a tick", {i["k"]: i for i in get("shivani", "/api/box")[1]["boxes"][0]["items"]}["orders"]["state"] == "err")
N["orders"] = 2
# ---- his page
s = post("manoj", "/api/set", {"give": "alisha", "to": "shavez"})[1]
ok("his choice for today", s["absent"][0]["to"] == "shavez" and s["absent"][0]["given"] and len(get("shavez", "/api/box")[1]["boxes"]) == 1 and get("shivani", "/api/box")[1]["boxes"] == [])
ok("back to the list", post("manoj", "/api/set", {"give": "alisha", "to": ""})[1]["absent"][0]["to"] == "shivani")
ok("not to someone who may not have it", post("manoj", "/api/set", {"give": "alisha", "to": "darpan"})[0] == 400)
s = post("manoj", "/api/set", {"rule": "alisha", "on": False})[1]
ok("a line switched off: it waits", s["absent"][0]["to"] == "" and get("shivani", "/api/box")[1]["boxes"] == [])
post("manoj", "/api/set", {"rule": "alisha", "on": True})
ok("eight lines, all on", len(s["rules"]) == 8 and all(r["on"] for r in get("manoj", "/api/state")[1]["rules"]))
# ---- live shape: the real readers on the copy
for k, v in W0.items():
    setattr(C.Work, k, v)
now = dt.datetime.now().replace(hour=20, minute=15, second=0, microsecond=0)
if now.weekday() == 6:
    now -= dt.timedelta(days=1)
now = day("20:15", (2, 1, 3, 4, 6), d=now.date().isoformat())
C.CHAIN = dict(C.CHAIN)
red = []
for w in ("shivani", "alisha", "shavez", "sukhveer", "awdhesh"):
    L = C.lines(C.Work(con, now), w)
    red += ["%s.%s" % (w, x["k"]) for x in L if x["n"] is None and not x.get("kind")]
    print("   live shape %-9s %s" % (w, " . ".join("%s %s" % (x["k"], "portal" if x.get("kind") else x["n"]) for x in L)))
ok("every count is read by its own reader", not red, red)
import home_foot   # noqa: E402
ok("the homes carry the box", "/finance/cover/api/box.js" in home_foot.foot("hi", False, "/portal"))
print("WALK %d/%d" % (n - bad, n)); con.close(); shutil.rmtree(T, ignore_errors=True)   # noqa: E702
sys.exit(1 if bad else 0)

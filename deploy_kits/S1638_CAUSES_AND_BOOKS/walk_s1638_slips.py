"""walk_s1638 (slip half): the live-shape walk of slip_lookup.book_check, on a copy of finance.db in the device VM (D656)."""
import importlib.util, json, shutil, sqlite3, sys, datetime as dt
def load(p, n):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
OLD = load(sys.argv[1] + "/slip_lookup.py", "old_l"); NEW = load(sys.argv[2] + "/slip_lookup.py", "new_l")
DB = sys.argv[3]
res = []
def ok(name, cond, why=""):
    res.append((name, bool(cond))); print(("PASS " if cond else "FAIL ") + name + (" -- " + why if why and not cond else ""))
c = sqlite3.connect(DB)
days = [r[0] for r in c.execute("SELECT DISTINCT day FROM slip ORDER BY day")]
same = [d for d in days if json.dumps(OLD.book_check(c, d)) == json.dumps(NEW.book_check(c, d))]
ok("L01 every day of the real copy reads the same (%d days)" % len(days), len(same) == len(days),
   "differ: %s" % [d for d in days if d not in same][:5])
d15 = NEW.book_check(c, "2026-12-15")
ok("L02 15-Dec still two OPD books, old first", [b["label"] for b in d15 if b["series"] == "opd"] == ["OPD", "OPD new"], str(d15)[:200])
# --- the recycled number: a made-up future on a copy
t = DB + ".walk"; shutil.copy(DB, t); w = sqlite3.connect(t)
IDX = [r[0] for r in w.execute("SELECT name FROM sqlite_master WHERE type='index' AND tbl_name='slip' AND sql LIKE '%UNIQUE%'")]
print("  unique index(es) on slip:", IDX, "-- dropped on the walk copies: the recycled number needs D3b's book key first (F-2365)")
def nokey(x):
    for i in IDX: x.execute("DROP INDEX IF EXISTS " + i)
nokey(w)
def put(no, day, state="ok"):
    w.execute("INSERT INTO slip (series, slip_no, day, clinic_id, state) VALUES ('opd', ?, ?, 'W', ?)", (no, day, state))
day0 = dt.date(2027, 1, 4); n = 18527; k = 0
while n <= 19390:                                   # the new book runs on, ~15 a day, past the old run's start (19378)
    d = (day0 + dt.timedelta(days=k // 15)).isoformat()
    if n != 19385:
        put(n, d)
    n += 1; k += 1
w.commit()
lastday = (day0 + dt.timedelta(days=(k - 1) // 15)).isoformat()
old_b = [b for b in OLD.book_check(w, lastday) if b["series"] == "opd"]
new_b = [b for b in NEW.book_check(w, lastday) if b["series"] == "opd"]
print("  day", lastday, "old", [(b["first"], b["last"], b["skipped"]) for b in old_b], "new", [(b["first"], b["last"], b["skipped"]) for b in new_b])
ok("L03 CONTROL: the live file is blind to 19385 skipped in the new book (red for the AF-50 reason)",
   not any(s[0] == 19385 for b in old_b for s in b["skipped"]))
ok("L04 the new file names 19385 'not written'", any(s == (19385, "not written") for b in new_b for s in b["skipped"]))
ok("L05 the new file names nothing else", all(s[0] == 19385 for b in new_b for s in b["skipped"]))
# a cancelled number in the new book reads 'cancelled', not the old run's 'ok'
put(19391, lastday, "cancelled"); put(19392, lastday); w.commit()
nb = [b for b in NEW.book_check(w, lastday) if b["series"] == "opd"]
ok("L06 a cancelled new-book number reads cancelled", (19391, "cancelled") in [s for b in nb for s in b["skipped"]])
# --- the lower pad: the series went down and climbs back into a range the old book used on its LAST day
t2 = DB + ".walk2"; shutil.copy(DB, t2); v = sqlite3.connect(t2); nokey(v)
for i, no in enumerate(range(20380, 20401)):
    pass
# old run's last day 15-Dec wrote 20397-20400; make a later pad 20381-20420 in Mar after the 18401 book
d = dt.date(2027, 3, 1)
for j, no in enumerate(range(20381, 20402)):
    if no != 20398:
        v.execute("INSERT INTO slip (series, slip_no, day, clinic_id, state) VALUES ('opd', ?, ?, 'W', 'ok')",
                  (no, (d + dt.timedelta(days=j // 10)).isoformat()))
v.commit()
ld = (d + dt.timedelta(days=1)).isoformat()      # the day 20391-20400 were written (20398 skipped)
ob = [s for b in OLD.book_check(v, ld) if b["series"] == "opd" for s in b["skipped"]]
nb2 = [s for b in NEW.book_check(v, ld) if b["series"] == "opd" for s in b["skipped"]]
print("  lower pad day", ld, "old", ob, "new", nb2)
ok("L07 CONTROL: the live file is blind to 20398 (the old run wrote it on 15-Dec)", (20398, "not written") not in ob)
ok("L08 the new file names 20398 (the series went below the book after 15-Dec)", (20398, "not written") in nb2)
# --- the day-before lookback is bounded too
t3 = DB + ".walk3"; shutil.copy(DB, t3); u = sqlite3.connect(t3); nokey(u)
for j, no in enumerate(range(18527, 19301)):
    u.execute("INSERT INTO slip (series, slip_no, day, clinic_id, state) VALUES ('opd', ?, ?, 'W', 'ok')",
              (no, (dt.date(2027, 1, 4) + dt.timedelta(days=j // 15)).isoformat()))
last = (dt.date(2027, 1, 4) + dt.timedelta(days=(19300 - 18527) // 15)).isoformat()
nxt = (dt.date.fromisoformat(last) + dt.timedelta(days=1)).isoformat()
u.execute("INSERT INTO slip (series, slip_no, day, clinic_id, state) VALUES ('opd', 19306, ?, 'W', 'ok')", (nxt,)); u.commit()
lb = [b for b in NEW.book_check(u, nxt) if b["series"] == "opd"]
ok("L09 next day 19306 after 19300: 19301-19305 named (the old run's rows not taken as yesterday's)",
   [s[0] for b in lb for s in b["skipped"]] == [19301, 19302, 19303, 19304, 19305], str(lb))
w.close(); v.close(); u.close()
import os
for p in (t, t2, t3): os.remove(p)
print("WALK %d/%d" % (sum(1 for _, x in res if x), len(res)))
sys.exit(0 if all(x for _, x in res) else 1)

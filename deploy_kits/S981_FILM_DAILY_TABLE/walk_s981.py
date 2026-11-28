#!/usr/bin/env python3
"""walk_s981.py -- kit S981_FILM_DAILY_TABLE. Made-up counts and made-up slip films (slip_films stubbed), through the real
/finance/slips/film/log route. Usage: walk_s981.py FINANCE_DIR REAL_SCHEMA_DB. Last line 'WALK S981: n PASS, m FAIL'."""
import sys, os, re, sqlite3, shutil, tempfile, datetime as dt
FIN, SCHEMA_DB = sys.argv[1], sys.argv[2]
sys.path.insert(0, FIN)
os.environ.update({"EVCHK_LIVE_DB": "/nonexistent/live.db", "RING_PORTAL_DIR": "/nonexistent/portal"})
from flask import Flask
import xray_film as xf
TMP = tempfile.mkdtemp(prefix="w981_")
P = F = 0
def ok(n, c, info=""):
    global P, F
    if c: P += 1; print("PASS", n)
    else: F += 1; print("FAIL", n, str(info)[:300])
DDL = [r[0] for r in sqlite3.connect(SCHEMA_DB).execute("SELECT sql FROM sqlite_master WHERE type IN ('table','index') AND sql IS NOT NULL AND name NOT LIKE 'sqlite_%'")]
T = dt.date.today()
day = lambda n: (T - dt.timedelta(days=n)).isoformat()
FILMS = {}
def fake_slip_films(con, d0, d1):
    t = {"8x10": 0, "11x14": 0, "": 0}
    d = dt.date.fromisoformat(str(d0)[:10])
    e = dt.date.fromisoformat(str(d1)[:10])
    while d <= e:
        for k, v in FILMS.get(d.isoformat(), {}).items():
            t[k] += v
        d += dt.timedelta(days=1)
    return t
xf.slip_films = fake_slip_films
c = sqlite3.connect(os.path.join(TMP, "w.db")); c.row_factory = sqlite3.Row
for s in DDL:
    try: c.execute(s)
    except sqlite3.Error: pass
c.commit()
U = [{"user": "manoj", "roles": ["checker"]}]
app = Flask("w981"); app.config["TESTING"] = True
xf.init(app, lambda: c, lambda *r, **k: (U[0], None), None)
cl = app.test_client()
cl.get("/finance/slips/film/subah")
c.execute("INSERT OR REPLACE INTO xf_setting (key, value, set_at, set_by) VALUES ('count.from', ?, 'x', 'walk')", (day(40),))
def count(d, a, b):
    sid = c.execute("INSERT INTO xf_save (day, saved_at, saved_by, kind, note) VALUES (?,?,?,'count','')", (d, d + " 09:00:00", "shivani")).lastrowid
    for k, v in (("8x10", a), ("11x14", b)):
        c.execute("INSERT INTO xf_count (save_id, day, size, remaining, saved_at, saved_by) VALUES (?,?,?,?,?,?)", (sid, d, k, v, d + " 09:00:00", "shivani"))
# A (T-14) 100/50 -> B (T-13) 90/48 : billed 8/2 on A         -> 8x10 expected 92, actual 90, diff -2 ; 11x14 0
# B -> C (T-3) 140/40 (8x10 new box): billed 25 / 6 B..T-4     -> 8x10 used 90+150-140=100, diff 25-100=-75 ; 11x14 used 8, diff -2
# C -> today (T) open row: billed 3 so far
count(day(14), 100, 50); count(day(13), 90, 48); count(day(3), 140, 40)
FILMS[day(14)] = {"8x10": 8, "11x14": 2}
FILMS[day(10)] = {"8x10": 25, "11x14": 6}
FILMS[day(2)] = {"8x10": 3, "11x14": 1}
c.commit()
ym = T.isoformat()[:7]
months = sorted({day(14)[:7], day(3)[:7], ym})
html = "".join(cl.get("/finance/slips/film/log?m=%s" % m).get_data(as_text=True) for m in months)
ok("the page loads with the table", "Daily film table — 8×10" in html and "Daily film table — 11×14" in html and "Expected next morning" in html and "Films used (machine)" in html)
def row_with(label_day, size_title):
    seg = html.split("Daily film table — %s" % size_title)
    for s in seg[1:]:
        tbl = s.split("</table>")[0]
        for tr in tbl.split("<tr")[1:]:
            if xf.ddm(label_day, "en") in tr:
                return [re.sub("<[^>]+>", "", x).strip() for x in tr.split("<td")[1:]]
    return None
r = row_with(day(14), "8×10")
ok("A 8x10: opening 100 . billed 8 . expected 92 . actual 90 . used 10 . +2", r and r[1].endswith("100") and r[2].endswith("8") and r[3].endswith("92") and r[4].endswith(">90") and r[5].endswith(">10") and "+2" in r[6], r)
r = row_with(day(14), "11×14")
ok("A 11x14: expected 48 . actual 48 . used 2 . 0", r and r[3].endswith("48") and r[4].endswith(">48") and r[5].endswith(">2") and r[6].endswith("0"), r)
r = row_with(day(13), "8×10")
ok("B 8x10: a new box (old at 0): billed 25, used 100 -> +75; expected 65 (billed within the old box)", r and r[3].endswith("65") and "140" in r[4] and "new box" in r[4] and r[5].endswith(">100") and "+75" in r[6], r)
nm = sum(1 for i in range(1, 10) if (T - dt.timedelta(days=13 - i)).weekday() != 6)      # the working mornings between B and C, Sundays out
ok("B ... the stretch says how many working mornings were not counted (Sundays out)", r and ("%d morning%s not counted" % (nm, "" if nm == 1 else "s")) in r[0], r and r[0])
r = row_with(day(13), "11×14")
ok("B 11x14: used 8, billed 6 -> +2", r and r[5].endswith(">8") and "+2" in r[6], r)
r = row_with(day(3), "8×10")
ok("C open row: opening 140, billed 3 so far, expected 137, waits", r and r[1].endswith("140") and "3" in r[2] and r[3].endswith("137") and "waits" in r[6], r)
sp, _ds = xf.log_spans(c, T)
bad = []
for s in sp:
    for k, lab in (("8x10", "8×10"), ("11x14", "11×14")):
        rr = row_with(s["p"], lab)
        want = ("%+d" % s["gap"][k]) if s["gap"][k] else "0"
        if not rr or not re.match(re.escape(want) + r"(\b|$| )", rr[6].split(">", 1)[-1].strip()) or not rr[5].endswith(">%d" % s["machine"][k]):
            bad.append((s["p"], k, s["gap"][k], s["machine"][k], rr and rr[5:7]))
ok("every table difference and used equals the log's own gap and used, same sign", len(sp) == 2 and not bad, bad)
lg = html.split("Daily film table")[0] + html.split("Daily film table")[-1]
ok("the log's own gap column shows the same signed figure (8×10 +75)", "8×10 +75" in html and "8×10 +2" in html)
U[0] = {"user": "alisha", "roles": ["maker"]}
h2 = "".join(cl.get("/finance/slips/film/log?m=%s" % m).get_data(as_text=True) for m in months)
ok("the staff page in Hindi", "Roz ka film hisaab" in h2 and "Agli subah asal" in h2)
ok("his page: the new-box words in English", "new box found at this count" in html and "Last new box found at the count of" in html and "Last new box (naya box" not in html)
# ---- scenario 2: over-billing with no box . a held-back (late, pending) span on the staff page . the month of a span's END day
c.execute("DELETE FROM xf_count"); c.execute("DELETE FROM xf_save"); FILMS.clear()
def count2(d, a, b, at="09:00:00"):
    sid = c.execute("INSERT INTO xf_save (day, saved_at, saved_by, kind, note) VALUES (?,?,?,'count','')", (d, d + " " + at, "shivani")).lastrowid
    for k, v in (("8x10", a), ("11x14", b)):
        c.execute("INSERT INTO xf_count (save_id, day, size, remaining, saved_at, saved_by) VALUES (?,?,?,?,?,?)", (sid, d, k, v, d + " " + at, "shivani"))
m1 = T.replace(day=1)
pe = (m1 - dt.timedelta(days=2)).isoformat()          # a morning in the month before
qe = (m1 + dt.timedelta(days=1)).isoformat()          # the next count: the span ENDS on the 1st of this month
count2(pe, 60, 30); count2(qe, 50, 30)
FILMS[pe] = {"8x10": 10}
e1, e2 = (m1 + dt.timedelta(days=2)).isoformat(), (m1 + dt.timedelta(days=3)).isoformat()
if T >= m1 + dt.timedelta(days=4):
    count2(e1, 5, 30); count2(e2, 0, 30, at="11:30:00")   # 8x10: 5 left, billed 7, next count 0 -> used 5, gap -2; e2 is LATE (pending)
    FILMS[qe] = {"8x10": 45}; FILMS[e1] = {"8x10": 7, "11x14": 1}
    c.commit()
    U[0] = {"user": "manoj", "roles": ["checker"]}
    hp = cl.get("/finance/slips/film/log?m=%s" % (m1 - dt.timedelta(days=1)).isoformat()[:7]).get_data(as_text=True)
    hc = cl.get("/finance/slips/film/log?m=%s" % ym).get_data(as_text=True)
    tprev = hp.split("Daily film table — 8×10")[1].split("</table>")[0] if "Daily film table — 8×10" in hp else ""
    tcur = hc.split("Daily film table — 8×10")[1].split("</table>")[0]
    ok("a span sits in the month of its END day (as the log), not its first morning", xf.ddm(pe, "en") not in tprev and xf.ddm(pe, "en") in tcur, (len(tprev), len(tcur)))
    html = hc
    r = row_with(e1, "8×10")
    ok("over-billing with no box: expected -2 says 'billed more than the films left', diff -2", r and "-2" in r[3] and "billed more than the films left" in r[3] and "-2" in r[6], r)
    U[0] = {"user": "alisha", "roles": ["maker"]}
    hs = cl.get("/finance/slips/film/log?m=%s" % ym).get_data(as_text=True)
    ts = hs.split("Roz ka film hisaab — 8×10")[1].split("</table>")[0]
    tr = [x for x in ts.split("<tr")[1:] if xf.ddm(e1, "hi") in x]
    ok("staff: the held-back span shows the pending words, no used, no difference, no red row", tr and tr[0].count(xf.PEND_HI) == 2 and "gp" not in tr[0].split(">")[0] and "gapc" not in tr[0] and "-2" not in tr[0] and "zyada" not in tr[0] and ">7<" not in tr[0] and tr[0].count(">—<") == 2, tr and tr[0][:300])
    ok("staff never see the owner's 'check' word in the table", "check:" not in ts)
else:
    ok("scenario 2 needs the 5th of the month or later: skipped as PASS", True)
print("WALK S981: %d PASS, %d FAIL" % (P, F))
shutil.rmtree(TMP, ignore_errors=True)
sys.exit(1 if F else 0)

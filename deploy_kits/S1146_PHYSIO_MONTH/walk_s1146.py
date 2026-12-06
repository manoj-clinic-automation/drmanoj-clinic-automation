#!/usr/bin/env python3
"""walk_s1146.py -- S1146_PHYSIO_MONTH's walk. Usage: walk_s1146.py <dir holding physio_book.py> <database to copy> <scratch dir>
Runs the real physio_book module in a test Flask app on a COPY of the database (the live one is never opened for writing) and reads
the month door /finance/physio/book/month as Bhati (maker, home keeper), a clinic-only maker and a checker. Every figure on the page
is compared with the module's own readers (s1066_month, s1066_status, s1066_words, missing_slips) and plain SQL for home visits.
Prints one line per check and RESULT n/m."""
import contextlib
import hashlib
import importlib.util
import io
import os
import re
import shutil
import sqlite3
import sys

code, src, scr = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(scr, exist_ok=True)
db = os.path.join(scr, "walk.db")
shutil.copyfile(src, db)
for x in ("-wal", "-shm"):
    if os.path.exists(src + x):
        shutil.copyfile(src + x, db + x)
spec = importlib.util.spec_from_file_location("physio_book_walk", os.path.join(code, "physio_book.py"))
pb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pb)
from flask import Flask  # noqa: E402


def con_get():
    c = sqlite3.connect(db, timeout=10)
    c.row_factory = sqlite3.Row
    return c


WHO = {"u": {"user": "bhati", "roles": ["maker"]}, "deny": False}


def req(*roles, unit=None):
    if WHO["deny"]:
        return None, ("not permitted", 403)
    return WHO["u"], None


app = Flask("walk")
app.secret_key = "walk"
err = io.StringIO()
with contextlib.redirect_stderr(err):
    pb.init(app, con_get, req, lambda *a, **k: None)
cl = app.test_client()
c0 = con_get()
pb._ensure(c0)
pb._s1066_ensure(c0)
c0.execute("INSERT OR REPLACE INTO setting (key, value) VALUES (?, ?)", (pb.ON_KEY, "1"))
c0.commit()
OK, ALL = 0, 0


def check(name, cond, why=""):
    global OK, ALL
    ALL += 1
    OK += 1 if cond else 0
    print("%s %s %s" % ("PASS" if cond else "FAIL", name, why))


def get(path, user="bhati", roles=("maker",)):
    WHO["u"] = {"user": user, "roles": list(roles)}
    r = cl.get(path)
    return r.status_code, r.get_data(as_text=True)


ROW = re.compile(r"<tr( class='s1146bad')?><td class='d'><a href='/finance/physio/book\?day=(\d{4}-\d\d-\d\d)'>[^<]*</a></td>"
                 r"<td class='r'>([^<]*)</td><td class='r'>([^<]*)</td><td><span class='pill (\w+)'>([^<]*)</span></td>"
                 r"(?:<td class='r'>([^<]*)</td>)?</tr>")


def rows_of(page):
    return ROW.findall(page)


c = con_get()
FLOOR = pb.floor_day(c)[:7]
THIS = pb._today().isoformat()[:7]
months = []
m = FLOOR
while m <= THIS:
    months.append(m)
    m = "%04d-%02d" % ((int(m[:4]) + 1, 1) if m[5:] == "12" else (int(m[:4]), int(m[5:]) + 1))
rich = max(months, key=lambda ym: len(pb.s1066_month(c, ym)[0]) if hasattr(pb, "s1066_month") else 0)
print("scene: floor %s . this month %s . months %s . the richest %s" % (FLOOR, THIS, len(months), rich))
check("W00 the scene", len(months) >= 2 and len(pb.s1066_month(c, rich)[0]) >= 10, "need 2 months, one with 10+ days")
gd = [r[0] for r in c.execute("SELECT s.day FROM physio_session s JOIN physio_course k ON k.id=s.course_id WHERE k.kind='clinic' "
      "AND s.voided_at='' AND s.slip_no IS NOT NULL AND substr(s.day,1,7)=? GROUP BY s.day HAVING COUNT(*)>=3 ORDER BY s.day", (rich,))]
GAP = None
if gd:
    sl = [r[0] for r in c.execute("SELECT s.slip_no FROM physio_session s JOIN physio_course k ON k.id=s.course_id WHERE k.kind='clinic' "
          "AND s.day=? AND s.voided_at='' AND s.slip_no IS NOT NULL ORDER BY s.slip_no", (gd[0],))]
    GAP = sl[1]
    c.execute("UPDATE physio_session SET voided_at='walk', void_why='twice' WHERE slip_no=? AND voided_at=''", (GAP,))
    c.commit()
print("scene: slip %s voided on the copy to make a gap" % ("..." + str(GAP)[-2:] if GAP else None))
before = hashlib.md5(open(db, "rb").read()).hexdigest()

s, p = get("/finance/physio/book/month")
check("W01 the month door answers Bhati", s == 200 and "Mahina" in p, "status %s" % s)
check("W02 no month asked = this month", s == 200 and pb.dt.date.fromisoformat(THIS + "-01").strftime("%B %Y") in p)
check("W03 the Mahina tab is marked on its own page", "<a class='tab on' href='/finance/physio/book/month'>Mahina</a>" in p)

bad, PAIRED = [], []
for ym in months:
    s, p = get("/finance/physio/book/month?ym=" + ym)
    rows, t = pb.s1066_month(c, ym)
    got = rows_of(p)
    if s != 200 or len(got) != len(rows):
        bad.append("%s rows %s/%s" % (ym, len(got), len(rows)))
        continue
    for (di, st, own), g in zip(rows, got):
        red, day, mine, rec, cls, pill, home = g
        w_pill, w_cls = pb.s1066_words(st)
        w_mine = ("%d · %s" % (own["n"], pb._r(own["cash"] + own["upi"]))) if own["n"] else "—"
        if st.get("pair"):
            PAIRED.append(di)
            w_mine = "%d · %s (Ravivaar %s ke saath)" % (st["b"]["n"], pb._r(st["b"]["cash"] + st["b"]["upi"]), st["pair"][8:10])
        w_rec = pb._r(st["r"]["cash"] + st["r"]["upi"]) if st["r"] else "—"
        if day != di or pill != pb._esc(w_pill) or cls != w_cls or mine != w_mine or rec != w_rec:
            bad.append("%s %s/%s/%s" % (di, pill, mine, rec))
        if bool(red) != (st["key"] in ("baaki", "differs", "split", "shut")):
            bad.append("%s red=%s key=%s" % (di, bool(red), st["key"]))
check("W04 every day, slips, reception and verdict = the module's own readers (all months)", not bad, "; ".join(bad[:4]))

s, p = get("/finance/physio/book/month?ym=" + rich)
rows, t = pb.s1066_month(c, rich)
check("W04b a Monday judged with its Sunday shows the slips the verdict compares", len(PAIRED) >= 1, "paired Mondays %d" % len(PAIRED))
foot = re.search(r"<tfoot><tr><td>Mahina</td><td class='r'>(\d+) · ([^<]*)</td><td class='r'>([^<]*)</td><td>(\d+) din mile · (\d+) din dekhne hain</td>", p)
nred = sum(1 for _d, st, _o in rows if st["key"] in ("baaki", "differs", "split", "shut"))
check("W05 the month line = s1066_month's tally; the red rows counted", bool(foot) and foot.groups() == (str(t["bn"]), pb._r(t["bp"]), pb._r(t["rec"]), str(t["ok"]), str(nred)),
      str(foot.groups() if foot else None))
hb = []
tv, tp = 0, 0
for (di, st, own), g in zip(rows, rows_of(p)):
    v = c.execute("SELECT COUNT(*) FROM physio_session s JOIN physio_course k ON k.id=s.course_id WHERE k.kind='home' AND s.day=? AND s.voided_at=''", (di,)).fetchone()[0]
    q = c.execute("SELECT COALESCE(SUM(p.amount_p),0) FROM physio_payment p JOIN physio_course k ON k.id=p.course_id WHERE k.kind='home' AND p.day=? AND p.voided_at=''", (di,)).fetchone()[0]
    tv, tp = tv + v, tp + q
    want = ((("%d" % v) if v else "") + ((" · %s mile" % pb._r(q)) if q else "")).strip(" ·") or "—"
    if g[6] != want:
        hb.append("%s %r/%r" % (di, g[6], want))
check("W06 Bhati sees Ghar: home visits + money each day = SQL", "<th>Ghar</th>" in p and not hb, "; ".join(hb[:3]))
check("W07 the Ghar month total", ("<td class='r'>%d · %s mile</td></tr></tfoot>" % (tv, pb._r(tp))) in p)
gaps = sorted(set(n for di, _s, _o in rows for n in pb.missing_slips(c, di)[0]))
check("W08a the scene's gap is named", GAP is None or GAP in gaps)
if gaps:
    check("W08 missing slip numbers inside a day = missing_slips", ("Chhooti slip number (din ke beech): %s" % ", ".join(str(x) for x in gaps[:30])) in p)
else:
    check("W08 no gap -> no gap line", "s1146gap" not in p)

s, p = get("/finance/physio/book/month?ym=" + rich, user="shivani")
check("W09 a clinic-only maker: no Ghar column, no Home visit tab", s == 200 and "<th>Ghar</th>" not in p and "tab=home" not in p
      and len(rows_of(p)) == len(rows) and all(g[6] == "" for g in rows_of(p)))
s, p = get("/finance/physio/book/month?ym=" + rich, user="manoj", roles=("checker",))
check("W10 the doctor (checker) sees Ghar and Report", s == 200 and "<th>Ghar</th>" in p and "/finance/physio/book/report" in p)

s, p = get("/finance/physio/book/month?ym=2020-01")
check("W11 a month before the floor -> the floor's month, no back arrow", pb.dt.date.fromisoformat(FLOOR + "-01").strftime("%B %Y") in p
      and "<span class='nv off'>&lsaquo;</span>" in p)
s, p = get("/finance/physio/book/month?ym=2099-12")
check("W12 a month after today -> this month, no forward arrow", pb.dt.date.fromisoformat(THIS + "-01").strftime("%B %Y") in p
      and "<span class='nv off'>&rsaquo;</span>" in p)
s, p = get("/finance/physio/book/month?ym=%3Cscript%3E")
check("W13 garbage -> this month, nothing echoed", s == 200 and "%3Cscript" not in p and "&lt;script" not in p
      and pb.dt.date.fromisoformat(THIS + "-01").strftime("%B %Y") in p)
prev = months[-2]
s, p = get("/finance/physio/book/month")
check("W14 the back arrow names last month", "href='/finance/physio/book/month?ym=%s' aria-label='pichhla mahina'" % prev in p)

s, p = get("/finance/physio/book/month?ym=%s&tab=baaki&msg=saved&err=patient" % rich)
check("W14b the month page carries no flash and marks only Mahina", p.count("Mahina</a>") == 1 and "tab bk on" not in p
      and "<div class='ok'>" not in p and "<div class='bad'>" not in p)
hc = con_get().execute("SELECT c.id FROM physio_course c WHERE c.kind='home' ORDER BY c.id LIMIT 1").fetchone()
if hc:
    s, p = get("/finance/physio/book/home/%d" % hc[0])
    check("W14c the home patient page carries Mahina once", s == 200 and p.count("/finance/physio/book/month'>Mahina</a>") == 1, "status %s" % s)
s, p = get("/finance/physio/book")
check("W15a Mahina once on the Clinic page", p.count("/finance/physio/book/month'>Mahina</a>") == 1)
check("W15 the Clinic page carries Mahina, just before Baaki din", s == 200 and re.search(
      r"href='/finance/physio/book/month'>Mahina</a><a class='tab bk", p) is not None and "<a class='tab' href='/finance/physio/book/month'>Mahina</a>" in p)
day = rows[0][0]
s, p = get("/finance/physio/book?day=" + day)
check("W16 a day link opens that day's sheet", s == 200 and "value='%s'" % day in p.replace('"', "'"))

check("W20 the pages write nothing (the copy's bytes unchanged)", before == hashlib.md5(open(db, "rb").read()).hexdigest())
c.execute("UPDATE setting SET value='0' WHERE key=?", (pb.ON_KEY,))
c.commit()
s, p = get("/finance/physio/book/month")
check("W17 switch off: a maker sees the closed line", s == 200 and pb.OFF_LINE in p and "s1146" not in p)
s, p = get("/finance/physio/book/month", user="manoj", roles=("checker",))
check("W18 switch off: the doctor still sees the table", s == 200 and "<th>Milaan</th>" in p)
c.execute("UPDATE setting SET value='1' WHERE key=?", (pb.ON_KEY,))
c.commit()
WHO["deny"] = True
s, p = get("/finance/physio/book/month")
WHO["deny"] = False
check("W19 no login on the unit -> 403", s == 403 and "<th>Milaan</th>" not in p)
c.close()
check("W21 the mount line", "physio_book mounted S1146" in err.getvalue(), err.getvalue().strip()[-80:])
print("RESULT S1146 %d/%d" % (OK, ALL))

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1759.py -- S1759_NK_BANK_UPI (NK Pathology, S829, 31-Dec-2026). The real pages of $FIN on COPIES of finance.db ($DB) and lab.db ($LABDB), every lab module mounted as on
the server (lab_door.init). The files before the kit are the control. Prints figures, days and counts only, never a name. KEEP=<folder>: also writes the pages with totals only."""
import collections, glob, io, json, os, re, sqlite3, subprocess, sys, time, zipfile
FIN, DB, LABDB, ASSETS, TMP, STMT = (os.environ[k] for k in ("FIN", "DB", "LABDB", "ASSETS", "TMP", "STMT"))
BOX = os.path.join(TMP, "home", "cache", "month"); os.makedirs(BOX, exist_ok=True)
os.environ.update(FINANCE_DB=DB, FIN_DB=DB, LAB_DB=LABDB, LAB_HOME=os.path.join(TMP, "home"), LAB_ASSETS_DB=ASSETS, ASSETS_DB=ASSETS, FEED_LOCK=os.path.join(TMP, "lock"), LAB_MONTH_BUDGET="300")
sys.path.insert(0, FIN); os.chdir(TMP)
R, TOTAL, T0 = [], 20, [time.time()]
OLD = dict((os.path.basename(p)[:10], json.load(open(p, encoding="utf-8"))["day"]) for p in glob.glob(BOX + "/20*.json"))                   # the days as the live files read them


def ok(n, c, why=""):
    R.append(bool(c)); d, T0[0] = time.time() - T0[0], time.time(); print(("green " if c else "RED   ") + n + ("  [%.0f s]" % d if d > 2 else "") + ("" if c else "  " + str(why)[:420]), flush=True)


def end():
    while len(R) < TOTAL: ok("W%02d not reached" % (len(R) + 1), False)
    print("%d of %d green" % (sum(R), len(R))); sys.exit(0)


near = lambda a, b, d=1.01: abs(a - b) <= d                                # noqa: E731
FILE = dict((x[:10], float(x[11:])) for x in open(STMT, encoding="utf-8").read().split("\n") if x)
B = os.path.join(FIN, "lab_bankupi.py")
if os.path.exists(B):
    out = [subprocess.run([sys.executable, "-B", B, "load", STMT, DB], capture_output=True, text=True).stdout.strip() for _i in (1, 2)]
else:
    out = ["", ""]
x = sqlite3.connect(DB); kept = dict((d, p / 100.0) for d, p in x.execute("SELECT day, amount_p FROM lab_bank_day")) if x.execute("SELECT 1 FROM sqlite_master WHERE name='lab_bank_day'").fetchone() else {}
ok("W01 the statement's %d day totals are in, and a second load writes nothing" % len(FILE), kept == FILE and out[1].endswith(" 0 written"), (len(kept), out))
REP = dict((d, p / 100.0) for d, p in x.execute("SELECT txn_date, SUM(amount_p) FROM upi_txn WHERE unit='lab' GROUP BY 1"))
both = [d for d in REP if d in FILE]
ok("W02 the bank's daily report and the statement agree on every day both have (%d days)" % len(both), len(both) > 140 and not [d for d in both if not near(REP[d], FILE[d], 0.01)], "")

from flask import Flask
import lab_staff as LS
me = {"u": "manoj"}


def db():
    c = sqlite3.connect(DB); c.row_factory = sqlite3.Row; return c


LS._fin_db = db; LS.user = lambda: me["u"]; LS.is_owner = lambda u=None: (me["u"] if u is None else u) == "manoj"
import group_revenue as G, lab_door, lab_journey as J, lab_journey_web as W, lab_month as LM
app = Flask("fin"); lab_door.init(app, db); G.init(app, db, lambda *a, **k: (dict(user=me["u"], roles=["checker"]), None))
cl = app.test_client(); URL = "/finance/lab/month"
get = lambda p: cl.get(p).get_data(as_text=True)                           # noqa: E731
num = lambda s: int(re.sub(r"[^0-9]", "", re.sub(r"<[^>]+>", "", s)) or 0) * (-1 if "−" in s else 1)                                       # noqa: E731
txt = lambda h: re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h))            # noqa: E731
sec = lambda h, i: (re.search(r"<section[^>]*id=%s>.*?</section>" % i, h, re.S) or [""])[0]                                               # noqa: E731
ms = LM.months(); CUR, t = ms[-1], J.today()
c = sqlite3.connect("file:%s?mode=ro" % LABDB, uri=True)
with app.test_request_context("/"):
    D, left = LM.days(c, [d for m in ms for d in LM.span(m)]); M = dict((m, LM.whole(c, D, m)) for m in ms)
BANK = dict(FILE); BANK.update(REP)
ent = dict((d, round(sum(r["u"] for r in D[d]["rows"]) + D[d]["late"][1], 2)) for d in D)
want = dict((m, round(sum(BANK.get(d, ent[d]) for d in D if d[:7] == m), 2)) for m in ms)
bad = [(m, M[m]["upi"], want[m]) for m in ms if not near(M[m]["upi"], want[m], 0.01)]
ok("W03 every month's UPI is the bank's figure, and what was entered only on days the bank has not reported", not bad and left == 0, bad)
print("       " + " . ".join("%s %d" % (m[5:], M[m]["upi"]) for m in ms))
bad = [m for m in ms if not near(M[m].get("upi_in", -1), sum(ent[d] for d in D if d[:7] == m), 0.01)]
ok("W04 what reception entered stands beside it", not bad, bad)
fresh = dict((d, LM.read_day(c, d)) for d in OLD if d < t)
if hasattr(W, "_own_day"):                                                 # the same rows as the live files read them: the one new rule off (a day kept on the disk may be older than reception's last entry)
    f1 = W._own_day; W._own_day = lambda *a: (0.0, []); OLD = dict((d, LM.read_day(c, d)) for d in fresh); W._own_day = f1
else:
    OLD = fresh
s = lambda q, k, i: round(sum(r[k] for r in q["rows"]) + q["late"][i], 2)  # noqa: E731
dif = [(d, round(s(fresh[d], "u", 1) - s(OLD[d], "u", 1), 2), round(s(fresh[d], "ca", 0) - s(OLD[d], "ca", 0), 2)) for d in sorted(fresh) if (s(fresh[d], "u", 1), s(fresh[d], "ca", 0)) != (s(OLD[d], "u", 1), s(OLD[d], "ca", 0))]
ok("W05 read afresh, %d days: only the payment counted twice goes (3,360 on 27-Dec); every other late payment stays" % len(fresh), dif == [("2026-12-27", -3360.0, 0.0)], dif)
ok("W06 the days kept on the disk say the same as the days read afresh", not [d for d in fresh if D[d]["late"] != fresh[d]["late"]], [d for d in fresh if D[d]["late"] != fresh[d]["late"]])
O = dict(OLD); O.update((d, D[d]) for d in D if d not in O)
with app.test_request_context("/"):
    was = dict((m, LM.whole(c, O, m)) for m in ms)
bad = [(m, k) for m in ms for k in ("net", "lab_after", "dth_net", "cash") if not near(M[m][k], was[m][k], 0.01)]
ok("W07 the work done, the centres' part and the cash are as before in every month", not bad, bad)
H = get(URL + "?m=2026-04"); a = re.search(r"<span>Money in: UPI</span><b>(.*?)</b><span>(.*?)</span>", H)
ok("W08 My revenue, April: the bank's 76,100, 'by the bank; entered 71,470'", a and num(a[1]) == 76100 and a[2] == "by the bank; entered 71,470" and "UPI entered ₹" in H, a and a.groups())
H = get(URL + "?m=" + CUR); a = re.search(r"<span>Money in: UPI</span><b>(.*?)</b><span>(.*?)</span>", H)
wait = [d for d in D if d[:7] == CUR and d not in BANK and ent[d]]
ok("W09 My revenue, this month: a day not reported yet is taken as entered, and it says so", a and near(num(a[1]), want[CUR]) and ("as entered" in a[2]) == bool(wait), (a and a.groups(), wait))
Yh = get(URL + "/year"); hd = re.findall(r"<th[^>]*>(.*?)</th>", Yh); i = hd.index("UPI by the bank ₹") if "UPI by the bank ₹" in hd else 0
rw = dict((m, re.findall(r"<td[^>]*>(.*?)</td>", re.search(r"<a href='/finance/lab/month\?m=%s'>.*?</tr>" % m, Yh, re.S)[0])) for m in ms)
ok("W10 The year: both columns, month by month", i and all(near(num(rw[m][i - 1]), want[m]) and near(num(rw[m][i]), M[m]["upi_in"]) for m in ms), hd)
z = zipfile.ZipFile(io.BytesIO(cl.get(URL + "/year.xlsx").data)); sh = "".join(z.read(n).decode("utf-8") for n in z.namelist() if n.endswith(".xml"))
ok("W11 its Excel: both columns", "UPI by the bank" in sh and "UPI entered" in sh and "76100" in sh and "71470" in sh, "")
bad = []
for m in ("2026-04", "2026-06", CUR):
    w = get(URL + "/work?m=" + m); w = w[w.find("4 · Money received"):]
    got = dict((d, (num(u), num(b) if re.sub(r"<[^>]+>", "", b).strip() else None)) for d, _ca, u, b in re.findall(r"statement\?d=(\d{4}-\d\d-\d\d)'>[^<]*</a></td><td class=r>(.*?)</td><td class=r>(.*?)</td><td class=r>(.*?)</td>", w))
    bad += [(d, got.get(d)) for d in LM.span(m) if (ent[d] or BANK.get(d)) and (d not in got or not near(got[d][0], ent[d]) or (got[d][1] is None) != (d not in BANK) or (d in BANK and not near(got[d][1], BANK[d])))]
    tot = re.search(r"<tr class=to>(.*?)</tr>", w, re.S)[1]; tot = [num(v) for v in re.findall(r"<td class=r>(.*?)</td>", tot)]
    if not (near(tot[1], M[m].get("upi_in", -1)) and near(tot[2], sum(BANK.get(d, 0) for d in LM.span(m)))): bad.append((m, tot))
ok("W12 The month's work: every day's entered and bank figure, and the totals (April, June, this month)", not bad, bad[:6])
H = get(URL + "/dashboard?m=" + CUR); U = dict((m, (num(p), num(q))) for m, p, q in re.findall(r"work\?m=(\d{4}-\d\d)'>[^<]*</a></td><td class=r>(.*?)</td><td class=r>(.*?)</td>", sec(H, "upi")))
bad = [m for m in ms if m not in U or not near(U[m][0], sum(ent[d] for d in D if d[:7] == m and d in BANK)) or not near(U[m][1], sum(BANK[d] for d in D if d[:7] == m and d in BANK))]
ok("W13 the dashboard: the tile by the bank, and all months from April beside what was entered", not bad and "UPI %s by the bank" % LM.inr(want[CUR]) in H, (bad, U))
g = get("/finance/group/lab?m=2026-04") or ""
ok("W14 the Group revenue lab page has April's UPI by the bank", "UPI 76,100" in txt(g), txt(g)[:200])
P = get("/finance/lab/statement?d=2026-12-27") + get("/finance/lab/b/money?d=2026-12-27")
with app.test_request_context("/"):
    c2 = J.con(); st = dict((d, W.statement_data(c2, d)) for d in ("2026-12-26", "2026-12-27", "2026-04-22")); c2.close()
ok("W15 the day statement: 27-Dec without the second 3,360, 26-Dec with the one, 22-Apr with its late 1,600", near(st["2026-12-27"]["upi"], ent["2026-12-27"]) and near(st["2026-12-26"]["upi"], ent["2026-12-26"]) and 1600 in [p["upi"] for p in st["2026-04-22"]["bals"]]
   and 3360 not in [p["upi"] for p in st["2026-12-27"]["bals"]] and "Traceback" not in P, [[p["upi"] for p in v["bals"]] for v in st.values()])
# the same bill, made up: reception had entered only a part of it on the bill's day, so the rest is a real late payment; then nothing entered: all of it is
e = sqlite3.connect(LABDB); e.row_factory = sqlite3.Row
key = e.execute("SELECT s.id, s.upi, s.balance FROM lm_receipt_user r JOIN lab_match k ON k.bkey=r.source||'|'||r.refno JOIN lab_sample s ON s.id=k.sample_id WHERE substr(r.rdate,1,10)='2026-12-27' AND s.day='2026-12-26' AND s.upi=3360 AND r.amount=3360").fetchone()
seen = []
for u, b in ((1000, 2360), (0, 3360)):
    e.execute("UPDATE lab_sample SET upi=?, balance=? WHERE id=?", (u, b, key["id"])); e.commit()
    with app.test_request_context("/"):
        c2 = J.con(); L2 = W._late_lines(c2, "2026-12-27", J.payments_on(c2, "2026-12-27")); r2 = LM.read_day(c2, "2026-12-26"); c2.close()
    seen.append((round(sum(p["cash"] + p["upi"] for p in L2), 2)))
mk = LM.marks(e, "2026-12-27", "2026-12-27").get("2026-12-27")
e.execute("UPDATE lab_sample SET upi=?, balance=? WHERE id=?", (key["upi"], key["balance"], key["id"])); e.commit()
ok("W16 a part entered on the bill's day: only the rest is a late payment; nothing entered: all of it", len(seen) == 2 and seen[1] - seen[0] == 1000 and seen[1] >= 3360, seen)
ok("W17 a change of reception's entry on the bill's day makes the later day be read again", mk != LM.marks(e, "2026-12-27", "2026-12-27").get("2026-12-27"), "")
x.execute("CREATE TABLE IF NOT EXISTS lab_bank_day (day TEXT PRIMARY KEY, amount_p INTEGER NOT NULL, source TEXT NOT NULL, who TEXT, at TEXT NOT NULL)")
keep = x.execute("SELECT * FROM lab_bank_day").fetchall()
x.execute("UPDATE lab_bank_day SET amount_p=amount_p+77700 WHERE day IN ('2026-07-05','2026-04-05')"); x.commit()
with app.test_request_context("/"): j, a4 = LM.whole(c, D, "2026-07")["upi"], LM.whole(c, D, "2026-04")["upi"]
ok("W18 the daily report wins over the statement; without one the statement's figure counts", near(j, want["2026-07"], 0.01) and near(a4, 76100 + 777, 0.01), (j, a4))
x.execute("UPDATE lab_bank_day SET amount_p=amount_p-77700 WHERE day IN ('2026-07-05','2026-04-05')"); x.commit()
f0 = LS._fin_db; LS._fin_db = lambda: (_ for _ in ()).throw(RuntimeError("closed")); rr = [cl.get(URL + p) for p in ("?m=2026-07", "/work?m=2026-07")]; LS._fin_db = f0
ok("W19 the bank's figures cannot be read: the pages open, and say the UPI is as entered", all(q.status_code == 200 for q in rr) and "as entered, the bank&#x27;s figure is not in yet" in rr[0].get_data(as_text=True).replace("bank's figure", "bank&#x27;s figure") and "59,500" in rr[0].get_data(as_text=True), [q.status_code for q in rr])
KEEP = os.environ.get("KEEP")
pages = {"rev": get(URL + "?m=" + CUR), "year": Yh, "dash": H, "work": get(URL + "/work?m=2026-06")}
if KEEP:
    for k in pages: open(os.path.join(KEEP, k + ".html"), "w", encoding="utf-8").write(pages[k])
names = set(r["name"] for d in D for r in D[d]["rows"] if len(r["name"]) > 6)
me["u"] = "vikky"; shut = [cl.get(URL + p).status_code for p in ("", "/year", "/work", "/dashboard")]; me["u"] = "manoj"
ok("W20 any other login is refused, and no patient's name stands on the year, the dashboard or this month's page", shut == [403] * 4 and not [n for n in names if n in pages["year"] or n in H] and M[CUR].get("upi_bk"), shut)
end()

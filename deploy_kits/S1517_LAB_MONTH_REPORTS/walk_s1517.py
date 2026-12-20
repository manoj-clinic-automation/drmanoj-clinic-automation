#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1517.py <folder with the new lab files> <finance folder> <lab folder> <scratch folder>  [W1517_MUTANTS=m1,m2 ...]
S1517_LAB_MONTH_REPORTS (NK Pathology, session 747, 20-Dec-2026). Two parts, each in its own process, on copies only:
  MADE   a made-up year (eight months, every kind of bill, balances, a discount, sugar, the bank, the register) whose totals are worked out here by hand and by plain SQL
  LIVE   a copy of <lab folder>/lab.db: every day since 1-Apr read once; the months against the day statements and against plain SQL on Labmate's bills; every page opened
Then mutants of lab_month.py on the MADE part: each must go red. Counts only, never a name or an amount. Last lines: MUTANTS red/n . WALK ok/n."""
import datetime as dt
import io
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import time
import zipfile

MUT = {  # name: (what is in the file, what the mutant has)
    "m1": ("net = got + r[\"bal\"] if w else float(b.get(\"net\") or 0)", "net = got + r[\"bal\"]"),                      # the due left out of the revenue
    "m2": ("return max(0.0, 100.0 - figure(K_DTH, m)) / 100.0", "return 1.0"),                                             # DTH's share not taken off
    "m3": ("if x.get(\"mark\") == m:", "if True:"),                                                                       # a changed day never read again
    "m4": ("return LS.is_owner(u) or (bool(u) and shared() and u in W.desk_logins())", "return bool(u)"),                  # open to every login
    "m5": ("xs = {a: v} if a == \"0000-00\" else dict([x for x in dated(key) if x[0] < a] + [(a, v)])", "xs = {\"0000-00\": v}"),    # a change rewrites the past months
}


def mount(folder, fin, lab, tmp, fdb):
    os.environ.update(LAB_HOME=tmp, LAB_DB=os.path.join(tmp, "lab.db"), LAB_DTH_DB=os.path.join(tmp, "dth", "lab.db"), FIN_DB=fdb, LAB_PUSH_STUB=os.path.join(tmp, "p.jsonl"), LAB_DELTA_SPAWN="0",
                      LAB_MASTERS_SRC=os.environ.get("LAB_MASTERS_SRC", os.path.join(lab, "masters", "masters_sources.json")))
    os.environ.setdefault("HOME_FRAME", "/root/portal/home_frame.py")
    sys.path.insert(0, fin)
    sys.path.insert(0, folder)
    f = sqlite3.connect(fdb, timeout=10, check_same_thread=False)
    who = {"user": "manoj"}
    fa = type(sys)("finance_app")
    fa.current_user = lambda: {"user": who["user"]} if who["user"] else {}
    sys.modules["finance_app"] = fa
    from flask import Flask
    import lab_door
    app = Flask("w1517")
    lab_door.init(app, lambda: f)
    bad = ["%s not mounted" % k for k in vars(lab_door) if k.endswith("_FAILED") and vars(lab_door)[k]]
    return app.test_client(), who, f, bad


def fin_copy(fin, tmp, seed=()):
    """A small finance.db of our own: the settings, the bank's UPI lines of the lab (day and amount only)."""
    p = os.path.join(tmp, "finance.db")
    x = sqlite3.connect(p)
    x.execute("CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT, note TEXT)")
    x.execute("CREATE TABLE upi_txn (unit TEXT, txn_date TEXT, amount_p INTEGER)")
    a = sqlite3.connect("file:%s?mode=ro" % os.environ.get("FIN_DB", os.path.join(fin, "finance.db")), uri=True, timeout=20)
    x.executemany("INSERT OR REPLACE INTO setting (key, value) VALUES (?,?)", a.execute("SELECT key, value FROM setting").fetchall())
    if a.execute("SELECT 1 FROM sqlite_master WHERE name='upi_txn'").fetchone() and not seed:
        x.executemany("INSERT INTO upi_txn VALUES ('lab',?,?)", a.execute("SELECT txn_date, amount_p FROM upi_txn WHERE unit='lab'").fetchall())
    x.executemany("INSERT INTO upi_txn VALUES ('lab',?,?)", seed)
    a.close()
    x.execute("DELETE FROM setting WHERE key LIKE 'lab.month.%'")
    x.commit()
    x.close()
    return p


def copy_db(a, b):
    x, y = sqlite3.connect("file:%s?mode=ro" % a, uri=True, timeout=30), sqlite3.connect(b)
    x.backup(y)
    x.close()
    y.close()


def warm(cl, path, tries=200):
    """Opened again while it is still reading the older days; (the response, how many openings)."""
    for n in range(1, tries + 1):
        r = cl.get(path)
        if b"Reading the older days" not in r.data:
            return r, n
    return r, tries


def figs(h):
    """Every figure of the page, as numbers (1,23,456 -> 123456)."""
    return [int(x.replace(",", "").replace("− ", "-")) for x in re.findall(r"(?:− )?\d[\d,]*", re.sub(r"<[^>]+>", " ", h))]


def row(h, first):
    """The figures of the table row whose first cell says `first`."""
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", h, re.S):
        c = [re.sub(r"<[^>]+>", "", x).strip() for x in re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S)]
        if c and c[0] == first:
            return [int(x.replace(",", "").replace("− ", "-")) if re.match(r"^(− )?[\d,]+$", x) else x for x in c[1:]]
    return None


def made(folder, fin, lab, tmp):
    os.makedirs(os.path.join(tmp, "dth"))
    copy_db(os.path.join(lab, "lab.db"), os.path.join(tmp, "lab.db"))
    L = sqlite3.connect(os.path.join(tmp, "lab.db"))
    for t in ("bills", "bill_tests", "lm_receipt_user", "lab_sample", "lab_event", "lab_match", "lab_bal", "staff_balance", "lm_activity", "admissions", "lab_home_visit", "lab_booking"):
        if L.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (t,)).fetchone():
            L.execute("DELETE FROM %s" % t)
    cols = [r[1] for r in L.execute("PRAGMA table_info(bills)")]
    if not L.execute("SELECT 1 FROM sqlite_master WHERE name='lm_receipt_user'").fetchone():
        L.execute("CREATE TABLE lm_receipt_user (source TEXT, refno TEXT, rdate TEXT, amount REAL, mode TEXT, cancelled INTEGER)")
    rcol = [r[1] for r in L.execute("PRAGMA table_info(lm_receipt_user)")]
    if not L.execute("SELECT 1 FROM sqlite_master WHERE name='admissions'").fetchone():
        L.execute("CREATE TABLE admissions (id INTEGER PRIMARY KEY, fy TEXT, scheme TEXT, sno INTEGER, month TEXT, name TEXT, doctor TEXT, doa TEXT, dod TEXT, ipd TEXT, uhid TEXT, amount REAL, paid_month TEXT, source TEXT)")
    D = sqlite3.connect(os.path.join(tmp, "dth", "lab.db"))
    D.execute("CREATE TABLE bills (%s)" % ", ".join(cols))
    n, want = [0], {}
    IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
    today = dt.datetime.now(IST).date()
    ms = []
    y, m = 2026, 4
    while (y, m) <= (today.year, today.month):
        ms.append("%04d-%02d" % (y, m))
        y, m = (y, m + 1) if m < 12 else (y + 1, 1)
    this = ms[-1]

    def bill(db, src, day, srl, co, ref, ch, disc, cash, upi, cancelled=0):
        n[0] += 1
        r, net = "W%05d" % n[0], ch - disc
        v = dict((k, None) for k in cols)
        v.update(source=src, refno=r, bill_date=day + " 10:00:00", srlno=str(srl), name="MADE UP %d" % n[0], age="40 Yr.", sex="F", refby=ref, company=co, p_charge=ch, disc=disc, net=net, receipt=cash + upi, bal=net - cash - upi,
                 cancelled=cancelled, raw="{}", asof=day + " 23:00:00", fy="2026-27")
        db.execute("INSERT INTO bills (%s) VALUES (%s)" % (", ".join(cols), ",".join("?" * len(cols))), [v[k] for k in cols])
        if upi:
            w = dict((k, None) for k in rcol)
            w.update(source=src, refno=r, rdate=day + " 10:05:00", amount=upi, mode="8", cancelled=0)
            if "id" in rcol:
                w["id"] = n[0]
            L.execute("INSERT INTO lm_receipt_user (%s) VALUES (%s)" % (", ".join(rcol), ",".join("?" * len(rcol))), [w[k] for k in rcol])
        return src + "|" + r
    me, rao, lal = "MANOJ KUMAR AGARWAL, M.B.B.S., M.S.", "KAVITA RAO, M.D.", "P.K. LAL, M.D."
    bank, last = [], {}
    for i, m in enumerate(ms):
        d, k = m + "-01", i + 1
        last[m] = bill(L, "labpc", d, 1, "1 NKP", me, 1000 * k, 300 * k, 700 * k, 0)                                    # his: discount 300 k, paid in cash
        bill(L, "labpc", d, 2, "1 NKP", me, 500, 0, 0, 500)                                                            # his: UPI
        for j in range(3):
            bill(L, "labpc", d, 3 + j, "1 NKP", rao, 400, 50, 100, 0)                                                 # 250 still due on each
        bill(L, "labpc", d, 6, "1 NKP", lal, 220, 20, 200, 0)                                                         # few: under Other doctors
        bill(L, "labpc", d, 7, "1 NKP", "SELF", 150, 0, 150, 0)
        bill(L, "labpc", d, 8, "1 NKP", "SELF", 9999, 0, 9999, 0, cancelled=1)                                         # cancelled: counts nowhere
        bill(L, "labpc", d, 9, "DTH AYUSHMAN", me, 1000, 0, 0, 0)
        bill(L, "labpc", d, 10, "DTH CASHLESS TPA", me, 500, 0, 0, 0)
        bill(L, "labpc", d, 11, "DTH OPD", me, 300, 0, 0, 0)
        bill(L, "labpc", d, 12, "DTH IPD CASH", me, 200, 0, 0, 0)
        bill(L, "labpc", d, 8001, "DTH AYUSHMAN", "", 0, 0, 0, 0)
        for j in range(4):
            bill(D, "dthpc", d, 8001 + j, "DTH AYUSHMAN", "", 0, 0, 0, 0)
        if i % 2 == 0:
            bank.append((d, 50000))
        want[m] = {"ch": 1000 * k + 500 + 1200 + 220 + 150, "di": 300 * k + 150 + 20, "net": 700 * k + 500 + 1050 + 200 + 150, "mine": 700 * k + 500, "cash": 700 * k + 300 + 200 + 150, "upi": 500, "due": 750, "dth": 2000, "sugar": 5}
    L.executemany("INSERT INTO admissions (fy, scheme, month, name, doa, amount, paid_month, source) VALUES (?,?,?,?,?,?,?,'excel')", [
        ("2026-27", "ayushman", "2026-04", "A", "2026-04-03", 1000, ""), ("2026-27", "tpa", "2026-04", "B", "2026-04-04", 500, None), ("2026-27", "ayushman", "2026-05", "C", "2026-05-03", 700, "Aug-26"),
        ("2025-26", "ayushman", "2025-11", "D", "2025-11-03", 300, "")])
    L.commit()
    L.close()
    D.commit()
    D.close()
    fdb = fin_copy(fin, tmp, bank)
    cl, who, f, bad = mount(folder, fin, lab, tmp, fdb)
    B, ok = "/finance/lab/month", {}
    ok["mounted"] = not bad
    r, _n = warm(cl, B + "/year")
    Y = r.get_data(as_text=True)
    MN = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December")
    cur = [m for m in ms if m >= ("%d-04" % (int(this[:4]) - (int(this[5:]) < 4)))]
    for m in cur:
        w = want[m]
        ours = [w["net"] + 1250, w["mine"], w["net"], 1200, 50, w["di"], w["cash"], w["upi"]]
        ok["year: %s" % m] = row(Y, MN[int(m[5:]) - 1]) == ours
    ok["year: the total is the months'"] = (row(Y, "Year so far") or [0] * 8)[0] == sum(want[m]["net"] + 1250 for m in cur)
    for m in (ms[0], this):
        w = want[m]
        h = cl.get(B + "?m=" + m).get_data(as_text=True)
        ok["revenue %s: the lab's total" % m] = row(h, "Lab total") == [7, w["ch"], w["di"], w["net"], w["cash"], w["upi"], w["due"]]
        ok["revenue %s: a doctor" % m] = row(h, "Dr Kavita Rao") == [3, 1200, 150, 1050, 300, 0, 750]
        ok["revenue %s: few patients go under Other doctors" % m] = row(h, "Other doctors (1)") == [1, 220, 20, 200, 200, 0, 0]
        ok["revenue %s: DTH" % m] = (row(h, "DTH") or [0, 0, 0])[1:] == [2050, 1250] and row(h, "Ayushman") == [1, 1000, 600]
        ok["revenue %s: net revenue" % m] = row(h, "Net revenue") == [w["net"] + 1250]
        ok["revenue %s: says what is not taken off" % m] = "Not taken off in these figures" in h
    h = cl.get(B + "/work?m=" + ms[0]).get_data(as_text=True)
    ok["work: the bank says the same"] = "<span class=ok>same</span>" in h and row(h, "All work") == [4 + 5 + 7, 5 + 0, 2000 + 50 + want[ms[0]]["net"]]
    h = cl.get(B + "/work?m=" + ms[1]).get_data(as_text=True)
    ok["work: a day the bank has nothing of is said so"] = "no bank record of this day" in h
    h = cl.get(B + "/patients?m=" + ms[0]).get_data(as_text=True)
    ok["patients: all seven, nothing to edit"] = len(re.findall(r"MADE UP \d+", h)) == 7 and "<input" not in h and "contenteditable" not in h
    x = cl.get(B + "/patients.xlsx?m=" + ms[0])
    z = zipfile.ZipFile(io.BytesIO(x.data)).read("xl/worksheets/sheet1.xml").decode()
    ok["patients: the Excel holds the seven and the total"] = z.count("MADE UP") == 7 and ">%d<" % want[ms[0]]["net"] in z.replace(".0<", "<")
    x = cl.get(B + "/year.xlsx")
    ok["year: the Excel opens"] = x.status_code == 200 and len(zipfile.ZipFile(io.BytesIO(x.data)).namelist()) > 4
    h = cl.get(B + "/due").get_data(as_text=True)
    if fy_of(this) == "2026-27":
        ok["due: this year and the old one apart"] = row(h, "This year") == [1, 1000, 1, 500, 1500, 900] and row(h, "Old pendency") == [1, 300, 0, 0, 300, 180] and "August 2026" in h
    # who sees them
    for u in ("shivani", "ranjit", "sandeep", "bhawna", ""):
        who["user"] = u
        ok["closed to %s" % (u or "nobody")] = [cl.get(B + p).status_code for p in ("", "/year", "/year.xlsx", "/work", "/patients", "/patients.xlsx", "/due", "/settings")] == [403] * 8 and cl.post(B + "/do", json={"share": 1}).status_code == 403
    who["user"] = "manoj"
    ok["the switch shows them to Dr Bhawna"] = cl.post(B + "/do", json={"share": 1}).get_json()["ok"]
    who["user"] = "bhawna"
    ok["she sees, she cannot set"] = cl.get(B).status_code == 200 and cl.get(B + "/settings").status_code == 403 and cl.post(B + "/do", json={"share": 0}).status_code == 403
    who["user"] = "manoj"
    cl.post(B + "/do", json={"share": 0})
    # a figure changed from a month on leaves the months before it
    a, b = ms[0], this
    before = row(cl.get(B + "?m=" + a).get_data(as_text=True), "Net revenue")
    ok["sugar 12 from this month"] = cl.post(B + "/do", json={"key": "lab.month.sugar", "value": "12", "from": b}).get_json()["ok"] and row(cl.get(B + "?m=" + b).get_data(as_text=True), "Net revenue") == [want[b]["net"] + 1260]
    ok["DTH keeps 50 from this month"] = cl.post(B + "/do", json={"key": "lab.month.dth_keeps", "value": "50", "from": b}).get_json()["ok"] and row(cl.get(B + "?m=" + b).get_data(as_text=True), "Net revenue") == [want[b]["net"] + 1060]
    ok["the months before are as they were"] = a == b or row(cl.get(B + "?m=" + a).get_data(as_text=True), "Net revenue") == before
    ok["a wrong figure is refused"] = [cl.post(B + "/do", json=j).status_code for j in ({"key": "lab.month.dth_keeps", "value": "140", "from": b}, {"key": "lab.month.sugar", "value": "x", "from": b}, {"key": "darpan.owners", "value": "1", "from": b})] == [400] * 3
    # a bill of an old day corrected in Labmate: that day is read again
    L = sqlite3.connect(os.path.join(tmp, "lab.db"))
    L.execute("UPDATE bills SET net=net+100, bal=bal+100, p_charge=p_charge+100 WHERE refno=?", (last[ms[0]].split("|")[1],))
    L.commit()
    ok["an old bill corrected in Labmate is seen"] = (row(cl.get(B + "?m=" + ms[0]).get_data(as_text=True), "Lab total") or [0] * 4)[3] == want[ms[0]]["net"] + 100
    L.close()
    if os.environ.get("W1517_OUT"):                                        # the made-up pages, to be looked at
        for i, p in enumerate(("", "/year", "/work", "/patients", "/due", "/settings")):
            with open(os.path.join(os.environ["W1517_OUT"], "p%d.html" % i), "wb") as fh:
                fh.write(cl.get(B + p).data)
    h = cl.get("/finance/lab/me").get_data(as_text=True)
    ok["his NK page has the button"] = "href=\"/finance/lab/month\"" in h
    return ok


def fy_of(m):
    y = int(m[:4]) - (int(m[5:7]) < 4)
    return "%d-%02d" % (y, (y + 1) % 100)


def live(folder, fin, lab, tmp):
    os.makedirs(os.path.join(tmp, "dth"))
    copy_db(os.path.join(lab, "lab.db"), os.path.join(tmp, "lab.db"))
    if os.path.isfile(os.path.join(lab, "dth", "lab.db")):
        copy_db(os.path.join(lab, "dth", "lab.db"), os.path.join(tmp, "dth", "lab.db"))
    fdb = fin_copy(fin, tmp)
    cl, who, f, bad = mount(folder, fin, lab, tmp, fdb)
    import lab_journey as J
    import lab_journey_web as W
    import lab_month as M
    ok, B = {"mounted": not bad}, "/finance/lab/month"
    t = time.time()
    r, n = warm(cl, B + "/year")
    first = time.time() - t
    t = time.time()
    r = cl.get(B + "/year")
    again = time.time() - t
    ok["the year opens"] = r.status_code == 200 and b"Reading the older days" not in r.data
    ok["the year, opened again, within 6 s"] = again < 6
    c = J.con()
    try:
        want = [d for m in M.months() for d in M.span(m)]
        M.BUDGET = 900
        D, left = M.days(c, want)
        ok["every day is read"] = left == 0 and len(D) == len(want)
        off = []                                                           # against the day statements: the last 40 days and one day in seven before
        for i, d in enumerate(want):
            if i < len(want) - 40 and i % 7:
                continue
            S, x = W.statement_data(c, d), D[d]
            a = (round(S["cash"]), round(S["upi"]), round(S["tot"]["dth"]), len(S["rows"]), round(S["tot"]["disc"]), S["sugar_lab"] + (S["sugar_dth"] or 0))
            b = (round(sum(r["ca"] for r in x["rows"]) + x["late"][0]), round(sum(r["u"] for r in x["rows"]) + x["late"][1]), round(sum(r["dth"] for r in x["rows"])), len(x["rows"]), round(sum(r["di"] for r in x["rows"])), sum(x["sugar"]))
            if a != b:
                off.append(d)
        ok["the days are the day statements' (%d not)" % len(off)] = not off
        own = set(r[0] for r in c.execute("SELECT DISTINCT substr(b.bill_date,1,10) FROM lab_bal l JOIN bills b ON l.bkey=b.source||'|'||b.refno")) if J.has(c, "lab_bal") else set()
        off = []                                                           # against plain SQL on Labmate's bills, the days our own ledger has touched left out
        for d in want[:-3]:
            if d in own:
                continue
            q = [(s, n_ or 0) for s, n_ in c.execute("SELECT srlno, net FROM bills WHERE source=? AND cancelled=0 AND substr(bill_date,1,10)=?", (J.MACHINE, d)) if not J.is_bulk(s)]
            if abs(sum(x[1] for x in q) - sum(r["net"] for r in D[d]["rows"] if not r["w"])) > 0.5 or len(q) != sum(1 for r in D[d]["rows"] if not r["w"]):
                off.append(d)
        ok["the days are Labmate's bills (%d not)" % len(off)] = not off
        ms = [M.month(D, m) for m in M.months()]
        ok["every source together is the month"] = all(abs(sum(t["net"] for _w, _k, t in x["src"]) - x["lab"]["net"]) < 0.01 and sum(t["bills"] for _w, _k, t in x["src"]) == x["lab"]["bills"] for x in ms)
    finally:
        c.close()
    codes = []
    for m in M.months():
        for p in ("", "/work", "/patients"):
            codes.append(cl.get("%s%s?m=%s" % (B, p, m)).status_code)
    for p in ("/due", "/settings", "/year.xlsx", "/patients.xlsx", "/patients?s=AYUSHMAN", "/patients?s=*other"):
        codes.append(cl.get(B + p).status_code)
    ok["every page of every month opens"] = set(codes) == {200}
    who["user"] = "shivani"
    ok["closed to reception"] = cl.get(B).status_code == 403
    print("LIVE %d days read in %.0f s (%d openings), the year again %.1f s, %d pages" % (len(want), first, n, again, len(codes)))
    return ok


def main():
    if sys.argv[1] in ("--made", "--live"):
        ok = {"--made": made, "--live": live}[sys.argv[1]](*[os.path.abspath(x) for x in sys.argv[2:6]])
        print("JSON " + json.dumps(ok))
        return 0
    new, fin, lab, scr = [os.path.abspath(x) for x in sys.argv[1:5]]
    base = os.path.join(scr, "w1517")
    shutil.rmtree(base, ignore_errors=True)

    def part(which, folder, tag):
        tmp = os.path.join(base, tag)
        os.makedirs(tmp, mode=0o700)
        p = subprocess.run([sys.executable, "-W", "ignore", "-B", os.path.abspath(__file__), which, folder, fin, lab, tmp], capture_output=True, text=True, cwd="/tmp", env=dict(os.environ, LAB_MONTH_BUDGET="5"))
        out = [x for x in p.stdout.splitlines() if x.startswith("JSON ")]
        for x in p.stdout.splitlines():
            if x.startswith("LIVE "):
                print(x)
        shutil.rmtree(tmp, ignore_errors=True)
        if not out:
            return {"%s did not finish: %s" % (which, (p.stderr.strip().splitlines() or ["?"])[-1][:200]): False}
        return dict(("%s %s" % (which[2:], k), v) for k, v in json.loads(out[-1][5:]).items())
    res = {}
    for w in ("--made", "--live"):
        if os.environ.get("W1517_ONLY", w[2:]) == w[2:]:
            res.update(part(w, new, w[2:]))
    for k, v in res.items():
        if not v:
            print("RED   " + k)
    ms = [x for x in os.environ.get("W1517_MUTANTS", ",".join(sorted(MUT))).split(",") if x]
    red = 0
    for m in ms:
        f = os.path.join(base, "src_" + m)
        shutil.copytree(new, f)
        p = os.path.join(f, "lab_month.py")
        s = open(p, encoding="utf-8").read()
        if s.count(MUT[m][0]) != 1:
            print("MUTANT %s finds its line %d times" % (m, s.count(MUT[m][0])))
            continue
        open(p, "w", encoding="utf-8").write(s.replace(MUT[m][0], MUT[m][1]))
        x = part("--made", f, m)
        bad = [k for k, v in x.items() if not v]
        red += 1 if bad and "did not finish" not in bad[0] else 0
        print("MUTANT %s red on %d: %s" % (m, len(bad), "; ".join(bad)[:160]))
    shutil.rmtree(base, ignore_errors=True)
    print("MUTANTS %d/%d red" % (red, len(ms)))
    print("WALK %d/%d" % (sum(1 for v in res.values() if v), len(res)))
    return 0


if __name__ == "__main__":
    sys.exit(main())

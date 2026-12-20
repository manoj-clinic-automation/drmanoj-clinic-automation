#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1520.py <folder with the new lab files> <finance folder> <lab folder> <scratch folder>  [W1520_MUTANTS=m1,m2 ...]
S1520_LAB_TICK_ALL (NK Pathology, session 747, 20-Dec-2026). Two parts, each in its own process, on copies only:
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
    "n1": ("drop = t.get(\"drop\") == \"1\" or place != \"centre\"", "drop = t.get(\"drop\") == \"1\""),                              # a collection charge on a sample the centre did not collect
    "n2": (" - (r[\"di\"] * own / r[\"ch\"] if r[\"ch\"] else 0.0)", ""),                                                      # the patient's discount not taken off
    "n3": ("drop = t.get(\"drop\") == \"1\" or", "drop = False or"),                                                           # 'Do not count' does nothing
    "n4": ("if not e or not e[\"named\"]:", "if not e:"),                                                                 # a statement made out to no named centre
    "n5": ("far = min(r[\"fr\"], r[\"ch\"])", "far = 0.0"),                                                               # a test that goes out charged as our own
    "t1": ("v = v if v in (\"centre\", \"lab\") else \"\"", "v = v if v in (\"centre\", \"lab\") else \"centre\""),                     # a tick that cannot be taken back
    "t2": (" for r in e[\"rows\"] if not r[\"place\"]), key", " for r in e[\"rows\"]), key"),                                          # the list of those waiting holds the others too
    "t3": (" or len(bks) > 1 and k != \"place\"", ""),                                                                  # many at once for something else than the place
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
    app = Flask("w1518")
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
    for t in ("bills", "bill_tests", "lm_receipt_user", "lab_sample", "lab_event", "lab_match", "lab_bal", "staff_balance", "lm_activity", "admissions", "lab_home_visit", "lab_booking", "lab_month_line"):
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
        ours = [w["net"] + 1250, w["mine"], w["net"], 0, 1200, 50, w["di"], w["cash"], w["upi"]]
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
    if os.environ.get("W1520_OUT"):                                        # the made-up pages, to be looked at
        for i, p in enumerate(("", "/year", "/work", "/patients", "/due", "/settings")):
            with open(os.path.join(os.environ["W1520_OUT"], "p%d.html" % i), "wb") as fh:
                fh.write(cl.get(B + p).data)
    charge_part(cl, who, tmp, B, ms, ok, row, cols, warm)
    h = cl.get("/finance/lab/me").get_data(as_text=True)
    ok["his NK page has the button"] = "href=\"/finance/lab/month\"" in h
    return ok


def charge_part(cl, who, tmp, B, ms, ok, row, cols, warm):
    """The collection charges on the first month: what each patient brings is worked out here by hand."""
    import lab_month as M
    a, b = ms[0], ms[-1]
    L = sqlite3.connect(os.path.join(tmp, "lab.db"))
    c = M.J.con()
    far = sorted((k, v[0]) for k, v in M.rates(c).items() if v[1] and v[0] and 100 < v[0] < 4000 and k.startswith("G") and len(k) == 9 and not k.startswith("G00"))[0]
    c.close()
    tc = [x[1] for x in L.execute("PRAGMA table_info(bill_tests)")]

    def bill(ref, name, ch, disc, req, codes, srl):
        v = dict((k, None) for k in cols)
        v.update(source="labpc", refno=ref, bill_date=a + "-01 12:00:00", srlno=str(srl), name="CENTRE PATIENT %s" % ref, age="30 Yr.", sex="M", refby=name, company="1 NKP", p_charge=ch, disc=disc, net=ch - disc, receipt=ch - disc, bal=0, cancelled=0, raw="{}", asof="x", fy="2026-27")
        if "req_no" in cols:
            v["req_no"] = req
        L.execute("INSERT INTO bills (%s) VALUES (%s)" % (", ".join(cols), ",".join("?" * len(cols))), [v[k] for k in cols])
        for k in codes:
            w = dict((x, "") for x in tc)
            w.update(source="labpc", refno=ref, code=k)
            L.execute("INSERT OR REPLACE INTO bill_tests (%s) VALUES (%s)" % (", ".join(tc), ",".join("?" * len(tc))), [w[x] for x in tc])
    CBC = "G00S01T09"
    page = lambda p: cl.get(B + p).get_data(as_text=True)                  # noqa: E731
    net0 = (row(page("?m=" + a), "Net revenue") or [0])[0]
    anju = "ANJU AGARWAL, M.D."
    bill("C1", anju, 800, 100, "8005", (CBC,), 41)                         # its own slip: half of 800 less 100 = 300
    bill("C2", anju, 400, 0, None, (CBC,), 42)                             # no slip, by the name: 200
    bill("C3", anju, 600, 0, "8205", (CBC,), 43)                           # came to the lab's own counter: nobody's
    bill("C4", "SELF", 300, 200, "7505", (CBC,), 44)                       # Dr Bhatia's slip, a discount above the half: 0, never below
    bill("C5", anju, 5000, 0, "8006", (CBC, far[0]), 45)                   # one test goes out: half of the rest, the other to be typed
    bill("C6", "SELF", 500, 0, None, (CBC,), 46)                           # a member of the staff collected it
    L.commit()
    rest = int(round((5000 - far[1]) * 0.5))
    Z = lambda: row(page("/charges?m=" + a), "Dr Anju’s centre") or row(page("/charges?m=" + a), "MADE UP CLINIC") or [0] * 11                     # all, their net, collected there, at our lab, not written
    A = lambda: (lambda x: [x[2], x[1]] + x[5:])(Z())                       # noqa: E731
    ok["charges: the centre, by hand"] = Z()[:10] == [4, 6700, 2, 1, 1, "50%", 300 + rest, 0, 1, 300 + rest]
    ok["charges: never below nothing"] = (row(page("/charges?m=" + a), "Dr Bhatia’s centre") or [])[:7] == [1, 100, 1, 0, 0, "50%", 0]
    one = "/charge?m=%s&c=Dr%%20Anju" % a
    h = page(one)
    ok["charges: the centre's list has all its patients, in three groups"] = all("CENTRE PATIENT C%d" % i in h for i in (1, 2, 3, 5)) and h.index("Not written where the sample") < h.index("CENTRE PATIENT C2") < h.index("Sample given at our lab · 1") < h.index("CENTRE PATIENT C3") < h.index("<h2>Collected at the centre</h2>") < h.index("CENTRE PATIENT C5")
    ok["charges: what waits is said on his revenue page"] = "still waits for where the sample was collected" in page("?m=" + a)
    net = net0 + 700 + 400 + 600 + 100 + 5000 + 500
    ok["charges: taken off the net revenue"] = row(page("?m=" + a), "Net revenue") == [net - 300 - rest]
    ok["charges: a doctor who is no centre brings nothing"] = row(page("/charges?m=" + a), "Dr Kavita Rao") is None
    tap = lambda **k: cl.post(B + "/do", json=k)                           # noqa: E731
    before = re.sub(r"<style>.*?</style>", "", page("/patients?m=" + a), flags=re.S)
    ok["ticked: collected at the centre, two kinds of tick"] = (tap(lines=["labpc|C2"], kind="place", value="centre").get_json()["ok"] and Z()[:10] == [4, 6700, 3, 1, 0, "50%", 500 + rest, 0, 1, 500 + rest]
                                                                and tap(lines=["labpc|C2", "labpc|C1"], kind="place", value="lab").get_json()["ok"] and Z()[2:5] == [1, 3, 0] and Z()[9] == rest
                                                                and tap(lines=["labpc|C2", "labpc|C1"], kind="place", value="centre").get_json()["ok"] and Z()[9] == 500 + rest)
    ok["staff: marked, half of 500"] = tap(line="labpc|C6", kind="staff", value="Vikki").get_json()["ok"] and (row(page("/charges?m=" + a), "Vikki") or [])[:7] == [1, 500, "50%", 250, 0, "", 250]
    ok["sent out: typed, counted, no more to type"] = tap(line="labpc|C5", kind="out", value="120").get_json()["ok"] and A()[3:7] == [500 + rest, 120, "", 620 + rest]
    ok["left out, and counted again"] = tap(line="labpc|C2", kind="drop", value="1").get_json()["ok"] and A()[0] == 2 and A()[6] == 420 + rest and tap(line="labpc|C2", kind="drop", value="").get_json()["ok"] and A()[6] == 620 + rest
    ok["one figure changed, and as worked out again"] = tap(line="labpc|C1", kind="own", value="350").get_json()["ok"] and A()[6] == 670 + rest and tap(line="labpc|C1", kind="own", value="").get_json()["ok"] and A()[6] == 620 + rest
    ok["the patients' list is as it was"] = re.sub(r"<style>.*?</style>", "", page("/patients?m=" + a), flags=re.S) == before
    ok["the taps are kept, with who and when"] = L.execute("SELECT COUNT(*) FROM lab_month_line WHERE who='manoj' AND at>'2026'").fetchone()[0] == 11
    # S1520: a month at once, every centre together, and a tick taken back
    boxes = lambda h, g="": re.findall(r"<input type=checkbox class=tk%s value='([^']+)'" % g, h)                              # noqa: E731
    many = lambda ls, v: cl.post(B + "/do", json={"lines": ls, "kind": "place", "value": v}).get_json().get("ok")             # noqa: E731
    al = "/charge?m=%s&c=*" % a
    h = page(al)
    ok["tick all: nothing waits, the page says so"] = "Nothing left to tick in April 2026" in h and boxes(h) == [] and "Apr · done" in h
    h = page(one)
    ok["tick all: his own tick can be changed, the centre's slip not"] = boxes(h, "done") == ["labpc|C2"] and boxes(h, "lab") == ["labpc|C3"] and h.count("Take my tick back") == 1
    ok["tick all: a tick taken back waits again"] = many(["labpc|C2"], "") and Z()[2:5] == [2, 1, 1] and boxes(page(al)) == ["labpc|C2"] and boxes(page(one)) == ["labpc|C2"]
    ok["tick all: a slip of the counter ticked, then taken back, stands at our lab"] = many(["labpc|C3"], "centre") and Z()[2:5] == [3, 0, 1] and many(["labpc|C3"], "") and Z()[2:5] == [2, 1, 1]
    ok["tick all: the way in, with how many"] = "Tick where collected · 1 patient<" in page("/charges?m=" + a) and "charge?m=%s&amp;c=*" % a in page("?m=" + a)
    ok["tick all: ticked again"] = many(boxes(page(al)), "centre") and Z()[2:5] == [3, 1, 0] and Z()[9] == 620 + rest
    ok["tick all: too many, none, or another thing at once is refused"] = [cl.post(B + "/do", json=j).status_code for j in (
        {"lines": ["labpc|C2"] * 1001, "kind": "place", "value": "lab"}, {"lines": [], "kind": "place", "value": "lab"}, {"lines": ["labpc|C1", "labpc|C2"], "kind": "drop", "value": "1"}, {"lines": ["labpc|C2", "labpc|NONE"], "kind": "place", "value": "lab"})] == [400] * 4 and Z()[2:5] == [3, 1, 0]
    ok["wrong taps are refused"] = [tap(**k).status_code for k in ({"line": "labpc|C5", "kind": "out", "value": "x"}, {"line": "labpc|NONE", "kind": "drop", "value": "1"}, {"line": "labpc|C1", "kind": "staff", "value": "Nobody Known"}, {"line": "labpc|C1", "kind": "net", "value": "5"})] == [400] * 4
    ok["no statement before the centre has its name"] = "Write the centre&#x27;s name" in page("/bill?m=%s&c=Dr%%20Anju" % a) or "Write the centre's name" in page("/bill?m=%s&c=Dr%%20Anju" % a)
    ok["its name written, 40 per cent from this month on"] = tap(centre="Dr Anju", on=1, name="MADE UP CLINIC", pct="40", **{"from": b}).get_json()["ok"]
    h = page("/bill?m=%s&c=Dr%%20Anju" % a)
    ok["the statement: to the centre, from NK Pathology, the same total"] = "<h1>MADE UP CLINIC</h1>" in h and "From NK Pathology" in h and "Sample collection charges" in h and "CENTRE PATIENT C3" not in h and row(h, "Total for April 2026") is not None and "₹ %s" % M.inr(620 + rest) in h
    ok["the month before keeps its 50"] = a == b or A()[2] == "50%"
    ok["a centre stopped counts no more, and is used again"] = tap(centre="Dr Bhatia", on=0).get_json()["ok"] and row(page("/charges?m=" + a), "Dr Bhatia’s centre") is None and tap(centre="Dr Bhatia", on=1, name="", pct="50", **{"from": "0000-00"}).get_json()["ok"]
    ok["another centre, by its name in Labmate"] = tap(add="SECOND MADE UP CENTRE", ref="KAVITA RAO").get_json()["ok"] and (row(page("/charges?m=" + a), "SECOND MADE UP CENTRE") or [])[:7] == [3, 1050, 0, 0, 3, "50%", 0]
    h = page(al)
    rao = boxes(h)
    sec = lambda: (row(page("/charges?m=" + a), "SECOND MADE UP CENTRE") or [])[:10]                                         # noqa: E731
    ok["tick all: the month's three, every month's number on top"] = len(rao) == 3 and "No slip number written · 3 patients" in h and all("%s · 3" % M.MON[int(m[5:7]) - 1][:3] in h for m in ms)
    ok["tick all: three at one tap, worked out by hand, and all three taken back"] = many(rao, "centre") and sec() == [3, 1050, 3, 0, 0, "50%", 450, 0, "", 450] and many(rao, "") and sec()[2:5] == [0, 0, 3]
    bill("C7", anju, 200, 0, None, (CBC,), 47)
    L.commit()
    h = page(al)
    ok["tick all: two centres, each with its own button"] = len(boxes(h)) == 4 and "Tick MADE UP CLINIC · 1" in h and "Tick SECOND MADE UP CENTRE · 3" in h and h.count("data-w='Dr Anju'") == 1
    L.execute("DELETE FROM bills WHERE refno='C7'")
    L.execute("DELETE FROM bill_tests WHERE refno='C7'")
    L.commit()
    ok["tick all: the days kept on the disk are S1518's"] = all(json.load(open(os.path.join(tmp, "cache", "month", x), encoding="utf-8"))["mark"].startswith("S1518_LAB_COLLECTION_CHARGES") for x in os.listdir(os.path.join(tmp, "cache", "month")) if x.endswith(".json"))
    tap(share=1)
    who["user"] = "bhawna"
    h = page(al)
    ok["tick all: Dr Bhawna sees the list, without a box"] = "No slip number written · 3 patients" in h and "type=checkbox" not in h and "Tick all" not in h and tap(lines=rao, kind="place", value="lab").status_code == 403
    who["user"] = "manoj"
    tap(share=0)
    ok["his own name cannot be a centre"] = tap(add="MINE", ref="Dr Manoj Kumar Agarwal").status_code == 400
    ok["a name added to the staff"] = tap(staff="Made Up Helper").get_json()["ok"] and "Made Up Helper" in page("/collected?m=" + a) and tap(staff="Vikki").status_code == 400
    x = cl.get(B + "/charges.xlsx?m=" + a)
    ok["charges: the Excel, a sheet each"] = x.status_code == 200 and zipfile.ZipFile(io.BytesIO(x.data)).read("xl/workbook.xml").decode().count("<sheet ") == 5
    if os.environ.get("W1520_OUT"):
        for i, p in enumerate(("/charges?m=" + a, one, "/bill?m=%s&c=Dr%%20Anju" % a, al, "/collected?m=" + a, "/settings", "?m=" + a)):
            with open(os.path.join(os.environ["W1520_OUT"], "q%d.html" % i), "wb") as fh:
                fh.write(cl.get(B + p).data)
    for u in ("shivani", "ranjit", "bhawna", ""):
        who["user"] = u
        ok["charges closed to %s" % (u or "nobody")] = [cl.get(B + p).status_code for p in ("/charges", "/charges.xlsx", "/charge", "/charge?c=*", "/bill", "/collected")] == [403] * 6 and tap(line="labpc|C1", kind="drop", value="1").status_code == 403
    who["user"] = "manoj"
    L.close()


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
    c = J.con()
    try:
        ys = [M.whole(c, D, m) for m in M.months()]
    finally:
        c.close()
    ok["charges: no patient twice, none of DTH, no charge on a sample the centre did not collect"] = all(len(ks) == len(set(ks)) for ks in ([r["k"] for e in y["chg"]["who"] for r in e["rows"]] for y in ys)) and not any(r["tag"] or (not e["staff"] and r["place"] != "centre" and r["c_own"] + r["c_out"] > 0) for y in ys for e in y["chg"]["who"] for r in e["rows"])
    ok["charges: never more than the patient paid for"] = all(0 <= r["c_own"] <= r["net"] + 0.5 for y in ys for e in y["chg"]["who"] for r in e["rows"])
    print("LIVE charges: %d patients of centres, %d collected there, %d at our lab, %d not written; %d with a test to type" % tuple(sum(e[k] for y in ys for e in y["chg"]["who"]) for k in ("all_n", "n", "lab_n", "wait", "ask")))
    codes = [cl.get("%s/charge?m=%s&c=%s" % (B, y["m"], e["key"].replace(" ", "%20"))).status_code for y in ys for e in y["chg"]["who"]]
    n_box = []
    t = time.time()
    for y in ys:
        x = cl.get("%s/charge?m=%s&c=*" % (B, y["m"]))
        codes.append(x.status_code)
        n_box.append(len(re.findall(rb"<input type=checkbox class=tk value=", x.data)) == y["chg"]["wait"])
    ok["tick all: every month's list holds just those that wait"] = all(n_box)
    ok["tick all: a month's list opens within 8 s"] = (time.time() - t) / len(ys) < 8
    print("LIVE a month's list in %.1f s" % ((time.time() - t) / len(ys)))
    for m in M.months():
        for p in ("", "/work", "/patients", "/charges", "/collected"):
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
    base = os.path.join(scr, "w1518")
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
        if os.environ.get("W1520_ONLY", w[2:]) == w[2:]:
            res.update(part(w, new, w[2:]))
    for k, v in res.items():
        if not v:
            print("RED   " + k)
    ms = [x for x in os.environ.get("W1520_MUTANTS", ",".join(sorted(MUT))).split(",") if x]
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

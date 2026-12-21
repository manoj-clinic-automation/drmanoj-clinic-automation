#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1521.py <folder with the new lab files> <finance folder> <lab folder> <scratch folder>  [W1522_MUTANTS=m1,m2 ...]
S1522_LAB_DTHPAY_MONTH (NK Pathology, session 747, 20-Dec-2026). Two parts, each in its own process, on copies only:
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
    "e2": (" and (not scheme or hits[0][\"scheme\"] == scheme)", ""),                                                     # a case of the other kind marked by itself
    "e1": ("elif not YM.match(m) or", "elif True or"),                                                                     # the month alone refused
    "d1": ("len(hits) == 1 and how == \"ipd\" and owed(hits[0])", "bool(hits) and how == \"ipd\""),                     # the first of two cases of one IPD marked without asking
    "d2": ("if not ls or abs(miss) > 1:", "if not ls:"),                                                                  # closed though the total does not match
    "d3": ("if s[\"closed_at\"]:\n        raise", "if False:\n        raise"),                                             # a closed statement still changes
    "d4": ("if not x[\"xl\"] and x[\"key\"] not in p]", "if not x[\"xl\"]]"),                                                # a paid case stays in the receivable
    "d5": ("    if not may_enter(u):\n        return jsonify(ok=False, error=\"You", "    if not may_see(u):\n        return jsonify(ok=False, error=\"You"),       # Dr Bhawna's login can change
    "d6": ("AND closed_at IS NOT NULL\"):", "\"):"),                                                                       # an open statement counts in his accounts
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
    for t in ("bills", "bill_tests", "lm_receipt_user", "lab_sample", "lab_event", "lab_match", "lab_bal", "staff_balance", "lm_activity", "admissions", "lab_home_visit", "lab_booking", "lab_month_line", "lab_discharge", "dthpay_stmt", "dthpay_line", "dthpay_file", "dthpay_log"):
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
    if os.environ.get("W1522_OUT"):                                        # the made-up pages, to be looked at
        for i, p in enumerate(("", "/year", "/work", "/patients", "/due", "/settings")):
            with open(os.path.join(os.environ["W1522_OUT"], "p%d.html" % i), "wb") as fh:
                fh.write(cl.get(B + p).data)
    charge_part(cl, who, tmp, B, ms, ok, row, cols, warm)
    dth_part(cl, who, f, fin, lab, tmp, B, ok, row)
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
    if os.environ.get("W1522_OUT"):
        for i, p in enumerate(("/charges?m=" + a, one, "/bill?m=%s&c=Dr%%20Anju" % a, al, "/collected?m=" + a, "/settings", "?m=" + a)):
            with open(os.path.join(os.environ["W1522_OUT"], "q%d.html" % i), "wb") as fh:
                fh.write(cl.get(B + p).data)
    for u in ("shivani", "ranjit", "bhawna", ""):
        who["user"] = u
        ok["charges closed to %s" % (u or "nobody")] = [cl.get(B + p).status_code for p in ("/charges", "/charges.xlsx", "/charge", "/charge?c=*", "/bill", "/collected")] == [403] * 6 and tap(line="labpc|C1", kind="drop", value="1").status_code == 403
    who["user"] = "manoj"
    L.close()


def dth_part(cl, who, f, fin, lab, tmp, B, ok, row):
    try:
        _dth_part(cl, who, f, fin, lab, tmp, B, ok, row)
        ok["dth: run to its end"] = True
    except Exception as ex:                                                # noqa: BLE001 -- one red more, the others are still said
        ok["dth: stopped at %r" % (ex,)] = False
        who["user"] = "manoj"


def _dth_part(cl, who, f, fin, lab, tmp, B, ok, row):
    """DTH's payments: the statement, the old cases, who may, what leaves the receivable; each figure worked out here by hand."""
    import hashlib
    import lab_dthpay as P
    D = "/finance/lab/dthpay"
    L = sqlite3.connect(os.path.join(tmp, "lab.db"), timeout=20)
    f.execute("DELETE FROM setting WHERE key IN ('lab.tool.dthpay.logins', 'lab.month.dth_keeps')")
    f.commit()
    n0 = L.execute("SELECT COALESCE(MAX(id),0) FROM admissions").fetchone()[0]
    rows = [(n0 + 1, "2026-27", "ayushman", "2026-11", "GANGA MADEUP", "2026-11-15", "2026-11-20", "3104", "2026-1", 2700, ""), (n0 + 2, "2025-26", "tpa", "2025-07", "MOHAN MADEUP", "2025-07-06", "2025-07-11", "1504", "2025-2", 1350, ""),
            (n0 + 3, "2024-25", "tpa", "2025-01", "RAMESH MADEUP", "2025-01-18", "2025-01-22", "1504", "2024-3", 2100, None), (n0 + 4, "2025-26", "ayushman", "2025-10", "KAMLA <b>MADEUP", "2025-10-21", "2025-10-29", "", "2025-118504", 900, ""),
            (n0 + 5, "2026-27", "ayushman", "2026-06", "PAID MADEUP", "2026-06-01", "2026-06-04", "777", "2026-5", 500, "Aug-26")]
    L.executemany("INSERT INTO admissions (id, fy, scheme, month, name, doa, dod, ipd, uhid, amount, paid_month, source) VALUES (?,?,?,?,?,?,?,?,?,?,?,'excel')", rows)
    for s in P.LS.SCHEMA:
        L.execute(s)
    L.execute("DELETE FROM lab_discharge")
    L.execute("INSERT INTO lab_discharge (ipd, fy, scheme, name, uhid, doa, dod, bills, total, stamp_fy, stamp_no, who, at) VALUES ('4001','2026-27','ayushman','NEWER MADEUP','2026-9','2026-12-01','2026-12-05',2,1000,'2026-27',1,'ranjit','2026-12-05 10:00:00')")
    L.execute("DELETE FROM admissions_labmate")
    L.execute("INSERT INTO admissions_labmate (ipd_no, fy, class, first_bill, last_bill, bills, net_total) VALUES ('4002','2026-27','tpa','2026-12-10','2026-12-12',1,650)")
    L.commit()
    mark = lambda: hashlib.md5(repr([L.execute("SELECT * FROM %s ORDER BY rowid" % t).fetchall() for t in ("admissions", "lab_discharge", "bills")]).encode()).hexdigest()      # noqa: E731
    was = mark()
    page = lambda p="": cl.get(D + p).get_data(as_text=True)               # noqa: E731
    main = lambda h: h[h.index("<main>"):h.index("</main>")]               # noqa: E731
    tap = lambda **k: cl.post(D + "/do", json=k)                           # noqa: E731
    X = lambda i: "x%d" % (n0 + i)                                         # noqa: E731
    paths = ("", "/s?id=1", "/old", "/diff", "/file?id=1")
    for u in ("shivani", "alisha", "ranjit", "sukhveer", ""):
        who["user"] = u
        ok["closed to %s" % (u or "nobody")] = [cl.get(D + p).status_code for p in paths] == [403] * 5 and tap(a="new", on="2026-12-01", total="5").status_code == 403 and cl.post(D + "/file?id=1", data=b"\xff\xd8\xff" + b"0" * 900, content_type="image/jpeg").status_code == 403
    who["user"] = "bhawna"
    h = page()
    ok["Dr Bhawna sees, in English, and changes nothing"] = cl.get(D + "/old").status_code == 200 and "Old cases" in h and "Start</button>" not in h and "Paid</button>" not in page("/old") and tap(a="new", on="2026-12-01", total="5").status_code == 403 and not re.search("[\u0900-\u097f]", main(h))
    who["user"] = "manoj"
    ok["he reads English"] = not any(re.search("[\u0900-\u097f]", main(page(p))) for p in ("", "/old", "/diff"))
    ok["his NK page, the tools page and the receivable lead there"] = all(D in cl.get(p).get_data(as_text=True) for p in ("/finance/lab/me", "/finance/lab/tools", B + "/due", "/finance/lab/b/dth"))
    due0 = row(cl.get(B + "/due").get_data(as_text=True), "This year")
    old0 = row(cl.get(B + "/due").get_data(as_text=True), "Old pendency")
    ok["the receivable: the Excel's and the newer discharge, the one paid there not"] = due0 == [3, 4700, 1, 500, 5200, 3120] and old0 == [2, 1200, 2, 3450, 4650, 2790]
    who["user"] = "shavez"
    h = page()
    ok["Shavez enters, in Hindi"] = "नया statement" in h and "पुराने केस" in h and [cl.get(D + p).status_code for p in ("", "/old", "/diff")] == [200] * 3
    js = cl.get("/finance/lab/api/tools").get_json()
    ok["the button comes on his home, on nobody else's"] = any(x["url"] == D for x in js["tools"])
    who["user"] = "shivani"
    ok["the button comes on his home, on nobody else's"] &= not any(x["url"] == D for x in cl.get("/finance/lab/api/tools").get_json()["tools"])
    who["user"] = "shavez"
    ok["a wrong statement is refused"] = [tap(a="new", **k).status_code for k in ({"on": "2099-01-01", "total": "100"}, {"on": "", "total": "100"}, {"on": "2026-12-01", "total": ""}, {"on": "2026-12-01", "total": "x"}, {"on": "2026-12-01", "total": "100", "tds": "200"})] == [400] * 5
    r = tap(a="new", kind="ayushman", on="2026-12-12", mode="cheque", total="10,000", tds="1000").get_json()
    sid = int(r["go"].split("=")[1])
    ok["a statement begun; the same again asks first"] = r["ok"] and tap(a="new", kind="ayushman", on="2026-12-12", total="10000").get_json().get("sure") == 1 and tap(a="new", on="2026-12-12", total="10000").status_code == 400 and len(P.stmts(L)) == 1
    n = lambda: len(P.lines(L, " AND stmt=%d" % sid))                      # noqa: E731
    j = tap(a="find", id=sid, ipd="IPD 03104", paid="2700").get_json()
    ok["the IPD typed: the one case is marked at once"] = j["ok"] and "cards" not in j and n() == 1 and P.paid(L) == {X(1): "2026-12"}
    j = tap(a="find", id=sid, ipd="3104", paid="2700").get_json()
    ok["typed twice: it asks, it does not add"] = "cards" in j and n() == 1
    j = tap(a="find", id=sid, ipd="1504", paid="2000").get_json()
    ok["one IPD of two years: both are shown with what tells them apart"] = n() == 1 and all(x in j.get("cards", "") for x in ("MOHAN", "RAMESH", "2025-26", "2024-25", "2025-2", "2024-3", "11 Jul 2025"))
    j = tap(a="find", id=sid, ipd="1504", alt="ramesh", paid="2000").get_json()
    ok["a case of the other kind is shown and asked, never marked by itself"] = "cards" in j and j["cards"].count("class=kd") == 1 and "RAMESH" in j["cards"] and "ये केस TPA का है, statement Ayushman का" in j["cards"] and n() == 1
    ok["the right one chosen"] = tap(a="add", id=sid, key=X(3), paid="2000").get_json()["ok"] and n() == 2 and P.paid(L).get(X(3)) == "2026-12" and X(2) not in P.paid(L)
    a, b = tap(a="find", id=sid, ipd="", alt="kamla", paid="540").get_json(), tap(a="find", id=sid, ipd="9999", alt="2025-118504", paid="540").get_json()
    ok["no IPD, or a wrong one: found by the name, and by the UHID"] = "KAMLA" in a.get("cards", "") and "KAMLA" in b.get("cards", "") and n() == 2 and "<b>MADEUP" not in a.get("cards", "")
    ok["neither number nor name is refused"] = tap(a="find", id=sid, ipd="", alt="", paid="540").status_code == 400 and tap(a="find", id=sid, ipd="3104", paid="").status_code == 400
    tap(a="add", id=sid, key=X(4), paid="540")
    j = tap(a="find", id=sid, ipd="9999", paid="1200").get_json()
    ok["not with us: said, and the line kept as it is written"] = "नहीं मिला" in j.get("cards", "") and tap(a="add", id=sid, ipd="9999", alt="", paid="1200").get_json()["ok"] and n() == 4
    ok["a newer discharge, and one still admitted"] = "cards" not in tap(a="find", id=sid, ipd="4001", paid="600").get_json() and n() == 5 and "ये केस TPA का है" in tap(a="find", id=sid, ipd="4002", paid="650").get_json().get("cards", "") and n() == 5 and tap(a="add", id=sid, key="i4002|2026-27", paid="650").get_json()["ok"] and n() == 6
    ok["the Excel's paid case is shown as paid, not added by itself"] = "Aug-26" in tap(a="find", id=sid, ipd="777", paid="500").get_json().get("cards", "") and n() == 6
    h = page("/s?id=%d" % sid)                                             # 2700 + 2000 + 540 + 1200 + 600 + 650 = 7690
    ok["it cannot be closed before the total matches"] = "₹ 2,310 और मिलाना है" in h and tap(a="close", id=sid).status_code == 400
    L.execute("SELECT 1")
    i1 = P.lines(L, " AND ipd='4002'")[0]["id"]
    ok["a line taken off, and back"] = tap(a="gone", line=i1).get_json()["ok"] and n() == 5 and "i4002|2026-27" not in P.paid(L) and tap(a="add", id=sid, key="i4002|2026-27", paid="650").get_json()["ok"] and n() == 6
    img, pdf = b"\xff\xd8\xff" + os.urandom(5000), b"%PDF-1.4" + os.urandom(3000)
    up = lambda b, t: cl.post(D + "/file?id=%d" % sid, data=b, content_type=t)                                                   # noqa: E731
    ok["the scan: a photo and a PDF kept as they are"] = up(img, "image/jpeg").get_json()["ok"] and up(pdf, "application/pdf").get_json()["ok"] and [cl.get(D + "/file?id=%d" % k).data for k in (1, 2)] == [img, pdf] and cl.get(D + "/file?id=2").mimetype == "application/pdf"
    ok["anything else is refused"] = [up(b"<html>" + b"0" * 900, "image/jpeg").status_code, up(b"0" * 900, "text/html").status_code, up(b"\xff\xd8\xff" + b"0" * 4100000, "image/jpeg").status_code] == [400, 415, 413]
    e = dict(a="edit", id=sid, kind="ayushman", on="2026-12-12", mode="cheque", total="10000", tds="1000", credited="")
    ok["sugar and cash patients make up the rest"] = tap(**dict(e, sugar="1310", cash="1,000", other="")).get_json()["ok"] and "statement का जोड़ मिल गया" in page("/s?id=%d" % sid)
    who["user"] = "manoj"
    G = lambda: P.received(L)                                              # noqa: E731
    ok["open, it is not yet in his accounts"] = G() == {} and "DTH paid this month" not in cl.get(B + "?m=2026-12").get_data(as_text=True)
    who["user"] = "shavez"
    ok["closed"] = tap(a="close", id=sid).get_json()["ok"]
    ok["closed, the staff change nothing in it"] = [tap(**k).status_code for k in (dict(e, sugar="5"), dict(a="find", id=sid, ipd="1504", paid="5"), dict(a="add", id=sid, key=X(2), paid="5"), dict(a="gone", line=i1 + 1), dict(a="open", id=sid), dict(a="drop", id=sid), dict(a="nofile", file=1))] == [400] * 7 and up(img, "image/jpeg").status_code == 400 and n() == 6
    who["user"] = "manoj"
    h = cl.get(B + "?m=2026-12").get_data(as_text=True)
    ok["his month says what DTH paid, the TDS and the bank"] = "DTH paid this month: ₹10,000 by 1 statement, TDS ₹1,000, came into the bank ₹9,000" in h
    y = cl.get(B + "/year").get_data(as_text=True)
    ok["and his year, beside the net revenue, not in it"] = ">DTH paid ₹</th>" in y and (row(y, "December") or [])[-2:] == [10000, 1000] and (row(y, "Year so far") or [])[-2:] == [10000, 1000] and (row(y, "November") or [])[-2:] == [0, 0]
    h = cl.get(B + "/due").get_data(as_text=True)                          # 3104 and 4001 left this year; RAMESH and KAMLA the older
    ok["the receivable: the paid ones have left it"] = row(h, "This year") == [1, 1000, 1, 500, 1500, 900] and row(h, "Old pendency") == [1, 300, 1, 1350, 1650, 990]
    h = cl.get("/finance/lab/discharge?fy=all&tab=pend").get_data(as_text=True)
    ok["the register says the same"] = "GANGA MADEUP" not in h and "MOHAN MADEUP" in h and "RAMESH MADEUP" not in h and "Dec-26" in cl.get("/finance/lab/discharge?fy=2026-27&q=GANGA").get_data(as_text=True)
    h = page("/diff")                                                      # 2700 of 2700: same; 2000 of 2100: less; 540 of 900 and 600 of 1000: our 60 per cent, same; 650: same
    ok["the differences: the short one and the one not with us"] = "RAMESH" in h and "− 100" in h and "Not with us" in h and not any(x in h for x in ("GANGA", "KAMLA", "NEWER"))
    i3 = (P.lines(L, " AND key='%s'" % X(3)) or [{"id": 0}])[0]["id"]
    ok["he decides a difference"] = tap(a="decide", line=i3, v="chase").get_json()["ok"] and [x["decided"] for x in P.lines(L, " AND id=%d" % i3)] == ["chase"]
    who["user"] = "shavez"
    ok["the staff do not"] = tap(a="decide", line=i3, v="ok").status_code == 400 and "DTH से पूछना है" in page("/diff")
    # the register in hand
    p0 = P.progress(L)
    ok["an old case: paid needs its month"] = tap(a="mark", key=X(2), v="paid", month="", paid="1350").status_code == 400 and tap(a="mark", key=X(2), v="paid", month="2099-01", paid="1350").status_code == 400
    ok["an old case marked paid, then not paid, then nothing"] = (tap(a="mark", key=X(2), v="paid", month="2025-08", paid="1350").get_json()["ok"] and P.paid(L).get(X(2)) == "2025-08" and P.progress(L) == (p0[0], p0[1] + 1)
                                                                  and tap(a="mark", key=X(2), v="unpaid").get_json()["ok"] and X(2) not in P.paid(L) and P.progress(L) == (p0[0], p0[1] + 1) and X(2) in [x["key"] for x in P.left(L)]
                                                                  and tap(a="mark", key=X(2), v="").get_json()["ok"] and P.progress(L) == p0)
    ok["a case on a statement, and one paid in the Excel, are not marked here"] = tap(a="mark", key=X(1), v="unpaid").status_code == 400 and tap(a="mark", key=X(5), v="unpaid").status_code == 400
    h = page("/old?ipd=1504")
    ok["the old list: by IPD, by name, by kind"] = "MOHAN" in h and "RAMESH" in h and "KAMLA" in page("/old?alt=kamla") and "MOHAN" in page("/old?k=tpa") and "KAMLA" not in page("/old?k=tpa&show=all") and "MOHAN" not in page("/old?fy=2024-25&show=all")
    who["user"] = "manoj"
    ok["he opens it again: it leaves his accounts till it is closed"] = tap(a="open", id=sid).get_json()["ok"] and G() == {}
    # others are added by him
    T = lambda on: cl.post("/finance/lab/tools/do", json={"a": "grant", "tool": "dthpay", "login": "shivani", "on": on}).status_code                                                    # noqa: E731
    g1 = T(1)
    who["user"] = "shivani"
    g2 = cl.get(D).status_code
    who["user"] = "shavez"
    g3 = cl.get(D).status_code
    who["user"] = "manoj"
    T(0)
    who["user"] = "shivani"
    ok["given to one more on Who has what, and taken back; Shavez keeps his"] = (g1, g2, g3, cl.get(D).status_code) == (200, 200, 200, 403)
    who["user"] = "manoj"
    # S1522: the backfill, the statement's month alone
    who["user"] = "shavez"
    ok["backfill: the month is asked for"] = [tap(a="new", **k).status_code for k in ({"total": "500"}, {"month": "2099-01", "total": "500"}, {"month": "2023-03", "total": "500"}, {"on": "2025-08-10", "month": "2025-07", "total": "500"}, {"month": "2025-08", "total": "500"})] == [400] * 5
    r = tap(a="new", kind="tpa", month="2025-08", total="1350").get_json()
    b2 = int(r["go"].split("=")[1]) if r.get("go") else 0
    s2 = (P.stmts(L, b2) or [{}])[0]
    ok["backfill: the month alone, no day, no way of payment"] = s2.get("paid_on") == "2025-08" and s2.get("mode") is None and "Aug 2025 · ₹ 1,350" in page("/s?id=%d" % b2) and "Aug 2025" in page() and "बाद में लिखें" in page() and "TPA · Aug 2025" in page("/s?id=%d" % b2) and "<td><b>TPA</b></td>" in page()
    ok["backfill: its case paid in that month, closed"] = "cards" not in tap(a="find", id=b2, ipd="1504", alt="mohan", paid="1350").get_json() and P.paid(L).get(X(2)) == "2025-08" and tap(a="close", id=b2).get_json()["ok"] and "2025-08" in P.received(L)
    who["user"] = "manoj"
    ok["backfill: the day and the way written later"] = (tap(a="open", id=b2).get_json()["ok"] and tap(a="edit", id=b2, kind="tpa", on="2025-08-14", month="2025-08", mode="cheque", total="1350", tds="", credited="").get_json()["ok"]
                                                         and [(x["paid_on"], x["mode"]) for x in P.stmts(L, b2)] == [("2025-08-14", "cheque")] and P.paid(L).get(X(2)) == "2025-08" and tap(a="edit", id=b2, kind="tpa", on="2025-09-01", month="2025-08", total="1350").status_code == 400
                                                         and tap(a="close", id=b2).get_json()["ok"])
    ok["the register, the discharges and Labmate's bills are as they were"] = mark() == was
    ok["who and when stand on every line"] = L.execute("SELECT COUNT(*) FROM dthpay_line WHERE who IS NULL OR at<'2026'").fetchone()[0] == 0 and L.execute("SELECT COUNT(*) FROM dthpay_log").fetchone()[0] >= 15
    if os.environ.get("W1522_OUT"):
        who["user"] = "shavez"
        for i, (u, p) in enumerate((("shavez", ""), ("shavez", "/s?id=%d" % sid), ("shavez", "/old?show=all"), ("manoj", "/s?id=%d" % sid), ("manoj", "/diff"), ("bhawna", "/old?show=all"))):
            who["user"] = u
            with open(os.path.join(os.environ["W1522_OUT"], "d%d.html" % i), "wb") as fh:
                fh.write(cl.get(D + p).data)
        who["user"] = "shavez"
        with open(os.path.join(os.environ["W1522_OUT"], "cards.json"), "w") as fh:
            fh.write(json.dumps(tap(a="find", id=sid, ipd="1504", paid="2000").get_json()))
        who["user"] = "manoj"
    # the nightly copy carries what stands nowhere else
    L.execute("CREATE TABLE IF NOT EXISTS lab_send (id INTEGER PRIMARY KEY, at TEXT NOT NULL, who TEXT NOT NULL, mobile TEXT, last4 TEXT NOT NULL, kind TEXT NOT NULL, what TEXT, text TEXT NOT NULL, state TEXT NOT NULL)")
    L.execute("INSERT INTO lab_send (at, who, mobile, last4, kind, text, state) VALUES ('2026-12-20','x','made-up','0000','k','words','done')")
    L.commit()
    exp = next(p for p in (os.path.join(os.environ["W1522_NEW"], "lab_state_export.py"), os.path.join(lab, "lab_state_export.py")) if os.path.isfile(p))
    r = subprocess.run([sys.executable, "-B", exp, "run"], capture_output=True, text=True, env=dict(os.environ, LAB_HOME=tmp, LAB_DB=os.path.join(tmp, "lab.db")))
    E = sqlite3.connect(os.path.join(tmp, "state", "lab_state.db"))
    have = set(x[0] for x in E.execute("SELECT name FROM sqlite_master WHERE type='table'"))
    ok["the nightly copy: NK's own tables and the scans, not Labmate's, no mobile number"] = r.returncode == 0 and {"dthpay_stmt", "dthpay_line", "dthpay_file", "lab_sample", "lab_bal", "staff_balance", "lab_month_line", "admissions", "lab_answer", "lm_activity"} <= have and not {"bills", "bill_tests", "lm_results"} & have and E.execute(
        "SELECT COUNT(*) FROM lab_send WHERE mobile IS NOT NULL OR text<>''").fetchone()[0] == 0 and E.execute("SELECT data FROM dthpay_file WHERE id=1").fetchone()[0] == img and E.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    E.close()
    L.close()


def dth_live(cl, who, ok):
    """On a copy of the live data: every unpaid case can be found, and the figures are the Excel's own."""
    import lab_dthpay as P
    c = P.J.con()
    P.ensure(c)
    c.commit()
    cs = P.cases(c)
    ex = c.execute("SELECT COUNT(*), COALESCE(SUM(amount),0) FROM admissions WHERE source='excel' AND scheme IN ('ayushman','tpa') AND COALESCE(TRIM(paid_month),'')=''").fetchone()
    xs = [x for x in cs if x["key"][0] == "x" and not x["xl"]]
    ok["dth: the unpaid cases are the Excel's"] = len(xs) == ex[0] and abs(sum(x["ours"] or 0 for x in xs) - ex[1]) < 0.5
    ok["dth: no case twice"] = len(set(x["key"] for x in cs)) == len(cs)
    al = P.cases(c, True)
    no_ipd = [x for x in xs if not P.digits(x["ipd"])]
    lost = [x for x in xs if P.digits(x["ipd"]) and x["key"] not in [y["key"] for y in P.find(c, x["ipd"], "", al)[0]]]
    lost += [x for x in no_ipd if len(x["name"].strip()) >= 3 and x["key"] not in [y["key"] for y in P.find(c, "", x["name"], al)[0]]]
    ok["dth: each of them is found by its IPD, else by its name"] = not lost
    t = time.time()
    codes = []
    for u in ("manoj", "shavez", "bhawna"):
        who["user"] = u
        codes += [cl.get("/finance/lab/dthpay" + p).status_code for p in ("", "/old", "/old?show=all&p=1", "/old?k=tpa", "/diff")]
    who["user"] = "manoj"
    ok["dth: every page opens, 2 s each at most"] = set(codes) == {200} and (time.time() - t) / len(codes) < 2
    print("LIVE dth: %d cases, %d unpaid in the Excel, %d of them with no IPD number, %d IPDs of unpaid cases in more than one year, %d newer discharges, %.1f s a page" % (
        len(cs), len(xs), len(no_ipd), sum(1 for x in xs if P.digits(x["ipd"]) and len([1 for y in cs if P.digits(y["ipd"]) == P.digits(x["ipd"])]) > 1), sum(1 for x in cs if x["key"][0] == "i"), (time.time() - t) / len(codes)))
    c.close()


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
    dth_live(cl, who, ok)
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
        p = subprocess.run([sys.executable, "-W", "ignore", "-B", os.path.abspath(__file__), which, folder, fin, lab, tmp], capture_output=True, text=True, cwd="/tmp", env=dict(os.environ, LAB_MONTH_BUDGET="5", W1522_NEW=folder))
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
        if os.environ.get("W1522_ONLY", w[2:]) == w[2:]:
            res.update(part(w, new, w[2:]))
    for k, v in res.items():
        if not v:
            print("RED   " + k)
    ms = [x for x in os.environ.get("W1522_MUTANTS", ",".join(sorted(MUT))).split(",") if x]
    red = 0
    for m in ms:
        f = os.path.join(base, "src_" + m)
        shutil.copytree(new, f)
        p = os.path.join(f, "lab_dthpay.py" if m[0] in "de" else "lab_month.py")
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

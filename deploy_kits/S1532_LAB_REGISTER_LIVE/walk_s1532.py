#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1532.py <folder with the new lab_register.py> <folder with the live lab_*.py and lab_reader.py> <home_frame.py>
S1532_LAB_REGISTER_LIVE on S1531's walk (NK Pathology, session 753, 22-Dec-2026): + C10 Labmate looked at live -- a bill of the row's IPD not in the
join, a bill the staff gave the IPD to, a bill of the same name within the stay when the IPD is wrong; a joined bill never twice; C11 an Excel date / IPD
that cannot be right is said on the row. The old lab_register.py (S1531) is the control. The register sheet through the real Flask mount (lab_door.init) on MADE-UP databases
built from lab_reader's and lab_k2's own schema; every name and number made up. Each scenario in its own process.
  C1 his page: the rows left (unpaid, discharged, not answered, not paid on DTH payments), the count, the order (year, kind, S.No)
  C2 each row: the year on the dates, the Lab No., the source words (Excel . Labmate . DTH statement . name only), the totals, the shading
  C3 a 'No' from the phone without a figure is asked again, for the register's amount
  C4 'Same' and an amount + note: saved at once in the morning list's own answers (via 'sheet'), the count goes down, the row leaves the list
  C5 a wrong amount refused; a login without it refused (page and tap)
  C6 the staff's page Hindi, reception's opens, Dr Bhawna's English; the differences view: his and hers only, three amounts side by side
  C7 the morning list: no register card (setting 0, as the install writes), a link to the sheet with the count; the old dates carry the year
  C8 the links: his NK page, reception's lab tabs
  C9 the setting lab.register.logins '-': him alone
The old lab_register.py is the control: it must go red. Mutants of lab_register.py must go red. Last lines: CONTROL . MUTANTS r/n red . WALK ok/n."""
import datetime as dt
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile

MUT = {"m6": ("            for r in LS.ipd_bills(c, ans, ip, fy):", "            for r in []:"),
       "m7": ("            if k in taken or LS.name_key(bn) != key:", "            if LS.name_key(bn) != key:"),
       "m8": ("    if r[\"doa\"] and r[\"dod\"] and str(r[\"dod\"])[:10] < str(r[\"doa\"])[:10]:", "    if False:"),
"m1": (" AND COALESCE(TRIM(paid_month),'')='' AND COALESCE(dod,'')<>''\"\n", " AND COALESCE(dod,'')<>''\"\n"),
       "m2": ("rows = [r for r in rows if not here.get(\"x%d\" % r[0])]", "rows = [r for r in rows]"),
       "m3": ("st = \"differs\" if a and str(a[\"value\"] or \"\").strip() else \"no_amount\"", "st = \"differs\""),
       "m4": ("v[\"lab_no\"] = str(b[0] or \"\").strip()", "v[\"lab_no\"] = \"\""),
       "m5": ("LS.answer(c, \"register\", key, \"same\", \"nahi\", u, \"sheet\", old=old)", "pass")}
K2 = """
CREATE TABLE IF NOT EXISTS admissions (id INTEGER PRIMARY KEY AUTOINCREMENT, fy TEXT, scheme TEXT, sheet TEXT, sno INTEGER,
  month TEXT, name TEXT, name_key TEXT, doctor TEXT, doa TEXT, dod TEXT, ipd TEXT, uhid TEXT, amount REAL, paid_month TEXT,
  bill_dates TEXT, remarks TEXT, source TEXT, loaded_from TEXT, loaded_at TEXT);
CREATE TABLE IF NOT EXISTS admission_bill (admission_id INTEGER, kind TEXT, ref TEXT, date TEXT, amount REAL, tests TEXT,
  match TEXT, PRIMARY KEY (kind, ref));
CREATE TABLE IF NOT EXISTS k2_state (k TEXT PRIMARY KEY, v TEXT);
"""

if len(sys.argv) > 1 and sys.argv[1] == "--child":
    code, live, frame, tmp, part = sys.argv[2:7]
    os.environ.update(LAB_HOME=tmp, LAB_DB=os.path.join(tmp, "lab.db"), LAB_DTH_DB=os.path.join(tmp, "dth", "lab.db"), FIN_DB=os.path.join(tmp, "finance.db"),
                      LAB_KEYS=os.path.join(tmp, "none"), LAB_PUSH_STUB=os.path.join(tmp, "p.jsonl"), LAB_DELTA_SPAWN="0", LAB_STAFF_FRESH="0", LAB_CRIT_EVERY="0",
                      HOME_FRAME=frame, TILE_GRANTS_FILE=os.path.join(tmp, "grants.json"), LAB_BEAT=os.path.join(tmp, "beat.json"))
    sys.path[:0] = [code, live]
    f = sqlite3.connect(os.environ["FIN_DB"], check_same_thread=False)
    who = {"user": "manoj"}
    fa = type(sys)("finance_app")
    fa.current_user = lambda: {"user": who["user"]} if who["user"] else {}
    sys.modules["finance_app"] = fa
    from flask import Flask                                                # noqa: E402
    import lab_door                                                        # noqa: E402
    assert os.path.dirname(os.path.abspath(lab_door.__file__)) == os.path.abspath(code), lab_door.__file__
    app = Flask("w1531")
    lab_door.init(app, lambda: f)
    cl = app.test_client()
    out = {}

    def get(name, u, path):
        who["user"] = u
        r = cl.get(path)
        out[name] = {"s": r.status_code, "h": r.get_data(as_text=True)}

    def post(name, u, body):
        who["user"] = u
        r = cl.post("/finance/lab/register/do", json=body)
        try:
            j = r.get_json(silent=True) or {}
        except Exception:                                                  # noqa: BLE001
            j = {}
        out[name] = {"s": r.status_code, "j": j}
    if part == "main":
        get("own", "manoj", "/finance/lab/register")
        get("own_diff0", "manoj", "/finance/lab/register?show=differs")
        get("staff", "sandeep", "/finance/lab/register")
        get("staff_diff", "sandeep", "/finance/lab/register?show=differs")
        get("rec", "shivani", "/finance/lab/register")
        get("none", "xyz", "/finance/lab/register")
        post("p_same", "sandeep", {"a": "same", "key": "1"})
        post("p_amt", "sandeep", {"a": "amount", "key": "2", "amount": "1800", "note": "  reg page   4 "})
        post("p_bad", "sandeep", {"a": "amount", "key": "3", "amount": "abc"})
        post("p_none", "xyz", {"a": "same", "key": "3"})
        post("p_paid", "sandeep", {"a": "same", "key": "6"})
        get("own2", "manoj", "/finance/lab/register")
        get("own_done", "manoj", "/finance/lab/register?show=done")
        get("own_diff", "manoj", "/finance/lab/register?show=differs")
        get("bh", "bhawna", "/finance/lab/register?show=differs")
        get("own_fy", "manoj", "/finance/lab/register?fy=2024-25&show=all")
        get("own_first", "manoj", "/finance/lab/register?first=gap")
        get("subah", "sandeep", "/finance/lab/subah")
        get("me", "manoj", "/finance/lab/me")
        get("recpage", "shivani", "/finance/lab/r")
        import lab_staff as LS                                             # noqa: E402
        out["dm"] = [LS.dm("2025-10-03"), LS.dm(LS.today()), LS.dm(None)]
        c = sqlite3.connect(os.environ["LAB_DB"])
        out["ans"] = [list(r) for r in c.execute("SELECT key, field, value, via, who FROM lab_answer WHERE kind='register' ORDER BY id")]
    elif part == "dash":
        get("staff", "sandeep", "/finance/lab/register")
        get("own", "manoj", "/finance/lab/register")
    print("PAGE " + json.dumps(out))
    sys.exit(0)

NEW, LIVE, FRAME = [os.path.abspath(x) for x in sys.argv[1:4]]
ME = os.path.abspath(__file__)
TMP = tempfile.mkdtemp(prefix="w1531_")
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
D0 = dt.datetime.now(IST).date()
iso = lambda k: (D0 - dt.timedelta(days=k)).isoformat()                    # noqa: E731
with open(os.path.join(LIVE, "lab_reader.py"), encoding="utf-8") as fh:
    SCHEMA = re.search(r'SCHEMA = """(.*?)"""', fh.read(), re.S).group(1)
sys.path[:0] = [LIVE]
import lab_staff as LS0                                                    # noqa: E402 -- its own SCHEMA (lab_answer, lab_discharge)
DTHPAY_LINE = ("CREATE TABLE IF NOT EXISTS dthpay_line (id INTEGER PRIMARY KEY AUTOINCREMENT, stmt INTEGER, key TEXT, state TEXT NOT NULL, month TEXT, paid REAL, ours REAL,"
               " ipd TEXT, fy TEXT, scheme TEXT, name TEXT, note TEXT, decided TEXT, who TEXT, at TEXT NOT NULL, gone_at TEXT, gone_by TEXT)")

# (id, fy, scheme, sno, name, doa, dod, ipd, amount, paid_month)
ADM = [(1, "2024-25", "ayushman", 3, "TEST PATIENT ONE", "2024-08-03", "2024-08-09", "311", 1200, ""),
       (2, "2025-26", "tpa", 7, "TEST PATIENT TWO", "2025-10-03", "2025-10-09", "412", 2000, ""),
       (3, "2025-26", "ayushman", 2, "TEST PATIENT THREE", "2025-05-01", "2025-05-04", "", 900, ""),
       (4, "2025-26", "ayushman", 4, "TEST PATIENT FOUR", "2025-06-01", "2025-06-04", "414", 500, ""),
       (5, "2025-26", "ayushman", 5, "TEST PATIENT FIVE", "2025-06-08", "2025-06-12", "415", 700, ""),
       (6, "2025-26", "ayushman", 6, "TEST PATIENT SIX", "2025-07-01", "2025-07-03", "416", 800, "Aug-2025"),
       (7, "2025-26", "tpa", 8, "TEST PATIENT SEVEN", "2025-07-05", "", "417", 300, ""),
       (8, "2025-26", "tpa", 9, "TEST PATIENT EIGHT", "2025-07-09", "2025-07-12", "418", 650, ""),
       (9, "2025-26", "ayushman", 8, "TEST PATIENT NINE", "2025-11-01", "2025-11-05", "419", 600, ""),
       (10, "2025-26", "ayushman", 9, "TEST PATIENT TEN", "2025-12-01", "2025-12-03", "420", 400, ""),
       (11, "2026-27", "ayushman", 1, "TEST PATIENT ELEVEN", "2026-04-01", "2026-04-06", "2026", 800, ""),
       (12, "2026-27", "tpa", 2, "TEST PATIENT TWELVE", "2026-04-03", "2026-04-07", "512", 1300, ""),
       (13, "2026-27", "tpa", 3, "TEST PATIENT THIRTEEN", "2026-04-10", "2026-04-12", "513", 500, ""),
       (14, "2026-27", "ayushman", 2, "TEST PATIENT FOURTEEN", "2026-06-13", "2006-06-20", "", 100, "")]
# (source, refno, date, srl, net, ipd, fy, cancelled)
BILLS = [("labpc", "501", "2024-08-04", "45", 1200, "311", "2024-25", 0), ("labpc", "502", "2025-11-02", "77", 600, "", "2025-26", 0),
         ("labpc", "503", "2025-12-01", "88", 400, "420", "2025-26", 1), ("labpc", "504", "2025-06-10", "91", 700, "415", "2025-26", 0),
         ("labpc", "505", "2026-04-02", "31", 800, "", "2026-27", 0), ("labpc", "506", "2026-04-03", "33", 1300, "512", "2026-27", 0),
         ("labpc", "507", "2026-04-11", "34", 500, "", "2026-27", 0), ("labpc", "508", "2026-04-04", "35", 999, "", "2026-27", 0),
         ("labpc", "509", "2026-04-05", "36", 777, "", "2026-27", 0)]
AB = [(1, "labmate", "labpc:501", "2024-08-04", 1200, "", "ipd"), (2, "statement", "stmt:9", "2025-10-05", 1500, "AYUSHMAN OCT", "statement"),
      (9, "labmate", "labpc:502", "2025-11-02", 600, "", "name"), (10, "labmate", "labpc:503", "2025-12-01", 400, "", "ipd"),
      (5, "labmate", "labpc:504", "2025-06-10", 700, "", "ipd"), (4, "labmate", "labpc:508", "2026-04-04", 999, "", "name")]


def base(setting=None):
    d = tempfile.mkdtemp(dir=TMP)
    os.makedirs(os.path.join(d, "dth"))
    for p in (os.path.join(d, "lab.db"), os.path.join(d, "dth", "lab.db")):
        x = sqlite3.connect(p)
        x.executescript(SCHEMA)
        for col in ("req_no", "clinic_id"):
            if col not in [r[1] for r in x.execute("PRAGMA table_info(bills)")]:
                x.execute("ALTER TABLE bills ADD COLUMN %s TEXT" % col)
        x.executescript("CREATE TABLE IF NOT EXISTS lm_master (tbl TEXT NOT NULL, i INTEGER NOT NULL, row TEXT, PRIMARY KEY (tbl, i));"
                        "CREATE TABLE IF NOT EXISTS lm_master_meta (k TEXT PRIMARY KEY, v TEXT);")
        for s in LS0.SCHEMA:
            x.execute(s)
        x.commit(); x.close()
    L = sqlite3.connect(os.path.join(d, "lab.db"))
    L.executescript(K2)
    L.execute(DTHPAY_LINE)
    for (i, fy, sch, sno, nm, doa, dod, ipd, amt, paid) in ADM:
        L.execute("INSERT INTO admissions (id, fy, scheme, sheet, sno, month, name, doa, dod, ipd, uhid, amount, paid_month, source) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,'excel')",
                  (i, fy, sch, sch.upper(), sno, (dod or doa)[:7], nm, doa, dod, ipd, "U%d" % (900 + i), amt, paid))
    NM = {"505": "TEST PATIENT ELEVEN", "508": "MR TEST PATIENT ELEVEN", "509": "TEST PATIENT ELEVEN"}
    for (src, ref, d_, srl, net, ipd, fy, cn) in BILLS:
        L.execute("INSERT INTO bills (source, refno, bill_date, fy, srlno, name, company, net, ipd_no, cancelled) VALUES (?,?,?,?,?,?,?,?,?,?)",
                  (src, ref, d_, fy, srl, NM.get(ref, "TEST"), "AYUSHMAN", net, ipd, cn))
    L.execute("INSERT INTO lab_answer (kind, key, field, value, who, at, via) VALUES ('bill','labpc|507','ipd','513','ranjit',?,'staff')", ("%s 09:00:00" % iso(2),))
    L.executemany("INSERT INTO admission_bill VALUES (?,?,?,?,?,?,?)", AB)
    A = lambda key, v, via="staff": L.execute("INSERT INTO lab_answer (kind, key, field, value, who, at, via) VALUES ('register',?,'same',?,'ranjit',?,?)",  # noqa: E731
                                             (key, v, "%s 10:00:00" % iso(3), via))
    A("4", "haan")
    A("5", "nahi")
    L.execute("INSERT INTO dthpay_line (stmt, key, state, month, paid, ours, at) VALUES (NULL,'x8','paid','2025-09',650,650,?)", (iso(1) + " 09:00:00",))
    L.commit(); L.close()
    f = sqlite3.connect(os.path.join(d, "finance.db"))
    f.execute("CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT, note TEXT)")
    rows = [("darpan.owners", "manoj"), ("lab.staff.on", "1"), ("lab.staff.logins", "ranjit,sukhveer,sandeep,surendra"), ("lab.journey.on", "1"),
            ("lab.collect.on", "1"), ("lab.journey.since", iso(25)), ("lab.desk.logins", "bhawna"), ("lab.reception.logins", "shivani,alisha,shavez"),
            ("lab.staff.register_per_day", "0"), ("lab.staff.since", iso(13))]
    if setting is not None:
        rows.append(("lab.register.logins", setting))
    f.executemany("INSERT INTO setting VALUES (?,?,NULL)", rows)
    f.commit(); f.close()
    return d


def run(code, part="main", setting=None):
    d = base(setting)
    p = subprocess.run([sys.executable, "-B", "-W", "ignore", ME, "--child", code, LIVE, FRAME, d, part], capture_output=True, text=True, timeout=300,
                       env=dict(os.environ, TZ="Asia/Kolkata"))
    line = [x for x in p.stdout.splitlines() if x.startswith("PAGE ")]
    if p.returncode or not line:
        raise RuntimeError((p.stderr or p.stdout)[-900:])
    return json.loads(line[-1][5:])


def ids(h):
    return [int(x) for x in re.findall(r"<tr class='[^']*' id='r(\d+)'", h)]


def walk(code):
    res = []

    def ok(name, cond, why=""):
        res.append(bool(cond)); print("%s %-4s %s" % ("GREEN" if cond else "RED  ", name, "" if cond else str(why)[:600]))
    try:
        o = run(code)
        h = o["own"]["h"]
        ok("C1a", o["own"]["s"] == 200 and ids(h) == [1, 3, 5, 9, 10, 2, 11, 14, 12, 13], (o["own"]["s"], ids(h)))
        ok("C1b", "id=nleft>10</span> to answer · workbook and lab differ 2 · no lab visit 3" in h, re.findall(r"id=nleft>.{0,120}", h)[:1])
        ok("C1c", "<tr class=yr><td colspan=6>2024-25</td></tr>" in h and h.index("2024-25</td></tr>") < h.index("2025-26</td></tr>"), "year headings")
        r1 = re.search(r"id='r1'>.*?</tr>", h, re.S).group(0)
        ok("C2a", "3 Aug 2024" in r1 and "9 Aug 2024" in r1 and "Lab No. <b>45</b>" in r1 and "Excel: Ayushman 2024-25, S.No 3" in r1 and "Labmate" in r1, r1[:500])
        r2 = re.search(r"id='r2'>.*?</tr>", h, re.S).group(0)
        ok("C2b", "DTH statement (no Lab No.)" in r2 and "Lab visits total ₹1,500" in r2 and "₹2,000" in r2 and re.search(r"<tr class='gap' id='r2'", h), r2[:500])
        r9, r10, r3 = [re.search(r"id='r%d'>.*?</tr>" % i, h, re.S).group(0) for i in (9, 10, 3)]
        ok("C2c", "name only — check" in r9 and "Lab No. <b>77</b>" in r9 and not re.search(r"<tr class='gap' id='r9'", h), r9[:400])
        ok("C2d", "cancelled in Labmate" in r10 and "<s>" in r10 and re.search(r"<tr class='gap' id='r10'", h) and "No lab visit found" in r3, (r10[:400], r3[:200]))
        r5 = re.search(r"id='r5'>.*?</tr>", h, re.S).group(0)
        ok("C3", "Said &#x27;No&#x27; on the phone" in r5 or "Said 'No' on the phone" in r5, r5[:500])
        ok("C4a", o["p_same"]["s"] == 200 and o["p_same"]["j"].get("ok") and o["p_same"]["j"].get("left") == 9, o["p_same"])
        ok("C4b", o["p_amt"]["s"] == 200 and o["p_amt"]["j"].get("left") == 8 and "₹1,800" in (o["p_amt"]["j"].get("cell") or ""), o["p_amt"])
        want = [["4", "same", "haan", "staff", "ranjit"], ["5", "same", "nahi", "staff", "ranjit"], ["1", "same", "haan", "sheet", "sandeep"],
                ["2", "amount", "1800", "sheet", "sandeep"], ["2", "note", "reg page 4", "sheet", "sandeep"], ["2", "same", "nahi", "sheet", "sandeep"]]
        ok("C4c", o["ans"] == want, o["ans"])
        ok("C4d", ids(o["own2"]["h"]) == [3, 5, 9, 10, 11, 14, 12, 13] and sorted(ids(o["own_done"]["h"])) == [1, 2, 4], (ids(o["own2"]["h"]), ids(o["own_done"]["h"])))
        ok("C5a", o["p_bad"]["s"] == 400 and o["p_none"]["s"] == 403 and o["none"]["s"] == 403 and o["p_paid"]["s"] == 404, (o["p_bad"]["s"], o["p_none"]["s"], o["none"]["s"], o["p_paid"]["s"]))
        ok("C5b", 6 not in ids(o["own_done"]["h"]) + ids(o["own"]["h"]) and 7 not in ids(o["own"]["h"]) and 8 not in ids(o["own"]["h"]), "paid / not discharged shown")
        ok("C6a", o["staff"]["s"] == 200 and "रजिस्टर शीट" in o["staff"]["h"] and "lang='hi'" in o["staff"]["h"] and "Register differs" not in o["staff"]["h"]
           and ids(o["staff_diff"]["h"]) == [1, 3, 5, 9, 10, 2, 11, 14, 12, 13] and o["rec"]["s"] == 200, (o["staff"]["s"], o["rec"]["s"]))
        dh = o["own_diff"]["h"]
        ok("C6b", "TEST PATIENT TWO" in dh and "₹2,000" in dh and "₹1,500" in dh and "₹1,800" in dh and "reg page 4" in dh and "TEST PATIENT FIVE" in dh
           and "no amount written" in dh and "TEST PATIENT ONE" not in dh and "Register differs · 1" in dh, dh[-1500:])
        ok("C6c", o["bh"]["s"] == 200 and "lang='en'" in o["bh"]["h"] and "TEST PATIENT TWO" in o["bh"]["h"], o["bh"]["s"])
        ok("C6d", ids(o["own_fy"]["h"]) == [1], ids(o["own_fy"]["h"]))
        ok("C6e", ids(o["own_first"]["h"])[:2] == [3, 10], ids(o["own_first"]["h"]))
        sb = o["subah"]["h"]
        ok("C7a", o["subah"]["s"] == 200 and "रजिस्टर में एंट्री वैसी ही है?" not in sb and "/finance/lab/register" in sb and "रजिस्टर शीट · 8 बाकी" in sb and "href='/finance/lab/register'>रजिस्टर</a>" in sb, (o["subah"]["s"], re.findall(r"<div class='tabs'>.{0,600}", sb)[:1]))
        ok("C7b", o["dm"][0].endswith("2025") and not re.search(r"20\d\d$", o["dm"][1]) and o["dm"][2] == "—", o["dm"])
        ok("C8a", o["me"]["s"] == 200 and 'href="/finance/lab/register">Register sheet' in o["me"]["h"], o["me"]["s"])
        ok("C8b", o["recpage"]["s"] == 200 and "href='/finance/lab/register'>Register</a>" in o["recpage"]["h"], o["recpage"]["s"])
        r11, r12, r13, r14 = [re.search(r"id='r%d'>.*?</tr>" % i, h, re.S).group(0) for i in (11, 12, 13, 14)]
        ok("C10a", "Lab No. <b>33</b>" in r12 and "Lab visits total ₹1,300" in r12 and "Lab No. <b>34</b>" in r13 and "Lab visits total ₹500" in r13
           and not re.search(r"<tr class='gap' id='r1[23]'", h), (r12[-700:], r13[-700:]))
        ok("C10b", "Lab No. <b>31</b>" in r11 and "Lab No. <b>36</b>" in r11 and "Lab No. <b>35</b>" not in r11 and "name only — check" in r11
           and "Lab visits total ₹1,577" in r11, r11[-900:])
        ok("C10c", r1.count("class=v>") == 1, r1.count("class=v>"))
        ok("C11", "the year written as the IPD — check" in r11 and "discharge before admission — check" in r14 and "No lab visit found" in r14
           and "— check" not in re.sub(r"name only — check", "", r12), (r11[:600], r14[:600]))
        q = run(code, "dash", setting="-")
        ok("C9", q["staff"]["s"] == 403 and q["own"]["s"] == 200, (q["staff"]["s"], q["own"]["s"]))
    except Exception as ex:                                                # noqa: BLE001
        ok("RUN", False, "%s: %s" % (type(ex).__name__, ex))
    return res


OLDC = os.path.join(TMP, "oldc"); os.makedirs(OLDC)
for fn in ("lab_door.py", "lab_register.py"):
    shutil.copy(os.path.join(LIVE, fn), OLDC)
NEWC = os.path.join(TMP, "newc"); os.makedirs(NEWC)
shutil.copy(os.path.join(LIVE, "lab_door.py"), NEWC)                       # S1532: lab_door as S1531 left it; the new lab_register
shutil.copy(os.path.join(NEW, "lab_register.py"), NEWC)
R = walk(NEWC)
print("-- control: the old lab_register.py")
C = walk(OLDC)
red = 0
src = open(os.path.join(NEW, "lab_register.py"), encoding="utf-8").read()
for k, (a, b) in MUT.items():
    if src.count(a) != 1:
        print("MUTANT %s not found" % k); continue
    mdir = os.path.join(TMP, k); os.makedirs(mdir)
    shutil.copy(os.path.join(LIVE, "lab_door.py"), mdir)
    open(os.path.join(mdir, "lab_register.py"), "w", encoding="utf-8").write(src.replace(a, b))
    print("-- mutant %s" % k)
    red += 0 if all(walk(mdir)) else 1
shutil.rmtree(TMP, ignore_errors=True)
print("CONTROL %s" % ("red" if not all(C) else "GREEN (proves nothing)"))
print("MUTANTS %d/%d red" % (red, len(MUT)))
print("WALK %d/%d" % (sum(R), len(R)))

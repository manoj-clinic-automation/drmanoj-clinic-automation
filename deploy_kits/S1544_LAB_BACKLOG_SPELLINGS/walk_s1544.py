#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1544.py <folder with the new lab_register.py> <folder with the live lab_*.py and lab_reader.py> <home_frame.py>
S1544_LAB_BACKLOG_SPELLINGS (NK Pathology, session 753, 22-Dec-2026) through the real Flask mount (lab_door.init), on MADE-UP databases of lab_reader's and
lab_k2's own schema; every name and number made up. A = where each case stands; B = the staff's page; C = the slips; D = DTH's register; E = the marked and the
decided; G = the figure used reaches the receivable, DTH payments and the discharge register, one case counted once, the workbook's table unwritten; H = who may;
K = the kept list follows a change; L = the links. The old lab_register.py is the control. Last lines: CONTROL . MUTANTS r/n red . WALK ok/n."""
import datetime as dt
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile

MUT = {"m1": ("and r[\"slips\"] in (len(vs), len(set(v[\"date\"] for v in vs)))", "and r[\"slips\"]"),
       "m2": ("r[\"lab\"] is not None and not r[\"byname\"] and (eq", "r[\"lab\"] is not None and (eq"),
       "m3": ("(UPPER(COALESCE(company,'')) LIKE '%DTH%'", "(1=1"),
       "m4": ("P.cases, P.left, LD.lab_con = _w_cases(P.cases), _w_left(P.left), _w_con(LD.lab_con)", "P.cases, P.left = _w_cases(P.cases), _w_left(P.left)"),
       "m5": ("if any(eq(have + summed([e[2] for e in es]), a) for a in aim):", "if True:"),
       "m6": ("    if a in (\"decide\", \"reopen\") and not boss(u):", "    if False:"),
       "m7": ("                xs = [r for r in xs if r[\"key\"] not in off]\n", ""),
       "m8": ("r[\"ours\"] = f[0] if f[0] is not None else r[\"ours\"]", "pass"),
       "m9": ("    if _KEEP.get(\"k\") != k:", "    if not _KEEP:"),
       "m10": ("eq(r[\"st\"], xl) or eq(r[\"once\"], xl)", "eq(r[\"st\"], xl)"),
       "m12": ("if len(ip) > 1 or (n > 1", "if (n > 1"),
       "m13": ("if len(ip) == 1:   ", "if False:   "),
       "m14": ("for least in (0.84, 0.72):", "for least in (0.84,):"),
       "m11": ("e[1] == r[\"key\"]]\n        taken.update(e[0] for e in xs)\n", "e[1] == r[\"key\"]]\n")}
K2 = """
CREATE TABLE IF NOT EXISTS admissions (id INTEGER PRIMARY KEY AUTOINCREMENT, fy TEXT, scheme TEXT, sheet TEXT, sno INTEGER,
  month TEXT, name TEXT, name_key TEXT, doctor TEXT, doa TEXT, dod TEXT, ipd TEXT, uhid TEXT, amount REAL, paid_month TEXT,
  bill_dates TEXT, remarks TEXT, source TEXT, loaded_from TEXT, loaded_at TEXT);
CREATE TABLE IF NOT EXISTS admission_bill (admission_id INTEGER, kind TEXT, ref TEXT, date TEXT, amount REAL, tests TEXT,
  match TEXT, PRIMARY KEY (kind, ref));
CREATE TABLE IF NOT EXISTS k2_state (k TEXT PRIMARY KEY, v TEXT);
CREATE TABLE IF NOT EXISTS stmt_lines (id INTEGER PRIMARY KEY AUTOINCREMENT, zip TEXT, file TEXT, sheet TEXT, rown INTEGER,
  date TEXT, name TEXT, name_key TEXT, scheme TEXT, amount REAL, receipt TEXT, ipd TEXT, uhid TEXT, description TEXT, UNIQUE (file, sheet, rown));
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
        out[name] = {"s": r.status_code, "h": r.get_data().decode("utf-8", "replace")}

    def post(name, u, body):
        who["user"] = u
        r = cl.post("/finance/lab/register/do", json=body)
        try:
            j = r.get_json(silent=True) or {}
        except Exception:                                                  # noqa: BLE001
            j = {}
        out[name] = {"s": r.status_code, "j": j}
    def stages(name):
        import lab_register as R
        c = sqlite3.connect(os.environ["LAB_DB"])
        rs = R.load(c)
        out[name] = dict((str(r["id"]), r.get("stage")) for r in rs)
        out[name + "u"] = dict((str(r["id"]), [r["use"][0], r["use"][1], r["ipd"]]) for r in rs if "use" in r)
        c.close()

    def money(name):
        import lab_dthpay as P, lab_discharge as LD, lab_month as M
        c = sqlite3.connect(os.environ["LAB_DB"])
        P.ensure(c)
        L = dict((r["key"], [r["ours"], r["scheme"], r["ipd"]]) for r in P.left(c))
        o = sum(e[k][1] for fy in M.owed(c).values() for e in fy.values() for k in ("ayushman", "tpa"))
        raw = [list(r) for r in c.execute("SELECT id, scheme, ipd, amount FROM admissions ORDER BY id")]
        c.close()
        d = LD.lab_con()
        v = LD.load(d, {"fy": "all", "scheme": "both", "from": "", "to": "", "notpaid": False, "q": "", "tab": "reg"})
        ro = ""
        try:
            d.execute("UPDATE main.admissions SET amount=1")
        except Exception as ex:
            ro = type(ex).__name__
        d.close()
        out[name] = {"left": L, "owed": o, "raw": raw, "reg": dict((str(x["id"]), [x["amount"], x["scheme"], x["ipd"]]) for x in v["adm"]), "ro": ro}
    S = lambda k, n, t="": {"a": "slips", "key": str(k), "n": str(n), "tick": t}
    U = "/finance/lab/register"
    if part == "main":
        stages("s0"); money("m0")
        for n, u, p in (("own", "manoj", U), ("staff", "sandeep", U), ("aug", "sandeep", U + "?v=slip&m=2026-08"), ("jun", "sandeep", U + "?v=slip&m=2026-06"), ("rec", "shivani", U), ("bh", "bhawna", U), ("none", "xyz", U), ("reg0", "sandeep", U + "?v=reg"),
                        ("subah", "sandeep", "/finance/lab/subah"), ("me", "manoj", "/finance/lab/me"), ("recpage", "shivani", "/finance/lab/r")):
            get(n, u, p)
        post("bad_n", "sandeep", S(5, "x", "tpa")); post("bad_t", "sandeep", S(5, 1)); post("bad_u", "xyz", S(5, 1, "tpa")); post("bad_auto", "sandeep", S(1, 1, "ayushman")); post("bad_paid", "sandeep", S(8, 1, "tpa"))
        post("bad_dec", "sandeep", {"a": "decide", "key": "5", "v": "zero"}); post("bad_dec2", "manoj", {"a": "decide", "key": "5", "v": "zero"})
        post("c5", "sandeep", S(5, 2, "ayushman")); post("c6", "sandeep", S(6, 1, "tpa")); post("c7", "sandeep", S(7, 0)); post("c11", "sandeep", S(11, 0)); post("c23", "sandeep", S(23, 3, "tpa"))
        post("c12", "sandeep", S(12, 2, "ayushman")); stages("s1"); money("m1"); get("reg1", "sandeep", U + "?v=reg&m=2026-07")
        post("d7", "sandeep", {"a": "dth", "key": "7", "v": "no"}); stages("s2"); get("boss", "bhawna", U + "?v=boss"); get("mine", "sandeep", U + "?v=mine")
        post("e11", "manoj", {"a": "decide", "key": "11", "v": "other", "amount": "1,250", "note": "ok"}); post("e7", "bhawna", {"a": "decide", "key": "7", "v": "zero"}); post("e23b", "manoj", {"a": "decide", "key": "23", "v": "other", "amount": ""})
        stages("s3"); money("m3"); get("closed", "manoj", U + "?v=closed"); get("disc", "manoj", "/finance/lab/discharge?fy=2026-27"); get("recv", "manoj", "/finance/lab/month?v=dth"); get("old", "manoj", "/finance/lab/dthpay")
        get("xlsx", "manoj", "/finance/lab/discharge.xlsx?fy=2026-27"); out["xlsx"] = {"s": out["xlsx"]["s"]}
        post("r11", "manoj", {"a": "reopen", "key": "11"}); stages("s4"); money("m4")
        post("f_no", "manoj", {"a": "second", "key": "0"})
        c = sqlite3.connect(os.environ["LAB_DB"])
        c.execute("UPDATE bills SET net=900 WHERE refno='503'"); c.commit(); c.close(); money("m5")
        c = sqlite3.connect(os.environ["LAB_DB"])
        out["who"] = sorted(set((r[0], r[1]) for r in c.execute("SELECT who, via FROM lab_answer WHERE kind='register' AND field IN ('slips','final')")))
    else:
        get("staff", "sandeep", U); get("own", "manoj", U)
    print("PAGE " + json.dumps(out))
    sys.exit(0)

NEW, LIVE, FRAME = [os.path.abspath(x) for x in sys.argv[1:4]]
ME = os.path.abspath(__file__)
TMP = tempfile.mkdtemp(prefix="w1542_")
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
D0 = dt.datetime.now(IST).date()
iso = lambda k: (D0 - dt.timedelta(days=k)).isoformat()                    # noqa: E731
with open(os.path.join(LIVE, "lab_reader.py"), encoding="utf-8") as fh:
    SCHEMA = re.search(r'SCHEMA = """(.*?)"""', fh.read(), re.S).group(1)
sys.path[:0] = [LIVE]
import lab_staff as LS0                                                    # noqa: E402 -- its own SCHEMA (lab_answer, lab_discharge)
DTHPAY_LINE = ("CREATE TABLE IF NOT EXISTS dthpay_line (id INTEGER PRIMARY KEY AUTOINCREMENT, stmt INTEGER, key TEXT, state TEXT NOT NULL, month TEXT, paid REAL, ours REAL,"
               " ipd TEXT, fy TEXT, scheme TEXT, name TEXT, note TEXT, decided TEXT, who TEXT, at TEXT NOT NULL, gone_at TEXT, gone_by TEXT)")

# (id, fy, scheme, sno, name, doa, dod, ipd, amount, paid_month, bill_dates)
ADM = [(1, "2024-25", "ayushman", 3, "TEST ONE", "2024-08-03", "2024-08-09", "311", 1200, "", ""),        # Excel = Labmate by the IPD
       (2, "2025-26", "tpa", 7, "TEST TWO", "2025-10-03", "2025-10-09", "412", 1500, "", ""),             # Excel = statement (one line typed twice), Labmate none
       (3, "2026-27", "ayushman", 2, "TEST THREE", "2026-05-01", "2026-05-04", "413", 900, "", ""),       # Labmate by the IPD = statement 700: 700 used
       (4, "2026-27", "ayushman", 4, "TEST FOUR", "2026-05-10", "2026-05-12", "414", 500, "", ""),        # Labmate by the NAME = statement 300: not enough, slips
       (5, "2026-27", "ayushman", 5, "TEST FIVE", "2026-06-08", "2026-06-12", "415", 700, "", ""),        # Labmate 400 in two bills, statement none: 2 slips -> 400
       (6, "2026-27", "ayushman", 6, "TEST SIX", "2026-06-15", "2026-06-18", "416", 800, "", ""),         # statement 650 alone: 1 slip, ticked TPA -> 650 as TPA
       (7, "2026-27", "tpa", 8, "TEST SEVEN", "2026-07-05", "2026-07-06", "417", 300, "", ""),            # nothing anywhere: slips, then DTH's register, then marked
       (8, "2025-26", "tpa", 9, "TEST EIGHT", "2025-07-09", "2025-07-12", "418", 650, "", ""),            # paid on DTH payments
       (9, "2025-26", "tpa", 10, "TEST NINE", "2025-07-19", "2025-07-22", "419", 650, "Aug-2025", ""),    # paid in the Excel
       (10, "2024-25", "ayushman", 9, "TEST FAZAL TEN", "2024-12-01", "2024-12-03", "420", 400, "", ""),  # the statement spells it FAJAL, the same money
       (11, "2026-27", "ayushman", 11, "TEST ELEVEN", "2026-06-20", "2026-06-22", "421", 1600, "", ""),   # Labmate 600; no slip found -> Labmate's, marked
       (12, "2026-27", "ayushman", 12, "TEST FAZAL XII", "2026-06-25", "2026-06-27", "422", 1000, "", ""),# the statement's FAJAL XII is of other money: not taken
       (13, "2026-27", "ayushman", 13, "TEST FOUR", "2026-05-12", "2026-05-14", "424", 300, "", ""),       # his next stay: the bill and the line belong to the first
       (21, "2026-27", "ayushman", 41, "TEST AUG ONE", "", "", "", 1100, "", "03-08 to 05-08 (2 bills)"), # statement = Labmate by the name, its IPD 611; also marked discharged on the app
       (22, "2026-27", "tpa", 42, "TEST AUG TWO", "", "", "", 550, "", "07-08 (1 bill)"),                 # no bill in Labmate: slips, never settled by itself
       (23, "2026-27", "tpa", 43, "TEST AUG THREE", "", "", "", 750, "", "09-08 (1 bill)"),
       (24, "2026-27", "ayushman", 44, "KAUSHALYA DEVI", "", "", "", 1000, "", "11-08 to 12-08 (2 bills)"),     # two spellings in Labmate, one IPD, the same money
       (25, "2026-27", "ayushman", 45, "SHAKUNTALA RANI", "", "", "", 700, "", "14-08 to 15-08 (2 bills)"),    # the same money, but bills of two IPDs: never one case
       (26, "2026-27", "tpa", 46, "VIMLESH", "", "", "", 800, "", "17-08 to 18-08 (2 bills)")]                 # one bill under her name, one of the same IPD under another               # Labmate 500; three slips fit nothing: Labmate's, marked
B = lambda ref, d, srl, net, ipd, fy, nm="TEST", co="DTH AYUSHMAN": ("labpc", ref, d, srl, net, ipd, fy, nm, co)                  # noqa: E731
BILLS = [B("501", "2024-08-04", "45", 1200, "311", "2024-25"), B("503", "2026-05-02", "88", 700, "413", "2026-27"), B("504", "2026-05-11", "91", 300, "", "2026-27", "TEST FOUR"),
         B("505", "2026-06-09", "31", 200, "415", "2026-27"), B("506", "2026-06-10", "33", 200, "415", "2026-27"), B("507", "2026-06-21", "34", 600, "421", "2026-27"),
         B("611", "2026-08-03", "35", 600, "611", "2026-27", "TEST AUGONE"), B("612", "2026-08-05", "36", 500, "611", "2026-27", "MR TEST AUG ONE"), B("613", "2026-08-09", "37", 500, "", "2026-27", "TEST AUG THREE", "DTH CASHLESS"),
         B("621", "2026-08-11", "41", 400, "620", "2026-27", "KOSALYA DEVI"), B("622", "2026-08-12", "42", 600, "620", "2026-27", "KAUSHLIYA DEVI"), B("623", "2026-08-14", "43", 300, "621", "2026-27", "SHAKUNTLA RANI"),
         B("624", "2026-08-15", "44", 400, "622", "2026-27", "SAKUNTALA RANI"), B("625", "2026-08-17", "45", 300, "630", "2026-27", "VIMLESH"), B("626", "2026-08-18", "46", 500, "630", "2026-27", "PQR"),
         B("614", "2026-08-07", "38", 550, "", "2026-27", "TEST AUG TWO", "1 NKP")]                       # not DTH's: never evidence
ST = [("2025-10-05", "TEST TWO", "tpa", 700), ("2025-10-05", "TEST TWO", "tpa", 700), ("2025-10-07", "TEST TWO", "tpa", 800), ("2026-05-02", "TEST THREE", "ayushman", 700), ("2026-05-11", "TEST FOUR", "ayushman", 300),
      ("2026-06-16", "TEST SIX", "ayushman", 650), ("2024-12-02", "TEST FAJAL TEN", "ayushman", 400), ("2026-06-26", "TEST FAJAL XII", "ayushman", 333)]
AB = [(1, "labmate", "labpc:501", "2024-08-04", 1200, "", "ipd"), (2, "statement", "stmt:9", "2025-10-05", 1500, "OCT", "statement")]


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
    for (i, fy, sch, sno, nm, doa, dod, ipd, amt, paid, bd) in ADM:
        L.execute("INSERT INTO admissions (id, fy, scheme, sheet, sno, month, name, doa, dod, ipd, uhid, amount, paid_month, bill_dates, source) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,'excel')",
                  (i, fy, sch, sch.upper(), sno, (dod or doa)[:7] or "2026-08", nm, doa or None, dod or None, ipd or None, "U%d" % (900 + i) if dod else None, amt, paid or None, bd or None))
    for (src, ref, d_, srl, net, ipd, fy, nm, co) in BILLS:
        L.execute("INSERT INTO bills (source, refno, bill_date, fy, srlno, name, company, net, ipd_no, cancelled) VALUES (?,?,?,?,?,?,?,?,?,0)", (src, ref, d_, fy, srl, nm, co, net, ipd or None))
    L.executemany("INSERT INTO stmt_lines (zip, file, sheet, rown, date, name, scheme, amount) VALUES ('z','f','CREDIT',?,?,?,?,?)", [(i + 2,) + x for i, x in enumerate(ST)])
    L.execute("INSERT INTO lab_discharge (ipd, fy, scheme, name, uhid, doa, dod, bills, total, stamp_fy, stamp_no, who, at) VALUES ('611','2026-27','ayushman','TEST AUG ONE','U77','2026-08-02','2026-08-06',2,1100,'2026-27',5,'ranjit',?)", (iso(1) + " 10:00:00",))
    L.executemany("INSERT INTO admission_bill VALUES (?,?,?,?,?,?,?)", AB)
    A = lambda key, v, via="staff": L.execute("INSERT INTO lab_answer (kind, key, field, value, who, at, via) VALUES ('register',?,'same',?,'ranjit',?,?)",  # noqa: E731
                                             (key, v, "%s 10:00:00" % iso(3), via))
    for k, v in (("4", "haan"), ("5", "nahi")):
        A(k, v)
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


import html as _h                                                          # noqa: E402


def walk(code):
    res, crash = [], []

    def ok(name, cond, why=""):
        res.append(bool(cond)); print("%s %-4s %s" % ("GREEN" if cond else "RED  ", name, "" if cond else str(why)[:500]))
    try:
        o = run(code)
        if os.environ.get("W1544_DUMP") and code == NEWC:
            for k in ("own", "staff", "aug", "reg1", "boss", "closed", "mine"):
                open(os.path.join(os.environ["W1544_DUMP"], k + ".html"), "w", encoding="utf-8").write(o[k]["h"])
        s = [o["s%d" % i] for i in range(5)]
        v = [o.get("s%du" % i, {}) for i in range(5)]
        ok("A1", s[0] == {"1": "auto", "2": "auto", "3": "auto", "4": "slip", "5": "slip", "6": "slip", "7": "slip", "10": "auto", "11": "slip", "12": "slip", "13": "slip", "21": "auto", "22": "slip", "23": "slip", "24": "auto", "25": "slip", "26": "auto"}, s[0])
        ok("A2", v[0].get("3") == [700, "ayushman", "413"] and v[0]["21"] == [1100, "ayushman", "611"] and v[0]["24"] == [1000, "ayushman", "620"] and v[0]["26"] == [800, "tpa", "630"] and v[0]["4"][0] == 500 and v[0]["2"][0] == 1500, v[0])
        seen = lambda h: re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<(style|script)[^>]*>.*?</\1>", "", h))                                 # noqa: E731
        p, a = o["staff"]["h"], seen(o["aug"]["h"])
        ok("B1", o["staff"]["s"] == 200 and "lang='hi'" in p and "Aug 2026 · 3" in p and "Jun 2026 · 4" in p and "TEST FOUR" in p and "TEST ONE" not in p, seen(p)[:600])
        ok("B2", "TEST AUG TWO" in a and "TEST AUG THREE" in a and "7 Aug 2026" in a and "नाम से" in re.sub(r"\s+", " ", a) and "सिर्फ़ नीचे लिखे नामों की" in a and not re.search("₹|Labmate|550|750", a), a[:700])
        ok("B3", "TEST FIVE" in o["jun"]["h"] and "IPD <b>415</b>" in o["jun"]["h"], seen(o["jun"]["h"])[:500])
        ok("C1", [o[k]["s"] for k in ("bad_n", "bad_t", "bad_u", "bad_auto", "bad_paid")] == [400, 400, 403, 409, 404], [o[k] for k in ("bad_n", "bad_t", "bad_u", "bad_auto", "bad_paid")])
        ok("C2", s[1]["5"] == "settled" and v[1]["5"][0] == 400 and "पक्की" in o["c5"]["j"].get("html", ""), (s[1], v[1].get("5"), o["c5"]))
        ok("C3", s[1]["6"] == "settled" and v[1]["6"][:2] == [650, "tpa"], (s[1], v[1].get("6")))
        ok("C4", s[1]["7"] == "reg" and "TEST SEVEN" in o["reg1"]["h"], s[1])
        ok("C5", s[1]["11"] == "boss" and v[1]["11"][0] == 600 and s[1]["23"] == "boss" and v[1]["23"][0] == 500 and s[1]["12"] == "boss" and v[1]["12"][0] == 1000, (s[1], v[1]))
        ok("C6", o["c5"]["j"]["left"] == 9 and o["c12"]["j"]["left"] == 5, (o["c5"]["j"].get("left"), o["c12"]["j"].get("left")))
        ok("D1", s[2]["7"] == "boss" and v[2]["7"][0] == 300, (s[2], v[2].get("7")))
        b = _h.unescape(o["boss"]["h"])
        ok("E1", "0 slips found; 1 visit in Labmate; 0 lines in DTH's statement" in b and "the name is not in DTH's register" in b and "Nothing needs doing here" in b and "lang='en'" in b, seen(b)[:900])
        ok("E2", o["bad_dec"]["s"] == 403 and o["bad_dec2"]["s"] == 409 and o["e23b"]["s"] == 400, (o["bad_dec"], o["bad_dec2"], o["e23b"]))
        ok("E3", s[3]["11"] == s[3]["7"] == "closed" and v[3]["11"][0] == 1250 and "₹1,250" in o["closed"]["h"], s[3])
        ok("E4", s[4]["11"] == "boss" and o["m4"]["left"]["x11"][0] == 600, (s[4], o["m4"]["left"].get("x11")))
        ow = seen(_h.unescape(o["own"]["h"]))
        ok("E5", "7 cases settled" in ow and "₹700 in place of ₹900" in ow and "₹700 used" in ow, ow[:700])
        m0, m1, m3 = o["m0"], o["m1"], o["m3"]
        ok("G1", m0["left"]["x3"][0] == 700 and m1["left"]["x6"][:2] == [650, "tpa"] and m3["left"]["x11"][0] == 1250 and "x7" not in m3["left"], m3["left"])
        ok("G2", "x21" not in m0["left"] and m0["left"].get("i611|2026-27", [0])[0] == 1100 and m0["left"]["x22"][0] == 550, m0["left"])
        ok("G3", m0["owed"] == 1200 + 1500 + 700 + 500 + 700 + 800 + 300 + 400 + 1600 + 1000 + 1100 + 550 + 750 + 300 + 1000 + 700 + 800, m0["owed"])
        ok("G4", m3["reg"]["3"][0] == 700 and m3["reg"]["6"][:2] == [650, "tpa"] and m3["reg"]["7"][0] == 0 and m3["reg"]["1"] == m0["reg"]["1"], m3["reg"])
        ok("G5", m0["raw"] == m3["raw"] == o["m4"]["raw"] and m3["ro"], (m3["ro"],))
        ok("G6", [o[k]["s"] for k in ("disc", "recv", "old", "xlsx")] == [200] * 4 and not any("Traceback" in o[k].get("h", "") for k in ("disc", "recv", "old")), [o[k]["s"] for k in ("disc", "recv", "old", "xlsx")])
        ok("K1", o["m5"]["left"]["x3"][0] == 900 and m0["left"]["x3"][0] == 700, o["m5"]["left"].get("x3"))
        ok("F1", o["f_no"]["s"] == 400, o["f_no"])
        ok("H1", o["none"]["s"] == 403 and o["rec"]["s"] == 200 and o["bh"]["s"] == 200, [o[k]["s"] for k in ("none", "rec", "bh")])
        ok("H2", o["who"] == [["bhawna", "sheet"], ["manoj", "sheet"], ["sandeep", "sheet"]], o["who"])
        ok("H3", "TEST FIVE" in o["mine"]["h"] and "value='2'" in o["mine"]["h"], seen(o["mine"]["h"])[:500])
        q = run(code, "dash", setting="-")
        ok("H4", q["staff"]["s"] == 403 and q["own"]["s"] == 200, (q["staff"]["s"], q["own"]["s"]))
        sb = o["subah"]["h"]
        ok("L1", "पुराने केस: पर्ची मिलान · 10 बाकी" in sb and "href='/finance/lab/register'>पुराने केस</a>" in sb, re.findall(r"पुराने केस.{0,60}", sb))
        ok("L2", 'href="/finance/lab/register">DTH backlog' in o["me"]["h"] and "href='/finance/lab/register'>DTH backlog</a>" in o["recpage"]["h"], "")
    except Exception as ex:                                                # noqa: BLE001
        crash.append(1)
        ok("RUN", False, "%s: %s" % (type(ex).__name__, ex))
    walk.crashed = bool(crash)                                             # a crash is no proof: a mutant must go red on a check
    return res


OLDC = os.path.join(TMP, "oldc"); os.makedirs(OLDC)
for fn in ("lab_door.py", "lab_register.py"):
    shutil.copy(os.path.join(LIVE, fn), OLDC)
NEWC = os.path.join(TMP, "newc"); os.makedirs(NEWC)
shutil.copy(os.path.join(LIVE, "lab_door.py"), NEWC)                       # lab_door as S1531 left it; the new lab_register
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
    red += 1 if not all(walk(mdir)) and not walk.crashed else 0
shutil.rmtree(TMP, ignore_errors=True)
print("CONTROL %s" % ("red" if not all(C) else "GREEN (proves nothing)"))
print("MUTANTS %d/%d red" % (red, len(MUT)))
print("WALK %d/%d" % (sum(R), len(R)))

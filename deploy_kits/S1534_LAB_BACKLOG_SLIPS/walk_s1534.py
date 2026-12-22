#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1534.py <folder with the new lab_register.py> <folder with the live lab_*.py and lab_reader.py> <home_frame.py>
S1534_LAB_BACKLOG_SLIPS (NK Pathology, session 753, 22-Dec-2026) through the real Flask mount (lab_door.init), on MADE-UP databases of lab_reader's and
lab_k2's own schema; every name and number made up. A = where each row stands at first; B = the staff's page: by month, no amount or count of ours; C = the
slips; D = DTH's register; E = the decisions; F = the rows once called 'same'; G = a decision reaches the receivable, DTH payments and the discharge register, the
workbook's table unwritten; H = who may; L = the links. The old lab_register.py is the control. Last lines: CONTROL . MUTANTS r/n red . WALK ok/n."""
import datetime as dt
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile

MUT = {"m1": ("r[\"slips\"] in (len(r[\"live\"]), len(set(v[\"date\"] for v in r[\"live\"])))", "r[\"slips\"] >= 0"),
       "m2": ("if r[\"tick\"] == r[\"scheme\"] and not r[\"gap\"] and not r[\"stmt\"] else", "if not r[\"gap\"] and not r[\"stmt\"] else"),
       "m3": ("if r[\"same\"] == \"haan\" and r[\"live\"] and not r[\"gap\"]:", "if r[\"same\"] == \"haan\":"),
       "m4": ("P.cases, P.left, LD.lab_con = _w_cases(P.cases), _w_left(P.left), _w_con(LD.lab_con)", "P.cases, P.left = _w_cases(P.cases), _w_left(P.left)"),
       "m5": ("[r for r in fn(c) if not r.get(\"dropped\")]", "fn(c)"),
       "m6": ("    if a in (\"decide\", \"reopen\") and not boss(u):", "    if False:"),
       "m7": ("not r[\"gap\"] and not r[\"stmt\"] and (r[\"same\"] == \"haan\" or not r[\"byname\"])", "not r[\"gap\"] and not r[\"stmt\"]"),
       "m8": ("r[\"ours\"] = f[0] if f[0] is not None else r[\"ours\"]", "pass")}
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
        out[name] = dict((str(r["id"]), r.get("stage")) for r in R.load(c))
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
        stages("s0"); money("m0"); get("y4", "sandeep", U + "?v=slip&m=2025-06"); get("y16", "sandeep", U + "?v=slip&m=2026-06")
        for n, u, p in (("own", "manoj", U), ("staff", "sandeep", U), ("rec", "shivani", U), ("bh", "bhawna", U), ("none", "xyz", U), ("reg0", "sandeep", U + "?v=reg"),
                        ("okv", "manoj", U + "?v=ok"), ("subah", "sandeep", "/finance/lab/subah"), ("me", "manoj", "/finance/lab/me"), ("recpage", "shivani", "/finance/lab/r")):
            get(n, u, p)
        out["m2024"] = None
        post("bad_n", "sandeep", S(2, "x", "tpa")); post("bad_t", "sandeep", S(2, 1)); post("bad_u", "xyz", S(2, 1, "tpa")); post("bad_auto", "sandeep", S(1, 1, "ayushman")); post("bad_paid", "sandeep", S(8, 1, "tpa"))
        post("bad_dec", "sandeep", {"a": "decide", "key": "2", "v": "zero"}); post("bad_dec2", "manoj", {"a": "decide", "key": "2", "v": "zero"}); post("bad_noipd", "sandeep", S(11, 1, "ayushman"))
        post("c12", "sandeep", S(12, 2, "tpa")); post("c13", "sandeep", S(13, 1, "ayushman")); post("c15", "sandeep", S(15, 3, "ayushman")); post("c9", "sandeep", S(9, 1, "ayushman")); post("c2", "sandeep", S(2, 1, "tpa"))
        post("c17", "sandeep", S(17, 0)); stages("s1")
        post("c5", "sandeep", S(5, 1, "tpa")); stages("s1b"); post("c5b", "sandeep", S(5, 1, "ayushman")); stages("s1c")
        post("d15", "sandeep", {"a": "dth", "key": "15", "v": "yes"}); post("d17", "sandeep", {"a": "dth", "key": "17", "v": "no"})
        post("d11b", "sandeep", {"a": "dth", "key": "11", "v": "yes"}); post("d11", "sandeep", {"a": "dth", "key": "11", "v": "yes", "ipd": "0611"}); post("d3", "sandeep", {"a": "dth", "key": "3", "v": "no"}); stages("s2")
        get("boss", "bhawna", U); get("mine", "sandeep", U + "?v=mine")
        post("e13", "manoj", {"a": "decide", "key": "13", "v": "lab", "kind": "ayushman", "note": "ok"}); post("e15", "bhawna", {"a": "decide", "key": "15", "v": "other", "amount": "1,250"}); post("e17", "manoj", {"a": "decide", "key": "17", "v": "zero"})
        post("e2", "manoj", {"a": "decide", "key": "2", "v": "other", "amount": ""}); stages("s3"); money("m3"); get("closed", "manoj", U + "?v=closed"); get("disc", "manoj", "/finance/lab/discharge?fy=2026-27"); get("recv", "manoj", "/finance/lab/month"); get("old", "manoj", "/finance/lab/dthpay/old")
        get("xlsx", "manoj", "/finance/lab/discharge.xlsx?fy=2026-27"); out["xlsx"] = {"s": out["xlsx"]["s"]}
        post("r15", "manoj", {"a": "reopen", "key": "15"}); stages("s4"); money("m4")
        post("f_no", "manoj", {"a": "second", "key": "0"})
        c = sqlite3.connect(os.environ["LAB_DB"])
        out["who"] = sorted(set((r[0], r[1]) for r in c.execute("SELECT who, via FROM lab_answer WHERE kind='register' AND field IN ('slips','final')")))
    else:
        get("staff", "sandeep", U); get("own", "manoj", U)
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
ADM = [(1, "2024-25", "ayushman", 3, "TEST ONE", "2024-08-03", "2024-08-09", "311", 1200, ""),          # agrees by the IPD: auto
       (2, "2025-26", "tpa", 7, "TEST TWO", "2025-10-03", "2025-10-09", "412", 1500, ""),               # DTH statement only
       (3, "2025-26", "ayushman", 2, "TEST THREE", "2025-05-01", "2025-05-04", "", 900, ""),             # no IPD at all: the register first
       (4, "2025-26", "ayushman", 4, "TEST FOUR", "2025-06-01", "2025-06-04", "414", 500, ""),           # 'same' said, no visit: slips
       (5, "2024-25", "ayushman", 5, "TEST FIVE", "2024-06-08", "2024-06-12", "415", 700, ""),           # agrees, but 'No' from the phone: slips
       (6, "2025-26", "ayushman", 6, "TEST SIX", "2025-07-01", "2025-07-03", "416", 800, "Aug-2025"),    # paid
       (7, "2025-26", "tpa", 8, "TEST SEVEN", "2025-07-05", "", "417", 300, ""),                         # not discharged
       (8, "2025-26", "tpa", 9, "TEST EIGHT", "2025-07-09", "2025-07-12", "418", 650, ""),               # paid on DTH payments
       (9, "2024-25", "ayushman", 8, "TEST NINE", "2024-11-01", "2024-11-05", "419", 600, ""),           # found by name only: slips
       (10, "2024-25", "ayushman", 9, "TEST TEN", "2024-12-01", "2024-12-03", "420", 400, ""),           # 'same' said, agrees: auto
       (11, "2026-27", "ayushman", 1, "TEST ELEVEN", "2026-04-01", "2026-04-06", "2026", 800, ""),       # the year as the IPD
       (12, "2026-27", "tpa", 2, "TEST TWELVE", "2026-04-03", "2026-05-07", "512", 1300, ""),            # three bills on two days, amount agrees, 'No'
       (13, "2026-27", "tpa", 3, "TEST THIRTEEN", "2026-04-10", "2026-04-12", "513", 900, ""),           # Labmate 500; ticked Ayushman
       (15, "2026-27", "ayushman", 5, "TEST FIFTEEN", "2026-06-13", "2026-06-20", "515", 1600, ""),      # one visit of 600; three slips
       (16, "2026-27", "ayushman", 6, "TEST SIXTEEN", "2026-06-14", "2026-06-20", "516", 1600, ""),      # 'same' said, Labmate 600: slips
       (17, "2026-27", "ayushman", 7, "TEST SEVENTEEN", "2026-07-02", "2026-07-05", "517", 100, "")]     # nothing anywhere
B = lambda ref, d, srl, net, ipd, fy, nm="TEST": ("labpc", ref, d, srl, net, ipd, fy, nm)                  # noqa: E731
BILLS = [B("501", "2024-08-04", "45", 1200, "311", "2024-25"), B("502", "2024-11-02", "77", 600, "", "2024-25", "TEST NINE"), B("503", "2024-12-01", "88", 400, "420", "2024-25"),
         B("504", "2024-06-10", "91", 700, "415", "2024-25"), B("506", "2026-04-03", "33", 500, "512", "2026-27"), B("507", "2026-04-03", "34", 500, "512", "2026-27"), B("508", "2026-04-05", "35", 300, "512", "2026-27"),
         B("509", "2026-04-11", "36", 500, "513", "2026-27"), B("510", "2026-06-14", "37", 600, "515", "2026-27"), B("511", "2026-06-15", "38", 600, "516", "2026-27"), B("512", "2026-04-02", "39", 800, "611", "2026-27", "SPELT OTHERWISE")]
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
    for (i, fy, sch, sno, nm, doa, dod, ipd, amt, paid) in ADM:
        L.execute("INSERT INTO admissions (id, fy, scheme, sheet, sno, month, name, doa, dod, ipd, uhid, amount, paid_month, source) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,'excel')",
                  (i, fy, sch, sch.upper(), sno, (dod or doa)[:7], nm, doa, dod, ipd, "U%d" % (900 + i), amt, paid))
    for (src, ref, d_, srl, net, ipd, fy, nm) in BILLS:
        L.execute("INSERT INTO bills (source, refno, bill_date, fy, srlno, name, company, net, ipd_no, cancelled) VALUES (?,?,?,?,?,?,'AYUSHMAN',?,?,0)", (src, ref, d_, fy, srl, nm, net, ipd))
    L.executemany("INSERT INTO admission_bill VALUES (?,?,?,?,?,?,?)", AB)
    A = lambda key, v, via="staff": L.execute("INSERT INTO lab_answer (kind, key, field, value, who, at, via) VALUES ('register',?,'same',?,'ranjit',?,?)",  # noqa: E731
                                             (key, v, "%s 10:00:00" % iso(3), via))
    for k, v in (("4", "haan"), ("5", "nahi"), ("10", "haan"), ("12", "nahi"), ("16", "haan")):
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
        if os.environ.get("W1534_DUMP") and code == NEWC:
            for k in ("own", "staff", "reg0", "boss", "closed", "okv", "mine"):
                open(os.path.join(os.environ["W1534_DUMP"], k + ".html"), "w", encoding="utf-8").write(o[k]["h"])
        s = [o["s%d" % i] for i in range(5)]
        ok("A1", s[0] == {"1": "auto", "2": "slip", "3": "reg", "4": "slip", "5": "slip", "9": "slip", "10": "auto", "11": "reg", "12": "slip", "13": "slip", "15": "slip", "16": "slip", "17": "slip"}, s[0])
        p = o["staff"]["h"]
        ok("B1", o["staff"]["s"] == 200 and "lang='hi'" in p and "Jun 2024 · 1" in p and "TEST FIVE" in p and "TEST NINE" not in p and "Nov 2024 · 1" in p, p[-900:])
        seen = re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<(style|script)[^>]*>.*?</\1>", "", p))
        ok("B2", "TEST FIVE" in seen and not re.search("₹|Labmate|700|To decide", seen), seen[:500])
        ok("B3", "TEST THREE" in o["reg0"]["h"] and "वहाँ लिखा IPD" in o["reg0"]["h"] and "1 May 2025 से 4 May 2025" in o["reg0"]["h"], o["reg0"]["h"][-900:])
        ok("C1", [o[k]["s"] for k in ("bad_n", "bad_t", "bad_u", "bad_auto", "bad_paid", "bad_noipd")] == [400, 400, 403, 409, 404, 400], [o[k] for k in ("bad_n", "bad_t", "bad_u", "bad_auto", "bad_paid", "bad_noipd")])
        ok("C2", s[1]["12"] == "settled" and s[1]["9"] == "settled" and "पक्की" in o["c12"]["j"].get("html", ""), (s[1], o["c12"]))
        ok("C3", s[1]["13"] == "boss" and s[1]["2"] == "boss", s[1])
        ok("C4", s[1]["15"] == "reg" and s[1]["17"] == "reg", s[1])
        ok("C6", o["s1b"]["5"] == "boss" and o["s1c"]["5"] == "settled", (o["s1b"]["5"], o["s1c"]["5"]))      # the other box ticked; a count saved again
        ok("C5", o["c12"]["j"]["left"] == 10 and o["c2"]["j"]["left"] == 7, (o["c12"]["j"].get("left"), o["c2"]["j"].get("left")))
        ok("D1", o["d11b"]["s"] == 400 and s[2]["11"] == "slip" and s[2]["15"] == "boss" and s[2]["17"] == "boss" and s[2]["3"] == "boss", s[2])
        b = _h.unescape(o["boss"]["h"])
        ok("E1", "3 slips in the bundle, 1 visit in Labmate; the name is in DTH's register; the amounts differ" in b and "the slip is ticked Ayushman, the Excel says TPA" in b and b.count("No slip, no visit and no register entry") == 1 and "without an IPD its slips could not be looked for" in b
           and "Labmate has no copy of these months" in b and "lang='en'" in b and "Send them to the staff" not in b, re.findall(r"<span class=go>.*?</span>", b))
        ok("E2", o["bad_dec"]["s"] == 403 and o["bad_dec2"]["s"] == 409 and o["e2"]["s"] == 400, (o["bad_dec"], o["bad_dec2"], o["e2"]))
        ok("E3", s[3]["13"] == s[3]["15"] == s[3]["17"] == "closed" and s[3]["2"] == "boss", s[3])
        ok("E4", "₹1,250" in o["closed"]["h"] and "as Ayushman" in o["closed"]["h"], o["closed"]["h"][-900:])
        ok("E5", s[4]["15"] == "boss" and o["m4"]["left"]["x15"][0] == 1600, (s[4], o["m4"]["left"].get("x15")))
        m0, m3 = o["m0"], o["m3"]
        ok("G1", m3["left"]["x13"] == [500, "ayushman", "513"] and m3["left"]["x15"][0] == 1250 and "x17" not in m3["left"] and m3["left"]["x11"][2] == "611", m3["left"])
        ok("G2", round(m0["owed"] - m3["owed"], 2) == 400 + 350 + 100, (m0["owed"], m3["owed"]))
        ok("G3", m3["reg"]["13"] == [500, "ayushman", "513"] and m3["reg"]["15"][0] == 1250 and m3["reg"]["17"][0] == 0 and m3["reg"]["11"][2] == "611" and m3["reg"]["1"] == m0["reg"]["1"], m3["reg"])
        ok("G4", m0["raw"] == m3["raw"] == o["m4"]["raw"] and m3["ro"], (m3["ro"],))
        ok("G5", [o[k]["s"] for k in ("disc", "recv", "old", "xlsx")] == [200] * 4 and not any("Traceback" in o[k].get("h", "") for k in ("disc", "recv", "old")), [o[k]["s"] for k in ("disc", "recv", "old", "xlsx")])
        ok("F1", o["f_no"]["s"] == 400 and "Send them to the staff" not in o["own"]["h"] and "TEST FOUR" in o["y4"]["h"] and "TEST SIXTEEN" in o["y16"]["h"], (o["f_no"], o["y4"]["h"][-400:]))
        ok("H1", o["none"]["s"] == 403 and o["rec"]["s"] == 200 and o["bh"]["s"] == 200 and "TEST ONE" in o["okv"]["h"], [o[k]["s"] for k in ("none", "rec", "bh")])
        ok("H2", o["who"] == [["bhawna", "sheet"], ["manoj", "sheet"], ["sandeep", "sheet"]], o["who"])
        ok("H3", "TEST TWELVE" in o["mine"]["h"] and "value='2'" in o["mine"]["h"], o["mine"]["h"][-500:])
        q = run(code, "dash", setting="-")
        ok("H4", q["staff"]["s"] == 403 and q["own"]["s"] == 200, (q["staff"]["s"], q["own"]["s"]))
        sb = o["subah"]["h"]
        ok("L1", "पुराने केस: पर्ची मिलान · 11 बाकी" in sb and "href='/finance/lab/register'>पुराने केस</a>" in sb, re.findall(r"पुराने केस.{0,60}", sb))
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
    red += 1 if not all(walk(mdir)) and not walk.crashed else 0
shutil.rmtree(TMP, ignore_errors=True)
print("CONTROL %s" % ("red" if not all(C) else "GREEN (proves nothing)"))
print("MUTANTS %d/%d red" % (red, len(MUT)))
print("WALK %d/%d" % (sum(R), len(R)))

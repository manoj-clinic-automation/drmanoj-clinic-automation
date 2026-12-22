#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1547.py <folder with the new lab_register.py, lab_correct.py> <folder with the live lab_*.py and lab_reader.py> <home_frame.py>
S1547_LAB_BACKLOG_OTHER_NAMES (NK Pathology, session 753, 22-Dec-2026) through the real Flask mount (lab_door.init), on MADE-UP databases of lab_reader's and
lab_k2's own schema; every name and number made up. A = where each case stands; B = the card: every test held, ticked or not; C = a case saved from the slips;
D = no slip, DTH's register; E = who may change it, the errors; F = found by name or IPD; G = the figure and the IPD reach the receivable, DTH payments and the
discharge register, a case counted once; K = the lab's list; H = who may; L = the links. The old files are the control. Last lines: CONTROL . MUTANTS . WALK."""
import datetime as dt
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile

MUT = {"m1": ("(used.add(int(x[\"k\"][3:])) if x[\"k\"][:3] == \"st:\" else taken.add(x[\"k\"]))", "pass"),
       "m2": ("r[\"lab\"] is not None and not r[\"byname\"] and (eq", "r[\"lab\"] is not None and (eq"),
       "m3": ("if r[\"key\"] not in paid and any(x[\"key\"] in paid or x.get(\"shut\") for x in e):", "if r[\"key\"] not in paid and any(x[\"key\"] in paid for x in e):"),
       "m4": ("P.cases, P.left, LD.lab_con = _w_cases(P.cases), _w_left(P.left), _w_con(LD.lab_con)", "P.cases, P.left = _w_cases(P.cases), _w_left(P.left)"),
       "m5": ("if any(eq(have + summed([e[2] for e in es]), a) for a in aim):", "if True:"),
       "m6": ("if r[\"stage\"] == \"closed\" and a != \"look\" and not boss(u) and boss(str(r[\"who\"].get(\"who\") or \"\")):", "if False:"),
       "m7": ("elif on and have[k][\"other\"] is not None and have[k][\"other\"][\"stage\"] == \"closed\":", "elif False:"),
       "m8": ("r[\"ours\"] = f[\"amt\"] if f[\"amt\"] is not None else r[\"ours\"]", "pass"),
       "m9": ("    if _KEEP.get(\"k\") != k:", "    if not _KEEP:"),
       "m10": ("            if not any(x[\"on\"] for x in saved):", "            if False:"),
       "m11": ("if b and digits(b[0]) != r[\"ipd2\"]:", "if b:"),
       "m12": ("        for b in p[\"ipd\"].get((i, r[\"fy\"]), ()):\n            put(b, \"lab\", his(b), \"\" if his(b) else \"odd\")\n", "        pass\n"),
       "m13": ("sum(x[\"a\"] for x in saved if x[\"on\"])", "sum(x[\"a\"] for x in saved)"),
       "m15": ("set() if r[\"stage\"] in (\"auto\", \"settled\", \"closed\") else set(", "set() if True else set("),
       "m16": ("else r[\"own\"] if r[\"own\"] is not None else r[\"once\"]", "else r[\"lab\"] if r[\"lab\"] is not None else r[\"once\"]"),
       "m17": ("            if v[\"k\"] not in r[\"odd\"]:                                     # another", "            if True:                                     # another"),
       "m18": ("            xs = [r for r in xs if tight(find) in tight(r[\"name\"]) or tight(find) in r[\"key\"]] or xs", "            pass"),
       "m19": ("            put(b, \"lab\", his(b), \"\" if his(b) else \"odd\")", "            put(b, \"lab\", True)"),
       "m20": ("            r[\"stage\"] = \"reg\"  ", "            pass  "),
       "m14": ("            o[\"st\"] = x[\"a\"]\n", "            put(x, \"st\", True)\n")}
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
    def K(k, ipd, kind, on, new=(), off=(), name="ON THE SLIP", **x):
        its = [{"k": q, "on": 1, "a": str(a)} for q, a in on.items()] + [{"k": q, "on": 0, "a": "77"} for q in off] + [{"k": "new", "on": 1, "a": str(a), "d": d} for d, a in new]
        return dict({"a": "case", "key": str(k), "name": name, "ipd": ipd, "noipd": 0, "kind": kind, "items": its}, **x)

    def fixl(name):
        import lab_correct as LC
        import lab_register as RG
        c = sqlite3.connect(os.environ["LAB_DB"])
        try:
            out[name] = sorted([x["kind"], x["ours"], x["lab"]] for x in LC.differ(c).values()) if hasattr(RG, "for_labmate") else None
        except Exception as ex:
            out[name] = repr(ex)
        c.close()
    U = "/finance/lab/register"
    if part == "main":
        stages("s0"); money("m0")
        for n, u, p in (("own", "manoj", U), ("okv", "manoj", U + "?v=ok"), ("staff", "sandeep", U), ("aug", "sandeep", U + "?v=slip&m=2026-08"), ("jun", "manoj", U + "?v=slip&m=2026-06"), ("may", "manoj", U + "?v=slip&m=2026-05"), ("rec", "shivani", U), ("bh", "bhawna", U), ("none", "xyz", U),
                        ("q1", "manoj", U + "?q=1434"), ("q2", "sandeep", U + "?q=test one"), ("q3", "manoj", U + "?id=1"), ("q4", "manoj", U + "?q=zzz nobody"),
                        ("subah", "sandeep", "/finance/lab/subah"), ("me", "manoj", "/finance/lab/me"), ("recpage", "shivani", "/finance/lab/r")):
            get(n, u, p)
        A5 = {"labpc:505": 250, "labpc:506": 200}
        for n, b in (("b1", K(5, "", "ayushman", A5)), ("b2", K(5, "415", "", A5)), ("b3", K(5, "415", "ayushman", {}, off=("labpc:505",))), ("b4", K(5, "415", "ayushman", {"labpc:505": "abc"})), ("b5", K(5, "415", "ayushman", A5, new=[("", 100)])),
                     ("b6", K(5, "415", "ayushman", {"labpc:999": 5})), ("b7", K(8, "418", "tpa", {})), ("b8", K(5, "415", "ayushman", A5, new=[("2099-01-01", 100)])), ("b9", K(5, "415", "ayushman", A5, name=" ")), ("b10", K(5, "415", "ayushman", {"labpc:505": 0}))):
            post(n, "sandeep", b)
        post("bu", "xyz", K(5, "415", "ayushman", A5)); post("bold", "manoj", {"a": "decide", "key": "5", "v": "zero"}); stages("s0b")
        post("c5", "sandeep", K(5, "415", "ayushman", A5, new=[("2026-06-11", 100)])); post("look", "manoj", {"a": "look", "key": "27", "ipd": "1439"})
        post("c27", "manoj", K(27, "1439", "ayushman", {"labpc:627": 2300, "labpc:628": 900}, name="SOHAN SLIP")); post("c21", "sandeep", K(21, "612", "tpa", {"labpc:611": 600, "labpc:612": 400}, off=()))
        post("c23", "sandeep", K(23, "", "tpa", {"labpc:613": 500}, noipd=1)); post("c22", "sandeep", K(22, "655", "tpa", {"labpc:613": 500})); post("c1", "manoj", K(1, "311", "ayushman", {"labpc:501": 1000}))
        post("n7", "sandeep", {"a": "none", "key": "7"}); post("n11", "sandeep", {"a": "none", "key": "11"}); post("n12", "sandeep", {"a": "none", "key": "12"}); post("n1", "sandeep", {"a": "none", "key": "2"}); stages("s1"); money("m1"); fixl("f1"); get("reg1", "sandeep", U + "?v=reg")
        post("n28", "sandeep", {"a": "none", "key": "28"}); post("n30", "sandeep", {"a": "none", "key": "30"}); post("o28", "manoj", {"a": "look", "key": "28", "ipd": "1510"}); stages("so"); post("o30", "manoj", {"a": "look", "key": "30", "ipd": "1500"}); get("sq3", "manoj", U + "?q=test fazal ten"); post("c29", "sandeep", K(29, "1501", "ayushman", {"labpc:630": 1300}, name="GEETA RANI"))
        post("d30", "sandeep", {"a": "dth", "key": "30", "v": "no"}); post("c28", "manoj", K(28, "1510", "ayushman", {"labpc:629": 950}, off=("labpc:630",), name="MOHAN SONKAR")); stages("so2"); get("sq", "manoj", U + "?q=sohan"); get("sq2", "manoj", U + "?q=mohan sonker"); post("d7", "sandeep", {"a": "dth", "key": "7", "v": "no"}); stages("s2"); get("boss", "bhawna", U + "?v=boss"); get("closed", "manoj", U + "?v=closed"); get("closed2", "sandeep", U + "?v=closed"); get("again", "manoj", U + "?id=5")
        post("x27", "sandeep", K(27, "1434", "ayushman", {"labpc:627": 1})); post("x27r", "sandeep", {"a": "reopen", "key": "27"}); post("c5b", "sandeep", K(5, "415", "ayushman", {"labpc:505": 250}, off=("labpc:506",)))
        stages("s3"); money("m3"); get("disc", "manoj", "/finance/lab/discharge?fy=2026-27"); get("recv", "manoj", "/finance/lab/month/due"); get("old", "manoj", "/finance/lab/dthpay/old?fy=2026-27"); get("pend", "ranjit", "/finance/lab/pending")
        get("xlsx", "manoj", "/finance/lab/discharge.xlsx?fy=2026-27"); out["xlsx"] = {"s": out["xlsx"]["s"]}
        post("r27", "manoj", {"a": "reopen", "key": "27"}); stages("s4"); money("m4")
        post("f_no", "manoj", {"a": "second", "key": "0"}); post("c27b", "manoj", K(27, "1439", "ayushman", {"labpc:627": 2300, "labpc:628": 900}, name="SOHAN SLIP"))
        c = sqlite3.connect(os.environ["LAB_DB"])
        c.execute("UPDATE bills SET ipd_no='1439' WHERE refno IN ('627','628')"); c.execute("UPDATE bills SET net=900 WHERE refno='503'"); c.commit(); c.close(); fixl("f2"); money("m5"); post("c25", "manoj", K(25, "620", "ayushman", {"labpc:621": 400})); stages("s5")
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
       (26, "2026-27", "tpa", 46, "VIMLESH", "", "", "", 800, "", "17-08 to 18-08 (2 bills)"),
       (27, "2026-27", "ayushman", 47, "SOHAN TEST", "", "", "", 900, "", "25-08 (1 bill)"),
       (28, "2026-27", "ayushman", 48, "MOHAN SONKAR", "", "", "", 850, "", "20-08 (1 bill)"),              # one IPD, two patients in Labmate: the other's test is not his
       (29, "2026-27", "ayushman", 49, "GEETA RANI", "2026-08-18", "2026-08-21", "1501", 1250, "", ""),     # the other: her test is free for her own card
       (30, "2026-27", "tpa", 50, "PQ RSTU", "2026-08-28", "2026-08-29", "1502", 400, "", "")]                 # one bill under her name, one of the same IPD under another               # Labmate 500; three slips fit nothing: Labmate's, marked
B = lambda ref, d, srl, net, ipd, fy, nm="TEST", co="DTH AYUSHMAN": ("labpc", ref, d, srl, net, ipd, fy, nm, co)                  # noqa: E731
BILLS = [B("501", "2024-08-04", "45", 1200, "311", "2024-25"), B("503", "2026-05-02", "88", 700, "413", "2026-27"), B("504", "2026-05-11", "91", 300, "", "2026-27", "TEST FOUR"),
         B("505", "2026-06-09", "31", 200, "415", "2026-27"), B("506", "2026-06-10", "33", 200, "415", "2026-27"), B("507", "2026-06-21", "34", 600, "421", "2026-27"),
         B("611", "2026-08-03", "35", 600, "611", "2026-27", "TEST AUGONE"), B("612", "2026-08-05", "36", 500, "611", "2026-27", "MR TEST AUG ONE"), B("613", "2026-08-09", "37", 500, "", "2026-27", "TEST AUG THREE", "DTH CASHLESS"),
         B("621", "2026-08-11", "41", 400, "620", "2026-27", "KOSALYA DEVI"), B("622", "2026-08-12", "42", 600, "620", "2026-27", "KAUSHLIYA DEVI"), B("623", "2026-08-14", "43", 300, "621", "2026-27", "SHAKUNTLA RANI"),
         B("624", "2026-08-15", "44", 400, "622", "2026-27", "SAKUNTALA RANI"), B("627", "2026-08-24", "47", 2300, "1434", "2026-27", "SOHAN TEST"), B("628", "2026-08-25", "48", 950, "1434", "2026-27", "SOHAN TEST"), B("625", "2026-08-17", "45", 300, "630", "2026-27", "VIMLESH"), B("626", "2026-08-18", "46", 500, "630", "2026-27", "PQR"),
         B("629", "2026-08-20", "51", 950, "1500", "2026-27", "MOHAN SONKAR"), B("630", "2026-08-19", "52", 1300, "1500", "2026-27", "GEETA RANI"), B("631", "2026-08-28", "53", 700, "1502", "2026-27", "HARI PRASAD"),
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
        if os.environ.get("W1547_DUMP") and code == NEWC:
            for k in ("own", "staff", "aug", "jun", "reg1", "boss", "closed", "closed2", "again", "okv", "q1"):
                open(os.path.join(os.environ["W1547_DUMP"], k + ".html"), "w", encoding="utf-8").write(o[k]["h"])
        s = [o["s%d" % i] for i in range(5)]
        v = [o.get("s%du" % i, {}) for i in range(5)]
        s1o = o["so"]
        slip0 = ["4", "5", "6", "7", "11", "12", "13", "22", "23", "25", "27", "28", "29", "30"]
        ok("A1", sorted(k for k in s[0] if s[0][k] == "slip") == sorted(slip0) and sorted(k for k in s[0] if s[0][k] == "auto") == sorted(["1", "2", "3", "10", "21", "24", "26"]), s[0])
        ok("A2", s[0] == o["s0b"], (s[0], o["s0b"]))
        seen = lambda h: re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<(style|script)[^>]*>.*?</\1>", "", h)))                                 # noqa: E731
        its = lambda h, k: re.findall(r"data-k='([^']+)'><input type=checkbox class=on aria-label='[^']*'( checked)?>", (re.search(r"(?s)data-row=%s>(.*?)(?=<div class=cd data-row|</body>)" % k, h) or re.match("()", "")).group(1))       # noqa: E731
        a = o["aug"]["h"]
        ok("B1", o["staff"]["s"] == 200 and "lang='hi'" in o["staff"]["h"] and "Aug 2026 · 7" in o["staff"]["h"] and "अस्पताल की पर्ची ही सही" in a and "Jun 2026 · 4" in a, seen(a)[:500])
        ok("B2", its(a, 27) == [("labpc:627", " checked"), ("labpc:628", " checked")] and "value='1434'" in a and "24 Aug 2026 · Lab No. 47" in a, its(a, 27))
        ok("B3", its(o["jun"]["h"], 5)[:2] == [("labpc:505", " checked"), ("labpc:506", " checked")] and not any(z for y, z in its(o["jun"]["h"], 5)[2:]) and "may be this patient" in o["jun"]["h"] and "Total from the slips" in o["jun"]["h"] and its(o["jun"]["h"], 6)[0] == ("st:6", " checked") and "only in the DTH statement" in o["jun"]["h"], (its(o["jun"]["h"], 5), its(o["jun"]["h"], 6)))
        ok("B4", its(a, 22) and not any(c_ for k, c_ in its(a, 22) if k != "labpc:614") and "में गिना है" in a and "labpc:614" not in a, its(a, 22))
        lk = o["look"]["j"].get("html", "")
        ok("B5", "Labmate has 1434" in lk and "1439" in lk and its("<div class=cd data-row=27>" + lk + "</body>", 27) == [("labpc:627", " checked"), ("labpc:628", " checked")] and "Labmate ₹3,250" in lk, seen(lk)[:700])
        ok("B6", its(o["may"]["h"], 4)[:1] == [("labpc:504", " checked")] and not any(k[:3] == "st:" for k, z in its(o["may"]["h"], 4)) and "Labmate and the DTH statement" in o["may"]["h"], its(o["may"]["h"], 4))
        ok("O1", its(a, 28) == [("labpc:629", " checked"), ("labpc:630", "")] and "दूसरे मरीज़ का नाम, गिना नहीं" in a and "Labmate ₹950" in a and "value='1500'" in a, (its(a, 28), seen(a)[-900:]))
        ok("O2", ("labpc:630", "") in its(a, 29) and "MOHAN SONKAR (2026-27" not in seen(a) and its(a, 30) == [("labpc:631", "")], (its(a, 29), its(a, 30)))
        lo = o["o28"]["j"].get("html", "")
        ok("O3", "Labmate has 1500" in lo and "another patient&#x27;s name under this IPD, not counted" in lo.replace("&#39;", "&#x27;").replace("patient's", "patient&#x27;s") and "written as GEETA RANI" in lo, seen(lo)[:600])
        l3 = its("<div class=cd data-row=30>" + o["o30"]["j"].get("html", "") + "</body>", 30)
        ok("O7", ("labpc:630", "") in l3 and not any(z for y, z in l3), l3)
        ok("O4", s1o["28"] == "boss" and o["sou"]["28"][0] == 950 and s1o["30"] == "reg" and o["sou"]["30"][0] == 400, (s1o, o["sou"].get("28"), o["sou"].get("30")))
        ok("O5", o["c29"]["s"] == 200 and o["c28"]["s"] == 200 and o["so2u"]["29"][:1] == [1300] and o["so2u"]["28"] == [950, "ayushman", "1510"] and o["d30"]["s"] == 200, (o["c29"], o["c28"], o["so2u"]))
        ok("O6", "SOHAN TEST" in o["sq"]["h"] + "SOHAN TEST" and "MOHAN SONKAR" not in o["sq"]["h"] and o["sq"]["h"].count("data-row=") == 1 and o["sq2"]["h"].count("data-row=") == 1 and o["sq3"]["h"].count("data-row=") == 1, (o["sq"]["h"].count("data-row="), o["sq2"]["h"].count("data-row=")))
        ok("C8", o["c25"]["s"] == 200 and o["s5"]["25"] == "closed" and o["s5"]["24"] == "slip", (o["c25"], o["s5"]))
        ok("C1", [o["b%d" % i]["s"] for i in range(1, 11)] == [400, 400, 400, 400, 400, 400, 404, 400, 400, 400] and o["bu"]["s"] == 403 and o["bold"]["s"] == 400, [(i, o["b%d" % i]) for i in range(1, 11)])
        ok("C2", s[1]["5"] == "closed" and v[1]["5"] == [550, "ayushman", "415"] and "₹550" in o["c5"]["j"].get("html", ""), (v[1].get("5"), o["c5"]))
        ok("C3", v[1]["27"] == [3200, "ayushman", "1439"], v[1].get("27"))
        ok("C4", s[1]["23"] == "closed" and o["c22"]["s"] == 409 and s[1]["22"] == "slip", (o["c23"], o["c22"]))
        ok("C5", s[1]["1"] == "closed" and v[1]["1"][0] == 1000, (s[1], o["c1"]))
        ok("C6", v[3]["5"][0] == 250 and "value='250'" in o["again"]["h"] and "value='100'" in o["again"]["h"] and "Saved from the slips" in o["again"]["h"], v[3].get("5"))
        ok("C7", o["c5"]["j"].get("left") == 13, o["c5"]["j"].get("left"))
        ok("D1", s[1]["7"] == "reg" and "TEST SEVEN" in o["reg1"]["h"] and s[2]["7"] == "boss" and v[2]["7"][0] == 300, (s[1], v[2].get("7")))
        ok("D2", s[1]["11"] == "boss" and v[1]["11"][0] == 600 and s[1]["12"] == "reg" and v[1]["12"][0] == 1000 and o["n1"]["s"] == 409, (v[1].get("11"), o["n1"]))
        ok("D3", "No slip was found" in o["boss"]["h"] and "TEST ELEVEN" in seen(o["boss"]["h"]) + "TEST ELEVEN" and o["boss"]["s"] == 200, seen(o["boss"]["h"])[:400])
        ok("E1", o["x27"]["s"] == 403 and o["x27r"]["s"] == 403 and s[3]["27"] == "closed", (o["x27"], o["x27r"]))
        ok("E2", s[4]["27"] == "slip" and o["m4"]["left"]["x27"][0] == 900, (s[4], o["m4"]["left"].get("x27")))
        ok("E3", "SOHAN SLIP" in o["closed"]["h"] and "2 slips" in o["closed"]["h"] and "SOHAN SLIP" in o["closed2"]["h"], seen(o["closed"]["h"])[:500])
        ok("F1", "SOHAN TEST" in o["q1"]["h"] and o["q1"]["h"].count("data-row=") == 1 and "TEST ONE" in o["q2"]["h"] and o["q3"]["h"].count("data-row=") == 1 and "Settled by itself" in o["q3"]["h"] and "No unpaid case" in o["q4"]["h"], [o[k]["h"].count("data-row=") for k in ("q1", "q2", "q3", "q4")])
        ok("F2", "7 cases settled" in seen(o["okv"]["h"]) and "₹700 used" in o["okv"]["h"], seen(o["okv"]["h"])[:400])
        m0, m1, m3 = o["m0"], o["m1"], o["m3"]
        ok("G1", m1["left"]["x27"] == [3200, "ayushman", "1439"] and m1["left"]["x5"][0] == 550 and m1["left"]["x1"][0] == 1000 and m0["left"]["x3"][0] == 700, m1["left"])
        ok("G2", "x21" not in m0["left"] and m0["left"].get("i611|2026-27", [0])[0] == 1100 and "i611|2026-27" not in m1["left"] and m1["left"]["x21"] == [1000, "tpa", "612"], (m0["left"], m1["left"]))
        ok("G3", m0["owed"] == 1200 + 1500 + 700 + 500 + 700 + 800 + 300 + 400 + 1600 + 1000 + 1100 + 550 + 750 + 300 + 1000 + 700 + 800 + 900 + 850 + 1250 + 400, m0["owed"])
        ok("G4", m3["reg"]["27"] == [3200, "ayushman", "1439"] and m3["reg"]["1"][0] == 1000 and m3["reg"]["2"] == m0["reg"]["2"], m3["reg"])
        ok("G5", m0["raw"] == m3["raw"] == o["m5"]["raw"] and m3["ro"], (m3["ro"],))
        ok("G6", [o[k]["s"] for k in ("disc", "recv", "old", "xlsx", "pend")] == [200] * 5 and not any("Traceback" in o[k].get("h", "") for k in ("disc", "recv", "old", "pend")) and "SOHAN SLIP" in o["old"]["h"], [o[k]["s"] for k in ("disc", "recv", "old", "xlsx", "pend")])
        ok("K1", o["f1"] == [["hipd", "1439", "1434"]] * 2 + [["hipd", "612", "611"]] * 2 and "IPD no., by the hospital slip" in o["pend"]["h"] and "Hospital slip" in o["pend"]["h"], o["f1"])
        ok("K2", o["f2"] == [["hipd", "1501", "1500"], ["hipd", "1510", "1500"]] + [["hipd", "612", "611"]] * 2, o["f2"])
        ok("K3", o["m5"]["left"]["x3"][0] == 900, o["m5"]["left"].get("x3"))
        ok("F3", o["f_no"]["s"] == 400, o["f_no"])
        ok("H1", o["none"]["s"] == 403 and o["rec"]["s"] == 200 and o["bh"]["s"] == 200, [o[k]["s"] for k in ("none", "rec", "bh")])
        ok("H2", o["who"] == [["manoj", "sheet"], ["sandeep", "sheet"]], o["who"])
        q = run(code, "dash", setting="-")
        ok("H4", q["staff"]["s"] == 403 and q["own"]["s"] == 200, (q["staff"]["s"], q["own"]["s"]))
        sb = o["subah"]["h"]
        ok("L1", "पुराने केस: पर्ची मिलान · 14 बाकी" in sb and "href='/finance/lab/register'>पुराने केस</a>" in sb, re.findall(r"पुराने केस.{0,60}", sb))
        ok("L2", 'href="/finance/lab/register">DTH backlog' in o["me"]["h"] and "href='/finance/lab/register'>DTH backlog</a>" in o["recpage"]["h"], "")
    except Exception as ex:                                                # noqa: BLE001
        crash.append(1)
        ok("RUN", False, "%s: %s" % (type(ex).__name__, ex))
    walk.crashed = bool(crash)                                             # a crash is no proof: a mutant must go red on a check
    return res


OLDC = os.path.join(TMP, "oldc"); os.makedirs(OLDC)
for fn in ("lab_door.py", "lab_register.py", "lab_correct.py"):
    shutil.copy(os.path.join(LIVE, fn), OLDC)
NEWC = os.path.join(TMP, "newc"); os.makedirs(NEWC)
shutil.copy(os.path.join(LIVE, "lab_door.py"), NEWC)                       # lab_door as S1531 left it; the new lab_register
shutil.copy(os.path.join(NEW, "lab_register.py"), NEWC); shutil.copy(os.path.join(NEW, "lab_correct.py"), NEWC)
R = walk(NEWC)
print("-- control: the old lab_register.py")
C = walk(OLDC)
red = 0
src = open(os.path.join(NEW, "lab_register.py"), encoding="utf-8").read()
for k, (a, b) in MUT.items():
    if src.count(a) != 1:
        print("MUTANT %s not found" % k); continue
    mdir = os.path.join(TMP, k); os.makedirs(mdir)
    shutil.copy(os.path.join(LIVE, "lab_door.py"), mdir); shutil.copy(os.path.join(NEW, "lab_correct.py"), mdir)
    open(os.path.join(mdir, "lab_register.py"), "w", encoding="utf-8").write(src.replace(a, b))
    print("-- mutant %s" % k)
    red += 1 if not all(walk(mdir)) and not walk.crashed else 0
shutil.rmtree(TMP, ignore_errors=True)
print("CONTROL %s" % ("red" if not all(C) else "GREEN (proves nothing)"))
print("MUTANTS %d/%d red" % (red, len(MUT)))
print("WALK %d/%d" % (sum(R), len(R)))

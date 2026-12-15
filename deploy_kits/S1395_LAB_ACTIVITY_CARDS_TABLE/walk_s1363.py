#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1363.py -- S1363_LAB_ACTIVITY_WATCH (NK Pathology, session 709, 15-Dec-2026) through the real Flask mount
(lab_door.init) on a MADE-UP lab.db and finance.db (S1348's harness). No server file, no real data.
  W1 who opens the page . W2 the red lines . W3 the patient line (phone last 4 only) . W4 a deleted bill in words .
  W5 money cut after print in words . W6 the evening list . W7 counts by login with links . W8 OK / Check / undo /
  refusals . W9 the push tick (first run marks, then each new red line once to both) . W10 the 20:30 evening push once .
  W11 a mass of vanished log lines = one push . W12 no full phone anywhere . W13 Labmate's tables untouched .
  W14 the OFF switch . W15 the CLI prints counts only . W16 the earlier pages still mounted . W17 a login action (CP).
  python3 -B walk_s1363.py <the kit's to/ folder> <the folder with the other live lab_*.py>  -> 'WALK n/m' last."""
import datetime as dt
import hashlib
import json
import os
import sqlite3
import subprocess
import sys
import tempfile

TO = os.path.abspath(sys.argv[1])
LIVE = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else TO
TMP = tempfile.mkdtemp(prefix="w1363_")
os.environ["LAB_HOME"] = TMP
os.environ["LAB_DB"] = os.path.join(TMP, "lab.db")
os.environ["LAB_KEYS"] = os.path.join(TMP, "none.txt")
os.environ["FIN_DB"] = os.path.join(TMP, "finance.db")
os.environ["LAB_MASTERS_SRC"] = os.path.join(TMP, "masters_sources.json")
STUB = os.path.join(TMP, "pushes.jsonl")
os.environ["LAB_PUSH_STUB"] = STUB
sys.path.insert(0, LIVE)
sys.path.insert(0, TO)
RES = []


def check(name, ok, why=""):
    RES.append(bool(ok))
    print("%s %-4s %s" % ("GREEN" if ok else "RED  ", name, "" if ok else str(why)[:300]))


def safe(name, fn):
    try:
        ok, why = fn()
    except Exception as ex:                                                # noqa: BLE001
        ok, why = False, "%s: %s" % (type(ex).__name__, ex)
    check(name, ok, why)


IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
NOW = dt.datetime.now(IST)
TODAY = NOW.date().isoformat()
OLD = (NOW.date() - dt.timedelta(days=100)).isoformat()   # S1387 + S1393 + S1395 edition: older than the page's 3 months (was 10 days, shown since S1387)
PH = "9" + "8" + "7" * 4 + "4821"                     # a made-up mobile, built at run time (the number gate)

f = sqlite3.connect(os.environ["FIN_DB"], check_same_thread=False)
f.execute("CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT, note TEXT)")
f.executemany("INSERT INTO setting VALUES (?,?,NULL)", [("darpan.owners", "manoj"), ("lab.masters.logins", "bhawna"),
                                                       ("lab.staff.on", "1"), ("lab.staff.logins", "ranjit")])
f.commit()
WHO = {"user": ""}
fa = type(sys)("finance_app")
fa.current_user = lambda: {"user": WHO["user"]} if WHO["user"] else {}
sys.modules["finance_app"] = fa

L = sqlite3.connect(os.environ["LAB_DB"])
L.executescript("""
CREATE TABLE bills (source TEXT, refno TEXT, bill_date TEXT, fy TEXT, srlno TEXT, name TEXT, age TEXT, sex TEXT,
 company TEXT, refby TEXT, p_charge REAL, disc REAL, net REAL, receipt REAL, bal REAL, oth_refno TEXT, ipd_no TEXT,
 cancelled INTEGER, type TEXT, raw TEXT, asof TEXT, copy TEXT, first_copy TEXT, req_no TEXT, clinic_id TEXT,
 PRIMARY KEY (source, refno));
CREATE TABLE bill_tests (source TEXT, refno TEXT, code TEXT, reported TEXT, asof TEXT, PRIMARY KEY (source, refno, code));
CREATE TABLE lm_master (tbl TEXT NOT NULL, i INTEGER NOT NULL, row TEXT, PRIMARY KEY (tbl, i));
CREATE TABLE lm_master_meta (k TEXT PRIMARY KEY, v TEXT);
CREATE TABLE lm_activity (source TEXT, id INTEGER, at TEXT, m_date TEXT, m_time TEXT, login TEXT, pc TEXT,
  act TEXT, refno TEXT, bill_date TEXT, srlno TEXT, p_charge REAL, disc REAL, net REAL, receipt REAL, bal REAL,
  printed TEXT, reported TEXT, booked_test TEXT, digest TEXT, first_copy TEXT, last_copy TEXT, gone_at TEXT,
  altered_at TEXT, PRIMARY KEY (source, id));
""")
T = [("G01", "S01", "T02", "HAEMOGLOBIN"), ("G02", "S01", "T10", "SERUM CREATININE"), ("G02", "S02", "T07", "SERUM CHOLESTEROL"),
     ("G05", "S01", "T01", "HBA1C"), ("G03", "S01", "T11", "URINE CULTURE")]
for i, (g, s, t, d) in enumerate(T):
    L.execute("INSERT INTO lm_master VALUES ('TEST', ?, ?)", (i, json.dumps(
        {"Group": g, "subgroup": s, "Tgrpcod": t, "Desc": d, "Charge": "100", "Reptday": "0", "TestNotInUse": "False"})))
L.executemany("INSERT INTO lm_master_meta VALUES (?,?)", [("asof", TODAY + " 05:00:00"), ("copy", "labpc_made_up.zip")])


def bill(ref, srl, name, age, sex, refby, raw=None, clinic=None):
    L.execute("INSERT INTO bills (source, refno, bill_date, srlno, name, age, sex, refby, cancelled, raw, clinic_id)"
              " VALUES ('labpc', ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)",
              (ref, TODAY + " 09:00:00", srl, name, age, sex, refby, json.dumps(raw or {}), clinic))


bill("r1", "1847", "RAMESH KUMAR", "54", "Male", "DR BHATIA", {"Mobile": PH, "PName": "RAMESH KUMAR"})
bill("r2", "1839", "MOHD IRFAN", "61", "Male", "DTH OPD")
bill("r3", "1852", "SUNITA DEVI", "38", "Female", "", clinic="C-2210")
bill("r4", "1844", "ANIL GUPTA", "45", "Male", "")
bill("r5", "1849", "NEHA SAXENA", "33", "Female", "")
bill("r6", "1821", "RAJENDRA SINGH", "67", "Male", "")
bill("r7", "1856", "POOJA YADAV", "24", "Female", "")
bill("r8", "1850", "SANJAY MISHRA", "50", "Male", "")
NID = [100]


def act(t, login, a, ref, pch, disc, net, rec, tests, printed="False", day=TODAY, pc="LAB-PC", gone=None, alt=None):
    NID[0] += 1
    L.execute("INSERT INTO lm_activity (source, id, at, login, pc, act, refno, srlno, p_charge, disc, net, receipt, bal,"
              " printed, booked_test, gone_at, altered_at) VALUES ('labpc',?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
              (NID[0], "%s %s:00" % (day, t), login, pc, a, ref, None, pch, disc, net, rec, net - rec, printed, tests, gone, alt))
    return NID[0]


# r1: made 11:00, printed, deleted by BHA 14:32 -> red D (and evening: billing under BHA)
act("11:00", "AAR", "A", "r1", 850, 0, 850, 500, "G01S01T02,G02S01T10")
act("12:00", "AAR", "P", "r1", 850, 0, 850, 500, "G01S01T02,G02S01T10", "True")
ID_D = act("14:32", "BHA", "D", "r1", 850, 0, 850, 500, "G01S01T02,G02S01T10", "True")
# r2: made, printed 19:10, discount added 20:47 -> red money cut after print
act("18:00", "AAR", "A", "r2", 1200, 0, 1200, 1200, "G02S02T07,G05S01T01")
act("19:10", "AAR", "P", "r2", 1200, 0, 1200, 1200, "G02S02T07,G05S01T01", "True")
ID_CUT = act("20:47", "AAR", "M", "r2", 1200, 300, 900, 900, "G02S02T07,G05S01T01", "True", pc="RECEPTION")
# r3: received 500 then receipt changed to 300 -> red CR; then RM lowering -> receipt reduced
act("15:00", "AAR", "A", "r3", 850, 0, 850, 500, "G05S01T01")
act("17:05", "AAR", "CR", "r3", 850, 0, 850, 300, "G05S01T01")
# r4: full discount; r5: 52 % discount
act("13:12", "AAR", "A", "r4", 600, 600, 0, 0, "G01S01T02")
act("15:40", "AAR", "A", "r5", 1450, 750, 700, 700, "G02S02T07")
# r6: printed 4 times
for t in ("12:10", "12:14", "16:30", "18:02"):
    act(t, "AAR", "P" if t == "12:10" else "DP", "r6", 300, 0, 300, 300, "G02S01T10", "True")
# r7: new bill after 21:00
act("21:26", "AAR", "A", "r7", 800, 0, 800, 800, "G03S01T11")
# r8: changed before print: HbA1c added
act("16:00", "AAR", "A", "r8", 250, 0, 250, 250, "G01S01T02", pc="RECEPTION")
act("16:18", "AAR", "M", "r8", 650, 0, 650, 650, "G01S01T02,G05S01T01", pc="RECEPTION")
# a password change; an old day's deletion (not today's)
ID_CP = act("10:05", "MGR", "CP", None, 0, 0, 0, 0, "")
act("12:00", "AAR", "D", "r6", 300, 0, 300, 0, "G02S01T10", day=OLD)
L.commit()
L.close()


def lm_md5():
    c = sqlite3.connect(os.environ["LAB_DB"])
    h = hashlib.md5()
    for t in ("bills", "bill_tests", "lm_master", "lm_activity"):
        for r in c.execute("SELECT * FROM %s ORDER BY 1,2" % t):
            h.update(repr(r).encode())
    c.close()
    return h.hexdigest()


MD0 = lm_md5()
from flask import Flask                                                   # noqa: E402

import lab_door                                                           # noqa: E402

app = Flask("w1363")
lab_door.init(app, lambda: f)
cl = app.test_client()
A = sys.modules.get("lab_activity")


def as_(u):
    WHO["user"] = u


def get(path, u="manoj"):
    as_(u)
    r = cl.get(path)
    return r.status_code, r.get_data(as_text=True)


def w1():
    a, _ = get("/finance/lab/activity", "manoj")
    b, _ = get("/finance/lab/activity", "bhawna")
    c, _ = get("/finance/lab/activity", "ranjit")
    d, _ = get("/finance/lab/activity", "")
    return (a, b, c, d) == (200, 200, 403, 403), (a, b, c, d)


safe("W1", w1)


def w2():
    _s, h = get("/finance/lab/activity?d=%s" % TODAY)
    want = ["Bill deleted", "Money cut after the report was printed", "Receipt amount changed", "Labmate password changed"]
    got = [w for w in want if w in h]
    n = h.count(",'ok',this)\">OK</button>")
    return got == want and n == 4, (got, n)


safe("W2", w2)


def w3():
    _s, h = get("/finance/lab/activity?d=%s" % TODAY)
    return ("<b>Ramesh Kumar</b> <span>(…4821) · lab no 1847 · " in h and "Dr Bhatia" in h and "(C-2210)" in h), \
        [x for x in h.split("<b>") if "RAMESH" in x][:1]


safe("W3", w3)


def w4():
    _s, h = get("/finance/lab/activity?d=%s" % TODAY)
    return ("The whole bill removed — Hb, Creatinine, ₹850; ₹500 had been received" in h), \
        [x[:200] for x in h.split("What was done: ") if "removed" in x[:60]][:1]


safe("W4", w4)


def w5():
    _s, h = get("/finance/lab/activity?d=%s" % TODAY)
    return ("Discount ₹0 → ₹300 · Bill ₹1,200 → ₹900 · Received ₹1,200 → ₹900" in h and "AFTER THE REPORT WAS PRINTED" in h), \
        [x[:200] for x in h.split("What was done: ") if x.startswith("Bill changed")][:2]


safe("W5", w5)


def w6():
    _s, h = get("/finance/lab/activity?d=%s" % TODAY)
    ev = h.split("id='evening'")[1] if "id='evening'" in h else ""
    want = ["Full discount (100 %)", "Discount of 52 %", "Report printed 3 times today", "Work from 21:00",
            "Billing under BHA — to confirm", "Bill changed before print", "HbA1c added; bill ₹250 → ₹650"]
    miss = [w for w in want if w not in ev]
    return not miss and "On the evening list · 6" in h, miss or h[h.find("On the evening"):][:60]


safe("W6", w6)


def w7():
    _s, h = get("/finance/lab/activity?d=%s" % TODAY)
    s2, h2 = get("/finance/lab/activity?d=%s&login=AAR&act=DP" % TODAY)
    return ("act=DP'>3</a>" in h and "Staff (shared login)" in h and s2 == 200 and h2.count("Report printed again") == 3), \
        (s2, h2.count("Report printed again"))


safe("W7", w7)


def w8():
    k = "row|labpc|%d" % ID_D
    as_("ranjit")
    r0 = cl.post("/finance/lab/api/activity_mark", json={"k": k, "v": "ok"}).status_code
    as_("bhawna")
    r1 = cl.post("/finance/lab/api/activity_mark", json={"k": k, "v": "ok"}).status_code
    r2 = cl.post("/finance/lab/api/activity_mark", json={"k": "row|labpc|x; drop", "v": "ok"}).status_code
    r3 = cl.post("/finance/lab/api/activity_mark", json={"k": k, "v": "maybe"}).status_code
    _s, h = get("/finance/lab/activity?d=%s" % TODAY)
    done = "OK · Bhawna " in h and h.count(",'ok',this)\">OK</button>") == 3
    as_("manoj")
    r4 = cl.post("/finance/lab/api/activity_mark", json={"k": k, "v": "undo"}).status_code
    _s, h2 = get("/finance/lab/activity?d=%s" % TODAY)
    back = h2.count(",'ok',this)\">OK</button>") == 4
    return (r0, r1, r2, r3, r4) == (403, 200, 400, 400, 200) and done and back, (r0, r1, r2, r3, r4, done, back)


safe("W8", w8)


def pushes():
    try:
        with open(STUB, encoding="utf-8") as fh:
            return [json.loads(x) for x in fh if x.strip()]
    except OSError:
        return []


NOON = NOW.replace(hour=12, minute=0)


def w9():
    r1 = A.tick(now=NOON)
    p1 = len(pushes())
    c = sqlite3.connect(os.environ["LAB_DB"])
    nid = 900
    c.execute("INSERT INTO lm_activity (source, id, at, login, pc, act, refno, p_charge, disc, net, receipt, bal, printed,"
              " booked_test) VALUES ('labpc', ?, ?, 'AAR', 'LAB-PC', 'RD', 'r5', 1450, 750, 700, 0, 700, 'False', 'G02S02T07')",
              (nid, TODAY + " 12:30:00"))
    c.commit()
    c.close()
    r2 = A.tick(now=NOON)
    ps = pushes()
    r3 = A.tick(now=NOON)
    users = sorted(p["user"] for p in ps)
    url = ps[0]["payload"]["url"] if ps else ""
    ok = r1.get("first") and p1 == 0 and r2.get("sent") == 2 and users == ["bhawna", "manoj"] and r3.get("sent") == 0 \
        and url == "/finance/lab/activity?d=%s#k900" % TODAY and "Receipt deleted" in ps[0]["payload"]["title"]
    return ok, (r1, p1, r2, users, url, r3)


safe("W9", w9)


def w10():
    n0 = len(pushes())
    a = A.tick(now=NOW.replace(hour=20, minute=35))
    b = A.tick(now=NOW.replace(hour=20, minute=40))
    eve = [p for p in pushes()[n0:] if "evening list" in p["payload"]["title"]]
    return len(eve) == 2 and b.get("sent") == 0 and eve[0]["payload"]["url"].endswith("#evening"), (a, b, len(eve))


safe("W10", w10)


def w11():
    n0 = len(pushes())
    c = sqlite3.connect(os.environ["LAB_DB"])
    c.execute("UPDATE lm_activity SET gone_at=? WHERE at LIKE ? AND act IN ('A','P','DP')", (TODAY + " 12:50:00", TODAY + "%"))
    c.commit()
    c.close()
    A.tick(now=NOW.replace(hour=20, minute=45))
    new = pushes()[n0:]
    _s, h = get("/finance/lab/activity?d=%s" % TODAY)
    return len(new) == 2 and "lines vanished or changed" in new[0]["payload"]["title"] and "Labmate's own log altered" in h, \
        [p["payload"]["title"] for p in new]


safe("W11", w11)


def w12():
    _s, h = get("/finance/lab/activity?d=%s" % TODAY)
    _s2, j = get("/finance/lab/api/activity?d=%s" % TODAY)
    blob = h + j + open(STUB, encoding="utf-8").read()
    return PH not in blob and PH[:6] not in blob, "full number found"


safe("W12", w12)
def w13():
    md1 = lm_md5()                                 # after the walk's own made-up changes (W9's row, W11's gone_at)
    get("/finance/lab/activity?d=%s" % TODAY)
    get("/finance/lab/api/activity?d=%s" % TODAY)
    A.tick(now=NOW.replace(hour=20, minute=46))
    as_("manoj")
    cl.post("/finance/lab/api/activity_mark", json={"k": "row|labpc|%d" % ID_CP, "v": "check"})
    return lm_md5() == md1 and MD0 != md1, "Labmate's tables changed by the module"


safe("W13", w13)


def w14():
    os.makedirs(os.path.join(TMP, "_off"), exist_ok=True)
    open(os.path.join(TMP, "_off", "ACTIVITY_PUSH_OFF"), "w").close()
    r = A.tick(now=NOW.replace(hour=20, minute=50))
    os.remove(os.path.join(TMP, "_off", "ACTIVITY_PUSH_OFF"))
    return r.get("off") is True, r


safe("W14", w14)


def w15():
    env = dict(os.environ, PYTHONPATH=LIVE)
    out = subprocess.run([sys.executable, "-B", os.path.join(TO, "lab_activity.py"), "day", TODAY], capture_output=True,
                         text=True, env=env, cwd=TMP).stdout
    return ("red" in out and "RAMESH" not in out and "SUNITA" not in out), out[:200]


safe("W15", w15)


def w16():
    rules = set(str(r) for r in app.url_map.iter_rules())
    need = ["/finance/lab/alerts", "/finance/lab/masters", "/finance/lab/desk", "/finance/lab/centre/saran",
            "/finance/api/lab/heartbeat", "/finance/lab/activity"]
    miss = [x for x in need if not any(r.startswith(x) for r in rules)]
    return not miss and getattr(lab_door, "S1363_FAILED", "absent") is None, miss


safe("W16", w16)


def w17():
    _s, h = get("/finance/lab/activity?d=%s" % TODAY)
    return "No patient — a login action" in h and "Labmate password changed for this login" in h, "CP line"


safe("W17", w17)
print("WALK %d/%d" % (sum(RES), len(RES)))

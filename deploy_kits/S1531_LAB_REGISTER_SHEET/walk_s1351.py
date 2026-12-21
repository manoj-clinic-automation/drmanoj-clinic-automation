#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1351.py (S1408 edition: the new screens' words) -- S1351_LAB_FAST_BACK (NK Pathology, session 708) on S1341's harness (its F checks, S1351 edition) +
K1-K6. (S1351 edition, 15-Dec-2026: F3 clears the disk copy of the past days too -- S1351 keeps them on disk.)
(S1343 edition: the module list grows -- version >= / ids include)
(S1342 edition: the strings S1342 renamed -- Payment received, Balance, Old balances page in English)
walk_s1336.py -- S1336_LAB_BALANCE_BACKLOG (on S1334's harness); was: S1334_LAB_BALANCE_LEDGER (NK Pathology, session 705, 14-Dec-2026): the balance ledger through the
real Flask mount (lab_door.init) on a MADE-UP lab.db and finance.db (S1330's harness). B1 the ledger's rows (1 NKP
only; DTH, the bulk, a paid bill and a bill older than the window never) . B2 who opens what . B3 the reports card .
B4 hand-over to the patient BLOCKED . B5 to a centre's staff allowed (the balance sits on him) . B6 released on a
doctor's word (named, told) . B7 taken at reception . B8 staff money per patient . B9 Let go (both doctors only) .
B10 her tile's balance line . B11 the tab . B12 over-take refused . B13 the counter's cash at hand-over . B14 Labmate's
tables untouched. No server file, no real data.
  python3 walk_s1334.py <the kit's to/ folder> <the folder with the other live lab_*.py>   -> 'WALK n/m' last."""
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile

TO = os.path.abspath(sys.argv[1])
LIVE = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else TO
TMP = tempfile.mkdtemp(prefix="w1351_")
os.environ["LAB_HOME"] = TMP
os.environ["LAB_DB"] = os.path.join(TMP, "lab.db")
os.environ["LAB_KEYS"] = os.path.join(TMP, "none.txt")
os.environ["FIN_DB"] = os.path.join(TMP, "finance.db")
os.environ["LAB_MASTERS_SRC"] = os.path.join(TMP, "masters_sources.json")
sys.path.insert(0, LIVE)
sys.path.insert(0, TO)
RES = []


def check(name, ok, why=""):
    RES.append(bool(ok))
    print("%s %-4s %s" % ("GREEN" if ok else "RED  ", name, "" if ok else str(why)[:400]))


def safe(name, fn):
    try:
        ok, why = fn()
    except Exception as ex:                                                # noqa: BLE001
        ok, why = False, "%s: %s" % (type(ex).__name__, ex)
    check(name, ok, why)


IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
NOW = dt.datetime.now(IST)
TODAY = NOW.date().isoformat()
PH = "9" + "8" + "7" * 4 + "4412"                     # a made-up mobile, built at run time (the number gate)

f = sqlite3.connect(os.environ["FIN_DB"], check_same_thread=False)
f.execute("CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT, note TEXT)")
f.executemany("INSERT INTO setting VALUES (?,?,NULL)", [("darpan.owners", "manoj"), ("lab.masters.logins", "bhawna"),
                                                       ("lab.staff.on", "1"), ("lab.staff.logins", "ranjit")])
f.commit()
WHO = {"user": ""}
fa = type(sys)("finance_app")
fa.current_user = lambda: {"user": WHO["user"]} if WHO["user"] else {}
sys.modules["finance_app"] = fa


def setv(k, v):
    if v is None:
        f.execute("DELETE FROM setting WHERE key=?", (k,))
    else:
        f.execute("INSERT OR REPLACE INTO setting VALUES (?,?,NULL)", (k, v))
    f.commit()


L = sqlite3.connect(os.environ["LAB_DB"])
L.executescript("""
CREATE TABLE bills (source TEXT, refno TEXT, bill_date TEXT, fy TEXT, srlno TEXT, name TEXT, age TEXT, sex TEXT,
 company TEXT, refby TEXT, p_charge REAL, disc REAL, net REAL, receipt REAL, bal REAL, oth_refno TEXT, ipd_no TEXT,
 cancelled INTEGER, type TEXT, raw TEXT, asof TEXT, copy TEXT, first_copy TEXT, req_no TEXT, clinic_id TEXT,
 PRIMARY KEY (source, refno));
CREATE TABLE bill_tests (source TEXT, refno TEXT, code TEXT, reported TEXT, asof TEXT, PRIMARY KEY (source, refno, code));
CREATE TABLE lm_master (tbl TEXT NOT NULL, i INTEGER NOT NULL, row TEXT, PRIMARY KEY (tbl, i));
CREATE TABLE lm_master_meta (k TEXT PRIMARY KEY, v TEXT);
""")
T = [("G01", "S01", "T02", "HAEMOGLOBIN", "100", "1", "0"), ("G00", "S01", "T09", "COMPLETE HAEMOGRAM", "550", "", "0"),
     ("G01", "S05", "T01", "Neutrophil", "0", "", "0"), ("G02", "S01", "T10", "SERUM CREATININE", "200", "32", "0"),
     ("G03", "S01", "T11", "URINE CULTURE", "400", "", "3"), ("G04", "S01", "T12", "FNAC", "800", "", "0")]
for i, (g, s, t, d, ch, bk, rd) in enumerate(T):
    L.execute("INSERT INTO lm_master VALUES ('TEST', ?, ?)", (i, json.dumps(
        {"Group": g, "subgroup": s, "Tgrpcod": t, "Desc": d, "Charge": ch, "Reptday": rd, "booked_code": bk,
         "TestNotInUse": "False"})))
L.execute("INSERT INTO lm_master VALUES ('subgroup', 9, ?)", (json.dumps({"Group": "G01", "Tgrpcod": "S05", "Desc": "DLC",
                                                                         "Charge": "0"}),))
L.executemany("INSERT INTO lm_master_meta VALUES (?,?)", [("asof", TODAY + " 05:00:00"), ("copy", "labpc_made_up.zip")])
N = [0]


def bill(srl, name, req=None, ipd=None, company="", codes=("G00", "G00S01T09", "G01S01T02", "G01S05", "G01S05T01")):
    N[0] += 1
    ref = "r%d" % N[0]
    L.execute("INSERT INTO bills (source, refno, bill_date, srlno, name, company, net, receipt, bal, ipd_no, cancelled,"
              " req_no) VALUES ('labpc', ?, ?, ?, ?, ?, 550, 550, 0, ?, 0, ?)",
              (ref, TODAY + " 07:%02d:00" % N[0], str(srl), name, company, ipd, req))
    for cd in codes:                                    # Labmate's group header, the profile, a test, a subgroup, a member
        L.execute("INSERT INTO bill_tests (source, refno, code) VALUES ('labpc', ?, ?)", (ref, cd))
    L.commit()
    return ref


bill(1, "OLD ONE")
L.commit()
L.close()


def lm_md5():
    c = sqlite3.connect(os.environ["LAB_DB"])
    h = hashlib.md5()
    for t in ("bills", "bill_tests", "lm_master", "lm_master_meta"):
        for r in c.execute("SELECT * FROM %s ORDER BY 1,2" % t):
            h.update(repr(r).encode())
    c.close()
    return h.hexdigest()


from flask import Flask                                                   # noqa: E402

import lab_door                                                           # noqa: E402
import lab_journey as J                                                   # noqa: E402
import lab_journey_web as WEB                                             # noqa: E402

app = Flask("w1341")
lab_door.init(app, lambda: f)
cl = app.test_client()
LC = sys.modules.get("lab_collect")
CAPI = "/finance/lab/c/api"


def as_(u):
    WHO["user"] = u


def get(p):
    r = cl.get(p)
    return r.status_code, r.get_data(as_text=True)


def post(url, body):
    r = cl.post(url, data=json.dumps(body), content_type="application/json")
    try:
        return r.status_code, r.get_json() or {}
    except Exception:                                                      # noqa: BLE001
        return r.status_code, {}


def cp(body):
    return post(CAPI, body)


def wp(body):
    return post(WEB.API, body)


def lc(q, a=()):
    c = sqlite3.connect(os.environ["LAB_DB"])
    try:
        return c.execute(q, a).fetchall()
    finally:
        c.close()



# ================================================================================= S1334: the balance ledger
L2 = sqlite3.connect(os.environ["LAB_DB"])
L2.executescript("""
CREATE TABLE IF NOT EXISTS lm_report (source TEXT, refno TEXT, printed TEXT, first_print TEXT, last_reprint TEXT,
  reporting TEXT, promised TEXT, login TEXT, pc TEXT, asof TEXT, copy TEXT, PRIMARY KEY (source, refno));
""")
L2.commit()
L2.close()
L = sqlite3.connect(os.environ["LAB_DB"])


def day_ago(n):
    return (NOW.date() - dt.timedelta(days=n)).isoformat()


def bb(ref, day, srl, name, company, bal, req=None, refby=None, printed=True):
    L.execute("INSERT INTO bills (source, refno, bill_date, srlno, name, company, refby, net, receipt, bal, cancelled,"
              " req_no) VALUES ('labpc', ?, ?, ?, ?, ?, ?, 900, ?, ?, 0, ?)",
              (ref, day + " 08:%02d:00" % (int(srl) % 60), str(srl), name, company, refby, 900 - bal, bal, req))
    L.execute("INSERT INTO bill_tests (source, refno, code) VALUES ('labpc', ?, 'G01S01T02')", (ref,))
    if printed:
        L.execute("INSERT INTO lm_report (source, refno, printed, first_print) VALUES ('labpc', ?, 'Y', ?)",
                  (ref, day + " 09:00:00"))


bb("y1", day_ago(3), 31, "OLD COUNTER", "1 NKP", 500, req="8203")
bb("y2", day_ago(2), 32, "OLD BHATIA", "1 NKP", 300, req="7502", refby="DR BHATIA")
bb("y3", day_ago(2), 33, "OLD UNPRINTED", "1 NKP", 200, printed=False)
bb("y4", day_ago(1), 34, "OLD NO BALANCE", "1 NKP", 0)
bb("y5", day_ago(3), 35, "OLD UNDECIDED", "1 NKP", 150)
bb("t1", TODAY, 36, "TODAY TAKEN", "1 NKP", 400, req="8204")
bb("t2", TODAY, 37, "TODAY BLOCKED", "1 NKP", 250, req="8205")
L.commit()
L.close()
setv("lab.journey.on", "1")
setv("lab.desk.logins", "bhawna")
setv("lab.reception.logins", "shivani,shavez")
setv("lab.backlog.logins", "shavez")
setv("lab.backlog.cut", TODAY)
setv("lab.backlog.until", "2099-12-31")                 # S1531: the backlog window closed on 21-Dec (lab.backlog.until); the walk keeps it open
setv("lab.journey.since", day_ago(5))
M0 = lm_md5()


def k(x):
    return "labpc|" + x


def led():
    c = J.con()
    try:
        return J.ledger(c)
    finally:
        c.close()


def row(key):
    c = J.con()
    try:
        return J.bal_of(c, key)
    finally:
        c.close()


# ================================================================================= S1341: fast backlog + the module list
# (the harness above is S1336's: a made-up lab.db and finance.db through the real Flask mount)
import lab_door as D                                                      # noqa: E402

CALLS = {"n": 0}
_items0 = J.items


def _count_items(c, day, matched=None):
    CALLS["n"] += 1
    return _items0(c, day, matched)


J.items = _count_items


def strip1341(h):
    h = h.replace("<b id='bkn' style='font-size:20px'>", "<b style='font-size:20px'>", 1)
    h = h.replace("<div class='bar'><i id='bkbar' ", "<div class='bar'><i ", 1)
    h = re.sub(r"हमारे पास <span id='bkkept'>(\d+)</span></h2>", r"हमारे पास \1</h2>", h, count=1)
    i = h.find("<script>\n(function(){var J0=window.jpost;")
    if i >= 0:
        j = h.find("</script>", i) + len("</script>")
        h = h[:i] + h[j:]
    return h


def F1():
    as_("shavez")
    s, h = get("/finance/lab/backlog")
    return (s == 200 and "id='bkn'" in h and "id='bkbar'" in h and "id='bkkept'" in h and "window._s1341" in h and
            "Payment received" in h), "status %s" % s


safe("F1", F1)


def F2():
    """(S1342 edition) every old balance of the backlog is a row on the page"""
    as_("shavez")
    s, new = get("/finance/lab/backlog")
    c = J.con()
    try:
        B = J.backlog(c)
    finally:
        c.close()
    miss = [r["lab_no"] for r in B["undecided"] + B["decided"] if "<td>%s<" % r["lab_no"] not in new]
    return s == 200 and not miss, "missing %s" % miss


safe("F2", F2)


def F3():
    """the 7 past days built once, then from memory (S1351 edition: the disk copy cleared too)"""
    J._BK_DAYS.clear()
    shutil.rmtree(os.path.join(TMP, "cache", "bk"), ignore_errors=True)
    as_("shavez")
    CALLS["n"] = 0
    get("/finance/lab/backlog")
    first = CALLS["n"]
    CALLS["n"] = 0
    get("/finance/lab/backlog")
    second = CALLS["n"]
    return first == 7 and second == 0, "first %d second %d" % (first, second)


safe("F3", F3)


def F4():
    """a 'kept' tap rebuilds only its own day, and the page shows it"""
    as_("shavez")
    get("/finance/lab/backlog")
    s, j = wp({"a": "kept", "bk": k("y4")})
    CALLS["n"] = 0
    s2, h = get("/finance/lab/backlog")
    n1 = CALLS["n"]
    row4 = [t for t in h.split("<tr") if "OLD NO BALANCE" in t]
    shows = bool(row4) and "हमारे पास" in row4[-1]
    wp({"a": "kept", "bk": k("y4"), "undo": 1})
    CALLS["n"] = 0
    s3, h3 = get("/finance/lab/backlog")
    n2 = CALLS["n"]
    row4b = [t for t in h3.split("<tr") if "OLD NO BALANCE" in t]
    back = bool(row4b) and "दी ✓ (मानी गई)" in row4b[-1]
    return s == 200 and n1 == 1 and shows and n2 == 1 and back, "%s n1 %d shows %s n2 %d back %s" % (s, n1, shows, n2, back)


safe("F4", F4)


def F5():
    """Labmate printing an old report later changes that day's list (no stale 'not printed')"""
    as_("shavez")
    s, h = get("/finance/lab/backlog")
    m = re.search(r"Not printed: (\d+)", h)
    before = int(m.group(1)) if m else 0
    c = sqlite3.connect(os.environ["LAB_DB"])
    c.execute("INSERT INTO bills (source, refno, bill_date, srlno, name, company, net, receipt, bal, cancelled) VALUES "
              "('labpc', 'z9', ?, '39', 'LATE PRINT', '1 NKP', 300, 300, 0, 0)", (day_ago(4) + " 08:39:00",))
    c.execute("INSERT INTO bill_tests (source, refno, code) VALUES ('labpc', 'z9', 'G01S01T02')")
    c.commit()
    global M0
    M0 = lm_md5()                                   # the made-up bill above is this walk's own; nothing else may change
    s2, h2 = get("/finance/lab/backlog")
    m2 = re.search(r"Not printed: (\d+)", h2)
    mid = int(m2.group(1)) if m2 else 0
    c.execute("INSERT INTO lm_report (source, refno, printed, first_print) VALUES ('labpc', 'z9', 'Y', ?)",
              (day_ago(4) + " 10:00:00",))
    c.commit()
    c.close()
    s3, h3 = get("/finance/lab/backlog")
    m3 = re.search(r"Not printed: (\d+)", h3)
    after = int(m3.group(1)) if m3 else 0
    printed_row = [t for t in h3.split("<tr") if "LATE PRINT" in t]
    return mid == before + 1 and after == before and bool(printed_row), "before %d mid %d after %d row %s" % (
        before, mid, after, bool(printed_row))


safe("F5", F5)


def F6():
    """the module list: who sees what"""
    out = {}
    for u in ("shavez", "bhawna", "manoj", "sukhveer"):
        as_(u)
        r = cl.get("/finance/lab/api/modules")
        j = r.get_json() or {}
        out[u] = (r.status_code, dict((m["id"], m["for_you"]) for m in j.get("modules", [])))
    as_("")
    r0 = cl.get("/finance/lab/api/modules").status_code
    ids = set(out["manoj"][1])
    want = {"lab.balance", "lab.adhoore", "lab.staff_card", "lab.offtime", "lab.bhawna_tile", "lab.reception_entry",
            "lab.approvals", "lab.alerts", "lab.centre_statement"}
    sh, bh, ow, sk = out["shavez"][1], out["bhawna"][1], out["manoj"][1], out["sukhveer"][1]
    ok = (r0 == 403 and want <= ids and all(ow.values()) and sh["lab.balance"] and sh["lab.adhoore"] and
          sh["lab.reception_entry"] and not sh["lab.bhawna_tile"] and bh["lab.bhawna_tile"] and not bh["lab.offtime"] and
          sk["lab.offtime"] and not sk["lab.balance"])
    return ok, "%s %s" % (r0, out)


safe("F6", F6)


def F7():
    """every door the list names answers on this mount"""
    as_("manoj")
    r = cl.get("/finance/lab/api/modules").get_json()
    bad = []
    for m in r["modules"]:
        for key in ("door", "page", "page_staff"):
            p = m.get(key)
            if p and m.get("method", "GET") != "POST":
                code = cl.get(p).status_code
                if code != 200:
                    bad.append((m["id"], p, code))
    return not bad, str(bad)


safe("F7", F7)


def F8():
    """lab_door: the dead pieces gone; the heartbeat still the decorated door; every page module mounted"""
    gone = [n for n in ("health_row", "read_beat", "_beat_s1317", "_wrap_s1317") if hasattr(D, n)]
    ep = [e for e in app.view_functions if e.endswith("api_lab_heartbeat")]
    fn = app.view_functions[ep[0]] if ep else None
    mounted = [x for x in ("S1194_FAILED", "S1198_FAILED", "S1201_FAILED", "S1208_FAILED", "S1281_FAILED", "S1304_FAILED",
                           "S1322_FAILED") if getattr(D, x, "missing") is not None]
    return (not gone and fn is not None and fn.__name__ == "api_lab_heartbeat" and not mounted,
            "left %s ep %s fn %s failed %s" % (gone, ep, fn and fn.__name__, mounted))


safe("F8", F8)


def F9():
    return lm_md5() == M0, "Labmate's tables changed"


safe("F9", F9)



# ================================================================================= S1351: the disk copy + 'Back'
try:
    import lab_fast as LF                                                 # noqa: E402
except ImportError:                                                       # the old files: every K check red
    LF = None
import pickle                                                             # noqa: E402
CDIR = os.path.join(TMP, "cache", "bk")


def bl_sig(B):
    return (len(B["undecided"]), len(B["decided"]), B["unprinted"], B["kept"], sorted(x["bkey"] or "" for x in B["reports"]))


def K1():
    """the wrapper is in place over S1341's"""
    return bool(getattr(J.bk_day_items, "_s1351", False)), "not wrapped"


safe("K1", K1)


def K2():
    """the backlog's answer: from disk, built fresh, and S1336's own (no cache) -- all equal"""
    c = J.con()
    try:
        a = bl_sig(J.backlog(c))
        J._BK_DAYS.clear()
        shutil.rmtree(CDIR, ignore_errors=True)
        b = bl_sig(J.backlog(c))
        c2 = bl_sig(J._backlog_s1336(c))                                  # S1336's own answer, no cache at all
    finally:
        c.close()
    return a == b == c2, "%s %s" % (a, b)


safe("K2", K2)


def K3():
    """each past day on disk (root only); a fresh worker (memory empty) builds nothing"""
    files = sorted(f for f in os.listdir(CDIR) if f.endswith(".pkl")) if os.path.isdir(CDIR) else []
    modes = set(oct(os.stat(os.path.join(CDIR, f)).st_mode & 0o777) for f in files)
    J._BK_DAYS.clear()
    CALLS["n"] = 0
    as_("shavez")
    s, h = get("/finance/lab/backlog")
    return (len(files) == 7 and modes == {"0o600"} and s == 200 and CALLS["n"] == 0 and
            oct(os.stat(CDIR).st_mode & 0o777) == "0o700"), "files %d modes %s calls %d" % (len(files), modes, CALLS["n"])


safe("K3", K3)


def K4():
    """a change of one day rebuilds that day only, from a fresh worker too"""
    as_("shavez")
    wp({"a": "kept", "bk": k("y4")})
    J._BK_DAYS.clear()
    CALLS["n"] = 0
    get("/finance/lab/backlog")
    n = CALLS["n"]
    wp({"a": "kept", "bk": k("y4"), "undo": 1})
    return n == 1, "calls %d" % n


safe("K4", K4)


def K5():
    """older than 6 hours: rebuilt; a broken file: rebuilt, no error"""
    as_("shavez")
    get("/finance/lab/backlog")                                           # settle K4's undo first
    f = sorted(x for x in os.listdir(CDIR) if x.endswith(".pkl"))
    with open(os.path.join(CDIR, f[0]), "rb") as fh:
        sig, at, its = pickle.load(fh)
    with open(os.path.join(CDIR, f[0]), "wb") as fh:
        pickle.dump((sig, at - 7 * 3600, its), fh)
    with open(os.path.join(CDIR, f[1]), "wb") as fh:
        fh.write(b"not a pickle")
    J._BK_DAYS.clear()
    CALLS["n"] = 0
    as_("shavez")
    s, h = get("/finance/lab/backlog")
    return s == 200 and CALLS["n"] == 2, "status %s calls %d" % (s, CALLS["n"])


safe("K5", K5)


def K6():
    """her English pages say 'Back'; Sukhveer's Hindi page keeps its own word"""
    import lab_alerts as AL2                                              # noqa: PLC0415
    as_("bhawna")
    s, h = get(AL2.PAGE_ALERTS)
    as_("manoj")
    s2, h2 = get(AL2.PAGE_CHECK + "?e=999999")
    as_("manoj")
    s3, h3 = get(AL2.PAGE_DO + "?e=999999")
    return (s == 200 and "aria-label='Back'>‹<" in h and "वापस" not in h and "aria-label='Back'>‹<" in h2 and "aria-label='Back'>‹<" in h3), \
        "%s %s %s" % (s, "‹ Back" in h, "वापस" in h3)


safe("K6", K6)
print("WALK %d/%d" % (sum(RES), len(RES)))

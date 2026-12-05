"""walk_s1096 -- kit S1096_AFTERNOON_CHECK. Made-up slips and Docterz exports on FUTURE days of a COPY of the nightly database, IDs
made at run time; the push is caught by a stub (nothing is sent). Prints pass / fail and counts only (no names, no numbers).
Usage: walk_s1096.py <finance code dir> <portal code dir> <db> <from|to> [scratch dir]"""
import datetime as dt
import os
import random
import sqlite3
import sys
import tempfile

fin, por, dbsrc, side = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), os.path.abspath(sys.argv[3]), sys.argv[4]
tmpd = os.path.abspath(sys.argv[5]) if len(sys.argv) > 5 else tempfile.mkdtemp()
os.environ.update(TZ="Asia/Kolkata", REGPUSH_SPAWN="0")
for k in ("EVCHK_NOON", "EVCHK_NOON_FROM", "EVCHK_NOON_GRACE", "EVCHK_FROM", "EVCHK_CLOSE", "EVCHK_ON", "DMA_EVENING_FROM"):
    os.environ.pop(k, None)
sys.path.insert(0, fin)
sys.path.insert(1, por)
os.chdir(fin)
work = os.path.join(tmpd, "walk1096_%s.db" % side)
_s = sqlite3.connect("file:%s?mode=ro" % dbsrc, uri=True)
con = sqlite3.connect(work)
_s.backup(con)
_s.close()
con.row_factory = sqlite3.Row
import evening_check as EV                                 # noqa: E402
import docterz_missing_alert as AL                         # noqa: E402

SENT = []


class CC:
    @staticmethod
    def cfg(name, default=""):
        return os.environ.get(name, "") or default

    @staticmethod
    def get_pusher(p):
        return None

    @staticmethod
    def send(pusher, who, title, body, url, tag):
        SENT.append((title, body))
        return (1, 0, 0)


EV.CC_MOD = CC
EV._live = lambda c: True
res = []


def ok(name, cond):
    res.append((name, bool(cond)))
    print("%s  %s" % ("PASS" if cond else "FAIL", name))


base = random.randint(900000, 989000)
seq = [0]


def nid():
    seq[0] += 1
    return str(base + seq[0])


sno = [9700]
HDR = ("Consultation Date,Clinic Specific Id,Patient UID,Consultation Amount,Consultation Discount,Laboratory Amount,Laboratory Discount,"
       "Radiology Amount,Radiology Discount,Procedure Amount,Procedure Discount\n")
nexp = [0]


def slip(day, cid, hm, items=(), series=None, upd=None, nm=None):
    sno[0] += 1
    series = series or ("xp" if items else "opd")
    t = "%s %s:00" % (day, hm)
    u = "%s %s:00" % (day, upd) if upd else t
    sid = con.execute("INSERT INTO slip (series, slip_no, day, clinic_id, no_id_name, is_new, name_seen, state, note, paid_mode, logged_by, "
                      "logged_at, updated_by, updated_at) VALUES (?,?,?,?,'',0,?,'ok','','cash','walk',?,'walk',?)",
                      (series, sno[0], day, cid, "Walk %s" % cid[-2:], t, u)).lastrowid
    for k, (kind, price) in enumerate(items):
        con.execute("INSERT INTO slip_item (slip_id, kind, service_id, name, side, price_p, sort, discount_p) VALUES (?,?,0,?,?,?,?,0)",
                    (sid, kind, nm or ("Walk view %d" % k), "R", price, k))
    con.commit()
    return sid


def export(day, rows, hm, drive=None):
    """rows: [(cid, consult_rs, xray_rs)] -> a current consultation export of `day`, its file made at hm IST, taken at hm."""
    nexp[0] += 1
    p = os.path.join(tmpd, "exp1096_%s_%d.csv" % (side, nexp[0]))
    with open(p, "w") as fh:
        fh.write(HDR)
        for i, (c, cr, xr) in enumerate(rows):
            fh.write("%s,%s,WALKUID%04d,%d,0,%d,0,0,0,0,0\n" % (day, c, i + 1, cr, xr))
    loc = dt.datetime.strptime("%s %s" % (day, hm), "%Y-%m-%d %H:%M")
    utc = (loc - dt.timedelta(hours=5, minutes=30)).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    con.execute("UPDATE docterz_export SET status='superseded' WHERE kind='consultation' AND business_date=? AND status='current'", (day,))
    eid = con.execute("INSERT INTO docterz_export (drive_id, drive_name, drive_mtime, md5, kind, business_date, rows, stored, status, taken_at) "
                      "VALUES (?,?,?,?,?,?,?,?,?,?)", (drive or ("reception:walk%d" % nexp[0]), "walk.csv", utc, "walk1096_%d" % nexp[0],
                                                      "consultation", day, len(rows), p, "current", "%s %s:30" % (day, hm))).lastrowid
    con.commit()
    return eid


def at(day, hm):
    t = dt.datetime.strptime("%s %s" % (day, hm), "%Y-%m-%d %H:%M")
    os.environ["EVCHK_NOW"] = t.isoformat()              # check() reads the clock: the walk's day is 'today'
    return t


F = (EV._usual_fee(con, "2026-12-21") or 50000) // 100
X = 400
# -------- day A, a Monday: the afternoon export at 14:45 ------------------------------------------------------------------------
A = "2026-12-21"
a1, a2, a3, a4, a5 = nid(), nid(), nid(), nid(), nid()
sa1 = slip(A, a1, "12:10")                                 # OPD, not in Docterz by 14:45 -> named in the afternoon
slip(A, a2, "12:20")                                       # OPD, in Docterz
sa3 = slip(A, a3, "14:43")                                 # written 2 min before the export -> the evening's (grace 5)
sa4 = slip(A, a4, "17:40")                                 # the evening session -> the evening's
sa5 = slip(A, a5, "13:00", items=[("xray", X * 100)], upd="16:20")   # an X-ray added after the export -> the evening's
slip(A, a5, "13:00")
try:
    e1 = export(A, [(a2, F, 0), (a5, F, 0)], "14:45")
    n0 = len(SENT)
    w = EV.on_export(con, e1, at=at(A, "14:46"))
    ok("W01 the afternoon export is judged (%s)" % w.split(" ")[0], w.startswith("missing"))
    row = con.execute("SELECT slips FROM evening_check_push WHERE export_id=?", (e1,)).fetchone()
    named = {int(x.split(":")[0]) for x in (row[0] if row else "").split(",") if x}
    ok("W02 the afternoon names the slip written before it", sa1 in named)
    ok("W03 a slip written within 5 minutes of the export is left to the evening", sa3 not in named)
    ok("W04 an evening slip and a slip changed after the export are left to the evening", sa4 not in named and sa5 not in named)
    ok("W05 one push, begins 'Dopahar:', never 'PC band'", len(SENT) == n0 + 1 and SENT[-1][0].startswith("Dopahar:")
       and "PC band" not in SENT[-1][1])
    ph = EV.panel_html(con, False, at(A, "15:00"))
    ok("W06 the desk box at 15:00 says 'Dopahar ka check'", "Dopahar ka check" in ph and "Shaam" not in ph)
    K = "2026-12-28"                                       # a Monday whose afternoon export was never judged (its spawn failed)
    slip(K, nid(), "12:00")
    export(K, [], "14:45")
    n0 = len(SENT)
    w = EV.sweep(con, push=True, at=at(K, "19:05"))
    ok("W07 the closing's sweep leaves an unjudged afternoon export alone", w == "" and len(SENT) == n0)
    # the evening: everything fixed but the evening slip a4
    e2 = export(A, [(a1, F, 0), (a2, F, 0), (a3, F, 0), (a5, F, X)], "20:40")
    n0 = len(SENT)
    w = EV.on_export(con, e2, at=at(A, "20:41"))
    row = con.execute("SELECT slips FROM evening_check_push WHERE export_id=?", (e2,)).fetchone()
    named = {int(x.split(":")[0]) for x in (row[0] if row else "").split(",") if x}
    ok("W08 the evening judges every slip of the day (%s)" % w.split(" ")[0], w.startswith("missing") and named == {sa4})
    ok("W09 the evening push carries no 'Dopahar'", len(SENT) == n0 + 1 and not SENT[-1][0].startswith("Dopahar"))
    e3 = export(A, [(a1, F, 0), (a2, F, 0), (a3, F, 0), (a4, F, 0), (a5, F, X)], "20:55")
    w = EV.on_export(con, e3, at=at(A, "20:56"))
    ok("W10 the evening's fix clears its own list, PC band (%s)" % w.split(" ")[0], w.startswith("cleared") and "PC band" in SENT[-1][1])
    # -------- day B, a Tuesday: a clean afternoon, then a clean evening -- the evening still told -------------------------------
    B = "2026-12-22"
    b1 = nid()
    slip(B, b1, "12:00")
    eb1 = export(B, [(b1, F, 0)], "15:00")
    w = EV.on_export(con, eb1, at=at(B, "15:01"))
    ok("W11 a clean afternoon: one push 'Kuch nahi karna', no 'PC band' (%s)" % w.split(" ")[0],
       w.startswith("clean") and SENT[-1][0].startswith("Dopahar:") and "PC band" not in SENT[-1][1])
    ph = EV.panel_html(con, False, at(B, "15:05"))
    ok("W12 the clean afternoon box: 'shaam ke export par phir jaanch'", "phir jaanch" in ph and "PC band" not in ph)
    b2 = nid()
    slip(B, b2, "18:00")
    eb2 = export(B, [(b1, F, 0), (b2, F, 0)], "20:45")
    n0 = len(SENT)
    w = EV.on_export(con, eb2, at=at(B, "20:46"))
    ok("W13 the clean evening after a clean afternoon is told afresh, PC band (%s)" % w.split(" ")[0],
       w.startswith("clean") and len(SENT) == n0 + 1 and "PC band" in SENT[-1][1])
    # -------- edges -----------------------------------------------------------------------------------------------------------
    C = "2026-12-23"
    c1 = nid()
    slip(C, c1, "09:30")
    ec1 = export(C, [], "10:30")
    w = EV.on_export(con, ec1, at=at(C, "10:31"))
    ok("W14 an export before 11:00 is left alone", w.startswith("skip"))
    os.environ["EVCHK_NOON"] = "0"
    ec2 = export(C, [], "14:30")
    w = EV.on_export(con, ec2, at=at(C, "14:31"))
    ok("W15 EVCHK_NOON=0: the afternoon left alone, as S1001", w.startswith("skip"))
    os.environ.pop("EVCHK_NOON", None)
    S = "2026-12-20"                                       # a Sunday: one session, judged from 12:00 as before
    s1 = nid()
    slip(S, s1, "11:00")
    es1 = export(S, [], "11:40")
    w = EV.on_export(con, es1, at=at(S, "11:41"))
    ok("W16 Sunday 11:40 left alone (no afternoon round on a Sunday)", w.startswith("skip"))
    es2 = export(S, [], "13:10")
    w = EV.on_export(con, es2, at=at(S, "13:11"))
    row = con.execute("SELECT slips FROM evening_check_push WHERE export_id=?", (es2,)).fetchone()
    ok("W17 Sunday 13:10 judged as the evening, every slip (%s)" % w.split(" ")[0], w.startswith("missing") and row is not None
       and not SENT[-1][0].startswith("Dopahar"))
    # -------- the 21:45 alert --------------------------------------------------------------------------------------------------
    G = "2026-12-24"
    slip(G, nid(), "12:00")
    export(G, [], "14:45")
    slip(G, nid(), "18:00")                              # the evening session worked
    st = AL.read_day(work, dt.date.fromisoformat(G))
    miss, worked, sign = AL.judge(st)
    ok("W18 the alert: an afternoon-only report is not the day's report", "consultation" in miss and worked)
    t, b = AL.wording("evening", dt.date.fromisoformat(G), at(G, "21:45"), st)
    ok("W19 the alert names the afternoon one and the evening visits", "only an earlier one came, at 2:45 pm" in b
       and "evening visits" in b)
    export(G, [], "21:00")
    st = AL.read_day(work, dt.date.fromisoformat(G))
    ok("W20 the alert: the evening report counts", st["cons"] and not st.get("cons_noon"))
    H = "2026-12-25"
    export(H, [], "09:00", drive="offday:walk")
    st = AL.read_day(work, dt.date.fromisoformat(H))
    ok("W21 the alert: his not-sitting mark counts at any hour, as before", st["cons"] and st["cons_mark"])
    st = AL.read_day(work, dt.date.fromisoformat(A))
    ok("W22 the alert: day A (evening exports) reads as before", st["cons"] and not st.get("cons_noon"))
    J = "2026-12-29"                                       # a half day: no slip after the afternoon report
    slip(J, nid(), "12:00")
    export(J, [], "14:45")
    st = AL.read_day(work, dt.date.fromisoformat(J))
    ok("W23 the alert: a half day keeps its afternoon report", st["cons"] and not st.get("cons_noon"))
    L = "2026-12-30"                                       # one patient: an X-ray before the export, a second film after it
    l1 = nid()
    slip(L, l1, "12:00", items=[("xray", X * 100)])
    slip(L, l1, "12:00")
    el = export(L, [(l1, F, X)], "14:45")
    slip(L, l1, "16:00", items=[("xray", 30000)], nm="Walk check film")   # another view: a money line on the FIRST slip
    w = EV.on_export(con, el, at=at(L, "14:46"))
    ok("W24 a patient with a slip after the export is the evening's, every line (%s)" % w.split(" ")[0], w.startswith("clean"))
    M = "2026-12-31"                                       # a past day whose last export was the afternoon one
    m1, m2 = nid(), nid()
    slip(M, m1, "12:00")
    sm2 = slip(M, m2, "18:00")
    export(M, [(m1, F, 0)], "14:45")
    at("2027-01-01", "09:00")
    c = EV.check(con, M)
    ok("W25 a past day read later names every slip (no afternoon cut)", any(r["slip_id"] == sm2 for r in (c or {}).get("rows", [])))
except Exception as ex:                                    # noqa: BLE001
    import traceback
    traceback.print_exc()
    ok("the walk ran to its end (%s)" % type(ex).__name__, False)
n = len(res)
g = sum(1 for _n, c in res if c)
print("RESULT %s %d/%d" % (side, g, n))

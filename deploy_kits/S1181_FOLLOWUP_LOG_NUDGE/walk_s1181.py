"""walk_s1181 -- kit S1181_FOLLOWUP_LOG_NUDGE. Made-up slips and Docterz exports on FUTURE days of a COPY of the nightly database,
clinic IDs made at run time; every push is caught by a stub (nothing is sent). Prints pass / fail and counts only.
Usage: walk_s1181.py <finance code dir> <portal code dir> <db> <side> [scratch dir]"""
import datetime as dt
import os
import random
import sqlite3
import sys
import tempfile

fin, por, dbsrc, side = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), os.path.abspath(sys.argv[3]), sys.argv[4]
tmpd = os.path.abspath(sys.argv[5]) if len(sys.argv) > 5 else tempfile.mkdtemp()
os.environ.update(TZ="Asia/Kolkata", REGPUSH_SPAWN="0", RING_PORTAL_DIR=por)
for k in ("EVCHK_NOON", "EVCHK_NOON_FROM", "EVCHK_NOON_GRACE", "EVCHK_FROM", "EVCHK_CLOSE", "EVCHK_ON", "EVCHK_FU", "DMA_EVENING_FROM",
          "EVCHK_TO", "EVCHK_SHAPES", "EVCHK_REFUNDS"):
    os.environ.pop(k, None)
sys.path.insert(0, fin)
sys.path.insert(1, por)
os.chdir(fin)
work = os.path.join(tmpd, "walk1181_%s.db" % side)
_s = sqlite3.connect("file:%s?mode=ro" % dbsrc, uri=True)
con = sqlite3.connect(work)
_s.backup(con)
_s.close()
con.row_factory = sqlite3.Row
import evening_check as EV                                 # noqa: E402
import docterz_taken_notice as TN                          # noqa: E402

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
        SENT.append((title, body, tuple(who)))
        return (1, 0, 0)


EV.CC_MOD = CC
EV._live = lambda c: True
res = []


def ok(name, cond):
    res.append((name, bool(cond)))
    print("%s  %s" % ("PASS" if cond else "FAIL", name))


base = random.randint(900000, 989000)
seq = [0]
sno = [9800]
nexp = [0]
HDR = ("Consultation Date,Clinic Specific Id,Patient UID,Consultation Amount,Consultation Discount,Laboratory Amount,Laboratory Discount,"
       "Radiology Amount,Radiology Discount,Procedure Amount,Procedure Discount\n")


def nid():
    seq[0] += 1
    return str(base + seq[0])


def slip(day, cid, hm):
    sno[0] += 1
    t = "%s %s:00" % (day, hm)
    con.execute("INSERT INTO slip (series, slip_no, day, clinic_id, no_id_name, is_new, name_seen, state, note, paid_mode, logged_by, "
                "logged_at, updated_by, updated_at) VALUES ('opd',?,?,?,'',0,?,'ok','','cash','walk',?,'walk',?)",
                (sno[0], day, cid, "Walk %s" % cid[-2:], t, t))
    con.commit()


def export(day, cids, hm, fee, drive=None):
    nexp[0] += 1
    p = os.path.join(tmpd, "exp1181_%s_%d.csv" % (side, nexp[0]))
    with open(p, "w") as fh:
        fh.write(HDR)
        for i, c in enumerate(cids):
            fh.write("%s,%s,WALKUID%04d,%d,0,0,0,0,0,0,0\n" % (day, c, i + 1, fee))
    loc = dt.datetime.strptime("%s %s" % (day, hm), "%Y-%m-%d %H:%M")
    utc = (loc - dt.timedelta(hours=5, minutes=30)).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    con.execute("UPDATE docterz_export SET status='superseded' WHERE kind='consultation' AND business_date=? AND status='current'", (day,))
    eid = con.execute("INSERT INTO docterz_export (drive_id, drive_name, drive_mtime, md5, kind, business_date, rows, stored, status, taken_at) "
                      "VALUES (?,?,?,?,?,?,?,?,?,?)", (drive or ("reception:walk%d" % nexp[0]), "walk.csv", utc, "walk1181_%d" % nexp[0],
                                                      "consultation", day, len(cids), p, "current", "%s %s:30" % (day, hm))).lastrowid
    con.commit()
    return eid


def dup(day, of_id, hm, kind="consultation", drive=None):
    nexp[0] += 1
    eid = con.execute("INSERT INTO docterz_export (drive_id, drive_name, drive_mtime, md5, kind, business_date, rows, stored, status, note, taken_at) "
                      "VALUES (?,?,?,?,?,?,?,?,?,?,?)", (drive or ("1walkDrive%d" % nexp[0]), "walk.csv", "", "walk1181d_%d" % nexp[0], kind, day, 1, "", "duplicate",
                                                         "same bytes as export #%d" % of_id, "%s %s:04" % (day, hm))).lastrowid
    con.commit()
    return eid


def fulog(day, hm, due_to=None):
    nexp[0] += 1
    d = dt.date.fromisoformat(day)
    nxt = d + dt.timedelta(days=1)
    nxt = nxt + dt.timedelta(days=1) if nxt.weekday() == 6 else nxt
    due_to = due_to or (d + dt.timedelta(days=30)).isoformat()
    con.execute("UPDATE docterz_export SET status='superseded' WHERE kind='followup' AND business_date=? AND status='current'", (day,))
    eid = con.execute("INSERT INTO docterz_export (drive_id, drive_name, drive_mtime, md5, kind, business_date, rows, stored, status, taken_at, "
                      "due_from, due_to) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)", ("1walkFu%d" % nexp[0], "walk.csv", "", "walk1181f_%d" % nexp[0], "followup",
                                                                              day, 120, "", "current", "%s %s:04" % (day, hm),
                                                                              nxt.isoformat(), due_to)).lastrowid
    con.commit()
    return eid


def at(day, hm):
    t = dt.datetime.strptime("%s %s" % (day, hm), "%Y-%m-%d %H:%M")
    os.environ["EVCHK_NOW"] = t.isoformat()
    return t


def sw(day, hm):
    return EV.sweep(con, push=True, at=at(day, hm))


def asks(since):
    return [s for s in SENT[since:] if "Follow-up log export" in s[1]]


def dones(since):
    return [s for s in SENT[since:] if "dono Docterz report" in s[0]]


F = (EV._usual_fee(con, "2026-12-22") or 50000) // 100
try:
    # ---- B, a Tuesday: the afternoon export has every slip; the evening re-export is the same bytes (07-Dec's shape) ----------
    B = "2026-12-22"
    b = [nid(), nid()]
    for c in b:
        slip(B, c, "12:00")
    eb = export(B, b, "14:45", F)
    EV.on_export(con, eb, at=at(B, "14:46"))
    n0 = len(SENT)
    sw(B, "19:10")
    ok("W01 an afternoon export alone asks nothing in the evening", not asks(n0))
    dup(B, eb, "20:55")
    w = sw(B, "20:55")
    ok("W02 an evening re-export (same bytes) and no follow-up log -> message 1 at once (%s)" % (w or "-")[:40], len(asks(n0)) == 1)
    ok("W03 message 1 reads 'Consultation report aa gayi' / 'Ab Follow-up log export kijiye'",
       bool(asks(n0)) and asks(n0)[0][0].startswith("Consultation report aa gayi") and "PC band karein" in asks(n0)[0][1])
    ok("W04 to reception and Shavez (the parchi check's people)", bool(asks(n0)) and set(asks(n0)[0][2]) == {"shavez", "reception"})
    sw(B, "20:56")
    sw(B, "21:05")
    ok("W05 message 1 once only", len(asks(n0)) == 1 and not dones(n0))
    fulog(B, "21:10")
    sw(B, "21:10")
    ok("W06 the follow-up log arrives -> message 2 'dono Docterz report aa gayi' + 'PC band kar sakte hain'",
       len(dones(n0)) == 1 and "PC band kar sakte hain" in dones(n0)[0][1])
    sw(B, "21:11")
    sw(B, "22:30")
    ok("W07 message 2 once only", len(dones(n0)) == 1 and len(SENT) == n0 + 2)
    r = con.execute("SELECT asked_at, done_at FROM evening_fu_nudge WHERE day=?", (B,)).fetchone()
    ok("W08 both claims recorded for the day", bool(r) and r[0].startswith(B + " 20:55") and r[1].startswith(B + " 21:10"))

    # ---- C, a Wednesday: a new clean evening export and no log -> the parchi push itself asks; no second push --------------------
    C = "2026-12-23"
    c = [nid()]
    slip(C, c[0], "18:10")
    n0 = len(SENT)
    ec = export(C, c, "21:00", F)
    EV.on_export(con, ec, at=at(C, "21:00"))
    sw(C, "21:01")
    ok("W09 the clean evening push carries the ask, never 'PC band', one push",
       len(SENT) == n0 + 1 and "Follow-up log export" in SENT[-1][1] and "PC band" not in SENT[-1][1] and SENT[-1][0].startswith("✓"))
    fulog(C, "21:12")
    sw(C, "21:12")
    ok("W10 then the log -> message 2 with 'PC band kar sakte hain'", len(dones(n0)) == 1 and "PC band kar sakte hain" in dones(n0)[0][1])

    # ---- D, a Thursday: the log came first -> the evening push as before, no message 1 or 2 ---------------------------------------
    D = "2026-12-24"
    d = [nid()]
    slip(D, d[0], "18:10")
    fulog(D, "20:58")
    n0 = len(SENT)
    ed = export(D, d, "21:00", F)
    EV.on_export(con, ed, at=at(D, "21:00"))
    sw(D, "21:01")
    sw(D, "21:20")
    ok("W11 log first: the evening push says 'PC band kar sakte hain' as before; nothing else",
       len(SENT) == n0 + 1 and "PC band kar sakte hain" in SENT[-1][1] and not asks(n0) and not dones(n0))

    # ---- E, a Friday: slips missing in Docterz + no log -> the parchi push AND message 1; the log -> message 2 says the desk ----------
    E = "2026-12-25"
    e = [nid(), nid()]
    for x in e:
        slip(E, x, "18:30")
    n0 = len(SENT)
    ee = export(E, e[:1], "21:00", F)
    EV.on_export(con, ee, at=at(E, "21:00"))
    ok("W12 slips missing: the parchi push names them, and message 1 asks for the log (two pushes)",
       len(SENT) == n0 + 2 and "Docterz mein nahi" in SENT[n0][0] and len(asks(n0)) == 1)
    fulog(E, "21:15")
    sw(E, "21:15")
    ok("W13 the log while the parchi work is open -> message 2 says so, no 'PC band'",
       len(dones(n0)) == 1 and "parchi ka kaam baaki" in dones(n0)[0][1] and "PC band" not in dones(n0)[0][1])

    # ---- G, a Saturday: an off day says nothing ------------------------------------------------------------------------------------
    G = "2026-12-26"
    g = [nid()]
    slip(G, g[0], "18:10")
    try:
        con.execute("INSERT INTO clinic_off_day (day, how, by, at, note) VALUES (?, 'owner', 'walk', ?, 'walk')", (G, G + " 08:00:00"))
        con.commit()
        offrow = True
    except sqlite3.Error:
        offrow = False
    eg = export(G, g, "21:00", F)
    n0 = len(SENT)
    EV.on_export(con, eg, at=at(G, "21:00"))
    sw(G, "21:05")
    ok("W14 an off day: no message 1", offrow and not asks(n0))

    # ---- H, a Monday: a short follow-up log is no log (S507) -----------------------------------------------------------------------
    H = "2026-12-28"
    h = [nid()]
    slip(H, h[0], "18:10")
    fulog(H, "20:50", due_to=H)
    n0 = len(SENT)
    eh = export(H, h, "21:00", F)
    EV.on_export(con, eh, at=at(H, "21:00"))
    ok("W15 a short follow-up log counts as missing -> the ask", len(asks(n0)) == 1)

    # ---- J, a Tuesday: EVCHK_FU=0 -> the evening exactly as before -----------------------------------------------------------------
    J = "2026-12-29"
    j = [nid()]
    slip(J, j[0], "18:10")
    os.environ["EVCHK_FU"] = "0"
    n0 = len(SENT)
    ej = export(J, j, "21:00", F)
    EV.on_export(con, ej, at=at(J, "21:00"))
    sw(J, "21:05")
    ok("W16 EVCHK_FU=0: the clean push says 'PC band kar sakte hain', no ask", len(SENT) == n0 + 1 and "PC band kar sakte hain" in SENT[-1][1]
       and not asks(n0))
    os.environ.pop("EVCHK_FU", None)

    # ---- K, a Wednesday: no push from a copy -----------------------------------------------------------------------------------------
    K = "2026-12-30"
    k = [nid()]
    slip(K, k[0], "12:00")
    ek = export(K, k, "14:45", F)
    EV.on_export(con, ek, at=at(K, "14:46"))
    dup(K, ek, "20:55")
    EV._live = lambda c_: False
    n0 = len(SENT)
    w = sw(K, "20:56")
    EV._live = lambda c_: True
    nr = con.execute("SELECT COUNT(*) FROM sqlite_master WHERE name='evening_fu_nudge'").fetchone()[0]
    claimed = con.execute("SELECT asked_at FROM evening_fu_nudge WHERE day=?", (K,)).fetchone() if nr else None
    ok("W17 not the live database: says it, sends nothing, claims nothing", len(SENT) == n0 and "not pushed" in (w or "")
       and not (claimed and claimed[0]))
    w = sw(K, "20:57")
    ok("W18 ... and the live look after it still sends message 1", len(asks(n0)) == 1)

    # ---- N, a Thursday before the closing: one push only, it asks for the log --------------------------------------------------------
    N = "2027-01-07"
    nn = [nid()]
    slip(N, nn[0], "18:10")
    n0 = len(SENT)
    en = export(N, nn, "19:30", F)
    EV.on_export(con, en, at=at(N, "19:30"))
    sw(N, "19:31")
    ok("W24 a clean export before the closing: ONE push, 'Parchi theek -- ab Follow-up log export kijiye'",
       len(SENT) == n0 + 1 and SENT[-1][1].startswith("Parchi theek") and "Kuch nahi karna" not in SENT[-1][1])
    # ---- S, a Sunday: as before (no call day, no evening sweep) ------------------------------------------------------------------------
    S = "2027-01-03"
    ss = [nid()]
    slip(S, ss[0], "11:00")
    n0 = len(SENT)
    es = export(S, ss, "14:35", F)
    EV.on_export(con, es, at=at(S, "14:40"))
    ok("W25 a Sunday: the clean push as before ('PC band kar sakte hain'), no ask", len(SENT) == n0 + 1
       and "PC band kar sakte hain" in SENT[-1][1] and not asks(n0))
    # ---- P, a Friday: the note's write fails after the push -> still ONE push -----------------------------------------------------
    Pd = "2027-01-08"
    pp = [nid()]
    slip(Pd, pp[0], "18:10")
    keep = EV._s1181_note

    def boom(*a, **k):
        raise sqlite3.OperationalError("database is locked")
    EV._s1181_note = boom
    n0 = len(SENT)
    ep = export(Pd, pp, "21:00", F)
    EV.on_export(con, ep, at=at(Pd, "21:00"))
    EV._s1181_note = keep
    ok("W26 a failed note after the push never sends it twice", len(SENT) == n0 + 1)

    # ---- the owner's message: 'same as the earlier export' ----------------------------------------------------------------------------
    L = "2026-12-31"
    l1 = export(L, [nid()], "14:53", F)
    mark = l1
    d_two_roads = dup(L, l1, "14:54")
    d_eve = dup(L, l1, "20:55")
    d_eve2 = dup(L, l1, "21:00")
    t, body, last, n = TN.compose(con, mark, at(L, "21:01"))
    ok("W19 the evening re-export: one 'same as the 2:53 pm export, no new patients' line",
       body.count("same as the 2:53 pm export, no new patients") == 1)
    ok("W20 the two roads' copies a minute apart and a second re-export stay quiet", body.count("same as") == 1)
    fl = fulog(L, "21:14")
    fd = dup(L, fl, "21:50", kind="followup")
    t, body, last, n = TN.compose(con, fl - 1, at(L, "21:51"))
    ok("W21 a follow-up log re-exported later: its own line + 'same as the 9:14 pm export, nothing new'",
       "Follow-up log of" in body and "same as the 9:14 pm export, nothing new" in body)
    M = "2027-01-02"
    m1 = export(M, [nid()], "14:00", F)
    dx = dup(L, m1, "21:30")                               # a duplicate filed under another day than its original
    t, body, last, n = TN.compose(con, dx - 1, at(L, "21:31"))
    ok("W22 a re-export of another day's bytes says nothing", "same as" not in body)
    t, body, last, n = TN.compose(con, l1 - 1, at(L, "21:01"))
    ok("W23 the current report's own line is as before", body.startswith("Consultation report for") and "patient" in body)
except Exception as ex:                                     # noqa: BLE001
    ok("W00 the walk ran without an error (%s: %s)" % (type(ex).__name__, str(ex)[:80]), False)
finally:
    con.close()
    try:
        os.remove(work)
    except OSError:
        pass
p = sum(1 for _n, v in res if v)
print("RESULT %d/%d pass" % (p, len(res)))

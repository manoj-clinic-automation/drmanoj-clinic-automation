"""walk_s1001 -- kit S1001_EVENING_REFUNDS. Made-up slips, refunds and Docterz exports on a FUTURE day of a COPY of the nightly
database, IDs made at run time; the push is caught by a stub (nothing is sent). Prints pass / fail and counts only.
Usage: walk_s1001.py <codedir> <db> <from|to> [scratch dir]"""
import os, random, sqlite3, sys, tempfile
code, dbsrc, side = sys.argv[1], sys.argv[2], sys.argv[3]
tmpd = sys.argv[4] if len(sys.argv) > 4 else tempfile.mkdtemp()
D = "2026-12-21"                                          # a Monday, in the future
os.environ.update(TZ="Asia/Kolkata", EVCHK_NOW=D + "T20:40:00", REGPUSH_SPAWN="0")
sys.path.insert(0, code)
os.chdir(code)
work = os.path.join(tmpd, "walk1001_%s.db" % side)
_s = sqlite3.connect("file:%s?mode=ro" % os.path.abspath(dbsrc), uri=True)
con = sqlite3.connect(work)
_s.backup(con)
_s.close()
con.row_factory = sqlite3.Row
import evening_check as EV
import slip_adjust as SA
SA.ensure(con) if hasattr(SA, "ensure") else None
try:
    con.execute("ALTER TABLE slip_adjust ADD COLUMN refund_t TEXT NOT NULL DEFAULT ''")
except Exception:
    pass
con.commit()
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


sno = [9500]
F = EV._usual_fee(con, D) or 50000
X = 40000


def slip(day, series, cid, state="ok", items=(), paid="cash"):
    sno[0] += 1
    cur = con.execute("INSERT INTO slip (series, slip_no, day, clinic_id, no_id_name, is_new, name_seen, state, note, paid_mode, logged_by, "
                      "logged_at, updated_by, updated_at) VALUES (?,?,?,?,'',0,?,?,'',?,'walk',?,'walk',?)",
                      (series, sno[0], day, cid, "Walk %s" % cid[-2:], state, paid, day + " 10:00:00", day + " 10:00:00"))
    sid = cur.lastrowid
    its = []
    for k, (kind, price, disc) in enumerate(items):
        its.append(con.execute("INSERT INTO slip_item (slip_id, kind, service_id, name, side, price_p, sort, discount_p) VALUES (?,?,0,?,?,?,?,?)",
                               (sid, kind, "Walk view %d" % k, "R", price, k, disc)).lastrowid)
    return sid, its


def adj(sid, iid, kind, amt, sday, made, how="", refund="", state="approved", checker="shavez", note="desk"):
    return con.execute("INSERT INTO slip_adjust (slip_id, item_id, kind, amount_p, reason, note, cancel_how, clinic_id, day, made_by, made_at, "
                       "state, checked_by, checked_at, check_note, refund_t) VALUES (?,?,?,?,'other',?,?,'',?,'shavez',?,?,?,?,'own limit',?)",
                       (sid, iid, kind, amt, note, how, sday, made, state, checker if state == "approved" else "",
                        made if state == "approved" else "", refund)).lastrowid


HDR = ("Consultation Date,Clinic Specific Id,Patient UID,Consultation Amount,Consultation Discount,Laboratory Amount,Laboratory Discount,"
       "Radiology Amount,Radiology Discount,Procedure Amount,Procedure Discount\n")
nexp = [0]


def export(rows, hm):
    """rows: [(cid, consult_rs, xray_rs, proc_rs)] -> a current consultation export of D taken at hm."""
    nexp[0] += 1
    p = os.path.join(tmpd, "exp1001_%s_%d.csv" % (side, nexp[0]))
    with open(p, "w") as fh:
        fh.write(HDR)
        for i, (c, cr, xr, pr) in enumerate(rows):
            fh.write("%s,%s,WALKUID%04d,%d,0,%d,0,0,0,%d,0\n" % (D, c, i + 1, cr, xr, pr))
    con.execute("UPDATE docterz_export SET status='superseded' WHERE kind='consultation' AND business_date=? AND status='current'", (D,))
    eid = con.execute("INSERT INTO docterz_export (drive_id, drive_name, drive_mtime, md5, kind, business_date, rows, stored, status, taken_at) "
                      "VALUES (?,?,?,?,?,?,?,?,?,?)", ("reception:walk%d" % nexp[0], "walk.csv", "%sT15:%02d:00.000Z" % (D, nexp[0]),
                                                      "walk%d" % nexp[0], "consultation", D, len(rows), p, "current", "%s %s:00" % (D, hm))).lastrowid
    con.commit()
    return eid


# --- the day: P1 OPD whole refund, Docterz still bills (todo) . P2 X-ray whole refund pending, Docterz has no X-ray (ok) .
#     P3 part of an X-ray given back in cash (part) . P4 a refund today of an earlier slip (old) . P5 a plain OPD slip
p1, p2, p3, p4, p5, p6 = nid(), nid(), nid(), nid(), nid(), nid()
s1, _ = slip(D, "opd", p1, state="cancelled")
a1 = adj(s1, None, "cancel", 0, D, D + " 11:42:00", how="returned", refund="cash")
s2, _ = slip(D, "xp", p2, items=[("xray", X, 0)])
slip(D, "opd", p2)
a2 = adj(s2, None, "cancel", 0, D, D + " 12:10:00", how="returned", refund="upi", state="pending")
s3, i3 = slip(D, "xp", p3, items=[("xray", X, 20000)])
slip(D, "opd", p3)
a3 = adj(s3, i3[0], "discount", 20000, D, D + " 13:00:00", refund="cash", note="desk refund")
s4, _ = slip("2026-12-19", "opd", p4, state="cancelled")
slip(D, "opd", p4)
a4 = adj(s4, None, "cancel", 0, "2026-12-19", D + " 14:05:00", how="returned", refund="cash")
slip(D, "opd", p5)
con.commit()
FR = F // 100
ROWS = [(p1, FR, 0, 0), (p2, FR, 0, 0), (p3, FR, X // 100, 0), (p4, FR, 0, 0), (p5, FR, 0, 0)]
try:
    e1 = export(ROWS, "20:35")
    chk = EV.check(con, D)
    rf = {x["adj_id"]: x for x in (chk or {}).get("refunds", [])}
    ok("the day's four refunds are read", len(rf) == 4)
    ok("an OPD whole refund Docterz still bills is the job", rf.get(a1, {}).get("docterz") == "todo")
    ok("an X-ray whole refund Docterz no longer bills asks nothing", rf.get(a2, {}).get("docterz") == "ok")
    ok("a part given back asks nothing of Docterz", rf.get(a3, {}).get("docterz") == "part")
    ok("a refund of an earlier slip is named as old", rf.get(a4, {}).get("docterz") == "old")
    ok("its money, tender and maker", rf.get(a1, {}).get("amount_p") == F and rf.get(a1, {}).get("tender") == "cash"
       and rf.get(a2, {}).get("tender") == "upi" and rf.get(a1, {}).get("made_hm") == "11:42" and rf.get(a1, {}).get("own") is True
       and rf.get(a3, {}).get("amount_p") == 20000)
    ok("no other line is raised by the refunds", not chk["rows"] and not chk["shapes"])
    w = EV.on_export(con, e1)
    ok("the first export: the push names the one job (%s)" % w.split(" ")[0], w.startswith("missing") and len(SENT) == 1
       and "1 kaam baaki — 1 refund ka radd Docterz mein" in SENT[-1][0] and SENT[-1][1] == "Baaki sab theek. Tap karke dekhein.")
    pr = con.execute("SELECT refunds FROM evening_check_push WHERE export_id=?", (e1,)).fetchone()
    import re
    ok("the push row keeps keys only", pr is not None and all(re.fullmatch(r"\d+:[a-z-]+", k) for k in pr[0].split(",")) and len(pr[0].split(",")) == 4)
    h = EV.panel_html(con)
    ok("the desk box: 'Aaj wapas diye', four cards, the one tap", "Aaj wapas diye" in h and h.count("#FFF8EC") == 4
       and h.count('data-act="raddone"') == 1 and "Kuch nahi karna" not in h)
    ok("the desk box heading says the job, the green line below it", "Shaam ki jaanch: 1 kaam baaki — refund ka radd Docterz mein" in h
       and "✓ Aaj ki sab parchi Docterz mein" in h)
    ok("the desk box: who and how approved", "Shavez ne 11:42 par likha · limit mein, khud manzoor" in h and "Sir ki manzoori baaki" in h)
    he = EV.panel_html(con, eng=True)
    ok("the owner's English box", "Given back today" in he and "Cancelled in Docterz" in he)
    k1 = rf[a1]["key"]
    try:
        EV.answer(con, "reception", rf[a2]["key"], "raddone")
        ok("a tap on a line with no job is refused", False)
    except EV.FreeError:
        ok("a tap on a line with no job is refused", True)
    m = EV.answer(con, "reception", k1, "raddone")
    ok("the tap is recorded", "dobara export" in m and con.execute("SELECT COUNT(*) FROM evening_refund_ack WHERE adj_id=? AND export_id=?",
                                                                    (a1, e1)).fetchone()[0] == 1)
    try:
        EV.answer(con, "reception", k1, "raddone")
        ok("a second tap is refused", False)
    except EV.FreeError:
        ok("a second tap is refused", True)
    h2 = EV.panel_html(con)
    ok("the box after the tap: no button, 'export again'", 'data-act="raddone"' not in h2 and "Reception ne" in h2 and "dobara export karein" in h2)
    # Docterz cancelled P1's bill: the next export clears it
    e2 = export([r for r in ROWS if r[0] != p1], "20:50")
    w = EV.on_export(con, e2)
    ok("the corrected export: cleared, the refunds stated (%s)" % w.split(" ")[0], w.startswith("cleared") and len(SENT) == 2
       and "sab theek ✓ · aaj 4 refund" in SENT[-1][0])
    e3 = export([r for r in ROWS if r[0] != p1], "20:55")
    w = EV.on_export(con, e3)
    ok("the same again: quiet", w.startswith("quiet") and len(SENT) == 2)
    a6 = adj(slip(D, "opd", p6)[0], None, "discount", 10000, D, D + " 20:56:00", refund="cash", note="desk refund")
    con.commit()
    e4 = export([r for r in ROWS if r[0] != p1] + [(p6, FR, 0, 0)], "20:58")
    w = EV.on_export(con, e4)
    ok("a refund written after the all-clear is told once (%s)" % w.split(" ")[0], w.startswith("clean") and len(SENT) == 3
       and "aaj 5 refund" in SENT[-1][0])
    e5 = export([r for r in ROWS if r[0] != p1] + [(p6, FR, 0, 0)], "21:02")
    ok("and then quiet", EV.on_export(con, e5).startswith("quiet") and len(SENT) == 3)
    # a day with no refunds: the S999 words as they were
    D2 = "2026-12-22"
    os.environ["EVCHK_NOW"] = D2 + "T20:40:00"
    D_, D = D, D2
    q = nid()
    slip(D, "opd", q)
    con.commit()
    e6 = export([(q, FR, 0, 0)], "20:35")
    w = EV.on_export(con, e6)
    ok("a day with no refund: the all-clear as before", w.startswith("clean") and SENT[-1][0] == "✓ %s: Docterz aur parchi sab mile" % EV.dm(D))
    # the switch
    D3 = "2026-12-23"
    os.environ.update(EVCHK_NOW=D3 + "T20:40:00", EVCHK_REFUNDS="0")
    D = D3
    r1 = nid()
    s7, _ = slip(D, "opd", r1, state="cancelled")
    adj(s7, None, "cancel", 0, D, D + " 11:00:00", how="returned", refund="cash")
    con.commit()
    e7 = export([(r1, FR, 0, 0)], "20:35")
    c7 = EV.check(con, D)
    w = EV.on_export(con, e7)
    ok("EVCHK_REFUNDS=0: the S999 evening as it was", not c7.get("refunds") and w.startswith("clean") and "refund" not in SENT[-1][0])
    os.environ.pop("EVCHK_REFUNDS")
    # --- the reviews' cases, on 24-Dec
    D = "2026-12-24"
    os.environ.update(EVCHK_NOW=D + "T20:40:00", SLIP_NOW=D + "T12:00:00")
    q1, q2, q3, q4, q6 = nid(), nid(), nid(), nid(), nid()
    sA, _ = slip(D, "xp", q1, items=[("xray", X, 0)])               # q1: one X-ray refunded (through the desk's own write), one live
    slip(D, "xp", q1, items=[("xray", X, 0)])
    slip(D, "opd", q1)
    w_adj = None
    try:
        w_adj = SA.add_cancel(con, "shavez", sA, q1, "returned", note="desk refund", tender="cash")
        SA.own_ok(con, "shavez", w_adj)
    except Exception as ex:                               # noqa: BLE001
        print("   (the desk's own write: %s)" % str(ex)[:60])
    ok("the desk's own write path: an approved radd (the slip goes 'cancelled')", w_adj is not None and
       con.execute("SELECT state FROM slip WHERE id=?", (sA,)).fetchone()[0] == "cancelled")
    s2a, _ = slip(D, "xp", q2, items=[("xray", X, 0)], state="cancelled")   # q2: one refunded, the other with part back in cash
    b2 = adj(s2a, None, "cancel", 0, D, D + " 12:20:00", how="returned", refund="cash")
    s2b, i2b = slip(D, "xp", q2, items=[("xray", X, 20000)])
    adj(s2b, i2b[0], "discount", 20000, D, D + " 12:30:00", refund="cash", note="desk refund")
    s3a, _ = slip(D, "opd", q3, state="cancelled")                  # q3: two OPD visits, both refunded
    b3a = adj(s3a, None, "cancel", 0, D, D + " 13:00:00", how="returned", refund="cash")
    s3b, _ = slip(D, "opd", q3, state="cancelled")
    b3b = adj(s3b, None, "cancel", 0, D, D + " 13:05:00", how="returned", refund="cash")
    s4, _ = slip(D, "xp", q4, items=[("xray", X, 0)], state="cancelled")   # q4: an X-ray refunded, Docterz bills it as a procedure
    b4 = adj(s4, None, "cancel", 0, D, D + " 13:10:00", how="returned", refund="cash")
    sn = con.execute("INSERT INTO slip (series, slip_no, day, clinic_id, no_id_name, is_new, name_seen, state, note, paid_mode, logged_by, "
                     "logged_at, updated_by, updated_at) VALUES ('opd', 9990, ?, '', 'Walk <b>', 1, 'Walk <b>', 'cancelled', '', 'cash', 'walk', ?, 'walk', ?)",
                     (D, D + " 10:00:00", D + " 10:00:00")).lastrowid
    bn = adj(sn, None, "cancel", 0, D, D + " 13:20:00", how="returned", refund="cash")
    slip(D, "opd", q6)                                              # q6: a live OPD slip Docterz does not carry
    con.commit()
    R4 = [(q1, FR, 2 * X // 100, 0), (q2, 0, X // 100, 0), (q3, FR, 0, 0), (q4, 0, 0, X // 100)]
    n_tab = con.execute("SELECT COUNT(*) FROM sqlite_master").fetchone()[0]
    e8 = export(R4, "20:35")
    con.execute("DROP TABLE IF EXISTS evening_refund_ack")
    con.commit()
    n_tab = con.execute("SELECT COUNT(*) FROM sqlite_master").fetchone()[0]
    h8 = EV.panel_html(con)
    ok("the box reads with no table of its own and creates none", con.execute("SELECT COUNT(*) FROM sqlite_master").fetchone()[0] == n_tab)
    c8 = EV.check(con, D)
    r8 = {x["adj_id"]: x for x in c8["refunds"]}
    ok("M1: a refunded X-ray Docterz still bills beside a live one -> the job", r8.get(w_adj, {}).get("docterz") == "todo")
    ok("M1: that patient raises no money line of his own", not [x for x in c8["shapes"] if x["cid"] == q1])
    ok("M2: a part given back on the other slip does not make a job", r8.get(b2, {}).get("docterz") == "ok")
    ok("two OPD refunds, one Docterz row left: the first is the job, the second is not",
       r8.get(b3a, {}).get("docterz") == "todo" and r8.get(b3b, {}).get("docterz") == "ok")
    ok("an X-ray Docterz bills as a procedure is still billed", r8.get(b4, {}).get("docterz") == "todo")
    ok("a name-only slip: found by name, not a job", r8.get(bn, {}).get("docterz") == "noid")
    ok("the box: a name is escaped", "Walk &lt;b&gt;" in h8 and "Walk <b>" not in h8)
    w = EV.on_export(con, e8)
    ok("a job with a missing slip: the title says both", w.startswith("missing") and "parchi Docterz mein nahi" in SENT[-1][0]
       and " · 3 refund radd" in SENT[-1][0])
    n_sent = len(SENT)
    e9 = export(R4, "20:45")
    try:
        EV.answer(con, "reception", r8[w_adj]["key"], "raddone", items="e%d" % e8)
        ok("a tap drawn on an older export is refused", False)
    except EV.FreeError:
        ok("a tap drawn on an older export is refused", True)
    ok("the tap on the current export is taken", "dobara export" in EV.answer(con, "reception", r8[w_adj]["key"], "raddone", items="e%d" % e9))
    w = EV.on_export(con, e9)
    ok("Docterz still billing at the next export: told again", w.startswith("missing") and len(SENT) == n_sent + 1)
    _cr0 = EV._cr

    def _boom():
        raise ImportError("walk")
    EV._cr = _boom
    c9 = EV.check(con, D)
    EV._cr = _cr0
    ok("the register unreadable: the evening stands without the refunds", c9 is not None and c9["refunds"] == [] and len(c9["rows"]) == 1)
    os.environ.pop("SLIP_NOW")
except Exception as ex:                                   # noqa: BLE001
    import traceback
    traceback.print_exc()
    ok("the walk ran (%s: %s)" % (type(ex).__name__, str(ex)[:80]), False)

n = sum(1 for _n, v in res if v)
print("RESULT %s %d/%d" % (side, n, len(res)))
con.close()
os.remove(work)

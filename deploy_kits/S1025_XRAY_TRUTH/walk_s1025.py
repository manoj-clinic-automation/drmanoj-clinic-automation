#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1025.py -- S1025_XRAY_TRUTH's walk on a COPY of the database, with made-up IDs (9999xxxx) added to the copy only.
    python3 walk_s1025.py <dir: /root/finance's *.py with the kit's files in it> <finance.db copy> [--control] [--map DUTY_MAP.json]
                          [--seed <dir holding aaj_seed.py>] [--legs <freshness_legs.json>]
Nothing real is written: the dir and the database are copied to a temp folder first. --control: run on the FROM files (expect RED).
Prints counts only -- never a name, a phone number or a real clinic ID. The last line: "S1025 walk <passed>/<all>"."""
import datetime as dt
import io
import json
import os
import shutil
import sqlite3
import sys
import tempfile

A = sys.argv[1:]
SRC, DB0 = os.path.abspath(A[0]), os.path.abspath(A[1])
CONTROL = "--control" in A
MAP = os.path.abspath(A[A.index("--map") + 1]) if "--map" in A else ""
SEED = os.path.abspath(A[A.index("--seed") + 1]) if "--seed" in A else ""
LEGS = os.path.abspath(A[A.index("--legs") + 1]) if "--legs" in A else ""
os.environ["TZ"] = "Asia/Kolkata"
import time                                                 # noqa: E402
time.tzset()
T = tempfile.mkdtemp(prefix="w1025.")
CODE = os.path.join(T, "finance")
shutil.copytree(SRC, CODE, ignore=shutil.ignore_patterns("*.db", "__pycache__", "*.bak*", "*.gz", "*.log", "*.json"))
DB = os.path.join(T, "finance.db")
shutil.copy(DB0, DB)
NOW = "2026-11-30T12:00:00"
TODAY = NOW[:10]
LATER = "2026-12-01T13:00:00"                               # 25 hours on: a re-plan has had its 24 h


def pin(t):
    os.environ["RECORDS_NOW"] = t
    os.environ["SLIP_NOW"] = t
    os.environ["XN_NOW"] = t


pin(NOW)
os.environ["FINANCE_DB"] = DB
sys.path.insert(0, CODE)
P = F = 0
OUT, MEAS = [], []


def chk(name, ok, why=""):
    global P, F
    if ok:
        P += 1
        OUT.append("PASS  " + name)
    else:
        F += 1
        OUT.append("FAIL  " + name + (("  -- " + str(why)[:240]) if why else ""))


def meas(s):
    MEAS.append("MEASURE " + s)


def done():
    print("\n".join(MEAS))
    print("\n".join(OUT))
    print("S1025 walk %d/%d" % (P, P + F))
    shutil.rmtree(T, ignore_errors=True)
    sys.exit(0 if F == 0 else 1)


def _hook(_t, v, tb):
    import traceback
    last = traceback.extract_tb(tb)[-1] if tb else None
    chk("W99 the walk ran to its end", False, "%s at %s:%s" % (type(v).__name__, os.path.basename(last.filename) if last else "?",
                                                                 last.lineno if last else "?"))
    done()


sys.excepthook = _hook
import records as R                                         # noqa: E402
import check_screens as CS                                  # noqa: E402
import slip_log as SL                                       # noqa: E402
import clinic_lists as CL                                   # noqa: E402
import xray_noslip as XNS                                   # noqa: E402
import xray_photo_nudge as XN                               # noqa: E402
try:
    import xray_match as XM                                 # noqa: E402
except ImportError:
    XM = None
con = sqlite3.connect(DB)
con.row_factory = sqlite3.Row
R.ensure(con); R.xray_ensure(con); SL.ensure(con); SL.blood_ensure(con); SL.pend_ensure(con); SL.noid_ensure(con)
CS._rec()
R.drive_list = lambda fid: (None, "walk: no Drive")       # the filing run never reaches Drive here


def d(day, n):
    return (dt.date.fromisoformat(day) + dt.timedelta(days=n)).isoformat()


def gap(a, b):
    return (dt.date.fromisoformat(a) - dt.date.fromisoformat(b)).days


LIVE = R.setting(con, "xray_live_from") or R.XRAY_LIVE_FROM


def due_pdays(c, now_s):
    """{(day, cid): 'slip'|'docterz'} due by now_s since LIVE -- records.xray_items' own rule, written out again for the walk."""
    out = {}
    for s in c.execute("SELECT s.day, s.clinic_id, MIN(" + R.XRAY_DUE + ") AS due FROM slip s JOIN slip_item i ON i.slip_id=s.id "
                       "WHERE s.series='xp' AND s.state='ok' AND i.kind='xray' AND s.clinic_id<>'' AND s.day>=? AND s.day<=? "
                       "GROUP BY s.day, s.clinic_id", (LIVE, now_s[:10])):
        out[(s[0], s[1])] = "slip" if str(s[2] or "") <= now_s else None
    for r in c.execute("SELECT d.business_date, d.clinic_id, COALESCE(MIN(CASE WHEN lower(trim(d.shift)) IN ('morning','evening') "
                       "THEN lower(trim(d.shift)) END), (SELECT MIN(lower(trim(l.shift))) FROM clinic_day_line l WHERE "
                       "l.business_date = d.business_date AND l.clinic_id = d.clinic_id AND lower(trim(l.shift)) IN ('morning', 'evening'))) sh "
                       "FROM clinic_day_line d WHERE d.section='xray' AND d.clinic_id<>'' AND d.business_date>=? AND d.business_date<=? "
                       "GROUP BY d.business_date, d.clinic_id", (LIVE, now_s[:10])):
        k = (r[0], r[1])
        if k in out:
            continue
        due = "%s 15:00:00" % (r[0] if r[2] == "morning" else d(r[0], 1))
        if due <= now_s:
            out[k] = "docterz"
    return {k: v for k, v in out.items() if v}


def oracle(c, today, since=""):
    """The walk's own reading of the S1025 rule (written apart from xray_match): {(day, cid): [photo ids]}, {photo: (day, cid)}."""
    pd = set()
    for r in c.execute("SELECT DISTINCT s.day, s.clinic_id FROM slip s JOIN slip_item i ON i.slip_id=s.id WHERE s.series='xp' "
                       "AND s.state='ok' AND i.kind='xray' AND s.clinic_id<>'' AND s.day<=?", (today,)):
        pd.add((r[0], r[1]))
    for r in c.execute("SELECT DISTINCT business_date, clinic_id FROM clinic_day_line WHERE section='xray' AND clinic_id<>'' "
                       "AND business_date<=?", (today,)):
        pd.add((r[0], r[1]))
    pd = {k for k in pd if k[0] >= since}
    pairs = []
    for pid, cid, pday in c.execute("SELECT id, clinic_id, day FROM record_file WHERE kind='xray' AND state='ok'"):
        for (xd, xc) in pd:
            if xc == cid:
                try:
                    g = gap(pday, xd)
                except ValueError:
                    continue
                if -3 <= g <= 14:
                    pairs.append((abs(g), g < 0, xd, pid, cid))
    pairs.sort()
    filed, pday_of, dates = {}, {}, {}
    pdays = {pid: pday for pid, _c, pday in c.execute("SELECT id, clinic_id, day FROM record_file WHERE kind='xray' AND state='ok'")}
    for _a, _b, xd, pid, cid in pairs:
        if pid in pday_of:
            continue
        if (xd, cid) in filed and not (0 <= gap(pdays[pid], xd) <= 2 or pdays[pid] in dates[(xd, cid)]):
            continue                                     # a filed day takes a further photo only as one of its films
        pday_of[pid] = (xd, cid)
        filed.setdefault((xd, cid), []).append(pid)
        dates.setdefault((xd, cid), set()).add(pdays[pid])
    return filed, pday_of


def old_filed(c, day, cid):
    return c.execute("SELECT 1 FROM record_file WHERE kind='xray' AND state='ok' AND clinic_id=? AND day>=? AND day<=? LIMIT 1",
                     (cid, day, d(day, 2))).fetchone() is not None


# ---------------------------------------------------------------- proof (1): the real copy, before anything is added
due0 = due_pdays(con, NOW.replace("T", " "))
of, opd = oracle(con, TODAY)
old_p = {k for k in due0 if not old_filed(con, *k)}
new_p = {k for k in due0 if k not in of}
meas("due X-ray patient-days since %s: %d (slip %d / Docterz-only %d); photos %d" % (
    LIVE, len(due0), sum(1 for v in due0.values() if v == "slip"), sum(1 for v in due0.values() if v == "docterz"),
    con.execute("SELECT COUNT(*) FROM record_file WHERE kind='xray' AND state='ok'").fetchone()[0]))
meas("pending (no photo) old rule %d, new rule %d; flips pending->filed %d, filed->pending %d" % (
    len(old_p), len(new_p), len(old_p - new_p), len(new_p - old_p)))
fp = new_p - old_p
shared = sum(1 for k in fp if any(old_filed(con, k2[0], k2[1]) and k2 != k and k2[1] == k[1] for k2 in due0))
meas("filed->pending explained by 'one photo one day' (another X-ray day of the same ID took the photo): %d of %d" % (shared, len(fp)))
if XM is not None:
    m0 = XM.compute(con, NOW)
    chk("W01 xray_match = the walk's own reading of the rule on the real copy (filed days and each photo's day)",
        m0.filed == of and m0.photo_day == opd, "filed %d/%d photos %d/%d" % (len(m0.filed), len(of), len(m0.photo_day), len(opd)))
    since_live = {k for k in m0.src if k[0] >= LIVE}
    ofl, _x = oracle(con, TODAY, LIVE)
    meas("all-history match vs a match started at %s: post-live days judged differently %d" % (LIVE, sum(
        1 for k in since_live if (k in m0.filed) != (k in ofl))))
    pl = con.execute("SELECT COUNT(*) FROM xray_filing WHERE state='planned'").fetchone()[0]
    meas("xray_filing planned rows %d; issue days now %d, filing days %d" % (pl, len(m0.issue), len(m0.filing)))
    # proof (3): parked pictures already answered that the old rule still counted as 'on its way'
    ans = {r[0]: r[1] for r in con.execute("SELECT key, answer FROM record_check WHERE key LIKE 'xf:%' OR key LIKE 'pg:%'")}
    oldissue = set()
    for r in con.execute("SELECT src_id, clinic_id, day FROM xray_filing WHERE state='check' AND clinic_id<>''"):
        for k in due0:
            if k[1] == r[1] and k[0] <= r[2] <= d(k[0], 2):
                if ans.get("xf:" + r[0]) in ("not_xray", "no_docterz") or ("pg:" + r[0]) in ans:
                    oldissue.add(k)
    meas("due days the old rule held 'on its way' by an ANSWERED parked picture: %d; of them 'issue' now: %d" % (
        len(oldissue), sum(1 for k in oldissue if k in m0.issue)))
else:
    chk("W01 xray_match is there", False, "no xray_match.py")


def boom_compute(*_a, **_k):
    raise RuntimeError("walk")


def cards_now():
    """(nox cards {(cid, day, fid)}, desk card A history {key}) -- the card A history is every day from the first filing day."""
    nox = {(i["cid"], i["day"], i["fid"]) for i in CS.nox_items(con)}
    d0 = min([r[0] for r in con.execute("SELECT day FROM xray_filing WHERE day GLOB '20[0-9][0-9]-[0-9][0-9]-[0-9][0-9]'")] or [TODAY])
    ca, dd = set(), dt.date.fromisoformat(d0)
    while dd <= dt.date.fromisoformat(TODAY):
        ca |= {c["key"] for c in XNS.photo_cards(con, dd.isoformat())}
        dd += dt.timedelta(days=1)
    return nox, ca


if XM is not None:
    n_new, c_new = cards_now()
    _real = XM.compute
    XM.compute = boom_compute                             # the readers' own fall-back = the FROM rule (the match unread)
    try:
        n_old, c_old = cards_now()
    finally:
        XM.compute = _real
    m1 = XM.compute(con, NOW)
    film = []
    for cid, day, fid in sorted(n_old - n_new):
        k = m1.photo_day.get(fid)
        sib = [p for p in (m1.filed.get(k) or []) if p != fid]
        film.append(any(con.execute("SELECT day FROM record_file WHERE id=?", (p,)).fetchone()[0] == day for p in sib))
    meas("follow-ups: desk card A history (every day) FROM %d / now %d; 'X-ray hua, parchi nahi' FROM %d / now %d (gone: %d, each a "
         "same-day film of a filed X-ray day: %d)" % (len(c_old), len(c_new), len(n_old), len(n_new), len(n_old - n_new), sum(film)))
    chk("W38 a follow-up X-ray is never swallowed: the desk's card A history is the FROM one (%d/%d)" % (len(c_new), len(c_old)),
        c_new == c_old, "%d vs %d" % (len(c_new), len(c_old)))
    chk("W39 'X-ray hua, parchi nahi' as FROM except plainly same-day films (%d of %d)" % (sum(film), len(n_old - n_new)),
        n_new <= n_old and all(film))

# ---------------------------------------------------------------- made-up patients (9999xxxx) on the copy
_no = [990000]


def slip(cid, day, at="10:00:00"):
    _no[0] += 1
    c = con.execute("INSERT INTO slip(series, slip_no, day, clinic_id, state, logged_by, logged_at) VALUES ('xp',?,?,?,'ok','walk',?)",
                    (_no[0], day, cid, day + " " + at))
    con.execute("INSERT INTO slip_item(slip_id, kind, name, price_p) VALUES (?,'xray','walk X-ray',30000)", (c.lastrowid,))


_ref = [0]


def photo(cid, day, ref=""):
    _ref[0] += 1
    c = con.execute("INSERT INTO record_file(clinic_id, kind, day, drive_id, file_name, source, source_ref, added_by, added_at) "
                    "VALUES (?,'xray',?,'walkdrive','walk.jpg',?,?,'walk','2026-11-30 01:00:00')",
                    (cid, day, "xray_inbox" if ref else "walk", ref or "walkref%d" % _ref[0]))
    return c.lastrowid


def dz(cid, day, shift="morning", sec="xray"):
    sn = con.execute("SELECT COALESCE(MAX(sn),0)+1 FROM clinic_day_line WHERE business_date=? AND section=?", (day, sec)).fetchone()[0]
    con.execute("INSERT INTO clinic_day_line(business_date, section, sn, clinic_id, amount_p, shift) VALUES (?,?,?,?,30000,?)",
                (day, sec, sn, cid, shift))


def filing(sid, cid, day, state, action="file", planned_at="2026-11-27 10:00:00", name="walk-name.jpg", file_id=None):
    con.execute("INSERT INTO xray_filing(src_id, orig_name, file_time, action, clinic_id, day, new_name, state, verdict, planned_at, file_id) "
                "VALUES (?,?,?,?,?,?,?,?,?,?,?)", (sid, "walk %s.jpg" % sid[-4:], day + " 11:00:00", action, cid, day, name, state,
                                                   "walk", planned_at, file_id))


def answer(key, ans, note=""):
    con.execute("INSERT OR REPLACE INTO record_check(key, kind, clinic_id, answer, note, answered_by, answered_at) VALUES "
                "(?,?,?,?,?,?,?)", (key, "xray_file", "", ans, note, "walk", "2026-11-29 10:00:00"))


ID = lambda n: "9999%04d" % n                               # noqa: E731
K = {}
slip(ID(1), "2026-11-10"); photo(ID(1), "2026-11-15"); K["late+5"] = ("2026-11-10", ID(1), "filed")
slip(ID(2), "2026-11-12"); photo(ID(2), "2026-11-11"); K["early-1"] = ("2026-11-12", ID(2), "filed")
slip(ID(3), "2026-11-14"); slip(ID(3), "2026-11-15"); photo(ID(3), "2026-11-15")
K["shared-a"] = ("2026-11-15", ID(3), "filed"); K["shared-b"] = ("2026-11-14", ID(3), "open")
slip(ID(4), "2026-11-05"); photo(ID(4), "2026-11-25"); K["+20"] = ("2026-11-05", ID(4), "open")
slip(ID(5), "2026-11-05"); photo(ID(5), "2026-11-19"); K["+14"] = ("2026-11-05", ID(5), "filed")
slip(ID(6), "2026-11-12"); photo(ID(6), "2026-11-09"); K["-3"] = ("2026-11-12", ID(6), "filed")
slip(ID(7), "2026-11-12"); photo(ID(7), "2026-11-08"); K["-4"] = ("2026-11-12", ID(7), "open")
slip(ID(8), "2026-11-16"); h1 = photo(ID(8), "2026-11-16"); h2 = photo(ID(8), "2026-11-16"); K["films"] = ("2026-11-16", ID(8), "filed")
slip(ID(9), "2026-11-28"); K["fault"] = ("2026-11-28", ID(9), "open")          # due 28-Nov 15:00, no photo, no answer
# K2 a: a planned filing from 27-Nov (re-planned, then stuck)
slip(ID(11), "2026-11-20"); filing("walkstuck0000011", ID(11), "2026-11-20", "planned"); K["stuck"] = ("2026-11-20", ID(11), "filing")
slip(ID(31), "2026-11-20"); fr = photo(ID(31), "2026-11-20", "walkfiled0000031")
filing("walkfiled0000031", ID(31), "2026-11-20", "planned")                    # its record is already filed: never re-planned
# K2 b: parked pictures
slip(ID(12), "2026-11-18"); filing("walkparkd0000012", ID(12), "2026-11-18", "check", "check"); answer("xf:walkparkd0000012", "no_docterz")
K["ans-nodz"] = ("2026-11-18", ID(12), "open")
slip(ID(13), "2026-11-18"); filing("walkparkd0000013", ID(13), "2026-11-18", "check", "check"); K["parked"] = ("2026-11-18", ID(13), "issue")
slip(ID(14), "2026-11-18"); filing("walkparkd0000014", ID(14), "2026-11-18", "check", "check"); answer("pg:walkparkd0000014", "staff")
K["ans-pg"] = ("2026-11-18", ID(14), "open")
slip(ID(16), "2026-11-18"); filing("walkparkd0000015", "", "2026-11-18", "check", "check"); answer("xf:walkparkd0000015", "id_fixed", ID(16))
K["id-given"] = ("2026-11-18", ID(16), "filing")
# no-slip list (nox) and the desk's card A
slip(ID(21), "2026-11-10"); photo(ID(21), "2026-11-20")                         # +10: his X-ray's photo, not a no-slip X-ray
photo(ID(22), "2026-11-20")                                                     # no X-ray day at all: a no-slip card
slip(ID(23), "2026-11-25"); filing("walkdesk00000023", ID(23), TODAY, "done", file_id=photo(ID(23), TODAY, "walkdesk00000023"))
dz(ID(24), "2026-11-25"); filing("walkdesk00000024", ID(24), TODAY, "done", file_id=photo(ID(24), TODAY, "walkdesk00000024"))
slip(ID(25), "2026-11-20"); filing("walkdesk00000025", ID(25), TODAY, "planned", planned_at=TODAY + " 11:00:00")
# the nudge's 7 days
slip(ID(41), "2026-11-24"); photo(ID(41), "2026-11-29")                         # +5: filed now, pending before
slip(ID(42), "2026-11-25")                                                      # nothing: pending in both
slip(ID(43), "2026-11-26"); slip(ID(43), "2026-11-27"); photo(ID(43), "2026-11-27")   # one photo, two days: the 26th stays open
# MUST 1: follow-up X-rays -- a filed day never swallows a photo 9 days on; its other film on the same date is still its own
slip(ID(71), "2026-11-01"); photo(ID(71), "2026-11-01"); photo(ID(71), "2026-11-10"); dz(ID(71), "2026-11-10", sec="consult")
slip(ID(72), "2026-11-21"); photo(ID(72), "2026-11-21"); filing("walkdesk00000072", ID(72), TODAY, "done", file_id=photo(ID(72), TODAY, "walkdesk00000072"))
slip(ID(73), "2026-11-21"); photo(ID(73), "2026-11-24"); photo(ID(73), "2026-11-24")
K["followup-base"] = ("2026-11-01", ID(71), "filed")
# SHOULD 6: a planned filing answered "not an X-ray" is not on its way and is never re-planned
slip(ID(81), "2026-11-20"); filing("walkplgone000081", ID(81), "2026-11-20", "planned"); answer("xf:walkplgone000081", "not_xray")
K["planned-gone"] = ("2026-11-20", ID(81), "open")
# K4 carry: a blood report 13 days after the order
con.execute("INSERT INTO blood_order(day, clinic_id, state, logged_by, logged_at) VALUES ('2026-11-16',?,'ok','walk','2026-11-16 10:00:00')", (ID(51),))
con.execute("INSERT INTO lab_report(msg_id, clinic_id, received_at) VALUES ('walkmail51',?, '2026-11-29 10:00:00')", (ID(51),))
con.commit()
FIX = {k: v for k, v in K.items()}

# ---------------------------------------------------------------- W02 the rule through every reader (fixtures)
if XM is not None:
    m = XM.compute(con, NOW)
    bad = [n for n, (day, cid, st) in FIX.items() if m.state(day, cid) != st]
    chk("W02 xray_match on the made-up days (+5, -1, +14, -3 filed; +20, -4 not; one photo one day; films; stuck; parked)", not bad, bad)
    chk("W03 two films of one day: both photos serve it, the first is its link", m.filed.get(K["films"][:2]) == [h1, h2], m.filed.get(K["films"][:2]))
else:
    m = None
xi = R.xray_items(con)
miss = {(i["day"], i["clinic_id"]) for i in xi if i["kind"] == "xray_missing"}
exp_missing = {n for n, (day, cid, st) in FIX.items() if st == "open"}
got_missing = {n for n, (day, cid, st) in FIX.items() if (day, cid) in miss}
chk("W04 Check karein (records.xray_items): an X-ray with no file exactly where the rule finds none", got_missing == exp_missing,
    "extra %s missing %s" % (sorted(got_missing - exp_missing), sorted(exp_missing - got_missing)))
strip = CS.day_strip(con, 40)
sst = {(s["day"], r["cid"]): r["st"] for s in strip for r in s["x"]["rows"]}
want = {"filed": "filed", "filing": "filing", "issue": "issue", "open": "pending"}
bad = [n for n, (day, cid, st) in FIX.items() if sst.get((day, cid)) != want[st]]
chk("W05 the date strip (check_screens.day_strip) says the same of every made-up day", not bad, [(n, sst.get(FIX[n][:2])) for n in bad])
xp = {(o["day"], o["clinic_id"]): o["st"] for o in SL.xray_pending(con)}
bad = [n for n, (day, cid, st) in FIX.items() if (st == "filed") != ((day, cid) not in xp) or
       (st in ("filing", "issue")) != (xp.get((day, cid)) == "mailed")]
chk("W06 Report baaki (slip_log.xray_pending): filed ones gone, on-its-way ones 'mailed', the rest pending", not bad, bad)
pm = CL.photo_map(con, "2026-11-01", TODAY, dt.date.fromisoformat(TODAY)) or {}
chk("W07 the X-ray list's photo link (clinic_lists.photo_map) is the photo the rule gave that day",
    (pm.get(K["films"][:2]) or [0, 0])[1] == h1 and (pm.get(K["late+5"][:2]) or ["", 0])[0] == "filed"
    and (pm.get(K["shared-b"][:2]) or [""])[0] != "filed", [pm.get(K["films"][:2]), pm.get(K["shared-b"][:2])])

# ---------------------------------------------------------------- W08 the no-slip list and the desk's card A
nx = {(i["cid"], i["day"]) for i in CS.nox_items(con)}
chk("W08 'X-ray hua, parchi nahi': a photo the rule gives to his X-ray day (+10) is no card; one with no X-ray day is",
    (ID(21), "2026-11-20") not in nx and (ID(22), "2026-11-20") in nx, [(ID(21), "2026-11-20") in nx, (ID(22), "2026-11-20") in nx])
ca = {(c["cid"]) for c in XNS.photo_cards(con, TODAY)}
chk("W09b a photo 9 days after his filed X-ray day: a card on the desk and on 'X-ray hua, parchi nahi'; two films on one date: no card",
    ID(72) in ca and (ID(71), "2026-11-10") in nx and not any(c == ID(73) for c, _d in nx), [ID(72) in ca, (ID(71), "2026-11-10") in nx])
chk("W09 the desk's card A: today's photo of his X-ray slip 5 days back is no card (filed or still on its way); a Docterz-only "
    "X-ray day keeps its card", ID(23) not in ca and ID(25) not in ca and ID(24) in ca, [ID(23) in ca, ID(25) in ca, ID(24) in ca])

# ---------------------------------------------------------------- W10 the nudge (3 pm / 6 pm)
t_, o_, _tot = XN.counts(con, TODAY, NOW.replace("T", " "))
since7 = d(TODAY, -XN.LOOKBACK_DAYS)
if m is not None:
    nd = {r[0] for r in con.execute("SELECT key FROM pend_mark WHERE act='not_done' UNION SELECT key FROM record_check WHERE answer='not_done'")}
    exp = sum(1 for k, v in due_pdays(con, NOW.replace("T", " ")).items() if v == "slip" and k[0] >= since7
              and m.state(*k) in ("open", "issue") and ("xm:%s:%s" % k) not in nd)
else:
    exp = -1
chk("W10 the 3 pm / 6 pm nudge counts what the rule leaves (%d)" % exp, t_ + o_ == exp and getattr(XN, "RULE", ["?"])[0] == "S1025",
    "nudge %d" % (t_ + o_))

# ---------------------------------------------------------------- W11 every reader agrees on the real copy (and the made-up days)
if m is not None:
    duek = due_pdays(con, NOW.replace("T", " "))
    big = gap(TODAY, LIVE) + 1
    strip2 = CS.day_strip(con, big)
    s2 = {(s["day"], r["cid"]): r["st"] for s in strip2 for r in s["x"]["rows"]}
    dis = [k for k in duek if k in s2 and m.state(*k) != "open" and s2[k] != m.state(*k)]
    dis += [k for k in duek if k in s2 and m.state(*k) == "open" and s2[k] not in ("pending", "notdue", "notdone")]
    chk("W11 the date strip = the rule on every due X-ray day since %s (%d days)" % (LIVE, len(duek)), not dis, len(dis))
    answers = R._answers(con)
    xi2 = {(i["day"], i["clinic_id"]) for i in R.xray_items(con) if i["kind"] == "xray_missing"}
    expx = {k for k in duek if m.state(*k) == "open" and R._open_by_answer("xm:%s:%s" % k, answers)[0]}
    chk("W12 Check karein's 'X-ray, no file' = the rule's open days not answered (%d)" % len(expx), xi2 == expx,
        "extra %d missing %d" % (len(xi2 - expx), len(expx - xi2)))
    marks = {r[0] for r in con.execute("SELECT key FROM pend_mark WHERE kind='xray' AND act='not_done'")}
    xpend = {(o["day"], o["clinic_id"]): o["st"] for o in SL.xray_pending(con)}
    expp = {k for k, v in duek.items() if v == "slip" and k[0] >= SL.PEND_XRAY_FROM and m.state(*k) != "filed" and ("xm:%s:%s" % k) not in marks}
    chk("W13 Report baaki's X-ray list = the rule's not-filed slip days (%d)" % len(expp), set(xpend) == expp,
        "extra %d missing %d" % (len(set(xpend) - expp), len(expp - set(xpend))))
    chk("W14 ... and its 'mailed' ones include every day on its way", all(xpend.get(k) == "mailed" for k in expp if m.state(*k) in ("filing", "issue")))
    old_lb = XN.LOOKBACK_DAYS
    XN.LOOKBACK_DAYS = big - 1                           # from LIVE itself
    tb, ob, _x = XN.counts(con, TODAY, NOW.replace("T", " "))
    XN.LOOKBACK_DAYS = old_lb
    expn = sum(1 for k, v in duek.items() if v == "slip" and m.state(*k) in ("open", "issue") and ("xm:%s:%s" % k) not in nd)
    chk("W15 the nudge over the whole time = the rule (%d)" % expn, tb + ob == expn, "nudge %d" % (tb + ob))
    pm2 = CL.photo_map(con, LIVE, TODAY, dt.date.fromisoformat(TODAY)) or {}
    bad = [k for k, v in pm2.items() if v[0] != s2.get(k, v[0]) or (v[0] == "filed" and v[1] != m.photo_for(*k))]
    chk("W16 the X-ray list's photo states and links = the date strip and the rule (%d days)" % len(pm2), pm2 and not bad, len(bad))
    meas("readers on the copy (+ made-up days): due X-ray days %d; open %d; Check karein %d; Report baaki %d; nudge (all time) %d" % (
        len(duek), sum(1 for k in duek if m.state(*k) == "open"), len(xi2), len(xpend), tb + ob))
else:
    chk("W11-16 the readers agree", False, "no xray_match")

# ---------------------------------------------------------------- W17 forced fault in xray_items (K2 c)
real_xi = R.xray_items


def boom(c):
    raise RuntimeError("walk")


err = io.StringIO()
old_err, sys.stderr = sys.stderr, err
R.xray_items = boom
try:
    ck = R.check_items(con)
    ce = [i for i in ck if i.get("kind") == "check_error"]
    html = R._old_item_html(ce[0]) if ce else ""
    st5 = {(s["day"], r["cid"]): r["st"] for s in CS.day_strip(con, 7) for r in s["x"]["rows"]}
    bar_others = [i for i in R._floor_items(con, {"user": "reception", "roles": ["maker"]}, R.check_items(con)) if i.get("kind") != "xray_file"]
finally:
    R.xray_items = real_xi
    sys.stderr = old_err
LOG = err.getvalue()
chk("W17 the X-ray list fails: a red item 'X-ray list nahi ban payi' and a log line (the error's kind and place, never its words)",
    ce and "nahi ban payi" in ce[0]["hi"] and "b42318" in html and "S1025 records" in LOG and "RuntimeError at" in LOG
    and ": walk\n" not in LOG and "('walk'" not in LOG, [len(ce), "b42318" in html, LOG[-90:]])
chk("W18 ... and the date strip reads a due unfiled X-ray 'pending', never 'notdue'", st5.get(K["fault"][:2]) == "pending", st5.get(K["fault"][:2]))
chk("W18b ... and the red bar on every staff page counts it (S1022's 'others', reception's login)", any(i.get("kind") == "check_error" for i in bar_others))
if XM is not None:
    _real = XM.compute
    XM.compute = boom_compute
    err2 = io.StringIO()
    old_err, sys.stderr = sys.stderr, err2
    res = {}
    try:
        for nm_, fn in (("check_items", lambda: [i for i in R.check_items(con) if i.get("kind") == "check_error"]),
                        ("strip", lambda: {(s_["day"], r["cid"]): r["st"] for s_ in CS.day_strip(con, 7) for r in s_["x"]["rows"]}),
                        ("no_photo", lambda: CS._no_photo(con, K["fault"][0], R._answers(con))),
                        ("pairs", lambda: CS._pairs(con, {})), ("queue", lambda: CS.xray_queue(con)),
                        ("nox", lambda: CS.nox_items(con)), ("pending", lambda: SL.xray_pending(con)),
                        ("photo_map", lambda: CL.photo_map(con, "2026-11-01", TODAY, dt.date.fromisoformat(TODAY))),
                        ("cardA", lambda: XNS.photo_cards(con, TODAY)), ("nudge", lambda: XN.counts(con, TODAY, NOW.replace("T", " ")))):
            try:
                res[nm_] = fn()
            except Exception as ex:                      # noqa: BLE001
                res[nm_] = ex
    finally:
        XM.compute = _real
        sys.stderr = old_err
    raised = [k for k, v in res.items() if isinstance(v, Exception)]
    chk("W40 the match itself fails: no screen breaks (strip, pairs, owner's queue, lists, desk, nudge) %s" % raised, not raised, raised)
    chk("W41 ... the red item, the strip reads the due day 'pending', _no_photo names nobody, the nudge says rule S834, a log line",
        not raised and res["check_items"] and res["strip"].get(K["fault"][:2]) == "pending" and res["no_photo"] == [] and
        XN.RULE[0] == "S834" and res["photo_map"] is None and "day_strip without the match" in err2.getvalue()
        and res["strip"].get(("2026-11-27", ID(43))) == "filed" and "card A without the match" in err2.getvalue(),
        [res.get("strip", {}).get(K["fault"][:2]) if not raised else raised, XN.RULE[0]])
    XN.counts(con, TODAY, NOW.replace("T", " "))

# ---------------------------------------------------------------- W19 nothing stuck inside (K2 a)
cut0 = (dt.datetime.fromisoformat(NOW) - dt.timedelta(hours=24)).strftime("%Y-%m-%d %H:%M:%S")
real_old = [r[0] for r in con.execute(
    "SELECT x.src_id FROM xray_filing x WHERE x.state='planned' AND x.action='file' AND x.src_id NOT LIKE 'walk%' AND x.clinic_id<>'' "
    "AND x.planned_at<>'' AND x.planned_at<? AND x.day GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]' AND NOT EXISTS (SELECT 1 FROM "
    "record_file f WHERE f.kind='xray' AND f.state='ok' AND f.source='xray_inbox' AND f.source_ref=x.src_id)", (cut0,))]
items, notes = R.xray_actions(con)
ids = {i.get("id") for i in items}
rp = {r[0]: r[1] for r in con.execute("SELECT src_id, replanned_at FROM xray_replan")} if \
    con.execute("SELECT 1 FROM sqlite_master WHERE name='xray_replan'").fetchone() else {}
real_planned = real_old                                     # the real filings planned more than 24 h before the pinned clock
chk("W19 a filing planned 3 days ago is re-planned once: the mailbox is given it again, planned_at now, the verdict marked",
    "walkstuck0000011" in ids and rp.get("walkstuck0000011") == NOW.replace("T", " ") and
    con.execute("SELECT planned_at, verdict FROM xray_filing WHERE src_id='walkstuck0000011'").fetchone()[1].endswith("S1025 re-plan"),
    [sorted(i for i in ids if str(i).startswith("walk")), notes])
chk("W20 ... a picture whose record is already filed, or answered 'not an X-ray', is never given again; the real planned rows are "
    "re-planned too (%d)" % len(real_planned),
    "walkfiled0000031" not in ids and "walkplgone000081" not in ids and "walkplgone000081" not in rp and all(x in rp for x in real_planned), [x in rp for x in real_planned])
items2, _n2 = R.xray_actions(con)
rp2 = {r[0]: r[1] for r in con.execute("SELECT src_id, replanned_at FROM xray_replan")} if rp else {}
chk("W21 ... ONCE: the next run gives nothing again and changes no re-plan", not ({i.get("id") for i in items2} & set(rp)) and rp2 == rp)
ck_now = R.check_items(con)
chk("W22 inside the 24 h after the re-plan it is still on its way (no stuck item, no 'no file' item)",
    not [i for i in ck_now if i["kind"] == "xray_stuck"] and (K["stuck"][0], K["stuck"][1]) not in
    {(i["day"], i["clinic_id"]) for i in ck_now if i["kind"] == "xray_missing"})
pin(LATER)
ck_l = R.check_items(con)
stk = [i for i in ck_l if i["kind"] == "xray_stuck"]
real_stk = [i for i in stk if not i["key"].startswith("xs:walk")]
mis_l = {(i["day"], i["clinic_id"]) for i in ck_l if i["kind"] == "xray_missing"}
chk("W23 24 h after the re-plan: STUCK -- a red 'Filing ruki hui hai' item, and the X-ray day shows as missing again",
    any(i["key"] == "xs:walkstuck0000011" and "Filing ruki hui hai" in i["hi"] for i in stk) and K["stuck"][:2] in mis_l, [len(stk), K["stuck"][:2] in mis_l])
chk("W24 the real planned filings (%d on this copy) surface as stuck too (pinned clock 01-Dec 13:00)" % len(real_planned),
    sorted(i["key"][3:] for i in real_stk) == sorted(real_planned),
    "%d stuck of %d planned" % (len(real_stk), len(real_planned)))
meas("stuck after the re-plan + 25 h: real %d, made-up %d" % (len(real_stk), len(stk) - len(real_stk)))
U_REC, U_SHV, U_DOC = {"user": "reception", "roles": ["maker"]}, {"user": "shavez", "roles": ["maker"]}, {"user": "manoj", "roles": ["checker"]}
fr_rec = [i for i in R._floor_items(con, U_REC, ck_l) if i["kind"] == "xray_stuck"]
fr_shv = [i for i in R._floor_items(con, U_SHV, ck_l) if i["kind"] == "xray_stuck"]
fr_doc = [i for i in R._floor_items(con, U_DOC, ck_l) if i["kind"] == "xray_stuck"]
chk("W25 the stuck item goes to the owner and Shavez, not to reception", not fr_rec and len(fr_shv) == len(stk) == len(fr_doc) and stk,
    [len(fr_rec), len(fr_shv), len(fr_doc)])
chk("W26 it is drawn red on Check karein", stk and "b42318" in R._old_item_html(stk[0]))
items3, _n3 = R.xray_actions(con)
rp3 = {r[0]: r[1] for r in con.execute("SELECT src_id, replanned_at FROM xray_replan")} if rp else {}
chk("W26b the next filing run 25 h on does not re-plan it a second time: it stays stuck",
    "walkstuck0000011" not in {i.get("id") for i in items3} and all(rp3.get(k) == v for k, v in rp.items()) and
    any(i["key"] == "xs:walkstuck0000011" for i in R.check_items(con)))
from flask import Flask                                     # noqa: E402
rapp = Flask("w1025r")
RUSER = {"u": U_SHV}
R.init(rapp, lambda: con, lambda *a, **k: (RUSER["u"], None), None)
rc_ = rapp.test_client()
ans_ok = "seen" in {c for c, _l in R.ANS.get("xray_stuck", [])}
r_s = rc_.post(R.CP + "/answer", data={"key": "xs:walkstuck0000011", "a": "seen"})
seen_row = con.execute("SELECT answer, answered_by FROM record_check WHERE key='xs:walkstuck0000011'").fetchone()
ck_s = R.check_items(con)
shv_after = [i for i in R._floor_items(con, U_SHV, ck_s) if i["key"] == "xs:walkstuck0000011"]
doc_after = [i for i in R._floor_items(con, U_DOC, ck_s) if i["key"] == "xs:walkstuck0000011"]
line_after = R.check_line(con)[1]
chk("W26c Shavez answers 'Dekh liya': off his list and his red bar; the owner keeps it (his Check karein and console line)",
    ans_ok and seen_row is not None and seen_row[0] == "seen" and not shv_after and doc_after and "b42318" in R._old_item_html(doc_after[0])
    and line_after >= 1, [ans_ok, seen_row is not None, len(shv_after), len(doc_after), r_s.status_code])
RUSER["u"] = U_DOC
r_o = rc_.post(R.CP + "/answer", data={"key": "xs:walkstuck0000011", "a": "seen"})
doc2 = [i for i in R._floor_items(con, U_DOC, R.check_items(con)) if i["key"] == "xs:walkstuck0000011"]
con.execute("UPDATE xray_filing SET state='done' WHERE src_id='walkstuck0000011'")
con.commit()
gone_all = not [i for i in R.check_items(con) if i["key"] == "xs:walkstuck0000011"]
con.execute("UPDATE xray_filing SET state='planned' WHERE src_id='walkstuck0000011'")
con.commit()
R._require = None
chk("W26d the owner has the same answer and keeps the item; it leaves when the row leaves 'planned'", r_o.status_code in (302, 303) and doc2 and gone_all,
    [r_o.status_code, len(doc2), gone_all])
rp_keep = con.execute("SELECT replanned_at FROM xray_replan WHERE src_id='walkstuck0000011'").fetchone()[0]
pa_keep = con.execute("SELECT planned_at FROM xray_filing WHERE src_id='walkstuck0000011'").fetchone()[0]
con.execute("UPDATE xray_replan SET replanned_at='2026-12-01 13:30:00' WHERE src_id='walkstuck0000011'")
con.execute("UPDATE xray_filing SET planned_at='2026-12-01 13:30:00' WHERE src_id='walkstuck0000011'")
con.commit()
pin("2026-12-02T14:00:00")
shv_new = [i for i in R._floor_items(con, U_SHV, R.check_items(con)) if i["key"] == "xs:walkstuck0000011"]
pin(LATER)
con.execute("UPDATE xray_replan SET replanned_at=? WHERE src_id='walkstuck0000011'", (rp_keep,))
con.execute("UPDATE xray_filing SET planned_at=? WHERE src_id='walkstuck0000011'", (pa_keep,))
con.commit()
chk("W26e a 'Dekh liya' older than the row's latest re-plan no longer counts: stuck again, it is back on Shavez's list", len(shv_new) == 1,
    len(shv_new))
pin(NOW)

# ---------------------------------------------------------------- W27 the Aaj ka kaam lines (DUTY_MAP) on the copy
if MAP:
    mp = json.load(open(MAP, encoding="utf-8"))
    D = {x["id"]: x["due_sql"] for x in mp["duties"] if x["id"] in ("alisha.xray_photo", "alisha.check_blood", "sukhveer.blood_mail")}

    def at(sql, now_s):
        return sql.replace("'now','localtime'", "'%s'" % now_s)

    def one(c, sql):
        r = c.execute(sql).fetchone()
        return int(r[0] or 0), (str(r[1])[:10] if r[1] else None)
    nows = NOW.replace("T", " ")
    try:
        rc = sqlite3.connect(DB, isolation_level=None)
        XM.refresh(rc, nows)
        rc.close()
        m = XM.compute(con, nows)
        due7 = {k for k, v in due_pdays(con, nows).items() if v == "slip" and k[0] >= d(TODAY, -7)}
        e = [k for k in due7 if m.state(*k) not in ("filed", "filing") and ("xm:%s:%s" % k) not in nd]
        got = one(con, at(D["alisha.xray_photo"], nows))
        chk("W27 alisha.xray_photo with a fresh xray_day_state = the rule (%d)" % len(e), got == (len(e), min(k[0] for k in e) if e else None), got)
        con.execute("UPDATE xray_day_state SET at='2026-11-30 11:00:00'")
        con.commit()
        e2 = [k for k in due7 if not (m.state(*k) == "filed" or old_filed(con, *k)) and ("xm:%s:%s" % k) not in nd]
        got2 = one(con, at(D["alisha.xray_photo"], nows))
        chk("W28 ... with a stale table: its filed days, and the old two-day rule as well (%d, fresh %d)" % (len(e2), len(e)),
            got2[0] == len(e2) and ("2026-11-26", ID(43)) in e and ("2026-11-26", ID(43)) not in e2, got2)
        con.execute("UPDATE xray_day_state SET at=?", (nows,))
        con.commit()
    except Exception as ex:                              # noqa: BLE001
        chk("W27 alisha.xray_photo reads xray_day_state", False, type(ex).__name__)
    # the blood lines against the screens at many clock times
    badb, badm, nb_, nm_ = [], [], [0], [0]
    for day in [d("2026-11-01", k) for k in range(0, 30)]:
        for hh in ("10:30:00", "19:30:00"):
            t = day + " " + hh
            pin(t.replace(" ", "T"))
            its = [i for i in R._floor_items(con, {"user": "alisha", "roles": ["maker"]}, R.check_items(con)) if i["kind"] == "blood"]
            want_b = (len(its), min(i["day"] for i in its) if its else None)
            nb_.append(len(its))
            if one(con, at(D["alisha.check_blood"], t)) != want_b:
                badb.append(t)
            pend = [o for o in SL.blood_pending(con)[0] if o["st"] != "later" and o["day"] < day]
            want_m = (len(pend), min(o["day"] for o in pend) if pend else None)
            nm_.append(len(pend))
            if one(con, at(D["sukhveer.blood_mail"], t)) != want_m:
                badm.append(t)
    pin(NOW)
    meas("blood lines: Check karein (reception) up to %d, Report baaki up to %d over the 60 clock times" % (max(nb_), max(nm_)))
    chk("W29 alisha.check_blood = Check karein's blood items for reception at 60 clock times (1-30 Nov)", not badb, badb[:3])
    chk("W30 sukhveer.blood_mail = Report baaki's blood list (before today, not put off) at 60 clock times", not badm, badm[:3])
    if SEED:
        import importlib.util as _ilu                     # noqa: E402 -- read from its own path: sys.path is left alone
        _sp = _ilu.spec_from_file_location("aaj_seed_s1025walk", os.path.join(SEED, "aaj_seed.py"))
        SEEDM = _ilu.module_from_spec(_sp)
        _sp.loader.exec_module(SEEDM)
        allsql = {x["id"]: x["due_sql"] for x in mp["duties"]}
        fit = all(allsql.get(k, "").count(v[0]) == 1 for k, v in SEEDM.REWRITE.items())
        okrun = True
        for k, v in SEEDM.REWRITE.items():
            try:
                con.execute(allsql[k].replace(v[0], v[1].replace("{floor}", "2026-10-01"))).fetchone()
            except Exception:                            # noqa: BLE001
                okrun = False
        allok = True
        for k, sql in allsql.items():
            if k in D:
                try:
                    con.execute(sql).fetchone()
                except Exception:                        # noqa: BLE001
                    allok = False
        chk("W31 aaj_seed.REWRITE's pieces fit the new map exactly once, the floored SQL runs, the three lines run (F-1024)", fit and okrun and allok)
    chk("W32 the map is v27 (S1025_XRAY_TRUTH)", mp.get("version") == 27 and mp.get("kit") == "S1025_XRAY_TRUTH")

# ---------------------------------------------------------------- W33 K4 carry: the date strip's blood state over 14 days
bs = {(s["day"], r["cid"]): r["st"] for s in CS.day_strip(con, 20) for r in s["b"]["rows"]}
chk("W33 the date strip: a lab report 13 days after the blood test is 'in' (S1023's 14 days)", bs.get(("2026-11-16", ID(51))) == "in",
    bs.get(("2026-11-16", ID(51))))

# ---------------------------------------------------------------- W34 K3: digits only on the X-ray slip and the blood forms
from flask import Flask                                     # noqa: E402
app = Flask("w1025")
app.secret_key = "walk"
USER = {"user": "walk", "roles": ["maker", "checker"]}
SL.init(app, lambda: con, lambda *a, **k: (USER, None), None)
cl = app.test_client()
MSG = getattr(SL, "S1025_ID_MSG", "Clinic ID mein sirf number likhein — naam ke liye 'ID nahi hai' chunein.")
QM = SL._q(MSG)
con.execute("INSERT OR REPLACE INTO lab_noid(msg_id, name, received_at) VALUES ('walknoid01','walk','2026-11-30 09:00:00')")
con.commit()
bad_id = "12-34"
r1 = cl.post("/finance/slips/save", data={"series": "xp", "clinic_id": bad_id, "slip_no": "991999", "xray0": "1"})
r2 = cl.post("/finance/slips/blood", data={"clinic_id": bad_id})
r3 = cl.post("/finance/slips/pending/new", data={"clinic_id": bad_id, "name": "walk"})
r4 = cl.post("/finance/slips/pending/act", data={"key": "nx:walknoid01", "act": "noid_pick", "cid2": bad_id})
refused = [QM in (r1.headers.get("Location") or ""), "sirf number likhein" in r2.get_data(as_text=True),
           QM in (r3.headers.get("Location") or ""), QM in (r4.headers.get("Location") or "")]
chk("W34 a clinic ID that is not digits ('12-34') is refused on the X-ray slip, the blood page, the walk-in blood test, a no-ID pick",
    all(refused), refused)
r5 = cl.post("/finance/slips/pending/new", data={"clinic_id": ID(61), "name": "walk"})
okd = con.execute("SELECT COUNT(*) FROM blood_order WHERE clinic_id=?", (ID(61),)).fetchone()[0] == 1
nb = con.execute("SELECT COUNT(*) FROM blood_order WHERE clinic_id=?", (bad_id,)).fetchone()[0] == 0
lett = [r[0] for r in con.execute("SELECT clinic_id FROM patient_ref WHERE clinic_id GLOB '*[^0-9]*' AND (merged_into IS NULL OR merged_into='')")]
known_ok = all(SL._s1025_id_ok(con, x) for x in lett) if hasattr(SL, "_s1025_id_ok") else False
chk("W35 digits pass; nothing written for the refused ID; a lettered ID the master knows (%d) passes" % len(lett), okd and nb and known_ok,
    [okd, nb, known_ok])
meas("patient IDs with a non-digit in the master: %d; live slips with a letter in the ID: %d (X-ray %d)" % (
    len(lett), con.execute("SELECT COUNT(*) FROM slip WHERE state='ok' AND clinic_id GLOB '*[A-Za-z]*'").fetchone()[0],
    con.execute("SELECT COUNT(DISTINCT s.id) FROM slip s JOIN slip_item i ON i.slip_id=s.id AND i.kind='xray' WHERE s.state='ok' "
                "AND s.series='xp' AND s.clinic_id GLOB '*[A-Za-z]*'").fetchone()[0]))
try:
    import parchi_desk as PD                                # noqa: E402
    s844 = [x for x in PD._s844_items(con) if x["series"] == "xp"]
    lx = [r[0] for r in con.execute("SELECT s.clinic_id FROM slip s WHERE s.state='ok' AND s.series='xp' AND s.clinic_id GLOB '*[A-Za-z]*'")]
    lx = [x for x in lx if SL.patient(con, x) is None]
    chk("W36 the old lettered X-ray slips (%d on this copy) are all in the Parchi desk's S844 box (no data changed)" % len(lx),
        len(s844) == len(lx), len(s844))
except Exception as ex:                                     # noqa: BLE001
    chk("W36 the Parchi desk's S844 box", False, type(ex).__name__)
if LEGS and XM is not None:
    import freshness as FR                                  # noqa: E402 -- the box's own reader, from the code folder
    lg = [x for x in FR.load_legs(LEGS, {}) if x["name"] == "x-ray match table"]
    stf = os.path.join(T, "xm.state.json")
    leg = dict(lg[0], target=stf) if lg else None

    def verdict(run, ok, now_s, fail=None):
        if os.path.exists(stf):
            os.remove(stf)
        XM.write_state(True, run, stf)
        if fail:
            XM.write_state(False, fail, stf)
        return FR.check_leg(leg, time.mktime(time.strptime(now_s, "%Y-%m-%d %H:%M:%S")))["verdict"]
    seq = [("2026-11-30 10:00:00", True, "2026-11-30 10:20:00", None, "OK"), ("2026-11-30 10:00:00", True, "2026-11-30 10:45:00", None, "STALE"),
           ("2026-11-30 22:40:00", True, "2026-12-01 03:00:00", None, "OK"), ("2026-11-30 22:40:00", True, "2026-12-01 07:20:00", None, "OK"),
           ("2026-11-30 22:40:00", True, "2026-12-01 07:40:00", None, "STALE"), ("2026-11-30 21:50:00", True, "2026-11-30 22:25:00", None, "STALE"), ("2026-11-30 22:05:00", True, "2026-11-30 23:30:00", None, "OK"),
           ("2026-11-30 10:00:00", True, "2026-11-30 10:12:00", "2026-11-30 10:10:00", "STALE")]
    got = [verdict(a_, b_, c_, d_) if leg else "?" for a_, b_, c_, d_, _e in seq]
    chk("W42 the health leg 'x-ray match table': 30 minutes inside 07:00-22:30, silent at night, red on a failed run",
        leg is not None and leg["kind"] == "state_json" and got == [x[4] for x in seq], got)
if XM is not None:
    cid_ = setting_id = R.setting(con, "xray_check_id")
    filing("walkidfix0000091", "", "2026-11-25", "check", "check", planned_at="2026-11-20 10:00:00", name="")
    slip(ID(91), "2026-11-25"); answer("xf:walkidfix0000091", "id_fixed", ID(91))
    con.commit()
    if setting_id:
        R.drive_list = lambda fid: (([{"id": "walkidfix0000091", "name": "walk 0091.jpg", "modifiedTime": "2026-11-25T06:00:00.000Z"}], "")
                                    if fid == setting_id else (None, "walk: no Drive"))
        it9, _n9 = R.xray_actions(con)
        r9 = con.execute("SELECT state, planned_at FROM xray_filing WHERE src_id='walkidfix0000091'").fetchone()
        R.xray_actions(con)
        r9b = con.execute("SELECT state, planned_at FROM xray_filing WHERE src_id='walkidfix0000091'").fetchone()
        chk("W43 a parked picture given its ID goes back to 'planned' with its plan's clock at now (then left alone)",
            "walkidfix0000091" in {i.get("id") for i in it9} and tuple(r9) == ("planned", NOW.replace("T", " ")) and tuple(r9b) == tuple(r9) and not con.execute(
                "SELECT 1 FROM xray_replan WHERE src_id='walkidfix0000091'").fetchone(), [tuple(r9), tuple(r9b)])
        R.drive_list = lambda fid: (None, "walk: no Drive")
chk("W37 no transaction left open", not con.in_transaction)
done()

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_month.py -- S1517_LAB_MONTH_REPORTS (NK Pathology, session 747, 20-Dec-2026; his 18:12 "Final now" on the drawing v7, his 'proceed' of 18:48 on the trial run). THE MONTH'S
ACCOUNTS OF THE LAB, from 1-Apr-2026, up to date each time they are opened. His login only; a switch (off) lets Dr Bhawna see them.

  /finance/lab/month             my revenue of a month: the lab by source (billed, discount, net, cash, UPI, due), DTH (work done, ours), the net revenue
  /finance/lab/month/year        the financial year, a line a month (+ year.xlsx)
  /finance/lab/month/work        the month's work: DTH by kind, the doctors who send patients, the counter, the money day by day beside the bank's UPI report
  /finance/lab/month/patients    every patient of the month, as Labmate and reception have them (+ patients.xlsx). Nobody edits or removes a line here.
  /finance/lab/month/due         what DTH still owes by the discharge register: this year by month, the older years apart
  /finance/lab/month/settings    what DTH keeps of its bills (40 %), the rupees of a sugar test (10), each from a month on; shown to Dr Bhawna or not

ONE SUM (rule 24): a day's rows and money are lab_journey_web.day_money + the balances received that day, exactly the day statement's. A day already read is kept in
<LAB_HOME>/cache/month/<day>.json (600, this server only) under a mark of everything it is made of; today is always read afresh. The first opening reads the older days a few
seconds at a time and says how far it is. What outside labs are paid stands with the expenses (S1748), not here. Labmate is never written.

S1518_LAB_COLLECTION_CHARGES (session 747, 20-Dec-2026; his 19:30: the share goes to the clinic, centre or hospital, never to a referring doctor; the staff's is their collection charge):
  /finance/lab/month/charges     each centre and each member of the staff: patients, what is theirs, the tests that go out still to be typed (+ charges.xlsx)
  /finance/lab/month/charge?c=   one of them, patient by patient: type the charge of a test that goes out, leave a patient out, change one figure; each kept with who and when, undone by one tap
  /finance/lab/month/bill?c=     the A4 in the centre's (or the staff member's) name, from NK Pathology; a centre's opens once its name is written in Settings
  /finance/lab/month/collected   which member of the staff collected a patient's sample
THE RULE (his 19:45): every patient of a centre stands in its list, in three groups by where the sample was collected -- AT THE CENTRE (a slip of its own book), AT OUR LAB (a slip of the
lab's counter: the test needs it, or the patient prefers it), NOT WRITTEN (no slip number: he ticks which). A collection charge is worked out only on samples the centre collected. On our own tests: the per cent (50, each centre its own) of the price the patient was booked at, less the patient's discount, never below 0. A test that goes out: typed. The
taps live in lab_month_line; the patients' list and Labmate are never changed by them.

S1520_LAB_TICK_ALL (session 747, 20-Dec-2026; his 20:28): each list of the charge page has "Tick all", and a tick can be taken back.
  /finance/lab/month/charge?c=*  the patients of every centre with no slip number, the month together: tick all, or one centre's, untick those who came to our lab, one tap
S1521_LAB_DTH_PAYMENTS (session 747, 20-Dec-2026): what DTH has paid is marked on /finance/lab/dthpay (lab_dthpay.py); a case paid there leaves the receivable, the discharges marked on the
app since the Excel join it, and DTH's closed statements stand in My revenue and the year.
S1746_NK_REAL_EXPENSES (session 829, 30-Dec-2026): My revenue carries the month's expenses (lab_expense.section, Net profit's own lines from the one table expense_month) with the
miscellaneous ones he types, the net after them, and DTH's payment as a section of its own: work done and payment received are two figures, never added.
S1759_NK_BANK_UPI (session 829, 31-Dec-2026; his 09:23): a month's UPI is the bank's figure (lab_bankupi); what reception entered stands beside it, and for a day the bank has not reported yet.
S1760_NK_DTH_MONEY (31-Dec-2026): what DTH paid and its TDS as he gives them, by the month of the work (lab_dthmoney); a month's own figure of his goes before the closed statements."""
import datetime as dt
import html
import io
import json
import os
import re
import sys
import time
from urllib.parse import quote

from flask import Response, jsonify, request

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import lab_bankupi as BU                                                   # noqa: E402
import lab_discharge as LD                                                 # noqa: E402
import lab_dthmoney as DM                                                  # noqa: E402
import lab_journey as J                                                    # noqa: E402
import lab_journey_web as W                                                # noqa: E402
import lab_look as LK                                                      # noqa: E402
import lab_staff as LS                                                     # noqa: E402

KIT = "S1760_NK_DTH_MONEY"
READ = "S1518_LAB_COLLECTION_CHARGES"                                      # the kit that last changed how a day is read: the mark of the days kept on the disk
BASE = "/finance/lab/month"
START = "2026-04"                                                          # the first month he asked for
K_DTH, K_SUGAR, K_SHARE = "lab.month.dth_keeps", "lab.month.sugar", "lab.month.bhawna"
K_CEN, K_PCT, K_STAFF = "lab.month.centres", "lab.month.staff_pct", "lab.month.staff"
DEF = {K_DTH: 40.0, K_SUGAR: 10.0, K_PCT: 50.0}
LINES = ("CREATE TABLE IF NOT EXISTS lab_month_line (id INTEGER PRIMARY KEY AUTOINCREMENT, bkey TEXT NOT NULL, kind TEXT NOT NULL, value TEXT, who TEXT, at TEXT NOT NULL)",
         "CREATE INDEX IF NOT EXISTS lab_month_line_b ON lab_month_line (bkey)")
FAMS = ("Dr Bhatia", "Dr Mehta", "Dr Anju", "Dr Renuka")                   # the centres with a slip book of their own (lab_journey.FAMILIES)
BUDGET = float(os.environ.get("LAB_MONTH_BUDGET", "5"))                    # seconds of older days read in one opening
MON = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December")
MINE, SELF, SARAN, WAIT = "Dr Manoj Kumar Agarwal", "Self", "Saran Hospital", "Not in Labmate yet"
MINE_RX = re.compile(r"^Dr Manoj (Kumar )?Agarwal$", re.I)
SAME = {"Dr Sameer Callendar": "Dr Sameer Callender", "Dr Sameer Callendra": "Dr Sameer Callender", "Dr Shobha Mukher Jee": "Dr Shobha Mukherjee"}       # one doctor, spelt two ways in Labmate
KINDS = (("DTH OPD", "OPD (receipt)", "opd"), ("DTH IPD", "IPD paid", "ipd"), ("AYUSHMAN", "Ayushman", "ayu"), ("TPA", "TPA", "tpa"))
FEW = 3                                                                    # a doctor with fewer bills in the month stands under 'Other doctors'
esc = lambda x: html.escape(str(x if x is not None else ""), quote=True)   # noqa: E731


# ------------------------------------------------------------------------------------------------------------ who, months, money
def shared():
    return str(LS.setting(K_SHARE, "0") or "0").strip() == "1"


def may(u=None):
    u = LS.user() if u is None else u
    return LS.is_owner(u) or (bool(u) and shared() and u in W.desk_logins())


def inr(v):
    """1,23,456 (a minus as a minus)."""
    n = int(round(float(v or 0)))
    s, neg = str(abs(n)), n < 0
    if len(s) > 3:
        a, b = s[:-3], s[-3:]
        s = re.sub(r"(?<=\d)(?=(\d\d)+$)", ",", a) + "," + b
    return ("− " if neg else "") + s


def name(m):
    return "%s %s" % (MON[int(m[5:7]) - 1], m[:4])


def step(m, k):
    n = int(m[:4]) * 12 + int(m[5:7]) - 1 + k
    return "%04d-%02d" % (n // 12, n % 12 + 1)


def span(m):
    """Every day of the month that has begun."""
    d, out, t = dt.date(int(m[:4]), int(m[5:7]), 1), [], J.today()
    while d.isoformat()[:7] == m and d.isoformat() <= t:
        out.append(d.isoformat())
        d += dt.timedelta(days=1)
    return out


def months(fy=None):
    """The months from START to now, or those of one financial year ('2026-27')."""
    out, m, t = [], START, J.today()[:7]
    while m <= t:
        out.append(m)
        m = step(m, 1)
    return out if fy is None else [x for x in out if fy_of(x) == fy]


def fy_of(m):
    y = int(m[:4]) - (int(m[5:7]) < 4)
    return "%d-%02d" % (y, (y + 1) % 100)


def month_arg():
    m, t = request.args.get("m") or "", J.today()[:7]
    return m if re.match(r"^20\d\d-(0[1-9]|1[0-2])$", m) and START <= m <= t else t


def dated(key):
    """[(from month, figure)] of a setting written '40' or '0000-00=40,2027-01=45'; oldest first."""
    out = []
    for x in str(LS.setting(key, "") or "").split(","):
        a, _e, b = x.strip().rpartition("=")
        try:
            out.append((a or "0000-00", float(b)))
        except ValueError:
            continue
    out = sorted(x for x in out if re.match(r"^\d{4}-\d{2}$", x[0]) and x[1] >= 0)
    return out if out and out[0][0] == "0000-00" else [("0000-00", DEF[key])] + out


def figure(key, m):
    return [v for a, v in dated(key) if a <= m][-1]


def ours(m):
    """The part of a DTH bill that is the lab's."""
    return max(0.0, 100.0 - figure(K_DTH, m)) / 100.0


# ------------------------------------------------------------------------------------------------------------ the days
def marks(c, a, b):
    """{day: a mark of everything that day is made of}: its bills, the payments Labmate dated that day, reception's entries, the balance taps, the DTH laptop's list."""
    out = {}

    def put(rows):
        for r in rows:
            out.setdefault(r[0], []).append([round(x, 2) if isinstance(x, float) else x for x in r[1:]])
    e = b + "~"
    put(c.execute("SELECT substr(bill_date,1,10), COUNT(*), SUM(net), SUM(receipt), SUM(bal), SUM(disc), SUM(p_charge), SUM(cancelled), SUM(LENGTH(IFNULL(refby,''))*7+LENGTH(IFNULL(company,''))"
                  "+LENGTH(IFNULL(name,''))) FROM bills WHERE bill_date>=? AND bill_date<? GROUP BY 1", (a, e)))
    if J.has(c, "lm_receipt_user"):
        put(c.execute("SELECT substr(rdate,1,10), 'r', COUNT(*), SUM(amount), SUM(IFNULL(cancelled,0)) FROM lm_receipt_user WHERE rdate>=? AND rdate<? GROUP BY 1", (a, e)))
    if J.has(c, "lab_sample"):
        put(c.execute("SELECT day, 's', COUNT(*), SUM(cash), SUM(upi), SUM(balance), COUNT(cancelled_at) FROM lab_sample WHERE day>=? AND day<=? GROUP BY 1", (a, b)))
        put(c.execute("SELECT s.day, 'e', COUNT(*), MAX(e.id) FROM lab_event e JOIN lab_sample s ON s.id=e.sample_id WHERE e.kind='handed_over' AND s.day>=? AND s.day<=? GROUP BY 1", (a, b)))
        put(c.execute("SELECT s.day, 'm', COUNT(m.bkey) FROM lab_match m JOIN lab_sample s ON s.id=m.sample_id WHERE s.day>=? AND s.day<=? GROUP BY 1", (a, b)))
        put(c.execute("SELECT substr(at,1,10), 'b', COUNT(*), MAX(id) FROM staff_balance WHERE at>=? AND at<? GROUP BY 1", (a, e)))
    if J.has(c, "lm_receipt_user") and J.has(c, "lab_match") and J.has(c, "lab_sample"):      # S1759: a payment Labmate got on a later day, for a bill whose money reception had entered
        put(c.execute("SELECT substr(r.rdate,1,10), 'l', COUNT(*), SUM(IFNULL(s.cash,0)), SUM(IFNULL(s.upi,0)) FROM lm_receipt_user r JOIN bills b ON b.source=r.source AND b.refno=r.refno"
                      " JOIN lab_match m ON m.bkey=b.source||'|'||b.refno JOIN lab_sample s ON s.id=m.sample_id WHERE r.rdate>=? AND r.rdate<? AND substr(b.bill_date,1,10)<substr(r.rdate,1,10)"
                      " AND IFNULL(s.cash,0)+IFNULL(s.upi,0)>0 GROUP BY 1", (a, e)))
    if J.has(c, "lab_bal"):
        paid = "IFNULL(paid_on, substr(at,1,10))" if "paid_on" in J.cols(c, "lab_bal") else "substr(at,1,10)"
        for bk, on, n, top, amt in c.execute("SELECT bkey, %s, COUNT(*), MAX(id), SUM(IFNULL(cash,0)+IFNULL(upi,0)) FROM lab_bal GROUP BY 1, 2" % paid).fetchall():
            s, _b, ref = (bk or "").partition("|")
            r = c.execute("SELECT substr(bill_date,1,10) FROM bills WHERE source=? AND refno=?", (s, ref)).fetchone()
            for d in {on, r[0] if r else on}:
                if d and a <= d <= b:
                    out.setdefault(d, []).append(["t", bk, n, top, round(amt or 0, 2)])
    try:
        import sqlite3
        if os.path.isfile(W.DTH_DB):
            x = sqlite3.connect("file:%s?mode=ro" % W.DTH_DB, uri=True, timeout=5)
            try:
                put(x.execute("SELECT substr(bill_date,1,10), 'd', COUNT(*), SUM(cancelled) FROM bills WHERE bill_date>=? AND bill_date<? GROUP BY 1", (a, e)))
            finally:
                x.close()
    except Exception:                                                      # noqa: BLE001 -- the laptop's copy cannot be read: the day stands without it
        pass
    return dict((k, "%s %s" % (READ, json.dumps(sorted(v, key=str), ensure_ascii=False))) for k, v in out.items())


def box():
    p = os.path.join(J.LAB_HOME, "cache", "month")
    os.makedirs(p, mode=0o700, exist_ok=True)
    return p


def _doc(ref):
    d = re.sub(r"\s*\(\s*\)?\s*$", "", LK.doc(ref) or "").strip()
    return SAME.get(d, d)


_RATES = {"at": 0.0, "db": None, "r": {}}


def rates(c):
    """{Labmate's code: (the list's rate, 1 = goes to another lab)}; kept a minute."""
    if time.time() - _RATES["at"] > 60 or _RATES["db"] != J.LAB_DB:
        out = {}
        try:
            import lab_master as LM                                        # noqa: PLC0415
            for t in LM.master(c)["tests"]:
                for k in [k[3:] for k in t["keys"] if k.startswith("lm:")] + [x[0] for x in t["lm"]] + [x[0] for x in t.get("twin", [])]:
                    out.setdefault(k, (t["rate"], int((t["w"] or "NK") != "NK")))
        except Exception:                                                  # noqa: BLE001 -- no list: only the journey's own mark says what goes out
            out = {}
        _RATES.update(at=time.time(), db=J.LAB_DB, r=out)
    return _RATES["r"]


def centre_of(b, slip, bk):
    """(the centre whose patient this is, where the sample was collected: 'slip' at the centre, its own book; 'lab' at our counter; 'name' = the name in Labmate alone, not written where)."""
    f = J.family_of(slip, bk) if slip else None
    if f and f[0] in FAMS:
        return f[0], "slip"
    return J.centre_of_ref(b.get("refby"), b.get("company")) or "", "lab" if f and f[0] == "Lab counter" else "name"


def read_day(c, day):
    """The day as its statement has it: the rows, the balances received, the two sugar counts."""
    import lab_centre as LC                                                # noqa: PLC0415
    RT, BK = rates(c), J.books(c)
    req = dict(c.execute("SELECT refno, req_no FROM bills WHERE source=? AND bill_date>=? AND bill_date<?", (J.MACHINE,) + J.day_span(day))) if "req_no" in J.cols(c, "bills") else {}
    pays = J.payments_on(c, day)
    M = W.day_money(c, day, pays)
    late = [dict(p) for p in pays] + W._late_lines(c, day, pays)
    rows = []
    for r in M["rows"]:
        b, w = r["b"], bool(r["waiting"])
        got = r["cash"] + r["upi"]
        fee = 0.0 if w or r["tag"] or got <= 0 else W.home_charge(c, r["sample"], b)
        if fee and got < float(b.get("net") or 0) + fee - 0.5 and "home collection" not in (r.get("note") or ""):
            fee = 0.0
        try:
            tt = J.tests_of(c, b["source"], b["refno"]) if r["bkey"] else []
        except Exception:                                                  # noqa: BLE001
            tt = []
        tl = [t[1] for t in tt]
        far = [(t[1], RT.get(t[0], (None, 0))[0]) for t in tt if t[3] or RT.get(t[0], (None, 0))[1]] if not r["tag"] else []          # the tests that go to another lab, the list's rate of each
        cen, by = ("", "") if w or r["tag"] else centre_of(b, (r["sample"] or {}).get("slip_no") or req.get(b["refno"]), BK)
        net = got + r["bal"] if w else float(b.get("net") or 0)
        disc = 0.0 if w else float(b.get("disc") or 0)
        rows.append({"no": J.norm_num(b["srlno"]), "name": W._stmt_name(b["name"]), "as": "/".join(x for x in (re.sub(r"\s*Yr\.?", "", str(b.get("age") or "")).strip(), str(b.get("sex") or "").strip()) if x),
                     "ref": "" if w else _doc(b.get("refby")), "tag": r["tag"] or "", "saran": int(not w and not r["tag"] and LC.is_saran(b.get("refby"), b.get("company"))), "w": int(w),
                     "ch": net if w else max(float(b.get("p_charge") or 0), round(net + disc, 2)), "di": disc, "net": net, "ca": r["cash"], "u": r["upi"], "du": r["bal"], "dth": r["dth"], "fee": fee,
                     "n": len(tl), "t": ", ".join(tl), "k": r["bkey"] or "", "cen": cen, "by": by, "far": [x[0] for x in far], "fr": sum(x[1] or 0 for x in far)})
    return {"rows": rows, "late": [round(sum(p["cash"] for p in late), 2), round(sum(p["upi"] for p in late), 2), len(late)],
            "sugar": [W._sugar_n(day, None, J.MACHINE) or 0, W._sugar_n(day, W.DTH_DB) or 0]}


def days(c, want):
    """({day: read_day}, how many are still to be read). Those kept and unchanged come from the disk; today afresh; the others within BUDGET seconds, the newest first."""
    if not want:
        return {}, 0
    mk, at, t, out, left = marks(c, min(want), max(want)), box(), J.today(), {}, 0
    t0 = time.time()
    for d in sorted(want, reverse=True):
        p, m = os.path.join(at, d + ".json"), mk.get(d, READ)
        if d != t:
            try:
                with open(p, encoding="utf-8") as fh:
                    x = json.load(fh)
                if x.get("mark") == m:
                    out[d] = x["day"]
                    continue
            except (OSError, ValueError, KeyError):
                pass
            if time.time() - t0 > BUDGET:
                left += 1
                continue
        out[d] = read_day(c, d)
        if d != t:
            tmp = "%s.%d.tmp" % (p, os.getpid())
            with open(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as fh:
                json.dump({"mark": m, "day": out[d]}, fh, ensure_ascii=False)
            os.replace(tmp, p)
    return out, left


def source(r):
    return WAIT if r["w"] else SARAN if r["saran"] else MINE if MINE_RX.match(r["ref"]) else SELF if r["ref"] in ("", "Self", "—") else r["ref"]


def tally(rows):
    o = dict((k, round(sum(r[k] for r in rows), 2)) for k in ("ch", "di", "net", "ca", "u", "du", "dth", "fee"))
    return dict(o, bills=len(rows), tests=sum(r["n"] for r in rows))


def month(D, m):
    """The month out of its days: {"src": [(name, tally)], "lab", "mine", "dth": {tag: tally}, "sugar", "late", "rows", ...}."""
    ds = [d for d in sorted(D) if d[:7] == m]
    rows = [dict(r, day=d) for d in ds for r in D[d]["rows"]]
    lab, by = [r for r in rows if not r["tag"]], {}
    for r in lab:
        by.setdefault(source(r), []).append(r)
    first = [x for x in (MINE,) if x in by]
    docs = sorted((k for k in by if k not in (MINE, SELF, WAIT)), key=lambda k: (-sum(r["net"] for r in by[k]), k))
    big = [k for k in docs if len(by[k]) >= FEW or k == SARAN]
    few = [k for k in docs if k not in big]
    src = [(k, k, tally(by[k])) for k in first + big]
    if few:
        src.append(("Other doctors (%d)" % len(few), "*other", tally([r for k in few for r in by[k]])))
    src += [(k, k, tally(by[k])) for k in (SELF, WAIT) if k in by]
    T = tally(lab)
    dth = dict((k, tally([r for r in rows if r["tag"] == k])) for k, _w, _i in KINDS)
    su = [sum(D[d]["sugar"][i] for d in ds) for i in (0, 1)]
    late = [round(sum(D[d]["late"][i] for d in ds), 2) for i in (0, 1, 2)]
    share, rate = ours(m), figure(K_SUGAR, m)
    U = BU.blend(dict((d, sum(r["u"] for r in D[d]["rows"]) + D[d]["late"][1]) for d in ds), bank(ds[0], ds[-1])[0] if ds else {})             # S1759
    bills = round(sum(dth[k]["net"] for k in dth), 2)
    d_net, s_net = round(bills * share, 2), round(sum(su) * rate, 2)
    lab_net = round(T["net"] + T["fee"], 2)
    return {**U, "m": m, "days": ds, "rows": rows, "src": src, "few": few, "lab": T, "lab_net": lab_net, "mine": tally(by.get(MINE, [])), "dth": dth, "dth_bills": bills, "dth_net": d_net, "share": share, "sugar": su,
            "rate": rate, "sugar_net": s_net, "late": late, "cash": round(sum(r["ca"] for r in rows) + late[0], 2), "net": round(lab_net + d_net + s_net, 2),
            "docs": [(k, tally(by[k])) for k in docs], "self": tally(by.get(SELF, []))}


def ensure(c):
    for x in LINES:
        c.execute(x)


def centres():
    """[{"k": the key, "n": its name on the statement, "p": [[from month, per cent]], "on": 1}] -- the slip books' four, Saran, and those he added (k = 'ref:' + the name in Labmate)."""
    try:
        got = json.loads(LS.setting(K_CEN, "") or "[]")
    except ValueError:
        got = []
    got = dict((x["k"], x) for x in got if isinstance(x, dict) and x.get("k"))
    out = []
    for k in FAMS + (SARAN,) + tuple(x for x in got if x not in FAMS and x != SARAN):
        x = got.get(k) or {}
        out.append({"k": k, "n": x.get("n") or (SARAN if k == SARAN else ""), "p": x.get("p") or [["0000-00", 50]], "on": int(x.get("on", 0 if k == SARAN else 1))})
    return out


def called(x):
    return x["n"] or (x["k"][4:] if x["k"].startswith("ref:") else x["k"]) + "’s centre"


def pct_of(x, m):
    return [float(v) for a, v in sorted(x["p"]) if a <= m][-1]


def staff_list():
    """Everyone who may have collected a sample: the collectors' list, the hand-over list, and the names he added."""
    import lab_collect as LC                                               # noqa: PLC0415
    out = []
    for n in list(LC.names().values()) + list(J.OTHER_STAFF) + [x.strip() for x in str(LS.setting(K_STAFF, "") or "").split(",")]:
        if n and n.lower() not in [x.lower() for x in out]:
            out.append(n)
    return sorted(out)


def taps(c):
    """{bill: {kind: the last thing said}}."""
    out = {}
    if J.has(c, "lab_month_line"):
        for bk, k, v in c.execute("SELECT bkey, kind, value FROM lab_month_line ORDER BY id"):
            out.setdefault(bk, {})[k] = v or ""
    return out


def charges(c, M):
    """Who collected, and what is theirs: {"who": [{key, name, pct, staff, rows, n, net, own, out, ask, left, tot}], "cen", "staff", "ask"}; a row gains c_own, c_out, c_ask, c_drop."""
    m, L, cs = M["m"], taps(c), centres()
    by_ref = dict((x["k"][4:], x) for x in cs if x["k"].startswith("ref:") and x["on"])
    on, S, W_ = dict((x["k"], x) for x in cs if x["on"]), figure(K_PCT, m), {}
    for r in M["rows"]:
        if r["tag"] or r["w"] or not r["k"]:
            continue
        t = L.get(r["k"], {})
        x = None if t.get("staff") else on.get(r["cen"]) or (by_ref.get(r["ref"]) if not r["cen"] else None)
        if not x and not t.get("staff"):
            continue
        key = "s:" + t["staff"] if t.get("staff") else x["k"]
        e = W_.setdefault(key, {"key": key, "name": t["staff"] if t.get("staff") else called(x), "named": 1 if t.get("staff") or x["n"] else 0, "pct": S if t.get("staff") else pct_of(x, m), "staff": int(bool(t.get("staff"))), "rows": []})
        far = min(r["fr"], r["ch"])
        own = r["ch"] - far if len(r["far"]) < max(1, r["n"]) else 0.0     # every test goes out: nothing of it is our own
        calc = float(round(max(0.0, own * e["pct"] / 100.0 - (r["di"] * own / r["ch"] if r["ch"] else 0.0))))
        num = lambda k: float(t[k]) if t.get(k) not in (None, "") else None                                                      # noqa: E731
        place = "centre" if t.get("staff") else t.get("place") or {"slip": "centre", "lab": "lab"}.get(r["by"], "")
        drop = t.get("drop") == "1" or place != "centre"
        c_own, c_out = num("own"), num("out")
        e["rows"].append(dict(r, calc=calc, typed=c_own is not None, place=place, c_drop=drop, c_own=0.0 if drop else calc if c_own is None else c_own, c_out=0.0 if drop or not r["far"] else c_out or 0.0, c_ask=bool(r["far"]) and c_out is None and not drop))
    for e in W_.values():
        live_ = [r for r in e["rows"] if not r["c_drop"]]
        e.update(n=len(live_), net=sum(r["net"] for r in live_), own=sum(r["c_own"] for r in live_), out=sum(r["c_out"] for r in live_), ask=sum(1 for r in live_ if r["c_ask"]), left=sum(1 for r in e["rows"] if r["c_drop"] and r["place"] == "centre"), all_n=len(e["rows"]), all_net=sum(r["net"] for r in e["rows"]),
                 lab_n=sum(1 for r in e["rows"] if r["place"] == "lab"), wait=sum(1 for r in e["rows"] if not r["place"]))
        e["tot"] = e["own"] + e["out"]
    xs = sorted(W_.values(), key=lambda e: (e["staff"], -e["tot"], e["name"]))
    return {"who": xs, "cen": sum(e["tot"] for e in xs if not e["staff"]), "staff": sum(e["tot"] for e in xs if e["staff"]), "ask": sum(e["ask"] for e in xs), "wait": sum(e["wait"] for e in xs)}


def whole(c, D, m):
    """The month with its collection charges taken off."""
    M = month(D, m)
    M["chg"] = charges(c, M)
    M["lab_after"] = round(M["lab_net"] - M["chg"]["cen"] - M["chg"]["staff"], 2)
    M["net"] = round(M["net"] - M["chg"]["cen"] - M["chg"]["staff"], 2)
    return M


def bank(a, b):
    """({day: rupees the bank received by UPI for the lab}, its first day, its last day)."""
    con = LS._fin()
    try:
        got = dict((d, x[0]) for d, x in BU.read(con, a, b).items())         # S1759: the daily report, and the account statement where there is none
        return (got,) + BU.reach(con)
    except Exception:                                                      # noqa: BLE001 -- no report here: the column says so
        return {}, "9999", ""


def upi_say(M):
    """S1759: whose figure the month's UPI is, in a few words."""
    w = M["upi_wait"]
    if not M["upi_bk"]:
        return "as entered, the bank's figure is not in yet"
    return "by the bank; entered %s" % inr(M["upi_in"]) + ((", %s as entered" % (J.dm(w[0]) if len(w) == 1 else "%d days" % len(w))) if M["upi_open"] else "")


def from_statement(a, b):
    """S1759: how many days of a..b have the account statement's figure, no daily report."""
    try:
        return sum(1 for x in BU.read(LS._fin(), a, b).values() if x[1] == "statement")
    except Exception:                                                      # noqa: BLE001 -- only a note
        return 0


def pay():
    """lab_dthpay: what DTH has paid."""
    import lab_dthpay as P                                                 # noqa: PLC0415
    return P


def owed(c):
    """What DTH still owes, by the one list of lab_dthpay (the discharge Excel and the discharges after it, less those paid): {fy: {month: {"ayushman": [n, bills, ours], "tpa": [...]}}}."""
    out, part = {}, {}                                                     # S1746: our part of a month is looked up once, not once a case
    for r in pay().left(c):
        x = re.match(r"^(20\d\d-\d\d)", r["month"]) or re.match(r"^(20\d\d-\d\d)", r["doa"])
        m = x.group(1) if x else ""
        e = out.setdefault(r["fy"], {}).setdefault(m, {"ayushman": [0, 0.0, 0.0], "tpa": [0, 0.0, 0.0]})[r["scheme"]]
        e[0] += 1
        e[1] += r["ours"] or 0
        if m not in part:
            part[m] = ours(m or START)
        e[2] += (r["ours"] or 0) * part[m]
    return out
    for fy, sch, mon, doa, amt in c.execute("SELECT fy, scheme, month, doa, amount FROM admissions WHERE source='excel' AND COALESCE(TRIM(paid_month),'')='' AND scheme IN ('ayushman','tpa')"):
        x = re.match(r"^(20\d\d-\d\d)", "%s" % (mon or "")) or re.match(r"^(20\d\d-\d\d)", "%s" % (doa or ""))
        m = x.group(1) if x else ""
        e = out.setdefault(fy or "", {}).setdefault(m, {"ayushman": [0, 0.0, 0.0], "tpa": [0, 0.0, 0.0]})[sch]
        e[0] += 1
        e[1] += amt or 0
        e[2] += (amt or 0) * ours(m or START)
    return out


# ------------------------------------------------------------------------------------------------------------ the pages
CSS = ("*{box-sizing:border-box}body{margin:0;background:#F3F5F5;color:#1E2A2A;font-family:Inter,system-ui,sans-serif;font-size:15px}a{color:#0B5F5F}main{max-width:1180px;margin:0 auto;padding:14px 14px 56px;display:flex;flex-direction:column;gap:14px}"
       ".hd{background:#0B5F5F;color:#fff;min-height:48px;padding:0 10px;display:flex;align-items:center;gap:8px}.hd a{color:#fff;text-decoration:none;font-weight:700;font-size:22px;min-width:40px;min-height:44px;display:flex;align-items:center;justify-content:center}.hd b{font-size:18px}"
       ".tb{display:flex;gap:6px;flex-wrap:wrap}.tb a,.b{display:inline-flex;align-items:center;justify-content:center;min-height:44px;padding:0 14px;border-radius:9px;border:1px solid #B9C7C7;background:#fff;color:#0B5F5F;text-decoration:none;font:inherit;font-size:14px;font-weight:600;white-space:nowrap;cursor:pointer}"
       ".tb a.on,.b.g{background:#0B5F5F;color:#fff;border-color:#0B5F5F}.tp{display:flex;flex-wrap:wrap;gap:8px;align-items:center;justify-content:space-between}.tp div{display:flex;gap:6px;flex-wrap:wrap}h1{margin:0;font-size:24px}h2{margin:0;font-size:18px}"
       ".ti{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px}.ti div{background:#fff;border:1px solid #DDE4E4;border-radius:10px;padding:12px}.ti .k{background:#E1EEEE}.ti .y{background:#FFF8EC;border-color:#F0DDB8}.ti span{display:block;font-size:13px;color:#4A5656}.ti b{display:block;font-size:22px;font-variant-numeric:tabular-nums}"
       "section{background:#fff;border:1px solid #DDE4E4;border-radius:12px;padding:14px;display:flex;flex-direction:column;gap:10px;min-width:0}.f.tkb{position:sticky;top:0;background:#fff;padding:8px 0;border-bottom:1px solid #D5DCDC;align-items:center;gap:8px;z-index:2}.tkt table{min-width:640px}.tkt td:first-child{min-width:0;width:42px}section.z{border:2px solid #0B5F5F}.w{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:14px}"
       "th{text-align:left;font-weight:600;color:#4A5656;font-size:12px;padding:7px 8px;border-bottom:1px solid #D5DCDC;white-space:nowrap;vertical-align:bottom}td{padding:7px 8px;border-bottom:1px solid #E6EBEB;vertical-align:top}.r{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}"
       "td:first-child{min-width:84px}.pt td:nth-child(3),.pt td:nth-child(5){min-width:150px}.pt td:nth-child(4){min-width:110px}tr.me td{background:#FFF8EC;font-weight:700}tr.no td{color:#6B7777;text-decoration:line-through}tr.no td:last-child{text-decoration:none}summary{cursor:pointer;color:#0B5F5F;font-weight:600;min-height:32px}td .b{min-height:40px;padding:0 10px}td select{min-height:40px}tr.su td{background:#F0F6F6;font-weight:600}tr.to td{background:#E1EEEE;font-weight:700}.nw{white-space:nowrap}.sm{font-size:13px;color:#4A5656}.bad{color:#8A2A1A;font-weight:600}.ok{color:#0B6B3A}.sd{max-width:560px;margin-left:auto;width:100%}"
       "label{display:flex;flex-direction:column;gap:4px;font-weight:600;font-size:14px}input,select{min-height:46px;border:1px solid #7C8F88;border-radius:9px;padding:0 10px;font:inherit;font-size:16px;background:#fff}.f{display:flex;flex-wrap:wrap;gap:12px;align-items:flex-end}:focus-visible{outline:3px solid #E39A2D;outline-offset:1px}"
       "@media print{.hd,.tb,.np{display:none!important}body{background:#fff;font-size:11px}main{padding:0;max-width:none}section{border:0;padding:0;break-inside:avoid}table{font-size:10.5px}td,th{padding:3px 4px}}")
OWN = ("/settings", "/dashboard")                                           # S1757: his login only
TABS = (("/dashboard", "Dashboard"), ("", "My revenue"), ("/year", "The year"), ("/work", "The month's work"), ("/patients", "Patients"), ("/charges", "Collection charges"), ("/due", "DTH receivable"), ("/settings", "Settings"))


def shell(title, at, body, m=None, code=200, again=False):
    tb = "".join("<a href='%s%s%s'%s>%s</a>" % (BASE, p, "?m=" + m if m and p in ("", "/dashboard", "/work", "/patients", "/charges") else "", " class=on aria-current=page" if p == at else "", t) for p, t in TABS if p not in OWN or LS.is_owner(LS.user()))
    h = ("<!doctype html><html lang=en><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>%s<title>%s — NK Pathology</title><style>%s</style></head><body><div class=hd>"
         "<a href='/finance/lab/me' aria-label=Back>‹</a><b>Monthly accounts</b></div><main><nav class=tb>%s</nav>%s</main></body></html>" % ("<meta http-equiv=refresh content=1>" if again else "", esc(title), CSS, tb, body))
    return Response(h, status=code, mimetype="text/html", headers={"Cache-Control": "no-store"})


def closed():
    return Response("<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width'><title>Not for this login</title><p style='font:16px system-ui;padding:24px'>This page is not for this login.", status=403, mimetype="text/html",
                    headers={"Cache-Control": "no-store"})


def reading(at, left, of, m=None):
    return shell("Reading the older days", at, "<section role=status><h2>Reading the older days: %d of %d</h2><div class=sm>Only the first opening takes this long, a minute or two. The page opens by itself.</div></section>" % (of - left, of), m, again=True)


def head(title, m, at, more=""):
    a, b = step(m, -1), step(m, 1)
    nav = "".join("<a class=b href='%s%s?m=%s'>%s</a>" % (BASE, at, x, w) for x, w, ok in ((a, "‹ " + MON[int(a[5:7]) - 1], a >= START), (b, MON[int(b[5:7]) - 1] + " ›", b <= J.today()[:7])) if ok)
    return "<div class=tp><h1>%s · %s</h1><div class=np>%s%s<button class=b onclick='window.print()'>Print</button></div></div>" % (esc(title), esc(name(m)) + (" <span class=sm>to %s</span>" % J.dm(J.today()) if m == J.today()[:7] else ""), nav, more)


def table(hd, rows, cls=""):
    """hd: names, a leading '>' = a figure's column. rows: (class, [cells]); cells are html already."""
    al = [" class=r" if x[:1] == ">" else "" for x in hd]
    return "<div class='w %s'><table><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>" % (cls, "".join("<th%s>%s</th>" % (a, x.lstrip(">")) for a, x in zip(al, hd)), "".join(
        "<tr%s>%s</tr>" % (" class=%s" % k if k else "", "".join("<td%s>%s</td>" % (a, x) for a, x in zip(al, cs))) for k, cs in rows))


def two(rows):
    return "<div class='w sd'><table><tbody>%s</tbody></table></div>" % "".join("<tr%s><td>%s</td><td class=r>%s</td></tr>" % (" class=%s" % k if k else "", a, b) for k, a, b in rows)


def tiles(xs):
    return "<div class=ti>%s</div>" % "".join("<div class='%s'><span>%s</span><b>₹ %s</b><span>%s</span></div>" % (k, a, inr(v), s) for k, a, v, s in xs)


def plist(m, s, t):
    return "<a href='%s/patients?m=%s&amp;s=%s'>%s</a>" % (BASE, m, quote(s, safe=""), esc(t))


NOT_YET = "What outside labs charge for the tests we send out is not taken off here: it stands with the month's expenses."             # S1748


def to_place(n, m):
    return " <a href='%s/charge?m=%s&amp;c=*'>%s of centres still wait%s for where the sample was collected.</a>" % (BASE, m, "%d patients" % n if n > 1 else "One patient", "" if n > 1 else "s") if n else ""


def paid_line(c, m):
    e = pay().received(c).get(m)
    a = "<a href='/finance/lab/dthpay'>DTH payments</a>"
    return "DTH paid this month: ₹%s by %d statement%s, TDS ₹%s, came into the bank ₹%s. %s" % (inr(e["total"]), e["n"], "" if e["n"] == 1 else "s", inr(e["tds"]), inr(e["credited"]), a) if e else "DTH's payments and the TDS come here once its statements are entered and closed. " + a


def dth_paid(c, m):
    """What DTH paid in month m by its closed statements (rupees): {n, open, total, tds, credited, cash, cases, sugar, other}; open = entered, not closed, so not counted."""
    d = dict.fromkeys(("n", "open"), 0)
    d.update(dict.fromkeys(("total", "tds", "credited", "cash", "cases", "sugar", "other", "stmts"), 0.0))
    for t, s, cr, su, ca, ot, end in () if not J.has(c, "dthpay_stmt") else c.execute("SELECT total, tds, credited, sugar, cash, other, closed_at FROM dthpay_stmt WHERE gone_at IS NULL AND substr(paid_on,1,7)=?", (m,)):
        if not end:
            d["open"] += 1
            continue
        d["n"] += 1
        t, s, su, ca, ot = (x or 0 for x in (t, s, su, ca, ot))
        for k, v in (("total", t), ("tds", s), ("credited", t - s if cr is None else cr), ("cash", ca), ("sugar", su), ("other", ot), ("cases", t - su - ca - ot)):
            d[k] = round(d[k] + v, 2)
    his = DM.of(c, step(m, -1))                                             # S1760: his own figure, for the work of the month before
    if his:
        d.update(n=max(1, d["n"]), stmts=d["total"], total=round(his["paid"] + his["tds"], 2), tds=his["tds"], credited=his["paid"], his=1)
    return d


def paid_section(c, m):
    """DTH's payment, apart from the work done (his words, 30-Dec-2026)."""
    d, p = dth_paid(c, m), step(m, -1)
    h = "<section id=dthpaid><h2>6 · What DTH paid in %s, not part of the figures above</h2>" % esc(name(m))
    h += "<div class=sm>DTH pays for its cash patients of the month before (%s), and the Ayushman and TPA cases it has paid, of whichever month. The work done for DTH this month stands in section 2.</div>" % esc(name(p))
    if d.get("his"):
        h += two([("", "Paid by DTH for the work of %s" % esc(name(p)), inr(d["total"])), ("", "less TDS, deposited in NK's name", "− " + inr(d["tds"])), ("to", "Came into the bank", inr(d["credited"]))])
        h += "<div class=sm>As you gave it. Correct it on the <a href='%s/dashboard?m=%s#dthin'>Dashboard</a>.%s</div>" % (BASE, m, " DTH's closed statements of this month come to ₹%s." % inr(d["stmts"]) if d["stmts"] else "")
    elif d["n"]:
        h += two([("", "DTH's cash patients of %s" % esc(name(p)), inr(d["cash"])), ("", "Ayushman and TPA cases paid, by its payment list", inr(d["cases"]))] + [("", w, inr(d[k])) for k, w in (("sugar", "Sugar tests"), ("other", "Other")) if d[k]]
                 + [("su", "Paid by DTH, %d statement%s" % (d["n"], "" if d["n"] == 1 else "s"), inr(d["total"])), ("", "less TDS and what it cut", "− " + inr(d["total"] - d["credited"])), ("to", "Came into the bank", inr(d["credited"]))])
    else:
        h += "<div class=bad>No payment of DTH is entered for %s yet.</div>" % esc(name(m))
    if d["open"]:
        h += "<div class=bad>%d statement%s entered but not closed, so not counted.</div>" % (d["open"], " is" if d["open"] == 1 else "s are")
    if p >= START:
        D, left = days(c, span(p))
        if not left:
            q = month(D, p)
            h += "<div class=sm>To compare: by the work done, our share of DTH's cash patients of %s is ₹%s.</div>" % (esc(name(p)), inr((q["dth"]["DTH OPD"]["net"] + q["dth"]["DTH IPD"]["net"]) * q["share"]))
    O, fy = owed(c), fy_of(J.today()[:7])
    f = lambda ys: [sum(e[i] for y in ys for x in O[y].values() for e in x.values()) for i in (0, 2)]                  # noqa: E731
    a, b = f([y for y in O if y == fy]), f([y for y in O if y != fy])
    h += two([("", "Still due today: Ayushman and TPA cases of this year not marked as paid, %s cases, our share" % inr(a[0]), inr(a[1])), ("", "Older years, %s cases, our share" % inr(b[0]), inr(b[1]))])
    return h + "<div class=np><a class=b href='/finance/lab/dthpay'>Enter DTH's payment</a> <a class=b href='%s/due'>What DTH still owes</a></div></section>" % BASE


def spent_section(m, net):
    """(the expenses and the net after them, the net or None); the revenue stands even when they cannot be read."""
    try:
        import lab_expense as X                                            # noqa: PLC0415
        return X.section(sys.modules[__name__], m, net, LS.is_owner(LS.user()))
    except Exception as ex:                                                # noqa: BLE001 -- said on the page
        print("lab_month: S1746 expenses not read: %r" % (ex,), file=sys.stderr)
        return "<section id=expenses><h2>4 · Expenses of the month</h2><div class=bad>The expenses could not be read just now.</div></section>", None


def to_type(n, m):
    return " <a href='%s/charges?m=%s'>%s still wait%s for a typed charge.</a>" % (BASE, m, "%d patients whose test goes out" % n if n > 1 else "One patient whose test goes out", "" if n > 1 else "s") if n else ""


def revenue(c, u):
    m = month_arg()
    D, left = days(c, span(m))
    if left:
        return reading("", left, len(span(m)), m)
    M, T = whole(c, D, m), None
    T = M["lab"]
    money = lambda t: [inr(t["ch"]), inr(t["di"]), inr(t["net"]), inr(t["ca"]), inr(t["u"]), inr(t["du"])]                # noqa: E731
    rows = [("me" if k == MINE else "", [plist(m, k, w), inr(t["bills"])] + money(t)) for w, k, t in M["src"]] + [("to", ["Lab total", inr(T["bills"])] + money(T))]
    h = head("My revenue", m, "")
    spent, after = spent_section(m, M["net"])
    h += tiles((("k", "Net revenue, work done", M["net"], "lab + DTH + sugar, collection charges taken off"),) + ((("", "Net profit%s" % (", not final" if "Not final:" in spent else ""), after, "after the month's expenses, section 4"),) if after is not None else ()) + (("y", "My patients, net", M["mine"]["net"], "billed %s, discount %s" % (inr(M["mine"]["ch"]), inr(M["mine"]["di"]))),
                ("", "Money in: cash", M["cash"], "with balances received"), ("", "Money in: UPI", M["upi"], upi_say(M))))
    h += "<section><h2>1 · Lab, where the work came from</h2>" + table(["Source", ">Patients", ">Billed ₹", ">Discount ₹", ">Net ₹", ">Cash ₹", ">UPI entered ₹", ">Due ₹"], rows)
    X = M["chg"]
    h += two([("", "Lab work, net", inr(T["net"]))] + ([("", "Home collection charges, not in Labmate's bills", inr(T["fee"]))] if T["fee"] else [])
             + [("", "<a href='%s/charges?m=%s'>less collection charges to centres</a>" % (BASE, m), "− " + inr(X["cen"])), ("", "<a href='%s/charges?m=%s'>less collection charges to staff</a>" % (BASE, m), "− " + inr(X["staff"])), ("to", "Lab, net", inr(M["lab_after"]))])
    h += "<div class=sm>%s%s</div></section>" % (NOT_YET, to_place(X["wait"], m) + to_type(X["ask"], m))
    dr = [("", [plist(m, k, w), inr(M["dth"][k]["bills"]), inr(M["dth"][k]["net"]), inr(M["dth"][k]["net"] * M["share"])]) for k, w, _i in KINDS]
    dr += [("", ["Sugar tests (lab PC %s, DTH laptop %s)" % (inr(M["sugar"][0]), inr(M["sugar"][1])), inr(sum(M["sugar"])), inr(M["sugar_net"]), inr(M["sugar_net"])]),
           ("to", ["DTH", "", inr(M["dth_bills"] + M["sugar_net"]), inr(M["dth_net"] + M["sugar_net"])])]
    h += "<section><h2>2 · DTH, work done this month</h2>" + table(["Kind", ">Bills", ">Work done ₹", ">Net, ours ₹"], dr) + "<div class=sm>This is the work done, billed this month. What DTH has paid is another figure: <a href='#dthpaid'>section 6</a>.</div></section>"
    h += "<section class=z><h2>3 · Net revenue by work done, %s</h2>" % esc(name(m)) + two([("", "Lab, net", inr(M["lab_after"])), ("", "DTH work done, net", inr(M["dth_net"])), ("", "Sugar tests", inr(M["sugar_net"])), ("to", "Net revenue", inr(M["net"]))]) + "</section>"
    h += spent + paid_section(c, m)
    return shell("My revenue", "", h, m)


def year_of(c, fy):
    ms = months(fy)
    want = [d for m in ms for d in span(m)]
    D, left = days(c, want)
    return (None if left else [whole(c, D, m) for m in ms]), left, len(want)


def fy_arg():
    fy = request.args.get("fy") or ""
    have = sorted(set(fy_of(m) for m in months()))
    return (fy if fy in have else have[-1]), have


def year(c, u):
    fy, have = fy_arg()
    Y, left, of = year_of(c, fy)
    if left:
        return reading("/year", left, of)
    s = lambda f: sum(f(x) for x in Y)                                     # noqa: E731
    cols = (lambda x: x["net"], lambda x: x["mine"]["net"], lambda x: x["lab_net"], lambda x: x["chg"]["cen"] + x["chg"]["staff"], lambda x: x["dth_net"], lambda x: x["sugar_net"], lambda x: x["lab"]["di"], lambda x: x["cash"], lambda x: x["upi"], lambda x: x["upi_in"])
    rows = [("", ["<a href='%s?m=%s'>%s</a>" % (BASE, x["m"], MON[int(x["m"][5:7]) - 1])] + [inr(f(x)) for f in cols]) for x in Y] + [("to", ["Year so far"] + [inr(s(f)) for f in cols])]
    net, mine = s(cols[0]), s(cols[1])
    nav = "".join("<a class=b href='%s/year?fy=%s'>%s</a>" % (BASE, x, x) for x in have if x != fy)
    h = "<div class=tp><h1>The year, month by month · %s</h1><div class=np>%s<a class=b href='%s/year.xlsx?fy=%s'>Excel</a><button class=b onclick='window.print()'>Print</button></div></div>" % (fy, nav, BASE, fy)
    h += tiles((("k", "Net revenue, year so far", net, "to income and expenditure"), ("y", "My patients, year so far", mine, "%d%% of the net revenue" % round(100 * mine / net) if net else ""), ("", "Cash and UPI received", s(cols[7]) + s(cols[8]), "UPI by the bank; lab only, DTH's payments not in it")))
    G = pay().received(c)
    G = dict((k, G[k]) for k in G if k in [x["m"] for x in Y])
    H = dict((k, {"total": v["paid"], "tds": v["tds"]}) for k, v in DM.every(c).items() if k in [x["m"] for x in Y])                        # S1760: his own figures
    G = H or G
    more, e0 = [">DTH received ₹" if H else ">DTH paid ₹", ">TDS ₹"] if G else [], {"total": 0, "tds": 0}
    if G:                                                                  # only once a statement is closed
        for x, (_k, cells) in zip([x["m"] for x in Y] + [None], rows):
            cells += [inr(G.get(x, e0)[k]) if x else inr(sum(g[k] for g in G.values())) for k in ("total", "tds")]
    h += "<section>" + table(["Month", ">Net revenue ₹", ">Of it my patients ₹", ">Lab work, net ₹", ">Collection charges ₹", ">DTH, net ₹", ">Sugar ₹", ">Discount given ₹", ">Cash ₹", ">UPI by the bank ₹", ">UPI entered ₹"] + more, rows) + "<div class=sm>%s%s</div></section>" % (
        NOT_YET, " DTH received and TDS: against the month of the work, paid the month after; not part of the net revenue." if H else " DTH paid: by the day its closed statements were paid, not part of the net revenue." if G else " DTH's payments and TDS join this sheet once its statements are entered and closed.")
    return shell("The year", "/year", h)


def verdict(d, upi, bk, lo, hi):
    """(what the UPI of a day looks like beside the bank's report, its class)"""
    got = bk.get(d)
    if d > hi or d < lo:
        return ("bank report awaited" if d > hi and hi else "no bank report", "sm") if upi else ("", "sm")
    if got is None:
        return ("no bank record of this day", "bad") if upi else ("", "sm")
    x = round(got - upi, 2)
    return ("same", "ok") if abs(x) < 1 else ("₹%s %s in the bank" % (inr(abs(x)), "more" if x > 0 else "less"), "bad")


def work(c, u):
    m = month_arg()
    ds = span(m)
    D, left = days(c, ds)
    if left:
        return reading("/work", left, len(ds), m)
    M = month(D, m)
    bk, lo, hi = bank(ds[0], ds[-1])
    h = head("The month's work", m, "/work")
    dr = [("", [plist(m, k, w), inr(M["dth"][k]["bills"]), inr(M["dth"][k]["tests"]), inr(M["dth"][k]["net"])]) for k, w, _i in KINDS]
    T, docs = M["lab"], M["docs"]
    dt_ = tally([r for r in M["rows"] if r["tag"]])
    allw = [("", ["DTH: OPD, IPD paid, Ayushman, TPA", inr(dt_["bills"]), inr(dt_["tests"]), inr(M["dth_bills"])]), ("", ["Sugar tests", inr(sum(M["sugar"])), inr(sum(M["sugar"])), inr(M["sugar_net"])])]
    dsum = dict((k, sum(t[k] for _n, t in docs)) for k in ("bills", "tests", "net"))
    for w, t in (("My patients", M["mine"]), ("Doctors who send their patients", dsum), ("Self (walked in)", M["self"])):
        allw.append(("", [w, inr(t["bills"]), inr(t["tests"]), inr(t["net"])]))
    allw.append(("to", ["All work", inr(dt_["bills"] + sum(M["sugar"]) + T["bills"]), inr(dt_["tests"] + sum(M["sugar"]) + T["tests"]), inr(M["dth_bills"] + M["sugar_net"] + T["net"])]))
    h += "<section><h2>1 · All the lab's work</h2>" + table(["Source", ">Bills", ">Tests", ">Amount ₹"], allw) + "</section>"
    h += "<section><h2>2 · DTH, by kind</h2>" + table(["Kind", ">Bills", ">Tests", ">Bills ₹"], dr + [("to", ["DTH total", inr(dt_["bills"]), inr(dt_["tests"]), inr(M["dth_bills"])])]) + "</section>"
    h += "<section><h2>3 · Doctors who send their patients</h2>" + table(["Doctor", ">Bills", ">Billed ₹", ">Discount ₹", ">Net ₹", ">Paid ₹", ">Due ₹"], [("", [plist(m, k, k), inr(t["bills"]), inr(t["ch"]), inr(t["di"]), inr(t["net"]), inr(t["ca"] + t["u"]), inr(t["du"])]) for k, t in docs]
                                                                       + [("to", ["All these doctors"] + [inr(sum(f(t) for _k, t in docs)) for f in (lambda t: t["bills"], lambda t: t["ch"], lambda t: t["di"], lambda t: t["net"], lambda t: t["ca"] + t["u"], lambda t: t["du"])])]) + "</section>"
    mr = []
    for d in reversed(ds):
        ca, up = sum(r["ca"] for r in D[d]["rows"]) + D[d]["late"][0], sum(r["u"] for r in D[d]["rows"]) + D[d]["late"][1]
        if not (ca or up or bk.get(d)):
            continue
        w, k = verdict(d, up, bk, lo, hi)
        mr.append(("", ["<a href='/finance/lab/statement?d=%s'>%s</a>" % (d, J.dm(d)), inr(ca), inr(up), inr(bk[d]) if d in bk else "", "<span class=%s>%s</span>" % (k, w)]))
    h += "<section><h2>4 · Money received, day by day</h2>" + table(["Day", ">Cash ₹", ">UPI entered ₹", ">UPI by the bank ₹", "Entered, beside the bank"], mr + [("to", [esc(name(m)), inr(M["cash"]), inr(M["upi_in"]), inr(sum(bk.values())) if bk else "", ""])])
    h += "<div class=sm>Balances of older bills received this month: %s, ₹%s. They are in the figures above.%s%s</div></section>" % (inr(M["late"][2]), inr(M["late"][0] + M["late"][1]),
        " The month's UPI is taken as ₹%s: the bank's figure%s." % (inr(M["upi"]), ", and ₹%s as entered for %s" % (inr(M["upi_open"]), J.dm(M["upi_wait"][0]) if len(M["upi_wait"]) == 1 else "%d days the bank has not reported yet" % len(M["upi_wait"])) if M["upi_open"] else "") if M["upi_bk"] else "",
        (lambda n: " The bank's figure of %d days is from the account statement." % n if n else "")(from_statement(ds[0], ds[-1])))
    return shell("The month's work", "/work", h, m)


def pick(M, s):
    """(the rows of one source, its name) for the patients' list."""
    if not s:
        return [r for r in M["rows"] if not r["tag"]], "all lab patients, DTH not in it"
    if s == "*other":
        return [r for r in M["rows"] if not r["tag"] and source(r) in M["few"]], "other doctors"
    for k, w, _i in KINDS:
        if s == k:
            return [r for r in M["rows"] if r["tag"] == k], "DTH " + w
    return [r for r in M["rows"] if not r["tag"] and source(r) == s], s


def patients(c, u):
    m, s = month_arg(), (request.args.get("s") or "")[:80]
    D, left = days(c, span(m))
    if left:
        return reading("/patients", left, len(span(m)), m)
    M = month(D, m)
    rs, who = pick(M, s)
    rs, t, dth = rs[::-1], tally(rs), bool(rs and rs[0]["tag"])
    ops = [("", "All lab patients")] + [(k, w) for w, k, _t in M["src"]] + [(k, "DTH " + w) for k, w, _i in KINDS]
    sel = "<select aria-label='Sent by' onchange=\"location.href='%s/patients?m=%s&amp;s='+encodeURIComponent(this.value)\">%s</select>" % (BASE, m, "".join("<option value='%s'%s>%s</option>" % (esc(k), " selected" if k == s else "", esc(w)) for k, w in ops))
    h = head("Patients", m, "/patients", "<a class=b href='%s/patients.xlsx?m=%s&amp;s=%s'>Excel</a>" % (BASE, m, quote(s, safe="")))
    h += "<div class='f np'>%s</div>" % sel
    h += tiles((("", "%s patients, %s" % (inr(t["bills"]), esc(who)), t["net"], "billed %s, discount %s" % (inr(t["ch"]), inr(t["di"]))),))
    rows = [("", ["<span class=nw>%s</span>" % J.dm(r["day"]), esc(r["no"]), "<b>%s</b> <span class=sm>%s</span>" % (esc(r["name"]), esc(r["as"])), esc(r["ref"] or ("Not in Labmate yet" if r["w"] else "—")), esc(r["t"] or "Test not entered in Labmate"), inr(r["ch"]), inr(r["di"]), inr(r["net"]),
                  inr(r["ca"]) if r["ca"] else "", inr(r["u"]) if r["u"] else "", inr(r["dth"] if dth else r["du"]) if (r["dth"] if dth else r["du"]) else ""]) for r in rs]
    h += "<section>" + table(["Date", "Lab No.", "Patient", "Sent by", "Tests", ">Billed", ">Disc", ">Net", ">Cash", ">UPI", ">DTH a/c" if dth else ">Due"], rows + [("to", ["Total", "", "", "", ""] + [inr(t[k]) for k in ("ch", "di", "net", "ca", "u", "dth" if dth else "du")])], "pt") + "</section>"
    return shell("Patients", "/patients", h, m)


PO = ("<script>function po(b,el){var s=document.getElementById('say');if(el)el.disabled=true;s.className='sm';s.textContent='Saving…';fetch('%s/do',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)}).then(function(r){return r.json()})"
      ".then(function(j){if(j.ok)location.reload();else{if(el)el.disabled=false;s.textContent=j.error||'Not saved.';s.className='bad';s.scrollIntoView()}}).catch(function(){if(el)el.disabled=false;s.textContent='No connection. Not saved.';s.className='bad';s.scrollIntoView()})}"
      "function ln(k,d,v,el){po({line:k,kind:d,value:v},el)}"
      "function ct(g){var n=document.querySelectorAll('input.tk'+g+':checked').length,o=document.getElementById('ct'+g);if(o)o.textContent=n+' ticked'}function ta(g,on,w){[].forEach.call(document.querySelectorAll('input.tk'+g),function(x){if(!w||x.getAttribute('data-w')===w)x.checked=!!on});ct(g)}"
      "document.addEventListener('change',function(e){var c=e.target.className||'';if(c.indexOf('tk')===0)ct(c.slice(2))});['','lab','done'].forEach(ct);"
      "function pl(g,v,el){var a=[].map.call(document.querySelectorAll('input.tk'+g+':checked'),function(x){return x.value});if(a.length)po({lines:a,kind:'place',value:v},el);else{var s=document.getElementById('say');s.textContent='Tick the patients first.';s.className='bad';s.scrollIntoView()}}</script>" % BASE)
SAY = "<div id=say role=status class=sm></div>"
pats = lambda n: "%d patient%s" % (n, "" if n == 1 else "s")              # noqa: E731
TO_CENTRE, TO_LAB, BACK = ("centre", "Collected at the centre"), ("lab", "Given at our lab"), ("", "Take my tick back")


def tick(p, r, w=""):
    """The box of one patient; p = its list ('' not written, 'lab', 'done' = ticked as collected there), w = whose."""
    return "<input type=checkbox class=tk%s value='%s' data-w='%s' aria-label='Lab No. %s, %s' style='width:24px;min-height:24px'>" % (p, esc(r["k"]), esc(w), esc(r["no"]), esc(r["name"]))


def bar(p, bs, some=()):
    """Tick all, untick all, how many, then where the sample was collected. It stays in sight while the list is gone through. some: [(whose, its name, how many)], above it."""
    few = "".join("<button class=b onclick=\"ta('%s',1,%s)\">Tick %s · %d</button>" % (p, esc(json.dumps(k)), esc(n), q) for k, n, q in some)
    return ("<div class='tb np'>%s</div>" % few if few else "") + "<div class='f np tkb'><button class=b onclick=\"ta('%s',1)\">Tick all</button><button class=b onclick=\"ta('%s',0)\">Untick all</button><b id='ct%s' role=status>0 ticked</b>%s</div>" % (
        p, p, p,
        "".join("<button class='b%s' onclick=\"pl('%s','%s',this)\">%s</button>" % (" g" if v else "", p, v, w) for v, w in bs))


def got(c, at):
    """(the month with its charges, None) or (None, the page that says it is still reading)."""
    m = month_arg()
    D, left = days(c, span(m))
    return (None, reading(at, left, len(span(m)), m)) if left else (whole(c, D, m), None)


def charges_page(c, u):
    M, wait = got(c, "/charges")
    if wait:
        return wait
    m, X, q = M["m"], M["chg"], lambda e: "m=%s&amp;c=%s" % (M["m"], quote(e["key"], safe=""))
    h = head("Collection charges", m, "/charges", "<a class=b href='%s/charges.xlsx?m=%s'>Excel</a>" % (BASE, m))
    h += tiles((("k", "To centres", X["cen"], "%d patients" % sum(e["n"] for e in X["who"] if not e["staff"])), ("", "To staff", X["staff"], "%d patients" % sum(e["n"] for e in X["who"] if e["staff"]))))

    def part(xs, cen):
        rows = [("", ["<a href='%s/charge?%s'>%s</a>" % (BASE, q(e), esc(e["name"]))] + ([inr(e["all_n"]), inr(e["all_net"]), inr(e["n"]), inr(e["lab_n"]), "<span class=bad>%d</span>" % e["wait"] if e["wait"] else "0"] if cen else [inr(e["n"]), inr(e["net"])]) + ["%g%%" % e["pct"], inr(e["own"]), inr(e["out"]), "<span class=bad>%d</span>" % e["ask"] if e["ask"] else "", inr(e["tot"]),
                      "<a class=np href='%s/bill?%s'>A4</a>" % (BASE, q(e)) if e["named"] else "<a class=np href='%s/settings#centres'>Write its name</a>" % BASE]) for e in xs]
        f = lambda k: inr(sum(e[k] for e in xs))                           # noqa: E731
        return table((["Centre", ">All its patients", ">Net ₹", ">Collected there", ">At our lab", ">Not written"] if cen else ["Who collected", ">Patients", ">Net ₹"]) + [">Rate", ">Our tests ₹", ">Sent out ₹", ">To type", ">Charge ₹", "Statement"], rows + [("to", ["Total"] + ([f("all_n"), f("all_net"), f("n"), f("lab_n"), f("wait")] if cen else [f("n"), f("net")]) + ["", f("own"), f("out"), f("ask") if sum(e["ask"] for e in xs) else "", f("tot"), ""])])
    cen, st = [e for e in X["who"] if not e["staff"]], [e for e in X["who"] if e["staff"]]
    h += "<section><h2>1 · Clinics, centres and hospitals</h2>" + (part(cen, True) if cen else "<div class=sm>No sample of a centre this month.</div>")
    h += "<div class=sm>A collection charge is worked out only on samples the centre collected. Its patients who gave the sample at our lab are listed with it, without a charge.%s</div>" % (
        " Where no slip number was written, tick where the sample was collected." if X["wait"] else "") + ("<div class=np><a class='b g' href='%s/charge?m=%s&amp;c=*'>Tick where collected · %s</a></div>" % (BASE, m, pats(X["wait"])) if X["wait"] else "") + "</section>"
    h += "<section><h2>2 · Staff</h2>" + (part(st, False) if st else "<div class=sm>No sample is marked as collected by the staff this month.</div>") + "<div class=np><a class=b href='%s/collected?m=%s'>Mark who collected</a></div></section>" % (BASE, m)
    return shell("Collection charges", "/charges", h, m)


def one(M):
    return next((e for e in M["chg"]["who"] if e["key"] == (request.args.get("c") or "")), None)


def waiting(c, u):
    """Every centre's patients of the month with no slip number, together."""
    M, wait = got(c, "/charges")
    if wait:
        return wait
    m, own = M["m"], LS.is_owner(u)
    es = sorted((e for e in M["chg"]["who"] if not e["staff"] and e["wait"]), key=lambda e: e["name"])
    xs = sorted(((r, e) for e in es for r in e["rows"] if not r["place"]), key=lambda x: (x[0]["day"], int(x[0]["no"]) if str(x[0]["no"]).isdigit() else 0))
    D, left = days(c, [d for x in months() for d in span(x)])              # how many wait in every month, each a link
    ms = [] if left else [(x, M["chg"]["wait"] if x == m else charges(c, month(D, x))["wait"]) for x in months()]
    h = "<div class=tp><h1>Where the sample was collected · %s</h1><div class=np><a class=b href='%s/charges?m=%s'>‹ Collection charges</a></div></div>%s" % (esc(name(m)), BASE, m, SAY)
    h += "<nav class='tb np' aria-label='Months'>%s</nav>" % "".join("<a href='%s/charge?m=%s&amp;c=*'%s>%s · %s</a>" % (BASE, x, " class=on aria-current=page" if x == m else "", MON[int(x[5:7]) - 1][:3], n or "done") for x, n in ms)
    if not xs:
        return shell("Where the sample was collected", "/charges", h + "<section><h2>Nothing left to tick in %s.</h2></section>" % esc(name(m)), m)
    h += "<section><h2>No slip number written · %s</h2><div class=sm>%s</div>" % (pats(len(xs)), "Tick all, untick those who came to our lab, then tap “Collected at the centre”. Those left stay here: tick them as “Given at our lab”." if own else "Dr Manoj ticks where each sample was collected.")
    h += bar("", (TO_CENTRE, TO_LAB), [(e["key"], e["name"], e["wait"]) for e in es] if len(es) > 1 else ()) if own else ""
    h += table(["", "Date", "Lab No.", "Patient", "Centre", "Tests", ">Net ₹"], [("", [tick("", r, e["key"]) if own else "", "<span class=nw>%s</span>" % J.dm(r["day"]), esc(r["no"]), "<b>%s</b>" % esc(r["name"]), esc(e["name"]), esc(r["t"] or "Test not entered in Labmate"), inr(r["net"])]) for r, e in xs], "tkt")
    return shell("Where the sample was collected", "/charges", h + "</section>" + PO, m)


def charge_page(c, u):
    if request.args.get("c") == "*":
        return waiting(c, u)
    M, wait = got(c, "/charges")
    if wait:
        return wait
    m, e, own = M["m"], one(M), LS.is_owner(u)
    back = "<div class=np><a class=b href='%s/charges?m=%s'>‹ All collection charges</a></div>" % (BASE, m)
    if not e:
        return shell("Collection charges", "/charges", back + "<section><h2>Nothing of this one in %s.</h2></section>" % esc(name(m)), m)
    h = "<div class=tp><h1>%s · %s</h1><div class=np>%s</div></div>%s%s" % (esc(e["name"]), esc(name(m)), "<a class='b g' href='%s/bill?m=%s&amp;c=%s'>Statement, A4</a>" % (BASE, m, quote(e["key"], safe="")) if e["named"] else "<a class=b href='%s/settings#centres'>Write its name for the statement</a>" % BASE, SAY, back)
    h += tiles((("k", "Charge", e["tot"], "our tests %s, sent out %s" % (inr(e["own"]), inr(e["out"]))), ("", "Patients' net", e["net"], "%d patients" % e["n"])))
    if not e["staff"]:
        h += tiles((("", "Collected at the centre", sum(r["net"] for r in e["rows"] if r["place"] == "centre"), "%d patients" % sum(1 for r in e["rows"] if r["place"] == "centre")), ("", "Sample given at our lab", sum(r["net"] for r in e["rows"] if r["place"] == "lab"), "%d patients, no charge worked out" % e["lab_n"]),
                    ("", "Not written where", sum(r["net"] for r in e["rows"] if not r["place"]), "%d patients" % e["wait"])))
        for p, t, sub, bs in (("", "Not written where the sample was collected", "No slip number is written for these." + (" Tick them, then tap where the sample was collected." if own else ""), (TO_CENTRE, TO_LAB)),
                              ("lab", "Sample given at our lab", "The centre's patients who came to our lab. Listed, without a collection charge.", (TO_CENTRE, BACK) if any(r["place"] == "lab" and r["by"] != "lab" for r in e["rows"]) else (TO_CENTRE,))):
            xs = [r for r in e["rows"][::-1] if r["place"] == p]
            if xs:
                h += "<section><h2>%s · %d</h2><div class=sm>%s</div>" % (t, len(xs), sub) + (bar(p, bs) if own else "") + table(["", "Date", "Lab No.", "Patient", "Tests", ">Net ₹"], [("", [tick(p, r) if own else "", "<span class=nw>%s</span>" % J.dm(r["day"]),
                                                                                                                                                        esc(r["no"]), "<b>%s</b>" % esc(r["name"]), esc(r["t"] or "Test not entered in Labmate"), inr(r["net"])]) for r in xs], "tkt")
                h += "</section>"
        h += "<h2>Collected at the centre</h2>"
    mine = own and not e["staff"] and any(r["place"] == "centre" and r["by"] != "slip" for r in e["rows"])                          # some stand here by his tick: it can be changed
    rows = []
    for i, r in enumerate([r for r in e["rows"][::-1] if r["place"] == "centre"]):
        k = esc(json.dumps(r["k"]))
        out = ("<input id='o%d' inputmode=numeric value='%s' placeholder='₹' aria-label='Charge for the test sent out' style='width:84px'> <button class=b onclick=\"ln(%s,'out',document.getElementById('o%d').value,this)\">Save</button>" % (i, "" if r["c_ask"] else "%g" % r["c_out"], k, i) if own else "to type" if r["c_ask"] else inr(r["c_out"])) if r["far"] and not r["c_drop"] else ""
        chg = inr(r["c_own"]) + (" <span class=sm>was %s</span>" % inr(r["calc"]) if r["typed"] and not r["c_drop"] else "")
        act = ("" if not own else "<button class=b onclick=\"ln(%s,'drop','',this)\">Count again</button>" % k if r["c_drop"] else "<details><summary>Change</summary><div class=f style='margin-top:6px'><input id='w%d' inputmode=numeric value='%g' aria-label='Charge on our tests' style='width:84px'><button class=b onclick=\"ln(%s,'own',document.getElementById('w%d').value,this)\">Save</button>%s"
               "<button class=b onclick=\"ln(%s,'drop','1',this)\">Do not count</button></div></details>" % (i, r["c_own"], k, i, "<button class=b onclick=\"ln(%s,'own','',this)\">As worked out</button>" % k if r["typed"] else "", k))
        rows.append(("no" if r["c_drop"] else "", ([tick("done", r) if r["by"] != "slip" else ""] if mine else []) + ["<span class=nw>%s</span>" % J.dm(r["day"]), esc(r["no"]), "<b>%s</b>%s" % (esc(r["name"]), "<div class=sm>Ticked by you</div>" if r["by"] != "slip" and not e["staff"] else ""),
                                                       esc(r["t"] or "Test not entered in Labmate") + ("<div class=bad>Goes out: %s</div>" % esc(", ".join(r["far"])) if r["far"] else ""), inr(r["ch"]), inr(r["di"]), inr(r["net"]), chg, out, act]))
    h += "<section>" + (bar("done", (TO_LAB, BACK)) if mine else "") + table(([""] if mine else []) + ["Date", "Lab No.", "Patient", "Tests", ">Price ₹", ">Discount ₹", ">Net ₹", ">Our tests ₹", "Sent out ₹", ""], rows + [("to", ([""] if mine else []) + ["Total", "", "", "", inr(sum(r["ch"] for r in e["rows"] if not r["c_drop"])), inr(sum(r["di"] for r in e["rows"] if not r["c_drop"])), inr(e["net"]), inr(e["own"]), inr(e["out"]), ""])], "tkt" if mine else "pt")
    h += "<div class=sm>On our own tests: %g%% of the price the patient was booked at, less the patient's discount.%s</div></section>" % (e["pct"], " %d left out." % e["left"] if e["left"] else "")
    return shell(e["name"], "/charges", h + PO, m)


def bill_page(c, u):
    """The A4, in the name of who is paid, from NK Pathology."""
    M, wait = got(c, "/charges")
    if wait:
        return wait
    m, e = M["m"], one(M)
    if not e or not e["named"]:
        return shell("Statement", "/charges", "<section><h2>%s</h2><div class=np><a class=b href='%s/settings#centres'>Settings</a></div></section>" % ("Write the centre's name in Settings first: the statement is made out to it." if e else "Nothing of this one in %s." % esc(name(m)), BASE), m)
    rows = [("", ["<span class=nw>%s</span>" % J.dm(r["day"]), esc(r["no"]), esc(r["name"]), esc(r["t"]), inr(r["ch"]), inr(r["di"]), inr(r["net"]), inr(r["c_own"] + r["c_out"]) + ("*" if r["c_ask"] else "")]) for r in e["rows"] if not r["c_drop"]]
    h = ("<!doctype html><html lang=en><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>%s, %s</title><style>%s body{background:#fff}main{max-width:794px}th,td{padding:4px 5px;font-size:12px}h1{font-size:22px}@page{size:A4;margin:12mm}</style></head><body><main>"
         "<div class=np><a class=b href='%s/charge?m=%s&amp;c=%s'>‹ Back</a> <button class='b g' onclick='window.print()'>Print A4</button></div><div style='border-bottom:2px solid #111;padding-bottom:8px'><h1>%s</h1><div>Sample collection charges, %s</div><div class=sm>From NK Pathology, Bareilly</div></div>"
         % (esc(e["name"]), esc(name(m)), CSS, BASE, m, quote(e["key"], safe=""), esc(e["name"]), esc(name(m))))
    h += table(["Date", "Lab No.", "Patient", "Investigations", ">Price", ">Discount", ">Net", ">Charge"], rows) + two([("", "Tests done at our lab", inr(e["own"])), ("", "Tests sent out", inr(e["out"])), ("to", "Total for %s" % esc(name(m)), "₹ " + inr(e["tot"]))])
    h += ("<div class=sm>* A test sent out, its charge not yet decided.</div>" if e["ask"] else "") + "</main></body></html>"
    return Response(h, mimetype="text/html", headers={"Cache-Control": "no-store"})


def collected(c, u):
    """Which member of the staff collected a patient's sample; patients of a centre stand apart, they are the centre's."""
    M, wait = got(c, "/charges")
    if wait:
        return wait
    m, L, ns = M["m"], taps(c), staff_list()
    of_centre = set(r["k"] for e in M["chg"]["who"] if not e["staff"] for r in e["rows"])
    rows = []
    for r in M["rows"][::-1]:
        if r["tag"] or r["w"] or not r["k"] or r["k"] in of_centre:
            continue
        now = L.get(r["k"], {}).get("staff") or ""
        sel = "<select aria-label='Collected by' onchange=\"ln(%s,'staff',this.value,this)\">%s</select>" % (esc(json.dumps(r["k"])), "".join("<option value='%s'%s>%s</option>" % (esc(x), " selected" if x == now else "", esc(x) or "—") for x in [""] + ns + ([now] if now and now not in ns else [])))
        rows.append(("me" if now else "", ["<span class=nw>%s</span>" % J.dm(r["day"]), esc(r["no"]), "<b>%s</b>" % esc(r["name"]), esc(r["ref"] or "—"), inr(r["net"]), sel]))
    h = "<div class=tp><h1>Who collected · %s</h1><div class=np><a class=b href='%s/charges?m=%s'>‹ Collection charges</a></div></div>%s" % (esc(name(m)), BASE, m, SAY)
    h += "<section><div class=sm>Pick a name only where a member of the staff collected the sample.</div>" + table(["Date", "Lab No.", "Patient", "Sent by", ">Net ₹", "Collected by"], rows) + "</section>"
    h += "<section><h2>Add a name to this list</h2><div class=f><label>Name<input id=nn maxlength=40></label><button class='b g' onclick=\"po({staff:document.getElementById('nn').value},this)\">Add</button></div></section>"
    return shell("Who collected", "/charges", h + PO, m)


def charges_x(c, u):
    M, wait = got(c, "/charges")
    if wait:
        return wait
    m, used = M["m"], set()
    top = LD._Sheet(LD._safe_name("All", used), [34, 10, 12, 9, 12, 12, 10, 12])
    top.add([(x, LD.B) for x in ("Who collected", "Patients", "Net", "Rate %", "Our tests", "Sent out", "To type", "Charge")])
    sheets = [top]
    for e in M["chg"]["who"]:
        top.add([(e["name"], LD.B), (e["n"], 0), (e["net"], LD.AM), (e["pct"], 0), (e["own"], LD.AM), (e["out"], LD.AM), (e["ask"] or None, 0), (e["tot"], LD.AM)])
        sh = LD._Sheet(LD._safe_name(e["name"], used), [12, 9, 30, 50, 11, 11, 11, 12, 12, 26])
        sh.add([(x, LD.B) for x in ("Date", "Lab No.", "Patient", "Tests", "Price", "Discount", "Net", "Our tests", "Sent out", "")])
        for r in e["rows"]:
            sh.add([(LD.as_date(r["day"]), LD.DT), (r["no"], 0), (r["name"], LD.B), (r["t"], 0), (r["ch"], LD.AM), (r["di"], LD.AM), (r["net"], LD.AM), (r["c_own"], LD.AM), (r["c_out"], LD.AM), ("Sample given at our lab" if r["place"] == "lab" else "Not written where collected" if not r["place"] else "Left out" if r["c_drop"] else "Sent out: to type" if r["c_ask"] else None, 0)])
        sh.add([("Total", LD.B)] + [(None, 0)] * 6 + [(e["own"], LD.BAM), (e["out"], LD.BAM)])
        sheets.append(sh)
    top.add([("Total", LD.B)] + [(None, 0)] * 6 + [(M["chg"]["cen"] + M["chg"]["staff"], LD.BAM)])
    return book(sheets, "NK_collection_charges_%s.xlsx" % m)


def due(c, u):
    O, now = owed(c), fy_of(J.today()[:7])
    sm = lambda xs: [[sum(x[k][i] for x in xs) for i in range(3)] for k in ("ayushman", "tpa")]                              # noqa: E731
    line = lambda w, a, t: [w, inr(a[0]), inr(a[1]), inr(t[0]), inr(t[1]), inr(a[1] + t[1]), inr(a[2] + t[2])]               # noqa: E731
    hd = [">Ayushman cases", ">Ayushman bills ₹", ">TPA cases", ">TPA bills ₹", ">Bills ₹", ">Net, ours ₹"]
    cur = O.get(now, {})
    a, t = sm(cur.values())
    old = sorted((fy for fy in O if fy != now), reverse=True)
    oa, ot = sm([x for fy in old for x in O[fy].values()])
    h = "<div class=tp><h1>Receivable from DTH</h1><div class=np><a class='b g' href='/finance/lab/dthpay'>DTH payments</a><a class=b href='/finance/lab/discharge?tab=pend'>Patient list</a><button class=b onclick='window.print()'>Print</button></div></div>"
    h += tiles((("k", "This year, %s, ours" % now, a[2] + t[2], "%s cases, bills ₹%s" % (inr(a[0] + t[0]), inr(a[1] + t[1]))), ("", "Older years, ours", oa[2] + ot[2], "%s cases, bills ₹%s" % (inr(oa[0] + ot[0]), inr(oa[1] + ot[1])))))
    h += "<section><h2>This year, by month of the register</h2>" + table(["Month"] + hd, [("", line(esc(name(m)) if m else "No month", *sm([cur[m]]))) for m in sorted(cur, reverse=True)] + [("to", line("This year", a, t))]) + "</section>"
    h += "<section><h2>Old pendency, before this April</h2>" + table(["Year"] + hd, [("", line("<a href='/finance/lab/discharge?fy=%s&amp;tab=pend'>%s</a>" % (esc(fy), esc(fy) or "No year"), *sm(O[fy].values()))) for fy in old] + [("to", line("Old pendency", oa, ot))]) + "</section>"
    last = [r[0] for r in c.execute("SELECT DISTINCT paid_month FROM admissions WHERE source='excel'")] if J.has(c, "admissions") else []
    last = [x for x in (re.match(r"^([A-Z][a-z]{2})-(\d\d)$", LD.mon_text(v)) for v in last) if x and x.group(1) in LD.MON]
    last = max(((int(x.group(2)), LD.MON.index(x.group(1)) + 1) for x in last), default=None)
    n_all, n_done = pay().progress(c)
    h += "<div class=sm>From the discharge Excel and the discharges after it. A case leaves this list when it is marked as paid under DTH payments: %d of the Excel's %d unpaid cases checked so far.%s</div>" % (n_done, n_all, (" The last paid month written in the Excel is %s 20%02d." % (MON[last[1] - 1], last[0]) if last else ""))
    return shell("DTH receivable", "/due", h)


def settings(c, u):
    t = J.today()[:7]
    ms = [("0000-00", "Every month, from the start")] + [(m, "From " + name(m) + " on") for m in [step(t, 1)] + months()[::-1]]
    op = "".join("<option value='%s'%s>%s</option>" % (k, " selected" if k == t else "", w) for k, w in ms)

    def one(key, w, unit, hint):
        was = "; ".join("%s%s" % (("₹%g" % v if unit == "₹" else "%g%%" % v), "" if a == "0000-00" else " from " + name(a)) for a, v in dated(key))
        return ("<section><h2>%s</h2><div class=sm>%s Now: %s.</div><div class=f><label>%s<input id='v_%s' inputmode=decimal value='%g' style='width:120px'></label><label>It counts<select id='m_%s'>%s</select></label><button class='b g' onclick=\"sv('%s')\">Save</button></div></section>"
                % (w, hint, esc(was), "₹ for one test" if unit == "₹" else "Per cent", key, figure(key, t), key, op, key))
    h = "<div class=tp><h1>Settings</h1></div><div id=say role=status class=sm></div>"
    h += one(K_SUGAR, "Sugar test", "₹", "What one Ayushman sugar test brings the lab.") + one(K_DTH, "What DTH keeps of its bills", "%", "The rest is the lab's.") + one(K_PCT, "Staff, collection charge", "%", "On our own tests, of the price the patient was booked at, less the patient's discount.")
    cs, i = "", 0
    for i, x in enumerate(centres()):
        was = "; ".join("%g%%%s" % (v, "" if a == "0000-00" else " from " + name(a)) for a, v in sorted(x["p"]))
        cs += ("<div style='border-top:1px solid #DDE4E4;padding-top:10px'><b>%s</b> <span class=sm>%s%s</span><div class=f style='margin-top:6px'><label>Its name on the statement<input id='cn%d' maxlength=80 value='%s' placeholder='Name of the clinic or centre'></label><label>Per cent<input id='cp%d' inputmode=decimal value='%g' style='width:90px'></label>"
               "<label>It counts<select id='cm%d'>%s</select></label><button class='b g' onclick=\"cen(%d,%s,1,this)\">%s</button>%s</div></div>") % (
                   esc(x["k"][4:] if x["k"].startswith("ref:") else x["k"]), "" if x["on"] else "Not used. ", esc(was), i, esc(x["n"]), i, pct_of(x, t), i, op, i, esc(json.dumps(x["k"])), "Save" if x["on"] else "Use it",
                   "<button class=b onclick=\"cen(%d,%s,0,this)\">Stop</button>" % (i, esc(json.dumps(x["k"]))) if x["on"] else "")
    h += ("<section id=centres><h2>Clinics, centres and hospitals that collect for us</h2><div class=sm>Each one's per cent on our own tests, of the price the patient was booked at, less the patient's discount. The statement is made out to the name you write.</div>%s"
          "<div style='border-top:1px solid #DDE4E4;padding-top:10px'><b>Add another</b><div class=f style='margin-top:6px'><label>Name of the clinic or centre<input id=an maxlength=80></label><label>The doctor's name its samples carry in Labmate<input id=ar maxlength=60 placeholder='Dr …'></label><button class='b g' onclick=\"po({add:document.getElementById('an').value,ref:document.getElementById('ar').value},this)\">Add</button></div></div></section>") % cs
    on = shared()
    h += "<section><h2>Who sees these pages</h2><div class=f><span>%s</span><button class=b onclick=\"po({share:%d})\">%s</button></div></section>" % ("You and Dr Bhawna." if on else "Only you.", 0 if on else 1, "Only me" if on else "Show them to Dr Bhawna too")
    h += PO + "<script>function sv(k){po({key:k,value:document.getElementById('v_'+k).value,from:document.getElementById('m_'+k).value})}function cen(i,k,on,el){po({centre:k,on:on,name:document.getElementById('cn'+i).value,pct:document.getElementById('cp'+i).value,from:document.getElementById('cm'+i).value},el)}</script>"
    return shell("Settings", "/settings", h)


def put_centre(j):
    """The centres' setting with one changed or added, or None (something is missing)."""
    cs = centres()
    if "add" in j:
        n, ref = str(j.get("add") or "").strip()[:80], _doc(str(j.get("ref") or "").strip()[:60])
        if len(n) < 3 or len(ref) < 5 or MINE_RX.match(ref) or ref == "Self" or J.centre_of_ref(ref) or any(x["k"] == "ref:" + ref for x in cs):
            return None
        cs.append({"k": "ref:" + ref, "n": n, "p": [["0000-00", 50]], "on": 1})
        return json.dumps(cs, ensure_ascii=False)
    x = next((x for x in cs if x["k"] == j.get("centre")), None)
    if not x:
        return None
    x["on"] = 1 if str(j.get("on")) == "1" else 0
    if x["on"]:
        a = str(j.get("from") or "")
        try:
            v = round(float(str(j.get("pct")).strip()), 2)
        except ValueError:
            v = -1
        if not 0 <= v <= 100 or not re.match(r"^(0000-00|20\d\d-(0[1-9]|1[0-2]))$", a):
            return None
        x["n"] = str(j.get("name") or "").strip()[:80]
        if v != [w for b, w in sorted(x["p"]) if a >= b][-1]:              # a new per cent, from that month on
            x["p"] = [["0000-00", v]] if a == "0000-00" else [y for y in x["p"] if y[0] < a] + [[a, v]]
    return json.dumps(cs, ensure_ascii=False)


def say_line(j, u):
    """One tap on one patient's charge: out, own (rupees, '' = as worked out), drop ('1' or ''), staff (a name or ''). Only the charge: the patient's line is never touched."""
    bks = [str(x) for x in (j["lines"] if isinstance(j.get("lines"), list) else [j.get("line") or ""])]
    k, v = str(j.get("kind") or ""), str(j.get("value") if j.get("value") is not None else "").strip()
    if not 0 < len(bks) <= 1000 or len(bks) > 1 and k != "place":
        return jsonify(ok=False, error="Not saved: tick fewer patients at a time."), 400
    if k in ("out", "own") and v:
        try:
            v = "%g" % round(float(v.replace(",", "")), 2)
            if not 0 <= float(v) <= 100000:
                raise ValueError
        except ValueError:
            return jsonify(ok=False, error="Please type the rupees as a number."), 400
    elif k == "place":
        v = v if v in ("centre", "lab") else ""
    elif k == "drop":
        v = "1" if v == "1" else ""
    elif k == "staff":
        if v and v not in staff_list():
            return jsonify(ok=False, error="That name is not on the list."), 400
    elif k not in ("out", "own"):
        return jsonify(ok=False, error="Not saved."), 400
    c = J.con()
    try:
        for bk in bks:
            s, _b, ref = bk.partition("|")
            r = c.execute("SELECT company FROM bills WHERE source=? AND refno=? AND cancelled=0", (s, ref)).fetchone()
            if not r or W._co_tag(r[0])[0]:
                return jsonify(ok=False, error="This bill is not among the lab's patients."), 400
        ensure(c)
        c.executemany("INSERT INTO lab_month_line (bkey, kind, value, who, at) VALUES (?,?,?,?,?)", [(bk, k, v, u, J.stamp()) for bk in bks])
        c.commit()
    finally:
        c.close()
    return jsonify(ok=True)


def do():
    u = LS.user()
    j = request.get_json(silent=True) if request.is_json else None
    if not isinstance(j, dict):
        return jsonify(ok=False, error="JSON only"), 415
    if not LS.is_owner(u):
        return jsonify(ok=False, error="Only Dr Manoj can do this."), 403
    if "line" in j or "lines" in j:
        return say_line(j, u)
    if "dth" in j:                                                         # S1760
        try:
            c = J.con()
            try:
                no = DM.save(c, j, u, J.stamp(), J.today()[:7])
            finally:
                c.close()
        except Exception:                                                  # noqa: BLE001
            return jsonify(ok=False, error="Not saved. Please try again in a minute."), 503
        return (jsonify(ok=False, error=no), 400) if no else jsonify(ok=True)
    if "share" in j:
        key, val = K_SHARE, "1" if str(j["share"]) == "1" else "0"
    elif "staff" in j:
        n = re.sub(r"[^\w .\u0900-\u097F-]", "", str(j["staff"] or "")).strip()[:40]
        if len(n) < 2 or n.lower() in [x.lower() for x in staff_list()]:
            return jsonify(ok=False, error="Please type a name that is not on the list yet."), 400
        key, val = K_STAFF, ",".join([x for x in str(LS.setting(K_STAFF, "") or "").split(",") if x.strip()] + [n])
    elif "centre" in j or "add" in j:
        key, val = K_CEN, put_centre(j)
        if val is None:
            return jsonify(ok=False, error="Please write the name of the clinic or centre, the doctor's name as Labmate has it, and a per cent from 0 to 100."), 400
    else:
        key, a = str(j.get("key") or ""), str(j.get("from") or "")
        if key not in DEF or not re.match(r"^(0000-00|20\d\d-(0[1-9]|1[0-2]))$", a):
            return jsonify(ok=False, error="Not saved: the month or the setting is not known."), 400
        try:
            v = round(float(str(j.get("value")).strip()), 2)
        except ValueError:
            v = -1
        if not 0 <= v <= (10000 if key == K_SUGAR else 100):
            return jsonify(ok=False, error="Please type a number%s." % ("" if key == K_SUGAR else " from 0 to 100")), 400
        xs = {a: v} if a == "0000-00" else dict([x for x in dated(key) if x[0] < a] + [(a, v)])            # a change from a month on replaces every later one
        val = ",".join("%s=%g" % x for x in sorted(xs.items()))
    import lab_tools as LT                                                 # noqa: PLC0415 -- keeps who, when and what it was
    try:
        c = J.con()
        try:
            LT.keep(c, key, val, u)
        finally:
            c.close()
    except Exception:                                                      # noqa: BLE001
        return jsonify(ok=False, error="The settings could not be opened just now."), 503
    return jsonify(ok=True)


# ------------------------------------------------------------------------------------------------------------ Excel
def book(sheets, fn):
    return Response(LD.xlsx_bytes(sheets), mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", headers={"Cache-Control": "no-store", "Content-Disposition": "attachment; filename=%s" % fn})


def year_x(c, u):
    fy, _h = fy_arg()
    Y, left, of = year_of(c, fy)
    if left:
        return reading("/year", left, of)
    sh = LD._Sheet("Year %s" % fy, [18] + [14] * 14)
    hd = ("Month", "Billed", "Discount", "Lab work, net", "Collection charges", "DTH bills", "DTH net, ours", "Sugar tests", "Sugar", "Net revenue", "Of it my patients", "Cash", "UPI by the bank", "UPI entered")
    sh.add([(x, LD.B) for x in hd])
    rows = [[x["lab"]["ch"], x["lab"]["di"], x["lab_net"], x["chg"]["cen"] + x["chg"]["staff"], x["dth_bills"], x["dth_net"], sum(x["sugar"]), x["sugar_net"], x["net"], x["mine"]["net"], x["cash"], x["upi"], x["upi_in"]] for x in Y]
    for x, r in zip(Y, rows):
        sh.add([(name(x["m"]), LD.B)] + [(v, 0 if i == 6 else LD.AM) for i, v in enumerate(r)])
    sh.add([("Year so far", LD.B)] + [(round(sum(r[i] for r in rows), 2), LD.BAM) for i in range(13)])
    sh.add([(NOT_YET, 0)])
    return book([sh], "NK_year_%s.xlsx" % fy)


def patients_x(c, u):
    m, s = month_arg(), (request.args.get("s") or "")[:80]
    D, left = days(c, span(m))
    if left:
        return reading("/patients", left, len(span(m)), m)
    rs, _who = pick(month(D, m), s)
    sh = LD._Sheet(name(m), [12, 9, 30, 10, 26, 50, 11, 11, 11, 11, 11, 11, 11])
    sh.add([(x, LD.B) for x in ("Date", "Lab No.", "Patient", "Age/Sex", "Sent by", "Tests", "Billed", "Discount", "Net", "Cash", "UPI", "Due", "DTH a/c")])
    for r in rs:
        sh.add([(LD.as_date(r["day"]), LD.DT), (r["no"], 0), (r["name"], LD.B), (r["as"], 0), (r["ref"], 0), (r["t"], 0)] + [(r[k], LD.AM) for k in ("ch", "di", "net", "ca", "u", "du", "dth")])
    t = tally(rs)
    sh.add([("Total", LD.B)] + [(None, 0)] * 5 + [(t[k], LD.BAM) for k in ("ch", "di", "net", "ca", "u", "du", "dth")])
    return book([sh], "NK_patients_%s.xlsx" % m)


def frame(fn, own=False):
    def w():
        u = LS.user()
        if not (LS.is_owner(u) if own else may(u)):
            return closed()
        try:
            c = J.con()
        except Exception:                                                  # noqa: BLE001
            return shell("Monthly accounts", "", "<section><h2>The lab's data could not be read just now.</h2><div class=sm>Please try again in a minute.</div></section>", code=503)
        try:
            return fn(c, u)
        finally:
            c.close()
    w.__name__ = "m" + fn.__name__
    return w


def attach(bp, fin_db_getter=None):
    """Called by lab_door.py, the last: it reads the day as every earlier module has left it."""
    if LS._fin_db is None and fin_db_getter is not None:
        LS._fin_db = fin_db_getter
    for p, fn, own in (("", revenue, False), ("/year", year, False), ("/year.xlsx", year_x, False), ("/work", work, False), ("/patients", patients, False), ("/patients.xlsx", patients_x, False), ("/charges", charges_page, False), ("/charges.xlsx", charges_x, False), ("/charge", charge_page, False), ("/bill", bill_page, False), ("/collected", collected, True), ("/due", due, False), ("/settings", settings, True)):
        bp.add_url_rule(BASE + p, "s1517_" + fn.__name__, frame(fn, own))
    bp.add_url_rule(BASE + "/do", "s1517_do", do, methods=["POST"])
    try:
        import lab_expense as X                                            # noqa: PLC0415
        bp.add_url_rule(BASE + "/expense", "s1746_expense", X.api, methods=["POST"])
    except Exception as ex:                                                # noqa: BLE001 -- the accounts open without it
        print("lab_month: S1746 lab_expense NOT mounted: %r" % (ex,), file=sys.stderr)
    try:
        import lab_dashboard as DB                                         # noqa: PLC0415 -- S1757
        DB.attach(bp)
    except Exception as ex:                                                # noqa: BLE001 -- the accounts open without it
        print("lab_month: S1757 lab_dashboard NOT mounted: %r" % (ex,), file=sys.stderr)
    assert io is not None
    return bp

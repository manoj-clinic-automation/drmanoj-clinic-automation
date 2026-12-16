#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_activity.py -- S1363_LAB_ACTIVITY_WATCH (NK Pathology, session 709, 15-Dec-2026). His "Build" 11:47 on mock-up v2
(canvas RGJRxtPVq6sSz6s6Pqz45r, "Labmate activity watch"): "everything is for me and Dr Bhawna for now".

Labmate's activity log (Lab_moniter) is already on this server, every line, in lab.db's lm_activity (lab_reader S1204,
append only; a line Labmate drops is marked gone_at, a line whose values change keeps its first values and is marked
altered_at). This file reads it and says, for each line, WHO the patient is and WHAT EXACTLY was done -- by laying the
line beside the one before it for the same bill (tests and money at each moment are on every line).

Labmate's own 15 codes (its Action details panel, photographed by him 15-Dec 11:31):
  Patient  A Add . M Modified . D Deleted . BR Booking Amount Reduce
  Report   SR Saved . MR Modified . DR Deleted . P Print . DP Duplicate print
  Receipt  RA Add . RM Modified . CR Change receipt amount . RC Canceled . RD Deleted
  CP Change password

  GET  /finance/lab/activity?d=YYYY-MM-DD[&login=..&act=..]   the owner page (English)  -- the owner, Dr Bhawna
  GET  /finance/lab/api/activity?d=                           the day's counts as JSON     -- the same
  POST /finance/lab/api/activity_mark {k, v: ok|check}        "We did it -- OK" / "Not us -- check"

At once (phone, both of them): D . DR . RD . RC . CR . BR . CP; money cut after the report was printed; money received
reduced; a Labmate log line of the last 3 days that vanished or changed. Each stays red until one of them taps.
Evening list (one push at 20:30): discount 50 % or more (100 % named), a report printed 3+ times, work before 10:00 or
from 21:00, billing / receipts under a login that is not the staff's (BHA, MGR), a bill changed before print.

Phone alerts by cron every 2 minutes (python3 lab_activity.py push): the parent's ring_common.push_user through
lab_alerts._push (read only, not changed); every push carries url = the exact line. The very first run only marks what
is there. Switches: /root/labdata/_off/PUSH_OFF (all lab pushes) and /root/labdata/_off/ACTIVITY_PUSH_OFF (these).
Settings (finance, optional): lab.activity.logins (default bhawna; the owner always) . lab.activity.staff (AAR,REC)
. lab.activity.names (AAR=Staff (shared login),BHA=Dr Bhawna,MGR=Dr Manoj) . lab.activity.hours (10-21).
Writes ONLY its own two tables in lab.db: lab_act_mark, lab_act_sent. Labmate's tables are only READ.
"""
import datetime as dt
import json
import os
import re
import sqlite3
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import lab_journey as J                                                    # noqa: E402

KIT = "S1363_LAB_ACTIVITY_WATCH"                # + S1387 + S1390 + S1391 + S1393 + S1395_LAB_ACTIVITY_CARDS_TABLE (15-Dec-2026)
PAGE = "/finance/lab/activity"
API = "/finance/lab/api/activity"
API_MARK = "/finance/lab/api/activity_mark"
API_MARK_MANY = "/finance/lab/api/activity_mark_many"      # S1395: OK all shown
TABLE = "/finance/lab/activity/table"                     # S1395: every flagged change, filtered
SOURCE = "labpc"
OFF_ALL = os.path.join(J.LAB_HOME, "_off", "PUSH_OFF")
OFF_OWN = os.path.join(J.LAB_HOME, "_off", "ACTIVITY_PUSH_OFF")
LOG_DAYS = 3                     # a vanished / changed log line counts when it was written in the last 3 days
LOG_BATCH = 5                    # more than this many at once = one summary push (Labmate trimming its own log)
WAIT_DAYS = 90                   # S1387, his word 18:55: unanswered red lines go back about three months on the page
EVENING = (20, 30)
DP_MANY = 3
SCHEMA = (
    "CREATE TABLE IF NOT EXISTS lab_act_mark (akey TEXT PRIMARY KEY, verdict TEXT NOT NULL, who TEXT, at TEXT)",
    "CREATE TABLE IF NOT EXISTS lab_act_sent (pkey TEXT PRIMARY KEY, who TEXT, at TEXT, sent INTEGER, failed INTEGER)",
)

CODES = [("A", "Bill", "Add"), ("M", "Bill", "Modified"), ("D", "Bill", "Deleted"), ("BR", "Bill", "Booking amount reduce"),
         ("SR", "Report", "Saved"), ("MR", "Report", "Modified"), ("DR", "Report", "Deleted"), ("P", "Report", "Print"),
         ("DP", "Report", "Duplicate print"), ("RA", "Receipt", "Add"), ("RM", "Receipt", "Modified"),
         ("CR", "Receipt", "Change receipt amount"), ("RC", "Receipt", "Canceled"), ("RD", "Receipt", "Deleted"),
         ("CP", "Other", "Change password")]
NAME = dict((c, (g, n)) for c, g, n in CODES)
RED_ACTS = {"D": "Bill deleted", "DR": "Report deleted", "RD": "Receipt deleted", "RC": "Receipt cancelled",
            "CR": "Receipt amount changed", "BR": "Booking amount reduced", "CP": "Labmate password changed"}
MONEY_ACTS = ("A", "M", "D", "BR", "RA", "RM", "CR", "RC", "RD")
CODE_RE = re.compile(r"G\d\d(?:S\d\d(?:T\d\d)?)?")


def ensure(c):
    for s in SCHEMA:
        c.execute(s)
    c.commit()


# ------------------------------------------------------------------------------------------------ settings
def _words(v):
    out = []
    for w in str(v or "").split(","):
        w = w.strip()
        if w and w not in out:
            out.append(w)
    return out


def owner_logins():
    return [w.lower() for w in _words(J.setting_fin("darpan.owners", "") or "manoj")]


def viewer_logins():
    return [w.lower() for w in _words(J.setting_fin("lab.activity.logins", "") or "bhawna")]


def push_logins():
    out = []
    for u in owner_logins() + viewer_logins():
        if u not in out:
            out.append(u)
    return out


def staff_logins():
    return set(w.upper() for w in _words(J.setting_fin("lab.activity.staff", "") or "AAR,REC"))


def login_names():
    d = {"AAR": "Staff (shared login)", "BHA": "Dr Bhawna", "MGR": "Dr Manoj"}
    for w in _words(J.setting_fin("lab.activity.names", "")):
        if "=" in w:
            k, v = w.split("=", 1)
            if k.strip():
                d[k.strip().upper()] = v.strip()
    return d


def hours():
    try:
        a, b = str(J.setting_fin("lab.activity.hours", "") or "10-21").split("-", 1)
        return int(a), int(b)
    except (TypeError, ValueError):
        return 10, 21


# ------------------------------------------------------------------------------------------------ reading
def ro(path=None):
    p = path or J.LAB_DB
    c = sqlite3.connect("file:%s?mode=ro" % p, uri=True, timeout=20)
    c.execute("PRAGMA busy_timeout=20000")
    return c


COLS = ("source", "id", "at", "login", "pc", "act", "refno", "bill_date", "srlno", "p_charge", "disc", "net", "receipt",
        "bal", "printed", "booked_test", "gone_at", "altered_at")


def _row(r):
    d = dict(zip(COLS, r))
    d["act"] = str(d["act"] or "").strip().upper()
    d["login"] = str(d["login"] or "").strip().upper()
    d["at"] = str(d["at"] or "")
    return d


def _sel():
    return "SELECT %s FROM lm_activity" % ", ".join(COLS)


def day_rows(c, day, source=SOURCE):
    if not J.has(c, "lm_activity"):
        return []
    return [_row(r) for r in c.execute(_sel() + " WHERE source=? AND at LIKE ? ORDER BY at, id", (source, day + "%"))]


def before(c, row):
    """Every earlier line of the same bill, oldest first."""
    if not row.get("refno"):
        return []
    return [_row(r) for r in c.execute(_sel() + " WHERE source=? AND refno=? AND id<? ORDER BY id",
                                       (row["source"], row["refno"], row["id"]))]


def _f(v):
    try:
        return float(v or 0)
    except (TypeError, ValueError):
        return 0.0


def _truthy(v):
    return str(v or "").strip().lower() in ("true", "yes", "1", "-1", "y")


def test_names(c):
    try:
        names, _days = J.test_master(c)
        return names
    except Exception:                                                      # noqa: BLE001
        return {}


SHORT = {"COMPLETE HAEMOGRAM": "CBC", "CBC": "CBC", "HAEMOGLOBIN": "Hb", "ESR (WGN)": "ESR", "ESR": "ESR",
         "BLOOD UREA": "Urea", "UREA": "Urea", "SERUM CREATININE": "Creatinine", "CREATININE": "Creatinine",
         "S.G.P.T": "SGPT", "SGPT": "SGPT", "S.G.O.T": "SGOT", "SGOT": "SGOT", "SERUM URIC ACID": "Uric acid",
         "URIC ACID": "Uric acid", "SERUM IONIC CALCIUM": "Ionic Ca", "R.A.FACTOR": "RA factor", "RA.FACTOR": "RA factor",
         "RA FACTOR": "RA factor", "C-REACTIVE PROTEIN": "CRP", "CRP": "CRP", "VIT B12": "B12", "VITAMIN B12": "B12",
         "VITAMIN D": "Vit D", "VIT D": "Vit D", "HBA1C": "HbA1c", "SERUM CHOLESTEROL": "Cholesterol",
         "LIPID PROFILE": "Lipid profile", "THYROID PROFILE": "Thyroid", "UR/M": "Urine R/M", "URINE R/M": "Urine R/M",
         "URINE CULTURE": "Urine culture", "BLOOD SUGAR FASTING": "Sugar F", "BLOOD SUGAR PP": "Sugar PP",
         "BLOOD SUGAR RANDOM": "Sugar R", "LIVER FUNCTION TEST": "LFT", "KIDNEY FUNCTION TEST": "KFT"}


def short(name):
    """S1393: a test's everyday name -- COMPLETE HAEMOGRAM -> CBC, R.A.FACTOR (QUANTITATIVE) -> RA factor."""
    n = re.sub(r"\s+", " ", str(name or "")).strip()
    base = re.sub(r"\s*\((?:QUANT|QUAL)[A-Z]*\)?\s*$", "", n, flags=re.I).strip() or n
    for k in (n.upper(), base.upper(), re.sub(r"\s*\(.*$", "", n).strip().upper()):
        if k in SHORT:
            return SHORT[k]
    b = re.sub(r"^(?:SERUM|BLOOD|S\.)\s+", "", base, flags=re.I).strip() or base
    if b.upper() in SHORT:
        return SHORT[b.upper()]
    if b.isupper() and len(b) > 5:
        b = " ".join(w.capitalize() if len(w) > 4 and w.isalpha() else w for w in b.split())
    return b


def tests(c, s):
    """Labmate's booked-test text -> a list of names (codes named from the masters; other text kept as written)."""
    s = str(s or "").strip()
    if not s:
        return []
    codes = CODE_RE.findall(s)
    if codes:
        names = test_names(c)
        out = []
        for x in codes:
            if x.startswith("G99"):
                continue
            n = short(names.get(x) or x)
            if n not in out:
                out.append(n)
        return out
    return [short(w.strip()) for w in re.split(r"[,;|]+", s) if w.strip()]


def _tt(xs, n=6):
    xs = list(xs)
    return ", ".join(xs[:n]) + (" and %d more" % (len(xs) - n) if len(xs) > n else "")


_PT = {}


def patient(c, source, refno):
    key = (source, refno)
    if key in _PT:
        return _PT[key]
    p = {"name": "", "age": "", "sex": "", "ref": "", "lab_no": "", "date": "", "phone4": "", "clinic_id": "",
         "known": False}
    if refno and J.has(c, "bills"):
        cs = J.cols(c, "bills")
        sel = "name, age, sex, refby, company, srlno, bill_date, raw" + (", clinic_id" if "clinic_id" in cs else "")
        r = c.execute("SELECT %s FROM bills WHERE source=? AND refno=?" % sel, (source, refno)).fetchone()
        if r:
            p.update(known=True, name=str(r[0] or "").strip(), age=str(r[1] or "").strip(), sex=str(r[2] or "").strip(),
                     ref=str(r[3] or "").strip() or str(r[4] or "").strip(), lab_no=str(r[5] or "").strip(),
                     date=str(r[6] or "")[:10])
            if len(r) > 8 and r[8]:
                p["clinic_id"] = str(r[8]).strip()
            try:
                raw = json.loads(r[7] or "{}")
            except (ValueError, TypeError):
                raw = {}
            for k, v in (raw.items() if isinstance(raw, dict) else []):
                if re.search(r"mob|phone|contact|cell", str(k), re.I):
                    dg = re.sub(r"\D", "", str(v or ""))
                    if len(dg) >= 10:
                        p["phone4"] = dg[-4:]
                        break
    _PT[key] = p
    return p


def patient_text(p, row=None):
    """'Ramesh Kumar · 54 M · phone …4821 · Dr Bhatia · lab no. 1847, 15-12' -- the phone never in full."""
    if not p.get("known"):
        bits = ["Patient not in our copy"]
        if row and row.get("srlno"):
            bits.append("lab no. %s" % row["srlno"])
        return " · ".join(bits)
    bits = [p["name"] or "No name"]
    ag = " ".join(x for x in (p["age"], (p["sex"] or "")[:1].upper()) if x)
    if ag:
        bits.append(ag)
    if p["phone4"]:
        bits.append("phone …%s" % p["phone4"])
    elif p["clinic_id"]:
        bits.append("ID %s" % p["clinic_id"])
    if p["ref"]:
        bits.append(p["ref"])
    if p["lab_no"]:
        bits.append("lab no. %s%s" % (p["lab_no"], (", " + J.dm(p["date"])) if p["date"] else ""))
    return " · ".join(bits)


def _money(a, b, label):
    if abs(_f(a) - _f(b)) < 0.5:
        return None
    return "%s %s → %s" % (label, J.inr(a), J.inr(b))


def describe(c, row, prev, prints=0):
    """What exactly was done, in plain words, from this line and the one before it for the same bill."""
    act = row["act"]
    now_t = tests(c, row.get("booked_test"))
    was_t = tests(c, prev.get("booked_test")) if prev else []
    net, rec = _f(row.get("net")), _f(row.get("receipt"))
    if act == "A":
        s = "Bill made" + (" — %s" % _tt(now_t) if now_t else "") + ", %s" % J.inr(net)
        if _f(row.get("disc")) >= 0.5:
            s += " after a discount of %s" % J.inr(row.get("disc"))
        return s + ("; %s received" % J.inr(rec) if rec >= 0.5 else "; nothing received yet")
    if act == "D":
        s = "The whole bill removed" + (" — %s" % _tt(now_t or was_t) if (now_t or was_t) else "") + ", %s" % J.inr(
            net or (prev or {}).get("net"))
        r = rec or _f((prev or {}).get("receipt"))
        return s + ("; %s had been received" % J.inr(r) if r >= 0.5 else "")
    if act == "CP":
        return "Labmate password changed for this login"
    if act in ("SR", "MR", "DR", "P", "DP"):
        verb = {"SR": "Report saved", "MR": "Report changed", "DR": "Report deleted", "P": "Report printed",
                "DP": "Report printed again"}[act]
        s = verb + (" — %s" % _tt(now_t) if now_t else "")
        if act == "DP" and prints >= 2:
            s += " (printed %d times so far)" % prints
        return s
    parts = []
    if prev:
        add = [x for x in now_t if x not in was_t]
        gone = [x for x in was_t if x not in now_t]
        if add:
            parts.append("%s added" % _tt(add))
        if gone:
            parts.append("%s removed" % _tt(gone))
        for a, b, lab in ((prev.get("disc"), row.get("disc"), "discount"), (prev.get("net"), row.get("net"), "bill"),
                          (prev.get("receipt"), row.get("receipt"), "received")):
            m = _money(a, b, lab)
            if m:
                parts.append(m)
    head = {"M": "Bill changed", "BR": "Booking amount reduced", "RA": "Money received", "RM": "Receipt changed",
            "CR": "Receipt amount changed", "RC": "Receipt cancelled", "RD": "Receipt deleted"}.get(act, NAME.get(
                act, ("", act or "Unknown action"))[1])
    if act == "RA" and not parts:
        parts.append("%s received in all" % J.inr(rec))
    if not parts:
        parts.append("tests same, amount same" if prev else "bill %s, received %s" % (J.inr(net), J.inr(rec)))
    elif prev and not any(p.endswith(" added") or p.endswith(" removed") for p in parts) and act in ("M", "BR"):
        parts.append("tests same")
    return head + " — " + "; ".join(parts)


def _hm(at):
    return str(at or "")[11:16]


def _printed_before(row, prev, earlier):
    if prev and _truthy(prev.get("printed")):
        return True
    return any(e["act"] in ("P", "DP") for e in earlier)


RED_MAYBE = ("M", "RM", "BR", "CR")              # a change of money that may be red against the line before it


def prev_bill(earlier):
    """S1393: the last BILL or RECEIPT line before this one -- a print or report line's test field holds results."""
    for e in reversed(earlier or []):
        if e["act"] in MONEY_ACTS:
            return e
    return None


def _reduced(a, b):
    """S1393: money went down from line a to line b -- bill lower, discount higher or less received."""
    if not a or not b:
        return False
    return (_f(b.get("net")) < _f(a.get("net")) - 0.5 or _f(b.get("disc")) > _f(a.get("disc")) + 0.5
            or _f(b.get("receipt")) < _f(a.get("receipt")) - 0.5)


def _red_of(r, prev, earlier, nxt=None, now=None):
    """S1387: why a line is red (None when not) -- the one rule for the page, the pushes and the console line.
    S1393 (his word 20:01): prev is the previous BILL line; a booking amount reduced (BR) or a receipt amount changed
    (CR) is red only when the money actually goes down -- on the line itself or, for BR, on the next bill line (or,
    with none after it, in the bill as Labmate has it now)."""
    red = RED_ACTS.get(r["act"])
    if r["act"] == "BR" and not (_reduced(prev, r) or _reduced(r, nxt) or (nxt is None and _reduced(r, now))):
        red = None
    if r["act"] == "CR" and not (prev and _f(r.get("receipt")) < _f(prev.get("receipt")) - 0.5):
        red = None
    if prev and r["act"] in RED_MAYBE:
        cut = (_f(r.get("net")) < _f(prev.get("net")) - 0.5 or _f(r.get("disc")) > _f(prev.get("disc")) + 0.5)
        rec_down = _f(r.get("receipt")) < _f(prev.get("receipt")) - 0.5
        if cut and _printed_before(r, prev, earlier):
            red = "Money cut after the report was printed"
        elif rec_down and not red:
            red = "Money received reduced"
    return red


def _red_rows(c, day_from, day_to, source=SOURCE):
    """S1390: (row, its earlier lines or [] , why red) for every red line from day_from to day_to -- one read of the log."""
    if not J.has(c, "lm_activity"):
        return
    codes = sorted(set(RED_ACTS) | set(RED_MAYBE))
    q = (_sel() + " WHERE source=? AND at>=? AND at<? AND act IN (%s) ORDER BY at, id" % ",".join("?" * len(codes)))
    hi = (dt.date.fromisoformat(day_to) + dt.timedelta(days=1)).isoformat()
    for rr in c.execute(q, [source, day_from, hi] + codes).fetchall():
        r = _row(rr)
        if r["act"] not in RED_ACTS and r["act"] not in RED_MAYBE:
            continue
        earlier = before(c, r) if r["act"] in RED_MAYBE else []
        red = _red_of(r, prev_bill(earlier), earlier, *_br_ctx(c, r))
        if red:
            yield r, earlier, red


def _br_ctx(c, r):
    """S1393: (the next bill line, the bill now) for a BR line; (None, None) for any other."""
    if r["act"] != "BR":
        return None, None
    nx = after(c, r)
    return nx, (bill_now(c, r["source"], r["refno"]) if nx is None else None)


def red_keys(c, day_from, day_to, source=SOURCE):
    """S1387: {day: [keys of its red lines]} for day_from <= day <= day_to -- one read of the log, no patient looked up."""
    out = {}
    for r, _e, _red in _red_rows(c, day_from, day_to, source):
        out.setdefault(r["at"][:10], []).append("row|%s|%s" % (r["source"], r["id"]))
    return out


def _line(c, r, earlier):
    """S1390: one log line as the page shows it -- its patient and what was done (red and evening filled by the caller)."""
    prev = prev_bill(earlier)                                             # S1393: against the previous bill line
    prints = sum(1 for e in earlier if e["act"] in ("P", "DP")) + (1 if r["act"] in ("P", "DP") else 0)
    p = patient(c, r["source"], r["refno"])
    what = describe(c, r, prev, prints)
    if r["act"] == "BR" and what.endswith("tests same, amount same"):
        nx, now = _br_ctx(c, r)
        if nx is not None and _reduced(r, nx):
            what = "Booking amount reduced — %s (next bill entry %s)" % ("; ".join(_diff(c, r, nx)), _hm(nx["at"]))
        elif nx is None and now and _reduced(r, now):
            what = "Booking amount reduced — %s (the bill as Labmate has it now)" % "; ".join(_diff(c, r, now))
    return {"key": "row|%s|%s" % (r["source"], r["id"]), "id": r["id"], "at": r["at"], "hm": _hm(r["at"]),
            "login": r["login"], "pc": str(r.get("pc") or ""), "act": r["act"], "refno": r["refno"],
            "who": patient_text(p, r) if r["refno"] else "No patient — a login action", "what": what, "red": None,
            "eve": [], "_row": r, "_prev": prev}


def after(c, row):
    """S1391: the next BILL or RECEIPT line of the same bill, or None. S1392: never a report or print line -- their
    test field holds results, not the booked tests."""
    if not row.get("refno"):
        return None
    codes = list(MONEY_ACTS)
    r = c.execute(_sel() + " WHERE source=? AND refno=? AND id>? AND act IN (%s) ORDER BY id LIMIT 1" % ",".join(
        "?" * len(codes)), [row["source"], row["refno"], row["id"]] + codes).fetchone()
    return _row(r) if r else None


def bill_now(c, source, refno):
    """S1391: the bill as Labmate has it now (our copy of its bill table), or None."""
    if not refno or not J.has(c, "bills"):
        return None
    cs = J.cols(c, "bills")
    want = [x for x in ("p_charge", "disc", "net", "receipt", "bal", "cancelled") if x in cs]
    if not want:
        return None
    r = c.execute("SELECT %s FROM bills WHERE source=? AND refno=?" % ", ".join(want), (source, refno)).fetchone()
    d = dict(zip(want, r)) if r else None
    if d and all(d.get(k) is None for k in ("p_charge", "net", "receipt")):
        return None                                                        # our copy holds no money for it
    return d


def _money_line(d):
    bits = []
    if _f(d.get("p_charge")) >= 0.5:
        bits.append("charges %s" % J.inr(d.get("p_charge")))
    bits.append("discount %s" % J.inr(d.get("disc")))
    bits.append("bill %s" % J.inr(d.get("net")))
    bits.append("received %s" % J.inr(d.get("receipt")))
    if d.get("bal") is not None:
        bits.append("balance %s" % J.inr(d.get("bal")))
    return " · ".join(bits)


def _diff(c, a, b):
    """the tests and money that differ from line a to b, in words."""
    parts = []
    ta, tb = tests(c, a.get("booked_test")), tests(c, b.get("booked_test"))
    if "booked_test" in b and tb:
        add = [x for x in tb if x not in ta]
        gone = [x for x in ta if x not in tb]
        if add:
            parts.append("%s added" % _tt(add))
        if gone:
            parts.append("%s removed" % _tt(gone))
    for k, lab in (("disc", "discount"), ("net", "bill"), ("receipt", "received"), ("bal", "balance")):
        if k in b and b.get(k) is not None:
            m = _money(a.get(k), b.get(k), lab)
            if m:
                parts.append(m)
    return parts


def detail(c, ln):
    """S1391 / S1393 (his word 20:01: the card short): one line only, and only when the bill as Labmate has it now
    differs from the line -- 'Labmate now: bill ... received ... balance ...'."""
    r = ln.get("_row")
    if not r or not r.get("refno"):
        return []
    now = bill_now(c, r["source"], r["refno"])
    if not now:
        return []
    gone = _truthy(now.get("cancelled")) and str(now.get("cancelled")) not in ("0", "")
    same = all(abs(_f(now.get(k)) - _f(r.get(k))) < 0.5 for k in ("net", "disc", "receipt") if now.get(k) is not None)
    if same and not gone:
        return []
    bits = ["bill %s" % J.inr(now.get("net"))]
    if _f(now.get("disc")) >= 0.5:
        bits.append("discount %s" % J.inr(now.get("disc")))
    bits.append("received %s" % J.inr(now.get("receipt")))
    if now.get("bal") is not None:
        bits.append("balance %s" % J.inr(now.get("bal")))
    return ["Labmate now: %s%s" % (" · ".join(bits), " · CANCELLED" if gone else "")]


def analyse(c, day, source=SOURCE):
    """The day: every line with its patient and what was done; the red lines; the evening list; counts by login."""
    rows = day_rows(c, day, source)
    lo, hi = hours()
    staff = staff_logins()
    lines, red, eve = [], [], []
    seen_disc, dp_n = set(), {}
    for r in rows:
        earlier = before(c, r)
        prev = prev_bill(earlier)                                         # S1393: the previous BILL line
        ln = _line(c, r, earlier)                                         # S1390: one builder, the page and the old days
        # red: Labmate's own serious actions (S1387: one rule, _red_of, shared with red_keys)
        ln["red"] = _red_of(r, prev, earlier, *_br_ctx(c, r))
        if prev and r["act"] == "M" and not ln["red"]:
            cut = (_f(r.get("net")) < _f(prev.get("net")) - 0.5 or _f(r.get("disc")) > _f(prev.get("disc")) + 0.5)
            if (cut or tests(c, r.get("booked_test")) != tests(c, prev.get("booked_test"))
                    or abs(_f(r.get("net")) - _f(prev.get("net"))) >= 0.5) and not _printed_before(r, prev, earlier):
                ln["eve"].append("Bill changed before print")
        # evening
        pc_, ds = _f(r.get("p_charge")), _f(r.get("disc"))
        if r["act"] in ("A", "M") and pc_ >= 0.5 and r["refno"] not in seen_disc:
            if ds >= pc_ - 0.5 or (_f(r.get("net")) < 0.5 and ds >= 0.5):
                ln["eve"].append("Full discount (100 %)")
                seen_disc.add(r["refno"])
            elif ds >= 0.5 * pc_:
                ln["eve"].append("Discount of %d %%" % int(round(100 * ds / pc_)))
                seen_disc.add(r["refno"])
        if r["act"] in ("P", "DP") and r["refno"]:
            dp_n[r["refno"]] = dp_n.get(r["refno"], 0) + 1
            if dp_n[r["refno"]] == DP_MANY:
                ln["eve"].append("Report printed %d times today" % DP_MANY)
        try:
            h = int(_hm(r["at"])[:2])
            if h < lo or h >= hi:
                ln["eve"].append("Work %s %02d:00" % ("before" if h < lo else "from", lo if h < lo else hi))
        except ValueError:
            pass
        if r["login"] and r["login"] not in staff and r["act"] in MONEY_ACTS:
            ln["eve"].append("Billing under %s — to confirm" % r["login"])
        lines.append(ln)
        if ln["red"]:
            red.append(ln)
        if ln["eve"]:
            eve.append(ln)
    counts = {}
    for ln in lines:
        counts.setdefault(ln["login"] or "?", {}).setdefault(ln["act"], 0)
        counts[ln["login"] or "?"][ln["act"]] += 1
    return {"day": day, "lines": lines, "red": red, "eve": eve, "counts": counts}


def log_changes(c, since_day, source=SOURCE):
    """Labmate log lines of the last LOG_DAYS days that Labmate no longer has, or whose values changed."""
    if not J.has(c, "lm_activity"):
        return []
    out = []
    for r in c.execute(_sel() + " WHERE source=? AND at>=? AND (gone_at IS NOT NULL OR altered_at IS NOT NULL)"
                       " ORDER BY id", (source, since_day)):
        d = _row(r)
        kind = "gone" if d["gone_at"] else "alt"
        earlier = before(c, d)
        p = patient(c, d["source"], d["refno"])
        out.append({"key": "%s|%s|%s" % (kind, d["source"], d["id"]), "id": d["id"], "at": d["at"], "hm": _hm(d["at"]),
                    "login": d["login"], "pc": str(d.get("pc") or ""), "act": d["act"], "refno": d["refno"],
                    "who": patient_text(p, d), "red": "A Labmate log line vanished" if kind == "gone"
                    else "A Labmate log line was changed",
                    "what": "Labmate's own log line of %s %s (%s · %s) is %s. Our copy keeps it as it was." % (
                        J.dm(d["at"][:10]), d["hm"] if "hm" in d else _hm(d["at"]), d["act"],
                        describe(c, d, earlier[-1] if earlier else None),
                        "no longer in Labmate" if kind == "gone" else "different in Labmate now"), "eve": []})
    return out


def marks(c):
    if not J.has(c, "lab_act_mark"):
        return {}
    return dict((k, (v, w, a)) for k, v, w, a in c.execute("SELECT akey, verdict, who, at FROM lab_act_mark"))


def waiting(c, today=None):
    """Red lines of the last WAIT_DAYS days (before today) not yet answered, oldest first. S1387: the days are found by
    red_keys (one read of the log); only a day with an unanswered red line is read in full."""
    today = today or J.today()
    m = marks(c)
    out = []
    d0 = dt.date.fromisoformat(today)
    lo = (d0 - dt.timedelta(days=WAIT_DAYS)).isoformat()
    hi = (d0 - dt.timedelta(days=1)).isoformat()
    for r, earlier, red in _red_rows(c, lo, hi):                         # S1390: only the open lines are built
        if "row|%s|%s" % (r["source"], r["id"]) in m:
            continue
        ln = _line(c, r, earlier if r["act"] in RED_MAYBE else before(c, r))
        ln["red"] = red
        out.append(ln)
    return out


def today_open(c, today=None):
    """S1387: today's red lines not yet answered -- the count on his Command console (lab_due.read)."""
    today = today or J.today()
    m = marks(c)
    return [k for k in red_keys(c, today, today).get(today, []) if k not in m]


def mark(c, key, verdict, who):
    if verdict not in ("ok", "check", "undo"):
        raise ValueError("ok, check or undo")
    if not re.fullmatch(r"(?:row|gone|alt)\|[a-z]{3,10}\|\d{1,12}", str(key or "")):
        raise ValueError("not a line of the log")
    ensure(c)
    if verdict == "undo":
        c.execute("DELETE FROM lab_act_mark WHERE akey=?", (key,))
    else:
        c.execute("INSERT OR REPLACE INTO lab_act_mark (akey, verdict, who, at) VALUES (?,?,?,?)",
                  (key, verdict, who, J.stamp()))
    c.commit()


def day_json(c, day):
    a = analyse(c, day)
    m = marks(c)
    return {"ok": True, "day": day, "n": len(a["lines"]), "red_n": sum(1 for x in a["red"] if x["key"] not in m),
            "eve_n": len(a["eve"]), "counts": a["counts"], "url": "%s?d=%s" % (PAGE, day)}


# ------------------------------------------------------------------------------------------------ the push tick (cron)
def _push(user, payload):
    import lab_alerts as LA                                                # noqa: PLC0415  (its _push: the stub, ring_common)
    return LA._push(user, payload)


def _payload(title, body, url, tag):
    return {"kind": "lab", "title": title, "body": body, "url": url, "tag": tag, "ttl": 3600, "renotify": True,
            "requireInteraction": True, "ts": int(dt.datetime.now().timestamp() * 1000)}


def wanted(c, now=None):
    now = now or J.now()
    today = now.date().isoformat()
    yday = (now.date() - dt.timedelta(days=1)).isoformat()
    m = marks(c)
    out = []
    users = push_logins()
    for day in (yday, today):
        for ln in analyse(c, day)["red"]:
            if ln["key"] in m:
                continue
            for u in users:
                out.append(("act|%s|%s" % (ln["key"], u), u, _payload(
                    "Labmate: %s" % ln["red"], "%s · %s · %s %s" % (ln["who"], ln["what"], ln["login"], ln["hm"]),
                    "%s?d=%s#k%s" % (PAGE, day, ln["id"]), "lab-act-%s" % ln["id"])))
    since = (now.date() - dt.timedelta(days=LOG_DAYS)).isoformat()
    logs = [x for x in log_changes(c, since) if x["key"] not in m]
    if len(logs) > LOG_BATCH:
        for u in users:
            out.append(("logs|%s|%d|%s" % (today, len(logs), u), u, _payload(
                "Labmate's log: %d lines vanished or changed" % len(logs), "Lines of the last %d days -- tap to see each"
                % LOG_DAYS, "%s?d=%s#log" % (PAGE, today), "lab-act-log")))
    else:
        for ln in logs:
            for u in users:
                out.append(("act|%s|%s" % (ln["key"], u), u, _payload("Labmate: %s" % ln["red"], "%s · %s" % (
                    ln["who"], ln["what"]), "%s?d=%s#log" % (PAGE, today), "lab-act-log-%s" % ln["id"])))
    if (now.hour, now.minute) >= EVENING:
        n = len(analyse(c, today)["eve"])
        if n:
            for u in users:
                out.append(("eve|%s|%s" % (today, u), u, _payload(
                    "Lab: today's evening list", "%d line%s to look at — discounts, reprints, late work, billing under"
                    " other logins" % (n, "" if n == 1 else "s"), "%s?d=%s#evening" % (PAGE, today), "lab-act-eve")))
    seen, uniq = set(), []
    for w in out:
        if w[0] not in seen:
            seen.add(w[0])
            uniq.append(w)
    return uniq


def tick(lab_path=None, now=None):
    if os.path.exists(OFF_ALL) or os.path.exists(OFF_OWN):
        print("%s activity push: OFF" % J.stamp())
        return {"ok": True, "off": True}
    c = J.con(lab_path)
    try:
        ensure(c)
        _PT.clear()
        first = c.execute("SELECT COUNT(*) FROM lab_act_sent").fetchone()[0] == 0
        sent = marked = 0
        for k, u, p in wanted(c, now):
            if c.execute("SELECT 1 FROM lab_act_sent WHERE pkey=?", (k,)).fetchone():
                continue
            if first:
                c.execute("INSERT INTO lab_act_sent (pkey, who, at, sent, failed) VALUES (?,?,?,0,0)", (k, u, J.stamp()))
                marked += 1
                continue
            try:
                a, b = _push(u, p)
            except Exception as ex:                                        # noqa: BLE001
                print("%s activity push to %s failed: %s" % (J.stamp(), u, type(ex).__name__))
                continue
            c.execute("INSERT INTO lab_act_sent (pkey, who, at, sent, failed) VALUES (?,?,?,?,?)",
                      (k, u, J.stamp(), int(a or 0), int(b or 0)))
            sent += 1
        if first:
            c.execute("INSERT OR IGNORE INTO lab_act_sent (pkey, who, at, sent, failed) VALUES ('seed','cron',?,0,0)",
                      (J.stamp(),))
        c.commit()
        if sent or marked or first:
            print("%s activity push: sent %d, marked %d (first run %s)" % (J.stamp(), sent, marked, first))
        return {"ok": True, "sent": sent, "marked": marked, "first": first}
    finally:
        c.close()


# ------------------------------------------------------------------------------------------------ the page (flask)
def _web():
    import lab_staff as LS                                                 # noqa: PLC0415
    return LS


def may(u):
    LS = _web()
    return LS.is_owner(u) or (bool(u) and u in viewer_logins())


CSS = (".bd{max-width:1100px}.sec{margin:18px 0 8px;font-size:19px;font-weight:700}.mu{color:#5B6661;font-size:13px}"
       ".dn{display:flex;flex-wrap:wrap;gap:8px;margin:10px 0}.dn a{min-height:42px;display:inline-flex;align-items:center;"
       "padding:0 14px;border-radius:10px;border:1px solid #C9D7EC;background:#fff;color:#0b1f4b;text-decoration:none;"
       "font-weight:600}.dn a.on{background:#0b1f4b;color:#fff}.dn input{min-height:42px;border:1px solid #C9D7EC;"
       "border-radius:10px;padding:0 10px;font-size:15px}.rg{display:grid;grid-template-columns:repeat(auto-fill,"
       "minmax(280px,1fr));gap:12px}.rc{border:2px solid #e0115f;border-radius:12px;padding:12px;background:#fff;"
       "display:flex;flex-direction:column;gap:6px}.rc.done{border-color:#CDE5D3;background:#F4FAF5}.rc .t{display:flex;"
       "justify-content:space-between;gap:8px}.rc .t b{font-size:16px}.cd{background:#e0115f;color:#fff;border-radius:6px;"
       "padding:1px 8px;font-weight:700;font-size:13px;height:fit-content}.rc.done .cd{background:#2E7D3A}"
       ".bt{display:flex;gap:8px;flex-wrap:wrap}.bt button{min-height:44px;padding:0 12px;border-radius:10px;font-weight:600;"
       "font-size:14px;border:2px solid #0b1f4b;background:#fff;color:#0b1f4b}.bt button.p{background:#0b1f4b;color:#fff}"
       ".tw{overflow-x:auto;border:1px solid #E2E8E5;border-radius:12px;background:#fff}.tb{width:100%;border-collapse:"
       "collapse;font-size:14px}.tb td,.tb th{padding:8px 10px;border-bottom:1px solid #EEF1EF;text-align:left;"
       "vertical-align:top}.tb th{font-size:12px;color:#5B6661}.tb a{color:#0b1f4b}.lg{display:grid;grid-template-columns:"
       "repeat(2,minmax(0,1fr));gap:2px 14px;background:#F1F3F9;border-radius:12px;padding:12px 14px;font-size:14px}"
       ".lg b{grid-column:1/-1;margin-top:6px}.msg{min-height:20px;font-size:14px;margin:6px 0}"
       ".rc .dt{font-size:14px;color:#22302B;border-left:3px solid #E2E8E5;padding-left:8px}"
       "details.mo{border:1px solid #E2E8E5;border-radius:12px;background:#fff;margin:8px 0;padding:0 12px 10px}"
       "details.mo summary{min-height:46px;display:flex;align-items:center;font-weight:700;font-size:16px;cursor:pointer}"
       ".rg{grid-template-columns:repeat(auto-fill,minmax(310px,1fr))}"
       ".ac{background:#fff;border:1px solid #f1c4d4;border-radius:14px;overflow:hidden;display:flex;flex-direction:column}"
       ".ac.done{border-color:#CDE5D3}.ac .ah{background:#fdecf2;padding:10px 14px;display:flex;justify-content:space-between;"
       "align-items:center;gap:8px}.ac .ah b{color:#a10b45;font-size:15px}.ac.done .ah{background:#EDF7EF}"
       ".ac.done .ah b{color:#1f6b33}.ac .cd{background:#a10b45}.ac.done .cd{background:#1f6b33}"
       ".ac .ab{padding:10px 14px 12px;display:flex;flex-direction:column;gap:8px}"
       ".ac .am{color:#5b6478;font-size:12.5px;font-weight:500}.ac .ap{font-size:16px;color:#0b1f4b}"
       ".ac .ap span{font-weight:500;color:#5b6478;font-size:13px}.ac .adr{color:#5b6478;font-size:13px;margin-top:-6px}"
       ".ac .ax{background:#fff4e0;border-radius:10px;padding:9px 11px;display:flex;flex-direction:column;gap:3px}"
       ".ac .al,.ac .al2{color:#7a4a00;font-size:12px;font-weight:700;letter-spacing:.02em}.ac .al2{color:#5b6478;"
       "text-transform:uppercase;margin-bottom:4px}.ac .av{color:#5a3600;font-size:15px;font-weight:600;line-height:1.45}"
       ".ac .as{color:#1f6b33;font-size:12.5px;font-weight:600}.ac .anw{color:#5b6478;font-size:12.5px}"
       ".ac .tg{display:grid;grid-template-columns:auto 1fr;gap:2px 8px;align-items:baseline;font-size:13.5px}"
       ".ac .tt{color:#5b6478;font-weight:600;white-space:nowrap}.ac .tw2 i{color:#5b6478;font-style:normal}"
       ".ac .fl{color:#a10b45;font-weight:700}.ac .abt{display:grid;grid-template-columns:1fr 1fr;gap:8px}"
       ".ac .abt button{min-height:44px;border-radius:10px;border:2px solid #0b1f4b;background:#fff;color:#0b1f4b;"
       "font-weight:600;font-size:15px}.ac .abt button.p{background:#0b1f4b;color:#fff}"
       ".ac .amk{color:#1f6b33;font-weight:600;font-size:14px}.ac .amk.ck{color:#a10b45}"
       ".fl2{display:flex;flex-wrap:wrap;gap:6px;margin:6px 0}.fl2 a{min-height:44px;display:inline-flex;align-items:center;"
       "padding:0 14px;border-radius:22px;border:1.5px solid #0b1f4b;background:#fff;color:#0b1f4b;text-decoration:none;"
       "font-size:13.5px}.fl2 a.on{background:#0b1f4b;color:#fff}.fl2.lg2 a{border-radius:12px;min-height:48px;font-size:14.5px}"
       ".fl3{display:flex;flex-wrap:wrap;gap:8px;align-items:flex-end;margin:6px 0}.fl3 label{display:flex;flex-direction:column;"
       "gap:3px;font-size:12px;color:#4a5570}.fl3 input,.fl3 select{min-height:42px;border:1px solid #c9d2ea;border-radius:9px;"
       "padding:0 10px;font-size:14px;background:#fff}.fl3 button{min-height:42px;padding:0 16px;border-radius:9px;border:0;"
       "background:#0b1f4b;color:#fff;font-weight:600}.lbl{color:#4a5570;font-size:12px;font-weight:700;letter-spacing:.02em;"
       "margin-top:10px}.at2 td{vertical-align:top}.at2 .r1{color:#5a3600;font-weight:600}.at2 .r2{color:#1f6b33;"
       "font-size:12px;font-weight:600}.at2 .r3{color:#a10b45;font-size:12px;font-weight:700}.at2 .r4{color:#5b6478;"
       "font-size:12px}.at2 .mb{display:flex;gap:6px}.at2 .mb button{min-height:40px;padding:0 12px;border-radius:8px;"
       "border:1.5px solid #0b1f4b;background:#fff;color:#0b1f4b;font-weight:600}.at2 .mb button.p{background:#0b1f4b;"
       "color:#fff}")

JS = ("function amark(k,v,el){var m=document.getElementById('msg');el.disabled=true;fetch('%s',{method:'POST',"
      "headers:{'Content-Type':'application/json'},credentials:'same-origin',body:JSON.stringify({k:k,v:v})})"
      ".then(function(r){return r.json().then(function(j){return [r.status,j]})}).then(function(x){if(x[0]==200&&x[1].ok)"
      "{if(m){m.textContent='Saved'}setTimeout(function(){location.reload()},500)}else{if(m){m.textContent=x[1].message||"
      "'Not saved'}el.disabled=false}}).catch(function(){if(m){m.textContent='Not saved — no connection'}el.disabled=false})}"
      % API_MARK
      + "function amany(el){var ks=[].map.call(document.querySelectorAll('[data-wk]'),function(e){return e.getAttribute('data-wk')});"
      "if(!ks.length)return;if(!el.getAttribute('data-arm')){el.setAttribute('data-arm','1');el.setAttribute('data-t',el.textContent);"
      "el.textContent='Tap again to mark '+ks.length+' as OK';setTimeout(function(){el.removeAttribute('data-arm');"
      "el.textContent=el.getAttribute('data-t')},6000);return}var m=document.getElementById('msg');el.disabled=true;"
      "fetch('%s',{method:'POST',headers:{'Content-Type':'application/json'},credentials:'same-origin',"
      "body:JSON.stringify({keys:ks,v:'ok'})}).then(function(r){return r.json().then(function(j){return [r.status,j]})})"
      ".then(function(x){if(x[0]==200&&x[1].ok){if(m){m.textContent='Saved '+x[1].n}setTimeout(function(){location.reload()},500)}"
      "else{if(m){m.textContent=x[1].message||'Not saved'}el.disabled=false}}).catch(function(){if(m){m.textContent="
      "'Not saved — no connection'}el.disabled=false})}" % API_MARK_MANY)


def _e(s):
    return _web().esc(s)


def _page(title, body, code=200):
    LS = _web()
    hd = LS.header(title, sub="Labmate's own log, read every 2 minutes", back="/portal/").replace(
        "‹ वापस", "‹ Back")
    r = LS.shell(title, hd + "<div class='bd'>%s</div>" % body, code, "en")
    r.set_data(r.get_data(as_text=True).replace("</style>", CSS + "</style>", 1).replace("</script>", JS + "</script>", 1))
    return r



# ================================================================================ S1395: the phone card and the table
FULL = {"M": "Bill modified", "BR": "Booking amount reduced", "CR": "Receipt amount changed", "D": "Bill deleted",
        "DR": "Report deleted", "RC": "Receipt cancelled", "RD": "Receipt deleted", "CP": "Labmate password changed",
        "RM": "Receipt modified", "RA": "Money received", "A": "Bill made", "LOG": "Labmate's own log altered"}
CODE_ORDER = ("M", "BR", "CR", "D", "DR", "RC", "RD", "CP")
STAGE = {"print": "after the report was printed", "values": "after values, before print", "none": "before values"}
STAGE_SHORT = {"print": "After print", "values": "After values, before print", "none": "Before values"}
DEG_RX = re.compile(r"\b(?:M\.?\s?B\.?\s?B\.?\s?S|M\.?\s?D|M\.?\s?S|D\.?\s?C\.?\s?H|D\.?\s?N\.?\s?B|D\.?\s?G\.?\s?O|"
                    r"F\.?\s?R\.?\s?C\.?\s?S|B\.?\s?A\.?\s?M\.?\s?S|B\.?\s?H\.?\s?M\.?\s?S|PH\.?\s?D|D\.?\s?ORTHO|"
                    r"M\.?\s?CH|D\.?\s?M)\.?(?=\s|,|$)", re.I)
KEEP_UP = {"DTH", "OPD", "IPD", "NK", "ICU", "ENT", "TPA", "PC", "II", "III", "IV"}


def _title(s):
    out = []
    for w in str(s or "").split():
        if w.upper() in KEEP_UP:
            out.append(w.upper())
        elif re.fullmatch(r"(?:[A-Za-z]\.)*[A-Za-z]\.?", w):
            out.append(w.upper())
        else:
            out.append(w[:1].upper() + w[1:].lower())
    return " ".join(out)


def nice_name(name):
    """'ZAHID HUSSAIN ( 4447)' -> 'Zahid Hussain' (an ID written into the name is shown once, beside it)."""
    n = re.sub(r"\(\s*[\w/-]*\d[\w/-]*\s*\)", " ", str(name or ""))
    return _title(re.sub(r"\s+", " ", n).strip()) or "No name"


def nice_doctor(ref):
    """'MANOJ KUMAR AGARWAL, M.B.B.S., M.S.' -> 'Dr Manoj Kumar Agarwal'; 'SELF' -> 'Self'; 'DTH OPD' stays."""
    r = str(ref or "").strip()
    if not r:
        return ""
    r = r.split(",")[0]
    r = DEG_RX.sub(" ", r)
    r = re.sub(r"^\s*DR\.?\s+", "", r, flags=re.I)
    r = re.sub(r"\s+", " ", r).strip(" .-")
    if not r:
        return ""
    if re.search(r"\b(SELF|OPD|IPD|DTH|HOSPITAL|CLINIC|NURSING|CENTRE|CENTER|LAB)\b", r, re.I):
        return _title(r)
    return "Dr " + _title(r)


def nice_pc(pc):
    p = str(pc or "").strip()
    if not p:
        return "—"
    if re.fullmatch(r"LAB-?PC", p, re.I):
        return "Lab PC"
    return _title(p.replace("-", " "))


def nice_day(iso):
    try:
        return dt.date.fromisoformat(str(iso)[:10]).strftime("%d %b")
    except ValueError:
        return str(iso or "")[:10]


def stage_of(earlier):
    acts = set(e["act"] for e in earlier or [])
    if acts & {"P", "DP"}:
        return "print"
    if acts & {"SR", "MR"}:
        return "values"
    return "none"


def _cap(x):
    return x[:1].upper() + x[1:] if x else x


def split_what(what):
    """'Bill changed — discount ₹0 → ₹400; bill ...; tests same' -> ('Bill changed', 'Discount ₹0 → ₹400 · Bill ...', True)."""
    w = str(what or "")
    head, _, rest = w.partition(" — ")
    parts = [x.strip() for x in rest.split("; ") if x.strip()] if rest else []
    same = any(x.startswith("tests same") for x in parts)
    keep = []
    for x in parts:
        if x.startswith("tests same"):
            if x != "tests same":
                keep.append(_cap(x.replace("tests same, ", "")))
            continue
        keep.append(_cap(x))
    return head or w, " · ".join(keep), same


def _step(c, x, prevb):
    """one line of a bill's day, in plain words."""
    a = x["act"]
    if a == "A":
        t = tests(c, x.get("booked_test"))
        return "Bill made" + (" · %s" % _tt(t, 4) if t else "") + " · %s" % J.inr(x.get("net"))
    if a == "RA":
        got = _f(x.get("receipt")) - (_f(prevb.get("receipt")) if prevb else 0)
        return "%s received" % J.inr(got if got >= 0.5 else x.get("receipt"))
    if a in ("SR", "MR", "P", "DP", "DR", "D", "RC", "RD", "CP"):
        return {"SR": "Report values saved", "MR": "Report values changed", "P": "Report printed",
                "DP": "Report printed again", "DR": "Report deleted", "D": "Bill deleted", "RC": "Receipt cancelled",
                "RD": "Receipt deleted", "CP": "Labmate password changed"}[a]
    head, change, same = split_what(describe(c, x, prevb))
    if change in ("", "Amount same"):
        return head + " · no change"
    return head + " · " + change + (" · same tests" if same else "")


def bill_day(c, r, limit=12):
    """every line of this bill, oldest first: (time, words, login, flagged). Repeats of the same step fold into one."""
    if not r.get("refno"):
        return []
    rows = [_row(z) for z in c.execute(_sel() + " WHERE source=? AND refno=? ORDER BY id", (r["source"], r["refno"]))]
    out, prevb, d0 = [], None, str(r.get("at") or "")[:10]
    for x in rows:
        if x["act"] == "CP":
            continue
        words = _step(c, x, prevb)
        tm = _hm(x["at"]) if x["at"][:10] == d0 else "%s %s" % (nice_day(x["at"]), _hm(x["at"]))
        flag = x["id"] == r["id"]
        if out and out[-1][1].split(" ×")[0] == words and not flag and not out[-1][3] and out[-1][2] == x["login"]:
            n = int(out[-1][1].split(" ×")[1]) + 1 if " ×" in out[-1][1] else 2
            out[-1] = (out[-1][0], "%s ×%d" % (words, n), x["login"], False)
        else:
            out.append((tm, words, x["login"], flag))
        if x["act"] in MONEY_ACTS:
            prevb = x
    if len(out) > limit:
        fi = next((i for i, z in enumerate(out) if z[3]), len(out) - 1)
        keep = sorted(set(range(0, 2)) | set(range(max(2, fi - (limit - 4)), min(len(out), fi + 2))))
        cut = []
        for i in keep:
            if cut and i - cut[-1][0] > 1:
                cut.append((None, ("…", "…", "", False)))
            cut.append((i, out[i]))
        out = [z for _i, z in cut]
    return out


SHORTW = (("Bill made", "made"), ("Report values saved", "values"), ("Report values changed", "values changed"),
          ("Report printed again", "reprinted"), ("Report printed", "printed"), ("Report deleted", "report deleted"),
          ("Bill deleted", "deleted"), ("Receipt cancelled", "receipt cancelled"), ("Receipt deleted", "receipt deleted"),
          ("Booking amount reduced", "reduced"), ("Receipt amount changed", "receipt changed"), ("Bill changed", "changed"),
          ("Receipt changed", "receipt changed"))


def one_line(day):
    """'Made 10:15 · values 13:30 · printed 14:05 · changed 20:09'."""
    bits = []
    for tm, words, _lg, _f in day:
        if tm is None or words == "…":
            bits.append("…")
            continue
        w = words
        if "received" in words and not words.startswith("Bill"):
            w = words.split(" ×")[0].replace(" received", " in")
        else:
            for a, b in SHORTW:
                if words.startswith(a):
                    w = b + (" ×" + words.split(" ×")[1] if " ×" in words else "")
                    break
        bits.append("%s %s" % (w, tm))
    s = " · ".join(bits)
    return _cap(s)


def enrich(c, ln):
    """S1395: the card's parts -- patient, doctor, change, stage, the bill's day. Replaces S1391's detail lines."""
    r = ln.get("_row")
    if not r or not r.get("refno"):
        ln["v"] = None
        return []
    earlier = before(c, r)
    p = patient(c, r["source"], r["refno"])
    head, change, same = split_what(ln.get("what"))
    st = stage_of(earlier)
    idt = (p.get("clinic_id") or "") or (("…" + p["phone4"]) if p.get("phone4") else "")
    now = bill_now(c, r["source"], r["refno"])
    nowl = ""
    if now and r["act"] in MONEY_ACTS:
        diff = [k for k in ("net", "disc", "receipt") if now.get(k) is not None and abs(_f(now.get(k)) - _f(r.get(k))) >= 0.5]
        if diff:
            nowl = "Labmate now: bill %s · discount %s · received %s%s" % (
                J.inr(now.get("net")), J.inr(now.get("disc")), J.inr(now.get("receipt")),
                (" · balance %s" % J.inr(now.get("bal"))) if now.get("bal") is not None else "")
    day = bill_day(c, r)
    ln["v"] = {"name": nice_name(p.get("name")) if p.get("known") else "Patient not in our copy", "id": idt,
               "lab": p.get("lab_no") or r.get("srlno") or "", "date": nice_day(p.get("date") or r["at"]),
               "doctor": nice_doctor(p.get("ref")), "head": head, "change": change, "same": same, "stage": st,
               "day": day, "line": one_line(day), "now": nowl,
               "search": " ".join(str(x or "") for x in (p.get("name"), p.get("lab_no"), p.get("clinic_id"),
                                                          r.get("refno"), p.get("phone4"))).lower()}
    return []


def _card_old(ln, m):
    mk = m.get(ln["key"])
    if mk:
        state = "<div class='mu'>%s by %s, %s · <a href='#' onclick=\"amark('%s','undo',this);return false\">undo</a></div>" % (
            "OK — done by us" if mk[0] == "ok" else "Marked: not us, to check", _e(mk[1]), _e(str(mk[2])[11:16]),
            _e(ln["key"]))
        btn = ""
    else:
        state = ""
        btn = ("<div class='bt'><button class='p' onclick=\"amark('%s','ok',this)\">We did it — OK</button>"
               "<button onclick=\"amark('%s','check',this)\">Not us — check</button></div>" % (_e(ln["key"]), _e(ln["key"])))
    return ("<div class='rc%s' id='k%s'><div class='t'><b>%s</b><span class='cd'>%s</span></div><div><b>%s</b></div>"
            "<div>What was done: %s</div>%s<div class='mu'>Login %s · %s · %s %s</div>%s%s</div>" % (
                " done" if mk else "", ln["id"], _e(ln["red"]), _e(ln["act"] or "LOG"), _e(ln["who"]), _e(ln["what"]),
                "".join("<div class='dt'>%s</div>" % _e(x) for x in ln.get("detail") or []),
                _e(ln["login"] or "—"), _e(ln["pc"] or "—"), _e(J.dm(ln["at"][:10])), _e(ln["hm"]), state, btn))


def _marked(mk):
    nm = {"manoj": "Manoj", "bhawna": "Bhawna"}.get(str(mk[1] or ""), str(mk[1] or ""))
    return "%s · %s %s" % ("OK" if mk[0] == "ok" else "Check", nm, str(mk[2] or "")[11:16])


def _card(ln, m):
    """S1395: his card (20:17-20:38, canvas v5) -- pink band, login . PC . time, the patient, the amber change box with
    its stage, 'Same tests', the bill's day, OK / Check."""
    v = ln.get("v")
    if not v:                                                             # a login action or a log line: the same card, shorter
        hd, ch, _sm = split_what(ln.get("what"))
        if not ch:
            hd, ch = FULL.get(ln.get("act") or "", "What was done"), ln.get("what") or ""
        v = {"name": ln.get("who") or "", "id": "", "lab": "", "date": "", "doctor": "", "head": hd,
             "change": ch, "same": False, "stage": None, "day": [], "now": ""}
    mk = m.get(ln["key"])
    k = _e(ln["key"])
    if mk:
        foot = ("<div class='amk%s'>%s · <a href='#' onclick=\"amark('%s','undo',this);return false\">undo</a></div>" % (
            " ck" if mk[0] == "check" else "", _e(_marked(mk)), k))
    else:
        foot = ("<div class='abt'><button class='p' onclick=\"amark('%s','ok',this)\">OK</button>"
                "<button onclick=\"amark('%s','check',this)\">Check</button></div>" % (k, k))
    day = "".join("<span class='tt%s'>%s</span><span class='tw2%s'>%s%s</span>" % (
        " fl" if fl else "", _e(tm or ""), " fl" if fl else "", _e(w),
        ("" if fl or not lg else " <i>· %s</i>" % _e(lg)) if w != "…" else "") +
        ("" if not fl else "") for tm, w, lg, fl in v["day"])
    flagged = next((z for z in v["day"] if z[3]), None)
    if flagged and flagged[2]:
        day = day.replace("<span class='tw2 fl'>%s</span>" % _e(flagged[1]),
                          "<span class='tw2 fl'>%s · %s</span>" % (_e(flagged[1]), _e(flagged[2])), 1)
    return ("<div class='ac%s' id='k%s'><div class='ah'><b>%s</b><span class='cd'>%s</span></div><div class='ab'>"
            "<div class='am'>%s · %s · %s, %s</div>"
            "<div class='ap'><b>%s</b> <span>%s</span></div>%s"
            "<div class='ax'><div class='al'>%s%s</div>%s%s</div>%s"
            "%s%s</div></div>" % (
                " done" if mk else "", ln["id"], _e(ln["red"]), _e(ln["act"] or "LOG"),
                _e(ln["login"] or "—"), _e(nice_pc(ln["pc"])), _e(nice_day(ln["at"])), _e(ln["hm"]),
                _e(v["name"]), _e(" · ".join(x for x in (("(%s)" % v["id"]) if v["id"] else "", ("lab no %s" % v["lab"])
                                                         if v["lab"] else "", v["date"]) if x)),
                ("<div class='adr'>%s</div>" % _e(v["doctor"])) if v["doctor"] else "",
                _e(v["head"].upper()), (" · " + _e(STAGE[v["stage"]].upper())) if v.get("stage") else "",
                ("<div class='av'>%s</div>" % _e(v["change"])) if v["change"] else "",
                "<div class='as'>Same tests</div>" if v["same"] else "",
                ("<div class='anw'>%s</div>" % _e(v["now"])) if v["now"] else "",
                ("<div class='ad2'><div class='al2'>The bill's day</div><div class='tg'>%s</div></div>" % day) if day else "",
                foot))


def page():
    from flask import request                                              # noqa: PLC0415
    LS = _web()
    u = LS.user()
    if not may(u):
        return _page("Labmate activity", "<div class='err'>This page is not open for this login.</div>", 403)
    day = str(request.args.get("d") or J.today())[:10]
    try:
        dt.date.fromisoformat(day)
    except ValueError:
        day = J.today()
    f_login = str(request.args.get("login") or "").strip().upper()[:8]
    f_act = str(request.args.get("act") or "").strip().upper()[:3]
    try:
        c = ro()
    except Exception:                                                      # noqa: BLE001
        return _page("Labmate activity", "<div class='err'>The lab's data is not readable just now.</div>", 503)
    try:
        _PT.clear()
        a = analyse(c, day)
        m = marks(c)
        today = J.today()
        logs = [x for x in log_changes(c, (dt.date.fromisoformat(today) - dt.timedelta(days=LOG_DAYS)).isoformat())]
        old = waiting(c, day) if day == today else []
        for x in list(a["red"]) + list(old):                              # S1391: tests, money, the change, the bill now
            try:
                x["detail"] = enrich(c, x)                                # S1395: the card's parts
            except Exception:                                              # noqa: BLE001
                x["detail"], x["v"] = [], None
        names = login_names()
    finally:
        c.close()
    d0 = dt.date.fromisoformat(day)
    yd = (d0 - dt.timedelta(days=1)).isoformat()
    nx = (d0 + dt.timedelta(days=1)).isoformat()
    h = ["<div class='dn'><a class='%s' href='%s'>Today</a><a href='%s?d=%s'>‹ %s</a>%s"
         "<form method='get' action='%s' style='display:inline'><input type='date' name='d' value='%s' "
         "onchange='this.form.submit()' aria-label='Pick a day'></form><a href='%s'>All changes — table</a></div>" % (
             "on" if day == today else "", PAGE, PAGE, yd, _e(J.dm(yd)),
             ("<a href='%s?d=%s'>%s ›</a>" % (PAGE, nx, _e(J.dm(nx)))) if nx <= today else "", PAGE, day, TABLE),
         "<div class='msg' id='msg'></div>"]
    if f_login or f_act:
        rows = [x for x in a["lines"] if (not f_login or x["login"] == f_login) and (not f_act or x["act"] == f_act)]
        h.append("<div class='sec'>%s %s — %s, %d line%s</div><div class='mu'><a href='%s?d=%s'>‹ the whole day</a></div>" % (
            _e(names.get(f_login, f_login) if f_login else "Every login"), ("· " + _e(NAME.get(f_act, ("", f_act))[1]))
            if f_act else "", _e(J.dm(day)), len(rows), "" if len(rows) == 1 else "s", PAGE, day))
        h.append(_table(rows, names))
        return _page("Labmate activity", "".join(h))
    reds = a["red"]
    open_n = sum(1 for x in reds if x["key"] not in m)
    h.append("<div class='sec'>Sent to your phones at once · %d%s</div><div class='mu'>Bill, report or receipt deleted, a"
             " receipt cancelled or changed, booking amount reduced, a password changed, money cut after the report was"
             " printed. Each stays red until one of you taps.</div>" % (len(reds), (" (%d waiting)" % open_n)
                                                                         if open_n != len(reds) else ""))
    h.append("<div class='rg'>%s</div>" % "".join(_card(x, m) for x in reds) if reds else
             "<div class='mu' style='margin:8px 0'>Nothing on %s.</div>" % _e(J.dm(day)))
    if old:
        h.append(_older(old, m))
    if day == today and logs:
        h.append("<div class='sec' id='log'>Labmate's own log altered · %d</div><div class='mu'>Lines of the last %d days that"
                 " Labmate no longer shows, or that now read differently. Our copy keeps each as first seen.</div>"
                 "<div class='rg'>%s</div>" % (len(logs), LOG_DAYS, "".join(_card(x, m) for x in logs)))
    h.append("<div class='sec' id='evening'>On the evening list · %d</div><div class='mu'>Not urgent: one message at 20:30"
             " to you and Dr Bhawna.</div>" % len(a["eve"]))
    if a["eve"]:
        h.append("<div class='tw'><table class='tb'><tr><th>What</th><th>Patient</th><th>What was done exactly</th>"
                 "<th>Login · PC · time</th></tr>%s</table></div>" % "".join(
                     "<tr><td><b>%s</b></td><td>%s</td><td>%s</td><td>%s · %s · %s</td></tr>" % (
                         _e(" · ".join(x["eve"])), _e(x["who"]), _e(x["what"]), _e(x["login"] or "—"), _e(x["pc"] or "—"),
                         _e(x["hm"])) for x in a["eve"]))
    h.append("<div class='sec'>%s by login</div>" % ("Today" if day == today else _e(J.dm(day))))
    h.append(_counts(a["counts"], names, day))
    h.append("<div class='mu' style='margin-top:6px'>Tap a number to see each patient and what was done. The staff share"
             " one Labmate login, so Labmate cannot say which person — only which PC.</div>")
    h.append("<div class='sec'>Labmate's codes</div><div class='lg'>%s</div>" % "".join(
        ("<b>%s</b>" % g if i == 0 or CODES[i - 1][1] != g else "") + "<div>%s · %s</div>" % (cd, _e(n))
        for i, (cd, g, n) in enumerate(CODES)))
    return _page("Labmate activity", "".join(h))


def _older(old, m):
    """S1387: the lines still waiting from earlier days, back about three months -- newest month first, each month
    folded (the newest open), its days inside, newest first."""
    months = {}
    for x in old:
        months.setdefault(x["at"][:7], {}).setdefault(x["at"][:10], []).append(x)
    h = ["<div class='sec'>Still waiting from earlier days · %d</div><div class='mu'>The last %d days, newest first. Tap"
         " a month to open it.</div>" % (len(old), WAIT_DAYS)]
    for i, mo in enumerate(sorted(months, reverse=True)):
        days = months[mo]
        n = sum(len(v) for v in days.values())
        try:
            name = dt.date.fromisoformat(mo + "-01").strftime("%B %Y")
        except ValueError:
            name = mo
        body = "".join("<div class='mu' style='margin:10px 0 6px;font-weight:700'>%s · %d</div><div class='rg'>%s</div>" % (
            _e(J.dm(d)), len(days[d]), "".join(_card(x, m) for x in days[d])) for d in sorted(days, reverse=True))
        h.append("<details class='mo'%s><summary>%s · %d waiting</summary>%s</details>" % (
            " open" if i == 0 else "", _e(name), n, body))
    return "".join(h)


GROUPS = [("Bills made", ("A",)), ("Bills changed", ("M", "BR")), ("Reports saved · changed", ("SR", "MR")),
          ("Printed · again", ("P", "DP")), ("Deleted (bill · report · receipt)", ("D", "DR", "RD")),
          ("Receipts (add · change · cancel)", ("RA", "RM", "CR", "RC"))]


def _counts(counts, names, day):
    if not counts:
        return "<div class='mu'>No Labmate activity on this day.</div>"
    hd = "".join("<th>%s</th>" % _e(g) for g, _a in GROUPS)
    rows = []
    for lg in sorted(counts, key=lambda k: -sum(counts[k].values())):
        cells = []
        for _g, acts in GROUPS:
            bits = []
            for ac in acts:
                n = counts[lg].get(ac, 0)
                bits.append(("<a href='%s?d=%s&login=%s&act=%s'>%d</a>" % (PAGE, day, _e(lg), ac, n)) if n else "0")
            cells.append("<td>%s</td>" % " · ".join(bits))
        rows.append("<tr><td><b>%s</b><div class='mu'>%s</div></td>%s</tr>" % (_e(lg), _e(names.get(lg, "")), "".join(cells)))
    return "<div class='tw'><table class='tb'><tr><th>Login</th>%s</tr>%s</table></div>" % (hd, "".join(rows))


def _table(rows, names):
    if not rows:
        return "<div class='mu'>None.</div>"
    return "<div class='tw'><table class='tb'><tr><th>Time</th><th>Action</th><th>Patient</th><th>What was done</th>" \
           "<th>Login · PC</th></tr>%s</table></div>" % "".join(
               "<tr id='k%s'><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s · %s</td></tr>" % (
                   x["id"], _e(x["hm"]), _e("%s %s" % (x["act"], NAME.get(x["act"], ("", ""))[1])), _e(x["who"]),
                   _e(x["what"]), _e(x["login"] or "—"), _e(x["pc"] or "—")) for x in rows)


def api():
    from flask import jsonify, request                                     # noqa: PLC0415
    LS = _web()
    if not may(LS.user()):
        return jsonify(ok=False, message="not for this login"), 403
    day = str(request.args.get("d") or J.today())[:10]
    try:
        dt.date.fromisoformat(day)
        c = ro()
    except Exception:                                                      # noqa: BLE001
        return jsonify(ok=False, message="not readable just now"), 503
    try:
        _PT.clear()
        return jsonify(day_json(c, day)), 200
    finally:
        c.close()


def api_mark():
    from flask import jsonify, request                                     # noqa: PLC0415
    LS = _web()
    u = LS.user()
    if not may(u):
        return jsonify(ok=False, message="not for this login"), 403
    j = request.get_json(silent=True) or {}
    try:
        c = J.con()
    except Exception:                                                      # noqa: BLE001
        return jsonify(ok=False, message="not saved -- the lab's data is not writable just now"), 503
    try:
        mark(c, str(j.get("k") or ""), str(j.get("v") or ""), u)
    except ValueError as ex:
        return jsonify(ok=False, message=str(ex)), 400
    finally:
        c.close()
    return jsonify(ok=True), 200


def mark_many(c, keys, verdict, who):
    """S1395: one verdict on many lines (OK all shown); each key checked as mark() does; at most 500."""
    if verdict not in ("ok", "check"):
        raise ValueError("ok or check")
    keys = [str(k or "") for k in (keys or [])][:500]
    for k in keys:
        if not re.fullmatch(r"(?:row|gone|alt)\|[a-z]{3,10}\|\d{1,12}", k):
            raise ValueError("not a line of the log")
    ensure(c)
    at = J.stamp()
    for k in keys:
        c.execute("INSERT OR REPLACE INTO lab_act_mark (akey, verdict, who, at) VALUES (?,?,?,?)", (k, verdict, who, at))
    c.commit()
    return len(keys)


def api_mark_many():
    from flask import jsonify, request                                     # noqa: PLC0415
    LS = _web()
    u = LS.user()
    if not may(u):
        return jsonify(ok=False, message="not for this login"), 403
    j = request.get_json(silent=True) or {}
    try:
        c = J.con()
    except Exception:                                                      # noqa: BLE001
        return jsonify(ok=False, message="not saved -- the lab's data is not writable just now"), 503
    try:
        n = mark_many(c, j.get("keys") or [], str(j.get("v") or ""), u)
    except ValueError as ex:
        return jsonify(ok=False, message=str(ex)), 400
    finally:
        c.close()
    return jsonify(ok=True, n=n), 200


def table_rows(c, frm, to):
    """S1395: every flagged line from frm to to (newest first), each with its card's parts."""
    out = []
    for r, earlier, red in _red_rows(c, frm, to):
        ln = _line(c, r, earlier if r["act"] in RED_MAYBE else before(c, r))
        ln["red"] = red
        try:
            enrich(c, ln)
        except Exception:                                                  # noqa: BLE001
            ln["v"] = None
        out.append(ln)
    out.sort(key=lambda x: (x["at"], x["id"]), reverse=True)
    return out


def _q(base, **kw):
    from urllib.parse import urlencode                                     # noqa: PLC0415
    d = dict((k, v) for k, v in base.items() if v)
    for k, v in kw.items():
        if v:
            d[k] = v
        else:
            d.pop(k, None)
    return TABLE + ("?" + urlencode(d) if d else "")


def table_page():
    """S1395: /finance/lab/activity/table -- the login filter first, the codes with full forms, search, dates, status."""
    from flask import request                                              # noqa: PLC0415
    LS = _web()
    u = LS.user()
    if not may(u):
        return _page("Labmate activity — table", "<div class='err'>This page is not open for this login.</div>", 403)
    today = J.today()
    d0 = dt.date.fromisoformat(today)

    def _d(k, dflt):
        v = str(request.args.get(k) or "")[:10]
        try:
            dt.date.fromisoformat(v)
            return v
        except ValueError:
            return dflt
    frm = _d("from", (d0 - dt.timedelta(days=WAIT_DAYS)).isoformat())
    to = _d("to", today)
    if frm > to:
        frm, to = to, frm
    st = str(request.args.get("st") or "waiting").lower()
    st = st if st in ("waiting", "ok", "check", "all") else "waiting"
    f_login = str(request.args.get("login") or "").strip().upper()[:8]
    f_code = str(request.args.get("code") or "").strip().upper()[:4]
    q = str(request.args.get("q") or "").strip()[:60]
    base = {"from": frm if frm != (d0 - dt.timedelta(days=WAIT_DAYS)).isoformat() else "", "to": to if to != today else "",
            "st": st if st != "waiting" else "", "login": f_login, "code": f_code, "q": q}
    try:
        c = ro()
    except Exception:                                                      # noqa: BLE001
        return _page("Labmate activity — table", "<div class='err'>The lab's data is not readable just now.</div>", 503)
    try:
        _PT.clear()
        rows = table_rows(c, frm, to)
        m = marks(c)
        names = login_names()
    finally:
        c.close()

    def _st(x):
        mk = m.get(x["key"])
        return "waiting" if not mk else mk[0]
    ql = q.lower()
    pool = [x for x in rows if (st == "all" or _st(x) == st)
            and (not ql or ql in ((x.get("v") or {}).get("search") or "") or ql in str(x.get("refno") or "").lower())]
    by_login, by_code = {}, {}
    for x in pool:
        if not f_code or x["act"] == f_code:
            by_login[x["login"] or "?"] = by_login.get(x["login"] or "?", 0) + 1
        if not f_login or x["login"] == f_login:
            by_code[x["act"]] = by_code.get(x["act"], 0) + 1
    shown = [x for x in pool if (not f_login or x["login"] == f_login) and (not f_code or x["act"] == f_code)]
    h = ["<div class='dn'><a href='%s'>‹ The cards</a><a class='on' href='%s'>All changes — table</a></div>" % (PAGE, TABLE),
         "<div class='msg' id='msg'></div>",
         "<div class='mu'>Every flagged change from %s to %s, newest first. %d shown.</div>" % (
             _e(nice_day(frm)), _e(nice_day(to)), len(shown)),
         "<form class='fl3' method='get' action='%s'><label>Search<input type='text' name='q' value='%s' "
         "placeholder='Name, lab no, ID' style='width:200px'></label><label>From<input type='date' name='from' value='%s'>"
         "</label><label>To<input type='date' name='to' value='%s'></label><label>Status<select name='st'>%s</select>"
         "</label><input type='hidden' name='login' value='%s'><input type='hidden' name='code' value='%s'>"
         "<button type='submit'>Show</button></form>" % (
             TABLE, _e(q), frm, to, "".join("<option value='%s'%s>%s</option>" % (k, " selected" if k == st else "", n)
                                            for k, n in (("waiting", "Waiting"), ("ok", "OK"), ("check", "Check"),
                                                         ("all", "All"))), _e(f_login), _e(f_code))]
    logins = ["AAR", "BHA", "MGR"] + sorted(k for k in by_login if k not in ("AAR", "BHA", "MGR", "?"))
    h.append("<div class='lbl'>LOGIN</div><div class='fl2 lg2'><a class='%s' href='%s'>All logins · %d</a>%s</div>" % (
        "on" if not f_login else "", _e(_q(base, login="")), sum(by_login.values()), "".join(
            "<a class='%s' href='%s'><b>%s</b>&nbsp;· %s · %d</a>" % (
                "on" if f_login == lg else "", _e(_q(base, login=lg)), _e(lg), _e(names.get(lg, lg)), by_login.get(lg, 0))
            for lg in logins)))
    codes = list(CODE_ORDER) + sorted(k for k in by_code if k not in CODE_ORDER)
    h.append("<div class='lbl'>WHAT WAS DONE</div><div class='fl2'><a class='%s' href='%s'>All · %d</a>%s</div>" % (
        "on" if not f_code else "", _e(_q(base, code="")), sum(by_code.values()), "".join(
            "<a class='%s' href='%s'><b>%s</b>&nbsp;· %s · %d</a>" % (
                "on" if f_code == cd else "", _e(_q(base, code=cd)), _e(cd), _e(FULL.get(cd, NAME.get(cd, ("", cd))[1])),
                by_code.get(cd, 0)) for cd in codes)))
    if not shown:
        h.append("<div class='mu' style='margin:12px 0'>Nothing for this choice.</div>")
        return _page("Labmate activity — table", "".join(h))
    trs = []
    for x in shown[:500]:
        v = x.get("v") or {}
        mk = m.get(x["key"])
        k = _e(x["key"])
        mark_cell = ("<div class='%s'>%s</div>" % ("r2" if mk[0] == "ok" else "r3", _e(_marked(mk))) if mk else
                     "<div class='mb'><button class='p' onclick=\"amark('%s','ok',this)\">OK</button>"
                     "<button onclick=\"amark('%s','check',this)\">Check</button></div>" % (k, k))
        trs.append(
            "<tr%s><td>%s %s<div class='r4'>%s · %s</div></td><td><b style='color:#a10b45'>%s</b><div class='r4'>%s</div>"
            "</td><td><b>%s</b>%s<div class='r4'>%s</div></td><td><span class='r1'>%s</span>%s<div class='r3'>%s</div>"
            "<div class='r4'>%s</div></td><td>%s</td></tr>" % (
                "" if mk else " data-wk='%s'" % k, _e(nice_day(x["at"])), _e(x["hm"]), _e(x["login"] or "—"),
                _e(nice_pc(x["pc"])), _e(x["act"]), _e(x["red"]), _e(v.get("name") or x.get("who") or ""),
                (" (%s)" % _e(v["id"])) if v.get("id") else "",
                _e(" · ".join(z for z in (("lab no %s" % v["lab"]) if v.get("lab") else "", v.get("doctor") or "") if z)),
                _e(v.get("change") or (v.get("head") if v else x.get("what")) or ""),
                "<div class='r2'>Same tests</div>" if v.get("same") else "",
                _e(STAGE_SHORT.get(v.get("stage"), "")) if v else "", _e(v.get("line") or ""), mark_cell))
    h.append("<div class='tw'><table class='tb at2'><tr><th style='width:12%%'>When · login</th><th style='width:14%%'>"
             "Code</th><th style='width:22%%'>Patient</th><th style='width:35%%'>What changed</th><th style='width:17%%'>"
             "Your mark</th></tr>%s</table></div>" % "".join(trs))
    wn = sum(1 for x in shown[:500] if x["key"] not in m)
    if wn:
        h.append("<div style='margin:12px 0'><button style='min-height:44px;padding:0 16px;border-radius:10px;border:2px "
                 "solid #0b1f4b;background:#fff;color:#0b1f4b;font-weight:600' onclick='amany(this)'>OK all shown (%d)"
                 "</button></div>" % wn)
    return _page("Labmate activity — table", "".join(h))


def attach(bp, fin_db_getter=None):
    """Called by lab_door.py at import time."""
    LS = _web()
    if LS._fin_db is None and fin_db_getter is not None:
        LS._fin_db = fin_db_getter
    bp.add_url_rule(PAGE, "s1363_activity", page)
    bp.add_url_rule(API, "s1363_api_activity", api)
    bp.add_url_rule(API_MARK, "s1363_activity_mark", api_mark, methods=["POST"])
    bp.add_url_rule(API_MARK_MANY, "s1395_activity_mark_many", api_mark_many, methods=["POST"])   # S1395
    bp.add_url_rule(TABLE, "s1395_activity_table", table_page)                                    # S1395
    return bp


def main(argv):
    if len(argv) > 1 and argv[1] == "push":
        r = tick()
        return 0 if r.get("ok") else 1
    if len(argv) > 2 and argv[1] == "day":
        c = ro()
        try:
            a = analyse(c, argv[2])
            print("%s: %d lines, %d red, %d on the evening list" % (argv[2], len(a["lines"]), len(a["red"]), len(a["eve"])))
            print("by login and code: %s" % json.dumps(a["counts"], sort_keys=True))
        finally:
            c.close()
        return 0
    print("usage: lab_activity.py push | day YYYY-MM-DD   (counts only, no patient)")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))

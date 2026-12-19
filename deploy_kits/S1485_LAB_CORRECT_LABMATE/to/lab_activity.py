#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_activity.py -- the Labmate activity watch (NK Pathology). S1363, rewritten clean at S1398 (session 719, 16-Dec-2026:
consolidation only -- the same pages, marks, alerts and addresses; the layers of S1387-S1395 folded into one).

Labmate's activity log (Lab_moniter) is on this server, every line, in lab.db's lm_activity (lab_reader S1204, append
only; a line Labmate drops is marked gone_at, one whose values change keeps its first values and is marked altered_at).
This file says, for each line, WHO the patient is and WHAT EXACTLY was done, by laying the line beside the BILL line
before it (a print or report line's test field holds results, not the booked tests -- never compared).

  GET  /finance/lab/activity?d=YYYY-MM-DD[&login=..&act=..]   the cards, the evening list, counts by login
  GET  /finance/lab/activity/table?from=&to=&st=&login=&code=&q=   every flagged change, filtered
  GET  /finance/lab/api/activity?d=                           the day's counts as JSON
  POST /finance/lab/api/activity_mark {k, v: ok|check|undo}   one line
  POST /finance/lab/api/activity_mark_many {keys, v: ok|check}  OK all shown (at most 500)
  Open to the owner and to lab.activity.logins (Dr Bhawna); English.

THE ONE RED RULE (why_red): D . DR . RD . RC . CP always; BR and CR only when the money really goes down; M, RM, BR, CR
when money is cut after the report was printed, or money received goes down. A Labmate log line of the last 3 days that
vanished or changed is red too. Each waits until one of them taps; the page goes back about three months.
Evening list (one push at 20:30): discount 50 % or more, a report printed 3 times, work outside the hours, billing under
a login that is not the staff's, a bill changed before print.

THE READER: class Log -- one request's reads, each bill read once. The index lm_activity_bill (made here, in OUR lab.db)
is what keeps it fast: without it SQLite walked the whole log for every bill (S1398: 21 s -> 1 s on a live-size log);
lab_journey's entry_info / print_info use it too.
Alerts: cron every 2 minutes, python3 lab_activity.py push -> the parent's ring_common.push_user through
lab_alerts._push; the very first run only marks. Switches: /root/labdata/_off/PUSH_OFF . _off/ACTIVITY_PUSH_OFF.
Settings (finance, optional): lab.activity.logins (bhawna) . lab.activity.staff (AAR,REC) . lab.activity.names
(AAR=..,BHA=..,MGR=..) . lab.activity.hours (10-21). lab_due.py (his console line) reads ro(), J and today_open().
Writes ONLY its own tables lab_act_mark, lab_act_sent and that index. Labmate's rows are only READ.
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

KIT = "S1398_LAB_CONSOLIDATION"
PAGE = "/finance/lab/activity"
TABLE = "/finance/lab/activity/table"
API = "/finance/lab/api/activity"
API_MARK = "/finance/lab/api/activity_mark"
API_MARK_MANY = "/finance/lab/api/activity_mark_many"
SOURCE = "labpc"
OFF_ALL = os.path.join(J.LAB_HOME, "_off", "PUSH_OFF")
OFF_OWN = os.path.join(J.LAB_HOME, "_off", "ACTIVITY_PUSH_OFF")
LOG_DAYS = 3                     # a vanished / changed log line counts when it was written in the last 3 days
LOG_BATCH = 5                    # more than this many at once = one summary push (Labmate trimming its own log)
WAIT_DAYS = 90                   # unanswered red lines go back about three months
EVENING = (20, 30)
DP_MANY = 3
MANY_MAX = 500
KEY_RX = re.compile(r"(?:row|gone|alt)\|[a-z]{3,10}\|\d{1,12}")
INDEX = "CREATE INDEX IF NOT EXISTS lm_activity_bill ON lm_activity (source, refno, id)"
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
RED_MAYBE = ("M", "RM", "BR", "CR")              # a change of money: red or not against the bill line before it


def ensure(c):
    for s in SCHEMA:
        c.execute(s)
    if J.has(c, "lm_activity"):
        c.execute(INDEX)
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


def _f(v):
    try:
        return float(v or 0)
    except (TypeError, ValueError):
        return 0.0


def _truthy(v):
    return str(v or "").strip().lower() in ("true", "yes", "1", "-1", "y")


class Log:
    """One request's reading of lab.db: each bill's lines, each bill, each test text read once. Never shared."""

    def __init__(self, c):
        self.c = c
        self.on = J.has(c, "lm_activity")
        self._cols = [x for x in ("name", "age", "sex", "refby", "company", "srlno", "bill_date", "raw", "clinic_id",
                                  "p_charge", "disc", "net", "receipt", "bal") if x in J.cols(c, "bills")]
        self._names = None
        self._lines, self._bills, self._pat, self._tests = {}, {}, {}, {}
        self._named = {}

    def rows(self, where, args):
        out = [_row(r) for r in self.c.execute(_sel() + " WHERE " + where, args)] if self.on else []
        for r in out:                                                      # S1440: a plain re-save
            if r["act"] in MONEY_ACTS and r["refno"] and not str(r["booked_test"] or "").strip():
                r["booked_test"] = self._same_tests(r)
        return out

    def _same_tests(self, r):
        """S1440: Labmate leaves the test list blank when a bill is saved again without touching its tests (124 of 1,194
        bills in 90 days, the charge the same in every one): with the same charge, the list of the last line that has one."""
        k = (r["source"], r["refno"])
        if k not in self._named:
            self._named[k] = self.c.execute("SELECT id, booked_test, p_charge FROM lm_activity WHERE source=? AND refno=? AND act IN (%s)"
                                            " AND trim(coalesce(booked_test, '')) <> '' ORDER BY id" % ",".join("?" * len(MONEY_ACTS)),
                                            k + tuple(MONEY_ACTS)).fetchall()
        was = [x for x in self._named[k] if x[0] < r["id"]]
        return was[-1][1] if was and J.same_charge(was[-1][2], r["p_charge"]) else r["booked_test"]

    def span(self, day_from, day_to, source=SOURCE, acts=None):
        """The log's lines from day_from to day_to, oldest first. (+source: read by the time index.)"""
        hi = (dt.date.fromisoformat(day_to) + dt.timedelta(days=1)).isoformat()
        args, more = [source, day_from, hi], ""
        if acts:
            more, args = " AND act IN (%s)" % ",".join("?" * len(acts)), args + list(acts)
        return self.rows("+source=? AND at>=? AND at<?%s ORDER BY at, id" % more, args)

    def lines(self, source, refno):
        """Every line of one bill, oldest first."""
        if not refno:
            return []
        k = (source, refno)
        if k not in self._lines:
            self._lines[k] = self.rows("source=? AND refno=? ORDER BY id", k)
        return self._lines[k]

    def earlier(self, r):
        return [x for x in self.lines(r["source"], r["refno"]) if x["id"] < r["id"]]

    def after(self, r):
        """The next BILL or RECEIPT line of the same bill, or None."""
        return next((x for x in self.lines(r["source"], r["refno"]) if x["id"] > r["id"] and x["act"] in MONEY_ACTS), None)

    def bill(self, source, refno):
        """Our copy of Labmate's bill, or None."""
        k = (source, refno)
        if k not in self._bills:
            r = self.c.execute("SELECT %s FROM bills WHERE source=? AND refno=?" % ", ".join(self._cols),
                               k).fetchone() if refno and self._cols else None
            self._bills[k] = dict(zip(self._cols, r)) if r else None
        return self._bills[k]

    def now(self, r):
        """The bill's money as Labmate has it now; None when our copy holds none."""
        b = self.bill(r["source"], r["refno"])
        if not b or all(b.get(k) is None for k in ("p_charge", "net", "receipt")):
            return None
        return dict((k, b.get(k)) for k in ("p_charge", "disc", "net", "receipt", "bal"))

    def patient(self, source, refno):
        k = (source, refno)
        if k not in self._pat:
            self._pat[k] = _patient_of(self.bill(source, refno))
        return self._pat[k]

    def tests(self, s):
        """Labmate's booked-test text -> a list of names (codes named from the masters; other text kept as written)."""
        s = str(s or "").strip()
        if s not in self._tests:
            self._tests[s] = self._read_tests(s)
        return self._tests[s]

    def _read_tests(self, s):
        codes = CODE_RE.findall(s)
        if not codes:
            import lab_one_exam as X                                       # S1466: UR/M, C, M = one urine test
            return X.log_words([short(w.strip()) for w in re.split(r"[,;|]+", s) if w.strip()])
        if self._names is None:
            try:
                self._names = J.test_master(self.c)[0]
            except Exception:                                              # noqa: BLE001
                self._names = {}
        out = []
        import lab_one_exam as X                                           # S1466
        pl = X.plan(codes, codes, self._names)
        for x in codes:
            n = pl[x][1] if x in pl else short(self._names.get(x) or x)
            if not x.startswith("G99") and n not in out:
                out.append(n)
        return out


def _log(c):
    return c if isinstance(c, Log) else Log(c)


# ------------------------------------------------------------------------------------------------ the words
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
    import lab_one_exam as X                                               # S1469
    if X.A1C.search(n):
        return "HbA1c"
    if J.FNAC_RX.search(n):                                                # S1433: a needle test is always written FNAC
        return "FNAC"
    base = re.sub(r"\s*\((?:QUANT|QUAL)[A-Z]*\)?\s*$", "", n, flags=re.I).strip() or n
    for k in (n.upper(), base.upper(), re.sub(r"\s*\(.*$", "", n).strip().upper()):
        if k in SHORT:
            return SHORT[k]
    if X.CARD.get(X._k(n)):                                                # S1471: the cards' name
        return X.card(n)
    b = re.sub(r"^(?:SERUM|BLOOD|S\.)\s+", "", base, flags=re.I).strip() or base
    if b.upper() in SHORT:
        return SHORT[b.upper()]
    if b.isupper() and len(b) > 5:
        b = " ".join(w.capitalize() if len(w) > 4 and w.isalpha() else w for w in b.split())
    return b


def _tt(xs, n=6):
    xs = list(xs)
    return ", ".join(xs[:n]) + (" and %d more" % (len(xs) - n) if len(xs) > n else "")


def _patient_of(b):
    """The card's patient from our copy of the bill -- of the phone, the last 4 digits only."""
    p = {"name": "", "age": "", "sex": "", "ref": "", "lab_no": "", "date": "", "phone4": "", "clinic_id": "",
         "known": bool(b)}
    if not b:
        return p

    def s(k):
        return str(b.get(k) or "").strip()
    p.update(name=s("name"), age=s("age"), sex=s("sex"), ref=s("refby") or s("company"), lab_no=s("srlno"),
             date=str(b.get("bill_date") or "")[:10], clinic_id=s("clinic_id"))
    try:
        raw = json.loads(b.get("raw") or "{}")
    except (ValueError, TypeError):
        raw = {}
    for k, v in (raw.items() if isinstance(raw, dict) else []):
        dg = re.sub(r"\D", "", str(v or ""))
        if len(dg) >= 10 and re.search(r"mob|phone|contact|cell", str(k), re.I):
            p["phone4"] = dg[-4:]
            break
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


def _diff(lg, a, b, keys=("disc", "net", "receipt")):
    """The tests and the money that differ from bill line a to b, in words."""
    parts = []
    ta, tb = lg.tests(a.get("booked_test")), lg.tests(b.get("booked_test"))
    if "booked_test" in b:
        for xs, word in (([x for x in tb if x not in ta], "added"), ([x for x in ta if x not in tb], "removed")):
            if xs:
                parts.append("%s %s" % (_tt(xs), word))
    label = {"disc": "discount", "net": "bill", "receipt": "received", "bal": "balance"}
    for k in keys:
        m = _money(a.get(k), b.get(k), label[k])
        if m:
            parts.append(m)
    return parts


REPORT_WORDS = {"SR": "Report saved", "MR": "Report changed", "DR": "Report deleted", "P": "Report printed",
                "DP": "Report printed again"}
CHANGE_WORDS = {"M": "Bill changed", "BR": "Booking amount reduced", "RA": "Money received", "RM": "Receipt changed",
                "CR": "Receipt amount changed", "RC": "Receipt cancelled", "RD": "Receipt deleted"}


def describe(lg, row, prev, prints=0):
    """What exactly was done, in plain words, from this line and the bill line before it."""
    act, now_t = row["act"], lg.tests(row.get("booked_test"))
    net, rec = _f(row.get("net")), _f(row.get("receipt"))
    if act == "A":
        s = "Bill made" + (" — %s" % _tt(now_t) if now_t else "") + ", %s" % J.inr(net)
        if _f(row.get("disc")) >= 0.5:
            s += " after a discount of %s" % J.inr(row.get("disc"))
        return s + ("; %s received" % J.inr(rec) if rec >= 0.5 else "; nothing received yet")
    if act == "D":
        was = prev or {}
        t = now_t or lg.tests(was.get("booked_test"))
        s = "The whole bill removed" + (" — %s" % _tt(t) if t else "") + ", %s" % J.inr(net or was.get("net"))
        r = rec or _f(was.get("receipt"))
        return s + ("; %s had been received" % J.inr(r) if r >= 0.5 else "")
    if act == "CP":
        return "Labmate password changed for this login"
    if act in REPORT_WORDS:
        return REPORT_WORDS[act] + (" — %s" % _tt(now_t) if now_t else "") + (
            " (printed %d times so far)" % prints if act == "DP" and prints >= 2 else "")
    head = CHANGE_WORDS.get(act) or NAME.get(act, ("", act or "Unknown action"))[1]
    parts = _diff(lg, prev, row) if prev else []
    if act == "RA" and not parts:
        parts.append("%s received in all" % J.inr(rec))
    if not parts:
        parts.append("tests same, amount same" if prev else "bill %s, received %s" % (J.inr(net), J.inr(rec)))
    elif prev and act in ("M", "BR") and not any(p.endswith((" added", " removed")) for p in parts):
        parts.append("tests same")
    return head + " — " + "; ".join(parts)


def _hm(at):
    return str(at or "")[11:16]


# ------------------------------------------------------------------------------------------------ the one red rule
def prev_bill(earlier):
    """The last BILL or RECEIPT line before this one."""
    return next((e for e in reversed(earlier) if e["act"] in MONEY_ACTS), None)


def _cut(a, b):
    """The bill went down, or the discount up, from line a to line b."""
    return bool(a and b) and (_f(b.get("net")) < _f(a.get("net")) - 0.5 or _f(b.get("disc")) > _f(a.get("disc")) + 0.5)


def _less_in(a, b):
    """Less money received on line b than on line a."""
    return bool(a and b) and _f(b.get("receipt")) < _f(a.get("receipt")) - 0.5


def _reduced(a, b):
    return _cut(a, b) or _less_in(a, b)


def _printed_before(prev, earlier):
    return bool(prev and _truthy(prev.get("printed"))) or any(e["act"] in ("P", "DP") for e in earlier)


def _next_or_now(lg, r):
    """For a BR line: (the next bill line, None), or with none after it (None, the bill as Labmate has it now)."""
    nx = lg.after(r)
    return nx, (lg.now(r) if nx is None else None)


def why_red(lg, r):
    """Why a line is red (None when not) -- the one rule for the cards, the table, the alerts and the console line.
    S1485 (D1549): a correction of the money that the lab's own list asked for, and that put the bill right, is not red. A bill or a report deleted always is."""
    red = _why_red(lg, r)
    if red and r["act"] in ("M", "BR", "RM", "CR", "RC", "RD") and r["refno"]:
        try:
            import lab_correct                                             # noqa: PLC0415
            if lab_correct.asked(lg.c, r["refno"], r["at"]):
                return None
        except Exception:                                                  # noqa: BLE001 -- red as before
            pass
    return red


def _why_red(lg, r):
    act, red = r["act"], RED_ACTS.get(r["act"])
    if act not in RED_MAYBE:
        return red
    earlier = lg.earlier(r)
    prev = prev_bill(earlier)
    if act == "BR":
        nx, now = _next_or_now(lg, r)
        if not (_reduced(prev, r) or _reduced(r, nx) or _reduced(r, now)):
            red = None
    if act == "CR" and not _less_in(prev, r):
        red = None
    if _cut(prev, r) and _printed_before(prev, earlier):
        return "Money cut after the report was printed"
    return red or ("Money received reduced" if _less_in(prev, r) else None)


TWIN_S = 300


def twin(lg, r):
    """S1408: for an M line, the red BR line of the same cut -- Labmate writes both within a minute, and one event is one
    card. The BR stays (its words already tell the fall on this very M); the M is not a second card. Else None."""
    if r["act"] != "M" or not r["refno"]:
        return None
    br = next((x for x in reversed(lg.earlier(r)) if x["act"] == "BR"), None)
    if br is None:
        return None
    a, b = J.parse_t(br["at"]), J.parse_t(r["at"])
    if not a or not b or abs((b - a).total_seconds()) > TWIN_S:
        return None
    nx, _now = _next_or_now(lg, br)
    return br if nx and nx["id"] == r["id"] and why_red(lg, br) else None


def _of_twin(lg, r, red):
    """The BR's card carries the graver word when its M was cut after the print."""
    if r["act"] == "BR":
        nx, _now = _next_or_now(lg, r)
        if nx and nx["act"] == "M" and twin(lg, nx):
            return why_red(lg, nx) or red
    return red


# ------------------------------------------------------------------------------------------------ lines, days, marks
def _what(lg, r):
    earlier = lg.earlier(r)
    prints = sum(1 for e in earlier if e["act"] in ("P", "DP")) + (1 if r["act"] in ("P", "DP") else 0)
    what = describe(lg, r, prev_bill(earlier), prints)
    if r["act"] == "BR" and what.endswith("tests same, amount same"):       # the fall shows on the next entry, or now
        nx, now = _next_or_now(lg, r)
        if _reduced(r, nx):
            what = "Booking amount reduced — %s (next bill entry %s)" % (
                "; ".join(_diff(lg, r, nx, ("disc", "net", "receipt", "bal"))), _hm(nx["at"]))
        elif _reduced(r, now):
            what = "Booking amount reduced — %s (the bill as Labmate has it now)" % "; ".join(
                _diff(lg, r, now, [k for k in ("disc", "net", "receipt", "bal") if now[k] is not None]))
    return what


def _line(lg, r, red, kind="row"):
    """One log line as every page and alert shows it: the patient, and what was done."""
    return {"key": "%s|%s|%s" % (kind, r["source"], r["id"]), "id": r["id"], "at": r["at"], "hm": _hm(r["at"]),
            "login": r["login"], "pc": str(r.get("pc") or ""), "act": r["act"], "refno": r["refno"], "red": red, "eve": [],
            "who": patient_text(lg.patient(r["source"], r["refno"]), r) if r["refno"] or kind != "row"
            else "No patient — a login action", "what": _what(lg, r), "row": r if kind == "row" else None}


def flagged(c, day_from, day_to, skip=(), source=SOURCE):
    """Every red line from day_from to day_to, oldest first; those whose key is in skip are left out."""
    lg = _log(c)
    for r in lg.span(day_from, day_to, source, sorted(set(RED_ACTS) | set(RED_MAYBE))):
        if "row|%s|%s" % (r["source"], r["id"]) not in skip:
            red = why_red(lg, r)
            if red and not twin(lg, r):
                yield _line(lg, r, _of_twin(lg, r, red))


def red_keys(c, day_from, day_to, source=SOURCE):
    """{day: [keys of its red lines]} -- no patient looked up."""
    lg, out = _log(c), {}
    for r in lg.span(day_from, day_to, source, sorted(set(RED_ACTS) | set(RED_MAYBE))):
        if why_red(lg, r) and not twin(lg, r):
            out.setdefault(r["at"][:10], []).append("row|%s|%s" % (r["source"], r["id"]))
    return out


def _evening(lg, r, red, seen_disc, printed_n, staff, lo, hi):
    """Why a line is on the evening list: a list of short reasons."""
    out, prev = [], None
    if r["act"] == "M" and not red:
        earlier = lg.earlier(r)
        prev = prev_bill(earlier)
        if prev and not _printed_before(prev, earlier) and (
                _cut(prev, r) or abs(_f(r.get("net")) - _f(prev.get("net"))) >= 0.5
                or lg.tests(r.get("booked_test")) != lg.tests(prev.get("booked_test"))):
            out.append("Bill changed before print")
    charge, disc = _f(r.get("p_charge")), _f(r.get("disc"))
    if r["act"] in ("A", "M") and charge >= 0.5 and r["refno"] not in seen_disc:
        if disc >= charge - 0.5 or (_f(r.get("net")) < 0.5 and disc >= 0.5):
            out.append("Full discount (100 %)")
            seen_disc.add(r["refno"])
        elif disc >= 0.5 * charge:
            out.append("Discount of %d %%" % int(round(100 * disc / charge)))
            seen_disc.add(r["refno"])
    if r["act"] in ("P", "DP") and r["refno"]:
        printed_n[r["refno"]] = printed_n.get(r["refno"], 0) + 1
        if printed_n[r["refno"]] == DP_MANY:
            out.append("Report printed %d times today" % DP_MANY)
    try:
        h = int(_hm(r["at"])[:2])
        if h < lo or h >= hi:
            out.append("Work %s %02d:00" % ("before" if h < lo else "from", lo if h < lo else hi))
    except ValueError:
        pass
    if r["login"] and r["login"] not in staff and r["act"] in MONEY_ACTS:
        out.append("Billing under %s — to confirm" % r["login"])
    return out


def analyse(c, day, source=SOURCE):
    """The day: every line with its patient and what was done; the red ones; the evening list; counts by login."""
    lg, lines, counts = _log(c), [], {}
    (lo, hi), staff, seen_disc, printed_n = hours(), staff_logins(), set(), {}
    for r in lg.span(day, day, source):
        ln = _line(lg, r, why_red(lg, r))
        ln["eve"] = _evening(lg, r, ln["red"], seen_disc, printed_n, staff, lo, hi)
        lines.append(ln)
        by = counts.setdefault(ln["login"] or "?", {})
        by[ln["act"]] = by.get(ln["act"], 0) + 1
    return {"day": day, "lines": lines, "red": [x for x in lines if x["red"]], "eve": [x for x in lines if x["eve"]],
            "counts": counts}


def log_changes(c, since_day, source=SOURCE):
    """Labmate log lines written since since_day that Labmate no longer has, or whose values changed."""
    lg, out = _log(c), []
    for r in lg.rows("+source=? AND at>=? AND (gone_at IS NOT NULL OR altered_at IS NOT NULL) ORDER BY id",
                     (source, since_day)):
        gone = bool(r["gone_at"])
        ln = _line(lg, r, "A Labmate log line vanished" if gone else "A Labmate log line was changed", "gone" if gone else "alt")
        ln["what"] = "Labmate's own log line of %s %s (%s · %s) is %s. Our copy keeps it as it was." % (
            J.dm(r["at"][:10]), ln["hm"], r["act"], ln["what"],
            "no longer in Labmate" if gone else "different in Labmate now")
        out.append(ln)
    return out


def marks(c):
    if not J.has(c, "lab_act_mark"):
        return {}
    return dict((k, (v, w, a)) for k, v, w, a in c.execute("SELECT akey, verdict, who, at FROM lab_act_mark"))


def waiting(c, today=None):
    """The red lines of the last WAIT_DAYS days before today not yet answered, oldest first."""
    d0 = dt.date.fromisoformat(today or J.today())
    lg = _log(c)
    return list(flagged(lg, (d0 - dt.timedelta(days=WAIT_DAYS)).isoformat(), (d0 - dt.timedelta(days=1)).isoformat(),
                        skip=marks(lg.c)))


def today_open(c, today=None):
    """Today's red lines not yet answered: their keys -- the count on his Command console (lab_due.read)."""
    today = today or J.today()
    lg = _log(c)
    m = marks(lg.c)
    return [k for k in red_keys(lg, today, today).get(today, []) if k not in m]


def mark_many(c, keys, verdict, who, allowed=("ok", "check")):
    """One verdict on each key (undo takes the mark away); every key is checked before anything is written."""
    if verdict not in allowed:
        raise ValueError(", ".join(allowed[:-1]) + " or " + allowed[-1])
    keys = [str(k or "") for k in (keys or [])][:MANY_MAX]
    if not all(KEY_RX.fullmatch(k) for k in keys):
        raise ValueError("not a line of the log")
    ensure(c)
    at = J.stamp()
    for k in keys:
        if verdict == "undo":
            c.execute("DELETE FROM lab_act_mark WHERE akey=?", (k,))
        else:
            c.execute("INSERT OR REPLACE INTO lab_act_mark (akey, verdict, who, at) VALUES (?,?,?,?)", (k, verdict, who, at))
    c.commit()
    return len(keys)


def day_json(c, day):
    lg = _log(c)
    a, m = analyse(lg, day), marks(lg.c)
    return {"ok": True, "day": day, "n": len(a["lines"]), "red_n": sum(1 for x in a["red"] if x["key"] not in m),
            "eve_n": len(a["eve"]), "counts": a["counts"], "url": "%s?d=%s" % (PAGE, day)}


# ------------------------------------------------------------------------------------------------ the alerts (cron)
def _push(user, payload):
    import lab_alerts as LA                                                # noqa: PLC0415  (its _push: the stub, ring_common)
    return LA._push(user, payload)


def _payload(title, body, url, tag):
    return {"kind": "lab", "title": title, "body": body, "url": url, "tag": tag, "ttl": 3600, "renotify": True,
            "requireInteraction": True, "ts": int(dt.datetime.now().timestamp() * 1000)}


def wanted(c, now=None):
    """[(key, login, payload)] -- every alert that should have gone by now; tick() sends each key once."""
    now = now or J.now()
    lg, users, out = _log(c), push_logins(), []
    today, yday = now.date().isoformat(), (now.date() - dt.timedelta(days=1)).isoformat()
    m = marks(lg.c)

    def add(key, title, body, url, tag):
        for u in users:
            out.append(("%s|%s" % (key, u), u, _payload(title, body, url, tag)))
    for ln in flagged(lg, yday, today, skip=m):
        add("act|%s" % ln["key"], "Labmate: %s" % ln["red"], "%s · %s · %s %s" % (ln["who"], ln["what"], ln["login"],
            ln["hm"]), "%s?d=%s#k%s" % (PAGE, ln["at"][:10], ln["id"]), "lab-act-%s" % ln["id"])
    logs = [x for x in log_changes(lg, (now.date() - dt.timedelta(days=LOG_DAYS)).isoformat()) if x["key"] not in m]
    if len(logs) > LOG_BATCH:
        add("logs|%s|%d" % (today, len(logs)), "Labmate's log: %d lines vanished or changed" % len(logs),
            "Lines of the last %d days -- tap to see each" % LOG_DAYS, "%s?d=%s#log" % (PAGE, today), "lab-act-log")
    else:
        for ln in logs:
            add("act|%s" % ln["key"], "Labmate: %s" % ln["red"], "%s · %s" % (ln["who"], ln["what"]),
                "%s?d=%s#log" % (PAGE, today), "lab-act-log-%s" % ln["id"])
    if (now.hour, now.minute) >= EVENING:
        n = len(analyse(lg, today)["eve"])
        if n:
            add("eve|%s" % today, "Lab: today's evening list", "%d line%s to look at — discounts, reprints, late work,"
                " billing under other logins" % (n, "" if n == 1 else "s"), "%s?d=%s#evening" % (PAGE, today), "lab-act-eve")
    return out


def tick(lab_path=None, now=None):
    if os.path.exists(OFF_ALL) or os.path.exists(OFF_OWN):
        print("%s activity push: OFF" % J.stamp())
        return {"ok": True, "off": True}
    c = J.con(lab_path)
    try:
        ensure(c)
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
            c.commit()                                     # S1408: never hold the database while the next phone is rung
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


# ------------------------------------------------------------------------------------------------ the card's parts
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
    r = re.sub(r"^\s*DR(?:\.\s*|\s+)", "", r, flags=re.I)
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
    acts = set(e["act"] for e in earlier)
    return "print" if acts & {"P", "DP"} else ("values" if acts & {"SR", "MR"} else "none")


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


STEP_WORDS = {"SR": "Report values saved", "MR": "Report values changed", "P": "Report printed",
              "DP": "Report printed again", "DR": "Report deleted", "D": "Bill deleted", "RC": "Receipt cancelled",
              "RD": "Receipt deleted", "CP": "Labmate password changed"}


def _step(lg, x, prevb):
    """One line of a bill's day, in plain words."""
    if x["act"] == "A":
        t = lg.tests(x.get("booked_test"))
        return "Bill made" + (" · %s" % _tt(t, 4) if t else "") + " · %s" % J.inr(x.get("net"))
    if x["act"] == "RA":
        got = _f(x.get("receipt")) - (_f(prevb.get("receipt")) if prevb else 0)
        return "%s received" % J.inr(got if got >= 0.5 else x.get("receipt"))
    if x["act"] in STEP_WORDS:
        return STEP_WORDS[x["act"]]
    head, change, same = split_what(describe(lg, x, prevb))
    if change in ("", "Amount same"):
        return head + " · no change"
    return head + " · " + change + (" · same tests" if same else "")


def bill_day(lg, r, limit=12):
    """Every line of this bill, oldest first: (time, words, login, flagged). Repeats of the same step fold into one."""
    out, prevb, d0 = [], None, r["at"][:10]
    for x in lg.lines(r["source"], r["refno"]):
        if x["act"] == "CP":
            continue
        words = _step(lg, x, prevb)
        tm = _hm(x["at"]) if x["at"][:10] == d0 else "%s %s" % (nice_day(x["at"]), _hm(x["at"]))
        flag = x["id"] == r["id"]
        if out and out[-1][1].split(" ×")[0] == words and not flag and not out[-1][3] and out[-1][2] == x["login"]:
            n = int(out[-1][1].split(" ×")[1]) + 1 if " ×" in out[-1][1] else 2
            out[-1] = (out[-1][0], "%s ×%d" % (words, n), x["login"], False)
        else:
            out.append((tm, words, x["login"], flag))
        if x["act"] in MONEY_ACTS:
            prevb = x
    if len(out) <= limit:
        return out
    fi = next((i for i, z in enumerate(out) if z[3]), len(out) - 1)          # the first two, and those round the flagged one
    keep = sorted({0, 1} | set(range(max(2, fi - (limit - 4)), min(len(out), fi + 2))))
    short_, last = [], None
    for i in keep:
        if last is not None and i - last > 1:
            short_.append(("…", "…", "", False))
        short_.append(out[i])
        last = i
    return short_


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


def view(lg, ln):
    """The card's and the table's parts of a flagged line; a login action or a log line (no bill) has the shorter one."""
    r = ln["row"]
    if r and r["refno"]:
        try:
            return _bill_view(lg, ln, r)
        except Exception as ex:                                            # noqa: BLE001 -- the shorter one
            print("lab_activity: line %s shown short (%s)" % (ln["id"], type(ex).__name__), file=sys.stderr)
    head, change, _same = split_what(ln["what"])
    if not change:
        head, change = FULL.get(ln["act"], "What was done"), ln["what"]
    return {"name": ln["who"], "id": "", "lab": "", "date": "", "doctor": "", "head": head, "change": change,
            "same": False, "stage": None, "day": [], "now": ""}


def _bill_view(lg, ln, r):
    p, now, nowl = lg.patient(r["source"], r["refno"]), lg.now(r), ""
    if now and r["act"] in MONEY_ACTS and any(now[k] is not None and abs(_f(now[k]) - _f(r.get(k))) >= 0.5
                                              for k in ("net", "disc", "receipt")):
        nowl = "Labmate now: bill %s · discount %s · received %s%s" % (
            J.inr(now["net"]), J.inr(now["disc"]), J.inr(now["receipt"]),
            (" · balance %s" % J.inr(now["bal"])) if now["bal"] is not None else "")
    head, change, same = split_what(ln["what"])
    return {"name": nice_name(p["name"]) if p["known"] else "Patient not in our copy",
            "id": p["clinic_id"] or (("…" + p["phone4"]) if p["phone4"] else ""), "lab": p["lab_no"] or r.get("srlno") or "",
            "date": nice_day(p["date"] or r["at"]), "doctor": nice_doctor(p["ref"]), "head": head, "change": change,
            "same": same, "stage": stage_of(lg.earlier(r)), "day": bill_day(lg, r), "now": nowl}


def search_text(lg, ln):
    """What the table's search box looks in: name, lab no, ID, bill, the phone's last 4."""
    if not ln["refno"]:
        return ""
    p = lg.patient(ln["row"]["source"], ln["refno"])
    return " ".join(str(x or "") for x in (p["name"], p["lab_no"], p["clinic_id"], ln["refno"], p["phone4"])).lower()


# ------------------------------------------------------------------------------------------------ the pages (flask)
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
       "border-radius:10px;padding:0 10px;font-size:15px}.msg{min-height:20px;font-size:14px;margin:6px 0}"
       # the tables
       ".tw{overflow-x:auto;border:1px solid #E2E8E5;border-radius:12px;background:#fff}.tb{width:100%;border-collapse:"
       "collapse;font-size:14px}.tb td,.tb th{padding:8px 10px;border-bottom:1px solid #EEF1EF;text-align:left;"
       "vertical-align:top}.tb th{font-size:12px;color:#5B6661}.tb a{color:#0b1f4b}.lg{display:grid;grid-template-columns:"
       "repeat(2,minmax(0,1fr));gap:2px 14px;background:#F1F3F9;border-radius:12px;padding:12px 14px;font-size:14px}"
       ".lg b{grid-column:1/-1;margin-top:6px}"
       # the months still waiting
       "details.mo{border:1px solid #E2E8E5;border-radius:12px;background:#fff;margin:8px 0;padding:0 12px 10px}"
       "details.mo summary{min-height:46px;display:flex;align-items:center;font-weight:700;font-size:16px;cursor:pointer}"
       # the card
       ".rg{display:grid;grid-template-columns:repeat(auto-fill,minmax(310px,1fr));gap:12px}"
       ".ac{background:#fff;border:1px solid #f1c4d4;border-radius:14px;overflow:hidden;display:flex;flex-direction:column}"
       ".ac.done{border-color:#CDE5D3}.ac .ah{background:#fdecf2;padding:10px 14px;display:flex;justify-content:space-between;"
       "align-items:center;gap:8px}.ac .ah b{color:#a10b45;font-size:15px}.ac.done .ah{background:#EDF7EF}"
       ".ac.done .ah b{color:#1f6b33}.ac .cd{background:#a10b45;color:#fff;border-radius:6px;padding:1px 8px;"
       "font-weight:700;font-size:13px;height:fit-content}.ac.done .cd{background:#1f6b33}"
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
    hd = LS.header(title, back="/portal/")
    r = LS.shell(title, hd + "<div class='bd'>%s</div>" % body, code, "en")
    r.set_data(r.get_data(as_text=True).replace("</style>", CSS + "</style>", 1).replace("</script>", JS + "</script>", 1))
    return r


def _cells(head, rows, cls="tb"):
    """The one table: head = the <th> cells, rows = the <tr> rows."""
    return "<div class='tw'><table class='%s'><tr>%s</tr>%s</table></div>" % (cls, head, "".join(rows))


def _ths(*names):
    return "".join("<th>%s</th>" % n for n in names)


def _buttons(key):
    k = _e(key)
    return ("<button class='p' onclick=\"amark('%s','ok',this)\">OK</button>"
            "<button onclick=\"amark('%s','check',this)\">Check</button>" % (k, k))


def _marked(mk):
    nm = {"manoj": "Manoj", "bhawna": "Bhawna"}.get(str(mk[1] or ""), str(mk[1] or ""))
    return "%s · %s %s" % ("OK" if mk[0] == "ok" else "Check", nm, str(mk[2] or "")[11:16])


def _card(lg, ln, m):
    """His card (15-Dec 20:17-20:38, canvas v5): pink band, login . PC . time, the patient, the amber change box with
    its stage, 'Same tests', the bill's day, OK / Check."""
    v, mk = view(lg, ln), m.get(ln["key"])
    if mk:
        foot = "<div class='amk%s'>%s · <a href='#' onclick=\"amark('%s','undo',this);return false\">undo</a></div>" % (
            " ck" if mk[0] == "check" else "", _e(_marked(mk)), _e(ln["key"]))
    else:
        foot = "<div class='abt'>%s</div>" % _buttons(ln["key"])
    day = []
    for tm, words, login, flag in v["day"]:
        if flag:
            day.append("<span class='tt fl'>%s</span><span class='tw2 fl'>%s%s</span>" % (
                _e(tm), _e(words), (" · " + _e(login)) if login else ""))
        else:
            day.append("<span class='tt'>%s</span><span class='tw2'>%s%s</span>" % (
                _e(tm), _e(words), (" <i>· %s</i>" % _e(login)) if login else ""))
    idl = " · ".join(x for x in ("(%s)" % v["id"] if v["id"] else "", "lab no %s" % v["lab"] if v["lab"] else "",
                                 v["date"]) if x)
    return "".join((
        "<div class='ac%s' id='k%s'><div class='ah'><b>%s</b><span class='cd'>%s</span></div><div class='ab'>" % (
            " done" if mk else "", ln["id"], _e(ln["red"]), _e(ln["act"] or "LOG")),
        "<div class='am'>%s · %s · %s, %s</div>" % (_e(ln["login"] or "—"), _e(nice_pc(ln["pc"])), _e(nice_day(ln["at"])),
                                                    _e(ln["hm"])),
        "<div class='ap'><b>%s</b> <span>%s</span></div>" % (_e(v["name"]), _e(idl)),
        "<div class='adr'>%s</div>" % _e(v["doctor"]) if v["doctor"] else "",
        "<div class='ax'><div class='al'>%s%s</div>" % (_e(v["head"].upper()), (" · " + _e(STAGE[v["stage"]].upper()))
                                                        if v["stage"] else ""),
        "<div class='av'>%s</div>" % _e(v["change"]) if v["change"] else "",
        "<div class='as'>Same tests</div>" if v["same"] else "", "</div>",
        "<div class='anw'>%s</div>" % _e(v["now"]) if v["now"] else "",
        "<div class='ad2'><div class='al2'>The bill's day</div><div class='tg'>%s</div></div>" % "".join(day) if day else "",
        foot, "</div></div>"))


def _iso(v, default):
    v = str(v or "")[:10]
    try:
        dt.date.fromisoformat(v)
        return v
    except ValueError:
        return default


def _with_log(title, body):
    """The two pages' one door: who may open, the data readable, body(Log) -> the html."""
    if not may(_web().user()):
        return _page(title, "<div class='err'>This page is not open for this login.</div>", 403)
    try:
        c = ro()
    except Exception:                                                      # noqa: BLE001
        return _page(title, "<div class='err'>The lab's data is not readable just now.</div>", 503)
    try:
        html = body(Log(c))
    finally:
        c.close()
    return _page(title, html)


def page():
    return _with_log("Labmate activity", _day_html)


def _day_html(lg):
    from flask import request                                              # noqa: PLC0415
    today = J.today()
    day = _iso(request.args.get("d"), today)
    f_login = str(request.args.get("login") or "").strip().upper()[:8]
    f_act = str(request.args.get("act") or "").strip().upper()[:3]
    a, m, names = analyse(lg, day), marks(lg.c), login_names()
    d0 = dt.date.fromisoformat(day)
    yd, nx = (d0 - dt.timedelta(days=1)).isoformat(), (d0 + dt.timedelta(days=1)).isoformat()
    h = ["<div class='dn'><a class='%s' href='%s'>Today</a><a href='%s?d=%s'>‹ %s</a>%s"
         "<form method='get' action='%s' style='display:inline'><input type='date' name='d' value='%s' "
         "onchange='this.form.submit()' aria-label='Pick a day'></form><a href='%s'>All changes — table</a></div>" % (
             "on" if day == today else "", PAGE, PAGE, yd, _e(J.dm(yd)),
             ("<a href='%s?d=%s'>%s ›</a>" % (PAGE, nx, _e(J.dm(nx)))) if nx <= today else "", PAGE, day, TABLE),
         "<div class='msg' id='msg'></div>"]
    if f_login or f_act:                                                   # a number of the counts table, opened
        rows = [x for x in a["lines"] if (not f_login or x["login"] == f_login) and (not f_act or x["act"] == f_act)]
        h.append("<div class='sec'>%s %s — %s, %d line%s</div><div class='mu'><a href='%s?d=%s'>‹ the whole day</a></div>" % (
            _e(names.get(f_login, f_login) if f_login else "Every login"), ("· " + _e(NAME.get(f_act, ("", f_act))[1]))
            if f_act else "", _e(J.dm(day)), len(rows), "" if len(rows) == 1 else "s", PAGE, day))
        h.append(_cells(_ths("Time", "Action", "Patient", "What was done", "Login · PC"), [
            "<tr id='k%s'><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s · %s</td></tr>" % (
                x["id"], _e(x["hm"]), _e("%s %s" % (x["act"], NAME.get(x["act"], ("", ""))[1])), _e(x["who"]),
                _e(x["what"]), _e(x["login"] or "—"), _e(x["pc"] or "—")) for x in rows])
                 if rows else "<div class='mu'>None.</div>")
        return "".join(h)
    reds = a["red"]
    open_n = sum(1 for x in reds if x["key"] not in m)
    h.append("<div class='sec'>Sent to your phones at once · %d%s</div><div class='mu'>Bill, report or receipt deleted, a"
             " receipt cancelled or changed, booking amount reduced, a password changed, money cut after the report was"
             " printed. Each stays red until one of you taps.</div>" % (len(reds), (" (%d waiting)" % open_n)
                                                                         if open_n != len(reds) else ""))
    h.append("<div class='rg'>%s</div>" % "".join(_card(lg, x, m) for x in reds) if reds else
             "<div class='mu' style='margin:8px 0'>Nothing on %s.</div>" % _e(J.dm(day)))
    if day == today:
        old = waiting(lg, day)
        if old:
            h.append(_older(lg, old, m))
        logs = log_changes(lg, (d0 - dt.timedelta(days=LOG_DAYS)).isoformat())
        if logs:
            h.append("<div class='sec' id='log'>Labmate's own log altered · %d</div><div class='mu'>Lines of the last %d days that"
                     " Labmate no longer shows, or that now read differently. Our copy keeps each as first seen.</div>"
                     "<div class='rg'>%s</div>" % (len(logs), LOG_DAYS, "".join(_card(lg, x, m) for x in logs)))
    h.append("<div class='sec' id='evening'>On the evening list · %d</div><div class='mu'>Not urgent: one message at 20:30"
             " to you and Dr Bhawna.</div>" % len(a["eve"]))
    if a["eve"]:
        h.append(_cells(_ths("What", "Patient", "What was done exactly", "Login · PC · time"), [
            "<tr><td><b>%s</b></td><td>%s</td><td>%s</td><td>%s · %s · %s</td></tr>" % (
                _e(" · ".join(x["eve"])), _e(x["who"]), _e(x["what"]), _e(x["login"] or "—"), _e(x["pc"] or "—"),
                _e(x["hm"])) for x in a["eve"]]))
    h.append("<div class='sec'>%s by login</div>" % ("Today" if day == today else _e(J.dm(day))))
    h.append(_counts(a["counts"], names, day))
    h.append("<div class='mu' style='margin-top:6px'>Tap a number to see each patient and what was done. The staff share"
             " one Labmate login, so Labmate cannot say which person — only which PC.</div>")
    h.append("<div class='sec'>Labmate's codes</div><div class='lg'>%s</div>" % "".join(
        ("<b>%s</b>" % g if i == 0 or CODES[i - 1][1] != g else "") + "<div>%s · %s</div>" % (cd, _e(n))
        for i, (cd, g, n) in enumerate(CODES)))
    return "".join(h)


def _older(lg, old, m):
    """The lines still waiting from earlier days: newest month first, each month folded (the newest open)."""
    months = {}
    for x in old:
        months.setdefault(x["at"][:7], {}).setdefault(x["at"][:10], []).append(x)
    h = ["<div class='sec'>Still waiting from earlier days · %d</div><div class='mu'>The last %d days, newest first. Tap"
         " a month to open it.</div>" % (len(old), WAIT_DAYS)]
    for i, mo in enumerate(sorted(months, reverse=True)):
        days = months[mo]
        body = "".join("<div class='mu' style='margin:10px 0 6px;font-weight:700'>%s · %d</div><div class='rg'>%s</div>" % (
            _e(J.dm(d)), len(days[d]), "".join(_card(lg, x, m) for x in days[d])) for d in sorted(days, reverse=True))
        h.append("<details class='mo'%s><summary>%s · %d waiting</summary>%s</details>" % (
            " open" if i == 0 else "", _e(dt.date.fromisoformat(mo + "-01").strftime("%B %Y")),
            sum(len(v) for v in days.values()), body))
    return "".join(h)


GROUPS = [("Bills made", ("A",)), ("Bills changed", ("M", "BR")), ("Reports saved · changed", ("SR", "MR")),
          ("Printed · again", ("P", "DP")), ("Deleted (bill · report · receipt)", ("D", "DR", "RD")),
          ("Receipts (add · change · cancel)", ("RA", "RM", "CR", "RC"))]


def _counts(counts, names, day):
    if not counts:
        return "<div class='mu'>No Labmate activity on this day.</div>"
    rows = []
    for lg in sorted(counts, key=lambda k: -sum(counts[k].values())):
        cells = []
        for _g, acts in GROUPS:
            ns = [(ac, counts[lg].get(ac, 0)) for ac in acts]
            cells.append("<td>%s</td>" % " · ".join(("<a href='%s?d=%s&login=%s&act=%s'>%d</a>" % (
                PAGE, day, _e(lg), ac, n)) if n else "0" for ac, n in ns))
        rows.append("<tr><td><b>%s</b><div class='mu'>%s</div></td>%s</tr>" % (_e(lg), _e(names.get(lg, "")), "".join(cells)))
    return _cells(_ths("Login", *(_e(g) for g, _a in GROUPS)), rows)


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
    return _with_log("Labmate activity — table", _table_html)


def _table_html(lg):
    """Every flagged change: search and dates, then the login filter, then the codes with their full forms."""
    from flask import request                                              # noqa: PLC0415
    today = J.today()
    first = (dt.date.fromisoformat(today) - dt.timedelta(days=WAIT_DAYS)).isoformat()
    frm, to = _iso(request.args.get("from"), first), _iso(request.args.get("to"), today)
    if frm > to:
        frm, to = to, frm
    st = str(request.args.get("st") or "waiting").lower()
    st = st if st in ("waiting", "ok", "check", "all") else "waiting"
    f_login = str(request.args.get("login") or "").strip().upper()[:8]
    f_code = str(request.args.get("code") or "").strip().upper()[:4]
    q = str(request.args.get("q") or "").strip()[:60]
    base = {"from": frm if frm != first else "", "to": to if to != today else "", "st": st if st != "waiting" else "",
            "login": f_login, "code": f_code, "q": q}
    m, names = marks(lg.c), login_names()
    pool = [x for x in flagged(lg, frm, to) if (st == "all" or (m[x["key"]][0] if x["key"] in m else "waiting") == st)
            and (not q or q.lower() in search_text(lg, x))]
    pool.sort(key=lambda x: (x["at"], x["id"]), reverse=True)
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

    def pills(label, cls, key, chosen, total, all_words, items):
        h.append("<div class='lbl'>%s</div><div class='%s'><a class='%s' href='%s'>%s · %d</a>%s</div>" % (
            label, cls, "on" if not chosen else "", _e(_q(base, **{key: ""})), all_words, total, "".join(
                "<a class='%s' href='%s'><b>%s</b>&nbsp;· %s · %d</a>" % (
                    "on" if chosen == k else "", _e(_q(base, **{key: k})), _e(k), _e(words), n) for k, words, n in items)))
    logins = ["AAR", "BHA", "MGR"] + sorted(k for k in by_login if k not in ("AAR", "BHA", "MGR", "?"))
    pills("LOGIN", "fl2 lg2", "login", f_login, sum(by_login.values()), "All logins",
          [(k, names.get(k, k), by_login.get(k, 0)) for k in logins])
    codes = list(CODE_ORDER) + sorted(k for k in by_code if k not in CODE_ORDER)
    pills("WHAT WAS DONE", "fl2", "code", f_code, sum(by_code.values()), "All",
          [(k, FULL.get(k, NAME.get(k, ("", k))[1]), by_code.get(k, 0)) for k in codes])
    if not shown:
        h.append("<div class='mu' style='margin:12px 0'>Nothing for this choice.</div>")
        return "".join(h)
    shown = shown[:MANY_MAX]
    h.append(_cells("<th style='width:12%'>When · login</th><th style='width:14%'>Code</th><th style='width:22%'>Patient</th>"
                    "<th style='width:35%'>What changed</th><th style='width:17%'>Your mark</th>",
                    [_table_row(lg, x, m.get(x["key"])) for x in shown], "tb at2"))
    wn = sum(1 for x in shown if x["key"] not in m)
    if wn:
        h.append("<div style='margin:12px 0'><button style='min-height:44px;padding:0 16px;border-radius:10px;border:2px "
                 "solid #0b1f4b;background:#fff;color:#0b1f4b;font-weight:600' onclick='amany(this)'>OK all shown (%d)"
                 "</button></div>" % wn)
    return "".join(h)


def _table_row(lg, x, mk):
    v = view(lg, x)
    bill = bool(x["refno"])
    return ("<tr%s><td>%s %s<div class='r4'>%s · %s</div></td><td><b style='color:#a10b45'>%s</b><div class='r4'>%s</div>"
            "</td><td><b>%s</b>%s<div class='r4'>%s</div></td><td><span class='r1'>%s</span>%s<div class='r3'>%s</div>"
            "<div class='r4'>%s</div></td><td>%s</td></tr>" % (
                "" if mk else " data-wk='%s'" % _e(x["key"]), _e(nice_day(x["at"])), _e(x["hm"]), _e(x["login"] or "—"),
                _e(nice_pc(x["pc"])), _e(x["act"]), _e(x["red"]), _e(v["name"]), (" (%s)" % _e(v["id"])) if v["id"] else "",
                _e(" · ".join(z for z in (("lab no %s" % v["lab"]) if v["lab"] else "", v["doctor"]) if z)),
                _e((v["change"] or v["head"]) if bill else x["what"]), "<div class='r2'>Same tests</div>" if v["same"] else "",
                _e(STAGE_SHORT.get(v["stage"], "")), _e(one_line(v["day"])),
                "<div class='%s'>%s</div>" % ("r2" if mk[0] == "ok" else "r3", _e(_marked(mk))) if mk else
                "<div class='mb'>%s</div>" % _buttons(x["key"])))


# ------------------------------------------------------------------------------------------------ the JSON doors
def api():
    from flask import jsonify, request                                     # noqa: PLC0415
    if not may(_web().user()):
        return jsonify(ok=False, message="not for this login"), 403
    day = str(request.args.get("d") or J.today())[:10]
    try:
        dt.date.fromisoformat(day)
        c = ro()
    except Exception:                                                      # noqa: BLE001
        return jsonify(ok=False, message="not readable just now"), 503
    try:
        return jsonify(day_json(c, day)), 200
    finally:
        c.close()


def _marking(keys_of, allowed):
    from flask import jsonify, request                                     # noqa: PLC0415
    u = _web().user()
    if not may(u):
        return jsonify(ok=False, message="not for this login"), 403
    j = request.get_json(silent=True) or {}
    try:
        c = J.con()
    except Exception:                                                      # noqa: BLE001
        return jsonify(ok=False, message="not saved -- the lab's data is not writable just now"), 503
    try:
        n = mark_many(c, keys_of(j), str(j.get("v") or ""), u, allowed)
    except ValueError as ex:
        return jsonify(ok=False, message=str(ex)), 400
    finally:
        c.close()
    return jsonify(ok=True, n=n), 200


def api_mark():
    return _marking(lambda j: [j.get("k")], ("ok", "check", "undo"))


def api_mark_many():
    return _marking(lambda j: j.get("keys"), ("ok", "check"))


def attach(bp, fin_db_getter=None):
    """Called by lab_door.py at import time."""
    LS = _web()
    if LS._fin_db is None and fin_db_getter is not None:
        LS._fin_db = fin_db_getter
    bp.add_url_rule(PAGE, "s1363_activity", page)
    bp.add_url_rule(TABLE, "s1395_activity_table", table_page)
    bp.add_url_rule(API, "s1363_api_activity", api)
    bp.add_url_rule(API_MARK, "s1363_activity_mark", api_mark, methods=["POST"])
    bp.add_url_rule(API_MARK_MANY, "s1395_activity_mark_many", api_mark_many, methods=["POST"])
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

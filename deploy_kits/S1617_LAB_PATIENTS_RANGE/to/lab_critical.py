#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_critical.py -- S1408_LAB_SCREENS (NK Pathology, session 721, 16-Dec-2026). Critical (panic) values: the ONE list,
read by Dr Bhawna's home and alerts, the lab staff's homes and pages, and the phone alerts. His words of 14:11:

  A critical value goes away ONLY when
    (a) a new report was PRINTED and that test's value is no longer in the critical range, or
    (b) Dr Bhawna approved it.

How (a) is known: Labmate's own log keeps every save of a report's values (SR saved, MR changed) and every print (P, DP).
While the value is critical the table keeps the time of the last save. It is over when the value now held is not critical
AND Labmate saved the report again after that AND printed it after that last save. A corrected value not yet printed does
not close it; nor does an emptied value, a missing line, a change of day, a hand-over or a bill taken off. When in doubt
it stays. An approval is for the value she saw: another critical value on the same test opens it again.

  table lab_critical (NK's own, in lab.db): one row per result line; Labmate's tables are only read
  sweep(c)      every 2 minutes (lab_alerts.py push) and when a page asks: new values in, corrected-and-printed ones closed
  open_list(c)  the rows still open, newest first         approve(c, who, id)  Dr Bhawna's (or the owner's) word
  pushes(c)     [(key, login, title, body, url)] for the phones of Dr Bhawna, Ranjit and Sukhveer
The limits are S1330's (finance setting lab.critical.rules overrides). The daily series of the lab PC, as before; the
7000 / 8000 sugar series is not read here.

S1529_LAB_CRIT_ONCE (session 750, 21-Dec-2026; his 14:17 "Critical alert is coming twice in the patient card"): Labmate
gives a result line a NEW number when a report is saved again. A value then held for the old number is carried to the new
one (its state, its approval, the phones already told) and never opened a second time -- when the bill has exactly one
held line of that test whose number is gone and exactly one new line of it. A row left behind for a number that is gone,
while its test's one line now has its own row, is closed as RENUMBERED. Anything less sure stays as before.
"""
import datetime as dt
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import lab_journey as J                                                    # noqa: E402
import lab_look as LK                                                      # noqa: E402

KIT = "S1408_LAB_SCREENS"
BACK_DAYS = 30                      # bills this far back are watched
FIRST_DAYS = 3                      # at the first run ever: values of the last 3 days
EVERY = float(os.environ.get("LAB_CRIT_EVERY", "20"))                          # seconds between two sweeps by the pages of one process
ALERTS, LAB = "/finance/lab/alerts", "/finance/lab/pending"
SCHEMA = ("CREATE TABLE IF NOT EXISTS lab_critical (id INTEGER PRIMARY KEY AUTOINCREMENT, bkey TEXT NOT NULL, rid TEXT NOT"
          " NULL, code TEXT, value TEXT, which TEXT, save_at TEXT, first_at TEXT, quiet INTEGER DEFAULT 0, approved_by TEXT,"
          " approved_at TEXT, approved_value TEXT, closed_at TEXT, close_value TEXT, UNIQUE (bkey, rid))",
          "CREATE TABLE IF NOT EXISTS lab_critical_meta (k TEXT PRIMARY KEY, v TEXT)")
# (name regex, unit regex or None, low, high) -- the first rule whose name AND unit match decides; None = no limit
CRIT_DEFAULT = (
    (r"HAEMOGLOBIN|HEMOGLOBIN|^HB\b|\bHB\b", None, 7.0, 20.0),
    (r"PLATELET", r"LAKH", 0.2, None),
    (r"PLATELET", r"CU\s*MM|CMM|/MM|/UL|/µL", 20000.0, None),
    (r"PLATELET", None, 20.0, None),                                  # x10^3 /µL
    (r"TOTAL LEU|\bTLC\b|\bWBC\b|LEUCOCYTE COUNT|LEUKOCYTE COUNT", r"CU\s*MM|CMM|/MM|/UL|/µL", 2000.0, 30000.0),
    (r"TOTAL LEU|\bTLC\b|\bWBC\b|LEUCOCYTE COUNT|LEUKOCYTE COUNT", None, 2.0, 30.0),
    (r"POTASSIUM|\bK\+?\b", None, 2.8, 6.2),
    (r"SODIUM|\bNA\+?\b", None, 120.0, 160.0),
    (r"GLUCOSE|SUGAR", None, 50.0, 400.0),
    (r"CREATININE", None, None, 7.0),
    (r"IONI[SZC]", r"MMOL", 0.8, 1.55),                                # S1330: ionised calcium first --
    (r"IONI[SZC]", r"MG", 3.2, 6.2),                                  # never judged by total calcium's limits
    (r"CALCIUM", r"MG", 6.5, 13.0),
    (r"\bINR\b", None, None, 5.0),
)
FALSE_ALARM = "not critical (judged again)"
RENUMBERED = "re-numbered by Labmate (the same line under its new number)"          # S1529
_LAST = {}
_RULES = {"t": 0.0, "v": None}


def num(v):
    m = re.match(r"^\s*[<>]?\s*(-?\d+(?:\.\d+)?)\s*$", ("%s" % (v,)).replace(",", "") if v is not None else "")
    return float(m.group(1)) if m else None


def crit_rules():
    if _RULES["v"] is None or time.time() - _RULES["t"] > 30:
        out, v = CRIT_DEFAULT, J.setting_fin("lab.critical.rules", "") or ""
        if v.strip():
            try:
                out = tuple((r[0], r[1] if len(r) > 3 else None, r[-2], r[-1]) for r in json.loads(v))
            except (ValueError, TypeError, IndexError):
                out = CRIT_DEFAULT
        _RULES.update(t=time.time(), v=out)
    return _RULES["v"]


# S1416 (F: 12 false alarms at 15:00 16-Dec; a test whose unit did not arrive was read as thousands) -- the SCALE of a value
# is read from the normal range printed beside it, which is always in the value's own scale; the unit only when the range
# says nothing; never a guess. For each family: its name; then for each scale: the unit's words, where a normal range of
# that scale lies (from-low, from-high, to-low, to-high), the panic limits, the values that scale can hold; and the panic
# limits as a share of the normal range, for a range in a scale not known here.
FAMILIES = (
    (r"PLATELET", (("lakh", (1.0, 2.5, 3.0, 8.0), (0.2, None), (0.01, 20.0)),
                   ("thousand", (80.0, 250.0, 300.0, 800.0), (20.0, None), (1.0, 3000.0)),
                   ("cumm", (80000.0, 250000.0, 300000.0, 800000.0), (20000.0, None), (3000.0, 3000000.0))), (0.14, None)),
    (r"TOTAL LEU|\bTLC\b|T\.L\.C|\bWBC\b|LEUCOCYTE COUNT|LEUKOCYTE COUNT",
     (("thousand", (2.0, 15.0, 7.0, 45.0), (2.0, 30.0), (0.1, 500.0)),
      ("cumm", (2000.0, 15000.0, 7000.0, 45000.0), (2000.0, 30000.0), (50.0, 500000.0))), (0.5, 2.73)),
    (r"IONI[SZC]", (("mmol", (0.9, 1.3, 1.2, 1.6), (0.8, 1.55), (0.3, 2.6)),
                    ("mg", (3.8, 5.0, 4.8, 6.0), (3.2, 6.2), (2.6, 12.0))), (0.72, 1.17)),
    (r"CALCIUM", (("mg", (7.5, 9.5, 9.5, 12.0), (6.5, 13.0), (4.0, 25.0)),
                  ("mmol", (1.9, 2.4, 2.4, 3.0), (1.62, 3.25), (1.0, 4.0))), (0.76, 1.24)),
)
NOT_HB = re.compile(r"GLYC|A1C|MEAN|CORPUSC|\bMCH")                          # they carry the word, they are not the Hb


def scale_of_unit(unit):
    """'lakh' . 'thousand' . 'cumm' . 'mmol' . 'mg' of a unit as labs write it -- 'cu.mm', 'Lacs', '10^3/uL' -- else None."""
    u = re.sub(r"[\s.]", "", ("%s" % (unit or "")).replace("\u00b5", "u").replace("\u03bc", "u").upper())
    if not u:
        return None
    if re.search(r"LAKH|LAC(S|\b|/)|10[\^*]?5", u):
        return "lakh"
    if re.search(r"10[\^*E]*3|10\u00b3|THOU|K/U|10[\^*E]*9/L", u):
        return "thousand"
    if re.search(r"CUMM|CMM|/MM|MM3|MM\u00b3|/UL|MICROL", u):
        return "cumm"
    return "mmol" if "MMOL" in u else ("mg" if "MG" in u else None)


SUGAR_RX = CRIT_DEFAULT[8][0]                                             # S1608 (his 08:14 25-Dec): "critical value for sugar - 300 mg/dl"
SUGAR_HIGH = 300.0                                                         # for bills made from the install on; the low limit stays 50
assert SUGAR_RX == r"GLUCOSE|SUGAR"


def sugar_from(c, ops=None):
    """The time from which a bill's sugar is judged at 300: kept from the first sweep after the install, so the last 30 days
    are never judged again at the new limit (no flood of old sugars to Dr Bhawna)."""
    r = c.execute("SELECT v FROM lab_critical_meta WHERE k='sugar300_from'").fetchone() if J.has(c, "lab_critical_meta") else None
    if r:
        return r[0]
    v = J.stamp()
    if ops is not None:
        ops.append(("INSERT OR IGNORE INTO lab_critical_meta VALUES ('sugar300_from', ?)", (v,)))
    return v


def is_critical(name, unit, value, nfrom=None, nto=None, new=True):
    """'low' / 'high' when the value passes a panic limit for this test, else None. A value inside the normal range printed
    on its own report is never critical. new=False: a bill made before S1608, its sugar judged at the old 400."""
    x = num(value)
    if x is None:
        return None
    a, b = num(nfrom), num(nto)
    ranged = a is not None and b is not None and a < b
    if ranged and a <= x <= b:
        return None
    nm = ("%s" % (name or "")).upper()
    if crit_rules() is CRIT_DEFAULT:                       # his or Dr Bhawna's own limits (the setting) replace all this
        for rx, scales, share in FAMILIES:
            if re.search(rx, nm):
                return _by_scale(x, unit, a, b, ranged, scales, share)
        if re.search(r"H(A?)EMOGLOBIN|\bHB\b", nm) and NOT_HB.search(nm):
            return None
    un = ("%s" % (unit or "")).upper()
    rules = crit_rules()
    for rx, urx, lo, hi in rules:
        if re.search(rx, nm) and (urx is None or re.search(urx, un)):
            if new and rx == SUGAR_RX and rules is CRIT_DEFAULT:
                hi = SUGAR_HIGH
            return _past(x, lo, hi)
    return None


def _past(x, lo, hi):
    if lo is not None and x < float(lo):
        return "low"
    return "high" if hi is not None and x > float(hi) else None


def _by_scale(x, unit, a, b, ranged, scales, share):
    if ranged:
        for _n, (a0, a1, b0, b1), lim, _h in scales:
            if a0 <= a <= a1 and b0 <= b <= b1:
                return _past(x, *lim)
    u = scale_of_unit(unit)
    for n, _r, lim, _h in scales:
        if n == u:
            return _past(x, *lim)
    if ranged and a > 0:
        return _past(x, a * share[0] if share[0] else None, b * share[1] if share[1] else None)
    for _n, _r, lim, (h0, h1) in scales:                                   # nothing says the scale: critical in ANY scale
        if h0 <= x <= h1 and _past(x, *lim):                               # that can hold this value is shown, never hidden
            return _past(x, *lim)
    return None


_UNITS = {}


def units(c):
    """{code: unit} of the tests whose limits need one -- the last unit Labmate gave for the code (kept 10 minutes)."""
    key = c.execute("PRAGMA database_list").fetchone()[2]
    h = _UNITS.get(key)
    if h and time.time() - h[0] < 600:
        return h[1]
    out, rx = {}, re.compile("|".join(f[0] for f in FAMILIES))
    for code, nm in J.test_master(c)[0].items():
        if rx.search(("%s" % nm).upper()):
            r = c.execute("SELECT unit FROM lm_results WHERE code=? AND unit IS NOT NULL AND TRIM(unit)<>'' ORDER BY asof DESC"
                          " LIMIT 1", (code,)).fetchone()
            if r:
                out[code] = r[0]
    _UNITS[key] = (time.time(), out)
    return out


def ensure(c):
    for s in SCHEMA:
        c.execute(s)


def _log(c, src, ref):
    """(the last save of the report's values, the last print), as Labmate's log has them: ISO times or ''."""
    if not J.has(c, "lm_activity"):
        return "", ""
    r = dict(c.execute("SELECT CASE WHEN act IN ('SR','MR') THEN 's' ELSE 'p' END, MAX(at) FROM lm_activity WHERE +source=? AND"
                       " refno=? AND act IN ('SR','MR','P','DP') GROUP BY 1", (src, ref)).fetchall())
    return r.get("s") or "", r.get("p") or ""


def _since(c, ops):
    """The first bill day watched; kept from the first run, so an old list never floods the phones."""
    r = c.execute("SELECT v FROM lab_critical_meta WHERE k='since'").fetchone()
    first = r is None
    t = dt.date.fromisoformat(J.today())
    v = r[0] if r else (t - dt.timedelta(days=FIRST_DAYS)).isoformat()
    if first:
        ops.append(("INSERT OR IGNORE INTO lab_critical_meta VALUES ('since', ?)", (v,)))
    return max(v, (t - dt.timedelta(days=BACK_DAYS)).isoformat()), first


def sweep(c, force=False):
    """New critical values in, corrected-and-printed ones closed. Returns (opened, closed). Everything is read first, with
    nothing held; what changed is then written in one short go. A page never waits for the database: the cron writes."""
    key = c.execute("PRAGMA database_list").fetchone()[2]
    if not force and time.time() - _LAST.get(key, 0) < EVERY:
        return 0, 0
    _LAST[key] = time.time()
    if not J.has(c, "lab_critical_meta"):
        ensure(c)
    c.commit()
    if not J.has(c, "lm_results"):
        return 0, 0
    ops = []
    since, first = _since(c, ops)
    sfrom = sugar_from(c, ops)
    names, un = J.test_master(c)[0], units(c)
    have = dict(((r[0], r[1]), r[2:]) for r in c.execute(
        "SELECT bkey, rid, id, value, save_at, approved_value, closed_at, code FROM lab_critical"))
    have_which = dict(c.execute("SELECT id, which FROM lab_critical"))
    called = {}
    if J.has(c, "lab_crit_call"):
        called = {(a, b): (v, w, t) for a, b, v, w, t in c.execute("SELECT bkey, rid, value, called_by, called_at FROM"
                                                                   " lab_crit_call")}
    n_open = n_close = 0
    memo, now_rows, today = {}, {}, J.today()
    lines = c.execute(
        "SELECT b.source, b.refno, b.bill_date, b.srlno, r.rid, r.code, r.value, r.unit, r.nfrom, r.nto FROM bills b JOIN lm_results r ON"
        " r.source=b.source AND r.refno=b.refno WHERE +b.source=? AND b.bill_date>=? AND b.cancelled=0", (J.MACHINE, since)).fetchall()
    moved = _moved(have, lines)                                            # S1529: {(bkey, new rid): old rid}
    for src, ref, day, srl, rid, code, val, unit, nfrom, nto in lines:
        if J.is_bulk(srl):
            continue
        new = (day or "") >= sfrom
        k = (code, unit, val, nfrom, nto, new)
        if k not in memo:
            memo[k] = is_critical(names.get(code) or code, unit or un.get(code), val, nfrom, nto, new)
        bk, rid = J.bkey(src, ref), str(rid)
        now_rows.setdefault(bk, {})[rid] = (code, val, memo[k])
        if not memo[k]:
            continue
        h = have.get((bk, rid))
        old = moved.get((bk, rid)) if h is None else None
        if old is not None:                                                # S1529: the same line, re-numbered by Labmate
            h = have[(bk, old)]
            ops.append(("UPDATE lab_critical SET rid=? WHERE id=?", (rid, h[0])))
            if J.has(c, "lab_push_sent"):                                  # the phones told for the old number are told
                p0, p1 = "crit|%s|%s|" % (bk, old), "crit|%s|%s|" % (bk, rid)
                ops.append(("INSERT OR IGNORE INTO lab_push_sent (pkey, who, at, sent, failed) SELECT ? || substr(pkey, ?), who,"
                            " at, sent, failed FROM lab_push_sent WHERE substr(pkey, 1, ?) = ?", (p1, len(p0) + 1, len(p0), p0)))
        if h is None:
            sv = _log(c, src, ref)[0]
            ops.append(("INSERT OR IGNORE INTO lab_critical (bkey, rid, code, value, which, save_at, first_at, quiet) VALUES"
                        " (?,?,?,?,?,?,?,?)", (bk, rid, code, val, memo[k], sv, J.stamp(), 1 if first and day[:10] < today else 0)))
            x = called.get((bk, rid))
            if x and num(x[0]) == num(val):                                # answered before this kit, on this very value
                ops.append(("UPDATE lab_critical SET approved_by=?, approved_at=?, approved_value=? WHERE bkey=? AND rid=?",
                            (x[1], x[2], val, bk, rid)))
            else:
                n_open += 1
            continue
        hid, hval, hsave, happ, hclosed, _hc = h
        if happ is not None and num(happ) == num(val):
            continue                                                       # she approved this value
        sv = _log(c, src, ref)[0]
        if hclosed or happ is not None or num(hval) != num(val):
            ops.append(("UPDATE lab_critical SET value=?, which=?, save_at=?, quiet=0, approved_by=NULL, approved_at=NULL,"
                        " approved_value=NULL, closed_at=NULL, close_value=NULL WHERE id=?", (val, memo[k], sv, hid)))
            n_open += 1
        elif sv != (hsave or "") or have_which.get(hid) != memo[k]:
            ops.append(("UPDATE lab_critical SET save_at=?, which=? WHERE id=?", (sv, memo[k], hid)))
    for (bk, rid), (hid, hval, hsave, happ, hclosed, hcode) in have.items():
        if hclosed or happ is not None:
            continue
        rows = now_rows.get(bk) or {}
        x = rows.get(rid)
        if x is None:                                                      # Labmate gave the line a new number
            same = [(r, v) for r, v in rows.items() if v[0] == hcode]
            if len(same) == 1 and (bk, same[0][0]) in have:                # S1529: that line has its own row: this one is
                ops.append(("UPDATE lab_critical SET closed_at=?, close_value=? WHERE id=?", (J.stamp(), RENUMBERED, hid)))  # left behind
                n_close += 1
                continue
            x = same[0][1] if len(same) == 1 else None
        if x is None or x[2] or num(x[1]) is None:
            continue
        if num(x[1]) == num(hval):                                         # S1416: the SAME value, never critical at all: our
            ops.append(("UPDATE lab_critical SET closed_at=?, close_value=? WHERE id=?",        # own false alarm, withdrawn
                        (J.stamp(), FALSE_ALARM, hid)))
            n_close += 1
            continue
        src, _, ref = bk.partition("|")
        sv, pr = _log(c, src, ref)
        if sv and sv > (hsave or "") and pr and pr >= sv:
            ops.append(("UPDATE lab_critical SET closed_at=?, close_value=? WHERE id=?", (J.stamp(), x[1], hid)))
            n_close += 1
    if ops:
        if not force:
            c.execute("PRAGMA busy_timeout=1500")
        try:
            for q, a in ops:
                c.execute(q, a)
            c.commit()
        finally:
            if not force:
                c.execute("PRAGMA busy_timeout=20000")
    return n_open, n_close


def _moved(have, lines):
    """S1529: {(bkey, new rid): old rid} -- a held line whose number Labmate dropped, carried to the bill's one new line of the
    same test. Only when the bill has exactly one held line of that test that is gone and exactly one line of it not held."""
    now = {}
    for src, ref, _d, srl, rid, code, *_r in lines:
        if not J.is_bulk(srl):
            now.setdefault(J.bkey(src, ref), {})[str(rid)] = code
    gone = {}
    for (bk, rid), h in have.items():
        if bk in now and rid not in now[bk]:
            gone.setdefault((bk, h[5]), []).append(rid)
    out = {}
    for (bk, code), olds in gone.items():
        new = [r for r, cd in now[bk].items() if cd == code and (bk, r) not in have]
        if len(olds) == 1 and len(new) == 1:
            out[(bk, new[0])] = olds[0]
    return out


FLUIDS = (("G17", "CSF"), ("G13", "Pleural fluid"), ("G14", "Fluid"), ("G12", "Sputum"), ("G27", "Semen"))


def fluid(code):
    """S1423: 'CSF' . 'Pleural fluid' ... when the test is not a blood test (Labmate's group), else ''. The panic limits are the
    blood's: such a value stays on Dr Bhawna's list, but is named for what it is and never called low or high."""
    return next((n for g, n in FLUIDS if ("%s" % (code or "")).upper().startswith(g)), "")


def open_list(c, staff=False, force=False):
    """Every critical value still open, the newest first, as the homes and the pages show it."""
    try:
        sweep(c, force)
    except Exception as ex:                                                # noqa: BLE001 -- the list as it last stood
        print("lab_critical: sweep %s" % type(ex).__name__, file=sys.stderr)
        c.rollback()
    if not J.has(c, "lab_critical"):
        return []
    names, un = J.test_master(c)[0], units(c) if J.has(c, "lm_results") else {}
    sfrom = sugar_from(c)
    out = []
    for hid, bk, rid, code, val, which, first_at, quiet in c.execute(
            "SELECT id, bkey, rid, code, value, which, first_at, quiet FROM lab_critical WHERE approved_at IS NULL AND closed_at"
            " IS NULL ORDER BY first_at DESC, id DESC").fetchall():
        src, _, ref = bk.partition("|")
        b = c.execute("SELECT srlno, name, bill_date, refby FROM bills WHERE source=? AND refno=?", (src, ref)).fetchone() or \
            ("", "", "", "")
        r = c.execute("SELECT value, unit, nfrom, nto FROM lm_results WHERE source=? AND refno=? AND rid=?", (src, ref, rid)
                      ).fetchone() or (None, "", "", "")
        lab_no = J.norm_num(b[0])
        at = J.entry_info(c, src, ref)[0] or J.parse_t(b[2])
        fixed = r[0] if num(r[0]) is not None and not is_critical(
            names.get(code) or code, r[1] or un.get(code), r[0], r[2], r[3], (b[2] or "") >= sfrom) else None
        doc = (b[3] or "").strip()
        out.append({"id": "%s#%s" % (bk, rid), "bkey": bk, "rid": rid, "test": " · ".join(x for x in (fluid(code), names.get(code) or code) if x), "value": val,
                    "unit": r[1] or un.get(code) or "", "range": J.rng(r[2], r[3]), "which": "" if fluid(code) else which, "name": b[1] or "",
                    "lab_no": ref or lab_no, "lab_no_short": lab_no, "lab_no_full": ref, "doctor": doc, "ref_doctor": doc,
                    "strip_line": LK.strip(lab_no, at, b[2][:10] if b[2] else None), "corrected": fixed,
                    "since": first_at, "quiet": bool(quiet), "row": hid, "check": far(val, r[2], r[3], usual_range(c, code, names.get(code) or code) if num(r[2]) is None and num(r[3]) is None else None),
                    "report_url": "/finance/lab/report?k=%s" % bk, "url": LAB if staff else "/finance/lab/report?k=%s" % bk})
    return out


FAR = 8.0                                                                  # S1605: x times the normal range's top, or its foot divided


def far(value, nfrom, nto, usual=None):
    """True when the value lies so far outside its own printed normal range that a typing slip is likelier than the body
    (fasting sugar 1121 against 70 - 110): the alert still goes, with 'check the entry in Labmate'.
    S1617 (F-2426): a line that printed no range at all is judged against `usual` -- the range the lab itself prints most
    for that test (usual_range) -- so fasting sugar 1121 with no range printed is caught too."""
    x, a, b = num(value), num(nfrom), num(nto)
    if x is None:
        return False
    if a is None and b is None and usual:
        a, b = num(usual[0]), num(usual[1])
    return bool((b is not None and b > 0 and x > FAR * b) or (a is not None and a > 0 and x < a / FAR))


_USUAL = {}


def usual_range(c, code, name=""):
    """S1617 (F-2426): the normal range the lab itself prints most often for this test, as (low, high) text, else None:
    first under the test's own code; else, for a test of a kind with one scale (sugar, sodium, potassium, creatinine,
    haemoglobin, INR ...), under every test of the same kind on the panic list. Platelets, counts and calcium -- families
    written in more than one scale -- only under their own code, never pooled. Labmate's lm_results are only read; the
    counts are kept 10 minutes; any fault -> None (the line as before)."""
    try:
        if not J.has(c, "lm_results"):
            return None
        key = c.execute("PRAGMA database_list").fetchone()[2]
        h = _USUAL.get(key)
        if not h or time.time() - h[0] >= 600:
            cnt = {}
            for cd, a, b, n in c.execute(
                    "SELECT code, TRIM(nfrom), TRIM(nto), COUNT(*) FROM lm_results WHERE COALESCE(TRIM(nfrom),'')<>'' AND"
                    " COALESCE(TRIM(nto),'')<>'' GROUP BY code, TRIM(nfrom), TRIM(nto)"):
                x, y = num(a), num(b)
                if x is not None and y is not None and 0 <= x < y:
                    d = cnt.setdefault(cd, {})
                    d[(a, b)] = d.get((a, b), 0) + n
            h = (time.time(), cnt, dict(J.test_master(c)[0]))
            _USUAL[key] = h
        cnt, names = h[1], h[2]
        best = lambda d: max(d.items(), key=lambda kv: (kv[1], kv[0]))[0] if d else None      # noqa: E731
        if cnt.get(code):
            return best(cnt[code])
        nm = ("%s" % (name or names.get(code) or "")).upper()
        if not nm or any(re.search(f[0], nm) for f in FAMILIES):
            return None
        for rx, _u, _lo, _hi in CRIT_DEFAULT:
            if re.search(rx, nm):
                hb = bool(NOT_HB.search(nm))
                pool = {}
                for cd, d in cnt.items():
                    n2 = ("%s" % (names.get(cd) or "")).upper()
                    if re.search(rx, n2) and bool(NOT_HB.search(n2)) == hb and not any(re.search(f[0], n2) for f in FAMILIES):
                        for k2, v2 in d.items():
                            pool[k2] = pool.get(k2, 0) + v2
                return best(pool)
        return None
    except Exception as ex:                                                # noqa: BLE001 -- the line as before
        print("lab_critical: usual_range %s" % type(ex).__name__, file=sys.stderr)
        return None


def approve(c, who, bk, rid):
    """Her word on the value as it stands. False when there is no such reading."""
    ensure(c)
    src, _, ref = bk.partition("|")
    r = c.execute("SELECT value, code FROM lm_results WHERE source=? AND refno=? AND rid=?", (src, ref, rid)).fetchone() \
        if J.has(c, "lm_results") else None
    h = c.execute("SELECT id, value FROM lab_critical WHERE bkey=? AND rid=?", (bk, rid)).fetchone()
    if not r and not h:
        return None
    val = h[1] if h else r[0]
    c.execute("INSERT OR IGNORE INTO lab_critical (bkey, rid, code, value, save_at, first_at, quiet) VALUES (?,?,?,?,'',?,1)",
              (bk, rid, r[1] if r else None, val, J.stamp()))
    c.execute("UPDATE lab_critical SET approved_by=?, approved_at=?, approved_value=? WHERE bkey=? AND rid=? AND approved_at IS"
              " NULL", (who, J.stamp(), val, bk, rid))
    return val


def line(x, hi=False):
    """'POTASSIUM 6.8 mmol/L ↑ · normal 3.5–5.1 · Dr Khanduja' and, once corrected, what it waits for."""
    rng = x["range"] if x["range"].strip("–") else ""
    bits = ["%s %s %s %s" % (x["test"], x["value"], x["unit"], {"high": "↑", "low": "↓"}.get(x["which"], "")),
            ("normal %s" % rng) if rng else "", LK.doc(x["doctor"])]
    if x["corrected"] is not None:
        bits.append(("अब %s, रिपोर्ट दोबारा नहीं छपी" if hi else "now %s, not printed again yet") % x["corrected"])
    if x.get("check"):                                                     # S1605
        bits.append("Labmate में एंट्री जाँचें" if hi else "check the entry in Labmate")
    return re.sub(r"  +", " ", " · ".join(b.strip() for b in bits if b and b.strip()))


def pushes(c):
    """The phone alerts of every open value: Dr Bhawna, Ranjit and Sukhveer, once for each value."""
    out = []
    words = lambda v: [w.strip().lower() for w in str(v or "").split(",") if w.strip()]      # noqa: E731
    desk = words(J.setting_fin("lab.desk.logins", "") or "bhawna")
    lab = words(J.setting_fin("lab.urgent.logins", "") or "sukhveer,ranjit")
    for x in open_list(c, force=True):
        if x["quiet"] or x["corrected"] is not None:
            continue
        title = "Critical: %s %s %s" % (x["test"][:40], x["value"], x["unit"])
        body = " · ".join(v for v in (x["name"][:40], x["strip_line"], LK.doc(x["doctor"])) if v)
        for u in desk + [w for w in lab if w not in desk]:
            out.append(("crit|%s|%s|%s|%s" % (x["bkey"], x["rid"], x["value"], u), u, title.strip(), body,
                        ALERTS if u in desk else LAB, "lab-crit-%s" % x["row"]))
    return out

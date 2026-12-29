#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_volumes.py -- S1714_LAB_TEST_VOLUMES (NK Pathology, session 814, 29-Dec-2026; D1742, plan S813_TEST_VOLUMES_PLAN, his FINAL of 16:23 on
mock-up v1 MsYuzqKSjpS1xwF5UViZ1J). THIS PROJECT'S FILE. For him and Dr Bhawna alone (lab_masters_page.may, as the Costs page).

His words, 29-Dec-2026 11:58 / 12:07: "collect data on the various parameters which are tested and their volume monthly so that later on we can use that
data"; "the monthly, annual, various views should be there, at cost also, as you have the reagent cost per test with you for both semi-automated and the
proposed ERBA EM200."

  /finance/lab/volumes             the page: five views (This month . The year . One test . By source . EM200 check), a month picker, Now / EM200, Excel
  /finance/lab/volumes/api/state   what the page draws from (JSON; counts and costs only -- no patient name, number or Lab No.)
  /finance/lab/volumes/xlsx        the same as an Excel file (openpyxl): This month, The year, By source, EM200 check; both costs side by side
  /finance/lab/volumes/again       POST {ym}: a closed month read again and frozen anew, with a note (his or Dr Bhawna's tap)

WHERE THE NUMBERS COME FROM (all read from lab.db opened mode=ro; Labmate is never written):
  * a PARAMETER = one result line (lm_results) of a bill of the lab PC (bills, source labpc, not cancelled, not the 7000 / 8000 sugar series), from
    1-Apr-2026. A CBC counts its 20 lines, a KFT its 5 -- the number a reagent is used for.
  * the TEST a line belongs to: the test master's own keys (lab_master.master -- 'lm:<code>' or the rates row's code5, exactly as lab_costs.reagents maps
    them; a group or subgroup key such as lm:G03 takes every code under it, the longest first). A line booked under a package (a G00 code) whose test is
    run as one (not in lab_test_list.PANELS -- the CBC) counts under that package; a panel's lines (KFT, LFT, lipids) under their own tests. A code the
    master does not know goes under 'Not in the master', by Labmate's own name: nothing is lost.
  * TESTS DONE = the bills carrying a test (one CBC = one, whatever its lines). Reagents = tests done x the reagent cost of one test, on either set-up
    (lab_master's m_cost rows; COST_ASK / COST_ASK_EM200 mark 'to confirm').
  * the SOURCE of a bill: DTH hospital = lab_journey_web._co_tag (the company: DTH OPD / IPD, Ayushman, TPA); a centre = lab_month.centre_of (the slip's
    book, else the referring doctor's centre); else walk-in. Sugar slips = lab_journey_web._sugar_n on both PCs' copies, each day, as random blood sugar.
  * a CLOSED month is frozen in lab_vol_month (written here only, through lab_masters_page.con_rw) by this file's own nightly line (02:40 IST), from the
    1st at 02:00 of the month after; the page reads the frozen rows and reads the current month live (again every two minutes at most).

+ S1716_LAB_VOLUMES_HEADINGS (session 814, 29-Dec-2026, read on his live data after S1714): Labmate's report-heading lines (a bare group
  code: G01, G02, G06, G08 ... -- "BIOCHEMICAL EXAMINATION REPORT") are not parameters, nor the lipid profile's INTERPRETATION (G02S02T14, as
  lab_card.skip); a line the master does not know, booked under a package the master knows, counts under that package (the lipid profile's VLDL and
  its two ratios). 'refreeze' freezes every closed month again with a note.

+ S1721_LAB_VOLUMES_REVIEW (session 818, 29-Dec-2026, his review of the page 19:48):
  * the semi-automatic costs are the page's figures; the EM200 is a proposed machine, shown only on its switch and its own tab;
  * a parameter is a line with a RESULT in it: headings of every level (G01, G01S05, a profile's own name) and lines Labmate prints empty (basophils,
    casts ...) are not counted; a test with no typed value at all (its report is a text) counts one;
  * TLC, DLC, platelets and the small haemogram sets count as a CBC, one a bill; the lines of a Screen count under their own tests;
  * a lipid profile's cholesterol, triglycerides, HDL and LDL carry no second cost: n_cost = the tests that are charged (a new column of lab_vol_month);
  * urine albumin and sugar belong to the urine R/M, urine culture is sent out: no cost is asked for them; GGT and ionic calcium have no figure of the
    semi-automatic machine in his sheets: blank until he types one on Costs;
  * the EM200's glucose = every blood sugar, the slips too; HbA1c, CRP and RA factor on it at the lab's own volume (the kit's controls shared by fewer tests).

Off: /root/labdata/_off/VOLUMES_OFF stops the nightly freeze and the two links (the page itself stays, read-only)."""
import datetime as dt
import io
import json
import os
import re
import sys
import time

from flask import Response, jsonify, request

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import lab_masters_page as P                                               # noqa: E402
import lab_master as M                                                     # noqa: E402
import lab_test_list as TL                                                 # noqa: E402

KIT = "S1721_LAB_VOLUMES_REVIEW"                                           # S1714_LAB_TEST_VOLUMES, S1716, then S1721; S1722: cost() alone
PAGE = "/finance/lab/volumes"
STATE, XLSX, AGAIN = PAGE + "/api/state", PAGE + "/xlsx", PAGE + "/again"
COSTS = M.PAGE + "/costs"
ME = "/finance/lab/me"
FIRST = "2026-04"                                                          # FY 2026-27 first; earlier months only on his word
FREEZE_HOUR = 2                                                            # a month is frozen from 02:00 IST on the 1st of the next
SRC = ("w", "d", "c", "s")
SRC_NAME = ("Walk-in (NK)", "DTH hospital", "Centres", "Sugar slips")
OTHER = "Not in the master"
GROUPS = tuple(TL.GROUPS) + (OTHER,)
SUGAR = "lm:G02S01T06"                                                     # the sugar slips are random blood sugar
LIVE_SECONDS = 120
LAB_HOME = os.environ.get("LAB_HOME", "/root/labdata")
OFF = os.path.join(LAB_HOME, "_off", "VOLUMES_OFF")
SCHEMA = ("CREATE TABLE IF NOT EXISTS lab_vol_month (ym TEXT NOT NULL, test_id TEXT NOT NULL, src TEXT NOT NULL, n_lines INTEGER NOT NULL,"
          " n_bills INTEGER NOT NULL, cost_now REAL, cost_em REAL, frozen_at TEXT NOT NULL, PRIMARY KEY (ym, test_id, src))",
          "CREATE TABLE IF NOT EXISTS lab_vol_note (id INTEGER PRIMARY KEY AUTOINCREMENT, ym TEXT NOT NULL, at TEXT NOT NULL, who TEXT, what TEXT)")
ALL = "*"                                                                  # the row of a month's bills: test_id '*'
HEADING = re.compile(r"^(G\d+(S\d+)?|G00S\d+T\d+)$")                      # S1716 / S1721: a group's, a subgroup's or a profile's own heading line
# S1716: the lipid INTERPRETATION; S1721: total lipids (never filled), the thyroid NOTE, the CSF report's inner headings
NOT_LINES = ("G02S02T14", "G02S02T05", "G06S02T09", "G17S01T08", "G17S01T10", "G17S01T14", "G17S01T20")
CBC, LIPID, HB = "lm:G00S01T09", "lm:G00S02T08", "hb"
HAEMO = re.compile(r"^(G01S01T(03|15|22|24)|G01S03T(14|15|16|20|4[3-9]|5[01])|G01S05T\d+)$")     # what the CBC counter gives in one run
AS_CBC = ("tlc", "lm:G01S05", "platelet count", "absolute eosinophil count", "lm:G00S01T08", "lm:G00S01T10", "lm:G00S01T16")
LIPID_LINES = ("G02S02T09", "G02S02T12", "G02S02T13")                      # VLDL and the two ratios: only a lipid profile has them
LIPID_PARTS = ("cholesterol", "triglycerides", "lm:G02S02T08", "lm:G02S02T10")
OWN_ESR = ("esr", "lm:G01S01T12")
NOT_COSTED = {"albumin": "in Urine R/M", "lm:G03S02T03": "in Urine R/M", "urine pus sputum for c s": "sent out"}                       # his word, 29-Dec-2026
BORROWED = ("lm:G02S01T41", "lm:G02S01T76")                                # GGT, ionic calcium: the starting figure is another machine's
GLUCOSE = ("lm:G02S01T02", "blood sugar pp", "lm:G02S01T06")               # the EM200 runs every one of them as glucose
# the EM200's tests whose controls cost a fixed sum a month (his June 2026 model): rupees a test, rupees a month
EM_FIXED = {"lm:G01S03T18": (99.81, 20800), "lm:G08S03T02": (22.68, 1665), "r a factor quantitative": (62.18, 832)}

# The ERBA CPRT sheet (ERBA EM200 CPRT Analysis copy.xlsx, May 2026): the 19 biochemistry parameters and the volume a month it assumed. Typed here; the
# file is never read at run time.
ERBA_CPRT = {"lm:G02S01T02": ("Glucose", 3750), "urea": ("Urea", 1250), "creatinine": ("Creatinine", 2000), "lm:G02S01T13": ("Bilirubin total", 600),
             "direct bilirubin": ("Bilirubin direct", 600), "lm:G02S01T16": ("Total protein", 75), "lm:G02S01T17": ("Albumin", 75), "sgot": ("SGOT", 2000),
             "sgpt": ("SGPT", 1000), "alkaline phosphatase": ("ALP", 1500), "calcium": ("Calcium", 750), "cholesterol": ("Cholesterol", 1750),
             "lm:G02S02T08": ("HDL", 875), "lm:G02S02T10": ("LDL", 875), "uric acid": ("Uric acid", 125), "triglycerides": ("Triglycerides", 1750),
             "lm:G01S03T18": ("HbA1c", 2000), "r a factor quantitative": ("RF", 25), "lm:G08S03T02": ("CRP", 125)}

_LIVE = {}
ERR = {"last": None}


def off():
    return os.path.exists(OFF)


def now_ist():
    return dt.datetime.now(P.IST)


def _ym(y, m):
    return "%04d-%02d" % (y + (m - 1) // 12, (m - 1) % 12 + 1)


def nxt(ym):
    return _ym(int(ym[:4]), int(ym[5:]) + 1)


def month_name(ym):
    return dt.date(int(ym[:4]), int(ym[5:]), 1).strftime("%b %Y")


def months(today=None):
    """FIRST .. the current month"""
    d = today or now_ist().date()
    out, m = [], FIRST
    while m <= "%04d-%02d" % (d.year, d.month):
        out.append(m)
        m = nxt(m)
    return out


def closed(ym, at=None):
    """a month is closed (to be frozen) from 02:00 IST on the 1st of the next"""
    t = at or now_ist()
    n = nxt(ym)
    start = dt.datetime(int(n[:4]), int(n[5:]), 1, FREEZE_HOUR, tzinfo=P.IST)
    return t >= start


# ------------------------------------------------------------------------------------------------------------- the test of a line
def code_map(L):
    """(exact {Labmate code: test id}, prefixes [(group/subgroup code, test id)] longest first) -- lab_costs.reagents' mapping, twins too"""
    rows, exact = (L.get("m5") or {}).get("by_key") or {}, {}
    for t in L["tests"]:
        for k in t["keys"]:
            x = k[3:] if k.startswith("lm:") else (rows.get(k) or {}).get("code5")
            if x:
                exact.setdefault(str(x).strip(), t["id"])
    for t in L["tests"]:
        for k, _n in t.get("twin") or ():
            exact.setdefault(str(k).strip(), t["id"])
    pre = sorted(((x, i) for x, i in exact.items() if not re.match(r"^G\d+S\d+T\d+$", x)), key=lambda p: (-len(p[0]), p[0]))
    return exact, pre


def test_of(code, exact, pre):
    if not code:
        return None
    if code in exact:
        return exact[code]
    for x, i in pre:
        if code.startswith(x):
            return i
    return None


def skip(code):
    """comment lines, report headings (a bare group code), fees and the imaging templates are not parameters"""
    import lab_journey as J                                                # noqa: PLC0415
    return not code or code.startswith("G99") or bool(HEADING.match(code)) or code in NOT_LINES or code in getattr(J, "FEE", ()) or code[:3] in M.IMAGING


def line_test(code, booked, exact, pre):
    """the test one result line counts under (None = not in the master)"""
    tc = test_of(code, exact, pre)
    tb = test_of(booked, exact, pre) if booked and booked != code else None
    if HAEMO.match(code) or tc in AS_CBC:                                  # S1721: whatever it was booked under
        return CBC
    if code in LIPID_LINES:
        return LIPID
    if tb in AS_CBC or tb == CBC:                                          # the ESR of a small set stays an ESR
        return tc if tc in OWN_ESR else CBC
    if booked and booked.startswith(("G00S05", "G00S06")):                 # a Screen, a package: every line under its own test
        return tc or (tb if tb in TL.PANELS else None)
    if tb and booked.startswith("G00") and tb not in TL.PANELS and tb != tc:
        return tb
    return tc or tb                                                        # S1716: unknown alone, known by its package -> the package


# ------------------------------------------------------------------------------------------------------------- reading a month
def _src_of(c, b, BK, req):
    import lab_journey as J                                                # noqa: PLC0415
    import lab_journey_web as W                                            # noqa: PLC0415
    import lab_month as LM                                                 # noqa: PLC0415
    if W._co_tag(b.get("company"))[0]:
        return 1
    slip = None
    if J.has(c, "lab_match") and J.has(c, "lab_sample"):
        s = W._rec_entry(c, J.bkey(b["source"], b["refno"]))
        slip = (s or {}).get("slip_no")
    cen = LM.centre_of(b, slip or req.get(b["refno"]), BK)[0]
    return 2 if cen else 0


def _days_of(ym, today):
    d, out = dt.date(int(ym[:4]), int(ym[5:]), 1), []
    while d.strftime("%Y-%m") == ym and d <= today:
        out.append(d.isoformat())
        d += dt.timedelta(days=1)
    return out


def compute(c, L, ym, today=None):
    """{"vol": {test id: [lines w d c s, tests w d c s, charged w d c s]}, "bills": [w, d, c, s], "names": {an id not in the master: its name}} of one month"""
    import lab_journey as J                                                # noqa: PLC0415
    import lab_journey_web as W                                            # noqa: PLC0415
    today = today or now_ist().date()
    exact, pre = code_map(L)
    vol, names, bills = {}, {}, [0, 0, 0, 0]
    a, z = ym + "-01", nxt(ym) + "-01"
    if P._has(c, "bills") and P._has(c, "lm_results"):
        try:
            lm_names = J.test_master(c)[0]
        except Exception:                                                  # noqa: BLE001 -- the names only
            lm_names = {}
        BK = J.books(c) if J.has(c, "lab_book") else []
        have = J.cols(c, "bills")
        req = dict(c.execute("SELECT refno, req_no FROM bills WHERE source=? AND bill_date>=? AND bill_date<?", (J.MACHINE, a, z))) if "req_no" in have else {}
        sel = [x for x in ("source", "refno", "srlno", "company", "refby") if x in have]
        bl = {}
        for r in c.execute("SELECT %s FROM bills WHERE source=? AND bill_date>=? AND bill_date<? AND COALESCE(cancelled,0)=0" % ", ".join(sel),
                           (J.MACHINE, a, z)):
            b = dict(zip(sel, r))
            if not J.is_bulk(b.get("srlno")):
                bl[b["refno"]] = b
        src, seen = {}, {}
        for ref, code, booked, value in c.execute("SELECT r.refno, r.code, r.booked, r.value FROM lm_results r JOIN bills b ON b.source=r.source AND b.refno=r.refno"
                                           " WHERE b.source=? AND b.bill_date>=? AND b.bill_date<? AND COALESCE(b.cancelled,0)=0", (J.MACHINE, a, z)):
            if ref not in bl:
                continue
            code, booked = str(code or "").strip(), str(booked or "").strip()
            if skip(code):
                continue
            i = line_test(code, booked, exact, pre)
            if i is None:
                i = "?:" + code
                names.setdefault(i, "%s (%s)" % (M._clean(lm_names.get(code) or code), code))
            if ref not in src:
                src[ref] = _src_of(c, bl[ref], BK, req)
                bills[src[ref]] += 1
            seen.setdefault(ref, {}).setdefault(i, 0)
            seen[ref][i] += 1 if str(value or "").strip() else 0
        for ref, ts in seen.items():                                       # S1721: a bill at a time
            k = src[ref]
            if CBC in ts and HB in ts:                                     # an Hb typed beside a TLC: the same run of the counter
                ts[CBC] += ts.pop(HB)
            for i, n in ts.items():
                v = vol.setdefault(i, [0] * 12)
                v[k] += max(n, 1)
                v[4 + k] += 1
                v[8 + k] += 0 if i in LIPID_PARTS and LIPID in ts else 1
    sug = 0
    for d in _days_of(ym, today):
        for path, source in ((P.LAB_DB, J.MACHINE), (W.DTH_DB, None)):
            sug += W._sugar_n(d, path, source) or 0
    if sug:
        i = SUGAR if SUGAR in L["by"] else "?:G02S01T06"
        if i not in L["by"]:
            names.setdefault(i, "Blood sugar random (G02S01T06)")
        v = vol.setdefault(i, [0] * 12)
        v[3] += sug
        v[7] += sug
        v[11] += sug
        bills[3] += sug
    return {"vol": vol, "bills": bills, "names": names}


def costs_of(L, i):
    t = L["by"].get(i)
    if not t or i in NOT_COSTED:
        return [None, None]
    return [None if i in BORROWED and not t["cost"]["now_by"] else t["cost"]["now"], t["cost"]["em"]]


# ------------------------------------------------------------------------------------------------------------- frozen months
def frozen(c):
    """{ym: {"at", "vol", "bills", "cost": {id: [now, em]}}} of the frozen months"""
    out = {}
    if not P._has(c, "lab_vol_month"):
        return out
    nc = "COALESCE(n_cost, n_bills)" if "n_cost" in [r[1] for r in c.execute("PRAGMA table_info(lab_vol_month)")] else "n_bills"
    for ym, i, s, nl, nb, cn, ce, at, ch in c.execute("SELECT ym, test_id, src, n_lines, n_bills, cost_now, cost_em, frozen_at, %s FROM lab_vol_month ORDER BY ym" % nc):
        f = out.setdefault(ym, {"at": at, "vol": {}, "bills": [0, 0, 0, 0], "cost": {}, "names": {}})
        k = SRC.index(s) if s in SRC else None
        if k is None:
            continue
        if i == ALL:
            f["bills"][k] = nb
            continue
        v = f["vol"].setdefault(i, [0] * 12)
        v[k], v[4 + k], v[8 + k] = nl, nb, ch
        f["cost"][i] = [cn, ce]
        f["at"] = max(f["at"], at)
    return out


def notes(c):
    if not P._has(c, "lab_vol_note"):
        return {}
    out = {}
    for ym, at, who, what in c.execute("SELECT ym, at, who, what FROM lab_vol_note ORDER BY id"):
        out.setdefault(ym, []).append({"at": at, "who": who, "what": what})
    return out


def tables(c):
    for s in SCHEMA:
        c.execute(s)
    if "n_cost" not in [r[1] for r in c.execute("PRAGMA table_info(lab_vol_month)")]:
        c.execute("ALTER TABLE lab_vol_month ADD COLUMN n_cost INTEGER")   # S1721: the tests that carry a reagent cost


def freeze(ym, who, what, cr=None, L=None, today=None):
    """the month read and written to lab_vol_month as one (rows replaced together), and a note; returns the rows written"""
    c = cr or P.con_rw()
    try:
        tables(c)
        L = L or M.master(c)
        x = compute(c, L, ym, today)
        at = now_ist().strftime("%Y-%m-%d %H:%M")
        rows = []
        for i, v in sorted(x["vol"].items()):
            cn, ce = costs_of(L, i)
            for k, s in enumerate(SRC):
                if v[k] or v[4 + k]:
                    rows.append((ym, i, s, v[k], v[4 + k], cn, ce, at, v[8 + k]))
        for k, s in enumerate(SRC):
            rows.append((ym, ALL, s, 0, x["bills"][k], None, None, at, None))
        c.execute("BEGIN IMMEDIATE")
        c.execute("DELETE FROM lab_vol_month WHERE ym=?", (ym,))
        c.executemany("INSERT INTO lab_vol_month (ym, test_id, src, n_lines, n_bills, cost_now, cost_em, frozen_at, n_cost) VALUES (?,?,?,?,?,?,?,?,?)", rows)
        c.execute("INSERT INTO lab_vol_note (ym, at, who, what) VALUES (?,?,?,?)", (ym, at, who, what))
        c.commit()
        return len(rows)
    finally:
        if cr is None:
            c.close()


def freeze_due(at=None, cr=None):
    """every closed month from FIRST with no frozen row: frozen now. [(ym, rows)]"""
    t = at or now_ist()
    c = cr or P.con_rw()
    try:
        tables(c)
        have = set(r[0] for r in c.execute("SELECT DISTINCT ym FROM lab_vol_month"))
        done, L = [], None
        for ym in months(t.date()):
            if ym in have or not closed(ym, t):
                continue
            L = L or M.master(c)
            done.append((ym, freeze(ym, "the nightly", "frozen on the 1st after the month (%s)" % KIT, c, L, t.date())))
        return done
    finally:
        if cr is None:
            c.close()


# ------------------------------------------------------------------------------------------------------------- the state
def _live_key(c):
    try:
        return c.execute("SELECT COUNT(*), MAX(asof) FROM bills").fetchone()
    except Exception:                                                      # noqa: BLE001
        return None


def state(c, today=None):
    """everything the page and the Excel draw from"""
    t = now_ist()
    today = today or t.date()
    L = M.master(c)
    ms, fz = months(today), frozen(c)
    out = {"kit": KIT, "months": ms, "names": dict((m, month_name(m)) for m in ms), "frozen": {}, "notes": notes(c), "vol": {}, "bills": {}, "cost": {},
           "erba": dict((k, list(v)) for k, v in ERBA_CPRT.items()), "groups": list(GROUPS), "src": list(SRC_NAME), "live": ms[-1] if ms else None,
           "read_at": t.strftime("%d %b, %H:%M"), "closed": [m for m in ms if closed(m, t)]}
    extra = {}
    for m in ms:
        if m in fz:
            f = fz[m]
            out["frozen"][m] = f["at"]
            out["vol"][m], out["bills"][m], out["cost"][m] = f["vol"], f["bills"], f["cost"]
            continue
        key = (m, _live_key(c))
        if _LIVE.get(m) and _LIVE[m][0] == key and time.time() - _LIVE[m][1] < LIVE_SECONDS:
            x = _LIVE[m][2]
        else:
            x = compute(c, L, m, today)
            _LIVE[m] = (key, time.time(), x)
        out["vol"][m], out["bills"][m] = x["vol"], x["bills"]
        extra.update(x["names"])
    ids = set(i for m in ms for i in out["vol"][m]) | set(k for k in ERBA_CPRT if k in L["by"])
    if any(i.startswith("?:") and i not in extra for i in ids):
        try:
            import lab_journey as J                                        # noqa: PLC0415
            lm_names = J.test_master(c)[0]
        except Exception:                                                  # noqa: BLE001 -- the code then names it
            lm_names = {}
        for i in ids:
            if i.startswith("?:") and i not in extra:
                extra[i] = "%s (%s)" % (M._clean(lm_names.get(i[2:]) or i[2:]), i[2:])
    tests = []
    for i in ids:
        tt = L["by"].get(i)
        if tt:
            cn, ce = costs_of(L, i)
            tests.append({"id": i, "name": tt["name"], "st": NOT_COSTED.get(i),
                          "group": tt["group"] if tt["group"] in TL.GROUPS else OTHER, "price": tt["rate"], "now": cn, "em": ce,
                          "ask": [int(cn is not None and i in TL.COST_ASK and not tt["cost"]["now_by"]), 0]})
        else:
            tests.append({"id": i, "name": extra.get(i) or i[2:], "group": OTHER, "price": None, "now": None, "em": None, "ask": [0, 0], "st": None})
    out["tests"] = sorted(tests, key=lambda x: (GROUPS.index(x["group"]), x["name"].lower()))
    out["glucose"] = list(GLUCOSE)
    w = whole(out)
    for t in tests:                                                        # S1721: the EM200's fixed controls shared by the lab's own volume
        if t["id"] in EM_FIXED and not L["by"][t["id"]]["cost"]["em_by"]:
            each, month = EM_FIXED[t["id"]]
            t["em"] = round(each + month / max(done(out, t, w) / float(len(w)), 1.0), 2)
            for m in out["cost"]:
                if t["id"] in out["cost"][m]:
                    out["cost"][m][t["id"]] = [out["cost"][m][t["id"]][0], t["em"]]
    return out


# ------------------------------------------------------------------------------------------------------------- the sums (page and Excel alike)
def period(S, m):
    return list(S["months"]) if m == "FY" else [m] if m in S["months"] else [S["live"]]


def cost(S, t, ym, mode):
    v = (S["cost"].get(ym) or {}).get(t["id"])
    k = 0 if mode == "now" else 1
    return v[k] if v and v[k] is not None else (t["now"] if k == 0 else t["em"])      # S1722: a closed month without a cost takes the one typed since


def lines(S, t, ms, k=None):
    return sum(((S["vol"][m].get(t["id"]) or [0] * 12)[k] if k is not None else sum((S["vol"][m].get(t["id"]) or [0] * 12)[:4])) for m in ms)


def done(S, t, ms):
    return sum(sum((S["vol"][m].get(t["id"]) or [0] * 12)[4:8]) for m in ms)


def reag(S, t, ms, mode):
    """(rupees on the tests charged in these months, any month without a cost)"""
    s, gap = 0.0, False
    if t.get("st"):
        return s, gap
    for m in ms:
        n = sum((S["vol"][m].get(t["id"]) or [0] * 12)[8:])
        if not n:
            continue
        x = cost(S, t, m, mode)
        if x is None:
            gap = True
        else:
            s += x * n
    return s, gap


def whole(S):
    """the months that are whole (closed); the current month if none is"""
    w = [m for m in S["months"] if m in S["closed"]]
    return w or [S["live"]]


def erba_rows(S):
    by, w, out = dict((t["id"], t) for t in S["tests"]), whole(S), []
    for k, (lab, assumed) in ERBA_CPRT.items():
        t = by.get(k)
        if not t:
            continue
        real = int(round(sum(done(S, by[i], w) for i in (GLUCOSE if k == GLUCOSE[0] else (k,)) if i in by) / float(len(w))))
        out.append({"name": "Glucose (every blood sugar)" if k == GLUCOSE[0] else t["name"], "label": lab, "assumed": assumed, "real": real, "em": t["em"], "now": t["now"],
                    "em_m": None if t["em"] is None else t["em"] * real, "now_m": None if t["now"] is None else t["now"] * real})
    return out, w


# ------------------------------------------------------------------------------------------------------------- the Excel
def xlsx_bytes(S, m):
    from openpyxl import Workbook                                          # noqa: PLC0415
    from openpyxl.styles import Font                                       # noqa: PLC0415
    ms, wb, bold = period(S, m), Workbook(), Font(bold=True)
    label = "FY %s so far" % S["months"][0][:4] if m == "FY" else S["names"].get(ms[0], ms[0])

    def head(ws, row):
        ws.append(row)
        for x in ws[ws.max_row]:
            x.font = bold
    ws = wb.active
    ws.title = "This month"
    ws.append(["Test volumes and what they cost -- %s (no patient data)" % label])
    head(ws, ["Group", "Test", "Parameters done", "Tests done", "Price each", "Reagent each, semi-automatic", "Reagent each, EM200 (proposed)", "Reagents, semi-automatic",
              "Reagents, EM200 (proposed)", "EM200 minus semi-automatic"])
    for t in S["tests"]:
        n = lines(S, t, ms)
        if not n:
            continue
        a, ga = reag(S, t, ms, "now")
        b, gb = reag(S, t, ms, "em")
        ws.append([t["group"], t["name"], n, done(S, t, ms), t["price"], t["now"], t["em"], None if ga and not a else round(a, 2),
                   None if gb and not b else round(b, 2), None if ga or gb else round(b - a, 2)])
    ws = wb.create_sheet("The year")
    head(ws, ["Group", "Test"] + [S["names"][x][:3] for x in S["months"]] + ["Total parameters", "Tests done", "Reagents, semi-automatic", "Reagents, EM200 (proposed)"])
    for t in S["tests"]:
        vs = [lines(S, t, [x]) for x in S["months"]]
        if not sum(vs):
            continue
        ws.append([t["group"], t["name"]] + vs + [sum(vs), done(S, t, S["months"]), round(reag(S, t, S["months"], "now")[0], 2),
                                                   round(reag(S, t, S["months"], "em")[0], 2)])
    ws = wb.create_sheet("By source")
    head(ws, ["Group", "Test"] + list(SRC_NAME) + ["Total parameters"])
    for t in S["tests"]:
        vs = [lines(S, t, ms, k) for k in range(4)]
        if sum(vs):
            ws.append([t["group"], t["name"]] + vs + [sum(vs)])
    ws = wb.create_sheet("EM200 proposal")
    rows, w = erba_rows(S)
    ws.append(["The ERBA CPRT sheet (May 2026) against the lab's real tests a month, averaged over %s" % ", ".join(S["names"][x][:3] for x in w)])
    head(ws, ["Parameter", "Sheet assumed a month", "Real a month", "Real / assumed %", "EM200 reagent each", "EM200 a month at real volume", "Semi-automatic a month"])
    for r in rows:
        ws.append([r["name"], r["assumed"], r["real"], round(100.0 * r["real"] / r["assumed"]) if r["assumed"] else None, r["em"], r["em_m"], r["now_m"]])
    for sh in wb.worksheets:
        sh.column_dimensions["A"].width = 26
        sh.column_dimensions["B"].width = 34
    bio = io.BytesIO()
    wb.save(bio)
    return bio.getvalue()


# ------------------------------------------------------------------------------------------------------------- the doors
def _open():
    if not P.may():
        return None, Response("Not permitted.", status=403, mimetype="text/plain")
    try:
        return P.con_ro(), None
    except Exception:                                                      # noqa: BLE001
        return None, Response("The lab database is not readable just now.", status=503, mimetype="text/plain")


def api_state():
    c, bad = _open()
    if bad:
        return bad
    try:
        S = state(c)
    finally:
        c.close()
    r = jsonify(S)
    r.headers["Cache-Control"] = "no-store"
    return r


def api_xlsx():
    c, bad = _open()
    if bad:
        return bad
    try:
        S = state(c)
    finally:
        c.close()
    m = request.args.get("m") or S["live"]
    if m != "FY" and m not in S["months"]:
        m = S["live"]
    name = "NK_test_volumes_%s.xlsx" % ("FY" + S["months"][0][:4] if m == "FY" else m)
    return Response(xlsx_bytes(S, m), mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": "attachment; filename=%s" % name, "Cache-Control": "no-store"})


def api_again():
    u = P.user()
    if not P.may(u):
        return P._bad("Not permitted.", 403)
    j = request.get_json(silent=True) if request.is_json else None
    ym = str((j or {}).get("ym") or "")
    if not re.match(r"^20\d\d-(0[1-9]|1[0-2])$", ym) or ym < FIRST or not closed(ym):
        return P._bad("Only a closed month can be read again.")
    n = freeze(ym, u, "read again by %s from the page" % u)
    _LIVE.pop(ym, None)
    return jsonify({"ok": True, "rows": n})


CSS = """*{box-sizing:border-box}body{margin:0;background:#E3EBE8;color:#101C19;font-family:Inter,system-ui,sans-serif;font-size:15px}
button,input,select{font:inherit;color:inherit}
.hd{background:#0B5F5F;color:#fff;min-height:48px;padding:0 14px;display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap}
.hd h1{margin:0;font-size:18px}.hd a{color:#fff;font-size:14px;font-weight:600}
.pg{max-width:1240px;margin:0 auto;padding:14px 14px 110px;display:flex;flex-direction:column;gap:14px}
.band{background:#fff;border:1px solid #A9BAB3;border-radius:10px;padding:10px 12px;display:flex;gap:10px;align-items:center;flex-wrap:wrap}
.band .sp{flex:1}
.seg{display:inline-flex;border:1px solid #A9BAB3;border-radius:8px;overflow:hidden}.seg button{border:0;background:#fff;padding:7px 12px;font-weight:600;cursor:pointer;min-height:40px}
.seg button.on{background:#0B5F5F;color:#fff}
select,.btn{min-height:40px;border:1px solid #A9BAB3;border-radius:8px;background:#fff;padding:0 10px;font-weight:600}
.btn{cursor:pointer}.btn.p{background:#5B2C83;color:#fff;border-color:#5B2C83}
.hero{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px}
.bx{background:#fff;border:1px solid #A9BAB3;border-radius:10px;padding:10px 12px}.bx small{display:block;color:#4A5B55;font-size:12px;font-weight:600}
.bx b{display:block;font-size:26px;line-height:1.25;margin-top:2px}.bx .em{color:#1B5E38}.bx .now{color:#5B2C83}
.bx.k{background:#5B2C83;color:#fff;border-color:#5B2C83}.bx.k small{color:#E9DDF3}
.cd{background:#fff;border:1px solid #A9BAB3;border-radius:10px;padding:12px;display:flex;flex-direction:column;gap:10px}
.cd h2{margin:0;font-size:17px;color:#073F3F}.cd p{margin:0;color:#2F3F3A}
.tw{background:#fff;border:1px solid #A9BAB3;border-radius:10px;overflow-x:auto}
table{border-collapse:collapse;width:100%;font-size:14px}
th{background:#F3EAF8;color:#5B2C83;font-size:12px;text-align:right;padding:7px 9px;vertical-align:bottom;white-space:nowrap;position:sticky;top:0}
th:first-child,td:first-child{text-align:left}
td{border-top:1px solid #DCE5E1;text-align:right;padding:6px 9px;font-weight:600;white-space:nowrap}
td:first-child{white-space:normal;min-width:190px}
tr.g td{background:#D3E2DD;font-weight:700;text-align:left;cursor:pointer;padding:8px 9px}
tr.g td span{float:right;font-weight:600;color:#2F3F3A}
tr.t td:first-child{padding-left:18px}
tr.t:hover td{background:#F7FAF9}
td.mu,span.mu{color:#6B7B76;font-weight:600}
.pf{color:#1B5E38}.ls{color:#9B1C1C}.ask{color:#7A4510}
.hbar{display:inline-block;height:9px;background:#5B2C83;border-radius:3px;vertical-align:middle;margin-right:6px}
.chart{display:flex;align-items:flex-end;gap:6px;height:150px;padding:18px 4px 0;border-bottom:1px solid #A9BAB3}
.chart div{flex:1;background:#5B2C83;border-radius:4px 4px 0 0;position:relative;min-width:22px}
.chart div.cur{background:#C8A2E3}.chart div i{position:absolute;top:-18px;left:0;right:0;text-align:center;font-style:normal;font-size:11px;font-weight:700}
.axis{display:flex;gap:6px;padding:4px 4px 0}.axis span{flex:1;text-align:center;font-size:11px;font-weight:600;color:#4A5B55;min-width:22px}
.g2{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,420px),1fr));gap:14px;align-items:start}
.chip{display:inline-block;background:#EDF7F1;color:#1B5E38;border-radius:14px;padding:2px 9px;font-size:12px;font-weight:700;margin-left:6px;vertical-align:middle}
.chip.lock{background:#EEF0F3;color:#3B4A55}.chip.live{background:#F6E7B4;color:#5A3D00}
.tabs{display:flex;gap:6px;flex-wrap:wrap}.tabs button{border:1px solid #A9BAB3;background:#fff;border-radius:8px;padding:8px 12px;font-weight:700;cursor:pointer;min-height:40px}
.tabs button.on{background:#5B2C83;color:#fff;border-color:#5B2C83}
.filt{display:flex;gap:8px;flex-wrap:wrap;align-items:center}.filt input{min-height:40px;border:1px solid #A9BAB3;border-radius:8px;padding:0 10px;min-width:220px}
.note{font-size:13px;color:#4A5B55}.again{margin-left:8px;min-height:32px;font-size:13px}
.foot{position:fixed;left:0;right:0;bottom:0;background:#fff;border-top:1px solid #A9BAB3;padding:8px 14px;display:flex;gap:10px;align-items:center;font-size:13px;color:#4A5B55;z-index:5}
.foot a{color:#5B2C83;font-weight:700}
@media(max-width:820px){.pg{padding:10px 8px 110px}th:first-child,td:first-child{position:sticky;left:0;background:#fff;z-index:1}tr.g td:first-child{background:#D3E2DD}}
"""

JS = r"""(function(){
var S=null,V=(location.hash||'#month').slice(1),MO=null,MODE='now',ONE=null,OPEN={},Q='';
var VIEWS={month:'This month',year:'The year',one:'One test',source:'By source',em200:'EM200 proposal'};
if(!VIEWS[V])V='month';
function $(i){return document.getElementById(i)}
function E(s){return String(s==null?'':s).replace(/[&<>"']/g,function(m){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[m]})}
function n(v){return Math.round(v).toLocaleString('en-IN')}
function inr(v){if(v==null)return '—';return '₹'+n(v)}
function sum(a){return a.reduce(function(x,y){return x+y},0)}
function row(m,t){return (S.vol[m]||{})[t.id]||[0,0,0,0,0,0,0,0,0,0,0,0]}
function ms(){return MO==='FY'?S.months.slice():[MO]}
function L(t,xs,k){return sum(xs.map(function(m){var r=row(m,t);return k==null?r[0]+r[1]+r[2]+r[3]:r[k]}))}
function B(t,xs){return sum(xs.map(function(m){var r=row(m,t);return r[4]+r[5]+r[6]+r[7]}))}
function C(t,m,md){var v=(S.cost[m]||{})[t.id],k=md==='now'?0:1;return v&&v[k]!=null?v[k]:(k?t.em:t.now)}
function K(t,m){var r=row(m,t);return r[8]+r[9]+r[10]+r[11]}
function R(t,xs,md){var s=0,gap=false;if(t.st)return [0,false];xs.forEach(function(m){var b=K(t,m);if(!b)return;var c=C(t,m,md);if(c==null)gap=true;else s+=c*b});return [s,gap]}
function each(t,v,ask){return t.st?"<span class='mu'>"+E(t.st)+'</span>':v==null?"<span class='ask'>—</span>":inr(v)+(ask?" <span class='ask'>to confirm</span>":'')}
function spent(t,r){return t.st?"<span class='mu'>"+E(t.st)+'</span>':r[1]&&!r[0]?"<span class='ask'>no cost yet</span>":inr(r[0])}
function whole(){var w=S.months.filter(function(m){return S.closed.indexOf(m)>=0});return w.length?w:[S.live]}
function badge(){if(MO==='FY')return "<span class='chip'>"+E(S.names[S.months[0]].slice(0,3)+'–'+S.names[S.live])+"</span>";
 if(MO===S.live&&S.closed.indexOf(MO)<0)return "<span class='chip live'>live · read again "+E(S.read_at)+"</span>";
 return S.frozen[MO]?"<span class='chip lock'>closed month · frozen "+E(S.frozen[MO])+"</span><button class='btn again' data-again='"+MO+"'>Read this month again</button>":"<span class='chip live'>closed month · read live until tonight's freeze</span>"}
function title(){return "<div class='cd' style='padding:8px 12px'><h2>"+VIEWS[V]+badge()+"</h2></div>"}
function used(xs){return S.tests.filter(function(t){return L(t,xs)>0})}
function groups(ts,key){var out=[];S.groups.forEach(function(g){var x=ts.filter(function(t){return t.group===g}).sort(function(a,b){return key(b)-key(a)});if(x.length)out.push([g,x])});return out}
function hero(){var xs=ms(),ts=used(xs),tot=sum(ts.map(function(t){return L(t,xs)})),bills=sum(xs.map(function(m){return sum(S.bills[m]||[])})),
 cn=sum(ts.map(function(t){return R(t,xs,'now')[0]})),ce=sum(ts.map(function(t){return R(t,xs,'em')[0]})),none=ts.filter(function(t){return R(t,xs,MODE)[1]}).length,
 bio=sum(ts.filter(function(t){return t.group==='Biochemistry'}).map(function(t){return L(t,xs)}));
 return "<div class='hero'><div class='bx k'><small>"+E(MO==='FY'?'FY so far':S.names[MO])+"</small><b>"+n(tot)+"</b><small>parameters reported · "+n(bills)+" bills</small></div>"+
 "<div class='bx'><small>Tests done</small><b>"+n(sum(ts.map(function(t){return B(t,xs)})))+"</b><small>one CBC is one test</small></div>"+
 "<div class='bx'><small>Biochemistry parameters</small><b>"+n(bio)+"</b><small>sugar slips included</small></div>"+
 "<div class='bx'><small>Reagents</small><b class='now'>"+inr(cn)+"</b><small>today's machines, semi-automatic</small></div>"+
 (MODE==='em'?"<div class='bx'><small>If the EM200 were bought</small><b class='em'>"+inr(ce)+"</b><small>"+(ce<=cn?'would save '+inr(cn-ce):'would cost '+inr(ce-cn)+' more')+"</small></div>":'')+
 "<div class='bx'><small>No reagent cost yet</small><b class='ask'>"+none+"</b><small>tests · type them on <a href='"+D.costs+"'>Costs</a></small></div></div>"}
function filt(){return "<div class='filt'><input id='q' placeholder='Find a test…' value='"+E(Q)+"'><span class='note'>Sorted by volume inside each group. Tap a group to open or close it. Price × volume is not revenue — packages are billed as one.</span></div>"}
function vMonth(){var xs=ms(),ts=used(xs),all=sum(ts.map(function(t){return L(t,xs)}))||1,mx=Math.max.apply(null,ts.map(function(t){return L(t,xs)}).concat([1])),body='';
 var P2=MODE==='em',hdr="<thead><tr><th>Test</th><th>Parameters done</th><th>Tests done</th><th>Share</th><th>Price each</th><th>Reagent each</th>"+(P2?"<th>EM200 each (proposed)</th>":'')+"<th>Reagents this period"+(P2?", EM200":'')+"</th>"+(P2?"<th>EM200 minus today</th>":'')+"</tr></thead>";
 groups(ts,function(t){return L(t,xs)}).forEach(function(G){var g=G[0],x=G[1],gv=sum(x.map(function(t){return L(t,xs)})),gc=sum(x.map(function(t){return R(t,xs,MODE)[0]}));
  body+="<tr class='g' data-g='"+E(g)+"'><td colspan='"+(P2?9:7)+"'>"+(OPEN[g]?'▾':'▸')+' '+E(g)+"<span>"+n(gv)+" parameters · "+inr(gc)+"</span></td></tr>";if(!OPEN[g]&&!Q)return;
  x.forEach(function(t){var v=L(t,xs),r=R(t,xs,MODE),a=R(t,xs,'now'),b=R(t,xs,'em'),d=(a[1]||b[1])?null:b[0]-a[0];
   body+="<tr class='t'><td>"+E(t.name)+"</td><td><i class='hbar' style='width:"+Math.max(2,Math.round(70*v/mx))+"px'></i>"+n(v)+"</td><td class='mu'>"+n(B(t,xs))+"</td><td class='mu'>"+(100*v/all).toFixed(1)+"%</td><td class='mu'>"+inr(t.price)+"</td><td>"+each(t,t.now,t.ask[0])+"</td>"+(P2?"<td>"+each(t,t.em,0)+"</td>":'')+"<td>"+spent(t,r)+"</td>"+(P2?"<td class='"+(d==null?'mu':d<0?'pf':d>0?'ls':'mu')+"'>"+(d==null?'—':(d<0?'−':d>0?'+':'')+inr(Math.abs(d)))+"</td>":'')+"</tr>"})});
 return filt()+"<div class='tw'><table>"+hdr+"<tbody>"+body+"</tbody></table></div>"}
function vYear(){var xs=S.months,ts=used(xs),body='',w=whole();
 var hdr="<thead><tr><th>Test</th>"+xs.map(function(m){return '<th>'+E(S.names[m].slice(0,3))+(m===S.live&&S.closed.indexOf(m)<0?' (live)':'')+'</th>'}).join('')+"<th>"+E(S.names[xs[0]].slice(0,3)+'–'+S.names[xs[xs.length-1]].slice(0,3))+"</th><th>a month</th><th>Reagents"+(MODE==='now'?'':', EM200 (proposed)')+"</th></tr></thead>";
 groups(ts,function(t){return L(t,xs)}).forEach(function(G){var g=G[0];body+="<tr class='g' data-g='"+E(g)+"'><td colspan='"+(xs.length+4)+"'>"+(OPEN[g]?'▾':'▸')+' '+E(g)+"</td></tr>";if(!OPEN[g]&&!Q)return;
  G[1].forEach(function(t){var vs=xs.map(function(m){return L(t,[m])}),s=sum(vs),mx=Math.max.apply(null,vs.concat([1])),r=R(t,xs,MODE);
   body+="<tr class='t'><td>"+E(t.name)+"</td>"+vs.map(function(v){var a=0.08+0.5*v/mx;return "<td style='background:rgba(91,44,131,"+a.toFixed(2)+");color:"+(a>0.4?'#fff':'#101C19')+"'>"+n(v)+'</td>'}).join('')+"<td>"+n(s)+"</td><td class='mu'>"+n(L(t,w)/w.length)+"</td><td>"+spent(t,r)+'</td></tr>'})});
 return "<p class='note'>Every month since 1-Apr-2026, one row per test. Darker = busier. 'A month' is the average of the whole months. Closed months are frozen; the current month is live.</p>"+filt()+"<div class='tw'><table>"+hdr+"<tbody>"+body+"</tbody></table></div>"}
function vOne(){var xs=S.months,ts=used(xs);if(!ts.length)return "<div class='cd'><p>No result lines are here yet.</p></div>";
 var t=ts.filter(function(x){return x.id===ONE})[0]||ts.slice().sort(function(a,b){return L(b,xs)-L(a,xs)})[0];ONE=t.id;
 var vs=xs.map(function(m){return L(t,[m])}),mx=Math.max.apply(null,vs.concat([1])),s=sum(vs),w=whole();
 var sel="<select id='one'>"+ts.slice().sort(function(a,b){return a.name.localeCompare(b.name)}).map(function(x){return "<option value='"+E(x.id)+"'"+(x.id===ONE?' selected':'')+'>'+E(x.name)+'</option>'}).join('')+'</select>';
 var src=S.src.map(function(nm,i){var v=L(t,xs,i);return '<tr><td>'+E(nm)+'</td><td>'+n(v)+"</td><td class='mu'>"+(s?(100*v/s).toFixed(0):0)+'%</td></tr>'}).join(''),e=S.erba[t.id],a=R(t,xs,'now'),b=R(t,xs,'em');
 return "<div class='g2'><div class='cd'><h2>"+sel+"</h2><p>"+E(t.group)+' · price '+inr(t.price)+' · reagent '+(t.st?E(t.st):t.now==null?'not typed':inr(t.now))+(t.em==null?'':' · on the proposed EM200 '+inr(t.em))+"</p>"+
 "<div class='chart'>"+vs.map(function(v,i){return "<div class='"+(xs[i]===S.live&&S.closed.indexOf(xs[i])<0?'cur':'')+"' style='height:"+Math.max(1,Math.round(100*v/mx))+"%'><i>"+n(v)+'</i></div>'}).join('')+"</div><div class='axis'>"+xs.map(function(m){return '<span>'+E(S.names[m].slice(0,3))+'</span>'}).join('')+'</div>'+
 '<p><b>'+n(s)+'</b> parameters, <b>'+n(B(t,xs))+'</b> tests done since April · <b>'+n(B(t,w)/w.length)+"</b> tests a month · reagents since April <b class='now'>"+(t.st||a[1]&&!a[0]?'—':inr(a[0]))+"</b>, on the proposed EM200 <b class='em'>"+(t.st||b[1]&&!b[0]?'—':inr(b[0]))+'</b>'+(e?' · your ERBA sheet assumed <b>'+n(e[1])+'</b> a month':'')+'</p></div>'+
 "<div class='cd'><h2>Where it comes from</h2><div class='tw'><table><thead><tr><th>Source</th><th>Parameters</th><th>Share</th></tr></thead><tbody>"+src+"</tbody></table></div><p class='note'>Walk-in = NK's own bills; DTH = the hospital's patients (OPD, IPD, Ayushman, TPA); centres = the collection centres' patients; sugar = the 7000 / 8000 sugar slips on both PCs.</p>"+
 "<p class='note'>A parameter is one line with a result in it: headings, comments, interpretations and lines left empty are not counted. A test done is one bill carrying it — what a reagent is used for. TLC, DLC and platelets count as a CBC.</p></div></div>"}
function vSource(){var xs=ms(),ts=used(xs),body='',tots=[0,0,0,0];
 var hdr="<thead><tr><th>Test</th>"+S.src.map(function(s){return '<th>'+E(s)+'</th>'}).join('')+'<th>Total</th></tr></thead>';
 groups(ts,function(t){return L(t,xs)}).forEach(function(G){var g=G[0];body+="<tr class='g' data-g='"+E(g)+"'><td colspan='6'>"+(OPEN[g]?'▾':'▸')+' '+E(g)+'</td></tr>';
  G[1].forEach(function(t){var p=[0,1,2,3].map(function(k){return L(t,xs,k)});p.forEach(function(x,i){tots[i]+=x});if(!OPEN[g]&&!Q)return;
   body+="<tr class='t'><td>"+E(t.name)+'</td>'+p.map(function(x){return '<td>'+(x?n(x):"<span class='mu'>·</span>")+'</td>'}).join('')+'<td>'+n(L(t,xs))+'</td></tr>'})});
 return "<div class='hero'>"+S.src.map(function(s,i){return "<div class='bx'><small>"+E(s)+'</small><b>'+n(tots[i])+'</b><small>parameters</small></div>'}).join('')+'</div>'+filt()+"<div class='tw'><table>"+hdr+'<tbody>'+body+'</tbody></table></div>'}
function vEm(){var w=whole(),rows='',sa=0,sr=0,ce=0,cn=0,by={};S.tests.forEach(function(t){by[t.id]=t});
 Object.keys(S.erba).forEach(function(k){var t=by[k];if(!t)return;var g=k===S.glucose[0],a=S.erba[k][1],real=Math.round((g?sum(S.glucose.map(function(i){return by[i]?B(by[i],w):0})):B(t,w))/w.length);sa+=a;sr+=real;if(t.em!=null)ce+=t.em*real;if(t.now!=null)cn+=t.now*real;
  rows+="<tr class='t'><td>"+(g?'Glucose (every blood sugar)':E(t.name))+"</td><td class='mu'>"+n(a)+'</td><td>'+n(real)+"</td><td class='"+(real<a?'ls':'pf')+"'>"+(a?(100*real/a).toFixed(0):'—')+'%</td><td>'+inr(t.em)+'</td><td>'+(t.em==null?'—':inr(t.em*real))+'</td><td>'+(t.now==null?'—':inr(t.now*real))+'</td></tr>'});
 var span=w.map(function(m){return S.names[m].slice(0,3)}).join(', ');
 return "<div class='g2'><div class='cd'><h2>Your ERBA sheet's volumes against the lab's real ones</h2><p>The CPRT sheet (May 2026) priced the EM200 on <b>"+n(sa)+"</b> biochemistry tests a month. The lab's real figure, averaged over "+E(span)+", is <b>"+n(sr)+"</b> a month — <b>"+(sa?(100*sr/sa).toFixed(0):'—')+"%</b> of what the sheet assumed. The EM200 is a proposed machine; the lab does not have it. HbA1c, CRP and RA factor are priced at the lab's own volume, because fewer tests share the same monthly controls. Glucose counts every blood sugar, the sugar slips too.</p>"+
 "<div class='hero'><div class='bx'><small>Sheet assumed, a month</small><b>"+n(sa)+"</b></div><div class='bx'><small>Real, a month</small><b>"+n(sr)+"</b></div><div class='bx'><small>Reagents a month, EM200 at real volume</small><b class='em'>"+inr(ce)+"</b></div><div class='bx'><small>Same tests, semi-automatic</small><b class='now'>"+inr(cn)+"</b></div></div></div></div>"+
 "<div class='tw'><table><thead><tr><th>Parameter</th><th>Sheet assumed / month</th><th>Real / month</th><th>Real ÷ assumed</th><th>EM200 reagent each</th><th>EM200 reagents / month at real volume</th><th>Semi-automatic / month</th></tr></thead><tbody>"+rows+'</tbody></table></div>'}
function draw(){var b=$('body');if(!S)return;
 b.innerHTML=V==='month'?title()+hero()+vMonth():V==='year'?title()+vYear():V==='one'?vOne():V==='source'?title()+vSource():vEm();
 [].forEach.call($('tabs').children,function(x){x.classList.toggle('on',x.getAttribute('data-v')===V)});$('mon').style.visibility=V==='year'||V==='one'||V==='em200'?'hidden':'visible';
 var q=$('q');if(q){q.oninput=function(){Q=q.value.toLowerCase();var s=Q;[].forEach.call(b.querySelectorAll('tr.t'),function(r){r.style.display=!s||r.firstChild.textContent.toLowerCase().indexOf(s)>=0?'':'none'});[].forEach.call(b.querySelectorAll('tr.g'),function(r){r.style.display=s?'none':''})};if(Q){q.oninput();q.focus();q.setSelectionRange(Q.length,Q.length)}}
 var o=$('one');if(o)o.onchange=function(){ONE=o.value;draw()}}
function setup(){var mon=$('mon');mon.innerHTML=S.months.slice().reverse().map(function(m){return "<option value='"+m+"'>"+E(S.names[m])+(m===S.live&&S.closed.indexOf(m)<0?' (live)':'')+'</option>'}).join('')+"<option value='FY'>FY "+S.months[0].slice(0,4)+'-'+String(+S.months[0].slice(2,4)+1)+' so far</option>';
 MO=S.live;mon.value=MO;mon.onchange=function(){MO=mon.value;draw()};S.groups.forEach(function(g){OPEN[g]=g==='Biochemistry'});draw()}
$('tabs').onclick=function(e){var b=e.target.closest('button');if(!b)return;V=b.getAttribute('data-v');history.replaceState(null,'','#'+V);draw()};
$('mode').onclick=function(e){var b=e.target.closest('button');if(!b)return;MODE=b.getAttribute('data-m');[].forEach.call(this.children,function(x){x.classList.toggle('on',x===b)});draw()};
$('xl').onclick=function(){location.href=D.xlsx+'?m='+encodeURIComponent(MO||'')};
$('body').onclick=function(e){var g=e.target.closest('tr.g');if(g){var k=g.getAttribute('data-g');OPEN[k]=!OPEN[k];draw();return}
 var a=e.target.closest('[data-again]');if(a&&!a.disabled){a.disabled=true;a.textContent='Reading…';fetch(D.again,{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify({ym:a.getAttribute('data-again')})}).then(function(r){return r.json()}).then(function(j){if(j.ok)load();else{a.disabled=false;a.textContent=j.error||'Not read again';}}).catch(function(){a.disabled=false;a.textContent='No network — press again'})}};
function load(){fetch(D.state,{credentials:'same-origin',cache:'no-store'}).then(function(r){if(!r.ok)throw r.status;return r.json()}).then(function(j){var first=!S;S=j;if(first)setup();else draw()}).catch(function(x){$('body').innerHTML="<div class='cd'><p>The figures could not be read just now ("+E(x)+"). Open the page again.</p></div>"})}
load()})();"""


def page():
    if not P.may():
        return Response("Not permitted.", status=403, mimetype="text/plain")
    d = {"state": STATE, "xlsx": XLSX, "again": AGAIN, "costs": COSTS}
    tabs = "".join("<button data-v='%s'>%s</button>" % (k, t) for k, t in (("month", "This month"), ("year", "The year"), ("one", "One test"), ("source", "By source"),
                                                                         ("em200", "EM200 proposal")))
    h = ("<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>Test volumes and what they cost"
         "</title><style>" + CSS + "</style></head><body><div class='hd'><h1>Test volumes and what they cost</h1><a href='" + M.PAGE + "'>← Tests and packages</a></div>"
         "<div class='pg'><div class='band'><div class='tabs' id='tabs'>" + tabs + "</div><div class='sp'></div><select id='mon' aria-label='Month'></select>"
         "<div class='seg' id='mode'><button data-m='now' class='on'>Semi-automatic (in use)</button><button data-m='em'>EM200 (proposed)</button></div>"
         "<button class='btn p' id='xl'>Excel ⬇</button></div><div id='body'><div class='cd'><p>Reading every result line from 1-Apr-2026…</p></div></div></div>"
         "<div class='foot'>Reagent cost per test: from <a href='" + COSTS + "'>Tests and packages → Costs</a> (your October 2022 rate list for the semi-automatic machine, your June 2026 sheet for the rest). "
         "Fixed costs (staff, rent, power) stay on <a href='" + M.PAGE + "/expenses'>Monthly expenses</a> and are not added here. A closed month is frozen on the 1st; "
         "the current month is read again with every Labmate copy. Only you and Dr Bhawna see this page.</div>"
         "<script>window.D=" + json.dumps(d) + ";" + JS + "</script></body></html>")
    return Response(h, mimetype="text/html", headers={"Cache-Control": "no-store"})


LINK = ("<div style='margin:8px 0;padding:10px 12px;background:#fff;border:1px solid #A9BAB3;border-radius:10px;font-weight:600'>"
        "<a href='" + PAGE + "' style='color:#5B2C83;font-weight:700'>Test volumes and what they cost</a> — every test done each month since April, "
        "and its reagents.</div>")


def after(resp):
    """one line linking the page: on the Costs page (him and Dr Bhawna) and on his NK page"""
    try:
        p = request.path
        if off() or p not in (COSTS, ME) or request.method != "GET" or resp.status_code != 200 or (resp.mimetype or "") != "text/html":
            return resp
        if p == ME:
            import lab_staff as LS                                         # noqa: PLC0415
            if not LS.is_owner(LS.user()):
                return resp
            mark = "<main>"
        else:
            if not P.may():
                return resp
            mark = "<div class='pg'>"
        t = resp.get_data(as_text=True)
        if mark in t and PAGE not in t:
            resp.set_data(t.replace(mark, mark + LINK, 1))
    except Exception as ex:                                                # noqa: BLE001 -- the page as it was
        ERR["last"] = repr(ex)[:200]
    return resp


def attach(bp, fin_db_getter=None):
    """Called by lab_door.py after lab_master (S1445) and lab_month (S1517): the page, its three doors, the two links."""
    if getattr(P, "_fin_db", None) is None and fin_db_getter is not None:
        P._fin_db = fin_db_getter
    bp.add_url_rule(PAGE, "s1714_volumes", page)
    bp.add_url_rule(STATE, "s1714_volumes_state", api_state)
    bp.add_url_rule(XLSX, "s1714_volumes_xlsx", api_xlsx)
    bp.add_url_rule(AGAIN, "s1714_volumes_again", api_again, methods=["POST"])
    bp.after_request(after)
    return bp


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else ""
    if what == "freeze":
        if off():
            print("%s %s: off (%s) -- nothing frozen" % (now_ist().strftime("%Y-%m-%d %H:%M"), KIT, OFF))
            sys.exit(0)
        got = freeze_due()
        print("%s %s: %s" % (now_ist().strftime("%Y-%m-%d %H:%M"), KIT, ", ".join("%s frozen (%d rows)" % x for x in got) or "nothing due"))
    elif what == "refreeze":
        why = " ".join(sys.argv[2:]) or "read again"
        got_ = []
        for m_ in months():
            if closed(m_):
                got_.append((m_, freeze(m_, "the installer", why)))
        print("%s %s: %s" % (now_ist().strftime("%Y-%m-%d %H:%M"), KIT, ", ".join("%s frozen again (%d rows)" % x for x in got_) or "no closed month"))
    elif what == "check":
        c_ = P.con_ro()
        try:
            S_ = state(c_)
        finally:
            c_.close()
        for m_ in S_["months"]:
            v_ = S_["vol"][m_]
            print("%s %s: parameters %d . tests done %d . bills %s . tests %d . not in the master %d" % (
                m_, "frozen " + S_["frozen"][m_] if m_ in S_["frozen"] else "live", sum(sum(x[:4]) for x in v_.values()), sum(sum(x[4:8]) for x in v_.values()),
                "/".join(str(x) for x in S_["bills"][m_]), len(v_), sum(1 for i in v_ if i.startswith("?:"))))
    else:
        print("usage: lab_volumes.py freeze | refreeze <why> | check")

# -*- coding: utf-8 -*-
"""lab_test_run.py -- S1602_LAB_TEST_RUN (NK Pathology, session 766, 24-Dec-2026). His 19:52: 'Now proceed with the kit 2.' Kit 2 of the report check (D1640):
the TEST patient run. Mock-up https://claude.ai/artifact/MxuvvTbUGGsbu8wFVgfR8z (Main and the SCREEN 4 sample sheet).

  /finance/lab/tools/labmate/report/testrun         For him and Dr Bhawna (English): each agreed package, its sample sheet, and the check of the newest TEST bill that
                                                    books it, read from the result lines Labmate's copy brings to lab.db (lm_results, every 15 minutes):
                                                      A  a test of the package with no line (missing), a line that is not the package's (extra)
                                                      B  the same test twice (it prints twice)
                                                      C  the value in another test's row, a value other than the sheet's, nothing entered, no unit or a unit written the
                                                         old way, no normal range, a range back to front
                                                      E  the order Labmate made the lines in, against the agreed order (the print confirms it)
  /finance/lab/tools/labmate/report/testrun/sheet   ?p=<package code> -- the staff's sheet (Hindi): what to type for each test of the package. Every value is different,
                                                    one high and one low in each section, so a value in the wrong row is caught. Made once from the ranges and the decimals
                                                    Labmate's own lines use, then KEPT (lab_test_sheet): the check compares with the sheet the staff typed from.
  /finance/lab/tools/labmate/report/testrun/do      POST JSON {act: renew, p} -- the owner or a desk login: the next sheet of that package is made afresh.

What the print alone shows (a heading alone at a page's foot, a range split over two pages, the fonts, the high/low marks as printed, the order as printed) waits
for the PDF of the TEST print: the next kit, once the lab PC's survey (j_printroad_S766) says where Labmate keeps it.
Writes only its own table lab_test_sheet in lab.db. Labmate is never written. A TEST bill is not a patient: only bills named TEST are read for the check; the
ranges and decimals of a test are counted over all its lines, and only those counts leave the database.
"""
import datetime as dt
import json
import math
import os
import re
import statistics
import sys

from flask import jsonify, request

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import lab_journey as J                                                    # noqa: E402
import lab_journey_web as W                                                # noqa: E402
import lab_look as LK                                                      # noqa: E402
import lab_report_check as RC                                              # noqa: E402
import lab_staff as LS                                                     # noqa: E402
import lab_tools as LT                                                     # noqa: E402

KIT = "S1602_LAB_TEST_RUN"
PAGE = RC.PAGE + "/testrun"
SHEET = PAGE + "/sheet"
DO = PAGE + "/do"
IST = RC.IST
esc = LK.esc
SCHEMA = ("CREATE TABLE IF NOT EXISTS lab_test_sheet (id INTEGER PRIMARY KEY, pack TEXT NOT NULL, made_at TEXT, by_whom TEXT, rows TEXT NOT NULL,"
          " state TEXT NOT NULL DEFAULT 'current')")
TEST_NAME = re.compile(r"^\s*TEST\b", re.I)
NOT_TEST = " AND refno NOT IN (SELECT refno FROM bills WHERE upper(trim(name)) LIKE 'TEST%')"   # the TEST patient's own lines never teach the sheet
RECENT = 3000                                       # the newest lines of a test that its range, decimals and usual word are counted over
# lines Labmate may work out from others: given the value that agrees with the others, never a high or a low of their own, never a 'wrong row'
CALC = (("glob", r"\bGLOBULIN\b"), ("ag", r"\bA\s*/\s*G\b|ALB\w*\s*/\s*GLOB"), ("ibil", r"INDIRECT"), ("vldl", r"\bVLDL\b"), ("nonhdl", r"NON[- ]?HDL"),
        ("chol_hdl", r"(CHOL\w*|TC)\s*/\s*HDL"), ("ldl_hdl", r"LDL\s*/\s*HDL"), ("eag", r"\bE\.?A\.?G\b|ESTIMATED\s+AVERAGE"), ("bun_cr", r"BUN\s*/\s*CREAT"),
        ("abs", r"\bABSOLUTE\b|\bABS\b"))
# the tests the worked-out lines stand on, by name
BASE = (("tp", r"TOTAL\s+PROTEIN|PROTEINS?\s+TOTAL|^S\.?\s*PROTEIN"), ("alb", r"\bALBUMIN\b"), ("tbil", r"BILIRUBIN\s*\(?\s*TOTAL|TOTAL\s+BILIRUBIN|^S\.?\s*BILIRUBIN$"),
        ("dbil", r"DIRECT"), ("chol", r"CHOLESTEROL|\bCHOL\b"), ("tg", r"TRIGLYCERIDE"), ("hdl", r"\bHDL\b"), ("ldl", r"\bLDL\b"), ("a1c", r"HBA1C|GLYCOSYLATED|GLYCATED"),
        ("tlc", r"TOTAL\s+(LEUCOCYT|LEUKOCYT|WBC|W\.B\.C)|\bTLC\b"), ("urea", r"\bUREA\b|\bBUN\b"), ("cr", r"CREATININE"))
NEEDS = {"glob": {"tp", "alb"}, "ag": {"tp", "alb"}, "ibil": {"tbil", "dbil"}, "vldl": {"tg"}, "nonhdl": {"chol", "hdl"}, "chol_hdl": {"chol", "hdl"},
         "ldl_hdl": {"ldl", "hdl"}, "eag": {"a1c"}, "bun_cr": {"urea", "cr"}, "abs": {"tlc", "neut", "lymph", "mono", "eos", "baso"}}
DLC = (("neut", r"NEUTROPHIL|POLYMORPH", 62), ("lymph", r"LYMPHOCYTE", 29), ("mono", r"MONOCYTE", 6), ("eos", r"EOSINOPHIL", 3), ("baso", r"BASOPHIL", 0))
SKIP_NAME = r"INTERPRETATION|^REMARKS?$|^COMMENTS?$|^NOTE$|^METHOD"


# ---------------------------------------------------------------------------------------------- numbers
def num(v):
    s = str(v if v is not None else "").strip().replace(",", "")
    m = re.match(r"^[<>]?\s*(-?\d+(?:\.\d+)?)$", s)
    return float(m.group(1)) if m else None


def decs(v):
    s = str(v or "").strip()
    m = re.match(r"^-?\d+(?:\.(\d+))?$", s.replace(",", ""))
    return len(m.group(1) or "") if m else None


def fmt(x, d):
    return ("%%.%df" % d) % x


def same(a, b, d):
    """two values that are one and the same at the sheet's decimals (10.4 typed as 10.40 is the same)"""
    x, y = num(a), num(b)
    if x is None or y is None:
        return RC.norm(a).upper() == RC.norm(b).upper()
    return abs(x - y) < (0.5 * 10 ** -max(d, 0)) + 1e-9


def kind_of(name, d=None):
    n = RC.norm(name).upper()
    for k, rx in CALC:
        if re.search(rx, n):
            if k == "abs" and not re.search(r"NEUTRO|LYMPH|MONO|EOSIN|BASO", n):
                continue
            return k
    return None


def base_of(name):
    n = RC.norm(name).upper()
    if kind_of(n):
        return None
    for k, rx in BASE:
        if k == "dbil" and not re.search(r"BILIRUBIN", n):
            continue
        if re.search(rx, n):
            return k
    return None


def dlc_of(name, unit):
    n = RC.norm(name).upper()
    if re.search(r"\bABS", n):
        return None
    for k, rx, v in DLC:
        if re.search(rx, n):
            return k, v
    return None


# ---------------------------------------------------------------------------------------------- what Labmate's lines say of a test
def seen(c, codes):
    """{code: {lines, filled, range (lo, hi) or None, decimals, word}} -- counted over the newest lines of each test, every bill"""
    out = {}
    if not J.has(c, "lm_results"):
        return out
    for code in codes:
        rows = c.execute("SELECT value, nfrom, nto, unit FROM lm_results WHERE code=?" + NOT_TEST + " ORDER BY asof DESC LIMIT ?", (code, RECENT)).fetchall()
        us = {}
        for r in rows:
            if RC.norm(r[3]):
                us[RC.norm(r[3])] = us.get(RC.norm(r[3]), 0) + 1
        rows = [r[:3] for r in rows]
        vals = [r[0] for r in rows if RC.norm(r[0])]
        nums = [num(v) for v in vals if num(v) is not None]
        rg = {}
        for _v, a, b in rows:
            lo, hi = num(a), num(b)
            if lo is None and hi is None:
                continue
            rg[(lo, hi)] = rg.get((lo, hi), 0) + 1
        best = max(rg.items(), key=lambda kv: (kv[1], kv[0][1] is not None, kv[0][0] is not None))[0] if rg else None
        dd = {}
        for v in vals:
            k = decs(v)
            if k is not None:
                dd[k] = dd.get(k, 0) + 1
        words = {}
        for v in vals:
            if num(v) is None:
                w = RC.norm(v)
                if w and len(w) <= 40:
                    words[w] = words.get(w, 0) + 1
        out[code] = {"lines": len(rows), "filled": len(vals), "nums": len(nums), "range": best, "dec": max(dd.items(), key=lambda kv: (kv[1], -kv[0]))[0] if dd else None,
                     "word": max(words.items(), key=lambda kv: kv[1])[0] if words and len(nums) * 2 < len(vals) else None,
                     "median": statistics.median(nums) if nums else None, "unit": max(us.items(), key=lambda kv: kv[1])[0] if us else ""}
    return out


# ---------------------------------------------------------------------------------------------- the tests of a package, as lines
def _common(rows, share):
    """codes on at least `share` of the bills, in the place they usually take on a bill"""
    by = {}
    for ref, rid, code in rows:
        by.setdefault(ref, []).append((num(rid) if num(rid) is not None else 1e18, str(rid), code))
    cnt, pos = {}, {}
    for ls in by.values():
        ls.sort()
        one = list(dict.fromkeys(code for _n, _r, code in ls))
        for k, code in enumerate(one):
            cnt[code] = cnt.get(code, 0) + 1
            pos.setdefault(code, []).append(k / float(len(one)))
    n = len(by)
    keep = [k for k, v in cnt.items() if n and v >= share * n]
    return sorted(keep, key=lambda k: (sum(pos[k]) / len(pos[k]), k))


def member_lines(c, m):
    """[codes] -- the lines Labmate makes for one member of a package: a report part (G03S01) is its tests that Labmate's lines carry; a package Labmate's list
    does not open (a profile such as the haemogram) is the lines booked under it on real bills; else the member itself"""
    if not J.has(c, "lm_results"):
        return [m]
    if len(m) < 9:
        rows = c.execute("SELECT refno, rid, code FROM lm_results WHERE code LIKE ?" + NOT_TEST + " ORDER BY asof DESC LIMIT 6000", (m + "%",)).fetchall()
        got = _common(rows, 0.3)
        return got or [m]
    if m[:3] == "G00":
        rows = c.execute("SELECT refno, rid, code FROM lm_results WHERE booked=?" + NOT_TEST + " ORDER BY asof DESC LIMIT 6000", (m,)).fetchall()
        got = _common(rows, 0.5)
        return got or [m]
    return [m]


def expand(c, t, pack):
    out = []
    for code, _via in RC.flat(pack, t):
        out += member_lines(c, code) if (len(code) < 9 or (code[:3] == "G00" and code not in t)) else [code]
    return list(dict.fromkeys(out))


# ---------------------------------------------------------------------------------------------- the sheet
def _dec_default(lo, hi, med):
    ref = max(abs(x) for x in (lo, hi, med) if x is not None) if any(x is not None for x in (lo, hi, med)) else 10
    return 0 if ref >= 20 else 1 if ref >= 1 else 2


def _vary(i):
    return 0.3 + 0.4 * ((i * 37) % 11) / 10.0


def make(c, pack):
    """[row] -- the sheet of one package, made from Labmate's own lines. row: code, name, sec, kind (num | calc | dlc | word | blank | any), value, unit, lo,
    hi, mark (H | L | ''), dec, why"""
    nm, _use = RC.codes(c)
    t = RC.tree(c)
    seq = expand(c, t, pack)
    sn = seen(c, seq)
    rows = []
    for i, code in enumerate(seq):
        name = nm.get(code, (code,))[0]
        unit = ""
        if J.has(c, "lm_code"):
            r = c.execute("SELECT unit FROM lm_code WHERE code=?", (code,)).fetchone()
            unit = RC.norm(r[0]) if r and r[0] else ""
        s = sn.get(code) or {"lines": 0, "filled": 0, "nums": 0, "range": None, "dec": None, "word": None, "median": None, "unit": ""}
        unit = unit or s["unit"]
        sec, _pos = RC.place(code, name)
        row = {"code": code, "name": name, "sec": sec, "unit": unit, "lo": None, "hi": None, "mark": "", "value": "", "dec": 0, "why": ""}
        if re.search(SKIP_NAME, RC.norm(name).upper()) or code[:3] == "G99":
            row.update(kind="blank", why="a line of words, not a value")
        elif s["lines"] and not s["filled"]:
            row.update(kind="blank", why="Labmate's lines of this test are always empty: a heading")
        elif s["word"] and not s["nums"]:
            row.update(kind="word", value=s["word"], why="the word Labmate's lines usually carry")
        elif s["word"]:
            row.update(kind="word", value=s["word"], why="the word Labmate's lines usually carry")
        elif not s["lines"]:
            row.update(kind="any", why="no line of this test in Labmate yet: type any usual value")
        else:
            lo, hi = s["range"] if s["range"] else (None, None)
            d = s["dec"] if s["dec"] is not None else _dec_default(lo, hi, s["median"])
            row.update(kind=kind_of(name) and "calc" or "num", lo=lo, hi=hi, dec=d, calc=kind_of(name), base=base_of(name))
            dl = dlc_of(name, unit)
            if dl and row["kind"] == "num" and (unit.strip() == "%" or not unit):
                row.update(kind="dlc", dlc=dl[0], value=fmt(dl[1], d))
        row["i"] = i
        rows.append(row)
    have = set(r.get("base") for r in rows if r["kind"] == "num") | set(r.get("dlc") for r in rows if r["kind"] == "dlc")
    for r in rows:                                                         # a worked-out line whose own lines are not in the package is typed like any other
        if r["kind"] == "calc" and not NEEDS.get(r["calc"], set()) <= have:
            r["kind"] = "num"
    _values(rows)
    _derive(rows)
    for r in rows:
        if r["kind"] in ("num", "calc", "dlc") and r["value"] != "":
            r["mark"] = mark(r["value"], r["lo"], r["hi"])
        r.pop("i", None)
    return rows


def mark(v, lo, hi):
    x = num(v)
    if x is None:
        return ""
    if hi is not None and x > hi:
        return "H"
    if lo is not None and x < lo and not (lo == 0 and x == 0):
        return "L"
    return ""


def _values(rows):
    taken = set(r["value"] for r in rows if r["kind"] == "dlc")
    by_sec = {}
    for r in rows:
        if r["kind"] == "num":
            by_sec.setdefault(r["sec"], []).append(r)
    for sec, rs in by_sec.items():
        hi_r = next((r for r in rs if r["hi"] is not None and (r["lo"] is None or r["hi"] > r["lo"]) and r.get("base") not in ("dbil",)), None)
        lo_r = next((r for r in rs if r is not hi_r and r["lo"] is not None and r["lo"] > 0), None)
        for r in rs:
            lo, hi, d = r["lo"], r["hi"], r["dec"]
            step = 10 ** -d
            if lo is not None and hi is not None and hi > lo:
                span = hi - lo
                if r is hi_r:
                    x = hi + max(min(span * 0.3, hi * 0.15), 3 * step)      # a little above: a value a machine can give
                elif r is lo_r:
                    x = lo - max(min(span * 0.25, lo * 0.1), 2 * step)
                    if x <= 0:
                        x = lo * 0.7
                else:
                    x = lo + span * _vary(r["i"])
            elif hi is not None:                                           # '< hi'
                x = hi * (1.3 if r is hi_r else _vary(r["i"]))
            elif lo is not None:                                           # '> lo'
                x = lo * (0.75 if r is lo_r and lo > 0 else 1.2 + 0.3 * _vary(r["i"]))
            elif r.get("median") is not None:
                x = r["median"]
            else:
                x = 10.0 + r["i"]
            x = max(x, step if (lo or 0) > 0 or x > 0 else 0)
            v = fmt(x, d)
            n = 0
            while (v in taken or (r is hi_r and hi is not None and num(v) <= hi) or (r is lo_r and lo is not None and num(v) >= lo)) and n < 200:
                x = x + step if r is not lo_r else max(x - step, step)
                v = fmt(x, d)
                n += 1
            r["value"] = v
            taken.add(v)
            if r is hi_r:
                r["why"] = "set high on purpose: one high in each section"
            elif r is lo_r:
                r["why"] = "set low on purpose: one low in each section"


def _derive(rows):
    """the worked-out lines given the value that agrees with the lines they stand on, so the sheet is the same whether Labmate works them out or the staff type them"""
    v = {}
    for r in rows:
        if r.get("base") and r["kind"] == "num" and r["value"] != "":
            v.setdefault(r["base"], num(r["value"]))
        if r["kind"] == "dlc":
            v.setdefault(r["dlc"], num(r["value"]))
    for r in rows:
        if r["kind"] != "calc":
            continue
        k, x = r.get("calc"), None
        try:
            if k == "glob":
                x = v["tp"] - v["alb"]
            elif k == "ag":
                x = v["alb"] / (v["tp"] - v["alb"])
            elif k == "ibil":
                x = v["tbil"] - v["dbil"]
            elif k == "vldl":
                x = v["tg"] / 5.0
            elif k == "nonhdl":
                x = v["chol"] - v["hdl"]
            elif k == "chol_hdl":
                x = v["chol"] / v["hdl"]
            elif k == "ldl_hdl":
                x = v["ldl"] / v["hdl"]
            elif k == "eag":
                x = 28.7 * v["a1c"] - 46.7
            elif k == "bun_cr":
                x = v["urea"] / v["cr"]
            elif k == "abs":
                n = RC.norm(r["name"]).upper()
                part = next(kk for kk, rx, _x in DLC if re.search(rx, n))
                x = v["tlc"] * v[part] / 100.0
        except (KeyError, ZeroDivisionError, StopIteration, TypeError):
            x = None
        if x is not None and math.isfinite(x):
            r["value"] = fmt(max(x, 0), r["dec"])
            r["why"] = "worked out from the others: Labmate may fill it itself"
        else:
            r["value"] = ""
            r["why"] = "Labmate works this out: leave it as Labmate shows it"


def sheet(c, pack, u=None, make_now=True):
    """(rows, made_at) -- the package's kept sheet; made and kept the first time it is asked for"""
    c.execute(SCHEMA)
    r = c.execute("SELECT rows, made_at FROM lab_test_sheet WHERE pack=? AND state='current' ORDER BY id DESC LIMIT 1", (pack,)).fetchone()
    if r:
        return json.loads(r[0]), r[1]
    if not make_now:
        return None, None
    rows = make(c, pack)
    now = dt.datetime.now(IST).strftime("%Y-%m-%d %H:%M:%S")
    c.execute("INSERT INTO lab_test_sheet (pack, made_at, by_whom, rows, state) VALUES (?,?,?,?, 'current')", (pack, now, u or "", json.dumps(rows, ensure_ascii=False)))
    c.commit()
    return rows, now


# ---------------------------------------------------------------------------------------------- the TEST bills, and their check
def test_bills(c):
    """[{source, refno, date, asof}] newest first -- bills named TEST, not cancelled"""
    if not J.has(c, "bills"):
        return []
    out = []
    for src, ref, day, name, canc, asof in c.execute("SELECT source, refno, bill_date, name, cancelled, asof FROM bills WHERE upper(trim(name)) LIKE 'TEST%'"):
        if TEST_NAME.match(str(name or "")) and not canc:
            out.append({"source": src, "refno": str(ref), "date": day or "", "asof": asof or ""})
    out.sort(key=lambda b: (b["date"], b["asof"], b["refno"]), reverse=True)
    return out


def lines_of(c, b):
    if not J.has(c, "lm_results"):
        return []
    rows = c.execute("SELECT rid, code, value, unit, nfrom, nto, booked FROM lm_results WHERE source=? AND refno=?", (b["source"], b["refno"])).fetchall()
    k = ("rid", "code", "value", "unit", "nfrom", "nto", "booked")
    out = [dict(zip(k, r)) for r in rows]
    out.sort(key=lambda x: (num(x["rid"]) if num(x["rid"]) is not None else 1e18, str(x["rid"])))
    return out


def booked_of(c, b, lines):
    s = set(RC.norm(x["booked"]) for x in lines if RC.norm(x["booked"]))
    if J.has(c, "bill_tests"):
        s |= set(RC.norm(r[0]) for r in c.execute("SELECT code FROM bill_tests WHERE source=? AND refno=?", (b["source"], b["refno"])))
    return s


def _bad_unit(u):
    for rx, right, wrong in RC.UNITS:                                      # only a unit written wrongly: mg/dl for mg/dL is the usual print, not a fault
        if wrong.lower() != right.lower() and re.search(rx, u or ""):
            return wrong, right
    return None


def check(rows, lines, pack, nm):
    """[(letter, code, name, what)] -- one TEST bill's lines of one package against its kept sheet"""
    mine = [x for x in lines if RC.norm(x["booked"]) == pack] or [x for x in lines if not RC.norm(x["booked"])]
    want = dict((r["code"], r) for r in rows)
    out = []
    count = {}
    for x in mine:
        count[x["code"]] = count.get(x["code"], 0) + 1
    for r in rows:
        if r["kind"] != "blank" and r["code"] not in count:
            out.append(("A", r["code"], r["name"], "Missing: the package holds this test, the TEST report has no line for it"))
    for code, n in count.items():
        if code not in want and code[:3] not in ("G99",) and len(code) > 6:
            out.append(("A", code, nm.get(code, (code,))[0], "Extra: a line on the TEST report that is not this package's test"))
        if n > 1:
            out.append(("B", code, nm.get(code, (code,))[0], "Twice: %d lines of this test, so it prints %d times" % (n, n)))
    others = dict((r["value"], r) for r in rows if r["kind"] in ("num", "dlc") and r["value"] != "")
    done = set()
    for x in mine:
        r = want.get(x["code"])
        if not r or x["code"] in done:
            continue
        done.add(x["code"])
        val = RC.norm(x["value"])
        name = r["name"]
        if r["kind"] in ("num", "dlc", "word", "calc") and r["value"] != "":
            if not val:
                out.append(("C", r["code"], name, "Nothing entered: the sheet says %s" % r["value"] if r["kind"] != "calc" else "Labmate did not work it out: %s was expected" % r["value"]))
            elif not same(val, r["value"], r.get("dec", 0)):
                if r["kind"] == "calc":
                    out.append(("C", r["code"], name, "Worked out as %s; the other lines give %s" % (val, r["value"])))
                else:
                    o = next((o for v, o in others.items() if o["code"] != r["code"] and same(val, v, o.get("dec", 0))), None)
                    if o:
                        out.append(("C", r["code"], name, "Wrong row: %s is the value meant for %s (%s)" % (val, o["name"], o["code"])))
                    else:
                        out.append(("C", r["code"], name, "%s is on the report; the sheet says %s" % (val, r["value"])))
        if r["kind"] in ("num", "dlc", "calc"):
            u = RC.norm(x["unit"])
            if not u and r["unit"]:
                out.append(("C", r["code"], name, "No unit prints (Labmate's lines of this test carry %s)" % r["unit"]))
            elif not u and r["kind"] != "calc":
                out.append(("C", r["code"], name, "No unit, in the report or in Labmate's test list"))
            elif _bad_unit(u):
                w, right = _bad_unit(u)
                out.append(("C", r["code"], name, "The unit is written %s; the usual way is %s" % (w, right)))
            lo, hi = num(x["nfrom"]), num(x["nto"])
            if lo is None and hi is None and not RC.norm(x["nfrom"]) and not RC.norm(x["nto"]):
                out.append(("C", r["code"], name, "No normal range prints"))
            elif lo is not None and hi is not None and lo > hi:
                out.append(("C", r["code"], name, "The normal range is back to front: %s to %s" % (x["nfrom"], x["nto"])))
            elif (lo, hi) != (r["lo"], r["hi"]) and (lo is not None or hi is not None) and r["mark"] and mark(r["value"], lo, hi) != r["mark"]:
                out.append(("C", r["code"], name, "The range on this report is %s to %s, so %s is not marked %s as the sheet meant" % (
                    x["nfrom"] or "-", x["nto"] or "-", r["value"], "high" if r["mark"] == "H" else "low")))
    order = RC.order_findings([(x["code"], pack) for x in mine], nm)
    for code, name, _ak, an, _s, w in order:
        out.append(("E", code, name, "Made after %s (%s): the print shows whether it prints there" % (an, w)))
    return out


def model(c):
    nm, _use = RC.codes(c)
    t = RC.tree(c)
    packs = RC.agreed(c, t)
    bills = test_bills(c)
    seen_lines = []
    for b in bills[:40]:
        ls = lines_of(c, b)
        seen_lines.append((b, ls, booked_of(c, b, ls)))
    out = []
    for pk in packs:
        rows, made = sheet(c, pk, make_now=False)
        run = None
        for b, ls, bk in seen_lines:
            if pk in bk and ls:
                run = (b, ls)
                break
        res = None
        if run and rows:
            res = check(rows, run[1], pk, nm)
        out.append({"code": pk, "name": nm.get(pk, (pk,))[0], "n": len(RC.flat(pk, t)), "made": made, "bill": run[0] if run else None,
                    "lines": len([x for x in run[1] if RC.norm(x["booked"]) == pk]) if run else 0, "find": res, "has_sheet": rows is not None})
    return {"packs": out, "bills": len(bills), "asof": RC._asof(c)}


# ---------------------------------------------------------------------------------------------- the pages
CSS = (".tr td,.tr th{padding:8px 6px;border-bottom:1px solid #C5D2CD;text-align:left;vertical-align:top;font-size:15px}.tr{width:100%;border-collapse:collapse}"
       ".tr th{font-size:13px}.tv{font:700 20px/1.2 inherit;color:#073F3F;white-space:nowrap}.mk{font-weight:800;color:#8A3B12}.tr small{display:block;font-size:12px;color:#2C3A36}"
       ".sx td{background:#E2F1F0;font-weight:800;font-size:14px}.rule{line-height:1.6;font-size:15px}.lt2{display:inline-block;min-width:20px;font-weight:800}"
       "@media print{.hd,.kbt,.noprint{display:none!important}.tr td{font-size:13px;padding:4px}.tv{font-size:15px}}")
SCR = r"""
function tr(el){if(!confirm('Make a new sheet for this package? The staff must then type from the new sheet.'))return;el.disabled=true;
 fetch('%DO%',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify({act:'renew',p:el.getAttribute('data-p')})})
 .then(function(r){return r.json()}).then(function(j){if(j.ok){location.reload()}else{alert(j.error||'Not done.');el.disabled=false}}).catch(function(){alert('Not done: no connection.');el.disabled=false})}
""".replace("%DO%", DO)
HI_SEC = ("खून की जाँच", "शुगर", "किडनी", "लिवर", "लिपिड", "थायरॉइड", "विटामिन और आयरन", "सूजन और जोड़", "पेशाब, फिर स्टूल")


def _shell(title, body, lang):
    r = W.shell(title, body, 200, lang)
    r.set_data(r.get_data(as_text=True).replace("</style>", LT.PCSS + RC.CSS + CSS + "</style>", 1).replace("</script>", SCR + "</script>", 1))
    return r


def page(c, u):
    m, can = model(c), LT.may_set(u)
    tc = lambda k, n: "%s <i class='cd2'>%s</i>" % (esc(n), esc(k))       # noqa: E731
    run = sum(1 for p in m["packs"] if p["bill"])
    bad = sum(len(p["find"] or []) for p in m["packs"])
    h = ("<div class='cd'><div class='kl'>The TEST patient run: for each agreed package the staff open its sheet, book the package on a patient named <b>TEST</b> in Labmate,"
         " type the sheet's values and print. Labmate's copy brings the lines here within about 15 minutes and they are checked below. Bills named TEST found: <b>%d</b>."
         " Packages run: <b>%d of %d</b>; findings: <b>%d</b>. Labmate's list read %s.</div>"
         "<div class='kl'>What only the print can show (a heading alone at a page's foot, a range split over two pages, the fonts, the marks as printed, the order as"
         " printed) comes with the PDF of the TEST print, next.</div></div>") % (
        m["bills"], run, len(m["packs"]), bad, esc(LK.when(J.parse_t(m["asof"]))) if J.parse_t(m["asof"]) else "not yet")
    rows = []
    for p in m["packs"]:
        sh = "<a class='kbt' href='%s?p=%s'>The staff sheet (Hindi)</a>" % (SHEET, esc(p["code"]))
        if p["has_sheet"]:
            sh += "<small>Sheet made %s%s</small>" % (esc(LK.when(J.parse_t(p["made"]))) if J.parse_t(p["made"]) else esc(p["made"] or ""),
                                                      " \u00b7 <button type='button' class='kbt noprint' data-p='%s' onclick='tr(this)'>Make a new sheet</button>" % esc(p["code"]) if can else "")
        else:
            sh += "<small>Made the first time it is opened, then kept.</small>"
        if not p["bill"]:
            st = "<div class='kl'>Not run yet: no bill named TEST books this package.</div>"
        elif not p["has_sheet"]:
            st = "<div class='fd'>A TEST bill books it (%s, bill \u2026%s) but its sheet was never opened: the values cannot be checked. Open the sheet, enter it again.</div>" % (
                esc(p["bill"]["date"]), esc(p["bill"]["refno"][-4:]))
        else:
            b = p["bill"]
            f = p["find"] or []
            st = "<small>TEST bill \u2026%s of %s \u00b7 %d lines</small>" % (esc(b["refno"][-4:]), esc(b["date"]), p["lines"])
            if f:
                st += "".join("<div class='pl'><span class='lt2'>%s</span><b>%s</b> <i class='cd2'>%s</i><div class='fd'>%s</div></div>" % (
                    esc(L), esc(n), esc(k), esc(w)) for L, k, n, w in sorted(f, key=lambda z: (z[0], z[1])))
            else:
                st += "<div class='okb'>Every line as the sheet: nothing missing, nothing extra, nothing twice, values in their rows, units and ranges present</div>"
        rows.append("<tr><td style='width:34%%'>%s<small>%d tests</small>%s</td><td>%s</td></tr>" % (tc(p["code"], p["name"]), p["n"], sh, st))
    h += ("<h2>The packages \u00b7 %d</h2><div class='cd'><table class='rc'><tr><th>Package \u00b7 sheet</th><th>The newest TEST bill's check</th></tr>%s</table>"
          "<div class='kl'>A: missing or extra test \u00b7 B: the same test twice \u00b7 C: value, unit, range \u00b7 E: the order the lines were made in.</div></div>") % (
        len(m["packs"]), "".join(rows) or "<tr><td colspan='2'>No agreed package found in Labmate's list.</td></tr>")
    return _shell("TEST patient run \u2014 NK Pathology", LS.header("TEST patient run", back=RC.PAGE) + "<div class='bd'>%s</div>" % h, "en")


def sheet_page(c, u):
    p = RC.norm(request.args.get("p"))[:20]
    nm, _use = RC.codes(c)
    t = RC.tree(c)
    if not p or p not in t:
        return _shell("TEST मरीज़", LS.header("TEST मरीज़ की वैल्यू", back=PAGE) + "<div class='bd'><div class='err'>यह पैकेज Labmate की लिस्ट में नहीं मिला।</div></div>", "hi")
    rows, made = sheet(c, p, u)
    h = ("<div class='cd rule'>1. यह सिर्फ़ <b>TEST</b> नाम वाले मरीज़ पर भरें, कभी असली मरीज़ पर नहीं। मरीज़ का नाम ठीक <b>TEST</b> लिखें।<br>"
         "2. Labmate में यह पैकेज बुक करें: <b>%s</b> <i class='cd2'>%s</i><br>"
         "3. हर वैल्यू ठीक वैसी ही टाइप करें जैसी नीचे लिखी है। हर वैल्यू अलग है, ताकि गलत लाइन में भरी वैल्यू पकड़ी जाए।<br>"
         "4. जहाँ लिखा है “Labmate ख़ुद भरेगा”, वहाँ Labmate जो दिखाए वही रहने दें।<br>"
         "5. रिपोर्ट के नीचे का नोट (Comment) न बदलें। फिर रिपोर्ट प्रिंट करें। बाकी जाँच सर्वर ख़ुद करेगा।</div>") % (esc(nm.get(p, (p,))[0]), esc(p))
    body, last = [], "x"
    for r in rows:
        sec = HI_SEC[r["sec"] - 1] if r.get("sec") else "बाकी"
        if sec != last:
            body.append("<tr class='sx'><td colspan='3'>%s</td></tr>" % esc(sec))
            last = sec
        if r["kind"] == "blank":
            continue
        if r["kind"] == "calc" and r["value"] == "":
            v = "<small>Labmate ख़ुद भरेगा</small>"
        elif r["kind"] == "any":
            v = "<small>कोई भी आम वैल्यू</small>"
        else:
            v = "<span class='tv'>%s</span>%s" % (esc(r["value"]), "<small>Labmate ख़ुद भी भर सकता है</small>" if r["kind"] == "calc" else "")
        mk = {"H": "ज़्यादा (H)", "L": "कम (L)"}.get(r["mark"], "\u2014")
        body.append("<tr><td><b>%s</b> <i class='cd2'>%s</i><small>%s</small></td><td>%s</td><td class='mk'>%s</td></tr>" % (
            esc(r["name"]), esc(r["code"]), esc(r["unit"]), v, esc(mk)))
    h += "<div class='cd'><table class='tr'><tr><th>टेस्ट (कोड)</th><th>भरें</th><th>उम्मीद</th></tr>%s</table></div>" % "".join(body)
    h += "<div class='kl'>शीट बनी: %s \u00b7 <a class='noprint' href='javascript:print()'>प्रिंट करें</a></div>" % esc(LK.when(J.parse_t(made)) if J.parse_t(made) else made)
    return _shell("TEST मरीज़ \u2014 %s" % p, LS.header("TEST मरीज़ की वैल्यू", back=PAGE) + "<div class='bd'>%s</div>" % h, "hi")


def do():
    u = LS.user()
    j = request.get_json(silent=True) if request.is_json else None
    if not isinstance(j, dict):
        return jsonify(ok=False, error="JSON only"), 415
    if not LT.may_set(u):
        return jsonify(ok=False, error="This is not for this login."), 403
    if str(j.get("act") or "") != "renew":
        return jsonify(ok=False, error="Unknown action."), 400
    p = RC.norm(j.get("p"))[:20]
    c = J.con()
    try:
        if p not in RC.tree(c):
            return jsonify(ok=False, error="That package is not in Labmate's list."), 400
        c.execute(SCHEMA)
        c.execute("UPDATE lab_test_sheet SET state='old' WHERE pack=? AND state='current'", (p,))
        c.commit()
        sheet(c, p, u)
        return jsonify(ok=True)
    finally:
        c.close()


def attach(bp, fin_db_getter=None):
    """Called by lab_door.py, after lab_report_check."""
    if LS._fin_db is None and fin_db_getter is not None:
        LS._fin_db = fin_db_getter
    ok = lambda u: LT.may(u, "labmate") or LS.is_staff(u)                  # noqa: E731 -- the lab staff type the TEST patient
    own = lambda u: LT.may_set(u)                                          # noqa: E731
    bp.add_url_rule(PAGE, "s1602_page", LT.frame(page, "TEST patient run", own))
    bp.add_url_rule(SHEET, "s1602_sheet", LT.frame(sheet_page, "TEST मरीज़", ok))
    bp.add_url_rule(DO, "s1602_do", do, methods=["POST"])
    return bp

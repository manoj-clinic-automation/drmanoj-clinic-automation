#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_bhawna_pages.py -- S1443_BHAWNA_SAMPLES (NK Pathology, session 732, 18-Dec-2026). Dr Bhawna's modules as drawn, FINAL 21:53 17-Dec
(D1512, https://claude.ai/artifact/MRCY39XsWPzUCMk5eyy4VG, screens 1 to 6). NK PATHOLOGY'S FILE.

  /finance/lab/b[?d=day]       2  every sample of a day: a two-line card coloured by its stage; the five boxes are key, count and filter
  /finance/lab/b/patient?k=|s= 3  one patient: the readings in two columns (out of range first), PS, send back to the lab, what happened
  /finance/lab/b/you           4  for her: critical values (Approve), the reports she writes, off-time results, differences, other alerts
  /finance/lab/b/pending       5  earlier days' samples not at reception yet
  /finance/lab/b/reception     5b earlier days' reports at reception, not collected . find any old report
  /finance/lab/b/ps            6  PS: in hand, give, used today, spoilt to approve
  /finance/lab/b/api/home      her home's lab figures . POST /finance/lab/b/api  the owner's switch
  home_page(...)               1  her home itself; drawn by the parent's bhawna_home.py, which asks live() first

THE SWITCH: the file /root/labdata/_on/BHAWNA_PAGES. Without it Dr Bhawna has her home and desk of before, and only the owner opens these
pages (a line on top says so, with the button that turns them on). Reads lab_journey, lab_bhawna, lab_critical, lab_journey_web; its
taps go through their doors (j/api, report/api, api/bhawna_called). It writes nothing of its own but the switch file. Labmate never."""
import datetime as dt
import json
import os
import re

from flask import Response, jsonify, request

import lab_bhawna as LB
import lab_critical as CR
import lab_journey as J
import lab_journey_web as W
import lab_look as LK
import lab_one_exam as X
import lab_staff as LS

KIT = "S1443_BHAWNA_SAMPLES"                  # + S1444_BHAWNA_CASH_BALANCES (18-Dec-2026): /money, /balances, /saran + S1446 (lab_bhawna_more.py): her home opens the last three
SHOW = 5                                       # balances shown before "Show the other"
BASE = "/finance/lab/b"
PATIENT, YOU, PENDING, RECEPTION, PS = (BASE + x for x in ("/patient", "/you", "/pending", "/reception", "/ps"))
MONEY, DUES, SARAN = (BASE + x for x in ("/money", "/balances", "/saran"))
API, API_HOME = BASE + "/api", BASE + "/api/home"
ON_FILE = os.path.join(J.LAB_HOME, "_on", "BHAWNA_PAGES")
esc = LK.esc
INK, SUB, TEAL, RED, AMB, BLU, GRN = LK.INK, LK.SUB, LK.TEAL, LK.RED, LK.AMBER, LK.BLUE, LK.GREEN
STAGES = (("lab", "In lab"), ("read", "Readings"), ("print", "Printed"), ("rec", "Reception"), ("given", "Given"))

# ------------------------------------------------------------------------------------------------------------ short names
# by Labmate's code (S668_INUSE_TESTS: what the lab uses). Any other test: its own name, shortened by W._sn.
SHORT = {
    "G00S01T09": "CBC", "G00S06T10": "LFT", "G00S02T10": "LFT", "G00S02T14": "LFT", "G00S06T11": "KFT", "G00S02T09": "KFT", "G00S02T13": "KFT",
    "G00S02T08": "Lipid", "G00S01T08": "Hb, TLC, DLC, ESR", "G00S01T10": "Hb, TLC, DLC", "G00S01T16": "Hb, TLC", "G00S01T27": "Blood group",
    "G00S03T04": "Blood culture", "G00S03T05": "Pus culture",
    "G01S01T02": "Hb", "G01S01T03": "TLC", "G01S05": "DLC", "G01S05T01": "Neut", "G01S05T02": "Lym", "G01S05T03": "Eos", "G01S05T04": "Mono",
    "G01S05T05": "Baso", "G01S05T06": "Immature", "G01S05T07": "Myelo", "G01S01T24": "Plt", "G01S01T15": "RBC", "G01S03T14": "MCV",
    "G01S03T15": "MCHC", "G01S03T16": "MCH", "G01S03T20": "PCV", "G01S01T12": "ESR", "G01S01T13": "ESR", "G01S03T44": "PDW", "G01S03T45": "MPV",
    "G01S03T49": "PCT", "G01S03T46": "P-LCR", "G01S03T48": "P-LCC", "G01S03T50": "RDW-CV", "G01S03T51": "RDW-SD", "G01S03T43": "RDW",
    "G01S03T18": "HbA1c", "G01S01T20": "ABO", "G01S01T21": "Rh", "G01S01T29": "GBP", "G01S03T02": "PT", "G01S03T24": "PTTK", "G01S01T26": "BT",
    "G01S01T28": "CT", "G01S01T25": "Retic", "G01S01T19": "MP", "G01S03T09": "ICT", "G01S01T22": "AEC", "G01S01T33": "TIBC",
    "G03": "Urine R/M", "G03S01": "Urine R/M", "G03S01T04": "Transparency", "G03S01T05": "Sp. gravity", "G03S01T06": "pH", "G03S03T02": "RBC",
    "G03S03T06": "Epith. cells", "G03S05T09": "Ketone", "G03S05T01": "UPT", "G03S05T37": "Microalb", "G03S05T67": "ACR",
    "G02S01T06": "Sugar R", "G02S01T02": "Sugar F", "G02S01T04": "Sugar PP", "G02S01T10": "Cr", "G02S01T21": "SGPT", "G02S01T20": "SGOT",
    "G02S01T09": "Urea", "G02S01T11": "UA", "G02S01T76": "iCa", "G02S01T13": "Bil T", "G02S01T14": "Bil D", "G02S01T15": "Bil I",
    "G02S01T31": "Na", "G02S01T32": "K", "G02S01T27": "ALP", "G02S02T07": "Chol", "G02S02T06": "TG", "G02S02T05": "Lipids T", "G02S02T08": "HDL",
    "G02S02T09": "VLDL", "G02S02T10": "LDL", "G02S02T12": "Chol/HDL", "G02S02T13": "LDL/HDL", "G02S01T01": "GCT", "G02S01T29": "Amylase",
    "G02S01T75": "Amylase", "G02S02T23": "Lipase", "G02S02T31": "Anti CCP", "G02S01T17": "Alb", "G02S01T16": "Protein", "G02S01T18": "Glob",
    "G02S01T19": "A/G", "G02S01T35": "Phos", "G02S03T03": "ADA", "G02S01T41": "GGTP", "G02S01T51": "Mg", "G02S02T30": "Trop T",
    "G02S02T04": "Trop I", "G02S01T34": "Ca", "G02S02T02": "CPK-MB", "G02S02T01": "CPK", "G02S01T61": "Iron", "G02S02T17": "Insulin F",
    "G08S03T02": "CRP", "G08S02T13": "HBsAg", "G08S01T14": "HBsAg", "G08S01T93": "Anti HCV", "G08S01T26": "HIV", "G08S03T04": "RF",
    "G08S01T21": "Widal", "G08S01T83": "Widal", "G08S02T23": "Typhidot", "G08S02T18": "Typhidot IgM", "G08S02T19": "Malaria card", "G08S01T12": "VDRL",
    "G08S01T34": "ANA", "G08S01T20": "Dengue", "G08S01T84": "Mantoux", "G08S01T85": "Mantoux", "G08S03T03": "ASO", "G08S01T98": "HLA B27",
    "G08S01T51": "PSA", "G08S02T35": "HPV", "G06S01T35": "Vit D", "G07S01T01": "B12", "G06S02T03": "TSH", "G06S02T10": "T3, T4, TSH",
    "G06S02T12": "FT3, FT4, TSH", "G06S01T54": "Beta HCG", "G06S01T10": "PRL", "G06S01T03": "FSH", "G06S01T05": "LH", "G06S01T13": "E2",
    "G09S01T01": "Urine culture", "G09S01T02": "Stool culture", "G09S01T03": "Pus culture", "G09S01T04": "Vaginal swab culture",
    "G09S01T06": "Sputum culture", "G09S01T07": "Semen culture", "G09S01T08": "Synovial culture", "G09S01T09": "Ascitic culture",
    "G11S02T01": "MP (QBC)", "G12S02T07": "Sputum AFB", "G12S05T01": "Sputum AFB", "G12S05T02": "Sputum Gram", "G05S01T27": "PAP smear",
    "G20S02T01": "FNAC", "G15S01T52": "FNAC", "G20S01T01": "Biopsy", "G27": "Semen", "G04": "Stool R/M",
}


def short(code, name_):
    return SHORT.get(code) or W._sn(name_)


def card(t):
    """S1472 (his 16:59): one list of names for everyone, 'Card names'."""
    return W._sn(t[1])


def reading(code, name_):
    """A line of the readings: by the same list where the test stands on it, else the short name of that line."""
    import lab_names as N                                                  # noqa: PLC0415
    n = J.every_day(name_)
    return N.card(n, code) if N.find(n, code) else short(code, name_)


def tests_s(d, n=6):
    out = []
    for t in d["tests"]:
        s = card(t)
        if s not in out:
            out.append(s)
    return ", ".join(out[:n]) + (" +%d" % (len(out) - n) if len(out) > n else "")


def doctor(d):
    return LK.doc((d["bill"] or {}).get("refby"))


def nice(n):
    try:
        import lab_activity as A                                           # noqa: PLC0415
        return A.nice_name(n)
    except Exception:                                                      # noqa: BLE001
        return n or "No name"


def name(d):
    return nice(d["name"]) if (d["bill"] or {}).get("name") else (d["name"] or "No name yet")


# ------------------------------------------------------------------------------------------------------------ who, the switch
def live():
    return os.path.exists(ON_FILE)


def may(u):
    return LS.is_owner(u) or (live() and W.may_desk(u))


# ------------------------------------------------------------------------------------------------------------ the readings
UPTO = re.compile(r"^(?:UP ?-?TO|LESS THAN|BELOW|UNDER|<=?|UPTO)\s*:?\s*(\d+(?:\.\d+)?)", re.I)
OVER = re.compile(r"^(?:MORE THAN|ABOVE|GREATER THAN|>=?)\s*:?\s*(\d+(?:\.\d+)?)", re.I)
SPAN = re.compile(r"^(\d+(?:\.\d+)?)\s*(?:-|–|TO)\s*(\d+(?:\.\d+)?)", re.I)


def _n(v):
    """(a number, its sign) of '13.2' . '<0.5' . '1,20,000'; (None, '') of anything else."""
    s = ("%s" % ("" if v is None else v)).strip()
    if re.fullmatch(r"[<>]?\s*-?\d{1,3}(,\d{2,3})+(\.\d+)?", s):
        s = s.replace(",", "")
    m = re.fullmatch(r"([<>]?)=?\s*(-?\d+(?:\.\d+)?)", s)
    return (float(m.group(2)), m.group(1)) if m else (None, "")


def limits(a, b):
    """(low, high) of a normal range as Labmate holds it: two numbers, or words ('Up to 200', '< 5', '0.5 - 1.5'); None = none said."""
    lo, hi = _n(a), _n(b)
    sa, sb = ("%s" % (a or "")).strip(), ("%s" % (b or "")).strip()
    low = lo[0] if lo[0] is not None and lo[1] != "<" else None
    high = hi[0] if hi[0] is not None and hi[1] != ">" else None
    if lo[1] == "<" and high is None:
        high = lo[0]
    if hi[1] == ">" and low is None:
        low = hi[0]
    for s in (sa, sb):
        m = SPAN.match(s)
        if m and low is None and high is None:
            return float(m.group(1)), float(m.group(2))
        m = UPTO.match(s)
        if m and high is None:
            high = float(m.group(1))
        m = OVER.match(s)
        if m and low is None:
            low = float(m.group(1))
    return low, high


def judge(value, a, b):
    """'low' . 'high' . 'in' . None = cannot be compared (it is said so on the page, never shown as normal)."""
    x, sign = _n(value)
    if x is None:
        v, sa, sb = (re.sub(r"[^A-Z]", "", ("%s" % (s or "")).upper()) for s in (value, a, b))
        return "in" if v and v in (sa, sb) else None
    low, high = limits(a, b)
    if low is None and high is None:
        return None
    if low is not None and (x < low or (sign == "<" and x <= low)):
        return "low"
    if high is not None and (x > high or (sign == ">" and x >= high)):
        return "high"
    if (sign == "<" and low is not None) or (sign == ">" and high is not None):
        return None                                                        # '<9' against 5 to 10 says nothing
    return "in"


def skip(code):
    """Labmate's comment lines and the lipid profile's 'INTERPRETATION': no reading."""
    return code.startswith("G99") or code == "G02S02T14" or code in J.FEE


def readings(c, d):
    """{"out", "in", "nc": [(short, value, range, 'low'|'high'|'', critical?)], "wait": [names not in yet], "n", "got", "who"}."""
    R = {"out": [], "in": [], "nc": [], "wait": [], "n": 0, "got": 0, "who": ""}
    b = d["bill"]
    if not b:
        return R
    logins = []
    for _rid, code, nm, val, unit, a, z, _rep, login in LB.results(c, b["source"], b["refno"]):
        if skip(code):
            continue
        R["n"] += 1
        s = reading(code, nm)
        v = ("%s" % ("" if val is None else val)).strip()
        if not v:
            R["wait"].append(s)
            continue
        R["got"] += 1
        logins += [login] if login else []
        cr = CR.is_critical(nm, unit, val, a, z)
        j = judge(v, a, z)
        if cr and j not in ("low", "high"):
            j = "high" if cr == "high" else "low"
        way = "" if CR.fluid(code) else (j if j in ("low", "high") else "")
        R["out" if j in ("low", "high") else "in" if j == "in" else "nc"].append((s, v, J.rng(a, z), way, bool(cr)))
    R["who"] = max(set(logins), key=logins.count) if logins else ""
    return R


def got_of(c, d):
    """(values in, values asked) of one bill, the comment lines apart."""
    b = d["bill"]
    if not b or not J.has(c, "lm_results"):
        return 0, 0
    r = c.execute("SELECT COUNT(*), SUM(CASE WHEN TRIM(IFNULL(value,''))<>'' THEN 1 ELSE 0 END) FROM lm_results WHERE source=? AND refno=?"
                  " AND code NOT LIKE 'G99%%' AND code NOT IN ('G02S02T14', '%s')" % "', '".join(J.FEE), (b["source"], b["refno"])).fetchone()
    return r[1] or 0, r[0] or 0


# ------------------------------------------------------------------------------------------------------------ a sample's stage
def stage(d, got):
    if d["over"]:
        return "given"
    if W._here(d):
        return "rec"
    if d["made"] or not W._making(d):
        return "print"
    return "read" if got else "lab"


def ps_of(d):
    """True / False = the lab handed it with / without PS; None = not handed yet, or nobody marked it."""
    return None if not d["handed"] else d["handed"]["value"] == "ps"


def day_items(c, day):
    its = J.items(c, day) if day == J.today() else J.items(c, day, LB._matched_ro(c, day))     # an earlier day is only read
    return [d for d in its if d["sid"] or d["bkey"]]


def money_of(c, day):
    """{bill key or sample id: the day statement's own line of it} -- one sum, never a second."""
    out = {}
    for r in W.day_money(c, day)["rows"]:
        if r["bkey"]:
            out[r["bkey"]] = r
        if r["sample"]:
            out[r["sample"]["id"]] = r
    return out


def at_s(t, day):
    """'2:20 pm' on the sample's own day, else '16 Dec'."""
    x = J.parse_t(t) if isinstance(t, str) else t
    if not x:
        return ""
    return LK.t12(x) if x.date().isoformat() == day else LK.day_s(x)


def small(t, c=INK, w=700):
    return "<span class='sl' style='color:%s;font-weight:%d'>%s</span>" % (c, w, esc(t)) if t else ""


def tag(t, c):
    return "<span class='tg' style='background:%s'>%s</span>" % (c, esc(t))


def ps_tag(p):
    return "" if p is None else "<span class='pst%s'>%s</span>" % ("" if p else " no", "PS" if p else "PS no")


def out_tag(d):
    """Where a test of it is, or goes: ('Agilus', how many of its tests nobody has marked as sent)."""
    labs = ", ".join(sorted(set(g["lab"] for g in J.out_groups(d) if g["lab"]))) or ((d["proc"] or {}).get("lab") or "")
    left = len([t for t in d["tests"] if t[3] and t[0] not in d["outs"]]) if J.goes_out(d) and "" not in d["outs"] and not d["srl_sent"] else 0
    return labs or (J.away_labs(d) if left else ""), left


def wait_line(d, st, got):
    """The second line's right end while it is in the lab: what it waits for, and by when."""
    x, left = J.expected(d), out_tag(d)[1]
    pre = ("all in" if got[0] == got[1] else "%d of %d" % got) if st == "read" and got[1] else ""
    if J.doc_waits(d):
        return small("no day given" if not x else "%s %s" % ("was due" if J.overdue(d) else "by", J.dm(x)), RED if J.overdue(d) else INK)
    if d["proc"] or d["part"]:
        if not x:
            return small(pre or "no day fixed")
        return small("was due %s, ask" % J.dm(x), RED) if J.overdue(d) else small(" · ".join(y for y in (pre, "due %s" % J.dm(x)) if y))
    if left:
        return small("%d not sent" % left, RED)
    if d["no_test"]:
        return small("test not entered", AMB)
    if d["late_min"]:
        return small(" · ".join(y for y in (pre, "%s late" % W.late_s(d["late_min"])) if y), RED)
    by = "by %s" % LK.promised(d) if d["due"] else ("day %d" % LK.day_n(d) if d["variable"] else "")
    return small(" · ".join(y for y in (pre, by) if y))


def since_of(d, st):
    """The time it came to this stage."""
    if st == "given":
        if d["backlog_given"]:
            return None
        v = J._val(d["over"])
        return "%s %s:00" % (d["over"]["at"][:10], v["time"]) if v.get("time") else d["over"]["at"]
    if st == "rec":
        return max([e["at"] for e in (d["back"], d["rec"], d["handed"]) if e] or [""]) or None
    return (d["made"] or {}).get("at") or d["first_print"]


def pay_tag(d, m):
    """What is due or was paid, as the day statement has it."""
    r = m.get(d["bkey"]) or m.get(d["sid"])
    if not r:
        return ""
    if r["tag"]:
        return small("DTH", BLU, 800)
    if r["bal"] > 0.5:
        return small("Due %s" % J.inr(r["bal"]), RED, 800)
    return small(J.inr(r["cash"] + r["upi"]), SUB) if r["cash"] + r["upi"] > 0.5 else ""


def href_of(d):
    return "%s?k=%s" % (PATIENT, d["bkey"]) if d["bkey"] else "%s?s=%s" % (PATIENT, d["sid"])


def cp(d, st, r1, r2, bd="", sub=None):
    """The two-line card: 'no · name' and its tags; the tests and the doctor, and what it waits for."""
    return ("<a class='cp s-%s%s' data-s='%s' href='%s'><span class='cpa'><b>%s · %s</b>%s</span><span class='cpb'><i>%s</i>%s</span></a>" % (
        st, " edg" if bd else "", st, esc(href_of(d)), esc(d["lab_no"]), esc(name(d)), r1,
        esc(sub if sub is not None else " · ".join(x for x in (
            tests_s(d) or ("Test not entered" if d["no_test"] else "Not in Labmate yet"), doctor(d)) if x)), r2))


def day_card(c, d, m, crit):
    """(the sort key, its stage, the card) of one sample on its day's page."""
    got = got_of(c, d)
    st = stage(d, got[0])
    cr = d["bkey"] in crit
    going = st in ("lab", "read")
    r1 = (tag("Critical", RED) if cr else "") + (tag("Urgent", RED) if d["urgent"] and going else "")
    if going:
        lab = "With you" if J.doc_waits(d) else out_tag(d)[0]
        r1 += tag(lab, AMB if lab == "With you" else BLU) if lab else ""
        r2 = wait_line(d, st, got)
    else:
        t = at_s(since_of(d, st), d["day"])
        r2 = small(("" if st == "given" else "since ") + t if t else ("old, taken as given" if st == "given" else ""))
        r1 += ps_tag(ps_of(d)) if st != "print" else ""
    r1 += pay_tag(d, m)
    red = cr or (d["urgent"] and going)
    rank = {"lab": 1, "read": 1, "print": 2, "rec": 3, "given": 4}[st]
    due = d["due"].isoformat() if d["due"] else "9"
    return (0 if red else 1, rank, due if rank == 1 else "", -(J.as_int(d["lab_no"]) or 0)), st, cp(d, st, r1, r2, red)


# ------------------------------------------------------------------------------------------------------------ the earlier days
def earlier(c):
    """(pending, at reception): every earlier day's report not given yet -- W._with_us, the one list reception's page has too."""
    old = W._with_us(c)
    return [d for d in old if not W._here(d)], [d for d in old if W._here(d)]


def for_her(c, u, old, today_its):
    """What waits for her: {"crit", "docs", "diff", "off", "rest", "late"}."""
    import lab_alerts as AL                                                # noqa: PLC0415
    al = [a for a in AL.alert_list(c, u, owner=LS.is_owner(u)) if a["kind"] != "critical"]
    have, docs = set(), []
    for d in old + today_its:
        if J.doc_waits(d) and (d["sid"], d["bkey"]) not in have:
            have.add((d["sid"], d["bkey"]))
            docs.append(d)
    try:                                                                   # S1452: a home collection outside the area, for her or Dr Manoj to say yes
        import lab_home_rule as HR                                         # noqa: PLC0415
        homes = HR.waiting(c)
    except Exception:                                                      # noqa: BLE001
        homes = []
    return {"crit": CR.open_list(c), "homes": homes, "docs": docs, "diff": [d for d in old + today_its if d["state"] in ("differs", "wrong_entry")],
            "off": [a for a in al if a["kind"] in ("offtime_check", "early_close")],
            "rest": [a for a in al if a["kind"] == "lab_alert" and a.get("group") == "other" and a["title"] != "Entry differs"],
            "late": len([a for a in al if a.get("group") in ("late", "notest")])}


# ------------------------------------------------------------------------------------------------------------ the pages' frame
CSS = (
    ".wrap{max-width:520px}.bh{background:#fff;border-bottom:1px solid #A9BAB3;display:flex;align-items:center;gap:4px;padding:0 12px 0 2px;min-height:48px;position:relative}"
    ".bh h1{margin:0;flex:1;min-width:0;font-size:18px;font-weight:800;color:#101C19;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}"
    ".bh a.ic{width:44px;height:44px;flex:none;display:flex;align-items:center;justify-content:center}.bh .r{font-size:13px;font-weight:700;color:#2C3A36;white-space:nowrap}"
    ".bh button{border:0;background:none;font:inherit;font-size:15px;font-weight:800;color:#101C19;min-height:44px;padding:0 2px;cursor:pointer}"
    ".bm{padding:10px 12px 24px;display:flex;flex-direction:column;gap:10px}.bm h2{margin:0;padding:6px 2px 0;border:0;font-size:16px;font-weight:800;color:#0B5F5F}"
    ".bm h2.rd{color:#9E2318}.bm h2.am{color:#6B4200}.bm h2.gr{color:#2C3A36}.bt5{display:flex;gap:4px}.bt5 a{flex:1 1 auto;min-height:44px;border-radius:8px;"
    "display:flex;align-items:center;justify-content:center;text-align:center;padding:2px 5px;font-size:14px;font-weight:700;text-decoration:none;"
    "background:#C5D2CD;color:#101C19}.bt5 a.on{background:#0B5F5F;color:#fff}.st3{display:flex;gap:4px}.st3 button{flex:1 1 0;min-width:0;min-height:46px;"
    "border:1px solid #A9BAB3;border-radius:8px;padding:2px 0;font:inherit;color:#101C19;display:flex;flex-direction:column;align-items:center;"
    "justify-content:center;line-height:1.2;cursor:pointer}.st3 b{font-size:16px}.st3 span{font-size:13px;font-weight:700}"
    ".st3 button[aria-pressed=true]{outline:3px solid #0B5F5F;outline-offset:-1px}.cr{background:#fff;border:1px solid #A9BAB3;border-radius:12px;padding:10px 12px;"
    "display:flex;flex-direction:column;gap:6px}.cr.R{background:#FFF3F1;border-color:#D2786C}"
    ".s-lab{background:#DFE5E3}.s-read{background:#FFEBC0}.s-print{background:#CDE1F8}.s-rec{background:#E5D9F5}.s-given{background:#D0ECDA}"
    ".sk{display:flex;flex-direction:column;gap:5px}.cp{border:1px solid #A9BAB3;border-radius:9px;padding:5px 10px;min-height:48px;box-sizing:border-box;display:flex;"
    "flex-direction:column;justify-content:center;gap:1px;text-decoration:none;color:#101C19}.cp.edg{border:2px solid #9E2318}.cpa{display:flex;align-items:center;gap:6px}"
    ".cpa b{flex:1;min-width:0;font-size:15px;font-weight:800;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.cpb{display:flex;align-items:baseline;gap:8px}"
    ".cpb i{flex:1;min-width:0;font-style:normal;font-size:13px;font-weight:600;color:#2C3A36;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}"
    ".sl{font-size:13px;white-space:nowrap}.tg{color:#fff;border-radius:6px;padding:1px 7px;font-size:13px;font-weight:700;white-space:nowrap}"
    ".pst{border:1.5px solid #1B5E38;color:#1B5E38;background:#fff;border-radius:6px;padding:0 6px;font-size:13px;font-weight:800;white-space:nowrap}"
    ".pst.no{border-color:#6B4200;color:#6B4200}.sm3{font-size:13px;font-weight:600;color:#2C3A36;line-height:1.4}.g2{border:1px solid #A9BAB3;border-radius:10px;"
    "overflow:hidden;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));column-gap:6px;grid-auto-flow:dense;background:#fff}@media(max-width:359px){.g2{grid-template-columns:1fr}}.g2.R{background:#FFF3F1;border-color:#D2786C}"
    ".g2>div{display:flex;align-items:baseline;gap:5px;padding:5px 8px;border-bottom:1px solid #D5DEDA;min-width:0}.g2>div.w{grid-column:1/-1}.g2 span{flex:none;min-width:44px;"
    "font-size:13px;font-weight:700}.g2 b{flex:1;font-size:15px;min-width:0;white-space:nowrap}.g2 .w b{white-space:normal;overflow-wrap:anywhere}.g2 i{font-style:normal;font-size:13px;font-weight:600;color:#2C3A36;text-align:right}"
    ".g2.R b{color:#9E2318}.ln1{display:flex;align-items:center;gap:8px}.ln1 b{flex:1;font-size:15px}.lk3{border:0;background:none;font:inherit;font-size:13px;font-weight:700;"
    "color:#0B5F5F;text-decoration:underline;min-height:44px;padding:0 2px;cursor:pointer}.bi{flex:1;min-width:0;min-height:44px;border:1px solid #7F918B;border-radius:8px;"
    "padding:0 10px;font:inherit;font-size:16px;box-sizing:border-box;background:#fff;color:#101C19}.r2{display:flex;gap:8px}.r2>.kbt{flex:1}.tl3{display:flex;gap:10px;"
    "font-size:13px;font-weight:600;line-height:1.4}.tl3 span:first-child{width:78px;flex:none;color:#2C3A36}.tl3 span:last-child{min-width:0;overflow-wrap:anywhere}"
    ".lbl3{font-size:13px;font-weight:700;color:#2C3A36}"
    ".own{background:#FFF4D6;border:1px solid #CFA24A;color:#6B4200;border-radius:10px;padding:8px 10px;font-size:13px;font-weight:700;display:flex;gap:8px;align-items:center}"
    ".own span{flex:1}.fd3>summary{list-style:none;cursor:pointer;display:flex;align-items:center;min-height:44px;font-size:15px;font-weight:800;color:#0B5F5F}"
    ".fd3>summary::-webkit-details-marker{display:none}.fd3>summary span{flex:1}.fd3>summary em{font-style:normal;font-size:13px;font-weight:600;color:#2C3A36}"
    ".n3{display:flex;gap:8px}.n3>div{flex:1 1 auto}.n3 b{display:block;font-size:22px;font-weight:800;line-height:1.15;white-space:nowrap}.n3 span{font-size:13px;font-weight:600;color:#2C3A36}"
    ".cr a.ln1{text-decoration:none;color:#101C19}.amt{font-size:17px;font-weight:800;color:#9E2318}#dul{display:flex;flex-direction:column;gap:8px}"
    ".mt3{width:100%;background:#fff;border:1px solid #A9BAB3;border-radius:12px;border-collapse:separate;border-spacing:0;overflow:hidden;table-layout:fixed}.mt3 th,.mt3 td{padding:8px;"
    "font-size:14px;font-weight:700;text-align:right;border-bottom:1px solid #C5D2CD;vertical-align:top;font-variant-numeric:tabular-nums}.mt3 tr>:first-child{text-align:left;width:43%;overflow-wrap:anywhere}"
    ".mt3 thead th,.mt3 tfoot td{background:#EEF3F1}.mt3 thead th{font-size:13px;color:#2C3A36}.mt3 tfoot td{font-weight:800;border-bottom:0;border-top:1px solid #A9BAB3}"
    ".mt3 tbody th{padding:0}.mt3 tbody th a{display:block;padding:8px;min-height:28px;color:#101C19;text-decoration:none}.mt3 td.due{color:#9E2318}"
    ".fl3{display:flex;gap:6px}.fl3 button{flex:1;min-height:44px;border:1px solid #A9BAB3;border-radius:8px;background:#fff;font:inherit;font-size:14px;font-weight:700;color:#101C19;cursor:pointer}"
    ".fl3 button[aria-pressed=true]{background:#0B5F5F;border-color:#0B5F5F;color:#fff}.opn{border-top:1px solid #C5D2CD;padding-top:8px;display:flex;flex-direction:column;gap:8px}"
    ".f2{display:grid;grid-template-columns:1fr 1fr;gap:8px}.f2 .bi{width:100%;margin-top:2px}[hidden]{display:none!important}")
JS_TXT = r"""
function jpost(body,el,cb,to){if(el){el.disabled=true}fetch(to||'@API@',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},
body:JSON.stringify(body)}).then(function(r){return r.json()}).then(function(j){if(j.ok){if(cb){cb(j)}else{location.reload()}}else{alert('Not saved. '+(/[a-z]{3}/i.test(j.error||'')?j.error:
(j.message||'Please try again.')));if(el){el.disabled=false}}}).catch(function(){alert('Not saved: no connection. Please try again.');if(el){el.disabled=false}})}
function sure(el,word,go){if(el.dataset.k){go();return}el.dataset.k='1';var w=el.textContent;el.textContent=word;setTimeout(function(){if(!el.disabled){delete el.dataset.k;el.textContent=w}},6000)}
function only(el){var on=el.getAttribute('aria-pressed')==='true';[].forEach.call(document.querySelectorAll('.st3 button'),function(b){b.setAttribute('aria-pressed','false')});
if(!on){el.setAttribute('aria-pressed','true')}[].forEach.call(document.querySelectorAll('.cp[data-s]'),function(a){a.style.display=(on||a.dataset.s===el.dataset.s)?'':'none'})}
function wt(){var l=document.getElementById('wtl');if(l.firstChild)return;fetch('@BASE@/patient?tests=1',{credentials:'same-origin'}).then(function(r){return r.json()}).then(function(j){(j.tests||[]).forEach(function(n){var o=document.createElement('option');o.value=n;l.appendChild(o)})})}
function pick(){var d=document.getElementById('dpk');if(d.showPicker){try{d.showPicker();return}catch(e){}}d.focus();d.click()}
function act(b,el){if(el){el.disabled=true}jpost(b,null,function(){location.reload()},'@API@')}
function opn(a,b){var x=document.getElementById(a),y=document.getElementById(b);if(y)y.hidden=true;x.hidden=!x.hidden}
function val(i){return (document.getElementById(i).value||'').trim()}
function letgo(el,g,bk){var r=val(g+'r');if(r.length<3){alert('Please write the reason.');return}jpost({a:'bal_letgo',bk:bk,reason:r},el,null,'@API@')}
function amt(x){x=x.replace(/[,\s₹]/g,'');if(x==='')return 0;return /^\d+(\.\d{1,2})?$/.test(x)?parseFloat(x):NaN}
function got(el,g,bk,due){var c=amt(val(g+'c')),u=amt(val(g+'u')),t=c+u;if(isNaN(t)||t<=0){alert('Please write the amount in figures.');return}
if(t>due+0.5){alert('Only ₹'+due.toLocaleString('en-IN')+' is due. Cash and UPI together come to ₹'+t.toLocaleString('en-IN')+'.');return}
var go=function(){jpost({a:'pay',bk:bk,cash:c,upi:u,date:val(g+'d'),from:val(g+'f'),src:'desk'},el,null,'@API@')};
if(t+0.5<due){sure(el,'Part paid, ₹'+(due-t).toLocaleString('en-IN')+' stays due. Save?',go)}else{go()}}
var ALL=false;function shw(){var l=document.getElementById('dul');if(!l)return;[].forEach.call(l.children,function(x,i){x.hidden=!ALL&&i>=@SHOW@});document.getElementById('dum').hidden=ALL||l.children.length<=@SHOW@}
function allof(){ALL=true;shw()}
function order(el,k){var l=document.getElementById('dul'),a=[].slice.call(l.children);a.forEach(function(x,i){if(!x.dataset.i)x.dataset.i=i+1});
a.sort(function(x,y){return k==='n'?x.dataset.i-y.dataset.i:k==='o'?y.dataset.i-x.dataset.i:(y.dataset.v-x.dataset.v)||(x.dataset.i-y.dataset.i)});a.forEach(function(x){l.appendChild(x)});
[].forEach.call(el.parentNode.children,function(b){b.setAttribute('aria-pressed',b===el?'true':'false')});shw()}
shw();
""".replace("@API@", W.API).replace("@SHOW@", str(SHOW)).replace("@BASE@", BASE)
ARROW = ("<svg aria-hidden='true' width='22' height='22' viewBox='0 0 24 24' fill='none' stroke='#0B5F5F' stroke-width='2.6' stroke-linecap='round' "
         "stroke-linejoin='round'><path d='%s'/></svg>")
LEFT, RIGHT = "M15 5l-7 7 7 7", "M9 5l7 7-7 7"


def head(title, right="", back=None):
    return "<div class='bh'><a class='ic' href='%s' aria-label='Back'>%s</a><h1>%s</h1>%s</div>" % (
        esc(back or "/finance/mine"), ARROW % LEFT, esc(title), right)


def tabs(on, n):
    """n: {today, pending, reception, you}."""
    return "<nav class='bt5'>%s</nav>" % "".join("<a%s href='%s'>%s</a>" % (" class='on'" if k == on else "", h, t) for k, h, t in (
        ("today", BASE, "Today %d" % n["today"]), ("pending", PENDING, "Pending %d" % n["pending"]), ("reception", RECEPTION, "Reception %d" % (n["reception"] + n.get("rec_today", 0))),
        ("you", YOU, "You %d" % n["you"]), ("ps", PS, "PS")))


def owner_line(u):
    if not LS.is_owner(u):
        return ""
    if live():
        return "<div class='own'><span>Dr Bhawna uses these pages.</span>%s</div>" % LK.btn(
            "Back to her old ones", "sure(this,'Sure? Old pages',function(){jpost({a:'off'},null,null,'%s')})" % API)
    return "<div class='own'><span>Only you see this. Dr Bhawna still has her old pages.</span>%s</div>" % LK.btn(
        "Turn on for her", "sure(this,'Sure? Turn on',function(){jpost({a:'on'},null,null,'%s')})" % API, "go")


def page(title, header, body, code=200):
    r = W.shell("%s — NK Pathology" % title, header + "<main class='bm'>%s</main>" % body, code, "en")
    r.set_data(r.get_data(as_text=True).replace("</style></head>", CSS + "</style></head>", 1).replace("</script></body>", JS_TXT + "</script></body>", 1))
    return r


def h2(t, cls=""):
    return "<h2%s>%s</h2>" % (" class='%s'" % cls if cls else "", esc(t))


def none(t):
    return "<div class='cr sm3'>%s</div>" % esc(t)


def _open(fn):
    """The frame of every page: the login, the switch, the database."""
    def w():
        u = LS.user()
        if not may(u):
            if W.may_desk(u):
                return Response("", 302, {"Location": W.DESK})             # the switch is off: her desk of before
            return page("Samples", head("Samples"), none("This page is not for this login."), 403)
        try:
            c = J.con()
        except Exception:                                                  # noqa: BLE001
            return page("Samples", head("Samples"), none("The lab's data could not be read just now. Please try again in a minute."), 503)
        try:
            LB._ensure(c)
            return fn(c, u)
        finally:
            c.close()
    w.__name__ = "b" + fn.__name__
    return w


def count(c, u):
    """(the figures on the tabs, pending, at reception, today's samples, what waits for her)."""
    pend, rec = earlier(c)
    its = day_items(c, J.today())
    y = for_her(c, u, pend + rec, its)
    return {"today": len(its), "pending": len(pend), "reception": len(rec), "rec_today": len([d for d in its if stage(d, 1) == "rec"]), "you": len(y["crit"]) + len(y["docs"]) + len(y["off"]) + len(y["homes"])}, pend, rec, its, y


def day_asked():
    t = J.today()
    try:
        return min(dt.date.fromisoformat((request.args.get("d") or t)[:10]).isoformat(), t)
    except ValueError:
        return t


def day_right(base, day):
    """The day before, any day, the day after -- at the right of the head."""
    t, d0 = J.today(), dt.date.fromisoformat(day)
    near = lambda k: (d0 + dt.timedelta(days=k)).isoformat()               # noqa: E731
    return ("<a class='ic' href='%s?d=%s' aria-label='Day before'>%s</a><button type='button' onclick='pick()'>%s %s</button><input id='dpk' type='date' "
            "aria-label='Any day' tabindex='-1' value='%s' max='%s' onchange=\"if(this.value)location.href='%s?d='+this.value\" style='position:absolute;right:60px;bottom:0;"
            "width:1px;height:1px;opacity:0;pointer-events:none'>%s" % (
                base, near(-1), ARROW % LEFT, d0.strftime("%a"), J.dm(day), day, t, base,
                "<a class='ic' href='%s?d=%s' aria-label='Next day'>%s</a>" % (base, near(1), ARROW % RIGHT) if day < t else "<span style='width:44px;flex:none'></span>"))


# ------------------------------------------------------------------------------------------------------------ 2 . the samples of a day
def _samples(c, u):
    t, day = J.today(), day_asked()
    n, _p, _r, its, y = count(c, u)
    if day != t:
        its = day_items(c, day)
    crit, m = set(x["bkey"] for x in y["crit"]), money_of(c, day)
    rows = sorted((day_card(c, d, m, crit) for d in its), key=lambda x: x[0])
    num = {}
    for _k, st, _h in rows:
        num[st] = num.get(st, 0) + 1
    right = day_right(BASE, day)
    box5 = "<div class='st3'>%s</div>" % "".join(
        "<button type='button' class='s-%s' data-s='%s' aria-pressed='false' onclick='only(this)'><b>%d</b><span>%s</span></button>" % (k, k, num.get(k, 0), w)
        for k, w in STAGES)
    body = owner_line(u) + tabs("today", n) + box5 + ("<div class='sk'>%s</div>" % "".join(r[2] for r in rows) if rows else
                                                     none("No samples yet today." if day == t else "No samples on this day.")) + LK.foot()
    return page("Samples", head("Samples", right), body)


# ------------------------------------------------------------------------------------------------------------ 3 . one patient
def _grid(xs, red=False):
    def one(x):
        s, v, r, way, cr = x
        wide = max(44, 7.5 * len(s)) + 9 * (len(v) + 2) + 7.3 * len(r) > 142    # what half a phone's width holds, in px
        return "<div%s><span>%s</span><b%s>%s%s</b><i>%s</i></div>" % (
            " class='w'" if wide else "", esc(s), " style='text-decoration:underline'" if cr else "", esc(v), {"low": " ↓", "high": " ↑"}.get(way, ""), esc(r))
    return "<div class='g2%s'>%s</div>" % (" R" if red else "", "".join(one(x) for x in xs))


def crit_test(x):
    t = x["test"]
    return t.title() if t.isupper() and len(t) > 5 and " · " not in t else t


def crit_card(x, link=True):
    val = re.sub(r"[^0-9.<>]", "", "%s" % x["value"])
    ask = "var e=this;sure(e,'Sure? Approve %s',function(){jpost({id:%s},e,null,'%s')})" % (val, json.dumps(x["id"]), LB.API_CALLED)
    return ("<div class='cr R'><div class='ln1'><b>%s</b></div><div class='sm3'>%s</div><div class='sm3'><b style='font-size:18px;color:%s'>%s %s%s</b> %s%s</div>%s"
            "<div class='r2'>%s%s</div></div>" % (
                esc(nice(x["name"])), esc(" · ".join(v for v in (x["strip_line"], LK.doc(x["doctor"])) if v)), RED, esc(crit_test(x)), esc(x["value"]),
                {"high": " ↑", "low": " ↓"}.get(x["which"], ""), esc(x["unit"]), " · normal&nbsp;%s" % esc(x["range"]) if x["range"].strip("–") else "",
                "<div class='sm3'>Now %s, not printed again yet.</div>" % esc(x["corrected"]) if x["corrected"] is not None else "",
                "<a class='kbt' href='%s?k=%s'>See all readings</a>" % (PATIENT, esc(x["bkey"])) if link else "", LK.btn("Approve %s" % val, ask, "gn")))


def where(d, st):
    t = at_s(since_of(d, st), J.today()) if st not in ("lab", "read") else ""
    if st == "given":
        if d["backlog_given"]:
            return "Old report, taken as given"
        to = J._val(d["over"]).get("to") or ""
        return "Given%s%s" % (" to %s" % ("the patient" if to == "मरीज़" else to) if to else "", ", %s" % t if t else "")
    if st == "rec":
        return "At reception since %s" % t if t else "At reception"
    if st == "print":
        return ("Ready, in the lab" if d["made"] else "Printed, in the lab") + (" since %s" % t if t else "")
    if J.doc_waits(d) or d["proc"] or d["part"]:
        chip, _col, line = W._place(d, en=True)
        return " · ".join(x for x in (chip, line) if x)
    s = "Not in Labmate yet" if not d["bill"] else "Test not entered in Labmate" if d["no_test"] else "Readings coming in" if st == "read" else "In the lab"
    return s + (", %s late" % W.late_s(d["late_min"]) if d["late_min"] else ", by %s" % LK.promised(d) if d["due"] else "")


def steps(d):
    """What happened, oldest first: J.timeline, and what was asked of the lab."""
    said = lambda w: re.sub(r" · ([a-z]+)(?=$| · )", lambda m: " · " + W.display(m.group(1)), w.replace("मरीज़", "the patient"))      # noqa: E731
    tl = [(t, said(w)) for t, w in J.timeline(d) if t is not None and not w.startswith("Dr Bhawna · ")]
    for e in d["events"]:
        k, t, who = e["kind"], J.parse_t(e["at"]), W.display(e["who"])
        if k in ("rep_ok", "rep_fix", "rep_fixed") and t:
            tl.append((t, {"rep_ok": "Looked right", "rep_fix": "Sent back to the lab%s" % (": " + e["detail"] if e["detail"] else ""),
                           "rep_fixed": "The lab corrected it"}[k] + " · %s" % who))
        elif k in ("signed", "sign_back") and t:                           # by whom, not always by her
            tl.append((t, "%s · %s" % ("Marked as signed" if k == "signed" else "Sent back", who)))
        elif k == "crit_called" and t:
            tl.append((t, "Critical value %s approved · %s" % (e["detail"] or "", who)))
    return sorted(tl, key=lambda x: x[0])


def paid_words(c, d):
    """What is due NOW, or that it is paid (the day statement's line, then the balance register)."""
    m = money_of(c, d["day"]) if d["day"] else {}
    r = m.get(d["bkey"]) or m.get(d["sid"])
    if not r:
        return ""
    if r["tag"]:
        return small(r["tag"], BLU, 800)
    owe = J.bal_of(c, d["bkey"]) if d["bkey"] else None
    due = r["bal"] if owe is None or (owe["state"] != "open" and r["why"]) else owe["due"] if owe["state"] == "open" else 0
    if due > 0.5:
        return small("%s due" % J.inr(due), RED, 800)
    got = float((r["b"].get("net") or 0) if d["bill"] else 0) or r["cash"] + r["upi"]
    return small("%s paid" % J.inr(got), GRN, 800) if got > 0.5 else ""


def right_test(c, d, fx):
    """S1469 (his 15:51): a test booked in Labmate under another test's name -- what it really is, in one tap for a PAP smear that is LBC."""
    post = lambda code, to: "jpost({a:'test_is',%s,code:%s,to:%s},this)" % (W._tid(d), json.dumps(code), to)                       # noqa: E731
    h = "".join("<div class='ln1'><span class='sm3'><b>%s</b>, booked as %s · %s</span>%s</div>" % (
        esc(v["name"]), esc(v.get("was") or "another test"), esc(W.display(v["who"])), LK.btn("Undo", post(k, "''"))) for k, v in fx.items() if k in [t[0] for t in d["tests"]])
    left = [t for t in d["tests"] if t[0] not in fx]
    if left:
        pap = [t for t in left if re.search(r"\bPAP\b", X.own(t[1]) or "", re.I)]
        ops = "".join("<option value='%s'>%s</option>" % (esc(t[0]), esc(card(t))) for t in left)
        h += ("<details class='fd3'%s><summary><span>Wrong test booked?</span></summary><div style='display:flex;flex-direction:column;gap:8px;padding-bottom:8px'>%s<div class='f2'><label class='lbl3'>Booked as<select class='bi' id='wtf'>%s</select></label>"
              "<label class='lbl3'>It is really<input class='bi' id='wtt' list='wtl' onfocus='wt()' autocomplete='off' placeholder='Type the test'></label></div><datalist id='wtl'></datalist><div class='r2'>%s</div>"
              "<div class='sm3'>It changes the name on our pages and where it goes. The bill in Labmate stays as it is.</div></div></details>" % (
                  " open" if pap else "", "".join("<div class='r2'>%s</div>" % LK.btn("It is LBC, not PAP smear", post(t[0], "'LBC (liquid Pap)'"), "go") for t in pap[:1]), ops,
                  LK.btn("Save the right test", "var t=val('wtt');if(!t){alert('Please type the right test.');return}jpost({a:'test_is',%s,code:val('wtf'),to:t},this)" % W._tid(d), "go")))
    return "<div class='cr' style='padding:4px 12px'>%s</div>" % h if h else ""


def _patient(c, u):
    if request.args.get("tests"):                                          # S1469: the list for "Wrong test booked?", only when it is opened
        return jsonify({"tests": sorted(X.choices(c))})
    k, sid = request.args.get("k") or "", J.as_int(request.args.get("s"))
    d = J.item_of(c, sid, None) if sid else (J.item_of(c, None, k) if "|" in k else None)
    if d is None:
        return page("Report", head("Report", back=BASE), none("This sample is not in the lab's data. It may have been cancelled in Labmate."), 404)
    R, bk = readings(c, d), d["bkey"]
    st = stage(d, R["got"])
    h = ("<div class='cr s-%s' style='gap:2px;padding:7px 10px'><div class='ln1'><b>%s</b>%s</div><div class='sm3'>%s</div></div>" % (
        st, esc(where(d, st)), paid_words(c, d), esc(" · ".join(x for x in (tests_s(d, 12), doctor(d), LK.when(d["received"], d["day"])) if x))))
    h += "".join(crit_card(x, False) for x in CR.open_list(c) if x["bkey"] == bk) if bk else ""
    if R["out"]:
        h += h2("Out of range · %d" % len(R["out"]), "rd") + _grid(R["out"], True)
    if R["nc"]:
        h += h2("Not compared · %d" % len(R["nc"]), "am") + _grid(R["nc"]) + "<div class='sm3'>These have no range we can compare with. Please read them yourself.</div>"
    if R["in"]:
        h += h2("In range · %d" % len(R["in"])) + _grid(R["in"])
    if R["wait"]:
        h += h2("Not in yet · %d" % len(R["wait"]), "gr") + none(", ".join(R["wait"]))
    if not R["n"]:
        h += none("You write this report yourself." if d["doc"] else "No readings yet.")
    fx = X.fixes(c, bk) if bk else {}
    if J.doc_waits(d) or (fx and not d["over"] and not d["back"] and J.goes_out(d)):
        h += "<div class='cr'><div class='r2' style='flex-wrap:wrap'>%s</div></div>" % W._place_form(d, u, "desk")
    if bk and d["tests"]:
        h += right_test(c, d, fx)
    if bk:
        p, sg = ps_of(d), d["signed"]
        sign = ""
        if sg and sg["kind"] == "signed":
            sign = small("Signed, %s" % LK.when(J.parse_t(sg["at"])), GRN)
        elif st in ("print", "rec", "given"):
            sign = "<button type='button' class='lk3' onclick=\"%s\">Mark as signed (optional)</button>" % esc("jpost({a:'tap',k:'signed',%s},this)" % W._tid(d))
        f = c.execute("SELECT note, at, done_by, done_at FROM lab_rep_check WHERE bkey=? AND kind='fix' ORDER BY id DESC LIMIT 1", (bk,)).fetchone()
        said = "" if not f else "<div class='sm3'>Sent back %s%s · %s</div>" % (
            esc(LK.when(J.parse_t(f[1]))), esc(": " + f[0]) if f[0] else "",
            "corrected by %s, %s" % (esc(W.display(f[2])), esc(LK.when(J.parse_t(f[3])))) if f[3] else "the lab has not corrected it yet")
        send = ("var n=document.getElementById('why').value.trim();if(!n){alert('Please write what to correct.');return}jpost({a:'fix',k:%s,note:n},this,null,'%s')" % (
            json.dumps(bk), LB.REPORT_API))
        h += ("<div class='cr' style='gap:4px;padding-top:6px'><div class='ln1'><b>PS: %s</b>%s</div>%s<label class='lbl3' for='why'>Something to correct?</label><div class='r2'>"
              "<input id='why' class='bi' maxlength='300' placeholder='Write it here'><button type='button' class='kbt rd' style='flex:none' onclick=\"%s\">Send back to lab</button>"
              "</div></div>" % ("not handed over yet" if p is None else "Yes" if p else "No", sign, said, esc(send)))
    tl = steps(d)
    h += "<details class='cr fd3' style='padding:0 12px 10px'><summary><span>What happened</span><em>%d step%s%s</em></summary>%s</details>" % (
        len(tl), "" if len(tl) == 1 else "s", esc(" · readings by %s" % W.display(R["who"]) if R["who"] else ""), "".join(
            "<div class='tl3'><span>%s</span><span>%s</span></div>" % (esc(LK.t12(t) if t.date().isoformat() == d["day"] else LK.when(t)), esc(w)) for t, w in tl))
    return page(name(d), head(name(d), "<span class='r'>Lab No. %s</span>" % esc(d["lab_no"]), BASE if d["day"] == J.today() else "%s?d=%s" % (BASE, d["day"])), h)


# ------------------------------------------------------------------------------------------------------------ 4 . for her
def _you(c, u):
    n, _p, _r, _i, y = count(c, u)
    h = owner_line(u) + tabs("you", n) + h2("Critical value · %d" % len(y["crit"]), "rd") + "".join(crit_card(x) for x in y["crit"])
    h += "<div class='sm3'>%s</div>" % ("It stays here until you approve it, or a corrected report is printed." if y["crit"] else "None now.")
    if y["homes"]:
        h += h2("Home collection to confirm · %d" % len(y["homes"]), "am") + "".join(
            "<a class='cr' style='text-decoration:none;color:inherit;gap:2px' href='/finance/lab/tools/ask'><b>%s</b><span class='sm3'>Outside the area · %s, asked by %s. Open to answer.</span></a>" % (
                esc(v["place"]), esc(J.dm(b["day"])), esc(LS.who_name(v["who"]))) for b, v in y["homes"])
    if y["off"]:
        h += h2("Off-time results from DTH · %d" % len(y["off"]), "rd") + "".join(
            "<a class='cr R' style='text-decoration:none;color:inherit;gap:2px' href='%s'><b>%s</b><span class='sm3'>%s</span></a>" % (
                esc(a["url"]), esc(a["title"]), esc(a["text"])) for a in y["off"])
    h += h2("Reports you write · %d" % len(y["docs"]), "am")
    h += LK.box([W._doc_row(dict(d, name=name(d)), u) for d in y["docs"]]) if y["docs"] else "<div class='sm3'>None now.</div>"
    h += h2("Reception and Labmate differ · %d" % len(y["diff"]), "gr")
    h += "<div class='sk'>%s</div>" % "".join(cp(d, "lab", small(J.dm(d["day"]), SUB), "", sub=d["finding"]) for d in y["diff"]) if y["diff"] else "<div class='sm3'>None.</div>"
    if y["rest"]:
        h += h2("Other alerts · %d" % len(y["rest"]), "gr") + "".join("<div class='cr' style='gap:2px'><b style='font-size:14px'>%s</b><span class='sm3'>%s</span></div>" % (
            esc(a["title"]), esc(a["text"])) for a in y["rest"][:10])
    if y["rest"] or y["late"]:
        h += "<a class='kbt' href='/finance/lab/alerts'>Open all alerts</a>"
    return page("For you", head("For you"), h)


# ------------------------------------------------------------------------------------------------------------ 5 . pending . 5b . at reception
def _pending(c, u):
    n, pend, _r, _i, y = count(c, u)
    crit = set(x["bkey"] for x in y["crit"])
    rows = []
    for d in sorted(pend, key=lambda d: (not J.overdue(d), d["day"] or "", J.as_int(d["lab_no"]) or 0)):
        got = got_of(c, d)
        st = stage(d, got[0])
        going = st in ("lab", "read")
        lab = "With you" if J.doc_waits(d) else out_tag(d)[0] if going else ""
        r1 = (tag("Critical", RED) if d["bkey"] in crit else "") + (tag("Urgent", RED) if d["urgent"] else "")
        r1 += tag(lab, AMB if lab == "With you" else BLU) if lab else tag("Our lab", SUB) if going else ""
        r2 = wait_line(d, st, got) if going else small("printed, in the lab" if not d["made"] else "ready, in the lab", AMB)
        rows.append(cp(d, st, r1 + small(J.dm(d["day"]), SUB), r2, d["bkey"] in crit))
    h = owner_line(u) + tabs("pending", n) + ("<div class='sk'>%s</div>" % "".join(rows) if rows else none("Nothing is pending from earlier days."))
    return page("Pending from earlier days", head("Pending from earlier days"), h)


def due_tag(c, d):
    if W.is_dth(d):
        return small("DTH", BLU, 800)
    r = J.bal_of(c, d["bkey"]) if d["bkey"] else None
    if r is None:
        s = (d["sample"] or {}).get("balance") or 0
        return small("Due %s" % J.inr(s), RED, 800) if s > 0.5 and not J.paid_at_giving(d["events"]) else ""
    return small("Due %s" % J.inr(r["due"]), RED, 800) if r["state"] == "open" and r["due"] > 0.5 else small("Paid", SUB)


MON = dict((m.lower(), i + 1) for i, m in enumerate(J.MONTHS))


def find(c, q):
    """([(source, refno)] newest first, what to say when there is none) for 'farhan', or '14 Dec 3' (a day and its Lab No.)."""
    q = re.sub(r"\s+", " ", (q or "").strip())[:40]
    m = re.fullmatch(r"(\d{1,2})[ /-]?([A-Za-z]{3,9}|\d{1,2})(?:[ /-](\d{4}))?[ ,]+(?:lab ?no\.? ?)?(\d{1,4})", q, re.I)
    if m:
        t = dt.date.fromisoformat(J.today())
        mon = MON.get(m.group(2)[:3].lower(), 0) if m.group(2).isalpha() else int(m.group(2))
        try:
            day = dt.date(int(m.group(3) or t.year), mon, int(m.group(1)))
            if not m.group(3) and day > t:
                day = day.replace(year=t.year - 1)
        except ValueError:
            return [], "That is not a date. Write it as 14 Dec 3."
        return [(b["source"], b["refno"]) for bl in J.day_bills(c, day.isoformat()).values() for b in bl if J.norm_num(b["srlno"]) == J.norm_num(m.group(4))], \
            "No Lab No. %s on %s." % (m.group(4), J.dm(day.isoformat()))
    if len(re.sub(r"[^A-Za-z]", "", q)) < 3:
        return [], "Write at least three letters of the name, or a day and Lab No., as 14 Dec 3."
    out = []
    for src, ref, srl in c.execute("SELECT source, refno, srlno FROM bills WHERE source=? AND cancelled=0 AND name LIKE ? ORDER BY bill_date DESC LIMIT 200",
                                   (J.MACHINE, "%" + re.sub(r"[%_]", "", q) + "%")):
        if not J.is_bulk(srl):
            out.append((src, ref))
    return out[:20], "No report with that name."


def _reception(c, u):
    n, _p, rec, its, _y = count(c, u)
    now = [cp(d, "rec", ps_tag(ps_of(d)) + due_tag(c, d), small("since %s" % at_s(since_of(d, "rec"), J.today())), sub=" · ".join(x for x in (tests_s(d), doctor(d)) if x))
           for d in its if stage(d, 1) == "rec"]                           # S1461 (his 13:11): today's reports at the counter stand here too, not on 'Today' alone
    t = dt.date.fromisoformat(J.today())
    rows = []
    for d in sorted(rec, key=lambda d: since_of(d, "rec") or ""):
        k = (t - dt.date.fromisoformat((since_of(d, "rec") or J.today())[:10])).days
        rows.append(cp(d, "rec", ps_tag(ps_of(d)) + due_tag(c, d), small("since today" if k < 1 else "%d day%s" % (k, "" if k == 1 else "s"), RED if k > 3 else INK),
                       sub=" · ".join(x for x in (J.dm(d["day"]), tests_s(d), doctor(d)) if x)))
    h = owner_line(u) + tabs("reception", n) + h2("Today · %d" % len(now), "gr") + ("<div class='sk'>%s</div>" % "".join(now) if now else none("None of today’s reports is waiting at reception."))
    h += h2("Earlier days · %d" % len(rows), "am" if rows else "gr") + ("<div class='sk'>%s</div>" % "".join(rows) if rows else none("No older report is waiting at reception."))
    q = (request.form.get("q") or "") if request.method == "POST" else ""      # a name is never put in an address
    h += h2("Find any old report", "gr") + (
        "<form method='post' action='%s#found' class='cr'><label class='lbl3' for='q'>Name, or day and Lab No.</label><div class='r2'><input id='q' name='q' class='bi' maxlength='40' "
        "autocomplete='off' placeholder='Farhan, or 14 Dec 3' value='%s'><button class='kbt go' style='flex:none'>Find</button></div></form>" % (RECEPTION, esc(q)))
    if q:
        hits, no = find(c, q)
        got = []
        for src, ref in hits:
            d = J.item_of(c, None, J.bkey(src, ref))
            if d:
                st = stage(d, got_of(c, d)[0])
                day = J.dm(d["day"]) + ("" if d["day"][:4] == J.today()[:4] else " " + d["day"][:4])
                got.append(cp(d, st, ps_tag(ps_of(d)) + due_tag(c, d), small(dict(STAGES)[st]), sub=" · ".join(x for x in (day, tests_s(d), doctor(d)) if x)))
        h += "<div id='found' class='sk'>%s</div>" % ("".join(got) or none(no))
        if len(hits) == 20:
            h += "<div class='sm3'>These are the newest 20. Write more of the name to see fewer.</div>"
    return page("At reception, not collected", head("At reception, not collected"), h)


# ------------------------------------------------------------------------------------------------------------ 6 . PS
PS_NAME = {"lab": "PSNK", "dth": "PSDTH"}


def _ps(c, u):
    h = owner_line(u) + tabs("ps", count(c, u)[0]) + h2("In hand")
    for place in J.PS_PLACES:
        p = J.ps_state(c, place)
        li, hand = p["last_issue"], p["in_hand"]
        spoilt = c.execute("SELECT COUNT(*) FROM lab_ps WHERE place=? AND kind='spoilt' AND at LIKE ?", (place, J.today() + "%")).fetchone()[0]
        chip = LK.chip("given not entered" if hand < 0 else "none given yet" if not li else "%d left%s" % (hand, " · give more" if p["issue_due"] else ""), "A" if p["issue_due"] else "G")
        last = " · last given %s, %d" % (J.dm(li[0]), li[1]) if li else ""
        line = "%d used and %d spoilt today%s" % (p["used_today"], spoilt, last)
        if place == "dth":
            line = "What DTH uses is not recorded yet: its staff have no button for it%s" % last
        if hand < 0:
            line += ". Write how many are in hand and the %d already used, together." % -hand
        give = "" if not p["issue_due"] else (
            "<div class='ln1'><label class='lbl3' for='q%s'>How many</label><input id='q%s' class='bi' inputmode='numeric' value='50' style='flex:none;width:84px'>%s</div>" % (
                place, place, LK.btn("Give PS", "jpost({a:'ps',k:'issue',place:'%s',qty:document.getElementById('q%s').value},this)" % (place, place), "go")))
        h += "<div class='cr'><div class='ln1'><b>%s</b>%s</div><div class='sm3'>%s</div>%s</div>" % (PS_NAME[place], chip, esc(line), give)
    rows = []
    for x in J.ps_used_today(c):
        d = J.item_of(c, x["sample_id"], x["bkey"]) if x["sample_id"] or x["bkey"] else None
        if d:
            rows.append(cp(d, stage(d, 1), ps_tag(True), small("%s · %s, %s" % (PS_NAME.get(x["place"], ""), W.display(x["who"]), LK.t12(x["at"]))), sub=tests_s(d)))
    h += h2("Used today · %d" % len(rows)) + ("<div class='sk'>%s</div>" % "".join(rows) if rows else "<div class='sm3'>None yet.</div>")
    sp = J.ps_spoilt_open(c)
    h += h2("Spoilt, to approve · %d" % len(sp), "am") + ("".join(
        "<div class='cr'><b style='font-size:14px'>1 %s · %s, %s</b><div class='sm3'>%s</div><div class='r2'>%s%s</div></div>" % (
            PS_NAME.get(x["place"], ""), esc(W.display(x["who"])), esc(LK.when(J.parse_t(x["at"]))), esc(x["note"] or "No reason written"),
            LK.btn("Not approved", "jpost({a:'ps',k:'reject',ref:%d},this)" % x["id"]), LK.btn("Approve", "jpost({a:'ps',k:'approve',ref:%d},this)" % x["id"], "gn"))
        for x in sp) or "<div class='sm3'>None.</div>")
    return page("PS", head("PS"), h)


# ------------------------------------------------------------------------------------------------------------ 1 . her home: the figures


# ------------------------------------------------------------------------------------------------------------ 7, 8 . cash, UPI and balances (S1444)
def mtabs(on, n_due, n_ok):
    return "<nav class='bt5'>%s</nav>" % "".join("<a%s href='%s'>%s</a>" % (" class='on'" if k == on else "", h, t) for k, h, t in (
        ("today", MONEY, "Today"), ("dues", DUES, "Balances %d" % n_due), ("ok", DUES + "#approve", "To approve %d" % n_ok), ("saran", SARAN, "Saran")))


def dues(c):
    """Every balance still to come: the ledger's open lines, and what a staff member holds of reception's own entries. One list."""
    L = J.ledger(c)
    rows = [{"key": r["bkey"], "row": r} for r in L["open"]]
    rows += [{"key": x["key"], "row": dict(x["row"], holder=x["staff"], where="staff")} for x in J.staff_dues(c, L) if x["key"].startswith("s:")]
    for x in rows:
        r = x["row"]
        try:
            x["age"] = max(0, (dt.date.fromisoformat(J.today()) - dt.date.fromisoformat(r["day"])).days)
        except (TypeError, ValueError):
            x["age"] = 0
    return L, rows


def nums(*xs):
    return "<div class='n3'>%s</div>" % "".join("<div><b%s>%s</b><span>%s</span></div>" % (" style='color:%s'" % c if c else "", esc(v), esc(w)) for v, w, c in xs)


def say_money(cash, upi):
    return " and ".join(x for x in (("%s cash" % J.inr(cash)) if cash else "", ("%s UPI" % J.inr(upi)) if upi else "") if x)


def mr(no, nm, cash, upi, bal, href=""):
    f = lambda v: J.inr(v).lstrip("₹") if v else "–"                       # noqa: E731
    who = "%s. %s" % (esc(no), esc(nm))
    return "<tr><th scope='row'>%s</th><td>%s</td><td>%s</td><td%s>%s</td></tr>" % (
        "<a href='%s'>%s</a>" % (esc(href), who) if href else who, f(cash), f(upi), " class='due'" if bal else "", f(bal))


def got_line(p):
    """One balance received: who, for which day, how, through whom, and what is left."""
    r, left = p["row"], 0
    left = r["due"] if r.get("state", "open") == "open" else 0
    chips = "".join(LK.chip("%s %s" % (w, J.inr(p[k])), "G") for k, w in (("cash", "Cash"), ("upi", "UPI")) if p[k])
    at = LK.t12(p.get("at"))
    by = "Received in Labmate" if p["who"] == "Labmate" else "Received by %s%s%s" % (
        W.display(p["who"]), ", %s" % at if at else "", ", entered later" if p.get("late") else "")
    frm = "" if p["from_who"] in ("Patient", "मरीज़", "") else "brought by %s" % p["from_who"]
    return ("<div class='cr'><div class='ln1'><b>%s</b>%s</div><div class='sm3'>%s</div><div class='sm3'>%s</div></div>" % (
        esc(nice(r["name"]) or "No name yet"), chips, esc(" · ".join(x for x in ("Lab No. %s" % r["lab_no"], J.dm(r["day"]), doctor_s(r.get("doctor"))) if x)),
        esc(" · ".join(x for x in (by, frm, "nothing left to pay" if left <= J.BAL_MIN else "%s still due" % J.inr(left)) if x))))


def doctor_s(x):
    return LK.doc(x) if x else ""


def _money(c, u):
    day, t = day_asked(), J.today()
    pays = J.payments_on(c, day)
    M = W.day_money(c, day, pays)                                          # the day statement's own sum, never a second
    got = pays + W._late_lines(c, day, pays)
    gc, gu = sum(p["cash"] for p in got), sum(p["upi"] for p in got)
    cash, upi = M["labmate"][0] + M["reception"][0] + gc, M["labmate"][1] + M["reception"][1] + gu
    _L, owe = dues(c)
    shown = [r for r in M["rows"] if not r["tag"] or r["cash"] or r["upi"] or r["bal"]]
    quiet = [r for r in M["rows"] if r not in shown]
    body = owner_line(u) + mtabs("today", len(owe), len(J.part_waits(c)))
    inc = say_money(gc, gu)
    body += "<div class='cr'>%s%s<a class='kbt go' href='%s%s'>See or print the day statement</a></div>" % (
        nums((J.inr(cash), "cash", ""), (J.inr(upi), "UPI", ""), (J.inr(cash + upi), "total", GRN)),
        "<div class='sm3'>Includes %s received for %s</div>" % (esc(inc), "an earlier bill" if len(got) == 1 and got[0]["row"]["day"] < day else
                                                                 "earlier bills" if all(p["row"]["day"] < day for p in got) else "balances") if inc else "",
        W.STMT, "" if day == t else "?d=" + day)
    if M["rows"]:
        tr = []
        for r in shown:
            b, s_ = r["b"], r["sample"]
            href = "%s?k=%s" % (PATIENT, r["bkey"]) if r["bkey"] else "%s?s=%s" % (PATIENT, s_["id"]) if s_ else ""
            nm = nice(b["name"]) if r["bkey"] else (b["name"] or "No name yet")
            tr.append(mr(J.norm_num(b["srlno"]), nm, r["cash"], r["upi"], r["bal"], href))
        su = lambda k: sum(r[k] for r in shown)                            # noqa: E731
        f = lambda v: J.inr(v).lstrip("₹") if v else "–"                   # noqa: E731
        body += h2("Patient by patient") + ("<table class='mt3'><thead><tr><th scope='col'>Lab No.</th><th scope='col'>Cash</th><th scope='col'>UPI</th><th scope='col'>Balance"
                                            "</th></tr></thead><tbody>%s</tbody><tfoot><tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr></tfoot></table>" % (
                                                "".join(tr), "Today’s samples" if day == t else "The day’s samples", f(su("cash")), f(su("upi")), f(su("bal"))))
        if quiet:
            body += "<div class='sm3'>%s: the hospital pays, nothing to collect here.</div>" % esc(W_many(len(quiet), "DTH patient", "DTH patients"))
    else:
        body += none("No samples yet today." if day == t else "No samples on this day.")
    if got:
        old = all(p["row"]["day"] < day for p in got)
        body += h2("%s received · %s" % ("Older balance" if old else "Balances", J.inr(gc + gu)), "gr") + "".join(got_line(p) for p in got)
    look = [r for r in M["rows"] if r["why"]]
    wait, agree = M["reception"][2], "Reception and Labmate agree"
    if look:
        body += h2("Reception and Labmate differ · %d" % len(look), "rd") + "".join(
            "<div class='cr'><div class='ln1'><b>%s. %s</b></div><div class='sm3'>%s</div></div>" % (
                esc(J.norm_num(r["b"]["srlno"])), esc(nice(r["b"]["name"])), esc(r["why"][:1].upper() + r["why"][1:])) for r in look)
    elif M["rows"]:
        n = len(M["rows"]) - wait
        body += "<div class='cr'><div class='ln1'><b>%s</b>%s</div></div>" % (agree, LK.chip("All %d match" % n if n > 1 else "It matches" if n else "Nothing to compare yet", "G" if n else "N"))
    if wait:
        body += "<div class='sm3'>%s not in Labmate yet: counted from reception’s entry.</div>" % esc(W_many(wait, "sample is", "samples are"))
    return page("Cash, UPI and balances", head("Cash and UPI", day_right(MONEY, day)), body + LK.foot())


def W_many(n, one, many):
    return "%d %s" % (n, one if n == 1 else many)


def where_report(c, r):
    """Where its report is, in three words."""
    if r.get("release"):
        x = r["release"]
        return "part payment approved" if x.get("reason") == "part payment approved" else "report given on %s’s word" % dict(J.BAL_DOCS).get(x["doc"], x["doc"])
    if r.get("where") == "centre":
        return r["holder"]
    if r.get("holder"):
        return "with %s" % r["holder"]
    g = r.get("given")
    if g:
        return "report given"
    d = J.item_of(c, None, r["bkey"]) if r.get("bkey") else None
    return "report at reception" if d and W._here(d) else "report not given"


def due_card(c, x, i):
    """One balance. 'Received' and 'Let go' open under it; nothing is saved by the first tap."""
    r, g = x["row"], "d%d" % i
    age, key = x["age"], esc(json.dumps(x["key"]))
    due = int(round(r["due"]))
    tone = "R" if age > 7 else "A" if age else "N"
    part = "" if not r.get("taken") else "%s of %s paid" % (J.inr(r["taken"]), J.inr(r["lab_bal"]))
    note, why = "", ""
    if r.get("waive"):
        w, why = r["waive"], "Old balance, not to take"
        note = "<div class='sm3' style='color:%s'>%s says: not to take (%s). Let go if you agree.</div>" % (AMB, esc(W.display(w["who"])), esc(J.dm((w["at"] or "")[:10])))
    names = ["Patient"] + [n for n in [r.get("holder")] if n and r.get("where") != "centre"]
    for _a, _z, en, _h, tk in J.FAMILIES:
        if en == r.get("centre"):
            names += [n for n in tk if n not in names and n != "मरीज़"]
    names += [n for n in J.OTHER_STAFF if n not in names and n != "मरीज़"]
    pick_ = names[1] if r.get("holder") and r.get("where") != "centre" else "Patient"
    can_let = not x["key"].startswith("s:")                                # reception's own entry has no Labmate bill to let go
    t = J.today()
    href = ("%s?k=%s" % (PATIENT, x["key"])) if can_let else "%s?s=%s" % (PATIENT, x["key"][2:])
    return ("<div class='cr du' data-a='%d' data-v='%d'><a class='ln1' href='%s'><b>%s</b><span class='amt'>%s</span></a><div class='sm3'>%s</div>%s"
            "<div class='ln1'>%s<span style='flex:1'></span>%s%s</div>"
            "<div class='opn' id='%sL' hidden><label class='lbl3' for='%sr'>Why let %s go?</label><div class='r2'><input class='bi' id='%sr' value='%s' placeholder='Reason'>"
            "<button type='button' class='kbt rd' style='flex:none' onclick=\"letgo(this,'%s',%s)\">Let go %s</button></div></div>"
            "<div class='opn' id='%sP' hidden><div class='f2'><label class='lbl3'>Cash ₹<input class='bi' id='%sc' inputmode='numeric' value='%d'></label>"
            "<label class='lbl3'>UPI ₹<input class='bi' id='%su' inputmode='numeric' placeholder='0'></label><label class='lbl3'>Received from<select class='bi' id='%sf'>%s</select></label>"
            "<label class='lbl3'>Date paid<input class='bi' type='date' id='%sd' value='%s' min='%s' max='%s'></label></div>"
            "<button type='button' class='kbt gn' style='width:100%%' onclick=\"got(this,'%s',%s,%d)\">Save</button></div></div>" % (
                age, due, esc(href), esc(nice(r["name"]) or "No name yet"), esc(J.inr(r["due"])),
                esc(" · ".join(y for y in ("Lab No. %s" % r["lab_no"], J.dm(r["day"]), doctor_s(r.get("doctor")), where_report(c, r), part) if y)), note,
                LK.chip("Today" if not age else W_many(age, "day", "days"), tone),
                "<button type='button' class='kbt' onclick=\"opn('%sL','%sP')\">Let go</button>" % (g, g) if can_let else "",
                "<button type='button' class='kbt go' onclick=\"opn('%sP','%sL')\">Received</button>" % (g, g),
                g, g, esc(J.inr(r["due"])), g, esc(why), g, key, esc(J.inr(r["due"])),
                g, g, due, g, g, "".join("<option%s>%s</option>" % (" selected" if n == pick_ else "", esc(n)) for n in names),
                g, t, esc(r["day"] or t), t, g, key, due))


def _dues(c, u):
    L, owe = dues(c)
    parts, t = J.part_waits(c), J.today()
    saran = [x for x in owe if x["row"].get("where") == "centre"]          # Saran Hospital pays by the month, on its own page
    rows = [x for x in owe if x not in saran]
    rows.sort(key=lambda x: (x["row"]["day"] or "", J.as_int(x["row"]["lab_no"]) or 0), reverse=True)
    tot = lambda xs: sum(x["row"]["due"] for x in xs)                      # noqa: E731
    late = [x for x in rows if x["age"] > 7]
    body = owner_line(u) + mtabs("dues", len(owe), len(parts))
    body += "<div class='cr'>%s%s</div>" % (nums((J.inr(tot(owe)), "due in all", RED), (str(len(owe)), "patient" if len(owe) == 1 else "patients", ""), (str(len(late)), "over 7 days", AMB)),
                                            "<div class='sm3'>%s of it is Saran Hospital’s (%s). It pays by the month.</div>" % (
                                                esc(J.inr(tot(saran))), esc(W_many(len(saran), "patient", "patients"))) if saran else "")
    if rows:
        body += ("<div class='fl3' role='group' aria-label='Order'>%s</div>" % "".join(
            "<button type='button' aria-pressed='%s' onclick=\"order(this,'%s')\">%s</button>" % ("true" if k == "n" else "false", k, w)
            for k, w in (("n", "Newest"), ("o", "Oldest"), ("l", "Largest")))) if len(rows) > 1 else ""
        body += "<div id='dul'>%s</div>" % "".join(due_card(c, x, i) for i, x in enumerate(rows))
        body += "<button type='button' class='kbt' id='dum' onclick='allof()'%s>Show the other %d</button>" % ("" if len(rows) > SHOW else " hidden", max(0, len(rows) - SHOW))
    else:
        body += none("No patient owes anything.")
    body += "<div id='approve' style='scroll-margin-top:60px'></div>" + h2("Part payment to approve · %d" % len(parts), "am" if parts else "gr")
    for x in parts:
        r, amt = x["row"], x["cash"] + x["upi"]
        how = say_money(x["cash"], x["upi"]) if x["cash"] and x["upi"] else "%s of %s, %s" % (J.inr(amt), J.inr(r["lab_bal"]), "UPI" if x["upi"] else "cash")
        body += ("<div class='cr'><div class='ln1'><b>%s</b>%s</div><div class='sm3'>%s</div><div class='sm3'>%s</div><div class='r2'>%s%s</div></div>" % (
            esc(nice(r["name"])), LK.chip("%s still due" % J.inr(r["due"]), "A"), esc(" · ".join(y for y in ("Lab No. %s" % r["lab_no"], J.dm(r["day"]), doctor_s(r.get("doctor"))) if y)),
            esc("Paid %s · taken by %s %s%s" % (how, W.display(x["who"]), "today" if x["paid_on"] == t else J.dm(x["paid_on"]),
                                                "" if x["from_who"] in ("Patient", "मरीज़", "") else " · brought by %s" % x["from_who"])),
            LK.btn("Not approved", "sure(this,'Sure? No',function(){act({a:'part_no',id:%d})})" % x["wait_id"]),
            LK.btn("Approve %s" % J.inr(amt), "act({a:'part_ok',id:%d},this)" % x["wait_id"], "gn")))
    body += "<div class='sm3'>%s</div>" % ("Approved: the report can go with the rest still due. The money already taken stays counted either way." if parts else "None waiting.")
    cl = L["closed"]
    if cl:
        lg = len([r for r in cl if r["state"] == "letgo"])
        body += "<div class='sm3'>Closed this week: %d paid%s.</div>" % (len(cl) - lg, ", %d let go" % lg if lg else "")
    if W.may_backlog(u) and J.backlog_open():
        body += "<a class='kbt' href='%s'>Balances from before %s: clear them once</a>" % (W.BACKLOG, J.dm(J.backlog_cut()))
    return page("Balances", head("Cash, UPI and balances"), body + LK.foot())


def _saran(c, u):
    """Saran Hospital's month account, as it stands on today's page (lab_centre's own figures and pages)."""
    import lab_centre as CE                                                # noqa: PLC0415
    _L, owe = dues(c)
    body = owner_line(u) + mtabs("saran", len(owe), len(J.part_waits(c)))
    acc, now_ = CE.account(c), J.today()[:7]
    cur = next((r for r in acc if r["month"] == now_), None) or {"n": 0, "due": 0}
    body += ("<div class='cr'><div class='ln1'><b>%s</b><span class='sm3'>%s</span></div>%s<div class='r2'><a class='kbt' href='%s'>Statement</a>"
             "<a class='kbt go' href='%s'>Cash received</a></div></div>" % (
                 esc(CE.SARAN), esc(CE.SARAN_DOC), nums((J.inr(cur["due"]), "%s so far" % CE._mname(now_).split()[0], ""), (str(cur["n"]), "bill" if cur["n"] == 1 else "bills", "")),
                 CE.PAGE, CE.PAY_PAGE))
    old = [r for r in acc if r["month"] < now_][::-1]
    if old:
        body += h2("Earlier months") + "".join(
            "<div class='cr'><div class='ln1'><b>%s</b>%s</div><div class='sm3'>Statement %s%s · received %s</div></div>" % (
                esc(CE._mname(r["month"])), LK.chip("Paid" if r["settled"] else "%s left" % J.inr(r["left"]), "G" if r["settled"] else "A"), esc(J.inr(r["total"])),
                esc(" (%s carried in)" % J.inr(r["carry_in"]) if r["carry_in"] else ""), esc(J.inr(r["paid"]))) for r in old)
    return page("Saran Hospital", head("Cash, UPI and balances"), body + LK.foot())


def _changes():
    import lab_activity as A                                               # noqa: PLC0415
    a = J.con()
    try:
        return len(A.today_open(a)) + len(A.waiting(a))
    finally:
        a.close()


def _dth_open():
    cc = LS.con_rw()
    try:
        it = LS.items(cc)
        return {"fill": sum(len(it.get(k, [])) for k in ("receipt", "ipd", "uhid", "register", "company")), "discharge": len(it.get("open7", []))}
    finally:
        cc.close()


def home_figures(c, u):
    """The lab's part of her home. Today's counts and the earlier days' apart (D1512); the money is the day statement's."""
    t = J.today()
    n, _pend, _rec, its, y = count(c, u)
    to_print = len([d for d in its if stage(d, 1) == "read"])
    pays = J.payments_on(c, t)
    M = W.day_money(c, t, pays)
    bals = pays + W._late_lines(c, t, pays)
    L = J.ledger(c)
    held = sum(x["row"]["due"] for x in J.staff_dues(c, L) if x["key"].startswith("s:"))
    o = {"ok": True, "kit": KIT, "live": live(), "asof": LK.t12(J.now()), "samples": len(its), "printed": len(its) - to_print, "to_print": to_print,
         "pending": n["pending"], "reception": n["reception"], "you": n["you"], "write": len(y["docs"]), "off": len(y["off"]), "homes": len(y["homes"]), "other": len(y["rest"]) + len(y["diff"]),
         "crit": ["%s %s · %s" % (crit_test(x), x["value"], nice(x["name"])) for x in y["crit"]],
         "cash": round(M["labmate"][0] + M["reception"][0] + sum(p["cash"] for p in bals), 2),
         "upi": round(M["labmate"][1] + M["reception"][1] + sum(p["upi"] for p in bals), 2),
         "due_today": round(sum(r["bal"] for r in M["rows"]), 2), "due_all": round(L["total"] + held, 2)}
    for k, fn in (("sugar", W.sugar_counts), ("changes", _changes), ("dth", _dth_open)):
        try:
            o[k] = fn()
        except Exception:                                                  # noqa: BLE001 -- that line says it could not be read
            o[k] = None
    return o


def api_home():
    u = LS.user()
    if not may(u):
        return jsonify(ok=False), 403
    c = None
    try:
        c = J.con()
        LB._ensure(c)
        r = jsonify(home_figures(c, u))
    except Exception as ex:                                                # noqa: BLE001
        return jsonify(ok=False, error=type(ex).__name__), 503
    finally:
        if c is not None:
            c.close()
    r.headers["Cache-Control"] = "no-store"
    return r


def api():
    """The owner's switch."""
    j = request.get_json(silent=True)
    if not isinstance(j, dict) or j.get("a") not in ("on", "off"):
        return jsonify(ok=False, error="unknown"), 400
    if not LS.is_owner(LS.user()):
        return jsonify(ok=False, error="Only Dr Manoj can do this."), 403
    if j["a"] == "on":
        os.makedirs(os.path.dirname(ON_FILE), exist_ok=True)
        with open(ON_FILE, "w", encoding="utf-8") as fh:
            fh.write("%s %s\n" % (J.stamp(), LS.user()))
    elif live():
        os.remove(ON_FILE)
    return jsonify(ok=True, live=live())


# ------------------------------------------------------------------------------------------------------------ 1 . her home: the page
def home_page(login, foot, version):
    """Her whole home. The parent's bhawna_home serves it at /finance/mine and keeps /finance/mine/api (attendance, petty book, Sanjeevni)."""
    return (HOME.replace("__OWN__", owner_line(login).replace("class='kbt", "class='kb2")).replace("__FOOT__", foot).replace("__API__", API_HOME)
            .replace("__VERSION__", version))


HOME = r"""<!doctype html><html lang=en><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name=apple-mobile-web-app-capable content=yes><title>Dr Bhawna</title><style>
*{box-sizing:border-box}body{margin:0;background:#E3EBE8;font-family:system-ui,-apple-system,'Segoe UI',Roboto,sans-serif;color:#101C19;-webkit-text-size-adjust:100%}
main{max-width:480px;margin:0 auto;padding:0 12px calc(20px + env(safe-area-inset-bottom));display:flex;flex-direction:column;gap:10px}a{text-decoration:none;color:inherit}
.hd{max-width:480px;margin:0 auto;display:flex;justify-content:space-between;align-items:baseline;padding:12px 14px 10px}.hd h1{margin:0;font-size:19px;font-weight:800}
.hd span,.sm{font-size:13px;font-weight:600;color:#2C3A36;line-height:1.4}.cd{background:#fff;border:1px solid #A9BAB3;border-radius:12px;padding:6px 12px 12px;display:flex;flex-direction:column;gap:6px}
.mt{display:flex;align-items:center;gap:8px;min-height:40px;font-size:16px;font-weight:800;color:#0B5F5F}.mt span:first-child{flex:1}.ns{display:flex;gap:8px}.ns>div{flex:1}
.ns b{display:block;font-size:22px;font-weight:800;line-height:1.15}.ns span{font-size:13px;font-weight:600;color:#2C3A36}.go{border-radius:8px;min-height:44px;padding:0 10px;display:flex;
align-items:center;gap:6px;font-size:14px;font-weight:800}.go span{flex:1}.cr{background:#9E2318;color:#fff;border-radius:12px;padding:8px 12px;display:flex;justify-content:space-between;
align-items:center;gap:8px;min-height:44px;font-size:15px;font-weight:800}.bs{display:flex;gap:8px}.bt,.kb2{flex:1;background:#fff;border:1px solid #7F918B;border-radius:8px;min-height:44px;padding:0 12px;
font:inherit;font-size:14px;font-weight:700;display:flex;align-items:center;justify-content:center;color:#101C19;cursor:pointer}.kb2{flex:none}.kb2.go{background:#0B5F5F;color:#fff;border-color:#0B5F5F}
details{background:#fff;border:1px solid #A9BAB3;border-radius:12px}summary,.rw{list-style:none;cursor:pointer;display:flex;align-items:center;gap:8px;min-height:44px;padding:0 12px;font-size:15px;
font-weight:800;color:#0B5F5F}.rw{background:#fff;border:1px solid #A9BAB3;border-radius:12px}summary::-webkit-details-marker{display:none}summary span:first-child,.rw span:first-child{flex:1}
summary em,.rw em{font-style:normal;font-size:13px;font-weight:600;color:#2C3A36}details[open]>summary svg{transform:rotate(90deg)}.in{padding:2px 12px 10px;display:flex;flex-direction:column;gap:6px}
.p{display:flex;justify-content:space-between;font-size:14px;font-weight:700}.chip{background:#FFE2A6;color:#6B4200;border-radius:8px;padding:2px 8px;font-size:13px;font-weight:700;font-style:normal}
#crit,#lab{display:flex;flex-direction:column;gap:10px}
.own{background:#FFF4D6;border:1px solid #CFA24A;color:#6B4200;border-radius:10px;padding:8px 10px;font-size:13px;font-weight:700;display:flex;gap:8px;align-items:center}.own span{flex:1}
iframe{border:0;width:100%;height:170px;display:block;border-radius:8px}[hidden]{display:none!important}</style></head><body>
<div class=hd><h1>Dr Bhawna</h1><span id=clock></span></div><main>__OWN__
<div id=crit hidden></div><div id=off class=sm role=status>Reading the lab’s figures…</div>
<div id=lab hidden>
<div class=cd><a class=mt href="/finance/lab/b"><span>Samples and reports</span>__C__</a><div class=ns><div><b id=n1></b><span id=n1t>samples today</span></div><div><b id=n2 style="color:#1B5E38"></b><span>printed</span></div>
<div><b id=n3 style="color:#6B4200"></b><span>still to print</span></div></div>
<a class=go id=g1 href="/finance/lab/b/pending" style="background:#FFEBC0;color:#6B4200"><span></span>__C__</a><a class=go id=g2 href="/finance/lab/b/reception" style="background:#E5D9F5;color:#4A2E7A"><span></span>__C__</a>
<a class=go id=g3 href="/finance/lab/b/you" style="background:#DCE5E1"><span></span>__C__</a></div>
<div class=cd><a class=mt href="/finance/lab/b/money"><span>Cash, UPI and balances</span>__C__</a><div class=ns><div><b id=m1></b><span>cash today</span></div><div><b id=m2></b><span>UPI today</span></div>
<div><b id=m3 style="color:#9E2318"></b><span>due from today</span></div></div><div class=bs><a class=bt href="/finance/lab/statement">Day statement</a><a class=bt id=m4 href="/finance/lab/b/balances"></a></div></div>
<div class=cd style="gap:2px;padding-bottom:10px"><a class=mt href="/finance/lab/b/changes"><span>Bill changes in Labmate</span><i class=chip id=l0 hidden></i>__C__</a><div class=sm id=l1></div></div>
<div class=cd style="gap:2px;padding-bottom:10px"><a class=mt href="/finance/lab/b/prices"><span>Test prices and booking</span>__C__</a><div class=sm>Find a test or package, estimate, booking, slips</div></div>
<div class=cd style="gap:2px;padding-bottom:10px"><a class=mt href="/finance/lab/b/dth"><span>DTH entries and discharge</span>__C__</a><div class=sm id=d1></div></div>
</div>
<details id=att><summary><span>Attendance</span><em id=attn></em>__C__</summary><div class=in id=attg><span class=sm>Reading…</span></div></details>
<details id=snj><summary><span>Sanjeevni cash</span><em id=snjn></em>__C__</summary><div style="padding:0 4px 4px"><iframe id=cashf title="Sanjeevni cash"></iframe><a id=snjold href="/finance/darpan/kal" hidden class=sm style="display:block;padding:8px">Open Kal ka hisaab</a></div></details>
<a class=rw href="/finance/petty"><span>Bhati petty book</span><em id=pamt></em>__C__</a><a class=rw href="/scanapp"><span>Scan a paper</span>__C__</a><div class=sm id=sug></div>
__FOOT__</main><script>/* __VERSION__ */(function(){
function $(i){return document.getElementById(i)}function rs(v){return '₹'+Math.round(v||0).toLocaleString('en-IN')}function el(t,c,x){var e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e}
var MN=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];function h12(h,m){h=+h;return (h%12||12)+':'+m+(h>=12?' pm':' am')}
function tick(){var d=new Date();$('clock').textContent=['Sun','Mon','Tue','Wed','Thu','Fri','Sat'][d.getDay()]+' '+d.getDate()+' '+MN[d.getMonth()]+' · '+h12(d.getHours(),('0'+d.getMinutes()).slice(-2))}
function say(n,one,many){return n+' '+(n===1?one:many)}function go(id,n,t){var a=$(id);a.hidden=!n;a.firstElementChild.textContent=t}
window.jpost=function(b,e,cb,to){fetch(to,{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)}).then(function(r){return r.json()}).then(function(j){if(j.ok)location.reload();else alert('Not saved. '+(j.error||''))}).catch(function(){alert('Not saved: no connection.')})};
window.sure=function(e,w,f){if(e.dataset.k){f();return}e.dataset.k='1';var t=e.textContent;e.textContent=w;setTimeout(function(){delete e.dataset.k;e.textContent=t},6000)};
function fresh(v){if(!v||v==='__VERSION__')return;try{if(sessionStorage.getItem('s1379v')===v)return;sessionStorage.setItem('s1379v',v)}catch(e){return}location.reload()}
function lab(){fetch('__API__',{credentials:'same-origin',cache:'no-store'}).then(function(r){return r.ok?r.json():null}).then(function(j){
 if(!j||!j.ok){$('off').hidden=false;$('off').textContent='The lab’s figures could not be read just now. Trying again every minute.';return}
 $('off').hidden=true;$('lab').hidden=false;$('n1').textContent=j.samples;$('n1t').textContent=j.samples===1?'sample today':'samples today';$('n2').textContent=j.printed;$('n3').textContent=j.to_print;
 go('g1',j.pending,j.pending+' pending from earlier days');go('g2',j.reception,say(j.reception,'older report','older reports')+' at reception');
 var y=[];if(j.homes)y.push(say(j.homes,'home collection','home collections')+' to confirm');if(j.write)y.push(say(j.write,'report','reports')+' for you to write');if(j.off)y.push(say(j.off,'off-time result','off-time results')+' to check');if(j.other)y.push(say(j.other,'other alert','other alerts'));go('g3',y.length,y.join(' · '));
 var c=$('crit');c.textContent='';c.hidden=!j.crit.length;j.crit.forEach(function(x){var a=el('a','cr');a.href='/finance/lab/b/you';a.appendChild(el('span',null,'Critical: '+x));a.appendChild(el('span',null,'Open'));c.appendChild(a)});
 $('m1').textContent=rs(j.cash);$('m2').textContent=rs(j.upi);$('m3').textContent=rs(j.due_today);$('m4').textContent='All dues '+rs(j.due_all);
 var n=j.changes;$('l0').hidden=!n;$('l0').textContent=n||'';$('l1').textContent=n==null?'Could not be read just now':n?say(n,'change','changes')+' not yet looked at':'Nothing new to look at';
 var d=j.dth;$('d1').textContent=!d?'Could not be read just now':d.fill+d.discharge?say(d.fill,'entry','entries')+' incomplete · '+say(d.discharge,'discharge','discharges')+' to mark. Sukhveer and Ranjit fill these.':'All entries are complete.';
 var s=j.sugar,f=function(x){return (x.lab||0)+(x.dth||0)+' (Lab '+(x.lab||0)+', DTH '+(x.dth||0)+')'};$('sug').textContent=s?'Sugar tests · today '+f(s.today)+' · yesterday '+f(s.yesterday):'';
}).catch(function(){$('off').hidden=false;$('off').textContent='No connection. Trying again every minute.'})}
function mine(){fetch('/finance/mine/api',{credentials:'same-origin',cache:'no-store'}).then(function(r){return r.ok?r.json():null}).then(function(j){if(!j||!j.ok)return;fresh(j.version);var a=j.att||{},g=$('attg');g.textContent='';
 if(a.ok){var l=a.present.filter(function(p){return p.late}).length;$('attn').textContent=a.n_in+' in'+(l?', '+l+' late':'');a.present.forEach(function(p){var d=el('div','p'),t=p.at.split(':');d.appendChild(el('span',null,p.name));var b=el('span',null,h12(t[0],t[1])+(p.late?', late':''));if(p.late)b.style.color='#6B4200';d.appendChild(b);g.appendChild(d)});
  if(!a.present.length)g.appendChild(el('div','sm','Nobody has punched in yet.'));if(a.absent&&a.absent.length)g.appendChild(el('div','sm','Not in yet: '+a.absent.join(', ')))}else{$('attn').textContent='';g.appendChild(el('div','sm','Today’s punches could not be read just now.'))}
 var p=j.petty||{};$('pamt').textContent=p.ok?'₹'+Math.round((p.hand_p||0)/100).toLocaleString('en-IN'):'';var s=j.sanj||{};$('snjn').textContent=s.ok?(s.n?say(s.n,'day','days')+' to count':'nothing to count'):'';
}).catch(function(){})}
(function(){var d=$('snj'),f=$('cashf'),o=$('snjold');d.addEventListener('toggle',function(){if(d.open&&!f.getAttribute('src'))f.src='/finance/darpan/kal/card'});
 window.addEventListener('message',function(e){if(e.origin!==location.origin||e.source!==f.contentWindow)return;var x=e.data||{};if(x.kind==='s1328_height'){var h=Math.round(+x.h||0);if(h>20)f.style.height=Math.min(h+4,1400)+'px'}});
 f.addEventListener('load',function(){if(!f.getAttribute('src'))return;var ok=false;try{ok=/sanjeevni cash/i.test((f.contentDocument&&f.contentDocument.title)||'')}catch(x){}if(!ok){f.hidden=true;o.hidden=false}})})();
tick();mine();lab();setInterval(function(){tick();mine();lab()},60000)})();</script><script src="/portal/push/lab.js" defer></script></body></html>"""
HOME = HOME.replace("__C__", "<svg aria-hidden=true width=18 height=18 viewBox='0 0 24 24' fill=none stroke=currentColor stroke-width=2.4 stroke-linecap=round "
                             "stroke-linejoin=round style='flex:none'><path d='M9 5l7 7-7 7'/></svg>")

samples_page, patient_page, you_page, pending_page, reception_page, ps_page, money_page, dues_page, saran_page = (
    _open(f) for f in (_samples, _patient, _you, _pending, _reception, _ps, _money, _dues, _saran))


def attach(bp, fin_db_getter=None):
    """Called by lab_door.py at import time, after lab_bhawna and lab_alerts."""
    if LS._fin_db is None and fin_db_getter is not None:
        LS._fin_db = fin_db_getter
    bp.add_url_rule(BASE, "s1443_samples", samples_page)
    bp.add_url_rule(PATIENT, "s1443_patient", patient_page)
    bp.add_url_rule(YOU, "s1443_you", you_page)
    bp.add_url_rule(PENDING, "s1443_pending", pending_page)
    bp.add_url_rule(RECEPTION, "s1443_reception", reception_page, methods=["GET", "POST"])
    bp.add_url_rule(PS, "s1443_ps", ps_page)
    bp.add_url_rule(MONEY, "s1444_money", money_page)
    bp.add_url_rule(DUES, "s1444_dues", dues_page)
    bp.add_url_rule(SARAN, "s1444_saran", saran_page)
    bp.add_url_rule(API_HOME, "s1443_home", api_home)
    bp.add_url_rule(API, "s1443_api", api, methods=["POST"])
    return bp

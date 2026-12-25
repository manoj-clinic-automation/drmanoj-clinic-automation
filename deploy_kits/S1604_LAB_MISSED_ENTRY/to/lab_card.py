#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_card.py -- S1483_LAB_PATIENT_CARD (NK Pathology, session 740, 19-Dec-2026). One patient's card for Dr Bhawna and him, as drawn, FINAL 05:45 19-Dec (D1546 - D1551,
https://claude.ai/artifact/DF2g743RQdU3KdjCo3ktHn, boards 1 to 7). Drawn by lab_bhawna_pages at /finance/lab/b/patient; the day list counts with progress().

  one box on top     where the report is . PS Yes or PS No . the money line (amount . Discount . Paid . Balance) . cash or UPI, when, who took it
  out of range       one line each with its range . in range: two to a line . words and reports on paper: plain tinted lines, never "read them yourself"
  still to come      only while the report is not printed, and only booked TESTS; after the print, only a test that goes out
  folds              Ask the lab to correct this report . Wrong test booked? . What happened

WHICH LINES ARE ASKED (F-2325): Labmate writes headings, profile names and lines this lab never fills into every bill. Nothing is read from a name: a line counts as asked when, on the
printed reports of the last 90 days, that code was filled at least half of the time (5 reports or more); a code seen less often counts when it has a unit or a range.
WORDS (F-2327): Nil, Negative, Absent, NA, Clear and the like are normal; against such a range +, Trace, Present, Positive, a count or a crystal is out of range. A count given as a span
is judged by its upper number. A differential count that is not complete is neither shown nor judged (F-2326). Blood group and Rh are never judged. Labmate is never written."""
import json
import re
import time

import lab_bhawna as LB
import lab_bhawna_pages as B
import lab_critical as CR
import lab_journey as J
import lab_journey_web as W
import lab_look as LK
import lab_one_exam as X

KIT = "S1483_LAB_PATIENT_CARD"
esc, inr = LK.esc, J.inr
INK, SUB, RED, AMB, BLU, GRN = B.INK, B.SUB, B.RED, B.AMB, B.BLU, B.GRN

# ------------------------------------------------------------------------------------------------------------ a value against its range
NEG = set("NIL NEGATIVE ABSENT NA NONE NOTSEEN NOTDETECTED NONREACTIVE CLEAR TRANSPARENT TRANSPERANT NORMAL NOGROWTH NKNEGATIVE NKNONREACTIVE".split())
POS = re.compile(r"\+|TRACE|PRESENT|POSITIVE|REACTIVE|SEEN|DETECTED|NOT CLEAR|HAZY|TURBID|CLOUDY", re.I)
MANY = re.compile(r"^\W*(FULL\s*FIELD|IN\s*CLUMPS?|PLENTY|NUMEROUS|LOADED|PACKED|MANY|TNTC|UNCOUNTABLE)", re.I)
COUNT = re.compile(r"^(\d+)\s*(?:-|–|TO)\s*(\d+)\s*(?:/?\s*H\.?\s*P\.?\s*F\.?)?$", re.I)
PAPER = re.compile(r"^\s*(PATIENT REPORT|COMMENT\s*\d*)\s*$", re.I)
GROUP = ("G01S01T20", "G01S01T21", "G00S01T27")                            # blood group and Rh
DLC = "G01S05"
ASKS = ("G08", "G12")                                                      # serology, smears for AFB: a bare Positive is out of range though no range is printed


def words(s):
    """The letters alone: '(Non-Reactive)' -> NONREACTIVE; '' of a number."""
    return re.sub(r"[^A-Z]", "", ("%s" % (s or "")).upper())


def neg(s):
    return words(s) in NEG and not re.search(r"\+|\d", "%s" % s)


def judge(value, a, b, code=""):
    """'low' . 'high' . 'out' (words) . 'in' . None = it cannot be judged: a plain line."""
    if code in GROUP:
        return None
    v = ("%s" % (value or "")).strip()
    x, sign = B._n(v)
    none = neg(a) or neg(b)
    if x is None:
        m = COUNT.match(v)
        low, high = B.limits(a, b)
        if m or MANY.match(v):
            if none:
                return "high" if not m or float(m.group(2)) > 0 else "in"
            return None if high is None else "high" if not m or float(m.group(2)) > high else "in"
        if neg(v):
            return "in" if none or not J.rng(a, b) else None
        w = words(v)
        if w and w in (words(a), words(b)):
            return "in"
        if none and (POS.search(v) or code.startswith("G03S03")):          # under the microscope whatever is named was seen
            return "out"
        if not J.rng(a, b) and code.startswith(ASKS) and POS.search(v):
            return "out"
        return None
    if none:
        return "high" if x > 0 else "in"
    low, high = B.limits(a, b)
    if low is None and high is None:
        return None
    if low is not None and (x < low or (sign == "<" and x <= low)):
        return "low"
    if high is not None and (x > high or (sign == ">" and x >= high)):
        return "high"
    if (sign == "<" and low is not None) or (sign == ">" and high is not None):
        return None                                                        # '<9' against 5 to 10 says nothing
    return "in"


# ------------------------------------------------------------------------------------------------------------ which lines are asked
_ASK = {"t": 0.0, "r": {}}


def rates(c):
    """{code: (times on a printed report, times filled there)} of the last 90 days, read again once an hour."""
    if time.time() - _ASK["t"] > 3600 or not _ASK["r"]:
        r = {}
        if J.has(c, "lm_report"):
            import datetime as dt                                          # noqa: PLC0415
            since = (dt.date.fromisoformat(J.today()) - dt.timedelta(days=90)).isoformat()
            r = dict((k, (n, f or 0)) for k, n, f in c.execute(
                "SELECT r.code, COUNT(*), SUM(CASE WHEN TRIM(IFNULL(r.value,''))<>'' THEN 1 ELSE 0 END) FROM lm_report p JOIN lm_results r ON r.source=p.source AND r.refno=p.refno"
                " WHERE p.source=? AND p.first_print>=? GROUP BY r.code", (J.MACHINE, since)))
        _ASK.update(t=time.time(), r=r)
    return _ASK["r"]


def asked(c, code, unit, a, b):
    n, f = rates(c).get(code, (0, 0))
    return f * 2 >= n if n >= 5 else len(code) > 6 and not code.startswith("G00") and bool((unit or "").strip() or J.rng(a, b))


def skip(code):
    """Labmate's comment lines and the lipid profile's 'INTERPRETATION': no reading."""
    return code.startswith("G99") or code == "G02S02T14" or code in J.FEE


def lines(c, d):
    """[{code, name, v, unit, a, b, login, ask}] of one bill, Labmate's own order."""
    b = d["bill"]
    out = []
    bk = dict(c.execute("SELECT rid, booked FROM lm_results WHERE source=? AND refno=?", (b["source"], b["refno"])).fetchall()) if b and J.has(c, "lm_results") else {}
    for _rid, code, nm, val, unit, a, z, _rep, login in (LB.results(c, b["source"], b["refno"]) if b else []):
        if not skip(code):
            out.append({"code": code, "name": nm, "val": val, "v": ("%s" % ("" if val is None else val)).strip(), "unit": unit, "a": a, "b": z, "login": login, "booked": bk.get(_rid) or "", "ask": asked(c, code, unit, a, z)})
    return out


def mine(ls, t, tests):
    """The lines of one booked test. A package whose members Labmate's masters do not name: the lines booked under it, else those of no other test."""
    out = [x for x in ls if under(x["code"], t)]
    if t.startswith("G00") and not J._TM["members"].get(t):
        out = [x for x in ls if x["booked"] == t] or [x for x in ls if not any(under(x["code"], o[0]) for o in tests if o[0] != t)]
    return out


def under(code, t):
    """This line belongs to that booked test: its own code, a part of it, or a member of the package."""
    if code == t or (len(t) < 9 and code.startswith(t)):
        return True
    return t.startswith("G00") and any(m and (code == m or (len(m) < 9 and code.startswith(m))) for m in J._TM["members"].get(t) or [])


def waits(c, d, ls=None):
    """[(test's code, its name, [what of it is not in yet])] of the booked tests that are not complete. After the print: only what goes out or is written by her."""
    ls = lines(c, d) if ls is None else ls
    if d["printed"] or d["back"] or d["made"]:
        return [] if d["over"] and not d["part"] else [(k, n, []) for k, n in J.still_to_come(c, d)[0]]
    if d["over"]:
        return []
    out = []
    for t in d["tests"]:
        its = mine(ls, t[0], d["tests"])
        want = [x for x in its if x["ask"]]
        left = [x for x in want if not x["v"]]
        if want and not left:
            continue
        if not want and any(x["v"] for x in its):
            continue
        names = []
        for x in left:
            n = "DLC" if x["code"].startswith(DLC) else full(x)
            names += [n] if n not in names else []
        out.append((t[0], B.card(t), names if any(x["v"] for x in want) and len(names) <= 3 else []))
    return out


def progress(c, d):
    """(a value is in, tests complete, tests booked): the day list's '2 of 9'."""
    ls, n = lines(c, d), len(d["tests"])
    return any(x["v"] for x in ls), n - min(n, len(waits(c, d, ls))), n


# ------------------------------------------------------------------------------------------------------------ the names and the figures as the card says them
LONG = {"Neut": "Neutrophils", "Lym": "Lymphocytes", "Eos": "Eosinophils", "Mono": "Monocytes", "Baso": "Basophils", "Plt": "Platelets", "Cr": "Creatinine", "UA": "Uric acid",
        "iCa": "Ionic calcium", "Ionic Ca": "Ionic calcium", "Vit D": "Vitamin D", "Vit B12": "Vitamin B12", "Epith. cells": "Epithelial cells"}


def full(x):
    n = B.reading(x["code"], x["name"])
    n = LONG.get(n, n)
    if x["code"].startswith("G03") and not re.search(r"(?i)urin|pregnan|UPT|ACR|albumin$", n):
        n += ", urine"
    if x["code"][:3] in ("G03", "G04"):                                    # 'Pus Cells' -> Pus cells
        n = re.sub(r"(?<=[a-z.] )([A-Z])(?=[a-z])", lambda m: m.group(1).lower(), n)
    return n


def fig(v):
    """'13400' -> 13,400; NON REACTIVE -> Non reactive; "A" -> A."""
    v = re.sub(r'^"(.*)"$', r"\1", v)
    if re.fullmatch(r"\d{4,9}", v):
        return inr(v)[1:]
    m = re.fullmatch(r"\((\++)\)|\[(\++)\]", v)
    if m:
        return m.group(1) or m.group(2)
    return v[:1] + v[1:].lower() if len(v) > 3 and re.fullmatch(r"[A-Z][A-Z \-]+", v) else v


def span(a, b):
    """The range as the card prints it."""
    r = J.rng(a, b if ("%s" % (a or "")).strip() != ("%s" % (b or "")).strip() else "")
    m = re.fullmatch(r"(\d{4,9})–(\d{4,9})", r)
    r = "%s–%s" % (inr(m.group(1))[1:], inr(m.group(2))[1:]) if m else r
    if re.fullmatch(r"\d+\s*-\s*\d+", r):
        r = r.replace(" ", "").replace("-", "–")
    ws = r.split("–")
    return ws[0] if len(ws) == 2 and ws[0] == ws[1] else fig(r) if not re.search(r"\d", r) else r


def typed(c, d, x, n, R):
    """S1487: the values the lab typed in the report's letter, put where they belong; False = the paper has it."""
    try:
        import lab_typed as T                                              # noqa: PLC0415
        b = d["bill"]
        sex = (c.execute("SELECT sex FROM bills WHERE source=? AND refno=?", (b["source"], b["refno"])).fetchone() or [""])[0]
        got = T.values(c, b["source"], b["refno"], x["code"], sex)
        put = []
        for y in got:
            w, nm = T.way(y, x["code"]), y["name"] or n
            if w is None:
                put.append(("nc", (nm, fig(y["v"]) + (" sec" if nm.startswith("PT") else ""))))
            else:
                put.append(("in" if w == "in" else "out", (nm, fig(y["v"]), T.span(y), w if w in ("low", "high") else "", False)))
    except Exception:                                                      # noqa: BLE001 -- the paper has it
        return False
    for k, v in put:
        R[k].append(v)
    return bool(put)


def readings(c, d):
    """{"out", "in": [(name, value, range, 'low'|'high'|'', critical?)], "nc": [(name, words)], "paper": [names], "n": lines asked, "got": values in, "who"}."""
    R = {"out": [], "in": [], "nc": [], "paper": [], "n": 0, "got": 0, "who": ""}
    ls = lines(c, d)
    logins = [x["login"] for x in ls if x["v"] and x["login"]]
    R["who"] = max(set(logins), key=logins.count) if logins else ""
    dlc = [x for x in ls if x["code"].startswith(DLC) and len(x["code"]) > 6]
    short = [x for x in dlc if x["ask"] and not x["v"]]
    grp = {}
    for x in ls:
        R["n"] += 1 if x["ask"] or x["v"] else 0
        if not x["v"]:
            continue
        R["got"] += 1
        n = full(x)
        if x in dlc and short:                                             # F-2326: a share of a count that is not finished says nothing
            continue
        if PAPER.match(x["v"]):
            if not typed(c, d, x, n, R):
                R["paper"].append(n)
            continue
        if x["code"] in GROUP:
            grp[x["code"]] = fig(x["v"])
            continue
        cr = CR.is_critical(x["name"], x["unit"], x["val"], x["a"], x["b"])
        j = judge(x["v"], x["a"], x["b"], x["code"])
        if cr and j not in ("low", "high"):
            j = "high" if cr == "high" else "low"
        way = "" if CR.fluid(x["code"]) else (j if j in ("low", "high") else "")
        if j is None:
            R["nc"].append((n, fig(x["v"])))
        else:
            R["in" if j == "in" else "out"].append((n, fig(x["v"]), span(x["a"], x["b"]), way, bool(cr)))
    if grp:
        ab, rh = grp.get("G01S01T20") or grp.get("G00S01T27") or "", grp.get("G01S01T21") or ""
        R["nc"].append(("Blood group" if ab else "Rh", " ".join(y for y in (ab, rh.lower() if ab else rh) if y)))
    if short and any(x["v"] for x in dlc) and d.get("printed"):
        R["nc"].append(("DLC", "Not complete in Labmate"))
    return R


# ------------------------------------------------------------------------------------------------------------ the money
def bill_row(c, d):
    b = d["bill"]
    if not b:
        return {}
    k = ("p_charge", "disc", "net", "age", "sex", "company")
    r = c.execute("SELECT %s FROM bills WHERE source=? AND refno=?" % ", ".join(k), (b["source"], b["refno"])).fetchone()
    return dict(zip(k, r)) if r else {}


def paid_rows(c, d):
    """[(cash, upi, when, who, the day's words when it was paid on another day than entered)] every payment kept in OUR system: reception's entry, the balance taken at the hand-over, the
    balances taken later (one taken out is not there), what a staff member brought for this patient."""
    s, out = d["sample"], []
    if s and s["kind"] == "lab":
        if (s["cash"] or 0) + (s["upi"] or 0) > 0.5:
            out.append((float(s["cash"] or 0), float(s["upi"] or 0), J.parse_t(s["at"]), s["who"], ""))
        e = d["over"]
        how = J._val(e).get("bal") if e else None
        if how in ("cash", "upi") and (s["balance"] or 0) > 0.5:
            x = float(s["balance"])
            out.append((x if how == "cash" else 0.0, x if how == "upi" else 0.0, J.parse_t(e["at"]), e["who"], ""))
    for cash, upi, at, who, pd in (c.execute("SELECT cash, upi, at, who, paid_on FROM lab_bal WHERE bkey=? AND kind='taken' ORDER BY id", (d["bkey"],)).fetchall() if d["bkey"] else []):
        out.append((cash or 0, upi or 0, J.parse_t(at), who, J.dm(pd) if pd and pd != (at or "")[:10] else ""))
    for amt, upi, at, who, pd in (c.execute("SELECT amount, upi, at, who, paid_on FROM staff_balance WHERE kind='paid' AND sample_id=? AND IFNULL(note,'')='' ORDER BY id", (s["id"],)).fetchall() if s else []):
        out.append(((amt or 0) - (upi or 0), upi or 0, J.parse_t(at), who, J.dm(pd) if pd and pd != (at or "")[:10] else ""))
    return out


def money(c, d):
    """{"amount", "disc", "full", "paid", "bal", "off", "rows", "tag"}: the amount, then only what applies. The balance is the day statement's and the balance list's, never another sum."""
    r, b = None, bill_row(c, d)
    if d["day"]:
        m = B.money_of(c, d["day"])
        r = m.get(d["bkey"]) or m.get(d["sid"])
    net, disc = float(b.get("net") or 0), float(b.get("disc") or 0)
    M = {"amount": float(b.get("p_charge") or 0) or net + disc, "disc": disc, "paid": 0.0, "bal": 0.0, "off": 0.0, "rows": paid_rows(c, d), "tag": (r or {}).get("tag") or "", "bill": bool(b)}
    if not r or M["tag"]:
        M["full"] = False
        return M
    owe = J.bal_of(c, d["bkey"]) if d["bkey"] else None
    M["bal"] = r["bal"] if owe is None or (owe["state"] != "open" and r["why"]) else owe["due"] if owe["state"] == "open" else 0.0
    if owe and (owe["state"] == "letgo" or (owe["state"] == "closed" and (owe.get("bk") or {}).get("kind") == "bk_waive" and owe["due"] > J.BAL_MIN)):
        M["off"], M["bal"] = owe["due"], 0.0
    ours = round(sum(x[0] + x[1] for x in M["rows"]), 2)
    M["paid"] = max(ours, round(net - M["bal"] - M["off"], 2)) if b else ours
    if not M["rows"] and M["paid"] > 0.5:                                  # only Labmate has it
        M["rows"] = [(r["cash"], r["upi"], d["entry_at"], "", "")] if abs(r["cash"] + r["upi"] - M["paid"]) < 0.5 else []
    if not b:
        M["amount"] = ours + M["bal"]
    M["full"] = bool(b) and net < 0.5 and disc > 0.5 and M["paid"] < 0.5
    if b and M["paid"] > net + 0.5:                                        # S1484: we go by the payment in our system: what was paid is no discount
        M["disc"] = max(0.0, round(M["amount"] - M["paid"] - M["bal"] - M["off"], 2))
    try:                                                                   # S1491: one sum for the bill; a discount nobody marked yet is pending
        import lab_disc as D                                               # noqa: PLC0415
        S = D.state(c, d["bkey"]) if b and D.on() else None
        if D.ours_to_say(S):
            M.update(amount=S["gross"], disc=S["disc"], pend=S["pend"], paid=S["paid"], bal=S["bal"], off=S["off"], full=S["paid"] < 0.5 and S["bal"] < 0.5 and S["disc"] > 0.5, taps=True)
    except ImportError:
        pass
    return M


def mode(cash, upi, plain=False):
    """'Cash' . 'UPI' . '₹300 cash, ₹200 UPI' of one payment."""
    if cash > 0.5 and upi > 0.5:
        return "%s cash, %s UPI" % (inr(cash), inr(upi))
    w = "Cash" if cash > 0.5 else "UPI"
    return w if plain else "%s %s" % (inr(cash + upi), "cash" if w == "Cash" else w)


def _two(c, u, d, M):
    """S1491: Mark discount and Take balance on his and Dr Bhawna's card, where this bill has something left or marked."""
    if not u or not d["bkey"] or not W.may_desk(u):
        return ""
    try:
        import lab_disc as D                                               # noqa: PLC0415
    except ImportError:
        return ""
    S = D.state(c, d["bkey"]) if D.on() else None
    return "<div style='margin-top:8px'>%s</div>" % D.taps(c, d["bkey"]) if S and (S["pend"] or S["bal"] or S["mark"]) else ""


def money_box(c, d, u=None):
    M = money(c, d)
    if M["tag"]:
        t = {"AYUSHMAN": "Ayushman", "TPA": "TPA"}.get(M["tag"], M["tag"])
        return "<div class='c-m'><div class='c-l'>%s<span style='color:%s'>%s</span></div></div>" % ("<b>%s</b>" % inr(M["amount"]) if M["amount"] > 0.5 else "", BLU, esc(t if "DTH" in t.upper() else "DTH " + t)), M
    if M["amount"] < 0.5 and M["paid"] < 0.5 and M["bal"] < 0.5 and not M["disc"]:
        return ("<div class='c-m'><div class='c-s'>No money entered yet</div></div>" if d["sample"] and d["sample"]["kind"] == "lab" else ""), M
    due = M["bal"] > 0.5
    p = []
    h = "<b>%s</b>" % inr(M["amount"])
    if M["full"]:
        h += "<span style='color:%s'>Full discount</span>" % AMB
    elif M["disc"] > 0.5:
        h += "<span style='color:%s'>Discount %s</span>" % (AMB, inr(M["disc"]))
    if M.get("pend", 0) > 0.5:
        h += "<span style='color:%s'>Discount pending %s</span>" % (AMB, inr(M["pend"]))
    if M["paid"] > 0.5 and not due:
        h += "<span style='color:%s'>Paid %s</span>" % (GRN, inr(M["paid"]))
    if due:
        h += "<span style='color:%s'>Balance %s</span>" % (RED, inr(M["bal"]))
    if M["off"] > 0.5:
        h += "<span style='color:%s'>Written off %s</span>" % (SUB, inr(M["off"]))
    one = len(M["rows"]) == 1 and not due and abs(sum(M["rows"][0][:2]) - M["paid"]) < 0.5
    for cash, upi, t, who, on in M["rows"]:
        p.append(" · ".join(x for x in (("Paid " if due else "") + mode(cash, upi, one), on or (B.at_s(t, d["day"]) if t is None or t.date().isoformat() == d["day"] else LK.when(t)), W.display(who) if who else "") if x))
    if due and not M["rows"]:
        p.append("Paid %s" % inr(M["paid"]) if M["paid"] > 0.5 else "Nothing paid yet")
    link = ""
    if d["bkey"] and due and not _two(c, u, d, M):
        link = "<a href='%s'>Change to discount</a>" % B.DUES
    elif d["bkey"] and any(m["kind"] == "taken" for m in J._bal_marks(c, [d["bkey"]]).get(d["bkey"], [])):
        link = "<a href='/finance/lab/payments/fix'>Correct</a>"
    h = "<div class='c-l'>%s</div>" % h
    if p or link:
        h += "<div class='c-s'><span>%s</span>%s</div>" % ("<br>".join(esc(x) for x in p), link)
    if u:
        import lab_pay as P                                                # noqa: PLC0415
        h += _two(c, u, d, M) or P.auth_line(c, u, d, M)                  # S1484; S1491
    return "<div class='c-m'>%s</div>" % h, M


# ------------------------------------------------------------------------------------------------------------ what happened
def steps(c, d, M):
    """[(time, words, bold?)], the oldest first, in plain words: received, each payment, the discount with its time (from Labmate's own log), the print, who handed what to whom."""
    said = lambda w: re.sub(r" · ([a-z]+)(?=$| · )", lambda m: " · " + W.display(m.group(1)), w.replace("मरीज़", "the patient"))      # noqa: E731
    out, s = [], d["sample"]
    for t, w in J.timeline(d):
        if t is None or w.startswith(("Dr Bhawna · ", "Received · ", "Labmate entry")):
            continue
        if w.startswith("Printed"):
            n = d["edits_after_print"]
            w = "Printed" + (", changed in Labmate after that%s" % ("" if n == 1 else " %d times" % n) if n else "")
        elif w.startswith("Lab checked "):
            w = w.replace("Lab checked", "Checked")
        elif w.startswith("Lab handed · "):
            e = w.split(" · ")
            w = "Given to reception, PS %s · %s" % ("Yes" if "PS used" in w else "No", e[1])
        elif w.startswith("Reception received"):
            w = w.replace("Reception received", "Received at reception")
        elif w.startswith("Handed over · to "):
            e = w.split(" · ")
            w = "Given %s · %s" % (e[1], e[2])
        out.append((t, said(w), False))
    if s:
        num = "booking slip %s" % s["slip_no"] if s["slip_no"] else "IPD %s" % s["ipd_no"] if s["ipd_no"] else ""
        out.append((J.parse_t(s["at"]), "Received%s%s%s · %s" % (", " + num if num else "", ", receipt R-%s" % s["receipt_no"] if s.get("receipt_no") else "", ", urgent" if s["urgent"] else "", W.display(s["who"])), False))
    for cash, upi, t, who, on in M["rows"]:
        if t and who:
            first = s and t == J.parse_t(s["at"]) and (s["balance"] or 0) > 0.5
            out.append((t, "Paid %s%s%s · %s" % (mode(cash, upi), " on %s" % on if on else "", ", balance %s" % inr(s["balance"]) if first else "", W.display(who)), True))
    if d["bill"]:
        if d["entry_at"]:
            out.append((d["entry_at"], "Entered in Labmate · staff login", False))
        if J.has(c, "lm_activity"):
            was = 0.0
            for at, disc in c.execute("SELECT at, disc FROM lm_activity WHERE source=? AND refno=? AND act IN ('A','M') ORDER BY at, id", (d["bill"]["source"], d["bill"]["refno"])).fetchall():
                disc = float(disc or 0)
                if abs(disc - was) > 0.5:
                    out.append((J.parse_t(at), ("Discount %s" % inr(disc) if disc > 0.5 else "Discount taken off") + " · staff login", True))
                was = disc
    for e in d["events"]:
        k, t, who = e["kind"], J.parse_t(e["at"]), W.display(e["who"])
        if not t:
            continue
        w = {"rep_ok": "Looked right", "rep_fix": "Sent back to the lab%s" % (": " + e["detail"] if e.get("detail") else ""), "rep_fixed": "The lab corrected it", "signed": "Marked as signed", "sign_back": "Sent back",
             "crit_called": "Critical value %s approved" % (e.get("detail") or ""), "bal_letgo": "Balance written off", "entry_paid_x": "A payment taken back", "bal_release": "Report allowed with the balance open"}.get(k)
        if w:
            out.append((t, "%s · %s" % (w, who), k == "bal_letgo"))
    for kind, at, who in (c.execute("SELECT kind, at, who FROM lab_bal WHERE bkey=? AND kind IN ('disc_ok','disc_ok_x') ORDER BY id", (d["bkey"],)).fetchall() if d["bkey"] else []):
        out.append((J.parse_t(at), "%s · %s" % ("Discount authorised" if kind == "disc_ok" else "Authorisation undone", W.display(who)), False))
    for kind, x, at, who in (c.execute("SELECT kind, reason, at, who FROM lab_bal WHERE bkey=? AND kind IN ('mark','mark_x') ORDER BY id", (d["bkey"],)).fetchall() if d["bkey"] else []):
        out.append((J.parse_t(at), "%s · %s" % ("Discount %s approved" % inr(float(x or 0)) if kind == "mark" else "Discount taken back", W.display(who)), True))
    try:
        import lab_slip as SL                                              # noqa: PLC0415
        r = SL.of(c, d)
        if r:
            out.append((J.parse_t(r["at"]), "Slip added · %s" % W.display(r["who"]), False))
    except Exception:                                                      # noqa: BLE001
        pass
    return sorted((x for x in out if x[0]), key=lambda x: x[0])


# ------------------------------------------------------------------------------------------------------------ the page
CSS = (".bm.c{padding:8px 8px 14px;gap:8px}.c-h{display:flex;flex-direction:column;flex:1;min-width:0;padding:4px 0}.c-h>div{display:flex;align-items:baseline;gap:8px}.c-h h1{white-space:normal}.c-h small{font-size:13px;font-weight:600;color:#2C3A36;line-height:1.3}"
       ".c-b{background:#fff;border:1px solid #A9BAB3;border-radius:11px;overflow:hidden}.c-t{display:flex;align-items:center;gap:8px;padding:6px 11px;font-size:14px;font-weight:700;color:#101C19}.c-t span:first-child{flex:1}.c-t span+span{font-size:13px;white-space:nowrap}"
       ".c-m{padding:7px 11px 8px}.c-l{display:flex;flex-wrap:wrap;align-items:baseline;gap:2px 12px}.c-l b{font-size:19px;font-weight:800;white-space:nowrap}.c-l span{font-size:15px;font-weight:800;white-space:nowrap}"
       ".c-s{display:flex;align-items:center;gap:8px;font-size:13px;font-weight:600;color:#2C3A36;line-height:1.4;padding-top:2px}.c-s span{flex:1}.c-s a{color:#0B5F5F;font-size:14px;font-weight:700;min-height:44px;margin:-9px 0;display:flex;align-items:center}"
       ".c-v{border:1px solid #A9BAB3;border-radius:11px;overflow:hidden;background:#fff}.c-v.R{background:#FFF3F1;border-color:#D2786C}.c-r{display:flex;align-items:baseline;gap:8px;padding:5px 11px;border-top:1px solid #E7C4BE}.c-r:first-child{border-top:0}"
       ".c-r span{flex:1;min-width:0;font-size:14px;font-weight:600}.c-r b{font-size:16px;font-weight:800;color:#9E2318;text-align:right}.c-r i{width:92px;flex:none;text-align:right;font-style:normal;font-size:13px;font-weight:600;color:#2C3A36;overflow-wrap:anywhere}"
       ".c-g{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));margin-bottom:-1px}.c-g>div{display:flex;align-items:baseline;gap:6px;padding:4px 10px;border-bottom:1px solid #DCE5E1;min-width:0}.c-g span{flex:1;min-width:0;font-size:13px;font-weight:600;color:#2C3A36}"
       ".c-g b{font-size:15px;font-weight:700;text-align:right}.c-g .w{grid-column:1/-1}.c-g .tn{grid-column:1/-1;background:#E3ECF7;border-color:#C6D5E8}.c-g .tn span{color:#1D3F66;font-weight:700}.c-g .tn b{color:#1D3F66;font-size:14px;font-weight:600;font-style:italic}"
       ".c-w{display:flex;flex-wrap:wrap;gap:6px}.c-w span{border:1px solid #A9BAB3;background:#F3F6F5;border-radius:7px;padding:3px 9px;font-size:14px;font-weight:600}.c-w .kbt{font-weight:600}.c-f{padding:0 12px!important;gap:0!important}.c-f summary span,.c-x summary span{font-size:15px;font-weight:700;color:#101C19}"
       ".c-f summary:after,.c-x summary:after{content:'';width:9px;height:9px;border-right:2.6px solid #0B5F5F;border-bottom:2.6px solid #0B5F5F;transform:rotate(45deg);margin:-5px 4px 0 8px;flex:none}.c-f[open] summary:after,.c-x details[open] summary:after{transform:rotate(225deg);margin-top:5px}.c-f>div{display:flex;flex-direction:column;gap:8px;padding-bottom:11px}")
EDGE = {"lab": "#A9BAB3", "read": "#D9B45E", "print": "#8DB0D8", "rec": "#B9A4DA", "given": "#8FC7A4"}
WHY = (("Run it again", "Please run it again"), ("Typing mistake", "Typing mistake"), ("Name or age wrong", "Name or age wrong"))


def fold(title, inner, small="", opened=False):
    return "<details class='cr fd3 c-f'%s><summary><span>%s</span><em>%s</em></summary><div>%s</div></details>" % (" open" if opened else "", esc(title), esc(small), inner)


def cells(xs):
    """Two to a line; a long one has the line for itself, and nothing is left beside an empty half."""
    out, half = [], []
    for n, v in xs:
        if 7.2 * len(n) + 8.8 * len(v) > 140:
            out.append("<div class='w'><span>%s</span><b>%s</b></div>" % (esc(n), esc(v)))
        else:
            half.append("<div><span>%s</span><b>%s</b></div>" % (esc(n), esc(v)))
    if len(half) % 2:
        half[-1] = half[-1].replace("<div>", "<div class='w'>", 1)
    return "".join(half + out)


def top(d, st, left):
    """(where it is, what stands at the right of it)."""
    if st in ("lab", "read") and d["bill"] and not d["no_test"] and not (J.doc_waits(d) or d["proc"] or d["part"]):
        n, k = len(d["tests"]), len(left)
        a = "In the lab, %d of %d tests complete" % (n - k, n) if n > 1 and 0 < n - k < n else "In the lab, all values in" if n and not k else "In the lab, readings coming in" if st == "read" else "In the lab"
        return a, ("%s late" % W.late_s(d["late_min"]), RED) if d["late_min"] else ("by %s" % LK.promised(d) if d["due"] else "", INK)
    p = B.ps_of(d)
    return B.where(d, st), ("" if p is None else "PS Yes" if p else "PS No", INK)


def no_value(c, d, ls, left):
    """S1488: the booked tests of a PRINTED report for which Labmate holds not one value: said on the card, not passed over in silence. What she writes, what goes outside and what is still to come have their own words."""
    if not d["bill"] or not (d["printed"] or d["over"]):
        return []
    skip_, out = set(k for k, _n, _p in left) | set(k for k in d["outs"] if k), []
    for t in d["tests"]:
        if t[0] in skip_ or t[1] in d["doc"] or J.is_slow(t) or skip(t[0]):
            continue
        its = [x for x in ls if x["code"][:3] == t[0][:3]] if t[0][:3] in ("G03", "G04") and (len(t[0]) < 9) else mine(ls, t[0], d["tests"])      # urine and stool are one examination
        if its and not any(x["v"] for x in its):
            out.append(B.card(t))
    return out


def patient(c, u, d):
    bk, R, ls = d["bkey"], readings(c, d), lines(c, d)
    left = waits(c, d, ls)
    st = B.stage(d, any(x["v"] for x in ls))
    b = bill_row(c, d)
    a, (z, col) = top(d, st, left)
    box, M = money_box(c, d, u)
    h = "<div class='c-b' style='border-color:%s'><div class='c-t s-%s'><span>%s%s</span><span style='color:%s'>%s</span></div>%s</div>" % (
        EDGE[st], st, B.tag("Urgent", RED) + " " if d["urgent"] and st in ("lab", "read") else "", esc(a), col, esc(z), box)
    try:
        import lab_slip as SL                                              # noqa: PLC0415
        h += SL.card_of(c, d)
    except Exception:                                                      # noqa: BLE001 -- the card without it
        pass
    if d["bill"] and not d["sid"]:                                         # S1604: no reception entry for this bill
        w = J.missed_entry(c, d["bill"], d["day"])
        if w:
            h += "<div class='cr'><div class='r2' style='flex-wrap:wrap;gap:6px'>%s<span>%s</span></div></div>" % (
                B.tag("Not entered at reception", AMB), esc(w[len("Not entered at reception"):].lstrip(" ·")))
    h += "".join(B.crit_card(x, False) for x in CR.open_list(c) if x["bkey"] == bk) if bk else ""
    if R["out"]:
        h += B.h2("Out of range · %d" % len(R["out"]), "rd") + "<div class='c-v R'>%s</div>" % "".join(
            "<div class='c-r'><span>%s</span><b%s>%s%s</b><i>%s</i></div>" % (esc(n), " style='text-decoration:underline'" if cr else "", esc(v), {"low": " ↓", "high": " ↑"}.get(way, ""), esc(r)) for n, v, r, way, cr in R["out"])
    own = [t for t in d["tests"] if t[1] in d["doc"]]
    tint = list(R["nc"]) + [(n, "On the printed report") for n in R["paper"]] + [(n, "No value in Labmate") for n in no_value(c, d, ls, left)]
    if R["in"] or tint:
        h += B.h2("In range · %d" % len(R["in"]) if R["in"] else "Results") + "<div class='c-v'><div class='c-g'>%s%s</div></div>" % (
            cells([(n, v) for n, v, _r, _w, _c in R["in"]]), "".join("<div class='tn'><span>%s</span><b>%s</b></div>" % (esc(n), esc(v)) for n, v in tint))
    come = [x for k, n, parts in left if k not in [t[0] for t in own] for x in (parts or [n])]
    if come and (st != "lab" or d["part"] or d["proc"] or len(d["tests"]) > 1):
        h += B.h2("Still to come · %d" % len(come), "gr") + "<div class='cr'><div class='c-w'>%s</div></div>" % "".join("<span>%s</span>" % esc(x) for x in come)
    if own:
        h += B.none("%s: Dr Bhawna writes this report" % ", ".join(B.card(t) for t in own))
    elif not R["got"] and st in ("lab", "read"):
        h += B.none("No readings yet.")
    fx = X.fixes(c, bk) if bk else {}
    if J.doc_waits(d) or (fx and not d["over"] and not d["back"] and J.goes_out(d)):
        h += "<div class='cr'><div class='r2' style='flex-wrap:wrap'>%s</div></div>" % W._place_form(d, u, "desk")
    if bk:
        f = c.execute("SELECT note, at, done_by, done_at FROM lab_rep_check WHERE bkey=? AND kind='fix' ORDER BY id DESC LIMIT 1", (bk,)).fetchone()
        said = "" if not f else "<div class='sm3'>Sent back %s%s · %s</div>" % (
            esc(LK.when(J.parse_t(f[1]))), esc(": " + f[0]) if f[0] else "", "corrected by %s, %s" % (esc(W.display(f[2])), esc(LK.when(J.parse_t(f[3])))) if f[3] else "the lab has not corrected it yet")
        if R["got"] or d["printed"] or f:
            send = "var n=document.getElementById('why').value.trim();if(!n){alert('Please write what is wrong.');return}jpost({a:'fix',k:%s,note:n},this,null,'%s')" % (json.dumps(bk), LB.REPORT_API)
            h += fold("Ask the lab to correct this report", said + "<div class='c-w'>%s</div><label class='lbl3' for='why'>What is wrong</label><input id='why' class='bi' style='width:100%%;flex:none' maxlength='300' placeholder='For example: Urea, please repeat'><button type='button' class='kbt go' onclick=\"%s\">Send to the lab</button>" % (
                "".join("<button type='button' class='kbt' onclick=\"document.getElementById('why').value='%s'\">%s</button>" % (w, t) for t, w in WHY), esc(send)), "sent back" if f and not f[3] else "", bool(f and not f[3]))
    if bk and d["tests"]:
        h += B.right_test(c, d, fx).replace("<div class='cr' style='padding:4px 12px'>", "<div class='cr c-x' style='padding:0 12px;gap:0'>")
    tl, sg = steps(c, d, M), d["signed"]
    sign = ""
    if bk and sg and sg["kind"] == "signed":
        sign = "<div class='sm3'>Signed, %s</div>" % esc(LK.when(J.parse_t(sg["at"])))
    elif bk and st in ("print", "rec", "given"):
        sign = "<button type='button' class='lk3' style='text-align:left' onclick=\"%s\">Mark as signed (optional)</button>" % esc("jpost({a:'tap',k:'signed',%s},this)" % W._tid(d))
    h += fold("What happened", "".join("<div class='tl3'><span>%s</span><span%s>%s</span></div>" % (
        esc(LK.t12(t) if t.date().isoformat() == d["day"] else LK.when(t)), " style='font-weight:800'" if bold else "", esc(w)) for t, w, bold in tl) +
        ("<div class='sm3'>Readings by %s</div>" % esc(W.display(R["who"])) if R["who"] else "") + sign, "%d step%s" % (len(tl), "" if len(tl) == 1 else "s") if tl else "")
    age = re.match(r"\s*(\d+)", "%s" % (b.get("age") or ""))
    who = " ".join(x for x in (age.group(1) if age else "", ("%s" % (b.get("sex") or "")).strip()[:1].upper()) if x)
    head = B.head(B.name(d), "", B.BASE if d["day"] == J.today() else "%s?d=%s" % (B.BASE, d["day"]))
    head = re.sub(r"<h1>(.*?)</h1>", lambda m: "<div class='c-h'><div>%s<span class='r'>Lab No. %s</span></div><small>%s</small></div>" % (m.group(0), esc(d["lab_no"]), esc(" · ".join(x for x in (who, B.doctor(d), J.dm(d["day"])) if x))), head, count=1, flags=re.S)
    r = B.page(B.name(d), head, h)
    t = r.get_data(as_text=True).replace("<main class='bm'>", "<main class='bm c'>", 1).replace("</style></head>", CSS + "</style></head>", 1)
    if "class='cr slc'" in t:
        t = SL._tail(t)
    r.set_data(t)
    return r

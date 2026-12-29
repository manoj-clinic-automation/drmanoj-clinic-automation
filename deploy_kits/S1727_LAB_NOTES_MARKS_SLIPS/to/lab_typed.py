#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_typed.py -- S1487_LAB_TYPED_VALUES (NK Pathology, session 740, 19-Dec-2026; his words 04:29 and 10:31): the values of the reports the lab types as a letter (HbA1c, thyroid, Vitamin D, B12, CRP ...).

Labmate keeps 'Patient report' as the result and the letter itself in its table Resultcomment; the reader keeps each letter's plain words in lm_letter. Here the PATIENT'S value is read out of it, by one
pattern a test, tied to the words that stand before it: never the range, never the interpretation. Two different figures in that place, or words not known: not read, and the card says 'On the printed
report' as before. The range is the letter's own (S1727: in the old words or the new ones of 24-Dec-2026; 'below 5.7' = 5.7 itself is high). A test whose letters are read in fewer than 90 of 100 (or fewer than ten letters) stays on paper as a whole (good()). Nothing is written, in Labmate or here."""
import re

import lab_journey as J

KIT = "S1487_LAB_TYPED_VALUES"
N = r"([<>]?)\s*(\d{1,6}(?:\.\d{1,3})?)(?![\d.]*\d)"
R2 = r"(\d+(?:\.\d+)?)\s*-{1,2}\s*(\d+(?:\.\d+)?)"
F = re.I | re.M
LEAST = 0.90                                                               # of the letters that hold a value
BAD, GOODW = r"(?:W[AE]{1,3}KLY\s+|STRONGLY\s+)?(?:REACTIVE|POSITIVE)", r"(?:NON[\s-]*REACTIVE|NEGATIVE)"
ANS = r"(%s|%s)" % (GOODW, BAD)


def rx(p):
    return re.compile(p, F)


# code: ([(name or None = the card's own, the value, its range), ...], what stands there when nobody typed a value)
NUM = {
    "G08S03T02": [(None, rx(r"^Patient'?s? Value\s*=\s*" + N), rx(r"(?:do not exceed ()|CRP is usually (below) )(\d+)"))],
    "G06S01T35": [(None, rx(r"^25 Hydroxy Vitamin D\s*[:=]?\s*" + N + r"\s*ng"), rx(r"^(?:Normal value\s+|Sufficient\s*:\s*)" + R2))],
    "G01S03T18": [(None, rx(r"^Patient'?s? Value\s*(?:%\s*HbA[1I]C\s*)?=\s*" + N), (rx(r"^Normal\s*-?\s+" + R2 + r"\s*%"), rx(r"^(Below) (\d+(?:\.\d+)?)\s*%\s*:\s*Normal\b")))],
    "G08S03T04": [(None, rx(r"^Patient'?s? Value\s*=\s*" + N), rx(r"^<\s*()(\d+)\s*Iu/+ml\s*=\s*Negative"))],
    "G06S02T03": [(None, rx(r"^Patient'?s? Value\s*=\s*" + N), rx(r"^Normal range\s*=?\s*" + R2))],
    "G06S02T10": [(k, rx(r"^%s\s*=\s*" % k + N + r"\s*[µμu]?[a-z]"), rx(r"^%s\s*=[^\n]*?[a-z]\s*" % k + R2 + r"\s*$")) for k in ("T3", "T4", "TSH")],
    "G06S02T12": [(k, rx(r"^%s\s*=\s*" % k + N + r"\s*[µμu]?[a-z]"), rx(r"^%s\s*=[^\n]*?[a-z]\s*" % k + R2 + r"\s*$")) for k in ("FT3", "FT4", "TSH")],
    "G07S01T01": [(None, rx(r"B12 TOTAL\s*" + N + r"\s+\d+\s*-\s*\d+\s*pg"), rx(r"B12 TOTAL[^\n]*?\s" + R2 + r"\s*pg"))],
    "G01S03T37": [(None, rx(r"^Patient'?s? Value\s*=?\s*" + N + r"\s*pgm"), rx(r"pgm\s*/\s*ml[ .]*" + R2))],
    "G06S01T54": [(None, rx(r"^BETA HCG\s*[:=]?\s*" + N + r"\.?\s*mIU"), None)],
    "G06S01T10": [(None, rx(r"^Patient'?s? Value\s*=\s*" + N), {"F": rx(r"^Normal Menstruating Women\s*=\s*" + R2), "M": rx(r"^MALES\s*=\s*" + R2)})],
    "G02S02T31": [(None, rx(r"^ANTI CCP\s+" + N + r"\s*U/mL\s*<"), rx(r"U/mL\s*<\s*()(\d+(?:\.\d+)?)\s*U/mL"))],
    "G01S03T02": [("PT", rx(r"^PT TEST\s*=\s*" + N + r"\s*-?\s*Sec"), None), ("PT control", rx(r"^PT CONTROL\s*=\s*" + N + r"\s*-?\s*Sec"), None), ("INR", rx(r"^INR[^=\n]*=\s*" + N), None)],
}
WORD = {
    "G08S01T20": [("Dengue NS1", rx(r"^NS1 ANTIGEN\s*:?\s*-?\s*" + ANS + r"\W*$")), ("Dengue IgG", rx(r"^IgG ANTIBOD\w*\s*:?\s*-?\s*" + ANS + r"\W*$")), ("Dengue IgM", rx(r"^IgM ANTIBOD\w*\s*:?\s*-?\s*" + ANS + r"\W*$"))],
    "G08S02T23": [("Typhidot IgM", rx(r"^IgM\s*-\s*" + ANS + r"\W*$")), ("Typhidot IgG", rx(r"^IgG\s*-\s*" + ANS + r"\W*$"))],
    "G08S01T21": [(None, rx(r"^(?:Widal Test Is\s+)?" + ANS + r"\W*$"))],
    "G08S01T84": [(None, rx(r"^RESULT\s*=\s*(%s|%s|BORDER\s*LINE)\W*$" % (GOODW, BAD)))],
    "G08S01T12": [(None, rx(r"^RESULT\s*:?\s*" + ANS + r"\W*$"))],
    "G03S05T01": [(None, rx(r"^RESULT\s*:?\s*" + ANS + r"\W*$"))],
}
APTT = rx(r"^Patient value\s*=\s*\.?\s*(>?)\s*(?:Than\s*)?(?:(\d)\s*[.-]?\s*Mi?n\b\.?\s*-?\s*)?(?:(\d{1,3})\s*\.?\s*-?\s*Sec)?\W*$"), rx(r"^Normal range\s*=\s*" + R2)
CODES = tuple(NUM) + tuple(WORD) + ("G01S03T24",)
# a form nobody filled: the words before the value, and then no figure (or both answers left standing)
BLANK = {"G01S03T18": rx(r"^Patient'?s? Value\s*(?:%\s*HbA[1I]C\s*)?=\s*(?:[a-z%]|$)"), "G01S03T24": rx(r"^Patient value\s*=\s*-?\s*(?:Min\.?\s*-?\s*)?Sec"), "G07S01T01": rx(r"B12 TOTAL\s*\d+\s*-\s*\d+\s*pg"), "G06S01T35": rx(r"^25 Hydroxy Vitamin D\s*[:=<]*\s*ng"), "G06S01T54": rx(r"^BETA HCG\s*[:=]?\s*mIU"),
         "G02S02T31": rx(r"^ANTI CCP\s*U/mL"), "G01S03T37": rx(r"^Patient'?s? Value\s*=?\s*pgm"), "G01S03T02": rx(r"^PT TEST\s*=\s*-?\s*(?:Sec|$)"), "G06S02T10": rx(r"^TSH\s*=\s*[µμu]I"), "G06S02T12": rx(r"^TSH\s*=\s*[µμu]I")}
NOVAL = rx(r"^Patient'?s? Value\s*=\s*(?:[a-zµμ%]|$)")


def one(p, t):
    """The one figure of this pattern; None when there is none, or two that differ."""
    xs = set(m if isinstance(m, tuple) else (m,) for m in p.findall(t))
    return xs.pop() if len(xs) == 1 else None


def limits(p, t, sex):
    if isinstance(p, dict):
        p = p.get((sex or "").strip().upper()[:1])
    for q in p if isinstance(p, tuple) else (p,):                          # S1727: the old words, else the new
        g = one(q, t) if q else None
        if g:
            return ("".join(g[:-1]), g[-1])
    return ("", "")


def read(code, text, sex=""):
    """[{"name" (None = the card's own), "v", "a", "b", "word"}] of one letter; [] when it was not read."""
    out = []
    if code == "G01S03T24":
        g = one(APTT[0], text)                                             # '1-Min 12-Sec', '> 2 Min': in seconds
        a, b = limits(APTT[1], text, sex)
        return [{"name": None, "v": g[0] + str(int(g[1] or 0) * 60 + int(g[2] or 0)), "a": a, "b": b, "word": False}] if g and (g[1] or g[2]) else []
    for name, p, lim in NUM.get(code, ()):
        g = one(p, text)
        if g:
            a, b = limits(lim, text, sex) if lim else ("", "")
            lt = a.lower() == "below"                                      # S1727: normal is under this figure, the figure itself is not
            out.append({"name": name, "v": g[0] + g[1], "a": "" if lt else a, "b": b, "word": False, "lt": lt})
        elif p.search(text):
            return []                                                      # two figures in one place: the paper has it
    for name, p in WORD.get(code, ()):
        g = one(p, text)
        if not g:
            return []
        out.append({"name": name, "v": re.sub(r"NON\s*-?\s*REACTIVE", "NON-REACTIVE", re.sub(r"W[AE]+KLY", "WEAKLY", re.sub(r"\s+", " ", g[0].upper()))), "a": "", "b": "", "word": True})
    return out


def blank(code, text):
    return bool((BLANK.get(code) or NOVAL).search(text)) if code not in WORD else bool(re.search(r"(?im)(?:POSITIVE|REACTIVE)\s*/|/\s*(?:POSITIVE|NEGATIVE|REACTIVE|NON)|(?:=|:-|:| -)\s*$", text))


def state(code, text):
    return "read" if read(code, text, "F") else "blank" if blank(code, text) else "no"


_GOOD = {"n": None, "r": {}}


def tally(c):
    """{code: [read, blank, not read]} of every letter held. Counts only."""
    out = {}
    for code, t in c.execute("SELECT code, text FROM lm_letter WHERE source=?", (J.MACHINE,)):
        if code in CODES:
            out.setdefault(code, [0, 0, 0])[("read", "blank", "no").index(state(code, t))] += 1
    return out


def good(c, code):
    """Are this test's letters read well enough to be shown? Counted once for each state of the letters."""
    n = c.execute("SELECT COUNT(*), MAX(asof) FROM lm_letter").fetchone()
    if _GOOD["n"] != n:
        _GOOD.update(n=n, r=dict((k, r >= 10 and (x <= 1 or r >= LEAST * (r + x))) for k, (r, _b, x) in tally(c).items()))
    return bool(_GOOD["r"].get(code))


def values(c, source, refno, code, sex=""):
    """The values of one test's letter, [] when the card is to say 'On the printed report'."""
    if code not in CODES or not J.has(c, "lm_letter"):
        return []
    xs = [read(code, t, sex) for (t,) in c.execute("SELECT text FROM lm_letter WHERE source=? AND refno=? AND code=? ORDER BY id", (source, refno, code)) if state(code, t) != "blank"]
    if not xs or any(x != xs[0] for x in xs) or not good(c, code):
        return []
    return xs[0]


def way(x, code):
    """'low' . 'high' . 'out' . 'in' . None = a plain line (no range, or a word that is no finding)."""
    import lab_card as C                                                   # noqa: PLC0415
    if x["word"]:
        return None if code == "G03S05T01" else "in" if re.match(GOODW, x["v"]) else None if x["v"].startswith("BORDER") else "out"
    if not x["a"] and not x["b"]:
        return None
    if not x["a"]:                                                         # 'less than 30': only an upper figure
        m = re.match(r"([<>]?)(.+)", x["v"])
        return "high" if float(m.group(2)) > float(x["b"]) or ((m.group(1) == ">" or (x.get("lt") and not m.group(1))) and float(m.group(2)) >= float(x["b"])) else None if m.group(1) == ">" else "in"
    return C.judge(x["v"], x["a"], x["b"])


def span(x):
    import lab_card as C                                                   # noqa: PLC0415
    return C.span(x["a"] or "0", x["b"]) if x["b"] else ""


def attach(bp, fin_db_getter=None):
    """Nothing of its own to serve: it stands among the modules so that a fault in it is said at the start."""
    return bp

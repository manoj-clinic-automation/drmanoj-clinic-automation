# -*- coding: utf-8 -*-
"""lab_one_exam.py -- S1466_LAB_URINE_RM (NK Pathology, session 734, 18-Dec-2026). His 14:00: 'PHYSICAL EXAMINATION, CHEMICAL EXAMINATION, MICROSCOPIC
EXAMINATION this is Urine RM test, so should display in apps like this'. Labmate keeps one urine test as three parts (G03S01, S02, S03; in its log UR/M, C, M),
and writes the three parts on the bill. Every page of ours now names them once. The same for stool, semen and the body fluids.
+ S1469_LAB_RIGHT_TEST (his 15:51, the same day): HbA1c for GLYCOSYLATED HAEMOGLOBIN; bilirubin total, direct and indirect come together: Bil; a test
booked in Labmate under another test's name is shown as what it is (fixes / set_fix: our own lab_event 'test_is', the bill in Labmate stays as it is).
Labmate is never written."""
import json
import re
import zlib

NAME = {"G03": "Urine R/M", "G04": "Stool R/M", "G27": "Semen analysis"}
ALONE = {"G03": "Urine", "G04": "Stool"}                                     # a part, or one line of it, that stands by itself
PART = re.compile(r"^\s*(PHYSICAL|CHEMICAL|MICROSCOPIC(?:AL)?)\s+EXAMINATION\s*$", re.I)
PARTS = ("S01", "S02", "S03")


BIL = ("G02S01T13", "G02S01T14", "G02S01T15")                                # total, direct, indirect
BIL_LONG = "Bilirubin (total, direct, indirect)"                             # in a register of bills
A1C = re.compile(r"GLYCOS?[YI]LATED|^\s*HB\s*A1\s*C\b", re.I)


def say(name):
    """A test's everyday name, where his own word replaces Labmate's."""
    return "HbA1c" if A1C.search(str(name or "")) else name


def is_part(sub, names):
    """G03S01 -> one part of a whole examination."""
    return len(sub) == 6 and ((sub[:3] in ALONE and sub[3:] in PARTS) or (sub[:3] == "G27" and sub[3:] in PARTS[:2]) or bool(PART.match(str(names.get(sub) or ""))))


def whole(group, names):
    """The everyday name of the whole examination, or '' when it is not known."""
    if group in NAME:
        return NAME[group]
    n = re.sub(r"\s+", " ", re.sub(r"(?i)\s+REPORT\s*$", "", str(names.get(group) or ""))).strip()
    return n[:1].upper() + n[1:].lower() if n else ""


def plan(shown, every, names):
    """{code: (the code it stands under, the name)} for the codes of `shown` that are parts of one examination; `every` = all the codes on the bill."""
    out = {}
    bil = [x for x in shown if x in BIL]
    if len(bil) > 1:                                                       # S1469
        out.update((x, (bil[0], "Bil")) for x in bil)
    for g in sorted(set(x[:3] for x in shown)):
        for x in [x for x in shown if x[:3] == g and len(x) > 6 and not is_part(x[:6], names) and PART.match(str(names.get(x) or ""))]:      # a test of that bare name: sputum's
            if whole(g, names):
                out[x] = (x, "%s %s" % (re.sub(r"(?i)\s+(examination|analysis|r/m)$", "", whole(g, names)), re.sub(r"\s+", " ", names[x]).strip().lower()))
        mine = [x for x in shown if x[:3] == g and (x == g or is_part(x[:6], names))]
        if not mine:
            continue
        subs = set(x[:6] for x in every if x[:3] == g and len(x) >= 6 and is_part(x[:6], names))
        nm = whole(g, names)
        if (g in NAME and not [x for x in every if x[:3] == g and x != g]) or len(subs) >= 2 or (g in NAME and (g + "S01") in subs) or (g not in ALONE and subs):      # the whole test: only its heading, two parts, or its first; of a body fluid, any part
            if nm:
                at = mine[0] if len(mine[0]) < 7 else mine[0][:6]
                out.update((x, (at, nm)) for x in mine)
            continue
        if g not in ALONE:
            continue
        for x in sorted((x for x in mine if x != g), key=len):      # only sugar, only albumin: never a bare 'CHEMICAL EXAMINATION' or 'Sugar'
            if len(x) > 6 and x[:6] in out:                                  # its part stands here already and names it
                out[x] = out[x[:6]]
                continue
            ts = [x] if len(x) > 6 else sorted(y for y in every if len(y) > 6 and y.startswith(x) and names.get(y))
            ws = [re.sub(r"\s+", " ", str(names.get(y) or "")).strip().lower() for y in ts]
            part = re.sub(r"\s+", " ", str(names.get(x) or "")).strip().lower()
            say = " + ".join(w for w in ws if w) if 0 < len(ws) <= 2 else part
            if say:
                out[x] = (x, say[:1].upper() + say[1:] if say.startswith(ALONE[g].lower()) else "%s %s" % (ALONE[g], say))
    return out


def one(rows, every, names):
    """[(code, name, ...)] with the parts of one examination as one row at the first one's place. rows may be longer tuples: hours = the longest, sent out = any."""
    pl, out, at = plan([r[0] for r in rows], every, names), [], {}
    for r in rows:
        if r[0] not in pl:
            out.append(r)
            continue
        code, nm = pl[r[0]]
        if code in at:
            k = at[code]
            if len(r) >= 4:
                out[k] = out[k][:2] + (max(out[k][2], r[2]), out[k][3] or r[3]) + tuple(out[k][4:])
            continue
        at[code] = len(out)
        out.append((code, nm) + tuple(r[2:]))
    return out


def words(codes, names):
    """The names of a bill's codes for a register, in order: the parts, their lines and their heading once."""
    codes = [x for x in codes if x]
    pl = plan(codes, codes, names)
    out = []
    for x in codes:
        n = pl[x][1].replace("Bil", BIL_LONG) if x in BIL and x in pl else pl[x][1] if x in pl else say(names.get(x, x))
        if n not in out:
            out.append(n)
    return out


def log_words(ws):
    """Labmate's log writes the same test as UR/M, C, M: the two letters belong to it."""
    return [w for w in ws if w not in ("C", "M")] if "Urine R/M" in ws else ws


# ------------------------------------------------------------------------------------------------ S1469: the right name of a test booked as another
def _v(x):
    try:
        v = json.loads(x or "{}")
    except ValueError:
        v = {}
    return v if isinstance(v, dict) else {}


def fixes(c, bk):
    """{Labmate's code on this bill: the word kept for it}, the latest for each; one taken back is left out."""
    out = {}
    try:
        for value, who, at in c.execute("SELECT value, who, at FROM lab_event WHERE bkey=? AND kind='test_is' ORDER BY id", (bk,)).fetchall():
            v = _v(value)
            if v.get("from"):
                out[v["from"]] = dict(v, who=who, at=at)
    except Exception:                                                      # noqa: BLE001 -- no table yet: nothing is corrected
        return {}
    return dict((k, v) for k, v in out.items() if v.get("name"))


def right(rows, fx):
    """The bill's tests with the corrected ones under their own name, time and place. The code stays, so a tap kept for it still stands."""
    return [(r[0], fx[r[0]]["name"], float(fx[r[0]].get("h") or r[2]), bool(fx[r[0]].get("out"))) if r[0] in fx else r for r in rows]


def choices(c):
    """{the name on the list: (the name on a card, hours, goes out)} from the test master."""
    import lab_master as LM                                                # noqa: PLC0415
    out = {}
    for t in LM.master(c)["tests"]:
        if t["on"] and not t["old"] and not t["id"].startswith("n:"):
            out.setdefault(t["name"], (re.sub(r"\s*\((?:complete haemogram|liquid Pap|general blood picture)\)$", "", t["name"]), t["h"], 0 if t["w"] == "NK" else 1))
    return out


def set_fix(J, c, who, sid, bk, code, to):
    """He or Dr Bhawna: this test of the bill is really `to` (a name of the test master; '' = as Labmate has it)."""
    if not bk or "|" not in str(bk):
        raise ValueError("This sample is not in Labmate yet.")
    src, ref = str(bk).split("|", 1)
    rows = dict((r[0], r) for r in J.tests_of(c, src, ref))
    if code not in rows:
        raise ValueError("That test is not on this bill.")
    v = {"from": code}
    if to:
        ch = choices(c)
        if to not in ch:
            raise ValueError("Please pick a test from the list.")
        was = fixes(c, bk).get(code, {}).get("was") or re.sub(r"(?i)\s+REPORT$", "", rows[code][1])
        v.update(name=ch[to][0], h=ch[to][1], out=ch[to][2], was=was)
    J.add_event(c, "test_is", who, sid, bk, value=json.dumps(v, ensure_ascii=False))
    c.commit()

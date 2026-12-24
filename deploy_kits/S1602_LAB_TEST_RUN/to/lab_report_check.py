# -*- coding: utf-8 -*-
"""lab_report_check.py -- S1595_LAB_REPORT_NOTES (NK Pathology, session 766, 24-Dec-2026). His 10:28: 'in the proposed build also evaluate what comments are
coming in with the reports whether they also need some editing'; 10:57: 'Order of investigations also needs to be evaluated and settled'; 11:27: 'Build' (mock-up v2,
https://claude.ai/artifact/MxuvvTbUGGsbu8wFVgfR8z). Kit 1 of the report check (D1640): what can be judged from Labmate's own list, with no print.

  /finance/lab/tools/labmate/report      Report fixes, for him and Dr Bhawna (the For Labmate tool's logins):
                                         D -- the notes Labmate keeps for the tests of our agreed packages (TestComment, read into lm_master at every read of
                                              Labmate), each checked: spelling Labmate's notes are known to carry, a word twice, units written another way, spacing,
                                              stray characters; a suggested wording, a proposal saved, Dr Bhawna's OK.
                                         E -- the order each agreed package holds its tests in (lm_pack), against the one agreed order (ORDER below). Labmate may
                                              print in its own order: the TEST print confirms it (kit 2), so nothing of E goes to support yet.
  /finance/lab/tools/labmate/report/do   POST JSON {act: propose | approve | drop, code, cid, text} -- the owner or a desk login (Dr Bhawna)
  labmate_card(c, u)                     the For Labmate page's card: the approved notes to type into Labmate, each as its full text; a note leaves by itself when
                                         Labmate's own text is the approved one.

S1602 (24-Dec-2026, kit 2): a way from this page to the TEST patient run (lab_test_run.py).
S1598 (24-Dec-2026, after reading the live notes): 'liner' is a finding with no suggestion (in the Vitamin D note it is 'liver', not 'linear'); HbAIC / Hb Alc
written with letters for figures; mgm, pgm and Iu units; a fixed value or a result word written into a note (the HIV notes said NON REACTIVE whatever the test).
Writes only its own table lab_note_fix in lab.db. Labmate is never written. No patient: a saved note is Labmate's master text, never a patient's report.
"""
import datetime as dt
import hashlib
import json
import os
import re
import sys

from flask import jsonify, request

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import lab_journey as J                                                    # noqa: E402
import lab_journey_web as W                                                # noqa: E402
import lab_look as LK                                                      # noqa: E402
import lab_staff as LS                                                     # noqa: E402
import lab_tools as LT                                                     # noqa: E402

KIT = "S1602_LAB_TEST_RUN"   # on S1598, S1595
PAGE = LT.BASE + "/labmate/report"
DO = PAGE + "/do"
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
MAXT = 6000
esc = LK.esc
SCHEMA = ("CREATE TABLE IF NOT EXISTS lab_note_fix (id INTEGER PRIMARY KEY, code TEXT NOT NULL, cid TEXT NOT NULL, cname TEXT, now_md5 TEXT, proposed TEXT,"
          " by_whom TEXT, at TEXT, ok_by TEXT, ok_at TEXT, state TEXT NOT NULL DEFAULT 'proposed')")

# ---------------------------------------------------------------------------------------------- the checks of a note's words
# wrong -> right, whole words, any case: the words his SCREEN 4 print of 23-Dec carried, and the usual ones of lab notes
WRONG = {"melitus": "mellitus", "millitus": "mellitus", "mellitis": "mellitus", "managment": "management", "countin": "counting", "alowing": "allowing",
         "biololgically": "biologically", "biologicaly": "biologically", "methul": "methyl", "melonic": "malonic", "recomended": "recommended",
         "reccomended": "recommended", "occured": "occurred", "seperate": "separate", "diabetis": "diabetes", "diabeties": "diabetes", "interpertation": "interpretation",
         "intrepretation": "interpretation", "refrence": "reference", "referance": "reference", "sugest": "suggest", "suggestive": None, "assesment": "assessment",
         "deficency": "deficiency", "defficiency": "deficiency", "insufficency": "insufficiency", "suficient": "sufficient", "sufficent": "sufficient",
         "toxicty": "toxicity", "haemolysed": None, "harmone": "hormone", "hormon": "hormone", "thyriod": "thyroid", "thryoid": "thyroid", "glucoze": "glucose",
         "glycosylted": "glycosylated", "hemoglobn": "haemoglobin", "cholestrol": "cholesterol", "cholesteral": "cholesterol", "trigycerides": "triglycerides",
         "triglycrides": "triglycerides", "creatinin": "creatinine", "billirubin": "bilirubin", "bilirubine": "bilirubin", "albumen": "albumin", "proteine": "protein",
         "vitamine": "vitamin", "calcuim": "calcium", "potasium": "potassium", "sodiam": "sodium", "patiant": "patient", "pateint": "patient", "advisd": "advised",
         "adviced": "advised", "hbaic": "HbA1c", "metabolicaly": "metabolically", "inbalance": "imbalance", "preceeding": "preceding", "conjuction": "conjunction",
         "flourescent": "fluorescent", "heamoglobin": "haemoglobin", "corelate": "correlate", "corelation": "correlation", "clinicaly": "clinically", "clinicall": "clinically", "levles": "levels",
         "avarage": "average", "maintainance": "maintenance", "accross": "across", "untill": "until", "wich": "which", "teh": "the", "adn": "and"}
WRONG = dict((k, v) for k, v in WRONG.items() if v)
PHRASE = ((r"\b(can|cannot|could|should|must|may|will|to) be use\b", r"\1 be used"), (r"\b(can|cannot|could|should|must|may|will|to) be consider\b", r"\1 be considered"),
          (r"\b(can|cannot|could|should|must|may|will) be advise\b", r"\1 be advised"), (r"\bis use to\b", "is used to"), (r"\bHb\s*Alc\b", "HbA1c"), (r"\bAlc\b(?=\s+or\s+Hb)", "A1c"), (r"\bmethyl\s+malonic\b", "methylmalonic"))
UNITS = ((r"\bmgm\s*/\s*d[lL]\b", "mg/dL", "mgm/dl"), (r"\bmgm\s*/\s*L\b", "mg/L", "mgm/L"), (r"\bpgm\s*/\s*ml\b", "pg/mL", "pgm/ml"),
         (r"\bIu\s*/+\s*ml\b", "IU/mL", "Iu/ml"), (r"\bmg\s*%", "mg/dL", "mg%"), (r"\bgm?\s*%", "g/dL", "gm%"), (r"\bmg\s+/\s*d[lL]\b|\bmg/\s+d[lL]\b", "mg/dL", "mg / dl"), (r"\bmg/dl\b", "mg/dL", "mg/dl"),
         (r"\bgms?\s*/\s*d[lL]\b", "g/dL", "gm/dl"), (r"\bg/dl\b", "g/dL", "g/dl"), (r"\bng/ml\b", "ng/mL", "ng/ml"), (r"\bpg/ml\b", "pg/mL", "pg/ml"),
         (r"\bmeq/l\b", "mEq/L", "meq/l"), (r"\biu/l\b", "IU/L", "iu/l"), (r"\bu/l\b", "U/L", "u/l"))


def rtf_text(s):
    """a note Labmate keeps as rich text -> its plain words"""
    s = str(s or "")
    if not s.lstrip().startswith("{\\rtf"):
        return s.replace("\r\n", "\n").replace("\r", "\n")
    s = re.sub(r"\{\\\*[^{}]*\}", "", s)
    s = re.sub(r"\{\\(fonttbl|colortbl|stylesheet)[^{}]*(\{[^{}]*\}[^{}]*)*\}", "", s)
    s = re.sub(r"\\'([0-9a-fA-F]{2})", lambda m: bytes([int(m.group(1), 16)]).decode("cp1252", "replace"), s)
    s = re.sub(r"\\(par|line)\b ?", "\n", s)
    s = re.sub(r"\\tab\b ?", "\t", s)
    s = re.sub(r"\\[a-zA-Z]+-?\d* ?", "", s)
    s = s.replace("\\{", "{").replace("\\}", "}").replace("\\\\", "\\")
    return re.sub(r"[{}]", "", s).strip("\n ")


def norm(s):
    return re.sub(r"\s+", " ", str(s or "")).strip()


def md5(s):
    return hashlib.md5(norm(s).encode("utf-8")).hexdigest()


def _case(w, to):
    return to.upper() if w.isupper() and len(w) > 1 else to[:1].upper() + to[1:] if w[:1].isupper() else to


RESULT_W = r"(NON[- ]?REACTIVE|REACTIVE|NEGATIVE|POSITIVE|DETECTED|NOT DETECTED)"


def _result_line(x):
    """a line that is a result word alone, or 'what : a result word' with no figure before it (a range table's 'below 30 = Negative' is not one)"""
    x = x.strip()
    if re.fullmatch(RESULT_W, x, re.I):
        return True
    if not re.search(r"\d", x) and re.search(r"\bpositive\b", x, re.I) and re.search(r"\bnegative\b", x, re.I) and len(x) < 60:
        return True                                                        # both words on one short line, for the staff to strike one out
    m = re.fullmatch(r"([^:=]*)[:=]\s*" + RESULT_W, x, re.I)
    return bool(m and not re.search(r"\d", m.group(1)))


def check(text):
    """-> (findings [(kind, what)], the suggested wording or None). A suggestion changes only words and spacing, never a number or a meaning."""
    t, out, s = str(text or ""), [], str(text or "")
    if not norm(t):
        return [("empty", "The note is empty")], None
    words = []
    for m in re.finditer(r"[A-Za-z]+", t):
        w = m.group(0)
        if w.lower() in WRONG and (w.lower(), WRONG[w.lower()]) not in words:
            words.append((w.lower(), WRONG[w.lower()]))
    for m in re.finditer(r"\b(liner)\b", t, re.I):                            # S1598: liver or linear -- a person reads it
        out.append(("spelling", "Spelling: '%s' (liver? linear?)" % m.group(0)))
        break
    if re.search(r"value\s*[:=]\s*\d", t, re.I):
        out.append(("value", "A fixed value written into the note"))
    if any(_result_line(x) for x in t.split("\n")):
        out.append(("result", "A result written into the note: it prints whatever the test shows"))
    if words:
        out.append(("spelling", "Spelling: " + ", ".join("%s \u2192 %s" % (a, b) for a, b in words)))
        for a, b in words:
            s = re.sub(r"\b%s\b" % a, lambda m: _case(m.group(0), b), s, flags=re.I)
    for rx, to in PHRASE:
        for m in re.finditer(rx, s, re.I):
            out.append(("grammar", "Grammar: '%s'" % norm(m.group(0))))
        s = re.sub(rx, to, s, flags=re.I)
    for m in re.finditer(r"\b([A-Za-z]{2,})\s+\1\b", s, re.I):
        out.append(("twice", "A word twice: '%s'" % norm(m.group(0))))
    s = re.sub(r"\b([A-Za-z]{2,})(\s+)\1\b", r"\1", s, flags=re.I)
    seen = set()
    for rx, to, say in UNITS:
        if re.search(rx, s) and say not in seen:
            seen.add(say)
            out.append(("units", "Unit written %s: %s" % (say, to)))
            s = re.sub(rx, to, s)
    if re.search(r"[^\S\n]{3,}", t):
        out.append(("spacing", "Runs of spaces"))
        s = re.sub(r"[^\S\n]{3,}", " ", s)
    if re.search(r"[ \t]+[,.;:](?!\d)", t):
        out.append(("spacing", "A space before a comma or full stop"))
        s = re.sub(r"[ \t]+([,.;:])(?!\d)", r"\1", s)
    if re.search(r"[a-z]{2}[.,][A-Z][a-z]", s):
        out.append(("spacing", "No space after a full stop or comma"))
        s = re.sub(r"([a-z]{2}[.,])([A-Z][a-z])", r"\1 \2", s)
    if re.search(r"[\ufffd\x00-\x08\x0b\x0c\x0e-\x1f]", t):
        out.append(("characters", "Stray characters"))
        s = re.sub(r"[\ufffd\x00-\x08\x0b\x0c\x0e-\x1f]", "", s)
    return out, (s if s != t else None)


# ---------------------------------------------------------------------------------------------- the agreed order (his OK 11:27 on mock-up v2)
SECTIONS = ("Blood counts", "Diabetes", "Kidney", "Liver", "Lipids", "Thyroid", "Vitamins and iron", "Inflammation and joints", "Urine, then stool")
# (section 1..9, place inside it or None, the rule) -- the first rule that fits a test decides; codes by prefix ('c:'), else Labmate's name
ORDER = ((9, 0, "c:G03S01"), (9, 1, "c:G03S02"), (9, 2, "c:G03S03"), (9, 3, r"URIN|MICRO\s*ALB"), (9, 4, r"STOOL|OCCULT"),
         (2, 2, r"HBA1C|GLYCO"), (2, 0, r"(SUGAR|GLUCOSE).*FAST|FAST\w*\s.*(SUGAR|GLUCOSE)"), (2, 1, r"SUGAR|GLUCOSE|\bGCT\b"),
         (7, 0, r"B\s*\.?\s*12"), (7, 1, r"VIT(AMIN)?\.?\s*D\b|25.?OH"), (7, 3, r"FERR?ITIN|FERRETIN"), (7, 2, r"\bIRON\b|TIBC|TRANSFERRIN"), (7, 4, r"FOLIC|FOLATE"),
         (6, 0, r"\bF?T\s*3\b|TRIIODO"), (6, 1, r"\bF?T\s*4\b|THYROXIN"), (6, 2, r"\bTSH\b|THYROID\s+STIMULATING"),
         (8, 0, r"\bCRP\b|C\s*-?\s*REACTIVE"), (8, 1, r"\bR\.?\s*A\.?\s+(FACTOR|TEST)|RHEUMATOID|\bRA\s+FACTOR"), (8, 2, r"\bASO\b|STREPTOLYSIN"), (8, 3, r"\bCCP\b"),
         (5, 5, r"(CHOL|H\s*\.?D\s*\.?L|L\s*\.?D\s*\.?L).*RATIO|RATIO.*(CHOL|HDL|LDL)"), (5, 4, r"V\s*\.?\s*L\s*\.?\s*D\s*\.?\s*L"), (5, 3, r"\bL\s*\.?\s*D\s*\.?\s*L\b"),
         (5, 2, r"\bH\s*\.?\s*D\s*\.?\s*L\b"), (5, 1, r"TRIGLY"), (5, 0, r"CHOLESTEROL|TOTAL\s+LIPIDS|LIPID"),
         (4, 0, r"BILIRUBIN"), (4, 1, r"S\W*G\W*O\W*T\b|\bAST\b"), (4, 2, r"S\W*G\W*P\W*T\b|\bALT\b"), (4, 3, r"ALKALINE|\bALP\b"), (4, 4, r"\bG\W*G\W*T\W*P?\b|GAMMA"),
         (4, 5, r"PROTEIN"), (4, 6, r"ALBUMIN"), (4, 7, r"GLOBULIN"), (4, 8, r"\bA\s*/\s*G\b"),
         (3, 0, r"UREA|\bBUN\b"), (3, 1, r"CREATININE"), (3, 2, r"URIC"), (3, 3, r"CALCIUM"), (3, 4, r"PHOSPH"), (3, 5, r"SODIUM"), (3, 6, r"POTASSIUM"), (3, 7, r"CHLORIDE"),
         (1, 0, r"HA?EMOGRAM|\bCBC\b|HA?EMOGLOBIN\b|\bHB\b"), (1, 2, r"DIFFERENTIAL|\bDLC\b|NEUTRO|LYMPHO|MONOCYTE|EOSINO|BASOPHIL"),
         (1, 1, r"LEU[CK]OCYTE|\bTLC\b|\bWBC\b"), (1, 3, r"PLATELET"), (1, 4, r"\bRBC\b|\bPCV\b|HA?EMATOCRIT|\bMCV\b|\bMCHC?\b|\bRDW|RED\s+CELL"),
         (1, 5, r"\bESR\b|SEDIMENTATION"), (1, 6, r"BLOOD\s+PICTURE|\bGBP\b|PERIPHERAL"), (1, None, "c:G01S01"), (1, None, "c:G01S05"))
IN_ORDER = ("Hb, TLC, DLC, platelets, red cell indices, ESR, GBP", "fasting sugar, PP or random sugar, HbA1c", "urea, creatinine, uric acid, calcium, phosphorus, sodium, potassium, chloride",
            "bilirubin, SGOT, SGPT, ALP, GGT, proteins, albumin, globulin, A/G", "cholesterol, triglycerides, HDL, LDL, VLDL, the ratios", "T3, T4, TSH",
            "B12, Vitamin D, iron, ferritin, folic acid", "CRP, RA factor, ASO, anti-CCP", "physical, chemical, microscopic, then stool")


def place(code, name):
    """-> (section, place or None) or (None, None) where the agreed order says nothing of the test (its interpretation line, a test outside the nine)"""
    n = norm(name).upper()
    if not n or "INTERPRETATION" in n:
        return None, None
    for sec, pos, rule in ORDER:
        if rule.startswith("c:"):
            if str(code).startswith(rule[2:]):
                return sec, pos
        elif re.search(rule, n):
            return sec, pos
    return None, None


# ---------------------------------------------------------------------------------------------- Labmate's own list, as lab.db holds it
def _has(c, t):
    return bool(c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (t,)).fetchone())


def _lc(d):
    return dict((str(k).lower(), v) for k, v in (d or {}).items())


def _yes(v):
    return str(v or "").strip().lower() in ("1", "-1", "true", "yes", "y")


def notes(c):
    """[{cid, code, name, kind, auto, inprof, text}] -- Labmate's TestComment rows as lab_masters.py read them into lm_master"""
    if not _has(c, "lm_master"):
        return []
    out = []
    for (row,) in c.execute("SELECT row FROM lm_master WHERE lower(tbl)='testcomment' ORDER BY i"):
        try:
            r = _lc(json.loads(row or "{}"))
        except ValueError:
            continue
        code = "%s%s%s" % (norm(r.get("gcode")), norm(r.get("subgroup")), norm(r.get("testcode")))
        if not code:
            continue
        out.append({"cid": norm(r.get("id")) or norm(r.get("commentname")), "code": code, "name": norm(r.get("commentname")) or "(no name)",
                    "kind": norm(r.get("commenttype")), "auto": _yes(r.get("printyn")), "inprof": _yes(r.get("printinprofileyn")), "text": rtf_text(r.get("commentdetails"))})
    return out


def codes(c):
    """{code: (name, kind, off)} from lab_codes.py's lm_code; {code: bills in a year} from lm_code_use"""
    nm, use = {}, {}
    if _has(c, "lm_code"):
        for code, name, kind, off in c.execute("SELECT code, name, kind, off FROM lm_code"):
            nm[code] = (norm(name), kind or "", bool(off))
    if _has(c, "lm_code_use"):
        for code, n in c.execute("SELECT code, bills_365 FROM lm_code_use"):
            use[code] = int(n or 0)
    return nm, use


def tree(c):
    """{package: [members in Labmate's order]}"""
    t = {}
    if _has(c, "lm_pack"):
        for pk, _pos, mem in c.execute("SELECT pack, pos, member FROM lm_pack ORDER BY pack, pos"):
            if mem:
                t.setdefault(pk, []).append(mem)
    return t


def flat(pk, t, via=None, seen=None):
    """[(code, the block it sits in)] -- the package's tests in its order, a block inside it opened in place"""
    seen, out = set(seen or ()) | {pk}, []
    for m in t.get(pk, ()):
        if m in t and m not in seen:
            out += flat(m, t, m, seen)
        elif m not in seen:
            out.append((m, via or pk))
    return out


def agreed(c, t):
    """[(code)] -- the Labmate packages of our agreed list, as the For Labmate page finds them (his checked MKA sets, NK's agreed packages, the blocks inside them)"""
    out = []
    try:
        import lab_labmate as LL                                           # noqa: PLC0415
        import lab_master as LM                                            # noqa: PLC0415
        M = LM.master(c)
        m5 = M["m5"]
        for d in m5["mka"]:
            if d.get("lm") and d.get("verified"):
                out.append(str(d["lm"]["code"]))
        for d in m5["m"]["pkgs"]:
            code = LL.PACK_AT.get(d["key"], (str((d.get("lm") or {}).get("code") or ""), None))[0]
            if d.get("agreed") and code.startswith("G00S05"):
                out.append(code)
        out += [p[3:] for p in LL.PANELS]
    except Exception as ex:                                                # noqa: BLE001 -- the list is not to be had: every package Labmate holds is looked at
        print("lab_report_check: the agreed list is not read (%s); every package is looked at" % type(ex).__name__, file=sys.stderr)
        out = sorted(k for k in t if k.startswith("G00"))
    return [k for k in dict.fromkeys(out) if k in t]


def order_findings(seq, nm):
    """[(code, name, after code, after name, section, what)] -- a test that stands after one the agreed order puts later"""
    out, done, best = [], set(), None
    for code, _via in seq:
        sec, pos = place(code, nm.get(code, ("",))[0])
        if sec is None:
            continue
        if best and (best[0] > sec or (best[0] == sec and pos is not None and best[1] is not None and best[1] > pos)) and code not in done:
            done.add(code)
            where = "in %s, before %s" % (SECTIONS[sec - 1], best[3]) if best[0] == sec else "%s comes before %s" % (SECTIONS[sec - 1], SECTIONS[best[0] - 1])
            out.append((code, nm.get(code, (code,))[0], best[2], best[3], SECTIONS[sec - 1], where))
        if not best or (sec, -1 if pos is None else pos) > (best[0], -1 if best[1] is None else best[1]):
            best = (sec, pos, code, nm.get(code, (code,))[0])
    return out


def _fixes(c):
    c.execute(SCHEMA)
    rows = c.execute("SELECT id, code, cid, cname, now_md5, proposed, by_whom, at, ok_by, ok_at, state FROM lab_note_fix WHERE state IN ('proposed', 'approved') ORDER BY id").fetchall()
    k = ("id", "code", "cid", "cname", "now_md5", "proposed", "by", "at", "ok_by", "ok_at", "state")
    return dict(((r[1], r[2]), dict(zip(k, r))) for r in rows)


def model(c):
    """everything the page draws: our packages' notes with their findings and fixes, the order of every agreed package, the other notes counted"""
    nm, use = codes(c)
    t = tree(c)
    packs = agreed(c, t)
    ours, where = [], {}
    for pk in packs:
        for code, _via in flat(pk, t):
            where.setdefault(code, []).append(pk)
    fx = _fixes(c)
    all_notes = notes(c)
    for n in all_notes:
        if n["code"] not in where:
            continue
        f, sug = check(n["text"])
        fix = fx.get((n["code"], n["cid"]))
        st = None
        if fix:
            if fix["state"] == "approved" and md5(fix["proposed"]) == md5(n["text"]):
                st = "done"
            elif fix["now_md5"] and fix["now_md5"] != md5(n["text"]):
                st = "changed"
            else:
                st = fix["state"]
        off = nm.get(n["code"], ("", "", False))[2]
        ours.append(dict(n, tname=nm.get(n["code"], (n["code"],))[0], packs=sorted(set("%s %s" % (nm.get(k, ("",))[0], k) for k in where[n["code"]])), use=use.get(n["code"], 0), find=f, sug=sug, fix=fix, st=st, off=off))
    ours.sort(key=lambda x: (not (x["find"] or x["fix"]), not x["auto"], -x["use"], x["code"], x["name"]))
    order = []
    for pk in packs:
        seq = flat(pk, t)
        order.append({"code": pk, "name": nm.get(pk, (pk,))[0], "n": len(seq), "bad": order_findings(seq, nm)})
    others = [n for n in all_notes if n["code"] not in where]
    return {"notes": ours, "order": order, "others": len(others), "all": len(all_notes), "auto": sum(1 for n in all_notes if n["auto"]),
            "packs": len(packs), "asof": _asof(c)}


def _asof(c):
    try:
        r = c.execute("SELECT v FROM lm_master_meta WHERE k='asof'").fetchone()
        return r[0] if r else ""
    except Exception:                                                      # noqa: BLE001
        return ""


def to_type(c):
    """the approved notes Labmate does not show yet: [(code, test name, note name, the approved text)]"""
    m = model(c)
    return [(n["code"], n["tname"], n["name"], n["fix"]["proposed"]) for n in m["notes"] if n["st"] == "approved"]


# ---------------------------------------------------------------------------------------------- the pages
CSS = (".rc td,.rc th{padding:8px 6px;border-bottom:1px solid #C5D2CD;text-align:left;vertical-align:top;font-size:14px}.rc{width:100%;border-collapse:collapse}.rc th{font-size:13px}"
       ".rc small{display:block;color:#2C3A36;font-size:12px;font-weight:600}.ntx{white-space:pre-wrap;font:500 13px/1.45 inherit;background:#F4F7F6;border-radius:8px;padding:8px;margin:6px 0}"
       ".nta{width:100%;min-height:120px;border:1px solid #7C8F88;border-radius:9px;padding:8px;font:500 13px/1.45 inherit;box-sizing:border-box}.fd{color:#8A3B12;font-weight:600}"
       ".cd2{font-style:normal;font-size:12px;font-weight:700;color:#073F3F;background:#E2F1F0;border-radius:5px;padding:1px 5px;white-space:nowrap}.pl{margin-bottom:8px;line-height:1.5}"
       ".big{display:flex;gap:8px;flex-wrap:wrap;margin-top:6px}.big .kbt{flex:1 1 150px;min-height:46px}.okb{color:#0F5132;font-weight:700}.stb{display:inline-block;border-radius:6px;padding:1px 7px;font-size:12px;font-weight:700;background:#E2F1F0;color:#073F3F}")
SCR = r"""
function nf(el,act){var i=el.getAttribute('data-i'),t=document.getElementById('p'+i);el.disabled=true;
 fetch('%DO%',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify({act:act,code:el.getAttribute('data-code'),cid:el.getAttribute('data-cid'),text:t?t.value:''})})
 .then(function(r){return r.json()}).then(function(j){if(j.ok){location.reload()}else{alert(j.error||'Not saved.');el.disabled=false}}).catch(function(){alert('Not saved: no connection.');el.disabled=false})}
""".replace("%DO%", DO)


def _st_word(st):
    return {"proposed": "Proposed \u00b7 waits for Dr Bhawna's OK", "approved": "Approved \u00b7 support types it into Labmate", "done": "Done: Labmate shows it",
            "changed": "Labmate's note changed since the proposal: look again"}.get(st, "")


def page(c, u):
    m, can = model(c), LT.may_set(u)
    tc = lambda k, n: "%s <i class='cd2'>%s</i>" % (esc(n), esc(k))       # noqa: E731
    nfind = sum(1 for n in m["notes"] if n["find"] and n["st"] not in ("done",))
    nbad = sum(len(p["bad"]) for p in m["order"])
    h = ("<div class='cd'><div class='kl'>From Labmate's own list (read <b>%s</b>): %d saved notes, %d of them print by themselves. %d are on the tests of our %d agreed"
         " packages; %d of those have a finding. The order of the packages: %d to look at. No print is needed for these; the TEST prints (next) confirm them.</div></div>") % (
        esc(LK.when(J.parse_t(m["asof"]))) if J.parse_t(m["asof"]) else "not yet", m["all"], m["auto"], len(m["notes"]), m["packs"], nfind, nbad)
    rows = []
    for i, n in enumerate(m["notes"]):
        fix = n["fix"] or {}
        txt = fix.get("proposed") if fix and n["st"] in ("proposed", "approved", "changed") else (n["sug"] or n["text"])
        act = ""
        if can and n["st"] != "done":
            act = "<textarea class='nta' id='p%d' aria-label='The wording'>%s</textarea><div class='big'>" % (i, esc(txt))
            dat = "data-i='%d' data-code='%s' data-cid='%s'" % (i, esc(n["code"]), esc(n["cid"]))
            act += "<button type='button' class='kbt' %s onclick=\"nf(this,'propose')\">Save as the proposed wording</button>" % dat
            if fix and n["st"] in ("proposed", "changed"):
                act += "<button type='button' class='kbt gn' %s onclick=\"nf(this,'approve')\">OK this wording</button>" % dat
            if fix:
                act += "<button type='button' class='kbt' %s onclick=\"nf(this,'drop')\">Take the proposal back</button>" % dat
            act += "</div>"
            if not n["find"] and not fix:
                act = "<details class='kf'><summary><span>Change the wording</span><i>Show</i></summary>%s</details>" % act
        f = "".join("<div class='fd'>%s</div>" % esc(w) for _k, w in n["find"]) or "<div class='okb'>No finding</div>"
        rows.append("<tr><td style='width:30%%'><b>%s</b><small>%s \u00b7 %s%s \u00b7 %d bills in a year%s</small><small>In: %s</small></td><td>%s%s%s"
                    "<details><summary>Labmate's note now</summary><div class='ntx'>%s</div></details>%s</td></tr>" % (
                        tc(n["code"], n["tname"]), esc(n["name"]), "prints by itself" if n["auto"] else "chosen by the staff", " \u00b7 also inside packages" if n["inprof"] else "",
                        n["use"], " \u00b7 this code is marked not in use" if n["off"] else "", esc(", ".join(n["packs"])), f,
                        "<div><span class='stb'>%s</span>%s</div>" % (esc(_st_word(n["st"])), esc(" \u00b7 by %s" % fix.get("ok_by") if fix.get("ok_by") else " \u00b7 by %s" % fix.get("by") if fix else "")) if n["st"] else "",
                        "", esc(n["text"]), act))
    h += ("<h2>D \u00b7 Notes printed with the report \u00b7 %d</h2><div class='cd'><div class='kl'>Labmate's own note under each test of our packages. A note is put right once in"
          " Labmate and every package with that test is mended. Spelling and spacing are suggested by the server; wording that changes the meaning is Dr Bhawna's."
          " Once she OKs it, it goes to the For Labmate page for support, and leaves by itself when Labmate shows it.</div>"
          "<table class='rc'><tr><th>Test \u00b7 note</th><th>Finding \u00b7 wording</th></tr>%s</table></div>") % (len(m["notes"]), "".join(rows) or "<tr><td colspan='2'>No note on our packages' tests.</td></tr>")
    ob = []
    for p in m["order"]:
        if p["bad"]:
            ob.append("<tr><td style='width:30%%'>%s<small>%d tests</small></td><td>%s</td></tr>" % (tc(p["code"], p["name"]), p["n"], "".join(
                "<div class='pl'><b>%s</b> <i class='cd2'>%s</i> stands after %s <i class='cd2'>%s</i><small>%s</small></div>" % (esc(nm_), esc(k), esc(an), esc(ak), esc(w)) for k, nm_, ak, an, _s, w in p["bad"])))
        else:
            ob.append("<tr><td style='width:30%%'>%s<small>%d tests</small></td><td class='okb'>In the agreed order</td></tr>" % (tc(p["code"], p["name"]), p["n"]))
    h += ("<h2>E \u00b7 Order of the tests \u00b7 %d to look at</h2><div class='cd'><div class='kl'>Each agreed package as Labmate's list holds its tests, against the agreed order."
          " Labmate may print in an order of its own: the TEST print shows what really prints, and only then does a line go to support.</div><table class='rc'>%s</table>"
          "<details class='kf'><summary><span>The agreed order</span><i>Show</i></summary><div class='kl'>%s</div></details></div>") % (
        nbad, "".join(ob) or "<tr><td>No agreed package found in Labmate's list.</td></tr>",
        "".join("<div class='pl'><b>%d \u00b7 %s</b><small>%s</small></div>" % (i + 1, esc(s), esc(w)) for i, (s, w) in enumerate(zip(SECTIONS, IN_ORDER))))
    h += "<div class='kl'>Other notes in Labmate, on tests outside our packages: %d. They are looked at when those tests join a package.</div>" % m["others"]
    h += ("<h2>The TEST patient run</h2><div class='cd'><div class='kl'>Each agreed package typed once on a patient named TEST, from a sheet of values made for it:"
          " the server checks the lines Labmate made (missing, extra, twice, a value in the wrong row, unit, range).</div><div class='big'>"
          "<a class='kbt' href='%s/testrun'>Open the TEST patient run</a></div></div>") % PAGE                                           # S1602
    r = W.shell("Report fixes \u2014 NK Pathology", LS.header("Report fixes", back=LT.BASE + "/labmate") + "<div class='bd'>%s</div>" % h, 200, "en")
    r.set_data(r.get_data(as_text=True).replace("</style>", LT.PCSS + CSS + "</style>", 1).replace("</script>", SCR + "</script>", 1))
    return r


def labmate_card(c, u):
    """S1595: the card on the For Labmate page -- the notes Dr Bhawna OK'd, each in full, for support to type into Labmate; and the way to the Report fixes"""
    try:
        rows = to_type(c)
    except Exception as ex:                                                # noqa: BLE001
        print("lab_report_check: the card is not drawn (%s)" % type(ex).__name__, file=sys.stderr)
        return ""
    h = ""
    if rows:
        h += ("<h2>Notes to change in Labmate \u00b7 %d</h2><div class='cd'><div class='kl'>Open the test in Labmate, then its saved note of this name, and put this text in its"
              " place, exactly. The line leaves by itself when Labmate shows it.</div><table class='lt'>%s</table></div>") % (len(rows), "".join(
            "<tr><td style='width:34%%'><b>%s</b> <i class='cd2'>%s</i><small>Note: %s</small></td><td><textarea class='msgt' readonly aria-label='The new text'>%s</textarea></td></tr>" % (
                esc(tn), esc(k), esc(cn), esc(tx)) for k, tn, cn, tx in rows))
    if LT.may_set(u):
        h += "<div class='kl'><a href='%s'>Report fixes: the notes and the order of our packages</a></div>" % PAGE
    return h


def do():
    u = LS.user()
    j = request.get_json(silent=True) if request.is_json else None
    if not isinstance(j, dict):
        return jsonify(ok=False, error="JSON only"), 415
    if not LT.may_set(u):
        return jsonify(ok=False, error="This is not for this login."), 403
    act, code, cid, text = str(j.get("act") or ""), str(j.get("code") or "")[:20], str(j.get("cid") or "")[:80], str(j.get("text") or "")
    if act not in ("propose", "approve", "drop"):
        return jsonify(ok=False, error="Unknown action."), 400
    c = J.con()
    try:
        c.execute(SCHEMA)
        n = [x for x in notes(c) if x["code"] == code and x["cid"] == cid]
        if not n:
            return jsonify(ok=False, error="That note is not in Labmate's list any more. Please open the page again."), 400
        n, now = n[0], dt.datetime.now(IST).strftime("%Y-%m-%d %H:%M:%S")
        cur = c.execute("SELECT id, proposed, state FROM lab_note_fix WHERE code=? AND cid=? AND state IN ('proposed', 'approved') ORDER BY id DESC LIMIT 1", (code, cid)).fetchone()
        if act == "propose":
            if not norm(text):
                return jsonify(ok=False, error="The wording is empty."), 400
            if len(text) > MAXT:
                return jsonify(ok=False, error="The wording is too long."), 400
            if md5(text) == md5(n["text"]):
                return jsonify(ok=False, error="That is Labmate's note as it is now: nothing to change."), 400
            if cur:
                c.execute("UPDATE lab_note_fix SET state='replaced' WHERE id=?", (cur[0],))
            c.execute("INSERT INTO lab_note_fix (code, cid, cname, now_md5, proposed, by_whom, at, state) VALUES (?,?,?,?,?,?,?,'proposed')",
                      (code, cid, n["name"], md5(n["text"]), text.replace("\r\n", "\n"), u, now))
        elif act == "approve":
            if not cur:
                return jsonify(ok=False, error="There is no proposal to OK."), 400
            if norm(text) and md5(text) != md5(cur[1]):
                return jsonify(ok=False, error="The wording on the screen is not the one saved: save it first, then OK it."), 400
            c.execute("UPDATE lab_note_fix SET state='approved', ok_by=?, ok_at=?, now_md5=? WHERE id=?", (u, now, md5(n["text"]), cur[0]))
        else:
            if not cur:
                return jsonify(ok=False, error="There is no proposal to take back."), 400
            c.execute("UPDATE lab_note_fix SET state='dropped', ok_by=?, ok_at=? WHERE id=?", (u, now, cur[0]))
        c.commit()
        return jsonify(ok=True)
    finally:
        c.close()


def attach(bp, fin_db_getter=None):
    """Called by lab_door.py, after lab_labmate."""
    if LS._fin_db is None and fin_db_getter is not None:
        LS._fin_db = fin_db_getter
    ok = lambda u: LT.may(u, "labmate")                                    # noqa: E731
    bp.add_url_rule(PAGE, "s1595_page", LT.frame(page, "Report fixes", ok))
    bp.add_url_rule(DO, "s1595_do", do, methods=["POST"])
    return bp

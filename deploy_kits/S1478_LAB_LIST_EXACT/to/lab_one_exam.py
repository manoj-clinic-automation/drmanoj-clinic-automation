# -*- coding: utf-8 -*-
"""lab_one_exam.py -- S1466_LAB_URINE_RM (NK Pathology, session 734, 18-Dec-2026). His 14:00: 'PHYSICAL EXAMINATION, CHEMICAL EXAMINATION, MICROSCOPIC
EXAMINATION this is Urine RM test, so should display in apps like this'. Labmate keeps one urine test as three parts (G03S01, S02, S03; in its log UR/M, C, M),
and writes the three parts on the bill. Every page of ours now names them once. The same for stool, semen and the body fluids.
+ S1469_LAB_RIGHT_TEST (his 15:51, the same day): HbA1c for GLYCOSYLATED HAEMOGLOBIN; bilirubin total, direct and indirect come together: Bil; a test
booked in Labmate under another test's name is shown as what it is (fixes / set_fix: our own lab_event 'test_is', the bill in Labmate stays as it is).
+ S1471_LAB_CARD_NAMES (his 16:39, the same day): FSH, LH, E2, CBC and every other test in use by its short name on the patients' cards (CARD, card).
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
CSF = re.compile(r"^\s*MACROSCOPIC\s*$", re.I)                             # G17S01: Labmate books the whole CSF examination under the name of its first part
A1C = re.compile(r"GLYCOS?[YI]LATED|^\s*HB\s*A1\s*C\b", re.I)


def say(name):
    """A test's everyday name, where his own word replaces Labmate's."""
    if CSF.match(str(name or "")):                                         # S1478
        return "CSF examination"
    return "HbA1c" if A1C.search(str(name or "")) else name


# Labmate's name -> the name on a patient's card, the statement and a booking. Met by the name, never by a code (F-2273): a code read wrongly names another test.
_CARD = """
COMPLETE HAEMOGRAM=CBC | HAEMOGLOBIN=Hb | TOTAL LEUCOCYTIC COUNT=TLC | TOTAL LEUCOCYTE COUNT=TLC | DIFFERENTIAL LEUCOCYTE COUNT=DLC | PLATELET COUNT=Platelets | M C H=MCH | M C H C=MCHC | M C V=MCV | HCT=HCT
R B C COUNT=RBC | RETICULOCYTE COUNT=Retic | ABSOLUTE EOSINOPHIL COUNT=AEC | ESR (WGN)=ESR (WGN) | ESR (WINTROBE)=ESR (Wintrobe) | GENERAL BLOOD PICTURE=GBP | HAEMOPARASITE DETECTION BY QBC=MP (QBC)
MALARIA ANTIGEN DETECTION TEST=Malaria card | MALARIA PARASITE=MP | BLEEDING TIME=BT | CLOTTING TIME=CT | PROTHROMBIN TIME=PT | PTTK=PTTK | INDIRECT COOMBS TEST=ICT | BLOOD GROUP (ABO)=Blood group | RHTYPING=Rh
BLOOD GROUP & RH TYPING=Blood group + Rh | TOTAL IRON BINDING CAPACITY=TIBC | HB,TLC,DLC,ESR=Hb, TLC, DLC, ESR | HB,TLC,DLC=Hb, TLC, DLC | HB,TLC=Hb, TLC | TLC.DLC=TLC, DLC
BLOOD SUGAR RANDOM=Sugar R | BLOOD SUGAR FASTING=Sugar F | BLOOD SUGAR PP=Sugar PP | GLUCOSE CONSUMPTION TEST=GCT | GLUCOSE TOLERANCE TEST (GTT)=GTT | SERUM CREATININE=Creatinine | BLOOD UREA=Urea
BLOOD UREA NITROGEN (BUN)=BUN | SERUM URIC ACID=Uric acid | S.G.P.T=SGPT | S.G.O.T=SGOT | ALKALINE PHOSPHATASE=ALP | TOTAL BILIRUBIN=Bil total | DIRECT BILIRUBIN=Bil direct | INDIRECT BILIRUBIN=Bil indirect
SERUM SODIUM=Na | SERUM POTASSIUM=K | SERUM IONIC CALCIUM=Ionic Ca | SERUM CALCIUM=Calcium | SERUM PHOSPHORUS=Phosphorus | SERUM MAGNESIUM=Magnesium | SERUM CHOLESTEROL=Cholesterol | SERUM TRIGLYCERIDES=TG
HDL CHOLESTEROL (DIRECT)=HDL | L D L CHOLESTEROL=LDL | V L D L=VLDL | TOTAL LIPIDS=Total lipids | SERUM AMYLASE=Amylase | SERUM LIPASE=Lipase | SERUM ALBUMIN=Albumin | SERUM GLOBULIN=Globulin | TOTAL PROTEINS=Protein
G G T P=GGT | ADA=ADA | SERUM IRON=Iron | C.P.K.=CPK | CPK-MB=CPK-MB | TROPONIN-T TEST=Trop T | TROPONIN-I TEST=Trop I | INSULIN (F)=Insulin F | CCP ANTIBODIES=Anti CCP
LIVER FUNCTION TEST=LFT | LIVER FUNCTION TESTS - LFT=LFT | KIDNEY FUNCTION TEST=KFT | KIDNEY FUNCTION TESTS=KFT | KIDNEY FUNCTION TESTS - KFT=KFT | LIPID PROFILE=Lipid profile
C-REACTIVE PROTEIN (QUANTITATIVE)=CRP | R.A.FACTOR (QUANTITATIVE)=RA factor | A.S.O (QUALITATIVE)=ASO | ANTINUCLEAR ANTIBODIES (IFA)=ANA | AUSTRALIA ANTIGEN (HBSAG)=HBsAg | HEPATITIS B SURFACE ANTIGEN=HBsAg
ANTI HCV=Anti HCV | HIV (AIDS) ANTIBODY I & II=HIV | V.D.R.L.=VDRL | WIDAL TEST=Widal | TYPHIDOT (IGG & IGM)=Typhidot | TYPHIDOT IGM=Typhidot IgM | DENGUE ANTIBODY AND NS1 ANTIGEN TEST=Dengue
MONTOUX TEST(A)=Mantoux (A) | MONTOUX TEST (C)=Mantoux (C) | HLA - B - 27 PCR=HLA B27 | PROSTATIC SPECIFIC ANTIGEN=PSA | CA 125 OVARIAN CA MARKER=CA 125 | HPV (HUMAN PAPILLOMA VIRUS) QUALITATIVE=HPV
THYROID STIMULATING HORMONE (TSH)=TSH | T.S.H.=TSH | THYROID PROFILE=T3 T4 TSH | FREE THYROID PROFILE=FT3 FT4 TSH | VITAMIN D=Vit D | VIT B12=Vit B12 | BETA HCG=Beta HCG | FOLLICLE STIMULATING HORMONE=FSH | LUTEINIZING HORMONE=LH
SERUM PROLACTIN LEVEL=PRL | SERUM ESTRADIOL LEVEL (E2)=E2 | SERUM PROGESTERONE LEVEL=Progesterone
URINE CULTURE AND SENSITIVITY REPORT=Urine culture | PUS CULTURE AND SENSITIVITY REPORT=Pus culture | SPUTUM CULTURE AND SENSITIVITY REPORT=Sputum culture | STOOL CULTURE AND SENSITIVITY REPORT=Stool culture
SEMEN CULTURE AND SENSITIVITY REPORT=Semen culture | VAGINAL SWAB CULTURE& SENSITIVITY REPORT=Vaginal swab culture | SYNOVIAL FLUID CULTURE AND SENSITIVITY=Synovial culture | ASCITIC FLUID CULTURE=Ascitic culture
BLOOD CULTURE=Blood culture | PUS CULTURE=Pus culture | URINE FOR PREGNANCY TEST=UPT | KETONE BODIES / ACETONE=Urine ketone | BILE SALTS=Urine bile salts | BILE PIGMENT=Urine bile pigment | URINE SUGAR RANDOM=Urine sugar
MICROALBUMINURIA=Microalbumin | URINE FOR MICRO ALBUMIN=Microalbumin | ALBUMIN CREATNINE RATIO=ACR | ALBUMIN CREATININE RATIO=ACR | URINARY CREATININE=Urine creatinine | URINE EXAMINATION REPORT=Urine R/M | STOOL EXAMINATION REPORT=Stool R/M
SEMEN ANALYSIS REPORT=Semen analysis | SPUTUM FOR A.F.B.=Sputum AFB | SPUTUM FOR GRAM STAIN=Sputum Gram stain | GRAM'S STAIN=Gram stain | GRAM STAIN=Fluid Gram stain | SMEAR FOR GRAM STAIN=Smear Gram stain
ASCITIC FLUID=Ascitic fluid | PLEURAL FLUID=Pleural fluid | PLEURAL FLUID EXAMINATION REPORT=Pleural fluid | SYNOVIAL FLUID=Synovial fluid | AFB IN FLUID=Fluid AFB | FLUID CYTOLOGY=Fluid cytology | MALIGNANT CELLS(ONLY)=Malignant cells
WET FILM FOR TV AND CANDIDA=Wet film (TV, Candida) | VAGINAL SMEAR DIR.&GRAM STAIN=Vaginal smear + Gram | PAP SMEAR REPORT=PAP smear
"""


def _k(s):
    return re.sub(r"[^A-Z0-9]", "", str(s or "").upper())


CARD = dict((_k(x.split("=", 1)[0]), x.split("=", 1)[1].strip()) for ln in _CARD.strip().split("\n") for x in ln.split(" | "))


def tidy(name):
    """A test with no short name: Labmate's own, without its REPORT."""
    return re.sub(r"(?i)\s+REPORT\s*$", "", name) if isinstance(name, str) and len(name) > 10 else name


def card(name, code=None):
    """The name on a patient's card: what he wrote on 'Card names' (lab_names, S1472), else the suggestion, else Labmate's own."""
    n = say(name)
    try:
        import lab_names as N                                              # noqa: PLC0415
        return N.card(n, code)
    except Exception:                                                      # noqa: BLE001 -- a card never falls with the list of names
        return CARD.get(_k(n)) or tidy(n)


class Said(str):
    """A name as a card shows it, with the name it is judged by (which lab, whose report, the hours) beside it: S1472."""
    lab = ""

    def __new__(cls, shown, lab=""):
        o = str.__new__(cls, shown)
        o.lab = str(lab or shown)
        return o


def own(name):
    """Labmate's name of a test, whatever the card calls it."""
    return getattr(name, "lab", "") or name


def said(name, code=None):
    return Said(card(name, code) or "", name or "")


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

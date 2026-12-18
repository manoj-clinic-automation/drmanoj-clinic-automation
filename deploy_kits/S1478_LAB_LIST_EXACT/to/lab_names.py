# -*- coding: utf-8 -*-
"""lab_names.py -- S1472_LAB_NAMES_PAGE (NK Pathology, session 734, 18-Dec-2026). His 16:57: 'Make a list, add to rates module, where it's in tabular format, full name column,
your suggestion, and I can edit names, uncheck any from default all checked'; 16:58: 'we have our own lists now'; 16:59, one list for everyone, Dr Bhawna's cards too: 'Yes'.

  /finance/lab/tests/names   our own test list (lab_test_list): the full name, the name on a card, a tick. Him and Dr Bhawna.
A name is shown on the patients' cards, the reports, the day statement, the bookings and Dr Bhawna's pages. It is display only: rates, hours, the lab a test goes to and whose report it
is are judged on Labmate's own name, which stays with the test (lab_one_exam.Said). What he writes is a line of lab_answer (kind m_card), the latest stands, nothing is deleted.
A test booked in Labmate that is not on our list comes to the top of the page. Labmate is never written.
S1478 (his 'for CSF, I take your suggestion', 18-Dec-2026): Labmate's MACROSCOPIC (G17S01) is the CSF examination, CSF R/M on a card; Labmate's second names of 16 more tests are known."""
import json
import os
import re
import sqlite3
import sys
import time

from flask import jsonify, request

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import lab_one_exam as X                                                   # noqa: E402
import lab_test_list as TL                                                 # noqa: E402

KIT = "S1472_LAB_NAMES_PAGE"
PAGE, DO = "/finance/lab/tests/names", "/finance/lab/tests/names/do"
MOST = 24                                                                  # letters a name on a card may have
BIL3 = "c:bil"                                                             # total, direct and indirect together: one word on a card
# our test's id = the names Labmate has for it (as lab_one_exam.CARD writes them); NAME@CODE where Labmate gives two tests one name
_LM = """
lm:G00S01T09=COMPLETE HAEMOGRAM|hb=HAEMOGLOBIN|tlc=TOTAL LEUCOCYTIC COUNT;TOTAL LEUCOCYTE COUNT|lm:G01S05=DIFFERENTIAL LEUCOCYTE COUNT|lm:G00S01T21=TLC.DLC|lm:G00S01T16=HB,TLC|lm:G00S01T10=HB,TLC,DLC
lm:G00S01T08=HB,TLC,DLC,ESR|esr=ESR (WINTROBE)|lm:G01S01T12=ESR (WGN)|pcv=HCT|trbc=R B C COUNT|lm:G01S03T14=M C V|lm:G01S03T16=M C H|lm:G01S03T15=M C H C|platelet count=PLATELET COUNT
absolute eosinophil count=ABSOLUTE EOSINOPHIL COUNT|reticulocyte count=RETICULOCYTE COUNT|lm:G01S01T29=GENERAL BLOOD PICTURE|mp=MALARIA PARASITE|lm:G11S02T01=HAEMOPARASITE DETECTION BY QBC
lm:G08S02T19=MALARIA ANTIGEN DETECTION TEST|lm:G01S01T26=BLEEDING TIME|lm:G01S01T28=CLOTTING TIME|p t prothrombin time=PROTHROMBIN TIME|lm:G01S03T24=PTTK|lm:G00S01T27=BLOOD GROUP & RH TYPING
lm:G01S01T20=BLOOD GROUP (ABO)|lm:G01S01T21=RHTYPING|coomb s test indirect=INDIRECT COOMBS TEST|lm:G01S03T18=HBA1C;GLYCOSYLATED HAEMOGLOBIN (HBA1C)|lm:G02S01T02=BLOOD SUGAR FASTING|blood sugar pp=BLOOD SUGAR PP
lm:G02S01T06=BLOOD SUGAR RANDOM|lm:G02S04T02=GLUCOSE TOLERANCE TEST (GTT)|lm:G02S01T01=GLUCOSE CONSUMPTION TEST|urea=BLOOD UREA|lm:G02S01T30=BLOOD UREA NITROGEN (BUN)|creatinine=SERUM CREATININE
uric acid=SERUM URIC ACID|sodium=SERUM SODIUM|potassium=SERUM POTASSIUM|calcium=SERUM CALCIUM|lm:G02S01T76=SERUM IONIC CALCIUM|phosphorous=SERUM PHOSPHORUS|lm:G02S01T51=SERUM MAGNESIUM
lm:G00S06T11=KIDNEY FUNCTION TESTS;KIDNEY FUNCTION TEST;KIDNEY FUNCTION TEST - FULL|lm:G00S06T10=LIVER FUNCTION TEST|lm:G00S02T10=LIVER FUNCTION TEST@G00S02T10;LIVER FUNCTION TEST - FULL
lm:G00S02T13=KIDNEY FUNCTION TESTS - KFT|lm:G00S02T14=LIVER FUNCTION TESTS - LFT|lm:G02S01T13=TOTAL BILIRUBIN|direct bilirubin=DIRECT BILIRUBIN|indirect bilirubin=INDIRECT BILIRUBIN|sgot=S.G.O.T|sgpt=S.G.P.T
alkaline phosphatase=ALKALINE PHOSPHATASE|lm:G02S01T41=G G T P|lm:G02S01T16=TOTAL PROTEINS|lm:G02S01T17=SERUM ALBUMIN|lm:G02S01T18=SERUM GLOBULIN|lm:G00S02T08=LIPID PROFILE|cholesterol=SERUM CHOLESTEROL
triglycerides=SERUM TRIGLYCERIDES|lm:G02S02T08=HDL CHOLESTEROL (DIRECT)|lm:G02S02T10=L D L CHOLESTEROL|vldl=V L D L|total lipids=TOTAL LIPIDS|amylase=SERUM AMYLASE|lm:G02S02T23=SERUM LIPASE|cpk=C.P.K.|cpk mb=CPK-MB
lm:G02S02T04=TROPONIN-I TEST|lm:G02S02T30=TROPONIN-T TEST|lm:G02S01T61=SERUM IRON|lm:G01S01T33=TOTAL IRON BINDING CAPACITY|lm:G02S03T03=ADA|lm:G06S02T03=THYROID STIMULATING HORMONE (TSH);T.S.H.
lm:G06S02T10=THYROID PROFILE|free thyroid profile=FREE THYROID PROFILE|vitamin d=VITAMIN D|lm:G07S01T01=VIT B12|lm:G06S01T54=BETA HCG|lm:G06S01T10=SERUM PROLACTIN LEVEL|lm:G06S01T05=LUTEINIZING HORMONE
lm:G06S01T03=FOLLICLE STIMULATING HORMONE|lm:G06S01T13=SERUM ESTRADIOL LEVEL (E2)|lm:G06S01T11=SERUM PROGESTERONE LEVEL|lm:G02S02T17=INSULIN (F)|r a factor quantitative=R.A.FACTOR (QUANTITATIVE)
lm:G08S03T02=C-REACTIVE PROTEIN (QUANTITATIVE)|lm:G08S03T03=A.S.O (QUALITATIVE)|lm:G02S02T31=CCP ANTIBODIES|lm:G08S01T34=ANTINUCLEAR ANTIBODIES (IFA)|lm:G08S01T98=HLA - B - 27 PCR
lm:G08S02T13=AUSTRALIA ANTIGEN (HBSAG);HEPATITIS B SURFACE ANTIGEN|lm:G08S01T93=ANTI HCV|hiv aids=HIV (AIDS) ANTIBODY I & II|vdrl=V.D.R.L.|lm:G08S01T21=WIDAL TEST|lm:G08S02T23=TYPHIDOT (IGG & IGM)
lm:G08S02T18=TYPHIDOT IGM|lm:G08S01T20=DENGUE ANTIBODY AND NS1 ANTIGEN TEST|ppd monteaux test=MONTOUX TEST(A);MANTOUX TEST (A)|lm:G08S01T85=MONTOUX TEST (C);MANTOUX TEST (C)|lm:G08S01T51=PROSTATIC SPECIFIC ANTIGEN
lm:G08S01T90=CA 125 OVARIAN CA MARKER|lm:G08S02T35=HPV (HUMAN PAPILLOMA VIRUS) QUALITATIVE|lm:G03=URINE R/M;URINE EXAMINATION REPORT|albumin=URINE ALBUMIN;ALBUMIN@G03S02T02|lm:G03S02T03=URINE SUGAR;SUGAR@G03S02T03;URINE SUGAR RANDOM
lm:G03S05T09=KETONE BODIES / ACETONE|lm:G03S05T05=BILE SALTS|lm:G03S05T06=BILE PIGMENT|lm:G03S05T25=URINARY CREATININE|lm:G03S05T37=MICROALBUMINURIA;URINE FOR MICRO ALBUMIN|lm:G03S05T67=ALBUMIN CREATNINE RATIO;ALBUMIN CREATININE RATIO
pregnancy test=URINE FOR PREGNANCY TEST|lm:G04=STOOL R/M;STOOL EXAMINATION REPORT|urine pus sputum for c s=URINE CULTURE AND SENSITIVITY REPORT|lm:G00S03T04=BLOOD CULTURE|lm:G09S01T03=PUS CULTURE AND SENSITIVITY REPORT;PUS CULTURE
lm:G09S01T06=SPUTUM CULTURE AND SENSITIVITY REPORT|lm:G09S01T02=STOOL CULTURE AND SENSITIVITY REPORT|lm:G09S01T07=SEMEN CULTURE AND SENSITIVITY REPORT|lm:G09S01T04=VAGINAL SWAB CULTURE& SENSITIVITY REPORT
lm:G09S01T08=SYNOVIAL FLUID CULTURE AND SENSITIVITY|lm:G09S01T09=ASCITIC FLUID CULTURE|lm:G17S02T01=GRAM'S STAIN;SMEAR FOR GRAM STAIN|lm:G12S02T07=SPUTUM FOR A.F.B.|lm:G12S05T02=SPUTUM FOR GRAM STAIN
lm:G05S01T44=VAGINAL SMEAR DIR.&GRAM STAIN|lm:G05S01T01=WET FILM FOR TV AND CANDIDA|ascitic fluid=ASCITIC FLUID|pleural fluid=PLEURAL FLUID;PLEURAL FLUID EXAMINATION REPORT;PLEURAL FLUID EXAMINATION|synovial fluid=SYNOVIAL FLUID
lm:G14S06T17=AFB IN FLUID|lm:G14S06T19=GRAM STAIN|lm:G27=SEMEN ANALYSIS;SEMEN ANALYSIS REPORT|lm:G20S02T01=FNAC|lm:G05S01T27=PAP SMEAR REPORT;PAP SMEAR|x:lbc=LBC;LBC (LIQUID BASED CYTOLOGY)|lm:G14S06T10=FLUID CYTOLOGY|lm:G14S06T02=MALIGNANT CELLS(ONLY)
x:t3=T 3|x:t4=T 4 (THYROXIN)|lm:G02S01T19=A/G RATIO
c s f=MACROSCOPIC|x:ft4=FREE THYROXINE(FT4)|x:ft3=FREE TRI - IODOTYROXINE (FT3)|free thyroid profile=FREE THYROID PROFILE;THYROID PROFILE (FREE T3,T4,TSH)|ldh=L D H|x:ferritin=SERUM FERRITIN;S. FERRETIN|x:testosterone=SERUM TEST0STERONE
x:total ige=IGE LEVELS;IGE LEVEL|x:cortisol=SERUM CORTISOL LEVEL (MORNING);SERUM CORTISOL LEVEL (EVENING)|coomb s test direct=DIRECT COOMBS TEST|x:folic acid=S.FOLATE|b j proteins=BENCE JONES PROTEIN|acid phosphatase=SERUM ACID PHOSPHATASE (TOTAL)
24 hrs urinary protein=24 HOURS URINARY PROTEIN|chyle chyluria=URINE FOR CHYLURIA;URINE FOR CHYLE|hplc=HB ELECTROPHORESIS|cross matching=CROSS MATCHING REPORT|x:smear for microfilaria=P/S FOR MICROFILARIA|occult blood test=OCCULT BLOOD
x:arterial blood gas=BLOOD GAS ANALYSIS;BLOOD GAS|lm:G00S01T09=CBC|lm:G07S01T01=S.VIT.B12
"""
# a suggestion for the tests Labmate has no entry for, and the few whose word differs from lab_one_exam.CARD
_SUG = {"rh antibody titre": "Rh titre", "cross matching": "Cross match", "coomb s test direct": "DCT", "hplc": "Hb HPLC", "liver + renal function test": "LFT + KFT", "serum proteins a g ratio": "Protein, A/G", "acid phosphatase": "Acid phos.",
        "lm:G02S01T19": "A/G", "vldl": "VLDL", "x:troponin high sensitive": "Trop I (hs)", "x:nt probnp": "NT-proBNP", "iron studies": "Iron studies", "x:arterial blood gas": "ABG", "x:t3": "T3", "x:t4": "T4", "x:ft3": "FT3", "x:ft4": "FT4",
        "x:homa": "HOMA", "x:apla": "APLA", "x:total ige": "Total IgE", "x:tb gold": "TB Gold", "x:microfilaria card": "MF card", "x:smear for microfilaria": "MF smear", "corrected esr": "Corrected ESR", "albumin": "Urine albumin", "lm:G03S02T03": "Urine sugar",
        "24 hrs urinary protein": "24 h urine protein", "b j proteins": "BJ protein", "chyle chyluria": "Urine chyle", "occult blood test": "Stool OBT", "x:urine automated culture": "Urine auto culture", "x:throat swab culture": "Throat culture",
        "x:afb culture with sensitivity": "AFB culture + DST", "klb stain fungal scraping": "KOH / KLB stain", "c s f": "CSF R/M", "lm:G14S06T19": "Fluid Gram stain", "lm:G17S02T01": "Gram stain", "lm:G01S03T18": "HbA1c", "lm:G20S02T01": "FNAC", "x:lbc": "LBC",
        "lm:G03": "Urine R/M", "lm:G04": "Stool R/M", "lm:G27": "Semen analysis", "bone marrow study only": "Bone marrow", "bone marrow study + aspiration": "Bone marrow + asp.", "lm:G05S01T27": "PAP smear"}
BYNAME, BYCODE, LMN = {}, {}, {}
for _ln in _LM.strip().split("\n"):
    for _x in _ln.split("|"):
        _i, _ns = _x.split("=", 1)
        for _n in _ns.split(";"):
            _n, _, _cd = _n.partition("@")
            (BYCODE.__setitem__((X._k(_n), _cd), _i) if _cd else BYNAME.__setitem__(X._k(_n), _i))
            LMN.setdefault(_i, []).append(_n)


def _suggest(i, full):
    if i in _SUG:
        return _SUG[i]
    for n in LMN.get(i, ()):
        if X.CARD.get(X._k(n)):
            return X.CARD[X._k(n)]
    return full if len(full) <= MOST else re.sub(r"\s*\(.*\)$", "", full)[:MOST].strip()


LIST = [(x[3].split("|")[0], x[0], x[1]) for x in TL.LIST]
_at = next(k for k, r in enumerate(LIST) if r[0] == "lm:G02S01T13")
LIST.insert(_at, (BIL3, "Bilirubin: total, direct and indirect together", LIST[_at][2]))
_SUG[BIL3] = "Bil"
# our list calls these by their letters alone: written out here, so that the full name is one
_OUT = {"lm:G06S01T03": "Follicle stimulating hormone (FSH)", "lm:G06S01T05": "Luteinizing hormone (LH)", "lm:G06S02T03": "Thyroid stimulating hormone (TSH)", "x:amh": "Anti-Mullerian hormone (AMH)", "lm:G01S03T14": "Mean corpuscular volume (MCV)",
        "lm:G01S03T16": "Mean corpuscular haemoglobin (MCH)", "lm:G01S03T15": "Mean corpuscular Hb concentration (MCHC)", "lm:G01S01T33": "Total iron binding capacity (TIBC)", "lm:G02S03T03": "Adenosine deaminase (ADA)", "lm:G08S03T03": "Antistreptolysin O (ASO)",
        "lm:G08S01T51": "Prostate specific antigen (PSA)", "lm:G20S02T01": "Fine needle aspiration cytology (FNAC)", "lm:G03": "Urine routine and microscopy (R/M)", "lm:G04": "Stool routine and microscopy (R/M)", "ldh": "Lactate dehydrogenase (LDH)",
        "cpk": "Creatine phosphokinase (CPK)", "cpk mb": "Creatine phosphokinase MB (CPK-MB)", "sgot": "SGOT (AST)", "sgpt": "SGPT (ALT)", "lm:G02S01T41": "Gamma GT (GGT)", "x:t3": "Triiodothyronine (T3)", "lm:G02S02T31": "Anti CCP antibodies"}
_OURS = list(LIST)
LIST = [(i, _OUT.get(i, n), g) for i, n, g in LIST]
FULL = dict((i, n) for i, n, _g in LIST)
SUG = dict((i, _suggest(i, n)) for i, n, _g in _OURS)
for _i, _n, _g in _OURS:                                                    # our own name too: a test put right on a patient's page is named by it
    for _w in (_n, re.sub(r"\s*\(.*\)$", "", _n)):
        BYNAME.setdefault(X._k(_w), _i)

# ------------------------------------------------------------------------------------------------------------ what he wrote
_S = {"t": 0.0, "db": None, "max": -1, "d": {}}


def _read(c):
    m = c.execute("SELECT COALESCE(MAX(id), 0) FROM lab_answer WHERE kind='m_card'").fetchone()[0]
    if m != _S["max"]:
        d = {}
        for k, v in c.execute("SELECT key, value FROM lab_answer WHERE kind='m_card' ORDER BY id"):
            try:
                v = json.loads(v or "{}")
            except ValueError:
                continue
            if isinstance(v, dict):
                d[k] = v
        _S.update(max=m, d=d)


def saved(fresh=False):
    """{test id: {"n": his word or "", "on": 0 | 1}}; read again after two seconds, at once after a save in this process."""
    import lab_journey as J                                                # noqa: PLC0415
    db = J.LAB_DB
    if fresh or _S["db"] != db or time.time() - _S["t"] > 2:
        if _S["db"] != db:
            _S.update(max=-1, d={})
        _S.update(db=db, t=time.time())
        try:
            c = sqlite3.connect("file:%s?mode=ro" % db, uri=True, timeout=5)
            try:
                _read(c)
            finally:
                c.close()
        except sqlite3.Error:                                              # no such table yet: the suggestions stand
            pass
    return _S["d"]


def find(name, code=None):
    """Our test for one of Labmate's, or None."""
    k = X._k(name)
    return BYCODE.get((k, code or "")) or BYNAME.get(k) or (BIL3 if name == "Bil" else None)


def shown(i, full=None, d=None):
    s = (saved() if d is None else d).get(i) or {}
    f = full or FULL.get(i) or ""
    return (s.get("n") or SUG.get(i) or f) if s.get("on", 1) else f


def card(name, code=None):
    """The name on a card for a test as Labmate (or our own correction) names it."""
    if not name:
        return name
    i = find(name, code)
    if i:
        return shown(i)
    k = "u:" + X._k(name)
    f = X.tidy(name)
    return shown(k, f) if k in saved() else f


# ------------------------------------------------------------------------------------------------------------ the page
def unlisted(c, days=60):
    """[(id, Labmate's name)] -- what was billed in the last days under a name our list does not know."""
    import datetime as dt                                                  # noqa: PLC0415

    import lab_journey as J                                                # noqa: PLC0415
    import lab_masters_page as P                                           # noqa: PLC0415
    if not (J.has(c, "bills") and J.has(c, "bill_tests")):
        return []
    since = (dt.date.fromisoformat(J.today()) - dt.timedelta(days=days)).isoformat()
    codes = set(r[0] for r in c.execute("SELECT DISTINCT t.code FROM bill_tests t JOIN bills b ON b.source=t.source AND b.refno=t.refno WHERE b.bill_date>=? AND b.cancelled=0", (since,)))
    names, out = J.test_master(c)[0], {}
    for x in P.labmate(c)[0]:
        n, cd = J.every_day(x["name"]), x["code"]
        if cd in codes and x.get("rate") and x["kind"] != "package" and cd not in J.FEE and not X.is_part(cd[:6], names) and not (len(cd) == 9 and cd[:6] in codes) and find(n, cd) is None:
            out["u:" + X._k(n)] = X.tidy(n)
    for k in saved():
        if k.startswith("u:") and k not in out and (saved()[k].get("full") or ""):
            out[k] = saved()[k]["full"]
    return sorted(out.items(), key=lambda z: z[1])


def rows(c):
    """[{id, full, sug, n, on, group, same}] in the list's order; what is not on our list first."""
    d = saved(True)
    xs = [(i, f, "Not on our list") for i, f in unlisted(c)] + LIST
    out = []
    for i, f, g in xs:
        s = d.get(i) or {}
        sg = SUG.get(i) or f[:MOST]
        out.append({"id": i, "full": f, "sug": sg, "n": s.get("n") or sg, "on": int(s.get("on", 1)), "g": g, "new": g == "Not on our list" and not s})
    by = {}
    for r in out:
        by.setdefault(X._k(r["n"] if r["on"] else r["full"]), []).append(r)
    for r in out:
        tw = by[X._k(r["n"] if r["on"] else r["full"])]
        r["same"] = [t["full"] for t in tw if t is not r]
    return out


CSS = (".nt{width:100%;border-collapse:collapse;background:#fff;table-layout:fixed}.nt th{position:sticky;top:0;background:#E3EBE8;font-size:13px;text-align:left;padding:8px 6px;z-index:1}.nt td{padding:6px;border-bottom:1px solid #C5D2CD;vertical-align:middle;font-size:15px;font-weight:600;overflow-wrap:anywhere}"
       ".nt col.a{width:44px}.nt col.c{width:44%}.nt input[type=checkbox]{width:24px;height:24px;accent-color:#0B5F5F;margin:8px 4px}.nt input.nm{width:100%;min-height:44px;border:1px solid #7C8F88;border-radius:9px;padding:0 10px;font:700 15px inherit}"
       ".nt tr.off .nm{color:#5A6A64;background:#EEF2F0;text-decoration:line-through}.nt tr.g td{background:#D3E1DB;font-size:14px;font-weight:800;color:#073F3F}.nt small{display:block;font-size:12px;font-weight:600;color:#6B3A0A}.nt .bk{border:0;background:none;color:#0B5F5F;font:700 13px inherit;text-decoration:underline;min-height:32px;padding:0;text-align:left;cursor:pointer}"
       ".wrap{max-width:760px}.fnd{width:100%;min-height:48px;border:2px solid #0B5F5F;border-radius:10px;padding:0 12px;font-size:16px;background:#fff}.tst{position:fixed;left:50%;bottom:18px;transform:translateX(-50%);background:#073F3F;color:#fff;border-radius:9px;padding:10px 16px;font-weight:700;z-index:5}[hidden]{display:none!important}")
SCR = r"""
var R=%ROWS%;function $(i){return document.getElementById(i)}function E(s){return String(s==null?'':s).replace(/[&<>"']/g,function(c){return '&#'+c.charCodeAt(0)+';'})}
function note(r){var h='';if(r.same.length)h+='<small>Same name as '+E(r.same.join(', '))+'</small>';if(r.n!==r.sug)h+='<button type="button" class="bk" onclick="rst('+r.i+')">Back to '+E(r.sug)+'</button>';return h}
function line(r){return '<tr id="r'+r.i+'" class="'+(r.on?'':'off')+'"><td><input type="checkbox" aria-label="Use the short name of '+E(r.full)+'"'+(r.on?' checked':'')+' onchange="tik('+r.i+',this)"></td><td>'+E(r.full)+(r.new?'<small>New: please check the name</small>':'')+'</td><td><input class="nm" maxlength="%MOST%" aria-label="Name on card for '+E(r.full)+'" value="'+E(r.n)+'"'+(r.on?'':' disabled')+' onchange="nam('+r.i+',this)" onkeydown="if(event.key===\'Enter\')this.blur()"><span id="t'+r.i+'">'+note(r)+'</span></td></tr>'}
function draw(){var q=$('q').value.toLowerCase().replace(/[^a-z0-9 ]+/g,' ').trim().split(/ +/),h='',g='',k=0;R.forEach(function(r,i){r.i=i;var s=(' '+r.full+' '+r.n+' '+r.sug).toLowerCase().replace(/[^a-z0-9]+/g,' ');if(q[0]&&!q.every(function(w){return s.indexOf(' '+w)>=0}))return;
 if($('ch').checked&&r.on&&r.n===r.sug&&!r.new)return;k++;if(r.g!==g){g=r.g;h+='<tr class="g"><td colspan="3">'+E(g)+'</td></tr>'}h+=line(r)});$('bd').innerHTML=h||'<tr><td colspan="3">Nothing here by that name.</td></tr>';$('cnt').textContent=k+(k===1?' test':' tests')}
function say(t){var m=$('ts');m.textContent=t;m.hidden=false;clearTimeout(window._t);window._t=setTimeout(function(){m.hidden=true},2500)}
function save(i,b,bad){var r=R[i];b.id=r.id;b.full=r.full;fetch('%DO%',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)}).then(function(x){return x.json()}).then(function(j){if(!j.ok){alert(j.error||'Not saved.');if(bad)bad();return}
 j.rows.forEach(function(n){var o=R.filter(function(z){return z.id===n.id})[0];if(!o)return;o.n=n.n;o.on=n.on;o.same=n.same;o.new=n.new;var t=$('r'+o.i);if(t){t.className=o.on?'':'off';var f=t.querySelector('.nm');f.value=o.n;f.disabled=!o.on;t.querySelector('[type=checkbox]').checked=!!o.on;$('t'+o.i).innerHTML=note(o)}});say('Saved')}).catch(function(){alert('Not saved: no connection. Please try again.');if(bad)bad()})}
function tik(i,el){save(i,{on:el.checked?1:0},function(){el.checked=!el.checked})}
function nam(i,el){var v=el.value.trim();if(v===R[i].n){el.value=v;return}save(i,{n:v},function(){el.value=R[i].n})}
function rst(i){save(i,{n:''})}
draw();
"""


def page(c, u):
    import lab_look as LK                                                  # noqa: PLC0415
    import lab_staff as LS                                                 # noqa: PLC0415
    import lab_journey_web as W                                            # noqa: PLC0415
    rs = rows(c)
    h = ("<div class='kl'>The name a patient's card, a report, the day statement and a booking show. Ticked: the short name. Not ticked: the full name. Type over a name to change it; it shows at once.</div>"
         "<input id='q' class='fnd' type='search' autocomplete='off' placeholder='Find a test, like FSH or sugar' aria-label='Find a test' oninput='draw()'>"
         "<div style='display:flex;justify-content:space-between;align-items:center;gap:10px;font-size:14px;font-weight:700'><span id='cnt' role='status'></span><label style='display:flex;align-items:center;gap:8px;min-height:44px'><input type='checkbox' id='ch' style='width:22px;height:22px' onchange='draw()'>Only what I changed</label></div>"
         "<table class='nt'><colgroup><col class='a'><col><col class='c'></colgroup><thead><tr><th>Use</th><th>Full name</th><th>Name on card</th></tr></thead><tbody id='bd'></tbody></table><div id='ts' class='tst' role='status' hidden></div>")
    r = W.shell("Card names — NK Pathology", LS.header("Card names", back="/finance/lab/tests") + "<div class='bd'>%s</div>" % h, 200, "en")
    js = SCR.replace("%ROWS%", json.dumps(rs, ensure_ascii=False).replace("<", "\\u003c").replace("\u2028", " ").replace("\u2029", " ")).replace("%MOST%", str(MOST)).replace("%DO%", DO)
    i, t = r.get_data(as_text=True).replace("</style>", CSS + "</style>", 1), None
    t = i.index("</script>")
    r.set_data(i[:t] + js + i[t:])
    assert LK is not None
    return r


def _forget(J):
    """The kept lists of older days (lab_fast) hold the old word: made again at their next opening."""
    try:
        import lab_fast as LF                                              # noqa: PLC0415
        J._BK_DAYS.clear()
        for f in os.listdir(LF.cache_dir()):
            if f.endswith(".pkl"):
                os.remove(os.path.join(LF.cache_dir(), f))
    except Exception:                                                      # noqa: BLE001
        pass


def do():
    import lab_journey as J                                                # noqa: PLC0415
    import lab_masters_page as P                                           # noqa: PLC0415
    import lab_staff as LS                                                 # noqa: PLC0415
    import lab_tools as LT                                                 # noqa: PLC0415
    u = LS.user()
    j = request.get_json(silent=True) if request.is_json else None
    bad = lambda t, k=400: (jsonify(ok=False, error=t), k)                 # noqa: E731
    if not isinstance(j, dict):
        return bad("JSON only", 415)
    if not LT.may_set(u):
        return bad("This is not for this login.", 403)
    i = str(j.get("id") or "")[:120]
    c = J.con()
    try:
        was = dict((r["id"], r) for r in rows(c))
        if i not in was:
            return bad("That test is not on the list any more. Please open the page again.")
        v = dict(saved().get(i) or {})
        v.setdefault("on", 1)
        if "n" in j:
            n = re.sub(r"\s+", " ", re.sub(r"[<>\x00-\x1f|]", "", str(j.get("n") or ""))).strip()
            if n and (len(n) > MOST or not re.search(r"\w", n)):
                return bad("Please keep the name to %d letters." % MOST)
            v["n"] = "" if n == was[i]["sug"] else n
        if "on" in j:
            v["on"] = 1 if j.get("on") else 0
        if i.startswith("u:"):
            v["full"] = was[i]["full"]
        c.commit()
        P._write("m_card", i, "card", json.dumps(v, ensure_ascii=False), u, json.dumps(saved().get(i), ensure_ascii=False) if saved().get(i) else None)
        saved(True)
        _forget(J)
        now = rows(c)
        return jsonify(ok=True, rows=[dict((k, r[k]) for k in ("id", "n", "on", "same", "new")) for r in now if r["id"] == i or r["same"] != was.get(r["id"], {}).get("same")])
    finally:
        c.close()


def attach(bp, fin_db_getter=None):
    """Called by lab_door.py, after lab_labmate."""
    import lab_tools as LT                                                 # noqa: PLC0415
    bp.add_url_rule(PAGE, "s1472_names", LT.frame(page, "Card names", LT.may_set))
    bp.add_url_rule(DO, "s1472_do", do, methods=["POST"])
    return bp

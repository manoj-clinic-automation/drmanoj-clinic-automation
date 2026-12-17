#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_finder.py -- S1427_LAB_TEST_FINDER (NK Pathology, session 728, 16-Dec-2026; his "MOCKUPS OK" 20:23 on the canvas
'NK outside tests: one search box').

One search box, /finance/lab/test: where a test is done (our lab, Agilus, MDC or Charak), the number to copy on Agilus's hand-filled
form, the sample, the day of the report and the payment. Opened from reception's Samples and Estimate pages, the collection app (Dr
Anju's and the other centres) and the lab's pending page, by one line under the tabs.

THE LIST below is the one he passed: Agilus's numbers from its own lists (the 2025 PDF; 3533HD from the 2024 one), PSA, insulin
and folic acid as he gave them, the days and prices of the clinic's OUTSOURCE LIST, the walk-in card for what NK does itself.
The same list tells the journey (lab_journey.tat_rules, .away_labs) which lab a test goes to and in how many days, and the rates page
(lab_masters_page) the card's and the outsource list's price of each Labmate test. A rate he or Dr Bhawna decides on the rates page
stands above the price here by itself.

Reads lab.db; writes nothing. Labmate is never written."""
import os
import re
import sys

from flask import request

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

KIT = "S1427_LAB_TEST_FINDER"
PAGE = "/finance/lab/test"
S3 = "Serum · 3 ml · फ्रिज में"
PV, EV, CV = "Plain vial", "EDTA vial", "Citrate vial"
SAME = "उसी दिन"
# name . words to find it by . lab . Agilus's number . sample . report: days (a number), hours ('1.5h') or words . price . note .
#   Labmate's names of it (only for a test that goes out, or whose time Labmate does not know) . Labmate codes the price is for . the
#   rates page's own keys (the rows it names after the walk-in card)
A, M, N = "Agilus", "MDC", "NK"
LIST = (
    ("ADA", "fluid", N, "", "Fluid", SAME, 800, "", "", ("G02S03T03",), ()),
    ("AMH", "anti mullerian", A, "1705R", S3, 3, 2300, "", r"\bAMH\b|MULLERIAN", (), ()),
    ("Amylase", "", N, "", PV, SAME, 400, "", "", (), ("amylase",)),
    ("ANA IFA", "antinuclear", A, "1100", S3, 4, 1450, "", r"ANTI ?-?NUCLEAR|\bANA\b", ("G08S01T34",), ()),
    ("Anti CCP", "ccp", N, "", PV, "1.5h", 2200, "", r"\bCCP\b", ("G02S02T31",), ()),
    ("APLA total profile", "anti phospholipid lupus cardiolipin", A, "4640",
     "खाली पेट · Citrate plasma (दो बार spin, frozen) + Serum", 5, 5200, "", r"\bAPLA\b|PHOSPHOLIPID", (), ()),
    ("APTT (PTTK)", "pttk", N, "", CV, SAME, 400, "", "", ("G01S03T24",), ()),
    ("Ascitic, pleural, synovial fluid", "fluid", N, "", "Fluid", SAME, 700, "", "", (), ("ascitic fluid", "pleural fluid", "synovial fluid")),
    ("ASO", "", N, "", PV, SAME, 350, "", "", ("G08S03T03",), ()),
    ("Beta HCG", "hcg", N, "", PV, SAME, 800, "", "", ("G06S01T54",), ()),
    ("Blood culture", "c/s", M, "", "Blood", 4, 1250, "", r"BLOOD (CULTURE|C ?/? ?S\b)", ("G00S03T04",), ()),
    ("Blood group and Rh", "abo", N, "", EV, SAME, 160, "", "", (), ()),
    ("CA 125", "", A, "3121", S3, 1, 1600, "", r"\bCA[ .-]*125\b", ("G08S01T90",), ()),
    ("CA 19.9", "ca199", A, "3120", S3, 1, 1700, "", r"\bCA[ .-]*19[ .-]*9\b", (), ()),
    ("Calcium", "", N, "", PV, SAME, 350, "", "", (), ("calcium",)),
    ("Coombs, indirect", "ict", N, "", PV, SAME, 600, "", "", (), ("coomb s test indirect",)),
    ("Cortisol", "", A, "3128", S3, 3, 800, "", r"CORTISOL", (), ()),
    ("CPK", "", N, "", PV, SAME, 600, "", "", (), ("cpk",)),
    ("CPK-MB", "", N, "", PV, SAME, 600, "", "", (), ("cpk mb",)),
    ("CSF", "fluid", N, "", "CSF", SAME, 700, "", "", (), ()),
    ("Dengue (NS1, antibody)", "", N, "", PV, SAME, 1200, "", "", ("G08S01T20",), ()),
    ("Dual marker", "double marker pregnancy", A, "1268D", S3, 3, 2750, "History ज़रूरी", r"(DUAL|DOUBLE) ?-?MARKER", (), ()),
    ("Estradiol (E2)", "e2", A, "3155", S3, 1, 850, "", r"O?ESTRADIOL", ("G06S01T13",), ()),
    ("Ferritin", "", A, "3170", S3, 1, 1000, "", r"FERRITIN", (), ()),
    ("FNAC", "cytology", N, "", "Needle sample", "तय नहीं", 1200, "", "", ("G20S02T01",), ("fnac",)),
    ("Folic acid", "folate", A, "3522", "Serum", 1, 1400, "", r"FOLIC|FOLATE", (), ()),
    ("Free thyroid (FT3 FT4 TSH)", "thyroid ft3 ft4", N, "", PV, "4h", 950, "", "", (), ("free thyroid profile",)),
    ("FSH", "", A, "3174", S3, SAME, 500, "", r"\bF\.?S\.?H\b|FOLLICLE STIM", (), ()),
    ("GBP", "blood picture", N, "", EV, SAME, 450, "", "", ("G01S01T29",), ()),
    ("GGTP", "ggt", N, "", PV, SAME, 600, "", "", ("G02S01T41",), ()),
    ("HLA B27 (PCR)", "hlab27", A, "1348", "EDTA · 3 ml · फ्रिज में", 3, 4000, "", r"\bHLA\b", ("G08S01T98",), ()),
    ("HOMA", "insulin resistance", A, "7561", "खाली पेट · Serum + fluoride · 3 ml · फ्रिज में", 3, 1300, "", r"\bHOMA\b", (), ()),
    ("HPLC (Hb variant)", "hb electrophoresis thalassemia", A, "3834", "EDTA · 3 ml · फ्रिज में नहीं", 3, 1250, "History ज़रूरी",
     r"\bHPLC\b|THALASS?A?EMIA|H(B|A?EMOGLOBIN) (VARIANT|ELECTRO)", (), ("hplc",)),
    ("Insulin", "", A, "3192", "Serum", 1, 1050, "", r"\bINSULIN\b", ("G02S02T17",), ()),
    ("Iron studies", "iron tibc", A, "3533HD", "Serum", SAME, 700, "", r"IRON STUD|SERUM IRON|IRON BINDING|\bTIBC\b", (), ("iron studies",)),
    ("LBC", "pap liquid cytology", A, "1284", "LBC kit (SurePath)", 4, 1200, "", r"\bLBC\b|LIQUID BASED", (), ()),
    ("LH", "", A, "3198", S3, SAME, 500, "", r"\bL\.?H\b|LUTEINI[SZ]ING", (), ()),
    ("Lipase", "", N, "", PV, SAME, 600, "", "", ("G02S02T23",), ()),
    ("Magnesium", "", N, "", PV, SAME, 600, "", "", ("G02S01T51",), ()),
    ("Malaria, card", "mp", N, "", EV, SAME, 300, "", "", ("G08S02T19",), ()),
    ("Malaria, QBC", "mp", N, "", EV, SAME, 300, "", "", ("G11S02T01",), ()),
    ("Mantoux", "ppd", N, "", "बाँह पर", "2–3 दिन", 200, "", r"MAN?TOUX|MONTOUX|MONTEAUX", (), ("ppd monteaux test",)),
    ("NT-proBNP", "bnp", A, "2121", S3, 2, 4300, "", r"\bBNP\b|PRO ?-?BNP", (), ()),
    ("PAP smear", "cytology", N, "", "Slide", "तय नहीं", 1200, "", "", ("G05S01T27",), ("pap smear",)),
    ("PCOS basic", "pcod", A, "8067", "खाली पेट · Serum + fluoride · 5 ml · फ्रिज में", 1, 3000, "", r"\bPCO[SD]\b", (), ()),
    ("Phosphorus", "", N, "", PV, SAME, 300, "", "", (), ("phosphorous",)),
    ("Progesterone", "", A, "3163", S3, 1, 850, "", r"PROGESTERONE", ("G06S01T11",), ()),
    ("Prolactin", "prl", N, "", PV, SAME, 500, "", r"PROLACTIN", ("G06S01T10",), ()),                # S1441: "prolactin in lab"
    ("PSA", "prostate", A, "3540", "Serum", 1, 1000, "", r"\bPSA\b|PROSTAT\w* SPECIFIC", ("G08S01T51",), ()),
    ("PT (INR)", "prothrombin", N, "", CV, SAME, 350, "", "", (), ("p t prothrombin time",)),
    ("Pus culture", "c/s", M, "", "Pus", 3, 800, "", r"PUS (CULTURE|C ?/? ?S\b)", ("G09S01T03", "G00S03T05"), ()),
    ("Reticulocyte count", "retic", N, "", EV, SAME, 250, "", "", (), ("reticulocyte count",)),
    ("Semen examination", "", N, "", "Semen", SAME, 500, "", "", ("G27",), ()),
    ("Sputum culture", "c/s", M, "", "Sputum", 3, 800, "", r"SPUTUM (CULTURE|C ?/? ?S\b)", ("G09S01T06", "G00S03T13"), ()),
    ("Sputum for AFB", "tb", N, "", "Sputum", SAME, 300, "", "", ("G12S02T07",), ()),
    ("Stool examination", "", N, "", "Stool", SAME, 150, "", "", ("G04",), ()),
    ("TB Gold (IGRA)", "tuberculosis", A, "2406", "Lithium heparin · 5 ml · फ्रिज में", 2, 3200, "", r"TB ?-?GOLD|\bIGRA\b|QUANTIFERON", (), ()),
    ("Testosterone", "", A, "3244", S3, SAME, 850, "", r"TESTOSTERONE", (), ()),
    ("Thyroid profile (T3 T4 TSH)", "thyroid tsh", N, "", PV, "4h", 750, "", "", ("G06S02T10",), ()),
    ("TORCH", "", A, "9901M", "Serum · 4 ml · फ्रिज में", 3, 3000, "", r"\bTORCH\b", (), ()),
    ("Total IgE", "ige", A, "1245E", S3, 2, 1200, "", r"\bIG ?-?E\b|IMMUNOGLOBULIN E\b", (), ()),
    ("Total protein, albumin, A/G", "protein", N, "", PV, SAME, 450, "", "", (), ()),
    ("Troponin I (high sensitive)", "trop", A, "3393", "Serum · 3 ml", 2, 2000, "", r"TROPONIN.*(HIGH|\bHS\b)|\bHS\b.*TROPONIN", (), ()),
    ("Troponin I or T (card)", "trop", N, "", PV, SAME, 1200, "", "", ("G02S02T30", "G02S02T04"), ()),
    ("Urine culture", "c/s", M, "", "Urine", 3, 800, "", r"URINE (CULTURE|C ?/? ?S\b)", (), ("urine pus sputum for c s",)),
    ("VDRL", "", N, "", PV, SAME, 200, "", "", (), ("vdrl",)),
)
KEYS = ("n", "k", "w", "c", "s", "d", "p", "h", "rx", "codes", "keys")
ROWS = [dict(zip(KEYS, x)) for x in LIST]
for _r in ROWS:
    _r["rx"] = re.compile(_r["rx"], re.I) if _r["rx"] else None
OTHER_CULTURE = re.compile(r"CULTURE|\bC ?/ ?S\b", re.I)                   # any other culture Labmate has (synovial, swab ...)
CULTURE = {"n": "Culture", "w": M, "d": 3, "c": "", "codes": ()}
# the walk-in card's price of a Labmate test the rates page could not meet by its name
CARD = {"G06S02T10": 750, "G06S01T10": 500, "G06S01T54": 800, "G02S02T23": 600, "G02S01T51": 600, "G02S02T31": 2200, "G12S02T07": 300, "G20S02T01": 1200,
        "G05S01T27": 1200, "G13": 700, "G07S01T01": 1100, "G01S03T18": 600, "G08S01T93": 500, "G08S02T13": 350, "G08S03T02": 600,
        "G08S02T23": 450, "G01S01T29": 450, "G11S02T01": 300, "G08S01T20": 1200, "G08S01T21": 200, "G27": 500, "G04": 150, "G03": 150,
        "G01S01T20": 80, "G01S01T21": 80, "G02S01T06": 100, "G02S01T02": 100, "G02S02T08": 250, "G09S01T03": 800, "G09S01T06": 800}


def row_of(name):
    """The list's row of a Labmate test, or None: the list says nothing of it."""
    s = " ".join(("%s" % (name or "")).split())
    if not s or re.search(r"\bRATIO\b|WITHOUT CULTURE", s, re.I):
        return None
    for r in ROWS:
        if r["rx"] is not None and r["rx"].search(s):
            return r
    return CULTURE if OTHER_CULTURE.search(s) else None


def hours(r):
    """The report's time in hours where the list fixes one; None = as the journey reckons it today ('same day', no fixed day)."""
    d = r["d"]
    if isinstance(d, (int, float)):
        return 24.0 * d
    m = re.match(r"^([\d.]+)h$", d)
    if m:
        return float(m.group(1))
    return 72.0 if d == "2–3 दिन" else None


def lab_of(name):
    """'Agilus' / 'MDC' for a test that goes out, else ''."""
    r = row_of(name)
    return r["w"] if r and r["w"] != N else ""


def sheet_rates():
    """{Labmate code: the outsource list's price} -- for the rates page."""
    return dict((k, r["p"]) for r in ROWS if r["w"] != N for k in r["codes"] if k not in CARD)


def price_of(r, ans):
    """The rate decided on the rates page, else the list's. ans: lab_masters_page.answers(); {} when not readable."""
    got = []
    for k in ["lm:" + x for x in r["codes"]] + list(r["keys"]):
        a = ans.get(("m_rate", k, "rate"))
        try:
            got.append(float(a["value"]) if a else None)
        except (TypeError, ValueError):
            got.append(None)
    if len(r["codes"]) > 1 or len(r["keys"]) > 1:                          # one line for several Labmate tests: only when all agree
        return got[0] if got and got[0] and all(x == got[0] for x in got) else r["p"]
    return next((x for x in got if x), r["p"])


def report_words(r):
    d = r["d"]
    if isinstance(d, (int, float)):
        return "%d दिन" % d
    m = re.match(r"^([\d.]+)h$", d)
    return "%s घंटे" % m.group(1) if m else d


# ---------------------------------------------------------------------------------------------------- the page
CSS = (".fq{height:50px;width:100%;box-sizing:border-box;border:2px solid #0B5F5F;border-radius:10px;padding:0 12px;font-size:18px;"
       "font-weight:700;color:#101C19;background:#fff}.fl{background:#fff;border:1px solid #A9BAB3;border-radius:10px;overflow:hidden}"
       ".fr{border-bottom:1px solid #C5D2CD}.fr:last-child{border-bottom:0}.fb{width:100%;min-height:56px;border:0;background:#fff;"
       "color:#101C19;text-align:left;padding:8px 12px;display:flex;align-items:center;justify-content:space-between;gap:10px;cursor:pointer;"
       "font:inherit;border-radius:0}.fb span.x{display:flex;flex-direction:column;gap:2px;min-width:0}.fb b{font-size:16px}.fb small{"
       "font-size:13px;font-weight:600;color:#2C3A36}.fc{flex:none;border-radius:8px;padding:3px 9px;font-size:14px;font-weight:800;"
       "white-space:nowrap;background:#DCE5E1}.fc.m{background:#D5E5F8;color:#17487F}.fc.n{background:#D9EFE2;color:#1B5E38}.fd{padding:0 "
       "12px 12px;display:none;flex-direction:column;gap:10px}.fr.on .fd{display:flex}.fnum{border:2px solid #0B5F5F;background:#EAF4F3;"
       "border-radius:10px;padding:10px 12px;display:flex;align-items:center;justify-content:space-between;gap:10px;font-size:14px;"
       "font-weight:700}.fnum b{font-size:34px;line-height:1;letter-spacing:1px;color:#073F3F}.fw{border-radius:10px;padding:10px 12px;"
       "font-size:15px;font-weight:700;border:1px solid #7FA5D3;background:#F1F7FF;color:#17487F}.fw.n{border-color:#6FA886;"
       "background:#EEF8F2;color:#1B5E38}.fw.h{border-color:#CFA24A;background:#FFF8E6;color:#6B4200}.f3{display:grid;"
       "grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;font-size:15px;font-weight:700}.f3 i{display:block;font-style:normal;"
       "font-size:13px;color:#2C3A36}")
LINK_CSS = (".fgo{display:flex;align-items:center;justify-content:space-between;gap:8px;min-height:44px;margin:8px 12px 0;padding:0 12px;"
            "border:1px solid #0B5F5F;border-radius:10px;background:#fff;color:#0B5F5F;font-weight:800;font-size:15px;text-decoration:none}")
JS = ("<script>(function(){var q=document.getElementById('fq'),R=[].slice.call(document.querySelectorAll('.fr')),n=document.getElementById("
      "'fn'),z=document.getElementById('fz');function k(s){return s.toLowerCase().replace(/[\\s.,()\\/-]+/g,'')}function open(r,o){r.classList"
      ".toggle('on',o);r.firstChild.setAttribute('aria-expanded',o?'true':'false')}function go(){var x=k(q.value),h=[];R.forEach(function(r){"
      "var y=!x||r.getAttribute('data-k').indexOf(x)>=0;r.style.display=y?'':'none';if(y){h.push(r)}open(r,false)});n.textContent=h.length+"
      "' टेस्ट';z.style.display=h.length?'none':'';if(x&&h.length===1){open(h[0],true)}}R.forEach(function(r){r.firstChild.onclick=function(){"
      "var o=!r.classList.contains('on');R.forEach(function(y){open(y,false)});open(r,o)}});q.oninput=go;go()})();</script>")
BACK = {"r": "/finance/lab/r", "e": "/finance/lab/r/estimate", "l": "/finance/lab/pending", "c": "/finance/lab/c"}


def _key(s):
    return re.sub(r"[\s.,()/-]+", "", s.lower())


def may(u):
    import lab_journey_web as W
    if W.may_rec(u) or W.may_lab(u) or W.may_desk(u):
        return True
    import lab_collect as CO
    return bool(CO.may_collect(u))


def page():
    import lab_journey as J
    import lab_journey_web as W
    import lab_staff as LS
    u = LS.user()
    if not may(u):
        return W.closed("कौन सा टेस्ट कहाँ")
    ans = {}
    try:
        import lab_masters_page as MP
        c = MP.con_ro()
        try:
            ans = MP.answers(c)
        finally:
            c.close()
    except Exception:                                                      # noqa: BLE001 -- the list stands by itself
        ans = {}
    e, out = LS.esc, []
    for r in ROWS:
        pay, rep = J.inr(price_of(r, ans)), report_words(r)
        chip, cls = (r["c"], "") if r["c"] else (("NK", " n") if r["w"] == N else ("बाहर", " m"))
        box = ("<div class='fnum'><span>Agilus form पर<br>यह नंबर लिखें</span><b>%s</b></div>" % e(r["c"]) if r["c"] else
               "<div class='fw n'>हमारी lab में होता है।</div>" if r["w"] == N else
               "<div class='fw'>बाहर जाता है: MDC या Charak। Form नंबर नहीं लगता।</div>")
        if r["h"]:
            box += "<div class='fw h'>%s</div>" % e(r["h"])
        out.append("<div class='fr' data-k='%s'><button type='button' class='fb' aria-expanded='false'><span class='x'><b>%s</b><small>%s · "
                   "%s</small></span><span class='fc%s'>%s</span></button><div class='fd'>%s<div class='f3'><div><i>Sample</i>%s</div><div>"
                   "<i>Report</i>%s</div><div><i>Payment</i>%s</div></div></div></div>" % (
                       e(_key(r["n"] + " " + r["k"] + " " + r["c"])), e(r["n"]), e(rep), pay, cls, e(chip), box, e(r["s"]), e(rep), pay))
    b = request.args.get("b")
    back = BACK.get(b)
    if b == "c" and re.match(r"^[a-z0-9_]{1,30}$", request.args.get("as") or ""):
        back += "?as=" + request.args["as"]
    res = LS.shell("कौन सा टेस्ट कहाँ — NK Pathology", LS.header("कौन सा टेस्ट कहाँ", "NK · Agilus · MDC", back=back) +
                   "<div class='bd'><label for='fq' class='lbl'>टेस्ट का नाम</label><input id='fq' class='fq' type='search' "
                   "autocomplete='off' placeholder='जैसे ANA, Thyroid, TORCH'><div class='sm2' id='fn' style='margin:6px 0;font-weight:700'>"
                   "%d टेस्ट</div><div class='fl'>%s<div id='fz' style='display:none;padding:16px 12px;font-weight:700'>नहीं मिला। नाम का कोई "
                   "हिस्सा लिखें।</div></div></div>%s" % (len(ROWS), "".join(out), JS))
    res.set_data(res.get_data(as_text=True).replace("</style>", CSS + "</style>", 1))
    return res


def link(b, more=""):
    return "<a class='fgo' href='%s?b=%s%s'><span>कौन सा टेस्ट कहाँ, कब तक, कितना पैसा</span><span>खोजें ›</span></a>" % (PAGE, b, more)


def _w(fn, b):
    """The page, with the one line under its tabs. Any fault here: the page exactly as before."""
    def w(*a, **k):
        r = fn(*a, **k)
        try:
            from flask import make_response
            x = make_response(r)
            if x.status_code != 200 or x.mimetype != "text/html":
                return r
            h = x.get_data(as_text=True)
            i = h.find("<div class='tabs'>")
            j = h.find("</div>", i) if i >= 0 else -1
            if j < 0 or PAGE in h:
                return r
            who = request.args.get("as") if b == "c" else ""
            more = "&amp;as=" + who if who and re.match(r"^[a-z0-9_]{1,30}$", who) else ""
            h = (h[:j + 6] + link(b, more) + h[j + 6:]).replace("</style>", LINK_CSS + "</style>", 1)
            x.set_data(h)
            return x
        except Exception:                                                  # noqa: BLE001
            return r
    w.__name__ = getattr(fn, "__name__", "w")
    w._s1427 = True
    return w


WRAP = {"s1282_samples": "r", "s1297_estimate": "e", "s1283_pending": "l", "s1304_app": "c"}


def _wrap(state):
    vf = state.app.view_functions
    for ep, fn in list(vf.items()):
        b = WRAP.get(ep.rsplit(".", 1)[-1])
        if b and not getattr(fn, "_s1427", False):
            vf[ep] = _w(fn, b)


def attach(bp, fin_db_getter=None):
    """Called by lab_door.py, after the journey's and the collection app's pages are on bp."""
    bp.add_url_rule(PAGE, "s1427_finder", page)
    bp.record(_wrap)
    return bp

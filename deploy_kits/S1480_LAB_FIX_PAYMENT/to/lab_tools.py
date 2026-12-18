#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_tools.py -- S1452_LAB_STAFF_TOOLS (NK Pathology, session 734, 18-Dec-2026; his 09:04 - 09:08: "These builds should be also modular so that they
can be added to any staff. Right now, I would like them for Alicia and Chavez also"; the drawing QCLs37HnppmLXpRdS7Am15). The staff's price tools,
each one a MODULE with its own list of logins (finance setting lab.tool.<id>.logins), given and taken on one page of his.

  TOOLS     rates     /finance/lab/tools/rates     the A4 rate list: the staff's copy with the vial, the patients' copy (?for=patient)
            estimate  /finance/lab/r/estimate      the Estimate (lab_journey_web's page) with booking and home collection (lab_home_rule)
            why       /finance/lab/tools/why       'Why NK': what to tell the patient
  HIS PAGE  /finance/lab/tools         who has what: one tap gives or takes        /finance/lab/tools/home   the home collection rule, the lines that are true (him and Dr Bhawna)
            /finance/lab/tools/ask     a home collection outside the area: the two doctors answer, the first answer stands
  THE HOMES /finance/lab/api/tools.js  one script for every staff home and the portal's tiles: it puts a button for each module of this login into that page's lab box.
            A module is delivered when its button is there (F-2281); a button that is there already is not put twice.
Every rate, vial and count is read from the test master (lab_master.master); no cost is ever on these pages. What he changes is a finance setting, with who and when in
lab_answer (kind m_tool). Mounted after lab_collect: the Estimate, reception's Samples and Home pages are wrapped, their own files are not changed. Labmate is never written."""
import datetime as dt
import json
import os
import re
import sys

from flask import Response, g, jsonify, request

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import lab_home_rule as H                                                  # noqa: E402
import lab_journey as J                                                    # noqa: E402
import lab_journey_web as W                                                # noqa: E402
import lab_look as LK                                                      # noqa: E402
import lab_staff as LS                                                     # noqa: E402

KIT = "S1452_LAB_STAFF_TOOLS"
BASE = "/finance/lab/tools"
RATES, WHY, ASK, HOME, DO = BASE + "/rates", BASE + "/why", H.ASK, BASE + "/home", BASE + "/do"
API, SCRIPT = "/finance/lab/api/tools", "/finance/lab/api/tools.js"
START = "shivani,alisha,shavez"                                            # his 09:08, 18-Dec
TOOLS = (("rates", "Rate list", RATES, "The A4 rate list, to read or print: a staff copy with the vial, a patient copy without it."),
         ("estimate", "Estimate", W.EST, "Tests and packages, discount, print, booking, home collection with its charge."),
         ("why", "Why NK", WHY, "What to tell a patient who asks why our lab."))
LINES = (("enzymatic", "Creatinine by the enzymatic method"), ("direct_ldl", "LDL measured directly"), ("automated", "Automated machines for liver, kidney, cholesterol"))
esc = LK.esc


# ------------------------------------------------------------------------------------------------------------ who may
def logins(tool):
    v = LS.setting("lab.tool.%s.logins" % tool, None)
    return [x for x in (w.strip().lower() for w in (START if v is None else v).split(",")) if x and x != "-"]


def may(u, tool):
    if not u:
        return False
    if LS.is_owner(u) or (tool != "estimate" and u in W.desk_logins()):
        return True
    return W.on() and u in logins(tool)


def may_set(u):
    return LS.is_owner(u) or (bool(u) and u in W.desk_logins())


def line(k):
    return LS.setting("lab.line." + k, "0") == "1"


def years():
    try:
        y = int(LS.setting("lab.doctor.since", "1997"))
    except (TypeError, ValueError):
        y = 1997
    return max(1, int(J.today()[:4]) - y)


def closed(title):
    return W.shell(title, LS.header(title) + "<div class='bd'><div class='err'>ये पेज अभी आपके लिए चालू नहीं है।</div></div>", 403)


def frame(fn, title, ok, lang="hi"):
    """The frame of every page here: the login, the database."""
    def w():
        u = LS.user()
        if not ok(u):
            return closed(title)
        try:
            c = J.con()
        except Exception as ex:                                            # noqa: BLE001
            return W.broken(title, ex)
        try:
            return fn(c, u)
        finally:
            c.close()
    w.__name__ = "t" + fn.__name__
    return w


# ------------------------------------------------------------------------------------------------------------ the rate list
# his printed list, its order and its words. (label, the master's tests, the vial's word where the master holds none, 1 = the staff's copy only). The first test
# carries the rate; the others of the same rate are in that line, one of another rate stands on the second page.
L1 = (("Urine and stool", (("Urine R & M", ("Urine R/M",), ""), ("24 Hrs. Urinary Protein", ("24 hour urinary protein",), "24 hour can"), ("Occult Blood test", ("Stool occult blood",), "Stool"),
                           ("B.J. Proteins", ("Bence Jones proteins",), ""), ("Stool Routine & Micro.", ("Stool R/M",), "Stool"),
                           ("Urine albumin", ("Urine albumin",), ""), ("Any other urine test, each", ("Urine sugar", "Urine ketone bodies", "Urine bile salts", "Urine bile pigment"), ""))),
      ("Haematology", (("Hb", ("Haemoglobin",), ""), ("TLC", ("Total leucocyte count",), ""), ("DLC", ("Differential leucocyte count",), ""), ("ESR", ("ESR (Wintrobe)",), ""), ("ESR (WGN)", ("ESR (WGN)",), ""),
                       ("PCV", ("PCV (HCT)",), ""), ("TRBC", ("RBC count",), ""), ("Corrected ESR", ("Corrected ESR",), ""), ("Reticulocyte Count", ("Reticulocyte count",), ""),
                       ("Platelet Count", ("Platelet count",), ""), ("MP", ("Malaria parasite (MP)",), ""), ("MP by QBC", ("Malaria by QBC",), ""), ("GBP", ("GBP (general blood picture)",), ""),
                       ("BT / CT", ("Bleeding time", "Clotting time"), "At the bedside"), ("G6PD test", ("G6PD",), ""), ("Absolute eosinophil Count", ("Absolute eosinophil count",), ""),
                       ("Complete Hemogram", ("CBC (complete haemogram)",), ""), ("ABO Group", ("Blood group (ABO)",), ""), ("Rh Factor", ("Rh typing",), ""), ("HbA1c", ("HbA1c",), ""),
                       ("HPLC", ("Hb electrophoresis (HPLC)",), ""))),
      ("Clotting tests", (("P.T. (Prothrombin Time)", ("Prothrombin time (PT, INR)",), ""), ("PTTK", ("APTT (PTTK)",), ""))),
      ("Blood bank", (("Coomb's Test DIRECT", ("Coombs test, direct",), ""), ("Coomb's Test INDIRECT", ("Coombs test, indirect",), ""), ("Rh Antibody Titre", ("Rh antibody titre",), ""),
                      ("Cross Matching", ("Cross matching",), ""))),
      ("Hormones and vitamins", (("TSH", ("TSH",), ""), ("FT4", ("FT4 (free T4)",), ""), ("T3 T4 TSH", ("Thyroid profile (T3 T4 TSH)",), ""), ("FT3 FT4 TSH", ("Free thyroid profile (FT3 FT4 TSH)",), ""),
                                 ("Vitamin D", ("Vitamin D",), ""), ("Vitamin B12", ("Vitamin B12",), ""))),
      ("Histopathology and cytology", (("Endometrial Biopsy", ("Endometrial biopsy",), ""), ("Small Biopsy", ("Small biopsy",), ""), ("Organ Biopsy", ("Organ biopsy",), ""), ("Bone Biopsy", ("Bone biopsy",), ""),
                                       ("PAP Smear", ("Pap smear",), "Slide"), ("Fluid for Cytology", ("Fluid cytology",), "Fluid"), ("FNAC", ("FNAC",), "Slides"))))
L2 = (("Biochemistry", (("Blood Sugar", ("Blood sugar fasting", "Blood sugar PP", "Blood sugar random"), ""), ("Urea", ("Blood urea",), ""), ("Creatinine", ("Serum creatinine",), ""), ("Uric Acid", ("Serum uric acid",), ""),
                        ("KFT, %d tests", ("PKG:KFT Basic",), ""), ("LFT, %d tests", ("PKG:LFT Basic",), ""), ("KFT for DTH, %d tests", ("KFT for DTH",), "", 1), ("LFT for DTH, %d tests", ("LFT for DTH",), "", 1),
                        ("Lipid Profile", ("Lipid profile",), ""), ("Total Lipids", ("Total lipids",), ""), ("Cholesterol", ("Serum cholesterol",), ""), ("Triglycerides", ("Serum triglycerides",), ""),
                        ("H.D.L.", ("HDL cholesterol",), ""), ("Amylase", ("Serum amylase",), ""), ("Lipase", ("Serum lipase",), ""), ("Phosphorus", ("Serum phosphorus",), ""),
                        ("Serum Proteins / A:G Ratio", ("Proteins with A/G ratio",), ""), ("Magnesium", ("Serum magnesium",), ""), ("Alkaline Phosphatase", ("Alkaline phosphatase",), ""),
                        ("Bilirubin", ("Total bilirubin", "Direct bilirubin", "Indirect bilirubin"), ""), ("SGOT", ("SGOT",), ""), ("SGPT", ("SGPT",), ""), ("Sodium", ("Serum sodium",), ""),
                        ("Potassium", ("Serum potassium",), ""), ("Calcium", ("Serum calcium", "Serum ionic calcium"), ""), ("CPK", ("CPK",), ""), ("CPK-MB", ("CPK-MB",), ""), ("LDH", ("LDH",), ""),
                        ("Iron Studies", ("Iron studies",), ""))),
      ("Serology", (("Widal Test", ("Widal test",), ""), ("VDRL", ("VDRL",), ""), ("R.A. Factor Q", ("RA factor (quantitative)",), ""), ("Typhi dot", ("Typhidot (IgG and IgM)", "Typhidot IgM"), ""),
                    ("CRP Test Q", ("CRP (quantitative)",), ""), ("Anti CCP", ("Anti CCP",), ""), ("Australia Antigen (HBsAg)", ("Australia antigen (HBsAg)",), ""), ("Hepatitis C (HCV)", ("Anti HCV",), ""),
                    ("HIV (AIDS)", ("HIV I and II",), ""), ("ELISA for Dengue", ("Dengue antibody and NS1",), ""))),
      ("Skin test", (("PPD (Mantoux test)", ("Mantoux test (A)",), "0.1 ml in the skin"),)),
      ("Cultures and stains", (("Urine / Pus / Sputum C/S", ("Urine culture", "Pus culture", "Sputum culture"), "Sterile container"), ("AFB stain", ("AFB stain", "Sputum for AFB"), "Sputum or smear"),
                               ("Gram's Staining", ("Gram stain", "Sputum for Gram stain"), "Smear"))),
      ("Miscellaneous", (("Pregnancy Test", ("Urine pregnancy test",), ""), ("H.C.G. Titer", ("Beta HCG",), ""), ("Semen Examination", ("Semen analysis",), "Semen"), ("C.S.F.", ("CSF examination",), "CSF"),
                         ("Ascitic Fluid", ("Ascitic fluid",), "Fluid"), ("Pleural Fluid", ("Pleural fluid",), "Fluid"), ("Synovial Fluid", ("Synovial fluid",), "Fluid"))))
NOT_PRINTED = ("KFT for walk-ins", "LFT for walk-ins", "Liver and renal function test")       # their printed line is the package's price


def vial(t, word=""):
    v, q = t["v"], (t["q"] or "").strip()
    if v == "Other":
        return word or q
    if v == "Citrate":
        return "Citrate, blue top"
    if v == "Urine cup":
        return "Urine cup"
    return v if q in ("", "2 ml") else "%s, %s" % (v, q)


def shown(t):
    """In the printed list: in use, with a rate of its own; never an old entry of Labmate, a word nobody knows, or a test that stands only inside a panel."""
    return bool(t["on"] and t["rate"] and not t["old"] and not t["pan"] and not t["id"].startswith("n:"))


def rate_rows(M, staff):
    """(column 1, column 2, the second page) -> [(heading, [(label, vial, rate text, outside)])]"""
    import lab_master as LM                                                # noqa: PLC0415
    by_name = dict((t["name"], t) for t in M["tests"])
    packs = dict((p["key"].upper(), p) for p in M["packs"] if p["kind"] == "pkg")
    had = set()
    money = lambda x: "{:,}".format(int(round(x)))                         # noqa: E731

    def col(secs):
        out = []
        for head, its in secs:
            rows = []
            for it in its:
                label, names, word, only = it[0], it[1], it[2], len(it) > 3
                if names[0].startswith("PKG:"):
                    p = packs.get(names[0][4:].upper())
                    if p and p["on"] and p["price"]:
                        rows.append((label % LM.count(p["tests"], M["by"]), "Plain", money(p["price"]), ""))
                    continue
                ts = [by_name[n] for n in names if n in by_name]
                had_here = [t for t in ts if shown(t)]
                if not had_here:
                    continue
                if label == "BT / CT":
                    rate = " / ".join(money(t["rate"]) for t in had_here)
                    label = " / ".join("BT" if t["name"] == "Bleeding time" else "CT" for t in had_here)
                    had.update(t["id"] for t in had_here)
                else:
                    rate = money(had_here[0]["rate"])
                    had.update(t["id"] for t in had_here if t["rate"] == had_here[0]["rate"])
                if only and not staff:
                    continue
                t = had_here[0]
                rows.append(((label % LM.count([t["id"]], M["by"])) if "%d" in label else label, word if word and len(names) > 1 else vial(t, word), rate, "" if t["w"] == "NK" else t["w"]))
            if rows:
                out.append((head, rows))
        return out
    a, b = col(L1), col(L2)
    more, order = {}, []
    for t in M["tests"]:
        if shown(t) and t["id"] not in had and t["name"] not in NOT_PRINTED:
            if t["group"] not in more:
                order.append(t["group"])
            more.setdefault(t["group"], []).append((t["name"], vial(t), money(t["rate"]), "" if t["w"] == "NK" else t["w"]))
    return a, b, [(k, more[k]) for k in order]


RATE_CSS = """*{box-sizing:border-box}body{margin:0;background:#E3EBE8;color:#101C19;font-family:Inter,Arial,sans-serif}.np{position:sticky;top:0;z-index:3;background:#0B5F5F;color:#fff;padding:8px 12px;display:flex;flex-wrap:wrap;gap:8px;align-items:center}
.np h1{margin:0;font-size:18px;flex:1 1 100%}.np a,.np button{min-height:44px;border-radius:9px;border:1px solid #fff;background:#0B5F5F;color:#fff;font:700 15px Inter,Arial,sans-serif;padding:0 14px;display:inline-flex;align-items:center;text-decoration:none;cursor:pointer}
.np .on{background:#fff;color:#073F3F}.np button{background:#1B5E38;border-color:#1B5E38}#fit{overflow-x:hidden;padding:10px 0}.pg{width:794px;margin:0 auto 14px;background:#fff;padding:32px 42px 26px;min-height:1110px;display:flex;flex-direction:column;gap:6px}
.top{display:flex;justify-content:space-between;align-items:flex-end;border-bottom:2px solid #073F3F;padding-bottom:6px}.top b{display:block;font-size:25px;color:#073F3F;line-height:1.15}.top span{font-size:13px;font-weight:600}.top .r{text-align:right}.top .r b{font-size:17px;color:#101C19}.top .r span{font-size:12px;font-weight:500}
.two{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:26px;flex:1;align-content:start}.mor{column-count:2;column-gap:26px;flex:1}h2{margin:4px 0 1px;font-size:14px;color:#073F3F;break-after:avoid}table{width:100%;table-layout:fixed;border-top:1px solid #073F3F;border-collapse:separate;border-spacing:0}
.mor th{white-space:normal}.mor section{break-inside:avoid}.mor tr{break-inside:avoid}th,td{line-height:15px;padding:0 2px;border-bottom:1px solid #C5D2CD;white-space:nowrap;overflow:hidden;font-size:13px}th{text-align:left;font-weight:500;width:52%}th i{font-style:normal;font-size:11px;color:#17487F;font-weight:600}
.v{width:30%;font-size:12px;font-weight:600;color:#6B3A0A}.n{width:18%;text-align:right;font-weight:700}.pat th{width:78%}.pat .n{width:22%}.ft{border-top:1px solid #073F3F;padding-top:6px;font-size:12px;font-weight:500;line-height:1.5;display:flex;justify-content:space-between;gap:20px}.ft b{font-weight:700}
@page{size:A4 portrait;margin:0}@media print{body{background:#fff}.np{display:none}#fit{padding:0;zoom:1!important;overflow:visible}.pg{margin:0;width:794px;min-height:0;height:1120px;overflow:hidden;break-after:page}.pg:last-child{break-after:auto}*{-webkit-print-color-adjust:exact;print-color-adjust:exact}}"""


def home_words(staff):
    r = H.rule()
    if not r["charge"]:
        return "Home collection within our area: free."
    f = list(r["free"])
    if [x.lower() for x in f] == ["screen 1", "screen 2", "screen 3", "screen 4"]:
        free = " and for Screens 1 to 4"
    else:
        free = (" and for " + ", ".join(f)) if f else ""
    return "Home collection within our area: free above ₹%s%s, otherwise ₹%s." % ("{:,}".format(r["above"]), free, "{:,}".format(r["charge"]))


def _rates(c, u):
    import lab_master as LM                                                # noqa: PLC0415
    staff = request.args.get("for") != "patient"
    a, b, more = rate_rows(LM.master(c), staff)

    def tab(secs):
        return "".join("<section><h2>%s</h2><table%s><tbody>%s</tbody></table></section>" % (esc(h), "" if staff else " class='pat'", "".join(
            "<tr><th scope='row'>%s%s</th>%s<td class='n'>%s</td></tr>" % (esc(n), (" <i>%s</i>" % ("outsourced" if len(n) < 20 else "out")) if staff and o else "", "<td class='v'>%s</td>" % esc(v) if staff else "", esc(r)) for n, v, r, o in rows)) for h, rows in secs)
    d = dt.date.fromisoformat(J.today())
    day = "%d %s %d" % (d.day, d.strftime("%B"), d.year)
    top = ("<div class='top'><div><b>NK Pathology</b><span>Rampur Garden, Bareilly. Rate list%s</span></div><div class='r'><b>%s</b><span>Monday to Saturday 8.30 am to 8.30 pm, Sunday 8.30 am to 2 pm</span></div></div>"
           % (" for staff" if staff else "", esc(LS.setting("lab.phone.shown", "") or "\u00a0")))
    if staff:
        ft = ("<div class='ft'><div>2 ml in each vial, unless written. <b>Citrate (blue top) for PT and PTTK:</b> 1.8 ml, up to the mark. Turn EDTA, fluoride and citrate vials gently, as soon as the blood is taken. "
              "<b>Mantoux:</b> the patient comes back after 2 days.<br>%s</div><div style='text-align:right;flex:none'>As on %s<br><b>For NK staff. Not for patients</b></div></div>" % (esc(home_words(staff)), day))
    else:
        ft = ("<div class='ft'><div>Full-time MD Pathologist, %d+ years of experience. Prompt reports, urgent reports available.<br>%s</div><div style='text-align:right;flex:none'>As on %s<br>Rates can change. Please ask at the counter</div></div>"
              % (years(), esc(home_words(staff)), day))
    pages = "<div class='pg'>%s<div class='two'><div>%s</div><div>%s</div></div>%s</div>" % (top, tab(a), tab(b), ft)
    if more:
        pages += "<div class='pg'>%s<h2 style='font-size:16px'>Other tests</h2><div class='mor'>%s</div>%s</div>" % (top, tab(more), ft)
    h = ("<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>NK Pathology rate list%s</title><style>%s</style></head><body><div class='np'><h1>Rate list</h1>"
         "<a%s href='%s'>Staff</a><a%s href='%s?for=patient'>For patients</a><button type='button' onclick='window.print()'>Print A4</button></div><div id='fit'>%s</div><script>(function(){var f=document.getElementById('fit');"
         "function z(){f.style.zoom=Math.min(1,(document.documentElement.clientWidth||794)/794)}z();addEventListener('resize',z)})();</script></body></html>" % (
             "" if staff else " for patients", RATE_CSS, " class='on'" if staff else "", RATES, "" if staff else " class='on'", RATES, pages))
    return Response(h, mimetype="text/html", headers={"Cache-Control": "no-store"})


# ------------------------------------------------------------------------------------------------------------ Why NK
WHY_CSS = (".wy{display:flex;flex-direction:column;gap:10px}.wy>div+div{border-top:1px solid #C5D2CD;padding-top:10px}.wy span{display:block;font-size:14px;font-weight:600;color:#2C3A36}.wy b{display:block;font-size:17px;font-weight:700;line-height:1.5}")


def why_lines(c):
    """[(the question, the answer)] -- the points he passed on 17-Dec (D0 round 2, C4). Never NABL, never another lab; a machine line only when its switch is on."""
    import lab_master as LM                                                # noqa: PLC0415
    M = LM.master(c)
    by = M["by"]
    ls = [("यहाँ कौन देखता है?", "हमारे यहाँ फ़ुल-टाइम MD Pathologist हैं, %d साल से ज़्यादा का अनुभव। Microscopy वे ख़ुद करती हैं।" % years()),
          ("सैंपल कहाँ जाता है?", "जाँच यहीं हमारी लैब में होती है, इसलिए रास्ते में सैंपल ख़राब होने का जोखिम नहीं। जो टेस्ट बाहर जाता है, उसका सैंपल यहाँ सही तैयार करके ही भेजते हैं।"),
          ("रिपोर्ट कब?", "रिपोर्ट जल्दी मिलती है, 2 से 4 घंटे में। Urgent चाहिए तो पहले भी।"),
          ("यहाँ क्या-क्या होता है?", "CBC, लिवर, किडनी, कोलेस्ट्रॉल, हॉर्मोन, विटामिन D और B12, सब %s मशीनों पर। बुखार की जाँच भी यहीं, डेंगू समेत।" % ("ऑटोमैटिक" if line("automated") else "आधुनिक"))]
    ex = [x for x, k in (("Creatinine enzymatic तरीके से", "enzymatic"), ("LDL सीधे नापा जाता है, हिसाब से नहीं", "direct_ldl")) if line(k)]
    if ex:
        ls.append(("और क्या अलग है?", "%s।" % "। ".join(ex)))
    p = next((p for p in M["packs"] if p["kind"] == "pkg" and H.sq(p["key"]) == "screen 2" and p["on"] and p["price"]), None)
    if p:
        n = dict((t["name"], t["n"]) for t in M["tests"])
        ls.append(("कितने टेस्ट हैं?", "Screen 2 में कुल %d टेस्ट, %s में। CBC के %d और urine के %d इसी में हैं।" % (LM.count(p["tests"], by), J.inr(p["price"]), n.get("CBC (complete haemogram)", 20), n.get("Urine R/M", 18))))
    r = H.rule()
    ls.append(("घर से सैंपल?", ("हमारे एरिया में %s तक की जाँच पर %s, उससे ऊपर फ़्री।" % (J.inr(r["above"]), J.inr(r["charge"])) if r["charge"] else "हमारे एरिया में फ़्री।") +
               ((" Screen 1 से 4 में हमेशा फ़्री।" if len(r["free"]) == 4 and all(H.sq(x) == "screen %d" % (i + 1) for i, x in enumerate(r["free"])) else " %s में हमेशा फ़्री।" % ", ".join(r["free"])) if r["free"] and r["charge"] else "")))
    ls.append(("बड़ी कंपनी वाली लैब क्यों नहीं?", "हमारे यहाँ जाँच यहीं होती है और डॉक्टर लैब में ही हैं। कुछ पूछना हो तो सीधे पूछ सकते हैं।"))
    return ls


def _why(c, u):
    body = "<div class='cd wy'>%s</div>" % "".join("<div><span>%s</span><b>“%s”</b></div>" % (esc(q), esc(a)) for q, a in why_lines(c))
    body += "<div class='err' style='line-height:1.5'><b>ये न कहें:</b> “NABL वाली लैब”। किसी दूसरी लैब की बुराई। बाहर जाने वाले टेस्ट (Agilus, MDC) और culture पर “आज ही रिपोर्ट”।</div>"
    r = W.shell("Why NK — NK Pathology", LS.header("Why NK · मरीज़ को क्या बताएँ") + "<div class='bd'>%s%s</div>" % (links(u, "why"), body))
    r.set_data(r.get_data(as_text=True).replace("</style>", WHY_CSS + "</style>", 1))
    return r


def links(u, here):
    xs = ["<a class='kbt' href='%s'>%s</a>" % (url, esc(name)) for k, name, url, _t in TOOLS if k != here and may(u, k)]
    return "<div class='ku' style='padding:0 0 2px'>%s</div>" % "".join(xs) if xs else ""


# ------------------------------------------------------------------------------------------------------------ the Estimate: what is added
_est_model = W.est_model


def est_model(c):
    """The Estimate's list with the test master's own word on fasting and report time, the tests nobody has confirmed (u), and the vials (vl)."""
    items, often = _est_model(c)
    try:
        import lab_master as LM                                            # noqa: PLC0415
        M = LM.master(c)
        by, rows, at = M["by"], M["m5"]["by_key"], {}
        for t in M["tests"]:
            for k in [rows[k]["code5"] for k in t["keys"] if k in rows] + [k[3:] for k in t["keys"] if k.startswith("lm:")] + ["T:" + t["id"]]:
                at.setdefault(k, [t["id"]])
        for p in M["packs"]:
            at.setdefault("%s:%s" % (p["kind"].upper(), p["key"]), p["tests"])
        pn = dict(("PKG:" + p["key"], p["name"].replace("\u00a0", " ")) for p in M["packs"] if p["kind"] == "pkg")
        for x in items:
            ids = [i for i in at.get(x["c"]) or [] if i in by]
            if not ids:
                continue
            bad = [by[i] for i in ids if not by[i]["ok"]]
            x["u"] = [re.sub(r" \(.*$", "", t["name"]) for t in bad]
            x["f"], x["h"] = any(by[i]["f"] for i in ids), max(by[i]["h"] for i in ids)
            if len(ids) == 1 and x["k"] in ("test", "profile"):            # S1464: found by every name the master knows, shown by the master's own
                t = by[ids[0]]
                x["d"], x["w"] = t["name"], find_words(LM, by, t)
                if t["id"] in ("lm:G03", "lm:G04", "lm:G01S03T18"):                        # S1466: on a booking and its slip too, never 'PHYSICAL EXAMINATION'
                    x["n"] = t["name"]
            elif x["k"] == "package":
                x["d"], x["w"] = pn.get(x["c"], x["n"]), "package " + " ".join("%s %s" % (by[i]["name"], " ".join(b for a, b in ALSO if by[i]["name"].lower().startswith(a.lower()))) for i in ids)
            x["vl"] = [v for v in ("EDTA", "Plain", "Fluoride", "Citrate", "Serum", "Urine cup") if any(by[i]["v"] == v for i in ids)]
        one_each(items)
    except Exception:                                                      # noqa: BLE001 -- the Estimate never falls with this
        pass
    return items, often


ALSO = (("CBC", "hemogram haemogram full blood count"), ("HbA1c", "sugar 3 months three month"), ("Blood sugar", "glucose"), ("CRP", "c reactive"), ("RA factor", "rheumatoid"), ("Typhidot", "typhoid fever"), ("Widal", "typhoid fever"),
        ("Malaria", "fever mp"), ("Dengue", "fever"), ("Vitamin D", "vit d vitd 25 hydroxy"), ("Vitamin B12", "vit b12 vitb12 cobalamin"), ("KFT", "kidney renal"), ("LFT", "liver"), ("Serum creatinine", "kidney"), ("Blood urea", "kidney"),
        ("SGPT", "alt liver"), ("SGOT", "ast liver"), ("Lipid profile", "cholesterol heart"), ("TSH", "thyroid"), ("FT4", "thyroid"), ("FT3", "thyroid"), ("Australia antigen", "hbsag hepatitis b"), ("Anti HCV", "hepatitis c"),
        ("Urine pregnancy", "upt"), ("Beta HCG", "pregnancy"), ("Blood group", "abo rh"), ("GBP", "peripheral smear blood picture"), ("Semen", "sperm"), ("Serum sodium", "electrolyte na"), ("Serum potassium", "electrolyte k"), ("Mantoux", "ppd tb montoux"))


_EST_KEPT = {}


def est_kept(c):
    """S1480: the list is worked out once and kept while nothing it is made of changed (it was worked out again at every opening). Each caller gets its own copy."""
    import pickle                                                          # noqa: PLC0415
    try:
        import lab_master as LM                                            # noqa: PLC0415
        agreed, srl = W.J.tat_rules(c)
        k = (LM._sig(c), hash((tuple(sorted((str(a), str(b)) for a, b in agreed.items())), tuple(sorted(str(x) for x in srl)))))
    except Exception:                                                      # noqa: BLE001 -- no mark to go by: worked out as before
        return est_model(c)
    d = _EST_KEPT.get(k)
    if d is None:
        d = pickle.dumps(est_model(c))
        _EST_KEPT.clear()
        _EST_KEPT[k] = d
    return pickle.loads(d)


def find_words(LM, by, t):
    """Every word a test may be asked by: its own, Labmate's names, what stands inside it, the common ones (ALSO)."""
    w = [t["words"] or ""] + [n for _k, n in t["lm"]] + [t["mem"] or ""] + [by[i]["name"] for i in (LM.TL.PANELS.get(t["id"]) or ()) if i in by]
    return " ".join(w + [b for a, b in ALSO if t["name"].lower().startswith(a.lower())])


def one_each(items):
    """Labmate holds some tests twice or three times: the search shows one of each (x['h2'] = kept out of it). Nothing is taken off the list itself: an old booking still opens."""
    seen, sets = set(), set(H.sq(x["n"]) for x in items if x["k"] in ("mka", "package"))
    for x in items:
        if x["k"] not in ("test", "profile"):
            continue
        k = (H.sq(x.get("d") or x["n"]), x["r"])
        if k in seen or (x["k"] == "profile" and H.sq(x["n"]) in sets):
            x["h2"] = 1
        seen.add(k)


EST_JS = r"""
(function(){var HR=%RULE%,REC=%REC%,_calc=calc,_draw=draw,_slip=slip,$=function(i){return document.getElementById(i)};
function pl(){var s=$('wpl'),v=s?s.value:'';return v==='*'?($('wpo').value||'').trim():v}
function kk(s){s=String(s||'').toLowerCase().replace(/[^a-z\u0900-\u097f]+/g,'');if(/[\u0900-\u097f]/.test(s)){return s.replace(/\u093c/g,'')}[['sh','s'],['ph','f'],['q','k'],['ck','k'],['w','v'],['z','j']].forEach(function(x){s=s.split(x[0]).join(x[1])});return (s.slice(0,1)+s.slice(1).replace(/[aeiouyh]/g,'')).replace(/(.)\1+/g,'$1')}
function inside(){var k=HR.al[kk(pl())]||pl();return HR.inside.indexOf(k)>=0}
function vis(c){var fr=null;CART.forEach(function(i){if(IT[i].k==='package'&&HR.freec.indexOf(IT[i].c)>=0&&!fr){fr=IT[i].n}});
 if(pl()&&!inside()){return {r:0,ask:1,t:'पूछकर बताएँगे',w:'एरिया से बाहर'}}
 if(!HR.charge){return {r:0,t:'फ़्री',w:''}}
 if(fr){return {r:0,t:'फ़्री',w:fr+' के साथ हमेशा फ़्री'}}if(c.base>HR.above){return {r:0,t:'फ़्री',w:inr(HR.above)+' से ऊपर फ़्री'}}
 return {r:HR.charge,t:inr(HR.charge),w:inr(HR.above)+' से ऊपर होता तो फ़्री'}}
calc=function(){var c=_calc(),u=[],v=[];c.base=c.amt;c.v=null;CART.forEach(function(i){(IT[i].u||[]).forEach(function(n){if(u.indexOf(n)<0)u.push(n)});(IT[i].vl||[]).forEach(function(n){if(v.indexOf(n)<0)v.push(n)})});
 c.u=u;c.vl=v;if(WHEN==='home'&&CART.length){c.v=vis(c);c.amt=c.base+c.v.r}return c};
function notsure(c){return 'Fasting और रिपोर्ट का समय पक्का नहीं है ('+c.u.join(', ')+')। लैब से पूछें।'}
draw=function(){_draw();if(!CART.length){return}var c=calc(),o=$('cart'),ls=o.querySelectorAll('.line'),last=ls[ls.length-1];
 if(c.v&&last){var d=document.createElement('div');d.className='line';d.id='vline';d.innerHTML="<span class='f1'>Home collection"+(c.v.w?"<div class='hint'>"+esc(c.v.w)+"</div>":'')+"</span><b>"+esc(c.v.t)+"</b>";o.insertBefore(d,last)}
 if(c.vl.length){var w=document.createElement('div');w.className='hint';w.id='vials';w.textContent='वायल: '+c.vl.join(' · ');o.appendChild(w)}
 if(c.u.length){$('fx').innerHTML=(c.f?'<b>Fasting ज़रूरी</b>, 10–12 घं खाली पेट। ':'')+'<b>'+esc(notsure(c))+'</b>';$('rp').innerHTML=''}
 var s=$('wps');if(s){var p=pl();s.className='org'+(p&&!inside()?' bad':'');s.textContent=!p?'':inside()?'हमारे एरिया में है ✓':'एरिया से बाहर: पहले Dr Manoj या Dr Bhawna से पूछा जाएगा, फिर बुकिंग पक्की होगी।'}};
window.plc=function(){show('wpo',$('wpl').value==='*');draw()};
slip=function(){var c=calc(),p=window.print,b=$('slip');window.print=function(){};try{_slip()}finally{window.print=p}
 var t=b.querySelector('table'),rw=t?t.rows:[],q=b.querySelector('p');
 if(c.v&&rw.length){var r=t.insertRow(rw.length-1);r.innerHTML='<td>Home collection</td><td class="r">'+esc(c.v.t)+'</td>'}
 if(q){var h=q.innerHTML;if(c.u.length){h=(c.f?'Fasting: 10–12 घंटे खाली पेट आएँ<br>':'')+'Fasting और रिपोर्ट का समय लैब से पूछ लें ('+esc(c.u.join(', '))+')<br>'+h.slice(h.indexOf('Sample:'))}if(c.v&&pl()){h+=', '+esc(pl())}q.innerHTML=h}
 window.print()};
book=function(el){if(!CART.length){return}var c=calc(),e=$('err');if(e){e.style.display='none'}function no(t){if(e){e.textContent=t;e.style.display='block'}else{alert(t)}}
 if(WHEN==='home'&&pl().length<3){no('मोहल्ला चुनें');return}if(WHEN==='home'&&!/^[6-9]\d{9}$/.test(v('bkm').replace(/\D/g,''))){no('घर से सैंपल के लिए Mobile ज़रूरी, 10 अंक');return}
 jpost({a:'book',items:CART.map(function(i){return IT[i].c}),dp:DISC,da:DAMT,slot:WHEN,date:v('wdt'),addr:v('wad'),time:v('wtm'),name:v('bkn'),mob:v('bkm'),amt:c.base,place:pl(),shown:c.v?c.v.r:0},el,function(j){
  if(j.go){location.href=j.go;return}if(j.ask){try{sessionStorage.setItem('nkasked',j.said)}catch(x){}location.reload();return}var o=$('bkok');o.style.display='block';o.textContent=j.said||'बुक हो गया';CART=[];draw();if(el){el.disabled=false}})};
window.hv=function(a,id,el){if(el){el.disabled=true}fetch('%DO%',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify({a:a,id:id})}).then(function(r){return r.json()}).then(function(j){if(j.ok){location.reload()}else{alert(j.error||'नहीं हुआ');if(el){el.disabled=false}}}).catch(function(){alert('नेट नहीं है, फिर से कीजिए');if(el){el.disabled=false}})};
try{var m=sessionStorage.getItem('nkasked');if(m){sessionStorage.removeItem('nkasked');var z=$('bkdone');if(z){z.textContent=m;z.style.display='block'}}}catch(x){}
if(!REC){var b=document.querySelector('#wh button');if(b){b.style.display='none'}when('tom',document.querySelectorAll('#wh button')[1])}
draw()})();
"""
HV_JS = ("<script>window.hv=window.hv||function(a,id,el){if(el){el.disabled=true}fetch('%s',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify({a:a,id:id})}).then(function(r){return r.json()})"
         ".then(function(j){if(j.ok){location.reload()}else{alert(j.error||'नहीं हुआ');if(el){el.disabled=false}}}).catch(function(){alert('नेट नहीं है, फिर से कीजिए');if(el){el.disabled=false}})}</script>" % DO)
PLACE_AT = "<div id='wa' style='display:none'>"


def places_html(r):
    opt = lambda x: "<option value='%s'>%s (%s)</option>" % (esc(x), esc(x), esc(H.SPELT[x][0])) if x in H.SHOWN else "<option>%s</option>" % esc(x)      # noqa: E731
    return ("<div class='lbl'>मोहल्ला</div><select class='in' id='wpl' onchange='plc()' style='width:100%%'><option value=''>चुनें</option><optgroup label='हमारे एरिया में'>%s</optgroup><optgroup label='पहले पूछना है'>%s"
            "<option value='*'>कोई और जगह</option></optgroup></select><div><input class='in' id='wpo' placeholder='जगह का नाम' maxlength='50' oninput='plc()' style='width:100%%;display:none'></div><div class='org' id='wps'></div>" % (
                "".join(opt(x) for x in sorted(r["inside"])), "".join(opt(x) for x in sorted(r["ask"]))))


def _w_estimate(fn):
    def w(*a, **k):
        u = LS.user()
        if not may(u, "estimate"):
            return closed("Estimate")
        g.s1452 = True                                                     # the module's login opens the page, reception's or not
        try:
            r = fn(*a, **k)
        finally:
            g.s1452 = False
        if getattr(r, "status_code", 200) != 200 or not hasattr(r, "get_data"):
            return r
        h = r.get_data(as_text=True)
        if PLACE_AT not in h or "</body>" not in h:
            return r
        rl, rec = H.rule(), LS.is_owner(u) or u in W.rec_logins()
        rl["freec"] = ["PKG:" + x for x in rl["free"]]
        codes = dict((H.sq(x[4:]), x) for x in re.findall(r'"c": "(PKG:[^"]+)"', h))
        rl["freec"] = [codes.get(H.sq(x), "PKG:" + x) for x in rl["free"]]
        rl["al"] = H.spellings(rl)
        h = h.replace(PLACE_AT, PLACE_AT + places_html(rl), 1).replace("</style>", "#wpl{background:#fff}</style>", 1)
        h = h.replace("placeholder='Address' style='width:100%'>", "placeholder='घर का पता' style='width:100%'>", 1)
        h = h.replace('onclick="when(', 'onclick="window.when(')           # F: Chrome gave every element a when() of its own; the four buttons of 'sample when' ran that one and did nothing
        if not rec:                                                        # reception's tabs lead to pages this login does not have
            h = re.sub(r"<div class='tabs'>.*?</div>", "", h, count=1, flags=re.S)
        try:
            c = J.con()
            try:
                top = "<div class='msg' id='bkdone' style='display:none'></div>" + asked(c)
            finally:
                c.close()
        except Exception:                                                  # noqa: BLE001
            top = ""
        fgo = re.search(r"<a class='fgo'.*?</a>", h, re.S)                 # S1464: the search stands first; the ways to the other pages stand under the packages
        h = h.replace(fgo.group(0), "", 1) if fgo else h
        h = h.replace("<div class='bd'>", "<div class='bd'>" + top, 1).replace("<div id='slip'></div>", "<div class='bd'>%s%s</div><div id='slip'></div>" % (links(u, "estimate"), fgo.group(0) if fgo else ""), 1)
        js = EST_JS.replace("%RULE%", json.dumps(rl, ensure_ascii=False).replace("<", "\\u003c")).replace("%REC%", "1" if rec else "0").replace("%DO%", DO)
        i = h.rfind("</body>")
        r.set_data(h[:i] + "<script>%s</script>" % js + h[i:])
        return r
    w.__name__ = getattr(fn, "__name__", "w")
    return w


def asked(c):
    """The home collections that wait for a doctor's word, and the answers the patient has to be told: on the Estimate, on reception's Samples and Home pages."""
    H.ensure(c)
    wait, tell = H.waiting(c), H.to_tell(c)
    if not wait and not tell:
        return ""
    out = []
    for b, v in tell + wait:
        names, _amt = H.bill(b)
        mob = "<a class='kbt' href='tel:%s'>कॉल</a>" % esc(b["mobile"]) if b["mobile"] else ""
        if v["state"] == "no":
            txt, tone = "इस बार घर से नहीं। मरीज़ को लैब आने को कहें।", "r"
        elif v["state"] == "ok":
            txt, tone = "हाँ, घर से लेंगे। Home collection %s, कुल %s। मरीज़ को बता दें।" % (J.inr(v["visit"]) if v["visit"] else "फ़्री", J.inr(b["amount"])), "b"
        else:
            txt, tone = "Dr Manoj और Dr Bhawna से पूछा है, %s" % (LK.t12(v["at"]) if (v["at"] or "")[:10] == J.today() else LK.when(v["at"])), "a"
        out.append(LK.row(b["name"], "%s · %s" % (v["place"], H.when_en(b).replace("Today", "आज")), txt, tone, below=mob + (
            LK.btn("बता दिया", "hv('told',%d,this)" % b["id"], "go") if v["state"] != "ask" else LK.btn("रद्द करें", "if(this.dataset.k){hv('cancel',%d,this)}else{this.dataset.k=1;this.textContent='पक्का? रद्द'}" % b["id"], "rd"))))
    return LK.sec("घर से सैंपल, एरिया से बाहर · %d" % len(out), LK.box(out), "am")


def _w_asked(fn):
    def w(*a, **k):
        r = fn(*a, **k)
        try:
            if getattr(r, "status_code", 200) == 200 and hasattr(r, "get_data") and W.may_rec(LS.user()):
                c = J.con()
                try:
                    s = asked(c)
                finally:
                    c.close()
                h = r.get_data(as_text=True)
                if s and "<div class='bd'>" in h and "</body>" in h:
                    i = h.rfind("</body>")
                    r.set_data((h[:i] + HV_JS + h[i:]).replace("<div class='bd'>", "<div class='bd'>" + s, 1))
        except Exception:                                                  # noqa: BLE001 -- the page as it was
            pass
        return r
    w.__name__ = getattr(fn, "__name__", "w")
    return w


def _w_api(fn):
    """Reception's door: a booking made by a login that has the Estimate, and what the staff are told about the visit."""
    def w(*a, **k):
        j = request.get_json(silent=True)
        if not isinstance(j, dict) or j.get("a") != "book":
            return fn(*a, **k)
        u = LS.user()
        if not may(u, "estimate"):
            return jsonify({"ok": False, "error": "ये आपके लिए नहीं"}), 403
        g.s1452 = True
        try:
            resp = fn(*a, **k)
        finally:
            g.s1452 = False
        rr = resp[0] if isinstance(resp, tuple) else resp
        d = rr.get_json(silent=True) if hasattr(rr, "get_json") else None
        if not d or not d.get("ok"):
            return resp
        if j.get("slot") == "now" and not (LS.is_owner(u) or u in W.rec_logins()):
            return jsonify({"ok": True, "id": d.get("id"), "said": "बुक हो गया · रिसेप्शन पर 'आने वाले' में दिखेगा"})
        if j.get("slot") == "home":
            c = J.con()
            try:
                b, v = H.booking(c, d.get("id")), H.row(c, d.get("id"))
            finally:
                c.close()
            if b and v and v["state"] == "ask":
                return jsonify({"ok": True, "id": b["id"], "ask": True, "said": "%s हमारे एरिया से बाहर है। Dr Manoj और Dr Bhawna से पूछा गया है। मरीज़ को अभी हाँ न कहें, जवाब यहीं दिखेगा।" % v["place"]})
            if b and v:
                x = "Home collection %s" % (J.inr(v["visit"]) if v["visit"] else "फ़्री") + (" (इसी दिन इसी नंबर की विज़िट में लग चुका)" if v["why"] == "same" else "")
                return jsonify({"ok": True, "id": b["id"], "said": "बुक हो गया · %s · %s · कुल %s" % (J.dm(b["day"]), x, J.inr(b["amount"]))})
        return resp
    w.__name__ = getattr(fn, "__name__", "w")
    return w


# ------------------------------------------------------------------------------------------------------------ the doctors' pages (English)
PCSS = (".wrap{max-width:560px}.gr3{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;font-size:16px;font-weight:700}.gr3 span{display:block;font-size:13px;font-weight:600;color:#2C3A36}.sgm{display:flex;gap:6px;flex-wrap:wrap}"
        ".sgm .kbt{flex:1 1 60px}.pls{display:flex;flex-wrap:wrap;gap:8px}.gi{border-color:#1B5E38!important;background:#EEF8F2!important;color:#1B5E38!important}.go2{border-color:#7A4510!important;background:#FFF4E5!important;color:#6B3A0A!important}"
        ".fr{display:flex;align-items:center;justify-content:space-between;gap:12px;font-size:15px;font-weight:600;min-height:48px}.fr input{width:110px;min-height:44px;border:1px solid #7C8F88;border-radius:9px;font:700 17px inherit;text-align:right;padding:0 10px}"
        ".who .kbt{min-width:92px}.who .kbt.on:before{content:'✓ '}")
PJS = r"""
function say2(t){var m=document.getElementById('sv');m.textContent=t;m.hidden=false;clearTimeout(window._t);window._t=setTimeout(function(){m.hidden=true},2500)}
function post(b,cb,el){if(el){el.disabled=true}fetch('%DO%',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)}).then(function(r){return r.json()}).then(function(j){if(el){el.disabled=false}if(j.ok){cb(j)}else{alert(j.error||'Not saved.');if(j.over){location.reload()}}}).catch(function(){if(el){el.disabled=false}alert('Not saved: no connection. Please try again.')})}
function grant(el,t,u){var on=!el.classList.contains('on');post({a:'grant',tool:t,login:u,on:on?1:0},function(j){el.classList.toggle('on',on);el.setAttribute('aria-pressed',on);say2(j.said)},el)}
function num2(k,el){post({a:'num',k:k,v:el.value},function(j){el.value=j.v;say2('Saved')},null)}
function re2(b){post(b,function(){location.reload()},null)}
function addp(){var n=(document.getElementById('np').value||'').trim();if(n.length<3){alert('Please write the locality.');return}re2({a:'place',name:n,to:'inside'})}
function ans(id,yes){var v=0;if(yes){var b=document.querySelector('#c'+id+' .on'),x=b?b.getAttribute('data-v'):'';v=x==='o'?(document.getElementById('o'+id).value||'').replace(/[^0-9]/g,''):x;if(v===''){alert('Please write the charge.');return}}
 post({a:'answer',id:id,yes:yes?1:0,visit:+v},function(){location.reload()},null)}
function pk(el,id){[].forEach.call(el.parentNode.children,function(b){b.classList.toggle('on',b===el)});document.getElementById('o'+id).hidden=el.getAttribute('data-v')!=='o'}
""".replace("%DO%", DO)
TABS = (("who", "Who has what", BASE), ("home", "Home collection", HOME), ("ask", "To confirm", ASK))


def dpage(title, on, u, body, n_ask=0):
    t = "<div class='tabs'>%s</div>" % "".join("<a class='%s' href='%s'>%s</a>" % ("on" if k == on else "", url, esc(n) + (" %d" % n_ask if k == "ask" and n_ask else "")) for k, n, url in TABS if k != "who" or LS.is_owner(u))
    r = W.shell("%s — NK Pathology" % title, LS.header("Staff tools", back="/finance/lab/tests") + t + "<div class='bd'><div id='sv' class='msg' role='status' hidden></div>%s</div>" % body, 200, "en")
    r.set_data(r.get_data(as_text=True).replace("</style>", PCSS + "[hidden]{display:none!important}</style>", 1).replace("</script>", PJS + "</script>", 1))
    return r


def staff():
    """(the lab's people, every other login of the portal)"""
    import lab_collect as C                                                # noqa: PLC0415
    lab = []
    for x in sorted(W.rec_logins(), key=START.find) + list(LS.staff_logins()) + list(C.collectors()) + list(C.centre_logins()) + list(C.dth_logins()) + [y for k in TOOLS for y in logins(k[0])]:
        if x not in lab:
            lab.append(x)
    other = []
    try:
        with open(os.environ.get("TILE_GRANTS_FILE", "/root/portal/tile_grants.json"), encoding="utf-8") as fh:
            other = sorted(x for x in (json.load(fh).get("users") or {}) if x not in lab and not LS.is_owner(x) and x not in W.desk_logins())
    except Exception:                                                      # noqa: BLE001
        pass
    skip = set(W.desk_logins())
    return [x for x in lab if not LS.is_owner(x) and x not in skip], other


def _who(c, u):
    lab, other = staff()

    def btns(tool, xs, on):
        return "".join("<button type='button' class='kbt%s' aria-pressed='%s' onclick=\"grant(this,'%s','%s')\">%s</button>" % (" on" if x in on else "", "true" if x in on else "false", tool, esc(x), esc(LS.who_name(x))) for x in xs)
    body = ""
    for k, name, url, txt in TOOLS:
        on = logins(k)
        body += ("<div class='cd who'><div class='kn'><b style='font-size:17px'>%s</b><a class='kbt' href='%s'>Open</a></div><div class='kl'>%s</div><div class='pls'>%s</div>%s</div>" % (
            esc(name), url, esc(txt), btns(k, lab + [x for x in other if x in on], on), ("<details class='kf'><summary><span>Other staff</span><i>Show</i></summary><div class='pls'>%s</div></details>" % btns(k, [x for x in other if x not in on], on)) if other else ""))
    return dpage("Who has what", "who", u, "<div class='kl'>One tap gives, one tap takes away. The button comes on that person's home by itself.</div>" + body, len(H.waiting(c)))


def _home(c, u):
    H.ensure(c)
    r = H.rule()
    num = lambda k, t, v, w=110: "<label class='fr'><span>%s</span><span>%s<input inputmode='numeric' value='%s' style='width:%dpx' onchange=\"num2('%s',this)\"></span></label>" % (t, "₹ " if k in ("above", "charge") else "", v, w, k)     # noqa: E731
    names = [p["name"].replace("\u00a0", " ") for p in _packs(c)]
    free = [H.sq(x) for x in r["free"]]
    pk = lambda n: "<button type='button' class='kbt%s' onclick=\"re2({a:'free',name:%s,on:%d})\">%s</button>" % (" gi" if H.sq(n) in free else "", esc(json.dumps(n)), 0 if H.sq(n) in free else 1, esc(n))      # noqa: E731
    pl = lambda n, to, cl: "<button type='button' class='kbt %s' onclick=\"re2({a:'place',name:%s,to:'%s'})\">%s</button>" % (cl, esc(json.dumps(n)), to, esc(n))      # noqa: E731
    body = ("<div class='cd'><h2 style='border:0;padding:0'>The charge</h2>%s%s<div class='lbl'>Always free: tap to take one off</div><div class='pls'>%s</div><details class='kf'><summary><span>Make another package always free</span><i>Show</i></summary><div class='pls'>%s</div></details>"
            "<div class='kl'>Counted on what the patient pays after the discount, for the whole visit. The charge is taken once a visit.</div></div>" % (
                num("above", "Free when the bill is above", "{:,}".format(r["above"])), num("charge", "Otherwise, for each visit", "{:,}".format(r["charge"])),
                "".join(pk(n) for n in (names if names else r["free"]) if H.sq(n) in free) or "<span class='kl'>None.</span>", "".join(pk(n) for n in names if H.sq(n) not in free)))
    body += ("<div class='cd'><h2 style='border:0;padding:0'>Service area</h2><div class='kl'>Tap a name to move it between Inside and Ask first. Any place not here also asks first.</div><div class='lbl'>Inside: %d</div><div class='pls'>%s</div><div class='lbl'>Ask first: %d</div><div class='pls'>%s</div>"
             "<div class='ku'><input class='in' id='np' maxlength='50' placeholder='Another locality' style='flex:1'>%s</div></div>" % (
                 len(r["inside"]), "".join(pl(n, "ask", "gi") for n in r["inside"]), len(r["ask"]), "".join(pl(n, "inside", "go2") for n in r["ask"]), LK.btn("Add as inside", "addp()", "go")))
    body += ("<div class='cd'><h2 style='border:0;padding:0'>Lines for patients and staff</h2>%s<div class='kl'>Shows as “%d+ years” now, and moves by itself each year.</div><div class='kl'>The lines below stay off until they are true. On puts the line on the Why NK card.</div><div class='pls'>%s</div></div>" % (
        num("phone", "Lab phone, printed on the rate list", LS.setting("lab.phone.shown", ""), 140) + num("since", "Dr Bhawna's experience since", LS.setting("lab.doctor.since", "1997")), years(),
        "".join("<button type='button' class='kbt%s' style='white-space:normal;padding:6px 10px' onclick=\"re2({a:'line',k:'%s',on:%d})\">%s: %s</button>" % (" gi" if line(k) else "", k, 0 if line(k) else 1, esc(t), "On" if line(k) else "Off") for k, t in LINES)))
    return dpage("Home collection", "home", u, body, len(H.waiting(c)))


def _packs(c):
    import lab_master as LM                                                # noqa: PLC0415
    return [p for p in LM.master(c)["packs"] if p["kind"] == "pkg" and p["on"] and p["price"]]


def _ask(c, u):
    H.ensure(c)
    xs, r = H.waiting(c), H.rule()
    body = ""
    for b, v in xs:
        names, amt = H.bill(b)
        km = H.KM.get(H.sq(v["place"]))
        i = b["id"]
        ch = [("0", "Free"), ("100", "₹100"), ("200", "₹200")]
        if r["charge"] not in (0, 100, 200):
            ch.insert(1, (str(r["charge"]), J.inr(r["charge"])))
        pre = str(r["charge"])
        note = {"above": "Inside the area this bill would be free. This place is outside, so you decide.", "below": "Inside the area it would be %s." % J.inr(r["charge"])}.get(
            v["why"], "%s is free inside the area. This place is outside, so you decide." % v["why"])
        body += ("<div class='cd' id='c%d'><div style='font-size:22px;font-weight:800'>%s</div>%s<div class='gr3'><div><span>When</span>%s</div><div><span>Bill</span>%s, %s</div><div><span>Patient</span>%s</div><div><span>Asked by</span>%s, %s</div></div><div class='kl'>%s</div>%s"
                 "<div class='lbl'>Collection charge for this visit</div><div class='kl'>%s</div><div class='sgm'>%s<button type='button' class='kbt' data-v='o' onclick=\"pk(this,%d)\">Other</button></div><input class='in' id='o%d' inputmode='numeric' placeholder='₹' hidden>"
                 "<button type='button' class='kbt gn' style='min-height:54px;font-size:17px' onclick='ans(%d,1)'>Yes, collect</button><button type='button' class='kbt rd' onclick='ans(%d,0)'>No, ask the patient to come</button></div>" % (
                     i, esc(v["place"]), "<div class='kl'>About %.1f km from the lab in a straight line</div>" % km if km else "", esc(H.when_en(b)), esc(names), esc(J.inr(amt)), esc(b["name"] or "—"), esc(LS.who_name(v["who"])),
                     esc(LK.t12(v["at"]) if v["at"][:10] == J.today() else LK.when(v["at"])), esc(b["address"] or ""), "<div class='ku'><a class='kbt' href='tel:%s'>Call the patient</a></div>" % esc(b["mobile"]) if b["mobile"] else "", esc(note),
                     "".join("<button type='button' class='kbt%s' data-v='%s' onclick=\"pk(this,%d)\">%s</button>" % (" on" if x == pre else "", x, i, w) for x, w in ch), i, i, i, i))
    if xs:
        body += "<div class='kl'>Dr Manoj and Dr Bhawna both have this. The first answer stands, and reception sees it at once.</div>"
    else:
        body = "<div class='cd'><b>Nothing waits for an answer.</b><div class='kl'>A home collection from outside the area comes here, and to both phones.</div></div>"
    lo = (dt.date.fromisoformat(J.today()) - dt.timedelta(days=14)).isoformat()
    old = [(b, v) for b, v in H.rows(c, "ans_at>=?", (lo,))][::-1]
    if old:
        body += "<h2>Answered in the last two weeks</h2>" + LK.box([LK.row(v["place"], "%s · %s" % (H.when_en(b), H.bill(b)[0]), "%s: %s" % (LS.who_name(v["ans_by"]), H.said(v))) for b, v in old[:20]])
    return dpage("To confirm", "ask", u, body, len(xs))


# ------------------------------------------------------------------------------------------------------------ the saves
def keep(c, key, value, who):
    """A finance setting, with who and when and what it was in lab_answer."""
    con = LS._fin()
    if con is None:
        raise ValueError("The settings could not be opened just now.")
    old = con.execute("SELECT value FROM setting WHERE key=?", (key,)).fetchone()
    con.execute("INSERT INTO setting (key, value, note) VALUES (?,?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, value, "S1452 (NK Pathology)"))
    con.commit()
    LS.answer(c, "m_tool", key, "value", value, who, "tools", old=old[0] if old else None)
    c.commit()


def do():
    u = LS.user()
    j = request.get_json(silent=True) if request.is_json else None
    bad = lambda t, code=400, **k: (jsonify(dict(k, ok=False, error=t)), code)                          # noqa: E731
    if not isinstance(j, dict):
        return bad("JSON only", 415)
    a = str(j.get("a") or "")
    staff_tap = a in ("cancel", "told")
    if not u or not (W.may_rec(u) or may(u, "estimate") if staff_tap else LS.is_owner(u) if a == "grant" else may_set(u)):
        return bad("ये आपके लिए नहीं" if staff_tap else "This is not for this login.", 403)
    try:
        c = J.con()
    except Exception:                                                      # noqa: BLE001
        return bad("The lab's data could not be opened just now. Please try again in a minute.", 503)
    try:
        H.ensure(c)
        bid = J.as_int(j.get("id"))
        if a == "cancel":
            return jsonify(ok=True) if H.cancel(c, bid, u) else bad("इसका जवाब आ चुका है। पेज फिर से खोलें।")
        if a == "told":
            return jsonify(ok=True) if H.told(c, bid) else bad("ये पहले ही बता दिया गया")
        if a == "answer":
            try:
                v = int(round(float(j.get("visit") or 0)))
            except (TypeError, ValueError):
                return bad("Please write the charge in rupees.")
            if not 0 <= v <= 5000:
                return bad("The charge can be up to ₹5,000.")
            x = H.answer(c, bid, u, bool(j.get("yes")), v)
            return bad(x, 409, over=True) if x else jsonify(ok=True)
        if a == "grant":
            t, who = str(j.get("tool") or ""), str(j.get("login") or "").strip().lower()
            lab, other = staff()
            if t not in [x[0] for x in TOOLS] or who not in lab + other:
                return bad("Unknown.")
            xs = [x for x in logins(t) if x != who] + ([who] if j.get("on") else [])
            keep(c, "lab.tool.%s.logins" % t, ",".join(xs) or "-", u)
            name = next(x[1] for x in TOOLS if x[0] == t)
            return jsonify(ok=True, said="%s %s %s" % (LS.who_name(who), "now has" if j.get("on") else "no longer has", name))
        if a == "num":
            k = str(j.get("k") or "")
            lim = {"above": ("lab.home.free_above", 0, 100000), "charge": ("lab.home.charge", 0, 5000), "since": ("lab.doctor.since", 1960, int(J.today()[:4])), "phone": ("lab.phone.shown", 6 * 10 ** 9, 10 ** 10 - 1)}.get(k)
            s = re.sub(r"[,\s₹]", "", str(j.get("v") or ""))
            if lim is None or not s.isdigit() or not lim[1] <= int(s) <= lim[2]:
                return bad("Please write it in figures.")
            keep(c, lim[0], str(int(s)), u)
            return jsonify(ok=True, v="{:,}".format(int(s)) if k not in ("since", "phone") else s)
        r = H.rule()
        if a == "free":
            n = H.clean(j.get("name"))
            if H.sq(n) not in [H.sq(p["name"]) for p in _packs(c)] and H.sq(n) not in [H.sq(x) for x in r["free"]]:
                return bad("Unknown package.")
            keep(c, "lab.home.free_packs", "|".join([x for x in r["free"] if H.sq(x) != H.sq(n)] + ([n] if j.get("on") else [])), u)
            return jsonify(ok=True)
        if a == "place":
            n, to = H.clean(j.get("name")).replace("|", " ")[:50], j.get("to")
            if len(n) < 3 or to not in ("inside", "ask"):
                return bad("Please write the locality.")
            for k, key in (("inside", "lab.home.inside"), ("ask", "lab.home.ask")):
                xs = [x for x in r[k] if H.sq(x) != H.sq(n)] + ([n] if k == to else [])
                if xs != r[k]:
                    keep(c, key, "|".join(xs), u)
            return jsonify(ok=True)
        if a == "line":
            if j.get("k") not in [x[0] for x in LINES]:
                return bad("Unknown.")
            keep(c, "lab.line." + j["k"], "1" if j.get("on") else "0", u)
            return jsonify(ok=True)
        return bad("Unknown.")
    except ValueError as ex:
        return bad(str(ex))
    finally:
        c.close()


# ------------------------------------------------------------------------------------------------------------ the buttons on the homes
def mine():
    """The modules of this login, or of the one whose home the owner previews (?as=)."""
    u = LS.user()
    if not u:
        return jsonify(ok=False), 403
    who = u
    if LS.is_owner(u):
        who = str(request.args.get("as") or "").strip().lower()
    r = jsonify(ok=True, kit=KIT, tools=[{"id": k, "name": n, "url": url} for k, n, url, _t in TOOLS if who and W.on() and who in logins(k)])
    r.headers["Cache-Control"] = "no-store"
    return r


JS = r"""(function(){if(window._nkt)return;window._nkt=1;
function go(){var q=location.search.match(/[?&]as=([a-z0-9_.-]+)/i);
fetch('%API%'+(q?'?as='+encodeURIComponent(q[1]):''),{credentials:'same-origin',cache:'no-store'}).then(function(r){return r.ok?r.json():null}).then(function(d){
 var T=d&&d.ok?d.tools:[];if(!T.length)return;
 T=T.filter(function(t){return !document.querySelector('a[href="'+t.url+'"]')});if(!T.length)return;
 var g=document.querySelector('div.lab .g3'),n=document.querySelector('div.nk'),f=document.querySelector('#s1397foot')||document.querySelector('.foot');
 function a(t,c){var x=document.createElement('a');x.href=t.url;x.setAttribute('data-nkt',t.id);if(c)x.className=c;return x}
 if(g){T.forEach(function(t){var x=a(t,'tl'),s=document.createElement('span');s.textContent=t.name;x.appendChild(s);g.appendChild(x)});return}
 if(n){T.forEach(function(t){var x=a(t,'u');x.textContent=t.name;n.insertBefore(x,n.querySelector('a.go'))});return}
 var b=document.createElement('div');b.id='nktools';b.setAttribute('style','display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;margin:10px 0;background:#F4EEF9;border:1px solid #D9CBE6;border-radius:11px;padding:8px');
 var h=document.createElement('b');h.textContent='NK Pathology';h.setAttribute('style','grid-column:1/-1;color:#7A4E9E;font-size:14px');b.appendChild(h);
 T.forEach(function(t){var x=a(t);x.textContent=t.name;x.setAttribute('style','display:flex;align-items:center;justify-content:center;text-align:center;min-height:46px;padding:2px 6px;background:#fff;border:1px solid #D9CBE6;border-radius:8px;font-size:14px;font-weight:700;color:#101C19;text-decoration:none');b.appendChild(x)});
 if(f&&f.parentNode){f.parentNode.insertBefore(b,f)}else{document.body.appendChild(b)}
}).catch(function(){})}
if(document.readyState==='loading'){document.addEventListener('DOMContentLoaded',go)}else{go()}})();
""".replace("%API%", API)


def script():
    return Response(JS, mimetype="application/javascript", headers={"Cache-Control": "no-cache"})


# ------------------------------------------------------------------------------------------------------------ mounting
_may_rec, _modules = W.may_rec, W.modules


def may_rec(u):
    """Reception's pages for reception's logins, as ever; while the Estimate (or its booking) is being answered, the module's own list has already said yes."""
    try:
        if g.get("s1452"):
            return True
    except RuntimeError:
        pass
    return _may_rec(u)


def modules(u):
    out = _modules(u)
    for k, n, url, txt in TOOLS:
        m = {"id": "lab.tool." + k, "state": "live", "what": "%s: %s" % (n, txt), "door": API, "method": "GET", "page": url, "who": W._logins(logins(k), {"owner"}), "card": SCRIPT}
        m["for_you"] = bool(LS.is_owner(u) or may(u, k))
        out.append(m)
    return out


def _tabs(active, n_rep=None, _old=W.rec_tabs):
    """Reception's tabs, the Estimate only for a login that has it."""
    h = _old(active, n_rep)
    try:
        u = LS.user()
        if u and not may(u, "estimate"):
            h = re.sub(r"<a class='[^']*' href='%s'>[^<]*</a>" % re.escape(W.EST), "", h)
    except RuntimeError:
        pass
    return h


def _wrap(state):
    vf = state.app.view_functions
    how = {"s1297_estimate": _w_estimate, "s1282_samples": _w_asked, "s1304_home": _w_asked, "s1282_api": _w_api}
    for ep, fn in list(vf.items()):
        w = how.get(ep.rsplit(".", 1)[-1])
        if w and not getattr(fn, "_s1452", False):
            vf[ep] = w(fn)
            vf[ep]._s1452 = True


def attach(bp, fin_db_getter=None):
    """Called by lab_door.py, after lab_collect, lab_finder and Dr Bhawna's pages."""
    if LS._fin_db is None and fin_db_getter is not None:
        LS._fin_db = fin_db_getter
    if not getattr(W.book, "_s1452", False):
        W.book, W.est_model, W.may_rec, W.modules, W.rec_tabs = H.wrap_book(W.book), est_kept, may_rec, modules, _tabs
        W.MODULES_VERSION += 1
    bp.add_url_rule(BASE, "s1452_who", frame(_who, "Staff tools", LS.is_owner))
    bp.add_url_rule(HOME, "s1452_home", frame(_home, "Home collection", may_set))
    bp.add_url_rule(ASK, "s1452_ask", frame(_ask, "To confirm", may_set))
    bp.add_url_rule(RATES, "s1452_rates", frame(_rates, "Rate list", lambda u: may(u, "rates")))
    bp.add_url_rule(WHY, "s1452_why", frame(_why, "Why NK", lambda u: may(u, "why")))
    bp.add_url_rule(DO, "s1452_do", do, methods=["POST"])
    bp.add_url_rule(API, "s1452_mine", mine)
    bp.add_url_rule(SCRIPT, "s1452_js", script)
    bp.record(_wrap)
    return bp

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_notes.py -- S1727_LAB_NOTES_MARKS_SLIPS (NK Pathology, session 818, 29-Dec-2026; his 21:52: "Put these at a place where they can be easily retrieved from the system";
Labmate's support: a note is formatted in Notepad and pasted from there, else its layout is spoilt).
  /finance/lab/tools/notes          the report notes to put into Labmate, each to download as a Notepad file; 'to paste' apart from 'already in Labmate'
  /finance/lab/tools/notes/file     ?n=<number>: the one note as .txt (Windows line ends)     /finance/lab/tools/notes/all   all of them in one .zip
  /finance/lab/tools/notes/sheet    all the wordings on one sheet to print, for Dr Bhawna to approve and sign
ONE source: the wording saved on the Report fixes page (lab_note_fix, lab_report_check.py); a change made there is in the file at once. Until it is OK'd there or here a note
is a DRAFT: the staff see that it waits, only he and Dr Bhawna can download it, and its file name begins with DRAFT. A staff tool like the others (lab_tools): given and taken
on 'Who has what', its button comes on that login's home by itself; it starts with NK's two lab logins. Labmate is never written. No patient is here."""
import io
import re
import zipfile

from flask import Response, request

import lab_journey as J
import lab_journey_web as W
import lab_look as LK
import lab_masters_page as P
import lab_report_check as RC
import lab_staff as LS
import lab_tools as LT

KIT = "S1727_LAB_NOTES_MARKS_SLIPS"
PAGE = LT.BASE + "/notes"
START = ["ranjit", "sukhveer"]
TOOL = ("notes", "रिपोर्ट के नोट", PAGE, "The report notes for Labmate, each as a Notepad file to paste. A note can be downloaded by the staff only after Dr Bhawna's OK.")
esc = LK.esc
_logins, _links = LT.logins, LT.links
# Labmate's id of the note: (the number, the title, what Dr Bhawna is asked to look at)
VALUE = "The line for the patient's result is kept: the staff type the result there."
ORDER = {"376": (1, "HbA1c", ""), "327": (2, "HbA1c", VALUE), "417": (3, "Vitamin B12", VALUE), "387": (4, "Anti-HCV", "Labmate's present note has only the words 'Positive Negative'. The result itself is typed in the result box, as now."),
         "328": (5, "HIV", ""), "282": (6, "HIV", ""), "238": (7, "RA factor", "The line for the patient's result is kept. 50 IU/mL stands in both the second and the third line, as in Labmate today. Please confirm the ranges."),
         "33": (8, "TSH", VALUE), "409": (9, "Free T4", VALUE), "115": (10, "Lipid profile", ""), "302": (11, "Lipid profile", ""),
         "5": (12, "HbA1c", VALUE), "280": (13, "HbA1c", VALUE), "236": (14, "CRP", VALUE), "406": (15, "Vitamin D", VALUE), "418": (16, "Vitamin B12", VALUE), "383": (17, "Platelet count", "")}
HIV = "The words NON REACTIVE are kept, because the staff choose this note to report a non-reactive result. It must never be chosen for a reactive one. Please confirm, or ask for a blank to type the result in."
LIPID = "Labmate's present note calls HDL low below 35 mg/dL; this wording says below 40. The old line on cholesterol above 220 is left out. Please confirm both."
for k_, w_ in (("328", HIV), ("282", HIV), ("115", LIPID), ("302", LIPID)):
    ORDER[k_] = ORDER[k_][:2] + (w_,)
LAYOUT = ("5", "280", "236", "406", "418", "383")                          # Labmate had the new words on 29-Dec-2026: the file only tidies the layout
RESULT = re.compile(r"(?im)value\s*(?:%\s*HbA[1I]C\s*)?=|^\s*25 Hydroxy Vitamin D\s*=?\s*(?:ng|$)|B12 TOTAL|NON[ -]REACTIVE\s*$")


def logins(tool):
    return list(START) if tool == "notes" and LS.setting("lab.tool.notes.logins", None) is None else _logins(tool)


def links(u, here):
    """The row of tools on the Estimate and the rate list is for prices: this one is not among them."""
    h = re.sub(r"<a class='kbt' href='%s'>[^<]*</a>" % PAGE, "", _links(u, here))
    return h if "<a " in h else ""


def items(c):
    """[{n, title, look, code, cid, test, note, text, st, ok_by, layout, lost}] -- every note with a saved wording, in the sheet's order"""
    out = []
    for x in RC.model(c)["notes"]:
        if not x["fix"]:
            continue
        n, title, look = ORDER.get(x["cid"], (0, x["tname"].title(), ""))
        t = x["fix"]["proposed"]
        out.append({"n": n, "title": title, "look": look, "code": x["code"], "cid": x["cid"], "test": x["tname"], "note": x["name"], "text": t, "ok_by": x["fix"].get("ok_by") or "",
                    "st": x["st"], "ok": x["fix"]["state"] == "approved", "layout": x["cid"] in LAYOUT, "lost": bool(RESULT.search(t) and not RESULT.search(x["text"]))})
    out.sort(key=lambda x: (x["n"] or 999, x["code"], x["cid"]))
    for i, x in enumerate(out):
        x["n"] = x["n"] or 18 + sum(1 for y in out[:i] if y["n"] >= 18)
    return out


def fname(x):
    w = lambda s: re.sub(r"[^A-Za-z0-9]+", "-", s).strip("-")             # noqa: E731
    return "%s%02d_%s_%s.txt" % ("" if x["ok"] else "DRAFT_", x["n"], w(x["title"]), w(x["note"]))


def data(x):
    t = "\r\n".join(ln.rstrip() for ln in x["text"].replace("\r\n", "\n").strip("\n").split("\n")) + "\r\n"
    return t.encode("ascii") if t.isascii() else t.encode("utf-8-sig")


def _send(body, name, mime):
    return Response(body, mimetype=mime, headers={"Content-Disposition": "attachment; filename=%s" % name, "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"})


def file(c, u):
    x = next((x for x in items(c) if str(x["n"]) == (request.args.get("n") or "")), None)
    if x is None:
        return W.shell("Report notes", LS.header("Report notes", back=PAGE) + "<div class='bd'><div class='err'>That note is not here any more.</div></div>", 404, "en")
    if not (x["ok"] or LT.may_set(u)):
        return W.shell("Report notes", LS.header("Report notes", back=PAGE) + "<div class='bd'><div class='err'>इस नोट पर अभी Dr Bhawna की OK बाकी है।</div></div>", 403, "en")
    return _send(data(x), fname(x), "text/plain")


def allfiles(c, u):
    xs = [x for x in items(c) if x["ok"] or LT.may_set(u)]
    if not xs:
        return W.shell("Report notes", LS.header("Report notes", back=PAGE) + "<div class='bd'><div class='err'>अभी कोई नोट OK नहीं हुआ है।</div></div>", 403, "en")
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z:
        for x in xs:
            z.writestr(("1_TO_PASTE/" if not x["layout"] else "2_ALREADY_IN_LABMATE/") + fname(x), data(x))
    return _send(b.getvalue(), "NK_report_notes%s.zip" % ("" if all(x["ok"] for x in xs) else "_DRAFT"), "application/zip")


CSS = (".nt{display:flex;flex-direction:column;gap:7px}.nt b{font-size:16px}.nt small{font-size:13px;font-weight:500;color:#2C3A36}.nt pre{white-space:pre-wrap;font:500 13px/1.45 Consolas,monospace;background:#F4F7F6;border-radius:8px;padding:8px;margin:6px 0;"
       "user-select:none;-webkit-user-select:none}.nt .chip{align-self:flex-start;border-radius:6px;padding:2px 8px;font-size:13px;font-weight:700;background:#FCEBD9;color:#8A3B12}.nt .chip.g{background:#DDF0E3;color:#0F5132}"
       ".nt .bad{color:#8A1C1C;font-weight:700;font-size:14px}.bg{display:flex;gap:8px;flex-wrap:wrap}.bg .kbt{flex:1 1 150px;min-height:46px}.how{line-height:1.6;font-size:15px}")
JS = r"""function ntOk(b){if(!confirm('OK this wording? The staff can then download it and paste it into Labmate.'))return;b.disabled=true;
fetch('%DO%',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify({act:'approve',code:b.getAttribute('data-code'),cid:b.getAttribute('data-cid'),text:''})})
.then(function(r){return r.json()}).then(function(j){if(j.ok){location.reload()}else{alert(j.error||'Not saved.');b.disabled=false}}).catch(function(){alert('Not saved: no connection.');b.disabled=false})}""".replace("%DO%", RC.DO)


def card(x, can):
    chip = "<span class='chip g'>Done: Labmate shows it</span>" if x["st"] == "done" else "<span class='chip g'>OK · %s</span>" % esc(LS.who_name(x["ok_by"])) if x["ok"] else "<span class='chip'>DRAFT · Dr Bhawna की OK बाकी</span>"
    b = ""
    if x["ok"] or can:
        b = "<a class='kbt%s' href='%s/file?n=%d'>Download %02d</a>" % (" gn" if x["ok"] else "", PAGE, x["n"], x["n"])
    if can and not x["ok"]:
        b += "<button type='button' class='kbt' data-code='%s' data-cid='%s' onclick='ntOk(this)'>OK this wording</button>" % (esc(x["code"]), esc(x["cid"]))
    return ("<div class='cd nt'><b>%02d · %s</b><small>Labmate: %s (%s), note “%s”</small>%s%s<div class='bg'>%s</div><details><summary>See the words</summary><pre>%s</pre></details></div>") % (
        x["n"], esc(x["title"]), esc(x["test"]), esc(x["code"]), esc(x["note"]), chip,
        "<div class='bad'>Labmate के इस नोट में रिज़ल्ट लिखने की लाइन नहीं है। नया नोट डालने तक इसे न चुनें।</div>" if x["lost"] else "", b, esc(x["text"]))


def page(c, u):
    xs, can = items(c), LT.may_set(u)
    wait = sum(1 for x in xs if not x["ok"])
    h = ("<div class='cd how'><b>Notepad से ही paste करें, इस पेज से नहीं।</b><br>1. Download दबाएँ, फाइल Notepad में खुलेगी।<br>2. Ctrl+A, फिर Ctrl+C।<br>3. Labmate में उसी टेस्ट का उसी नाम का नोट खोलें, पुराना हटाकर Ctrl+V।"
         "<br>4. एक रिपोर्ट छापकर देखें। पहले एक ही नोट डालकर देखें, फिर बाकी।<br>5. नोट का नाम न बदलें।</div>")
    if wait:
        h += "<div class='cd'><b>%d of %d are drafts.</b><div class='kl'>Dr Bhawna की OK के बाद ही Labmate में डालें।%s</div></div>" % (
            wait, len(xs), " To change a wording, use the <a href='%s'>Report fixes</a> page; the file follows it." % RC.PAGE if can else "")
    if xs and (can or wait < len(xs)):
        h += "<div class='bg'><a class='kbt' href='%s/all'>Download all (zip)</a>%s</div>" % (PAGE, "<a class='kbt' href='%s/sheet'>Sheet for Dr Bhawna</a>" % PAGE if can else "")
    for title, part in (("To paste into Labmate", [x for x in xs if not x["layout"]]), ("New words already in Labmate: only to tidy the layout", [x for x in xs if x["layout"]])):
        if part:
            h += LK.sec("%s · %d" % (title, len(part)), "".join(card(x, can) for x in part))
    if not xs:
        h += "<div class='cd'>No note is waiting.</div>"
    r = W.shell("Report notes — NK Pathology", LS.header("Report notes", back=LT.BASE + "/labmate" if can else None) + "<div class='bd'>%s</div>" % h, 200, "en")
    r.set_data(r.get_data(as_text=True).replace("</style>", CSS + "</style>", 1).replace("</script>", (JS if can else "") + "</script>", 1))
    r.headers["Cache-Control"] = "no-store"
    return r


def sheet(c, u):
    """The wordings once each (a wording used by more than one note is read once), to print and sign."""
    xs, g = items(c), {}
    for x in xs:
        g.setdefault(x["text"], []).append(x)
    b = []
    for i, (t, ys) in enumerate(g.items(), 1):
        looks = list(dict.fromkeys(y["look"] for y in ys if y["look"]))
        b.append("<div class='b'><h2>%d. %s</h2><div class='s'>%s</div><pre>%s</pre>%s<div class='k'>%s</div></div>" % (
            i, esc(ys[0]["title"]), "<br>".join("File %02d: %s, note “%s”%s" % (y["n"], esc(y["test"]), esc(y["note"]), " (new words already in Labmate)" if y["layout"] else "") for y in ys), esc(t),
            "".join("<div class='l'><b>Please look:</b> %s</div>" % esc(w) for w in looks),
            "OK given: %s" % esc(LS.who_name(ys[0]["ok_by"])) if all(y["ok"] for y in ys) else "&#9744; OK &nbsp;&nbsp; &#9744; Change: ______________________________________________"))
    return Response("<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>Report notes for approval</title><style>@page{size:A4;margin:13mm}"
                    "body{font:11pt/1.4 Arial,sans-serif;color:#111;background:#fff;max-width:190mm;margin:0 auto;padding:10px}h1{font-size:17pt;margin:0 0 4px}.b{break-inside:avoid;border:1px solid #999;padding:8px 10px;margin:9px 0}"
                    ".b h2{font-size:12.5pt;margin:0 0 3px}pre{font:9.3pt/1.35 Consolas,monospace;background:#f3f3f3;padding:7px;margin:6px 0;white-space:pre-wrap}.s{font-size:9.5pt;color:#333}.l{font-size:10pt;margin:4px 0}"
                    ".k{margin-top:6px;font-size:10.5pt}.p{font:600 16px Arial;padding:12px 18px;margin:8px 8px 8px 0}@media print{.np{display:none}}</style></head><body><div class='np'><button class='p' onclick='print()'>Print</button><a href='%s'>Back</a></div>"
                    "<h1>Report notes for Labmate: for Dr Bhawna's approval</h1><div class='s'>NK Pathology · printed %s · %d notes, %d wordings to read. The blank in a result line is where the staff type the result.</div>%s"
                    "<p style='margin-top:22px'>Signature: ______________________________ &nbsp;&nbsp; Date: ______________</p></body></html>" % (PAGE, esc(J.today()), len(xs), len(g), "".join(b)),
                    mimetype="text/html", headers={"Cache-Control": "no-store"})


def attach(bp, fin_db_getter=None):
    """Called by lab_door.py, after lab_report_check and every tool that wraps its logins."""
    if LS._fin_db is None and fin_db_getter is not None:
        LS._fin_db = fin_db_getter
    if TOOL not in LT.TOOLS:
        LT.TOOLS = LT.TOOLS + (TOOL,)
        LT.logins, LT.links = logins, links
        W.MODULES_VERSION += 1
    ok = lambda u: LT.may(u, "notes")                                      # noqa: E731
    for path, fn, may in (("", page, ok), ("/file", file, ok), ("/all", allfiles, ok), ("/sheet", sheet, LT.may_set)):
        bp.add_url_rule(PAGE + path, "s1727_%s" % (fn.__name__), LT.frame(fn, "Report notes", may))
    return bp


if __name__ == "__main__":
    c_ = P.con_ro()
    xs_ = items(c_)
    c_.close()
    print("NOTES %d, drafts %d, one source %s" % (len(xs_), sum(1 for x in xs_ if not x["ok"]), "lab_note_fix"))

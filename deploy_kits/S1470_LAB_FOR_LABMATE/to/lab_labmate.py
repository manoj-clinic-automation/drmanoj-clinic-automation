# -*- coding: utf-8 -*-
"""lab_labmate.py -- S1470_LAB_FOR_LABMATE (NK Pathology, session 734, 18-Dec-2026). Asked for on 17-Dec ('every change joins a to-correct-in-Labmate list, closed when Labmate's own
copy shows it; a simple spreadsheet, or a copy-paste message for a few') and left out of S1445; his 16:04: 'was to be made a part of rates build which is live today?'.

  /finance/lab/tools/labmate        what Labmate's own support is to change: each rate he decided that Labmate's newest copy does not show, and the tests Labmate has no entry for
                                    (setting lab.labmate.add, LBC to begin with). The message to copy, the Excel file. A line leaves by itself when Labmate shows the change.
  /finance/lab/tools/labmate.xlsx   the same list as a file
A MODULE of lab_tools ('labmate'): he and Dr Bhawna open it; given to nobody until he gives it on /finance/lab/tools. No cost, no patient. Labmate is never written."""
import datetime as dt
import json
import os
import re
import sys

from flask import Response, jsonify, request

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import lab_discharge as LD                                                 # noqa: E402
import lab_journey as J                                                    # noqa: E402
import lab_journey_web as W                                                # noqa: E402
import lab_look as LK                                                      # noqa: E402
import lab_staff as LS                                                     # noqa: E402
import lab_tools as LT                                                     # noqa: E402

KIT = "S1470_LAB_FOR_LABMATE"
PAGE, FILE, DO = LT.BASE + "/labmate", LT.BASE + "/labmate.xlsx", LT.BASE + "/labmate/do"
TOOL = ("labmate", "For Labmate", PAGE, "The rates and new tests Labmate's support has to enter: an Excel file and a message to copy.")
ADD, FIRST = "lab.labmate.add", "x:lbc"
FEW = 12                                                                   # up to so many, the message carries the lines itself
KNOWN = {"x:lbc": ("LBC (LIQUID BASED CYTOLOGY)", r"\bLBC\b|LIQUID\s+BASED", "the same group as PAP SMEAR REPORT (G05S01T27)")}
esc = LK.esc


def _clean(s):
    return re.sub(r"\s+", " ", str(s or "")).strip()


def rates(m5):
    """[(code, Labmate's name, its rate now, the right rate, 'test' | 'package')]. A sub-line Labmate charges nothing for is left alone: a rate on it would be added to every bill."""
    import lab_masters_page as P                                           # noqa: PLC0415
    by, out, seen = m5["by_code"], {}, {}
    for x in by.values():
        if not x.get("off"):
            seen[_clean(x["name"]).upper()] = seen.get(_clean(x["name"]).upper(), 0) + 1

    def put(code, new, kind):
        x = by.get(code) or {}
        if new and x.get("rate") and not x.get("off") and not P._close(x["rate"], new):
            nm = _clean(x["name"])
            out[code] = (code, nm + (" (only this code: another entry has the same name)" if seen.get(nm.upper(), 0) > 1 else ""), float(x["rate"]), float(new), kind)
    for r in m5["rows"] + m5["profs"]:
        if r.get("agreed") and r.get("rate") is not None:
            put(r["code5"], r["rate"], "test")
    for d in m5["mka"]:                                                    # his own set's rate stands above a row of the same code
        if d.get("lm"):
            out.pop(d["lm"]["code"], None)
            if d.get("verified"):
                put(d["lm"]["code"], P.num((d.get("v") or {}).get("rate")), "package")
    for d in m5["m"]["pkgs"]:                                              # NK's packages alone: a package called like a test is not that test
        x = d.get("lm") or {}
        if str(x.get("code") or "").startswith("G00S05") and d.get("agreed"):
            put(x["code"], P.num((d.get("now") or {}).get("offer")), "package")
    return sorted(out.values(), key=lambda r: (r[4] == "package", r[0]))


def wanted():
    return [x.strip() for x in (LS.setting(ADD, None) or FIRST).split("|") if x.strip() and x.strip() != "-"]


def _entry(t):
    nm, _rx, grp = KNOWN.get(t["id"], (t["name"].upper(), "", ""))
    h = float(t["h"] or 0)
    return {"id": t["id"], "name": nm, "rate": t["rate"], "days": max(1, int(round(h / 24.0))) if h > 24 else 0, "v": _clean("%s %s" % (t["v"] if t["v"] != "Other" else "", t["q"] or "")), "group": grp}


def _in_labmate(t, names):
    rx = KNOWN.get(t["id"], ("", ""))[1]
    return any(re.search(rx, n, re.I) for n in names) if rx else bool(t["lm"])


def adds(M):
    """(the new tests asked for, the others of our list Labmate has no entry for)"""
    names = [x["name"] or "" for x in M["m5"]["by_code"].values()]
    ask, more, w = [], [], wanted()
    for t in M["tests"]:
        if t["on"] and not t["old"] and not t["pan"] and t["rate"] and not t["id"].startswith("n:") and not _in_labmate(t, names) and not t["lm"]:
            (ask if t["id"] in w else more).append(_entry(t))
    return ask, sorted(more, key=lambda e: e["name"])


def read(c):
    import lab_master as LM                                                # noqa: PLC0415
    M = LM.master(c)
    a, more = adds(M)
    return {"rates": rates(M["m5"]), "add": a, "more": more, "asof": (M["m5"].get("meta") or {}).get("asof") or ""}


def _rs(v):
    return "Rs {:,}".format(int(round(v)))


def _n(n, one, many):
    return "%d %s" % (n, one if n == 1 else many)


def message(d):
    """English, for Labmate's support; a few lines are written out, a long list goes with the file."""
    nt, np_ = sum(1 for r in d["rates"] if r[4] == "test"), sum(1 for r in d["rates"] if r[4] == "package")
    what = " and ".join(x for x in (_n(nt, "test", "tests") if nt else "", _n(np_, "package", "packages") if np_ else "") if x)
    few = len(d["rates"]) <= FEW
    ls = []
    if d["rates"]:
        ls.append("Change the rate of %s%s. Find each one by its code and change only the rate%s" % (what, "" if few else ", listed in the attached Excel file", ":" if few else "."))
        if few:
            ls[-1] += "".join("\n- %s %s: %s, now %s" % (r[0], r[1], _rs(r[3]), _rs(r[2])) for r in d["rates"])
    for e in d["add"]:
        ls.append("Add a new test: %s, rate %s%s%s." % (e["name"], _rs(e["rate"]), ", in %s" % e["group"] if e["group"] else "", ", report in %d days" % e["days"] if e["days"] else ""))
    if not ls:
        return ""
    body = ls[0] if len(ls) == 1 else "\n".join("%d. %s" % (i + 1, x) for i, x in enumerate(ls))
    return ("Hello, this is NK Pathology, Bareilly. Please do this in our Labmate:\n%s\nPlease take a backup first. Old bills and reports must stay as they are. Please tell us when it is done%s." % (
        body, ", and the code of the new test" if len(d["add"]) == 1 else ", and the codes of the new tests" if d["add"] else ""))


def workbook(d):
    B, AM, BAM = LD.B, LD.AM, LD.BAM
    out = []
    if d["rates"]:
        sh = LD._Sheet("Rates to change", [6, 13, 52, 13, 13, 10])
        sh.add([(x, B) for x in ("No.", "Code", "Name in Labmate", "Rate now", "New rate", "Done")])
        for i, r in enumerate(d["rates"], 1):
            sh.add([(i, 0), (r[0], 0), (r[1], 0), (r[2], AM), (r[3], BAM), (None, 0)])
        out.append(sh)
    if d["add"]:
        sh = LD._Sheet("New tests to add", [6, 40, 11, 13, 26, 50, 12])
        sh.add([(x, B) for x in ("No.", "Test name", "Rate", "Report days", "Sample", "Group", "New code")])
        for i, e in enumerate(d["add"], 1):
            sh.add([(i, 0), (e["name"], B), (e["rate"], BAM), (e["days"] or "Same day", 0), (e["v"], 0), (e["group"], 0), (None, 0)])
        out.append(sh)
    if not out:
        sh = LD._Sheet("Nothing to change", [60])
        sh.add([("Labmate has every rate as it should be.", 0)])
        out.append(sh)
    return LD.xlsx_bytes(out)


CSS = (".lt{width:100%;border-collapse:collapse;font-size:14px}.lt th,.lt td{padding:8px 6px;border-bottom:1px solid #C5D2CD;text-align:left;vertical-align:top}.lt th{font-size:13px}.lt .r{text-align:right;white-space:nowrap}.lt small{display:block;color:#2C3A36;font-size:12px;font-weight:600}"
       ".msgt{width:100%;min-height:150px;border:1px solid #7C8F88;border-radius:9px;padding:10px;font:500 14px/1.45 inherit}.big{display:flex;gap:8px;flex-wrap:wrap}.big .kbt{flex:1 1 150px;display:flex;align-items:center;justify-content:center;text-decoration:none;min-height:50px}")
SCR = r"""
function cpy(el){var t=document.getElementById('mt');function ok(){var w=el.textContent;el.textContent='Copied';setTimeout(function(){el.textContent=w},2500)}
 if(navigator.clipboard&&window.isSecureContext){navigator.clipboard.writeText(t.value).then(ok,function(){t.select();document.execCommand('copy');ok()})}else{t.select();document.execCommand('copy');ok()}}
function ad(id,on,el){el.disabled=true;fetch('%DO%',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify({id:id,on:on})}).then(function(r){return r.json()}).then(function(j){if(j.ok){location.reload()}else{alert(j.error||'Not saved.');el.disabled=false}}).catch(function(){alert('Not saved: no connection.');el.disabled=false})}
""".replace("%DO%", DO)


def page(c, u):
    d, can = read(c), LT.may_set(u)
    msg, n = message(d), len(d["rates"]) + len(d["add"])
    few = len(d["rates"]) <= FEW
    btn = lambda i, on, w, cl: "<button type='button' class='kbt %s' onclick=\"%s\">%s</button>" % (cl, esc("ad(%s,%d,this)" % (json.dumps(i), on)), w)      # noqa: E731
    h = ""
    if n:
        h += ("<div class='cd'><div class='kl'>%s</div><textarea class='msgt' id='mt' readonly aria-label='The message'>%s</textarea><div class='big'><button type='button' class='kbt gn' onclick='cpy(this)'>Copy message</button>"
              "<a class='kbt' href='%s'>Download Excel</a></div></div>" % ("Copy the message and send it to Labmate's support%s." % ("" if few and not d["add"] else ", with the Excel file"), esc(msg), FILE))
    else:
        h += "<div class='cd'><b>Nothing to change.</b><div class='kl'>Labmate has every rate as it should be.</div></div>"
    if d["add"]:
        h += "<h2>New tests to add · %d</h2><div class='cd'><table class='lt'>%s</table></div>" % (len(d["add"]), "".join(
            "<tr><td><b>%s</b><small>%s</small></td><td class='r'><b>%s</b></td>%s</tr>" % (esc(e["name"]), esc(" · ".join(x for x in (e["v"], "report in %d days" % e["days"] if e["days"] else "") if x)), esc(J.inr(e["rate"])),
                                                                                          "<td class='r'>%s</td>" % btn(e["id"], 0, "Remove", "") if can else "") for e in d["add"]))
    if d["rates"]:
        h += "<h2>Rates to change · %d</h2><div class='cd'><table class='lt'><tr><th>Name in Labmate</th><th class='r'>Now</th><th class='r'>New</th></tr>%s</table></div>" % (len(d["rates"]), "".join(
            "<tr><td>%s<small>%s%s</small></td><td class='r'>%s</td><td class='r'><b>%s</b></td></tr>" % (esc(r[1]), esc(r[0]), " · package" if r[4] == "package" else "", esc(J.inr(r[2])), esc(J.inr(r[3]))) for r in d["rates"]))
    if can and d["more"]:
        h += "<details class='kf cd'><summary><span>Other tests of ours with no entry in Labmate · %d</span><i>Show</i></summary><div class='kl'>Tap Ask to put one on the list above.</div><table class='lt'>%s</table></details>" % (len(d["more"]), "".join(
            "<tr><td>%s</td><td class='r'>%s</td><td class='r'>%s</td></tr>" % (esc(e["name"]), esc(J.inr(e["rate"])), btn(e["id"], 1, "Ask", "")) for e in d["more"]))
    t = J.parse_t(d["asof"])
    h += "<div class='kl'>A line leaves this page by itself when Labmate shows the change.%s</div>" % (" Labmate's list was last read %s." % esc(LK.when(t)) if t else "")
    r = W.shell("For Labmate — NK Pathology", LS.header("For Labmate%s" % (" · %d" % n if n else ""), back="/finance/lab/tests" if can else "/finance/mine") + "<div class='bd'>%s</div>" % h, 200, "en")
    r.set_data(r.get_data(as_text=True).replace("</style>", LT.PCSS + CSS + "</style>", 1).replace("</script>", SCR + "</script>", 1))
    return r


def xlsx(c, u):
    day = dt.date.fromisoformat(J.today())
    return Response(workbook(read(c)), mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": "attachment; filename=NK_Labmate_changes_%s.xlsx" % day.strftime("%d-%b-%Y"), "Cache-Control": "no-store"})


def do():
    u = LS.user()
    j = request.get_json(silent=True) if request.is_json else None
    if not isinstance(j, dict):
        return jsonify(ok=False, error="JSON only"), 415
    if not LT.may_set(u):
        return jsonify(ok=False, error="This is not for this login."), 403
    c = J.con()
    try:
        d, i = read(c), str(j.get("id") or "")[:80]
        if i not in [e["id"] for e in d["add"] + d["more"]]:
            return jsonify(ok=False, error="That test is not on the list any more. Please open the page again."), 400
        w = [x for x in wanted() if x != i] + ([i] if j.get("on") else [])
        LT.keep(c, ADD, "|".join(w) or "-", u)
        return jsonify(ok=True)
    except ValueError as ex:
        return jsonify(ok=False, error=str(ex)), 400
    finally:
        c.close()


_logins = LT.logins


def logins(tool):
    return [] if tool == "labmate" and LS.setting("lab.tool.labmate.logins", None) is None else _logins(tool)


def attach(bp, fin_db_getter=None):
    """Called by lab_door.py, after lab_enquiry."""
    if LS._fin_db is None and fin_db_getter is not None:
        LS._fin_db = fin_db_getter
    if TOOL not in LT.TOOLS:
        LT.TOOLS = LT.TOOLS + (TOOL,)
        LT.logins = logins
        W.MODULES_VERSION += 1
    ok = lambda u: LT.may(u, "labmate")                                    # noqa: E731
    bp.add_url_rule(PAGE, "s1470_page", LT.frame(page, "For Labmate", ok))
    bp.add_url_rule(FILE, "s1470_file", LT.frame(xlsx, "For Labmate", ok))
    bp.add_url_rule(DO, "s1470_do", do, methods=["POST"])
    return bp

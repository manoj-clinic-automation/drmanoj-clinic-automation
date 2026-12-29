#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_bottles.py -- S1724_LAB_BOTTLE_TESTS (NK Pathology, session 818, 29-Dec-2026; his 20:49: "For the cost tests per bottle, give a system where they can add it").
/finance/lab/tools/bottles  the reagents that come in bottles, one box each: how many tests the whole box gives. The lab staff type it; no cost, price, vendor or bill
is on the page or in its answers. A new reagent on a later purchase bill stands here by itself (lab_test_costs.bills reads the Scan App's bills, never writes).
What they type is one lab_answer row (kind m_bottle, who, when). It changes no cost: the Costs page shows it to him with the cost it gives, and he presses Use and Save.
A staff tool like the others (lab_tools): given and taken on 'Who has what', its button comes on that login's home by itself. It starts with NK's two lab logins."""
import re

from flask import jsonify, request

import lab_journey as J
import lab_journey_web as W
import lab_look as LK
import lab_masters_page as P
import lab_staff as LS
import lab_test_costs as T
import lab_tools as LT

KIT = "S1724_LAB_BOTTLE_TESTS"
PAGE = LT.BASE + "/bottles"
START = ["ranjit", "sukhveer"]
TOOL = ("bottles", "बोतल के टेस्ट", PAGE, "The lab staff type how many tests a box of each bottled reagent gives. No cost or price is shown there; the Costs page shows you what they typed, to accept.")
esc = LK.esc
_logins, _links = LT.logins, LT.links


def logins(tool):
    return list(START) if tool == "bottles" and LS.setting("lab.tool.bottles.logins", None) is None else _logins(tool)


def links(u, here):
    """The row of tools on the Estimate and the rate list is for prices: this one is not among them."""
    h = re.sub(r"<a class='kbt' href='%s'>[^<]*</a>" % PAGE, "", _links(u, here))
    return h if "<a " in h else ""


def items(c):
    """[{key, test, item, n bottles, ml each, typed, who, day}] of the bottled reagents on the bills; nothing of money leaves this function. None = the bills could not be read."""
    import lab_master as M                                                 # noqa: PLC0415
    L = M.master(c)
    best, _rest, part = T.bills(L["ans"])
    if part is None:
        return None
    out = {}
    for i, b in best.items():
        box = T.box_of(b["item"]) if b.get("item") else None
        t = L["by"].get(i)
        if box and t:
            mine = b["unit"] in ("staff", "typed")
            out[b["key"]] = {"key": b["key"], "test": t["name"], "item": b["item"], "bot": box[0], "ml": box[1], "typed": T._n(b["n"]) if mine else "",
                             "who": b.get("by", "") if mine else "", "day": M._day(b["at"]) if mine else ""}
    return sorted(out.values(), key=lambda x: (bool(x["typed"]), x["test"].lower()))


CSS = (".bo{display:flex;flex-direction:column;gap:8px}.bo b{font-size:18px}.bo small{font-size:14px;font-weight:500;color:#2C3A36}.bo label{display:flex;align-items:center;gap:10px;font-size:16px;font-weight:600;flex-wrap:wrap}"
       ".bo input{width:104px;min-height:48px;border:1px solid #7C8F88;border-radius:9px;font-size:20px;font-weight:700;text-align:center;background:#fff}.bo .ok{color:#1B5E38;font-size:15px;font-weight:700}")
JS = r"""function botSave(b){var d=b.closest('.bo'),i=d.querySelector('input'),o=d.querySelector('.ok'),v=i.value.replace(/[^0-9]/g,'');if(!v){alert('पहले टेस्ट की गिनती लिखें');i.focus();return}
b.disabled=true;fetch(location.pathname,{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify({key:d.getAttribute('data-k'),n:v})}).then(function(r){return r.json()}).then(function(j){b.disabled=false;
if(j.ok){i.value=j.n;o.textContent=j.said}else{alert(j.error||'सेव नहीं हुआ')}}).catch(function(){b.disabled=false;alert('नेट नहीं है, फिर से कीजिए')})}"""


def said(who, day):
    return "सेव है ✓ %s, %s" % (who, day)


def card(x):
    ml = T._n(x["ml"])
    box = "डिब्बे में %d बोतल, हर बोतल %s ml" % (x["bot"], ml) if x["bot"] > 1 else "एक बोतल, %s ml" % ml
    ask = "पूरे डिब्बे से कितने टेस्ट?" if x["bot"] > 1 else "एक बोतल से कितने टेस्ट?"
    return ("<div class='cd bo' data-k='%s'><b>%s</b><small>%s<br>%s</small><label>%s <input inputmode='numeric' maxlength='5' autocomplete='off' value='%s'></label>"
            "<button type='button' class='kbt gn' onclick='botSave(this)'>सेव करें</button><span class='ok' role='status'>%s</span></div>") % (
                esc(x["key"]), esc(x["test"]), esc(x["item"]), box, ask, esc(x["typed"]), esc(said(x["who"], x["day"])) if x["typed"] else "")


def page(c, u):
    xs = items(c)
    if xs is None:
        body = "<div class='err'>सामान की लिस्ट अभी नहीं मिली। थोड़ी देर बाद खोलें।</div>"
    else:
        left, done = [x for x in xs if not x["typed"]], [x for x in xs if x["typed"]]
        body = ("<div class='cd' style='line-height:1.6'><b>हर रिएजेंट से असल में कितने टेस्ट निकलते हैं, वो लिखें।</b><br>पूरे डिब्बे की सारी बोतलें मिलाकर गिनें। कंट्रोल और दोबारा किए टेस्ट न जोड़ें। "
                "जो पक्का न हो, उसे खाली छोड़ दें। बाद में बदल भी सकते हैं।</div>")
        body += LK.sec("लिखना बाकी · %d" % len(left), "".join(card(x) for x in left)) if left else "<div class='msg'>सब लिख दिए गए ✓</div>"
        if done:
            body += LK.sec("लिखे हुए · %d" % len(done), "".join(card(x) for x in done))
    r = W.shell("बोतल के टेस्ट — NK Pathology", LS.header("बोतल के टेस्ट") + "<div class='bd'>%s</div>" % body)
    r.set_data(r.get_data(as_text=True).replace("</style>", CSS + "</style>", 1).replace("</script>", JS + "</script>", 1))
    r.headers["Cache-Control"] = "no-store"
    return r


def save():
    u = LS.user()
    bad = lambda t, code=400: (jsonify({"ok": False, "error": t}), code)                                   # noqa: E731
    if not LT.may(u, "bottles"):
        return bad("ये आपके लिए नहीं", 403)
    j = request.get_json(silent=True) if request.is_json else None
    if not isinstance(j, dict):
        return bad("JSON only", 415)
    import lab_master as M                                                 # noqa: PLC0415
    c = P.con_rw()
    try:
        c.execute("BEGIN IMMEDIATE")
        x = next((x for x in items(c) or [] if x["key"] == str(j.get("key") or "")), None)
        if x is None:
            return bad("ये रिएजेंट लिस्ट में नहीं मिला। पेज फिर से खोलें।")
        v = str(j.get("n") or "").strip()
        if not re.match(r"^[0-9]{1,5}$", v) or int(v) < 1:
            return bad("टेस्ट की गिनती अंकों में लिखें।")
        n = int(v)
        if n > x["bot"] * x["ml"] * 25:                                    # under 0.04 ml a test: a slip of the finger
            return bad("इतने टेस्ट %s ml से नहीं हो सकते। गिनती फिर देखें।" % T._n(x["bot"] * x["ml"]))
        if x["typed"] != str(n):
            M._put(c, "m_bottle", x["key"], "tests", str(n), x["typed"] or None, u, None, "bottles")
            c.commit()
            who, day = LS.who_name(u), M._day(P.stamp())
        else:
            who, day = x["who"], x["day"]
        return jsonify({"ok": True, "n": str(n), "said": said(who, day)})
    finally:
        c.close()


def attach(bp, fin_db_getter=None):
    """Called by lab_door.py, after lab_tools and every tool that wraps its logins."""
    if LS._fin_db is None and fin_db_getter is not None:
        LS._fin_db = fin_db_getter
    if TOOL not in LT.TOOLS:
        LT.TOOLS = LT.TOOLS + (TOOL,)
        LT.logins, LT.links = logins, links
        W.MODULES_VERSION += 1
    bp.add_url_rule(PAGE, "s1724_bottles", LT.frame(page, "बोतल के टेस्ट", lambda u: LT.may(u, "bottles")))
    bp.add_url_rule(PAGE, "s1724_save", save, methods=["POST"])
    assert J is not None
    return bp


if __name__ == "__main__":
    c_ = P.con_ro()
    xs_ = items(c_)
    c_.close()
    print("BOTTLES %s" % ("the bills could not be read" if xs_ is None else len(xs_)))
    for x_ in xs_ or []:
        print("  %-34s %-34s %d x %s ml  %s" % (x_["test"][:34], x_["item"][:34], x_["bot"], T._n(x_["ml"]), x_["typed"]))

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_s1760.py <folder of the live files> <to> -- anchored edits; each anchor exactly once, each FROM pin checked."""
import hashlib
import os
import sys

SRC, TO = sys.argv[1], sys.argv[2]
EDITS = {
    "lab_month.py": ("292d15f4", [
        ('KIT = "S1759_NK_BANK_UPI"', 'KIT = "S1760_NK_DTH_MONEY"'),
        ('stands beside it, and for a day the bank has not reported yet."""', 'stands beside it, and for a day the bank has not reported yet.\n'
         'S1760_NK_DTH_MONEY (31-Dec-2026): what DTH paid and its TDS as he gives them, by the month of the work (lab_dthmoney); a month\'s own figure of his goes before the closed statements."""'),
        ('import lab_discharge as LD                                                 # noqa: E402', 'import lab_discharge as LD                                                 # noqa: E402\nimport lab_dthmoney as DM                                                  # noqa: E402'),
        ('    d.update(dict.fromkeys(("total", "tds", "credited", "cash", "cases", "sugar", "other"), 0.0))\n    if not J.has(c, "dthpay_stmt"):\n        return d\n    for t, s, cr, su, ca, ot, end in c.execute(',
         '    d.update(dict.fromkeys(("total", "tds", "credited", "cash", "cases", "sugar", "other", "stmts"), 0.0))\n    for t, s, cr, su, ca, ot, end in () if not J.has(c, "dthpay_stmt") else c.execute('),
        ('            d[k] = round(d[k] + v, 2)\n    return d\n', '            d[k] = round(d[k] + v, 2)\n    his = DM.of(c, step(m, -1))                                             # S1760: his own figure, for the work of the month before\n    if his:\n'
         '        d.update(n=max(1, d["n"]), stmts=d["total"], total=round(his["paid"] + his["tds"], 2), tds=his["tds"], credited=his["paid"], his=1)\n    return d\n'),
        ('    if d["n"]:\n        h += two([("", "DTH\'s cash patients of %s"', '    if d.get("his"):\n        h += two([("", "Paid by DTH for the work of %s" % esc(name(p)), inr(d["total"])), ("", "less TDS, deposited in NK\'s name", "− " + inr(d["tds"])), ("to", "Came into the bank", inr(d["credited"]))])\n'
         '        h += "<div class=sm>As you gave it. Correct it on the <a href=\'%s/dashboard?m=%s#dthin\'>Dashboard</a>.%s</div>" % (BASE, m, " DTH\'s closed statements of this month come to ₹%s." % inr(d["stmts"]) if d["stmts"] else "")\n'
         '    elif d["n"]:\n        h += two([("", "DTH\'s cash patients of %s"'),
        ('    more, e0 = [">DTH paid ₹", ">TDS ₹"] if G else []', '    H = dict((k, {"total": v["paid"], "tds": v["tds"]}) for k, v in DM.every(c).items() if k in [x["m"] for x in Y])                        # S1760: his own figures\n    G = H or G\n    more, e0 = [">DTH received ₹" if H else ">DTH paid ₹", ">TDS ₹"] if G else []'),
        ('        NOT_YET, " DTH paid: by the day', '        NOT_YET, " DTH received and TDS: against the month of the work, paid the month after; not part of the net revenue." if H else " DTH paid: by the day'),
        ('    if "share" in j:\n        key, val = K_SHARE', '    if "dth" in j:                                                         # S1760\n        try:\n            c = J.con()\n            try:\n                no = DM.save(c, j, u, J.stamp(), J.today()[:7])\n            finally:\n                c.close()\n'
         '        except Exception:                                                  # noqa: BLE001\n            return jsonify(ok=False, error="Not saved. Please try again in a minute."), 503\n        return (jsonify(ok=False, error=no), 400) if no else jsonify(ok=True)\n    if "share" in j:\n        key, val = K_SHARE'),
    ]),
    "lab_dashboard.py": ("5fb88e21", [
        ('KIT = "S1759_NK_BANK_UPI"', 'KIT = "S1760_NK_DTH_MONEY"'),
        ('and it says so.\nReads only."""', 'and it says so.\nS1760_NK_DTH_MONEY (31-Dec-2026): his nine columns, month by month with running totals, and their Excel of the whole financial year (/dashboard/year.xlsx); lab_dthmoney makes both.\nReads only; what DTH paid is saved by lab_month.do."""'),
        ('import lab_journey as J\nimport lab_month as LM\n', 'from flask import Response\n\nimport lab_dthmoney as DM\nimport lab_journey as J\nimport lab_month as LM\n'),
        ('    t, none = [], [x for x in ms if not (soft("DTH\'s payment", LM.dth_paid, c, x) or {"n": 0})["n"]]\n', '    his = soft("DTH\'s payments", DM.every, c) or {}\n    t, none = [], [x for x in ms if x not in his and LM.step(x, 1) < J.today()[:7]]                     # S1760: due once the month after the work is over\n'),
        ('"DTH payments not entered: %s" % ", ".join(mon(x)[:3] for x in none), "<a href=\'/finance/lab/dthpay\'>Enter</a>"', '"DTH\'s payment not entered, for the work of: %s" % ", ".join(mon(x)[:3] for x in none), "<a href=\'#dthin\'>Enter</a>"'),
        ('    paid = ("", inr(P["credited"]), "into the bank, not part of the work done") if P and P["n"]', '    paid = ("", inr(P["credited"]), "for %s\'s work, TDS %s; not part of the work done" % (mon(LM.step(m, -1)), inr(P["tds"])) if P.get("his") else "into the bank, not part of the work done") if P and P["n"]'),
        ('    h += todo(c, fy, ms, Y, S) + year(', '    nine = soft("the nine columns", lambda: DM.section(LM, DM.rows(c, Y, S, J.today()), fy, m, J.today()))\n    h += nine or "<section id=nine><h2>Month by month, %s</h2><div class=bad>This table could not be made just now.</div></section>" % fy\n    h += todo(c, fy, ms, Y, S) + year('),
        ('def attach(bp):\n', 'def nine_x(c, u):\n    """The nine columns of the whole financial year, made from the live figures at that moment."""\n    fy = LM.fy_of(LM.month_arg())\n    ms = LM.months(fy)\n    want = [d for x in ms for d in LM.span(x)]\n    D, left = LM.days(c, want)\n    if left:\n        return LM.reading(AT, left, len(want), LM.month_arg())\n'
         '    R = DM.rows(c, [LM.whole(c, D, x) for x in ms], soft("the expenses", spending, ms), J.today())\n    return Response(DM.xlsx(LM, R, fy, J.stamp()), mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",\n'
         '                    headers={"Cache-Control": "no-store", "Content-Disposition": "attachment; filename=NK_Pathology_%s.xlsx" % fy})\n\n\ndef attach(bp):\n    bp.add_url_rule(LM.BASE + AT + "/year.xlsx", "s1760_nine_x", LM.frame(nine_x, True))\n'),
    ]),
}
for f, (pin, es) in EDITS.items():
    b = open(os.path.join(SRC, f), "rb").read()
    if hashlib.md5(b).hexdigest()[:8] != pin:
        sys.exit("STOP %s is not at %s" % (f, pin))
    s = b.decode("utf-8")
    for a, z in es:
        if s.count(a) != 1:
            sys.exit("STOP %s: anchor %d times: %s" % (f, s.count(a), a[:90]))
        s = s.replace(a, z)
    open(os.path.join(TO, f), "wb").write(s.encode("utf-8"))
    print(f, hashlib.md5(s.encode("utf-8")).hexdigest())

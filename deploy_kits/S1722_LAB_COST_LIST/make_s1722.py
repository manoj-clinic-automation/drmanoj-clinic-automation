#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_s1722.py <folder of the live files> <out folder> -- the two changed files of S1722_LAB_COST_LIST, by anchored edits (each anchor exactly once)."""
import hashlib
import os
import sys

SRC, OUT = sys.argv[1], sys.argv[2]
FROM = {"lab_volumes.py": "17f0e289", "lab_costs.py": "ad2177dd"}


def build(name, edits):
    b = open(os.path.join(SRC, name), "rb").read()
    if hashlib.md5(b).hexdigest()[:8] != FROM[name]:
        sys.exit("STOP: %s is not at %s" % (name, FROM[name]))
    t = b.decode("utf-8")
    for old, new in edits:
        if t.count(old) != 1:
            sys.exit("STOP: %s: an anchor occurs %d times: %r" % (name, t.count(old), old[:90]))
        t = t.replace(old, new)
    compile(t, name, "exec")
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, name), "wb") as f:
        f.write(t.encode("utf-8"))
    print(hashlib.md5(t.encode("utf-8")).hexdigest(), name)


# a cost typed later fills the closed months that had none; a cost a closed month was frozen with stays
build("lab_volumes.py", [
    ('KIT = "S1721_LAB_VOLUMES_REVIEW"                                           # S1714_LAB_TEST_VOLUMES, S1716, then S1721',
     'KIT = "S1721_LAB_VOLUMES_REVIEW"                                           # S1714_LAB_TEST_VOLUMES, S1716, then S1721; S1722: cost() alone'),
    ("    return v[k] if v else (t[\"now\"] if k == 0 else t[\"em\"])\n",
     "    return v[k] if v and v[k] is not None else (t[\"now\"] if k == 0 else t[\"em\"])      # S1722: a closed month without a cost takes the one typed since\n"),
    ("var v=(S.cost[m]||{})[t.id];return v?v[md==='now'?0:1]:(md==='now'?t.now:t.em)}",
     "var v=(S.cost[m]||{})[t.id],k=md==='now'?0:1;return v&&v[k]!=null?v[k]:(k?t.em:t.now)}"),
])
build("lab_costs.py", [
    ("  /finance/lab/tests/costs      every package in use:", "  /finance/lab/tests/costs      every test one by one (lab_test_costs.py, S1722); with ?v=packs every package in use:"),
    ("def costs_page():\n    c, bad = _open()\n", '''def costs_page():
    if request.method == "POST" or not (request.args.get("m") or request.args.get("v") == "packs"):       # S1722: each test first
        try:
            import lab_test_costs as T                                     # noqa: PLC0415
        except Exception:                                                  # noqa: BLE001 -- without that file the packages stand as they did
            T = None
        if T is not None:
            return T.api() if request.method == "POST" else T.page(sys.modules[__name__])
        if request.method == "POST":
            return P._bad("Not saved.", 503)
    c, bad = _open()
'''),
    ('    h = ("<div class=\'hero\'><div class=\'seg\' role=\'group\' aria-label=\'Biochemistry machine\'',
     '''    h = ("<div class='seg'><button type='button' onclick=\\"location.href='%s'\\">Each test</button><button type='button' class='on'>Packages</button></div>" % COSTS +
         "<div class='hero'><div class='seg' role='group' aria-label='Biochemistry machine\''''),
    ('(("now", "Now, semi-automatic"), ("em", "Later, with the EM200"))) +\n        "</div><p>Fixed', '(("now", "Semi-automatic (in use)"), ("em", "EM200 (proposed)"))) +\n        "</div><p>Fixed'),
    ('    return _page("Monthly expenses: what each patient carries", COSTS, "Back to costs"', '    return _page("Monthly expenses: what each patient carries", COSTS + "?v=packs", "Back to costs"'),
    ('    bp.add_url_rule(COSTS, "s1445_costs", costs_page)\n', '    bp.add_url_rule(COSTS, "s1445_costs", costs_page, methods=["GET", "POST"])\n'),
])

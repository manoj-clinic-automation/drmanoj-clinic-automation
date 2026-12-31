#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_s1773.py <folder with the live lab_dthpay.py and lab_dthpdf.py> <to> -- anchored edits, each anchor once; anything else stops it. lab_dthsum.py is new and is not made here."""
import hashlib
import os
import sys

SRC, TO = sys.argv[1:3]
PINS = {"lab_dthpay.py": "381b72771157aeb66737f4c06dbde0b4", "lab_dthpdf.py": "ea3f98f0f7889a12a211ba7e22505d75"}


def patch(name, edits):
    b = open(os.path.join(SRC, name), "rb").read()
    assert hashlib.md5(b).hexdigest() == PINS[name], "%s is not at its pin" % name
    t = b.decode("utf-8")
    for a, z in edits:
        assert t.count(a) == 1, (name, t.count(a), a[:80])
        t = t.replace(a, z)
    open(os.path.join(TO, name), "wb").write(t.encode("utf-8"))


patch("lab_dthpay.py", [
    ('KIT = "S1762_NK_DTH_PDFS"\n', 'KIT = "S1773_NK_DTH_ONEVIEW"\n'),
    ('BASE = "/finance/lab/dthpay"\nTOOL', 'HELD = HELDW = None                                                         # S1773: lab_dthsum, the cases a statement in hand has paid, not confirmed yet\nBASE = "/finance/lab/dthpay"\nTOOL'),
    ('def progress(c):\n', '''def on_paper(c):
    """S1773: the cases which a statement in hand has paid and which wait for the confirm. Never the reason a page does not open."""
    if not HELD:
        return {}
    try:
        return HELD(c)
    except Exception as ex:                                                # noqa: BLE001
        print("lab_dthpay: the matched cases are not known: %s" % type(ex).__name__, file=sys.stderr)
        return {}


def to_check(c, H):
    """How many cases nobody has looked for yet and no statement in hand has."""
    st = said(c)
    return sum(1 for x in cases(c) if not x["xl"] and x["key"] not in st and x["key"] not in H)


def progress(c):
'''),
    # the statements page: the summary on top says it; here only the way to the list
    ('    n_all, n_done = progress(c)\n    h = TOP(c, u, T) if TOP else ""\n', '    h = TOP(c, u, T) if TOP else ""\n'),
    ('''    h += "<section><h2>%s</h2><div class=pb role=img aria-label='%d / %d'><div style='width:%d%%'></div></div><div class=f><span>%s</span><a class='b g' href='%s/old'>%s</a></div></section>" % (
        T("पुराने केस, एक बार", "Old cases, once"), n_done, n_all, round(100 * n_done / n_all) if n_all else 100, T("%d में से %d देखे गए, %d बाकी", "Of %d, %d checked, %d to go") % (n_all, n_done, n_all - n_done), BASE, T("खोलें", "Open"))
''', '''    h += "<section id=oldc><h2>%s</h2><div class=f><span>%s</span><a class=b href='%s/old'>%s</a></div></section>" % (
        T("पुराने केस", "Old cases"), T("%d केस किसी statement में नहीं मिले। रजिस्टर हाथ में हो तो देखें।", "%d cases are on no statement in hand. Look them up only when the register is in hand.") % to_check(c, on_paper(c)), BASE, T("खोलें", "Open"))
'''),
    ('''        if not xs and t in ("बंद हो चुके", "Closed"):
''', '''        if not xs:                                                         # S1773: nothing to say of an empty list
'''),
    # the old cases: those a statement has are not asked for
    ('    n_all, n_done = progress(c)\n    ipd, alt, fy', '    H = on_paper(c)\n    ipd, alt, fy'),
    ('(show == "all" or (x["st"] or {}).get("state", "left") == show)]\n', '(show == "all" or ((x["st"] or {}).get("state") or ("held" if x["key"] in H else "left")) == show)]\n'),
    ('''    h = "<section><h2>%s</h2><div class=pb role=img aria-label='%d / %d'><div style='width:%d%%'></div></div><div class=sm>%s</div>" % (
        T("पुराने केस, एक बार · %d में से %d हो गए", "Old cases, once · %d, %d checked") % (n_all, n_done), n_done, n_all, round(100 * n_done / n_all) if n_all else 100,
''', '''    n_h = sum(1 for x in allx if x["key"] in H and x["key"] not in st)
    h = "<section><h2>%s</h2>%s<div class=sm>%s</div>" % (
        T("पुराने केस · %d देखने बाकी", "Old cases · %d to check") % to_check(c, H), "<div class=f><span>%s</span><a class=b href='%s/old?show=held'>%s</a></div>" % (
            T("%d और केस statement में मिल चुके हैं। उन्हें यहाँ नहीं देखना है।", "%d more are on a statement already. They need no check here.") % n_h, BASE, T("वो देखें", "See them")) if n_h else "",
'''),
    ('sel("show", show, [("left", T("देखना बाकी", "To check")), ', 'sel("show", show, [("left", T("देखना बाकी", "To check")), ("held", T("Statement में मिले, पक्का करना बाकी", "On a statement, to confirm")), '),
    ('        rows += "<tr class=cd><td data-l=\'IPD\'><b>%s</b></td><td data-l=\'%s\'>%s</td><td class=wd><b>%s</b></td>', '        if not s and x["key"] in H:\n            act_ = "<div>%s</div>" % HELDW(H[x["key"]], T)\n        rows += "<tr class=cd><td data-l=\'IPD\'><b>%s</b></td><td data-l=\'%s\'>%s</td><td class=wd><b>%s</b></td>'),
])
patch("lab_dthpdf.py", [
    ('    P.TOP = top\n    X.attach(bp)\n', '    P.TOP = top\n    X.attach(bp)\n    import lab_dthsum as S                                                 # noqa: PLC0415 -- S1773: where every unpaid case stands, above the PDFs\n    S.attach(bp)\n'),
])
print("made")

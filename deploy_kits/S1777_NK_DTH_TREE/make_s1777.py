#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_s1777.py <folder with the live files> <to> -- anchored edits, each anchor once; anything else stops it. lab_dthtree.py is new and is not made here."""
import hashlib
import os
import sys

SRC, TO = sys.argv[1:3]
PINS = {"lab_dthpay.py": "d12d6428", "lab_dthsum.py": "91dcfd79", "lab_discharge.py": "b5f8acd0"}


def patch(name, edits):
    b = open(os.path.join(SRC, name), "rb").read()
    assert hashlib.md5(b).hexdigest()[:8] == PINS[name], "%s is not at its pin" % name
    t = b.decode("utf-8")
    for a, z in edits:
        assert t.count(a) == 1, (name, t.count(a), a[:90])
        t = t.replace(a, z)
    open(os.path.join(TO, name), "wb").write(t.encode("utf-8"))


patch("lab_dthpay.py", [
    ('KIT = "S1775_NK_DTH_AUTO"\n', '''KIT = "S1777_NK_DTH_TREE"
OFF = {"cash": ("मरीज़ ने cash दिया", "Patient paid cash"), "other": ("Ayushman / TPA नहीं था", "Not Ayushman or TPA"), "same": ("दूसरे केस का हिस्सा", "Part of another stay")}       # S1777: settled, DTH owes nothing for it
TREE = 0                                                                   # S1777: lab_dthtree, every unpaid case by year and month, on the statements page
'''),
    ('''month=r["month"], paid=round(e["paid"] + (r["paid"] or 0), 2), n=e["n"] + 1, line=r["id"], stmt=r["stmt"])
    return out
''', '''month=r["month"], paid=round(e["paid"] + (r["paid"] or 0), 2), n=e["n"] + 1, line=r["id"], stmt=r["stmt"])
        elif r["state"] in OFF and e["state"] != "paid":                   # S1777
            e.update(state=r["state"], line=r["id"])
    return out


def settled(c):
    """S1777: {case: why} of the cases DTH owes nothing for, though it never paid them."""
    return dict((k, OFF[e["state"]][1]) for k, e in said(c).items() if e["state"] in OFF)
'''),
    ('''    """The cases still owed: not paid in the Excel, nor here."""
    p = paid(c)
    return [x for x in cases(c) if not x["xl"] and x["key"] not in p]
''', '''    """The cases still owed: not paid in the Excel, nor here, nor settled otherwise."""
    p = set(k for k, e in said(c).items() if e["state"] == "paid" or e["state"] in OFF)
    return [x for x in cases(c) if not x["xl"] and x["key"] not in p]
'''),
    ('''owed = lambda x: not x["xl"] and (x["st"] or {}).get("state") != "paid" ''', '''owed = lambda x: not x["xl"] and (x["st"] or {}).get("state") != "paid" and (x["st"] or {}).get("state") not in OFF '''),
    ('''        if v not in ("paid", "unpaid", ""):
''', '''        if v not in ("paid", "unpaid", "") and v not in OFF:
'''),
    ('''        amt = money(j.get("paid")) if v == "paid" else None
        drop_lines(c, u, mine, "changed")
        if v:
            put_line(c, u, x, v, m if v == "paid" else "", amt)
''', '''        amt = money(j.get("paid")) if v == "paid" else None
        nt = " ".join(str(j.get("note") or "").split())[:200]              # S1777
        if v == "same" and not nt:
            raise No("किस केस का हिस्सा है? नोट में उसका IPD लिखें।", "Part of which stay? Please write its IPD in the note.")
        drop_lines(c, u, mine, "changed")
        if v:
            put_line(c, u, x, v, m if v == "paid" else "", amt, None, nt[:1].upper() + nt[1:])
'''),
    ('''    return T("अभी बाकी", "Not paid yet") if not s else T(''', '''    if s and s["state"] in OFF:
        return T(*OFF[s["state"]])
    return T("अभी बाकी", "Not paid yet") if not s else T('''),
    ('''    h += "<section id=oldc><h2>%s</h2>''', '''    h += "" if TREE else "<section id=oldc><h2>%s</h2>'''),
    ('''        if not s and x["key"] in H:
''', '''        if s.get("state") in OFF:                                          # S1777
            act_ = "<span class=ok>%s</span>%s" % (standing(x, en), " <button class=b onclick=\\"mk(%d,%s,'')\\">%s</button>" % (i, js(x["key"]), T("निशान हटाएँ", "Take the mark off")) if can else "")
        if not s and x["key"] in H:
'''),
])

patch("lab_dthsum.py", [
    ('KIT = "S1775_NK_DTH_AUTO"\n', 'KIT = "S1777_NK_DTH_TREE"\n'),
    ("import lab_dthread as X                                                    # noqa: E402\n", "import lab_dthread as X                                                    # noqa: E402\nimport lab_dthtree as TR                                                   # noqa: E402\n"),
    ('''    last = (c.execute("SELECT MAX(month) FROM dthpay_in WHERE gone_at IS NULL").fetchone() or [None])[0] or J.today()[:7]
''', ""),
    ('''    was = lambda a, z: [x for x in true if a <= month_of(x) < z]            # noqa: E731
''', ""),
    ('''    pre = lambda m: "%s" % P.mn("%04d-%02d" % ((int(m[:4]), int(m[5:]) - 1) if m[5:] != "01" else (int(m[:4]) - 1, 12)))                  # noqa: E731
    nxt = after(last)
    parts = [(T("%s से पहले के discharge", "Discharged before %s") % P.mn(FROM), was("", FROM)), (T("%s से %s", "Discharged %s to %s") % (P.mn(FROM), pre(YEAR)), was(FROM, YEAR)),
             (T("%s से %s", "Discharged %s to %s") % (P.mn(YEAR), P.mn(last)), was(YEAR, nxt)), (T("%s से आगे: DTH का statement अभी आना है", "From %s: DTH's statement is still to come") % P.mn(nxt), was(nxt, "9999"))]
''', ""),
    ('''ask_, 1) if ask_ else "") + row(T("सच में बाकी", "Truly left"), true, 1)
    h += "".join(row(w, q, 0, " class=i") for w, q in parts if q) + "</tbody></table>"
''', '''ask_, 1) if ask_ else "") + "<tr><td><b>%s</b></td><td class=r><b id=tln>%d</b></td><td class=r><b id=tlv>%s</b></td></tr></tbody></table>" % (T("सच में बाकी", "Truly left"), len(true), rs(true))      # S1777: by year and month below
'''),
    ('''    return h + "</section>" + asked(c, u, T) + (SCRIPT if can else "")
''', '''    return h + "</section>" + asked(c, u, T) + unpaid(c, u, T, H) + (SCRIPT if can else "")
'''),
    ('''def top(old):
''', '''def unpaid(c, u, T, H):
    try:
        return TR.section(c, u, T, H)
    except Exception as ex:                                                # noqa: BLE001 -- never the reason the rest is not shown
        print("lab_dthsum: the unpaid cases by year are left out: %s" % type(ex).__name__, file=sys.stderr)
        return "<section id=unpaid class=bad>%s</section>" % T("Unpaid केस की सूची अभी नहीं दिख रही।", "The unpaid cases cannot be listed now. They are under Old cases.")


def top(old):
'''),
    ('''    P.TOP, P.HELD, P.HELDW = top(P.TOP), held, word
    A.attach(bp)
''', '''    P.TOP, P.HELD, P.HELDW, P.TREE = top(P.TOP), held, word, 1
    A.attach(bp)
    TR.attach(bp)
'''),
])

patch("lab_discharge.py", [
    ('''            paid = here["x%d" % aid] + "-01"
''', '''            paid = here["x%d" % aid]
            paid += "-01" if re.match(r"20\\d\\d-\\d\\d$", paid) else ""         # S1777: a month, or why DTH owes nothing for it
'''),
    ('''        return P.paid(c)
''', '''        return dict(P.settled(c), **P.paid(c))                             # S1777: settled otherwise is not pending either
'''),
])
print("made")

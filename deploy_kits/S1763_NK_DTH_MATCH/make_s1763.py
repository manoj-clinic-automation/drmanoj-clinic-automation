#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_s1763.py <folder of the live files> <to> -- anchored edits; each anchor exactly once, the FROM pin checked."""
import hashlib
import os
import sys

SRC, TO = sys.argv[1], sys.argv[2]
EDITS = {
    "lab_dthpdf.py": ("3e0d8cea", [
        ('KIT = "S1762_NK_DTH_PDFS"', 'KIT = "S1763_NK_DTH_MATCH"'),
        ('WHO: as the page itself', 'S1763: each PDF is read and matched by lab_dthread.py; this list says where each stands and leads to the one button.\nWHO: as the page itself'),
        ('import lab_dthpay as P                                                     # noqa: E402\n', 'import lab_dthpay as P                                                     # noqa: E402\nimport lab_dthread as X                                                    # noqa: E402\n'),
        ('        c.commit()\n        return jsonify(ok=True)\n    finally:\n        c.close()\n\n\ndef do():', '        c.commit()\n        new = c.execute("SELECT id FROM dthpay_in WHERE sha=? AND gone_at IS NULL AND COALESCE(locked,0)=0", (sha,)).fetchone()\n        if new:\n            X.start(c, new[0])                                             # S1763: read behind the page\n'
         '        return jsonify(ok=True)\n    finally:\n        c.close()\n\n\ndef do():'),
        ('    if not can and not rows:\n        return ""\n', '    X.ensure(c)\n    past = c.execute("SELECT id, scheme, month FROM dthpay_in WHERE gone_at IS NULL AND stmt IS NOT NULL ORDER BY month DESC, scheme LIMIT 40").fetchall()\n    if not can and not rows and not past:\n        return ""\n    xs = X.pool(c) if rows else []\n'),
        ('    for i, nm, size, pages, n, locked, k, m in rows:\n', '    for i, nm, size, pages, n, locked, k, m in rows:\n        now = "" if locked else X.one_line(c, X.load(c, i), T, xs)\n'),
        ("%s</div>%s%s</div>\" % (say, P.BASE, i,", "%s</div>%s%s%s</div>\" % (say, P.BASE, i,"),
        ('" · ".join(bits), more, form)', '" · ".join(bits), more, now, form)'),
        ('"The files are kept on the clinic\'s own server. No case is marked paid yet.")\n', '"The files are kept on the clinic\'s own server. No case is marked paid before you confirm.")\n'
         '    if past:\n        h += "<details><summary style=\'cursor:pointer;min-height:36px\'>%s</summary><div class=f>%s</div></details>" % (T("पक्के हो चुके: %d", "Confirmed: %d") % len(past), "".join("<a class=b href=\'%s/in/see?id=%d\'>%s · %s</a>" % (P.BASE, i, KINDS.get(k, "—"), P.mn(m)) for i, k, m in past))\n'),
        ('अभी कोई केस paid नहीं हुआ है।', 'पक्का करने से पहले कोई केस paid नहीं होता।'),
        ('    return h + "</section>" + w + JS\n', '    return h + "</section>" + w + JS + X.JS\n'),
        ('    P.TOP = top\n', '    P.TOP = top\n    X.attach(bp)\n'),
    ]),
}
for f, (pin, es) in EDITS.items():
    b = open(os.path.join(SRC, f), "rb").read()
    assert hashlib.md5(b).hexdigest()[:8] == pin, "%s is not at %s" % (f, pin)
    s = b.decode("utf-8")
    for a, z in es:
        assert s.count(a) == 1, "%s: %d times: %s" % (f, s.count(a), a[:70])
        s = s.replace(a, z)
    open(os.path.join(TO, f), "wb").write(s.encode("utf-8"))
    print(f, pin, "->", hashlib.md5(s.encode("utf-8")).hexdigest()[:8])

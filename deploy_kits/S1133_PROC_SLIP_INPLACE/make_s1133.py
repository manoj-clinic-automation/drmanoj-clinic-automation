#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_s1133.py -- S1133_PROC_SLIP_INPLACE: exact, counted edits on procroom.py's FROM bytes -> the TO file.

    python3 -B make_s1133.py <from dir (the live assetapp)> <to dir>

FROM pin: procroom.py 3344e279 (S913; drift 1 since S831's whole build). His Procedure room page only. Eight edits:
E1 his CSS: the waiting slip's box; E2 Start here step 2: "fill it here" beside each waiting slip; E3 a month with a waiting slip opens;
E4 "What was bought": the counted lines in a rates form (a box per line) and each waiting slip open in place (tpl_s1133.txt, beside this
file); E5 page_model hands each waiting slip its lines (_s1133_panels); E6 init() mounts the two doors; E7 the CLI's data step
--s1133-data; E8 the block (block_s1133.py, beside this file) inserted ONCE before the mount.
"""
import hashlib
import os
import sys

FROM, TO = sys.argv[1], sys.argv[2]
PINS = {"procroom.py": "3344e279"}
HERE = os.path.dirname(os.path.abspath(__file__))


def load(n):
    raw = open(os.path.join(FROM, n), "rb").read()
    if hashlib.md5(raw).hexdigest()[:8] != PINS[n]:
        sys.exit("STOP: %s is %s, not its FROM pin %s" % (n, hashlib.md5(raw).hexdigest()[:8], PINS[n]))
    return raw.decode("utf-8")


def edit(s, old, new, name):
    c = s.count(old)
    if c != 1:
        sys.exit("STOP: %s: %r found %d times" % (name, old[:70], c))
    return s.replace(old, new)


pr = load("procroom.py")
block = open(os.path.join(HERE, "block_s1133.py"), encoding="utf-8").read()
tpl = open(os.path.join(HERE, "tpl_s1133.txt"), encoding="utf-8").read()
if block.count("S1133_PROC_SLIP_INPLACE") != 1 or not block.endswith("\n\n\n"):
    sys.exit("STOP: block_s1133.py is not the kit's block")
if not tpl.endswith("{% endif %}\n") or tpl.count("s1133_paper") != 1:
    sys.exit("STOP: tpl_s1133.txt is not the kit's template")
pr = edit(pr, "#s831 input.rt{max-width:90px;min-width:72px}#s831 .s634v{opacity:.55}#s831 .okw{color:#0e5a45}\n",
          "#s831 input.rt{max-width:90px;min-width:72px}#s831 .s634v{opacity:.55}#s831 .okw{color:#0e5a45}\n"
          "#s831 details.s1133w{border-color:#f1d6a8;background:#fffaf2;margin-top:10px}#s831 details.s1133w>summary{font-size:15px}\n", "E1")
pr = edit(pr, " — on the desk, lines not saved</li>{% endfor %}",
          ' — on the desk, lines not saved · <a href="#w{{p.id}}">fill it here</a></li>{% endfor %}', "E2")
pr = edit(pr, "data-ym=\"{{x.ym}}\"{{' open' if x.ym == m.ym}}>",
          "data-ym=\"{{x.ym}}\"{{' open' if (x.ym == m.ym or x.waiting)}}>", "E3")
a = "{% if x.lines or x.waiting %}<table><tr><th>Dealer challan</th>"
z = '{% else %}<p class=muted style="margin:0">Nothing bought for the procedure room in {{x.label}}.</p>{% endif %}\n'
if pr.count(a) != 1 or pr.count(z) != 1 or pr.index(a) > pr.index(z) or pr.index(z) - pr.index(a) > 2000:
    sys.exit("STOP: E4: the bought table's anchors")
i, j = pr.index(a), pr.index(z) + len(z)
old4 = pr[i:j]
if old4.count("{% for l in x.lines %}") != 1 or old4.count("{% for p in x.waiting %}") != 1 or old4.count("\n") != 4:
    sys.exit("STOP: E4: the bought table is not the one read")
pr = pr[:i] + tpl + pr[j:]
pr = edit(pr, "    wp = waiting_papers(db)\n", "    wp = _s1133_panels(db, waiting_papers(db))          # S1133: each waiting slip with its lines, to fill in place\n", "E5")
pr = edit(pr, "    MOUNTED = True\n    return VERSION\n", "    _s1133_mount(app, ar)                                                                          # S1133\n"
          "    MOUNTED = True\n    return VERSION\n", "E6")
pr = edit(pr, '    elif len(sys.argv) >= 3 and sys.argv[1] == "--floor":                   # S635\n        sys.exit(floor_step(sys.argv[2]))\n',
          '    elif len(sys.argv) >= 3 and sys.argv[1] == "--floor":                   # S635\n        sys.exit(floor_step(sys.argv[2]))\n'
          '    elif len(sys.argv) >= 3 and sys.argv[1] == "--s1133-data":              # S1133: Stockinette in 10 m rolls; the Gloster spellings\n'
          '        sys.exit(s1133_rolls(sys.argv[2]))\n', "E7")
mnt = "# ---------------------------------------------------------------------------------------------- the mount\ndef init(ar):\n"
pr = edit(pr, mnt, block + mnt, "E8")
os.makedirs(TO, exist_ok=True)
open(os.path.join(TO, "procroom.py"), "wb").write(pr.encode("utf-8"))
print("procroom.py %s -> %s" % (PINS["procroom.py"], hashlib.md5(pr.encode("utf-8")).hexdigest()[:8]))

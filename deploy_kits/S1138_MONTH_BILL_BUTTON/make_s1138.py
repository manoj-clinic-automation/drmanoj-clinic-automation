#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_s1138.py -- S1138_MONTH_BILL_BUTTON: exact, counted edits on procroom.py's FROM bytes -> the TO file.

    python3 -B make_s1138.py <from dir (the live assetapp)> <to dir>

FROM pin: procroom.py fe021a8a (S1137). His month end only. Three edits:
E1 MONTH_TPL: the "Check and save this month's bill" buttons under the photo count; E2 S1137_TPL: the totals line follows his Save;
E3 the block (block_s1138.py, beside this file) inserted ONCE before the mount.
"""
import hashlib
import os
import sys

FROM, TO = sys.argv[1], sys.argv[2]
PINS = {"procroom.py": "fe021a8a"}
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
block = open(os.path.join(HERE, "block_s1138.py"), encoding="utf-8").read()
if block.count("S1138_MONTH_BILL_BUTTON") != 1 or not block.endswith("\n\n\n"):
    sys.exit("STOP: block_s1138.py is not the kit's block")
cnt = ("<div class=muted id=s635count>{{v.n}} photo{{'' if v.n == 1 else 's'}} added · kept as this month's bill{% if v.reading %} · "
       "reading — this page refreshes by itself{% endif %}</div>\n")
pr = edit(pr, cnt, cnt +
          "{% if v.tocheck %}<div id=s1138check style=\"display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin:8px 0\">{% for t in v.tocheck %}"
          "{% if t.saved %}<span data-s1138saved=\"{{t.id}}\"><a href=\"{{url_for('s635_month', ym=v.ym, photo=t.id)}}#s635edit\">Open the month bill"
          "{% if v.tocheck|length > 1 %} ({{t.name}}){% endif %}</a> <span class=okw>saved ✓</span></span>"
          "{% else %}<a class=btn href=\"{{url_for('s635_month', ym=v.ym, photo=t.id)}}#s635edit\" data-s1138=\"{{t.id}}\">Check and save this month's bill"
          "{% if v.tocheck|length > 1 %} ({{t.name}}){% endif %}</a>{% endif %}{% endfor %}</div>{% endif %}\n", "E1")
pr = edit(pr, "<span class=muted id=s1137tot>{% if es.photo_total is not none %}Photo total {{rs(es.photo_total)}} · {% endif %}slips total "
              "{{rs(es.lines_total)}}{% if es.photo_total is not none %}{{' ✓' if (es.photo_total - es.lines_total)|abs < 0.5 else ' — they differ'}}"
              "{% endif %}</span>",
          "<span class=muted id=s1137tot>{% if es.saved %}Saved total {{rs(es.lines_total)}} ✓{% else %}{% if es.photo_total is not none %}Read from "
          "the photo {{rs(es.photo_total)}} · {% endif %}slips total {{rs(es.lines_total)}}{% if es.photo_total is not none %}{{' ✓' if "
          "(es.photo_total - es.lines_total)|abs < 0.5 else ' — check the lines'}}{% endif %}{% endif %}</span>", "E2")
mnt = "# ---------------------------------------------------------------------------------------------- the mount\ndef init(ar):\n"
pr = edit(pr, mnt, block + mnt, "E3")
os.makedirs(TO, exist_ok=True)
open(os.path.join(TO, "procroom.py"), "wb").write(pr.encode("utf-8"))
print("procroom.py %s -> %s" % (PINS["procroom.py"], hashlib.md5(pr.encode("utf-8")).hexdigest()[:8]))

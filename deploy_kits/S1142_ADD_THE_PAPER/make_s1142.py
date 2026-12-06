#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_s1142.py -- S1142_ADD_THE_PAPER: exact, counted edits on the FROM bytes -> the TO files.

    python3 -B make_s1142.py <from dir (the live assetapp)> <to dir>

renewals_one.py 0fd49a34 (S1141 TO, read WHOLE at S639):
  N1 init() mounts the S1142 doors (one line after the S1140 mount);  N2 the block (block_s1142_renewals.py) inserted ONCE before the CLI.
rm.py fabfa286 (S1131 TO):
  R1 the vehicle page's paper row: its last cell asks renewals_one for Add the paper + Done ✓ (or Add it here); the old cell is the
     fallback, drawn as before when renewals_one is absent or errs; the folded row under it; once under the table the style + pick list.
  R2 the note under the table.
"""
import hashlib, os, sys

FROM, TO = sys.argv[1], sys.argv[2]
HERE = os.path.dirname(os.path.abspath(__file__))
PINS = {"renewals_one.py": "0fd49a34c78bad7fd38f84d0c5724dfd", "rm.py": "fabfa2864984412c7f2d96d4d9c75d95"}
blk = open(os.path.join(HERE, "block_s1142_renewals.py"), encoding="utf-8").read()
if blk.count("S1142_ADD_THE_PAPER") != 1:
    sys.exit("STOP: block_s1142_renewals.py is not the kit's block")
OLD_CELL = ("<td>{% if p.row %}<a href=\"{{url_for('renewals', all=1)}}#s1130x{{p.row.id}}\" style=\"font-weight:600\">Done ✓</a>"
            "{% else %}<a href=\"{{url_for('renewals')}}\">Renewals ›</a>{% endif %}</td></tr>{% endfor %}</table>\n")
NEW_CELL = ("<td>{% set c1142 = s1142_vcell(p, v) if s1142_vcell is defined else '' %}{% if c1142 %}{{ c1142 }}{% else %}"
            "{% if p.row %}<a href=\"{{url_for('renewals', all=1)}}#s1130x{{p.row.id}}\" style=\"font-weight:600\">Done ✓</a>"
            "{% else %}<a href=\"{{url_for('renewals')}}\">Renewals ›</a>{% endif %}{% endif %}</td></tr>"
            "{% if s1142_vrow is defined %}{{ s1142_vrow(p, v) }}{% endif %}{% endfor %}</table>"
            "{% if s1142_vfoot is defined %}{{ s1142_vfoot() }}{% endif %}\n")
OLD_NOTE = "<div class=sub style=\"margin-top:6px\">The dates are the Renewals list's own rows. “Done ✓” opens that row on the Renewals list; a paper kept with it opens here.</div></div>\n"
NEW_NOTE = ("<div class=sub style=\"margin-top:6px\">The dates are the Renewals list's own rows. “Add the paper” keeps the paper you hold with its row "
            "and leaves it open. “Done ✓” opens that row on the Renewals list, for a renewal; a paper kept with it opens here.</div></div>\n")
EDITS = {
    "renewals_one.py": [
        ("    _s1140_mount(app, lr)                                            # S1140: the desk's Not this\n",
         "    _s1140_mount(app, lr)                                            # S1140: the desk's Not this\n"
         "    _s1142_mount(app, lr)                                            # S1142: Add the paper; Add it here\n"),
        ("\n\n# ------------------------------------------------------------------------------------------------------------- CLI\n", None),
    ],
    "rm.py": [(OLD_CELL, NEW_CELL), (OLD_NOTE, NEW_NOTE)],
}
os.makedirs(TO, exist_ok=True)
for fn, edits in EDITS.items():
    raw = open(os.path.join(FROM, fn), "rb").read()
    if hashlib.md5(raw).hexdigest() != PINS[fn]:
        sys.exit("STOP: %s is %s, not its FROM pin %s" % (fn, hashlib.md5(raw).hexdigest()[:8], PINS[fn][:8]))
    s = raw.decode("utf-8")
    for old, new in edits:
        n = s.count(old)
        if n != 1:
            sys.exit("STOP: %s anchor found %d times: %r" % (fn, n, old[:70]))
        if new is None:
            new = blk.rstrip("\n") + "\n" + old
        s = s.replace(old, new, 1)
    open(os.path.join(TO, fn), "wb").write(s.encode("utf-8"))
    print("%s %s -> %s (%d edits)" % (fn, PINS[fn][:8], hashlib.md5(s.encode("utf-8")).hexdigest()[:8], len(edits)))

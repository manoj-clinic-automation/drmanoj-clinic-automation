#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_s1739.py <live folder> <out folder> -- S1739_LAB_ENTRY_BOX_FIRST (NK Pathology, session 827, 30-Dec-2026).
Anchored edits on the live bytes (S1736's); each anchor must stand exactly once, else nothing is written."""
import hashlib
import os
import sys

FN, FROM = "lab_journey_web.py", "b3db00e6"
EDITS = (
    ('''# S1736 (his 09:30 and 09:32, 30-Dec-2026): the day's patients are the top section for every login, the latest first; the older reports stand below.
# The page's text keeps its order (form, coming, the day, older): the other modules find their places in it. Only the drawing moves the day's section
# up. A phone: the first of the day's list on top, the rest by scrolling inside it, so the entry form stays near. A PC: the form left, the day right.
AAJ_CSS = ("<style>.bd>section:has(>.aaj){order:-1}.bd>section:has(>.bhara){order:0}.aaj{max-height:300px;overflow-y:auto}"
''', '''# S1736, S1739 (his 09:30 and 10:59, 30-Dec-2026), every login: the entry box on top, the day's patients right below it, the latest first, then the rest
# (missed, on the way, older). The page's text keeps its own order: the other modules find their places in it. Only the drawing moves the two up.
# A phone: one under the other, the day's list scrolling inside itself. A PC: the entry box left, the day right.
AAJ_CSS = ("<style>.bd>section:has(#lab){order:-2}.bd>section:has(>.aaj){order:-1}.aaj{max-height:60vh;overflow-y:auto}"
'''),
    ("{grid-column:2;grid-row:1/span 12;order:0}", "{grid-column:2;grid-row:1/span 12}"),
    ('''FILLED = ("pe", "bk", "pl", "held")                                        # the form opened filled for one patient: it stays on top on a phone
''', ""),
    ("<div class='aaj%s'>%s</div></section>%s%s</div>%s%s", "<div class='aaj'>%s</div></section>%s%s</div>%s%s"),
    ('''strip, card, ttl, " bhara" if any(request.args.get(x) for x in FILLED) else "", rows, carry, other,
                         AAJ_CSS, script))''', "strip, card, ttl, rows, carry, other, AAJ_CSS, script))"),
)


def main():
    src, out = sys.argv[1:3]
    with open(os.path.join(src, FN), "rb") as fh:
        b = fh.read()
    if not hashlib.md5(b).hexdigest().startswith(FROM):
        raise SystemExit("%s is %s, not %s" % (FN, hashlib.md5(b).hexdigest()[:8], FROM))
    s = b.decode("utf-8")
    for a, z in EDITS:
        if s.count(a) != 1:
            raise SystemExit("anchor %d times: %s" % (s.count(a), a[:70]))
        s = s.replace(a, z)
    compile(s, FN, "exec")
    with open(os.path.join(out, FN), "wb") as fh:
        fh.write(s.encode("utf-8"))
    print(FN, hashlib.md5(s.encode("utf-8")).hexdigest())


main()

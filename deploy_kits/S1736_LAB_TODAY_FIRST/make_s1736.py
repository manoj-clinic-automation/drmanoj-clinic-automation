#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_s1736.py <live folder> <out folder> -- S1736_LAB_TODAY_FIRST (NK Pathology, session 827, 30-Dec-2026).
Anchored edits on the live bytes; each anchor must stand exactly once, else nothing is written."""
import hashlib
import os
import sys

FROM = {"lab_journey_web.py": "3d36bd33", "lab_bhawna_pages.py": "5b5b3fbf"}

CSS = '''# S1736 (his 09:30 and 09:32, 30-Dec-2026): the day's patients are the top section for every login, the latest first; the older reports stand below.
# The page's text keeps its order (form, coming, the day, older): the other modules find their places in it. Only the drawing moves the day's section
# up. A phone: the first of the day's list on top, the rest by scrolling inside it, so the entry form stays near. A PC: the form left, the day right.
AAJ_CSS = ("<style>.bd>section:has(>.aaj){order:-1}.bd>section:has(>.bhara){order:0}.aaj{max-height:300px;overflow-y:auto}"
           "@media(min-width:900px){.wrap{max-width:1180px}.bd{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);align-items:start}"
           ".bd>*{grid-column:1;min-width:0}.bd>section:has(>.aaj){grid-column:2;grid-row:1/span 12;order:0}"
           ".aaj{max-height:min(640px,calc(100vh - 190px))}}</style>")
FILLED = ("pe", "bk", "pl", "held")                                        # the form opened filled for one patient: it stays on top on a phone


def _samples_page_s1282():
'''

EDITS = {
    "lab_journey_web.py": (
        ("def _samples_page_s1282():\n", CSS),
        ('''                     "<div class='bd'>%s%s%s%s<section><h2>%s</h2>%s</section>%s</div>%s" % (
                         preview_note(u), strip, card, carry, ttl, rows, other, script))
''', '''                     "<div class='bd'>%s%s%s<section><h2>%s</h2><div class='aaj%s'>%s</div></section>%s%s</div>%s%s" % (
                         preview_note(u), strip, card, ttl, " bhara" if any(request.args.get(x) for x in FILLED) else "", rows, carry, other,
                         AAJ_CSS, script))
'''),
        ("        here = [d for d in day if _here(d)]\n        mine = [",
         "        here = sorted((d for d in day if _here(d)), key=lambda d: -(J.as_int(d[\"lab_no\"]) or 0))     # S1736: the latest first\n        mine = ["),
    ),
    "lab_bhawna_pages.py": (
        ('''    rank = {"lab": 1, "read": 1, "print": 2, "rec": 3, "given": 4}[st]
    due = d["due"].isoformat() if d["due"] else "9"
    return (0 if red else 1, rank, due if rank == 1 else "", -(J.as_int(d["lab_no"]) or 0)), st, cp(d, st, r1, r2, red)
''', '''    return (0 if red else 1, -(J.as_int(d["lab_no"]) or 0)), st, cp(d, st, r1, r2, red)      # S1736: the latest first; a critical or urgent one stands above
'''),
        ('''           for d in its if stage(d, 1) == "rec"]  ''',
         '''           for d in sorted(its, key=lambda d: -(J.as_int(d["lab_no"]) or 0)) if stage(d, 1) == "rec"]  '''),
    ),
}


def main():
    src, out = sys.argv[1:3]
    done = {}
    for fn, edits in EDITS.items():
        with open(os.path.join(src, fn), "rb") as fh:
            b = fh.read()
        m = hashlib.md5(b).hexdigest()
        if FROM[fn] and not m.startswith(FROM[fn]):
            raise SystemExit("%s is %s, not %s" % (fn, m[:8], FROM[fn]))
        s = b.decode("utf-8")
        for a, z in edits:
            if s.count(a) != 1:
                raise SystemExit("%s: an anchor stands %d times: %s" % (fn, s.count(a), a[:70]))
            s = s.replace(a, z)
        done[fn] = s.encode("utf-8")
        print(fn, m[:8], "->", hashlib.md5(done[fn]).hexdigest()[:8])
    os.makedirs(out, exist_ok=True)
    for fn, b in done.items():
        with open(os.path.join(out, fn), "wb") as fh:
            fh.write(b)


if __name__ == "__main__":
    main()

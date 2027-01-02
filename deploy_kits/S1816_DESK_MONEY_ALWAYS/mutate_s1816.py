#!/usr/bin/env python3
"""mutate_s1816.py <finance dir> <m1..m5> -- one fault put into the new files; the walk must go red on each."""
import sys
F, m = sys.argv[1], sys.argv[2]
M = {"m1": ("desk_place.py", "        if not _owner():\n            return None\n        from urllib.parse import urlencode                             # noqa: PLC0415\n        q =", "        from urllib.parse import urlencode                             # noqa: PLC0415\n        q ="),
     "m2": ("desk_place.py", 'redirect(BASE + ("?" + q if q else "")', 'redirect(BASE + ("")'),
     "m3": ("desk_place.py", ' or request.args.get("plain"):', ':'),
     "m4": ("desk_place.py", 'DESK + "?plain=1")', 'DESK)'),
     "m5": ("parchi_desk.py", "max-height:calc(100vh - 84px)", "max-height:calc(100vh - 16px)")}
f, a, b = M[m]
s = open(F + "/" + f, encoding="utf-8").read()
assert s.count(a) == 1, (m, s.count(a))
open(F + "/" + f, "w", encoding="utf-8").write(s.replace(a, b))

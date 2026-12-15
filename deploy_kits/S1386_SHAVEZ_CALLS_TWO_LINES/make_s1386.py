#!/usr/bin/env python3
"""make_s1386.py <dir with the live shavez_home.py> <out dir> -- S1386 (his 18:53): 'nobody has answered' off the missed-call line; the wait
stands beside the icons. From the live bytes (pinned), exact once-only edits."""
import hashlib, os, sys
SRC, OUT = sys.argv[1], sys.argv[2]
b = open(os.path.join(SRC, "shavez_home.py"), "rb").read()
if hashlib.md5(b).hexdigest() != "60cf5f1fc870ad6f291f83c2abfcde2d":
    sys.exit("!! shavez_home.py is %s, not 60cf5f1f" % hashlib.md5(b).hexdigest()[:8])
h = b.decode("utf-8")


def one(a, z):
    global h
    if h.count(a) != 1:
        sys.exit("!! %d hits for %r" % (h.count(a), a[:90]))
    h = h.replace(a, z)


one('VERSION = "S1385"      # S1385', 'VERSION = "S1386"      # S1386 (his 18:53): "nobody has answered" off the line, the wait beside the icons\n# S1385')
one(" if(l.text)a.appendChild(el('b','na',l.text));t.appendChild(a);if(l.sub)t.appendChild(el('span','sub',l.sub));w.appendChild(t);",
    " if(l.sub)a.appendChild(el('span','sub',l.sub));t.appendChild(a);w.appendChild(t);   /* S1386: the list itself says they were missed */")
one(".ny .t .sub{display:block;color:#3f4541;font-size:13.5px}", ".ny .t .sub{color:#3f4541;font-size:13px}")
one(".ny .na{color:#b3261e;white-space:nowrap}", "")
one(".ny .chain{display:flex;margin:1px 0;gap:2px 5px}", ".ny .chain{margin:0 5px;gap:2px 5px}")
one(".ny .na{font-size:12px}.ny .t .sub{display:inline;font-size:12px}.ny .t .sub::before{content:\" · \"}", ".ny .t .sub{font-size:12px}")
compile(h, "shavez_home.py", "exec")
o = h.encode("utf-8")
open(os.path.join(OUT, "shavez_home.py"), "wb").write(o)
print("%s  shavez_home.py" % hashlib.md5(o).hexdigest())

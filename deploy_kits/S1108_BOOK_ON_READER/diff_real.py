#!/usr/bin/env python3
# diff_real.py -- kit S1108: the real book on a copy of the live data, the live version vs this kit's (information; masks nothing -- no
# patient detail is in the book). args: OLD.json NEW.json
import json, sys
o, n = json.load(open(sys.argv[1])), json.load(open(sys.argv[2]))
ol = {x[0]: x for x in o["lines"]}; nl = {x[0]: x for x in n["lines"]}
ch = [(k, ol[k], nl.get(k)) for k in sorted(ol) if nl.get(k) != ol[k]]
print("      the real book, live version -> this kit: lines %d -> %d . changed %d . flags %d -> %d . scans read %s"
      % (len(ol), len(nl), len(ch), len(o["flags"]), len(n["flags"]), n.get("scans", {}).get("read")))
for k, a, b in ch[:12]:
    print("        line %s: %s -> %s -- %s" % (k, a[1], b[1] if b else "-", (b[2] if b else "")[:110]))
of = {tuple(f) for f in o["flags"]}; nf = {tuple(f) for f in n["flags"]}
for f in sorted(of - nf)[:12]:
    print("        flag gone: %s | %s (%s)" % (f[0], f[1], f[2]))
for f in sorted(nf - of)[:12]:
    print("        flag new : %s | %s (%s) -- %s" % (f[0], f[1], f[2], f[3]))

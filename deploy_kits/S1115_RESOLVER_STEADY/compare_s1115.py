#!/usr/bin/env python3
# compare_s1115.py OLD.json NEW.json -- every tracker pair that changed must sit on a scan whose resolved dealer changed; else exit 1.
import json, sys
O, N = json.load(open(sys.argv[1])), json.load(open(sys.argv[2]))
if O.get("error") or N.get("error"):
    print("      could not be read (%s / %s)" % (O.get("error"), N.get("error"))); print("COMPARE UNREADABLE"); sys.exit(1)
moved = sorted(s for s in set(O["sup"]) | set(N["sup"]) if O["sup"].get(s) != N["sup"].get(s))
o = {tuple(x) for x in O["match"]}; n = {tuple(x) for x in N["match"]}
ch = sorted(n - o) + sorted(o - n)
unexp = [x for x in ch if str(x[1]) not in moved]
print("      scans %d . resolved dealer changed on %d . tracker pairs %d -> %d . changed %d . unexplained %d" % (len(N["sup"]), len(moved), len(o), len(n), len(ch), len(unexp)))
for s in moved[:10]:
    print("        scan %s: %s -> %s" % (s, O["sup"].get(s), N["sup"].get(s)))
for x in ch[:10]:
    print("        %s %s | %s : %s = %s" % ("+" if x in n else "-", x[0], x[1], x[2], x[3]))
for x in unexp[:8]:
    print("        UNEXPLAINED %s %s | %s : %s = %s" % ("+" if x in n else "-", x[0], x[1], x[2], x[3]))
print("COMPARE %s" % ("CLEAN" if not unexp else "UNEXPLAINED %d" % len(unexp)))
sys.exit(0 if not unexp else 1)

#!/usr/bin/env python3
# compare_s1119.py -- kit S1119: the live version's pairs on the orthotics bills card beside this kit's, on the same real data. A pair
# may be added only where the reader says 'yes'; anything else that changed must sit on a bill where such a pair was added (the card
# pairs greedily). Anything else -> exit 1 (the installer stops). args: OLD.json NEW.json NEW_FIN DB SPINE
import json, os, sqlite3, sys
O, N = json.load(open(sys.argv[1])), json.load(open(sys.argv[2]))
NEW_FIN, DB, SPINE = sys.argv[3:6]
sys.path.insert(0, NEW_FIN); os.environ["SPINE_DB"] = SPINE
import bill_name as BN  # noqa: E402
con = sqlite3.connect("file:%s?mode=ro" % DB, uri=True)
o = {tuple(x) for x in O["pairs"]}; n = {tuple(x) for x in N["pairs"]}
added, dropped = sorted(n - o), sorted(o - n)
v = lambda x: BN.verdict(con, x[0], x[2], x[3])                     # noqa: E731
sure = {x for x in added if v(x) == "yes"}
bills = {(x[0], x[1]) for x in sure}
unexp = [x for x in added + dropped if x not in sure and (x[0], x[1]) not in bills]
print("      orthotics bills card: pairs %d -> %d . added %d . dropped %d . the reader's 'yes' %d . unexplained %d" % (len(o), len(n), len(added), len(dropped), len(sure), len(unexp)))
for x in (added[:8] + dropped[:8]):
    print("        %s %s | bill %s : %s = %s  [%s]" % ("+" if x in added else "-", x[0], x[1], x[2], x[3], v(x)))
for x in unexp[:8]:
    print("        UNEXPLAINED %s %s | bill %s : %s = %s" % ("+" if x in added else "-", x[0], x[1], x[2], x[3]))
ok_ = {tuple(x[:4]): x[4] for x in O["kinds"]}; nk = {tuple(x[:4]): x[4] for x in N["kinds"]}
kc = [k for k in set(ok_) & set(nk) if ok_[k] != nk[k]]
print("      the same pair judged differently: %d" % len(kc))
bad = len(unexp) + len(kc) + max(0, len(N.get("err") or []) - len(O.get("err") or []))
print("COMPARE %s" % ("CLEAN" if bad == 0 else "UNEXPLAINED %d" % bad))
sys.exit(0 if bad == 0 else 1)

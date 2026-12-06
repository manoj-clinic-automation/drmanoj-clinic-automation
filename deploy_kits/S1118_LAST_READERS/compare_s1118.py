#!/usr/bin/env python3
# compare_s1118.py -- kit S1118: the live version's pairs (the old name rule) beside this kit's (the one reader's word), on the same real
# data. Every change must be the reader's: a pair added that the reader calls 'yes', a pair dropped that it calls 'no', or a pair that
# moved on the same paper because of such a change (the pairing is greedy, line by line); a best-bill pick may change only on a scan whose pairs changed so.
# Anything else -> exit 1 (the installer stops). args: OLD.json NEW.json NEW_FIN DB SPINE
import json, os, sqlite3, sys
O, N = json.load(open(sys.argv[1])), json.load(open(sys.argv[2]))
NEW_FIN, DB, SPINE = sys.argv[3:6]
sys.path.insert(0, NEW_FIN); os.environ["SPINE_DB"] = SPINE
import bill_name as BN  # noqa: E402
con = sqlite3.connect("file:%s?mode=ro" % DB, uri=True)
bad = 0; moved = set()
for key, name in (("il", "item ledger"), ("mb", "bill watch"), ("sa", "scan questions")):
    o = {tuple(x) for x in O[key]}; n = {tuple(x) for x in N[key]}
    added, dropped = sorted(n - o), sorted(o - n)
    v = lambda x: BN.verdict(con, x[0], x[2], x[3])                 # noqa: E731
    sure = {x for x in added if v(x) == "yes"} | {x for x in dropped if v(x) == "no"}
    # pair_lines is greedy, line by line: one line the reader decides ('yes' taken first, 'no' never) can move the lines after it on
    # the same paper. With 'maybe' everywhere a paper pairs exactly as before -- so every change on a paper must sit beside at least
    # one change the reader decided on that same paper (the same dealer and bill/scan).
    # The scan questions list a scan's nearest candidate bills, ranked by how many lines agree -- a change the reader decided on one
    # candidate can change which candidates are listed, so there the unit is the scan.
    unit = (lambda x: x[1].split("/")[-1]) if key == "sa" else (lambda x: (x[0], x[1]))   # noqa: E731
    touched = {unit(x) for x in sure}
    unexp = [x for x in added + dropped if x not in sure and unit(x) not in touched]
    moved |= {x[1].split("/")[-1] for x in added + dropped}
    print("      %s: pairs %d -> %d . added %d . dropped %d . the reader's word %d . unexplained %d" % (name, len(o), len(n), len(added), len(dropped), len(sure), len(unexp)))
    for x in (added[:6] + dropped[:6]):
        print("        %s %s | %s : %s = %s  [%s]" % ("+" if x in added else "-", x[0], x[1], x[2], x[3], v(x)))
    for x in unexp[:8]:
        print("        UNEXPLAINED %s %s | %s : %s = %s" % ("+" if x in added else "-", x[0], x[1], x[2], x[3]))
    bad += len(unexp)
ob = {(x[0], x[1]): x[2] for x in O["sa_best"]}; nb = {(x[0], x[1]): x[2] for x in N["sa_best"]}
chg = [k for k in set(ob) | set(nb) if ob.get(k) != nb.get(k)]
unx = [k for k in chg if k[1] not in moved]
print("      scan question best pick: changed %d . unexplained %d%s" % (len(chg), len(unx), (" -- " + "; ".join("%s scan %s: %s -> %s" % (k[0], k[1], ob.get(k), nb.get(k)) for k in chg[:6])) if chg else ""))
bad += len(unx)
if O.get("err") or N.get("err"):
    print("      errors: live %d . this kit %d" % (len(O.get("err") or []), len(N.get("err") or [])))
    bad += max(0, len(N.get("err") or []) - len(O.get("err") or []))
print("COMPARE %s" % ("CLEAN" if bad == 0 else "UNEXPLAINED %d" % bad))
sys.exit(0 if bad == 0 else 1)

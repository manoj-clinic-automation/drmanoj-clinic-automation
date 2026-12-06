#!/usr/bin/env python3
# compare_s1112.py -- kit S1112: the live version's pairings beside this kit's, on the same real data. Every change must be the reader's:
# an added pair the reader KNOWS ('yes'); a dropped pair the reader KNOWS is another item ('no'); or a pair that moved because one of its
# two sides was taken by such a change. Anything else is unexplained -> exit 1 (the installer stops). args: OLD.json NEW.json FIN DB SPINE
import json, os, sqlite3, sys
O, N = json.load(open(sys.argv[1])), json.load(open(sys.argv[2]))
FIN, DB, SPINE = sys.argv[3:6]
sys.path.insert(0, FIN); os.environ["SPINE_DB"] = SPINE
import bill_name as BN  # noqa: E402
con = sqlite3.connect("file:%s?mode=ro" % DB, uri=True)
bad, lines = 0, []
for kind, key in (("match", "tracker"), ("diff", "bill check")):
    if O.get(kind + "_error") or N.get(kind + "_error"):
        print("      %s: could not be read (%s / %s)" % (key, O.get(kind + "_error"), N.get(kind + "_error"))); bad += 1; continue
    # a pair: (dealer, paper id, A, B) -- tracker: A = order item, B = read line; bill check: A = paper line, B = Marg line
    o = {tuple(x) for x in O[kind]}; n = {tuple(x) for x in N[kind]}
    if kind == "match":
        v = lambda x: BN.verdict(con, x[0], x[3], x[2])          # noqa: E731
    else:
        v = lambda x: BN.verdict(con, x[0], x[2], x[3])          # noqa: E731
    added, dropped = sorted(n - o), sorted(o - n)
    sure = {x for x in added if v(x) == "yes"} | {x for x in dropped if v(x) == "no"}
    touched = {(x[0], x[1], x[2]) for x in sure} | {(x[0], x[1], x[3]) for x in sure}
    unexp = [x for x in added + dropped if x not in sure and (x[0], x[1], x[2]) not in touched and (x[0], x[1], x[3]) not in touched]
    print("      %s: pairs %d -> %d . added %d (reader sure %d) . dropped %d (reader says another item %d) . unexplained %d"
          % (key, len(o), len(n), len(added), sum(1 for x in added if x in sure), len(dropped), sum(1 for x in dropped if x in sure), len(unexp)))
    for x in (added[:6] + dropped[:6]):
        print("        %s %s | %s : %s = %s  [%s]" % ("+" if x in added else "-", x[0], x[1], x[2], x[3], v(x)))
    for x in unexp[:8]:
        print("        UNEXPLAINED %s %s | %s : %s = %s" % ("+" if x in added else "-", x[0], x[1], x[2], x[3]))
    bad += len(unexp)
print("COMPARE %s" % ("CLEAN" if bad == 0 else "UNEXPLAINED %d" % bad))
sys.exit(0 if bad == 0 else 1)

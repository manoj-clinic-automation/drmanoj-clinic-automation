#!/usr/bin/env python3
# compare_s1114.py -- kit S1114: the live version's (S1112) pairings beside this kit's, on the same real data. Every change must be the
# reader's: a pair whose word changed between the two versions (S1112 'no' -> S1114 'maybe' when two names are one tablet or a key is not
# on the item list), or a pair that moved because one of its two sides was taken by such a change. Anything else -> exit 1 (the installer
# stops). args: OLD.json NEW.json NEW_FIN OLD_FIN DB SPINE
import importlib.util, json, os, sqlite3, sys
O, N = json.load(open(sys.argv[1])), json.load(open(sys.argv[2]))
NEW_FIN, OLD_FIN, DB, SPINE = sys.argv[3:7]
sys.path.insert(0, NEW_FIN); os.environ["SPINE_DB"] = SPINE
import bill_name as BN  # noqa: E402
sp_ = importlib.util.spec_from_file_location("bill_name_s1112", os.path.join(OLD_FIN, "bill_name.py"))
BO = importlib.util.module_from_spec(sp_); sp_.loader.exec_module(BO)
con = sqlite3.connect("file:%s?mode=ro" % DB, uri=True)
bad = 0
for kind, key in (("match", "tracker"), ("diff", "bill check")):
    if O.get(kind + "_error") or N.get(kind + "_error"):
        print("      %s: could not be read (%s / %s)" % (key, O.get(kind + "_error"), N.get(kind + "_error"))); bad += 1; continue
    o = {tuple(x) for x in O[kind]}; n = {tuple(x) for x in N[kind]}
    if kind == "match":
        vn = lambda x: BN.verdict(con, x[0], x[3], x[2])          # noqa: E731
        vo = lambda x: BO.verdict(con, x[0], x[3], x[2])          # noqa: E731
    else:
        vn = lambda x: BN.verdict(con, x[0], x[2], x[3])          # noqa: E731
        vo = lambda x: BO.verdict(con, x[0], x[2], x[3])          # noqa: E731
    added, dropped = sorted(n - o), sorted(o - n)
    sure = {x for x in added + dropped if vo(x) != vn(x)}
    touched = {(x[0], x[1], x[2]) for x in sure} | {(x[0], x[1], x[3]) for x in sure}
    unexp = [x for x in added + dropped if x not in sure and (x[0], x[1], x[2]) not in touched and (x[0], x[1], x[3]) not in touched]
    print("      %s: pairs %d -> %d . added %d . dropped %d . the reader's word changed on %d . unexplained %d"
          % (key, len(o), len(n), len(added), len(dropped), len(sure), len(unexp)))
    for x in (added[:8] + dropped[:8]):
        print("        %s %s | %s : %s = %s  [%s -> %s]" % ("+" if x in added else "-", x[0], x[1], x[2], x[3], vo(x), vn(x)))
    for x in unexp[:8]:
        print("        UNEXPLAINED %s %s | %s : %s = %s" % ("+" if x in added else "-", x[0], x[1], x[2], x[3]))
    bad += len(unexp)
print("COMPARE %s" % ("CLEAN" if bad == 0 else "UNEXPLAINED %d" % bad))
sys.exit(0 if bad == 0 else 1)

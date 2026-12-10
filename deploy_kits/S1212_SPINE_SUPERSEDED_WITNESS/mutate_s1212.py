"""mutate_s1212.py -- kit S1212's control mutants. python mutate_s1212.py DIR m1|m2|m3  (DIR/spine_build.py is changed in place;
DIR is always a scratch copy). Each mutant has a case of walk_s1212.py that only it turns red:
  m1  every refused item export becomes information, the authority too        -> B goes green, so B is RED
  m2  the test turned round: only superseded exports block                     -> A is RED (and D, which reads A's spine)
  m3  the superseded exports are no longer named on the witness line          -> E is RED
"""
import os
import sys

NEW_REJ = 'rej_pl = [r["name"] for r in PL if not r["_accepted"] and r["md5"] in live_auth_pl]'
NEW_OLD = 'rej_pl_old = [r["name"] for r in PL if not r["_accepted"] and r["md5"] not in live_auth_pl]'
SWAP = {
    "m1": [(NEW_REJ, "rej_pl = []")],
    "m2": [(NEW_REJ, 'rej_pl = [r["name"] for r in PL if not r["_accepted"] and r["md5"] not in live_auth_pl]')],
    "m3": [(NEW_OLD, "rej_pl_old = []")],
}


def main():
    d, m = sys.argv[1], sys.argv[2]
    p = os.path.join(d, "spine_build.py")
    with open(p, encoding="utf-8") as fh:
        s = fh.read()
    for a, b in SWAP[m]:
        if s.count(a) != 1:
            print("MUTANT %s: anchor found %d times" % (m, s.count(a)))
            return 1
        s = s.replace(a, b)
    with open(p, "w", encoding="utf-8") as fh:
        fh.write(s)
    print("MUTANT %s made" % m)
    return 0


if __name__ == "__main__":
    sys.exit(main())

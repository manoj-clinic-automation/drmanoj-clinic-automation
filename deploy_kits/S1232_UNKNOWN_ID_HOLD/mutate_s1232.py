"""mutate_s1232.py -- kit S1232's control mutants. python mutate_s1232.py DIR m1|m2|m3 (DIR/finance_ingest.py changed in place;
DIR is always a scratch copy). Each has a case of walk_s1232.py only it turns red:
  m1  the guard never fires (the unknown ID is taken as known)                  -> B
  m2  the second question under WALK-IN is no longer held back                  -> F
  m3  the switch is ignored (always on)                                          -> C
"""
import os
import sys

SWAP = {
    "m1": [('and not con.execute("SELECT 1 FROM patient_ref WHERE clinic_id=?", (_cid1232,)).fetchone()):',
            'and False):')],
    "m2": [('        if not ln.get("_s1232_held"):', '        if True:')],
    "m3": [('and (_setting(con, "ingest.unknown_id_hold", "1") or "1") not in ("0", "", "no")', 'and True')],
}


def main():
    d, m = sys.argv[1], sys.argv[2]
    p = os.path.join(d, "finance_ingest.py")
    s = open(p, encoding="utf-8").read()
    for a, b in SWAP[m]:
        if s.count(a) != 1:
            print("MUTANT %s: anchor found %d times" % (m, s.count(a)))
            return 1
        s = s.replace(a, b)
    open(p, "w", encoding="utf-8").write(s)
    print("MUTANT %s made" % m)
    return 0


if __name__ == "__main__":
    sys.exit(main())

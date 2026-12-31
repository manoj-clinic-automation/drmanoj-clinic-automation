"""mutate_s1769.py -- kit S1769's control mutants. python mutate_s1769.py DIR m1|m2|m3|m4  (DIR is always a scratch copy).
  m1  the item list is not asked: a return is kept for ever                         -> B is RED
  m2  nothing is kept (the old behaviour)                                          -> A is RED
  m3  the older list takes the whole day back                                      -> A is RED (purchases from two lists)
  m4  a kept return is booked as a purchase                                        -> A is RED
"""
import os
import sys

SWAP = {
    "m1": [("            if printed and key not in pbills:", "            if key not in pbills:")],
    "m2": [("            if printed and key not in pbills:", "            if False:")],
    "m3": [("        il = exports[auth_pl[d]][\"data\"]\n", "        il = exports[auth_pl[d]][\"data\"]\n        for q in [q for q in pbills if q[2] == d]:\n            pbills[q][\"source\"] = older[-1][\"md5\"]\n")],
    "m4": [("pbills[key] = dict(b, source=older[-1][\"md5\"])", "pbills[key] = dict(b, source=older[-1][\"md5\"], direction=\"PURCHASE\")")],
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

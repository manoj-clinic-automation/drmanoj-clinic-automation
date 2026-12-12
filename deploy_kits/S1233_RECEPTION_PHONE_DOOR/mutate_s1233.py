"""mutate_s1233.py -- kit S1233's control mutants. python mutate_s1233.py DIR m1|m2|m3 (DIR/supplier_msg.py changed in place; DIR is a
scratch copy). Each has a case of walk_s1233.py only it turns red:
  m1  any login may send                         -> C
  m2  any kind is taken                          -> D
  m3  the number is answered back                -> H
"""
import os
import sys

SWAP = {
    "m1": [('    return _is_owner(u) or _who(u).lower() in _s1233_list(con, "supplier_msg.ext_senders", "manoj")', '    return True')],
    "m2": [('    if kind not in _s1233_list(con, "supplier_msg.ext_kinds", "stationery"):\n        return jsonify(ok=False, error="kind"',
            '    if False:\n        return jsonify(ok=False, error="kind"')],
    "m3": [('    return jsonify(ok=True, id=cur.lastrowid, status="queued"), 200', '    return jsonify(ok=True, id=cur.lastrowid, status="queued", to=to), 200')],
}


def main():
    d, m = sys.argv[1], sys.argv[2]
    p = os.path.join(d, "supplier_msg.py")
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

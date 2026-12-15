#!/usr/bin/env python3
"""make_s1396.py <folder with the live stationery.py + xray_order.py> <block_s1396.py> <out folder> -- kit S1396: stationery.py = the live
file + ONE block before its __main__ part; xray_order.py = ONE counted word. Refuses unless both live files are at their pins."""
import hashlib, os, sys
PIN = {"stationery.py": "5747310ebd962242b44105998bf58d80", "xray_order.py": "c45b88b25ec8623f5bde0d7da0293636"}
src, blk, out = sys.argv[1:4]
T = {f: open(os.path.join(src, f), encoding="utf-8", newline="").read() for f in PIN}
for f, p in PIN.items():
    if hashlib.md5(T[f].encode("utf-8")).hexdigest() != p:
        sys.exit("REFUSED: the live %s is not %s" % (f, p[:8]))
t, m = T["stationery.py"], '\nif __name__ == "__main__":'
assert t.count(m) == 1
i = t.index(m)
T["stationery.py"] = t[:i].rstrip("\n") + "\n\n\n" + open(blk, encoding="utf-8").read().rstrip("\n") + "\n\n" + t[i:]
a, b = "Envelopes: 250 of a size go on the stationery order", "Envelopes: 500 of a size go on the stationery order"
assert T["xray_order.py"].count(a) == 1
T["xray_order.py"] = T["xray_order.py"].replace(a, b)
for f in PIN:
    open(os.path.join(out, f), "w", encoding="utf-8", newline="").write(T[f])
    print("MADE", f, hashlib.md5(T[f].encode("utf-8")).hexdigest())

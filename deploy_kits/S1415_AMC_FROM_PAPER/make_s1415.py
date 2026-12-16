#!/usr/bin/env python3
"""make_s1415.py <folder with the live asset_machine.py + rm.py> <the kit's folder (its two blocks)> <out folder> -- kit S1415: each live file +
ONE appended block before its __main__ part. Refuses unless both live files are at their pins."""
import hashlib, os, sys
PIN = {"asset_machine.py": ("542e2649188d0d95257aaebc27c0aa54", "block_s1415_machine.py"), "rm.py": ("8b38092a51f5cf3bf87a3596d5a533d5", "block_s1415_rm.py")}
src, kit, out = sys.argv[1:4]
T = {f: open(os.path.join(src, f), encoding="utf-8", newline="").read() for f in PIN}
for f, (p, _b) in PIN.items():
    if hashlib.md5(T[f].encode("utf-8")).hexdigest() != p:
        sys.exit("REFUSED: the live %s is not %s" % (f, p[:8]))
for f, (p, blk) in PIN.items():
    t, m = T[f], '\nif __name__ == "__main__":'
    assert t.count(m) == 1, f
    i = t.index(m)
    new = t[:i].rstrip("\n") + "\n\n\n" + open(os.path.join(kit, blk), encoding="utf-8").read().rstrip("\n") + "\n\n" + t[i:]
    open(os.path.join(out, f), "w", encoding="utf-8", newline="").write(new)
    print("MADE", f, hashlib.md5(new.encode("utf-8")).hexdigest())

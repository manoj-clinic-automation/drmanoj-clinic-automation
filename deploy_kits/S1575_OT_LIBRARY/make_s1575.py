#!/usr/bin/env python3
"""make_s1575.py <live aaj_kaam.py> <live portal.py> <block_aaj_s1575.py> <block_portal_s1575.py> <out dir> -- S1575_OT_LIBRARY (the parent,
S765). The kit's two changed files made from the box's own bytes: each FROM pin checked; the aaj_kaam block appended at the end; the portal
block put in once just before  if __name__ == "__main__":  (after S1563's). Prints 'MADE <aaj md5> <portal md5>'; exit 1 on any doubt."""
import hashlib, os, sys
FROM = {"aaj": "abb410b8f9bc6b10c4ae03a3b2be3f6a", "portal": "3b9a5f4d25f2b3a4a3666613d2db7c96"}
MAIN = b'\n\nif __name__ == "__main__":\n'
aaj, por, ba, bp, out = sys.argv[1:6]
a = open(aaj, "rb").read(); p = open(por, "rb").read()
for k, v in (("aaj", a), ("portal", p)):
    if hashlib.md5(v).hexdigest() != FROM[k]:
        print("FROM MISMATCH %s %s" % (k, hashlib.md5(v).hexdigest())); sys.exit(1)
if b"S1575" in a or b"S1575" in p:
    print("ALREADY HOLDS S1575"); sys.exit(1)
if p.count(MAIN) != 1 or b"S1563_TILES" not in p or p.index(b"S1563_TILES") > p.index(MAIN):
    print("PORTAL ANCHOR"); sys.exit(1)
na = a.rstrip(b"\n") + b"\n" + open(ba, "rb").read().rstrip(b"\n") + b"\n"
bl = open(bp, "rb").read().rstrip(b"\n") + b"\n"
i = p.index(MAIN); np_ = p[:i] + bl + p[i:]
os.makedirs(out, exist_ok=True)
open(os.path.join(out, "aaj_kaam.py"), "wb").write(na); open(os.path.join(out, "portal.py"), "wb").write(np_)
print("MADE %s %s" % (hashlib.md5(na).hexdigest(), hashlib.md5(np_).hexdigest()))

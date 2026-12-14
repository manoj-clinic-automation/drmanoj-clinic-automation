#!/usr/bin/env python3
"""make_s1324.py -- builds the new scanapp_home.py from the LIVE one (md5-pinned) by ONE exact, counted edit: the guarded mount of
portal_bar.py at the end of init(), after S1247's. Refuses if the live bytes are not the pinned ones or the anchor is not found exactly once.
    python3 -B make_s1324.py <from: scanapp_home.py or the folder holding it> <out: a file or a folder>"""
import hashlib, os, sys
PIN = "5351b445"
OLD = ('        print("S1247 switches NOT mounted: %s" % _ex_s1247, file=sys.stderr)\n'
       '    return VERSION\n')
NEW = ('        print("S1247 switches NOT mounted: %s" % _ex_s1247, file=sys.stderr)\n'
       '    try:                                                             # S1324: the Portal home bar for Dr Bhawna (guarded)\n'
       '        import portal_bar as _s1324\n'
       '        _s1324.init(ar, sys.modules[__name__])\n'
       '    except Exception as _ex_s1324:                                   # noqa: BLE001\n'
       '        print("S1324 portal_bar NOT mounted: %s" % _ex_s1324, file=sys.stderr)\n'
       '    return VERSION\n')
src, dst = sys.argv[1], sys.argv[2]
if os.path.isdir(src):
    src = os.path.join(src, "scanapp_home.py")
if os.path.isdir(dst):
    dst = os.path.join(dst, "scanapp_home.py")
b = open(src, "rb").read()
if hashlib.md5(b).hexdigest()[:8] != PIN:
    sys.exit("REFUSED: %s is %s, not the pinned %s" % (src, hashlib.md5(b).hexdigest()[:8], PIN))
t = b.decode("utf-8")
if t.count(OLD) != 1:
    sys.exit("REFUSED: the anchor is found %d times (expected 1)" % t.count(OLD))
t = t.replace(OLD, NEW, 1)
open(dst, "w", encoding="utf-8", newline="").write(t)
print("made %s: %s -> %s (1 edit)" % (dst, PIN, hashlib.md5(t.encode("utf-8")).hexdigest()[:8]))

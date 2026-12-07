#!/usr/bin/env python3
"""make_s1145.py -- S1145_MORNING_ENTRIES (the parent, S641, 07-Dec-2026): appends blk_aaj_s1145.py to aaj_kaam.py (FROM cd232b1c,
the 07-Dec bundle's bytes) and lays the NEW morning_entry.py beside it. Nothing else changes.
Usage: make_s1145.py <live aaj_kaam.py> <out dir> -> <out dir>/aaj_kaam.py + <out dir>/morning_entry.py. Refuses unless the input is
exactly its FROM."""
import hashlib
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FROM = "cd232b1c987417aa07d341d498c5effc"


def main():
    if len(sys.argv) != 3:
        sys.exit("usage: make_s1145.py <live aaj_kaam.py> <out dir>")
    b = open(sys.argv[1], "rb").read()
    h = hashlib.md5(b).hexdigest()
    if h != FROM:
        sys.exit("REFUSED: %s is %s, not FROM %s" % (sys.argv[1], h[:8], FROM[:8]))
    if b"S1145" in b:
        sys.exit("REFUSED: already carries S1145")
    add = open(os.path.join(HERE, "blk_aaj_s1145.py"), "rb").read()
    out = b.rstrip(b"\n") + b"\n" + add
    os.makedirs(sys.argv[2], exist_ok=True)
    with open(os.path.join(sys.argv[2], "aaj_kaam.py"), "wb") as fh:
        fh.write(out)
    shutil.copyfile(os.path.join(HERE, "to", "morning_entry.py"), os.path.join(sys.argv[2], "morning_entry.py"))
    print("made aaj_kaam.py %s . morning_entry.py %s" % (hashlib.md5(out).hexdigest()[:8],
                                                         hashlib.md5(open(os.path.join(sys.argv[2], "morning_entry.py"), "rb").read()).hexdigest()[:8]))


if __name__ == "__main__":
    main()

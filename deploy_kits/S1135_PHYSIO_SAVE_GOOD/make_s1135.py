#!/usr/bin/env python3
"""make_s1135.py -- S1135_PHYSIO_SAVE_GOOD (the parent, S632, 06-Dec-2026): appends blk_physio_s1135.py to physio_book.py (FROM
ef6a4688, S1066's TO). Nothing else changes. Usage: make_s1135.py <live physio_book.py> <out dir> -> <out dir>/physio_book.py.
Refuses unless the input is exactly its FROM."""
import hashlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FROM = "ef6a468803ed5e52cb3feb4f201743d7"


def main():
    if len(sys.argv) != 3:
        sys.exit("usage: make_s1135.py <live physio_book.py> <out dir>")
    b = open(sys.argv[1], "rb").read()
    h = hashlib.md5(b).hexdigest()
    if h != FROM:
        sys.exit("REFUSED: %s is %s, not FROM %s" % (sys.argv[1], h[:8], FROM[:8]))
    if b"S1135_PHYSIO_SAVE_GOOD" in b:
        sys.exit("REFUSED: already carries S1135")
    add = open(os.path.join(HERE, "blk_physio_s1135.py"), "rb").read()
    out = b.rstrip(b"\n") + b"\n" + add
    os.makedirs(sys.argv[2], exist_ok=True)
    with open(os.path.join(sys.argv[2], "physio_book.py"), "wb") as fh:
        fh.write(out)
    print("made physio_book.py %s" % hashlib.md5(out).hexdigest()[:8])


if __name__ == "__main__":
    main()

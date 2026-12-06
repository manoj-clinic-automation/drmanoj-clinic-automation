#!/usr/bin/env python3
"""make_s1128.py -- S1128_FILM_ADD_SAFE (the parent, S626, 06-Dec-2026): appends blk_film_s1128.py to xray_film.py (FROM df7eb5d9,
S1123's TO). Nothing else changes. Usage: make_s1128.py <live xray_film.py> <out dir>  -> <out dir>/xray_film.py. Refuses unless the
input is exactly its FROM."""
import hashlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FROM = "df7eb5d92cdf7c711d8c86e56f12b9bb"


def main():
    if len(sys.argv) != 3:
        sys.exit("usage: make_s1128.py <live xray_film.py> <out dir>")
    b = open(sys.argv[1], "rb").read()
    h = hashlib.md5(b).hexdigest()
    if h != FROM:
        sys.exit("REFUSED: %s is %s, not FROM %s" % (sys.argv[1], h[:8], FROM[:8]))
    if b"S1128_FILM_ADD_SAFE" in b:
        sys.exit("REFUSED: already carries S1128")
    add = open(os.path.join(HERE, "blk_film_s1128.py"), "rb").read()
    out = b.rstrip(b"\n") + b"\n" + add
    os.makedirs(sys.argv[2], exist_ok=True)
    with open(os.path.join(sys.argv[2], "xray_film.py"), "wb") as fh:
        fh.write(out)
    print("made xray_film.py %s" % hashlib.md5(out).hexdigest()[:8])


if __name__ == "__main__":
    main()

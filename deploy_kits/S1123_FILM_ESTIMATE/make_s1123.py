#!/usr/bin/env python3
"""make_s1123.py -- S1123_FILM_ESTIMATE (the parent, S626, 06-Dec-2026): appends blk_film_s1123.py to xray_film.py (FROM d79252bc,
S1111's TO) and blk_place_s1123.py to xray_place.py (FROM b28af268, S1121's TO). Nothing else in either file changes.
Usage: make_s1123.py <live xray_film.py> <live xray_place.py> <out dir>      -> <out dir>/xray_film.py, <out dir>/xray_place.py
Refuses unless each input is exactly its FROM."""
import hashlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FROM = {"xray_film.py": ("d79252bcf245d5e9aef25105ace8e881", "blk_film_s1123.py"),
        "xray_place.py": ("b28af268166cb1e515b369230c8237a1", "blk_place_s1123.py")}


def main():
    if len(sys.argv) != 4:
        sys.exit("usage: make_s1123.py <live xray_film.py> <live xray_place.py> <out dir>")
    srcs = {"xray_film.py": sys.argv[1], "xray_place.py": sys.argv[2]}
    outd = sys.argv[3]
    os.makedirs(outd, exist_ok=True)
    for name, src in srcs.items():
        want, blk = FROM[name]
        b = open(src, "rb").read()
        h = hashlib.md5(b).hexdigest()
        if h != want:
            sys.exit("REFUSED: %s is %s, not FROM %s" % (src, h[:8], want[:8]))
        add = open(os.path.join(HERE, blk), "rb").read()
        if b"S1123_FILM_ESTIMATE" in b:
            sys.exit("REFUSED: %s already carries S1123" % src)
        out = b.rstrip(b"\n") + b"\n" + add
        with open(os.path.join(outd, name), "wb") as fh:
            fh.write(out)
        print("made %s %s" % (name, hashlib.md5(out).hexdigest()[:8]))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""make_s1150.py -- S1150_MORNING_TILE (the parent, S641, 07-Dec-2026). From the live bytes:
  portal.py d8761c35 (S1144's TO)  -> blk_portal_s1150.py inserted once, just before the file's `if __name__ == "__main__":`
  aaj_kaam.py f3b4d8f9 (S1145's TO) -> blk_aaj_s1150.py appended
  morning_entry.py 0dc51d11 (S1145's TO) -> the kit's to/morning_entry.py (whole file; the parent's own, NEW at S1145)
Usage: make_s1150.py <live finance dir> <live portal dir> <out dir>. Refuses unless each input is exactly its FROM."""
import hashlib
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FROM = {"portal.py": "d8761c35", "aaj_kaam.py": "f3b4d8f9", "morning_entry.py": "0dc51d11"}
MAIN = b'\nif __name__ == "__main__":'


def md5(b):
    return hashlib.md5(b).hexdigest()


def main():
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    fin, por, out = sys.argv[1:]
    src = {"portal.py": os.path.join(por, "portal.py"), "aaj_kaam.py": os.path.join(fin, "aaj_kaam.py"),
           "morning_entry.py": os.path.join(fin, "morning_entry.py")}
    b = {}
    for k, p in src.items():
        b[k] = open(p, "rb").read()
        if md5(b[k])[:8] != FROM[k]:
            sys.exit("REFUSED: %s is %s, not FROM %s" % (p, md5(b[k])[:8], FROM[k]))
        if b"S1150" in b[k]:
            sys.exit("REFUSED: %s already carries S1150" % p)
    os.makedirs(out, exist_ok=True)
    pb = open(os.path.join(HERE, "blk_portal_s1150.py"), "rb").read()
    if b["portal.py"].count(MAIN) != 1:
        sys.exit("REFUSED: portal.py's __main__ line is not there exactly once")
    newp = b["portal.py"].replace(MAIN, b"\n" + pb.rstrip(b"\n") + b"\n\n" + MAIN, 1)
    ab = open(os.path.join(HERE, "blk_aaj_s1150.py"), "rb").read()
    newa = b["aaj_kaam.py"].rstrip(b"\n") + b"\n" + ab
    for name, data in (("portal.py", newp), ("aaj_kaam.py", newa)):
        with open(os.path.join(out, name), "wb") as fh:
            fh.write(data)
    shutil.copyfile(os.path.join(HERE, "to", "morning_entry.py"), os.path.join(out, "morning_entry.py"))
    print("made " + " . ".join("%s %s" % (n, md5(open(os.path.join(out, n), "rb").read())[:8]) for n in ("portal.py", "aaj_kaam.py", "morning_entry.py")))


if __name__ == "__main__":
    main()

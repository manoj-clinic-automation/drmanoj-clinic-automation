#!/usr/bin/env python3
"""make_s1181.py -- S1181_FOLLOWUP_LOG_NUDGE (the parent, S645, 07-Dec-2026). From the live bytes:
  evening_check.py 738a824f (S1096's TO)        -> blk_evening_s1181.py inserted once, just before `if __name__ == "__main__":`
  docterz_taken_notice.py 0c301689 (S915's TO) -> blk_notice_s1181.py inserted once, just before `if __name__ == "__main__":`
Usage: make_s1181.py <live finance dir> <live portal dir> <out dir>. Refuses unless each input is exactly its FROM."""
import hashlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FROM = {"evening_check.py": "738a824f", "docterz_taken_notice.py": "0c301689"}
BLK = {"evening_check.py": "blk_evening_s1181.py", "docterz_taken_notice.py": "blk_notice_s1181.py"}
MAIN = b'\nif __name__ == "__main__":'


def md5(b):
    return hashlib.md5(b).hexdigest()


def main():
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    fin, por, out = sys.argv[1:]
    src = {"evening_check.py": os.path.join(fin, "evening_check.py"), "docterz_taken_notice.py": os.path.join(por, "docterz_taken_notice.py")}
    os.makedirs(out, exist_ok=True)
    made = []
    for k, p in src.items():
        b = open(p, "rb").read()
        if md5(b)[:8] != FROM[k]:
            sys.exit("REFUSED: %s is %s, not FROM %s" % (p, md5(b)[:8], FROM[k]))
        if b"S1181" in b:
            sys.exit("REFUSED: %s already carries S1181" % p)
        if b.count(MAIN) != 1:
            sys.exit("REFUSED: %s's __main__ line is not there exactly once" % p)
        blk = open(os.path.join(HERE, BLK[k]), "rb").read()
        new = b.replace(MAIN, b"\n" + blk.strip(b"\n") + b"\n\n" + MAIN, 1)
        with open(os.path.join(out, k), "wb") as fh:
            fh.write(new)
        made.append("%s %s" % (k, md5(new)[:8]))
    print("made " + " . ".join(made))


if __name__ == "__main__":
    main()

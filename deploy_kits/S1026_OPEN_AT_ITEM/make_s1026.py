"""make_s1026.py -- S1026_OPEN_AT_ITEM (S582, 01-Dec-2026). Builds the five TO files from their exact FROM bytes.
usage: python make_s1026.py <from_dir> <blocks_dir> <out_dir>
from_dir holds check_screens.py portal.py owner_console.py xray_photo_nudge.py xray_day_messages.py (flat). Refuses on any FROM
md5 that is not the pin, or any anchor not found exactly once. Prints the TO md5 of each."""
import hashlib
import os
import sys

FROM = {"check_screens.py": "2fafa5d43f1dc3d9edb52bdc371c63de", "portal.py": "892d5b3955e1123c187780dbd5e10d46",
        "owner_console.py": "55a3daa2bf1d5a21be16c881f886f2f4", "xray_photo_nudge.py": "c15d0f680c3a9aa53fa64732d15a8638",
        "xray_day_messages.py": "63073eefd6a2d055d750bb52b2a9edd2"}
MAIN = '\nif __name__ == "__main__":\n'
OC_OLD = 'return L("w" if n else "g", str(text), href="/finance/checks", link="Check karein")'
OC_NEW = ('return L("w" if n else "g", str(text), href="/finance/checks?go=first", link="Check karein")'
          '   # S1026: opens at the item')


def md5(b):
    return hashlib.md5(b).hexdigest()


def before_main(src, block, name):
    if src.count(MAIN) != 1:
        sys.exit("REFUSED %s: the __main__ line is not there exactly once" % name)
    i = src.index(MAIN) + 1
    return src[:i] + block + src[i:]


def main(fd, bd, od):
    raw = {}
    for n, h in FROM.items():
        with open(os.path.join(fd, n), "rb") as fh:
            raw[n] = fh.read()
        if md5(raw[n]) != h:
            sys.exit("REFUSED %s: FROM is %s, expected %s" % (n, md5(raw[n])[:8], h[:8]))

    def blk(n):
        with open(os.path.join(bd, n), "rb") as fh:
            return fh.read().decode("utf-8")
    src = {n: b.decode("utf-8") for n, b in raw.items()}
    out = {}
    cs = src["check_screens.py"]
    if not cs.endswith("\nLAB_WEEK = 14\n") or "S1026" in cs:
        sys.exit("REFUSED check_screens.py: its end is not S1023's LAB_WEEK line, or S1026 is already there")
    out["check_screens.py"] = cs + blk("check_screens.block.py")
    for n, b in (("portal.py", "portal.block.py"), ("xray_photo_nudge.py", "nudge.block.py"), ("xray_day_messages.py", "daymsg.block.py")):
        if "S1026" in src[n]:
            sys.exit("REFUSED %s: S1026 is already there" % n)
        out[n] = before_main(src[n], blk(b), n)
    oc = src["owner_console.py"]
    if oc.count(OC_OLD) != 1:
        sys.exit("REFUSED owner_console.py: the Check karein line is not there exactly once")
    out["owner_console.py"] = oc.replace(OC_OLD, OC_NEW)
    os.makedirs(od, exist_ok=True)
    for n, t in out.items():
        b = t.encode("utf-8")
        with open(os.path.join(od, n), "wb") as fh:
            fh.write(b)
        print("%s  %s" % (md5(b), n))


if __name__ == "__main__":
    main(*sys.argv[1:4])

"""make_s1054.py -- S1054_NOID_XRAY_PHOTO (S590, 01-Dec-2026; his 'ok build' 20:23): check_screens.py gains ONE appended block --
a no-ID X-ray parchi's photo of the same name settles itself; not certain = the parchi on top of the photo card, one tap.
usage: python make_s1054.py <from_dir (flat)> <blocks_dir> <out_dir>"""
import hashlib, os, sys
FROM = {"check_screens.py": "0903ee345b45d5b07dc28e60d7213598"}


def main(fd, bd, od):
    os.makedirs(od, exist_ok=True)
    for n, h in FROM.items():
        with open(os.path.join(fd, n), "rb") as fh:
            b = fh.read()
        if hashlib.md5(b).hexdigest() != h:
            sys.exit("REFUSED %s: FROM is %s, expected %s" % (n, hashlib.md5(b).hexdigest()[:8], h[:8]))
        s = b.decode("utf-8")
        if "S1054" in s or not s.endswith("\n"):
            sys.exit("REFUSED %s: S1054 already there" % n)
        with open(os.path.join(bd, n.replace(".py", ".block.py")), encoding="utf-8") as fh:
            s += fh.read()
        with open(os.path.join(od, n), "wb") as fh:
            fh.write(s.encode("utf-8"))
        print("made %s %s" % (n, hashlib.md5(s.encode("utf-8")).hexdigest()[:8]))


if __name__ == "__main__":
    main(*sys.argv[1:4])

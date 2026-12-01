"""make_s1049.py -- S1049_COMPACT_CARDS (S588, 01-Dec-2026): records.py = its exact FROM bytes + its block.
usage: python make_s1049.py <from_dir (flat)> <blocks_dir> <out_dir>"""
import hashlib, os, sys
FROM = {"records.py": "be46edc52e7cb11b614084b861f26f2e"}
def main(fd, bd, od):
    os.makedirs(od, exist_ok=True)
    for n, h in FROM.items():
        with open(os.path.join(fd, n), "rb") as fh:
            b = fh.read()
        if hashlib.md5(b).hexdigest() != h:
            sys.exit("REFUSED %s: FROM is %s, expected %s" % (n, hashlib.md5(b).hexdigest()[:8], h[:8]))
        s = b.decode("utf-8")
        if "S1049" in s or not s.endswith("\n") or '\nif __name__ == "__main__":' in s:
            sys.exit("REFUSED %s: S1049 already there, or a __main__ block" % n)
        with open(os.path.join(bd, n.replace(".py", ".block.py")), "rb") as fh:
            t = (s + fh.read().decode("utf-8")).encode("utf-8")
        with open(os.path.join(od, n), "wb") as fh:
            fh.write(t)
        print("%s  %s" % (hashlib.md5(t).hexdigest(), n))
if __name__ == "__main__":
    main(*sys.argv[1:4])

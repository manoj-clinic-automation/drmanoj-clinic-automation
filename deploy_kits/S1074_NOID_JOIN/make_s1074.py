"""make_s1074.py -- S1074_NOID_JOIN (S598, 02-Dec-2026): day_check.py = its exact FROM bytes + one appended block.
usage: python make_s1074.py <from_dir (flat)> <blocks_dir> <out_dir>"""
import hashlib, os, sys
FROM = {"day_check.py": "999f6abe3fc79c27f115e8b2d29fb0a7"}
NEED = ("\ndef check_day(con, d):                                   # noqa: F811 -- S1034", "\ndef _counts(cards):", "\ndef _s962_items(con, slip_id):",
        "\nSEC_EN = {", "\nSEC_HI = {")


def main(fd, bd, od):
    os.makedirs(od, exist_ok=True)
    for n, h in FROM.items():
        with open(os.path.join(fd, n), "rb") as fh:
            b = fh.read()
        if hashlib.md5(b).hexdigest() != h:
            sys.exit("REFUSED %s: FROM is %s, expected %s" % (n, hashlib.md5(b).hexdigest()[:8], h[:8]))
        s = b.decode("utf-8")
        if "S1074" in s:
            sys.exit("REFUSED %s: S1074 already there" % n)
        if not s.endswith("\n") or '\nif __name__ == "__main__":' in s:
            sys.exit("REFUSED %s: no final newline, or a __main__ block" % n)
        for need in NEED:
            if s.count(need) != 1:
                sys.exit("REFUSED %s: %r is not there exactly once" % (n, need.strip()[:40]))
        with open(os.path.join(bd, n.replace(".py", ".block.py")), "rb") as fh:
            s = s + fh.read().decode("utf-8")
        t = s.encode("utf-8")
        with open(os.path.join(od, n), "wb") as fh:
            fh.write(t)
        print("%s  %s" % (hashlib.md5(t).hexdigest(), n))


if __name__ == "__main__":
    main(*sys.argv[1:4])

"""make_s1036.py -- S1036_SMALL_FIXES (S584, 01-Dec-2026): each changed file from its exact FROM bytes.
  day_check.py, slip_log.py  = FROM + blocks/<name>.block.py (appended)
  xray_day_messages.py       = FROM with blocks/xray_day_messages.block.py put just before its __main__ guard (F-1886)
  xray_settle.py             = FROM with settle_edits.EDITS (exact anchors, each once)
usage: python make_s1036.py <from_dir (flat)> <kit_dir> <out_dir>"""
import hashlib, os, sys
FROM = ("day_check.py", "slip_log.py", "xray_day_messages.py", "xray_settle.py")   # their pins: FROM_PINS.md5
GUARD = '\nif __name__ == "__main__":\n'


def main(fd, kd, od):
    sys.path.insert(0, kd)
    import settle_edits                                   # noqa: E402
    os.makedirs(od, exist_ok=True)
    pins = dict(l.split()[::-1] for l in open(os.path.join(kd, "FROM_PINS.md5")).read().split("\n") if l.strip())
    for n in FROM:
        b = open(os.path.join(fd, n), "rb").read()
        h = pins.get(n, "")
        if hashlib.md5(b).hexdigest() != h:
            sys.exit("REFUSED %s: FROM is %s, expected %s" % (n, hashlib.md5(b).hexdigest()[:8], h[:8]))
        s = b.decode("utf-8")
        if "S1036" in s:
            sys.exit("REFUSED %s: S1036 already there" % n)
        if n in ("day_check.py", "slip_log.py"):
            if not s.endswith("\n") or GUARD in s:
                sys.exit("REFUSED %s: no final newline, or a __main__ guard" % n)
            s = s + open(os.path.join(kd, "blocks", n.replace(".py", ".block.py")), "rb").read().decode("utf-8")
        elif n == "xray_day_messages.py":
            if s.count(GUARD) != 1:
                sys.exit("REFUSED %s: the __main__ guard is not there once" % n)
            k = s.index(GUARD) + 1
            s = s[:k] + open(os.path.join(kd, "blocks", "xray_day_messages.block.py"), "rb").read().decode("utf-8") + s[k:]
        else:
            for a, z in settle_edits.EDITS:
                if s.count(a) != 1:
                    sys.exit("REFUSED xray_settle.py: an anchor is not there exactly once")
                s = s.replace(a, z)
        t = s.encode("utf-8")
        open(os.path.join(od, n), "wb").write(t)
        print("%s  %s" % (hashlib.md5(t).hexdigest(), n))


if __name__ == "__main__":
    main(*sys.argv[1:4])

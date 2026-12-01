"""make_s1051.py -- S1051_XRAY_ONLY_EVERYWHERE (S588, 01-Dec-2026; his 18:34 "fix here if possible"): the answer 'Sirf X-ray --
Docterz mein nahi' (record_check answer 'xray_only', S1049) closes the X-ray everywhere 'X-ray nahi hua' already does.
  slip_log.py         : one appended block (Report baaki's list, its count, the evening message's total)
  xray_photo_nudge.py : one block placed just before its __main__ guard (the 3 pm / 6 pm nudge counts)
  check_screens.py    : two exact edits (Shavez's date strip and the 'no photo' list read 'xray_only' like 'not_done')
usage: python make_s1051.py <from_dir (flat)> <blocks_dir> <out_dir>"""
import hashlib, os, sys
FROM = {"slip_log.py": "aa91afee17b9333f090f5f6b47cb057d", "xray_photo_nudge.py": "056c0acb4189c57bbf688c4a9711a79f",
        "check_screens.py": "b8f86fa37693f5d309211e9e1805d1ab"}
CS_EDITS = [
    ('        if xm.state(d_, cid) in ("filed", "filing") or (a and a["answer"] == "not_done"):\n',
     '        if xm.state(d_, cid) in ("filed", "filing") or (a and a["answer"] in ("not_done", "xray_only")):   # S1051\n'),
    ('        if a and a["answer"] == "not_done":\n            return "notdone"\n',
     '        if a and a["answer"] in ("not_done", "xray_only"):   # S1051: \'Sirf X-ray\' is a closed day too\n            return "notdone"\n'),
]
GUARD = '\nif __name__ == "__main__":\n'
def main(fd, bd, od):
    os.makedirs(od, exist_ok=True)
    for n, h in FROM.items():
        with open(os.path.join(fd, n), "rb") as fh:
            b = fh.read()
        if hashlib.md5(b).hexdigest() != h:
            sys.exit("REFUSED %s: FROM is %s, expected %s" % (n, hashlib.md5(b).hexdigest()[:8], h[:8]))
        s = b.decode("utf-8")
        if "S1051" in s or not s.endswith("\n"):
            sys.exit("REFUSED %s: S1051 already there" % n)
        if n == "check_screens.py":
            for a, r in CS_EDITS:
                if s.count(a) != 1:
                    sys.exit("REFUSED %s: an anchor occurs %d times" % (n, s.count(a)))
                s = s.replace(a, r)
        else:
            with open(os.path.join(bd, n.replace(".py", ".block.py")), "rb") as fh:
                blk = fh.read().decode("utf-8")
            if n == "xray_photo_nudge.py":
                if s.count(GUARD) != 1:
                    sys.exit("REFUSED %s: the __main__ guard occurs %d times" % (n, s.count(GUARD)))
                i = s.index(GUARD)
                s = s[:i] + blk + s[i:]
            else:
                if '\nif __name__ == "__main__":' in s:
                    sys.exit("REFUSED %s: a __main__ block" % n)
                s = s + blk
        t = s.encode("utf-8")
        with open(os.path.join(od, n), "wb") as fh:
            fh.write(t)
        print("%s  %s" % (hashlib.md5(t).hexdigest(), n))
if __name__ == "__main__":
    main(*sys.argv[1:4])

"""make_s1071.py -- S1071_PHYSIO_IN_RECORD (S598, 02-Dec-2026): patient_events.py and records.py = their exact FROM bytes + one appended
block each. usage: python make_s1071.py <from_dir (flat)> <blocks_dir> <out_dir>"""
import hashlib, os, sys
FROM = {"patient_events.py": "5c77bf969648cc2534d1be985786ccc0", "records.py": "f402a4ec94c2396a4b0d9e94dfd242a8"}
NEED = {"patient_events.py": ("\ndef events(con, cid, unit=\"medical\"):", "\nORDER = {", "\ndef _mode(m):", "\ndef _plural(n, word):"),
        "records.py": ("\ndef _patient_html(con, cid):", '<div class="chips">')}


def main(fd, bd, od):
    os.makedirs(od, exist_ok=True)
    for n, h in FROM.items():
        with open(os.path.join(fd, n), "rb") as fh:
            b = fh.read()
        if hashlib.md5(b).hexdigest() != h:
            sys.exit("REFUSED %s: FROM is %s, expected %s" % (n, hashlib.md5(b).hexdigest()[:8], h[:8]))
        s = b.decode("utf-8")
        if "S1071" in s:
            sys.exit("REFUSED %s: S1071 already there" % n)
        if not s.endswith("\n") or '\nif __name__ == "__main__":' in s:
            sys.exit("REFUSED %s: no final newline, or a __main__ block" % n)
        for need in NEED[n]:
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

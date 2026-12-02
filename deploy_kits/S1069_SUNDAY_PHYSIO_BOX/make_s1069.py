"""make_s1069.py -- S1069_SUNDAY_PHYSIO_BOX (S598, 02-Dec-2026): clinic_register.py = its exact FROM bytes + one appended block.
usage: python make_s1069.py <from_dir (flat)> <blocks_dir> <out_dir>"""
import hashlib, os, sys
FROM = {"clinic_register.py": "7a3a0eb703447ef64dd1c91384d96dad"}


def main(fd, bd, od):
    os.makedirs(od, exist_ok=True)
    for n, h in FROM.items():
        with open(os.path.join(fd, n), "rb") as fh:
            b = fh.read()
        if hashlib.md5(b).hexdigest() != h:
            sys.exit("REFUSED %s: FROM is %s, expected %s" % (n, hashlib.md5(b).hexdigest()[:8], h[:8]))
        s = b.decode("utf-8")
        if "S1069" in s:
            sys.exit("REFUSED %s: S1069 already there" % n)
        if not s.endswith("\n") or '\nif __name__ == "__main__":' in s:
            sys.exit("REFUSED %s: no final newline, or a __main__ block" % n)
        for need in ("\ndef _card_html(con, date, u, msg):", "\ndef expected_cash_p(con, d):", "\ndef physio_row(con, d):",
                     "\ndef register_row(con, d):", '\n@bp.route("/finance/clinic/register/<date>", methods=["GET", "POST"])\ndef register_card(date):'):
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

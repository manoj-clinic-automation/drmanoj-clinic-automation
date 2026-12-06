"""make_s1105 -- kit S1105_GSTR4_APRIL (the parent, S606, 06-Dec-2026). Remakes packs.py from the LIVE bytes (S1103's TO): ONE exact,
counted edit -- GSTR-4's daily reminders (Hemant's WhatsApp + the owner's) start on 07-Apr after the year, not 07-Jun; the due date
(30-Jun) unchanged. packs.html is S1103's, unchanged (carried so the installer's pair stays whole). No patient data.
THE OWNER, 07:27 IST 06-Dec: 'GSTR 4 annual - reminders to start from 7th April'.
Usage: make_s1105.py <live packs.py> <live packs.html> <outdir>"""
import hashlib
import os
import sys

FROM = {"packs.py": "f74b4e6f", "packs.html": "7701c4e3"}
OLD = 'opens="%d-04-01" % (fy + 1), start="%d-06-07" % (fy + 1),'
NEW = 'opens="%d-04-01" % (fy + 1), start="%d-04-07" % (fy + 1),   # S1105: from 07-Apr (his word 07:27 06-Dec)'


def main():
    src_py, src_html, out = sys.argv[1], sys.argv[2], sys.argv[3]
    b = {"packs.py": open(src_py, "rb").read(), "packs.html": open(src_html, "rb").read()}
    for f, pin in FROM.items():
        h = hashlib.md5(b[f]).hexdigest()
        if not h.startswith(pin):
            sys.exit("REFUSED: %s is %s, not %s" % (f, h[:8], pin))
    s = b["packs.py"].decode("utf-8")
    if s.count(OLD) != 1:
        sys.exit("REFUSED: the GSTR-4 start line found %d times, not once" % s.count(OLD))
    s = s.replace(OLD, NEW)
    os.makedirs(out, exist_ok=True)
    open(os.path.join(out, "packs.py"), "wb").write(s.encode("utf-8"))
    open(os.path.join(out, "packs.html"), "wb").write(b["packs.html"])
    print("REMADE packs.py %s . packs.html %s" % (hashlib.md5(s.encode("utf-8")).hexdigest()[:8], hashlib.md5(b["packs.html"]).hexdigest()[:8]))


if __name__ == "__main__":
    main()

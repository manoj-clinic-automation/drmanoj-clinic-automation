#!/usr/bin/env python3
"""make_s1289.py -- S1289_PACKS_WA_LINES (the parent, S693, 13-Dec-2026): remakes the TO files from the live FROM bytes.
  packs.py   a06dd265 : block_s1289.py appended at the end (one block; nothing above it changed).
  packs.html 7701c4e3 : three insertions, each anchor found exactly once -- the WhatsApp card after the GST card; s1289Load() beside
                        s1103Load() in load(); the card's script (html_s1289.txt) before 'remember();'.
Usage: make_s1289.py <live packs.py> <live packs.html> <out dir>"""
import hashlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PIN = {"packs.py": "a06dd265", "packs.html": "7701c4e3"}
GST_CARD = ('<details class="sec" id="d_gst" open><summary>Sanjeevni GST — CMP-08 and GSTR-4 <span class="sm">Hemant Maurya and you are '
            'reminded every day from the 7th of the due month until it is marked done</span></summary><div class="in"><div id="gst">loading…</div></div></details>\n')
WA_CARD = ('<!-- S1289: WhatsApp from the reception phone -- the accountants when the pack is emailed; Vikrant (Yes Bank) and Shadab (ICICI) '
           'on the 1st -->\n<details class="sec" id="d_wa" open><summary>WhatsApp from the reception phone <span class="sm">the accountants '
           'when the pack is emailed · Vikrant (Yes Bank) and Shadab (ICICI) on the 1st for last month\'s statements</span></summary>'
           '<div class="in"><div id="wa">loading…</div></div></details>\n')
LOAD = "s1100Load(j.month); s1103Load();   /* S1099"
LOAD_TO = "s1100Load(j.month); s1103Load(); s1289Load();   /* S1289 . S1099"
REMEMBER = "\nremember();\nload();\n"


def rd(path, name):
    b = open(path, "rb").read()
    h = hashlib.md5(b).hexdigest()[:8]
    if h != PIN[name]:
        sys.exit("REFUSED: %s is %s, not FROM %s" % (name, h, PIN[name]))
    return b.decode("utf-8")


def main():
    if len(sys.argv) != 4:
        sys.exit("usage: make_s1289.py <live packs.py> <live packs.html> <out dir>")
    py = rd(sys.argv[1], "packs.py")
    if "S1289" in py:
        sys.exit("REFUSED: packs.py already carries S1289")
    if not py.endswith("\n"):
        sys.exit("REFUSED: packs.py does not end with a newline")
    for need in ("\ndef send_pack(con, u, month):", "\ndef _db_path(con):", "\ndef _prev_month(ym):", "\ndef _month_name(ym):",
                 "\ndef _owner():", "\ndef _setting(con, key, default=\"\"):", "\nbp = Blueprint(\"packs\", __name__)"):
        if need not in py:
            sys.exit("REFUSED: packs.py has no %r" % need.strip())
    blk = "\n\n" + open(os.path.join(HERE, "block_s1289.py"), encoding="utf-8").read().lstrip("\n")
    if not blk.startswith("\n\n# ---") or "S1289" not in blk:
        sys.exit("REFUSED: block_s1289.py is not the kit's block")
    py = py + blk
    ht = rd(sys.argv[2], "packs.html")
    if "S1289" in ht:
        sys.exit("REFUSED: packs.html already carries S1289")
    for a in (GST_CARD, LOAD, REMEMBER):
        if ht.count(a) != 1:
            sys.exit("REFUSED: a packs.html anchor is found %d times: %r" % (ht.count(a), a[:60]))
    js = open(os.path.join(HERE, "html_s1289.txt"), encoding="utf-8").read()
    if "s1289Load" not in js:
        sys.exit("REFUSED: html_s1289.txt is not the kit's script")
    ht = ht.replace(GST_CARD, GST_CARD + WA_CARD, 1).replace(LOAD, LOAD_TO, 1).replace(REMEMBER, "\n" + js.rstrip("\n") + REMEMBER, 1)
    out = sys.argv[3]
    os.makedirs(out, exist_ok=True)
    for n, t in (("packs.py", py), ("packs.html", ht)):
        with open(os.path.join(out, n), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(t)
    print("made packs.py %s packs.html %s" % tuple(hashlib.md5(open(os.path.join(out, n), "rb").read()).hexdigest()[:8] for n in ("packs.py", "packs.html")))


if __name__ == "__main__":
    main()

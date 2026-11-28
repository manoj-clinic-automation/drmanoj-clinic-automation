#!/usr/bin/env python3
"""make_s981.py -- kit S981_FILM_DAILY_TABLE (the parent, S545, 28-Nov-2026; his ask 19:28: "for consumption it should be a daily
table format, showing opening, day's consumption, expected and actual films the next morning"; his fact 19:28 "a box can only be
loaded when the film count goes to 0"). Remakes /root/finance/xray_film.py from its FROM (S980's TO). Usage: make_s981.py FROM OUT."""
import hashlib, os, sys
FROM = {"xray_film.py": "a5690a40cf10ca296c7d58915ec4ec18"}
HERE = os.path.dirname(os.path.abspath(__file__))


def rep(t, old, new):
    if t.count(old) != 1:
        sys.exit("REFUSED: anchor found %d times: %r" % (t.count(old), old[:80]))
    return t.replace(old, new, 1)


def make(t):
    t = rep(t, "     exists. A rise saved by staff from a last count above load.max_left is told to him once (his phone, his devices only).\n",
            "     exists. A rise saved by staff from a last count above load.max_left is told to him once (his phone, his devices only).\n"
            "     S981 (28-Nov-2026, his ask 19:28): the log page carries the DAILY FILM TABLE, one per size -- opening . billed . expected\n"
            "     next morning . actual next morning . films used . difference = used - billed (the log's own gap and sign); a box goes in\n"
            "     only at 0, so a new box adds 150 to the expected only when the billed films run past the old box.\n")
    t = rep(t, "\ndef _contacts_card(con, lang, own):\n", "\n" + open(os.path.join(HERE, "s981_block.txt"), encoding="utf-8").read())
    t = rep(t, "    out.append(_contacts_card(con, lang, own))\n",
            "    out.append(_s981_daily(con, today, ym, lang))                     # S981: the daily film table, one per size\n"
            "    out.append(_contacts_card(con, lang, own))\n")
    t = rep(t, '"Naya box (machine se pata chala):" if hi else "Last new box (naya box, machine se pata chala):",',
            '"Naya box (machine se pata chala):" if hi else "Last new box found at the count of",   # S981: his words, English')
    t = rep(t, '''                            + "".join(" <span class='sm'>· %s: naya box (machine se pata chala)</span>" % SIZE_LABEL[z] for z in SIZE_KEYS if s["load"][z])''',
            '''                            + "".join(" <span class='sm'>· %s: %s</span>" % (SIZE_LABEL[z], "naya box (machine se pata chala)" if hi else
                                      "new box found at this count (it went in when the old one reached 0)") for z in SIZE_KEYS if s["load"][z])''')
    return t


def main():
    src, dst = sys.argv[1], sys.argv[2]
    os.makedirs(dst, exist_ok=True)
    for n, want in FROM.items():
        b = open(os.path.join(src, n), "rb").read()
        if hashlib.md5(b).hexdigest() != want:
            sys.exit("REFUSED: %s is %s, not %s" % (n, hashlib.md5(b).hexdigest()[:8], want[:8]))
        t2 = make(b.decode("utf-8"))
        open(os.path.join(dst, n), "w", encoding="utf-8", newline="\n").write(t2)
        print("MADE %s %s" % (n, hashlib.md5(t2.encode("utf-8")).hexdigest()))


if __name__ == "__main__":
    main()

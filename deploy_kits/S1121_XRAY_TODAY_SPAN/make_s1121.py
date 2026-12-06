#!/usr/bin/env python3
"""make_s1121.py -- S1121_XRAY_TODAY_SPAN (the parent, S626, 06-Dec-2026): F-2018.

X-rays > Today, the month card: 'Films on the slips' and 'X-rays' were counted from the 1st while 'Used by the machine' is counted
only from the first morning count of the month -- 1-3 Dec against 2-3 Dec. Two exact edits in _month_card: the card's days, the
X-rays and the films on the slips all run over the machine's own mornings (the spans that start this month, the same spans the gap
is worked from); the note says the machine was first counted that morning. Nothing else changes.

Usage: make_s1121.py <live xray_place.py> <out dir>      -> <out dir>/xray_place.py
Refuses unless the input is exactly FROM (1456d932) and each edit's old text occurs exactly once."""
import hashlib
import os
import sys

FROM = "1456d93226e75567c76c3a0fabb9d282"

EDITS = [
    # 1 -- the card's days and the X-rays over the machine's own mornings
    ('    out.append(_cardh("cal", "%s &middot; %s TO %s" % (mon, _esc(_day_words(f0).upper()), _esc(_day_words(d1).upper())),\n'
     '                      cls="xp-mo"))\n'
     '    n, sl1 = _xr_counts(con, CL, f0, d1)\n',
     '    d0 = max(p0, f0)                                                    # S1121 (F-2018): the machine\'s own first morning\n'
     '    out.append(_cardh("cal", "%s &middot; %s TO %s" % (mon, _esc(_day_words(d0).upper()), _esc(_day_words(d1).upper())),\n'
     '                      cls="xp-mo"))\n'
     '    n, sl1 = _xr_counts(con, CL, d0, d1)                                # S1121: X-rays and slips over the machine\'s mornings\n'),
    # 3 -- the note
    ('        notes.append("From %s, the first morning counted this month &mdash; the machine is counted only from then (films on the "\n'
     '                     "slips from then: %d)." % (_esc(_day_words(p0)), span_sl))\n',
     '        notes.append("The machine was first counted on %s, so all three figures start that morning; X-rays outside these "\n'
     '                     "days are in %s so far, below." % (_esc(_day_words(p0)), _esc(MONTHS[today.month - 1])))   # S1121\n'),
]


def main():
    if len(sys.argv) != 3:
        sys.exit("usage: make_s1121.py <live xray_place.py> <out dir>")
    src, outd = sys.argv[1], sys.argv[2]
    b = open(src, "rb").read()
    h = hashlib.md5(b).hexdigest()
    if h != FROM:
        sys.exit("REFUSED: %s is %s, not FROM %s" % (src, h[:8], FROM[:8]))
    t = b.decode("utf-8")
    for i, (old, new) in enumerate(EDITS, 1):
        n = t.count(old)
        if n != 1:
            sys.exit("REFUSED: edit %d's old text occurs %d times (must be 1)" % (i, n))
        t = t.replace(old, new, 1)
    os.makedirs(outd, exist_ok=True)
    out = os.path.join(outd, "xray_place.py")
    with open(out, "wb") as fh:
        fh.write(t.encode("utf-8"))
    print("made %s %s (2 edits)" % (out, hashlib.md5(t.encode("utf-8")).hexdigest()[:8]))


if __name__ == "__main__":
    main()

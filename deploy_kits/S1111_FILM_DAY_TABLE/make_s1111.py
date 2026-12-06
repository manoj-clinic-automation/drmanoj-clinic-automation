#!/usr/bin/env python3
"""make_s1111.py -- S1111_FILM_DAY_TABLE (the parent, S622, 06-Dec-2026): remakes the three TO files from the LIVE bytes.
Usage: make_s1111.py <live xray_film.py> <live xray_place.py> <live clinic_lists.py> <live xray_noslip.py> <out dir>
xray_film.py: + one appended block (blk_film.py). xray_place.py: three exact edits (_month_card / _month_so_far take spans that start
this month) + one appended block (blk_place.py). clinic_lists.py: one exact edit (the X-ray day line) + one appended block. xray_noslip.py: one exact edit (card B net of his wastage). Each
exact edit must match once, else nothing is written."""
import hashlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FROM = {"xray_film.py": "75daa7b7", "xray_place.py": "57c9fe9e", "clinic_lists.py": "b6a0e88a", "xray_noslip.py": "7539343a"}
NOSLIP_EDITS = [
    ('    over = sum(max(0, int(x["machine"].get(k) or 0) - int(x["slips"].get(k) or 0)) for k in x["machine"])\n',
     '    over = sum(max(0, int(x["machine"].get(k) or 0) - int(x["slips"].get(k) or 0) - int((x.get("waste") or {}).get(k) or 0))\n'
     '               for k in x["machine"])                         # S1111: the films Dr Manoj wrote off are never asked about\n'),
    ('    return dict(key=key, p=x["p"], end=x["end"], q=x["q"], used=used, slips=on, free=free, extra=extra)\n',
     '    return dict(key=key, p=x["p"], end=x["end"], q=x["q"], used=used, slips=on, free=free, extra=extra,\n                waste=sum(int(v or 0) for v in (x.get("waste") or {}).values()))       # S1111\n'),
    ('               "Subah ki film ginti se: %d film lagi · X-ray parchi + Free X-ray %d") % (B["used"], B["slips"] + B["free"]))\n',
     '               "Subah ki film ginti se: %d film lagi · X-ray parchi + Free X-ray %d") % (B["used"], B["slips"] + B["free"])\n              + (((" · wasted (Dr Manoj) %d" if eng else " · kharab film (Dr Manoj) %d") % B["waste"]) if B.get("waste") else ""))  # S1111\n'),
]
PLACE_EDITS = [
    ('    ms = [x for x in sp if x["end"][:7] == ym]\n',
     '    ms = [x for x in sp if x["p"][:7] == ym]                          # S1111 (K3d): only spans that START this month\n'
     '    st_ = [x for x in sp if x["p"] < f0 <= x["end"]]                    # S1111: a span across the 1st -- its own line\n'),
    ('        out.append("<p class=\'xp-s\'>%s</p></section>" % " ".join(notes))\n',
     '        out.append("<p class=\'xp-s\'>%s</p>%s</section>" % (" ".join(notes), _s1111_card_extra(con, today, st_)))\n'),
    ('    out.append("</section>")\n    return "".join(out)\n\n\ndef _needs(',
     '    out.append(_s1111_card_extra(con, today, st_))                       # S1111\n    out.append("</section>")\n'
     '    return "".join(out)\n\n\ndef _needs('),
    ('        if x["end"][:7] == ym:\n', '        if x["p"][:7] == ym:                                          # S1111 (K3d)\n'),
    ('                                                                              for k in XF.SIZE_KEYS)))\n    try:\n'
     '        cells.append(("Days with a gap", "%d" % XF.month_log(con, ym, today)["gapdays"]))\n',
     '                                                                              for k in XF.SIZE_KEYS)\n'
     '                  + _s1111_wasted_cell(con, today)))                     # S1111: his wasted films beside them\n    try:\n'
     '        cells.append(("Days with a gap", "%d" % XF.s1111_gapdays(con, ym, today)))          # S1111 (K3d)\n'),
]
LISTS_EDITS = [
    ('        body.append("<tr class=\'dh\'><td colspan=\'%d\'><b>%s</b> · %d %s%s%s <span class=\'chip\'>%s</span></td></tr>" % (\n'
     '            len(th), ddm(day), len(es), word, "" if len(es) == 1 else "s", chips, rs(sum(e["amount_p"] for e in es))))\n',
     '        body.append("<tr class=\'dh\'><td colspan=\'%d\'><b>%s</b> · %d %s%s%s <span class=\'chip\'>%s</span>%s</td></tr>" % (\n'
     '            len(th), ddm(day), len(es), word, "" if len(es) == 1 else "s", chips, rs(sum(e["amount_p"] for e in es)),\n'
     '            _s1111_dayx(con, day) if xr else ""))                          # S1111 (K3b): wasted + the machine\'s morning reading\n'),
]


def md5(b):
    return hashlib.md5(b).hexdigest()


def edit(text, edits, name):
    for old, new in edits:
        n = text.count(old)
        if n != 1:
            sys.exit("make_s1111: %s: an exact edit matches %d times, not once -- nothing written" % (name, n))
        text = text.replace(old, new, 1)
    return text


def block(name):
    with open(os.path.join(HERE, name), encoding="utf-8") as fh:
        return fh.read()


def main(film, place, lists, noslip, out):
    src = {}
    for path, name in ((film, "xray_film.py"), (place, "xray_place.py"), (lists, "clinic_lists.py"), (noslip, "xray_noslip.py")):
        with open(path, "rb") as fh:
            b = fh.read()
        if md5(b)[:8] != FROM[name]:
            sys.exit("make_s1111: %s is %s, not %s -- nothing written" % (name, md5(b)[:8], FROM[name]))
        src[name] = b.decode("utf-8")
    if "S1111" in "".join(src.values()):
        sys.exit("make_s1111: S1111 is already in a live file -- nothing written")
    new = {"xray_film.py": src["xray_film.py"].rstrip("\n") + "\n" + block("blk_film.py"),
           "xray_place.py": edit(src["xray_place.py"], PLACE_EDITS, "xray_place.py").rstrip("\n") + "\n" + block("blk_place.py"),
           "clinic_lists.py": edit(src["clinic_lists.py"], LISTS_EDITS, "clinic_lists.py").rstrip("\n") + "\n" + block("blk_lists.py"),
           "xray_noslip.py": edit(src["xray_noslip.py"], NOSLIP_EDITS, "xray_noslip.py")}
    os.makedirs(out, exist_ok=True)
    for name, text in new.items():
        with open(os.path.join(out, name), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
    print("made %s in %s" % (" . ".join(sorted(new)), out))


if __name__ == "__main__":
    if len(sys.argv) != 6:
        sys.exit(__doc__)
    main(*sys.argv[1:])

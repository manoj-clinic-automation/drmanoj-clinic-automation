#!/usr/bin/env python3
"""make_s1246.py -- S1246_GOTO_YOURS_ONLY (Scan App S683, 13-Dec-2026; his word 07:54 IST: 'licenses and agreement link in go to all shift
to 5 - yours only section'). Two counted edits on the LIVE files (md5-pinned); refuses on a wrong pin or an anchor not found exactly once.
  licences.py f8a13269  : for the owner, 'Licences & agreements' goes into Go to's group 5 (Yours only); a manager's link (while lic.on is ON)
                          stays in group 4, as today (5 is not his).
  staff_jobs.py 2ea4b7a1: 'Sukhveer's jobs' (the owner only) into group 5 (Yours only).
    python3 -B make_s1246.py <from folder> <out folder>"""
import hashlib, os, sys
SRC, DST = sys.argv[1], sys.argv[2]
EDITS = {
    "licences.py": ("f8a13269",
                    '                if not put and title.strip()[:1] == "4":\n',
                    '                if not put and title.strip()[:1] == ("5" if AR._s559_role(u) == "owner" else "4"):   # S1246: his in 5 . Yours only\n'),
    "staff_jobs.py": ("2ea4b7a1",
                      '                if not put and title.strip()[:1] == "4":\n',
                      '                if not put and title.strip()[:1] == "5":                         # S1246: 5 . Yours only (his word 07:54 13-Dec)\n'),
}
for name, (pin, a, b) in EDITS.items():
    raw = open(os.path.join(SRC, name), "rb").read()
    h = hashlib.md5(raw).hexdigest()[:8]
    if h != pin:
        sys.exit("REFUSED: %s is %s, not the pinned %s" % (name, h, pin))
    t = raw.decode("utf-8")
    if t.count(a) != 1:
        sys.exit("REFUSED: %s anchor found %d times" % (name, t.count(a)))
    t = t.replace(a, b, 1)
    os.makedirs(DST, exist_ok=True)
    open(os.path.join(DST, name), "w", encoding="utf-8", newline="").write(t)
    print("made %s: %s -> %s (1 edit)" % (name, pin, hashlib.md5(t.encode("utf-8")).hexdigest()[:8]))

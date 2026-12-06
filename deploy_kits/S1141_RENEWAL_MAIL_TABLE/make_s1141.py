#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_s1141.py -- S1141_RENEWAL_MAIL_TABLE: exact, counted edits on renewals_one.py's FROM bytes (4c8bd090, S1140 TO, built at S637)
-> the TO file. V5 of S624_VEHICLES_RENEWALS_PLAN.

    python3 -B make_s1141.py <from dir (the live assetapp)> <to dir>

E1 api_due's answer also carries html=mail_html(db, items); E2 the block (block_s1141_renewals.py) inserted ONCE before the CLI.
"""
import hashlib, os, sys

FROM, TO = sys.argv[1], sys.argv[2]
HERE = os.path.dirname(os.path.abspath(__file__))
PIN = "4c8bd0905e4bf63e9a34ae47ef41bd04"
raw = open(os.path.join(FROM, "renewals_one.py"), "rb").read()
if hashlib.md5(raw).hexdigest() != PIN:
    sys.exit("STOP: renewals_one.py is %s, not its FROM pin %s" % (hashlib.md5(raw).hexdigest()[:8], PIN[:8]))
s = raw.decode("utf-8")
blk = open(os.path.join(HERE, "block_s1141_renewals.py"), encoding="utf-8").read()
if blk.count("S1141_RENEWAL_MAIL_TABLE") != 1:
    sys.exit("STOP: block_s1141_renewals.py is not the kit's block")
EDITS = [
    ("    return jsonify(ok=True, today=today().isoformat(), items=items, nag_now=nag_now, subject=subject, text=text,\n"
     "                   ids_to_mark=[x[\"id\"] for x in items if x[\"nag_today\"]])\n",
     "    return jsonify(ok=True, today=today().isoformat(), items=items, nag_now=nag_now, subject=subject, text=text,\n"
     "                   html=mail_html(db, items),                                        # S1141: the table (V5)\n"
     "                   ids_to_mark=[x[\"id\"] for x in items if x[\"nag_today\"]])\n"),
    ("\n\n# ------------------------------------------------------------------------------------------------------------- CLI\n", None),
]
for old, new in EDITS:
    n = s.count(old)
    if n != 1:
        sys.exit("STOP: anchor found %d times: %r" % (n, old[:70]))
    if new is None:
        new = blk.rstrip("\n") + "\n" + old
    s = s.replace(old, new, 1)
os.makedirs(TO, exist_ok=True)
open(os.path.join(TO, "renewals_one.py"), "wb").write(s.encode("utf-8"))
print("renewals_one.py %s -> %s (%d edits)" % (PIN[:8], hashlib.md5(s.encode("utf-8")).hexdigest()[:8], len(EDITS)))

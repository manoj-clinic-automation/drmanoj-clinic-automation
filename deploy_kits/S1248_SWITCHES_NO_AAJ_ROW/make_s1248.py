#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_s1248.py -- S1248_SWITCHES_NO_AAJ_ROW (Scan App S683, 13-Dec-2026; his 08:31: the card's link "led to this page where I cannot
find any switch"). ONE counted edit on the LIVE switches.py (d861dbef): the finance group's "Sukhveer's morning-list line" row out -- that
line is already ON on his panel and is governed by "Sukhveer's jobs" (sj.on) on the same card; FIX = "S1248" added.
    python3 -B make_s1248.py <from folder> <out folder>"""
import hashlib, os, sys

SRC, DST = sys.argv[1], sys.argv[2]
PIN = "d861dbef"
OLD = ('            "https://followup.dr-manoj.in/finance/monthjobs/gaadiyan", "mj"),\n'
       '           ("", "Sukhveer\'s morning-list line (महीने के काम)", '
       '"On his Aaj ka kaam panel: switched on there, line by line.",\n'
       '            "https://followup.dr-manoj.in/finance/aaj?as=sukhveer", ""))\n')
NEW = ('            "https://followup.dr-manoj.in/finance/monthjobs/gaadiyan", "mj"),)\n'
       'FIX = "S1248"                                                         # S1248: Sukhveer\'s list line is governed by sj.on above\n')
raw = open(os.path.join(SRC, "switches.py"), "rb").read()
if hashlib.md5(raw).hexdigest()[:8] != PIN:
    sys.exit("REFUSED: switches.py is %s, not the pinned %s" % (hashlib.md5(raw).hexdigest()[:8], PIN))
t = raw.decode("utf-8")
if t.count(OLD) != 1:
    sys.exit("REFUSED: the anchor is found %d times" % t.count(OLD))
t = t.replace(OLD, NEW, 1)
os.makedirs(DST, exist_ok=True)
open(os.path.join(DST, "switches.py"), "w", encoding="utf-8", newline="").write(t)
print("made switches.py: %s -> %s (1 edit)" % (PIN, hashlib.md5(t.encode("utf-8")).hexdigest()[:8]))

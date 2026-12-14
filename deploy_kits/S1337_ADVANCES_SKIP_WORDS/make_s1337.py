#!/usr/bin/env python3
"""make_s1337.py <ledger_advances.py (S1335's, fa74af9d)> OUTDIR -- S1337 (the parent, S704, 14-Dec-2026, his 'do it now' 15:15):
a month skipped in the old book (LOAN_SKIP, before this ledger) reads 'Skipped: April (old book)'; the free-skip count is shown only for
skips this ledger recorded (its own defers). Each edit once, else STOP."""
import os, sys
def once(s, o, n, w):
    k = s.count(o)
    if k != 1:
        sys.exit("STOP: %s matched %d times" % (w, k))
    return s.replace(o, n)
s = open(sys.argv[1], encoding="utf-8").read()
s = once(s, 'VERSION = "S1335"', 'VERSION = "S1337"', "VERSION")
s = once(s, '            if stt == "skipped":\n                skipped.append(_mw(ns, m).split()[0])\n',
         '            if stt == "skipped":                         # S1337: the old book\'s skip apart from this ledger\'s own\n'
         '                try:\n'
         '                    mine = bool(ns["is_deferred"](t["id"], m, rows))\n'
         '                except Exception:                        # noqa: BLE001\n'
         '                    mine = True\n'
         '                (skipped if mine else skipped_old).append(_mw(ns, m).split()[0])\n', "skip split")
s = once(s, '        cells, skipped, held = [], [], []\n', '        cells, skipped, skipped_old, held = [], [], [], []\n', "lists")
s = once(s, '        notes = []\n        if skipped:\n',
         '        notes = []\n        if skipped_old:\n'
         '            notes.append("Skipped: <b>%s</b> (old book)." % ", ".join(skipped_old))\n'
         '        if skipped:\n', "old note")
os.makedirs(sys.argv[2], exist_ok=True)
open(os.path.join(sys.argv[2], "ledger_advances.py"), "w", encoding="utf-8", newline="").write(s)
print("made: ledger_advances.py")

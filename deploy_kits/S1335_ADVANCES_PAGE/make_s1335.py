#!/usr/bin/env python3
"""make_s1335.py <staff_ledger.py (live, 864e99aa)> OUTDIR -- S1335: /ledger/advances draws the new one-person page
(ledger_advances.py beside it) unless ?view=all, the off file /root/staff_ledger/_off_S1335, or any fault -- then the old page,
exactly as before. One block, one exact anchor, else STOP."""
import os, sys
s = open(sys.argv[1], encoding="utf-8").read()
A = ('    @app.route(URL_PREFIX + "/advances")\n    def advances():\n        u, users = user()\n'
     '        if not u: return redirect(URL_PREFIX + "/login")\n        if users[u]["role"] != "checker": abort(403)\n')
if s.count(A) != 1 or "S1335" in s:
    sys.exit("STOP: anchor x%d, S1335 already in: %s" % (s.count(A), "S1335" in s))
B = ('        # S1335 (the owner\'s FINAL 15:03 IST 14-Dec, mock-up 7wQcypNMGtY7ri5oDXY4Cm): one person at a time, recent\n'
     '        # advances first, Loan A / Loan B below -- ledger_advances.py (read only). ?view=all, the off file or a fault: the old page.\n'
     '        if request.args.get("view") != "all" and not os.path.exists(os.path.join(LEDGER_DIR, "_off_S1335")):\n'
     '            try:\n'
     '                import ledger_advances as _s1335\n'
     '                return page("Open advances", _s1335.render(globals(), request.args.get("staff", "").strip() or None), u)\n'
     '            except Exception as _ex_s1335:                       # noqa: BLE001 -- the old page below\n'
     '                print("S1335 advances page failed: %r" % (_ex_s1335,), file=sys.stderr)\n')
s = s.replace(A, A + B)
os.makedirs(sys.argv[2], exist_ok=True)
open(os.path.join(sys.argv[2], "staff_ledger.py"), "w", encoding="utf-8", newline="").write(s)
print("made: staff_ledger.py")

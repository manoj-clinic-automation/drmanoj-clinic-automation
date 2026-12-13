#!/usr/bin/env python3
"""mutate_s1261.py <layout dir> <m1..m7> -- one deliberate fault in the copy's reception_phone_queue.py; each turns one case red."""
import os, sys
p = os.path.join(sys.argv[1], "reception_phone_queue.py"); s = open(p, encoding="utf-8").read(); m = sys.argv[2]
SUB = {
 "m1": ("if not (HOUR_FROM <= now.hour < HOUR_TO):", "if False:"),                                           # W8
 "m2": ("            if r:\n                con.execute(\"ROLLBACK\")", "            if False:\n                con.execute(\"ROLLBACK\")"),  # W2
 "m3": ('DEF_KINDS, DEF_CALLERS = "renewal", "renewals_one"', 'DEF_KINDS, DEF_CALLERS = "renewal,stationery", "renewals_one"'),  # W3
 "m4": ('if not who or who not in _list(con, "supplier_msg.local_callers", DEF_CALLERS):', 'if not who:'),     # W4
 "m5": ('in ("0", "off", "no", ""):\n            return _no("off"', 'in ("never",):\n            return _no("off"'),   # W5
 "m6": ("dict(kit=KIT, kind=kind, vendor=vendor, chars=len(text))", "dict(kit=KIT, kind=kind, vendor=vendor, chars=len(text), to=num)"),  # W12
 "m7": ('if not r or str(r["kind"] or "").lower() not in _list(con, "supplier_msg.local_kinds", DEF_KINDS):', 'if not r:'),  # W9
}
a, b = SUB[m]
if s.count(a) != 1:
    sys.exit("mutant %s: anchor found %d times" % (m, s.count(a)))
open(p, "w", encoding="utf-8").write(s.replace(a, b)); print("mutant", m)

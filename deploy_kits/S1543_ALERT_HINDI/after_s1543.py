#!/usr/bin/env python3
"""after_s1543.py -- once: S1541's own note goes from the store; the new lines answer."""
import os, sys
sys.path.insert(0, os.environ.get("PD", "/root/portal"))
import phone_alert as A
import phone_rec as Q
Q.init()
c = Q.con()
if Q.kv(c, "md_note").startswith("S1541"):
    c.execute("DELETE FROM kv WHERE k='md_note'")
n = len(A.unrecorded(c, "2026-12-21", A.mo_calls("2026-12-21"))[0])
assert A.words(c, "call", 2) and A.words(c, "sup", 1)
c.close()
print("AFTER ok, 21-Dec not recorded: %d" % n)

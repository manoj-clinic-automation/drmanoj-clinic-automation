#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_s1757.py <folder of the live files> <to> -- anchored edits; each anchor exactly once, each FROM pin checked."""
import hashlib
import os
import sys

SRC, TO = sys.argv[1], sys.argv[2]
MOUNT = '''    try:
        import lab_dashboard as DB                                         # noqa: PLC0415 -- S1757
        DB.attach(bp)
    except Exception as ex:                                                # noqa: BLE001 -- the accounts open without it
        print("lab_month: S1757 lab_dashboard NOT mounted: %r" % (ex,), file=sys.stderr)
'''
EDITS = {
    "lab_month.py": ("3c46fdc0", [
        ('KIT = "S1746_NK_REAL_EXPENSES"', 'KIT = "S1757_NK_FINANCE_DASHBOARD"'),
        ('TABS = (("", "My revenue"),', 'OWN = ("/settings", "/dashboard")                                           # S1757: his login only\nTABS = (("/dashboard", "Dashboard"), ("", "My revenue"),'),
        ('if m and p in ("", "/work", "/patients", "/charges") else ""', 'if m and p in ("", "/dashboard", "/work", "/patients", "/charges") else ""'),
        ('for p, t in TABS if p != "/settings" or LS.is_owner(LS.user()))', 'for p, t in TABS if p not in OWN or LS.is_owner(LS.user()))'),
        ('    assert io is not None\n    return bp', MOUNT + '    assert io is not None\n    return bp')]),
    "lab_owner.py": ("b552f431", [
        ('<a class=bt href="/finance/lab/month" style="text-align:center">Monthly accounts</a></div>',
         '<div class=gr><a class=bt href="/finance/lab/month/dashboard">Finance dashboard</a><a class=bt href="/finance/lab/month">Monthly accounts</a></div></div>')]),
}
for f, (pin, es) in EDITS.items():
    b = open(os.path.join(SRC, f), "rb").read()
    if hashlib.md5(b).hexdigest()[:8] != pin:
        sys.exit("STOP %s is not at %s" % (f, pin))
    s = b.decode("utf-8")
    for a, z in es:
        if s.count(a) != 1:
            sys.exit("STOP %s: anchor %d times: %s" % (f, s.count(a), a[:60]))
        s = s.replace(a, z)
    open(os.path.join(TO, f), "wb").write(s.encode("utf-8"))
    print(f, hashlib.md5(s.encode("utf-8")).hexdigest())

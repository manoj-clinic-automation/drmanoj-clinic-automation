#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_s1120.py -- S1120_VEHICLES_CORE: exact, counted edits on rm.py's FROM bytes -> the TO file.

    python3 -B make_s1120.py <from dir (the live assetapp)> <to dir>

FROM pin: rm.py b02a053a (S1077). V1 of S624_VEHICLES_RENEWALS_PLAN (his word "final" 10:52 IST 06-Dec-2026, mock-up v2).
Three edits: E1 a "Vehicles" button on the R&M page (a plain path, so the page never breaks if the vehicles part is not mounted);
E2 the vehicles block (block_s1120.py, beside this file) inserted ONCE before the file's run section; E3 the installer's data step
'--vehicles <assets.db> [--dry]' in the run section. batteries.py and renewals_one.py are READ, never changed.
"""
import hashlib
import os
import sys

FROM, TO = sys.argv[1], sys.argv[2]
PINS = {"rm.py": "b02a053a"}
HERE = os.path.dirname(os.path.abspath(__file__))


def load(n):
    raw = open(os.path.join(FROM, n), "rb").read()
    if hashlib.md5(raw).hexdigest()[:8] != PINS[n]:
        sys.exit("STOP: %s is %s, not its FROM pin %s" % (n, hashlib.md5(raw).hexdigest()[:8], PINS[n]))
    return raw.decode("utf-8")


def edit(s, old, new, name):
    c = s.count(old)
    if c != 1:
        sys.exit("STOP: %s: %r found %d times" % (name, old[:70], c))
    return s.replace(old, new)


rm = load("rm.py")
block = open(os.path.join(HERE, "block_s1120.py"), encoding="utf-8").read()
if block.count("S1120_VEHICLES_CORE") != 1 or not block.endswith("\n\n\n"):
    sys.exit("STOP: block_s1120.py is not the kit's block")

rm = edit(rm, """ <a class=btn href="{{url_for('s1059_job_new')}}">+ New job</a></p>\n""",
          """ <a class=btn href="{{url_for('s1059_job_new')}}">+ New job</a> <a class=btn href="{{url_for('s1059_rm')}}/vehicles">Vehicles</a></p>\n""", "E1")
rm = edit(rm, '\n\nif __name__ == "__main__":\n', "\n\n" + block + 'if __name__ == "__main__":\n', "E2")
rm = edit(rm, """    elif len(sys.argv) >= 3 and sys.argv[1] == "--first":\n""",
          """    elif len(sys.argv) >= 3 and sys.argv[1] == "--vehicles":
        # S1120's data step, beside the app (the REAL app loaded): the five vehicles' records and rows, once each
        import os
        os.environ["ASSETS_DB"] = sys.argv[2]
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import asset_register                                         # noqa: F401
        M = sys.modules.get("rm")
        if M is None or not getattr(M, "MOUNTED", False) or not hasattr(M, "seed_vehicles"):
            print("vehicles NOT set up: rm.py is not mounted in the app -- nothing written")
        else:
            print(M.seed_vehicles(sys.argv[2], dry="--dry" in sys.argv))
    elif len(sys.argv) >= 3 and sys.argv[1] == "--first":\n""", "E3")
os.makedirs(TO, exist_ok=True)
open(os.path.join(TO, "rm.py"), "wb").write(rm.encode("utf-8"))
print("rm.py %s -> %s" % (PINS["rm.py"], hashlib.md5(rm.encode("utf-8")).hexdigest()[:8]))

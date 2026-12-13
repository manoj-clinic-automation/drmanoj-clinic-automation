#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""control_s1295.py -- S1295_LAB_TAT_CODES (on install 1 of the NK lab journey). Runs walk_s1295.py on copies of the kit with ONE rule broken
in each; every mutant must turn the walk red (and the unbroken kit must be green first).
  python3 control_s1295.py <the kit's to/ folder> <the folder with the other live lab_*.py>  -> 'CONTROL n/m red' last."""
import os
import shutil
import subprocess
import sys
import tempfile

TO = os.path.abspath(sys.argv[1])
LIVE = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else TO
WALK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "walk_s1295.py")
MUT = [
    ("c1 the journey's rules not re-bound", 'lab_journey.py',
     'def tat_rules(c):\n    agreed, srl = _tat_rules_s1281(c)',
     'def tat_rules_x(c):\n    agreed, srl = _tat_rules_s1281(c)'),
    ('c2 the SRL mark not carried', 'lab_journey.py',
     '            if is_srl:\n                srl.add(nm)',
     '            if False:\n                srl.add(nm)'),
    ('c3 the agreed time not carried', 'lab_journey.py',
     'agreed[nm] = agreed[key]',
     'pass'),
    ('c4 an undone map still read', 'lab_journey.py',
     '        if status == "undone":\n            continue\n        try:\n            v = json.loads(value or "{}")',
     '        if status == "undone":\n            pass\n        try:\n            v = json.loads(value or "{}")'),
    ('c5 the cache never refreshed', 'lab_journey.py',
     '    if _TATC["sig"] == sig:',
     '    if _TATC["sig"] is not None:'),
    ('c6 the seed over an answer', 'lab_masters_page.py',
     'if not codes or k in done:',
     'if not codes:'),
    ('c7 the seed with a code Labmate lacks', 'lab_masters_page.py',
     '[y for y in TAT_SEED.get(k, []) if y in have]',
     'list(TAT_SEED.get(k, []))'),
    ('c8 a code Labmate lacks accepted', 'lab_masters_page.py',
     'if bad:\n        return _bad("Labmate has no code',
     'if False:\n        return _bad("Labmate has no code'),
    ("c9 the list's SRL mark dropped on a typed map", 'lab_masters_page.py',
     '"srl": "SRL" in (x.get("by") or "").upper()}), u,',
     '"srl": False}), u,'),
    ('c10 the Labmate test column missing', 'lab_masters_page.py',
     '"<th>Done by</th><th>Agreed</th><th>Labmate test</th></tr>", 1)',
     '"<th>Done by</th><th>Agreed</th></tr>", 1)'),
    ('c11 the other actions dropped', 'lab_masters_page.py',
     '        return _api_s1293()\n    key',
     '        return _bad("Unknown action.")\n    key'),
]


def run(folder):
    p = subprocess.run([sys.executable, "-W", "ignore", "-B", WALK, folder, LIVE], capture_output=True, text=True,
                       timeout=600, env=dict(os.environ, TZ="Asia/Kolkata"))
    last = (p.stdout.strip().splitlines() or ["(no output)"])[-1]
    return last, p.stdout + p.stderr


def main():
    base, _ = run(TO)
    a, b = base.replace("WALK ", "").split("/") if base.startswith("WALK ") else ("0", "1")
    if a != b:
        print("CONTROL the unbroken kit is not green: %s" % base)
        return 1
    red = 0
    for name, fn, old, new in MUT:
        tmp = tempfile.mkdtemp(prefix="c1295_")
        try:
            for x in os.listdir(TO):
                if x.endswith(".py"):
                    shutil.copy(os.path.join(TO, x), tmp)
            p = os.path.join(tmp, fn)
            s = open(p, encoding="utf-8").read()
            if s.count(old) != 1:
                print("%s ANCHOR %s (found %d)" % ("BROKEN", name, s.count(old)))
                continue
            open(p, "w", encoding="utf-8").write(s.replace(old, new))
            last, _out = run(tmp)
            ok = not (last.startswith("WALK ") and last.split()[1].split("/")[0] == last.split()[1].split("/")[1])
            red += ok
            print("%s %s -> %s" % ("red " if ok else "GREEN?", name, last))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    print("CONTROL %d/%d red" % (red, len(MUT)))
    return 0 if red == len(MUT) else 1


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""mutate_s1325.py -- each mutant breaks the new switches.py in ONE way; the walk must go red on the named check for every one.
    python3 -B mutate_s1325.py --live <app> --shared <shared> --files <kit folder>"""
import os, shutil, subprocess, sys, tempfile
ARGS = sys.argv[1:]
def opt(n): return ARGS[ARGS.index(n) + 1]
K = opt("--files")
M = [("m1 every kind", 'SENT_KINDS = ("renewal", "stationery", "procroom")', 'SENT_KINDS = ("renewal", "stationery", "procroom", "neft")', "W2"),
     ("m2 no 30 days", "AND substr(queued_at,1,10) >= ? ", "AND substr(queued_at,1,10) >= ? OR 1=1 ", "W2"),
     ("m3 oldest first", "ORDER BY queued_at DESC, id DESC", "ORDER BY queued_at ASC, id ASC", "W1"),
     ("m4 the number shown", 'SELECT vendor, kind, status, queued_at, sent_at FROM', 'SELECT to_number, kind, status, queued_at, sent_at FROM', "W3"),
     ("m5 no guard on a fault", "{% if sent is defined and sent is not none %}", "{% if sent is defined %}", "W6"),
     ("m6 waiting called sent", '"queued": ("waiting", "#a9730e")', '"queued": ("sent", "#a9730e")', "W1")]
bad = 0
for name, old, new, must in M:
    src = open(os.path.join(K, "switches.py"), encoding="utf-8").read()
    assert src.count(old) == 1, name
    d = tempfile.mkdtemp(prefix="s1325mut_")
    try:
        open(os.path.join(d, "switches.py"), "w", encoding="utf-8").write(src.replace(old, new, 1))
        out = subprocess.run([sys.executable, "-B", os.path.join(K, "walk_s1325_app.py"), "--live", opt("--live"), "--shared", opt("--shared"),
                              "--files", d], capture_output=True, text=True, timeout=600).stdout
        reds = [l.split()[1] for l in out.splitlines() if l.startswith("RED ")]
        ok = must in reds
        bad += 0 if ok else 1
        print(("RED-AS-MUST " if ok else "MISSED      ") + name + " -> red: " + ",".join(reds))
    finally:
        shutil.rmtree(d, ignore_errors=True)
print("MUTANTS: %d of %d caught" % (len(M) - bad, len(M)))
sys.exit(1 if bad else 0)

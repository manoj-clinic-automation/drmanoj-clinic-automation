#!/usr/bin/env python3
"""mutate_s1347.py -- each mutant breaks one of the two new files in ONE way; the walk must go red on the named check for every one.
    python3 -B mutate_s1347.py --live <app> --shared <shared> --files <kit folder>"""
import os, shutil, subprocess, sys, tempfile
ARGS = sys.argv[1:]
def opt(n): return ARGS[ARGS.index(n) + 1]
K = opt("--files")
M = [("m1 Shivani left off the default", "portal_bar.py", 'WHO = ("bhawna", "shivani",', 'WHO = ("bhawna",', "B1"),
     ("m2 the setting ignored", "portal_bar.py", "            if v is not None:\n", "            if False:\n", "B3"),
     ("m3 an empty setting = everyone by default", "portal_bar.py", "            if v is not None:\n", "            if v:\n", "B3"),
     ("m4 no data.url", "reader_watch.py", "data=dict(url=URL), ", "", "R1"),
     ("m5 no Click on the ntfy copy", "reader_watch.py", ', "Click": SITE + URL}', "}", "R2"),
     ("m6 the page without its section", "reader_watch.py", 'URL = "/scanapp/admin#claude-reads"', 'URL = "/scanapp/admin"', "R1")]
bad = 0
for name, fn, old, new, must in M:
    d = tempfile.mkdtemp(prefix="s1347mut_")
    try:
        for f in ("portal_bar.py", "reader_watch.py"):
            shutil.copy(os.path.join(K, f), d)
        src = open(os.path.join(d, fn), encoding="utf-8").read()
        assert src.count(old) == 1, name
        open(os.path.join(d, fn), "w", encoding="utf-8").write(src.replace(old, new, 1))
        out = subprocess.run([sys.executable, "-B", os.path.join(K, "walk_s1347_app.py"), "--live", opt("--live"), "--shared", opt("--shared"),
                              "--files", d], capture_output=True, text=True, timeout=600).stdout
        reds = [l.split()[1] for l in out.splitlines() if l.startswith("RED ")]
        ok = must in reds
        bad += 0 if ok else 1
        print(("RED-AS-MUST " if ok else "MISSED      ") + name + " -> red: " + ",".join(reds))
    finally:
        shutil.rmtree(d, ignore_errors=True)
print("MUTANTS: %d of %d caught" % (len(M) - bad, len(M)))
sys.exit(1 if bad else 0)

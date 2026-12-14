#!/usr/bin/env python3
"""mutate_s1324.py -- each mutant breaks portal_bar.py in ONE way; the walk must go red on the named check(s) for every one.
    python3 -B mutate_s1324.py --live <app> --shared <shared> --files <kit folder>"""
import os, shutil, subprocess, sys, tempfile
ARGS = sys.argv[1:]
def opt(n): return ARGS[ARGS.index(n) + 1]
K = opt("--files")
M = [("m1 nobody in WHO", 'WHO = ("bhawna",)', 'WHO = ()', "B1"),
     ("m2 the BACK bar not moved", "'.s440bar{top:%dpx!important}'", "'.s440bar{top:%dpx}'", "B2"),
     ("m3 the bar before <body>", "resp.set_data(h[:m.end()] + BAR + h[m.end():])", "resp.set_data(h[:m.start()] + BAR + h[m.start():])", "B1"),
     ("m4 no status check", "if resp.status_code != 200 or resp.direct_passthrough", "if resp.direct_passthrough", "N6"),
     ("m5 every login", "if _who() not in WHO:", "if not _who():", "N1"),
     ("m6 the wrong home", 'HOME = "/portal/"', 'HOME = "/scanapp/"', "B1")]
bad = 0
for name, old, new, must in M:
    src = open(os.path.join(K, "portal_bar.py"), encoding="utf-8").read()
    assert src.count(old.replace("%d", "%d")) == 1, name
    d = tempfile.mkdtemp(prefix="s1324mut_")
    try:
        shutil.copy(os.path.join(K, "scanapp_home.py"), d)
        open(os.path.join(d, "portal_bar.py"), "w", encoding="utf-8").write(src.replace(old, new, 1))
        out = subprocess.run([sys.executable, "-B", os.path.join(K, "walk_s1324_app.py"), "--live", opt("--live"), "--shared", opt("--shared"),
                              "--files", d], capture_output=True, text=True, timeout=600).stdout
        reds = [l.split()[1] for l in out.splitlines() if l.startswith("RED ")]
        ok = must in reds
        bad += 0 if ok else 1
        print(("RED-AS-MUST " if ok else "MISSED      ") + name + " -> red: " + ",".join(reds))
    finally:
        shutil.rmtree(d, ignore_errors=True)
print("MUTANTS: %d of %d caught" % (len(M) - bad, len(M)))
sys.exit(1 if bad else 0)

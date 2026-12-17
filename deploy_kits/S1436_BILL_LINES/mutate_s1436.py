#!/usr/bin/env python3
"""mutate_s1436.py <layout with the NEW files> <finance.db> <assets.db> [spine.db] -- each mutant must turn the walk red."""
import os, shutil, subprocess, sys, tempfile
new = os.path.abspath(sys.argv[1]); args = [os.path.abspath(x) for x in sys.argv[2:]]
here = os.path.dirname(os.path.abspath(__file__))
B, P, A, V = "bill_lines.py", "provisional_s781.py", "amir_day.py", "amir_visit.py"
M = [(B, "if a is not None and abs(a) < 0.005:", "if False:"),
     (B, "if t and abs(mm * t / 100.0 - gap) <= max(3.0, gap * 0.02):", "if False:"),
     (B, "    if not label:\n", "    if False:\n"),
     (B, "label = p is not None and p[\"pack\"] == mp and p[\"rate\"]", "label = False and p[\"rate\"]"),
     (B, "        if gap is None and paid > sq:", "        if False:"),
     (B, "        if gap is None and paid > sq:", "        if True:"),
     (B, "    if not odd:\n", "    if True:\n"),
     (B, "sp != lp and not (rate and was and abs(rate / was - 1) * 100 < RATE_PCT):", "sp != lp:"),
     (B, ">= RATE_UP_PCT:", ">= 50:"),
     (B, ">= RATE_UP_PCT:", ">= -1:"),
     (B, "    m = re.search(r\"(\\d+)\\s*[X*]\\s*(\\d+)\\s*(%s)?\" % VOL, u)\n    if m:\n        return None if m.group(3) else int(m.group(2))", "    m = re.search(r\"(\\d+)\\s*[X*]\\s*(\\d+)\\s*(%s)?\" % VOL, u)\n    if m:\n        return int(m.group(1))"),
     (B, "    u = re.sub(r\"\\s\\d{1,2}[ST]\\s*$\", \" \", u)", "    u = re.sub(r\"\\d+\", \" \", u)"),
     (P, "if a is not None and m is not None and c[\"state\"] == \"bad\":", "if False:"),
     (P, "{\"gst\": \": GST missing\"", "{\"gst\": \"\""),
     (P, "    if x.get(\"checks\"):\n        table = _s1436_table(x)\n", ""),
     (P, "x[\"new\"] = new_on(past, dealer, x[\"lines\"], x[\"date\"] or x[\"day\"]) if ok_dealer else []", "x[\"new\"] = []"),
     (A, "if S.scans and step == 2:", "if False:"),
     (A, "if S.s738 and step in (None, 6):", "if False:"),
     (A, "if f[\"kind\"] in (\"less\", \"more\") and f.get(\"s1436_why\"):", "if False:"),
     (V, "for f in x.get(\"s1436\") or []] + [", "for f in []] + [")]
bad = 0
for n, (f, a, b) in enumerate(M, 1):
    t = tempfile.mkdtemp(); d = os.path.join(t, "c"); shutil.copytree(new, d, symlinks=True)
    s = open(os.path.join(d, f), encoding="utf-8").read()
    assert s.count(a) == 1, (n, s.count(a), a)
    open(os.path.join(d, f), "w", encoding="utf-8").write(s.replace(a, b))
    r = subprocess.run([sys.executable, "-B", os.path.join(here, "walk_s1436.py"), d] + args, capture_output=True, text=True)
    red = [x[4:8].strip() for x in r.stdout.splitlines() if x.startswith("RED")]
    print("m%d %s %s" % (n, "red" if red else "SURVIVED", ",".join(red)), flush=True); bad += not red
    shutil.rmtree(t)
print("MUTANTS %d, survived %d" % (len(M), bad)); sys.exit(1 if bad else 0)

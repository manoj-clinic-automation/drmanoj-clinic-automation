#!/usr/bin/env python3
"""mut_s1717.py -- S1717's mutants (the session's proof): a fold mistake each, on the folded files (without the F-2106(b) line).
python3 -B mut_s1717.py --live <app folder> --shared <shared folder> --old <folder: the live three> --kit <kit folder> --base <folder: the folded three>
Each mutant must go red in the code proof (eq_s1717.py) and/or the walk (walk_s1717.py); both are printed."""
import os, shutil, subprocess, sys, tempfile
def opt(k): return sys.argv[sys.argv.index(k) + 1]
LIVE, SH, OLD, KIT, BASE = opt("--live"), opt("--shared"), opt("--old"), opt("--kit"), opt("--base")
M = [("sorting_desk.py", "    j = _s1140_paper_before(db, b, owner, today)", "    j = _s1106_paper_before(db, b, owner, today)", "the S1106 paper layer skipped"),
     ("sorting_desk.py", 'S835_DDL = DDL[-1]', 'S835_DDL = DDL[0]', "S835_DDL the wrong line"),
     ("sorting_desk.py", "def _s1106_covers_before(db, b, mode, today=None, owner=True):", "def _s1106_covers_beforeX(db, b, mode, today=None, owner=True):", "covers' first body lost"),
     ("renewals_one.py", '          "renewal_fix")                                             # was S1142', '          )', "renewal_fix out of TABLES"),
     ("renewals_one.py", '            "date")                                                  # was S1147: Save the date', '            )', "'date' out of KEEP_HOW"),
     ("renewals_one.py", '</style>"""                                                          # was S1147: the date box\'s style', '"""', "S1147's style lost"),
     ("renewals_one.py", "    h = _s1143_top_was(show_all)\n    try:\n        if _role() != \"owner\":", "    return _s1143_top_was(show_all)\n    h = ''\n    try:\n        if _role() != \"owner\":", "the Vehicles link dropped"),
     ("renewals_one.py", "    v = _s1262_init_old(ar)\n", "    v = _s1262_init_old(ar)\n    return v\n", "S1262's switch words dropped"),
     ("scan_checks_s441.py", 'VERSION = "S441.3"   # S651', 'VERSION = "S441.2"   # S651', "VERSION left at S441.2"),
     ("scan_checks_s441.py", "def _s1101_answer_before(db, qid, ans, who):                   # S1717 (was answer, S1091):",
      "def _s1101_answer_beforeX(db, qid, ans, who):                   # S1717 (was answer, S1091):", "the S1091 answer layer lost")]
red = 0
for i, (f, a, b, what) in enumerate(M, 1):
    w = tempfile.mkdtemp(prefix="mut_s1717_")
    for g in ("renewals_one.py", "sorting_desk.py", "scan_checks_s441.py"):
        shutil.copy(os.path.join(BASE, g), os.path.join(w, g))
    s = open(os.path.join(w, f), encoding="utf-8").read()
    if s.count(a) != 1:
        print("M%02d %s: anchor not once (%d) -- counted red" % (i, what, s.count(a))); red += 1; continue
    open(os.path.join(w, f), "w", encoding="utf-8").write(s.replace(a, b))
    e = subprocess.run([sys.executable, "-B", "-W", "ignore", os.path.join(KIT, "eq_s1717.py"), "--app", LIVE, "--shared", SH, "--old", OLD, "--new", w],
                       capture_output=True, text=True, timeout=300).stdout
    k = subprocess.run([sys.executable, "-B", "-W", "ignore", os.path.join(KIT, "walk_s1717.py"), "--live", LIVE, "--shared", SH, "--files", w],
                       capture_output=True, text=True, timeout=300).stdout
    er, kr = "RESULT GREEN" not in e, "RESULT GREEN" not in k
    red += (er or kr)
    print("M%02d %s: code proof %s, walk %s -> %s" % (i, what, "RED" if er else "green", "RED" if kr else "green", "RED" if (er or kr) else "GREEN (missed!)"))
    shutil.rmtree(w, ignore_errors=True)
print("MUTANTS %d/%d red" % (red, len(M)))

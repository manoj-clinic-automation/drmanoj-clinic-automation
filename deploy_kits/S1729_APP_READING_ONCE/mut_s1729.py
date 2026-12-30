#!/usr/bin/env python3
"""mut_s1729.py -- S1729's mutants (the session's proof): a fold mistake each in the kit's asset_register.py.
python3 -B mut_s1729.py --live <app folder> --shared <shared folder> --kit <kit folder>
Each must go red in the code proof (eq_s1729.py) and/or the app's walk (walk_s1729_app.py --fix)."""
import os, shutil, subprocess, sys, tempfile
def opt(k): return sys.argv[sys.argv.index(k) + 1]
LIVE, SH, KIT = opt("--live"), opt("--shared"), opt("--kit")
M = [("    res = _s550_claude_before_s1109(bid, path)", "    res = _s550_claude_before_s1106(bid, path)", "the reader's S1106 layer skipped"),
     ("    res = _s550_claude_before_s841(bid, path)", "    res = _s550_claude_before_s754(bid, path)", "the reader's S754 layer skipped"),
     ("    status = _bg_extract_before_s973(bid, path, _reading)", "    status = _bg_extract_before_s841(bid, path, _reading)", "the reading's S841 heal skipped"),
     ("    status = _bg_extract_before_s754(bid, path, _reading)", "    status = _bg_extract(bid, path, _reading) if False else _bg_extract_before_s618(bid, path, _reading)",
      "procroom's hook and S618 skipped by S754"),
     ("\ndef _bg_extract(bid, path, _reading=None):                                   # noqa: F811 -- S618:",
      "\ndef _bg_extract_s618(bid, path, _reading=None):                                   # noqa: F811 -- S618:", "the naive fold: procroom finds no _bg_extract (and S754 none)"),
     ("\n_s973_heal_before_s1052()  ", "\n_s973_heal()  ", "the start heal by its old name"),
     ("    r = _s1101_pass_before(db, only=only)", "    r = 0", "the first pass lost"),
     ("    if _s601_asked_before_s731(bid):", "    if False:", "S601's test lost"),
     ("    return s1109_number_name(name) or s1729_placeholder_name(name)", "    return s1109_number_name(name)", "F-2011 not applied")]
red = 0
for i, (a, b, what) in enumerate(M, 1):
    w = tempfile.mkdtemp(prefix="mut_s1729_")
    s = open(os.path.join(KIT, "asset_register.py"), encoding="utf-8").read()
    if s.count(a) != 1:
        print("M%02d %s: anchor not once (%d) -- counted red" % (i, what, s.count(a))); red += 1; continue
    f = os.path.join(w, "asset_register.py"); open(f, "w", encoding="utf-8").write(s.replace(a, b))
    e = subprocess.run([sys.executable, "-B", "-W", "ignore", os.path.join(KIT, "eq_s1729.py"), "--app", LIVE, "--shared", SH, "--new", f,
                        "--allow", "_s1109_filter,_s1109_after", "--newok", "S1729_PLACEHOLDER,s1729_placeholder_name,s1729_drop_name"],
                       capture_output=True, text=True, timeout=170).stdout
    er = "RESULT GREEN" not in e
    kr = None
    if not er:
        k = subprocess.run([sys.executable, "-B", "-W", "ignore", os.path.join(KIT, "walk_s1729_app.py"), "--live", LIVE, "--shared", SH, "--files", w, "--fix"],
                           capture_output=True, text=True, timeout=170).stdout
        kr = "RESULT GREEN" not in k
    red += bool(er or kr)
    print("M%02d %s: code proof %s, walk %s -> %s" % (i, what, "RED" if er else "green", "-" if kr is None else ("RED" if kr else "green"),
                                                     "RED" if (er or kr) else "GREEN (missed!)"))
    shutil.rmtree(w, ignore_errors=True)
print("MUTANTS %d/%d red" % (red, len(M)))

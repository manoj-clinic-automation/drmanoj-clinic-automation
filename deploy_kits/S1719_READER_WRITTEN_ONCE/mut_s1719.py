#!/usr/bin/env python3
"""mut_s1719.py -- S1719's mutants (the session's proof): a fold mistake each in the kit's claude_reader.py.
python3 -B mut_s1719.py --live <app folder> --shared <shared folder> --old <folder: the live file> --kit <kit folder>
Each must go red in the code proof (eq_s1719.py) and/or the walk (walk_s1719.py)."""
import os, shutil, subprocess, sys, tempfile
def opt(k): return sys.argv[sys.argv.index(k) + 1]
LIVE, SH, OLD, KIT = opt("--live"), opt("--shared"), opt("--old"), opt("--kit")
M = [("    out = _clean_before_s1017(data)", "    out = _clean_before_s973(data)", "S973's clean layer skipped"),
     ("    out = _clean_before_s973(data)", "    out = _clean_before_s835(data)", "S835's clean layer skipped"),
     ("    out = _clean_summary_before_s1091(data)", "    out = _clean_summary_before_s754(data)", "S754's summary layer skipped"),
     ("    out = _clean_pharmacy_before_s783(data)", "    out = clean(data)", "the first pharmacy clean lost"),
     ("        return _post_before_s783(_s783_with_prompt(body, _S783_PROMPT_BEFORE,", "        return _post_before_s783(_s783_with_prompt(body, PHARMACY_PROMPT,", "S783's fallback prompt"),
     ("        look = free_look(path, db_path, reserve=20)", "        look = None", "S1439's second look dropped"),
     ("PROMPT = _S835_PROMPT_BEFORE.replace(_S835_KINDS_OLD, _S835_KINDS_NEW, 1) + S835_CN_RULE", "PROMPT = _S835_PROMPT_BEFORE + S835_CN_RULE", "PROMPT's kind list"),
     ('SUMMARY_PROMPT = _S754_SUMMARY_BEFORE + "', 'SUMMARY_PROMPT = _S754_SUMMARY_BEFORE\n_x = "', "SUMMARY_PROMPT's S754 keys"),
     ("PHARMACY_PROMPT = _S835_PROMPT_BEFORE + \"\"\"\n", "PHARMACY_PROMPT = PROMPT + \"\"\"\n", "the pharmacy prompt built on the wrong base")]
red = 0
for i, (a, b, what) in enumerate(M, 1):
    w = tempfile.mkdtemp(prefix="mut_s1719_")
    s = open(os.path.join(KIT, "claude_reader.py"), encoding="utf-8").read()
    if s.count(a) != 1:
        print("M%02d %s: anchor not once (%d) -- counted red" % (i, what, s.count(a))); red += 1; continue
    open(os.path.join(w, "claude_reader.py"), "w", encoding="utf-8").write(s.replace(a, b))
    e = subprocess.run([sys.executable, "-B", "-W", "ignore", os.path.join(KIT, "eq_s1719.py"), "--app", LIVE, "--shared", SH, "--old", OLD, "--new", w,
                        "--files", "claude_reader.py", "--newok", "_S754_SUMMARY_BEFORE,_x"], capture_output=True, text=True, timeout=300).stdout
    k = subprocess.run([sys.executable, "-B", "-W", "ignore", os.path.join(KIT, "walk_s1719.py"), "--live", LIVE, "--files", w], capture_output=True, text=True, timeout=300).stdout
    er, kr = "RESULT GREEN" not in e, "RESULT GREEN" not in k
    red += (er or kr)
    print("M%02d %s: code proof %s, walk %s -> %s" % (i, what, "RED" if er else "green", "RED" if kr else "green", "RED" if (er or kr) else "GREEN (missed!)"))
    shutil.rmtree(w, ignore_errors=True)
print("MUTANTS %d/%d red" % (red, len(M)))

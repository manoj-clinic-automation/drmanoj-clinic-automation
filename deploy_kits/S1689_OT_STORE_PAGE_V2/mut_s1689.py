#!/usr/bin/env python3
"""mut_s1689.py -- S1689's mutants (the session's proof, not run by the installer). Each mutant changes one thing the walk must catch;
a run with no RESULT line counts as red.   python3 -B mut_s1689.py --live <app folder> --kit <the kit folder>"""
import os, shutil, subprocess, sys, tempfile


def opt(k, d=None):
    return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d


LIVE, KIT = opt("--live"), opt("--kit")
M = [("ot_count.py", "FOLD_SECS = 60", "FOLD_SECS = -1", "C01"),
     ("ot_count.py", '    if (new_q or 0) - (old_q or 0) == 0:\n        return "none"\n', "", "C03"),
     ("ot_store.py", 'or (p in ("main", "rack", "box", "sbox") and not c)', 'or (p in ("main", "rack", "box") and not c)', "E01"),
     ("ot_store.py", '<div class=o2>\n<div class=band>', '<div class=o2><p style="margin-top:12px"><b>Kits — one of each kept ready</b></p>\n<div class=band>', "N02"),
     ("ot_store.py", '    r("/ot/store/admin/item/<int:iid>/history"', '    0 and r("/ot/store/admin/item/<int:iid>/history"', "D01"),
     ("ot_store.py", 'rest = "%s · …%s" % (head, cid.strip()[-4:])', 'rest = "%s · %s" % (head, cid.strip())', "N10"),
     ("ot_store.py", '(not ca or (since0 is not None and ca < since0))', '(not ca)', "N07"),
     ("ot_store.py", 'order = [[sup or "No supplier set", [it["id"] for it in grp]] for sup, grp in to_order(its)]',
      'order = [[sup or "No supplier set", [it["id"] for it in grp]] for sup, grp in reversed(to_order(its))]', "N08"),
     ("ot_store.py", '    return place == "rack" and c in _LEVEL and', '    return False and', "E03"),
     ("ot_store.py", 'for h in hs[:HIST_INLINE]:\n            if h[6] and h[6] not in photos:\n                h[6] = None',
      'for h in hs[:HIST_INLINE]:\n            pass', "N09"),
     ("data_s1689.py", '"Butrum 2 mg injection", "Tropin",', '"Butrum 2 mg injection",', "S01"),
     ("data_s1689.py", '            db.execute("DELETE FROM ot' + 's_lot WHERE item_id=?", (iid,))\n        print("  out', '        print("  out', "S03")]
red = 0
for i, (f, a, b, want) in enumerate(M, 1):
    w = tempfile.mkdtemp(prefix="mut_s1689_")
    os.makedirs(os.path.join(w, "to"))
    for g in ("ot_store.py", "ot_count.py"):
        shutil.copy(os.path.join(KIT, g), os.path.join(w, "to", g))
    shutil.copy(os.path.join(KIT, "data_s1689.py"), os.path.join(w, "data_s1689.py"))
    tgt = os.path.join(w, "to", f) if f != "data_s1689.py" else os.path.join(w, f)
    s = open(tgt, encoding="utf-8").read()
    if s.count(a) != 1:
        print("M%02d %s: the anchor is not there once (%d) -- counted red" % (i, want, s.count(a))); red += 1; shutil.rmtree(w); continue
    open(tgt, "w", encoding="utf-8").write(s.replace(a, b))
    p = subprocess.run([sys.executable, "-B", "-W", "ignore", os.path.join(KIT, "walk_s1689.py"), "--live", LIVE, "--files", os.path.join(w, "to"),
                        "--data", os.path.join(w, "data_s1689.py")], capture_output=True, text=True, timeout=300)
    out = p.stdout
    r = "RESULT GREEN" not in out
    hit = any(l.startswith("FAIL " + want) for l in out.splitlines())
    print("M%02d %s %s%s" % (i, want, "RED" if r else "GREEN (missed!)", "" if hit or not r else " (but not at %s)" % want))
    red += 1 if r else 0
    shutil.rmtree(w, ignore_errors=True)
print("MUTANTS %d/%d red" % (red, len(M)))

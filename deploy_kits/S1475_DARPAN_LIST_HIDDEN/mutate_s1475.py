#!/usr/bin/env python3
"""mutate_s1475.py -- each change of S1475 taken back or bent, one at a time; the walk or the page walk must go red. <code dir with the new files> <db>"""
import os, shutil, subprocess, sys, tempfile
K = os.path.dirname(os.path.abspath(__file__)); CODE, DB = sys.argv[1], sys.argv[2]
B, H = "darpan_book.py", "darpan_kal.html"
M = [(B, "ok_day=_ok_day(fr)", "ok_day=day_text(today)"), (B, 'ok_today=bool(fr and str(fr["at"] or "")[:10] == today.isoformat())', "ok_today=bool(fr)"),
     (B, 'ok_today=bool(fr and str(fr["at"] or "")[:10] == today.isoformat())', "ok_today=False"), (B, "except (TypeError, ValueError, KeyError):\n        return \"\"", "except KeyError:\n        return \"\""),
     (H, "B.ok_today===false;", "false;"), (H, "B.ok_today===false;", "true;"), (H, "e27(B.ok_day||B.day_text)+' '", "e27(B.day_text)+' '"), (H, "e27(B.ok_day||B.day_text)+' '", "e27(B.ok_day)+' '"),
     (H, "(old1475?'नई Marg सूची अभी नहीं आई':d", "(d"), (H, "B.locked&&B.ok_today!==false&&!B.n_lines", "B.locked&&!B.n_lines"), (H, "B.locked&&B.ok_today!==false&&!B.n_lines", "false"), (H, "const old1475=B.locked&&", "const old1475=")]
live = 0
for i, (f, a, b) in enumerate(M, 1):
    t = tempfile.mkdtemp(prefix="m1475_"); d = os.path.join(t, "c"); shutil.copytree(CODE, d)
    s = open(os.path.join(d, f), encoding="utf-8", newline="").read(); assert s.count(a) == 1, (i, s.count(a)); open(os.path.join(d, f), "w", encoding="utf-8", newline="").write(s.replace(a, b))
    r = subprocess.run([sys.executable, "-B", "-W", "ignore", os.path.join(K, "walk_s1475.py"), d, DB], capture_output=True, text=True)
    p = subprocess.run(["node", os.path.join(K, "page_s1475.js"), os.path.join(d, H)], capture_output=True, text=True)
    red = bool(r.returncode or p.returncode); live += not red; print("M%02d %s %s" % (i, "red" if red else "ALIVE", f)); shutil.rmtree(t, ignore_errors=True)
print("MUTANTS %d, alive %d" % (len(M), live)); sys.exit(1 if live else 0)

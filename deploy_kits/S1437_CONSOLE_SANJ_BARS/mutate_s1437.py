#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""mutate_s1437.py <layout> <finance.db copy> <scratch> -- each fault put into the new files must turn the walk red. Run at the desk, not by the installer."""
import os, re, shutil, subprocess, sys
LAY, DB, SCR = [os.path.abspath(x) for x in sys.argv[1:4]]
HERE = os.path.dirname(os.path.abspath(__file__)); P, H = "owner_console.py", "owner_console.html"
M = [(P, 'over = hhmm >= late', 'over = hhmm > late'), (P, 'add("b" if over else "n", "%s of %s', 'add("w" if over else "n", "%s of %s'),
     (P, 'elif age >= lim:', 'elif age > lim:'), (P, 'over = today.day > 7', 'over = today.day > 8'), (P, 'dot = "b" if bad else', 'dot = "w" if bad else'),
     (P, 'add("w" if told else "n"', 'add("n"'), (P, "kind='late' AND substr(day,1,7)=?", "substr(day,1,7)=?"), (P, 'never += 0 if c else 1', 'never += 0'),
     (P, 'said[x[1]] <= S1437_RANK', 'said[x[1]] <= 9 or S1437_RANK'), (P, 'not (x[1] in said and', 'not (False and'),
     (P, '!= "%02d-%02d" % (today.day, today.month)', '== "x"'), (P, 'n = dict(l, href=href or own or l.get("href"), link=link)', 'n = dict(l, link=link)'),
     (P, 'if s1437_moved(x, cx):', 'if False:'), (P, 'return bool(cx.get("s1437_month")) and', 'return'), (P, 'href=x.get("href") or TARGET_DOOR', 'href=TARGET_DOOR'),
     (P, 'box[bar].append((n, kind, short))', 'box[bar].append((n, kind, short)) if bar != "amir" else None'), (P, 'cls = "b" if any(x[0].get("dot") == "b" for x in top)', 'cls = "w" if any(x[0].get("dot") == "b" for x in top)'),
     (P, 'sorted(bars, key=lambda x: (x[0], x[1]))', 'sorted(bars, key=lambda x: x[1])'), (P, 'if any(x[1] == "unread" for x in got) and not top:', 'if False:'),
     (P, 'if len(pace) > 1:', 'if len(pace) > 9:'), (P, 'if kind == "owed" and not', 'if False and not'), (P, 'cx["tile"]["sanj_open"] = acts', 'pass'),
     (P, 'r["lines"].insert(0, unread("The Marg reports and the grouped view", e))', 'pass'), (P, 'r.update(chip="not read", cls="n"', 'r.update(chip="clear", cls="g"'),
     (P, 'more = len(words) - 3', 'more = 0'), (H, 'if(x.bars&&x.bars.length)barsIn(body,k,x.bars); else', '')]
live = 0
PART = [int(x) for x in sys.argv[4].split("/")] if len(sys.argv) > 4 else [0, 1]      # 1/3: the second third
for i, (f, a, b) in enumerate(M, 1):
    if i % PART[1] != PART[0]: continue
    d = os.path.join(SCR, "m"); shutil.rmtree(d, ignore_errors=True); shutil.copytree(LAY, d, symlinks=True)
    p = os.path.join(d, f); s = open(p, encoding="utf-8").read(); n = s.count(a)
    if n != 1: print("BAD  %02d anchor x%d: %s" % (i, n, a[:60])); live += 1; continue
    open(p, "w", encoding="utf-8").write(s.replace(a, b))
    o = subprocess.run([sys.executable, "-W", "ignore", "-B", os.path.join(HERE, "walk_s1437.py"), d, DB], capture_output=True, text=True).stdout
    red = re.findall(r"^RED  (W\d\d)", o, re.M)
    if not red: live += 1
    print("%s %02d %s  %s" % ("red " if red else "LIVE", i, ",".join(red)[:40], a[:60]))
print("MUTANTS %d (part %d/%d), alive %d" % (len(M), PART[0], PART[1], live))

#!/usr/bin/env python3
"""mutate_s1512.py <new code dir> <old code dir> <copy of finance.db> <copy of spine.db> -- each mutant of the kit's files must turn the walk red."""
import os, shutil, subprocess, sys, tempfile
NEW, OLD, DB, SP = [os.path.abspath(x) for x in sys.argv[1:5]]
WALK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "walk_s1512.py")
M = [("m1 no button on the public list", "marg_flows.py", '    return _s1512_btn(_s1512_index_before(), "Poori list WhatsApp par bhejiye")', "    return _s1512_index_before()"),
     ("m2 the in-app button's words", "marg_flows.py", '"Send the whole list on WhatsApp" if en', '"Send the list" if en'),
     ("m3 the console line not added", "owner_console.py", '        out.insert(0, (L("g", "All Marg reports', '        0 and out.insert(0, (L("g", "All Marg reports'),
     ("m4 the line left at the bottom", "owner_console.py", '            b["lines"] = hit + list(b["lines"])', '            b["lines"] = list(b["lines"]) + hit'),
     ("m5 the line counted as something to act on", "owner_console.py", 'L("g", "All Marg reports', 'L("w", "All Marg reports'),
     ("m6 the fold's count not said again", "owner_console.py", '                m["label"] = re.sub(r"\\d+$", str(len(m["lines"])), str(m.get("label") or ""))', "                pass"),
     ("m7 the line to the wrong page", "owner_console.py", 'href="/finance/reports/flows", link="All Marg reports"', 'href="/finance/flows", link="All Marg reports"'),
     ("m8 the shared address not the list's", "marg_flows.py", 'SITE + PUBLIC, safe="")', 'SITE, safe="")')]
live = 0
for name, f, old, new in M:
    t = tempfile.mkdtemp(prefix="s1512m_"); d = os.path.join(t, "code"); shutil.copytree(NEW, d, symlinks=True)
    p = os.path.join(d, f); s = open(p, encoding="utf-8").read()
    if s.count(old) != 1:
        print("MUTANT-ANCHOR-MISSING", name, s.count(old)); live += 1; shutil.rmtree(t); continue
    open(p, "w", encoding="utf-8").write(s.replace(old, new))
    r = subprocess.run([sys.executable, "-B", "-W", "ignore", WALK, d, OLD, DB, SP], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
    w = [l for l in r.stdout.splitlines() if l.startswith("WALK ")]
    killed = bool(w) and w[-1].split()[1].split("/")[0] != w[-1].split()[1].split("/")[1]
    reds = [l.split()[1] for l in r.stdout.splitlines() if l.startswith("RED")]
    print("%s %s  %s" % ("killed" if killed else "LIVED ", name, " ".join(reds[:6])))
    live += 0 if killed else 1
    shutil.rmtree(t)
print("MUTANTS %d/%d killed" % (len(M) - live, len(M)))

#!/usr/bin/env python3
"""mutate_s1559.py <new code dir> <old code dir> <copy of finance.db> [first last] -- each mutant of the kit's files must turn the walk red."""
import os, shutil, subprocess, sys, tempfile
NEW, OLD, DB = [os.path.abspath(x) for x in sys.argv[1:4]]
WALK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "walk_s1559.py")
S, LF, OSH, PS, OB, H = "order_short.py", "look_first.py", "order_sheet.py", "porders_s454.py", "owner_book.py", "darpan_kal.html"
M = [("m1 a typing error not closed (the rule 10 times)", S, "if float(d[\"packs\"]) >= times * uo and", "if float(d[\"packs\"]) >= 10 * times * uo and"),
     ("m2 a second miss not asked (5 needed)", S, "        elif n >= 2:\n            d[\"action\"] = \"ask\"", "        elif n >= 5:\n            d[\"action\"] = \"ask\""),
     ("m3 his 'again' writes no again row", S, "        if not con.execute(\"SELECT 1 FROM order_s778_again WHERE ref=?\", (r[0],)).fetchone():\n            cur =",
      "        if False:\n            cur ="),
     ("m4 the old word not corrected", OSH, "            w = w.replace(\"goods came · \", \"not supplied (the rest of the bill came) · \", 1)", "            pass"),
     ("m5 no '→' line on the after card", LF, "                        ls.append(dict(kind=\"s1559o\", text=W[lid]))", "                        pass"),
     ("m6 the switch not read", S, "        return on(con) and setting(con, \"settle.on\", \"1\").strip() == \"1\"", "        return on(con)"),
     ("m7 a line not supplied left to S1179 (never decided)", S, "not str(l[\"reason\"] or \"\").startswith(\"not supplied -- dropped\"):",
      "not str(l[\"reason\"] or \"\").startswith(\"never -- dropped\"):"),
     ("m8 decisions not kept", S, "            _s1559_record(con, P)", "            pass"),
     ("m9 the tab's buttons in Latin", H, ">फिर मंगाओ</button>", ">Phir mangao</button>"),
     ("m10 his information line missing", OB, "                m[\"info\"].insert(0, dict(kind=\"s1559\",", "                (lambda **k: None)((0), **dict(kind=\"s1559\",")]
a, b = (int(sys.argv[4]), int(sys.argv[5])) if len(sys.argv) > 5 else (1, len(M))
live = 0
for name, f, old, new in M[a - 1:b]:
    t = tempfile.mkdtemp(prefix="s1559m_"); d = os.path.join(t, "code"); shutil.copytree(NEW, d, symlinks=True)
    p = os.path.join(d, f); s = open(p, encoding="utf-8").read()
    if s.count(old) != 1:
        print("MUTANT-ANCHOR-MISSING", name, s.count(old)); live += 1; shutil.rmtree(t); continue
    open(p, "w", encoding="utf-8").write(s.replace(old, new))
    r = subprocess.run([sys.executable, "-B", "-W", "ignore", WALK, d, OLD, DB], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
    w = [l for l in r.stdout.splitlines() if l.startswith("WALK ")]
    killed = bool(w) and w[-1].split()[1].split("/")[0] != w[-1].split()[1].split("/")[1]
    reds = [l.split()[1] for l in r.stdout.splitlines() if l.startswith("RED")]
    print("%s %s  %s" % ("killed" if killed else "LIVED ", name, " ".join(reds[:8])))
    live += 0 if killed else 1
    shutil.rmtree(t)
print("MUTANTS %d/%d killed" % (len(M[a - 1:b]) - live, len(M[a - 1:b])))

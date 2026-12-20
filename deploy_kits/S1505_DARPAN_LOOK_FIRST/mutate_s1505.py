#!/usr/bin/env python3
"""mutate_s1505.py <new code dir> <old code dir> <copy of finance.db> <copy of spine.db> -- each mutant of the kit's files must turn the walk red."""
import os, shutil, subprocess, sys, tempfile
NEW, OLD, DB, SP = [os.path.abspath(x) for x in sys.argv[1:5]]
WALK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "walk_s1505.py")
M = [("m1 the gate never holds", "look_first.py", "        if n > 0:\n            return dict(ok=False, error=\"look\"", "        if False:\n            return dict(ok=False, error=\"look\""),
     ("m2 the owner held too", "look_first.py", '            if OT.who_kind(con, who) == "owner":', "            if False:"),
     ("m3 Rakho not recorded", "look_first.py", '        record(con, who, lid, "keep", int(l.get("qty") or 0))', "        pass"),
     ("m4 a ✕ in the list below not counted", "darpan_book.py", "                if _LF.record(con, who,", "                if 0 and _LF.record(con, who,"),
     ("m5 Badlo does not bring a removed line back", "look_first.py",
      "            con.execute(\"DELETE FROM s454_line_edit WHERE src='sheet' AND ref=? AND item=? AND removed=1\", (str(lid), r[\"item\"]))", "            pass"),
     ("m6 changes after the OK", "look_first.py", '    if fr:\n        return _err("locked"', '    if False:\n        return _err("locked"'),
     ("m7 the 'dealer has none' reason not read", "look_first.py", "                    if na:\n", "                    if False:\n"),
     ("m8 the tab without the list", "darpan_kal.py", '                out = dict(out, look=c.get("look"), look_after=c.get("after"))', "                pass"),
     ("m9 no record of the taps", "look_first.py", "    _rec(con, key, int(line_id), r[0], answer, qty, who, at)\n", "    pass\n"),
     ("m10 Darpan's OK door not wrapped", "order_d1053.py", "        g = _LF.gate(con, who)\n", "        g = None\n"),
     ("m11 the switch not read", "look_first.py", '    return setting(con, "look.on") == "1"', "    return True")]
live = 0
for name, f, old, new in M:
    t = tempfile.mkdtemp(prefix="s1505m_"); d = os.path.join(t, "code"); shutil.copytree(NEW, d, symlinks=True)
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

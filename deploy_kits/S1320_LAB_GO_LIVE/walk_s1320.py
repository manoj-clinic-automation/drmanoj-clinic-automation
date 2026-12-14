#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1320.py <grants_s1320.py> <a tile_grants.json to work on (copied, never touched)> [mutant]
G1 the 8 logins gain 'Lab' . G2 nothing else in the file changes (every other user, every other key) . G3 applying twice
adds nothing more . G4 the same layout (indent 1, unescaped) and the result reads as a grants file . G5 check says
'not done' before, 'done' after.  Mutants: nodedupe, extrauser."""
import json
import os
import shutil
import subprocess
import sys
import tempfile

G, SRC = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
MUT = sys.argv[3] if len(sys.argv) > 3 else ""
T = tempfile.mkdtemp(prefix="w1320_")
RES = []
USERS = ("vikky", "shavez", "surendra", "shivani", "alisha", "sandeep", "bhawna", "manoj")


def check(n, ok, why=""):
    RES.append(bool(ok))
    print("%s %-3s %s" % ("GREEN" if ok else "RED  ", n, "" if ok else str(why)[:300]))


g = os.path.join(T, "g.py")
s = open(G, encoding="utf-8").read()
if MUT == "nodedupe":
    s = s.replace("        if TILE not in x:\n            x.append(TILE)", "        x.append(TILE)")
if MUT == "extrauser":
    s = s.replace('"bhawna", "manoj")', '"bhawna", "manoj", "darpan")')
open(g, "w", encoding="utf-8").write(s)
a = os.path.join(T, "a.json")
shutil.copy(SRC, a)
before = open(a, encoding="utf-8").read()


def run(*x):
    p = subprocess.run([sys.executable, "-B", g] + list(x), capture_output=True, text=True)
    return p.returncode, (p.stdout + p.stderr).strip()


c0 = run("check", a)
b = os.path.join(T, "b.json")
r1 = run("apply", a, b)
J0, J1 = json.loads(before), json.load(open(b, encoding="utf-8"))
check("G1", all("Lab" in J1["users"][u].get("extra", []) for u in USERS), r1)
same = all(J1["users"][u] == J0["users"][u] for u in J0["users"] if u not in USERS) and set(J1["users"]) == set(J0["users"])
same = same and all(J1[k] == J0[k] for k in J0 if k not in ("users", "version")) and J1["version"] == J0["version"] + 1
same = same and all({k: v for k, v in J1["users"][u].items() if k != "extra"} ==
                    {k: v for k, v in J0["users"].get(u, {}).items() if k != "extra"} and
                    [x for x in J1["users"][u].get("extra", []) if x != "Lab"] ==
                    [x for x in J0["users"].get(u, {}).get("extra", []) if x != "Lab"] for u in USERS)
check("G2", same, "something else changed")
c2 = os.path.join(T, "c.json")
run("apply", b, c2)
J2 = json.load(open(c2, encoding="utf-8"))
check("G3", all(J2["users"][u]["extra"].count("Lab") == 1 for u in USERS), [J2["users"][u]["extra"].count("Lab") for u in USERS])
raw = open(b, encoding="utf-8").read()
check("G4", raw == json.dumps(J1, indent=1, ensure_ascii=False) + "\n" and before.startswith('{\n "') and
      raw.startswith('{\n "') and open(a, encoding="utf-8").read() == before, "layout")
c1 = run("check", b)
check("G5", "not done" in c0[1] and "S1320 GRANTS: done" in c1[1], "%s / %s" % (c0, c1))
print("WALK %d/%d" % (sum(RES), len(RES)))
shutil.rmtree(T, ignore_errors=True)

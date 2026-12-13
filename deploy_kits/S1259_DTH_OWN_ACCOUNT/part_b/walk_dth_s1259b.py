#!/usr/bin/env python3
"""walk_dth_s1259b.py <dir with lab_agent.py> [mutant] -- kit S1259 (b): the DTH laptop finds the shared 'NK DTH Link'
where Drive for desktop really keeps it -- H:\\.shortcut-targets-by-id\\<id>\\NK DTH Link -- when My Drive holds only a
shortcut FILE of that name (seen on the laptop 13-Dec 13:32). Made-up drive folders in a temp folder.
Mutant: noshortcut (the new search taken out)."""
import importlib.util, json, os, sys, tempfile
TO = sys.argv[1]; MUT = sys.argv[2] if len(sys.argv) > 2 else ""; RES = []
def ok(n, c, why=""):
    RES.append(bool(c)); print("%s %s%s" % ("ok " if c else "RED", n, "" if c else " -- " + str(why)[:200]))
src = open(os.path.join(TO, "lab_agent.py"), encoding="utf-8").read()
if MUT == "noshortcut":
    a = 'if want and len(r) > 2 and r[1] == ":":'; assert src.count(a) == 1; src = src.replace(a, "if False:")
root = tempfile.mkdtemp(prefix="w1259b_"); os.chdir(root)
p = os.path.join(root, "lab_agent.py"); open(p, "w", encoding="utf-8").write(src)
spec = importlib.util.spec_from_file_location("la", p); A = importlib.util.module_from_spec(spec); spec.loader.exec_module(A)
os.environ["USERPROFILE"] = os.path.join(root, "nobody")
json.dump({"site": "dth", "archive_rel": ["NK DTH Link"]}, open(A.CONFIG_FILE, "w")); cfg = A.load_config()
H = "H:\\My Drive"; os.makedirs(H)
open(os.path.join(H, "NK DTH Link"), "w").write("shortcut"); open(os.path.join(H, "NK DTH Link (1)"), "w").write("shortcut")
ok("F0 the agent says S655.7", A.AGENT_VERSION == "S655.7", A.AGENT_VERSION)
ok("F1 only shortcut FILES and no target folder yet: nothing found (never a wrong Drive)", A.find_my_drive(cfg) is None, A.find_my_drive(cfg))
T = os.path.join("H:\\.shortcut-targets-by-id", "1nPQ5OGgIXAsjGrFBBN4tNpAKp0sZoKWi"); os.makedirs(os.path.join(T, "NK DTH Link"))
os.makedirs(os.path.join("H:\\.shortcut-targets-by-id", "0other", "Something else"))
md = A.find_my_drive(cfg)
ok("F2 the shared folder found where Drive keeps the shortcut's target", md == T, md)
ok("F3 its job and result folders are the shared folder's own", A.drive_in(md, cfg) == os.path.join(T, "NK DTH Link", "ToDTH")
   and A.drive_out(md, cfg) == os.path.join(T, "NK DTH Link", "FromDTH") and os.path.isdir(A.drive_out(md, cfg)), (A.drive_in(md, cfg), A.drive_out(md, cfg)))
G = "G:\\My Drive"; os.makedirs(os.path.join(G, "Clinic Data Archive")); os.makedirs(os.path.join(G, "Clinic Records"))
ok("F4 a clinic Drive on the PC is still never used on site dth", A.find_my_drive(cfg) == T, A.find_my_drive(cfg))
json.dump({"site": "lab"}, open(A.CONFIG_FILE, "w"))
ok("F5 LABPC unchanged: the clinic Drive", A.find_my_drive() == G, A.find_my_drive())
print("WALK %d/%d %s" % (sum(RES), len(RES), "GREEN" if all(RES) else "RED"))
sys.exit(0 if all(RES) else 1)

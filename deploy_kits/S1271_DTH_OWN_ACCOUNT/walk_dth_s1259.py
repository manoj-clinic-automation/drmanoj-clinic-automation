#!/usr/bin/env python3
"""walk_dth_s1259.py <dir with lab_agent.py> [mutant] -- kit S1259: on the DTH laptop the agent's Drive is the one that
holds 'NK DTH Link' (the single folder shared to the NK account), never the clinic Drive; LABPC unchanged.
Made-up drive letters as folders named 'G:\\My Drive' / 'H:\\My Drive' in a temp folder (no real Drive).
Mutant: fallback (on dth, a clinic Drive is taken when the link is missing)."""
import importlib.util, json, os, sys, tempfile
TO = sys.argv[1]; MUT = sys.argv[2] if len(sys.argv) > 2 else ""; RES = []
def ok(n, c, why=""):
    RES.append(bool(c)); print("%s %s%s" % ("ok " if c else "RED", n, "" if c else " -- " + str(why)[:200]))
src = open(os.path.join(TO, "lab_agent.py"), encoding="utf-8").read()
if MUT == "fallback":
    a = "                continue\n            if os.path.isdir(os.path.join(r, \"Clinic Records\"))"
    assert src.count(a) == 1; src = src.replace(a, "            if os.path.isdir(os.path.join(r, \"Clinic Records\"))")
root = tempfile.mkdtemp(prefix="w1259_"); os.chdir(root)
p = os.path.join(root, "lab_agent.py"); open(p, "w", encoding="utf-8").write(src)
spec = importlib.util.spec_from_file_location("la", p); A = importlib.util.module_from_spec(spec); spec.loader.exec_module(A)
os.environ["USERPROFILE"] = os.path.join(root, "nobody")
G, H = "G:\\My Drive", "H:\\My Drive"
os.makedirs(os.path.join(G, "Clinic Data Archive", "ToLab")); os.makedirs(os.path.join(G, "Clinic Records"))
ok("E0 the agent says S655.6", A.AGENT_VERSION == "S655.6", A.AGENT_VERSION)
dth = {"site": "dth", "archive_rel": ["NK DTH Link"]}
json.dump(dth, open(A.CONFIG_FILE, "w")); cfg = A.load_config()
ok("E1 the laptop with only the clinic Drive: NO Drive is used (never the clinic one)", A.find_my_drive(cfg) is None and A.find_my_drive() is None, A.find_my_drive(cfg))
os.makedirs(os.path.join(H, "NK DTH Link"))
md = A.find_my_drive(cfg)
ok("E2 with the NK Drive holding 'NK DTH Link': that Drive, not the clinic one", md == H, md)
ok("E3 its job and result folders are inside the shared folder", A.drive_in(md, cfg) == os.path.join(H, "NK DTH Link", "ToDTH")
   and A.drive_out(md, cfg) == os.path.join(H, "NK DTH Link", "FromDTH"), (A.drive_in(md, cfg), A.drive_out(md, cfg)))
json.dump({"site": "lab"}, open(A.CONFIG_FILE, "w")); cl = A.load_config()
ok("E4 LABPC unchanged: the clinic Drive, FromLab / ToLab", A.find_my_drive(cl) == G and os.path.basename(A.drive_in(G, cl)) == "ToLab", A.find_my_drive(cl))
json.dump(dth, open(A.CONFIG_FILE, "w"))
ok("E5 called with no settings, it reads config.json itself (the heartbeat and job passes call it so)", A.find_my_drive() == H, A.find_my_drive())
print("WALK %d/%d %s" % (sum(RES), len(RES), "GREEN" if all(RES) else "RED"))
sys.exit(0 if all(RES) else 1)

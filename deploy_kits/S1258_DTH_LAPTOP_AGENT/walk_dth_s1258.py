#!/usr/bin/env python3
"""walk_dth_s1258.py <dir with lab_agent.py + config_dth.json.kit + INSTALL_DTH_AGENT.bat> [mutant] -- kit S1258: the
lab agent S655.5 with site=dth on a made-up Drive and Labmate (no real file). LABPC (site lab, the default) keeps
FromLab / ToLab and labpc_ copies; the DTH laptop (site dth) uses FromDTH / ToDTH and dthpc_ copies; a wrong site
falls back to lab; the DTH config keeps copies, the server upload and server jobs OFF; the installer refuses on LABPC,
needs the clinic Drive, writes only DTH names. Mutants: samein (drive_in ignores the site), samename (copies always labpc_)."""
import importlib.util, json, os, sys, tempfile, time, zipfile
TO = sys.argv[1]; MUT = sys.argv[2] if len(sys.argv) > 2 else ""; RES = []
def ok(n, c, why=""):
    RES.append(bool(c)); print("%s %s%s" % ("ok " if c else "RED", n, "" if c else " -- " + str(why)[:200]))
src = open(os.path.join(TO, "lab_agent.py"), encoding="utf-8").read()
def sub(a, b):
    global src
    assert src.count(a) == 1, a[:60]; src = src.replace(a, b)
if MUT == "samein":
    sub('["ToDTH" if cfg.get("site") == "dth" else "ToLab"]', '["ToLab"]')
if MUT == "samename":
    sub('("dthpc" if cfg.get("site") == "dth" else "labpc", stamp)', '("labpc", stamp)')
root = tempfile.mkdtemp(prefix="w1258_")
p = os.path.join(root, "lab_agent.py"); open(p, "w", encoding="utf-8").write(src)
spec = importlib.util.spec_from_file_location("la", p); A = importlib.util.module_from_spec(spec); spec.loader.exec_module(A)
md = os.path.join(root, "My Drive"); os.makedirs(os.path.join(md, "Clinic Data Archive"))
lm = os.path.join(root, "Labmate"); os.makedirs(lm); open(os.path.join(lm, "lab.mdb"), "wb").write(b"MADEUP" * 100)
ok("D0 the agent says S655.5", A.AGENT_VERSION == "S655.5", A.AGENT_VERSION)
json.dump({"labmate_dir": lm}, open(A.CONFIG_FILE, "w")); c_lab = A.load_config()
ok("D1 LABPC (no site in its config): site lab, FromLab / ToLab as before", c_lab.get("site") == "lab"
   and os.path.basename(A.drive_out(md, c_lab) or "") == "FromLab" and os.path.basename(A.drive_in(md, c_lab) or "") == "ToLab",
   (c_lab.get("site"), A.drive_out(md, c_lab), A.drive_in(md, c_lab)))
kit = json.load(open(os.path.join(TO, "config_dth.json.kit"), encoding="utf-8")); kit["labmate_dir"] = lm
json.dump(kit, open(A.CONFIG_FILE, "w")); c_dth = A.load_config()
ok("D2 the DTH laptop: FromDTH / ToDTH -- never the lab's folders", c_dth.get("site") == "dth"
   and os.path.basename(A.drive_out(md, c_dth) or "") == "FromDTH" and os.path.basename(A.drive_in(md, c_dth) or "") == "ToDTH",
   (A.drive_out(md, c_dth), A.drive_in(md, c_dth)))
names = {}
for tag, cfg in (("lab", c_lab), ("dth", c_dth)):
    z = A.build_snapshot(dict(cfg, labmate_dir=lm))
    names[tag] = z[1]
    try: os.remove(z[0])
    except OSError: pass
ok("D3 copies are named by machine: labpc_ on LABPC, dthpc_ on the laptop", names["lab"].startswith("labpc_") and names["dth"].startswith("dthpc_")
   and all(A.SNAP_NAME_RE.match(n) for n in names.values()), names)
json.dump({"site": "x"}, open(A.CONFIG_FILE, "w"))
ok("D4 an unknown site falls back to lab", A.load_config().get("site") == "lab")
json.dump(kit, open(A.CONFIG_FILE, "w")); c_dth = A.load_config()
st = A.new_state(); st["started_ts"] = time.time() - 3600; sent = []
A.send_snapshot = lambda *a: sent.append(a) or None
open(os.path.join(lm, "lab.mdb"), "r+b").write(b"CHANGED"); A.snapshot_look(st, c_dth); st["snapshot"]["look_since"] = time.time() - 600; A.snapshot_look(st, c_dth)
A.snapshot_pass(st, c_dth)
ok("D5 the DTH config sends no Labmate copy, no server upload, no server jobs", not sent and not c_dth["snapshot_enabled"]
   and not c_dth["direct_upload"] and not c_dth["server_jobs"], (len(sent), c_dth["snapshot_enabled"], c_dth["direct_upload"]))
b = open(os.path.join(TO, "INSTALL_DTH_AGENT.bat"), encoding="utf-8", newline="").read()
ok("D6 the installer refuses on LABPC, stops without the clinic Drive, uses only DTH names and the DTH config",
   'if /i "%COMPUTERNAME%"=="LABPC"' in b and "FromLab" not in b and "lab_public_key" not in b and "config_dth.json.kit" in b
   and 'goto :stop' in b.split("the clinic Drive (My Drive")[1][:200] and "\r\n" in b and "config.json.kit\"" not in b)
print("WALK %d/%d %s" % (sum(RES), len(RES), "GREEN" if all(RES) else "RED"))
sys.exit(0 if all(RES) else 1)

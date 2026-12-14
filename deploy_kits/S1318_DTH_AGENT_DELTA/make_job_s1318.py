#!/usr/bin/env python3
"""make_job_s1318.py <dthpc dir> <S655.7 was agent> <the S1313 job (holds LIBS_B64)> <out dir> -- writes j_dth_S1318.py
and j_dth_undo_S1318.py (unsigned; lab_sign.py signs them on manojz)."""
import base64, hashlib, os, re, sys

PC, OLD, J13, OUT = sys.argv[1:5]
agent = open(os.path.join(PC, "lab_agent.py"), "rb").read()
delta = open(os.path.join(PC, "lab_delta.py"), "rb").read()
old = open(OLD, "rb").read()
libs = base64.b64decode(re.search(r'^LIBS_B64 = "([A-Za-z0-9+/=]+)"', open(J13).read(), re.M).group(1))
md = lambda b: hashlib.md5(b).hexdigest()
assert md(old).startswith("62b884b5")
os.makedirs(OUT, exist_ok=True)

J = '''# timeout=300
# S1318_DTH_AGENT_DELTA (NK Pathology, session 701, 14-Dec-2026) -- the DTH laptop agent S655.7 -> S655.8 and its
# sending switched on: Labmate copies (dthpc_) and the 2-minute SMALL UPDATE to the clinic server, where they go into
# their OWN database (S1317, installed 07:59) -- never mixed with the lab PC's. Server jobs stay OFF (the server refuses
# them for this computer anyway). Refuses on LABPC, unless the running agent is S655.7 (62b884b5) and config.json says
# site dth. Places libs\\access_libs.zip and lab_delta.py, merges config.json (direct_upload, snapshot_enabled,
# delta_enabled on; server_jobs off; the old config kept as config.json.bak_S1318), then lab_agent.py.new -- the agent
# compiles it, keeps the old as .prev, restarts under the guard, and the guard puts .prev back if the new one dies.
AGENT_B64 = "%s"
DELTA_B64 = "%s"
LIBS_B64 = "%s"
import base64, hashlib, json, os, shutil, sys
D = r"C:\\ClinicLabAgent"
A = os.path.join(D, "lab_agent.py"); C = os.path.join(D, "config.json")
WAS, NEW = "%s", "%s"
DMD5, LMD5 = "%s", "%s"
def md5(p):
    return hashlib.md5(open(p, "rb").read()).hexdigest()
def put(path, body, want):
    assert hashlib.md5(body).hexdigest() == want
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".s1318.tmp"; open(tmp, "wb").write(body); os.replace(tmp, path)
    assert md5(path) == want
    print("placed %%s (%%d bytes, md5 %%s)" %% (path, len(body), want[:8]))
print("computer %%s . running agent %%s" %% (os.environ.get("COMPUTERNAME", ""), md5(A)))
if os.environ.get("COMPUTERNAME", "").upper() == "LABPC":
    print("STOP: this is LABPC -- nothing changed"); sys.exit(1)
live = md5(A)
if live == NEW:
    print("ALREADY: S655.8 is running"); sys.exit(0)
if live != WAS:
    print("STOP: the running agent is not S655.7 -- nothing changed"); sys.exit(1)
cfg = json.load(open(C, encoding="utf-8"))
if cfg.get("site") != "dth":
    print("STOP: config.json is not site dth -- nothing changed"); sys.exit(1)
print("Labmate folder %%s . lab.mdb there: %%s" %% (cfg.get("labmate_dir"), os.path.isfile(os.path.join(str(cfg.get("labmate_dir") or ""), "lab.mdb"))))
put(os.path.join(D, "libs", "access_libs.zip"), base64.b64decode(LIBS_B64), LMD5)
put(os.path.join(D, "lab_delta.py"), base64.b64decode(DELTA_B64), DMD5)
shutil.copy2(C, C + ".bak_S1318")
cfg.update({"direct_upload": True, "snapshot_enabled": True, "delta_enabled": True, "server_jobs": False})
tmp = C + ".s1318.tmp"; open(tmp, "w", encoding="utf-8").write(json.dumps(cfg, indent=1)); os.replace(tmp, C)
print("config.json: direct_upload on . snapshot_enabled on . delta_enabled on . server_jobs off (old kept as config.json.bak_S1318)")
body = base64.b64decode(AGENT_B64)
assert hashlib.md5(body).hexdigest() == NEW
tmp = os.path.join(D, "lab_agent.py.s1318.tmp"); open(tmp, "wb").write(body); os.replace(tmp, os.path.join(D, "lab_agent.py.new"))
print("lab_agent.py.new placed (md5 %%s) -- the agent takes it within seconds and restarts as S655.8" %% NEW[:8])
''' % (base64.b64encode(agent).decode(), base64.b64encode(delta).decode(), base64.b64encode(libs).decode(),
       md(old), md(agent), md(delta), md(libs))

U = '''# timeout=300
# S1318 UNDO (NK Pathology, session 701) -- the DTH laptop: sending OFF again (config.json.bak_S1318 put back) and the
# agent S655.8 -> S655.7. Refuses on LABPC, unless the running agent is S655.8 (%s).
AGENT_B64 = "%s"
import base64, hashlib, os, shutil, sys
D = r"C:\\ClinicLabAgent"
A = os.path.join(D, "lab_agent.py"); C = os.path.join(D, "config.json")
WAS, NEW = "%s", "%s"
if os.environ.get("COMPUTERNAME", "").upper() == "LABPC":
    print("STOP: this is LABPC -- nothing changed"); sys.exit(1)
live = hashlib.md5(open(A, "rb").read()).hexdigest()
print("running agent md5 %%s" %% live)
if live == NEW:
    print("ALREADY: S655.7 is running"); sys.exit(0)
if live != WAS:
    print("STOP: the running agent is not S655.8 -- nothing changed"); sys.exit(1)
if os.path.isfile(C + ".bak_S1318"):
    shutil.copy2(C + ".bak_S1318", C); print("config.json put back (sending OFF)")
body = base64.b64decode(AGENT_B64)
assert hashlib.md5(body).hexdigest() == NEW
tmp = os.path.join(D, "lab_agent.py.s1318.tmp"); open(tmp, "wb").write(body); os.replace(tmp, os.path.join(D, "lab_agent.py.new"))
print("lab_agent.py.new placed (md5 %%s) -- the agent restarts as S655.7" %% NEW[:8])
''' % (md(agent)[:8], base64.b64encode(old).decode(), md(agent), md(old))

open(os.path.join(OUT, "j_dth_S1318.py"), "w", newline="\n").write(J)
open(os.path.join(OUT, "j_dth_undo_S1318.py"), "w", newline="\n").write(U)
print("agent %s . lab_delta %s . libs %s" % (md(agent)[:8], md(delta)[:8], md(libs)[:8]))

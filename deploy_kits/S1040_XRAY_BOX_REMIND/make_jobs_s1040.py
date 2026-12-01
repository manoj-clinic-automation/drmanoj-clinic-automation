#!/usr/bin/env python3
"""Makes the three reception-PC jobs of S1040 from the kit's own bytes:
  jobs/j_send_S1040_1.py   -- S1030.1 -> S1040.1 through the agent's own update path (writes .new only if S1030.1 runs)
  jobs/j_read_S1040.py     -- READ-ONLY after: which agent runs, the x-ray name lines of agent.log (counts only)
  jobs/j_undo_S1040.py     -- S1040.1 -> S1030.1 the same way (only if S1040.1 runs)
python make_jobs_s1040.py <kit dir>"""
import base64, hashlib, os, sys, zlib
K = os.path.abspath(sys.argv[1]); J = os.path.join(K, "jobs"); os.makedirs(J, exist_ok=True)
NEW = open(os.path.join(K, "to", "reception_agent.py"), "rb").read(); OLD = open(os.path.join(K, "from", "reception_agent.py"), "rb").read()
md = lambda b: hashlib.md5(b).hexdigest()
assert md(OLD) == "f289bedb7e0b7f75230b4eaa7b69422f", "from/ is not S1030.1"
assert md(NEW) == open(os.path.join(K, "TO_PINS.md5")).read().split()[0], "to/ is not the pinned S1040.1"
def b64(b):
    s = base64.b64encode(zlib.compress(b, 9)).decode(); return "\n".join(s[i:i + 100] for i in range(0, len(s), 100))
def swap(title, why, raw, want, frm, frm_name, want_name):
    return ('''# timeout=120
# %s
# %s
# Through the agent's own update path (compiled first; .prev keeps the old one; the guard puts it back if the new one dies).
import base64, hashlib, os, zlib
ROOT = "C:" + chr(92) + "ClinicAgent"
WANT = "%s"
FROM = "%s"
raw = zlib.decompress(base64.b64decode("""
%s
"""))
assert hashlib.md5(raw).hexdigest() == WANT, "the embedded agent is not the expected bytes -- nothing written"
compile(raw.decode("utf-8"), "reception_agent.py", "exec")
cur = hashlib.md5(open(os.path.join(ROOT, "reception_agent.py"), "rb").read()).hexdigest()
print("running agent md5:", cur)
if cur == WANT:
    print("already %s -- nothing to do")
elif cur != FROM:
    print("the running agent is not %s -- NOTHING WRITTEN; read the kit before sending again")
elif os.path.exists(os.path.join(ROOT, "reception_agent.py.new")):
    print("a reception_agent.py.new is already waiting -- NOTHING WRITTEN")
else:
    tmp = os.path.join(ROOT, "reception_agent.py.new.part")
    with open(tmp, "wb") as fh:
        fh.write(raw)
    os.replace(tmp, os.path.join(ROOT, "reception_agent.py.new"))
    print("reception_agent.py.new written, %%d bytes, md5 %%s -- the agent takes it when this job ends" %% (len(raw), WANT))
''' % (title, why, want, frm, b64(raw), want_name, frm_name))
open(os.path.join(J, "j_send_S1040_1.py"), "w", newline="\n").write(swap(
    "S587 -- the reception agent S1030.1 -> S1040.1 (kit S1040_XRAY_BOX_REMIND): the X-ray name box closed by a stray Enter",
    "comes back two minutes later while the photo is still badly named in the inbox (at most five times).",
    NEW, md(NEW), md(OLD), "S1030.1", "S1040.1"))
open(os.path.join(J, "j_undo_S1040.py"), "w", newline="\n").write(swap(
    "S587 UNDO -- the reception agent S1040.1 -> S1030.1 (kit S1040_XRAY_BOX_REMIND): the box shows once again, as before;",
    "everything else is as before S1040.",
    OLD, md(OLD), md(NEW), "S1040.1", "S1030.1"))
open(os.path.join(J, "j_read_S1040.py"), "w", newline="\n").write('''# timeout=60
# S587 -- READ-ONLY after the S1040 send: which agent runs, and the x-ray name lines of agent.log (counts and times only, no names).
import hashlib, json, os, time
R = "C:" + chr(92) + "ClinicAgent"
def md5(p):
    try:
        return hashlib.md5(open(p, "rb").read()).hexdigest()
    except OSError:
        return "-"
print("now:", time.strftime("%Y-%m-%d %H:%M:%S"))
for n in ("reception_agent.py", "reception_agent.py.new", "reception_agent.py.prev", "reception_agent.py.failed", "reception_agent.py.rejected"):
    p = os.path.join(R, n)
    print("%-28s %s  %s" % (n, md5(p), os.path.getsize(p) if os.path.exists(p) else "-"))
try:
    hb = json.load(open(os.path.join(R, "heartbeat.json"), encoding="utf-8"))
    print("heartbeat: agent", hb.get("agent_version"), "| started", hb.get("agent_started"), "| written", hb.get("written_at"))
    print("my_drive set:", bool(hb.get("my_drive")), "| attention:", hb.get("attention"))
except Exception as ex:
    print("heartbeat.json not read:", type(ex).__name__)
try:
    cfg = json.load(open(os.path.join(R, "config.json"), encoding="utf-8"))
    print("config xray_name_*:", {k: v for k, v in cfg.items() if k.startswith("xray_name")} or "(defaults)")
except Exception as ex:
    print("config not read:", type(ex).__name__)
try:
    lines = open(os.path.join(R, "agent.log"), encoding="utf-8", errors="replace").read().splitlines()
    keep = [l for l in lines if ("x-ray name" in l or "starting" in l or "update" in l or "CRASH" in l)]
    print("--- agent.log: %d lines; last 15 x-ray-name/start/update lines" % len(lines))
    for l in keep[-15:]:
        print("  ", l[:160])
except OSError as ex:
    print("agent.log not read:", type(ex).__name__)
''')
for n in sorted(os.listdir(J)):
    p = os.path.join(J, n); compile(open(p).read(), n, "exec"); print(n, md(open(p, "rb").read()), os.path.getsize(p))

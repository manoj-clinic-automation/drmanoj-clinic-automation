# timeout=60
# S582 -- READ-ONLY after the S1030 send: which agent runs, and the x-ray name lines of agent.log (counts and times only, no names).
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

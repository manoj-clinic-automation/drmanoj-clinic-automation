# timeout=120
# S1678_LAB_PC_HOURLY_COPY (the parent, S792, 26-Dec-2026; D9_NK_REVIEW fix 2; board planned_S792_labpc_config) -- the lab PC's FULL
# Labmate copy every 60 minutes inside the working hours instead of every 15 (the 2-minute small updates are not touched): the
# server's lab reader takes the lab database's lock a quarter as often. config.json only; the agent reads it again on its next round
# (no restart). Refuses unless the value now is 15. Keeps config.json.bak_S1678. Prints the setting's value only.
import json, os, shutil, sys
D = os.environ.get("S1678_D", r"C:\ClinicLabAgent")
C = os.path.join(D, "config.json")
KEY, WAS, NEW = "snapshot_work_minutes", 15, 60
try:
    cfg = json.load(open(C, encoding="utf-8"))
except (OSError, ValueError) as ex:
    print("STOP: config.json not read (%s) -- nothing changed" % type(ex).__name__); sys.exit(1)
if not isinstance(cfg, dict):
    print("STOP: config.json is not a settings object -- nothing changed"); sys.exit(1)
now = cfg.get(KEY, "(not set: the agent's default 15)")
print("%s now: %s" % (KEY, now))
if now == NEW:
    print("ALREADY: %s is %d" % (KEY, NEW)); sys.exit(0)
if now not in (WAS, "(not set: the agent's default 15)"):
    print("STOP: %s is not %d -- nothing changed" % (KEY, WAS)); sys.exit(1)
b = C + ".bak_S1678"
if not os.path.exists(b):
    shutil.copy2(C, b)
cfg[KEY] = NEW
tmp = C + ".s1678.tmp"
with open(tmp, "w", encoding="utf-8") as fh:
    json.dump(cfg, fh, ensure_ascii=False, indent=1)
back = json.load(open(tmp, encoding="utf-8"))
if back.get(KEY) != NEW or set(back) != set(cfg):
    os.remove(tmp); print("STOP: the new file did not read back -- nothing changed"); sys.exit(1)
os.replace(tmp, C)
print("%s set to %d (backup config.json.bak_S1678); the agent takes it on its next round" % (KEY, json.load(open(C, encoding="utf-8"))[KEY]))

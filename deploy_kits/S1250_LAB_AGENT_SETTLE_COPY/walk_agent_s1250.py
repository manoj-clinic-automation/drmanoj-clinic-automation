#!/usr/bin/env python3
"""walk_agent_s1250.py <dir with lab_agent.py> [mutant] -- kit S1250: the lab agent S655.4 on a made-up Labmate folder
(no real file). A copy goes ~1 minute after Labmate goes still following a change; never while it keeps changing; never
for content the server already has; never two within the minimum gap; nothing before the start delay, while a copy is
pending, after a failure inside the retry wait, or with snapshots off; the settings are clamped; the main loop calls it.
Mutants: nosettle (send at the first look of a change), nogap (minimum gap ignored), noskip (sent although unchanged)."""
import importlib.util, json, os, sys, tempfile, time, zipfile
TO = sys.argv[1]; MUT = sys.argv[2] if len(sys.argv) > 2 else ""; RES = []
def ok(n, c, why=""):
    RES.append(bool(c)); print("%s %s%s" % ("ok " if c else "RED", n, "" if c else " -- " + str(why)[:220]))
src = open(os.path.join(TO, "lab_agent.py"), encoding="utf-8").read()
def sub(a, b):
    global src
    assert src.count(a) == 1, a[:60]; src = src.replace(a, b)
if MUT == "nosettle":
    sub('    if t - s.get("look_since", t) < cfg["snapshot_settle_seconds"]:\n        return False\n', '')
if MUT == "nogap":
    sub('    if t - (s.get("last_ok_ts") or 0) < cfg["snapshot_min_gap_seconds"]:\n        return False\n', '')
if MUT == "noskip":
    sub('    if now_stamp == s.get("last_stamp"):                # the server already has this content\n        s["look_stamp"], s["look_since"] = now_stamp, t\n        return False\n', '')
root = tempfile.mkdtemp(prefix="w1250_")
p = os.path.join(root, "lab_agent.py"); open(p, "w", encoding="utf-8").write(src)
spec = importlib.util.spec_from_file_location("la", p); A = importlib.util.module_from_spec(spec); spec.loader.exec_module(A)
lm = os.path.join(root, "Labmate"); os.makedirs(lm); mdb = os.path.join(lm, "lab.mdb")
open(mdb, "wb").write(b"MADEUP-A" * 500)
json.dump({"labmate_dir": lm}, open(A.CONFIG_FILE, "w")); cfg = A.load_config()
ok("L0 the agent says S655.4; settle 60 s, look 30 s, gap 300 s", A.AGENT_VERSION == "S655.4" and cfg["snapshot_settle_seconds"] == 60
   and cfg["snapshot_look_seconds"] == 30 and cfg["snapshot_min_gap_seconds"] == 300, (A.AGENT_VERSION, cfg.get("snapshot_settle_seconds")))
sends = []; FAIL = [None]
def fake_send(cfg, zpath, name, sha, size, files):
    if FAIL[0]:
        return FAIL[0]
    sends.append(zipfile.ZipFile(zpath).read("lab.mdb")); return None
A.send_snapshot = fake_send
st = A.new_state(); st["started_ts"] = time.time() - 3600
A.snapshot_once(st, cfg)
ok("L1 a first copy kept (the server's state)", len(sends) == 1, len(sends))
s = st["snapshot"]
def back(sec_since=0, sec_ok=0):
    if "look_since" in s: s["look_since"] -= sec_since
    s["last_ok_ts"] -= sec_ok
def look():
    return A.snapshot_look(st, cfg)
look(); back(600, 600); look(); look()
ok("L2 nothing changed: three looks, nothing sent", len(sends) == 1, len(sends))
open(mdb, "r+b").write(b"MADEUP-B")
look()
ok("L3 a change is seen but not sent at the first look (it may still be changing)", len(sends) == 1, len(sends))
back(40); look()
ok("L4 still for only 40 s: not yet", len(sends) == 1, len(sends))
back(30); r = look()
ok("L5 still for 70 s (> 60): SENT, with the new bytes; the kept stamp is the new content", r and len(sends) == 2 and sends[-1][:8] == b"MADEUP-B"
   and s.get("last_stamp") == A.labmate_stamp(cfg), (r, len(sends)))
back(600); look()
ok("L6 the same content again later: not resent", len(sends) == 2, len(sends))
for i in range(4):
    open(mdb, "r+b").write(("MADEUP-%d" % i).encode()); back(70, 900); look()
ok("L7 changing at every look (typing): nothing sent while it keeps changing", len(sends) == 2, len(sends))
back(70); look()
ok("L8 then still for 70 s: sent", len(sends) == 3, len(sends))
open(mdb, "r+b").write(b"MADEUP-C"); look(); back(120, 0); look()
ok("L9 a change that settles 2 min after the last copy: held by the 5-minute gap", len(sends) == 3, len(sends))
back(0, 400); look()
ok("L10 once the gap has passed: sent", len(sends) == 4, len(sends))
open(mdb, "r+b").write(b"MADEUP-D"); FAIL[0] = "finish: the server said NO"; look(); back(120, 600); look()
ok("L11 a failed send: counted as a failure, the zip kept pending", s["fail_streak"] == 1 and s.get("pending"), (s["fail_streak"], bool(s.get("pending"))))
FAIL[0] = None; n = len(sends); back(120, 600); look()
ok("L12 while a copy is pending, the look leaves it to the regular pass (no second build)", len(sends) == n, len(sends))
s["pending"] = None; s["last_try"] = time.time(); look(); back(120, 600); look()
ok("L13 inside the retry wait after a failure: nothing", len(sends) == n, len(sends))
s["last_try"] -= 21 * 60; back(120, 600); look()
ok("L14 after the retry wait: sent", len(sends) == n + 1, len(sends))
st2 = A.new_state(); st2["started_ts"] = time.time() - 10
open(mdb, "r+b").write(b"MADEUP-E"); A.snapshot_look(st2, cfg); st2["snapshot"]["look_since"] = time.time() - 300; A.snapshot_look(st2, cfg)
ok("L15 inside the start delay (PC just woke): nothing", len(sends) == n + 1, len(sends))
st3 = A.new_state(); st3["started_ts"] = time.time() - 3600
A.snapshot_look(st3, cfg); st3["snapshot"]["look_since"] = time.time() - 300; r3 = A.snapshot_look(st3, cfg)
ok("L16 after a restart, a change made meanwhile is sent once still (the last kept copy read from the sent list)",
   r3 and len(sends) == n + 2, (r3, len(sends)))
cfg_off = dict(cfg); cfg_off["snapshot_enabled"] = False
open(mdb, "r+b").write(b"MADEUP-F"); st4 = A.new_state(); st4["started_ts"] = time.time() - 3600
A.snapshot_look(st4, cfg_off); st4["snapshot"]["look_since"] = time.time() - 300; A.snapshot_look(st4, cfg_off)
m = len(sends)
ok("L17 snapshots switched off: the look sends nothing", len(sends) == m, len(sends))
json.dump({"labmate_dir": lm, "snapshot_settle_seconds": 5, "snapshot_min_gap_seconds": 10, "snapshot_look_seconds": "x"}, open(A.CONFIG_FILE, "w"))
c2 = A.load_config()
ok("L18 settings clamped: settle >= 30 s, gap >= 120 s, a bad look value -> 30 s", c2["snapshot_settle_seconds"] == 30
   and c2["snapshot_min_gap_seconds"] == 120 and c2["snapshot_look_seconds"] == 30, (c2["snapshot_settle_seconds"], c2["snapshot_min_gap_seconds"], c2["snapshot_look_seconds"]))
ok("L19 the main loop looks every snapshot_look_seconds unless switched off, and a look's time is not a clock jump",
   'if not off and time.time() - last_look >= cfg["snapshot_look_seconds"]:' in src and "                snapshot_look(st, cfg)\n" in src
   and "last_look = last_tick = time.time()" in src and "last_look = 0.0" in src)
ok("L20 the heartbeat says how many copies went when still", "sent_when_still" in json.dumps(A.snapshot_facts(st, cfg)))
# L16 proper: a fresh state with content equal to the last kept copy
st5 = A.new_state(); st5["started_ts"] = time.time() - 3600; A.snapshot_once(st5, cfg)
time.sleep(1.1)
st6 = A.new_state(); st6["started_ts"] = time.time() - 3600
k = len(sends); A.snapshot_look(st6, cfg); st6["snapshot"]["look_since"] = time.time() - 300; A.snapshot_look(st6, cfg)
ok("L21 restart with the file exactly as the server last kept it: nothing sent", len(sends) == k, (len(sends), k))
print("WALK %d/%d %s" % (sum(RES), len(RES), "GREEN" if all(RES) else "RED"))
sys.exit(0 if all(RES) else 1)

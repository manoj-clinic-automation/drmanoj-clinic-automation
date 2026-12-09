#!/usr/bin/env python3
"""walk_agent_s1205.py <dir with lab_agent.py> [mutant] -- kit S1205: the lab agent's new copy timing walked on a made-up
Labmate folder (no real file): 15 minutes inside working hours, 3 hours outside, an unchanged lab.mdb not sent (also
after a restart), lab.mdb only, the Docterz warning off, the settings checked. Mutants: noskip, nowork, captdata, docterz."""
import importlib.util, json, os, shutil, sys, tempfile, time
TO = sys.argv[1]; MUT = sys.argv[2] if len(sys.argv) > 2 else ""; RES = []
def ok(n, c, why=""):
    RES.append(bool(c)); print("%s %s%s" % ("ok " if c else "RED", n, "" if c else " -- " + str(why)[:200]))
src = open(os.path.join(TO, "lab_agent.py"), encoding="utf-8").read()
def sub(a, b):
    global src
    assert src.count(a) == 1, a[:60]; src = src.replace(a, b)
if MUT == "noskip":
    sub('        if now_stamp and s.get("last_stamp") == now_stamp:', '        if False:')
if MUT == "nowork":
    sub('    return cfg["snapshot_work_minutes"] * 60 if inside else', '    return cfg["snapshot_every_hours"] * 3600 if inside else')
if MUT == "captdata":
    sub('    "labmate_files": ["lab.mdb"],', '    "labmate_files": ["lab.mdb", "Captdata.mdb"],')
if MUT == "docterz":
    sub('is False and cfg.get("watch_docterz"):', 'is False:')
root = tempfile.mkdtemp(prefix="w1205_")
p = os.path.join(root, "lab_agent.py"); open(p, "w", encoding="utf-8").write(src)
spec = importlib.util.spec_from_file_location("la", p); A = importlib.util.module_from_spec(spec); spec.loader.exec_module(A)
lm = os.path.join(root, "Labmate"); os.makedirs(lm)
open(os.path.join(lm, "lab.mdb"), "wb").write(b"x" * 1000); open(os.path.join(lm, "Captdata.mdb"), "wb").write(b"y" * 10)
json.dump({"labmate_dir": lm}, open(A.CONFIG_FILE, "w"))
cfg = A.load_config()
ok("A1 lab.mdb only (Captdata.mdb no longer copied); 15 min . 07:30-21:30 . skip unchanged . Docterz off",
   cfg["labmate_files"] == ["lab.mdb"] and cfg["snapshot_work_minutes"] == 15 and cfg["snapshot_work_hours"] == "07:30-21:30"
   and cfg["snapshot_skip_unchanged"] is True and cfg["watch_docterz"] is False, cfg)
def at(h, m):
    lt = time.localtime(); return time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, h, m, 0, 0, 0, -1))
ok("A2 every 15 minutes inside working hours (07:30, 12:00, 21:29)",
   all(A.snap_interval(cfg, at(h, m)) == 900 for h, m in ((7, 30), (12, 0), (21, 29))), [A.snap_interval(cfg, at(h, m)) for h, m in ((7, 30), (12, 0), (21, 29))])
ok("A3 every 3 hours outside them (07:29, 21:30, 02:00)",
   all(A.snap_interval(cfg, at(h, m)) == 10800 for h, m in ((7, 29), (21, 30), (2, 0))), [A.snap_interval(cfg, at(h, m)) for h, m in ((7, 29), (21, 30), (2, 0))])
bad = dict(cfg); json.dump({"labmate_dir": lm, "snapshot_work_minutes": 1, "snapshot_work_hours": "7-9"}, open(A.CONFIG_FILE, "w"))
c2 = A.load_config()
ok("A4 a setting out of range is held: never more often than 5 minutes; a bad hours text -> the default",
   c2["snapshot_work_minutes"] == 5 and c2["snapshot_work_hours"] == "07:30-21:30", (c2["snapshot_work_minutes"], c2["snapshot_work_hours"]))
json.dump({"labmate_dir": lm}, open(A.CONFIG_FILE, "w")); cfg = A.load_config()
calls = []
def fake_once(st, cfg):
    calls.append(time.time()); s = st["snapshot"]; files = [{"name": n, "bytes": b, "modified": m} for n, (b, m) in A.labmate_stamp(cfg).items()]
    s["last_ok_ts"] = time.time(); s["due_at"] = time.time() + A.snap_interval(cfg); s["last_stamp"] = {f["name"]: [f["bytes"], f["modified"]] for f in files}
    s["last_sent"], s["sent"] = A.iso(), s["sent"] + 1
    sent = A._snap_sent_read(); sent["labpc_20261209_%04d.zip" % len(calls)] = {"stamp": s["last_stamp"]}; A._snap_sent_write(sent)
    return "x", None
A.snapshot_once = fake_once
st = A.new_state(); st["started_ts"] = time.time() - 3600
A.snapshot_pass(st, cfg)
ok("A5 the first copy is sent at once", len(calls) == 1, calls)
st["snapshot"]["last_ok_ts"] -= 3 * 3600; st["snapshot"]["due_at"] = 0
A.snapshot_pass(st, cfg)
ok("A6 nothing changed in lab.mdb since the last copy kept: NOT sent, counted as skipped", len(calls) == 1 and st["snapshot"].get("skipped") == 1, (len(calls), st["snapshot"].get("skipped")))
time.sleep(1.1); open(os.path.join(lm, "lab.mdb"), "ab").write(b"z")
st["snapshot"]["last_ok_ts"] -= 3 * 3600; st["snapshot"]["due_at"] = 0
A.snapshot_pass(st, cfg)
ok("A7 lab.mdb changed: sent", len(calls) == 2, len(calls))
st2 = A.new_state(); st2["started_ts"] = time.time() - 3600
A.snapshot_pass(st2, cfg)
ok("A8 after a restart (the agent updated, the PC woke): an unchanged lab.mdb is still not sent -- judged on the last copy kept",
   len(calls) == 2 and st2["snapshot"].get("skipped") == 1, (len(calls), st2["snapshot"]))
st3 = A.new_state(); st3["started_ts"] = time.time() - 3600; st3["snapshot"]["last_ok_ts"] = time.time() - 60; st3["snapshot"]["due_at"] = time.time() + 9999
time.sleep(1.1); open(os.path.join(lm, "lab.mdb"), "ab").write(b"z")
A.snapshot_pass(st3, cfg)
ok("A9 a copy one minute old is not sent again, even though lab.mdb changed (the interval holds)", len(calls) == 2, len(calls))
beat = {"google_drive_running": True, "chrome_saves_to_exports": False}
src2 = open(p).read()
ok("A10 the Docterz / Chrome warning is raised only where watch_docterz is set (the reception PC, not this one)",
   'is False and cfg.get("watch_docterz"):' in src2 and not cfg["watch_docterz"], "")
shutil.rmtree(root, ignore_errors=True)
print("WALK %d/%d" % (sum(RES), len(RES)))

#!/usr/bin/env python3
"""walk_door_s1205.py <dir with lab_door.py> [mutant] -- kit S1205: lab_door's thinning walked on a made-up incoming folder
(empty files, no patient data): each day's live copies thinned to its last one after 48 h; today's and yesterday's kept
whole; the one-time 2024/2025 archive sends never thinned; the 30-day rule and the index kept true.
Mutants: nolast (the last of the day dropped too), noarch (archives thinned), nohours (thinned at once)."""
import importlib.util, json, os, shutil, sys, tempfile, time, types
TO = sys.argv[1]; MUT = sys.argv[2] if len(sys.argv) > 2 else ""; RES = []
def ok(n, c, why=""):
    RES.append(bool(c)); print("%s %s%s" % ("ok " if c else "RED", n, "" if c else " -- " + str(why)[:220]))
try:
    import flask                                                   # noqa: F401 (on the server)
except ImportError:                                                # a made-up flask where it is not installed
    f = types.ModuleType("flask")
    class BP:
        def __init__(self, *a, **k): pass
        def route(self, *a, **k): return lambda fn: fn
        def before_app_request(self, fn): return fn
    f.Blueprint, f.Response, f.jsonify, f.request = BP, object, (lambda **k: k), None
    sys.modules["flask"] = f
src = open(os.path.join(TO, "lab_door.py"), encoding="utf-8").read()
def sub(a, b):
    global src
    assert src.count(a) == 1, a[:60]; src = src.replace(a, b)
if MUT == "nolast": sub("for n in sorted(names)[:-1]:", "for n in sorted(names):")
if MUT == "noarch": sub('''        if str(row.get("received_ist") or "")[:10].replace("-", "") != day:
            continue''', "")
if MUT == "nohours": sub("if m is not None and now - m > THIN_HOURS * 3600:", "if m is not None:")
root = tempfile.mkdtemp(prefix="w1205d_")
os.environ["LAB_HOME"] = root; inc = os.path.join(root, "incoming"); os.makedirs(inc)
os.environ["LAB_SNAP_DIR"] = inc
p = os.path.join(root, "lab_door_walk.py"); open(p, "w").write(src)
spec = importlib.util.spec_from_file_location("ld", p); D = importlib.util.module_from_spec(spec); spec.loader.exec_module(D)
now = time.time(); idx = {}
def put(name, age_h, recv_day=None):
    fp = os.path.join(inc, name); open(fp, "wb").write(b""); os.utime(fp, (now - age_h * 3600, now - age_h * 3600))
    d = recv_day or name[6:14]
    idx[name] = {"received_ist": "%s-%s-%sT10:00:00+05:30" % (d[:4], d[4:6], d[6:8]), "bytes": 1}
old = time.strftime("%Y%m%d", time.localtime(now - 5 * 86400)); yd = time.strftime("%Y%m%d", time.localtime(now - 86400))
td = time.strftime("%Y%m%d", time.localtime(now)); ancient = time.strftime("%Y%m%d", time.localtime(now - 40 * 86400))
for hhmm, age in (("0900", 125), ("0915", 124.75), ("1300", 121), ("2045", 113.25)):
    put("labpc_%s_%s.zip" % (old, hhmm), age)
for hhmm in ("0900", "0915", "1300"):
    put("labpc_%s_%s.zip" % (yd, hhmm), 26)
for hhmm in ("0800", "0815"):
    put("labpc_%s_%s.zip" % (td, hhmm), 1)
put("labpc_20240304_2026.zip", 120, recv_day=old); put("labpc_20240304_2027.zip", 120, recv_day=old)
put("labpc_%s_1200.zip" % ancient, 40 * 24)
json.dump(idx, open(os.path.join(inc, "snapshots.json"), "w"))
D._prune_snapshots()
have = set(n for n in os.listdir(inc) if n.endswith(".zip")); ix = json.load(open(os.path.join(inc, "snapshots.json")))
ok("D1 a day older than 48 h keeps only its LAST copy (20:45); 09:00, 09:15, 13:00 dropped",
   "labpc_%s_2045.zip" % old in have and not any("labpc_%s_%s.zip" % (old, h) in have for h in ("0900", "0915", "1300")), sorted(have))
ok("D2 yesterday's and today's copies all kept (under 48 h)",
   all("labpc_%s_%s.zip" % (yd, h) in have for h in ("0900", "0915", "1300")) and all("labpc_%s_%s.zip" % (td, h) in have for h in ("0800", "0815")), sorted(have))
ok("D3 the one-time archive sends (an older date in the name) are never thinned",
   {"labpc_20240304_2026.zip", "labpc_20240304_2027.zip"} <= have, sorted(have))
ok("D4 the 30-day rule still prunes a 40-day-old copy", "labpc_%s_1200.zip" % ancient not in have, sorted(have))
ok("D5 the index says exactly what is on disk", set(ix) == have, (sorted(set(ix) ^ have)))
lg = open(os.path.join(inc, "log.txt")).read()
ok("D6 each thinned copy is logged", lg.count("THINNED after 48 h") == 3, lg[-300:])
shutil.rmtree(root, ignore_errors=True)
print("WALK %d/%d" % (sum(RES), len(RES)))

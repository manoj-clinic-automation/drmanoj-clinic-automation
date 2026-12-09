#!/usr/bin/env python3
"""walk_agent_s1209.py <dir with lab_agent.py> [mutant] -- kit S1209: the lab agent S655.3 on a made-up Labmate folder
(no real file): a file whose bytes changed but whose size and modified time did not (Windows, Labmate open) IS sent;
an unchanged file is not; each copy says it is as of the moment it was taken; the stamp kept after a copy equals the
stamp of the same file a moment later (no needless resend); an S655.2 stamp after the update -> one copy, then quiet.
Mutants: mtimeonly (unchanged judged on the modified time again), oldasof (the copy as of the file's time),
stampkeep (the stamp kept after a copy is the S655.2 one)."""
import hashlib, importlib.util, json, os, shutil, sys, tempfile, time, zipfile
TO = sys.argv[1]; MUT = sys.argv[2] if len(sys.argv) > 2 else ""; RES = []
def ok(n, c, why=""):
    RES.append(bool(c)); print("%s %s%s" % ("ok " if c else "RED", n, "" if c else " -- " + str(why)[:220]))
src = open(os.path.join(TO, "lab_agent.py"), encoding="utf-8").read()
def sub(a, b):
    global src
    assert src.count(a) == 1, a[:60]; src = src.replace(a, b)
if MUT == "mtimeonly":
    sub("            out[n] = [os.path.getsize(p), file_sha256(p)]", "            out[n] = [os.path.getsize(p), iso(os.path.getmtime(p))]")
if MUT == "oldasof":
    sub('"modified": iso(max(taken, os.path.getmtime(src))),', '"modified": iso(os.path.getmtime(src)),')
if MUT == "stampkeep":
    sub('[f["bytes"], f.get("sha256")] for f in files}', '[f["bytes"], f["modified"]] for f in files}')
root = tempfile.mkdtemp(prefix="w1209_")
p = os.path.join(root, "lab_agent.py"); open(p, "w", encoding="utf-8").write(src)
spec = importlib.util.spec_from_file_location("la", p); A = importlib.util.module_from_spec(spec); spec.loader.exec_module(A)
lm = os.path.join(root, "Labmate"); os.makedirs(lm); mdb = os.path.join(lm, "lab.mdb")
open(mdb, "wb").write(b"MADEUP-A" * 500)
OLD = time.time() - 7200; os.utime(mdb, (OLD, OLD))
json.dump({"labmate_dir": lm}, open(A.CONFIG_FILE, "w")); cfg = A.load_config()
ok("B0 the agent says S655.3", A.AGENT_VERSION == "S655.3", A.AGENT_VERSION)
# ---- a real copy (the send faked): what it says and what it keeps
sends = []
def fake_send(cfg, zpath, name, sha, size, files):
    sends.append((name, json.loads(zipfile.ZipFile(zpath).read("SNAPSHOT.txt")), zipfile.ZipFile(zpath).read("lab.mdb")))
    return None
A.send_snapshot = fake_send
st = A.new_state(); st["started_ts"] = time.time() - 3600
t0 = time.time()
A.snapshot_pass(st, cfg)
f0 = sends[0][1]["files"][0] if sends else {}
ok("B1 the first copy is sent; it carries the file's bytes, its content fingerprint and the file's own time",
   len(sends) == 1 and sends[0][2] == open(mdb, "rb").read() and f0.get("sha256") == hashlib.sha256(open(mdb, "rb").read()).hexdigest()
   and f0.get("file_modified", "")[:16] == A.iso(OLD)[:16], f0)
ok("B2 the copy is as of the moment it was taken, not the file's two-hour-old time (the server orders copies by it)",
   f0.get("modified", "") >= A.iso(t0 - 2), (f0.get("modified"), A.iso(t0)))
ok("B3 the stamp kept after the copy equals the file's stamp a moment later (no needless resend)",
   st["snapshot"].get("last_stamp") == A.labmate_stamp(cfg), (st["snapshot"].get("last_stamp"), A.labmate_stamp(cfg)))
st["snapshot"]["last_ok_ts"] -= 3 * 3600; st["snapshot"]["due_at"] = 0
A.snapshot_pass(st, cfg)
ok("B4 nothing changed: not sent, counted as skipped", len(sends) == 1 and st["snapshot"].get("skipped") == 1, (len(sends), st["snapshot"].get("skipped")))
# ---- Labmate writes inside the open file: same size, the modified time put back as Windows leaves it
open(mdb, "r+b").write(b"MADEUP-B")
os.utime(mdb, (OLD, OLD))
st["snapshot"]["last_ok_ts"] -= 3 * 3600; st["snapshot"]["due_at"] = 0
A.snapshot_pass(st, cfg)
ok("B5 the bytes changed while size and modified time did not (Labmate open): SENT", len(sends) == 2, len(sends))
ok("B6 that copy too is as of its own moment, later than the first", len(sends) == 2 and sends[1][1]["files"][0]["modified"] >= f0.get("modified", "~"),
   [s[1]["files"][0]["modified"] for s in sends])
# ---- the update itself: an S655.2 stamp in snapshot_sent.json
sent = A._snap_sent_read(); k = max(sent); sent[k]["stamp"] = {"lab.mdb": [os.path.getsize(mdb), A.iso(OLD)]}; A._snap_sent_write(sent)
st2 = A.new_state(); st2["started_ts"] = time.time() - 3600
A.snapshot_pass(st2, cfg)
n_after = len(sends)
st2["snapshot"]["last_ok_ts"] -= 3 * 3600; st2["snapshot"]["due_at"] = 0
A.snapshot_pass(st2, cfg)
ok("B7 after the update (an S655.2 stamp on file): one copy at once, then quiet while nothing changes",
   n_after == 3 and len(sends) == 3 and st2["snapshot"].get("skipped") == 1, (n_after, len(sends), st2["snapshot"].get("skipped")))
shutil.rmtree(root, ignore_errors=True)
print("WALK %d/%d" % (sum(RES), len(RES)))

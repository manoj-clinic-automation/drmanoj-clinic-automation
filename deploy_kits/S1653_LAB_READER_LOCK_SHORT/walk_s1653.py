#!/usr/bin/env python3
"""walk_s1653.py -- S1653_LAB_READER_LOCK_SHORT on a MADE-UP lab home (lab.db made by the reader's own SCHEMA, a zipped stand-in
.mdb, the door's index). The Access parse and the upsert are stand-ins (the parse takes 2.0 s, the upsert 0.3 s); a second connection
tries 'BEGIN IMMEDIATE' every 0.05 s through the pass and the longest stretch it is refused is the lock's hold.
    walk_s1653.py <dir with lab_reader.py>
Last line: RESULT S1653 n/m."""
import hashlib, importlib, json, os, shutil, sqlite3, sys, tempfile, threading, time, zipfile
D = os.path.abspath(sys.argv[1])
W = tempfile.mkdtemp(prefix="w1653_"); res = []
def ok(n, c, w=""):
    res.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ("" if c else "  -- " + str(w)[:300]))
def fin():
    shutil.rmtree(W, ignore_errors=True); print("RESULT S1653 %d/%d" % (sum(res), len(res))); sys.exit(0 if all(res) else 1)
os.environ["LAB_HOME"] = W; os.environ["LAB_DB"] = os.path.join(W, "lab.db"); os.environ["LAB_WORK"] = os.path.join(W, "_work")
os.makedirs(os.path.join(W, "incoming"))
sys.path.insert(0, D); R = importlib.import_module("lab_reader")
R.limit_memory = lambda: None
PARSE_S, LOAD_S, BILLS = 2.0, 0.3, {"n": 5}
def fake_mdb(path, want):
    if BILLS.get("bad"):
        raise ValueError("planted parse failure")
    time.sleep(PARSE_S); return {"__schema__": {}}
def fake_load(c, copy, source, fname, asof, data, live=True):
    time.sleep(LOAD_S); c.execute("INSERT OR REPLACE INTO settings VALUES ('w1653', ?)", (copy,)); return BILLS["n"], 1, 0
R.read_mdb = fake_mdb; R.load_file = fake_load; R.derive = lambda c: None
idx = {}
def drop(name, delta=False):
    p = os.path.join(W, "incoming", name)
    with zipfile.ZipFile(p, "w") as z:
        if delta:
            z.writestr("DELTA.json", json.dumps({"format": 1, "source": "labpc", "asof": "2026-12-27 13:30:00", "tables": {}}))
        else:
            z.writestr("lab.mdb", b"\0" * 4096)
    idx[name] = {"bytes": os.path.getsize(p), "sha256": hashlib.sha256(open(p, "rb").read()).hexdigest()}
    json.dump(idx, open(os.path.join(W, "incoming", "snapshots.json"), "w"))
day = R.now_ist().strftime("%Y%m%d")
def watch_pass():
    """Run one pass while a second connection asks for the write lock; the longest refused stretch in seconds."""
    stop, ref, cur = [False], [0.0], [None]
    def spy():
        while not stop[0]:
            try:
                k = sqlite3.connect(os.environ["LAB_DB"], timeout=0, isolation_level=None)
                k.execute("BEGIN IMMEDIATE"); k.execute("ROLLBACK"); k.close()
                if cur[0] is not None:
                    ref[0] = max(ref[0], time.time() - cur[0]); cur[0] = None
            except sqlite3.OperationalError:
                if cur[0] is None:
                    cur[0] = time.time()
            time.sleep(0.05)
        if cur[0] is not None:
            ref[0] = max(ref[0], time.time() - cur[0])
    R.connect().close()
    th = threading.Thread(target=spy); th.start()
    t0 = time.time(); rc = R.run(now_flag=True); took = time.time() - t0
    stop[0] = True; th.join()
    return rc, ref[0], took
def row(name):
    c = sqlite3.connect(os.environ["LAB_DB"]); r = c.execute("SELECT status, seconds, note FROM copies WHERE name=?", (name,)).fetchone(); c.close(); return r
n1 = "labpc_%s_0930.zip" % day; drop(n1)
rc, held, took = watch_pass()
r1 = row(n1)
ok("L01 a full copy is read (status read)", rc == 0 and r1 and r1[0] == "read", (rc, r1))
ok("L02 the pass took the parse's time (%.1f s) but lab.db was held only %.2f s -- under 1.5 s, not the %.1f s of the parse" % (took, held, PARSE_S),
   took >= PARSE_S and held < 1.5, (took, held))
ok("L03 copies.seconds is the lock's own time (under 1.5 s), the note gives the parse time",
   r1 and r1[1] is not None and float(r1[1]) < 1.5 and "parsed 2 s outside the lock (S1653)" in (r1[2] or ""), r1)
BILLS["n"] = 3; n2 = "labpc_%s_1030.zip" % day; drop(n2); watch_pass()
ok("L04 a newer copy with fewer bills is still refused as 'shrunk' (the shrink check inside the transaction)", row(n2) and row(n2)[0] == "shrunk", row(n2))
BILLS["n"] = 6; BILLS["bad"] = True; n3 = "labpc_%s_1130.zip" % day; drop(n3)
rc, held, _ = watch_pass()
ok("L05 a parse that fails -> the copy's row says error, no lock was taken for it", row(n3) and row(n3)[0] == "error" and "planted" in (row(n3)[2] or "") and held < 0.5, (row(n3), held))
k = sqlite3.connect(os.environ["LAB_DB"], timeout=0, isolation_level=None)
try:
    k.execute("BEGIN IMMEDIATE"); k.execute("ROLLBACK"); free = True
except sqlite3.OperationalError:
    free = False
k.close()
ok("L06 after the failed parse lab.db is free", free)
BILLS["bad"] = False; n4 = "labpc_%s_1145.zip" % day; drop(n4, delta=True)
watch_pass()
ok("L07 a DELTA copy is read as before (status delta)", row(n4) and row(n4)[0] == "delta", row(n4))
ok("L08 read_copy is still there with its old signature", hasattr(R, "read_copy") and R.read_copy.__code__.co_varnames[:5] == ("c", "name", "path", "source", "live"))
ok("L09 parse_copy reads without any database argument", R.parse_copy.__code__.co_varnames[:3] == ("name", "path", "live") if hasattr(R, "parse_copy") else False)
ok("L10 nothing left in the work folder", not os.listdir(os.environ["LAB_WORK"]) if os.path.isdir(os.environ["LAB_WORK"]) else True)
fin()

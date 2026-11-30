#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1008.py -- kit S1008 on MADE-UP folders. No live file is read or written, no network, everything in a temp folder.
    python3 walk_s1008.py <clinic_state_backup.py> <code_bundle.py> <FROM clinic_state_backup.py> <FROM code_bundle.py> <scratch> [--control]
  A  the kit's clinic_state_backup.gather() on a made-up tracker (data/ with backups/, a secret, code, a temp file;
     uploads/; archive/ with its state, its lock file and a nested folder) beside an ordinary tree: the tracker's stores
     land under their own names, data/backups/ never, each tree ONE source, the old tree unchanged; the runner's lock
     waited for and held, or (held too long) the copy goes ahead and says so; the lock free afterwards; the real
     source lists = the FROM's plus exactly the three tracker trees.
  B  the kit's code_bundle.gather() on a made-up ROOT: the portal's clinic_users.py carried, clinic_users.json and every
     other users-named file still out; with a secret literal in it, the module stays out (the content scan still reads it).
  --control: the two FROM files in the kit's place -> red.   Last line: WALK n/n | WALK RED n/n
"""
import contextlib
import fcntl
import importlib.util
import io
import os
import subprocess
import sys
import time

CSB, CB, CSB_FROM, CB_FROM, SCR = [os.path.abspath(a) for a in sys.argv[1:6]]
if "--control" in sys.argv:
    CSB, CB = CSB_FROM, CB_FROM
os.makedirs(SCR, exist_ok=True)
n = f = 0


def ok(name, cond):
    global n, f
    n += 1
    print(("  ok   " if cond else "  FAIL ") + name, flush=True)
    if not cond:
        f += 1


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def put(root, rel, body="a,b\n1,2\n"):
    p = os.path.join(root, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w") as fh:
        fh.write(body)
    return p


# ---------------------------------------------------------------- A ----
FX = os.path.join(SCR, "fx")
FT = os.path.join(FX, "followup_tracker")
CP = os.path.join(FX, "casepack")
for rel in ("data/patient_master.csv", "data/visit_ledger.csv", "data/feed_url.txt", "data/fu_upload.env", "data/helper.py",
            "data/half.csv.tmp", "data/sub/z.csv", "data/backups/2026-11-29_013000_daily/patient_master.csv",
            "uploads/Staff_Call_Sheet_2026-11-28.xlsx", "archive/_pickup_state.json", "archive/index.csv",
            "archive/_runner_state.json", "archive/_pickup.lock", "archive/consultation/2026-11-28.csv",
            "archive/backups/k.csv"):
    put(FT, rel)
put(CP, "case_ledger.json", "{}\n")
LOCKF = os.path.join(SCR, "followup_tracker.lock")


def scene(mod, wait_s):
    mod.SRC_FILES = []
    mod.SRC_DIRS = []
    trees = [CP, os.path.join(FT, "data"), os.path.join(FT, "uploads"), os.path.join(FT, "archive")]
    mod.SRC_TREES = trees
    if hasattr(mod, "TREE_OPTS"):
        mapped = {}
        for k, v in mod.TREE_OPTS.items():
            nv = dict(v)
            if nv.get("lock"):
                nv["lock"] = LOCKF
            mapped[k.replace("/root/followup_tracker", FT)] = nv
        mod.TREE_OPTS = mapped
    mod.TREE_LOCK_WAIT_S = wait_s
    mod.CRONTAB_CMD = ["true"]
    return {"SYSTEMD_DIR": os.path.join(SCR, "none"), "VHOST_DIR": os.path.join(SCR, "none")}


def run_gather(tag, wait_s, holder_s=None):
    mod = load(CSB, "csb_" + tag)
    conf = scene(mod, wait_s)
    dest = os.path.join(SCR, "dest_" + tag)
    os.makedirs(dest, exist_ok=True)
    holder = None
    if holder_s is not None:
        holder = subprocess.Popen([sys.executable, "-c",
                                   "import fcntl,sys,time; fh=open(sys.argv[1],'a'); fcntl.flock(fh.fileno(), fcntl.LOCK_EX); "
                                   "print('held', flush=True); time.sleep(float(sys.argv[2]))", LOCKF, str(holder_s)],
                                  stdout=subprocess.PIPE, text=True)
        holder.stdout.readline()
    buf = io.StringIO()
    t0 = time.time()
    with contextlib.redirect_stdout(buf):
        g = mod.gather(conf, dest, integrity_fatal=True)
    el = time.time() - t0
    if holder is not None:
        holder.kill()
        holder.wait()
    rels = {e[0] for e in g.entries}
    return mod, g, rels, buf.getvalue(), el, dest


mod, g, rels, out, el, dest = run_gather("a", 3)
D = "data/followup_tracker/data/"
ok("A1 the ledgers + feed file under their own name (data/followup_tracker/data/)",
   {D + "patient_master.csv", D + "visit_ledger.csv", D + "feed_url.txt"} <= rels)
ok("A2 a nested folder of data/ taken (data/followup_tracker/data/sub/z.csv)", D + "sub/z.csv" in rels)
ok("A3 nothing from data/backups/ (the processor's own dated copies)", not any("/backups/" in r and r.startswith(D) for r in rels)
   and not any(r.startswith("data/data/") for r in rels))
ok("A4 the call sheets under data/followup_tracker/uploads/", "data/followup_tracker/uploads/Staff_Call_Sheet_2026-11-28.xlsx" in rels)
A = "data/followup_tracker/archive/"
ok("A5 the archive's state files + nested exports taken, its lock file not; backups/ under archive/ kept (top of data/ only)",
   {A + "_pickup_state.json", A + "index.csv", A + "_runner_state.json", A + "consultation/2026-11-28.csv", A + "backups/k.csv"} <= rels
   and A + "_pickup.lock" not in rels)
ok("A6 the secret-named file out and counted; code and a temp file out",
   not any(r.endswith(("fu_upload.env", "helper.py", "half.csv.tmp")) for r in rels) and g.secrets_skipped >= 1)
ok("A7 a tree without options keeps its old name (data/casepack/case_ledger.json)", "data/casepack/case_ledger.json" in rels)
want = {CP, os.path.join(FT, "data"), os.path.join(FT, "uploads"), os.path.join(FT, "archive")}
ok("A8 each tree is ONE source (the vanished-source guard sees the folder, never its files)", set(g.sources_present) == want)
inv = open(os.path.join(dest, "INVENTORY.txt")).read()
ok("A9 the inventory lists the tracker's files", "data/followup_tracker/data/patient_master.csv" in inv)
ok("A10 the log says each tracker tree and that its lock was held", out.count("lock held") == 3 and "tree: followup_tracker/data" in out)

# the lock: held by the runner for 1.5 s -> waited for, then held; free afterwards
mod, g, rels, out, el, dest = run_gather("b", 8, holder_s=1.5)
ok("A11 the runner's lock held for 1.5 s: the copy waited (%.1f s) and then held it" % el,
   el >= 1.2 and "lock held" in out and D + "patient_master.csv" in rels)
fh = open(LOCKF, "a")
try:
    fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    free = True
except OSError:
    free = False
fh.close()
ok("A12 the lock is free after the copy (the runner's next pass is not kept out)", free)
# held for longer than the wait -> copied anyway, and said
mod, g, rels, out, el, dest = run_gather("c", 3, holder_s=20)
ok("A13 the lock held past the wait (3 s): copied anyway (%.1f s), the log says WITHOUT its lock" % el,
   3 <= el < 12 and "WITHOUT its lock" in out and D + "patient_master.csv" in rels)

real = load(CSB, "csb_real")
frm = load(CSB_FROM, "csb_from")
new = [t for t in real.SRC_TREES if t not in frm.SRC_TREES]
ok("A14 the real lists: SRC_FILES and SRC_DIRS as before, SRC_TREES = before + exactly the three tracker trees",
   real.SRC_FILES == frm.SRC_FILES and real.SRC_DIRS == frm.SRC_DIRS and real.SRC_TREES[:len(frm.SRC_TREES)] == frm.SRC_TREES
   and new == ["/root/followup_tracker/data", "/root/followup_tracker/uploads", "/root/followup_tracker/archive"])
opts = getattr(real, "TREE_OPTS", {})
ok("A15 the options name the runner's real lock (/tmp/followup_tracker.lock) and skip data/backups/ only",
   sorted(opts) == sorted(new) and all(v.get("lock") == "/tmp/followup_tracker.lock" for v in opts.values())
   and opts.get("/root/followup_tracker/data", {}).get("skip_dirs") == ("backups",)
   and not any(v.get("skip_dirs") for k, v in opts.items() if k != "/root/followup_tracker/data"))

# a file that goes while it is copied: logged and not taken -- the night goes on
mod = load(CSB, "csb_v")
conf = scene(mod, 3)
real_copy = mod.shutil.copy2
def flaky(src, dst, *a, **k):
    if src.endswith("visit_ledger.csv"):
        raise FileNotFoundError(src)
    return real_copy(src, dst, *a, **k)
mod.shutil = type("S", (), {"copy2": staticmethod(flaky), "rmtree": staticmethod(real_copy.__globals__["rmtree"])})
buf = io.StringIO()
try:
    with contextlib.redirect_stdout(buf):
        gv = mod.gather(conf, os.path.join(SCR, "dest_v"), integrity_fatal=True)
    relv = {e[0] for e in gv.entries}
    crashed = False
except Exception:
    crashed = True
ok("A16 a file gone while it is copied: no crash, logged, not taken, the rest taken, its tree still ONE source",
   not crashed and "went while it was copied" in buf.getvalue() and D + "visit_ledger.csv" not in relv
   and D + "patient_master.csv" in relv and os.path.join(FT, "data") in gv.sources_present)

# ---------------------------------------------------------------- B ----
def cb_scene(tag, users_body):
    root = os.path.join(SCR, "cbroot_" + tag)
    for rel in ("root/finance/finance_app.py", "root/portal/portal.py", "root/portal/users_admin.py",
                "root/portal/clinic_users_old.py", "root/followup_tracker/server_runner.py"):
        put(root, rel, "x = 1\n")
    put(root, "root/portal/clinic_users.json", '{"u": {"hash": "x"}}\n')
    put(root, "root/portal/clinic_users.py", users_body)
    os.environ["ROOT"] = root
    m = load(CB, "cb_" + tag)
    files, skipped, hits = m.gather()
    return m, {r for r, _ in files}, hits


m, rels, hits = cb_scene("1", "import json\n\ndef load():\n    return json.load(open('clinic_users.json'))\n")
ok("B1 the portal's login module carried (root/portal/clinic_users.py)", "root/portal/clinic_users.py" in rels)
ok("B2 clinic_users.json (the password hashes) still out", "root/portal/clinic_users.json" not in rels)
ok("B3 every other users-named portal file still out (users_admin.py, clinic_users_old.py)",
   "root/portal/users_admin.py" not in rels and "root/portal/clinic_users_old.py" not in rels)
ok("B4 portal.py, finance_app.py and the tracker's code still carried",
   {"root/portal/portal.py", "root/finance/finance_app.py", "root/followup_tracker/server_runner.py"} <= rels)
lit = "API" + "_KEY = '" + "Zq8xT2pL" + "m9Rv4KsW" + "7nBy3HcD'\n"
flagged = bool(m.scan_secrets_text(lit))
m2, rels2, hits2 = cb_scene("2", "import json\n" + lit)
ok("B5 with a secret literal inside, the module stays out (the content scan still reads it)",
   flagged and "root/portal/clinic_users.py" not in rels2 and "clinic_users.py" in hits2)
ok("B6 the one new SOURCES line names exactly clinic_users.py in root/portal, non-recursive",
   ("root/portal", ("clinic_users.py",), False, ("secret",)) in [tuple(s) for s in m.SOURCES])

if f:
    print("WALK RED %d/%d" % (n - f, n))
    sys.exit(1)
print("WALK %d/%d" % (n, n))

#!/usr/bin/env python3
"""walk_s1019.py -- S1019_SERVER_BAK_TIDY: the walk on a MADE-UP root (a temp folder; nothing of the box is read or touched).
    python3 -B walk_s1019.py <server_tidy.py>      -> PASS/FAIL lines, last line 'WALK S1019 n/n'
The control: the same walk on a copy whose age limit is 0 days must go RED (a pending kit's backup would be removed)."""
import json, os, subprocess, sys, tarfile, tempfile, time, hashlib, shutil

TIDY = os.path.abspath(sys.argv[1])
PY = sys.executable
res = []
def ok(name, cond):
    res.append(bool(cond)); print(("PASS " if cond else "FAIL ") + name)

D = 86400
T = tempfile.mkdtemp(prefix="w1019_")
root = os.path.join(T, "root")
def mk(rel, days, data=None):
    p = os.path.join(root, rel); os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "wb") as fh: fh.write(data if data is not None else (rel * 50).encode())
    t = time.time() - days * D; os.utime(p, (t, t)); return p
def ex(rel): return os.path.exists(os.path.join(root, rel))
def env(**kw):
    e = dict(os.environ); e.pop("ST_AGE_DAYS", None)
    e.update(ST_WALK_MTIME="1", ST_ROOT=root, ST_ARCH=os.path.join(root, "backups", "bak_archive"), ST_LATEST=os.path.join(root, "finance", "server_tidy_latest.json"),
             ST_KEEP=os.path.join(root, "finance", "server_tidy_keep.txt"), ST_FINBK=os.path.join(root, "backups", "finance"), ST_LOCK=os.path.join(root, "deploy", ".claude_code_build.lock"), TZ="Asia/Kolkata")
    e.update(kw); return e
def run(*a, **kw):
    r = subprocess.run([PY, "-B", TIDY] + list(a), capture_output=True, text=True, env=env(**kw), timeout=120)
    return r.returncode, r.stdout + r.stderr

try:
    # the made-up estate
    mk("finance/finance.db", 0)
    mk("finance/finance.db.bak_S900_20261001_100000", 60)          # old db, not newest -> removed
    mk("finance/finance.db.bak_S950_20261015_100000", 45)          # old db, not newest -> removed
    mk("finance/finance.db.bak_S1000_20261129_212039", 1)          # young -> kept (newest too)
    mk("finance/spine/spine.db.bak_S700", 90)                      # old db but the NEWEST of spine.db -> kept
    mk("finance/stock_check.py.bak_S800_aaaa1111", 70)             # old code -> archived + removed
    mk("finance/stock_check.py.bak_S900_bbbb2222", 50)             # old code -> archived + removed
    mk("finance/stock_check.py.bak_S1013_cccc3333", 2)             # a PENDING kit's backup (young, not the newest) -> kept
    mk("finance/stock_check.py.bak_S1015_ffff4444", 1)             # a later pending kit's backup -> kept (newest)
    mk("finance/finance.db.bak_S1010_20261130_100000", 0.5)        # a later database backup: S1000 is young, NOT the newest
    mk("portal/tile_grants.json.bak_S955_dddd", 40)                # old code, newest of its file -> kept
    mk("portal/tile_grants.json.bak_S948_eeee", 41)                # old code, not newest -> archived + removed
    mk("crontab.bak_S960", 45); mk("crontab.bak_S974", 35)         # crontab: S960 archived, S974 newest kept
    mk("wa/call_log_db.py.bak_S949_x", 50); mk("wa/call_log_db.py.bak_S966_y", 49)   # S949 named in keep -> kept
    mk("finance/finance.db-wal.bak_S900_z", 60); mk("finance/finance.db-wal.bak_S901_z", 59)  # wal: db kind, S900 removed
    mk("deploy/repo/deploy_kits/X/a.py.bak_S100_q", 200); mk("deploy/repo/deploy_kits/X/a.py.bak_S101_q", 199)  # clone: never entered
    mk("backups/finance/finance_2026-11-30_013000.db", 0.2)         # finance_backup.sh's fresh daily copy: the cover
    mk("backups/finance/old.db.bak_S100_q", 200); mk("backups/finance/old.db.bak_S101_q", 199)                   # backups: never entered
    mk("wa/venv/lib/x.py.bak_S100_q", 200); mk("wa/venv/lib/x.py.bak_S101_q", 199)                               # venv: never entered
    mk("finance/plain.py.bak", 300); mk("finance/notes.bak_old", 300)                                            # not .bak_S<digit>: never touched
    outside = os.path.join(T, "outside"); os.makedirs(outside)
    for n, d in (("o.py.bak_S100_q", 200), ("o.py.bak_S101_q", 199)):
        p = os.path.join(outside, n); open(p, "w").write("x"); t = time.time() - d * D; os.utime(p, (t, t))
    os.symlink(outside, os.path.join(root, "finance", "linkdir"))                                                # a linked folder: never followed
    os.symlink(os.path.join(outside, "o.py.bak_S100_q"), os.path.join(root, "finance", "l.py.bak_S100_q"))      # a linked file: never removed
    os.makedirs(os.path.join(root, "deploy"), exist_ok=True)
    open(os.path.join(root, "finance", "server_tidy_keep.txt"), "w").write("# kits kept\nS949\n")
    before = {}
    for dp, dn, fn in os.walk(root):
        for f in fn:
            p = os.path.join(dp, f)
            if not os.path.islink(p): before[p] = hashlib.md5(open(p, "rb").read()).hexdigest()
    code_old = ["finance/stock_check.py.bak_S800_aaaa1111", "finance/stock_check.py.bak_S900_bbbb2222", "portal/tile_grants.json.bak_S948_eeee", "crontab.bak_S960"]
    code_md5 = {c: hashlib.md5(open(os.path.join(root, c), "rb").read()).hexdigest() for c in code_old}

    # W1 dry: changes nothing, writes nothing
    rc, o = run()
    after = {p for p in before if os.path.exists(p)}
    ok("W1 dry changes nothing (%d files)" % len(before), rc == 0 and after == set(before) and not os.path.exists(env()["ST_LATEST"]))
    ok("W1b dry says finance.db 3 . archive first 4", "finance.db 3 " in o and "archive first 4 " in o)
    # W2 the lock: HELD, nothing touched
    os.makedirs(env()["ST_LOCK"])
    rc, o = run("--run")
    ok("W2 build lock -> HELD, nothing removed", "TIDY HELD" in o and all(os.path.exists(p) for p in before))
    ok("W2b HELD written to latest", json.load(open(env()["ST_LATEST"]))["result"] == "HELD")
    os.rmdir(env()["ST_LOCK"])
    # W3 the run
    rc, o = run("--run")
    ok("W3 run exit 0 DONE", rc == 0 and "TIDY DONE" in o)
    ok("W4 old database backups removed (2 + wal 1)", not ex("finance/finance.db.bak_S900_20261001_100000") and not ex("finance/finance.db.bak_S950_20261015_100000") and not ex("finance/finance.db-wal.bak_S900_z"))
    ok("W5 a young database backup kept (not the newest)", ex("finance/finance.db.bak_S1000_20261129_212039"))
    ok("W6 the NEWEST backup of a file kept whatever its age (spine.db 90 d, wal S901)", ex("finance/spine/spine.db.bak_S700") and ex("finance/finance.db-wal.bak_S901_z"))
    ok("W7 a PENDING kit's young backup kept", ex("finance/stock_check.py.bak_S1013_cccc3333"))
    ok("W8 old code backups removed", not any(ex(c) for c in code_old))
    ok("W9 newest code backups kept (tile_grants S955, crontab S974)", ex("portal/tile_grants.json.bak_S955_dddd") and ex("crontab.bak_S974"))
    ok("W10 a kit named in the keep file kept", ex("wa/call_log_db.py.bak_S949_x") and ex("wa/call_log_db.py.bak_S966_y"))
    ok("W11 deploy clone, backups, venv never entered", all(ex(x) for x in ("deploy/repo/deploy_kits/X/a.py.bak_S100_q", "backups/finance/old.db.bak_S100_q", "wa/venv/lib/x.py.bak_S100_q")))
    ok("W12 a linked folder never followed, a linked file never removed", os.path.exists(os.path.join(outside, "o.py.bak_S100_q")) and os.path.islink(os.path.join(root, "finance", "l.py.bak_S100_q")))
    ok("W13 names that are not .bak_S<digit> never touched", ex("finance/plain.py.bak") and ex("finance/notes.bak_old"))
    lat = json.load(open(env()["ST_LATEST"]))
    arch = os.path.join(env()["ST_ARCH"], lat.get("archive", "-"))
    good = 0
    if os.path.isfile(arch):
        with tarfile.open(arch) as tf:
            for m in tf.getmembers():
                rel = m.name.split(root.lstrip("/") + "/", 1)[-1]
                if rel in code_md5 and hashlib.md5(tf.extractfile(m).read()).hexdigest() == code_md5[rel]: good += 1
    ok("W14 the archive holds the 4 removed code backups, byte-equal, mode 0600", good == 4 and (os.stat(arch).st_mode & 0o777) == 0o600)
    ok("W15 latest: counts right (removed 7: db 3 + code 4)", lat["removed_files"] == 7 and lat["db_removed"] == 3 and lat["code_removed"] == 4 and lat["result"] == "DONE")
    ok("W16 latest names no path", not any(isinstance(v, str) and "/" in v for v in lat.values()))
    rc, o = run("--check")
    ok("W17 --check one line", rc == 0 and o.startswith("TIDY DONE") and "removed 7 files" in o)
    # W18 a second run removes nothing more
    rc, o = run("--run")
    ok("W18 a second run removes nothing more", "removed 0 files" in o and ex("finance/spine/spine.db.bak_S700") and ex("finance/stock_check.py.bak_S1013_cccc3333"))
    # W19 an archive that cannot be made: code kept, database part stands, HELD
    mk("finance/a2.py.bak_S100_q", 100); mk("finance/a2.py.bak_S101_q", 99)
    mk("finance/b2.db.bak_S100_q", 100); mk("finance/b2.db.bak_S101_q", 99)
    mk("finance/finance.db.bak_S960_q", 100)
    bad_arch = os.path.join(T, "notadir"); open(bad_arch, "w").write("x")
    rc, o = run("--run", ST_ARCH=os.path.join(bad_arch, "sub"))
    ok("W19 no archive -> the others kept (code + another database), HELD, finance.db's old backup removed",
       "TIDY HELD" in o and ex("finance/a2.py.bak_S100_q") and ex("finance/b2.db.bak_S100_q") and not ex("finance/finance.db.bak_S960_q"))
    lat = json.load(open(env()["ST_LATEST"]))
    ok("W19b a HELD note names no path", "/" not in lat["note"] and "NotADirectoryError" in lat["note"] or "FileExistsError" in lat["note"] or ("Error" in lat["note"] and "/" not in lat["note"]))
    ok("W19c no .part archive left", not any(n.endswith(".part") for n in os.listdir(env()["ST_ARCH"])))
    # phase 2 (live shapes the cold review asked for)
    rc, o = run("--run")                                           # a2 / b2 now archived
    ok("W21 another database (not finance.db) is archived, never removed bare", not ex("finance/b2.db.bak_S100_q") and ex("finance/b2.db.bak_S101_q")
       and "finance.db 0, 2 archived" in o)
    mk("assetapp/assets.db.bak_S500_a", 80); mk("assetapp/assets.db.bak_S600_a", 70); mk("wa/finance.db.bak_S500_a", 80); mk("wa/finance.db.bak_S501_a", 79)
    mk("labdata/repo2/.git/HEAD", 0); mk("labdata/repo2/a.py.bak_S100_q", 100); mk("labdata/repo2/a.py.bak_S101_q", 99)
    mk("finance/h1.py.bak_S100_q", 100); mk("finance/h1.py.bak_S102_q", 98)
    os.link(os.path.join(root, "finance/h1.py.bak_S100_q"), os.path.join(root, "finance/h2.py.bak_S100_q")); mk("finance/h2.py.bak_S105_q", 95)
    mk("finance/x.bak_S12_y.bak_S13", 100); mk("finance/x.bak_S12_y.bak_S14", 99)
    open(os.path.join(root, "finance", "server_tidy_keep.txt"), "a").write("S13\n")
    a1 = mk("finance/same.py.bak_S999_q", 100); a2 = mk("finance/same.py.bak_S1000_q", 100)
    tt = time.time() - 100 * D; os.utime(a1, (tt, tt)); os.utime(a2, (tt, tt))
    rc, o = run("--run")
    lat = json.load(open(env()["ST_LATEST"]))
    ok("W22 assets.db / a finance.db outside /root/finance: archived (database 0)", lat["db_removed"] == 0 and not ex("assetapp/assets.db.bak_S500_a")
       and ex("assetapp/assets.db.bak_S600_a") and not ex("wa/finance.db.bak_S500_a") and lat["archive"])
    ok("W23 a git working tree never entered", ex("labdata/repo2/a.py.bak_S100_q"))
    ok("W24 a hard-linked pair archived and proven (DONE, both removed)", lat["result"] == "DONE" and not ex("finance/h1.py.bak_S100_q") and not ex("finance/h2.py.bak_S100_q"))
    ok("W25 the LAST .bak_S names the kit: x.bak_S12_y.bak_S13 kept by 'S13' in the keep file", ex("finance/x.bak_S12_y.bak_S13"))
    ok("W26 newest by kit number at the same time: S1000 kept, S999 gone", ex("finance/same.py.bak_S1000_q") and not ex("finance/same.py.bak_S999_q"))
    ok("W27 the build lock taken for the run and released after", not os.path.exists(env()["ST_LOCK"]))
    json.dump({"result": "DONE"}, open(env()["ST_LATEST"], "w"))
    rc, o = run("--check")
    ok("W28 --check on a short record says TIDY NONE, no crash", o.strip() == "TIDY NONE" and "Traceback" not in o)
    # W20 the REAL age field (no walk hook): a backup made NOW of an old file ('cp -p' keeps the old mtime) is young -- kept
    mk("finance/c3.py.bak_S100_q", 100); mk("finance/c3.py.bak_S101_q", 99)
    rc, o = run("--run", ST_WALK_MTIME="")
    ok("W20 by its real making time a backup copied with an old mtime is young -- kept", ex("finance/c3.py.bak_S100_q") and "removed 0 files" in o)
    # W29 stopped mid-run (SIGTERM, as a timeout does): the lock released, no .part left
    for i in range(400):
        mk("finance/big%03d.py.bak_S100_q" % i, 100, os.urandom(20000)); mk("finance/big%03d.py.bak_S101_q" % i, 99)
    pr = subprocess.Popen([PY, "-B", TIDY, "--run"], env=env(), stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    t_end = time.time() + 20
    while time.time() < t_end and not os.path.isdir(env()["ST_LOCK"]): time.sleep(0.005)
    time.sleep(0.15); pr.terminate(); pr.wait(30)
    ok("W29 stopped mid-run: the build lock released, no .part left", not os.path.exists(env()["ST_LOCK"])
       and not any(n.endswith(".part") for n in os.listdir(env()["ST_ARCH"])))
    # W30 no fresh daily finance copy: finance.db's old backups KEPT, HELD
    fb = os.path.join(root, "backups/finance/finance_2026-11-30_013000.db"); t = time.time() - 3 * D; os.utime(fb, (t, t))
    mk("finance/finance.db.bak_S970_q", 100)
    rc, o = run("--run")
    ok("W30 no daily finance copy under 2 days: finance.db backups kept, HELD", "TIDY HELD" in o and ex("finance/finance.db.bak_S970_q"))
    # W31 a stale .part (a SIGKILL) swept; archives never overwrite each other
    open(os.path.join(env()["ST_ARCH"], "baks_old.tar.gz.part"), "w").write("x")
    t = time.time(); os.utime(fb, (t, t))
    n0 = len(os.listdir(env()["ST_ARCH"]))
    mk("finance/q1.py.bak_S100_q", 100); mk("finance/q1.py.bak_S101_q", 99)
    rc, o = run("--run"); mk("finance/q2.py.bak_S100_q", 100); mk("finance/q2.py.bak_S101_q", 99); rc2, o2 = run("--run")
    names = os.listdir(env()["ST_ARCH"])
    ok("W31 a stale .part swept; two runs in one minute keep two archives", not any(n.endswith(".part") for n in names) and len(names) == n0 + 1 and "TIDY DONE" in o2)
finally:
    shutil.rmtree(T, ignore_errors=True)
print("WALK S1019 %d/%d" % (sum(res), len(res)))
sys.exit(0 if all(res) else 1)

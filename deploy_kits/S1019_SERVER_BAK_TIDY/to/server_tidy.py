#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""server_tidy.py -- kit S1019 (the parent, S574, 30-Nov-2026; D1172 A0, the server half): the weekly tidy of the
installers' backup files (.bak_S<kit>...) under /root.

Every installer leaves a '<file>.bak_S<kit>_...' beside the file it changed, so its --undo can put it back. They were never
removed: 30-Nov-2026 2,231 files, 5.1 GB (database backups 221 files, 4.8 GB). Once a week (and once at install) this:

  finds     every regular file under /root whose name holds '.bak_S<digit>' (symlinks never followed; the deploy clone,
            /root/backups, every venv, .git, node_modules and __pycache__ are not entered)
  keeps     everything younger than 30 days (a kit still waiting for its bundle confirm is days old, never 30) .
            the NEWEST backup of every file, whatever its age (the last undo always stays possible) .
            any backup of a kit named in /root/finance/server_tidy_keep.txt (one kit number a line, e.g. S1013)
  finance   a backup of /root/finance/finance.db (and its -wal / -shm) older than 30 days is REMOVED: /root/backups/finance
            keeps 30 daily copies and a month-end copy for a year, and Drive pins the month's copy -- no undo of a kit that old
            will ever need it. ONLY finance.db: no other database has that cover.
  archived  every other backup (code, pages, settings, crontab, every other database) older than 30 days is first put in ONE archive,
            /root/backups/bak_archive/baks_<day>_<hhmm>.tar.gz (0600), the archive re-read and every member compared byte for
            byte with its file -- only then are those files removed. If the archive cannot be made or proven, NO code backup
            is removed (HELD), the database part still runs.
  never     while an installer holds /root/deploy/.claude_code_build.lock (it may need its backup): the run is HELD, nothing
            touched . nothing of a patient is read or written: the counts only.

Writes /root/finance/server_tidy_latest.json (counts only, no path) -- the nightly code bundle carries it to the owner's PC,
where day_open.py section 8 reads it. Its log line goes to the cron's log.

    /root/wa/venv/bin/python3 -B server_tidy.py            dry: say what a run would do, change nothing, write nothing
    /root/wa/venv/bin/python3 -B server_tidy.py --run      the tidy (cron, weekly)
    /root/wa/venv/bin/python3 -B server_tidy.py --check    the latest in one line                -> 'TIDY DONE ...' / 'TIDY NONE'
A backup's AGE is the time the backup FILE was made (its inode change time, ctime), never its modification time: installers
copy with 'cp -p', which gives the backup the OLD file's mtime -- a backup made yesterday of a file last changed in August reads
as months old by mtime.
Env (the walk's hooks, never set on the box): ST_ROOT, ST_ARCH, ST_LATEST, ST_KEEP, ST_LOCK, ST_NOW, ST_AGE_DAYS,
ST_WALK_MTIME (the walk cannot set a ctime: it ages its made-up files by mtime instead; one walk check runs without it).
"""
import json
import hashlib
import os
import re
import signal
import sys
import tarfile
import time

os.environ.setdefault("TZ", "Asia/Kolkata")
time.tzset()

VERSION = "S1019 1.0"
ROOT = os.environ.get("ST_ROOT", "/root")
ARCH = os.environ.get("ST_ARCH", "/root/backups/bak_archive")
LATEST = os.environ.get("ST_LATEST", "/root/finance/server_tidy_latest.json")
KEEP = os.environ.get("ST_KEEP", "/root/finance/server_tidy_keep.txt")
FINBK = os.environ.get("ST_FINBK", "/root/backups/finance")    # finance_backup.sh's daily copies: the cover for finance.db
LOCK = os.environ.get("ST_LOCK", "/root/deploy/.claude_code_build.lock")
AGE_DAYS = float(os.environ.get("ST_AGE_DAYS", "30"))
BAK_RX = re.compile(r"\.bak_S(\d+)")
FIN_DB = ("finance.db", "finance.db-wal", "finance.db-shm")
SKIP_NAMES = {".git", "venv", ".venv", "node_modules", "__pycache__"}


def now():
    s = os.environ.get("ST_NOW")
    return float(s) if s else time.time()


def skip_dirs():
    return {os.path.join(ROOT, "deploy", "repo"), os.path.join(ROOT, "backups"), os.path.realpath(ARCH)}


def kept_kits():
    out = set()
    try:
        for ln in open(KEEP, encoding="utf-8", errors="replace"):
            m = re.match(r"\s*S?(\d+)\s*$", ln.split("#", 1)[0])
            if m:
                out.add(int(m.group(1)))
    except OSError:
        pass
    return out


def find():
    """[(path, original, kit, kind, size, made, (mtime, size, inode))] -- regular files only, never through a link."""
    sk = skip_dirs()
    fin_dir = os.path.join(ROOT, "finance")
    found = []
    for dp, dns, fns in os.walk(ROOT, followlinks=False):
        if ".git" in dns or ".git" in fns:           # any git working tree: its files are git's, never ours to remove
            dns[:] = []
            continue
        dns[:] = [d for d in dns if d not in SKIP_NAMES and os.path.join(dp, d) not in sk
                  and not os.path.islink(os.path.join(dp, d))]
        for fn in fns:
            ms = list(BAK_RX.finditer(fn))
            if not ms:
                continue
            m = ms[-1]                               # the LAST .bak_S is the kit that made this file (a backup of a backup)
            p = os.path.join(dp, fn)
            try:
                st = os.lstat(p)
            except OSError:
                continue
            if not os.path.isfile(p) or os.path.islink(p):
                continue
            orig = fn[:m.start()]
            kind = "database" if (dp == fin_dir and orig in FIN_DB) else "code"
            made = st.st_mtime if os.environ.get("ST_WALK_MTIME") else max(st.st_mtime, st.st_ctime)
            found.append((p, os.path.join(dp, orig), int(m.group(1)), kind, st.st_size, made, (st.st_mtime, st.st_size, st.st_ino)))
    return found


def plan(found):
    """Split into keep / remove. The newest backup of every original always stays."""
    newest = {}
    for f in found:
        o = newest.get(f[1])
        if o is None or (f[5], f[2]) > (o[5], o[2]):
            newest[f[1]] = f
    kk = kept_kits()
    cut = now() - AGE_DAYS * 86400
    keep, db, code = [], [], []
    why = {"young": 0, "newest": 0, "named": 0}
    for f in found:
        if f[5] >= cut:
            why["young"] += 1
            keep.append(f)
        elif newest[f[1]] is f:
            why["newest"] += 1
            keep.append(f)
        elif f[2] in kk:
            why["named"] += 1
            keep.append(f)
        elif f[3] == "database":
            db.append(f)
        else:
            code.append(f)
    return keep, db, code, why


def md5f(p):
    h = hashlib.md5()
    with open(p, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def archive(code, stamp):
    """One tar.gz of the backups, re-read and compared; returns (archive name, [proven paths]) or raises (no .part left)."""
    os.makedirs(ARCH, mode=0o700, exist_ok=True)
    name = "baks_%s_%d.tar.gz" % (stamp, os.getpid())
    dst = os.path.join(ARCH, name)
    tmp = dst + ".part"
    want = {}
    old = os.umask(0o077)
    try:
        try:
            with tarfile.open(tmp, "w:gz", compresslevel=6) as tf:
                for f in code:
                    arc = f[0].lstrip("/")
                    ti = tf.gettarinfo(f[0], arcname=arc)
                    if not ti.isfile():                  # a hard-linked pair: store each as a whole file
                        ti.type, ti.linkname, ti.size = tarfile.REGTYPE, "", os.path.getsize(f[0])
                    with open(f[0], "rb") as fh:
                        want[arc] = (f[0], md5f(f[0]))
                        tf.addfile(ti, fh)
            with open(tmp, "rb") as fh:
                os.fsync(fh.fileno())
            proven = []
            with tarfile.open(tmp, "r:gz") as tf:
                for m in tf.getmembers():
                    if m.name in want and m.isfile():
                        h = hashlib.md5()
                        fh = tf.extractfile(m)
                        for b in iter(lambda: fh.read(1 << 20), b""):
                            h.update(b)
                        if h.hexdigest() == want[m.name][1]:
                            proven.append(want[m.name][0])
            if len(proven) != len(want):
                raise RuntimeError("archive re-read: %d of %d members equal" % (len(proven), len(want)))
            os.chmod(tmp, 0o600)
            os.link(tmp, dst)                        # refuses to overwrite: an earlier archive is never replaced
            os.remove(tmp)
            dfd = os.open(ARCH, os.O_RDONLY)
            try:
                os.fsync(dfd)
            finally:
                os.close(dfd)
        except BaseException:
            try:
                os.remove(tmp)
            except OSError:
                pass
            raise
    finally:
        os.umask(old)
    return name, proven


def gb(b):
    return "%.2f GB" % (b / 1e9)


def write_latest(rec):
    d = os.path.dirname(LATEST)
    tmp = os.path.join(d, ".server_tidy_latest.json.tmp")
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(rec, fh, indent=1, sort_keys=True)
    os.chmod(tmp, 0o644)
    os.replace(tmp, LATEST)


def one_line(r):
    return ("TIDY %s %s . removed %d files %s (finance.db %d, %d archived in %s) . kept %d files %s "
            "(young %d . newest %d . named %d) . errors %d . %s" % (
                r["result"], r["when"], r["removed_files"], gb(r["removed_bytes"]), r["db_removed"], r["code_removed"],
                r["archive"] or "-", r["left_files"], gb(r["left_bytes"]), r["kept_young"], r["kept_newest"],
                r["kept_named"], r["errors"], r["note"]))


def run(real):
    t0 = time.time()
    stamp = time.strftime("%Y-%m-%d_%H%M%S", time.localtime(now()))
    rec = {"version": VERSION, "when": time.strftime("%Y-%m-%d %H:%M", time.localtime(now())), "mode": "run" if real else "dry",
           "result": "DONE", "note": "", "found_files": 0, "found_bytes": 0, "removed_files": 0, "removed_bytes": 0,
           "db_removed": 0, "db_bytes": 0, "code_removed": 0, "code_bytes": 0, "archive": "", "left_files": 0,
           "left_bytes": 0, "kept_young": 0, "kept_newest": 0, "kept_named": 0, "errors": 0, "age_days": AGE_DAYS}
    if os.path.exists(LOCK):
        rec.update(result="HELD", note="an installer holds the build lock -- nothing touched")
        if real:
            write_latest(rec)
        print(one_line(rec))
        return 0
    if real:                                         # hold the build lock for the run: no installer starts mid-tidy
        try:
            os.mkdir(LOCK)
        except OSError:
            rec.update(result="HELD", note="the build lock could not be taken -- nothing touched")
            write_latest(rec)
            print(one_line(rec))
            return 0
        try:
            with open(os.path.join(LOCK, "owner"), "w") as fh:
                fh.write("S1019_SERVER_BAK_TIDY %d tidy\n" % os.getpid())
            return run_held(rec, t0, stamp)
        finally:
            try:
                os.remove(os.path.join(LOCK, "owner"))
            except OSError:
                pass
            try:
                os.rmdir(LOCK)
            except OSError:
                pass
    return run_held(rec, t0, stamp, real=False)


def fin_cover():
    """A finance_*.db in /root/backups/finance under 2 days old -- else finance.db's backups are not removed."""
    try:
        return any(n.startswith("finance_") and n.endswith(".db") and now() - os.path.getmtime(os.path.join(FINBK, n)) < 2 * 86400
                   for n in os.listdir(FINBK))
    except OSError:
        return False


def sweep_parts():
    try:
        for n in os.listdir(ARCH):
            if n.startswith("baks_") and n.endswith(".part"):
                os.remove(os.path.join(ARCH, n))
    except OSError:
        pass


def run_held(rec, t0, stamp, real=True):
    if real:
        sweep_parts()                                # a run stopped by SIGKILL may have left one
    found = find()
    keep, db, code, why = plan(found)
    rec.update(found_files=len(found), found_bytes=sum(f[4] for f in found), kept_young=why["young"],
               kept_newest=why["newest"], kept_named=why["named"])
    gone = []
    if not real:
        rec.update(result="DRY", note="dry: would remove finance.db %d (%s) . archive first %d (%s)" % (
            len(db), gb(sum(f[4] for f in db)), len(code), gb(sum(f[4] for f in code))))
        if db and not fin_cover():
            rec["note"] += " -- BUT no daily finance copy under 2 days old: the finance.db ones would be KEPT"
        rec.update(left_files=len(found), left_bytes=rec["found_bytes"])
        print(one_line(rec))
        return 0
    if db and not fin_cover():
        rec["note"] = "finance.db backups kept: no daily copy under 2 days old in the finance backups folder"
        db = []
        rec["result"] = "HELD"
    for f in db:
        try:
            st = os.lstat(f[0])
            if (st.st_mtime, st.st_size, st.st_ino) != f[6] or not os.path.isfile(f[0]) or os.path.islink(f[0]):
                continue                             # changed since the walk: leave it
            os.remove(f[0])
            gone.append(f)
            rec["db_removed"] += 1
            rec["db_bytes"] += f[4]
        except OSError:
            rec["errors"] += 1
    if code:
        try:
            st = os.statvfs(os.path.dirname(ARCH) if not os.path.isdir(ARCH) else ARCH)
            if st.f_bavail * st.f_frsize < sum(f[4] for f in code) + 500 * 1024 * 1024:
                raise RuntimeError("not enough free space for the archive")
            name, proven = archive(code, stamp)
            rec["archive"] = name
            pv = set(proven)
            for f in code:
                if f[0] not in pv:
                    continue
                try:
                    st = os.lstat(f[0])
                    if (st.st_mtime, st.st_size, st.st_ino) != f[6]:
                        continue
                    os.remove(f[0])
                    gone.append(f)
                    rec["code_removed"] += 1
                    rec["code_bytes"] += f[4]
                except OSError:
                    rec["errors"] += 1
        except Exception as ex:                      # noqa -- the archived part HELD, the finance.db part stands
            rec.update(result="HELD", note="archive not made, those backups kept: %s%s" % (
                type(ex).__name__, " errno %s" % ex.errno if getattr(ex, "errno", None) else ""))
    rec["removed_files"] = len(gone)
    rec["removed_bytes"] = sum(f[4] for f in gone)
    rec["left_files"] = len(found) - len(gone)
    rec["left_bytes"] = rec["found_bytes"] - rec["removed_bytes"]
    if rec["errors"] and rec["result"] == "DONE":
        rec["result"] = "DONE-WITH-ERRORS"
    if not rec["note"]:
        rec["note"] = "took %.0f s" % (time.time() - t0)
    write_latest(rec)
    print(one_line(rec))
    return 0 if rec["result"] in ("DONE", "DONE-WITH-ERRORS") else 2


def check():
    try:
        r = json.load(open(LATEST, encoding="utf-8"))
        print(one_line(r))
    except Exception:                                # noqa -- a missing, torn or short record
        print("TIDY NONE")
        return 1
    return 0


def _stop(signum, frame):                            # a timeout or hang-up: leave through the finally blocks (lock out, no .part)
    raise SystemExit(128 + signum)


def main():
    for sg in (signal.SIGTERM, signal.SIGHUP, signal.SIGINT):
        signal.signal(sg, _stop)
    a = sys.argv[1:]
    if a == ["--run"]:
        return run(True)
    if a == ["--check"]:
        return check()
    if a in ([], ["--dry"]):
        return run(False)
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())

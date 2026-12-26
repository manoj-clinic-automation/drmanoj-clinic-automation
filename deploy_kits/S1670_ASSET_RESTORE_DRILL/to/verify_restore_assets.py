#!/root/wa/venv/bin/python3
# =============================================================================
#  verify_restore_assets.py  ·  kit S1670_ASSET_RESTORE_DRILL, the parent, session S792 (26-Dec-2026; D11_SCANAPP_REVIEW D, D1702)
#  The RESTORE side of the asset archive. Sibling of verify_restore_code.py (S661), whose pattern it follows, and companion to
#  /root/state_backup/assetapp_backup.py (S286/S287, cron 02:30).
#
#  WHAT THE NIGHTLY PROVES, AND WHAT IT DOES NOT. assetapp_backup.py copies assets.db through SQLite's backup call, checks it,
#  writes the archive, reads every member back, ships it to the owner-owned Drive slot assetapp_nightly.tar.gz and reads Drive's
#  md5 back. That proves TRANSPORT. Nobody had pulled the slot back down, opened its database and held it against the box: the
#  photos of every scanned paper live in that archive.
#
#  THIS DRILL, Sundays 02:40 (# S1670_ASSET_DRILL, with the pulse mark): the newest slot downloaded to the work dir (/tmp unless the
#  conf says WORK_DIR), its md5 against Drive's, the tar read member by member (every gzip CRC; only assets.db written to disk),
#  the restored assets.db opened with PRAGMA integrity_check, and its row counts (assets, bills, stationery_line) held against the
#  live /root/assetapp/assets.db opened READ ONLY: the live one is equal or newer. Then the work dir is cleaned, on every path.
#  If assetapp_backup.py is still running (02:30 start), it waits for it, up to 30 minutes.
#
#  STRICTLY READ-ONLY ON DRIVE AND ON THE APP: the Drive class has list and download only; the live database is opened mode=ro.
#  On the box it writes its temp files (deleted), its state file and one summary line.
#
#  Log lines: 'DRILL PASS -- ...' or 'DRILL FAIL -- ...'.   Exit: 0 pass · 2 usage · 10 conf/SA · 11 no FOLDER_ID · 13 slot missing
#  · 20 Drive unreachable · 30 download bad · 31 archive unreadable · 32 assets.db missing or not sound · 33 no room in the work dir.
#    python3 verify_restore_assets.py          the drill
#    python3 verify_restore_assets.py --dry    conf, key, folder, slot present (no download)
#    --keep (leave the work files) · --root P (root every path at P: the walk)
#  No patient data, no ids, no key paths, no secrets in this file (F-185).
# =============================================================================
import hashlib
import json
import os
import shutil
import sqlite3
import sys
import tarfile
import tempfile
import time
import warnings

warnings.filterwarnings("ignore", category=FutureWarning)

KIT = "S1670_ASSET_RESTORE_DRILL"
CONF_REL = "root/finance/drive_backup.conf"          # the same conf assetapp_backup.py / finance_drive_backup.py read
SLOT = "assetapp_nightly.tar.gz"                     # assetapp_backup.py NIGHTLY_SLOT
DB_MEMBER = "assetapp/assets.db"                     # assetapp_backup.py's arcname
LIVE_DB_REL = "root/assetapp/assets.db"
STATE_REL = "root/state_backup/verify_restore_assets.state.json"
SUMMARY_REL = "root/state_backup/verify_restore_assets.summary.txt"
COUNTS = ("assets", "bills", "stationery_line")
MUST_HAVE_ROWS = ("bills",)
CHUNK = 1 << 20
WAIT_FOR = "assetapp_backup.py"
WAIT_MAX_S = int(os.environ.get("ASSET_DRILL_WAIT_S", "1800"))
ROOM_SPARE = 200 * 1024 ** 2


def log(*a):
    print("[%s]" % time.strftime("%Y-%m-%d %H:%M:%S"), *a, flush=True)


class Fail(Exception):
    def __init__(self, code, label, msg):
        Exception.__init__(self, msg)
        self.code, self.label = code, label


def under_root(root, rel):
    return os.path.join(root, rel.lstrip("/"))


def load_conf(path):
    conf = {}
    if os.path.exists(path):
        for line in open(path):
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                conf[k.strip()] = v.strip()
    return conf


def make_session(sa_json):
    from google.oauth2.service_account import Credentials
    from google.auth.transport.requests import AuthorizedSession
    return AuthorizedSession(Credentials.from_service_account_file(sa_json, scopes=["https://www.googleapis.com/auth/drive"]))


class Drive:
    """The two READ-ONLY Drive calls this drill needs, and nothing else (no update, no patch, no pin)."""
    API = "https://www.googleapis.com/drive/v3"

    def __init__(self, session):
        self.s = session

    def _ck(self, r, what):
        if r.status_code >= 300:
            raise RuntimeError("%s -> HTTP %s" % (what, r.status_code))
        return r

    def list(self, folder_id):
        files, token = [], None
        while True:
            params = {"q": "'%s' in parents and trashed=false" % folder_id, "fields": "nextPageToken,files(id,name,size,md5Checksum)",
                      "pageSize": "1000"}
            if token:
                params["pageToken"] = token
            j = self._ck(self.s.get(self.API + "/files", params=params), "list").json()
            files += j.get("files", [])
            token = j.get("nextPageToken")
            if not token:
                return files

    def download(self, file_id, dest):
        r = self._ck(self.s.get(self.API + "/files/%s" % file_id, params={"alt": "media"}, stream=True), "download")
        n = 0
        with open(dest, "wb") as fh:
            for b in r.iter_content(CHUNK):
                if b:
                    fh.write(b)
                    n += len(b)
        return n


def md5_file(path):
    h = hashlib.md5()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(CHUNK), b""):
            h.update(b)
    return h.hexdigest()


def backup_running():
    """True while assetapp_backup.py runs (its 02:30 night may still be writing the slot)."""
    me = os.getpid()
    for p in os.listdir("/proc"):
        if not p.isdigit() or int(p) == me:
            continue
        try:
            with open("/proc/%s/cmdline" % p, "rb") as fh:
                if WAIT_FOR.encode() in fh.read():
                    return True
        except OSError:
            continue
    return False


def wait_for_backup(probe=backup_running, sleep=time.sleep):
    waited = 0
    while probe():
        if waited >= WAIT_MAX_S:
            raise Fail(20, "backup still running", "assetapp_backup.py was still running after %d minutes" % (WAIT_MAX_S // 60))
        sleep(30)
        waited += 30
    return waited


def read_archive(tgz, tree):
    """Read EVERY member in full (each gzip CRC); write only assets.db. -> (files, bytes, uploads, db_path)."""
    files = size = uploads = 0
    db_path = None
    try:
        with tarfile.open(tgz, "r|gz") as tf:
            for m in tf:
                parts = m.name.replace("\\", "/").split("/")
                if m.name.startswith(("/", "\\")) or ".." in parts or parts[0] == "":
                    raise Fail(31, "unsafe member", "an archive member has an unsafe path")
                if m.isdir():
                    continue
                if not m.isfile():
                    raise Fail(31, "odd member", "the archive carries a member that is not a file or a folder")
                fh = tf.extractfile(m)
                if m.name == DB_MEMBER:
                    db_path = os.path.join(tree, "assets.db")
                    with open(db_path, "wb") as out:
                        for b in iter(lambda: fh.read(CHUNK), b""):
                            out.write(b)
                    os.chmod(db_path, 0o600)
                else:
                    for _b in iter(lambda: fh.read(CHUNK), b""):
                        pass
                    if parts[:2] == ["assetapp", "uploads"]:
                        uploads += 1
                files += 1
                size += m.size
    except Fail:
        raise
    except Exception as ex:                                          # noqa: BLE001
        raise Fail(31, "archive unreadable", "the archive could not be read through (%s) -- transport verified bytes that are not a "
                   "usable tar.gz" % type(ex).__name__)
    return files, size, uploads, db_path


def counts(path, ro=True):
    c = sqlite3.connect(("file:%s?mode=ro" % path) if ro else path, uri=ro, timeout=20)
    try:
        names = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        return {t: (c.execute("SELECT COUNT(*) FROM %s" % t).fetchone()[0] if t in names else None) for t in COUNTS}
    finally:
        c.close()


def integrity(path):
    c = sqlite3.connect("file:%s?mode=ro" % path, uri=True, timeout=20)
    try:
        return str(c.execute("PRAGMA integrity_check").fetchone()[0])
    finally:
        c.close()


def write_state(p, new):
    state = {}
    try:
        state = json.load(open(p))
    except Exception:                                                # noqa: BLE001
        state = {}
    state.update(new)
    try:
        os.makedirs(os.path.dirname(p), 0o700, exist_ok=True)
        with open(p + ".tmp", "w") as fh:
            json.dump(state, fh, indent=2, sort_keys=True)
            fh.write("\n")
        os.replace(p + ".tmp", p)
        os.chmod(p, 0o600)
    except OSError as ex:
        log("WARNING: the state file could not be written:", ex)


def connect(root):
    cp = under_root(root, CONF_REL)
    if not os.path.exists(cp):
        raise Fail(10, "no conf", "no conf at %s -- the drill reads the SAME conf the backup reads" % cp)
    conf = load_conf(cp)
    sa = conf.get("SA_JSON")
    if not sa or not os.path.exists(sa):
        raise Fail(10, "no service account", "SA_JSON is not set in the conf, or does not point at an existing file")
    if not conf.get("FOLDER_ID"):
        raise Fail(11, "no folder", "FOLDER_ID is not set in the conf")
    return conf, sa, conf["FOLDER_ID"]


def drill(root="/", keep=False, dry=False, drive_cls=Drive, session_maker=make_session, probe=backup_running, sleep=time.sleep,
          free_bytes=None):
    now_iso = time.strftime("%Y-%m-%dT%H:%M:%S")
    st = {"last_run_iso": now_iso, "kit": KIT, "slot": SLOT, "result": "FAIL (did not start)"}
    sp, sm = under_root(root, STATE_REL), under_root(root, SUMMARY_REL)
    tgz = tree = None
    code = 0
    try:
        conf, sa, fid = connect(root)
        sp = conf.get("VERIFY_ASSETS_STATE_FILE") or sp
        wd = conf.get("WORK_DIR") or "/tmp"
        os.makedirs(wd, 0o700, exist_ok=True)
        if not dry:
            w = wait_for_backup(probe, sleep)
            if w:
                log("waited %d min for assetapp_backup.py to finish" % (w // 60))
        try:
            d = drive_cls(session_maker(sa))
            meta = {f["name"]: f for f in d.list(fid)}.get(SLOT)
        except Fail:
            raise
        except Exception as ex:                                      # noqa: BLE001
            raise Fail(20, "drive unreachable", "cannot reach Google Drive (%s)" % type(ex).__name__)
        if meta is None:
            raise Fail(13, "slot missing", "the slot %s is not in the Drive folder" % SLOT)
        size = int(meta.get("size") or 0)
        log("1 · slot %s · %s bytes · drive md5 %s" % (SLOT, size or "?", meta.get("md5Checksum") or "(none)"))
        if dry:
            st["result"] = "PREFLIGHT OK"
            log("PREFLIGHT OK -- nothing downloaded")
            return 0
        free = shutil.disk_usage(wd).free if free_bytes is None else free_bytes
        if size and free < size + ROOM_SPARE + size // 2:
            raise Fail(33, "no room", "the work dir has %d MB free; the archive needs %d MB and its database" % (free // 2**20, size // 2**20))
        fd, tgz = tempfile.mkstemp(suffix=".tar.gz", prefix="restore_assets_", dir=wd)
        os.close(fd)
        os.chmod(tgz, 0o600)
        for attempt in (1, 2):                                       # a slot replaced while it came down: once more
            try:
                got = d.download(meta["id"], tgz)
            except Exception as ex:                                  # noqa: BLE001
                raise Fail(30, "download failed", "the download failed (%s)" % type(ex).__name__)
            m5 = md5_file(tgz)
            if got and (not meta.get("md5Checksum") or m5 == meta["md5Checksum"]):
                break
            if attempt == 1:
                log("    the download did not match Drive's md5 -- the slot may have just been replaced; listing again")
                meta = {f["name"]: f for f in d.list(fid)}.get(SLOT) or meta
                continue
            raise Fail(30, "download md5", "the downloaded bytes do not match Drive's md5 (%d bytes)" % got)
        st["drive_md5"] = m5
        log("2 · downloaded %d bytes, md5 matches Drive: %s" % (got, m5))
        tree = tempfile.mkdtemp(prefix="restore_assets_tree_", dir=wd)
        os.chmod(tree, 0o700)
        files, nbytes, uploads, db = read_archive(tgz, tree)
        st.update(members=files, member_bytes=nbytes, uploads=uploads)
        log("3 · read through: %d files, %d bytes, %d uploads (every gzip CRC good)" % (files, nbytes, uploads))
        if not db:
            raise Fail(32, "no database", "%s is not in the archive" % DB_MEMBER)
        try:
            ic = integrity(db)
        except sqlite3.Error as ex:
            ic = "unreadable (%s)" % type(ex).__name__
        st["integrity"] = ic
        if ic != "ok":
            raise Fail(32, "integrity", "the restored assets.db fails PRAGMA integrity_check: %s" % ic[:80])
        got_c = counts(db)
        try:
            live_c = counts(under_root(root, LIVE_DB_REL))
        except sqlite3.Error as ex:
            raise Fail(32, "live unreadable", "the live assets.db could not be read (%s)" % type(ex).__name__)
        st.update(restored=got_c, live=live_c)
        log("4 · the restored assets.db: integrity ok · %s" % " · ".join("%s %s" % (t, got_c[t]) for t in COUNTS))
        log("5 · the live assets.db (read only): %s" % " · ".join("%s %s" % (t, live_c[t]) for t in COUNTS))
        empty = [t for t in MUST_HAVE_ROWS if not got_c.get(t)]
        if empty:
            raise Fail(32, "empty", "the restored database holds no %s" % ", ".join(empty))
        behind = [t for t in COUNTS if got_c.get(t) is not None and live_c.get(t) is not None and live_c[t] < got_c[t]]
        st["result"] = "PASS" + (" (with warnings)" if behind else "")
        st["last_pass_iso"] = now_iso
        if behind:
            log("    WARNING: the live database holds FEWER rows than the archive in %s (rows removed since the night?)" % ", ".join(behind))
        log("DRILL PASS -- %s · %d files · %d uploads · integrity ok · %s" % (SLOT, files, uploads,
            " · ".join("%s %s/%s" % (t, got_c[t], live_c[t]) for t in COUNTS)))
        return 0
    except Fail as f:
        st["result"] = "FAIL (%s)" % f.label
        st["last_failure_iso"] = now_iso
        log("DRILL FAIL -- %s · %s: %s" % (SLOT, f.label, f))
        code = f.code
        return code
    finally:
        for p in (tgz, tree):
            if p and os.path.exists(p) and not keep:
                shutil.rmtree(p, ignore_errors=True) if os.path.isdir(p) else os.unlink(p)
        write_state(sp, st)
        if not dry:
            try:
                with open(sm, "a") as fh:
                    fh.write("%s %s slot=%s members=%s uploads=%s integrity=%s\n" % (now_iso, st["result"], SLOT, st.get("members"),
                                                                                  st.get("uploads"), st.get("integrity")))
            except OSError:
                pass


def main(argv):
    keep = dry = False
    root = os.environ.get("ROOT", "/") or "/"
    a = list(argv[1:])
    while a:
        x = a.pop(0)
        if x == "--keep":
            keep = True
        elif x == "--dry":
            dry = True
        elif x == "--root" and a:
            root = a.pop(0)
        else:
            print("usage: verify_restore_assets.py [--dry] [--keep] [--root PATH]")
            return 2
    return drill(root=root, keep=keep, dry=dry)


if __name__ == "__main__":
    sys.exit(main(sys.argv))

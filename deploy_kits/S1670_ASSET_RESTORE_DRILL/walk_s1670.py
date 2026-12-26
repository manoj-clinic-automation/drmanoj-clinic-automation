#!/usr/bin/env python3
"""walk_s1670.py -- S1670_ASSET_RESTORE_DRILL on MADE-UP data only.
    walk_s1670.py <dir with verify_restore_assets.py>
A made-up root (conf, key file, live assets.db), made-up archives in assetapp_backup.py's own shape (assetapp/assets.db +
assetapp/uploads/...) and a stand-in Drive with list and download only. Last line: RESULT S1670 n/m."""
import gzip, hashlib, importlib.util, io, json, os, shutil, sqlite3, sys, tarfile, tempfile
D = os.path.abspath(sys.argv[1]); W = tempfile.mkdtemp(prefix="w1670_"); res = []
def ok(n, c, w=""):
    res.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ("" if c else "  -- " + str(w)[:300]))
def fin():
    shutil.rmtree(W, ignore_errors=True); print("RESULT S1670 %d/%d" % (sum(res), len(res))); sys.exit(0 if res and all(res) else 1)
p = os.path.join(D, "verify_restore_assets.py")
if not os.path.isfile(p):
    ok("the drill verify_restore_assets.py is there", False, "not in this tree"); fin()
spec = importlib.util.spec_from_file_location("vra", p); V = importlib.util.module_from_spec(spec); spec.loader.exec_module(V)
ROOT = os.path.join(W, "root_"); os.makedirs(os.path.join(ROOT, "root", "finance")); os.makedirs(os.path.join(ROOT, "root", "assetapp"))
os.makedirs(os.path.join(ROOT, "root", "state_backup")); WD = os.path.join(W, "work"); os.makedirs(WD)
KEY = os.path.join(W, "sa.json"); open(KEY, "w").write("{}")
open(os.path.join(ROOT, "root", "finance", "drive_backup.conf"), "w").write("SA_JSON=%s\nFOLDER_ID=folder1\nWORK_DIR=%s\n" % (KEY, WD))
def mkdb(path, bills=40, assets=12, lines=30, extra=True):
    c = sqlite3.connect(path)
    c.executescript("CREATE TABLE assets (id INTEGER PRIMARY KEY, name TEXT); CREATE TABLE bills (id INTEGER PRIMARY KEY, stamp_no TEXT);"
                    + ("CREATE TABLE stationery_line (id INTEGER PRIMARY KEY, qty REAL);" if extra else ""))
    c.executemany("INSERT INTO bills (stamp_no) VALUES (?)", [("B-%04d" % i,) for i in range(bills)])
    c.executemany("INSERT INTO assets (name) VALUES (?)", [("a%d" % i,) for i in range(assets)])
    if extra:
        c.executemany("INSERT INTO stationery_line (qty) VALUES (?)", [(1,)] * lines)
    c.commit(); c.close()
LIVE = os.path.join(ROOT, "root", "assetapp", "assets.db"); mkdb(LIVE, bills=45, assets=12, lines=33)
def archive(path, db=True, uploads=3, bad_member=None, bills=40):
    snap = os.path.join(W, "snap.db")
    if os.path.exists(snap):
        os.remove(snap)
    mkdb(snap, bills=bills)
    with tarfile.open(path, "w:gz") as tf:
        if db:
            tf.add(snap, arcname="assetapp/assets.db")
        for i in range(uploads):
            b = os.urandom(5000); ti = tarfile.TarInfo("assetapp/uploads/scan_%d.jpg" % i); ti.size = len(b); tf.addfile(ti, io.BytesIO(b))
        if bad_member == "unsafe":
            b = b"x"; ti = tarfile.TarInfo("../evil"); ti.size = 1; tf.addfile(ti, io.BytesIO(b))
        if bad_member == "link":
            ti = tarfile.TarInfo("assetapp/uploads/l"); ti.type = tarfile.SYMTYPE; ti.linkname = "/etc/passwd"; tf.addfile(ti)
    return path
class FakeDrive:
    files, md5_lie, calls = {}, False, []
    def __init__(self, s):
        pass
    def list(self, fid):
        FakeDrive.calls.append("list")
        return [dict(id=n, name=n, size=str(os.path.getsize(p)), md5Checksum=("0" * 32 if FakeDrive.md5_lie else hashlib.md5(open(p, "rb").read()).hexdigest()))
                for n, p in FakeDrive.files.items()]
    def download(self, fid, dest):
        FakeDrive.calls.append("download"); shutil.copy(FakeDrive.files[fid], dest); return os.path.getsize(dest)
    def update_content(self, *a):
        raise AssertionError("the drill wrote to Drive")
def run(probe=lambda: False, **kw):
    FakeDrive.calls = []
    import contextlib
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = V.drill(root=ROOT, drive_cls=FakeDrive, session_maker=lambda sa: None, probe=probe, sleep=lambda s: None, **kw)
    return rc, buf.getvalue()
def state():
    return json.load(open(os.path.join(ROOT, "root", "state_backup", "verify_restore_assets.state.json")))
def left():
    return os.listdir(WD)
ok("V00 the drill's Drive class can only list and download", not [m for m in dir(V.Drive) if m in ("update_content", "patch_meta", "pin_revision", "upload")])
A1 = archive(os.path.join(W, "a1.tar.gz")); FakeDrive.files = {V.SLOT: A1}
rc, out = run()
ok("V01 a sound archive -> DRILL PASS, exit 0, counts against the live one", rc == 0 and "DRILL PASS" in out and "bills 40/45" in out, out[-400:])
ok("V02 the state file says PASS with its time; the summary line written", state().get("result") == "PASS" and state().get("last_pass_iso")
   and "PASS" in open(os.path.join(ROOT, "root", "state_backup", "verify_restore_assets.summary.txt")).read())
ok("V03 the work dir cleaned (no download, no tree left)", left() == [], left())
ok("V04 every member read: 1 database + 3 uploads", state().get("members") == 4 and state().get("uploads") == 3, state())
rc, out = run(dry=True)
ok("V05 --dry lists the slot and downloads nothing", rc == 0 and "PREFLIGHT OK" in out and "download" not in FakeDrive.calls, (out, FakeDrive.calls))
FakeDrive.files = {}
rc, out = run(); ok("V06 the slot missing -> FAIL exit 13", rc == 13 and "DRILL FAIL" in out, out[-300:])
bad = os.path.join(W, "bad.tar.gz"); b = open(A1, "rb").read(); open(bad, "wb").write(b[: len(b) // 2])
FakeDrive.files = {V.SLOT: bad}
rc, out = run(); ok("V07 a torn archive (half the bytes) -> FAIL exit 31, cleaned", rc == 31 and left() == [], (rc, out[-300:], left()))
FakeDrive.files = {V.SLOT: A1}; FakeDrive.md5_lie = True
rc, out = run(); ok("V08 bytes not matching Drive's md5 (twice) -> FAIL exit 30, listed again before failing", rc == 30 and FakeDrive.calls.count("list") == 2, (rc, FakeDrive.calls))
FakeDrive.md5_lie = False
FakeDrive.files = {V.SLOT: archive(os.path.join(W, "nodb.tar.gz"), db=False)}
rc, out = run(); ok("V09 no assets.db in the archive -> FAIL exit 32", rc == 32, out[-300:])
cor = os.path.join(W, "cor.tar.gz"); snap = os.path.join(W, "c.db"); mkdb(snap)
raw = bytearray(open(snap, "rb").read()); raw[4096: 4096 + 12] = b"\xff" * 12; open(snap, "wb").write(bytes(raw))
with tarfile.open(cor, "w:gz") as tf:
    tf.add(snap, arcname="assetapp/assets.db")
FakeDrive.files = {V.SLOT: cor}
rc, out = run(); ok("V10 a damaged database inside -> FAIL (integrity or unreadable), exit 32 or 31", rc in (31, 32) and "DRILL FAIL" in out, (rc, out[-300:]))
FakeDrive.files = {V.SLOT: archive(os.path.join(W, "uns.tar.gz"), bad_member="unsafe")}
rc, out = run(); ok("V11 an unsafe member path -> FAIL exit 31, nothing written outside", rc == 31 and not os.path.exists(os.path.join(W, "evil")), out[-200:])
FakeDrive.files = {V.SLOT: archive(os.path.join(W, "lnk.tar.gz"), bad_member="link")}
rc, out = run(); ok("V12 a link member -> FAIL exit 31", rc == 31, out[-200:])
FakeDrive.files = {V.SLOT: archive(os.path.join(W, "emp.tar.gz"), bills=0)}
rc, out = run(); ok("V13 a restored database with no papers -> FAIL exit 32", rc == 32 and "no bills" in out, out[-200:])
FakeDrive.files = {V.SLOT: archive(os.path.join(W, "more.tar.gz"), bills=50)}
rc, out = run(); ok("V14 the live one holds fewer papers than the archive -> PASS with a warning (rows removed?)", rc == 0 and state()["result"] == "PASS (with warnings)", out[-300:])
FakeDrive.files = {V.SLOT: A1}
n = {"k": 0}
def busy():
    n["k"] += 1; return n["k"] <= 3
rc, out = run(probe=busy); ok("V15 assetapp_backup.py still running -> waits, then the drill", rc == 0 and "waited" in out, out[-300:])
V.WAIT_MAX_S = 60
rc, out = run(probe=lambda: True); ok("V16 the backup running past the wait -> FAIL exit 20, nothing downloaded", rc == 20 and "download" not in FakeDrive.calls, out[-200:])
V.WAIT_MAX_S = 1800
rc, out = run(free_bytes=10); ok("V17 no room in the work dir -> FAIL exit 33 before downloading", rc == 33 and "download" not in FakeDrive.calls, out[-200:])
os.remove(os.path.join(ROOT, "root", "finance", "drive_backup.conf"))
rc, out = run(); ok("V18 no conf -> FAIL exit 10", rc == 10, out[-200:])
ok("V19 the live database was never written (opened read only)", sqlite3.connect(LIVE).execute("SELECT COUNT(*) FROM bills").fetchone()[0] == 45)
fin()

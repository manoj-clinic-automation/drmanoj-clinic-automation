#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1113.py -- kit S1113_ASSETS_DB_NIGHTLY: the given assetapp_backup.py on a made-up root in a scratch folder, with a made-up
Drive (nothing leaves the process). Made-up rows only. The scratch is removed.
    python3 -B walk_s1113.py <assetapp_backup.py> [--expect-red]"""
import datetime as dt, gzip, importlib.util, os, shutil, sqlite3, sys, tempfile

PATH = sys.argv[1]
EXPECT_RED = "--expect-red" in sys.argv
spec = importlib.util.spec_from_file_location("ab_walk", PATH)
ab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ab)
SLOT = "assets_nightly.db.gz"
RES = {}


def ck(name, fn):
    try:
        ok = bool(fn())
    except Exception as e:                                           # noqa: BLE001
        ok = False
        name += " -- %r" % e
    RES[name.split(" ")[0]] = ok
    print(("GREEN " if ok else "RED   ") + name)


class Corrupt(ab.FakeDrive):
    def update_content(self, fid, path):
        ab.FakeDrive.update_content(self, fid, path)
        if self.files[fid]["name"] == SLOT and getattr(self, "bad", False):
            self.files[fid]["md5Checksum"] = "0" * 32


base = tempfile.mkdtemp(prefix="s1113walk_")
try:
    root, dest = os.path.join(base, "root"), os.path.join(base, "backups")
    app = os.path.join(root, "assetapp")
    os.makedirs(os.path.join(app, "uploads", "2031"))
    os.makedirs(dest)
    con = sqlite3.connect(os.path.join(app, "assets.db"))
    con.execute("CREATE TABLE bills (id INTEGER PRIMARY KEY, vendor TEXT)")
    con.executemany("INSERT INTO bills(vendor) VALUES (?)", [("WALK ONE",), ("WALK TWO",), ("WALK THREE",)])
    con.commit(); con.close()
    open(os.path.join(app, "uploads", "2031", "walk.pdf"), "wb").write(b"%PDF-1.4 made-up\n")
    now = dt.datetime(2031, 3, 12, 2, 30, tzinfo=ab.IST)
    fk = Corrupt(slots=(ab.NIGHTLY_SLOT, ab.MONTHLY_SLOT, SLOT))
    fac = lambda: (fk, "folder")
    sid = [k for k, f in fk.files.items() if f["name"] == SLOT][0]
    dbz = os.path.join(dest, SLOT)
    c1, l1 = ab.run(root, dest, True, now, fac)

    def rows():
        with gzip.open(dbz, "rb") as g, open(os.path.join(base, "x.db"), "wb") as o:
            shutil.copyfileobj(g, o)
        x = sqlite3.connect(os.path.join(base, "x.db"))
        n = x.execute("SELECT COUNT(*) FROM bills").fetchone()[0]
        x.close()
        return n
    ck("W1 a good night writes the database copy beside the archives, and it opens with its 3 rows", lambda: c1 == 0 and rows() == 3)
    ck("W2 the copy is on its Drive slot, read back by md5 and recorded", lambda: fk.files[sid]["md5Checksum"] == ab.md5(dbz)
       and ("md5=%s" % ab.md5(dbz)) in fk.files[sid]["description"])
    revs = len(fk.files[sid]["revs"])
    import time as _t; _t.sleep(1.2)                                  # a later second: the copy's bytes must not carry a clock
    c2, l2 = ab.run(root, dest, True, now + dt.timedelta(days=1), fac)
    ck("W3 an unchanged database is not shipped again (Drive's history not spent)", lambda: len(fk.files[sid]["revs"]) == revs and c2 == 0)
    con = sqlite3.connect(os.path.join(app, "assets.db")); con.execute("INSERT INTO bills(vendor) VALUES ('WALK FOUR')"); con.commit(); con.close()
    c3, l3 = ab.run(root, dest, True, now + dt.timedelta(days=2), fac)
    ck("W4 a changed database ships again, and the copy carries the new row", lambda: len(fk.files[sid]["revs"]) == revs + 1 and rows() == 4)
    con = sqlite3.connect(os.path.join(app, "assets.db")); con.execute("INSERT INTO bills(vendor) VALUES ('WALK FIVE')"); con.commit(); con.close()
    fk.bad = True
    c4, l4 = ab.run(root, dest, True, now + dt.timedelta(days=3), fac)
    fk.bad = False
    ck("W5 the copy not verifying on Drive is a warning; the night's archive stays OK", lambda: c4 == 0 and "db copy WARN did not verify" in l4)
    two = ab.FakeDrive(slots=(ab.NIGHTLY_SLOT, ab.MONTHLY_SLOT))
    c5, l5 = ab.run(root, dest, True, now + dt.timedelta(days=4), lambda: (two, "folder"))
    ck("W6 no database slot in the folder: a warning naming it; the night stays OK", lambda: c5 == 0 and SLOT in l5)
    if sid in fk.files:
        fk.files[sid]["md5Checksum"] = "f" * 32                       # the Drive file changed by hand; its note still says our md5
        if os.path.exists(dbz):
            fk.files[sid]["description"] = "assets db copy (S1113) · md5=%s · bytes=1 · shipped=walk" % ab.md5(dbz)
    r9 = len(fk.files[sid]["revs"])
    c9, l9 = ab.run(root, dest, True, now + dt.timedelta(days=6), fac)
    ck("W9 a Drive copy that no longer matches is shipped again, even when its note says ours", lambda: len(fk.files[sid]["revs"]) == r9 + 1 and c9 == 0)
    keep = ab.md5(dbz) if os.path.exists(dbz) else None
    real_md5 = ab.md5
    ab.md5 = lambda p: ("0" * 32) if ".assetapp_snap_" in p else real_md5(p)   # the snapshot's own md5 disagrees with the gzip
    con = sqlite3.connect(os.path.join(app, "assets.db")); con.execute("INSERT INTO bills(vendor) VALUES ('WALK SEVEN')"); con.commit(); con.close()
    c10, l10 = ab.run(root, dest, True, now + dt.timedelta(days=7), fac)
    ab.md5 = real_md5
    ck("W10 a copy that does not read back whole is never kept: a warning, the last good copy stays", lambda: c10 == 0 and "db copy WARN" in l10
       and keep is not None and ab.md5(dbz) == keep)
    good = ab.md5(dbz) if os.path.exists(dbz) else None
    shutil.move(os.path.join(app, "uploads"), os.path.join(base, "away"))
    con = sqlite3.connect(os.path.join(app, "assets.db")); con.execute("INSERT INTO bills(vendor) VALUES ('WALK SIX')"); con.commit(); con.close()
    c6, l6 = ab.run(root, dest, True, now + dt.timedelta(days=5), fac)
    ck("W7 a FAILED night (uploads missing) never replaces the last good copy", lambda: c6 == 1 and good is not None and ab.md5(dbz) == good)
    ck("W8 nothing half-written is left beside the archives", lambda: not [n for n in os.listdir(dest) if n.endswith(".part")])
finally:
    shutil.rmtree(base, ignore_errors=True)
reds = [k for k, v in RES.items() if not v]
if EXPECT_RED:
    if len(reds) >= 8:
        print("CONTROL: %d went red as they must" % len(reds)); sys.exit(0)
    print("CONTROL FAILED: only %s red" % reds); sys.exit(1)
print("WALK: %d green, %d red" % (len(RES) - len(reds), len(reds)))
sys.exit(0 if not reds else 1)

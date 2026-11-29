"""live_s986.py -- kit S986: the Expiry watch page on a COPY, old files vs new, after the watcher's seed tick; the box taken out of
the new page, the two must be identical.  Counts only.   run <finance dir> <db copy> <archive> <spine> <out.html> | compare a b"""
import os, sys, re, shutil, tempfile, datetime as dt
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") != HERE]
if sys.argv[1] == "compare":
    a, b = (open(p, encoding="utf-8").read() for p in sys.argv[2:4])
    box = re.findall(r"<details(?: open)?><summary><h3>This month's exports.*?</details>", b, re.S)
    b2 = b.replace(box[0], "") if len(box) == 1 else b
    print("LIVE-SHAPE same=%s box=%d old=%d new=%d" % (a == b2, len(box), len(a), len(b))); sys.exit(0)
TGT, DB0, ARCH, SPINE, OUT = sys.argv[2:7]
sys.path.insert(0, TGT)
import sqlite3                                                       # noqa: E402
tmp = tempfile.mkdtemp(prefix="live_s986_"); db = os.path.join(tmp, "l.db"); shutil.copyfile(DB0, db)
os.environ["ORDER_PUSH_STUB"] = os.path.join(tmp, "p.jsonl")
import expiry_watch as EW                                            # noqa: E402
try:
    import monthly_exports as X                                         # noqa: E402
    X.tick(db=db, spine_path=SPINE, archive=ARCH, now=dt.datetime(2026, 11, 29, 9, 0, tzinfo=X.IST), log=lambda *a: None)
except ImportError:
    pass
c = sqlite3.connect(db); c.row_factory = sqlite3.Row
pg = EW.owner_page(c, dt.date(2026, 11, 29)); c.close()
pg = re.sub(r"Made [0-9: -]+ IST", "Made X IST", pg)
open(OUT, "w", encoding="utf-8").write(pg)
pushed = os.path.exists(os.environ["ORDER_PUSH_STUB"])
shutil.rmtree(tmp, ignore_errors=True)
print("RUN ok=1 bytes=%d pushed=%s" % (len(pg), pushed))

"""live_s989.py mark <lib dir> <finance.db> -- S989's one write on the database: the column purchase_line.cur, the view purchase_line_now and
the mark (purchase_app._ensure, as the service's own first request does), then s989_check. Idempotent; the audit row says how many changed.
Last line: MARK ok=1 rows=N current=N double=N | <month rows/Rs, ...>"""
import os, sys, sqlite3
if len(sys.argv) != 4 or sys.argv[1] != "mark":
    print("usage: live_s989.py mark <lib dir> <finance.db>")
    sys.exit(2)
sys.path.insert(0, sys.argv[2])
os.environ.setdefault("ASSETS_DB", "/nonexistent/s989_assets.db")
import purchase_app as PA                                      # noqa: E402
con = sqlite3.connect(sys.argv[3], timeout=60)
con.row_factory = sqlite3.Row
PA._ensure(con)
ch, n = PA.s989_mark(con, "install")
con.commit()
c = PA.s989_check(con)
rows = con.execute("SELECT COUNT(*) FROM purchase_line").fetchone()[0]
nul = con.execute("SELECT COUNT(*) FROM purchase_line WHERE cur IS NULL").fetchone()[0]
months = " . ".join("%s %d/Rs %.0f" % (m, v.get("rows", 0), v.get("net_p", 0) / 100.0) for m, v in sorted((k, v) for k, v in c.items() if k and not str(k).startswith("_")))
print("MARK ok=%d rows=%d current=%d double=%d kept=%d unmarked=%d | %s" % (1 if (c["_double"] == 0 and nul == 0) else 0, rows, n, c["_double"], c["_kept"], nul, months))

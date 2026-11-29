"""live_s990.py run <lib dir> <a COPY of finance.db> <out.json> | compare <a.json> <b.json>
run: the returns tracker's whole model (scan_register.s740_model) on the copy, as JSON (counts, bills, amounts -- no names of people).
compare: the old and new files' models must be identical today (every return bill holds one copy of its lines). Last line: RUN ok=1 | LIVE-SHAPE same=..."""
import json, os, sys, sqlite3
if sys.argv[1] == "run":
    sys.path.insert(0, sys.argv[2])
    os.environ.setdefault("ASSETS_DB", "/nonexistent/s990_assets.db")
    import purchase_app as PA                                  # noqa: E402
    import scan_register as SR                                 # noqa: E402
    con = sqlite3.connect(sys.argv[3], timeout=30)
    con.row_factory = sqlite3.Row
    PA._ensure(con)
    m = SR.s740_model(con)
    json.dump(m, open(sys.argv[4], "w"), sort_keys=True, default=str)
    con.rollback()
    print("RUN ok=1 returns=%d flags=%d" % (len(m.get("returns") or []), len(m.get("flags") or [])))
else:
    a, b = json.load(open(sys.argv[2])), json.load(open(sys.argv[3]))
    diff = sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))
    print("LIVE-SHAPE same=%s keys=%d differ=%s" % (not diff, len(set(a) | set(b)), ",".join(diff) or "none"))

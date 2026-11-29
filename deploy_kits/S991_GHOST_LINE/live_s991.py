"""live_s991.py repair|undo|check <lib dir> <finance.db> -- S991's one write on the database.
repair: each purchase line dated outside its own report's dates goes back to the ONE live bill of its number inside that report
        (purchase_app.s991_repair; every move recorded in s991_fix, audited, the S989 marks re-set). Idempotent.
undo:   every move in s991_fix not yet undone is put back (old supplier, date, month), marked undone; the marks re-set by the lib given.
check:  counts only.  Last line: S991 ok=1 outside=N placeable=N moved=N | <month lines/Rs of the moved lines' months>"""
import os, sys, sqlite3
if len(sys.argv) != 4 or sys.argv[1] not in ("repair", "undo", "check"):
    print("usage: live_s991.py repair|undo|check <lib dir> <finance.db>")
    sys.exit(2)
sys.path.insert(0, sys.argv[2])
os.environ.setdefault("ASSETS_DB", "/nonexistent/s991_assets.db")
import purchase_app as PA                                      # noqa: E402
con = sqlite3.connect(sys.argv[3], timeout=60)
PA._ensure(con)
moved, left = [], []
if sys.argv[1] == "repair":
    want = os.environ.get("S991_EXPECT", "")                  # 'id>supplier>date;...' -- the plan must be exactly this, else nothing is written
    plan = PA.s991_repair(con, apply=False)
    got = ";".join("%d>%s>%s" % (p[0], p[3], p[4]) for p in plan)
    if want and got and got != want:
        print("S991 ok=0 plan-differs: the database would move [%s], the kit expects [%s] -- nothing written" % (got, want))
        sys.exit(1)
    moved = PA.s991_repair(con, apply=True, who="S991 install")
    con.commit()
elif sys.argv[1] == "undo":
    has = con.execute("SELECT COUNT(*) FROM sqlite_master WHERE name='s991_fix'").fetchone()[0]
    rows = con.execute("SELECT line_id, old_supplier, old_date, old_month, new_supplier FROM s991_fix WHERE undone_at IS NULL").fetchall() if has else []
    left = []
    for lid, sup, d, m, nsup in rows:
        n = con.execute("UPDATE purchase_line SET supplier_norm=?, bill_date=?, month=? WHERE id=? AND supplier_norm IS ?", (sup, d, m, lid, nsup)).rowcount
        if n != 1:
            left.append(lid)                                  # gone, or no longer under the supplier S991 gave it: left as it is, said below
            continue
        con.execute("UPDATE s991_fix SET undone_at=? WHERE line_id=?", (PA.now_iso(), lid))
        moved.append((lid, None, d, sup, d))
    if rows and hasattr(PA, "s989_mark"):
        PA.s989_mark(con, why="s991 undo")
    con.commit()
mo = {p[2][:7] for p in moved if p[2]} | {p[4][:7] for p in moved if p[4]}
c = PA.s989_check(con)
out = len(PA._s991_outside(con)) if hasattr(PA, "_s991_outside") else -1
pl = len(PA.s991_repair(con, apply=False)) if hasattr(PA, "s991_repair") else -1
good = c["_double"] == 0 and (sys.argv[1] != "repair" or out == 0) and not (sys.argv[1] == "undo" and left)
print("S991 ok=%d outside=%d placeable=%d moved=%d%s | %s" % (1 if good else 0, out, pl, len(moved), (" NOT-PUT-BACK=%s" % left) if left else "", " . ".join(
    "%s %d/Rs %.0f" % (m, c.get(m, {}).get("rows", 0), c.get(m, {}).get("net_p", 0) / 100.0) for m in sorted(mo)) or "-"))

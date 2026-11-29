"""walk_s991.py <lib dir> <a COPY of finance.db> -- S991_GHOST_LINE's walk. Writes only to the copy given.
Part 1, the real rows: lines dated outside their own report's dates, the repair's plan and its effect (only the moved lines change; every
month's figures of record compared; no double; every move recorded); a push's re-date afterwards moves nothing.
Part 2, made-up rows (a made-up supplier in 2027, two made-up reports): the mechanism of F-1789 -- a January line whose bill number
reappears on an April bill must stay in January; a re-date inside the line's own report still happens; the CONTROL: the old re-date jumps.
Last line: WALK passed/total."""
import os, sys, sqlite3
LIB, DB = sys.argv[1], sys.argv[2]
sys.path.insert(0, LIB)
os.environ.setdefault("ASSETS_DB", "/nonexistent/s991_assets.db")
R = []


def ok(name, cond, info=""):
    R.append(bool(cond))
    print("%s  %s %s" % ("PASS" if cond else "FAIL", name, info))


import purchase_app as PA                                      # noqa: E402
NEW = hasattr(PA, "s991_repair")
con = sqlite3.connect(DB, timeout=30)
q1 = lambda s, *a: con.execute(s, a).fetchone()[0]
PA._ensure(con)
con.commit()
if not NEW:                                                   # the FROM file: part 2 only -- its re-date must make the jump (G8 red)
    ok("G0", False, "the file has no S991 guard (the FROM file)")
fig = lambda: {k: (v.get("rows"), v.get("net_p")) for k, v in PA.s989_check(con).items() if k and not str(k).startswith("_")}
pos = lambda: {r[0]: (r[1], r[2]) for r in con.execute("SELECT id, supplier_norm, bill_date FROM purchase_line")}
# ---- part 1: the real rows (the new file only)
if NEW:
    f0, p0 = fig(), pos()
    out0 = PA._s991_outside(con)
    plan = PA.s991_repair(con, apply=False)
    ok("G1", len(plan) == len(out0), "lines outside their own report's dates: %d, each with ONE bill inside its report: %d" % (len(out0), len(plan)))
    moved = PA.s991_repair(con, apply=True)
    con.commit()
    f1, p1 = fig(), pos()
    for lid, osup, od, nsup, nd in moved:
        print("      line %d: %s %s -> %s %s" % (lid, osup, od, nsup, nd))
    ok("G2", len(PA._s991_outside(con)) == 0, "outside after the repair: %d" % len(PA._s991_outside(con)))
    months = {p[2][:7] for p in moved} | {p[4][:7] for p in moved}
    ok("G3", all(f0.get(m) == f1.get(m) for m in set(f0) | set(f1) if m not in months), "every month not named by a moved line exactly as before")
    for m in sorted(months):
        a, b = f0.get(m, (0, 0)), f1.get(m, (0, 0))
        print("      %s figures of record: %d lines Rs %.2f -> %d lines Rs %.2f" % (m, a[0] or 0, (a[1] or 0) / 100.0, b[0] or 0, (b[1] or 0) / 100.0))
    chg = sorted(i for i in p0 if p0[i] != p1[i])
    ok("G4", chg == sorted(p[0] for p in moved), "only the moved lines changed supplier or date (%d)" % len(chg))
    ok("G5", PA.s989_check(con)["_double"] == 0, "no bill with current rows from two exports")
    fx = q1("SELECT COUNT(*) FROM sqlite_master WHERE name='s991_fix'") and q1("SELECT COUNT(*) FROM s991_fix WHERE undone_at IS NULL")
    ok("G6", (fx or 0) >= len(moved), "every move recorded for the undo (%d)" % (fx or 0))
    PA._redate_lines(con)
    con.commit()
    p2 = pos()
    ok("G7", p2 == p1, "a push's re-date afterwards moves nothing (%d lines)" % len(p1))
# ---- part 2: made-up rows, 2027, a made-up supplier
if not NEW:
    p2 = pos()
S, A, B = "S991 WALK SUPPLIER", "S991WALKA", "S991WALKB"
con.execute("INSERT INTO purchase_export (md5, type, file, period_from, period_to, export_stamp, received_at, n_rows) VALUES (?,?,?,?,?,?,?,?)",
            (A, "ITEMWISE", "S991 walk A", "2027-01-01", "2027-01-31", "x", "x", 2))
con.execute("INSERT INTO purchase_export (md5, type, file, period_from, period_to, export_stamp, received_at, n_rows) VALUES (?,?,?,?,?,?,?,?)",
            (B, "BILLWISE", "S991 walk B", "2027-04-01", "2027-04-30", "x", "x", 1))
con.execute("INSERT INTO purchase_bill (supplier_norm, supplier, bill_no, bill_date, month, cash_p, credit_p, amount_p, bw_md5) VALUES (?,?,?,?,?,0,100,100,?)",
            (S, S, "S991X1", "2027-04-10", "2027-04", B))
con.execute("INSERT INTO purchase_bill (supplier_norm, supplier, bill_no, bill_date, month, cash_p, credit_p, amount_p, bw_md5) VALUES (?,?,?,?,?,0,100,100,?)",
            (S, S, "S991X2", "2027-01-12", "2027-01", A))
for bno, d in (("S991X1", "2027-01-15"), ("S991X2", "2027-01-14")):
    con.execute("INSERT INTO purchase_line (supplier_norm, bill_no, bill_date, month, item, qty, amount_p, net_amount_p, source_md5, line_type) "
                "VALUES (?,?,?,?,?,1,100,100,?,'ITEMWISE')", (S, bno, d, d[:7], "S991 WALK ITEM", A))
line = lambda bno: q1("SELECT bill_date FROM purchase_line WHERE supplier_norm=? AND bill_no=?", S, bno)
PA._redate_lines(con)
con.commit()
ok("G8", line("S991X1") == "2027-01-15", "a January line whose number reappears on an April bill stays in January (%s)" % line("S991X1"))
ok("G9", line("S991X2") == "2027-01-12", "a bill re-dated inside the line's own report still re-dates its line (%s)" % line("S991X2"))
p3 = pos()
ok("G10", all(p3[i] == p2[i] for i in p2), "the real rows untouched by the made-up push (%d)" % len(p2))
ok("G11", PA._date_for_line(con, S, "S991X1", None, "2027-01-01", "2027-01-31") is None,
   "a new January line of that number is never given the April date (%s)" % PA._date_for_line(con, S, "S991X1", None, "2027-01-01", "2027-01-31"))
if NEW:
    PA._redate_lines_before_s991(con)
    con.commit()
    ok("G12", line("S991X1") == "2027-04-10", "CONTROL inside the new file: the old re-date makes the jump (%s)" % line("S991X1"))
print("WALK %d/%d" % (sum(R), len(R)))

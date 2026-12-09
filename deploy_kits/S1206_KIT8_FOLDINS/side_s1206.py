# S1206 side by side: run once with the old files and once with the new, on copies of the live data; the two outputs are compared.
# argv: <code root> <finance db copy> <assets db copy>. Prints (1) every paper not linked whose number = a linked bill's Marg number while
# that bill's paper was read otherwise, with the same-bill verdict; (2) every dealer's row-7 words, Oct-Dec. Reads only.
import sys, os, sqlite3, importlib
root, fdb, adb = sys.argv[1:4]; sys.path.insert(0, root); os.chdir(root); os.environ["FINANCE_DB"] = fdb
pa = importlib.import_module("purchase_app"); pa._assets_db = adb
sr = importlib.import_module("scan_register")
con = sqlite3.connect(fdb, timeout=30); con.row_factory = sqlite3.Row
p = pa._s1189_ctx(con)
if p is None:
    print("SIDE no assets"); sys.exit(2)
linked = set(p["links"].values()); n = 0
for bid, fid in sorted(p["links"].items()):
    b, f = p["bills"].get(bid), p["scans"].get(fid)
    if b is None or f is None:
        continue
    nb = pa.s1189_number(b.get("bill_no"))
    if not nb or pa.s1189_number(f.get("bill_no")) == nb:
        continue
    for sid, s in sorted(p["scans"].items()):
        if sid in linked or pa.s1189_number(s.get("bill_no")) != nb:
            continue
        same, why = pa.s1189_same_bill(p["cx"], s, f, b)
        n += 1
        print("PAPER B-%04d of bill #%d (B-%04d) -> %s" % (sid, bid, fid, "ONE BILL" if same else "two bills"))
print("PAPERS %d" % n)
for m in ("2026-10", "2026-11", "2026-12"):
    for d in sr.s750_dealers(con, m):
        print("ROW7 %s %s %s | %s" % (m, d.get("key"), d.get("state"), sr._s750_words(d)))
print("SIDE END")

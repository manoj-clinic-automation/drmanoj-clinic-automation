#!/usr/bin/env python3
"""S1125_WA_ON_BOOK walk: python walk_s1125.py FIN_DIR FINANCE_DB_COPY [--control] -> each check, then 'S1125 walk n/m' (or, with --control,
'CONTROL: r/m went red as they must'). Works on a COPY made in a temp folder from the copy given; a made-up dealer's book lines and a
fixed clock (07-12-2026 10:00) are laid in that copy only. Never on a live path."""
import datetime as dt, os, shutil, sqlite3, sys, tempfile
fin, src = sys.argv[1], sys.argv[2]
CONTROL = "--control" in sys.argv[3:]
tmp = tempfile.mkdtemp(prefix="s1125w_")
db = os.path.join(tmp, "w.db"); shutil.copy(src, db)
sys.path.insert(0, fin)
import order_sheet as OS  # noqa: E402
import order_book as OB  # noqa: E402
NOW = dt.datetime(2026, 12, 7, 10, 0)
OS.now = lambda: NOW
OS.today = lambda: NOW.date()
con = sqlite3.connect(db); con.row_factory = sqlite3.Row
OB.ensure(con)
V = "WALK DEALER S1125"
con.execute("INSERT INTO order_book_run (at, version, took_s, n_lines, n_events, counts, scans) VALUES (?,?,?,?,?,?,?)",
            ("2026-12-07T09:50:00", "walk", 0, 0, 0, "{}", "{}"))
for lid, item, day, packs, came, st in ((990001, "WALKMED A", "2026-12-04", 5, 2, "still_to_come"), (990002, "WALKMED B", "2026-12-05", 3, 0, "on_the_way"),
                                        (990003, "WALKMED C", "2026-12-07", 4, 0, "on_the_way"), (990004, "WALKMED D", "2026-12-04", 2, 0, "came")):
    con.execute("INSERT INTO order_book_line (line_id, order_id, sn, vendor, item, item_key, day, at, packs, pack_size, came_packs, state, reason) "
                "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)", (lid, 99, V, V, item, item, day, day + "T12:00:00", packs, 10, came, st, "walk"))
res = []


def ok(name, cond, why=""):
    res.append(bool(cond)); print("%s %s %s" % ("PASS" if cond else "FAIL", name, str(why)[:300]))


def setp(v):
    con.execute("INSERT OR REPLACE INTO setting (key, value) VALUES ('book.pages', ?)", (v,)) if not con.execute(
        "SELECT 1 FROM setting WHERE key='book.pages'").fetchone() else con.execute("UPDATE setting SET value=? WHERE key='book.pages'", (v,))


L = [dict(item="WALKMED X", packs=3, pack_size=10), dict(item="WALKMED A", packs=1, pack_size=10)]
setp("")
off = OS.wa_body(con, L, V)
base = getattr(OS, "_wa_body_before_s1125", None)
ok("W01 book.pages empty: the text exactly as before", base is None or off == base(con, L, V), off.replace("\n", " | "))
setp("wa")
on = OS.wa_body(con, L, V)
lines = on.split("\n")
ok("W02 header, 'Order 07-12-2026:', numbered lines", len(lines) > 4 and lines[1] == "Order 07-12-2026:" and lines[3].startswith("1. WALKMED X")
   and lines[4].startswith("2. WALKMED A"), on.replace("\n", " | "))
ok("W03 the pending section from the book: WALKMED B (05-12-2026) only -- A is on this order, C placed today, D came",
   "Pichhle order (05-12-2026) ka baaki maal:" in on and "• WALKMED B" in on and "• WALKMED A" not in on and "WALKMED C" not in on
   and "WALKMED D" not in on, on.replace("\n", " | "))
on2 = OS.wa_body(con, [dict(item="WALKMED X", packs=3, pack_size=10)], V)
ok("W04 what has not come: A 5 ordered, 2 came -> 3 left (04-12-2026), never added to the order", "Pichhle order (04-12-2026) ka baaki maal:" in on2
   and "• WALKMED A — 3" in on2 and on2.index("04-12-2026) ka") < on2.index("05-12-2026) ka"), on2.replace("\n", " | "))
dl = OS.setting(con, "order.wa_delivery_line") or ""
ok("W05 the delivery line ends the text", (not dl) or on.endswith(dl), on[-80:])
con.execute("UPDATE order_book_run SET at='2026-12-07T03:00:00'")
st = OS.wa_body(con, L, V)
ok("W06 a book older than 6 hours: no pending section, the order itself as built", "Pichhle order" not in st and "1. WALKMED X" in st, st.replace("\n", " | "))
con.execute("UPDATE order_book_run SET at='2026-12-07T09:50:00'")
real = OB.lines
OB.lines = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("walk: book unreadable"))
ft = OS.wa_body(con, L, V)
OB.lines = real
ok("W07 the book unreadable: the order goes without the reminder", "1. WALKMED X" in ft and "Pichhle order" not in ft, ft.replace("\n", " | "))
dmy = getattr(OS, "_s1125_dmy", None)
ok("W08 a carried line's date carries its year", dmy is not None and dmy("2026-11-30T14:49:58") == "30-11-2026")
other = OS.wa_body(con, L, "SOME OTHER DEALER S1125")
ok("W09 another dealer's order carries none of this dealer's lines", "Pichhle order" not in other, other.replace("\n", " | "))
n = sum(res)
if CONTROL:
    print("CONTROL: %d/%d went red as they must" % (len(res) - n, len(res)))
else:
    print("S1125 walk %d/%d" % (n, len(res)))
con.close(); shutil.rmtree(tmp, ignore_errors=True)

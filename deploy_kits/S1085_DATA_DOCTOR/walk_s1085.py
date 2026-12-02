#!/usr/bin/env python3
"""walk_s1085.py -- S1085_DATA_DOCTOR on a COPY of the database and a MADE-UP spine (the stock of record's own names, with planted faults).
usage: python walk_s1085.py <code dir> <db copy>   -- the given copy is copied again inside; nothing of it is written."""
import os, shutil, sqlite3, sys, tempfile

code, src = sys.argv[1], sys.argv[2]
sys.path.insert(0, code)
os.chdir(code)
tmp = tempfile.mkdtemp(prefix="w1085_")
db = os.path.join(tmp, "f.db")
shutil.copy(src, db)
res = []


def chk(n, ok, msg):
    res.append(bool(ok))
    print("%s %s  %s" % (n, "PASS" if ok else "FAIL", msg))


def k20(s):
    import re
    return re.sub(r"\s+", " ", s.upper()).strip()[:20].strip()


def make_spine(path, names, extra_old=None, plant=True):
    s = sqlite3.connect(path)
    s.executescript("""CREATE TABLE sp_export (md5 TEXT PRIMARY KEY, name TEXT, family TEXT, stamp TEXT, date_from TEXT, date_to TEXT, as_on TEXT, ok INTEGER, failed TEXT, role TEXT, note TEXT);
CREATE TABLE sp_item (k20 TEXT, name TEXT, packing TEXT, unit_kind TEXT, first_seen TEXT, last_seen TEXT, PRIMARY KEY (name, packing));
CREATE TABLE sp_alias (alias TEXT PRIMARY KEY, k20 TEXT, kind TEXT, source TEXT);
CREATE TABLE sp_close (as_on TEXT, k20 TEXT, units REAL, source_md5 TEXT, PRIMARY KEY (as_on, k20));
CREATE TABLE sp_close_name (md5 TEXT, name TEXT, packing TEXT, k20 TEXT, units REAL, PRIMARY KEY (md5, name, packing));""")
    s.execute("INSERT INTO sp_export VALUES ('new','c','close','20261201-093526','','','2026-12-01',1,'','','')")
    s.execute("INSERT INTO sp_export VALUES ('old','c','close','20261010-093000','','','2026-10-10',1,'','','')")
    for n in names:
        s.execute("INSERT OR IGNORE INTO sp_close_name VALUES ('new',?,'1*1',?,1)", (n, k20(n)))
        s.execute("INSERT OR IGNORE INTO sp_close VALUES ('2026-12-01',?,1,'new')", (k20(n),))
        s.execute("INSERT OR IGNORE INTO sp_item VALUES (?,?,'1*1','',' ','2026-12-01')", (k20(n), n))
    for n, u in (extra_old or []):
        s.execute("INSERT OR IGNORE INTO sp_close_name VALUES ('old',?,'1*1',?,?)", (n, k20(n), u))
        s.execute("INSERT OR IGNORE INTO sp_close VALUES ('2026-10-09',?,?,'old')", (k20(n), u))
        s.execute("INSERT OR IGNORE INTO sp_item VALUES (?,?,'1*1','','','2026-10-09')", (k20(n), n))
    s.commit()
    s.close()


con0 = sqlite3.connect(db)
rec = [r[0] for r in con0.execute("SELECT item FROM stock_of_record WHERE state<>'consumable'")]
before = {t: con0.execute("SELECT COUNT(*) FROM \"%s\"" % t).fetchone()[0] for (t,) in
          con0.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'doctor_%' AND name NOT LIKE 'sqlite_%'")}
con0.close()
import data_doctor as DD   # noqa: E402

# A: planted faults
names = [n for n in rec if n not in ("ANKLE BINDER TYNOR XL",)] + ["MADE UP NEW ITEM 10", "MADE UP CLIPPED BELT L", "MADE UP CLIPPED BELT M"]
spA = os.path.join(tmp, "a.db")
make_spine(spA, names, extra_old=[("L S BELT CONT GRAY UNISON L", 7), ("GONE ITEM ZERO", 0)])
con = sqlite3.connect(db)
con.row_factory = sqlite3.Row
r = DD.run(con, spA)
F = [dict(x) for x in con.execute("SELECT code, sev, item, detail FROM doctor_finding WHERE run_id=?", (r["run_id"],))]
by = lambda c: [f for f in F if f["code"] == c]
chk("W01", r["cap_as_on"] == "2026-12-01", "the newest full closing picked by the record's own rule: %s" % r["cap_as_on"])
chk("W02", [f["item"] for f in by("GHOST_ROW")] == ["ANKLE BINDER TYNOR XL"], "GHOST_ROW: %s" % [f["item"] for f in by("GHOST_ROW")])
chk("W03", [f["item"] for f in by("UNROWED")] == ["MADE UP CLIPPED BELT L", "MADE UP CLIPPED BELT M", "MADE UP NEW ITEM 10"] or
    sorted(f["item"] for f in by("UNROWED")) == ["MADE UP CLIPPED BELT L", "MADE UP CLIPPED BELT M", "MADE UP NEW ITEM 10"],
    "UNROWED: %s" % sorted(f["item"] for f in by("UNROWED")))
d3 = sorted(f["item"] for f in by("DOUBLE_ROW"))
chk("W04", len(d3) == 3 and any("TYNOR XL" in x for x in d3) and any("IMMOBILISER" in x for x in d3), "DOUBLE_ROW (the copy's real three): %s" % d3)
chk("W05", [f["item"] for f in by("CLIPPED")] == ["MADE UP CLIPPED BELT L / MADE UP CLIPPED BELT M"], "CLIPPED: %s" % [f["item"] for f in by("CLIPPED")])
chk("W06", [f["item"] for f in by("LEDGER_GHOST")] == ["L S BELT CONT GRAY UNISON L"], "LEDGER_GHOST (a gone name with 0 stays quiet): %s" % [f["item"] for f in by("LEDGER_GHOST")])
fc = sorted(f["item"] for f in by("FALSE_CARRY"))
import order_flow as OF, order_sheet as OS   # noqa: E402 -- the walk's own reading of the flow, beside the doctor's
gr = OF.groups(con, OS.now(), with_bills=False)
con.row_factory = sqlite3.Row
st = {int(l["id"]): (g, str(l.get("state") or "")) for g in OF.GROUPS for rr in gr.get(g) or [] for l in rr.get("lines") or []}
want = sorted(c[1] for c in con.execute("SELECT id, item, from_line_id FROM order_carry WHERE done_at IS NULL AND dropped_at IS NULL")
              if st.get(int(c[2] or 0)) and st[int(c[2] or 0)][1] not in ("short", "part", "oos", "sub")
              and not (st[int(c[2] or 0)][1] in ("open", "awaiting") and st[int(c[2] or 0)][0] in ("late", "gap")))
chk("W07", fc == want, "FALSE_CARRY = the open carries the flow does not read as short (%d): %s" % (len(want), fc))
chk("W08", not by("CHECK_FAILED"), "no check failed: %s" % [f["detail"][:60] for f in by("CHECK_FAILED")])
after = {t: con.execute("SELECT COUNT(*) FROM \"%s\"" % t).fetchone()[0] for t in before}
chk("W09", after == before, "no business table touched (%d tables, row counts equal)" % len(before))
# B: a clean made-up spine -- the planted checks quiet
spB = os.path.join(tmp, "b.db")
make_spine(spB, rec)
r2 = DD.run(con, spB)
s2 = r2["summary"]
chk("W10", not s2.get("GHOST_ROW") and not s2.get("UNROWED") and not s2.get("CLIPPED") and not s2.get("LEDGER_GHOST"),
    "a clean closing: no ghost / unrowed / clipped / ledger ghost (%s)" % s2)
# C: no spine at all -- a finding, never a crash
r3 = DD.run(con, os.path.join(tmp, "none.db"))
chk("W11", r3["summary"].get("CHECK_FAILED") == 1 and "FALSE_CARRY" in r3["summary"], "no spine: one CHECK_FAILED, the order check still runs (%s)" % r3["summary"])
txt = DD.show(con)
chk("W12", txt.startswith("DATA DOCTOR run") and "S1085" not in txt[:0] and not any(ch.isdigit() and len(w) >= 10 and w.isdigit() for w in txt.split() for ch in w[:1]),
    "the report reads (%d lines), no long numbers" % len(txt.splitlines()))
con.close()
shutil.rmtree(tmp, ignore_errors=True)
n = sum(res)
print("S1085 walk %d/%d" % (n, len(res)))
sys.exit(0 if n == len(res) else 1)

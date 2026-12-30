#!/usr/bin/env python3
"""walk_s1755.py -- S1755_EOD_ON_HIS_HOME. usage: walk_s1755.py --fin <folder of finance *.py with darpan_home.py> --db <a COPY of finance.db>
Darpan's own home carries the evening sheet: the reader on a copy of the database (three made-up states of today), the page's one line.
The control: the same walk on the live darpan_home.py goes red. Prints RESULT n/n."""
import datetime as dt, os, sqlite3, sys, types
A = dict(zip(sys.argv[1::2], sys.argv[2::2])); FIN, DB = A["--fin"], A["--db"]
sys.path.insert(0, FIN); sys.dont_write_bytecode = True
ok = n = 0
def T(name, v):
    global ok, n
    n += 1; ok += bool(v); print(("ok    " if v else "FAIL  ") + name)
con = sqlite3.connect(DB); con.row_factory = sqlite3.Row
sys.modules["bhawna_home"] = types.SimpleNamespace(_db=lambda: con)
sys.modules["staff_home"] = types.SimpleNamespace(own_punch=lambda l, t: dict(ok=True, att=dict(ok=False)))
import darpan_home as H
import darpan_eod as E
E.ensure_schema(con); E.is_off = lambda: False
day = dt.date(2027, 6, 15); iso = day.isoformat()
f = getattr(H, "eod", None)
def r():
    try: return f(con, day)
    except Exception as e: return dict(err=repr(e))
a = r() if f else {}
T("W1 nothing yet: not come, not saved", a.get("came") is False and a.get("saved") == "" and a.get("off") is False)
cols = [c[1] for c in con.execute("PRAGMA table_info(marg_push_staging)")]
def ins(t, d):
    info = con.execute("PRAGMA table_info(%s)" % t).fetchall()
    v = {}
    for c in info:
        if c["pk"]: continue
        if c["name"] in d: v[c["name"]] = d[c["name"]]
        elif c["notnull"] and c["dflt_value"] is None: v[c["name"]] = 0 if "INT" in (c["type"] or "").upper() else "x"
    con.execute("PRAGMA foreign_keys=OFF")
    con.execute("PRAGMA ignore_check_constraints=ON")
    con.execute("INSERT INTO %s (%s) VALUES (%s)" % (t, ",".join(v), ",".join("?" * len(v))), list(v.values()))
ins("marg_push_staging", dict(unit="medical", filename_hint="SALE_BILLWISE_DETAIL__%s__20270615-200500__x" % iso, status="applied", received_at=iso + "T20:06:00", file_md5="walk"))
a = r() if f else {}
T("W2 Marg's evening report in: came", a.get("came") is True and a.get("saved") == "")
ins("darpan_eod_sheet", dict(unit="medical", business_date=iso, seq=1, final=1, void_at="", printed_at=iso + "T20:15:09"))
a = r() if f else {}
T("W3 the sheet saved: its time", a.get("saved") == "20:15")
E.is_off = lambda: True
a = r() if f else {}
T("W4 the sheet switched off: no line", a.get("off") is True)
E.is_off = lambda: False
con.rollback()
T("W5 read by the page's own api, and no other part lost", [k for k, _f in H.PARTS] == ["cash", "ginti", "claims", "asks", "wapsi", "ghar", "order", "eod", "ortho", "bechiye"])
p = H.page("darpan")
T("W6 one door on the page, before Order", p.count("href:'/finance/darpan/eod'") == 1 and p.index("/finance/darpan/eod") < p.index("k:'od',b:1,t:'Order'"))
T("W7 a new version: an open page loads itself again", "S1755" in p and "/* S1476(" not in p)
T("W8 the day's other lines as they were", all(p.count(x) == 1 for x in ("t:'Kal ka cash'", "k:'od',b:1,t:'Order'", "k:'ot',b:1,t:'Orthotic kam hai',s:")))
before = con.total_changes
out = H.api("darpan", dt.date.today())
T("W9 the whole answer reads: the sheet's line among them, not failed", "eod" in out and "eod" not in out["fail"])
print("RESULT %d/%d" % (ok, n)); sys.exit(0 if ok == n else 1)

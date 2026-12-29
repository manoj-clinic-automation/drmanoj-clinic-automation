#!/usr/bin/env python3
# S1705 -- the equality walk, one side: env FIN=<a finance tree> DB=<a copy of finance.db> OUT=<file.json>
# Runs order_today's readers and doors (Darpan's and the owner's) on fresh copies of the copy, the clock frozen, and writes every answer.
# The installer runs it on the live files and on the kit's, and needs the two answers EQUAL: Darpan's tab, reception, the pushes unchanged.
import datetime as _dt
import json
import os
import shutil
import sqlite3
import sys
import tempfile
import types

FIN, DB, OUT = os.environ["FIN"], os.environ["DB"], os.environ["OUT"]
sys.path.insert(0, FIN)
src = sqlite3.connect("file:%s?mode=ro" % DB, uri=True)
DAY = os.environ.get("DAY") or (src.execute("SELECT MAX(day) FROM order_proposal WHERE kind IN ('fixed','interim') AND status IN ('open','held')")
                                .fetchone()[0] or _dt.date.today().isoformat())
os.environ["ORDER_TODAY"] = DAY
FIXED = _dt.datetime.fromisoformat(DAY + "T11:40:00")


class FDT(_dt.datetime):
    @classmethod
    def now(cls, tz=None):
        return cls.fromisoformat(FIXED.isoformat())


shim = types.ModuleType("dtshim")
shim.datetime, shim.date, shim.timedelta, shim.timezone = FDT, _dt.date, _dt.timedelta, _dt.timezone
for m in ("order_today", "order_road", "order_rules", "order_d1053", "order_sheetcheck", "order_sheet", "med_names", "darpan_kal"):
    try:
        mod = __import__(m)
        if hasattr(mod, "dt"):
            mod.dt = shim
    except Exception as e:                                       # noqa: BLE001
        print("import %s: %r" % (m, e), file=sys.stderr)
import order_today as OT  # noqa: E402
import order_rules as OR  # noqa: E402
import order_road as R  # noqa: E402

PUSHES = []
OR._push = lambda u, pl: (PUSHES.append([u, pl.get("title"), pl.get("body"), pl.get("url"), pl.get("tag")]) or (1, 0))
tmp = tempfile.mkdtemp(prefix="s1705eq_")
res = dict(day=DAY)


def fresh():
    p = os.path.join(tmp, "c%d.db" % len(os.listdir(tmp)))
    d = sqlite3.connect(p)
    src.backup(d)
    d.execute("UPDATE setting SET value='1' WHERE key='sysorder.on'")
    d.execute("UPDATE setting SET value='1' WHERE key='sysorder.push'")
    d.commit()
    d.row_factory = sqlite3.Row
    return d


def rec(k, f):
    try:
        res[k] = json.loads(json.dumps(f(), default=str))
    except Exception as e:                                       # noqa: BLE001
        res[k] = "EXC %s: %s" % (type(e).__name__, e)


def reads(con, tag):
    rec(tag + "payload_darpan", lambda: OT.payload(con, "darpan", ""))
    rec(tag + "payload_darpan_d", lambda: OT.payload(con, "darpan", "darpan"))
    rec(tag + "payload_owner", lambda: OT.payload(con, "owner", "manoj"))
    rec(tag + "payload_light", lambda: OT.payload(con, "owner", "", light=True))
    rec(tag + "count", lambda: OT.count(con))
    rec(tag + "needs", lambda: OT.needs_you_lines(con))
    rec(tag + "sheet_d", lambda: OT.sheet_html(con, "darpan", ""))
    rec(tag + "sheet_o", lambda: OT.sheet_html(con, "owner", "manoj"))
    rec(tag + "final", lambda: OT._final(con, DAY))
    rec(tag + "road_d", lambda: R.tab_state(con, "darpan", ""))
    rec(tag + "road_o", lambda: R.tab_state(con, "owner", "manoj"))
    rec(tag + "mode", lambda: R.mode(con))


def first(con, viewer):
    for b in OT.payload(con, viewer, "").get("suppliers") or []:
        for l in b.get("lines") or []:
            if not l.get("ro"):
                return b, l
    return None, None


def act(con, tag, viewer, who, body):
    rec(tag, lambda: list(OT.act(con, viewer, who, body)))
    rec(tag + "_after", lambda: OT.payload(con, "darpan", ""))


try:
    con = fresh()
    reads(con, "")
    con.close()
    con = fresh()
    b, l = first(con, "owner")
    if b:
        k = dict(supplier_norm=b["supplier_norm"], item=l["item"], kind=l["kind"])
        act(con, "o_up", "owner", "manoj", dict(k, do="qty", dir=1))
        act(con, "o_dn", "owner", "manoj", dict(k, do="qty", dir=-1))
        act(con, "o_set", "owner", "manoj", dict(k, do="qty", qty=7))
        act(con, "o_rm", "owner", "manoj", dict(k, do="remove"))
        act(con, "o_drop", "owner", "manoj", dict(do="drop", supplier_norm=b["supplier_norm"]))
        act(con, "o_bad", "owner", "manoj", dict(do="nonsense"))
        act(con, "o_final", "owner", "manoj", dict(do="final"))
        reads(con, "fin_")
        act(con, "o_undo", "owner", "manoj", dict(do="undo"))
        reads(con, "undo_")
    rec("tick", lambda: OT.tick(con, FIXED))
    rec("tick2", lambda: OT.tick(con, FIXED.replace(hour=14)))
    con.close()
    con = fresh()
    b, l = first(con, "darpan")
    if b:
        k = dict(supplier_norm=b["supplier_norm"], item=l["item"], kind=l["kind"])
        act(con, "d_up", "darpan", "darpan", dict(k, do="qty", dir=1))
        act(con, "d_other", "darpan", "reception", dict(k, do="qty", dir=1))
        one = next((x for x in OT.payload(con, "darpan", "")["suppliers"] if x["n"] == 1 and not x.get("held")), None)
        if one:
            l1 = next(x for x in one["lines"] if not x.get("ro"))
            act(con, "d_last", "darpan", "darpan", dict(do="remove", supplier_norm=one["supplier_norm"], item=l1["item"], kind=l1["kind"]))
        act(con, "d_final", "darpan", "darpan", dict(do="final"))
        reads(con, "dfin_")
    rec("tick_d", lambda: OT.tick(con, FIXED.replace(hour=13, minute=30)))
    con.close()
    con = fresh()
    con.execute("INSERT OR IGNORE INTO order_s1033_closed (day, by, at, why) VALUES (?,?,?,?)", (DAY, "manoj", DAY + "T11:00:00", "walk"))
    con.commit()
    reads(con, "closed_")
    con.close()
finally:
    shutil.rmtree(tmp, ignore_errors=True)
res["pushes"] = PUSHES
json.dump(res, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, sort_keys=True, default=str)
print("EQ-SIDE day %s keys %d lines-on-list %s" % (DAY, len(res), "yes" if "o_up" in res else "no"))

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""claude_free_pass.py -- S1439_FREE_GOODS_READ (Sanjeevni S718, 17-Dec-2026): the second look at the free goods, once, over medicine bills
already read.

    python3 claude_free_pass.py --ids 439,430          these papers (even when looked at before)
    python3 claude_free_pass.py --since 2026-11-01     every pharmacy bill scanned since, whose free goods or quantity were not read

Only items[].free / .qty (a blank filled; a disagreement marked) and "free_look" of claude_reading.data change; the bills row, bill_items and
every other paper are untouched. Written only if the reading is still the one looked at. Leaves 100 of the day's calls for new scans; stops
at the limit and carries on at the next run. One copy at a time. Prints scan numbers and figures only: no name, no key."""
import argparse, datetime as _dt, fcntl, json, os, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import claude_reader as CR                                           # noqa: E402

RESERVE = 100


def rows(con, ids, since):
    q = ("SELECT b.id, b.source_stored, c.data, c.at FROM bills b JOIN claude_reading c ON c.bill_id=b.id WHERE c.ok=1 AND b.lane='pharmacy' "
         "AND b.kind='Pharmacy' AND COALESCE(b.status,'')<>'rejected' AND COALESCE(b.doc_kind,'') NOT IN ('challan','summary') "
         "AND COALESCE(b.source_stored,'')<>'' ")
    if ids:
        return con.execute(q + "AND b.id IN (%s) ORDER BY b.id" % ",".join("?" * len(ids)), ids).fetchall()
    return con.execute(q + "AND substr(COALESCE(b.submitted_at,b.created_at),1,10)>=? ORDER BY b.id DESC", (since,)).fetchall()


def words(data):
    return ", ".join("%s+%s%s" % ("?" if i.get("qty") is None else "%g" % i["qty"], "?" if i.get("free") is None else "%g" % i["free"],
                                  " (unclear)" if ("free_doubt" in i or "qty_doubt" in i) else "") for i in data.get("items") or [])


def run(db, uploads, ids=(), since="2026-11-01", gap=1.0, say=print):
    con = CR._db(db)
    CR.ensure(con)
    n = dict(looked=0, changed=0, failed=0)
    why = "finished"
    for r in rows(con, list(ids), since):
        try:
            data = json.loads(r["data"] or "{}")
        except ValueError:
            continue
        if ids:
            data.pop("free_look", None)
        if not (CR.needs_look(data) or (ids and data.get("items"))):
            continue
        if CR.state(con) != "on" or CR.calls_today(con) >= CR.cap(con) - RESERVE:
            why = "paused: the reader is off or the day's limit is near -- run again tomorrow"
            break
        path = os.path.join(uploads, r["source_stored"])
        look = CR.free_look(path, db, reserve=RESERVE) if os.path.exists(path) else None
        n["looked"] += 1
        if not look:
            n["failed"] += 1
            continue
        before = words(data)
        CR.merge_look(data, look)
        cur = con.execute("UPDATE claude_reading SET data=?, at=? WHERE bill_id=? AND ok=1 AND data=?",
                          (json.dumps(data, ensure_ascii=False), _dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), r["id"], r["data"]))
        con.commit()
        if cur.rowcount and before != words(data):
            n["changed"] += 1
        say("scan %d: %s -> %s" % (r["id"], before, words(data)))
        time.sleep(gap)
    con.close()
    say("FREE PASS %s: %d looked at, %d changed, %d could not be read" % (why, n["looked"], n["changed"], n["failed"]))
    return n


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=os.environ.get("ASSETS_DB") or os.path.join(HERE, "assets.db"))
    ap.add_argument("--uploads", default=os.environ.get("ASSETS_UPLOADS") or os.path.join(HERE, "uploads"))
    ap.add_argument("--ids", default="")
    ap.add_argument("--since", default="2026-11-01")
    ap.add_argument("--gap", type=float, default=1.0)
    a = ap.parse_args(argv)
    lock = open(os.path.join(os.path.dirname(os.path.abspath(a.db)), ".claude_free_pass.lock"), "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        print("another pass is running -- nothing to do")
        return 0
    run(a.db, a.uploads, [int(x) for x in a.ids.split(",") if x.strip().isdigit()], a.since, a.gap)
    return 0


if __name__ == "__main__":
    sys.exit(main())

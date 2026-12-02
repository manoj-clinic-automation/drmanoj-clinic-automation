#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# s1075_answers.py · kit S1075_ARRIVAL_CLOSE · Sanjeevni S600 · 02-Dec-2026
#  THE DATA STEP -- his 'OK' 11:53 on mock-up v1 (https://claude.ai/artifact/GqndxYdC4JjrxhG2cwRFAK, board 2): the seven arrival lines on his
#  console answered through the Hub panel's OWN doors (hub_panels.act -- the same code his taps run), each recorded in s1075_close with the
#  line's fields as they were, so --undo puts every one back. A line no longer in the state the mock-up showed (answered meanwhile, billed,
#  gone) is SKIPPED and named. No patient data. Usage:
#    s1075_answers.py --db PATH --finance DIR [--apply | --undo]      (no flag: a dry run on the given database, nothing committed)
import argparse
import json
import sqlite3
import sys

WHO = "S1075 data step (his OK 02-Dec 11:53)"
#      line  item as ordered                    door          the Marg line picked (item, bill)
ANSWERS = [
    (67, "FLACORT 6", "sub_line", "FLEMCORT 6", "A000211"),
    (48, "ANKLE BINDER BAMBOO L", "sub_line", "ANKLE BINDER M BAMBOO", "YS0706202627"),
    (50, "L S BELT CONT GRAY UNISON XXX", "sub_line", "L S BELT XXL CONT GRAY UNI", "YS0706202627"),
    (49, "KNEE IMMOBILISER UNISON M", "marg_line", "KNEE IMMOBILISER M UNISON", "YS0706202627"),
    (5, "FINGER COT M", "never_came", None, None),
    (12, "SOFT COLLAR NEOLIFE L", "never_came", None, None),
    (310, "ANKLE BINDER L TYNOR", "amir_ask", None, None),
]


def pick_line(con, H, lid, item, bill):
    o = con.execute("SELECT o.supplier_norm, o.vendor FROM purchase_order_line l JOIN purchase_order o ON o.id=l.order_id WHERE l.id=?", (lid,)).fetchone()
    sn = o[0] or H._norm(o[1])
    rows = con.execute("SELECT l.id, l.item FROM purchase_line l WHERE l.supplier_norm=? AND l.bill_no=? AND UPPER(COALESCE(l.direction,'PURCHASE'))='PURCHASE' AND "
                       + H._pa().EFF_LINE + " ORDER BY l.id", (sn, bill)).fetchall()
    hit = [r[0] for r in rows if H._norm(r[1]) == H._norm(item)]
    return hit[0] if hit else None


def answer(con, H, apply):
    out, red = [], 0
    for lid, item, do, marg_item, bill in ANSWERS:
        l = con.execute("SELECT item, billed_bill_no, supplied, COALESCE(missing,0) FROM purchase_order_line WHERE id=?", (lid,)).fetchone()
        if not l or H._norm(l[0]) != H._norm(item):
            out.append("SKIP %d %s: the line is not there as it was" % (lid, item)); continue
        if (l[1] or "") or l[2] is not None or l[3]:
            out.append("SKIP %d %s: already answered (bill %s, supplied %s)" % (lid, item, l[1] or "-", l[2])); continue
        if H.s1075_open_close(con, lid):
            out.append("SKIP %d %s: already closed by S1075" % (lid, item)); continue
        b = dict(lid=lid, do=do)
        if marg_item:
            pl = pick_line(con, H, lid, marg_item, bill)
            if not pl:
                out.append("RED %d %s: no Marg line %s on bill %s" % (lid, item, marg_item, bill)); red += 1; continue
            b["pl"] = pl
        before = H.s1075_before(con, lid)
        mn0 = {r[0] for r in con.execute("SELECT id FROM med_name")}
        aj0 = {r[0] for r in con.execute("SELECT key FROM amir_job")}
        r, st = H.act(con, WHO, b)
        if st != 200 or not r.get("ok"):
            out.append("RED %d %s: %s answered %s %s" % (lid, item, do, st, r.get("message") or r.get("error"))); red += 1; continue
        if do != "sub_line":
            mn = sorted({x[0] for x in con.execute("SELECT id FROM med_name")} - mn0)
            aj = sorted({x[0] for x in con.execute("SELECT key FROM amir_job")} - aj0)
            H.s1075_record(con, WHO, lid, "data:" + do, before, marg_line_id=b.get("pl"), marg_item=marg_item, bill_no=bill,
                           extra=dict(med_name_new=mn, amir_job_new=aj))
            con.commit()
        out.append("DONE %d %s: %s -- %s" % (lid, item, do, r.get("said") or "ok"))
    return out, red


def undo(con, H):
    H.s1075_ensure(con)
    out = []
    for (lid,) in con.execute("SELECT DISTINCT line_id FROM s1075_close WHERE by=? AND undone_at IS NULL ORDER BY line_id", (WHO,)).fetchall():
        r, st = H.s1075_undo(con, WHO, dict(lid=lid))
        out.append("UNDONE %d: %s" % (lid, r.get("said") or r.get("message")))
    return out


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", required=True)
    ap.add_argument("--finance", required=True)
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--undo", action="store_true")
    a = ap.parse_args(argv)
    sys.path.insert(0, a.finance)
    import hub_panels as H                                        # noqa: PLC0415
    if not hasattr(H, "s1075_sub_line"):
        print("RED: hub_panels has no S1075 door"); return 2
    con = sqlite3.connect(a.db, timeout=30)
    con.row_factory = sqlite3.Row
    H.s1075_ensure(con); con.commit()
    if a.undo:
        out = undo(con, H)
        print("\n".join(out)); print("S1075 undo: %d line(s) put back" % len(out)); return 0
    if not a.apply:                                               # the dry run: on a throw-away copy of the given database
        import os, tempfile                                       # noqa: PLC0415,E401
        fd, tmp = tempfile.mkstemp(suffix=".s1075dry.db"); os.close(fd)
        try:
            d = sqlite3.connect(tmp); con.backup(d); d.close(); con.close()
            con = sqlite3.connect(tmp, timeout=30); con.row_factory = sqlite3.Row
            out, red = answer(con, H, False)
            con.close()
        finally:
            os.remove(tmp)
        print("\n".join(out)); print("S1075 answers (dry): %d done, %d skipped, %d red -- nothing kept" % (
            sum(o.startswith("DONE") for o in out), sum(o.startswith("SKIP") for o in out), red)); return 1 if red else 0
    out, red = answer(con, H, True)
    con.commit()
    print("\n".join(out)); print("S1075 answers: %d done, %d skipped, %d red" % (sum(o.startswith("DONE") for o in out), sum(o.startswith("SKIP") for o in out), red))
    return 1 if red else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

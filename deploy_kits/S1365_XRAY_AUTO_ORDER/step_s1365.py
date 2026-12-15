#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""step_s1365.py <finance.db> check|apply|undo -- kit S1365's data step (one transaction):
  Sanjeevni's reception-phone door takes this kit's messages: setting supplier_msg.local_kinds gains 'xray_film' and
  supplier_msg.local_callers gains 'xray_order' (each list kept as it is, the word added once). undo takes exactly those words out.
  The tables xo_order / xo_alloc / xo_note are made by xray_order.py --ensure (the installer), never dropped.
Prints one line: STATE kinds=<y|n> callers=<y|n> | APPLIED ... | ALREADY ... | UNDONE ... | NO_ROW <key>."""
import sqlite3
import sys

ADD = (("supplier_msg.local_kinds", "xray_film"), ("supplier_msg.local_callers", "xray_order"))


def words(v):
    return [x.strip() for x in str(v or "").split(",") if x.strip()]


def main():
    p, op = sys.argv[1], sys.argv[2]
    con = sqlite3.connect(p, timeout=30)
    con.isolation_level = None
    try:
        cur = {}
        for k, _w in ADD:
            r = con.execute("SELECT value FROM setting WHERE key=?", (k,)).fetchone()
            if r is None:
                print("NO_ROW %s" % k)
                return 1
            cur[k] = words(r[0])
        have = ["y" if w in cur[k] else "n" for k, w in ADD]
        if op == "check":
            print("STATE kinds=%s callers=%s" % tuple(have))
            return 0
        con.execute("BEGIN IMMEDIATE")
        if op == "apply":
            if have == ["y", "y"]:
                con.execute("ROLLBACK")
                print("ALREADY kinds=y callers=y")
                return 0
            for k, w in ADD:
                if w not in cur[k]:
                    con.execute("UPDATE setting SET value=? WHERE key=?", (",".join(cur[k] + [w]), k))
            con.execute("COMMIT")
            print("APPLIED kinds=y callers=y")
        elif op == "undo":
            for k, w in ADD:
                con.execute("UPDATE setting SET value=? WHERE key=?", (",".join(x for x in cur[k] if x != w), k))
            con.execute("COMMIT")
            print("UNDONE kinds=n callers=n")
        else:
            con.execute("ROLLBACK")
            print("usage: check|apply|undo")
            return 2
        return 0
    finally:
        con.close()


if __name__ == "__main__":
    sys.exit(main())

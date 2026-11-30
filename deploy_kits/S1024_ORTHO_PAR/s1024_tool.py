#!/usr/bin/env python3
# s1024_tool.py -- kit S1024_ORTHO_PAR's data step, run by the installer / undo from inside <finance dir> (counts and item names only).
#   row   <db>              YUVIKA's row in order_supplier_rule (weekly MON fixed, lead 2) + the ortho.* settings; audited; prints one line
#   unrow <db>              undo: the row (only S1024's own) and the ortho.* settings out; audited
#   shape <db> <monday>     on a COPY: the Monday's brace block -- lines, pieces, optional; the first names
import datetime as dt
import os
import sqlite3
import sys

sys.path.insert(0, os.getcwd())                               # the LIVE finance folder (the caller cds there), never the kit's copies
import order_rules as o                                       # noqa: E402
import ortho_par as op                                        # noqa: E402


def _con(p):
    c = sqlite3.connect(p, timeout=30)
    c.row_factory = sqlite3.Row
    return c


def main(a):
    cmd, db = a[0], a[1]
    c = _con(db)
    if cmd == "row":
        o.ensure(c)
        op.ensure(c)
        import porders                                        # noqa: PLC0415
        vn = o._ortho_norm(c)
        got = op.install_row(c, vn, porders.vendor_of(c), "S1024")
        c.commit()
        r = o.rule_for(c, vn)
        print("S1024 row %s: %s · %s %s lead %s mode %s · par_on %s" % (got, vn, r.get("cadence"), r.get("order_days"), r.get("lead_days"),
                                                                   r.get("rhythm_mode") or "-", op.setting(c, "ortho.par_on")))
    elif cmd == "unrow":
        vn = o._ortho_norm(c)
        got = op.remove_row(c, vn, "S1024-undo")
        n = c.execute("DELETE FROM setting WHERE key IN (%s)" % ",".join("?" * len(op.SETTINGS)), list(op.SETTINGS)).rowcount
        c.commit()
        print("S1024 unrow %s; settings out %d" % (got, n))
    elif cmd == "shape":
        D = dt.date.fromisoformat(a[2])
        os.environ["ORDER_TODAY"] = D.isoformat()
        o._today = lambda: D
        got = op.block(c, D)
        v = got[1] if got else None
        ln, opt = (v or {}).get("lines") or [], (v or {}).get("optional") or []
        print("S1024 shape %s: lines %d pieces %d Rs %d optional %d | %s" % (
            D.strftime("%d-%b"), len(ln), sum(int(l["qty"]) for l in ln), sum(int(l["value_p"]) for l in ln) // 100, len(opt),
            ", ".join(l["item"] for l in ln[:6]) or "none"))
    else:
        raise SystemExit("usage: s1024_tool.py row|unrow|shape <db> [monday]")
    c.close()


if __name__ == "__main__":
    main(sys.argv[1:])

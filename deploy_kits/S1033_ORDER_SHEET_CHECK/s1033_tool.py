#!/usr/bin/env python3
# s1033_tool.py · kit S1033_ORDER_SHEET_CHECK -- run from /root/finance:
#   shape <db copy> : the live shape on a COPY -- what Darpan's tab and the owner's section answer today (counts only, no names)
#   check           : the modules load (KIT, VERSION)
import os
import sqlite3
import sys


def main(a):
    sys.path.insert(0, os.getcwd())
    if len(a) >= 2 and a[1] == "check":
        import order_sheetcheck as SC
        print("S1033 check %s %s" % (SC.KIT, SC.VERSION))
        return 0
    if len(a) >= 3 and a[1] == "shape":
        os.environ["FINANCE_DB"] = a[2]
        os.environ["ORDER_PUSH_NONE"] = "1"
        import order_sheet                                       # noqa: F401
        import porders_s454                                      # noqa: F401 -- S778's cards wrapper, as the server has it
        import order_sheetcheck as SC
        import darpan_kal as DK
        con = sqlite3.connect(a[2])
        con.row_factory = sqlite3.Row
        p = DK._s485_payload(con, ("staff", "darpan"))
        x = p.get("xs") or {}
        ov = SC.owner_view(con)
        print("S1033 shape: on %s · tab %s · check %d · not due %d · extras %d · extra orders %d · his rows %d · match days %d · held %d · closed %s"
              % (SC.on(con), x.get("mode"), len(x.get("cover") or []), len(x.get("due") or []), len(x.get("extras") or []), len(x.get("extra") or []),
                 len(ov.get("rows") or []), len(ov.get("match") or []), len(ov.get("held") or []), bool(ov.get("closed"))))
        return 0
    print("usage: s1033_tool.py check | shape <db copy>")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))

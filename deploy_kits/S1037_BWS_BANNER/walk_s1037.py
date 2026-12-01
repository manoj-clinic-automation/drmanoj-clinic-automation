#!/usr/bin/env python3
# walk_s1037.py · kit S1037_BWS_BANNER (01-Dec-2026, Sanjeevni session 585) -- THE WALK on a COPY of the database:
#   python3 walk_s1037.py <finance dir under test> <db copy>
# The Purchase orders page through purchase_statement's own banner wrapper, with a login check that leaves a write open (as
# porders.ensure_schema does), on the 1st of a month whose bill-wise list was never made: the banner must show for the reception logins
# and the list must be made. The control (the FROM purchase_statement.py) must go red.
import datetime as dt
import os
import shutil
import sqlite3
import sys
import tempfile
import types

RES = []


def ck(n, ok, i=""):
    RES.append(bool(ok))
    print("%s %s %s" % ("PASS" if ok else "FAIL", n, str(i)[:160]))


def main(fin, dbsrc):
    sys.path[:] = [x for x in sys.path if os.path.abspath(x or ".") != os.path.dirname(os.path.abspath(__file__))]
    tmp = tempfile.mkdtemp(prefix="w1037_")
    dbp = os.path.join(tmp, "a.db")
    shutil.copyfile(dbsrc, dbp)
    c = sqlite3.connect(dbp)
    for t in ("bws_version", "bws_line", "bws_month", "bws_mark"):
        try:
            c.execute("DELETE FROM %s" % t)
        except sqlite3.Error:
            pass
    c.commit()
    c.close()
    sys.path.insert(0, fin)
    if "purchase_app" not in sys.modules:
        try:
            import purchase_app                                    # noqa: F401
        except Exception:                                          # noqa: BLE001 -- its one constant, as the module reads it
            pa = types.ModuleType("purchase_app")
            pa.EFF_BILL = ("EXISTS (SELECT 1 FROM purchase_export e WHERE e.superseded_by IS NULL AND (e.md5=b.bw_md5 OR e.md5=b.sw_md5))")
            sys.modules["purchase_app"] = pa
    import purchase_statement as ps
    from flask import Flask
    # the 1st of the month after the newest bill month on the copy
    c = sqlite3.connect(dbp)
    r = c.execute("SELECT MAX(substr(bill_date,1,7)) FROM purchase_bill").fetchone()
    c.close()
    y, m = map(int, str(r[0] or "2026-11").split("-"))
    first = dt.date(y + (m == 12), (m % 12) + 1, 1)
    ps.today = lambda: first
    app = Flask("w1037")

    def page():
        return "<html><body><h1>Purchase orders</h1></body></html>"
    app.add_url_rule("/finance/porders", "porders.page", page)
    who = {"login": "shivani"}

    def auth():
        con = sqlite3.connect(dbp, timeout=30)
        con.row_factory = sqlite3.Row
        con.execute("CREATE TABLE IF NOT EXISTS setting (key TEXT PRIMARY KEY, value TEXT, note TEXT)")
        con.execute("INSERT OR IGNORE INTO setting (key, value, note) VALUES ('porders.senders','x','y')")   # porders.ensure_schema's write
        return dict(login=who["login"], user=who["login"]), con, "staff", None
    ps.init(app, auth)
    cl = app.test_client()
    for lg in ("shivani", "reception"):
        who["login"] = lg
        h = cl.get("/finance/porders").get_data(as_text=True)
        ck("B01 the 1st, no list made yet: %s sees the bill-wise banner on Purchase orders" % lg, h.find("<h1>") > h.find("<body>") + 6 and len(h) > 80, len(h))
    c = sqlite3.connect(dbp)
    n = c.execute("SELECT COUNT(*) FROM bws_version").fetchone()[0]
    c.close()
    ck("B02 the month's list was made (version 1)", n >= 1, n)
    who["login"] = "amir"
    h = cl.get("/finance/porders").get_data(as_text=True)
    ck("B03 a login outside the check sees no banner", h == "<html><body><h1>Purchase orders</h1></body></html>")
    shutil.rmtree(tmp, ignore_errors=True)
    print("WALK %d/%d" % (sum(RES), len(RES)))


if __name__ == "__main__":
    main(os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]))

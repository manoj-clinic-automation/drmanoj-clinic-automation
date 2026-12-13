#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1273.py -- the made-up walk of kit S1273_REVENUE_TILE_LINE. A made-up database in memory, no network, no real data.
    python3 walk_s1273.py <root holding finance/owner_console.py (+ escalate.py) and portal/portal.py>
Prints PASS/FAIL per check and 'RESULT S1273 <passed>/<total>'. The live files (before S1273) must go red."""
import datetime as dt
import importlib
import os
import re
import sqlite3
import sys

ROOT = os.path.abspath(sys.argv[1])
sys.path.insert(0, os.path.join(ROOT, "finance"))
RES = []


def check(name, fn):
    try:
        ok = bool(fn())
    except Exception as e:                                               # noqa: BLE001
        ok = False
        name += " (%s: %s)" % (type(e).__name__, str(e)[:140])
    RES.append(ok)
    print("%s  %s" % ("PASS" if ok else "FAIL", name))


oc = importlib.import_module("owner_console")


def db(**k):
    c = sqlite3.connect(":memory:", check_same_thread=False)
    c.executescript("""
CREATE TABLE docterz_export (id INTEGER PRIMARY KEY AUTOINCREMENT, drive_id TEXT, kind TEXT, business_date TEXT, rows INT, taken_at TEXT, status TEXT);
CREATE TABLE clinic_day_revenue (business_date TEXT PRIMARY KEY, total_amount_p INT);
CREATE TABLE slip (id INTEGER PRIMARY KEY, day TEXT, state TEXT);
CREATE TABLE clinic_off_day (day TEXT PRIMARY KEY, how TEXT);
INSERT INTO docterz_export (drive_id, kind, business_date, rows, taken_at, status) VALUES
  ('reception:x','consultation','2026-12-12',19,'2026-12-12 20:58:59','current'),
  ('dup','consultation','2026-12-12',19,'2026-12-12 20:59:05','duplicate'),
  ('offday:manoj','consultation','2026-12-10',0,'2026-12-10 08:43:00','current');
INSERT INTO clinic_day_revenue VALUES ('2026-12-12', 2540000);
INSERT INTO slip (day, state) VALUES ('2026-12-14','ok'),('2026-12-14','ok'),('2026-12-15','void'),('2026-12-13','ok');
INSERT INTO clinic_off_day VALUES ('2026-12-16','marked');
""")
    return c


def line(y, m, d, h, mi):
    return oc.s1273_line(db(), dt.datetime(y, m, d, h, mi))


check("01 Sunday 17:30: the tile speaks of Saturday -- 'Sat 12-Dec ₹25,400 · report in 20:58', green (the current row, not the duplicate)",
      lambda: line(2026, 12, 13, 17, 30)["line"] == "Sat 12‑Dec ₹25,400 · report in 20:58" and line(2026, 12, 13, 17, 30)["tone"] == "g")
check("02 Monday 22:00 with slips and no report: red, 'Mon 14-Dec report not in — 21:45 alert sent'",
      lambda: line(2026, 12, 14, 22, 0) == dict(line="Mon 14‑Dec report not in — 21:45 alert sent", tone="b", day="2026-12-14"))
check("03 Tuesday 09:00, Monday's report still not in: '— 08:15 reminder sent'",
      lambda: line(2026, 12, 15, 9, 0)["line"] == "Mon 14‑Dec report not in — 08:15 reminder sent")
check("04 Tuesday 07:00: still '— 21:45 alert sent' (the morning reminder has not run yet)",
      lambda: line(2026, 12, 15, 7, 0)["line"].endswith("— 21:45 alert sent"))
check("05 Monday 10:00: before 21:45 it speaks of yesterday, a Sunday worked (slips) and no report: red, no alert named (none runs on Sunday)",
      lambda: line(2026, 12, 14, 10, 0) == dict(line="Sun 13\u2011Dec report not in", tone="b", day="2026-12-13"))
check("06 his not-sitting mark (an offday report, or a marked day): grey 'you were not sitting'",
      lambda: line(2026, 12, 11, 9, 0)["line"] == "Thu 10‑Dec · you were not sitting" and line(2026, 12, 16, 22, 0)["tone"] == "n")
check("07 no report and no slip (or only a void slip): grey 'no clinic day' -- the alert says nothing either",
      lambda: line(2026, 12, 15, 22, 0) == dict(line="Tue 15‑Dec · no clinic day", tone="n", day="2026-12-15"))


def door(allow=True):
    import flask
    app = flask.Flask("w1273")
    con = db()
    oc.init(app, lambda: con, (lambda *a, **k: ({"user": "manoj"}, None)) if allow else (lambda *a, **k: (None, ("no", 403))))
    with app.test_client() as c:
        return c.get("/finance/console/api/revenue-tile")


check("08 the door answers his login: ok, a line and its tone, never cached",
      lambda: (lambda r: r.status_code == 200 and r.get_json()["ok"] is True and r.get_json()["tone"] in ("g", "b", "n")
               and r.headers.get("Cache-Control") == "no-store")(door()))
check("09 the door refuses any other login (the tile then keeps its own words)", lambda: door(False).status_code == 403)
P = open(os.path.join(ROOT, "portal", "portal.py"), encoding="utf-8").read()


def portal_block():
    i, j = P.index("# ================================================================ S1273 "), P.index('if __name__ == "__main__":\n    # Dev only.')
    g = {"PORTAL_HTML": "<html><body><a class=\"tile\" href=\"/finance/clinic/day\"></a></body></html>"}
    exec(compile(P[i:j], "s1273_block", "exec"), g)
    first = g["PORTAL_HTML"]
    g["_s1273_add_js"]()
    return first, g["PORTAL_HTML"]


check("10 the portal home gets the tile's script once, before </body>, and never twice",
      lambda: (lambda a, b: a.count("/* S1273 */") == 1 and a == b and a.index("/* S1273 */") < a.index("</body>"))(*portal_block()))
check("11 the script reads the door, finds the Docterz Revenue tile, a red pill when late, the tile's own colours untouched; no confirm dialog",
      lambda: (lambda js: "/finance/console/api/revenue-tile" in js and 'a.tile[href$="/finance/clinic/day"]' in js and "background:#b42318" in js
               and "a.style." not in js
               and "confirm(" not in js)(P[P.index('S1273_JS = r"""'):P.index('def _s1273_add_js')]))
check("12 the portal's block sits after S1245's and right before __main__; the S1224 and S1245 lines are untouched",
      lambda: P.index("S1245 (the Scan App S683") < P.index("S1273 (the parent S690") < P.index('if __name__ == "__main__":\n    # Dev only.')
      and P.count("/* S1224 */") == 2 and P.count("/* S1245 */") == 2)
print("RESULT S1273 %d/%d" % (sum(RES), len(RES)))

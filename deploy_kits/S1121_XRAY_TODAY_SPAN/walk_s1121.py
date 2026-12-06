#!/usr/bin/env python3
"""walk_s1121.py -- S1121_XRAY_TODAY_SPAN (F-2018): X-rays > Today's month card on a COPY of the finance database through a test
Flask app (xray_film.init mounts xray_place; clinic_lists beside), at three clocks:
  DEC  Sun 06-Dec-2026 11:00 (the fault: the first December count is not the 1st)
  NOV  Mon 30-Nov-2026 20:00 (a whole month)
  DEC1 Tue 01-Dec-2026 10:00 (no span started this month yet -- that branch is not changed)
Usage: walk_s1121.py <new root> <ref root> <database copy> <scratch>     (a root holds finance/)
Each (root, clock) runs in its own process. Prints one line per check and RESULT S1121 n/m."""
import hashlib
import json
import os
import re
import sqlite3
import subprocess
import sys

CLOCKS = {"DEC": "2026-12-06T11:00:00", "NOV": "2026-11-30T20:00:00", "DEC1": "2026-12-01T10:00:00"}
CARD = re.compile(r"<section class='xp-card xp-span2' aria-label='The month from the 1st'>.*?</section>", re.S)
CELL = re.compile(r"<p class='xp-k'>(.*?)</p><p class='xp-v[^']*'>(.*?)</p>", re.S)
HEAD = re.compile(r"<h3 class='xp-mo'>(.*?)</h3>", re.S)
H = lambda s: hashlib.md5((s or "").encode("utf-8")).hexdigest()  # noqa: E731


def half(root, dbsrc, scr, now):
    os.makedirs(scr, exist_ok=True)
    db = os.path.join(scr, "walk.db")
    if os.path.exists(db):
        os.remove(db)
    s, d = sqlite3.connect("file:%s?mode=ro" % dbsrc, uri=True), sqlite3.connect(db)
    s.backup(d)
    s.close()
    d.close()
    os.environ.update({"TZ": "Asia/Kolkata", "XRAYFILM_NOW": now, "CLINICLISTS_NOW": now, "SLIP_NOW": now})
    sys.path.insert(0, os.path.join(root, "finance"))
    import io
    sys.stderr = io.StringIO()
    from flask import Flask, g, jsonify, request  # noqa: PLC0415
    app = Flask("walk_s1121")
    app.testing = True

    def getdb():
        if "db" not in g:
            g.db = sqlite3.connect(db, timeout=30)
            g.db.row_factory = sqlite3.Row
        return g.db

    @app.teardown_appcontext
    def _close(_e):
        c = g.pop("db", None)
        if c is not None:
            c.close()

    def require(*roles, unit="slips"):
        u = request.headers.get("X-User", "")
        have = {r["role"] for r in getdb().execute("SELECT role FROM unit_role WHERE unit=? AND username=? AND active=1", (unit, u))}
        if not have.intersection(roles):
            return None, (jsonify(ok=False, error="not_permitted"), 403)
        return {"user": u, "role": "doctor" if u in ("manoj", "bhawna") else "staff", "roles": sorted(have)}, None

    def audit(*_a, **_k):
        return None

    import xray_film  # noqa: PLC0415
    import clinic_lists  # noqa: PLC0415
    xray_film.init(app, getdb, require, audit, unit="slips")
    clinic_lists.init(app, getdb, require, audit, unit="slips")
    import xray_place as XP  # noqa: PLC0415
    c = app.test_client()
    r = c.get("/finance/slips/xray?tab=today", headers={"X-User": "manoj"})
    html = r.get_data(as_text=True)
    rs = c.get("/finance/slips/xray?tab=today", headers={"X-User": "shavez"})
    m = CARD.search(html)
    card = m.group(0) if m else ""
    exp = {}
    with app.test_request_context("/"):
        con = getdb()
        xray_film._ensure(con)
        today = xray_film._today()
        sp, _ds = xray_film.log_spans(con, today)
        ym = today.isoformat()[:7]
        f0 = today.replace(day=1).isoformat()
        ms = [x for x in sp if x["p"][:7] == ym]
        if ms:
            p0, d1 = ms[0]["p"], ms[-1]["end"]
            d0 = max(p0, f0)
            exp = {"p0": p0, "d0": d0, "d1": d1, "f0": f0,
                   "slips": sum(int(x["slips"].get(k) or 0) for x in ms for k in xray_film.SIZE_KEYS),
                   "machine": sum(int(x["machine"].get(k) or 0) for x in ms for k in xray_film.SIZE_KEYS),
                   "xrays": clinic_lists.summary(clinic_lists.rows_for(con, "xray", d0, d1), "xray")["n"],
                   "slips_from_1st": sum(int(v or 0) for k, v in xray_film.slip_films(con, f0, d1).items() if k in xray_film.SIZE_KEYS),
                   "head0": XP._day_words(d0).upper(), "head1": XP._day_words(d1).upper()}
    cells = {k: v for k, v in CELL.findall(card)}
    hd = HEAD.search(card)
    gapcell = [v for k, v in cells.items() if k.startswith("Gap")]
    return {"code": r.status_code, "staff": rs.status_code, "card": card, "cells": cells, "head": hd.group(1) if hd else "",
            "rest": H(CARD.sub("", html)), "gap": gapcell[0] if gapcell else None, "exp": exp,
            "errs": [l for l in sys.stderr.getvalue().splitlines() if "Traceback" in l or "Error" in l][:5]}


def run(root, db, scr, clock):
    p = subprocess.run([sys.executable, "-B", os.path.abspath(__file__), "--half", root, db, os.path.join(scr, clock), CLOCKS[clock]],
                       capture_output=True, text=True, timeout=600)
    try:
        return json.loads(p.stdout.strip().splitlines()[-1])
    except Exception:  # noqa: BLE001
        return {"code": 0, "fail": (p.stdout[-400:] + p.stderr[-800:])}


def main():
    if len(sys.argv) >= 2 and sys.argv[1] == "--half":
        print(json.dumps(half(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5])))
        return
    new, ref, db, scr = [os.path.abspath(a) for a in sys.argv[1:5]]
    N = {k: run(new, db, os.path.join(scr, "n"), k) for k in CLOCKS}
    R = {k: run(ref, db, os.path.join(scr, "r"), k) for k in CLOCKS}
    ok = tot = 0

    def chk(name, cond, why=""):
        nonlocal ok, tot
        tot += 1
        ok += 1 if cond else 0
        print("%s %s%s" % ("PASS" if cond else "FAIL", name, ("  -- " + why) if (why and not cond) else ""))

    for k in CLOCKS:
        if N[k].get("fail") or R[k].get("fail"):
            print("HALF %s failed: %s" % (k, (N[k].get("fail") or R[k].get("fail"))[:600]))
    d, dr = N["DEC"], R["DEC"]
    e = d.get("exp") or {}
    c = d.get("cells") or {}
    chk("W01 Today 200 for his login (DEC, NOV, DEC1)", all(N[k].get("code") == 200 for k in CLOCKS), str({k: N[k].get("code") for k in CLOCKS}))
    chk("W02 staff still refused (403) at every clock", all(N[k].get("staff") == 403 for k in CLOCKS), str({k: N[k].get("staff") for k in CLOCKS}))
    chk("W03 DEC: a span starts this month and the first count is after the 1st (the fault's shape)",
        bool(e) and e["p0"] > e["f0"] and e["slips_from_1st"] != e["slips"], json.dumps(e))
    chk("W04 DEC: films on the slips = the spans' own slips (%s)" % e.get("slips"), c.get("Films on the slips") == str(e.get("slips")), str(c))
    chk("W05 DEC: X-rays over the same mornings (%s)" % e.get("xrays"), c.get("X-rays") == str(e.get("xrays")), str(c))
    chk("W06 DEC: used by the machine unchanged (%s)" % e.get("machine"),
        c.get("Used by the machine") == str(e.get("machine")) == (dr.get("cells") or {}).get("Used by the machine"), str(c))
    chk("W07 DEC: the card names the machine's days", e and e["head0"] in d.get("head", "") and e["head1"] in d.get("head", ""), d.get("head", ""))
    chk("W08 DEC: the gap cell unchanged", d.get("gap") is not None and d.get("gap") == dr.get("gap"), "%s | %s" % (d.get("gap"), dr.get("gap")))
    chk("W09 DEC: the note says the machine was first counted", "The machine was first counted on" in d.get("card", ""), "")
    chk("W10 every clock: the page outside the month card byte-equal to the live code",
        all(N[k].get("rest") == R[k].get("rest") for k in CLOCKS), "")
    n = N["NOV"]
    ne, nc = n.get("exp") or {}, n.get("cells") or {}
    chk("W11 NOV: slips / X-rays / machine over the same mornings",
        bool(ne) and nc.get("Films on the slips") == str(ne.get("slips")) and nc.get("X-rays") == str(ne.get("xrays"))
        and nc.get("Used by the machine") == str(ne.get("machine")), "%s %s" % (nc, ne))
    chk("W12 DEC1: no span this month yet -- the card byte-equal to the live code",
        not N["DEC1"].get("exp") and N["DEC1"].get("card") and N["DEC1"].get("card") == R["DEC1"].get("card"), "")
    chk("W13 no error in the log at any clock", not any(N[k].get("errs") for k in CLOCKS), str([N[k].get("errs") for k in CLOCKS]))
    print("RESULT S1121 %d/%d" % (ok, tot))


if __name__ == "__main__":
    main()

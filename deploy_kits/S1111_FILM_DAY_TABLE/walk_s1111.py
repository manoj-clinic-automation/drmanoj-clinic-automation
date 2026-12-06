#!/usr/bin/env python3
"""walk_s1111.py -- S1111_FILM_DAY_TABLE: the film log, X-rays Today / Film & stock / X-ray list / Income & costs, and the Excel,
on a COPY of the finance database through a test Flask app (xray_film.init mounts xray_place; clinic_lists mounted beside).
Usage: walk_s1111.py <new root> <ref root> <database copy> <scratch>     (a root holds finance/)
Each half runs in its own process; the walk compares them. The clock is held at Sun 06-Dec-2026 11:00 IST. Prints RESULT S1111 n/m."""
import hashlib
import io
import json
import os
import re
import sqlite3
import subprocess
import sys
import zipfile

NOW = "2026-12-06T11:00:00"
H = lambda s: hashlib.md5((s or "").encode("utf-8")).hexdigest()  # noqa: E731


def half(root, dbsrc, scr, out):
    os.makedirs(scr, exist_ok=True)
    db = os.path.join(scr, "walk.db")
    if os.path.exists(db):
        os.remove(db)
    s, d = sqlite3.connect("file:%s?mode=ro" % dbsrc, uri=True), sqlite3.connect(db)
    s.backup(d)
    s.close()
    d.close()
    os.environ.update({"TZ": "Asia/Kolkata", "XRAYFILM_NOW": NOW, "CLINICLISTS_NOW": NOW, "SLIP_NOW": NOW})
    sys.path.insert(0, os.path.join(root, "finance"))
    err = io.StringIO()
    sys.stderr = err
    from flask import Flask, g, jsonify, request  # noqa: PLC0415
    app = Flask("walk_s1111")
    app.testing = True
    audits = []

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

    def audit(con, table, row_id, action, before=None, after=None, who=""):
        audits.append([table, row_id, action, who])

    import xray_film  # noqa: PLC0415
    import clinic_lists  # noqa: PLC0415
    xray_film.init(app, getdb, require, audit, unit="slips")
    clinic_lists.init(app, getdb, require, audit, unit="slips")
    c = app.test_client()
    res = {"rules": sorted(r.rule for r in app.url_map.iter_rules() if "/finance/slips/film" in r.rule)}

    def get(u, p):
        r = c.get(p, headers={"X-User": u})
        return r.status_code, r.get_data(as_text=r.mimetype.startswith("text"))

    def post(u, p, data):
        r = c.post(p, data=data, headers={"X-User": u})
        return r.status_code, r.headers.get("Location", "")

    def spans():
        with app.test_request_context("/"):
            con = getdb()
            xray_film._ensure(con)
            sp, ds = xray_film.log_spans(con, xray_film._today())
            return [{"p": x["p"], "q": x["q"], "gap": x["gap"], "machine": x["machine"], "late": x.get("late"), "pending": x.get("pending")}
                    for x in sp if x["q"] >= "2026-11-25"], ds[-6:]

    def page(u, p):
        code, h = get(u, p)
        return {"code": code, "html": h if isinstance(h, str) else "", "md5": H(h if isinstance(h, str) else "")}

    res["spans0"] = spans()
    P = {}
    for u, p in (("manoj", "/finance/slips/xray?tab=film"), ("manoj", "/finance/slips/xray?tab=today"),
                 ("manoj", "/finance/slips/xray?tab=list&m=2026-12"), ("manoj", "/finance/slips/xray?tab=costs"),
                 ("manoj", "/finance/slips/xray?tab=prices"), ("manoj", "/finance/slips/lists/proc"),
                 ("shavez", "/finance/slips/film/log"), ("shavez", "/finance/slips/film/list"), ("shavez", "/finance/slips/film/subah")):
        P["%s %s" % (u, p)] = page(u, p)
    res["pages0"] = P
    code, b = get("manoj", "/finance/slips/film/log.xlsx")
    sheets = []
    try:
        z = zipfile.ZipFile(io.BytesIO(b if isinstance(b, bytes) else b.encode()))
        sheets = re.findall(r'<sheet [^>]*name="([^"]+)"', z.read("xl/workbook.xml").decode("utf-8"))
    except Exception as ex:  # noqa: BLE001
        sheets = ["ERR %s" % ex]
    res["xlsx"] = {"code": code, "sheets": sheets}
    code, b = get("shavez", "/finance/slips/film/log.xlsx")
    try:
        z = zipfile.ZipFile(io.BytesIO(b if isinstance(b, bytes) else b.encode()))
        res["xlsx_staff"] = re.findall(r'<sheet [^>]*name="([^"]+)"', z.read("xl/workbook.xml").decode("utf-8"))
    except Exception as ex:  # noqa: BLE001
        res["xlsx_staff"] = ["ERR %s" % ex]

    def card_b():
        try:
            import xray_noslip  # noqa: PLC0415
            with app.test_request_context("/"):
                cb = xray_noslip.film_card(getdb(), "2026-12-03")
                return None if cb is None else cb.get("extra")
        except Exception as ex:  # noqa: BLE001
            return "ERR %s" % ex
    res["cardb0"] = card_b()
    # the wastage door
    w = "/finance/slips/film/owner/waste"
    res["post_staff"] = post("shavez", w, {"op": "add", "day": "2026-12-02", "size": "8x10", "films": "1", "why": "repeat"})
    res["post_bad"] = [post("manoj", w, dict(op="add", day="2026-12-02", size="8x10", films=f, why=y))
                       for f, y in (("0", "repeat"), ("1", "nonsense"), ("51", "repeat"))] + \
                      [post("manoj", w, dict(op="add", day="2026-12-07", size="8x10", films="1", why="repeat"))]
    res["post_add"] = post("manoj", w, {"op": "add", "day": "2026-12-02", "size": "8x10", "films": "1", "why": "repeat"})
    res["post_add2"] = post("manoj", w, {"op": "add", "day": "2026-12-02", "size": "8x10", "films": "1", "why": "repeat"})
    res["cardb1"] = card_b()
    try:
        con = sqlite3.connect(db)
        res["waste_rows"] = [list(r) for r in con.execute("SELECT day, size, films, why, saved_by, void FROM xf_waste ORDER BY id")]
        con.close()
    except sqlite3.Error as ex:
        res["waste_rows"] = ["ERR %s" % ex]
    res["spans1"] = spans()
    P1 = {}
    for u, p in (("manoj", "/finance/slips/xray?tab=film&msg=saved&what=waste"), ("manoj", "/finance/slips/xray?tab=today"),
                 ("manoj", "/finance/slips/xray?tab=list&m=2026-12"), ("manoj", "/finance/slips/xray?tab=costs"),
                 ("shavez", "/finance/slips/film/log")):
        P1["%s %s" % (u, p)] = page(u, p)
    res["pages1"] = P1
    rid = None
    try:
        con = sqlite3.connect(db)
        rid = con.execute("SELECT MAX(id) FROM xf_waste").fetchone()[0]
        con.close()
    except sqlite3.Error:
        pass
    res["post_void"] = post("manoj", w, {"op": "void", "id": str(rid or 0)})
    res["post_void2"] = post("manoj", w, {"op": "void", "id": str(rid or 0)})
    res["spans2"] = spans()
    res["audits"] = audits
    # a fault inside the daily table: the page as before, said
    if hasattr(xray_film, "daily"):
        keep = xray_film.daily
        xray_film.daily = None
        res["fault"] = page("manoj", "/finance/slips/xray?tab=film")
        xray_film.daily = keep
    sys.stderr = sys.__stderr__
    res["stderr"] = err.getvalue()[-3000:]
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(res, fh)


def run_half(root, dbsrc, scr):
    out = os.path.join(scr, "half.json")
    exe = os.environ.get("WALK_FIN_PY") or sys.executable
    p = subprocess.run([exe, "-B", os.path.abspath(__file__), "--half", root, dbsrc, scr, out], capture_output=True, text=True,
                       timeout=900, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
    if p.returncode != 0 or not os.path.exists(out):
        print("HALF on %s FAILED: %s" % (root, (p.stderr or p.stdout)[-800:]))
        return None
    return json.load(open(out, encoding="utf-8"))


RESULTS = []


def ok(name, cond):
    RESULTS.append(bool(cond))
    print("%s %s" % ("PASS" if cond else "FAIL", name))


def sp_of(spl, p):
    return next((x for x in spl[0] if x["p"] == p), None)


def main(new, ref, dbsrc, scr):
    os.makedirs(scr, exist_ok=True)
    one = os.path.join(scr, "one.db")                     # ONE read-only copy of the database; both halves start from it
    if os.path.exists(one):
        os.remove(one)
    s_, d_ = sqlite3.connect("file:%s?mode=ro" % dbsrc, uri=True), sqlite3.connect(one)
    s_.backup(d_)
    s_.close()
    d_.close()
    N = run_half(new, one, os.path.join(scr, "n"))
    R = run_half(ref, one, os.path.join(scr, "r"))
    if N is None or R is None:
        print("RESULT S1111 0/20")
        return
    a, b = sp_of(N["spans0"], "2026-12-02"), sp_of(N["spans0"], "2026-12-03")
    ok("W01 K3e: 03-Dec (counted 11:11) is an ordinary morning -- 02->03 gap +1/+1, 03->04 0/0, nothing late or held",
       a and b and a["q"] == "2026-12-03" and a["gap"] == {"8x10": 1, "11x14": 1} and b["q"] == "2026-12-04"
       and b["gap"] == {"8x10": 0, "11x14": 0} and not any(x["late"] or x["pending"] for x in N["spans0"][0]))
    f0 = N["pages0"]["manoj /finance/slips/xray?tab=film"]
    h = f0["html"]
    i, j = h.find("xf-daily"), h.find("<div class='two'>")
    rows = re.findall(r"<tr[^>]*><td>([A-Z][a-z]{2} \d\d-[A-Z][a-z]{2})", h[i:h.find("</table>", i)]) if i >= 0 else []
    ok("W02 his Film & stock opens on the daily table, every day 6 Dec -> 1 Dec, before the boxes",
       f0["code"] == 200 and 0 <= i < j and len(rows) == 6 and rows[0] == "Sun 06-Dec" and rows[-1] == "Tue 01-Dec")
    d = h[i:h.find("</table>", i)] if i >= 0 else ""
    r02 = re.search(r"Wed 02-Dec</td><td class='r'>(\d+)</td><td class='r'>(\d+)</td>.*?</tr>", d, re.S)
    r04 = re.search(r"Fri 04-Dec.*?</tr>", d, re.S)
    r01 = re.search(r"Tue 01-Dec.*?</tr>", d, re.S)
    ok("W03 the rows: 02-Dec billed 8/0 with its gap; 04-Dec reading 17 / 110 Shivani 09:40, waits; 01-Dec counted with November",
       r02 and r02.groups() == ("8", "0") and "(02-Dec→03-Dec: used 9 − billed 8 · used 1 − billed 0)" in r02.group(0)
       and r04 and "8×10 17 · 11×14 110 · Shivani 09:40" in r04.group(0) and "waits for the next count" in r04.group(0)
       and r01 and "30-Nov → 01-Dec counted with November" in r01.group(0))
    ok("W04 the month foot: billed per size, counted 3 of 5 working mornings, days with a gap 1",
       "December so far" in d and "counted 3 of 5 working mornings" in d and "days with a gap 1" in d)
    ok("W05 the wastage form and its list are his; the S981 table folded as 'Machine check — count to count', net of wastage",
       "Wasted films — yours only" in h and "/finance/slips/film/owner/waste" in h and "Machine check — count to count" in h
       and "Difference (used − billed − wasted)" in h)
    def saves(x):
        v = x[x.find("MORNING COUNTS SAVED"):x.find("</ul>", x.find("MORNING COUNTS SAVED"))]
        return [re.sub(r", \d\d-[A-Z][a-z]{2} \d\d:\d\d.*$", "", li) for li in re.findall(r"<li>(.*?)</li>", v)]
    sv, sr = saves(h), saves(R["pages0"]["manoj /finance/slips/xray?tab=film"]["html"])
    twin = lambda L: any(a == b for a, b in zip(L, L[1:]))  # noqa: E731
    ok("W06 'Morning counts saved' one line per save (a double tap is one line, the live code shows it twice); pointer 'Prices & films per X-ray'",
       len(sv) >= 5 and not twin(sv) and twin(sr) == ("within a minute)" in h)
       and "Prices &amp; films per X-ray" in h and "X-rays &amp; procedures page" not in h
       and "Prices &amp; films per X-ray" in h and "X-rays &amp; procedures page" not in h)
    ok("W07 the door: staff refused, bad input refused, nothing written; his line written once, audited",
       N["post_staff"][0] in (302, 403) and "msg=saved" not in N["post_staff"][1] and all("msg=bad" in x[1] for x in N["post_bad"])
       and "msg=saved&what=waste" in N["post_add"][1] and N["waste_rows"] == [["2026-12-02", "8x10", 1, "repeat", "manoj", 0]]
       and ["xf_waste", 1, "waste_add", "manoj"] in N["audits"])
    a1 = sp_of(N["spans1"], "2026-12-02")
    ok("W08 the gap net of his wastage: 02->03 8×10 0, 11×14 still +1", a1 and a1["gap"] == {"8x10": 0, "11x14": 1})
    sh = N["pages1"]["shavez /finance/slips/film/log"]["html"]
    ok("W09 staff see 'kharab film 1 (Dr Manoj ne likha)', are asked nothing, see no daily table or form",
       "kharab film 1 (Dr Manoj ne likha)" in sh and "Wasted films" not in sh and "xf-daily" not in sh and "owner/waste" not in sh)
    t0 = N["pages0"]["manoj /finance/slips/xray?tab=today"]["html"]
    m = re.search(r"Used by the machine</p><p class='xp-v'>(\d+)</p>", t0)
    tr = R["pages0"]["manoj /finance/slips/xray?tab=today"]["html"]
    mr = re.search(r"Used by the machine</p><p class='xp-v'>(\d+)</p>", tr)
    ok("W10 Today's month card: the machine only from December's spans (14), the span across the 1st its own line 'counted with November'",
       m and m.group(1) == "14" and "counted with November" in t0 and (not mr or mr.group(1) != "14"))
    t1 = N["pages1"]["manoj /finance/slips/xray?tab=today"]["html"]
    ok("W11 Today: the wasted line on the card, 'December so far' and the 8×10 size card", "Wasted this month (yours): 8×10 1" in t1
       and "wasted 1 8×10" in t1 and "Wasted this month: 1" in t1 and "tab=film#xf-waste" in t1)
    l0 = N["pages0"]["manoj /finance/slips/xray?tab=list&m=2026-12"]["html"]
    ok("W12 the X-ray list day line: 04-Dec 'machine 17 / 110 at 09:40', 05-Dec 'machine: not counted', wasted 0",
       re.search(r"Fri 4 Dec 2026</b>[^\n]*?machine 17 / 110 at 09:40", l0) is not None
       and re.search(r"Sat 5 Dec 2026</b>[^\n]*?wasted 0 &middot; machine: not counted", l0) is not None)
    c1 = N["pages1"]["manoj /finance/slips/xray?tab=costs"]["html"]
    c0 = N["pages0"]["manoj /finance/slips/xray?tab=costs"]["html"]
    ok("W13 Income & costs: December carries 'Films wasted — 1 film (8×10 1)' after his line, nothing before it",
       "Films wasted &mdash; 1 film (8×10 1)" in c1 and "data-s1111rs" in c1 and "data-s1111w" not in c0
       and c0 == R["pages0"]["manoj /finance/slips/xray?tab=costs"]["html"])
    ok("W14 the Excel opens on 'Daily films', the old sheets after it", N["xlsx"]["code"] == 200
       and N["xlsx"]["sheets"][:1] == ["Daily films"] and N["xlsx"]["sheets"][1:] == R["xlsx"]["sheets"])
    a2 = sp_of(N["spans2"], "2026-12-02")
    ok("W15 a void takes the line out (gap back to +1/+1), audited; a second void refused",
       a2 and a2["gap"] == {"8x10": 1, "11x14": 1} and "msg=saved" in N["post_void"][1] and "msg=bad" in N["post_void2"][1]
       and any(x[2] == "waste_void" for x in N["audits"]))
    same = [k for k in ("manoj /finance/slips/xray?tab=prices", "manoj /finance/slips/lists/proc", "shavez /finance/slips/film/list")
            if N["pages0"][k]["md5"] != R["pages0"][k]["md5"]
            or N["pages0"][k]["code"] != R["pages0"][k]["code"]]
    ok("W16 pages S1111 does not touch byte-equal to the live code's (prices, procedures, staff film list)%s"
       % ((" -- differ: %s" % same) if same else ""), not same)
    su = N["pages0"]["shavez /finance/slips/film/subah"]["html"]
    ok("W16b staff's morning-count page: the last span 03->04 reads used 1 / billed 1 and 3 / 3 -- no gap (the live code joined it)",
       su.count("03-Dec lagi: 1 · parchi par: 1") == 1 and su.count("03-Dec lagi: 3 · parchi par: 3") == 1
       and "1 film ka farq" not in su and "1 film ka farq" in R["pages0"]["shavez /finance/slips/film/subah"]["html"])
    fl = N.get("fault", {})
    ok("W17 a fault in the daily table: the page as before (200, no table), said in the log",
       fl.get("code") == 200 and "xf-daily" not in fl.get("html", "@") and "NOT drawn" in N["stderr"])
    ok("W18 mounted: 'xray_film mounted S1111', the waste door, nothing 'NOT mounted'",
       "xray_film mounted S1111" in N["stderr"] and "NOT mounted" not in N["stderr"]
       and "/finance/slips/film/owner/waste" in N["rules"])
    ok("W19 the review's follow-ups: one gap-day count on his page; the daily sheet his alone; staff's Hindi table says wastage is "
       "taken out; a double tap writes one line; card B on Shavez's desk net of his wastage",
       "Days with a gap: <b>1</b>" in h and "Daily films" not in N["xlsx_staff"] and N["xlsx_staff"] == R["xlsx_staff"]
       and "Farq mein se ghata di gayi hai" in sh and "msg=saved&what=waste" in N["post_add2"][1] and len(N["waste_rows"]) == 1
       and isinstance(N["cardb0"], int) and N["cardb1"] == N["cardb0"] - 1 and R["cardb1"] == R["cardb0"])
    print("RESULT S1111 %d/%d" % (sum(RESULTS), len(RESULTS)))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--half":
        half(*sys.argv[2:6])
    elif len(sys.argv) == 5:
        main(*sys.argv[1:])
    else:
        sys.exit(__doc__)

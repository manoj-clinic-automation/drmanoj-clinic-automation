#!/usr/bin/env python3
"""walk_s1116.py -- kit S1116_PROC_PLACE (the parent, S622). usage: walk_s1116.py <new root> <ref root> <database copy> <scratch>
A root holds portal/ (portal.py, tile_grants.json, its modules), finance/ and wa/. <ref root> is the code as it is live (the FROM);
<new root> is it with the kit's files put in. Each half runs in its own process: the REAL portal (Flask test client, a made-up user store
and signing key in the scratch dir) and the REAL clinic_lists + owner_sheets + xray_film modules mounted on a test Flask app over a COPY of
the database (the clock pinned). Nothing of the clinic is written; no network. Prints RESULT S1116 n/m.
The control: the same walk with <new root> = the live code must go RED (W01)."""
import hashlib
import html as _html
import json
import os
import re
import secrets
import sqlite3
import subprocess
import sys

NOW = "2026-12-06T11:00:00"
USERS = (("manoj", "doctor"), ("bhawna", "doctor"), ("shavez", "staff"), ("alisha", "staff"), ("reception", "staff"))
TILE_RE = re.compile(r'<a class="tile" href="([^"]+)"[^>]*>\s*<div class="ic">[^<]*</div>\s*<div class="tx"><div class="nm">([^<]*)</div>'
                     r'(?:<div class="who">[^<]*</div>)?\s*(?:<div class="ds"[^>]*>([^<]*)</div>)?')
MONTHS = ("2026-10", "2026-11", "2026-12")


def md5(s):
    return hashlib.md5((s or "").encode("utf-8")).hexdigest()


# ------------------------------------------------------------------------------------------------ the portal half (its own process)
def portal_half(root, scr, out):
    os.makedirs(scr, exist_ok=True)
    for bad in ("portal_config.py", "clinic_users.json", "signin_log.db"):
        if os.path.exists(os.path.join(root, "portal", bad)):
            sys.exit("REFUSED: portal/%s is in the walk folder" % bad)
    us = os.path.join(scr, "u.json")
    for p in (us, os.path.join(scr, "s.db")):
        if os.path.exists(p):
            os.remove(p)
    os.environ.update({"CLINIC_USERS_FILE": us, "SIGNIN_LOG_DB": os.path.join(scr, "s.db"),
                       "CLINIC_SSO_SECRET": "walk-" + secrets.token_hex(8),
                       "TILE_GRANTS_FILE": os.path.join(root, "portal", "tile_grants.json")})
    sys.path.insert(0, os.path.join(root, "wa"))
    sys.path.insert(0, os.path.join(root, "portal"))
    import clinic_users as CU  # noqa: PLC0415
    for u, r in USERS:
        try:
            CU.add_role(us, r)
        except ValueError:
            pass
        CU.add_user(us, u, r, "walkpw-" + u)
    import portal as PO  # noqa: PLC0415
    if os.path.abspath(PO.STORE) != os.path.abspath(us):
        sys.exit("REFUSED: the portal did not take the walk's own user store")
    PO.app.testing = True
    toks, res = {}, {}
    for i, (u, _r) in enumerate(USERS):
        c = PO.app.test_client()
        r = c.post("/portal/login", data={"user": u, "password": "walkpw-" + u}, headers={"X-Forwarded-For": "203.0.113.%d" % (i + 1)})
        t = [m.group(1) for v in r.headers.getlist("Set-Cookie") for m in [re.match(r"clinic_sso=([^;]+);", v)] if m and m.group(1)]
        toks[u] = t[0] if t else ""

    def home(u, q="?all=1"):
        k = PO.app.test_client()
        k.set_cookie("clinic_sso", toks[u])
        r = k.get("/portal" + q)
        return r.status_code, r.get_data(as_text=True)

    for u, _r in USERS:
        code, h = home(u)
        res[u] = {"code": code, "md5": md5(re.sub(r'value="[0-9a-f]{16,}"', "", h)), "tiles": TILE_RE.findall(h)}
    if hasattr(PO, "S1116_URL"):                             # a fault inside the S1116 map: the home as S1110 draws it
        was = PO.S1116_URL
        PO.S1116_URL = None
        code, h = home("manoj")
        res["_fault"] = {"code": code, "tiles": TILE_RE.findall(h)}
        PO.S1116_URL = was
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(res, fh)


# ------------------------------------------------------------------------------------------------ the finance half (its own process)
def finance_half(root, dbsrc, scr, out):
    os.makedirs(scr, exist_ok=True)
    db = os.path.join(scr, "walk.db")
    if os.path.exists(db):
        os.remove(db)
    src, dst = sqlite3.connect("file:%s?mode=ro" % dbsrc, uri=True), sqlite3.connect(db)
    src.backup(dst)
    src.close()
    dst.close()
    os.environ.update({"TZ": "Asia/Kolkata", "XRAYFILM_NOW": NOW, "CLINICLISTS_NOW": NOW, "SLIP_NOW": NOW})
    sys.path.insert(0, os.path.join(root, "finance"))
    import io  # noqa: PLC0415
    err = io.StringIO()
    sys.stderr = err
    from flask import Flask, g, jsonify, request  # noqa: PLC0415
    app = Flask("walk_s1116")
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

    def audit(*a, **k):
        return None

    @app.before_request
    def _gate():
        if not request.headers.get("X-User"):
            from flask import redirect as _rd  # noqa: PLC0415
            return _rd("/portal/login?next=" + request.path)

    import xray_film  # noqa: PLC0415
    import clinic_lists  # noqa: PLC0415
    import owner_sheets  # noqa: PLC0415
    xray_film.init(app, getdb, require, audit, unit="slips")
    owner_sheets.init(app, getdb, require, audit, unit="clinic", url_prefix="/finance/clinic/sheets")
    clinic_lists.init(app, getdb, require, audit, unit="slips")
    c = app.test_client()

    def get(u, p, **kw):
        r = c.get(p, headers={"X-User": u}, **kw)
        return {"code": r.status_code, "loc": r.headers.get("Location", ""),
                "html": r.get_data(as_text=True) if r.mimetype.startswith(("text", "application/json")) else "",
                "bin": md5(r.get_data().hex()) if not r.mimetype.startswith("text") else ""}

    def post(u, p, data, fetch=False):
        h = {"X-User": u}
        if fetch:
            h["X-Requested-With"] = "fetch"
        r = c.post(p, data=data, headers=h)
        return {"code": r.status_code, "loc": r.headers.get("Location", ""), "json": r.is_json}

    P = {}
    for u, p in (("manoj", "/finance/slips/proc"), ("manoj", "/finance/slips/proc?tab=list&m=2026-11"),
                 ("manoj", "/finance/slips/proc?tab=list&q=ili"), ("manoj", "/finance/slips/proc?tab=prices"),
                 ("manoj", "/finance/slips/proc?tab=room"), ("manoj", "/finance/slips/proc?tab=room&ym=2026-11"),
                 ("manoj", "/finance/slips/proc?tab=room&ym=2025-01"), ("manoj", "/finance/slips/proc?tab=room&ym=bad<x>"),
                 ("manoj", "/finance/slips/proc?tab=nonsense"), ("manoj", "/finance/slips/proc/api/healthz"),
                 ("shavez", "/finance/slips/proc"), ("bhawna", "/finance/slips/proc"), ("bhawna", "/finance/slips/proc?tab=room"),
                 ("alisha", "/finance/slips/proc"),
                 ("manoj", "/finance/slips/lists/proc?m=2026-11&q=cast"), ("manoj", "/finance/slips/lists/proc"),
                 ("manoj", "/finance/slips/lists"), ("manoj", "/finance/slips/lists/xray?m=2026-11"),
                 ("shavez", "/finance/slips/lists/proc"), ("bhawna", "/finance/slips/lists/proc"),
                 ("manoj", "/finance/slips/lists/proc.xlsx?m=2026-11"),
                 ("manoj", "/finance/slips/xray?tab=list&m=2026-11"), ("manoj", "/finance/slips/xray?tab=prices&kind=xray"),
                 ("manoj", "/finance/slips/xray?tab=today"), ("manoj", "/finance/slips/xray?tab=film"),
                 ("manoj", "/finance/clinic/sheets?kind=proc"), ("manoj", "/finance/clinic/sheets?kind=xray")):
        P["%s %s" % (u, p)] = get(u, p)
    # the list as drawn on its own (the inner call, as the place draws it) for each month: the reference for the list tab
    inner = {}
    for ym in MONTHS:
        with app.test_request_context("/finance/slips/lists/proc?m=%s" % ym, headers={"X-User": "manoj"}):
            g.xp_inner = True
            rv = clinic_lists.page("proc")
            g.xp_inner = False
            inner[ym] = rv.get_data(as_text=True) if hasattr(rv, "get_data") else str(rv)
    # the no-JavaScript save on the Prices tab comes back to the tab; with JavaScript the sheets' own JSON; others untouched
    S = {}
    S["pp"] = post("manoj", "/finance/clinic/sheets/add", {"kind": "proc", "name": "Walk proc one", "price": "100", "from": "pp"})
    S["xp"] = post("manoj", "/finance/clinic/sheets/add", {"kind": "xray", "name": "Walk xray one", "price": "100", "size": "8x10",
                                                            "films": "1", "from": "xp"})
    S["none"] = post("manoj", "/finance/clinic/sheets/add", {"kind": "proc", "name": "Walk proc two", "price": "100"})
    S["fetch"] = post("manoj", "/finance/clinic/sheets/add", {"kind": "proc", "name": "Walk proc three", "price": "100", "from": "pp"},
                      fetch=True)
    S["dup"] = post("manoj", "/finance/clinic/sheets/add", {"kind": "proc", "name": "Walk proc one", "price": "100", "from": "pp"})
    S["staff"] = post("shavez", "/finance/clinic/sheets/add", {"kind": "proc", "name": "Walk proc four", "price": "100", "from": "pp"})
    S["xray_pp"] = post("manoj", "/finance/clinic/sheets/add", {"kind": "xray", "name": "Walk xray two", "price": "100", "size": "8x10",
                                                                 "films": "1", "from": "pp"})
    S["nologin"] = post("", "/finance/clinic/sheets/add", {"kind": "proc", "name": "Walk proc five", "price": "100", "from": "pp"})
    res = {"pages": P, "inner": inner, "saves": S, "err": err.getvalue()[-4000:],
           "rules": sorted(r.rule for r in app.url_map.iter_rules() if r.rule.startswith("/finance/slips/proc"))}
    try:
        with app.test_request_context("/finance/slips/proc", headers={"X-User": "manoj"}):
            import proc_place  # noqa: PLC0415
            res["strip"] = [(ym, s["n"], s["amt"], s["kinds"]["cast"][0], s["kinds"]["ili"][0], s["kinds"]["dress"][0], s["kinds"]["dz"][0])
                            for ym, s in proc_place.strip_rows(getdb(), clinic_lists._today())]
    except Exception as ex:  # noqa: BLE001
        res["strip"] = "ERR %s" % ex
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(res, fh)


# ------------------------------------------------------------------------------------------------ the walk
def run_half(kind, root, dbsrc, scr):
    out = os.path.join(scr, "out.json")
    os.makedirs(scr, exist_ok=True)
    if os.path.exists(out):
        os.remove(out)
    args = [os.environ.get("WALK_PY", sys.executable), "-B", os.path.abspath(__file__), "--" + kind, root] + \
           ([dbsrc] if dbsrc else []) + [scr, out]
    if kind == "finance" and os.environ.get("WALK_FIN_PY"):
        args[0] = os.environ["WALK_FIN_PY"]
    p = subprocess.run(args, capture_output=True, text=True, timeout=600, cwd=scr)
    if not os.path.exists(out):
        print("HALF %s FAILED in %s:\n%s\n%s" % (kind, root, p.stdout[-2000:], p.stderr[-3000:]))
        return None
    with open(out, encoding="utf-8") as fh:
        return json.load(fh)


RESULTS = []


def ok(name, cond, why=""):
    RESULTS.append(bool(cond))
    print("%s  %s%s" % ("PASS" if cond else "FAIL", name, ("   -- " + why) if (why and not cond) else ""))


def _tiles(html):
    """The summary tiles of the list: {label: (n, rupees)}."""
    return {lab: (int(n), _html.unescape(em)) for n, lab, em in re.findall(r"<div><b>(\d+)</b><span>([^<]+)</span><em>([^<]*)</em></div>", html)}


def _after_body(h):
    m = re.search(r"<body[^>]*>", h)
    return h[m.end():] if m else ""


def main(new, ref, dbsrc, scr):
    fn, fr = run_half("finance", new, dbsrc, os.path.join(scr, "fn")), run_half("finance", ref, dbsrc, os.path.join(scr, "fr"))
    pn, pr = run_half("portal", new, None, os.path.join(scr, "pn")), run_half("portal", ref, None, os.path.join(scr, "pr"))
    if not (fn and fr and pn and pr):
        print("RESULT S1116 0/18")
        return 1
    N, R = fn["pages"], fr["pages"]
    pl = N["manoj /finance/slips/proc"]
    h = pl["html"]
    ok("W01 the place: his login 200, the Procedures header, three tabs (List on), the month strip, the list drawn inside",
       pl["code"] == 200 and "<p class='pp-h1'>Procedures</p>" in h and h.count("href='/finance/slips/proc?tab=") == 3 + 3 and
       "class='on' href='/finance/slips/proc?tab=list'" in h and "class='pp-strip'" in h and "Procedures — from 1 October 2026" in h and
       "<style>p.nav{display:none!important}</style>" in h, "code %s" % pl["code"])
    strip = fn.get("strip")
    good = isinstance(strip, list) and [s[0] for s in strip] == ["2026-12", "2026-11", "2026-10"]
    fees = {}
    for ym, cells in re.findall(r"<tr[^>]*><td><a href='/finance/slips/proc\?tab=list&amp;m=(\d{4}-\d{2})'>[^<]*</a></td>(.*?)</tr>", h):
        tds = re.findall(r"<td>([^<]*)</td>", cells)
        fees[ym] = tds[1] if len(tds) > 1 else "?"
    for ym in MONTHS:
        t = _tiles(fn["inner"][ym])
        row = next((s for s in (strip if isinstance(strip, list) else []) if s[0] == ym), None)
        if not row or t.get("All procedures", (None,))[0] != row[1] or \
                _html.unescape(t.get("All procedures", (0, ""))[1]) != _html.unescape(fees.get(ym, "?")) or t.get("Casts &amp; slabs", t.get("Casts & slabs", (None,)))[0] != row[3] \
                or t.get("ILI", (None,))[0] != row[4] or t.get("Dressings", (None,))[0] != row[5] or t.get("Docterz only", (None,))[0] != row[6]:
            good = False
    ok("W02 the strip: each month's figures = the list's own tiles for that month (Oct, Nov, Dec; one reader)", good, str(strip)[:300])
    nov = N["manoj /finance/slips/proc?tab=list&m=2026-11"]["html"]
    ref_nov = _after_body(fn["inner"]["2026-11"])
    ok("W03 the list tab: the list's own page byte-equal inside (Nov), the strip marks Nov",
       ref_nov and ref_nov in nov and "<tr class='on'><td><a href='/finance/slips/proc?tab=list&amp;m=2026-11'>" in nov)
    ok("W04 the list tab: a search runs inside (q kept), no month marked",
       N["manoj /finance/slips/proc?tab=list&q=ili"]["code"] == 200 and "value='ili'" in N["manoj /finance/slips/proc?tab=list&q=ili"]["html"]
       and "<tr class='on'>" not in N["manoj /finance/slips/proc?tab=list&q=ili"]["html"])
    o, oref = N["manoj /finance/slips/lists/proc?m=2026-11&q=cast"], R["manoj /finance/slips/lists/proc?m=2026-11&q=cast"]
    ok("W05 the old address sends HIM to the List tab, the query kept (the live code draws it there)",
       o["code"] == 302 and o["loc"].endswith("/finance/slips/proc?tab=list&m=2026-11&q=cast") and oref["code"] == 200,
       "%s %s / ref %s" % (o["code"], o["loc"], oref["code"]))
    ok("W06 the hub /lists and the plain old address reach the place; /lists/xray still the X-rays page",
       N["manoj /finance/slips/lists"]["loc"].endswith("/finance/slips/lists/proc") and
       N["manoj /finance/slips/lists/proc"]["loc"].endswith("/finance/slips/proc?tab=list") and
       N["manoj /finance/slips/lists/xray?m=2026-11"]["loc"] == R["manoj /finance/slips/lists/xray?m=2026-11"]["loc"] != "")
    ok("W07 the gate: Shavez, Dr Bhawna and Alisha refused on every tab (403); the old address refuses them as before",
       all(N[k]["code"] == 403 for k in ("shavez /finance/slips/proc", "bhawna /finance/slips/proc", "bhawna /finance/slips/proc?tab=room",
                                          "alisha /finance/slips/proc")) and
       all(N[k]["code"] == R[k]["code"] == 403 for k in ("shavez /finance/slips/lists/proc", "bhawna /finance/slips/lists/proc")))
    pr_ = N["manoj /finance/slips/proc?tab=prices"]["html"]
    ok("W08 Prices & consumables: the rate page inside, procedures open, the X-ray half hidden, saves marked pp, links to the sheets",
       N["manoj /finance/slips/proc?tab=prices"]["code"] == 200 and "id='sec-proc' open" in pr_ and "#sec-xray{display:none!important}" in pr_ and
       len(re.findall(r"<base href=['\"]/finance/clinic/sheets/['\"]>", pr_)) == 1 and "value='pp'" in pr_ and "value='xp'" not in pr_ and
       "class='on' href='/finance/slips/proc?tab=prices'" in pr_)
    S = fn["saves"]
    Sr = fr["saves"]
    ok("W09 a save without JavaScript on Prices comes back to the tab (message kept); X-rays' and the sheets' own as before",
       S["pp"]["code"] == 302 and "/finance/slips/proc?tab=prices&kind=proc&m=" in S["pp"]["loc"] and
       S["xp"]["loc"] == Sr["xp"]["loc"] and S["none"]["loc"] == Sr["none"]["loc"] and "/finance/clinic/sheets?kind=proc" in S["none"]["loc"]
       and "/finance/slips/xray?" in S["xp"]["loc"], json.dumps(S)[:400])
    ok("W10 JSON saves as before; a refused save, a duplicate, an X-ray added there (back to the procedure half); the sign-in redirect untouched",
       S["fetch"]["json"] and S["fetch"]["code"] == Sr["fetch"]["code"] and S["staff"]["code"] == Sr["staff"]["code"] == 403 and
       S["dup"]["code"] == Sr["dup"]["code"] == 302 and "/finance/slips/proc?tab=prices" in S["dup"]["loc"] and "c=bad" in S["dup"]["loc"]
       and "/finance/slips/proc?tab=prices&kind=proc" in S["xray_pp"]["loc"] and S["nologin"]["code"] == 302 and
       S["nologin"]["loc"].endswith("/portal/login?next=/finance/clinic/sheets/add") and S["nologin"]["loc"] == Sr["nologin"]["loc"],
       json.dumps(S)[:400])
    rm = N["manoj /finance/slips/proc?tab=room"]["html"]
    rn = N["manoj /finance/slips/proc?tab=room&ym=2026-11"]["html"]
    ok("W11 Procedure room: the card reads the Scan App's page in his browser (this month), the morning screen card, nothing summed here",
       N["manoj /finance/slips/proc?tab=room"]["code"] == 200 and "var ROOM='/scanapp/procroom',YM='2026-12'" in rm and
       "href='/scanapp/procroom/morning'" in rm and "id='pr-tiles'" in rm and "AbortController" in rm and "id='pr-h'" in rm and "Procedure room &mdash; December 2026" in rm and
       "YM='2026-11'" in rn and "<option value='2026-11' selected>" in rn)
    ok("W12 Procedure room: a month outside April 2026 .. today or not a month reads this month (nothing of it echoed)",
       "YM='2026-12'" in N["manoj /finance/slips/proc?tab=room&ym=2025-01"]["html"] and
       "YM='2026-12'" in N["manoj /finance/slips/proc?tab=room&ym=bad<x>"]["html"] and
       "bad<x>" not in N["manoj /finance/slips/proc?tab=room&ym=bad<x>"]["html"])
    ok("W13 an unknown tab opens List; healthz answers kit S1116; the mount said 'proc_place mounted S1116'",
       "class='on' href='/finance/slips/proc?tab=list'" in N["manoj /finance/slips/proc?tab=nonsense"]["html"] and
       '"kit":"S1116"' in N["manoj /finance/slips/proc/api/healthz"]["html"].replace(" ", "") and
       "proc_place mounted S1116" in fn["err"] and "NOT mounted" not in fn["err"], fn["err"][-300:])
    same = [k for k in ("manoj /finance/slips/xray?tab=list&m=2026-11", "manoj /finance/slips/xray?tab=prices&kind=xray",
                        "manoj /finance/slips/xray?tab=today", "manoj /finance/slips/xray?tab=film",
                        "manoj /finance/clinic/sheets?kind=proc", "manoj /finance/clinic/sheets?kind=xray")
            if not (N[k]["code"] == R[k]["code"] == 200 and md5(N[k]["html"]) == md5(R[k]["html"]))]
    ok("W14 untouched: the X-rays tabs and the sheets' own pages byte-equal to the live code's", not same, str(same))
    x, xr = N["manoj /finance/slips/lists/proc.xlsx?m=2026-11"], R["manoj /finance/slips/lists/proc.xlsx?m=2026-11"]
    ok("W15 the Excel answers as before (200, not redirected)", x["code"] == xr["code"] == 200 and not x["loc"])
    mt = [t for t in pn["manoj"]["tiles"] if t[1] == "Procedures"]
    mr = [t for t in pr["manoj"]["tiles"] if t[1] == "Procedures"]
    ok("W16 portal: his Procedures tile opens /finance/slips/proc and reads the mock-up's line",
       len(mt) == 1 and mt[0][0] == "/finance/slips/proc" and _html.unescape(mt[0][2]) == "List · prices & consumables · procedure room"
       and len(mr) == 1 and mr[0][0] == "/finance/slips/lists/proc", "%s / ref %s" % (mt, mr))
    oth = [t for t in pn["manoj"]["tiles"] if t[1] != "Procedures"] == [t for t in pr["manoj"]["tiles"] if t[1] != "Procedures"]
    ok("W17 portal: every other tile of his the same; Dr Bhawna's and every staff home byte-equal to the live code's",
       oth and all(pn[u]["md5"] == pr[u]["md5"] and pn[u]["code"] == pr[u]["code"] == 200 for u, _r in USERS if u != "manoj"))
    f = pn.get("_fault") or {}
    ft = [t for t in f.get("tiles", []) if t[1] == "Procedures"]
    ok("W18 portal: a fault in the S1116 map -> the home as S1110 draws it (200, the old address)",
       f.get("code") == 200 and len(ft) == 1 and ft[0][0] == "/finance/slips/lists/proc", str(f)[:200])
    print("RESULT S1116 %d/%d" % (sum(RESULTS), len(RESULTS)))
    return 0 if all(RESULTS) else 1


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--portal":
        portal_half(sys.argv[2], sys.argv[3], sys.argv[4])
    elif len(sys.argv) > 1 and sys.argv[1] == "--finance":
        finance_half(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5])
    elif len(sys.argv) == 5:
        sys.exit(main(*sys.argv[1:]))
    else:
        sys.exit(__doc__)

#!/usr/bin/env python3
"""walk_s1110.py -- kit S1110_PATIENTS_FOLDER (the parent, S622). usage: walk_s1110.py <new root> <ref root> <database copy> <scratch>
A root holds portal/ (portal.py, tile_grants.json, its modules), finance/ (the finance modules and pages) and wa/. <ref root> is the code as
it is live (the FROM); <new root> is it with the kit's files put in. Each half runs in its own process: the REAL portal (Flask test client,
a made-up user store and signing key in the scratch dir, made-up passwords) and the REAL slips + records modules mounted on a test Flask
app over a COPY of the database (the clock pinned). Nothing of the clinic is written; no network.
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

KDIR = os.path.dirname(os.path.abspath(__file__))
NOW = "2026-12-05T18:30:00"
S1022 = '<script src="/finance/checks/bar.js" defer></script>'   # the staff bar's tag (check_screens S1022): on every /finance page
#                                                                 but the photos page; for his login its door answers 'no bar'.
WANT = [("/finance/slips/xray", "X-rays"), ("/finance/slips/lists/proc", "Procedures"), ("/finance/records", "Patient records"),
        ("/finance/slips/deskplace", "Slip desk"), ("/portal/booking", "Online booking"), ("/portal/vitals", "Vitals &amp; Plan")]
USERS = (("manoj", "doctor"), ("bhawna", "doctor"), ("shavez", "staff"), ("alisha", "staff"), ("shivani", "staff"),
         ("darpan", "manager"), ("amir", "staff"), ("reception", "staff"))
TILE_RE = re.compile(r'<a class="tile" href="([^"]+)"[^>]*>\s*<div class="ic">[^<]*</div>\s*<div class="tx"><div class="nm">([^<]*)</div>')
PANEL_RE = re.compile(r'<div class="gpanel" id="g-([a-z0-9-]+)"')
GDS_RE = re.compile(r'<div class="gph"><span class="ic">[^<]*</span><div><div class="nm">([^<]*)</div><div class="ds">([^<]*)</div>')


def md5(s):
    return hashlib.md5(s.encode("utf-8")).hexdigest()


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
    try:
        CU.add_role(us, "staff")
    except ValueError:
        pass
    for u, r in USERS:
        try:
            CU.add_role(us, r)
        except ValueError:
            pass
        CU.add_user(us, u, r, "walk-%s-%s" % (u, secrets.token_hex(3)) if False else "walkpw-" + u)
    import portal as PO  # noqa: PLC0415
    if os.path.abspath(PO.STORE) != os.path.abspath(us):
        sys.exit("REFUSED: the portal did not take the walk's own user store")
    PO.app.testing = True
    res = {}
    toks = {}
    for i, (u, _r) in enumerate(USERS):
        c = PO.app.test_client()
        r = c.post("/portal/login", data={"user": u, "password": "walkpw-" + u}, headers={"X-Forwarded-For": "203.0.113.%d" % (i + 1)})
        t = [m.group(1) for v in r.headers.getlist("Set-Cookie") for m in [re.match(r"clinic_sso=([^;]+);", v)] if m and m.group(1)]
        toks[u] = t[0] if t else ""

    def home(u, q=""):
        k = PO.app.test_client()
        k.set_cookie("clinic_sso", toks[u])
        r = k.get("/portal" + q)
        return r.status_code, r.get_data(as_text=True), r.headers.get("Location") or ""

    def parse(h):
        panels = {}
        starts = [(m.start(), m.group(1)) for m in PANEL_RE.finditer(h)]
        for j, (s, slug) in enumerate(starts):
            e = starts[j + 1][0] if j + 1 < len(starts) else len(h)
            panels[slug] = TILE_RE.findall(h[s:e])
        return panels, TILE_RE.findall(h), dict(GDS_RE.findall(h))

    for u, _r in USERS:
        code, h, loc = home(u, "?all=1")
        p, flat, gds = parse(h)
        res[u] = {"code": code, "loc": loc, "md5": md5(re.sub(r'value="[0-9a-f]{16,}"', "", h)), "panels": p, "flat": flat, "gds": gds}
    extra = {}
    if hasattr(PO, "S1110_LABEL_EN"):
        keep = PO.TILE_GRANTS_FILE
        PO.TILE_GRANTS_FILE = os.path.join(scr, "no_such_grants.json")
        code, h, _l = home("manoj")
        p, flat, _g = parse(h)
        extra["lost_grants"] = {"code": code, "slip": ("/finance/slips/deskplace", "Slip desk") in flat,
                                "dups": [n for n in set(n for _u, n in flat) if sum(1 for _x, m in flat if m == n) > 1]}
        PO.TILE_GRANTS_FILE = keep
        PO._GRANTS_CACHE["mtime"] = None
        was = PO.S1110_LABEL_EN
        PO.S1110_LABEL_EN = None                          # a fault inside the S1110 map
        code, h, _l = home("manoj")
        p, flat, _g = parse(h)
        extra["fault"] = {"code": code, "names": sorted(set(n for _u, n in flat))}
        PO.S1110_LABEL_EN = was
        extra["label_en"] = dict(was)
    res["_extra"] = extra
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(res, fh)


# ------------------------------------------------------------------------------------------------ the finance half (its own process)
def finance_half(root, dbsrc, scr, out):
    os.makedirs(scr, exist_ok=True)
    db = os.path.join(scr, "walk.db")
    if os.path.exists(db):
        os.remove(db)
    src, dst = sqlite3.connect("file:%s?mode=ro" % dbsrc, uri=True), sqlite3.connect(db)
    src.backup(dst)                                       # a consistent copy; the copy is the only database touched
    src.close()
    dst.close()
    os.environ.update({"TZ": "Asia/Kolkata", "SLIP_NOW": NOW, "RECORDS_NOW": NOW})
    sys.path.insert(0, os.path.join(root, "finance"))
    import io  # noqa: PLC0415
    err = io.StringIO()
    real_err = sys.stderr
    sys.stderr = err
    from flask import Flask, g, jsonify, request  # noqa: PLC0415
    app = Flask("walk_s1110")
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

    def require(*roles, unit="medical"):
        u = request.headers.get("X-User", "")
        have = {r["role"] for r in getdb().execute("SELECT role FROM unit_role WHERE unit=? AND username=? AND active=1", (unit, u))}
        if not have.intersection(roles):
            return None, (jsonify(ok=False, error="not_permitted"), 403)
        return {"user": u, "role": "doctor" if u in ("manoj", "bhawna") else "staff", "roles": sorted(have)}, None

    def audit(*_a, **_k):
        return None

    import slip_log  # noqa: PLC0415
    import records  # noqa: PLC0415
    slip_log.init(app, getdb, require, audit, unit="slips")
    records.init(app, getdb, require, audit, unit="records")
    c = app.test_client()

    def get(u, p):
        r = c.get(p, headers={"X-User": u})
        return r.status_code, r.get_data(as_text=True)

    res = {"rules": sorted(r.rule for r in app.url_map.iter_rules() if "deskplace" in r.rule)}
    for u, p in (("manoj", "/finance/slips/desk"), ("shavez", "/finance/slips/desk"), ("manoj", "/finance/slips/desk?day=2026-12-04"),
                 ("manoj", "/finance/records/xray-check"), ("shavez", "/finance/checks"), ("manoj", "/finance/slips/pending")):
        code, h = get(u, p)
        res["page %s %s" % (u, p)] = {"code": code, "md5": md5(h), "html": h if u == "manoj" else ""}
    for u, p in (("manoj", "/finance/slips/deskplace"), ("manoj", "/finance/slips/deskplace?desk=check"),
                 ("manoj", "/finance/slips/deskplace?desk=nonsense"), ("manoj", "/finance/slips/deskplace?day=2026-12-04"),
                 ("shavez", "/finance/slips/deskplace"), ("bhawna", "/finance/slips/deskplace"), ("alisha", "/finance/slips/deskplace"),
                 ("manoj", "/finance/slips/deskplace/api/healthz")):
        code, h = get(u, p)
        res["place %s %s" % (u, p)] = {"code": code, "html": h}
    dp = sys.modules.get("desk_place")
    res["heads"] = {k: dp._head(k) for k in ("slips", "check")} if dp else {}
    res["css"] = dp._HEAD_CSS if dp else ""
    sys.stderr = real_err
    res["stderr"] = err.getvalue()
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(res, fh)


# ------------------------------------------------------------------------------------------------ the walk
def run_half(kind, root, dbsrc, scr):
    out = os.path.join(scr, "%s.json" % kind)
    exe = os.environ.get("WALK_FIN_PY") if kind == "finance" else None   # the finance half under the service's own python
    args = [exe or sys.executable, "-B", os.path.abspath(__file__), "--" + kind, root] + ([dbsrc] if kind == "finance" else []) + [scr, out]
    p = subprocess.run(args, capture_output=True, text=True, timeout=600, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
    if p.returncode != 0 or not os.path.exists(out):
        print("HALF %s on %s FAILED: %s" % (kind, root, (p.stderr or p.stdout)[-600:]))
        return None
    return json.load(open(out, encoding="utf-8"))


def main(new, ref, dbsrc, scr):
    sys.path.insert(0, KDIR)
    import make_s1110 as MK  # noqa: PLC0415
    os.makedirs(scr, exist_ok=True)
    res = []

    def ok(name, cond):
        res.append(bool(cond))
        print(("PASS " if cond else "FAIL ") + name)

    PN, PR = run_half("portal", new, None, os.path.join(scr, "pn")), run_half("portal", ref, None, os.path.join(scr, "pr"))
    FN, FR = run_half("finance", new, dbsrc, os.path.join(scr, "fn")), run_half("finance", ref, dbsrc, os.path.join(scr, "fr"))
    if not (PN and PR and FN and FR):
        ok("W00 every half ran", False)
        print("RESULT S1110 %d/%d" % (sum(res), 15))
        return
    lab = PN["_extra"].get("label_en") or {}
    mn, mr = PN["manoj"], PR["manoj"]
    ok("W01 portal: his Patients folder is the six, in order", [tuple(x) for x in mn["panels"].get("patients", [])] == WANT)
    ok("W02 portal: Slip desk opens /finance/slips/deskplace; nobody else is shown it",
       ("/finance/slips/deskplace", "Slip desk") in [tuple(x) for x in mn["flat"]]
       and not any(h == "/finance/slips/deskplace" for u, _r in USERS if u != "manoj" for h, _n in PN[u]["flat"]))
    oth = sorted(set(mn["panels"]) | set(mr["panels"]))
    ok("W03 portal: his other folders hold the same pages in the same order", all(
        [h for h, _n in mn["panels"].get(s, [])] == [h for h, _n in mr["panels"].get(s, [])] for s in oth if s != "patients"))
    un = _html.unescape
    ren = all([lab.get(un(n), un(n)) for _h, n in mr["panels"].get(s, [])] == [un(n) for _h, n in mn["panels"].get(s, [])]
              for s in oth if s != "patients")
    ok("W04 portal: every name on his home in English (the map applied; no mapped name left)",
       ren and lab and not any(un(n) in lab for _h, n in mn["flat"]))
    ok("W05 portal: the Patients line in English; every other folder's line as it was",
       mn["gds"].get("Patients") == "X-rays · procedures · records · slip desk · check"
       and all(mn["gds"].get(k) == v for k, v in mr["gds"].items() if k != "Patients"))
    ok("W06 portal: Dr Bhawna's and every staff home byte-equal to the live code's",
       all(PN[u]["md5"] == PR[u]["md5"] and PN[u]["code"] == PR[u]["code"] for u, _r in USERS if u != "manoj"))
    ok("W07 portal: a lost grants file still shows him the Slip desk, and no name twice (the fallback dicts)",
       PN["_extra"].get("lost_grants", {}).get("code") == 200 and PN["_extra"]["lost_grants"].get("slip")
       and not PN["_extra"]["lost_grants"].get("dups"))
    ok("W08 portal: a fault in the S1110 map -> the home as before (200, the internal names)",
       PN["_extra"].get("fault", {}).get("code") == 200 and "Slip desk" in PN["_extra"]["fault"].get("names", []))
    pl = FN.get("place manoj /finance/slips/deskplace", {})
    desk = FN.get("page manoj /finance/slips/desk", {}).get("html", "")
    mm = lambda h: (re.search(r"<main>.*?</main>", h, re.S) or [None])  # noqa: E731
    dm, pm = mm(desk), mm(pl.get("html", ""))
    ok("W09 finance: Slips tab 200 under the header, the desk's own body byte-equal (its Check karein links as they were), its title Slips",
       pl.get("code") == 200 and FN["heads"].get("slips", "@") in pl["html"] and dm[0] and pm[0] and dm[0] == pm[0]
       and '<h1 id="ttl">Slips</h1>' in pl["html"])
    pc = FN.get("place manoj /finance/slips/deskplace?desk=check", {})
    own = FN.get("page manoj /finance/records/xray-check", {}).get("html", "")
    body = lambda h: h[h.find("<body"):] if "<body" in h else "@"  # noqa: E731
    ok("W10 finance: Check tab 200, his photos & lab reports page byte-equal under the header (the staff bar tag aside)",
       pc.get("code") == 200 and FN["heads"].get("check", "@") in pc.get("html", "")
       and body(pc["html"].replace(FN["heads"]["check"], "", 1).replace(S1022, "", 1)) == body(own) and own)
    ok("W11 finance: every other login refused (403)",
       all(FN.get("place %s /finance/slips/deskplace" % u, {}).get("code") == 403 for u in ("shavez", "bhawna", "alisha")))
    pd = FN.get("place manoj /finance/slips/deskplace?day=2026-12-04", {}).get("html", "")
    pz = FN.get("place manoj /finance/slips/deskplace?desk=nonsense", {}).get("html", "")
    dd = FN.get("page manoj /finance/slips/desk?day=2026-12-04", {}).get("html", "")
    ok("W12 finance: the desk's ?day= passes through; an unknown tab opens Slips",
       '"day": "2026-12-04"' in pd and '"day": "2026-12-04"' in dd and FN["heads"]["slips"] in pz)
    same = all(FN.get(k, {}).get("md5") == FR.get(k, {}).get("md5") and FN.get(k, {}).get("code") == 200
               for k in FR if k.startswith("page "))
    ok("W13 finance: the desk, his photos page, Check karein and Reports pending byte-equal to the live code's", same)
    hz = FN.get("place manoj /finance/slips/deskplace/api/healthz", {})
    ok("W14 finance: the page mounted by the desk, healthz S1110, nothing 'NOT mounted'",
       hz.get("code") == 200 and '"kit":"S1110"' in hz.get("html", "").replace(" ", "") and "NOT mounted" not in FN.get("stderr", "@") and "desk_place mounted S1110" in FN.get("stderr", "")
       and FN.get("rules") and not FR.get("rules"))
    rd = lambda r, p: open(os.path.join(r, p), encoding="utf-8", newline="").read()  # noqa: E731
    try:
        fp, np_ = rd(ref, "portal/portal.py"), rd(new, "portal/portal.py")
        fd, nd = rd(ref, "finance/parchi_desk.py"), rd(new, "finance/parchi_desk.py")
        fg, ng = rd(ref, "portal/tile_grants.json"), rd(new, "portal/tile_grants.json")
        files = (np_ == MK.make_portal(fp) and nd == MK.make_desk(fd) and ng == MK.make_grants(fg))
    except SystemExit:
        files = False
    ok("W15 files: portal.py and parchi_desk.py = the live bytes + one block; tile_grants.json = v51 by the rule", files)
    print("RESULT S1110 %d/%d" % (sum(res), len(res)))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--portal":
        portal_half(sys.argv[2], sys.argv[3], sys.argv[4])
    elif len(sys.argv) > 1 and sys.argv[1] == "--finance":
        finance_half(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5])
    else:
        main(*sys.argv[1:5])

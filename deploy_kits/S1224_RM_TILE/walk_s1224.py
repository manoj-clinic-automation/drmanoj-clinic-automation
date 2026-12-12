#!/usr/bin/env python3
"""walk_s1224.py -- kit S1224_RM_TILE (Scan App S676, 12-Dec-2026; the parent's files). usage: walk_s1224.py <new root> <ref root> <scratch>
A root holds portal/ (portal.py, tile_grants.json, its modules) and wa/. <ref root> is the code as it is live (the FROM); <new root> is it
with the kit's two files put in. Each root runs in its own process: the REAL portal (Flask test client, a made-up user store and signing
key in the scratch dir, made-up passwords, a made-up assets.db holding only the switch rm.quick_on); every login's home is drawn and
compared. No clinic database, no network, nothing of the clinic.
The control: the same walk with <new root> = the live code must go RED."""
import hashlib
import json
import os
import re
import secrets
import sqlite3
import subprocess
import sys

USERS = (("manoj", "doctor"), ("bhawna", "doctor"), ("shavez", "staff"), ("alisha", "staff"), ("shivani", "staff"),
         ("darpan", "manager"), ("amir", "staff"), ("reception", "staff"), ("bhati", "staff"))
TILE_RE = re.compile(r'<a class="tile" href="([^"]+)"[^>]*>\s*<div class="ic">[^<]*</div>\s*<div class="tx"><div class="nm">([^<]*)</div>')
PANEL_RE = re.compile(r'<div class="gpanel" id="g-([a-z0-9-]+)"')
GDS_RE = re.compile(r'<div class="gph"><span class="ic">[^<]*</span><div><div class="nm">([^<]*)</div><div class="ds">([^<]*)</div>')
SECT_RE = re.compile(r'<(?:h2|div) class="(?:sec|sh|gh)[^"]*"[^>]*>([^<]*)<')
URL = "/scanapp/rm/log"
NM = "Repair &amp; maintenance"
JS_RE = re.compile(r"<script>/\* S1224 \*/.*?</script>", re.S)


def md5(s):
    return hashlib.md5(s.encode("utf-8")).hexdigest()


def set_quick(dbp, val):
    c = sqlite3.connect(dbp)
    c.execute("CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT)")
    if val is None:
        c.execute("DELETE FROM settings WHERE key='rm.quick_on'")
    else:
        c.execute("INSERT OR REPLACE INTO settings(key, value) VALUES('rm.quick_on', ?)", (val,))
    c.commit()
    c.close()


def portal_half(root, scr, out):
    os.makedirs(scr, exist_ok=True)
    for bad in ("portal_config.py", "clinic_users.json", "signin_log.db"):
        if os.path.exists(os.path.join(root, "portal", bad)):
            sys.exit("REFUSED: portal/%s is in the walk folder" % bad)
    us = os.path.join(scr, "u.json")
    adb = os.path.join(scr, "assets.db")
    for p in (us, os.path.join(scr, "s.db"), adb):
        if os.path.exists(p):
            os.remove(p)
    set_quick(adb, None)
    os.environ.update({"CLINIC_USERS_FILE": us, "SIGNIN_LOG_DB": os.path.join(scr, "s.db"),
                       "CLINIC_SSO_SECRET": "walk-" + secrets.token_hex(8), "S1224_ASSETS_DB": adb,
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
    import io  # noqa: PLC0415
    err = io.StringIO()
    real = sys.stderr
    sys.stderr = err
    import portal as PO  # noqa: PLC0415
    sys.stderr = real
    if os.path.abspath(PO.STORE) != os.path.abspath(us):
        sys.exit("REFUSED: the portal did not take the walk's own user store")
    PO.app.testing = True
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
        return r.status_code, r.get_data(as_text=True)

    def parse(h):
        panels = {}
        starts = [(m.start(), m.group(1)) for m in PANEL_RE.finditer(h)]
        for j, (s, slug) in enumerate(starts):
            e = starts[j + 1][0] if j + 1 < len(starts) else len(h)
            panels[slug] = TILE_RE.findall(h[s:e])
        return panels, TILE_RE.findall(h), dict(GDS_RE.findall(h))

    def norm(h):
        return re.sub(r'value="[0-9a-f]{16,}"', "", h)

    res = {"_err": err.getvalue()[-400:]}
    for state in ("absent", "off", "on"):
        set_quick(adb, None if state == "absent" else state)
        res[state] = {}
        for u, _r in USERS:
            code, h = home(u, "?all=1")
            p, flat, gds = parse(h)
            res[state][u] = {"code": code, "tok": bool(toks[u]), "md5": md5(norm(h)), "md5_nojs": md5(JS_RE.sub("", norm(h))),
                             "panels": p, "flat": flat, "gds": gds, "blob": h.count('href="%s"' % URL), "js": len(JS_RE.findall(h))}
    keep_db = PO.S1224_ASSETS_DB if hasattr(PO, "S1224_ASSETS_DB") else None
    if keep_db:
        PO.S1224_ASSETS_DB = os.path.join(scr, "no_such_assets.db")
    _c, h = home("shavez")
    _c2, hm = home("manoj")
    res["_nodb"] = {"shavez": h.count('href="%s"' % URL), "manoj": hm.count('href="%s"' % URL)}
    if keep_db:
        PO.S1224_ASSETS_DB = keep_db
    set_quick(adb, "on")
    keep = PO.TILE_GRANTS_FILE
    PO.TILE_GRANTS_FILE = os.path.join(scr, "no_such_grants.json")
    lost = {}
    for u in ("manoj", "shavez", "bhawna"):
        code, h = home(u)
        _p, flat, _g = parse(h)
        lost[u] = {"code": code, "rm": [x for x in flat if x[0] == URL],
                   "dups": sorted(n for n in set(n for _u, n in flat) if sum(1 for _x, m in flat if m == n) > 1)}
    res["_lost"] = lost
    PO.TILE_GRANTS_FILE = keep
    PO._GRANTS_CACHE["mtime"] = None
    res["_names"] = sorted(t["name"] for t in PO.TILES)
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(res, fh)


def run_half(root, scr, tag):
    out = os.path.join(scr, "res_%s.json" % tag)
    p = subprocess.run([sys.executable, "-B", os.path.abspath(__file__), "--half", root, os.path.join(scr, tag), out],
                       capture_output=True, text=True, timeout=600, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
    if p.returncode != 0 or not os.path.exists(out):
        print("HALF %s failed: %s" % (tag, (p.stderr or p.stdout)[-600:]))
        return None
    return json.load(open(out, encoding="utf-8"))


def main(new, ref, scr):
    N, R = run_half(new, scr, "new"), run_half(ref, scr, "ref")
    res = []

    def check(name, cond, why=""):
        res.append(bool(cond))
        print("%s %s %s" % ("PASS" if cond else "FAIL", name, why if not cond else ""))

    if not N or not R:
        check("W00 both portals drew", False)
        print("RESULT S1224 0/14")
        return
    check("W00 every login signed in and drew its home (both, switch absent / off / on)",
          all(N[s][u]["code"] == 200 and N[s][u]["tok"] and R[s][u]["code"] == 200 for s in ("absent", "off", "on") for u, _r in USERS))
    for s in ("absent", "off", "on"):
        m = N[s]["manoj"]
        rm = [x for x in m["flat"] if x[0] == URL]
        if not (len(rm) == 1 and rm[0][1] == NM and m["panels"].get("assets-papers", [])[-1:] == [[URL, NM]]):
            break
    check("W01 manoj: one 'Repair & maintenance' tile opening the quick log, last in his Assets & papers folder -- whatever the switch",
          len(rm) == 1 and rm[0][1] == NM and m["panels"].get("assets-papers", [])[-1:] == [[URL, NM]], "%s %s" % (s, rm))
    gd = N["on"]["manoj"]["gds"].get("Assets &amp; papers") or N["on"]["manoj"]["gds"].get("Assets & papers") or ""
    check("W02 ...his folder's line names repairs (vehicles kept)", gd.endswith("vehicles · repairs"), gd)
    check("W03 shavez, the quick log OFF or never set: no tile, his home as today's apart from the inert script",
          all(N[s]["shavez"]["blob"] == 0 and N[s]["shavez"]["md5_nojs"] == R[s]["shavez"]["md5"] for s in ("absent", "off")),
          str([(s, N[s]["shavez"]["blob"]) for s in ("absent", "off")]))
    sh = N["on"]["shavez"]
    srm = [x for x in sh["flat"] if x[0] == URL]
    others_sh = [x for x in sh["flat"] if x[0] != URL]
    check("W04 shavez, the quick log ON: the tile once; every other tile of his as it was (names, addresses, order)",
          len(srm) == 1 and srm[0][1] == NM and others_sh == R["on"]["shavez"]["flat"], "%s %d/%d" % (srm, len(others_sh), len(R["on"]["shavez"]["flat"])))
    others = [u for u, _r in USERS if u not in ("manoj", "shavez")]
    check("W05 no other login has it (bhawna the other doctor and darpan the manager included), switch on or off",
          all(N[s][u]["blob"] == 0 for s in ("off", "on") for u in others), ", ".join(u for u in others if N["on"][u]["blob"]))
    check("W06 every other login's home is today's apart from the one script (inert without the tile)",
          all(N[s][u]["md5_nojs"] == R[s][u]["md5"] for s in ("off", "on") for u in others),
          ", ".join(u for u in others if N["on"][u]["md5_nojs"] != R["on"][u]["md5"]))
    before = R["on"]["manoj"]["flat"]
    after = [x for x in N["on"]["manoj"]["flat"] if x[0] != URL]
    check("W07 his other tiles as they were (names, addresses, order)", before == after, "%d/%d" % (len(before), len(after)))
    check("W08 his other folders as they were", {k: v for k, v in N["on"]["manoj"]["panels"].items() if k != "assets-papers"}
          == {k: v for k, v in R["on"]["manoj"]["panels"].items() if k != "assets-papers"})
    L = N["_lost"]
    check("W09 a lost grants file: manoj and shavez (ON) still have it, nothing doubled; bhawna still not",
          len(L["manoj"]["rm"]) == 1 and len(L["shavez"]["rm"]) == 1 and not L["manoj"]["dups"] and not L["shavez"]["dups"]
          and not L["bhawna"]["rm"] and all(L[u]["code"] == 200 for u in L), json.dumps(L)[:200])
    check("W10 the Scan App's database unreadable: shavez not drawn, manoj still", N["_nodb"] == {"shavez": 0, "manoj": 1}, str(N["_nodb"]))
    check("W11 the home carries the tile's script once (its line + 'Open the full R&M page')", N["on"]["manoj"]["js"] == 1 and R["on"]["manoj"]["js"] == 0)
    check("W12 one tile of that name in the portal; the portal started without a word on stderr about S1224",
          N["_names"].count("Repair & maintenance") == 1 and R["_names"].count("Repair & maintenance") == 0 and "S1224" not in N["_err"], N["_err"][-120:])
    g = json.load(open(os.path.join(new, "portal", "tile_grants.json"), encoding="utf-8"))
    r = json.load(open(os.path.join(ref, "portal", "tile_grants.json"), encoding="utf-8"))
    rr = json.loads(json.dumps(r))
    for u in ("manoj", "shavez"):
        rr["users"][u]["extra"].append("Repair & maintenance")
    check("W13 tile_grants: v54, only manoj's and shavez's extra + the tile changed", g.get("version") == 54 and
          {k: v for k, v in g.items() if k not in ("version", "_note")} == {k: v for k, v in rr.items() if k not in ("version", "_note")})
    print("RESULT S1224 %d/%d" % (sum(res), len(res)))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--half":
        portal_half(sys.argv[2], sys.argv[3], sys.argv[4])
    else:
        main(sys.argv[1], sys.argv[2], sys.argv[3])

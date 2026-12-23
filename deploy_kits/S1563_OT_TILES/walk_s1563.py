#!/usr/bin/env python3
"""walk_s1563.py -- kit S1563_OT_TILES (the Scan App S745, 23-Dec-2026; the parent's portal.py). usage: walk_s1563.py <new root> <ref root> <scratch>
A root holds portal/ (portal.py, tile_grants.json, its modules) and wa/. <ref root> is the code as it is live (the FROM); <new root> is it
with the kit's portal.py put in. Each root runs in its own process: the REAL portal (Flask test client, a made-up user store and signing
key in the scratch dir, made-up passwords, a made-up assets.db holding only the two switches and the two people lists); every login's
home is drawn and compared. No clinic database, no network, nothing of the clinic.
The control: the same walk with <new root> = the live code must go RED. Prints 'RESULT S1563 <green>/<all>'; exit 0 = all green."""
import hashlib, json, os, re, secrets, sqlite3, subprocess, sys

USERS = (("manoj", "doctor"), ("bhawna", "doctor"), ("shavez", "staff"), ("awdhesh", "staff"), ("bhati", "staff"),
         ("darpan", "manager"), ("alisha", "staff"), ("ramesh", "staff"))
TILE_RE = re.compile(r'<a class="tile" href="([^"]+)"[^>]*>\s*<div class="ic">[^<]*</div>\s*<div class="tx"><div class="nm">([^<]*)</div>')
PANEL_RE = re.compile(r'<div class="gpanel" id="g-([a-z0-9-]+)"')
OT = ("OT drums", "OT store")
TOTAL = 14


def md5(s):
    return hashlib.md5(s.encode("utf-8")).hexdigest()


def set_db(dbp, state):
    if os.path.exists(dbp):
        os.remove(dbp)
    if state == "absent":
        return
    c = sqlite3.connect(dbp)
    c.execute("CREATE TABLE settings(key TEXT PRIMARY KEY, value TEXT)")
    if state == "notables":
        c.execute("INSERT INTO settings VALUES('otd.on','on'),('ots.on','on')")
    else:
        for t in ("otd_people", "ots_people"):
            c.execute("CREATE TABLE %s(username TEXT PRIMARY KEY, display TEXT, active INTEGER DEFAULT 1, added_at TEXT, added_by TEXT)" % t)
        c.execute("INSERT INTO otd_people(username, display) VALUES('awdhesh','Awdhesh')")
        c.execute("INSERT INTO ots_people(username, display) VALUES('awdhesh','Awdhesh'),('bhati','Bhati')")
        c.execute("INSERT INTO ots_people(username, display, active) VALUES('alisha','Alisha',0)")
        v = "on" if state in ("on", "ramesh") else "off"
        c.execute("INSERT INTO settings VALUES('otd.on',?),('ots.on',?)", (v, v))
        if state == "ramesh":
            c.execute("INSERT INTO otd_people(username, display) VALUES('ramesh','Ramesh')")
    c.commit(); c.close()


def portal_half(root, scr, out):
    os.makedirs(scr, exist_ok=True)
    for bad in ("portal_config.py", "clinic_users.json", "signin_log.db"):
        if os.path.exists(os.path.join(root, "portal", bad)):
            sys.exit("REFUSED: portal/%s is in the walk folder" % bad)
    us = os.path.join(scr, "u.json"); adb = os.path.join(scr, "assets.db")
    for p in (us, os.path.join(scr, "s.db")):
        if os.path.exists(p):
            os.remove(p)
    os.environ.update({"CLINIC_USERS_FILE": us, "SIGNIN_LOG_DB": os.path.join(scr, "s.db"),
                       "CLINIC_SSO_SECRET": "walk-" + secrets.token_hex(8), "S1563_ASSETS_DB": adb,
                       "S1224_ASSETS_DB": os.path.join(scr, "rm.db"),
                       "TILE_GRANTS_FILE": os.path.join(root, "portal", "tile_grants.json")})
    sys.path.insert(0, os.path.join(root, "wa")); sys.path.insert(0, os.path.join(root, "portal"))
    import clinic_users as CU  # noqa: PLC0415
    for u, r in USERS:
        try:
            CU.add_role(us, r)
        except ValueError:
            pass
        CU.add_user(us, u, r, "walkpw-" + u)
    import io  # noqa: PLC0415
    err = io.StringIO(); real = sys.stderr; sys.stderr = err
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

    def home(u, follow=True):
        k = PO.app.test_client(); k.set_cookie("clinic_sso", toks[u])
        r = k.get("/portal?tiles=1&all=1")
        if r.status_code == 302 and follow:
            loc = r.headers.get("Location", "")
            return r.status_code, "LOCATION " + loc
        return r.status_code, r.get_data(as_text=True)

    def panels(h):
        p = {}
        st = [(m.start(), m.group(1)) for m in PANEL_RE.finditer(h)]
        for j, (s, slug) in enumerate(st):
            e = st[j + 1][0] if j + 1 < len(st) else len(h)
            p[slug] = TILE_RE.findall(h[s:e])
        return p

    def norm(h):
        return re.sub(r'value="[0-9a-f]{16,}"', "", h)

    res = {"_err": err.getvalue()[-600:]}
    for state in ("absent", "off", "on", "ramesh", "notables"):
        set_db(adb, state)
        res[state] = {}
        for u, _r in USERS:
            code, h = home(u)
            res[state][u] = {"code": code, "tok": bool(toks[u]), "md5": md5(norm(h)), "flat": TILE_RE.findall(h), "panels": panels(h), "loc": h[:160] if code == 302 else "", "nowork": "s444nowork" in h}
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
        res.append(bool(cond)); print("%s %s %s" % ("PASS" if cond else "FAIL", name, why if not cond else ""))

    def ot(s, u):
        return [tuple(x) for x in N[s][u]["flat"] if x[1] in OT]

    def rest(D, s, u):
        return [tuple(x) for x in D[s][u]["flat"] if x[1] not in OT]

    if not N or not R:
        print("FAIL W00 both portals drew"); print("RESULT S1563 0/%d" % TOTAL); sys.exit(1)
    S = ("absent", "off", "on", "ramesh", "notables")
    check("W00 every login signed in and drew its home (both portals, every state)",
          all(N[s][u]["code"] == 200 and N[s][u]["tok"] and R[s][u]["code"] == 200 for s in S for u, _r in USERS))
    own = [("/scanapp/ot/drums/admin", "OT drums"), ("/scanapp/ot/store/admin", "OT store")]
    check("W01 manoj: both tiles, his own pages, in his Surgery folder -- whatever the switches or the database",
          all(ot(s, "manoj") == own and [tuple(x) for x in N[s]["manoj"]["panels"].get("surgery", [])[-2:]] == own for s in S),
          str([(s, ot(s, "manoj")) for s in S]))
    check("W02 manoj: every other tile of his as it was (names, addresses, order)", all(rest(N, s, "manoj") == rest(R, s, "manoj") for s in S))
    others = [u for u, _r in USERS if u != "manoj"]
    check("W03 switches OFF / never set: every other login's home byte for byte as today's",
          all(N[s][u]["md5"] == R[s][u]["md5"] for s in ("absent", "off") for u in others),
          ", ".join("%s/%s" % (s, u) for s in ("absent", "off") for u in others if N[s][u]["md5"] != R[s][u]["md5"]))
    st = [("/scanapp/ot/drums", "OT drums"), ("/scanapp/ot/store", "OT store")]
    check("W04 ON: shavez both tiles, the team's screens", ot("on", "shavez") == st, str(ot("on", "shavez")))
    check("W05 ON: awdhesh (on both lists) both tiles", ot("on", "awdhesh") == st, str(ot("on", "awdhesh")))
    check("W06 ON: bhati the store only (stock only, his word)", ot("on", "bhati") == st[1:], str(ot("on", "bhati")))
    check("W07 ON: alisha (removed from the list), darpan (a manager, not named), bhawna, ramesh: none",
          all(not ot("on", u) for u in ("alisha", "darpan", "bhawna", "ramesh")))
    check("W08 he adds ramesh to the drums: ramesh gets 'OT drums' alone", ot("ramesh", "ramesh") == st[:1], str(ot("ramesh", "ramesh")))
    check("W09 ON: everyone's other tiles as they were", all(rest(N, s, u) == rest(R, s, u) for s in ("on", "ramesh") for u in others))
    check("W10 the modules' lists absent (switches on): no tile for anyone but manoj and shavez (named)", all(not ot("notables", u) for u in others if u != "shavez"))
    nw = N["ramesh"]["ramesh"]
    check("W13 an OT-only login (ramesh) is not shown 'no work set'; before he was added, it was", not nw["nowork"] and N["on"]["ramesh"]["nowork"] == R["on"]["ramesh"]["nowork"])
    check("W11 no tile named OT in the portal's own list; nothing on stderr about S1563",
          not any(n in OT for n in N["_names"]) and "S1563" not in N["_err"], N["_err"][-200:])
    g = open(os.path.join(new, "portal", "tile_grants.json"), "rb").read(); r = open(os.path.join(ref, "portal", "tile_grants.json"), "rb").read()
    check("W12 tile_grants.json untouched", g == r)
    print("RESULT S1563 %d/%d" % (sum(res), len(res)))
    sys.exit(0 if all(res) and len(res) == TOTAL else 1)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--half":
        portal_half(sys.argv[2], sys.argv[3], sys.argv[4])
    else:
        main(sys.argv[1], sys.argv[2], sys.argv[3])

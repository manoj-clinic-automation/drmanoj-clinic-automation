#!/usr/bin/env python3
"""walk_s1730p.py -- kit S1730_EOD_RECEPTION (the Sanjeevni chat, S819, 30-Dec-2026; S1715's walk, its checks for the evening sheet tile). usage: walk_s1730p.py <new root> <ref root> <scratch>
A root holds portal/ (portal.py, tile_grants.json, its modules) and wa/. <ref root> is the code as it is live (the FROM); <new root> is it
with the kit's portal.py put in. Each root runs in its own process: the REAL portal (Flask test client, a made-up user store and signing
key in the scratch dir, made-up passwords, a made-up assets.db holding only the two switches and the two people lists); every login's
home is drawn and compared. No clinic database, no network, nothing of the clinic.
The control: the same walk with <new root> = the live code must go RED. Prints 'RESULT S1715P <green>/<all>'; exit 0 = all green."""
import hashlib, json, os, re, secrets, sqlite3, subprocess, sys

USERS = (("manoj", "doctor"), ("bhawna", "doctor"), ("shavez", "staff"), ("awdhesh", "staff"), ("bhati", "staff"),
         ("darpan", "manager"), ("alisha", "staff"), ("ramesh", "staff"), ("reception", "staff"), ("amir", "staff"), ("shivani", "staff"))
TILE_RE = re.compile(r'<a class="tile" href="([^"]+)"[^>]*>\s*<div class="ic">[^<]*</div>\s*<div class="tx"><div class="nm">([^<]*)</div>')
PANEL_RE = re.compile(r'<div class="gpanel" id="g-([a-z0-9-]+)"')
NEW = (("/finance/darpan/eod", "\u0926\u093f\u0928 \u0915\u093e \u0939\u093f\u0938\u093e\u092c"),)
WHO = ("darpan", "manoj")
NAMES = {n for _u, n in NEW}
TOTAL = 8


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
    if not N or not R:
        print("FAIL P00 both portals drew"); print("RESULT S1730P 0/%d" % TOTAL); sys.exit(1)
    S = ("absent", "off", "on", "ramesh", "notables")
    others = [u for u, _r in USERS if u not in WHO and u != "reception"]
    check("P00 every login signed in and drew its home (both portals, every state)",
          all(N[s][u]["code"] == 200 and N[s][u]["tok"] and R[s][u]["code"] == 200 for s in S for u, _r in USERS),
          str([(s, u, N[s][u]["code"], R[s][u]["code"]) for s in S for u, _r in USERS if N[s][u]["code"] != 200 or R[s][u]["code"] != 200][:4]))
    SANJ = ("Purchase orders", "Vaapsi Desk", "Kal ka hisaab", "Stock milaan")
    def after(D, s, u):
        f = [tuple(x) for x in D[s][u]["flat"]]
        return f[f.index(NEW[0]) - 1][1] if NEW[0] in f and f.index(NEW[0]) > 0 else None
    def pan(D, s, u):
        return [k for k, v in D[s][u]["panels"].items() if any(tuple(x) == NEW[0] for x in v)]
    check("P01 darpan: the tile once, right after his Sanjeevni tiles; manoj: once, in his Sanjeevni folder; every state",
          all([tuple(x) for x in N[s]["darpan"]["flat"]].count(NEW[0]) == 1 and after(N, s, "darpan") in SANJ for s in S)
          and all([tuple(x) for x in N[s]["manoj"]["flat"]].count(NEW[0]) == 1 and any(k.startswith("sanjeevni") for k in pan(N, s, "manoj")) for s in S),
          str([after(N, "on", "darpan"), pan(N, "on", "manoj"), list(N["on"]["manoj"]["panels"])[:12]]))
    check("P02 darpan and manoj: their homes otherwise as today", all([tuple(x) for x in N[s][u]["flat"] if tuple(x) != NEW[0]] ==
          [tuple(x) for x in R[s][u]["flat"] if tuple(x) != NEW[0]] for s in S for u in WHO))
    check("P03 manoj: the tile is new today (not on his live home)", not any(tuple(x) == NEW[0] for s in S for x in R[s]["manoj"]["flat"]))
    check("P07 reception: no tile (the reception mobile is used with personal logins, S1731); its home otherwise as today",
          all(NEW[0] not in [tuple(x) for x in N[s]["reception"]["flat"]] and [tuple(x) for x in N[s]["reception"]["flat"]] ==
              [tuple(x) for x in R[s]["reception"]["flat"] if tuple(x) != NEW[0]] for s in S))
    check("P04 every other login's home byte for byte as today's, every state", all(N[s][u]["md5"] == R[s][u]["md5"] for s in S for u in others),
          ", ".join("%s/%s" % (s, u) for s in S for u in others if N[s][u]["md5"] != R[s][u]["md5"]))
    check("P05 nothing on stderr about S1730", "S1730" not in N["_err"], N["_err"][-200:])
    g = open(os.path.join(new, "portal", "tile_grants.json"), "rb").read(); r = open(os.path.join(ref, "portal", "tile_grants.json"), "rb").read()
    check("P06 tile_grants.json untouched", g == r)
    print("RESULT S1730P %d/%d" % (sum(res), len(res)))
    sys.exit(0 if all(res) and len(res) == TOTAL else 1)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--half":
        portal_half(sys.argv[2], sys.argv[3], sys.argv[4])
    else:
        main(sys.argv[1], sys.argv[2], sys.argv[3])

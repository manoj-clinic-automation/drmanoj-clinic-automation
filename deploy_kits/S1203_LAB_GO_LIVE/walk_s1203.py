#!/usr/bin/env python3
"""walk_s1203.py -- kit S1203_LAB_GO_LIVE (NK Pathology, S664). usage: walk_s1203.py <new root> <ref root> <scratch>
A root holds portal/ (portal.py, tile_grants.json, its modules) and wa/. <ref root> is the code as it is live (the FROM); <new root> is it
with the kit's two files put in. Each root runs in its own process: the REAL portal (Flask test client, a made-up user store, signing key
and finance setting in the scratch dir, made-up passwords); every login's home is drawn and compared, with the lab switch on, off and
unreadable. No real database, no network, nothing of the clinic. The control: the same walk with <new root> = the live code goes RED."""
import hashlib
import json
import os
import re
import secrets
import sqlite3
import subprocess
import sys

USERS = (("manoj", "doctor"), ("bhawna", "doctor"), ("shavez", "staff"), ("alisha", "staff"), ("shivani", "staff"),
         ("darpan", "manager"), ("amir", "staff"), ("reception", "staff"), ("bhati", "staff"), ("sukhveer", "staff"),
         ("ranjit", "staff"))
LAB = ("ranjit", "sukhveer")
TILE_RE = re.compile(r'<a class="tile" href="([^"]+)"[^>]*>\s*<div class="ic">[^<]*</div>\s*<div class="tx"><div class="nm">([^<]*)</div>')
PANEL_RE = re.compile(r'<div class="gpanel" id="g-([a-z0-9-]+)"')
URL = "/finance/lab/subah"


def md5(s):
    return hashlib.md5(s.encode("utf-8")).hexdigest()


def setfin(path, v):
    c = sqlite3.connect(path)
    c.execute("CREATE TABLE IF NOT EXISTS setting (key TEXT PRIMARY KEY, value TEXT, note TEXT)")
    if v is None:
        c.execute("DELETE FROM setting WHERE key='lab.staff.on'")
    else:
        c.execute("INSERT OR REPLACE INTO setting VALUES ('lab.staff.on', ?, 'walk')", (v,))
    c.commit()
    c.close()


def portal_half(root, scr, out):
    os.makedirs(scr, exist_ok=True)
    for bad in ("portal_config.py", "clinic_users.json", "signin_log.db"):
        if os.path.exists(os.path.join(root, "portal", bad)):
            sys.exit("REFUSED: portal/%s is in the walk folder" % bad)
    us = os.path.join(scr, "u.json")
    fin = os.path.join(scr, "finance.db")
    for p in (us, os.path.join(scr, "s.db"), fin):
        if os.path.exists(p):
            os.remove(p)
    setfin(fin, "1")
    os.environ.update({"CLINIC_USERS_FILE": us, "SIGNIN_LOG_DB": os.path.join(scr, "s.db"),
                       "CLINIC_SSO_SECRET": "walk-" + secrets.token_hex(8), "S1203_FIN_DB": fin,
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

    def home(u, q="?all=1"):
        k = PO.app.test_client()
        k.set_cookie("clinic_sso", toks[u])
        r = k.get("/portal" + q)
        return r.status_code, r.get_data(as_text=True)

    def parse(h):
        panels = {}
        starts = [(m.start(), m.group(1)) for m in PANEL_RE.finditer(h)]
        for j, (s_, slug) in enumerate(starts):
            e = starts[j + 1][0] if j + 1 < len(starts) else len(h)
            panels[slug] = TILE_RE.findall(h[s_:e])
        return panels, TILE_RE.findall(h)

    def snap():
        d = {}
        for u, _r in USERS:
            code, h = home(u)
            p, flat = parse(h)
            d[u] = {"code": code, "tok": bool(toks[u]), "md5": md5(re.sub(r'value="[0-9a-f]{16,}"', "", h)), "panels": p,
                    "flat": flat, "blob": h.count(URL)}
        return d

    res = {"_err": err.getvalue()[-400:], "on": snap()}
    setfin(fin, "0")
    res["off"] = snap()
    os.remove(fin)
    res["gone"] = {u: home(u)[1].count(URL) for u in LAB}
    setfin(fin, "1")
    keep = PO.TILE_GRANTS_FILE
    PO.TILE_GRANTS_FILE = os.path.join(scr, "no_such_grants.json")
    res["_lost"] = {u: home(u)[1].count(URL) for u in LAB + ("bhawna", "manoj")}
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
        print("%s %s %s" % ("PASS" if cond else "FAIL", name, why))

    if not N or not R:
        check("W00 both portals drew", False)
        print("RESULT S1203 0/12")
        return
    On, Off, Ro = N["on"], N["off"], R["on"]
    check("W00 every login signed in and drew its home (both, switch on and off)",
          all(On[u]["code"] == 200 and On[u]["tok"] and Off[u]["code"] == 200 and Ro[u]["code"] == 200 for u, _r in USERS))
    lab = {u: [x for x in On[u]["flat"] if x[0] == URL] for u in LAB}
    check("W01 ranjit and sukhveer: one Lab tile each, opening the lab staff app", all(v == [[URL, "Lab"]] for v in lab.values()), str(lab))
    sf = [n for _u, n in On["sukhveer"]["flat"]]
    check("W02 ...in Patients: beside Report baaki for sukhveer, first for ranjit",
          "Report baaki" in sf and "Lab" in sf and sf.index("Lab") == sf.index("Report baaki") + 1
          and On["ranjit"]["flat"][:1] == [[URL, "Lab"]],
          str({u: [n for _x, n in On[u]["flat"]] for u in LAB}))
    others = [u for u, _r in USERS if u not in LAB]
    check("W03 no other login has it (the doctors included)", all(On[u]["blob"] == 0 for u in others),
          ", ".join(u for u in others if On[u]["blob"]))
    check("W04 every other login's home is byte-equal to today's", all(On[u]["md5"] == Ro[u]["md5"] for u in others),
          ", ".join(u for u in others if On[u]["md5"] != Ro[u]["md5"]))
    check("W05 sukhveer's other tiles as they were (names, addresses, order)",
          [x for x in On["sukhveer"]["flat"] if x[0] != URL] == Ro["sukhveer"]["flat"],
          "%d/%d" % (len(On["sukhveer"]["flat"]), len(Ro["sukhveer"]["flat"])))
    rn = set(n for _u, n in On["ranjit"]["flat"])
    sn = set(n for _u, n in On["sukhveer"]["flat"])
    check("W06 ranjit's home: the lab staff's (sukhveer's, without his Report baaki grant) -- no Attendance, no Staff Register",
          rn and rn <= sn and "Attendance" not in rn and "Staff Register" not in rn, str(sorted(rn ^ sn)))
    check("W07 switch OFF: no Lab tile anywhere; every home byte-equal to today's",
          all(Off[u]["blob"] == 0 for u, _r in USERS) and all(Off[u]["md5"] == Ro[u]["md5"] for u, _r in USERS),
          ", ".join(u for u, _r in USERS if Off[u]["md5"] != Ro[u]["md5"]))
    check("W08 the finance setting unreadable: not drawn (fail closed)", all(v == 0 for v in N["gone"].values()), str(N["gone"]))
    check("W09 a lost grants file: ranjit and sukhveer still have it, the doctors not", N["_lost"]["ranjit"] >= 1
          and N["_lost"]["sukhveer"] >= 1 and N["_lost"]["bhawna"] == 0 and N["_lost"]["manoj"] == 0, str(N["_lost"]))
    check("W10 one tile named Lab in the portal; none before", N["_names"].count("Lab") == 1 and R["_names"].count("Lab") == 0)
    check("W11 the portal started without a word on stderr about S1203", "S1203" not in N["_err"], N["_err"][-120:])
    g = json.load(open(os.path.join(new, "portal", "tile_grants.json"), encoding="utf-8"))
    r = json.load(open(os.path.join(ref, "portal", "tile_grants.json"), encoding="utf-8"))
    rr = json.loads(json.dumps(r))
    rr["users"]["sukhveer"].setdefault("extra", []).append("Lab")
    rr["users"]["ranjit"] = {"mask": list(r["users"]["sukhveer"].get("mask") or []), "extra": ["Lab"]}
    check("W12 tile_grants: v53, only sukhveer's extra + Lab and ranjit's new entry",
          g.get("version") == 53 and {k: v for k, v in g.items() if k not in ("version", "_note")}
          == {k: v for k, v in rr.items() if k not in ("version", "_note")})
    print("RESULT S1203 %d/%d" % (sum(res), len(res)))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--half":
        portal_half(sys.argv[2], sys.argv[3], sys.argv[4])
    else:
        main(sys.argv[1], sys.argv[2], sys.argv[3])

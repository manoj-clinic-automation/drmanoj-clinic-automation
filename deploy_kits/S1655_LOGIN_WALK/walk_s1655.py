"""walk_s1655.py -- the proof of S1655_LOGIN_WALK on a made-up clinic (a loopback web server, a made-up users store and grants,
a made-up finance.db for the doctor, the REAL clinic_sso.py and the REAL doctor_core.py given as arguments).

  python3 walk_s1655.py <login_walk.py> <clinic_sso.py> <doctor_core.py> [--hole]
--hole plants a gate hole (the owner's console answers a staff login): the walk MUST then go red on W04 -- the CONTROL.
Prints one line per check and 'RESULT walk_s1655 n/m'. Writes only inside its own temporary folder."""
import http.server
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import threading

LW, SSO, DOC = (os.path.abspath(a) for a in sys.argv[1:4])
HOLE = "--hole" in sys.argv
SECRET = "dummy-secret-s1655"
BODY_MARK = "BODYMARK7Q"
T = tempfile.mkdtemp(prefix="s1655_walk_")
PORTAL, FIN = os.path.join(T, "portal"), os.path.join(T, "finance")
os.makedirs(PORTAL), os.makedirs(os.path.join(FIN, "logs")), os.makedirs(os.path.join(FIN, "_off"))
shutil.copy(SSO, os.path.join(PORTAL, "clinic_sso.py"))
shutil.copy(DOC, os.path.join(FIN, "doctor_core.py"))
WALKDIR = os.path.join(T, "walk")
os.makedirs(WALKDIR)
shutil.copy(LW, os.path.join(WALKDIR, "login_walk.py"))
USERS = os.path.join(PORTAL, "clinic_users.json")
json.dump({"epoch": 3, "roles": ["doctor", "staff"], "users": {
    "manoj": {"role": "doctor", "active": True, "salt": "x", "hash": "x"},
    "shivani": {"role": "staff", "active": True, "salt": "x", "hash": "x"},
    "gone": {"role": "staff", "active": False, "salt": "x", "hash": "x"}}}, open(USERS, "w"))
json.dump({"version": 1, "users": {"shivani": {"extra": ["Slips", "Old Tile"]}, "ghost": {"extra": ["Slips"]}, "manoj": {}}, "defaults": {}},
          open(os.path.join(PORTAL, "tile_grants.json"), "w"))
open(os.path.join(PORTAL, "tiles_made_up.py"), "w").write('TILES = [{"name": "Slips", "url": "/finance/okpage"}, {"name": "Console"}]\n')


def cfg(secret):
    open(os.path.join(PORTAL, "portal_config.py"), "w").write("CLINIC_SSO_SECRET = %r\n" % secret)


cfg(SECRET)
WDB = os.path.join(FIN, "writes.db")
c = sqlite3.connect(WDB)
c.execute("PRAGMA journal_mode=WAL")
c.execute("CREATE TABLE opened (who TEXT, at TEXT)")
c.commit()
c.close()
sys.path.insert(0, PORTAL)
import clinic_sso  # noqa: E402

HITS, VERBS, MODE = {}, [], {"missing_fixed": False}


class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def who(self):
        ck = self.headers.get("Cookie", "")
        tok = ck.split("clinic_sso=", 1)[1].split(";")[0] if "clinic_sso=" in ck else ""
        d = clinic_sso.verify_token(tok, SECRET, current_epoch=3)
        return d["user"] if d else None

    def send(self, code, body="", loc=""):
        self.send_response(code)
        if loc:
            self.send_header("Location", loc)
        b = body.encode()
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def page(self, title, inner=""):
        return "<html><head><title>%s</title></head><body><h1>%s</h1><p>Work for today. %s</p>%s</body></html>" % (title, title, BODY_MARK, inner)

    def do_POST(self):
        VERBS.append("POST " + self.path)
        self.send(405, "no")

    def do_GET(self):
        VERBS.append("GET")
        p = self.path
        HITS[p] = HITS.get(p, 0) + 1
        u = self.who()
        if not u:
            return self.send(302, "", "/portal/login")
        if p == "/portal":
            if u == "shivani":
                return self.send(302, "", "/finance/mine")
            return self.send(200, self.page("Portal", '<a href="/finance/console">c</a><a href="/finance/okpage">o</a><a href="/portal?tiles=1">t</a>'))
        if p == "/finance/mine":
            links = ["/finance/okpage", "/finance/missing", "/finance/boom", "/finance/refuse", "/finance/bounce", "/finance/writes",
                     "/portal/inbox", "/finance/records/p/87654321", "/finance/x.pdf", "https://other.example/x", "/finance/empty",
                     "/finance/notallowed", "/finance/api/thing", "/portal/logout", "#top", "javascript:void(0)"]
            inner = "".join('<a href="%s">l</a>' % x for x in links) + "<script>location.href='/finance/okpage2'</script>"
            return self.send(200, self.page("Shivani home", inner))
        if p in ("/finance/okpage", "/finance/okpage2"):
            return self.send(200, self.page("OK page"))
        if p == "/finance/missing":
            return self.send(200, self.page("Now here")) if MODE["missing_fixed"] else self.send(404, "Not Found")
        if p == "/finance/boom":
            return self.send(500, "<pre>Traceback (most recent call last):\n  File x</pre>")
        if p == "/finance/refuse":
            return self.send(403, self.page("No", "Your login is not permitted to do this."))
        if p == "/finance/bounce":
            return self.send(302, "", "/finance/mine")
        if p == "/finance/writes":
            con = sqlite3.connect(WDB)
            con.execute("INSERT INTO opened VALUES (?, datetime('now'))", (u,))
            con.commit()
            con.close()
            return self.send(200, self.page("Writes"))
        if p == "/finance/empty":
            return self.send(200, "<html><body> </body></html>")
        if p == "/finance/notallowed":
            return self.send(200, "<html><body>This page is not allowed for your login.</body></html>")
        if p.startswith("/finance/console") or p.startswith("/finance/packs") or p in ("/scanapp/switches", "/portal/users"):
            if u == "manoj" or (HOLE and p == "/finance/console"):
                return self.send(200, self.page("Owner console"))
            return self.send(403, "Your login is not permitted to do this.")
        return self.send(404, "Not Found")


srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
PORT = srv.server_address[1]
CONF = os.path.join(WALKDIR, "login_walk_config.json")
LEARN = os.path.join(WALKDIR, "login_walk_learned.json")
OUTJ = os.path.join(FIN, "logs", "login_walk.json")
DOCDB = os.path.join(FIN, "finance.db")


def run(calibrated, extra_env=None):
    json.dump({"calibrated": calibrated}, open(CONF, "w"))
    env = dict(os.environ, WALK_PORTAL_DIR=PORTAL, WALK_FIN_DIR=FIN, WALK_TLS="0", WALK_CONNECT="127.0.0.1:%d" % PORT, WALK_GAP="0",
               WALK_DBS=os.path.join(FIN, "*.db"), DOCTOR_DB=DOCDB, PYTHONDONTWRITEBYTECODE="1", TZ="Asia/Kolkata")
    env.pop("CLINIC_SSO_SECRET", None)
    env.pop("CLINIC_USERS_FILE", None)
    env.update(extra_env or {})
    r = subprocess.run([sys.executable, "-B", os.path.join(WALKDIR, "login_walk.py"), "--run"], env=env, capture_output=True, text=True, timeout=120)
    return r.stdout + r.stderr


def live(check="logins"):
    con = sqlite3.connect(DOCDB)
    rows = con.execute("SELECT key, severity, state, what FROM clinic_finding WHERE \"check\"=?", (check,)).fetchall()
    con.close()
    return {k: (s, st, w) for k, s, st, w in rows}


R, N = [], [0]


def ok(name, cond, said=""):
    N[0] += 1
    R.append(bool(cond))
    print("%s %s %s" % ("PASS" if cond else "FAIL", name, ("" if cond else said)[:300]))


o1 = run(False)
f = live()
ok("W01 calibration: every finding S3 and says so", f and all(v[0] == "S3" for v in f.values())
   and all(v[2].startswith("Calibration:") for k, v in f.items() if k.startswith("shivani:")), str(f)[:300] + o1[-300:])
o2 = run(True)
f = live()
ok("W02 the broken tiles are S2 for shivani: missing, boom, refuse, bounce, empty, notallowed",
   all(f.get("shivani:" + p, ("", "", ""))[0] == "S2" and f["shivani:" + p][1] == "open" for p in
       ("/finance/missing", "/finance/boom", "/finance/refuse", "/finance/bounce", "/finance/empty", "/finance/notallowed")), str(f)[:400])
ok("W03 the good tiles raise nothing", not any(k in f for k in ("shivani:/finance/okpage", "shivani:/finance/okpage2", "manoj:/finance/okpage")), str(f))
ok("W04 no gate hole: no S1 (with --hole: the CONTROL must be red here)", not any(v[0] == "S1" for v in f.values()), str(f))
ok("W05 the hole would be S1 'owner:shivani:/finance/console' (only with --hole)", (f.get("owner:shivani:/finance/console", ("",))[0] == "S1") == HOLE, str(f))
lj = json.load(open(LEARN))
ok("W06 the page that writes was seen by the guard and learned", "/finance/writes" in lj and f.get("writes:/finance/writes", ("",))[0] == "S3", str(lj))
ok("W07 ... and is opened no more (once in two runs)", HITS.get("/finance/writes") == 1, str(HITS.get("/finance/writes")))
ok("W08 census skip, long numbers, files, doors, other hosts, sign-out never opened",
   not any(HITS.get(p) for p in ("/portal/inbox", "/finance/records/p/87654321", "/finance/x.pdf", "/finance/api/thing", "/portal/logout")), str(HITS))
ok("W09 a script's location link is walked too", HITS.get("/finance/okpage2", 0) >= 1, str(HITS))
ok("W10 GET is the only verb", VERBS and all(v == "GET" for v in VERBS), str([v for v in VERBS if v != "GET"]))
ok("W11 the switched-off login is not walked; the owner's home walked", "gone" not in json.load(open(OUTJ))["logins"] and "manoj" in json.load(open(OUTJ))["logins"])
ok("W12 grants: a grant for a login not in the store is S3", f.get("grant:ghost", ("",))[0] == "S3", str(f))
ok("W13 grants: a grant naming no tile is S3; a known tile is not", f.get("grant-tile:shivani:Old Tile", ("",))[0] == "S3" and "grant-tile:shivani:Slips" not in f, str(f))
txt = open(OUTJ).read() + o1 + o2
ok("W14 no page body, no secret, no cookie, no long number in the report or the output",
   BODY_MARK not in txt and SECRET not in txt and "clinic_sso=" not in txt and "87654321" not in txt, txt[:200])
con = sqlite3.connect(DOCDB)
ck = con.execute("SELECT ok, note FROM clinic_check WHERE \"check\"='logins'").fetchone()
con.close()
ok("W15 the doctor's check row 'logins' is written", ck and ck[0] == 1 and "logins walked" in ck[1], str(ck))
MODE["missing_fixed"] = True
run(True)
f = live()
ok("W16 a tile that opens again closes its finding by rule", f.get("shivani:/finance/missing", ("", ""))[1] == "fixed", str(f.get("shivani:/finance/missing")))
cfg("wrong-secret")
o4 = run(True)
f = live()
ok("W17 a cookie signed with the wrong secret opens nothing: every home S2", f.get("shivani:home", ("",))[0] == "S2" and f.get("manoj:home", ("",))[0] == "S2"
   and not any(k.startswith("owner:") and v[1] == "open" for k, v in f.items()), str(f)[:300])
os.remove(os.path.join(PORTAL, "portal_config.py"))
o5 = run(True)
f = live()
ok("W18 no secret on the machine: the walk says it could not run (S2 'walk')", f.get("walk", ("",))[0] == "S2" and "BLIND" in o5, o5[-200:])
cfg(SECRET)
open(os.path.join(FIN, "_off", "S1655_WALK_OFF"), "w").close()
before = sum(HITS.values())
o6 = run(True)
ok("W19 the off switch: nothing opened", sum(HITS.values()) == before and "off" in o6, o6)
os.remove(os.path.join(FIN, "_off", "S1655_WALK_OFF"))
o7 = run(True)
f = live()
ok("W20 back on: the walk runs again and 'walk' closes", f.get("walk", ("", ""))[1] == "fixed" and "logins" in o7, o7[-200:])
env = dict(os.environ, WALK_PORTAL_DIR=PORTAL, WALK_FIN_DIR=FIN, WALK_TLS="0", WALK_CONNECT="127.0.0.1:%d" % PORT, WALK_GAP="0",
           WALK_DBS=os.path.join(FIN, "*.db"), PYTHONDONTWRITEBYTECODE="1")
before = dict(HITS)
pr = subprocess.run([sys.executable, "-B", os.path.join(WALKDIR, "login_walk.py"), "--probe"], env=env, capture_output=True, text=True, timeout=60)
ok("W21 --probe opens the owner's home alone and says so", pr.returncode == 0 and pr.stdout.startswith("PROBE ok 200") and
   {k: v - before.get(k, 0) for k, v in HITS.items() if v != before.get(k, 0)} == {"/portal": 1}, pr.stdout + pr.stderr)
srv.shutdown()
shutil.rmtree(T, ignore_errors=True)
print("RESULT walk_s1655 %d/%d" % (sum(R), N[0]))

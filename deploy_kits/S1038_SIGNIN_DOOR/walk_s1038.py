#!/usr/bin/env python3
"""walk_s1038.py -- kit S1038_SIGNIN_DOOR. usage: walk_s1038.py <root with portal/ staff_register/ wa/> <scratch dir>
The REAL portal and staff register (Flask test clients), a made-up user store and sign-in record in the scratch dir, made-up
names and passwords; no network, no database of the clinic. The control: the same walk on the FROM files must go RED at P01."""
import importlib
import os
import re
import secrets
import sqlite3
import sys
import time

ROOT, SCR = sys.argv[1], sys.argv[2]
os.makedirs(SCR, exist_ok=True)
WS = "walk-" + secrets.token_hex(8)                  # a made-up signing key, new every run
US, LOG = os.path.join(SCR, "clinic_users.json"), os.path.join(SCR, "signin_log.db")
for p in (US, LOG):
    if os.path.exists(p):
        os.remove(p)
os.environ.update({"CLINIC_USERS_FILE": US, "SIGNIN_LOG_DB": LOG, "CLINIC_SSO_SECRET": WS,
                   "SR_DB_PATH": os.path.join(SCR, "sr.db"), "SR_VAULT_DIR": os.path.join(SCR, "vault"), "SR_ATT_DIR": SCR,
                   "SR_PUNCH_CSV": os.path.join(SCR, "p.csv"), "SR_STAFF_MASTER": os.path.join(SCR, "m.csv")})
for d in ("portal", "staff_register"):                  # never a real secret or the real user store in a walk folder
    for bad in ("portal_config.py", "staff_register_config.py", "clinic_users.json", "signin_log.db"):
        if os.path.exists(os.path.join(ROOT, d, bad)):
            sys.exit("REFUSED: %s/%s is in the walk folder" % (d, bad))
for d in ("portal", "staff_register", "wa"):
    sys.path.insert(0, os.path.join(ROOT, d))
res = []


def ok(name, cond):
    res.append((name, bool(cond)))
    print(("PASS " if cond else "FAIL ") + name)


import clinic_users as CU  # noqa: E402
CU.add_role(US, "staff")
for u, r, p in (("manoj", "doctor", "doc-pass-1"), ("darpan", "manager", "dar-pass-1"), ("amir", "staff", "ami-pass-1"),
                ("shavez", "staff", "sha-pass-1")):
    CU.add_user(US, u, r, p)
import portal as PO  # noqa: E402
if PO.SSO_SECRET != WS or os.path.abspath(PO.STORE) != os.path.abspath(US):
    sys.exit("REFUSED: the portal did not take the walk's own secret and store")
PO.app.testing = True
c = PO.app.test_client()
A, B, Cip = "203.0.113.7", "198.51.100.9", "192.0.2.44"


def post_login(user, pw, ip, xff=None):
    h = {"X-Forwarded-For": xff if xff is not None else ip}
    return c.post("/portal/login", data={"user": user, "password": pw}, headers=h)


def tok_of(r):
    for v in r.headers.getlist("Set-Cookie"):
        m = re.match(r"clinic_sso=([^;]+);", v)
        if m and m.group(1):
            return m.group(1)
    return ""


def cl(tok):
    k = PO.app.test_client()
    k.set_cookie("clinic_sso", tok)
    return k


def home(tok):
    """200 when the sign-in opens the portal (a staff login is sent on to its own page: also signed in), else the code."""
    r = cl(tok).get("/portal", follow_redirects=False)
    if r.status_code in (301, 302, 303) and "/portal/login" not in (r.headers.get("Location") or ""):
        return 200
    return r.status_code


def rows(sql, a=()):
    con = sqlite3.connect(LOG)
    try:
        return con.execute(sql, a).fetchall()
    except Exception:  # noqa: BLE001
        return []
    finally:
        con.close()


PAUSE = "Too many wrong tries"
outs = [post_login("darpan", "wrong-%d" % i, A).get_data(as_text=True) for i in range(5)]
r6 = post_login("darpan", "dar-pass-1", A)
ok("P01 five wrong for one name from one address -> the sixth try (even the right password) is paused, no sign-in",
   all("Wrong username or password." in o for o in outs) and PAUSE in r6.get_data(as_text=True) and not tok_of(r6))
r = post_login("darpan", "dar-pass-1", B)
ok("P02 the same name from another address signs in (only that pair is paused)", bool(tok_of(r)) and r.status_code == 302)
r = post_login("darpan", "dar-pass-1", A, xff="10.9.9.9, " + A)
ok("P03 a made-up X-Forwarded-For in front changes nothing (the proxy's last entry is the address)", PAUSE in r.get_data(as_text=True))
ok("P04 every try written: 5 wrong + 2 paused + 1 ok for darpan", rows("SELECT outcome, COUNT(*) FROM signin_try WHERE name='darpan' GROUP BY 1 ORDER BY 1")
   == [("blocked", 2), ("fail", 5), ("ok", 1)])
post_login("my-secret-typed-as-name", "x", Cip)
ok("P05 a name that is not a login is kept as (unknown); the typed text never written",
   rows("SELECT name FROM signin_try WHERE ip=?", (Cip,)) == [("(unknown)",)] and not rows("SELECT 1 FROM signin_try WHERE name LIKE '%secret%'"))
ok("P06 the message gives whole minutes left (15)", "wait 15 minutes" in r6.get_data(as_text=True))
for u, k in (("manoj", 5), ("shavez", 5), ("amir", 5), ("darpan", 4)):
    for i in range(k):
        post_login(u, "spray-%d" % i, Cip)
r = post_login("darpan", "dar-pass-1", Cip)
ok("P07 twenty wrong from one address (any names) -> that address is paused, even for a name with only four",
   PAUSE in r.get_data(as_text=True) and not tok_of(r))
con = sqlite3.connect(LOG)
con.execute("UPDATE signin_try SET at = at - 16*60")
con.commit()
con.close()
r = post_login("darpan", "dar-pass-1", A)
ok("P08 sixteen minutes later the pair is open again and signs in", bool(tok_of(r)))
post_login("darpan", "wrong-again", A)
r = post_login("darpan", "dar-pass-1", A)
ok("P09 after a success the count starts again (one wrong does not pause)", bool(tok_of(r)))
now = int(time.time())
con = sqlite3.connect(LOG)
con.executemany("INSERT INTO signin_try(at, name, ip, outcome, door) VALUES (?,?,?,?,?)",
                [(now - 60 - i, "shavez", "100.64.%d.1" % i, "fail", "portal") for i in range(20)])
con.commit()
con.close()
r = post_login("shavez", "sha-pass-1", "100.64.99.1")
ok("P10 twenty wrong for one real name from many addresses in an hour -> that name is paused", PAUSE in r.get_data(as_text=True))
con = sqlite3.connect(LOG)
con.executemany("INSERT INTO signin_try(at, name, ip, outcome, door) VALUES (?,?,?,?,?)",
                [(now - 30 - i, "darpan", "100.65.%d.1" % i, "fail", "portal") for i in range(20)]
                + [(now - 30 - i, "nobody", B, "fail", "portal") for i in range(20)])
con.commit()
con.close()
r1 = post_login("darpan", "dar-pass-1", B)
r2 = post_login("darpan", "dar-pass-1", "100.66.0.1")
ok("P11 under attack (20 wrong for darpan from elsewhere, 20 more from his own address): his known address still signs in; "
   "a new address is paused", bool(tok_of(r1)) and PAUSE in r2.get_data(as_text=True))
con = sqlite3.connect(LOG)
con.execute("DELETE FROM signin_try WHERE ip LIKE '100.65.%' OR ip='100.66.0.1' OR (name='nobody' AND ip=?)", (B,))
con.execute("DELETE FROM signin_try WHERE name='shavez'")
con.commit()
con.close()
# -- sessions voided by a password change / a switch-off
t_doc = tok_of(post_login("manoj", "doc-pass-1", "192.0.2.10"))
t_dar = tok_of(post_login("darpan", "dar-pass-1", "192.0.2.11"))
t_ami = tok_of(post_login("amir", "ami-pass-1", "192.0.2.12"))
ok("S01 three signed in; each opens the home", t_doc and t_dar and t_ami and home(t_doc) == 200 and home(t_dar) == 200 and home(t_ami) == 200)
time.sleep(1.1)
r = cl(t_doc).post("/portal/users/passwd", data={"user": "darpan", "password": "dar-pass-2"})
ok("S02 the doctor resets darpan's password: done, and the page says he is signed out everywhere",
   r.status_code in (302, 303) and "signed%20out%20on%20every%20device" in r.headers.get("Location", ""))
ok("S03 darpan's old sign-in no longer opens the home; amir's and the doctor's still do", home(t_dar) != 200 and home(t_ami) == 200 and home(t_doc) == 200)
ok("S04 the sign-out reached every app's check (clinic_sso.verify_token with an epoch)",
   PO.clinic_sso.verify_token(t_dar, WS, current_epoch=CU.get_epoch(US)) is None
   and PO.clinic_sso.verify_token(t_ami, WS, current_epoch=CU.get_epoch(US)) is not None)
ok("S05 the global epoch is unchanged (nobody else signed out)", CU.get_epoch(US) == 1)
t_dar2 = tok_of(post_login("darpan", "dar-pass-2", "192.0.2.11"))
ok("S06 darpan signs in with the new password", bool(t_dar2) and home(t_dar2) == 200)
time.sleep(1.1)
r = cl(t_doc).post("/portal/users/passwd", data={"user": "manoj", "password": "doc-pass-2"})
t_doc2 = tok_of(r)
ok("S07 the doctor changes his OWN password: this browser gets a new sign-in that works; the old one is void",
   bool(t_doc2) and home(t_doc2) == 200 and home(t_doc) != 200 and "your%20other%20devices" in r.headers.get("Location", ""))
time.sleep(1.1)
r = cl(t_doc2).post("/portal/users/active", data={"user": "amir", "active": "0"})
ok("S08 amir switched off -> his sign-in no longer opens the home", home(t_ami) != 200)
# -- a broken guard never stops a sign-in
import signin_guard as SG  # noqa: E402
SG.DB = os.path.join(SCR, "no-such-dir", "x.db")
r = post_login("darpan", "dar-pass-2", "192.0.2.77")
ok("G01 the sign-in record cannot be written -> the sign-in still works", bool(tok_of(r)))
SG.DB = LOG
# -- the staff register's own door
import staff_register as SR  # noqa: E402
SR.app.testing = True
if SR.SSO_SECRET != WS or os.path.abspath(SR._STORE) != os.path.abspath(US):
    sys.exit("REFUSED: the staff register did not take the walk's own secret and store")
SR._verify_local_login = lambda u, p: "maker" if p == "dar-pass-2" else None   # the register's own role map is not walked here
for i in range(6):
    sc0 = SR.app.test_client()
    sc0.post("/register/login", data={"user": "shavez", "password": "sha-pass-1"}, headers={"X-Forwarded-For": "192.0.2.95"})
ok("R00 the right password with no place in the register: written 'norole', never counted, never paused",
   rows("SELECT outcome, COUNT(*) FROM signin_try WHERE ip='192.0.2.95' GROUP BY 1") == [("norole", 6)])
sc = SR.app.test_client()
for i in range(5):
    sc.post("/register/login", data={"user": "darpan", "password": "bad-%d" % i}, headers={"X-Forwarded-For": "192.0.2.90"})
r = sc.post("/register/login", data={"user": "darpan", "password": "dar-pass-2"}, headers={"X-Forwarded-For": "192.0.2.90"})
ok("R01 the staff register's own door: five wrong -> paused (written as door 'register')",
   PAUSE in r.get_data(as_text=True) and rows("SELECT COUNT(*) FROM signin_try WHERE door='register' AND outcome='fail'") == [(5,)])
sc2 = SR.app.test_client()
r = sc2.post("/register/login", data={"user": "darpan", "password": "dar-pass-2"}, headers={"X-Forwarded-For": "192.0.2.91"})
with sc2.session_transaction() as s:
    sat, su = s.get("sr_at"), s.get("sr_user")
ok("R02 another address signs in there; the session carries its sign-in time", r.status_code in (302, 303) and su == "darpan" and isinstance(sat, int))
with SR.app.test_request_context("/register/"):
    from flask import session as _fs
    _fs["sr_user"], _fs["sr_role"], _fs["sr_at"] = "darpan", "maker", sat
    before = SR.current_user(SR.request)
    CU.set_password(US, "darpan", "dar-pass-3")
    with open(US) as fh:
        import json
        st = json.load(fh)
    st["users"]["darpan"]["tokens_from"] = int(sat) + 5
    with open(US, "w") as fh:
        json.dump(st, fh)
    after = SR.current_user(SR.request)
ok("R03 that session ends when darpan's password is changed afterwards", before is not None and after is None)
with SR.app.test_request_context("/register/"):
    from flask import session as _fs
    _fs["sr_user"], _fs["sr_role"] = "localonly", "checker"
    ok("R04 the app's own local user (not in the clinic store) as before", SR.current_user(SR.request) is not None)
# -- the health mail
import clinic_health_report as H  # noqa: E402
H.svc_is_active = lambda s: True
H.read_heartbeat = lambda hb: (True, "2026-12-01 00:00", 1.0)
H.disk_percent_used = lambda: 40
H.watchdog_actions_last_24h = lambda: []
subj, body, one, okk = H.build_report()
line = [x for x in body.splitlines() if x.startswith("SIGN-INS (24h)")]
ok("H01 the health mail carries one SIGN-INS line with the wrong / paused counts and the most-tried name",
   len(line) == 1 and re.search(r"\d+ wrong, \d+ paused tries \(most: \S+ \d+\)", line[0]) is not None)
ok("H02 a pause in the last 24 h makes it ATTENTION, with the reason", not okk and "someone may be guessing" in body)
os.rename(LOG, LOG + ".away")
subj, body, one, okk = H.build_report()
ok("H03 no record yet -> 'no record yet', all green otherwise", "SIGN-INS (24h) ........... — no record yet" in body and okk)
os.rename(LOG + ".away", LOG)
ok("H04 the other lines as before (services, timers, disk, watchman)", all(k in body for k in ("SERVICES (", "TIMER JOBS (3):", "DISK SPACE", "ACTIONS TAKEN BY WATCHMAN")))
n = sum(1 for _, v in res if v)
print("RESULT %d/%d %s" % (n, len(res), "GREEN" if n == len(res) else "RED"))

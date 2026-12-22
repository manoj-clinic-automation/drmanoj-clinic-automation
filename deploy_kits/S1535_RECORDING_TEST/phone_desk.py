#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""phone_desk.py -- S1533_RECEPTION_PHONE_SIGNIN (the parent, S754, 22-Dec-2026; the owner's 'Build' 06:27 on mock-up v5 and the punch rule).
THE RECEPTION PHONE: who has it, how it opens, and the record of it. Only the ONE phone the owner has set up is touched; every other browser: nothing.

WHO HAS IT follows the biometric punches; nobody types anything. Order of right: ORDER (Alisha, Shivani, Shavez, Ranjit).
  * a punch-in of somebody higher than the present holder (or when nobody has it) passes the phone to that person;
  * the holder's punch-out passes it to the next person still in, in the same order;
  * a person who signs in on the phone takes it, until another sign-in, a punch-in of somebody higher, or that person's own punch-out.
  In and out are read as presence.py reads them: an even count of punches with 120 minutes or more since the first = out.
  It is worked out afresh from the punches and the sign-ins (segments), never stored: the answer for any past minute is the same whoever asks, and when.
THE PIN OR THE PORTAL PASSWORD is asked only after Lock, after IDLE_MIN minutes without use, or to take the phone over. PINs are the owner's to set, and
  open this phone alone. Wrong tries go through signin_guard: five wrong pause that name.
MACHINE NOT WORKING (presence.machine_silent, or no punch by anyone by 09:30 on an open day): every name shows; the last sign-in has the phone.
EACH PERSON'S OWN PORTAL opens: a short clinic_sso token (TOKEN_TTL) is put in the phone's browser, renewed while it is used. Ranjit: My Call Console alone.
  Awdhesh: his own portal; he never has the calls (holder unchanged).
CALLS tapped on this phone ring THIS phone (ring_agents.json's 'reception' agent), whoever is signed in; the ring pop-up stays on the phone ('reception').
holder_at(t): for calls_console.staff_cards -- a call answered on this phone is under whoever had it at that minute.

Store: phone_desk.db (this file's own): device, session, sign, person (PIN hashes only), kv. No patient field, no number, no secret in it but the hashes.
Switch: the file /root/finance/_off/S1533 there = the phone is an ordinary browser again. Any fault here: the portal as it was."""
import datetime as dt
import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3
import sys
import time

KIT = "S1533_RECEPTION_PHONE_SIGNIN"
DB = os.environ.get("PHONE_DESK_DB", "/root/portal/phone_desk.db")
OFF = os.environ.get("S1533_OFF", "/root/finance/_off/S1533")
COOKIE = "clinic_desk"
IDLE_MIN = 20
TOKEN_TTL = 40 * 60
RENEW_S = 5 * 60
CODE_MIN = 10
OUT_GAP = dt.timedelta(minutes=120)                 # presence.OUT_MIN_GAP
PBK = 120000
ORDER = ("alisha", "shivani", "shavez", "ranjit")
# login: name, colour, the first names the biometric machine may use, what opens
PEOPLE = {
    "shivani": dict(name="Shivani", color="#1D5B8C", keys=("shivani",), opens="own home"),
    "alisha": dict(name="Alisha", color="#6A3D8F", keys=("alisha",), opens="own home"),
    "shavez": dict(name="Shavez", color="#0E6E5C", keys=("shavez",), opens="own home"),
    "ranjit": dict(name="Ranjit", color="#8A3F14", keys=("ranjit", "ranjeet"), opens="My Call Console only"),
    "awdhesh": dict(name="Awdhesh", color="#47524D", keys=("awdhesh",), opens="own portal, no calls"),
}
CONSOLE = "/portal/console/staff"
LANDS = {"ranjit": CONSOLE}
FMT = "%Y-%m-%d %H:%M:%S"
_S = dict(store=None, secret="", sso=None)          # given by portal.py at install()


def _warn(msg):
    print("phone_desk S1533: %s" % msg, file=sys.stderr)


def on():
    return not os.path.exists(OFF)


def now():
    return dt.datetime.now(dt.timezone(dt.timedelta(hours=5, minutes=30))).replace(tzinfo=None, microsecond=0)


# ------------------------------------------------------------------ the store
_DDL = ("CREATE TABLE IF NOT EXISTS device (id TEXT PRIMARY KEY, set_at TEXT NOT NULL, removed_at TEXT NOT NULL DEFAULT '')",
        "CREATE TABLE IF NOT EXISTS session (id INTEGER PRIMARY KEY CHECK (id=1), login TEXT NOT NULL, opened TEXT NOT NULL, seen TEXT NOT NULL, locked TEXT NOT NULL DEFAULT '')",
        "CREATE TABLE IF NOT EXISTS sign (id INTEGER PRIMARY KEY, at TEXT NOT NULL, login TEXT NOT NULL, how TEXT NOT NULL)",
        "CREATE INDEX IF NOT EXISTS sign_at ON sign(at)",
        "CREATE TABLE IF NOT EXISTS person (login TEXT PRIMARY KEY, off_at TEXT NOT NULL DEFAULT '', salt TEXT NOT NULL DEFAULT '', pin TEXT NOT NULL DEFAULT '', pin_at TEXT NOT NULL DEFAULT '')",
        "CREATE TABLE IF NOT EXISTS kv (k TEXT PRIMARY KEY, v TEXT NOT NULL)")


def con():
    c = sqlite3.connect(DB, timeout=10, isolation_level=None)
    c.row_factory = sqlite3.Row
    return c


def init():
    c = con()
    try:
        for q in _DDL:
            c.execute(q)
        for lg in PEOPLE:
            c.execute("INSERT OR IGNORE INTO person (login) VALUES (?)", (lg,))
    finally:
        c.close()
    os.chmod(DB, 0o600)


def _people_off(c):
    return {r["login"]: r["off_at"] for r in c.execute("SELECT login, off_at FROM person") if r["off_at"]}


def _hash(pin, salt):
    return hashlib.pbkdf2_hmac("sha256", str(pin).encode(), bytes.fromhex(salt), PBK).hex()


# ------------------------------------------------------------------ the punches
def _paths(CC):
    return (CC._cfg_path("SR_STAFF_MASTER", CC.STAFF_MASTER_DEFAULT) if getattr(CC, "_CFG", None) else os.environ.get("SR_STAFF_MASTER", CC.STAFF_MASTER_DEFAULT),
            CC._cfg_path("SR_PUNCH_CSV", CC.PUNCH_CSV_DEFAULT) if getattr(CC, "_CFG", None) else os.environ.get("SR_PUNCH_CSV", CC.PUNCH_CSV_DEFAULT))


def _stamp(p):
    try:
        s = os.stat(p)
        return (p, s.st_size, s.st_mtime_ns)
    except OSError:
        return (p, 0, 0)


_cache = {}


def punches(day):
    """({login: [that day's punches]}, punches by anyone, {login: roster entry}); None when the files cannot be read. Kept while the two files are unchanged."""
    import calls_console as CC                       # noqa: PLC0415
    import presence as PR                            # noqa: PLC0415
    m, p = _paths(CC)
    key = (_stamp(m), _stamp(p))
    hit = _cache.get(day)
    if hit and hit[0] == key:
        return hit[1]
    try:
        staff, _f, ok = CC.load_duty(m, p, [day])
        if not ok or not staff:
            return None
        who = {}
        for lg, d in PEOPLE.items():
            got = [k for k in d["keys"] if k in staff]
            if len(got) == 1:                        # two staff of that name: neither, never a guess
                who[lg] = staff[got[0]]
        t, n = PR.punches_of(p, {e["uid"]: lg for lg, e in who.items()}, day)
    except Exception as ex:                          # noqa: BLE001
        _warn("the punches could not be read: %s" % type(ex).__name__)
        return None
    if len(_cache) > 60:
        _cache.clear()
    _cache[day] = (key, (t, n, who))
    return _cache[day][1]


def machine_down(at, got):
    """True when the attendance machine cannot be relied on now: silent, unreadable, or no punch by anyone by 09:30 on an open day."""
    import calls_console as CC                       # noqa: PLC0415
    import presence as PR                            # noqa: PLC0415
    if got is None or PR.machine_silent(None, at):
        return True
    return got[1] == 0 and at.time() >= PR.roster_after(CC) and not PR.clinic_closed(CC, at.date().isoformat())


def turns(ts):
    """[(time, 'in' | 'out')] of one person's day."""
    out, inside = [], False
    for i, t in enumerate(ts):
        still = not (i % 2 == 1 and t - ts[0] >= OUT_GAP)
        if still != inside:
            out.append((t, "in" if still else "out"))
            inside = still
    return out


def segments(day, upto=None):
    """[(from, login or None, why)] of the day: who had the phone. why: 'punch' (it passed by a punch-in), 'left' (the one before punched out), 'sign'."""
    got = punches(day)
    ev = []
    for lg, ts in (got[0] if got else {}).items():
        if lg in ORDER:
            ev += [(t, 1, k, lg) for t, k in turns(ts)]
    c = con()
    try:
        off = _people_off(c)
        ev += [(dt.datetime.strptime(r["at"], FMT), 2, "sign", r["login"]) for r in
               c.execute("SELECT at, login FROM sign WHERE at LIKE ? ORDER BY id", (day + "%",)) if r["login"] in ORDER]
    finally:
        c.close()
    ev = sorted(e for e in ev if (upto is None or e[0] <= upto) and not (off.get(e[3]) and e[0].strftime(FMT) >= off[e[3]] and e[2] != "out"))
    here, holder, segs = set(), None, []

    def give(t, lg, why):
        nonlocal holder
        holder = lg
        segs.append((t, lg, why))
    for t, _n, k, lg in ev:
        if k == "in":
            here.add(lg)
            if holder is None or ORDER.index(lg) < ORDER.index(holder):
                give(t, lg, "punch")
        elif k == "out":
            here.discard(lg)
            if holder == lg:
                give(t, next((x for x in ORDER if x in here and not off.get(x)), None), "left")
        elif holder != lg:
            give(t, lg, "sign")
    return segs


def since_setup():
    c = con()
    try:
        r = c.execute("SELECT MIN(set_at) m FROM device").fetchone()
        return r["m"] or ""
    finally:
        c.close()


_seg = {}


def holder_at(t):
    """The login that had the phone at t (a naive IST datetime), or None: before the phone was set up, nobody, switched off, not readable."""
    try:
        if t is None or not on() or not os.path.exists(DB):
            return None
        t = t.replace(tzinfo=None)
        start = since_setup()
        if not start or t.strftime(FMT) < start:
            return None
        day = t.date().isoformat()
        c = con()
        try:
            n = c.execute("SELECT COUNT(*) n FROM sign WHERE at LIKE ?", (day + "%",)).fetchone()["n"]
            off = tuple(sorted(_people_off(c).items()))
        finally:
            c.close()
        punches(day)
        key = (_cache.get(day, (None,))[0], n, off)
        if key[0] is None or _seg.get(day, (None,))[0] != key:
            _seg[day] = (key, segments(day))
        who = None
        for a, lg, _w in _seg[day][1]:
            if a <= t:
                who = lg
        return who
    except Exception as ex:                          # noqa: BLE001 -- the card as it was
        _warn("holder_at: %s" % type(ex).__name__)
        return None


# ------------------------------------------------------------------ the phone and its session
def _sig(i):
    return hmac.new((_S["secret"] or "").encode(), ("desk:" + i).encode(), hashlib.sha256).hexdigest()[:40]


def device(req):
    """The id of the reception phone when this request is from it, else ''. A browser without the cookie costs one look at its cookies."""
    v = req.cookies.get(COOKIE, "")
    if not v or not _S["secret"] or not on():
        return ""
    i, _, s = v.partition(".")
    if not hmac.compare_digest(s.encode(), _sig(i).encode()):
        return ""
    try:
        c = con()
        try:
            r = c.execute("SELECT 1 FROM device WHERE id=? AND removed_at=''", (i,)).fetchone()
        finally:
            c.close()
        return i if r else ""
    except sqlite3.Error as ex:
        _warn("device: %s" % ex)
        return ""


def role_of(login):
    """The login's own role in the user store; None when it is not there or switched off."""
    try:
        import clinic_users                          # noqa: PLC0415
        u = clinic_users.load_store(_S["store"])["users"].get(login) or {}
        return u.get("role") if u.get("active") else None
    except Exception:                                # noqa: BLE001
        return None


def allowed(login):
    c = con()
    try:
        return login in PEOPLE and not _people_off(c).get(login) and bool(role_of(login))
    finally:
        c.close()


def state(at=None, touch=False):
    """{mode: 'open' | 'pin' | 'who', login, since, holder, idle}. open: the phone is in this login's name. pin: ask this login. who: choose a name."""
    at = at or now()
    day = at.date().isoformat()
    segs = segments(day, at)
    last = segs[-1] if segs else None
    holder = last[1] if last else None
    c = con()
    try:
        c.execute("BEGIN IMMEDIATE")
        r = c.execute("SELECT login, opened, seen, locked FROM session WHERE id=1").fetchone()
        s = dict(r) if r else None
        if last and last[2] != "sign" and (s is None or s["opened"] < last[0].strftime(FMT)):
            t = last[0].strftime(FMT)                # a punch passed the phone: it opens in the new name
            s = dict(login=holder, opened=t, seen=t, locked="") if holder else None
        if s and not s["locked"] and at - dt.datetime.strptime(s["seen"], FMT) > dt.timedelta(minutes=IDLE_MIN):
            s["locked"] = "idle"
        if s and not s["locked"] and touch:
            s["seen"] = at.strftime(FMT)
        if s:
            c.execute("INSERT OR REPLACE INTO session (id, login, opened, seen, locked) VALUES (1,?,?,?,?)", (s["login"], s["opened"], s["seen"], s["locked"]))
        else:
            c.execute("DELETE FROM session")
        c.execute("COMMIT")
    finally:
        c.close()
    out = dict(mode="who", login=None, since="", holder=holder, idle=False)
    if s and not s["locked"] and allowed(s["login"]):
        out.update(mode="open", login=s["login"], since=s["opened"][11:16])
    elif s and s["locked"] == "idle" and holder and allowed(holder):
        out.update(mode="pin", login=holder, idle=True)
    return out


def open_as(login, how, at=None):
    t = (at or now()).strftime(FMT)
    c = con()
    try:
        c.execute("BEGIN IMMEDIATE")
        c.execute("INSERT INTO sign (at, login, how) VALUES (?,?,?)", (t, login, how))
        c.execute("INSERT OR REPLACE INTO session (id, login, opened, seen, locked) VALUES (1,?,?,?,'')", (login, t, t))
        c.execute("COMMIT")
    finally:
        c.close()


def lock():
    c = con()
    try:
        c.execute("UPDATE session SET locked='lock' WHERE id=1")
    finally:
        c.close()


def check(login, word):
    """'pin', 'password' or '' (wrong)."""
    word = str(word or "").strip("\r\n")
    c = con()
    try:
        r = c.execute("SELECT salt, pin FROM person WHERE login=?", (login,)).fetchone()
    finally:
        c.close()
    if r and r["pin"] and re.fullmatch(r"\d{4,6}", word.strip()) and hmac.compare_digest(_hash(word.strip(), r["salt"]), r["pin"]):
        return "pin"
    try:
        import clinic_users                          # noqa: PLC0415
        return "password" if word and clinic_users.verify_password(_S["store"], login, word) else ""
    except Exception:                                # noqa: BLE001
        return ""


def names(at, every=False):
    """The names to show: who is in now (with the time), or every name when the machine is not working or it is asked."""
    got = punches(at.date().isoformat())
    down = machine_down(at, got)
    out = []
    for lg in ("shivani", "alisha", "shavez", "ranjit", "awdhesh"):
        if not allowed(lg):
            continue
        tr = [x for x in turns((got[0] if got else {}).get(lg, [])) if x[0] <= at]
        inn = bool(tr) and tr[-1][1] == "in"
        if inn or every or down:
            out.append((lg, "in %d:%02d" % (tr[0][0].hour, tr[0][0].minute) if inn else ""))
    return out, down


# ------------------------------------------------------------------ the routes
def on_phone():
    from flask import has_request_context, request, g   # noqa: PLC0415
    if not has_request_context():
        return False
    if not hasattr(g, "_s1533"):
        g._s1533 = device(request)
    return bool(g._s1533)


def push_user(sso_user):
    """For portal_push: the ring pop-up of this phone is the 'reception' agent's, whoever is signed in. Only on /portal/push/."""
    def who(req):
        w = sso_user(req)
        try:
            if w and req.path.startswith("/portal/push/") and on_phone():
                return dict(w, user="reception")
        except Exception:                            # noqa: BLE001
            pass
        return w
    return who


def _calls():
    """Two answers of the calls' modules on this phone alone: whose phone rings, and that Ranjit may open My Call Console."""
    import ring_outcome as RO                        # noqa: PLC0415
    import calls_staff as ST                         # noqa: PLC0415
    a0, k0 = RO.ivr_agent, ST.allowed_keys

    def ivr_agent(login, agents=None):
        return (a0("reception", agents) if login in ORDER and on_phone() else "") or a0(login, agents)

    def allowed_keys():
        ks = k0()
        return ks + ["ranjit"] if "ranjit" not in ks and on_phone() else ks
    RO.ivr_agent, ST.allowed_keys = ivr_agent, allowed_keys


_FREE = ("/portal/phone", "/portal/push/", "/portal/sw.js", "/portal/manifest", "/portal/health", "/portal/icon", "/portal/static")


def install(app, sso_user, store, secret, admin):
    from flask import request, redirect, jsonify, make_response   # noqa: PLC0415
    import clinic_sso                                # noqa: PLC0415
    import clinic_users                              # noqa: PLC0415
    import signin_guard as G                         # noqa: PLC0415
    _S.update(store=store, secret=secret, sso=sso_user)
    init()
    _calls()

    def token(resp, login):
        resp.set_cookie(clinic_sso.COOKIE_NAME, clinic_sso.make_token(login, role_of(login), clinic_users.get_epoch(store), secret, ttl=TOKEN_TTL),
                        **clinic_sso.cookie_kwargs(ttl=TOKEN_TTL))
        return resp

    def forget(resp):
        resp.set_cookie(clinic_sso.COOKIE_NAME, "", **clinic_sso.clear_cookie_kwargs())
        return resp

    def html(body, code=200):
        r = make_response(body, code)
        r.headers["Content-Type"] = "text/html; charset=utf-8"
        r.headers["Cache-Control"] = "no-store"
        return r

    def safe_next(n):
        return n if re.fullmatch(r"/portal/(ring|console)/[A-Za-z0-9/_\-]*(\?[A-Za-z0-9=&_.%\-]*)?", n or "") else ""

    @app.before_request
    def _s1533_door():
        """The phone alone: whoever has it is signed in; locked, idle or nobody -> the phone's own page."""
        p = request.path
        if COOKIE not in request.cookies or not p.startswith("/portal") or p.startswith(_FREE):
            return None
        try:
            if not on_phone():
                return None
            if p == "/portal/logout":
                lock()
                return forget(redirect("/portal/phone"))
            if p == "/portal/login":
                return redirect("/portal/phone")
            if request.method != "GET" or "text/html" not in request.headers.get("Accept", ""):
                return None
            st = state(touch=True)
            if st["mode"] != "open":
                n = safe_next(re.sub(r"[?&]s1533=\d*$", "", request.full_path.rstrip("?")))
                import urllib.parse as up            # noqa: PLC0415
                return forget(redirect("/portal/phone" + ("?n=" + up.quote(n, safe="") if n else "")))
            w = sso_user(request) or {}
            if w.get("user") != st["login"]:
                k = request.args.get("s1533") or ""
                if k.isdigit() and 0 <= time.time() - int(k) < 10:   # the browser did not keep the sign-in: never a loop
                    return html(_page("Reception phone", '<p class=sub>Phone ka browser sign-in yaad nahi rakh raha. Dr Manoj ko bataiye.</p>'))
                q = re.sub(r"(^|&)s1533=\d*", "", request.query_string.decode("latin-1")).strip("&")
                return token(redirect(p + "?" + (q + "&" if q else "") + "s1533=%d" % time.time()), st["login"])
            to = LANDS.get(st["login"])
            if to and p.rstrip("/") == "/portal":
                return redirect(to)
        except Exception as ex:                      # noqa: BLE001 -- the portal as it was
            _warn("door: %r" % ex)
        return None

    @app.route("/portal/phone")
    def s1533_phone():
        if not on_phone():
            return redirect("/portal/phone/owner" if admin(request) else "/portal")
        at, a, nx = now(), request.args, safe_next(request.args.get("n"))
        st = state(at)
        if st["mode"] == "open" and not a.get("who") and a.get("p") not in PEOPLE:
            return token(redirect(nx or "/portal"), st["login"])
        lg = a.get("p") if a.get("p") in PEOPLE and allowed(a.get("p")) else (st["login"] if st["mode"] == "pin" and not a.get("who") else None)
        if lg:
            bad = {"1": "PIN ya password galat hai, dobara"}.get(a.get("bad"), "")
            if (a.get("wait") or "").isdigit():
                bad = "5 baar galat. %d minute baad dobara kijiye" % min(int(a["wait"]), 99)
            return html(pin_page(lg, bad, st["idle"] and lg == st["login"], nx))
        ppl, down = names(at, a.get("all") == "1")
        return html(who_page(at, ppl, down, a.get("all") == "1", nx))

    @app.route("/portal/phone/open", methods=["POST"])
    def s1533_open():
        import urllib.parse as up                    # noqa: PLC0415
        if not on_phone():
            return redirect("/portal/login")
        lg, nx = (request.form.get("p") or "").strip().lower(), safe_next(request.form.get("n"))
        if not allowed(lg):
            return redirect("/portal/phone?who=1")
        back = "/portal/phone?p=%s%s" % (lg, "&n=" + up.quote(nx, safe="") if nx else "")
        ip = G.client_ip(request)
        w = G.wait_minutes(lg, ip)
        if w:
            G.record(lg, ip, "blocked", "phone")
            return redirect("%s&wait=%d" % (back, w))
        how = check(lg, request.form.get("w"))
        G.record(lg, ip, "ok" if how else "fail", "phone")
        if not how:
            w = G.wait_minutes(lg, ip)
            return redirect(back + ("&wait=%d" % w if w else "&bad=1"))
        open_as(lg, how)
        return token(redirect(nx or "/portal"), lg)

    @app.route("/portal/phone/lock", methods=["POST"])
    def s1533_lock():
        if not on_phone():
            return redirect("/portal")
        lock()
        return forget(redirect("/portal/phone"))

    @app.route("/portal/phone/api/beat", methods=["POST"])
    def s1533_beat():
        """The strip's question every 20 seconds while the page is seen: whose is the phone now? a=1: it was used since the last one."""
        if not on_phone():
            return jsonify(mode="off")
        used = bool((request.get_json(silent=True) or {}).get("a"))
        w = sso_user(request) or {}
        st = state()
        if used and st["mode"] == "open" and w.get("user") == st["login"]:
            st = state(touch=True)
        r = jsonify(mode=st["mode"], login=st["login"], name=PEOPLE[st["login"]]["name"] if st["login"] else "", since=st["since"])
        r.headers["Cache-Control"] = "no-store"
        if used and st["mode"] == "open" and w.get("user") == st["login"] and time.time() - int(w.get("iat") or 0) > RENEW_S:
            token(r, st["login"])
        return r

    @app.route("/portal/phone/api/leave")
    def s1533_leave():
        """Shivani's home, from 15:45 (a Sunday: 15 minutes before her duty ends) until she punches out."""
        lg = str((sso_user(request) or {}).get("user") or "")
        r = jsonify(show=leaving(lg, now()))
        r.headers["Cache-Control"] = "no-store"
        return r

    @app.route("/portal/phone/strip.js")
    def s1533_strip_js():
        r = make_response(STRIP_JS)
        r.headers["Content-Type"] = "application/javascript; charset=utf-8"
        r.headers["Cache-Control"] = "no-cache"
        return r

    @app.route("/portal/phone/setup", methods=["GET", "POST"])
    def s1533_setup():
        if on_phone():
            return redirect("/portal/phone")
        say = ""
        if request.method == "POST" and on():
            i = use_code(request.form.get("c"))
            if i:
                r = forget(redirect("/portal/phone"))
                r.set_cookie(COOKIE, i + "." + _sig(i), max_age=400 * 86400, secure=True, httponly=True, samesite="Lax", path="/")
                return r
            say = "The code is wrong or too old. Make a new one on the Reception phone page."
        return html(setup_page(say))

    # ---- S1535 (S754, 22-Dec-2026): the test before step 2 -- can this phone's Chrome read the call recorder's folder and send a file? Nothing sent is kept.
    @app.route("/portal/phone/test")
    def s1535_test():
        return html(TEST_HTML) if on_phone() else redirect("/portal")

    @app.route("/portal/phone/test/api", methods=["POST"])
    def s1535_test_api():
        if not on_phone():
            return jsonify(ok=False), 403
        out = dict(ok=True)
        if request.args.get("f") == "1":             # the file itself: counted, its first bytes looked at, thrown away
            n, head, t0 = 0, b"", time.time()
            while n <= TEST_MAX:
                b = request.stream.read(65536)
                if not b:
                    break
                head, n = head or b[:12], n + len(b)
            out.update(bytes=n, audio=head[4:8] == b"ftyp" or head[:5] == b"#!AMR" or head[:3] == b"ID3", s=round(time.time() - t0, 1))
            note = dict(step="sent", bytes=n, audio=out["audio"], s=out["s"])
        else:
            b = request.get_json(silent=True)
            note = {str(k)[:12]: (v if isinstance(v, (int, bool)) else str(v)[:120]) for k, v in list((b if isinstance(b, dict) else {}).items())[:12]}
        c = con()
        try:
            c.execute("BEGIN IMMEDIATE")
            _kv(c, "rectest", {"rows": (_kv(c, "rectest").get("rows") or [])[-29:] + [dict(note, at=now().strftime(FMT))]})
            c.execute("COMMIT")
        finally:
            c.close()
        return jsonify(out)

    @app.route("/portal/phone/test/read")
    def s1535_test_read():
        if not admin(request):
            return jsonify(ok=False), 403
        c = con()
        try:
            return jsonify(ok=True, rows=_kv(c, "rectest").get("rows") or [])
        finally:
            c.close()

    @app.route("/portal/phone/owner")
    def s1533_owner():
        if not admin(request):
            return redirect("/portal/login" if not sso_user(request) else "/portal")
        return html(OWNER_HTML)

    @app.route("/portal/phone/owner/api", methods=["GET", "POST"])
    def s1533_owner_api():
        if not admin(request):
            return jsonify(ok=False, error="not_yours"), 403
        msg = ""
        if request.method == "POST":
            if request.headers.get("X-Desk") != "1":
                return jsonify(ok=False, error="bad_request"), 400
            ok, msg = owner_do(request.get_json(silent=True) or {})
            if not ok:
                return jsonify(ok=False, error=msg), 400
        r = jsonify(dict(owner_data(request.args.get("d")), ok=True, said=msg))
        r.headers["Cache-Control"] = "no-store"
        return r


def leaving(login, at):
    if login != "shivani":
        return False
    got = punches(at.date().isoformat())
    if not got:
        return False
    tr = [x for x in turns(got[0].get(login, [])) if x[0] <= at]
    if not tr or tr[-1][1] == "out":
        return False
    frm = dt.time(15, 45)
    if at.weekday() == 6:
        import calls_console as CC                   # noqa: PLC0415
        w = CC.roster_window(got[2][login], at.date().isoformat())
        if not w:
            return False
        frm = (w[1] - dt.timedelta(minutes=15)).time()
    return at.time() >= frm


# ------------------------------------------------------------------ the owner's page: what it does and shows
def _kv(c, k, v=None):
    if v is None:
        r = c.execute("SELECT v FROM kv WHERE k=?", (k,)).fetchone()
        return json.loads(r["v"]) if r else {}
    c.execute("INSERT OR REPLACE INTO kv (k, v) VALUES (?,?)", (k, json.dumps(v)))
    return v


def use_code(code):
    """The six digits from his page make THIS browser the reception phone (the one before it is let go). Five wrong tries void the code. -> the id or ''."""
    code = re.sub(r"\D", "", str(code or ""))
    c = con()
    try:
        c.execute("BEGIN IMMEDIATE")
        k, i = _kv(c, "code"), ""
        if k.get("h") and k.get("bad", 0) < 5 and time.time() < k.get("till", 0):
            if hmac.compare_digest(_hash(code or "0", k["salt"]), k["h"]):
                i, t = secrets.token_hex(8), now().strftime(FMT)
                c.execute("UPDATE device SET removed_at=? WHERE removed_at=''", (t,))
                c.execute("INSERT INTO device (id, set_at) VALUES (?,?)", (i, t))
                c.execute("DELETE FROM session")
                _kv(c, "code", {"used": t})
            else:
                _kv(c, "code", dict(k, bad=k.get("bad", 0) + 1))
        c.execute("COMMIT")
        return i
    finally:
        c.close()


def owner_do(b):
    act, lg, t = str(b.get("act") or ""), str(b.get("login") or ""), now().strftime(FMT)
    c = con()
    try:
        if act == "code":
            code, salt = "%06d" % secrets.randbelow(1000000), secrets.token_hex(16)
            _kv(c, "code", dict(h=_hash(code, salt), salt=salt, till=int(time.time()) + CODE_MIN * 60, bad=0))
            return True, code
        if act == "remove":
            c.execute("UPDATE device SET removed_at=? WHERE removed_at=''", (t,))
            return True, "The phone is an ordinary browser again."
        if lg not in PEOPLE:
            return False, "Not one of the names."
        if act == "pin":
            pin = str(b.get("pin") or "").strip()
            if not re.fullmatch(r"\d{4,6}", pin):
                return False, "A PIN is 4 to 6 digits."
            if len(set(pin)) == 1 or pin in "01234567890" or pin in "09876543210":
                return False, "Too easy to guess. Choose another."
            salt = secrets.token_hex(16)
            c.execute("UPDATE person SET salt=?, pin=?, pin_at=? WHERE login=?", (salt, _hash(pin, salt), t, lg))
            return True, "%s's PIN is set." % PEOPLE[lg]["name"]
        if act == "nopin":
            c.execute("UPDATE person SET salt='', pin='', pin_at='' WHERE login=?", (lg,))
            return True, "%s now uses the portal password." % PEOPLE[lg]["name"]
        if act in ("on", "off"):
            c.execute("UPDATE person SET off_at=? WHERE login=?", ("" if act == "on" else t, lg))
            return True, "%s %s use this phone." % (PEOPLE[lg]["name"], "can" if act == "on" else "cannot")
        return False, "Not known."
    finally:
        c.close()


def _hm(t):
    return "%d:%02d" % (t.hour, t.minute)


def day_rows(day, at):
    """The day as he reads it: who had the phone from when to when, and why."""
    segs, today = segments(day, at), day == at.date().isoformat()
    got = punches(day)
    P = got[0] if got else {}
    rows = []
    for i, (t, lg, why) in enumerate(segs):
        end = segs[i + 1][0] if i + 1 < len(segs) else None
        if lg is None:
            word = "Nobody was in"
        else:
            word = {"punch": "punched in", "left": "%s punched out" % (PEOPLE[segs[i - 1][1]]["name"] if i and segs[i - 1][1] else ""), "sign": "signed in"}[why]
            tr = turns(P.get(lg, []))
            if end is None and not today and tr and tr[-1][1] == "in":
                word += " · no punch-out"
        rows.append(dict(a=_hm(t), b=_hm(end) if end else ("now" if today else ""), name=PEOPLE[lg]["name"] if lg else "Nobody", color=PEOPLE[lg]["color"] if lg else "#8894A0", why=word))
    both = []
    A, B = [(lambda x: (x[0][0], x[-1][0] if x[-1][1] == "out" else None))(turns(P.get(k, []))) if P.get(k) else None for k in ("shivani", "alisha")]
    if A and B:
        a, ends = max(A[0], B[0]), [x for x in (A[1], B[1]) if x]
        z = min(ends) if ends else None
        if a <= at and (z is None or z > a):
            both = [_hm(a), _hm(z) if z else ("now" if today else "")]
    c = con()
    try:
        signs = [dict(at="%d:%s" % (int(r["at"][11:13]), r["at"][14:16]), name=PEOPLE[r["login"]]["name"], how=r["how"]) for r in
                 c.execute("SELECT at, login, how FROM sign WHERE at LIKE ? ORDER BY id", (day + "%",)) if r["login"] in PEOPLE]
    finally:
        c.close()
    return rows, both, signs, got is None


def owner_data(d=None):
    at = now()
    day = d if re.fullmatch(r"\d{4}-\d\d-\d\d", d or "") and d <= at.date().isoformat() else at.date().isoformat()
    try:
        dd = dt.date.fromisoformat(day)
    except ValueError:
        dd = at.date()
        day = dd.isoformat()
    c = con()
    try:
        dev = c.execute("SELECT set_at FROM device WHERE removed_at=''").fetchone()
        first = c.execute("SELECT MIN(set_at) m FROM device").fetchone()["m"] or ""
        ppl = {r["login"]: dict(r) for r in c.execute("SELECT login, off_at, pin<>'' AS pin FROM person")}
        s = c.execute("SELECT login, seen, locked FROM session WHERE id=1").fetchone()
    finally:
        c.close()
    rows, both, signs, unread = day_rows(day, at)
    segs = segments(at.date().isoformat(), at)
    h = segs[-1] if segs else None
    used = s and s["seen"][:10] == at.date().isoformat()
    return dict(set=dev["set_at"] if dev else "", first=first[:10], on=on(), day=day, today=day == at.date().isoformat(),
                prev=(dd - dt.timedelta(days=1)).isoformat(), next=(dd + dt.timedelta(days=1)).isoformat(), rows=rows, both=both, signs=signs, unread=unread,
                down=machine_down(at, punches(at.date().isoformat())),
                now=dict(name=PEOPLE[h[1]]["name"], color=PEOPLE[h[1]]["color"], since=_hm(h[0])) if h and h[1] else None,
                used="%d:%s" % (int(s["seen"][11:13]), s["seen"][14:16]) if used else "",
                people=[dict(login=lg, name=PEOPLE[lg]["name"], opens=PEOPLE[lg]["opens"], pin=bool(ppl.get(lg, {}).get("pin")), on=not ppl.get(lg, {}).get("off_at"),
                             login_ok=bool(role_of(lg))) for lg in ("shivani", "alisha", "shavez", "ranjit", "awdhesh")])


# ------------------------------------------------------------------ the pages
def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;").replace("'", "&#39;")


_CSS = """*{box-sizing:border-box}body{margin:0;background:#F4F6F5;color:#161C1A;font-family:Inter,-apple-system,system-ui,sans-serif;-webkit-text-size-adjust:100%}
.bar{display:flex;align-items:center;justify-content:space-between;gap:10px;background:#161C1A;color:#fff;padding:0 16px;min-height:56px}.bar b{font-size:15px}.bar span{font-size:13px;color:#C9D1CD}
.bar a{display:inline-flex;align-items:center;min-height:44px;padding:0 14px;border-radius:8px;background:#fff;color:#161C1A;font-size:15px;font-weight:800;text-decoration:none}
main{max-width:480px;margin:0 auto;padding:28px 16px;display:flex;flex-direction:column;gap:12px}h1{margin:0 0 4px;font-size:20px;font-weight:800}.sub{font-size:13px;color:#5B6661;margin:0;padding:6px 2px}.sub a{color:#1D5B8C;font-weight:700;display:inline-block;padding:10px 0}
.nm{display:flex;align-items:center;gap:14px;min-height:84px;padding:0 16px;border:1px solid #D9DFDB;border-radius:14px;background:#fff;color:#161C1A;text-decoration:none}.nm b{flex:1;font-size:19px;font-weight:800}.nm i{font-style:normal;font-size:13px;color:#0E6E5C;font-weight:700}
.o{flex:none;width:48px;height:48px;border-radius:50%;color:#fff;display:flex;align-items:center;justify-content:center;font-size:19px;font-weight:800}
form{display:flex;flex-direction:column;align-items:center;gap:12px;margin:0;padding:0 8px}form .o{width:60px;height:60px;font-size:24px}form h1{margin:0}.st{min-height:20px;font-size:14px;font-weight:600;color:#47524D;text-align:center}.st.bad{color:#B3261E}
.bx{width:100%;display:flex;border:2px solid;border-radius:12px;background:#fff;overflow:hidden}.bx input{flex:1;min-width:0;height:54px;padding:0 14px;border:0;background:transparent;color:#161C1A;font:inherit;font-size:17px;outline:0}.bx:focus-within{box-shadow:0 0 0 3px rgba(29,91,140,.28)}.bx button{min-width:92px;border:0;background:transparent;color:#1D5B8C;font:inherit;font-size:14px;font-weight:700}
.go{width:100%;height:54px;border:0;border-radius:12px;color:#fff;font:inherit;font-size:16px;font-weight:800}"""


def _page(title, main, bar="", js=""):
    return ('<!doctype html><html lang=hi-Latn><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1,viewport-fit=cover">'
            '<title>' + esc(title) + '</title><link rel=manifest href="/portal/manifest.webmanifest"><style>' + _CSS + '</style></head><body>' +
            (bar or '<div class=bar><b>' + esc(title) + '</b></div>') + '<main>' + main + '</main>' + ('<script>' + js + '</script>' if js else '') + '</body></html>')


# the page asks every 10 seconds: a punch opens the phone by itself; a new name on the list is drawn
_WATCH = ("setInterval(function(){if(document.hidden)return;fetch('/portal/phone/api/beat',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:'{}'})"
          ".then(function(r){return r.json();}).then(function(s){if(s.mode==='open')location.replace('/portal/phone'+N);else R();}).catch(function(){});},10000);")


def _n(nx):
    return "&n=" + esc(__import__("urllib.parse").parse.quote(nx, safe="")) if nx else ""


def who_page(at, ppl, down, every, nx=""):
    b = '<h1>Phone par kaun hai?</h1>'
    for lg, inn in ppl:
        p = PEOPLE[lg]
        b += ('<a class=nm href="/portal/phone?p=%s%s"><span class=o aria-hidden=true style="background:%s">%s</span><b>%s</b>%s</a>'
              % (lg, _n(nx), p["color"], p["name"][0], p["name"], '<i>%s ✓</i>' % inn if inn else ''))
    if down:
        b += '<p class=sub>Attendance machine abhi nahi chal rahi. Apna naam dabaiye.</p>'
    elif every:
        b += '<p class=sub><a href="/portal/phone?who=1%s">← Wapas</a></p>' % _n(nx)
    else:
        b += '<p class=sub>%sNaam nahi dikh raha? Pehle attendance lagaiye.<br><a href="/portal/phone?who=1&amp;all=1%s">Machine band hai? Yahan dabaiye</a></p>' % ("" if ppl else "Abhi kisi ne punch nahi kiya. ", _n(nx))
    bar = '<div class=bar><b>Reception phone</b><span>%s · %s</span></div>' % (at.strftime("%a %d-%b"), _hm(at))
    return _page("Reception phone", b, bar, "var N='';function R(){fetch(location.href,{credentials:'same-origin',cache:'no-store'}).then(function(r){return r.text();}).then(function(t){var d=new DOMParser().parseFromString(t,'text/html');['main','.bar'].forEach(function(q){var a=document.querySelector(q),b=d.querySelector(q);if(a&&b&&a.innerHTML!==b.innerHTML)a.innerHTML=b.innerHTML;});}).catch(function(){});}" + _WATCH)


def pin_page(lg, bad="", idle=False, nx=""):
    p = PEOPLE[lg]
    say = bad or ("%d minute se phone band tha" % IDLE_MIN if idle else "Apna PIN ya password daaliye")
    b = ('<form method=post action="/portal/phone/open" autocomplete=off><input type=hidden name=p value=%s><input type=hidden name=n value="%s">'
         '<span class=o aria-hidden=true style="background:%s">%s</span><h1>%s</h1><div class="st%s" role=status>%s</div>'
         '<div class=bx style="border-color:%s"><input id=w name=w type=password aria-label="PIN ya password" placeholder="PIN ya password" autocomplete=off autocapitalize=none spellcheck=false required autofocus>'
         '<button type=button id=e>Dekhein</button></div><button class=go style="background:%s">Kholein</button>'
         '<p class=sub>PIN yaad nahi? Portal wala password daaliye.</p></form>'
         % (lg, esc(nx), p["color"], p["name"][0], p["name"], " bad" if bad else "", esc(say), p["color"], p["color"]))
    bar = '<div class=bar><a href="/portal/phone?who=1%s">← %s</a></div>' % (_n(nx), "Main %s nahi" % p["name"] if idle else "Naam")
    return _page("Reception phone", b, bar, "var N='';function R(){}var w=document.getElementById('w'),e=document.getElementById('e');e.onclick=function(){var s=w.type==='password';w.type=s?'text':'password';e.textContent=s?'Chhupayein':'Dekhein';w.focus();};" + _WATCH)


def setup_page(say=""):
    b = ('<form method=post autocomplete=off><h1>Set up the reception phone</h1><div class="st%s" role=status>%s</div>'
         '<div class=bx style="border-color:#14456E"><input name=c inputmode=numeric aria-label="Six digit code" placeholder="6 digit code" autocomplete=off required autofocus></div>'
         '<button class=go style="background:#14456E">Set up this phone</button></form>' % (" bad" if say else "", esc(say) if say else "The code is on the Reception phone page of Dr Manoj&#39;s portal."))
    return _page("Reception phone", b.replace("&amp;#39;", "&#39;"))


STRIP_JS = r"""/* S1533: the name strip of the reception phone */
(function(){var b=document.getElementById('s1533strip');if(!b||window.__s1533)return;window.__s1533=1;var me=b.getAttribute('data-who'),used=1,typed=0,held=0,busy=0;
['pointerdown','keydown','touchstart','wheel'].forEach(function(e){document.addEventListener(e,function(){used=1;},{capture:true,passive:true});});
document.addEventListener('input',function(){typed=Date.now();used=1;},true);
function toast(t){var x=document.getElementById('s1533say');if(!x){x=document.createElement('div');x.id='s1533say';x.setAttribute('role','status');
x.style.cssText='position:fixed;left:12px;right:12px;bottom:14px;z-index:2147483000;background:#161C1A;color:#fff;border-radius:10px;padding:14px;font:600 14px/1.4 system-ui,sans-serif';document.body.appendChild(x);}x.textContent=t;}
/* another name has the phone: go there; a half-written entry gets up to two minutes to be saved first (it is still sent in the old name) */
function leave(s){if(s.mode==='open'&&Date.now()-typed<30000){if(!held)held=Date.now();if(Date.now()-held<120000){toast(s.name+' ne punch kiya. Yeh entry save kijiye, phir phone '+s.name+' ka khulega.');return;}}
location.replace(s.mode==='open'?'/portal':'/portal/phone');}
function beat(){if(document.hidden||busy)return;busy=1;var a=used;used=0;fetch('/portal/phone/api/beat',{method:'POST',credentials:'same-origin',cache:'no-store',headers:{'Content-Type':'application/json'},body:JSON.stringify({a:a})})
.then(function(r){return r.ok?r.json():null;}).then(function(s){busy=0;if(!s||s.mode==='off')return;if(s.mode!=='open'||s.login!==me){leave(s);return;}
var t=document.getElementById('s1533t');if(t&&s.since)t.textContent='phone par, '+s.since.replace(/^0/,'')+' se';}).catch(function(){busy=0;used=used||a;});}
beat();setInterval(beat,20000);document.addEventListener('visibilitychange',beat);window.addEventListener('pageshow',function(e){if(e.persisted)beat();});})();
"""

TEST_MAX = 80 * 1024 * 1024
TEST_HTML = r"""<!doctype html><html lang=en><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Recording test</title><style>
*{box-sizing:border-box}[hidden]{display:none!important}body{margin:0;background:#E9EDF1;color:#12181F;font:16px/1.45 "Segoe UI",Inter,system-ui,sans-serif}.bar{background:#14456E;color:#fff;padding:14px;font-weight:700}
main{max-width:480px;margin:0 auto;padding:16px;display:flex;flex-direction:column;gap:14px}button{font:inherit;font-weight:700;min-height:54px;border:0;border-radius:10px;background:#14456E;color:#fff}
#say{background:#fff;border:1px solid #D3DAE0;border-radius:10px;padding:14px;font-weight:600}#say.g{border-color:#1E7A45;color:#1E7A45}#say.b{border-color:#A3301F;color:#A3301F}p{margin:0}</style></head>
<body><div class=bar>Recording test</div><main><p>Press the button. Open <b>Recordings</b>, then <b>Call</b>, press <b>Use this folder</b>, then <b>Allow</b>. If Chrome offers <b>Allow on every visit</b>, choose that.</p>
<button type=button id=b>Choose the recordings folder</button><div id=say role=status>Waiting for you.</div><p>One recording is sent to our own server to see that it arrives. It is not kept.</p></main>
<script>(function(){var U='/portal/phone/test/api',S=document.getElementById('say'),B=document.getElementById('b');
function say(t,c){S.textContent=t;S.className=c||'';}function note(o){return fetch(U,{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify(o)}).catch(function(){});}
/* a file's name never leaves the phone: only its shape (letters = a, a digit = 9) */
function shape(n){return n.replace(/[0-9]/g,'9').replace(/[^\x00-\x7f]/g,'u').replace(/[A-Za-z]+/g,'a');}
function db(){return new Promise(function(ok,no){var r=indexedDB.open('s1535',1);r.onupgradeneeded=function(){r.result.createObjectStore('h');};r.onsuccess=function(){ok(r.result);};r.onerror=function(){no(r.error);};});}
async function keep(h){var d=await db();return new Promise(function(ok,no){var t=d.transaction('h','readwrite');t.objectStore('h').put(h,'dir');t.oncomplete=ok;t.onerror=function(){no(t.error);};});}
async function kept(){var d=await db();return new Promise(function(ok){var q=d.transaction('h').objectStore('h').get('dir');q.onsuccess=function(){ok(q.result||null);};q.onerror=function(){ok(null);};});}
async function run(h,again){say('Reading the folder…');var dirs=0,names=[],best=null,t0=Date.now();
for await(var e of h.values()){if(e.kind==='file')names.push(e);else dirs++;}
/* the newest: by the date and time in the name, then by the file's own time among the first few */
var key=function(x){var m=/(\d{6})_(\d{6})\D*$/.exec(x.name.replace(/\.[^.]*$/,''));return m?m[1]+m[2]:'';};names.sort(function(a,b){return key(a)<key(b)?1:-1;});
for(var i=0;i<Math.min(names.length,5);i++){var f=await names[i].getFile();if(/\.(m4a|amr|3ga|mp3|aac|wav|ogg)$/i.test(f.name)&&(!best||f.lastModified>best.lastModified))best=f;}
await note({step:again?'read again':'read',files:names.length,dirs:dirs,ms:Date.now()-t0,shape:best?shape(best.name):'',size:best?best.size:0,ageh:best?Math.round((Date.now()-best.lastModified)/36e5):-1});
if(!best){say(names.length||dirs?'The folder opened, but no recording is in it. Press the button and choose Recordings, then Call.':'The folder is empty. Press the button and choose Recordings, then Call.','b');return;}
say('Sending one recording ('+Math.round(best.size/1024)+' KB)…');var r=await fetch(U+'?f=1',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/octet-stream'},body:best}),j=await r.json();
if(j.ok&&j.bytes===best.size)say(again==='tap'?'It arrived, after one tap. The test is complete.':again?'It works by itself too. The test is complete.':'It arrived. '+names.length+' recordings are in the folder. Now close this page fully and open it once more.','g');else{await note({step:'size differs',sent:best.size,got:j.bytes||0});say('It did not arrive whole. Tell Claude.','b');}}
function bad(w,e){note({step:w,error:((e&&e.name)||'')+' '+((e&&e.message)||'')});say(e&&e.name==='AbortError'?'No folder was chosen. Press the button again.':'This did not work: '+((e&&e.name)||'')+'. Tell Claude.','b');}
B.onclick=async function(){try{if(!window.showDirectoryPicker){await note({step:'no picker'});say('This Chrome cannot open a folder. Tell Claude.','b');return;}
var h=await window.showDirectoryPicker({id:'s1535',mode:'read'});await keep(h);note({step:'permission',state:await h.queryPermission({mode:'read'})});await run(h,false);}catch(e){bad('choose',e);}};
(async function(){try{await note({step:'open',picker:!!window.showDirectoryPicker,app:matchMedia('(display-mode: standalone)').matches});var h=await kept();if(!h)return;var p=await h.queryPermission({mode:'read'});await note({step:'second open',state:p});
if(p==='granted'){await run(h,true);return;}say('The folder is remembered, but Chrome wants one tap.');B.textContent='Open the folder again';B.onclick=async function(){try{var q=await h.requestPermission({mode:'read'});await note({step:'asked again',state:q});if(q==='granted')await run(h,'tap');else say('Not allowed. Press again and choose Allow on every visit.','b');}catch(e){bad('again',e);}};}catch(e){bad('second',e);}})();
})();</script></body></html>"""

OWNER_HTML = r"""<!doctype html><html lang=en><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1,viewport-fit=cover"><title>Reception phone</title><style>
*{box-sizing:border-box}[hidden]{display:none!important}body{margin:0;background:#E9EDF1;color:#12181F;font:14px/1.35 "Segoe UI",Inter,system-ui,sans-serif;-webkit-text-size-adjust:100%}
.bar{display:flex;align-items:center;gap:12px;background:#14456E;color:#fff;padding:0 14px;min-height:52px}.bar a{display:flex;align-items:center;min-height:44px;color:#fff;font-weight:700;text-decoration:none}.bar h1{margin:0;font-size:16px}
main{max-width:640px;margin:0 auto;padding:10px;display:flex;flex-direction:column;gap:10px}section{background:#fff;border:1px solid #D3DAE0;border-radius:10px;overflow:hidden}h2{margin:0;padding:10px 12px 6px;font-size:14px;color:#14456E}
.r{display:flex;align-items:center;gap:10px;min-height:48px;padding:4px 12px;border-top:1px solid #E6EAEE;flex-wrap:wrap}.r>b,.r>.g{flex:1;min-width:0}.m{font-size:13px;color:#4A5560}.dot{flex:none;width:10px;height:10px;border-radius:50%}.t{flex:none;width:108px;white-space:nowrap;font-variant-numeric:tabular-nums}
button{font:inherit;font-size:13px;font-weight:700;min-height:44px;padding:0 12px;border:1px solid #14456E;border-radius:8px;background:#fff;color:#14456E;cursor:pointer}button.f{background:#14456E;color:#fff}button.d{border-color:#A3301F;color:#A3301F}button:disabled{opacity:.45;cursor:default}
input{font:inherit;min-height:44px;padding:0 10px;border:1px solid #8894A0;border-radius:8px;width:120px}.big{font-size:19px;font-weight:700}.code{font-size:30px;font-weight:700;letter-spacing:4px}.p{padding:0 12px 12px;margin:0}.u{font-weight:700}
.say{background:#12181F;color:#fff;border-radius:8px;padding:12px;font-weight:600}.warn{background:#FFF1D2;border-color:#EBD3A0;padding:10px 12px}.pn{display:flex;gap:8px;width:100%;padding-bottom:6px}.day{display:flex;align-items:center;gap:6px;padding:4px 12px 4px 4px}.day h2{flex:1;padding:0 8px}
</style></head><body><div class=bar><a href="/portal">← Portal</a><h1>Reception phone</h1></div><main>
<div class=say id=say role=status hidden></div><section class=warn id=warn hidden></section>
<section id=nowbox><h2>Now</h2><div class=r id=now></div></section>
<section><div class=day><h2 id=dh></h2><button type=button id=pv aria-label="Day before">←</button><button type=button id=nx aria-label="Day after">→</button></div><div id=rows></div></section>
<section><h2>Who can use this phone</h2><div id=ppl></div><p class="p m">A PIN opens this phone only. The portal password always works here too.</p></section>
<section><h2>The phone itself</h2><div id=dev></div></section></main>
<script>(function(){function $(i){return document.getElementById(i);}function el(t,c,x){var e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e;}
var U='/portal/phone/owner/api',D='',CODE='',OPEN='',h;var W=['Sun','Mon','Tue','Wed','Thu','Fri','Sat'],M=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
function dh(s){var p=s.split('-').map(Number),d=new Date(p[0],p[1]-1,p[2]);return W[d.getDay()]+' '+p[2]+'-'+M[p[1]-1];}
function say(t){var s=$('say');s.hidden=!t;s.textContent=t||'';clearTimeout(h);if(t)h=setTimeout(function(){s.hidden=true;},6000);}
function get(){return fetch(U+(D?'?d='+D:''),{credentials:'same-origin',cache:'no-store'}).then(function(r){return r.json();}).then(draw).catch(function(){say('Could not be read just now. Try again in a minute.');});}
function post(b,f){fetch(U+(D?'?d='+D:''),{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json','X-Desk':'1'},body:JSON.stringify(b)}).then(function(r){return r.json();}).then(function(j){if(!j.ok){say(j.error);return;}if(f)f(j);else say(j.said);draw(j);}).catch(function(){say('Not saved. Try again.');});}
function two(b,f){var w=b.textContent,k=0,t;b.onclick=function(){if(k){clearTimeout(t);k=0;b.textContent=w;f();return;}k=1;b.textContent='Sure?';t=setTimeout(function(){k=0;b.textContent=w;},4000);};}
function draw(j){if(!j||!j.ok){say('Could not be read just now.');return;}var x,w=$('warn');w.hidden=j.on&&!(j.down&&j.set);w.textContent=!j.on?'Switched off: the phone works as an ordinary browser.':'The attendance machine is not answering. Staff choose their name and enter the PIN or password.';
$('nowbox').hidden=!j.set;x=$('now');x.textContent='';if(j.now){var d=el('span','dot');d.style.background=j.now.color;x.appendChild(d);x.appendChild(el('span','big',j.now.name));x.appendChild(el('span','g m','since '+j.now.since+(j.used?' · phone last used '+j.used:'')));}else x.appendChild(el('span','g','Nobody has it now.'));
$('dh').textContent=(j.today?'Today, ':'')+dh(j.day);$('pv').onclick=function(){D=j.prev;get();};$('nx').disabled=j.today;$('nx').onclick=function(){D=j.next;get();};$('pv').disabled=!j.first||j.day<=j.first;
x=$('rows');x.textContent='';if(j.unread)x.appendChild(el('div','r','The punches could not be read just now.'));else if(!j.rows.length)x.appendChild(el('div','r m','Nobody had the phone.'));
j.rows.forEach(function(r){var l=el('div','r'),d=el('span','dot');d.style.background=r.color;l.appendChild(el('span','t',r.a+(r.b?' to '+r.b:' on')));l.appendChild(d);l.appendChild(el('b',null,r.name));l.appendChild(el('span','m',r.why));x.appendChild(l);});
if(j.both.length)x.appendChild(el('div','r m','Shivani and Alisha both in: '+j.both[0]+(j.both[1]?' to '+j.both[1]:' on')));
j.signs.forEach(function(s){x.appendChild(el('div','r m',s.at+' · '+s.name+' opened it with the '+(s.how==='pin'?'PIN':'password')));});
if(!OPEN){x=$('ppl');x.textContent='';j.people.forEach(function(p){var l=el('div','r'),g=el('span','g');g.appendChild(el('b',null,p.name));g.appendChild(el('div','m',!p.login_ok?'portal login is off':p.on?p.opens:'cannot use this phone'));l.appendChild(g);
 var b=el('button',null,p.pin?'Change PIN':'Set PIN');b.type='button';b.disabled=!p.on;b.onclick=function(){if(OPEN===p.login){OPEN='';get();return;}if(OPEN)return;OPEN=p.login;var q=el('div','pn'),i=el('input');i.inputMode='numeric';i.maxLength=6;i.autocomplete='off';i.placeholder='4 to 6 digits';i.setAttribute('aria-label','PIN for '+p.name);
  var s=el('button','f','Save');s.type='button';s.onclick=function(){post({act:'pin',login:p.login,pin:i.value},function(r){OPEN='';say(r.said);});};q.appendChild(i);q.appendChild(s);b.textContent='Cancel';l.appendChild(q);i.focus();};l.appendChild(b);
 var o=el('button',p.on?'d':null,p.on?'Stop':'Allow');o.type='button';if(p.on)two(o,function(){post({act:'off',login:p.login});});else o.onclick=function(){post({act:'on',login:p.login});};l.appendChild(o);x.appendChild(l);});}
x=$('dev');x.textContent='';var l=el('div','r');l.appendChild(el('span','g',j.set?'Set up on '+dh(j.set.slice(0,10))+', '+j.set.slice(11,16).replace(/^0/,''):'Not set up yet.'));
var c=el('button',j.set?null:'f',j.set?'Set up another':'Get the code');c.type='button';c.onclick=function(){post({act:'code'},function(r){CODE=r.said;});};l.appendChild(c);if(j.set){var z=el('button','d','Remove');z.type='button';two(z,function(){CODE='';post({act:'remove'});});l.appendChild(z);}x.appendChild(l);
if(CODE){var q=el('div','p');q.appendChild(el('div','code',CODE));q.appendChild(el('div','m','Works for 10 minutes. On the reception phone, open this in Chrome and enter the code:'));var u=el('div','u','https://followup.dr-manoj.in');u.appendChild(document.createElement('wbr'));u.appendChild(document.createTextNode('/portal/phone/setup'));q.appendChild(u);x.appendChild(q);}}
get();setInterval(function(){if(!document.hidden&&!OPEN)get();},30000);})();</script></body></html>"""


if __name__ == "__main__":                           # makes the store when it is not there; prints counts only
    init()
    _c = con()
    print("PHONE_DESK %s: people %d, set up %s" % (KIT, _c.execute("SELECT COUNT(*) FROM person").fetchone()[0], bool(_c.execute("SELECT 1 FROM device WHERE removed_at=''").fetchone())))
    _c.close()

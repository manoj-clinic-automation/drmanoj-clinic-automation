"""login_walk.py -- S1655_LOGIN_WALK (the parent, S788, 26-Dec-2026; plan D6b, claude/D6B_PAGES_BY_LOGIN_PLAN.md).

Every night, each clinic login's home and the tiles on it are opened AS THAT LOGIN, and the owner-only pages are tried as every
staff login. No password is read, typed or stored: the box signs its own short cookie (clinic_sso.make_token, the secret from
/root/portal/portal_config.py or the environment -- never printed, never written), 120 seconds, for that login's real role from
the users store, and sends it through the web server on this machine, as the person's phone would.

  python3 login_walk.py --run        cron 05:45 (# S1655_LOGIN_WALK, with S1624's run mark); off: /root/finance/_off/S1655_WALK_OFF
  python3 login_walk.py --report     the last run in words (no page content, no patient data)
  python3 login_walk.py --probe      the owner's home once as him (the installer's proof that the secret, the store and the cookie work)

It READS only:
  * GET only -- this file has no other verb. The cookie lives in this process's memory and is sent to HOST alone. A redirect is followed (same host, 3 at most) with the same cookie.
  * A page that writes when it is opened is never walked: the GET census (CENSUS_SKIP below, S788's read of every GET handler of
    the four apps) and the guard -- every clinic database's PRAGMA data_version (read only) before and after each page; a page after
    which one moved is written to login_walk_learned.json and is not opened again (S3 'writes on open', for the parent to judge).
  * Links carrying a long number (a patient's page), files, downloads, doors (/api/, /next) and other hosts are not followed.
Findings go to the doctor through doctor_core's own reconcile() as the check 'logins' (no doctor_core change):
  S1  an owner-only page answers a staff login with its content
  S2  a login's home does not open . a tile on a login's home does not open for that login (404, 5xx, refused, back to home, empty)
  S2  the walk could not run (the secret, the users store or the web server not reachable)
  S3  a grant for a login the store does not have (or switched off) . a grant naming a tile no portal file names . a page writes on open
Until login_walk_config.json says "calibrated": true, every finding is S3 and says 'Calibration:' -- the parent reads the first runs
and sets it (DOCTOR_CHECKS row 'logins').

S1674_LOGIN_WALK_CALIBRATE (the parent, S792, 26-Dec-2026) -- the first run (17:11, 37 findings) read one by one; the walk now:
  * follows a home's links from its MARKUP only -- a link that lives inside a script (the 'Subah ki entry' line, the R&M tile's
    opener) is drawn only for the logins it is for, so it is not a tile of everyone's (11 of the 37);
  * counts a tile that hands over to another app (a redirect off this host, /portal/go/...) as opening (3);
  * counts a page whose text is drawn by its own script (200, short text, a <script>) as opening, not 'empty' (2);
  * knows a login's OWN home (tile_grants.json 'home', Amir's /finance/amir): sent there is 'sent back to the home', and an owner-only
    page answers only when the reply is THAT page (the 3 'owner-only' were the gate sending Amir to his own home);
  * config home_by_design: pages that send a login home when nothing is switched on for it (Stock milaan, Subah) -- not a finding (2);
  * a 'writes on open' is believed only when the same database moves on a SECOND open and stays still for one second with no
    request (5 of the 8 were a busy database written by its own jobs at the same moment);
  * grants: a mask naming a tile that is gone hides nothing, and a switched-off login's grant opens nothing -- neither is a finding;
    an extra naming a tile that is gone, and a grant for a login the store does not have, stay S3;
  * a staff login's tile answering a server error (5xx or a traceback) is S1; any other tile that does not open, S2. Writes /root/finance/logs/login_walk.json (per login: counts, broken addresses with digits
masked, page title hashes -- never a page body). Standard library only.

S1687_WALK_GUARD_TABLES (the parent, S800, 26-Dec-2026; F-2480's test folded into the walk): the guard reads every table's highest
rowid beside PRAGMA data_version (read only, the same connections). A confirmed 'writes on open' now NAMES the table(s) whose rows
were added or removed by the open -- or says 'no row added or removed' (an update in place, or another process's commit at the same
moment). The three rows the first runs learned (/finance/lab/statement, /b/changes, /pending) are cleared by the kit's installer so
the next 05:45 walk opens them again under this guard and names the table, or finds none."""
import datetime as dt
import glob
import hashlib
import http.client
import importlib.util
import json
import os
import re
import socket
import sqlite3
import ssl
import sys
import time
import urllib.parse

KIT = "S1655_LOGIN_WALK"
E = os.environ.get
HERE = os.path.dirname(os.path.abspath(__file__))
PORTAL = E("WALK_PORTAL_DIR") or "/root/portal"
FIN = E("WALK_FIN_DIR") or "/root/finance"
USERS = E("WALK_USERS") or E("CLINIC_USERS_FILE") or os.path.join(PORTAL, "clinic_users.json")
GRANTS = E("WALK_GRANTS") or os.path.join(PORTAL, "tile_grants.json")
CONFIG = E("WALK_CONFIG") or os.path.join(HERE, "login_walk_config.json")
LEARNED = E("WALK_LEARNED") or os.path.join(HERE, "login_walk_learned.json")
OUT = E("WALK_OUT") or os.path.join(FIN, "logs", "login_walk.json")
OFF = E("WALK_OFF") or os.path.join(FIN, "_off", "S1655_WALK_OFF")
HOST = E("WALK_HOST") or "followup.dr-manoj.in"
CONNECT = E("WALK_CONNECT") or ""                       # '' = HOST as the world sees it (the box answers itself); host:port to aim elsewhere
TLS = E("WALK_TLS", "1") != "0"
DB_GLOBS = (E("WALK_DBS") or "/root/finance/*.db:/root/portal/*.db:/root/portal/*/*.db:/root/assetapp/*.db:/root/staff_register/*.db:"
            "/root/labdata/lab.db:/root/wa/*.db:/root/followup_tracker/*.db").split(":")
OWNER = "manoj"
AGENT = "clinic-doctor-walk/1"
TTL = 120
GAP = float(E("WALK_GAP") or 0.1)
CHECK = "logins"

# S788's GET census (D:\Downloads\ClaudeCowork\S788\S788_GET_CENSUS.txt): pages whose GET writes something a person would see
# as theirs -- an 'opened by', a 'read' / 'seen' mark, a queue claim, a session, a list taken, a verdict made on view.
CENSUS_SKIP = (
    "/portal/inbox", "/portal/messages", "/portal/phone", "/finance/slips/pending", "/finance/checks", "/finance/tasks",
    "/finance/records/file/", "/finance/records/checks", "/finance/stock/page/amir", "/finance/porders/flow",
    "/finance/sanjeevni/marg-watch", "/finance/darpan/kal/api", "/finance/api/day/", "/finance/staff/easy/api",
    "/finance/api/supplier-msg", "/finance/api/lab/msg", "/finance/purchase/api/neft-state", "/finance/stockmatch/api",
    "/finance/packs/gst/api", "/finance/health", "/finance/api/health", "/finance/api/tile")
NEVER = re.compile(r"(/api/|/api$|/next\b|/logout|/login|/file/|/files/|/media/|/photo/|/download|/print\b|\.(pdf|xlsx|xls|csv|zip|jpe?g|png|webp|txt|json)$)", re.I)
LONG_NO = re.compile(r"\d{5,}")
REFUSE_WORDS = ("not permitted", "not allowed", "no_role_here", "access denied", "only the doctor", "अनुमति नहीं", "आपके लिए नहीं")
HOME_BY_DESIGN = ("/finance/stockmatch", "/finance/subah")    # S1674: these send a login home when nothing is switched on for it
CONTROL_S = float(E("WALK_CONTROL_S") or 1.0)                  # S1674: the still second after a suspected write
_OWN_HOME = {"path": ""}                                       # S1674: the login being walked's own home (tile_grants 'home'), set per login
DEFAULT_CONFIG = {"calibrated": False, "max_links": 40,
                  "owner_only": ["/finance/console", "/finance/console/api/doctor", "/finance/console/api/plan", "/finance/packs/tax",
                                 "/finance/packs/gst", "/finance/packs/errors", "/scanapp/switches", "/portal/users"],
                  "skip": [], "home_by_design": list(HOME_BY_DESIGN)}


def now():
    v = E("WALK_NOW", "")
    return dt.datetime.fromisoformat(v) if v else (dt.datetime.utcnow() + dt.timedelta(hours=5, minutes=30)).replace(microsecond=0)


def stamp(t=None):
    return (t or now()).strftime("%Y-%m-%d %H:%M:%S")


def mask(s):
    return LONG_NO.sub("#", str(s or ""))


def _load(path, default):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return default


def _save(path, data):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp = path + ".s1655tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=1, sort_keys=True)
    os.replace(tmp, path)


def _module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


class Blind(Exception):
    """The walk cannot run: said in words, never with a secret in them."""


def secret():
    s = E("CLINIC_SSO_SECRET", "")
    if not s:
        p = os.path.join(PORTAL, "portal_config.py")
        if os.path.exists(p):
            try:
                s = getattr(_module("_s1655_cfg", p), "CLINIC_SSO_SECRET", "") or ""
            except Exception as ex:                                 # noqa: BLE001
                raise Blind("the portal's configuration could not be read (%s)" % type(ex).__name__)
    if not s or not str(s).strip():
        raise Blind("no SSO secret on this machine -- the walk can only run where the portal signs its cookies")
    return str(s)


def store():
    d = _load(USERS, None)
    if not isinstance(d, dict) or not isinstance(d.get("users"), dict):
        raise Blind("the users store cannot be read")
    return d


# ============================================================================================ one GET through this machine's web server
class _Conn(http.client.HTTPSConnection):
    """HTTPS to CONNECT (when set), named as HOST: the certificate is HOST's and is checked."""

    def connect(self):
        if not CONNECT:
            return http.client.HTTPSConnection.connect(self)
        h, p = CONNECT.rsplit(":", 1)
        sock = socket.create_connection((h, int(p)), self.timeout)
        self.sock = self._context.wrap_socket(sock, server_hostname=HOST)


def get(path, cookie):
    """-> (code, location, body text) for one GET; GET is the only verb in this file."""
    hdr = {"Host": HOST, "User-Agent": AGENT, "Accept": "text/html", "Cookie": "clinic_sso=" + cookie, "X-Doctor-Walk": KIT}
    if TLS:
        c = _Conn(HOST, timeout=30, context=ssl.create_default_context())
    else:
        h, p = CONNECT.rsplit(":", 1)
        c = http.client.HTTPConnection(h, int(p), timeout=30)
    try:
        c.request("GET", path, headers=hdr)
        r = c.getresponse()
        body = r.read(600000).decode("utf-8", "replace")
        return r.status, r.getheader("Location") or "", body
    finally:
        c.close()


# ============================================================================================ the guard: did a page write?
class Guard:
    def __init__(self):
        self.cons = []
        for g in DB_GLOBS:
            for p in sorted(glob.glob(g)):
                if os.path.getsize(p) == 0:
                    continue
                try:
                    c = sqlite3.connect("file:%s?mode=ro" % urllib.parse.quote(p), uri=True, timeout=5)
                    c.execute("PRAGMA data_version").fetchone()
                    tabs = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]
                    self.cons.append((p, c, tabs))
                except sqlite3.Error:
                    pass

    def mark(self):
        """-> {path: (data_version, {table: highest rowid})}; None for a database that does not answer. S1687: the rowids beside the
        version, so a move can be laid at a table's door. A table that does not answer (WITHOUT ROWID, or busy) is left out of that mark."""
        out = {}
        for p, c, tabs in self.cons:
            try:
                ver = c.execute("PRAGMA data_version").fetchone()[0]
            except sqlite3.Error:
                out[p] = None
                continue
            rows = {}
            for tname in tabs:
                try:
                    rows[tname] = c.execute('SELECT max(rowid) FROM "%s"' % tname.replace('"', '""')).fetchone()[0]
                except sqlite3.OperationalError as ex:
                    if "rowid" in str(ex).lower() or "no such" in str(ex).lower():
                        continue                                          # a WITHOUT ROWID table (or one gone since): not judged by rows
                    break                                                 # busy: the rest of this database is not judged by rows this time
                except sqlite3.Error:
                    break
            out[p] = (ver, rows)
        return out

    @staticmethod
    def moved(a, b):
        return sorted(os.path.basename(p) for p in a if a.get(p) is not None and b.get(p) is not None and a[p][0] != b[p][0])

    @staticmethod
    def tables(a, b):
        """S1687: for each database that moved between two marks, the tables whose highest rowid changed (rows added or removed);
        [] when none did (an update in place, or another process's commit)."""
        out = {}
        for p in a:
            if a.get(p) is None or b.get(p) is None or a[p][0] == b[p][0]:
                continue
            ra, rb = a[p][1], b[p][1]
            out[os.path.basename(p)] = sorted(x for x in ra if x in rb and ra[x] != rb[x])
        return out

    def close(self):
        for _, c, _t in self.cons:
            c.close()


def rows_words(moved, tables):
    """S1687: 'finance.db: rows moved in tax_log, clinic_kv . lab.db: no row added or removed' -- the evidence a confirmed write carries."""
    parts = []
    for name in moved:
        ts = (tables or {}).get(name) or []
        parts.append("%s: %s" % (name, ("rows moved in " + ", ".join(ts[:6]) + (" +%d" % (len(ts) - 6) if len(ts) > 6 else "")) if ts
                                 else "no row added or removed (an update in place, or another process's commit)"))
    return " . ".join(parts)


# ============================================================================================ what a page is
def _text(body):
    b = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", body)
    return re.sub(r"\s+", " ", re.sub(r"(?s)<[^>]+>", " ", b)).strip()


def _title(body):
    m = re.search(r"(?is)<title[^>]*>(.*?)</title>", body) or re.search(r"(?is)<h1[^>]*>(.*?)</h1>", body)
    return hashlib.sha1(_text(m.group(1)).encode("utf-8")).hexdigest()[:10] if m else ""


def links(body, base):
    out = []
    body = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", body or "")     # S1674: tiles are markup; a script's link is drawn only for some logins
    for m in re.finditer(r"""(?:href\s*=\s*|location(?:\.href)?\s*=\s*|window\.open\(\s*)["']([^"'<>\s]+)["']""", body, re.I):
        raw = m.group(1).strip()
        if raw.startswith(("#", "javascript:", "mailto:", "tel:", "sms:", "whatsapp:", "intent:", "data:")):
            continue
        u = urllib.parse.urlsplit(urllib.parse.urljoin("https://%s%s" % (HOST, base), raw))
        if u.scheme not in ("http", "https") or u.netloc.lower() != HOST:
            continue
        p = u.path + ("?" + u.query if u.query else "")
        if p not in out:
            out.append(p)
    return out


def walkable(path, skip):
    """'' = walk it; else why not."""
    bare = path.split("?", 1)[0]
    if NEVER.search(bare):
        return "a door, a file or a sign-in"
    if LONG_NO.search(path):
        return "carries a long number"
    for s in tuple(CENSUS_SKIP) + tuple(skip):
        if bare == s.rstrip("/") or bare.startswith(s if s.endswith("/") else s + "/") or bare == s:
            return "writes when opened"
    return ""


WAY_BACK = ("s1694b", "s1694nav", "&#8592;", "&larr;", "\u2190", "class='back'", 'class="back"')   # S1694: the strip, or a page's own way back


def has_way_back(body):
    """S1694: does the page offer a way back -- the Back / Home strip, or a back link of its own?  S1702: an answer that is not a page
    (the app's manifest, a JSON or text answer) has nothing to judge (the 28-Dec walk raised six findings on /portal/manifest.webmanifest)."""
    if not re.search(r"(?i)<(html|body)\b", body or ""):
        return True
    return any(w in body for w in WAY_BACK)


def is_home(path):
    p = path.split("?", 1)[0].rstrip("/")
    own = (_OWN_HOME.get("path") or "").split("?", 1)[0].rstrip("/")
    return p in ("/portal", "/finance/mine") or path.startswith("/portal?") or bool(own and p == own)


def same_page(asked, final):
    """S1674: the reply is the page asked for (or below it), not somewhere the gate sent the login."""
    a, f = asked.split("?", 1)[0].rstrip("/"), final.split("?", 1)[0].rstrip("/")
    return f == a or f.startswith(a + "/")


def own_home(login):
    g = _load(GRANTS, None)
    h = (((g or {}).get("users") or {}).get(login) or {}).get("home") if isinstance(g, dict) else None
    return h if isinstance(h, str) and h.startswith("/") and not h.startswith("//") else ""


def open_as(path, cookie, guard):
    """-> dict(code, final, verdict, why, title, moved, body). verdict: ok . refused . home . missing . error . empty. The body is kept
    in memory only, for the home's links; it is never written."""
    before = guard.mark()
    hops, cur, code, body, loc, offsite = 0, path, 0, "", "", False
    try:
        while True:
            code, loc, body = get(cur, cookie)
            if code in (301, 302, 303, 307, 308) and loc and hops < 3:
                u = urllib.parse.urlsplit(urllib.parse.urljoin("https://%s%s" % (HOST, cur), loc))
                if u.netloc.lower() != HOST:
                    offsite = True                                   # S1674: handed over to another app -- opened, not walked
                    break
                nxt = u.path + ("?" + u.query if u.query else "")
                if "/login" in u.path:                               # sent to sign in: the cookie was not taken
                    cur, code = nxt, 401
                    break
                cur, hops = nxt, hops + 1
                time.sleep(GAP)
                continue
            break
    except (OSError, http.client.HTTPException, ssl.SSLError) as ex:
        after = guard.mark()
        return dict(code=0, final=path, verdict="error", why="no answer (%s)" % type(ex).__name__, title="", moved=guard.moved(before, after),
                    tables=guard.tables(before, after), body="")
    after = guard.mark()
    moved, tables = guard.moved(before, after), guard.tables(before, after)                  # S1687: the tables beside the databases
    txt = _text(body)
    low = txt.lower()
    if code in (401, 403):
        v, why = "refused", "refused (%d)" % code
    elif code == 404:
        v, why = "missing", "not found (404)"
    elif code >= 500 or "Traceback (most recent call last)" in body:
        v, why = "error", "server error (%d)" % code
    elif code in (301, 302, 303, 307, 308) and offsite:
        v, why = "ok", "goes to another app"
    elif code in (301, 302, 303, 307, 308):
        v, why = "home", "sent elsewhere (%d)" % code
    elif code != 200:
        v, why = "error", "answered %d" % code
    elif cur != path and is_home(cur) and not is_home(path):
        v, why = "home", "sent back to the home"
    elif any(w in low for w in REFUSE_WORDS) and len(txt) < 1500:
        v, why = "refused", "the page says not allowed"
    elif len(txt) < 40 and not re.search(r"(?i)<script\b", body):
        v, why = "empty", "an empty page"
    else:
        v, why = "ok", ""
    return dict(code=code, final=cur, verdict=v, why=why, title=_title(body) if code == 200 else "", moved=moved, tables=tables, body=body if v == "ok" else "",
                server=(v == "error" and (code >= 500 or "Traceback (most recent call last)" in body)))


def confirm_write(path, cookie, guard, moved, tables=None):
    """S1674: a database that moved while a page opened is blamed on the page only if it moves again on a second open AND stays
    still for CONTROL_S with no request at all (a busy database is written by its own jobs; 5 of the first run's 8 were that).
    S1687: -> (the databases confirmed, {database: the tables whose rows moved on the second open, else on the first})."""
    before = guard.mark()
    time.sleep(CONTROL_S)
    still = set(guard.moved(before, guard.mark()))
    if not set(moved) - still:
        return [], {}
    o = open_as(path, cookie, guard)
    sure = sorted((set(moved) & set(o["moved"])) - still)
    return sure, {n: ((o.get("tables") or {}).get(n) or (tables or {}).get(n) or []) for n in sure}


# ============================================================================================ the grants file's health
def tile_names():
    names = set()
    for p in glob.glob(os.path.join(PORTAL, "*.py")):
        if ".bak" in p or "BACKUP" in p:
            continue
        try:
            src = open(p, encoding="utf-8", errors="replace").read()
        except OSError:
            continue
        for m in re.finditer(r"""["']name["']\s*:\s*(["'])(.*?)\1""", src):
            try:
                names.add(json.loads('"%s"' % m.group(2).replace('"', '\\"')))
            except ValueError:
                names.add(m.group(2))
        for m in re.finditer(r"""^[A-Z0-9_]*TILE[A-Z0-9_]*\s*=\s*["']([^"']+)["']""", src, re.M):
            names.add(m.group(1))
    return names


def grants_health(users):
    g = _load(GRANTS, None)
    items = []
    if not isinstance(g, dict):
        return items, "grants file not read"
    known = tile_names()
    for login, row in sorted((g.get("users") or {}).items()):
        u = users.get(login)
        if isinstance(u, dict) and not u.get("active", False):
            continue                                              # S1674: a switched-off login's grant opens nothing
        if not isinstance(u, dict):
            items.append(dict(key="grant:%s" % login, severity="S3", what="A tile grant for a login that is not active",
                              evidence="tile_grants.json names '%s'; the users store does not have it" % login))
            continue
        for kind in ("extra",):                                   # S1674: a mask naming a tile that is gone hides nothing
            for name in (row or {}).get(kind) or []:
                if known and name not in known:
                    items.append(dict(key="grant-tile:%s:%s" % (login, name), severity="S3", what="A grant names a tile no portal file names",
                                      evidence="%s's %s list has '%s'" % (login, kind, name)))
    return items, "%d logins in grants" % len(g.get("users") or {})


# ============================================================================================ one run
def run(t=None):
    t = t or now()
    cfg = dict(DEFAULT_CONFIG)
    cfg.update(_load(CONFIG, {}) or {})
    learned = _load(LEARNED, {}) or {}
    skip = list(cfg.get("skip") or []) + sorted(learned)
    by_design = [x.rstrip("/") for x in (cfg.get("home_by_design") or [])]
    items, rep = [], dict(kit=KIT, at=stamp(t), calibrated=bool(cfg.get("calibrated")), logins={}, wrote=[], not_walked={})
    sso = _module("_s1655_sso", os.path.join(PORTAL, "clinic_sso.py"))
    try:
        sec = secret()
        st = store()
    except Blind as b:
        items.append(dict(key="walk", severity="S2", what="The login walk could not run", evidence=str(b)))
        rep["blind"] = str(b)
        return items, rep, cfg
    epoch = int(st.get("epoch", 1))
    users = st["users"]
    guard = Guard()
    rep["databases_watched"] = len(guard.cons)
    try:
        for login in sorted(users):
            u = users[login]
            if not isinstance(u, dict) or not u.get("active", False):
                continue
            role = u.get("role") or "staff"
            cookie = sso.make_token(login, role, epoch, sec, ttl=TTL)
            minted = time.time()
            _OWN_HOME["path"] = own_home(login)
            r = dict(role=role, home="", tiles=0, ok=0, broken=[], skipped=0, owner_only_answered=[], titles={}, by_design=0)
            home = open_as("/portal", cookie, guard)
            r["home"] = "%s %s" % (home["verdict"], mask(home["final"]))
            if home["verdict"] != "ok":
                items.append(dict(key="%s:home" % login, severity="S2", what="A login's home does not open: %s" % login,
                                  evidence="GET /portal as %s -> %s %s" % (login, home["code"], home["why"]), project="parent"))
                rep["logins"][login] = r
                continue
            todo = [p for p in links(home["body"], home["final"]) if not is_home(p)]
            for p in todo[: int(cfg.get("max_links") or 40)]:
                why = walkable(p, skip)
                if why:
                    r["skipped"] += 1
                    rep["not_walked"][why] = rep["not_walked"].get(why, 0) + 1
                    continue
                if time.time() - minted > TTL - 20:
                    cookie, minted = sso.make_token(login, role, epoch, sec, ttl=TTL), time.time()
                time.sleep(GAP)
                o = open_as(p, cookie, guard)
                r["tiles"] += 1
                bare = p.split("?", 1)[0]
                if o["moved"]:
                    o["moved"], o["tables"] = confirm_write(p, cookie, guard, o["moved"], o.get("tables"))
                if o["moved"]:
                    words = rows_words(o["moved"], o.get("tables"))                              # S1687: the table named
                    learned.setdefault(bare, dict(first=stamp(t), login=login, db=",".join(o["moved"])[:200], rows=words[:300]))
                    skip.append(bare)
                    rep["wrote"].append(dict(path=mask(p), db=o["moved"], rows=words[:300]))
                    items.append(dict(key="writes:%s" % mask(bare), severity="S3", what="A page writes when it is opened; the walk skips it from now",
                                      evidence="GET %s as %s moved %s" % (mask(p), login, words[:300]), project=_project(bare)))
                if o["verdict"] == "ok":
                    r["ok"] += 1
                    r["titles"][mask(p)] = o["title"]
                    if o["code"] == 200 and o["body"] and not has_way_back(o["body"]):          # S1694: every page has Back / Home / Forward
                        r.setdefault("no_back", []).append(mask(p))
                        items.append(dict(key="noback:%s:%s" % (login, mask(bare)), severity="S3", what="A page has no Back button for %s" % login,
                                          evidence="GET %s as %s: no Back / Home on the page" % (mask(p), login), project=_project(bare)))
                elif o["verdict"] == "home" and bare.rstrip("/") in by_design:
                    r["by_design"] += 1                           # S1674: nothing switched on for this login there -- the page's own design
                else:
                    r["broken"].append(dict(path=mask(p), code=o["code"], why=o["why"]))
                    s1 = o.get("server") and login != OWNER
                    items.append(dict(key="%s:%s" % (login, mask(bare)), severity="S1" if s1 else "S2",
                                      what=("A page fails on the server for %s" if s1 else "A tile does not open for %s") % login,
                                      evidence="GET %s as %s -> %s %s" % (mask(p), login, o["code"], o["why"]), project=_project(bare)))
            if login != OWNER:
                for p in cfg.get("owner_only") or []:
                    if time.time() - minted > TTL - 20:
                        cookie, minted = sso.make_token(login, role, epoch, sec, ttl=TTL), time.time()
                    time.sleep(GAP)
                    o = open_as(p, cookie, guard)
                    if o["verdict"] == "ok" and same_page(p, o["final"]):          # S1674: the gate sending him to his own home is a refusal
                        r["owner_only_answered"].append(mask(p))
                        items.append(dict(key="owner:%s:%s" % (login, mask(p)), severity="S1", what="An owner-only page answers a staff login",
                                          evidence="GET %s as %s (%s) -> 200 with its content" % (mask(p), login, role), project=_project(p)))
            rep["logins"][login] = r
    finally:
        _OWN_HOME["path"] = ""
        guard.close()
    gi, gnote = grants_health(users)
    items += gi
    rep["grants"] = gnote
    _save(LEARNED, learned)
    return items, rep, cfg


def _project(path):
    p = path.lower()
    if p.startswith(("/finance/lab", "/finance/api/lab", "/lab")):
        return "nk"
    if p.startswith(("/scanapp", "/rm", "/bills", "/assets", "/stationery", "/procroom", "/ot/", "/renewals")):
        return "scan"
    if p.startswith(("/finance/api/marg", "/finance/darpan", "/finance/amir", "/finance/porders", "/finance/stock", "/finance/api/supplier-msg",
                     "/finance/purchase", "/finance/orders", "/finance/spine", "/finance/sale", "/finance/expiry", "/finance/returns")):
        return "sanj"
    return "parent"


def tell_doctor(items, rep, cfg, t=None):
    """The findings through doctor_core's own reconcile() and mark_check(): the check 'logins' on the Doctor card."""
    t = t or now()
    dc = _module("_s1655_doctor", os.path.join(FIN, "doctor_core.py"))
    if not cfg.get("calibrated"):
        for it in items:
            if it["severity"] in ("S1", "S2"):
                it["what"] = "Calibration: " + it["what"]
                it["note"] = "would be %s once the walk is calibrated" % it["severity"]
                it["severity"] = "S3"
    at = stamp(t)
    for it in items:
        it.setdefault("project", "parent")
        it["last"] = at
        it["evidence"] = mask(it["evidence"])[:300]
    con = sqlite3.connect(dc.DB, timeout=30)
    try:
        dc.ensure(con)
        o, k, c = dc.reconcile(con, CHECK, items, t)
        n = len(rep.get("logins") or {})
        note = ("BLIND: %s" % rep["blind"]) if rep.get("blind") else "%d logins walked; %d seen: %d new, %d again, %d closed%s" % (
            n, len(items), o, k, c, "" if cfg.get("calibrated") else " (calibration)")
        dc.mark_check(con, CHECK, not rep.get("blind"), note, at)
        con.commit()
    finally:
        con.close()
    return o, k, c


def report(rep):
    if rep.get("blind"):
        return "%s login walk %s: BLIND -- %s" % (rep.get("at"), KIT, rep["blind"])
    ls = rep.get("logins") or {}
    tiles = sum(r.get("tiles", 0) for r in ls.values())
    ok = sum(r.get("ok", 0) for r in ls.values())
    bad = ["%s %s" % (k, b["path"]) for k, r in sorted(ls.items()) for b in r.get("broken", [])]
    own = ["%s %s" % (k, p) for k, r in sorted(ls.items()) for p in r.get("owner_only_answered", [])]
    return ("%s login walk %s: %d logins, %d tiles opened, %d ok, %d broken%s; owner-only answered %d%s; wrote on open %d; not walked %s; %s%s"
            % (rep.get("at"), KIT, len(ls), tiles, ok, len(bad), (" (" + "; ".join(bad[:8]) + ")") if bad else "", len(own),
               (" (" + "; ".join(own[:8]) + ")") if own else "", len(rep.get("wrote") or []),
               json.dumps(rep.get("not_walked") or {}, ensure_ascii=False), rep.get("grants", ""),
               "" if rep.get("calibrated") else " -- CALIBRATION"))


def main(argv):
    if argv[:1] == ["--run"]:
        if os.path.exists(OFF):
            print("%s login walk: off (%s)" % (stamp(), OFF))
            return 0
        items, rep, cfg = run()
        _save(OUT, rep)
        if "--no-doctor" not in argv:
            tell_doctor(items, rep, cfg)
        print(report(rep))
        return 0
    if argv[:1] == ["--probe"]:                                     # the installer's live-shape proof: the owner's home once, nothing else
        try:
            sec, st = secret(), store()
        except Blind as b:
            print("PROBE BLIND %s" % b)
            return 1
        sso = _module("_s1655_sso", os.path.join(PORTAL, "clinic_sso.py"))
        u = (st["users"].get(OWNER) or {})
        g = Guard()
        try:
            o = open_as("/portal", sso.make_token(OWNER, u.get("role") or "doctor", int(st.get("epoch", 1)), sec, ttl=TTL), g)
        finally:
            g.close()
        n = len([x for x in links(o["body"], o["final"]) if not is_home(x)]) if o["verdict"] == "ok" else 0
        print("PROBE %s %s %s; %d links on the home; %d databases watched; %d active logins in the store" % (
            o["verdict"], o["code"], mask(o["final"]), n, len(g.cons), sum(1 for v in st["users"].values() if isinstance(v, dict) and v.get("active"))))
        return 0 if o["verdict"] == "ok" else 1
    if argv[:1] == ["--report"]:
        rep = _load(OUT, None)
        print(report(rep) if rep else "no run yet (%s)" % OUT)
        return 0
    print("by hand: --run [--no-doctor] | --report | --probe")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

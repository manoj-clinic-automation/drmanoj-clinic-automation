"""once_save.py -- S1652_ONCE_ONLY_SAVE (the parent, S787, 26-Dec-2026; D7B6_ONCE_ONLY_SAVE_PLAN, the doctor's allow-list item 6).

A staff money save that is sent twice -- the browser's "resend form?", a second press after a dropped network, the page's own one retry --
is written ONCE. Every covered save carries a once-only key (a hidden _once field in its form, or the X-Once header that the page's fetch
gains); the server keeps the key with the save's answer in its own small database (/root/finance/save_once.db, never finance.db, so it
never waits on finance.db's lock); the same key again gets the same answer back and writes nothing (header X-Once: replayed).

  . a POST WITHOUT a key behaves exactly as before (old pages, other projects' doors, the agents, the doctor);
  . the same key with other details -> 409 in words, nothing run;
  . the same key while the first is still running (under 30 s) -> 409 'wait and look'; a first run that died half-way -> 409 'check the
    page', NEVER run again (a half-done save may have written money);
  . a designed 'busy' answer (503 with the app's own words: nothing was written) releases its key, so the page's one retry runs afresh;
  . the page's fetch to a covered door gains the key per press and retries ONCE by itself after 1.5 s on a network error or a 502/503/504,
    with the same key (so a save that in fact went through comes back as its own success); never on a 500 or a refusal;
  . the covered pages' forms gain the hidden _once field when the page is sent (a new key every render: F5 is a new save, the person
    meant it; the browser's resend carries the old key and is caught).
Covered (the parent's money doors, D7B6 s3 items 1-5): petty cash, physio money, the day's money, the slip desk, the older slip pages.
Rows older than 7 days are dropped once an hour. Switch: /root/finance/_off/S1652_ONCE (both hooks then do nothing). Any fault in this
file: the request goes on exactly as before, and one line on stderr.
"""
import hashlib, json, os, re, secrets, sqlite3, sys, time
import datetime as dt

KIT = "S1652_ONCE_ONLY_SAVE"                 # + S1659_ONCE_COVER: cover() -- other projects' doors in the finance app
FIN = os.path.dirname(os.path.abspath(__file__))
DB = os.environ.get("ONCE_DB") or os.path.join(FIN, "save_once.db")
OFF = os.environ.get("ONCE_OFF") or os.path.join(FIN, "_off", "S1652_ONCE")
KEEP_DAYS, GOING_S, ANSWER_MAX = 7, 30, 512 * 1024
COVERED = re.compile(r"^/finance/(?:petty/(?:save|count|opening|physio/[^/]+)"
                     r"|physio/book/(?:slip|home/new|home/visit|home/visits|home/pay|sheet)"
                     r"|clinic/money/[^/]+/(?:other-upi|pos-total|float)"
                     r"|physio/received/[^/]+"
                     r"|slips/desk/api/(?:save|blood|undo|set_id)"
                     r"|slips/(?:pending/new|blood))$")
KEY_RE = re.compile(r"^[A-Za-z0-9_-]{16,64}$")
EXTRA = []      # S1659: (owner, compiled pattern) other projects' doors in this app, added by cover() at their mount
MARKS = []      # S1659: text that, found in a page, says the page's fetch saves to one of those doors (the script then goes in)
SCHEMA = ("CREATE TABLE IF NOT EXISTS save_once (key TEXT PRIMARY KEY, login TEXT, path TEXT, body_hash TEXT, taken_at TEXT, done_at TEXT,"
          " status INTEGER, kind TEXT, ctype TEXT, answer BLOB, replays INTEGER NOT NULL DEFAULT 0, last_replay TEXT)",
          "CREATE INDEX IF NOT EXISTS save_once_taken ON save_once (taken_at)")
SAY = {"other": "यह सेव पहले ही दूसरी जानकारी के साथ हो चुका है — दोबारा सेव करने से पहले पेज देखें।",
       "going": "पहला सेव अभी चल रहा है — एक पल रुकें और पेज देखें।",
       "half": "यह सेव बीच में रुक गया था — पेज देखें; एंट्री न दिखे तो नए सिरे से भरें।",
       "seen": "यह सेव पहले ही हो चुका है — पेज देखें।"}
_STATE = {"purged": 0.0, "ready": False}


def ist():
    return (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=5, minutes=30)).strftime("%Y-%m-%d %H:%M:%S")


def off():
    return os.path.exists(OFF)


def covered(path):
    p = str(path or "")
    return bool(COVERED.match(p)) or any(rx.match(p) for _, rx in EXTRA)


def cover(pattern, marks=(), owner=""):
    """S1659_ONCE_COVER: another project's module in this app puts its own money doors under the once-only key, at its mount:
        import once_save; once_save.cover(r"^/finance/hub/cash/day-entry$", marks=("/finance/hub/cash/",), owner="sanj")
    pattern: one anchored regular expression, written so it also reads in a browser (no named groups, no look-behind) -- the page's
    fetch wrapper tests the same text. marks: text that, when a page carries it, means that page's fetch saves to the doors (forms
    need no mark: a POST form whose action is covered is dressed by itself). Twice the same pattern counts once. -> True; a bad
    pattern -> False, nothing added, one line on stderr."""
    try:
        pat = str(pattern)
        if not pat.startswith("^") or "(?P<" in pat or "(?<" in pat:
            raise ValueError("anchored with ^, no named groups, no look-behind")
        rx = re.compile(pat)
        if all(r.pattern != pat for _, r in EXTRA):
            EXTRA.append((str(owner or "")[:20], rx))
        for m in marks or ():
            if m and str(m) not in MARKS:
                MARKS.append(str(m))
        return True
    except Exception as ex:                                          # noqa: BLE001
        print("once_save: cover(%r) refused (%s)" % (str(pattern)[:80], ex), file=sys.stderr)
        return False


def js_pattern():
    """The one pattern the page's fetch wrapper tests: the parent's doors and every covered project's."""
    return "|".join(["(?:%s)" % COVERED.pattern] + ["(?:%s)" % rx.pattern for _, rx in EXTRA])


def con():
    c = sqlite3.connect(DB, timeout=5)
    c.execute("PRAGMA busy_timeout=5000")
    if not _STATE["ready"]:
        c.execute("PRAGMA journal_mode=WAL")
        for s in SCHEMA:
            c.execute(s)
        c.commit()
        try:
            os.chmod(DB, 0o600)
        except OSError:
            pass
        _STATE["ready"] = True
    return c


def purge(c, now=None):
    edge = (dt.datetime.fromisoformat(now or ist()) - dt.timedelta(days=KEEP_DAYS)).strftime("%Y-%m-%d %H:%M:%S")
    n = c.execute("DELETE FROM save_once WHERE taken_at < ?", (edge,)).rowcount
    c.commit()
    return n


def body_hash(req):
    """The save's details: a form's fields (sorted, the key itself left out), or the raw body of a JSON/other post. Files are not read."""
    h = hashlib.sha256()
    if req.mimetype in ("application/x-www-form-urlencoded", "multipart/form-data"):
        for k in sorted(req.form.keys()):
            if k == "_once":
                continue
            for v in req.form.getlist(k):
                h.update(("%s=%s\n" % (k, v)).encode("utf-8", "replace"))
        for k in sorted(req.files.keys()):
            h.update(("file:%s\n" % k).encode("utf-8"))
    else:
        h.update(req.get_data(cache=True) or b"")
    return h.hexdigest()


def key_of(req):
    k = str(req.headers.get("X-Once") or "").strip()
    if not k and req.mimetype in ("application/x-www-form-urlencoded", "multipart/form-data"):
        k = str(req.form.get("_once") or "").strip()
    return k if KEY_RE.match(k) else ""


def _answer(row, req):
    """The stored answer of a save already done, sent again exactly."""
    from flask import Response, redirect                             # noqa: PLC0415
    status, kind, ctype, ans = int(row["status"] or 200), row["kind"], row["ctype"] or "", row["answer"]
    if kind == "redirect":
        r = redirect(ans.decode("utf-8") if isinstance(ans, bytes) else str(ans), code=status)
    elif kind in ("json", "html", "text"):
        r = Response(ans or b"", status=status, content_type=ctype or "text/html; charset=utf-8")
    else:
        r = refuse(req, "seen")
    r.headers["X-Once"] = "replayed"
    r.headers["Cache-Control"] = "no-store"
    return r


def refuse(req, why):
    from flask import Response, jsonify                              # noqa: PLC0415
    words = SAY[why]
    if req.is_json or str(req.headers.get("X-Once") or ""):
        r = jsonify(ok=False, error=words, once=why)
        r.status_code = 409
    else:
        r = Response('<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
                     '<title>सेव</title><body style="font-family:system-ui,sans-serif;padding:24px;font-size:18px;line-height:1.5">'
                     '<p>%s</p><p><a href="javascript:history.back()">वापस</a></p></body>' % words, status=409,
                     content_type="text/html; charset=utf-8")
    r.headers["X-Once"] = why
    return r


def before(req, who):
    """Ahead of a covered POST that carries a key: the first time, take it and let the save run; again, answer from the row."""
    try:
        if req.method != "POST" or off() or not covered(req.path):
            return None
        key = key_of(req)
        if not key:
            return None
        bh, now = body_hash(req), ist()
        c = con()
        try:
            if time.time() - _STATE["purged"] > 3600:
                _STATE["purged"] = time.time()
                purge(c, now)
            try:
                c.execute("INSERT INTO save_once (key, login, path, body_hash, taken_at) VALUES (?,?,?,?,?)",
                          (key, str(who() or "")[:40], req.path[:200], bh, now))
                c.commit()
                req.environ["once.key"] = key
                return None                                          # taken: the save runs as normal
            except sqlite3.IntegrityError:
                pass
            c.row_factory = sqlite3.Row
            row = c.execute("SELECT * FROM save_once WHERE key=?", (key,)).fetchone()
            c.execute("UPDATE save_once SET replays=replays+1, last_replay=? WHERE key=?", (now, key))
            c.commit()
        finally:
            c.close()
        if row is None:
            return None
        if row["body_hash"] != bh or row["path"] != req.path[:200]:
            return refuse(req, "other")
        if row["done_at"]:
            return _answer(row, req)
        taken = dt.datetime.fromisoformat(row["taken_at"])
        going = (dt.datetime.fromisoformat(now) - taken).total_seconds() < GOING_S
        return refuse(req, "going" if going and not row["status"] else "half")
    except Exception as ex:                                          # noqa: BLE001 -- the save goes on exactly as before
        print("once_save: before skipped (%s)" % type(ex).__name__, file=sys.stderr)
        return None


def _designed_busy(resp):
    if resp.status_code != 503 or resp.mimetype != "application/json":
        return False
    j = resp.get_json(silent=True)
    return isinstance(j, dict) and any(j.get(k) for k in ("error", "message", "msg", "said"))


def after(resp, req):
    """After a save whose key was taken: keep its answer on the row (a 5xx crash leaves the row half-way; a designed busy frees the key)."""
    try:
        key = req.environ.get("once.key")
        if key:
            s = int(resp.status_code)
            c = con()
            try:
                if _designed_busy(resp):
                    c.execute("DELETE FROM save_once WHERE key=? AND done_at IS NULL", (key,))
                elif s >= 500:
                    c.execute("UPDATE save_once SET status=? WHERE key=?", (s, key))
                else:
                    if 300 <= s < 400 and resp.headers.get("Location"):
                        kind, ans = "redirect", resp.headers["Location"].encode("utf-8")
                    elif resp.direct_passthrough or resp.is_streamed:
                        kind, ans = "other", b""
                    else:
                        ans = resp.get_data()
                        kind = ("json" if resp.mimetype == "application/json" else "html" if resp.mimetype == "text/html" else "text") \
                            if len(ans) <= ANSWER_MAX else "other"
                        ans = ans if kind != "other" else b""
                    c.execute("UPDATE save_once SET done_at=?, status=?, kind=?, ctype=?, answer=? WHERE key=?",
                              (ist(), s, kind, resp.headers.get("Content-Type", ""), ans, key))
                c.commit()
            finally:
                c.close()
        elif req.method == "GET" and resp.status_code == 200 and resp.mimetype == "text/html" and not off() \
                and not (resp.direct_passthrough or resp.is_streamed):
            html = resp.get_data(as_text=True)
            new = dress(html, req.path)
            if new is not html:
                resp.set_data(new)
    except Exception as ex:                                          # noqa: BLE001 -- the answer exactly as it was
        print("once_save: after skipped (%s)" % type(ex).__name__, file=sys.stderr)
    return resp


FORM_RE = re.compile(r"<form\b[^>]*>", re.I)
SCRIPT_RE = re.compile(r"<script\b.*?</script\s*>", re.I | re.S)
ATTR_RE = re.compile(r"""\b(method|action)\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+))""", re.I)
JS = ("<script id=\"s1652once\">(function(){if(window.__s1652)return;window.__s1652=1;var F=window.fetch;if(!F)return;"
      "var R=/%s/;function k(){var a=new Uint8Array(18);(window.crypto||window.msCrypto).getRandomValues(a);"
      "return btoa(String.fromCharCode.apply(null,a)).replace(/\\+/g,'-').replace(/\\//g,'_').replace(/=+$/,'');}"
      "window.fetch=function(u,o){try{var p=(typeof u==='string'?u:(u&&u.url)||'');var m=(o&&o.method||'GET').toUpperCase();"
      "var q=p.replace(/^https?:\\/\\/[^\\/]+/,'').split('?')[0];if(m!=='POST'||!R.test(q))return F.apply(this,arguments);"
      "var h=new Headers((o&&o.headers)||{});if(!h.has('X-Once'))h.set('X-Once',k());var o2={};for(var x in o)o2[x]=o[x];o2.headers=h;"
      "var self=this;return F.call(self,u,o2).then(function(r){if(r.status===502||r.status===503||r.status===504){"
      "return new Promise(function(z){setTimeout(z,1500);}).then(function(){return F.call(self,u,o2);});}return r;},"
      "function(e){return new Promise(function(z){setTimeout(z,1500);}).then(function(){return F.call(self,u,o2);});});"
      "}catch(e){return F.apply(this,arguments);}};})();</script>")


def dress(html, page):
    """A page that saves to a covered door: each such form gains its hidden key, and the page's fetch gains the key and its one retry.
    Returns the same object when nothing was added."""
    added, out, last = False, [], 0
    spans = [(x.start(), x.end()) for x in SCRIPT_RE.finditer(html)]       # a form written inside a script's text is left alone
    for m in FORM_RE.finditer(html):
        if any(a0 <= m.start() < a1 for a0, a1 in spans):
            continue
        tag, attrs = m.group(0), {}
        for a in ATTR_RE.finditer(tag):
            attrs[a.group(1).lower()] = a.group(2) if a.group(2) is not None else (a.group(3) if a.group(3) is not None else a.group(4))
        if str(attrs.get("method") or "get").lower() != "post":
            continue
        act = str(attrs.get("action") or page).split("?")[0].split("#")[0]
        act = re.sub(r"^https?://[^/]+", "", act)
        if not covered(act):
            continue
        out.append(html[last:m.end()])
        out.append('<input type="hidden" name="_once" value="%s">' % secrets.token_urlsafe(18))
        last, added = m.end(), True
    if added:
        out.append(html[last:])
        html = "".join(out)
    wants_js = 'id="s1652once"' not in html and any(p in html for p in ("/finance/slips/desk/api/", "/finance/petty/", "/finance/physio/",
                                                                          "/finance/clinic/money/") + tuple(MARKS))
    if wants_js:
        js = JS % js_pattern().replace("/", "\\/")
        i = html.lower().find("<body")
        j = html.find(">", i) if i >= 0 else -1
        html = html[:j + 1] + js + html[j + 1:] if j >= 0 else html + js
        added = True
    return html if added else html


def init(app, who):
    """Mounted once by the finance app (through doctor_core.init). who() -> the login asking."""
    from flask import request                                        # noqa: PLC0415
    if getattr(app, "_s1652_once", False):
        return
    app._s1652_once = True
    app.before_request(lambda: before(request, who))
    app.after_request(lambda resp: after(resp, request))
    print("once_save mounted %s" % KIT, file=sys.stderr)


def stats(path=None, now=None):
    """Read only, for the doctor's 'once' check: today's keys, replays, refusals by kind, half-way rows over 5 minutes."""
    p = path or DB
    if not os.path.isfile(p):
        return None
    now = now or ist()
    c = sqlite3.connect("file:%s?mode=ro" % p, uri=True, timeout=5)
    try:
        c.execute("PRAGMA busy_timeout=4000")
        day = now[:10]
        edge = (dt.datetime.fromisoformat(now) - dt.timedelta(minutes=5)).strftime("%Y-%m-%d %H:%M:%S")
        d = dict(keys=c.execute("SELECT COUNT(*) FROM save_once WHERE taken_at >= ?", (day,)).fetchone()[0],
                 replays=c.execute("SELECT COALESCE(SUM(replays),0) FROM save_once WHERE last_replay >= ?", (day,)).fetchone()[0],
                 half=[dict(id=r[0], login=r[1], path=r[2], at=r[3], status=r[4]) for r in c.execute(
                     "SELECT rowid, login, path, taken_at, status FROM save_once WHERE done_at IS NULL AND taken_at < ? AND taken_at >= ?"
                     " ORDER BY taken_at", (edge, day))])
        return d
    finally:
        c.close()

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""error_watch.py -- kit S1616_ERROR_WATCH (the parent, S767, 25-Dec-2026). NEW.

HIS WORDS 12:18 IST, after the scooty petrol page had refused every Save for six days without anyone seeing it (S1613): "review,
analyze similar or other such issues which might be there in the system and come up later on, because this is a very serious flaw
built inside the system which is hidden."

WHAT IT DOES. A page that sends to an address the server refuses fails in front of a staff member and nowhere else. This reads the
web servers' own access logs (every request the server answered, with its answer code) and keeps the refused and failed ones of
the clinic's apps:
    405  the page sent to an address that does not take that kind of request (the petrol page's fault)
    404  on a save (POST) -- the page sent to an address that does not exist
    413  the upload was too big for the server
    400  on a save -- the server could not read what the page sent
    5xx  the server itself failed (an error in the code, or a service down)
by page (numbers in an address become N; the part after '?' is never read or kept -- it can hold keys), with the count, the
first and last time, and from which log. Read-only: it changes nothing in any app.

  * /finance/packs/errors -- his page (his login alone): the last 30 days, newest first, each line in plain words.
  * the nightly run (cron 06:40, # S1616_ERROR_WATCH): the report kept in logs/error_watch.json; a line NOT seen before (page +
    answer) -> one notification to him (ntfy, as the income-tax and GST reminders), naming the page. Quiet when nothing new.
  * python3 error_watch.py --report [--days 30]   prints the look-back (the install prints it).
Logs read: /home/*/logs/*access* (the sites' nginx logs), /var/log/nginx/*access*, /root/*/access.log, /root/*/*access*.log --
rotated .1 and .gz too. Requests from the server itself (127.0.0.1) and OPTIONS are left out; only the apps' own paths count.

S1618_CAUSE_READER (the parent, S773, 25-Dec-2026; the doctor plan's D2) -- WHY each line happened, read-only as before:
  * the cause of a failure: the journals of clinic-finance, clinic-portal, assetapp and staff-register (journalctl, the last 30 days) are
    read for Python tracebacks. Each is kept by its page (from 'Exception on <path> [<METHOD>]'), with the error's KIND and the LAST
    FRAME in the clinic's own code (file, line, function) -- never a request body, never anything after '?', and of the error's own words
    only what looks like code (quoted words that are not lower-case names are cut, numbers become #). A 5xx line shows its cause; a
    traceback with no page of its own is listed apart ("errors in the services' logs").
  * designed or crash: home_frame.py (loaded by the finance app, the portal and the staff register) writes one line per refused or failed
    answer to logs/refused.log. A 400 / a save's 404 whose answer carried the app's own words is DESIGNED (its words are shown); one answered
    by the framework's bare error page, or with no line at all after that app's log began, is a CRASH. Before the log began, or on an app
    that keeps no refusal log (the asset register), it is NOT KNOWN.
  * the times of a log written in another zone are turned to IST (+0530) before anything is compared or shown.
  * the notification names, for each new line, which it is: designed (its words), crash, or the cause of a failure.
  * python3 error_watch.py --causes   prints the tracebacks found, by page;  --report --saved   the last run's report, not read again.
"""
import datetime as dt
import glob
import gzip
import json
import os
import re
import subprocess
import sys
import threading

KIT = "S1616+S1618"
HERE = os.path.dirname(os.path.abspath(__file__))
GLOBS = [g for g in os.environ.get("ERROR_WATCH_GLOBS", "").split(os.pathsep) if g] or [
    "/home/*/logs/*access*", "/var/log/nginx/*access*", "/root/*/access.log*", "/root/*/*access*.log*"]
STATE = os.environ.get("ERROR_WATCH_STATE", os.path.join(HERE, "logs", "error_watch.json"))
APP_PREFIXES = ("/finance", "/portal", "/scanapp", "/register", "/ledger", "/rm", "/bills", "/assets", "/stationery", "/ot/",
                "/desk", "/staff-jobs", "/intake", "/renewals", "/procroom", "/xray", "/api/", "/wa", "/mo-callhook", "/call",
                "/staff", "/files", "/account", "/admin", "/login", "/batteries", "/machines")
LINE_RE = re.compile(r'^(\S+) \S+ \S+ \[(\d{2})/(\w{3})/(\d{4}):(\d{2}):(\d{2}):(\d{2}) ?([+-]\d{4})?[^\]]*\] "([A-Z]+) (\S+)[^"]*" (\d{3}) ')
MON = {m: i for i, m in enumerate(("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"), 1)}
WORDS = {"405": "the page sent to an address that refuses this kind of request",
         "404": "the page saved to an address that does not exist",
         "413": "the upload was too big for the server",
         "400": "the server could not read what the page sent",
         "5xx": "the server failed (an error in the code, or a service down)"}

# ---- S1618: where the causes are read
REFUSED = os.environ.get("ERROR_WATCH_REFUSED", os.path.join(HERE, "logs", "refused.log"))
UNITS = ("clinic-finance", "clinic-portal", "assetapp", "staff-register")
JOURNAL_CMD = os.environ.get("ERROR_WATCH_JOURNAL_CMD", "")          # the walks: a command that prints a made-up journal for <unit>
CODE_ROOT = os.environ.get("ERROR_WATCH_CODE_ROOT", "/root/")       # a frame in a file under here is the clinic's own code
APP_OF = (("/finance", "finance"), ("/portal", "portal"), ("/register", "register"))   # the apps that load home_frame.py
NEAR = 30                                                          # seconds: an access line and its refusal line are the same answer
JOURNAL_SECS = int(os.environ.get("ERROR_WATCH_JOURNAL_SECS", "150"))


def _now():
    v = os.environ.get("ERROR_WATCH_NOW", "")
    return dt.datetime.fromisoformat(v) if v else dt.datetime.utcnow() + dt.timedelta(hours=5, minutes=30)


def _ist(t, off):
    """A log's own time and zone (+0000, +0530, ...) -> IST, naive. No zone: taken as written."""
    if not off:
        return t
    sign = 1 if off[0] == "+" else -1
    return t - sign * dt.timedelta(hours=int(off[1:3]), minutes=int(off[3:5])) + dt.timedelta(hours=5, minutes=30)


def app_of(page):
    for pre, name in APP_OF:
        if page == pre or page.startswith(pre + "/"):
            return name
    return ""


def norm(path):
    p = path.split("?", 1)[0].split("#", 1)[0]
    p = re.sub(r"/20\d\d-\d\d(-\d\d)?(?=/|$)", "/DATE", p)
    p = re.sub(r"/\d+(?=/|$)", "/N", p)
    p = re.sub(r"/[0-9a-f]{16,}(?=/|$)", "/ID", p)
    return p[:160]


def kind(method, status):
    s = int(status)
    if s >= 500:
        return "5xx"
    if s == 405 or s == 413:
        return str(s)
    if s in (404, 400) and method in ("POST", "PUT", "DELETE", "PATCH"):
        return str(s)
    return None


def files():
    out = []
    for g in GLOBS:
        for p in sorted(glob.glob(g)):
            if os.path.isfile(p) and p not in out and not p.endswith((".json", ".py")):
                out.append(p)
    return out


def _lines(p):
    try:
        fh = gzip.open(p, "rt", encoding="utf-8", errors="replace") if p.endswith(".gz") else open(p, encoding="utf-8", errors="replace")
    except OSError:
        return
    with fh:
        try:
            for ln in fh:
                yield ln
        except (OSError, EOFError):
            return


def scan(days=30, now=None):
    """-> dict(rows=[...], files=[{path, lines, parsed, kept}], since, until)."""
    now = now or _now()
    since = now - dt.timedelta(days=days)
    agg, finfo = {}, []
    for p in files():
        n = parsed = kept = 0
        for ln in _lines(p):
            n += 1
            m = LINE_RE.match(ln)
            if not m:
                continue
            parsed += 1
            ip, dd, mon, yy, hh, mi, ss, off, method, path, status = m.groups()
            if method in ("OPTIONS", "HEAD") or ip in ("127.0.0.1", "::1"):
                continue
            k = kind(method, status)
            if not k:
                continue
            pth = path.split("?", 1)[0]
            if not pth.startswith(APP_PREFIXES):
                continue
            try:
                t = _ist(dt.datetime(int(yy), MON.get(mon, 1), int(dd), int(hh), int(mi), int(ss)), off)
            except ValueError:
                continue
            if t < since or t > now + dt.timedelta(hours=12):
                continue
            key = (method, norm(pth), status)
            a = agg.setdefault(key, dict(method=method, page=norm(pth), status=status, kind=k, count=0, first="", last="", logs=set(), _t=[]))
            a["count"] += 1
            a["_t"].append(t)
            iso = t.isoformat(sep=" ")
            a["first"] = min(a["first"] or iso, iso)
            a["last"] = max(a["last"], iso)
            a["logs"].add(os.path.basename(p).split(".")[0][:40])
            kept += 1
        finfo.append(dict(path=p, lines=n, parsed=parsed, kept=kept))
    ref = refusals(days, now)
    cz = causes(days, now)
    rows = []
    for a in agg.values():
        a["logs"] = sorted(a["logs"])
        a["words"] = WORDS.get(a["kind"], "")
        _why(a, ref, cz)
        a.pop("_t", None)
        rows.append(a)
    rows.sort(key=lambda r: r["last"], reverse=True)
    used = set((r["method"], r["page"]) for r in rows if r["kind"] == "5xx")
    other = [c for c in cz["list"] if (c["method"], c["page"]) not in used and not any(p == c["page"] for _m, p in used if c["method"] == "-")]
    return dict(rows=rows, files=finfo, since=since.isoformat(sep=" ")[:16], until=now.isoformat(sep=" ")[:16],
                causes_other=other, journals=cz["journals"], refusal_since=ref["since"], refusal_lines=ref["n"])


# ============================================================================================ S1618: designed or crash
def refusals(days=30, now=None):
    """logs/refused.log (+ .1) -> {since: {app: first time}, n, by: {(method, page, status): [(t, what, words)]}}."""
    now = now or _now()
    since_t = now - dt.timedelta(days=days)
    out = dict(since={}, n=0, by={})
    for p in (REFUSED + ".1", REFUSED):
        for ln in _lines(p) if os.path.isfile(p) else ():
            f = ln.rstrip("\n").split(" ", 7)
            try:
                t = dt.datetime.strptime(f[1] + " " + f[2], "%Y-%m-%d %H:%M:%S")
            except (IndexError, ValueError):
                continue
            if f[0] == "started" and len(f) >= 4:
                old = out["since"].get(f[3])
                out["since"][f[3]] = min(old, t.isoformat(sep=" ")) if old else t.isoformat(sep=" ")
                continue
            if f[0] not in ("refused", "plain", "failed") or len(f) < 7 or t < since_t:
                continue
            out["n"] += 1
            out["by"].setdefault((f[4], norm(f[5]), f[6]), []).append((t, f[0], f[7] if len(f) > 7 else "-"))
    return out


def _why(a, ref, cz):
    """The row's verdict and its line of words: a 5xx -> its cause; a 400 / a save's 404 -> designed, crash or not known."""
    a["verdict"], a["why"] = "", ""
    if a["kind"] == "5xx":
        lines = [x for x in ref["by"].get((a["method"], a["page"], a["status"]), []) if x[1] == "refused"]
        des, said = 0, {}                                              # S1620: a 5xx answered in the app's own words (busy) is designed
        for t in a.get("_t", []):
            hit = [x for x in lines if abs((x[0] - t).total_seconds()) <= NEAR]
            if hit:
                des += 1
                w = min(hit, key=lambda y: abs((y[0] - t).total_seconds()))[2]
                said[w] = said.get(w, 0) + 1
        dtxt = ("designed x%d: %s" % (des, " | ".join("'%s'%s" % (w, " x%d" % n if n > 1 else "") for w, n in sorted(said.items(), key=lambda kv: -kv[1])[:3]))) if des else ""
        a["designed"] = des
        if des and des == len(a.get("_t", [])):
            a["verdict"], a["why"] = "designed", dtxt
            return
        c = [x for x in cz["list"] if x["method"] in (a["method"], "-") and x["page"] == a["page"]]
        if c:
            x = max(c, key=lambda y: y["last"])
            a["verdict"] = "cause"
            a["why"] = "Cause: %s at %s (%d in the service's log, last %s)%s" % (
                x["error"], x["at"], sum(y["count"] for y in c), x["last"][5:16], "; %d other kinds" % (len(c) - 1) if len(c) > 1 else "")
        else:
            a["verdict"] = "no trace"
            a["why"] = "No traceback in the services' logs (a service restarting, or the log already gone)"
        if dtxt:
            a["why"] = dtxt + "; the rest: " + a["why"]
        return
    if a["kind"] not in ("400", "404"):
        return
    app = app_of(a["page"])
    began = ref["since"].get(app, "")
    lines = ref["by"].get((a["method"], a["page"], a["status"]), [])
    n = dict(designed=0, crash=0, unknown=0)
    said = {}
    for t in a.get("_t", []):
        hit = [x for x in lines if abs((x[0] - t).total_seconds()) <= NEAR]
        if hit:
            x = min(hit, key=lambda y: abs((y[0] - t).total_seconds()))
            if x[1] == "refused":
                n["designed"] += 1
                said[x[2]] = said.get(x[2], 0) + 1
            else:
                n["crash"] += 1
        elif app and began and t.isoformat(sep=" ") >= began:
            n["crash"] += 1
        else:
            n["unknown"] += 1
    a["designed"], a["crash"], a["unknown"] = n["designed"], n["crash"], n["unknown"]
    parts = []
    if n["crash"]:
        parts.append("CRASH x%d: no words of the app's own went back to the page" % n["crash"])
    if n["designed"]:
        top = sorted(said.items(), key=lambda kv: -kv[1])[:3]
        parts.append("designed x%d: %s" % (n["designed"], " | ".join("'%s'%s" % (w, " x%d" % c if c > 1 else "") for w, c in top)))
    if n["unknown"]:
        parts.append("not known x%d: %s" % (n["unknown"], "this app keeps no refusal log" if not app else "before the refusal log began"))
    a["verdict"] = "crash" if n["crash"] else ("designed" if n["designed"] else "not known")
    a["why"] = "; ".join(parts)


# ============================================================================================ S1618: the cause of a failure
JLINE = re.compile(r"^(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)(?:\.\d+)?([+-]\d{2}:?\d{2}|Z)? \S+ [^\[:]+(?:\[(\d+)\])?: ?(.*)$")
EXC_ON = re.compile(r"(?:Exception on|Error handling request) (/\S*)(?: \[([A-Z]+)\])?")
FRAME = re.compile(r'^\s+File "([^"]+)", line (\d+), in (\S+)')
ERRL = re.compile(r"^([A-Za-z_][\w.]*)(?::\s?(.*))?$")
CHAIN = ("During handling of the above exception", "The above exception was the direct cause")


def _hint(msg):
    """The error's own words, only as far as they are code: quoted words kept only if lower-case names, numbers -> #, at most 80."""
    m = re.sub(r"(['\"])(.*?)\1", lambda q: q.group(0) if re.match(r"^[a-z_][a-z0-9_.]{0,40}$", q.group(2)) else q.group(1) + "..." + q.group(1), msg or "")
    m = re.sub(r"\d+", "#", m)
    return re.sub(r"\s+", " ", m).strip()[:80]


def _journal(unit, since, out):
    """Yields the unit's journal lines (short-iso), read as they come (a month of a chatty service is never held whole). Bounded in time;
    a journal that cannot be read gives nothing. out["how"] says how it went."""
    if JOURNAL_CMD:
        argv = JOURNAL_CMD.split() + [unit]
    else:
        argv = ["journalctl", "-u", unit + ".service", "--since", since.strftime("%Y-%m-%d %H:%M:%S"), "--no-pager", "-q", "-o", "short-iso"]
    try:
        p = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, universal_newlines=True, errors="replace")
    except (OSError, ValueError):
        out["how"] = "could not run"
        return
    timer = threading.Timer(JOURNAL_SECS, p.kill)
    timer.start()
    try:
        for ln in p.stdout:
            yield ln.rstrip("\n")
        p.wait()
    finally:
        timer.cancel()
        if p.poll() is None:
            p.kill()
    out["how"] = "ok" if p.returncode == 0 else ("stopped after %ds" % JOURNAL_SECS if p.returncode == -9 else "answer %s" % p.returncode)


def _close(cur, unit, agg):
    if not cur or not cur.get("error"):
        return
    fr = cur["frames"]
    own = [f for f in fr if f[0].startswith(CODE_ROOT)]
    at = own[-1] if own else (fr[-1] if fr else ("?", "?", "?"))
    last = fr[-1] if fr else at
    where = "%s:%s in %s" % (at[0].replace(CODE_ROOT, "", 1) if at[0].startswith(CODE_ROOT) else os.path.basename(at[0]), at[1], at[2])
    if last != at:
        where += " (raised in %s:%s)" % (os.path.basename(last[0]), last[1])
    err = cur["error"] + (": " + cur["hint"] if cur.get("hint") else "")
    key = (unit, cur.get("method") or "-", cur.get("page") or "-", cur["error"], where)
    a = agg.setdefault(key, dict(unit=unit, method=key[1], page=key[2], error=err, at=where, count=0, first="", last=""))
    a["count"] += 1
    a["first"] = min(a["first"] or cur["t"], cur["t"])
    a["last"] = max(a["last"], cur["t"])
    a["error"] = err


def causes(days=30, now=None):
    """The four services' journals -> {list: [{unit, method, page, error, at, count, first, last}], journals: {unit: state}}."""
    now = now or _now()
    since = now - dt.timedelta(days=days)
    agg, jst = {}, {}
    for unit in UNITS:
        jo = dict(how="")
        open_, n, nl = {}, 0, 0                                        # pid -> the traceback being read
        for ln in _journal(unit, since, jo):
            nl += 1
            if not open_ and "Traceback" not in ln and "xception on" not in ln and "rror handling request" not in ln:
                continue                                               # the quick road past a chatty service's ordinary lines
            m = JLINE.match(ln)
            if not m:
                continue
            ts, off, pid, msg = m.groups()
            try:
                t = dt.datetime.strptime(ts, "%Y-%m-%dT%H:%M:%S")
            except ValueError:
                continue
            if off and off != "Z":
                t = _ist(t, off.replace(":", ""))
            elif off == "Z":
                t = _ist(t, "+0000")
            if t < since:
                continue
            tiso = t.isoformat(sep=" ")
            pid = pid or "-"
            cur = open_.get(pid)
            e = EXC_ON.search(msg)
            if e:
                _close(cur, unit, agg)
                open_[pid] = dict(t=tiso, page=norm(e.group(1)), method=e.group(2) or "-", frames=[], tb=False, error="")
                continue
            if msg.startswith("Traceback (most recent call last)"):
                if cur and cur.get("error") and not cur.get("chain"):
                    _close(cur, unit, agg)
                    cur = None
                if not cur:
                    cur = open_[pid] = dict(t=tiso, page="", method="", frames=[], tb=True, error="")
                cur.update(tb=True, frames=[], error="", hint="", chain=False)
                n += 1
                continue
            if not cur or not cur.get("tb"):
                continue
            f = FRAME.match(msg)
            if f:
                cur["frames"].append((f.group(1), f.group(2), f.group(3)))
                continue
            if any(msg.startswith(c) for c in CHAIN):
                cur["chain"] = True
                continue
            if not msg.strip() or msg[:1] in (" ", "\t"):
                continue
            if cur.get("error"):                                       # the next line after the error: the traceback is whole
                _close(cur, unit, agg)
                open_.pop(pid, None)
                continue
            r = ERRL.match(msg.strip())
            if r and cur["frames"]:
                cur["error"], cur["hint"], cur["chain"] = r.group(1), _hint(r.group(2) or ""), False
        for cur in open_.values():
            _close(cur, unit, agg)
        jst[unit] = "%s, %d lines, %d tracebacks" % (jo["how"], nl, n)
    out = sorted(agg.values(), key=lambda c: c["last"], reverse=True)
    return dict(list=out, journals=jst)


def _load():
    try:
        with open(STATE, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


def _save(st):
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    tmp = STATE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(st, fh, ensure_ascii=False, indent=1)
    os.replace(tmp, STATE)


def _ntfy(title, body):
    try:
        import urllib.request                                          # noqa: PLC0415
        sys.path.insert(0, HERE)
        import reports_watch                                           # noqa: PLC0415
        url = reports_watch._conf_url()
        if not url:
            return "ntfy not set"
        urllib.request.urlopen(urllib.request.Request(url, data=body.encode("utf-8"), method="POST",
                                                      headers={"Title": title.encode("ascii", "replace").decode("ascii"),
                                                               "Priority": "default", "Tags": "warning"}), timeout=20).read()
        return "ntfy sent"
    except Exception as ex:                                            # noqa: BLE001
        return "ntfy failed (%s)" % type(ex).__name__


def nightly(ntfy=None, first=False):
    """The cron run: scan 30 days, keep the report, tell him of a line never seen before. first=True (the install): remember all
    lines found without telling (he has the look-back in front of him)."""
    st = _load()
    seen = set(st.get("seen") or [])
    cfirst = "causes_seen" not in st                                   # S1618: the first run with causes remembers them, tells nothing
    cseen = set(st.get("causes_seen") or [])
    r = scan(30)
    new = [x for x in r["rows"] if "%s %s %s" % (x["method"], x["page"], x["status"]) not in seen]
    for x in r["rows"]:
        seen.add("%s %s %s" % (x["method"], x["page"], x["status"]))
    ckey = lambda c: "%s %s %s %s %s" % (c["unit"], c["method"], c["page"], c["error"].split(":", 1)[0], c["at"])    # noqa: E731
    cnew = [c for c in r.get("causes_other") or [] if ckey(c) not in cseen]
    for c in r.get("causes_other") or []:
        cseen.add(ckey(c))
    told = "none new"
    drq = os.path.exists(os.path.join(HERE, "doctor_core.py")) and not os.path.exists(os.path.join(HERE, "_off", "S1623_RING_OFF"))
    if drq and ((new and not first) or (cnew and not first and not cfirst)):
        told = "the doctor rings for what is urgent (S1623)"           # S1623: one message to his phone, from the doctor's S1 rung
    elif (new and not first) or (cnew and not first and not cfirst):
        lines = ["%s %s -> %s x%d (last %s): %s%s" % (x["method"], x["page"], x["status"], x["count"], x["last"][5:16], x["words"],
                                                       (" -- " + x["why"]) if x.get("why") else "") for x in new[:8]]
        if not cfirst:
            lines += ["Service error (%s) %s: %s at %s x%d" % (c["unit"], c["page"], c["error"], c["at"], c["count"]) for c in cnew[:4]]
        body = "\n".join(lines) + "\nhttps://followup.dr-manoj.in/finance/packs/errors"
        told = (ntfy or _ntfy)("Pages refused or failed: %d new" % (len(new) + (0 if cfirst else len(cnew))), body)
    st.update(seen=sorted(seen), causes_seen=sorted(cseen), report=r, at=_now().isoformat(sep=" ")[:16], told=told, new=len(new))
    _save(st)
    print("ERRWATCH %s: %d lines in 30 days, %d new, %s; logs %d (%s); causes %s; refusal log %d lines since %s" % (
        st["at"], len(r["rows"]), len(new), told, len(r["files"]), ", ".join("%s %d/%d" % (os.path.basename(f["path"]), f["parsed"], f["lines"]) for f in r["files"])[:300],
        "; ".join("%s %s" % (u, j) for u, j in (r.get("journals") or {}).items())[:300], r.get("refusal_lines", 0),
        ", ".join("%s %s" % (k, v[5:16]) for k, v in sorted((r.get("refusal_since") or {}).items())) or "never"))
    return st


# ============================================================================================ his page
_require = None


def _owner():
    from flask import jsonify                                          # noqa: PLC0415
    u, err = _require("checker", unit="packs")
    if err:
        return None, err
    who = (u or {}).get("username") or (u or {}).get("user") or ""
    if str(who) != "manoj":
        return None, (jsonify(ok=False, error="not_permitted", message="This page is Dr Manoj's alone."), 403)
    return u, None


def _esc(s):
    return (str(s if s is not None else "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;"))


def page_html(st):
    r = st.get("report") or {}
    rows = r.get("rows") or []
    o = ['<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
         '<title>Refused and failed pages</title><style>body{margin:0;background:#EEF1F5;color:#17202B;font:15px/1.45 system-ui,"Segoe UI",sans-serif}'
         '.w{max-width:1200px;margin:0 auto;padding:12px 14px}h1{font-size:19px;margin:6px 0}.c{background:#fff;border:1px solid #DCE2E9;border-radius:10px;padding:12px 14px;margin:10px 0}'
         'table{border-collapse:collapse;width:100%;font-size:13px}th,td{text-align:left;padding:7px 8px;border-bottom:1px solid #E6EAF0;vertical-align:top}'
         'th{background:#F5F7F9;color:#5A6573;font-size:12px}.p{font-family:ui-monospace,Consolas,monospace;word-break:break-all}.r{color:#B42318;font-weight:700}'
         '.m{color:#5A6573;font-size:12px}.ok{color:#2E5E3F;font-weight:700}a{color:#1F5FBF}.sc{overflow-x:auto}.ycrash i{color:#B42318;text-decoration:underline}.ycause i{color:#B42318}'
         '.ydesigned i{color:#2E5E3F}summary{cursor:pointer;font-weight:600}</style></head><body><div class="w">'
         '<a href="/portal">← Home</a><h1>Refused and failed pages</h1>']
    o.append('<div class="c">Every request the web servers answered with a refusal or a failure, for the clinic\'s own pages, last 30 days '
             '(%s to %s). Read from the servers\' own logs each morning at 06:40; a page that appears for the first time comes to you as a notification. '
             'Nothing here changes anything.<br><span class="m">Checked %s · %s</span></div>' % (_esc(r.get("since", "")), _esc(r.get("until", "")), _esc(st.get("at", "never")), _esc(st.get("told", ""))))
    if not rows:
        o.append('<div class="c ok">Nothing refused or failed in the last 30 days.</div>')
    else:
        o.append('<div class="c sc"><table><thead><tr><th>Last seen</th><th>Page</th><th>Answer</th><th>Times</th><th>First seen</th><th>What it means</th>'
                 '<th>Why</th></tr></thead><tbody>')
        for x in rows:
            v = x.get("verdict") or ""
            o.append('<tr><td>%s</td><td class="p">%s %s</td><td class="r">%s</td><td>%d</td><td>%s</td><td>%s</td><td class="%s">%s%s</td></tr>' % (
                _esc(x["last"][:16]), _esc(x["method"]), _esc(x["page"]), _esc(x["status"]), x["count"], _esc(x["first"][:16]), _esc(x["words"]),
                "y" + re.sub(r"\W", "", v), ('<i>%s</i> &middot; ' % _esc(v)) if v else "", _esc(x.get("why") or "")))
        o.append('</tbody></table></div>')
    oth = r.get("causes_other") or []
    if oth:
        o.append('<details class="c"><summary>Errors in the services\' own logs that no page above shows (%d)</summary><div class="sc"><table><thead><tr>'
                 '<th>Last seen</th><th>Service</th><th>Page</th><th>Error</th><th>Where in the code</th><th>Times</th><th>First seen</th></tr></thead><tbody>' % len(oth))
        for c in oth[:60]:
            o.append('<tr><td>%s</td><td>%s</td><td class="p">%s %s</td><td>%s</td><td class="p">%s</td><td>%d</td><td>%s</td></tr>' % (
                _esc(c["last"][:16]), _esc(c["unit"]), _esc(c["method"] if c["method"] != "-" else ""), _esc(c["page"] if c["page"] != "-" else "(no page)"),
                _esc(c["error"]), _esc(c["at"]), c["count"], _esc(c["first"][:16])))
        o.append('</tbody></table></div></details>')
    rs = r.get("refusal_since") or {}
    o.append('<div class="c m">Designed or crash: told by the apps since %s. Causes read from: %s.</div>' % (
        _esc(", ".join("%s %s" % (k, v[:16]) for k, v in sorted(rs.items())) or "-- not yet (the refusal log has no line)"),
        _esc("; ".join("%s %s" % (u, j) for u, j in (r.get("journals") or {}).items()) or "not read yet")))
    fl = r.get("files") or []
    o.append('<div class="c m">Logs read: %s</div>' % (", ".join("%s (%d lines)" % (_esc(os.path.basename(f["path"])), f["lines"]) for f in fl) or "none found"))
    o.append('</div></body></html>')
    return "".join(o)


def init(app, db_getter, require_fn, current_user_fn=None):
    """Mount only; reads no database (F-303)."""
    global _require
    from flask import Response, jsonify                               # noqa: PLC0415
    _require = require_fn

    def page():
        u, err = _owner()
        if err:
            return err
        return Response(page_html(_load()), mimetype="text/html", headers={"Cache-Control": "no-store"})

    def api():
        u, err = _owner()
        if err:
            return err
        st = _load()
        return jsonify(ok=True, kit=KIT, at=st.get("at"), new=st.get("new"), report=st.get("report") or {})

    app.add_url_rule("/finance/packs/errors", "s1616_errors", page)
    app.add_url_rule("/finance/packs/errors/api", "s1616_errors_api", api)


def main(argv):
    if "--report" in argv:
        days = int(argv[argv.index("--days") + 1]) if "--days" in argv else 30
        r = (_load().get("report") or {}) if "--saved" in argv else scan(days)          # --saved: the last run's, not read again
        r.setdefault("rows", []); r.setdefault("files", []); r.setdefault("since", "?"); r.setdefault("until", "?")
        print("LOOK-BACK %s to %s: %d page lines refused or failed" % (r["since"], r["until"], len(r["rows"])))
        for f in r["files"]:
            print("  log %s: %d lines, %d read, %d kept" % (f["path"], f["lines"], f["parsed"], f["kept"]))
        for x in r["rows"]:
            print("  %s  %s %s -> %s  x%d  (first %s)  %s" % (x["last"][:16], x["method"], x["page"], x["status"], x["count"], x["first"][:16], x["words"]))
            if x.get("why"):
                print("        why: %s" % x["why"])
        for c in r.get("causes_other") or []:
            print("  service error  %s  %s %s: %s at %s  x%d  (first %s)" % (c["last"][:16], c["unit"], c["page"], c["error"], c["at"], c["count"], c["first"][:16]))
        print("  refusal log: %d lines; told since %s" % (r.get("refusal_lines", 0), r.get("refusal_since") or "never"))
        return 0
    if "--causes" in argv:
        days = int(argv[argv.index("--days") + 1]) if "--days" in argv else 30
        cz = causes(days)
        for u, j in cz["journals"].items():
            print("  journal %s: %s" % (u, j))
        for c in cz["list"]:
            print("  %s  %s  %s %s: %s at %s  x%d  (first %s)" % (c["last"][:16], c["unit"], c["method"], c["page"], c["error"], c["at"], c["count"], c["first"][:16]))
        return 0
    if "--nightly" in argv:
        nightly(first="--first" in argv)
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

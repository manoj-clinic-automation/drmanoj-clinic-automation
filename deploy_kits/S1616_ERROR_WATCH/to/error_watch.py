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
"""
import datetime as dt
import glob
import gzip
import json
import os
import re
import sys

KIT = "S1616"
HERE = os.path.dirname(os.path.abspath(__file__))
GLOBS = [g for g in os.environ.get("ERROR_WATCH_GLOBS", "").split(os.pathsep) if g] or [
    "/home/*/logs/*access*", "/var/log/nginx/*access*", "/root/*/access.log*", "/root/*/*access*.log*"]
STATE = os.environ.get("ERROR_WATCH_STATE", os.path.join(HERE, "logs", "error_watch.json"))
APP_PREFIXES = ("/finance", "/portal", "/scanapp", "/register", "/ledger", "/rm", "/bills", "/assets", "/stationery", "/ot/",
                "/desk", "/staff-jobs", "/intake", "/renewals", "/procroom", "/xray", "/api/", "/wa", "/mo-callhook", "/call",
                "/staff", "/files", "/account", "/admin", "/login", "/batteries", "/machines")
LINE_RE = re.compile(r'^(\S+) \S+ \S+ \[(\d{2})/(\w{3})/(\d{4}):(\d{2}):(\d{2}):(\d{2})[^\]]*\] "([A-Z]+) (\S+)[^"]*" (\d{3}) ')
MON = {m: i for i, m in enumerate(("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"), 1)}
WORDS = {"405": "the page sent to an address that refuses this kind of request",
         "404": "the page saved to an address that does not exist",
         "413": "the upload was too big for the server",
         "400": "the server could not read what the page sent",
         "5xx": "the server failed (an error in the code, or a service down)"}


def _now():
    v = os.environ.get("ERROR_WATCH_NOW", "")
    return dt.datetime.fromisoformat(v) if v else dt.datetime.utcnow() + dt.timedelta(hours=5, minutes=30)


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
            ip, dd, mon, yy, hh, mi, ss, method, path, status = m.groups()
            if method in ("OPTIONS", "HEAD") or ip in ("127.0.0.1", "::1"):
                continue
            k = kind(method, status)
            if not k:
                continue
            pth = path.split("?", 1)[0]
            if not pth.startswith(APP_PREFIXES):
                continue
            try:
                t = dt.datetime(int(yy), MON.get(mon, 1), int(dd), int(hh), int(mi), int(ss))
            except ValueError:
                continue
            if t < since or t > now + dt.timedelta(hours=12):
                continue
            key = (method, norm(pth), status)
            a = agg.setdefault(key, dict(method=method, page=norm(pth), status=status, kind=k, count=0, first="", last="", logs=set()))
            a["count"] += 1
            iso = t.isoformat(sep=" ")
            a["first"] = min(a["first"] or iso, iso)
            a["last"] = max(a["last"], iso)
            a["logs"].add(os.path.basename(p).split(".")[0][:40])
            kept += 1
        finfo.append(dict(path=p, lines=n, parsed=parsed, kept=kept))
    rows = []
    for a in agg.values():
        a["logs"] = sorted(a["logs"])
        a["words"] = WORDS.get(a["kind"], "")
        rows.append(a)
    rows.sort(key=lambda r: r["last"], reverse=True)
    return dict(rows=rows, files=finfo, since=since.isoformat(sep=" ")[:16], until=now.isoformat(sep=" ")[:16])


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
    r = scan(30)
    new = [x for x in r["rows"] if "%s %s %s" % (x["method"], x["page"], x["status"]) not in seen]
    for x in r["rows"]:
        seen.add("%s %s %s" % (x["method"], x["page"], x["status"]))
    told = "none new"
    if new and not first:
        body = "\n".join("%s %s -> %s x%d (last %s): %s" % (x["method"], x["page"], x["status"], x["count"], x["last"][5:16], x["words"])
                         for x in new[:8]) + "\nhttps://followup.dr-manoj.in/finance/packs/errors"
        told = (ntfy or _ntfy)("Pages refused or failed: %d new" % len(new), body)
    st.update(seen=sorted(seen), report=r, at=_now().isoformat(sep=" ")[:16], told=told, new=len(new))
    _save(st)
    print("ERRWATCH %s: %d lines in 30 days, %d new, %s; logs %d (%s)" % (
        st["at"], len(r["rows"]), len(new), told, len(r["files"]), ", ".join("%s %d/%d" % (os.path.basename(f["path"]), f["parsed"], f["lines"]) for f in r["files"])[:300]))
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
         '.m{color:#5A6573;font-size:12px}.ok{color:#2E5E3F;font-weight:700}a{color:#1F5FBF}.sc{overflow-x:auto}</style></head><body><div class="w">'
         '<a href="/portal">← Home</a><h1>Refused and failed pages</h1>']
    o.append('<div class="c">Every request the web servers answered with a refusal or a failure, for the clinic\'s own pages, last 30 days '
             '(%s to %s). Read from the servers\' own logs each morning at 06:40; a page that appears for the first time comes to you as a notification. '
             'Nothing here changes anything.<br><span class="m">Checked %s · %s</span></div>' % (_esc(r.get("since", "")), _esc(r.get("until", "")), _esc(st.get("at", "never")), _esc(st.get("told", ""))))
    if not rows:
        o.append('<div class="c ok">Nothing refused or failed in the last 30 days.</div>')
    else:
        o.append('<div class="c sc"><table><thead><tr><th>Last seen</th><th>Page</th><th>Answer</th><th>Times</th><th>First seen</th><th>What it means</th></tr></thead><tbody>')
        for x in rows:
            o.append('<tr><td>%s</td><td class="p">%s %s</td><td class="r">%s</td><td>%d</td><td>%s</td><td>%s</td></tr>' % (
                _esc(x["last"][:16]), _esc(x["method"]), _esc(x["page"]), _esc(x["status"]), x["count"], _esc(x["first"][:16]), _esc(x["words"])))
        o.append('</tbody></table></div>')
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
        r = scan(days)
        print("LOOK-BACK %s to %s: %d page lines refused or failed" % (r["since"], r["until"], len(r["rows"])))
        for f in r["files"]:
            print("  log %s: %d lines, %d read, %d kept" % (f["path"], f["lines"], f["parsed"], f["kept"]))
        for x in r["rows"]:
            print("  %s  %s %s -> %s  x%d  (first %s)  %s" % (x["last"][:16], x["method"], x["page"], x["status"], x["count"], x["first"][:16], x["words"]))
        return 0
    if "--nightly" in argv:
        nightly(first="--first" in argv)
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

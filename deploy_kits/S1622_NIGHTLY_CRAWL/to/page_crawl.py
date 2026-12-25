#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""page_crawl.py -- kit S1622_NIGHTLY_CRAWL (the parent, S775, 25-Dec-2026; the doctor plan's D6; CLINIC_DOCTOR_PROTOCOL_v1 §2, §6). NEW.

WHY. The petrol page refused every Save for six days (F-2428): the page sent to an address the server did not take, and nobody saw it
until a staff member had lost 41 saves. The error watch sees such a thing the morning AFTER staff hit it. This check sees it before:
every night it reads every page's code and asks the running server, for each address a page sends to, whether that address exists and
takes the way the page sends (GET or POST). It is S1616's one-time sweep made nightly.

WHAT IT READS. The served code of the five web apps (/root/finance, /root/portal, /root/assetapp, /root/staff_register, and
/root/staff_ledger.py): every address a page USES -- fetch(...), a form's action + method, XMLHttpRequest.open, sendBeacon, href= / src= /
location= / window.open -- that begins with an app's own path (/finance /portal /scanapp /register /ledger). Not a bare constant, not a
comment line, not a route's own definition, not a self-test (c.get(...)). An address built at run time ('/x/' + id, '/x%s' glued, a
Jinja {% %} block) is skipped and counted, never guessed. A whole segment that is a placeholder (${id}, {{ id }}, %s, {id}, <int:id>)
becomes 1. Also the F-2428 class itself: an address made from Jinja's reserved names (self, super, loop, caller, varargs, kwargs).

HOW IT ASKS. One OPTIONS request per address, through the web server exactly as a phone reaches it (https://followup.dr-manoj.in, the
connection made to this machine), never a GET or a POST: Flask answers OPTIONS from its own route table without running the page, so
nothing is read, written or logged as a visit (the error watch leaves OPTIONS out; the refusal log keeps only saves). The finance app's
gate needs the box's own cron token (X-Finance-Cron, read from clinic-finance's unit file, never printed). An answer:
    200 with Allow   the address exists; the page's way (GET / POST) is in Allow, or it is WRONG (the petrol page's 405)
    404              the address does not exist
    anything else    NOT JUDGED (a gate, a redirect, no answer) -- counted by app; never green by default (F-2430)

WHAT IT WRITES. /root/finance/logs/page_crawl.json alone. The doctor (doctor_core.py, check 'crawl') turns it into findings: a save
(an explicit POST) to a missing address or one that refuses POST = S1; a GET page address missing or refusing GET = S2; a reserved-name
address = S1; an app whose addresses could not be judged = S3.

  python3 page_crawl.py --run        cron 05:40 (# S1622_NIGHTLY_CRAWL); off: /root/finance/_off/S1622_CRAWL_OFF
  python3 page_crawl.py --extract    the addresses found, no request made
  python3 page_crawl.py --report     the last run, read from its file
No patient data: an address, a file name and line, a method, an answer code."""
import datetime as dt
import http.client
import json
import os
import re
import socket
import ssl
import sys
import time

KIT = "S1622_NIGHTLY_CRAWL"
FIN = os.path.dirname(os.path.abspath(__file__))
E = os.environ.get
ROOTS = [r for r in (E("CRAWL_ROOTS") or "/root/finance:/root/portal:/root/assetapp:/root/staff_register:/root/staff_ledger.py").split(os.pathsep) if r]
OUT = E("CRAWL_OUT") or os.path.join(FIN, "logs", "page_crawl.json")
OFF = E("CRAWL_OFF") or os.path.join(FIN, "_off", "S1622_CRAWL_OFF")
HOST = E("CRAWL_HOST") or "followup.dr-manoj.in"
CONNECT = E("CRAWL_CONNECT") or "127.0.0.1:443"            # this machine's web server, as a phone reaches it
SCHEME = E("CRAWL_SCHEME") or "https"
UNIT = E("CRAWL_UNIT") or "/etc/systemd/system/clinic-finance.service"
NAP = float(E("CRAWL_NAP") or "0.02")
APPS = ("finance", "portal", "scanapp", "register", "ledger")
RESERVED = r"(?:self|super|loop|caller|varargs|kwargs)"
LIT = re.compile(r"""\\?(['"`])(/(?:%s)(?:/[^'"`\\\s]*)?)""" % "|".join(APPS))
LINT = re.compile(r"""(?:action|href|src|formaction)\s*=\s*\\?['"][^'"]{0,120}?\{\{\s*%s\b|fetch\(\s*\\?['"`][^'"`]{0,120}?\{\{\s*%s\b""" % (RESERVED, RESERVED))


def now():
    v = E("CRAWL_NOW", "")
    return dt.datetime.fromisoformat(v) if v else (dt.datetime.utcnow() + dt.timedelta(hours=5, minutes=30)).replace(microsecond=0)


def files():
    for r in ROOTS:
        if os.path.isfile(r):
            yield r, os.path.dirname(r)
            continue
        for dp, dn, fn in os.walk(r):
            dn[:] = sorted(d for d in dn if d != "__pycache__" and not d.startswith((".", "_")) and d not in ("venv", "node_modules", "logs", "scans"))
            for f in sorted(fn):
                if f.endswith((".py", ".html", ".js")) and ".bak" not in f and ".removed" not in f and not f.startswith(("patch_", "walk_", "test_", "rehearse")):
                    yield os.path.join(dp, f), r


def _seg_placeholders(a):
    """Whole-segment placeholders -> 1; a placeholder glued to other text -> None (built at run time, not guessed)."""
    out, ph = [], False
    for seg in a.split("/"):
        t = seg
        t = re.sub(r"\$\{[^}]*\}", "\x00", t)
        t = re.sub(r"\{\{[^}]*\}\}", "\x00", t)
        t = re.sub(r"%\(?\w*\)?[sd]", "\x00", t)
        t = re.sub(r"\{[A-Za-z_][\w.]*(?::[^}]*)?\}", "\x00", t)
        t = re.sub(r"<(?:\w+:)?\w+>", "\x00", t)
        if "\x00" in t:
            if t != "\x00":
                return None
            t, ph = "1", True
        if re.search(r"[{}%<>$]", t):
            return None
        out.append(t)
    return "/".join(out), ph


def extract():
    """-> (uses, skipped, lint, nfiles): uses {(method or '', address): {where: [...], ph: a placeholder in it}}; method '' = existence only."""
    uses, skipped, lint, n = {}, {"built": 0, "base": 0}, [], 0
    for p, root in files():
        try:
            with open(p, encoding="utf-8", errors="replace") as fh:
                s = fh.read()
        except OSError:
            continue
        n += 1
        rel = os.path.relpath(p, os.path.dirname(root.rstrip("/")) if os.path.isdir(root) else os.path.dirname(p))
        for m in LINT.finditer(s):
            lint.append("%s:%d" % (rel, s.count("\n", 0, m.start()) + 1))
        for m in LIT.finditer(s):
            q, raw = m.group(1), m.group(2)
            ls = s.rfind("\n", 0, m.start()) + 1
            if s[ls:m.start()].lstrip().startswith(("#", "//")):
                continue
            pre = s[max(0, m.start() - 80):m.start()]
            kind, meth = "", ""
            if re.search(r"fetch\(\s*$", pre):
                kind = "fetch"
            elif re.search(r"(?<![\w-])action\s*=\s*$", pre):
                kind = "form"
            elif re.search(r"\.open\(\s*\\?['\"](GET|POST)\\?['\"]\s*,\s*$", pre):
                kind, meth = "xhr", re.search(r"(GET|POST)\\?['\"]\s*,\s*$", pre).group(1)
            elif re.search(r"sendBeacon\(\s*$", pre):
                kind, meth = "beacon", "POST"
            elif re.search(r"(?<![\w-])(href|src)\s*=\s*$", pre) or re.search(r"location(?:\.href)?\s*=\s*$", pre) or re.search(r"window\.open\(\s*$", pre):
                kind, meth = "link", "GET"
            if not kind:
                continue                                              # a constant, a route, a test: not a page's use
            end = m.end()
            if re.match(r"\\?" + re.escape(q) + r"\s*\+", s[end:end + 6]) and "?" not in raw:
                skipped["built"] += 1
                continue
            a = raw.split("?", 1)[0].split("#", 1)[0]
            if "{%" in a:
                skipped["built"] += 1
                continue
            if a.endswith("/") and len(a) > 1:
                skipped["base"] += 1
                continue
            sp = _seg_placeholders(a)
            if sp is None:
                skipped["built"] += 1
                continue
            a, ph = sp
            if kind == "fetch":
                w = s[end:end + 600]
                nx = w.find("fetch(")
                w = w[:nx] if nx > 0 else w
                mm = re.search(r"method\s*:\s*\\?['\"](\w+)", w, re.I)
                if mm:
                    meth = mm.group(1).upper()
                elif re.match(r"\\?" + re.escape(q) + r"\s*\)", s[end:end + 6]):
                    meth = "GET"                                      # fetch('/x') with nothing after: the browser GETs
            elif kind == "form":
                st = s.rfind("<form", max(0, m.start() - 600), m.start())
                tag = s[st:s.find(">", m.start()) + 1] if st >= 0 else ""
                mm = re.search(r"\bmethod\s*=\s*\\?['\"]?(\w+)", tag, re.I)
                meth = mm.group(1).upper() if mm else ""
            key = (meth if meth in ("GET", "POST", "PUT", "DELETE", "PATCH") else "", a.rstrip("/") or a)
            u = uses.setdefault(key, {"where": [], "ph": False})
            u["ph"] = u["ph"] or ph
            if len(u["where"]) < 5:
                u["where"].append("%s:%d" % (rel, s.count("\n", 0, m.start()) + 1))
    return uses, skipped, lint, n


def _token():
    v = E("CRAWL_TOKEN")
    if v is not None:
        return v
    try:
        with open(UNIT, encoding="utf-8") as fh:
            for ln in fh:
                m = re.match(r"\s*Environment=\"?FINANCE_CRON_TOKEN=([^\"\s]+)", ln)
                if m:
                    return m.group(1)
    except OSError:
        pass
    return ""


class _Front(http.client.HTTPSConnection):
    """https://HOST, the connection made to CONNECT (this machine), the certificate checked against HOST."""

    def connect(self):
        h, p = CONNECT.rsplit(":", 1)
        sock = socket.create_connection((h, int(p)), self.timeout)
        self.sock = self._context.wrap_socket(sock, server_hostname=self.host)


def _conn():
    if SCHEME == "http":
        h, p = CONNECT.rsplit(":", 1)
        return http.client.HTTPConnection(h, int(p), timeout=10)
    return _Front(HOST, 443, timeout=10, context=ssl.create_default_context())


def probe(addresses, token):
    """-> {address: (code, allow)} by OPTIONS; one connection kept open while it answers."""
    res, c = {}, None
    for a in addresses:
        at = a
        for _try in (1, 2, 3):
            try:
                if c is None:
                    c = _conn()
                hd = {"Host": HOST, "User-Agent": "clinic-doctor-crawl/S1622"}
                if at.startswith("/finance") and token:
                    hd["X-Finance-Cron"] = token
                c.request("OPTIONS", at, headers=hd)
                r = c.getresponse()
                r.read()
                res[a] = (r.status, r.getheader("Allow") or "")
                if (r.getheader("Connection") or "").lower() == "close":
                    c.close()
                    c = None
                loc = re.sub(r"^https?://[^/]+", "", r.getheader("Location") or "").split("?", 1)[0]
                if r.status in (301, 302, 307, 308) and loc and loc != at and loc.rstrip("/") == at.rstrip("/"):
                    at = loc                                          # only the slash redirect is followed, never a sign-in page
                    continue
                break
            except (OSError, http.client.HTTPException) as ex:
                try:
                    c.close()
                except Exception:                                    # noqa: BLE001
                    pass
                c = None
                res[a] = (0, type(ex).__name__)
        time.sleep(NAP)
    if c is not None:
        c.close()
    return res


def app_of(a):
    return a.strip("/").split("/", 1)[0]


def run():
    t0 = time.time()
    uses, skipped, lint, n = extract()
    token = _token()
    addrs = sorted({a for _m, a in uses})
    ans = probe(addrs, token)
    missing, wrong, judged, nj, apps = [], [], 0, {}, {}
    for (m, a), u in sorted(uses.items(), key=lambda kv: (kv[0][1], kv[0][0])):
        code, allow = ans.get(a, (0, ""))
        where = u["where"]
        apps[app_of(a)] = apps.get(app_of(a), 0) + 1
        if code == 404 and u["ph"]:
            skipped["placeholder 404"] = skipped.get("placeholder 404", 0) + 1     # its filler may not be a value the route takes
        elif code == 404:
            judged += 1
            missing.append(dict(method=m, addr=a, where=where))
        elif code == 200 and allow:
            judged += 1
            al = {x.strip().upper() for x in allow.split(",")}
            if m and m not in al:
                wrong.append(dict(method=m, addr=a, allow=sorted(al - {"OPTIONS", "HEAD"}), where=where))
        else:
            k = app_of(a)
            nj[k] = nj.get(k, 0) + 1
    d = dict(at=now().isoformat(sep=" ")[:19], kit=KIT, files=n, uses=len(uses), addresses=len(addrs), judged=judged,
             not_judged=nj, per_app=apps, skipped=skipped, missing=missing, wrong=wrong, lint=lint[:50], token=bool(token), took_s=round(time.time() - t0, 1),
             codes=_codes(ans))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    tmp = OUT + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(d, fh, ensure_ascii=False, indent=1)
    os.replace(tmp, OUT)
    return d


def _codes(ans):
    c = {}
    for code, _a in ans.values():
        c[str(code)] = c.get(str(code), 0) + 1
    return c


def say(d):
    return ("CRAWL %s: %d files, %d uses of %d addresses; judged %d; missing %d; wrong way %d; reserved-name %d; not judged %s; skipped %s; "
            "answers %s; token %s; %.1f s" % (d["at"], d["files"], d["uses"], d["addresses"], d["judged"], len(d["missing"]), len(d["wrong"]),
                                              len(d["lint"]), d["not_judged"] or "none", d["skipped"], d["codes"], "yes" if d["token"] else "NO",
                                              d["took_s"]))


def main(argv):
    if argv[:1] == ["--run"]:
        if os.path.exists(OFF):
            print("%s crawl: off (%s)" % (now(), OFF))
            return 0
        d = run()
        print(say(d))
        for x in d["missing"][:20]:
            print("  MISSING  %-4s %s  (%s)" % (x["method"] or "-", x["addr"], ", ".join(x["where"][:2])))
        for x in d["wrong"][:20]:
            print("  WRONG    %-4s %s  takes %s  (%s)" % (x["method"], x["addr"], "/".join(x["allow"]), ", ".join(x["where"][:2])))
        for x in d["lint"][:10]:
            print("  RESERVED %s" % x)
        return 0
    if argv[:1] == ["--extract"]:
        uses, skipped, lint, n = extract()
        print(json.dumps(dict(files=n, skipped=skipped, lint=lint, uses=[[m, a, u["where"][:2], u["ph"]] for (m, a), u in sorted(uses.items(), key=lambda kv: kv[0][1])]),
                         ensure_ascii=False))
        return 0
    if argv[:1] == ["--report"]:
        try:
            with open(OUT, encoding="utf-8") as fh:
                print(say(json.load(fh)))
        except (OSError, ValueError) as ex:
            print("no run yet (%s)" % type(ex).__name__)
        return 0
    print("by hand: --run | --extract | --report")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

#!/usr/bin/env python3
"""walk_s1616.py <dir with error_watch.py and aaj_kaam.py> -- S1616_ERROR_WATCH on MADE-UP logs (nginx and gunicorn combined format,
a rotated .gz, a line older than 30 days): the petrol page's 405 kept and named; a GET 404 left out (a mistyped address is not a page
failing); a POST 404, a 413 and a 502 kept; a bot's POST outside the clinic's pages, a server's own request, OPTIONS left out; the
part after '?' never read (a made-up key never appears anywhere); numbers and dates in an address folded; the first night tells
nothing, a new line the next night is told once, then quiet; his page answers his login alone; aaj_kaam.py mounts it once, last.
The control: S1606's aaj_kaam.py and no error_watch.py -> red. Prints PASS/FAIL and 'RESULT S1616 k/N'."""
import datetime as dt, gzip, importlib, json, os, shutil, sys, tempfile
D = os.path.abspath(sys.argv[1]); R = []
def ck(n, c, why=""):
    R.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ("" if c else " -- " + str(why)[:240]))
T = tempfile.mkdtemp(); KEY = "zzMADEUPKEYzz"
def L(ip, t, m, p, s):
    return '%s - - [%s +0530] "%s %s HTTP/1.1" %d 512 "-" "Mozilla/5.0"\n' % (ip, t.strftime("%d/%b/%Y:%H:%M:%S"), m, p, s)
now = dt.datetime(2026, 12, 25, 6, 40)
d1 = dt.datetime(2026, 12, 20, 10, 4); d2 = dt.datetime(2026, 12, 24, 18, 30); old = dt.datetime(2026, 11, 1, 9, 0)
os.makedirs(os.path.join(T, "home", "site", "logs")); os.makedirs(os.path.join(T, "root", "finance"))
ng = os.path.join(T, "home", "site", "logs", "site-access.log")
with open(ng, "w") as fh:
    for i in range(6):
        fh.write(L("49.36.1.2", d1 + dt.timedelta(days=i % 5), "POST", "/scanapp/rm/vehicles/%3CTemplateReference%20None%3E", 405))
    fh.write(L("49.36.1.2", d2, "GET", "/scanapp/rm/vehicles/log", 200))
    fh.write(L("49.36.1.2", d2, "GET", "/finance/nothing-here", 404))
    fh.write(L("49.36.1.2", d2, "POST", "/portal/forms/upload", 413))
    fh.write(L("45.1.1.1", d2, "POST", "/wp-login.php", 404))
    fh.write(L("127.0.0.1", d2, "GET", "/finance/aaj", 500))
    fh.write(L("49.36.1.2", d2, "OPTIONS", "/finance/x", 405))
    fh.write("garbage line\n")
with gzip.open(ng + ".2.gz", "wt") as fh:
    fh.write(L("49.36.1.2", d1, "POST", "/finance/slips/desk/api/save?key=" + KEY, 502))
    fh.write(L("49.36.1.2", old, "POST", "/finance/old/thing", 500))
gu = os.path.join(T, "root", "finance", "access.log")
with open(gu, "w") as fh:
    fh.write(L("10.0.0.5", d2, "POST", "/finance/lab/123/save", 404))
    fh.write(L("10.0.0.5", d2 + dt.timedelta(minutes=1), "POST", "/finance/lab/456/save", 404))
    fh.write(L("10.0.0.5", d2, "GET", "/finance/clinic/day/2026-12-24", 500))
os.environ.update(ERROR_WATCH_GLOBS=os.pathsep.join([os.path.join(T, "home", "*", "logs", "*access*"), os.path.join(T, "root", "*", "access.log*")]),
                  ERROR_WATCH_STATE=os.path.join(T, "state.json"), ERROR_WATCH_NOW=now.isoformat())
sys.path.insert(0, D)
try:
    import error_watch as E
except Exception as ex:
    ck("A00 error_watch.py is there", False, type(ex).__name__); print("RESULT S1616 0/1"); sys.exit(0)
r = E.scan(30)
by = {(x["method"], x["page"], x["status"]): x for x in r["rows"]}
ck("A01 the petrol page's 405: kept, 6 times, first 20-Dec, its words", ("POST", "/scanapp/rm/vehicles/%3CTemplateReference%20None%3E", "405") in by
   and by[("POST", "/scanapp/rm/vehicles/%3CTemplateReference%20None%3E", "405")]["count"] == 6
   and by[("POST", "/scanapp/rm/vehicles/%3CTemplateReference%20None%3E", "405")]["first"].startswith("2026-12-20 10:04")
   and "refuses" in by[("POST", "/scanapp/rm/vehicles/%3CTemplateReference%20None%3E", "405")]["words"], list(by))
ck("A02 a POST 404 (numbers folded: /finance/lab/N/save x2), a 413, a 502 from the rotated .gz, a GET 500 kept",
   by.get(("POST", "/finance/lab/N/save", "404"), {}).get("count") == 2 and ("POST", "/portal/forms/upload", "413") in by
   and ("POST", "/finance/slips/desk/api/save", "502") in by and ("GET", "/finance/clinic/day/DATE", "500") in by, list(by))
ck("A03 left out: the GET 404, the bot's POST, the server's own 500, OPTIONS, the 1-Nov line", not any(k[1] in ("/finance/nothing-here", "/wp-login.php", "/finance/old/thing")
   for k in by) and ("GET", "/finance/aaj", "500") not in by and not any(k[0] == "OPTIONS" for k in by) and len(by) == 5, sorted(by))
ck("A04 every log read, the garbage line counted but not read", len(r["files"]) == 3 and sum(f["lines"] for f in r["files"]) == 18 and sum(f["parsed"] for f in r["files"]) == 17, r["files"])
calls = []
st = E.nightly(ntfy=lambda t, b: calls.append((t, b)) or "ntfy sent (walk)", first=True)
ck("A05 the first night (the install): all five remembered, nothing told", not calls and len(st["seen"]) == 5 and st["told"] == "none new", (calls, st.get("told")))
with open(gu, "a") as fh:
    fh.write(L("10.0.0.5", dt.datetime(2026, 12, 25, 5, 0), "POST", "/finance/packs/tax/api/zip", 500))
st = E.nightly(ntfy=lambda t, b: calls.append((t, b)) or "ntfy sent (walk)")
ck("A06 a new failing page the next night: told once, naming it and the page's address", len(calls) == 1 and "/finance/packs/tax/api/zip" in calls[0][1]
   and "1 new" in calls[0][0] and "/finance/packs/errors" in calls[0][1] and st["new"] == 1, calls)
st = E.nightly(ntfy=lambda t, b: calls.append((t, b)) or "ntfy sent (walk)")
ck("A07 the night after: quiet (already told)", len(calls) == 1 and st["new"] == 0)
blob = open(os.environ["ERROR_WATCH_STATE"]).read() + json.dumps(r) + "".join(b for _t, b in calls)
ck("A08 the part after '?' is never kept (the made-up key appears nowhere)", KEY not in blob)
from flask import Flask
app = Flask("w"); who = {"u": "manoj"}
def req(*a, **k):
    return dict(user=who["u"], roles=["checker"]), None
E.init(app, None, req, None); c = app.test_client()
h = c.get("/finance/packs/errors").get_data(as_text=True)
ck("A09 his page: 200, the petrol line with its words, the logs read", "TemplateReference" in h and "refuses this kind of request" in h and "site-access.log" in h and "Refused and failed pages" in h, h[:300])
j = c.get("/finance/packs/errors/api").get_json()
ck("A10 the api answers the report", j["ok"] and len(j["report"]["rows"]) == 6, j.get("report", {}).get("rows", [])[:1])
who["u"] = "shivani"
ck("A11 another login: 403", c.get("/finance/packs/errors").status_code == 403 and c.get("/finance/packs/errors/api").status_code == 403)
k = open(os.path.join(D, "aaj_kaam.py"), encoding="utf-8").read()
ck("A12 aaj_kaam.py mounts it once, after S1606's block, and ends with it", k.count("import error_watch") == 1 and k.index("S1606_GST_DRAFT_GUIDE") < k.index("S1616_ERROR_WATCH")
   and k.rstrip().endswith("# ================================================================ S1616 end") and k.count("import gst_draft") == 1)
shutil.rmtree(T, ignore_errors=True)
print("RESULT S1616 %d/%d" % (sum(R), len(R)))

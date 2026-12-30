#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1740_app.py -- S1740_SCANNER_SHAVEZ_FIRST: the real scan app on a made-up root (nothing of the box's data is opened, nothing leaves the machine).
  --live DIR   the app as it is on the box          --files DIR  the kit's files laid over a copy of it (absent = the control)
Proves: switches off -> the intake byte for byte as the live file; a switch on -> the intake opens as today's page, byte for byte but for one script,
and Sanjeevni never leaves it; another lane gets the new face; Shavez's switch is his alone; scan.v3_sanj on -> S1734's faces as they were.
  --serve PORT  the same made-up app on 127.0.0.1 for the browser walk (cookie walk_u = manoj | shavez | shivani)."""
import os, re, shutil, sqlite3, subprocess, sys, tempfile, json


def opt(k, d=None):
    return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d


LIVE, FILES, PROBE, SERVE = opt("--live", "/root/assetapp"), opt("--files"), opt("--probe"), opt("--serve")
LIVE_SH = opt("--shared", os.path.join(os.path.dirname(os.path.abspath(LIVE)), "shared"))
KIT = ("asset_register.py", "switches.py")
URLS = ("/intake", "/intake?lane=pharmacy", "/intake?lane=pharmacy&vendor=Walk%20Medicos&bill_no=W-17&amount=120&rescan_of=B-0001", "/intake?lane=owner_expense",
        "/intake?from=/scanapp/bills", "/intake?old=1", "/intake?lane=other_doc&bill_month=2020-01", "/intake?lane=clinic&new=1&open=1", "/intake?new=1", "/intake?lane=pharmacy&new=1", "/intake?lane=clinic&old=1")
MINE = ("scan.v3_me", "scan.v3", "scan.v3_auto", "scan.v3_old_link", "scan.v3_shavez", "scan.v3_sanj")
U = {"manoj": {"id": 1, "username": "manoj", "display_name": "Dr Manoj", "role": "owner", "active": 1},
     "shavez": {"id": 2, "username": "shavez", "display_name": "Shavez", "role": "manager", "active": 1},
     "shivani": {"id": 3, "username": "shivani", "display_name": "Shivani", "role": "reception", "active": 1},
     "reception": {"id": 4, "username": "reception", "display_name": "Reception", "role": "reception", "active": 1}}


def build(files):
    """the made-up root; returns (module, work dir)"""
    w = tempfile.mkdtemp(prefix="walk_s1740_"); app = os.path.join(w, "app")
    for d in ("app", "app/static", "uploads", "key", "shared"):
        os.makedirs(os.path.join(w, d))
    for f in os.listdir(LIVE):
        p = os.path.join(LIVE, f)
        if os.path.isfile(p) and re.fullmatch(r"[A-Za-z0-9_]+\.(py|js|json)", f):
            shutil.copy2(p, os.path.join(app, f))
    for f in KIT:
        if files and os.path.exists(os.path.join(files, f)):
            shutil.copy(os.path.join(files, f), os.path.join(app, f))
    lib = os.path.join(LIVE, "static", "opencv.js")
    if os.path.exists(lib):
        os.symlink(os.path.abspath(lib), os.path.join(app, "static", "opencv.js"))
    for f in os.listdir(LIVE_SH):
        if re.fullmatch(r"[A-Za-z0-9_]+\.py", f):
            shutil.copy2(os.path.join(LIVE_SH, f), os.path.join(w, "shared", f))
    open(os.path.join(w, "key", "k"), "w").write("made-up\n")
    no = lambda n: os.path.join(w, "none", n)                          # noqa: E731
    os.environ.update(ASSETS_DB=os.path.join(w, "assets.db"), ASSETS_UPLOADS=os.path.join(w, "uploads"), SHARED_LIB_DIR=os.path.join(w, "shared"),
                      SCANAPP_ANTHROPIC_KEY_FILE=os.path.join(w, "key", "k"), SCANAPP_ANTHROPIC_URL="https://made-up.invalid/v1", SARVAM_API_KEY="",
                      CLINIC_PORTAL_DIR=no("p"), FINANCE_LOCAL_URL="http://127.0.0.1:9", FINANCE_RENEWALS_STATE=no("s"), READER_WATCH_STATE=no("r"),
                      READER_WATCH_STUB=no("rl"), READER_WATCH_ALL_OFF=no("off"), FINANCE_DB_FOR_STOCK=no("f"), FINANCE_DB_FOR_SCANS=no("f2"),
                      SPINE_DB_FOR_SCANS=no("n3"), OTHERDOC_ALL_OFF=no("AO"), OTS_LIBRARY_DB=no("lib"), OTS_FINANCE_DB=no("f"), LAB_DB_FOR_STK=no("lab"))
    os.chdir(app)
    here = os.path.dirname(os.path.abspath(__file__))
    sys.path = [app] + [p for p in sys.path if os.path.abspath(p or ".") != here]
    import urllib.request as ur                                        # nothing leaves the machine
    def _no(*a, **k): raise OSError("walk: no network")
    ur.urlopen = _no
    import asset_register as A                                         # noqa: E402
    con = sqlite3.connect(os.path.join(w, "assets.db"))
    con.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('scan.lanes5','on')"); con.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('scan.cv','on')")
    con.commit(); con.close()
    return A, w


def put(w, **kv):
    con = sqlite3.connect(os.path.join(w, "assets.db"))
    for k in MINE:
        con.execute("DELETE FROM settings WHERE key=?", (k,))
    for k, v in kv.items():
        con.execute("INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)", (k.replace("__", "."), v))
    con.commit(); con.close()


if SERVE:
    A, w = build(FILES)
    from flask import request as rq                                    # noqa: E402
    A.current_user = lambda: U.get(rq.cookies.get("walk_u") or "")
    put(w, **{k.replace(".", "__"): v for k, v in (x.split("=") for x in (opt("--set") or "").split(",") if x)})
    JSPDF = opt("--jspdf")
    if JSPDF:
        @A.app.after_request
        def _pdf(r):                                                   # the page's own CDN line, served from here
            if r.mimetype == "text/html" and not r.direct_passthrough:
                r.set_data(r.get_data(as_text=True).replace("https://cdnjs.cloudflare.com/ajax/libs/jspdf/2.5.1/jspdf.umd.min.js", "/walk/jspdf.js"))
            return r
        A.app.view_functions["walk_pdf"] = lambda: __import__("flask").send_file(JSPDF)
        A.app.url_map.add(__import__("werkzeug.routing", fromlist=["Rule"]).Rule("/walk/jspdf.js", endpoint="walk_pdf"))
    print("ROOT " + w, flush=True)
    A.app.run("127.0.0.1", int(SERVE), threaded=True); sys.exit(0)

if PROBE:                                                               # one process per build: the module's names are its own
    import time as _t
    _FIX = 1798617000.0; _LT, _GM = _t.localtime, _t.gmtime; _t.time = lambda: _FIX                       # one clock for both runs
    _t.localtime = lambda s=None: _LT(_FIX if s is None else s); _t.gmtime = lambda s=None: _GM(_FIX if s is None else s)
    A, w = build(FILES)
    WHO = {"u": None}; A.current_user = lambda: WHO["u"]; out = {}; c = A.app.test_client()
    for sname, kv in (("off", {}), ("me", {"scan__v3_me": "on"}), ("all", {"scan__v3": "on"}), ("shavez", {"scan__v3_shavez": "on"}), ("allsanj", {"scan__v3": "on", "scan__v3_sanj": "on"}), ("sanjonly", {"scan__v3_sanj": "on"})):
        put(w, **kv)
        for who in ("manoj", "shavez", "shivani", "reception", ""):
            WHO["u"] = U.get(who)
            for u in URLS:
                r = c.get(u); out["%s|%s|%s" % (sname, who, u)] = [r.status_code, r.get_data(as_text=True)]
    put(w); WHO["u"] = U["manoj"]; SW = sys.modules.get("switches")
    with A.app.test_request_context("/"):
        A.g.user = U["manoj"]; out["card"] = [200, str(SW.card(back="/"))]
    WHO["u"] = U["shavez"]; out["tap_staff"] = [c.post("/desk/switch", data={"key": "scan.v3_shavez", "on": "1"}).status_code, ""]
    json.dump(out, open(PROBE, "w")); shutil.rmtree(w, ignore_errors=True); os._exit(0)

R = []


def ok(cond, name, extra=""):
    R.append(bool(cond)); print(("PASS " if cond else "FAIL ") + name + ((" -- " + str(extra)[:200]) if extra and not cond else ""))


def run(files):
    p = tempfile.mktemp(prefix="s1740_"); a = [sys.executable, "-W", "ignore", "-B", os.path.abspath(__file__), "--live", LIVE, "--shared", LIVE_SH, "--probe", p] + (["--files", files] if files else [])
    r = subprocess.run(a, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=600)
    try:
        d = json.load(open(p)); os.remove(p); return d
    except Exception:                                                  # noqa: BLE001
        print(r.stdout.decode(errors="replace")[-1500:]); return {}


old, new = run(None), run(FILES)
g = lambda d, k: d.get(k, [0, "none"])                                  # noqa: E731
SIDE = re.compile(r"<script id=s1740side>.*?</script>", re.S)
isnew = lambda k: "id=v3card" in g(new, k)[1] and "/scan/full.js" in g(new, k)[1]                       # noqa: E731
today = lambda k, w, u: g(new, k)[0] == 200 and SIDE.sub("", g(new, k)[1]) == g(old, "off|%s|%s" % (w, u))[1]   # noqa: E731
W4 = ("manoj", "shavez", "shivani", "reception"); PH = [u for u in URLS if "lane=pharmacy" in u]; OTH = [u for u in URLS if ("lane=" in u and "pharmacy" not in u and "old=1" not in u) or u == "/intake?new=1"]
PLAIN = ["/intake", "/intake?from=/scanapp/bills"]
ok(len(old) > 300 and len(old) == len(new), "both apps ran on the made-up root (%d answers each)" % len(new))
P = [k for k in old if k.startswith(("off|", "sanjonly|"))]
bad = [k for k in P if g(new, k) != old[k]]
ok(P and not bad, "the scanner's switches off: %d intake pages byte for byte as the live file serves them" % len(P), bad[:2])
bad = [(w, u) for w in W4 for u in PH + PLAIN if not today("all|%s|%s" % (w, u), w, u)]
ok(not bad, "for everyone on: the page opens as today's, and every Sanjeevni link is today's page and scanner, byte for byte but for one script", bad[:2])
ok(all(len(SIDE.findall(g(new, "all|%s|/intake" % w)[1])) == 1 for w in W4), "that script is there, once")
ok(all(isnew("all|%s|%s" % (w, u)) for w in W4 for u in OTH), "a link to another lane: the new face", [(w, u) for w in W4 for u in OTH if not isnew("all|%s|%s" % (w, u))][:2])
ok(all(g(new, "all|%s|%s" % (w, u)) == g(old, "off|%s|%s" % (w, u)) for w in W4 for u in ("/intake?old=1", "/intake?lane=clinic&old=1")), "Purana scanner: today's page, nothing added")
ok(all(g(new, "shavez|%s|%s" % (w, u)) == g(old, "off|%s|%s" % (w, u)) for w in ("manoj", "shivani", "reception", "") for u in URLS), "Shavez's switch: everyone else byte for byte as today")
ok(all(today("shavez|shavez|" + u, "shavez", u) for u in PH + PLAIN) and all(isnew("shavez|shavez|" + u) for u in OTH), "Shavez's switch: he gets today's page for Sanjeevni, the new face for the rest")
ok(all(g(new, "me|%s|%s" % (w, u)) == g(old, "off|%s|%s" % (w, u)) for w in ("shavez", "shivani", "reception", "") for u in URLS) and isnew("me|manoj|/intake?lane=clinic&new=1&open=1"), "his own switch: his login only")
bad = [k for k in old if k.startswith("all|") and g(new, "allsanj|" + k[4:]) != old[k]]
ok("all|manoj|/intake" in old and not bad, "with the Sanjeevni switch on: every face as S1734 made it, byte for byte", bad[:2])
ok("v3wait" in g(new, "all|shivani|/intake?lane=clinic&new=1&open=1")[1] and "function sanj()" in g(new, "all|shivani|/intake?lane=clinic&new=1&open=1")[1], "on the new face a Sanjeevni tap goes back to today's page")
cd = g(new, "card")[1]
ok(all('value="%s"' % k in cd for k in MINE) and "Found, not yet described" not in cd and "for Shavez" in cd, "his Switches card has the two new lines")
ok(g(new, "tap_staff")[0] in (302, 401, 403), "a staff login cannot switch it")
nf = R.count(False); print("FAILS %d of %d" % (nf, len(R))); print("RESULT " + ("GREEN" if nf == 0 else "RED"))

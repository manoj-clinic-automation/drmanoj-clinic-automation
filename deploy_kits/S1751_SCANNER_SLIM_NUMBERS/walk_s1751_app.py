#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1751_app.py -- S1751_SCANNER_SLIM_NUMBERS: the real scan app on a made-up root (nothing of the box's data is opened, nothing leaves the machine).
  --live DIR  the app as it is on the box     --files DIR  the kit's file laid over a copy of it (absent = the control)
Proves: every page as the live files serve it (but for the scanner file's own version stamp), and the new scanner file is the one served."""
import os, re, shutil, sqlite3, subprocess, sys, tempfile, json


def opt(k, d=None):
    return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d


LIVE, FILES, PROBE, SERVE = opt("--live", "/root/assetapp"), opt("--files"), opt("--probe"), opt("--serve")
LIVE_SH = opt("--shared", os.path.join(os.path.dirname(os.path.abspath(LIVE)), "shared"))
KIT = ("scanner_full.js",)
URLS = ("/", "/bills", "/desk", "/desk/month", "/desk/awaited", "/renewals", "/admin", "/assets", "/vendors", "/account", "/procroom", "/rm", "/intake", "/intake?lane=pharmacy", "/intake?old=1")
LINK = re.compile(r'<a href="/intake" data-s838="intake"[^>]*>Scan a paper</a>')
MINE = ("scan.v3_me", "scan.v3", "scan.v3_auto", "scan.v3_old_link", "bar.goto")
U = {"manoj": {"id": 1, "username": "manoj", "display_name": "Dr Manoj", "role": "owner", "active": 1},
     "shavez": {"id": 2, "username": "shavez", "display_name": "Shavez", "role": "manager", "active": 1},
     "shivani": {"id": 3, "username": "shivani", "display_name": "Shivani", "role": "reception", "active": 1},
     "reception": {"id": 4, "username": "reception", "display_name": "Reception", "role": "reception", "active": 1}}


def build(files):
    """the made-up root; returns (module, work dir)"""
    w = tempfile.mkdtemp(prefix="walk_s1751_"); app = os.path.join(w, "app")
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
    _FIX = 1798605000.0; _LT, _GM = _t.localtime, _t.gmtime; _t.time = lambda: _FIX                       # one clock for both runs
    _t.localtime = lambda s=None: _LT(_FIX if s is None else s); _t.gmtime = lambda s=None: _GM(_FIX if s is None else s)
    A, w = build(FILES)
    WHO = {"u": None}; A.current_user = lambda: WHO["u"]; out = {}; c = A.app.test_client()
    for sname, kv in (("off", {}), ("v3", {"scan__v3": "on"}), ("goto", {"bar__goto": "on"})):
        put(w, **kv)
        for who in ("manoj", "shavez", "shivani", ""):
            WHO["u"] = U.get(who)
            for u in URLS:
                r = c.get(u); out["%s|%s|%s" % (sname, who, u)] = [r.status_code, r.get_data(as_text=True)]
    r = c.get("/scan/full.js"); out["js"] = [r.status_code, __import__("hashlib").md5(r.get_data()).hexdigest()]
    json.dump(out, open(PROBE, "w")); shutil.rmtree(w, ignore_errors=True); os._exit(0)

R = []


def ok(cond, name, extra=""):
    R.append(bool(cond)); print(("PASS " if cond else "FAIL ") + name + ((" -- " + str(extra)[:200]) if extra and not cond else ""))


def run(files):
    p = tempfile.mktemp(prefix="s1751_"); a = [sys.executable, "-W", "ignore", "-B", os.path.abspath(__file__), "--live", LIVE, "--shared", LIVE_SH, "--probe", p] + (["--files", files] if files else [])
    r = subprocess.run(a, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=600)
    try:
        d = json.load(open(p)); os.remove(p); return d
    except Exception:                                                  # noqa: BLE001
        print(r.stdout.decode(errors="replace")[-1500:]); return {}


V = re.compile(r"(\?v=)\d+")
old, old2, new = run(None), run(None), run(FILES)
norm = lambda t: V.sub(r"\1", t)                                        # noqa: E731
noise = [k for k in old if norm(old[k][1]) != norm(old2.get(k, [0, ""])[1])]
ok(len(old) > 150 and len(old) == len(new), "both apps ran on the made-up root (%d answers each)" % len(new))
ok(len(noise) <= 6, "the live app answers the same twice (noise %d)" % len(noise), noise)
P = [k for k in old if k != "js" and k not in noise]
bad = [k for k in P if new[k][0] != old[k][0] or norm(new[k][1]) != norm(old[k][1])]
ok(P and not bad, "%d pages (4 logins, switches off / the new scanner on / Shavez's menu on)  as the live files serve them" % len(P), bad[:3])
ok(new.get("off|shivani|/intake") == old.get("off|shivani|/intake") and "off|shivani|/intake" in old, "reception's scan page: byte for byte")
full = open(os.path.join(FILES, "scanner_full.js"), "rb").read()
ok(new.get("js", [0, ""]) == [200, __import__("hashlib").md5(full).hexdigest()] and b"findPage" in full and b"function stampRow(" in full and b"font-size:' + (first ? 56" not in full, "the new scanner file is served; the big number is gone from it")
nf = R.count(False); print("FAILS %d of %d" % (nf, len(R))); print("RESULT " + ("GREEN" if nf == 0 else "RED"))

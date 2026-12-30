#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1749.py -- S1749_SHAVEZ_NAME: the real scan app on a made-up root, each login coming in as it really does -- through the portal's
sign-in (a made-up portal; nothing of the box's data is opened, nothing leaves the machine).
  --live DIR  the app as it is on the box     --files DIR  the kit's file laid over a copy of it (absent = the control)
Proves: Shavez's switch gives Shavez, seen by this app as its shared 'manager', the new scanner; nobody else; Sanjeevni stays as today."""
import os, re, shutil, sqlite3, subprocess, sys, tempfile, json


def opt(k, d=None):
    return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d


LIVE, FILES, PROBE = opt("--live", "/root/assetapp"), opt("--files"), opt("--probe")
LIVE_SH = opt("--shared", os.path.join(os.path.dirname(os.path.abspath(LIVE)), "shared"))
KIT = ("asset_register.py",)
URLS = ("/intake", "/intake?lane=pharmacy", "/intake?lane=pharmacy&vendor=Walk%20Medicos&bill_no=W-17&amount=120&rescan_of=B-0001", "/intake?lane=owner_expense",
        "/intake?from=/scanapp/bills", "/intake?old=1", "/intake?lane=other_doc&bill_month=2020-01", "/intake?lane=clinic&new=1&open=1", "/intake?new=1", "/intake?lane=pharmacy&new=1", "/intake?lane=clinic&old=1")
MINE = ("scan.v3_me", "scan.v3", "scan.v3_auto", "scan.v3_old_link", "scan.v3_shavez", "scan.v3_sanj")
WHO = {"shavez": "shavez|manager|1", "alisha": "alisha|manager|1", "manoj": "manoj|doctor|1", "shivani": "shivani|staff|1", "nobody": "", "forged": "shavez|manager|9"}


def build(files):
    """the made-up root; returns (module, work dir)"""
    w = tempfile.mkdtemp(prefix="walk_s1749_"); app = os.path.join(w, "app")
    for d in ("app", "app/static", "uploads", "key", "shared", "portal"):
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
    open(os.path.join(w, "portal", "clinic_sso.py"), "w").write('COOKIE_NAME = "clinic_sso"\ndef verify_token(tok, secret, current_epoch=None):\n    u, r, e = tok.split("|")\n    return {"user": u, "role": r} if int(e) == int(current_epoch) else None\n')
    open(os.path.join(w, "portal", "portal_config.py"), "w").write('CLINIC_SSO_SECRET = "made-up"\n'); open(os.path.join(w, "portal", "clinic_users.json"), "w").write('{"epoch": 1}\n')
    no = lambda n: os.path.join(w, "none", n)                          # noqa: E731
    os.environ.update(ASSETS_DB=os.path.join(w, "assets.db"), ASSETS_UPLOADS=os.path.join(w, "uploads"), SHARED_LIB_DIR=os.path.join(w, "shared"),
                      SCANAPP_ANTHROPIC_KEY_FILE=os.path.join(w, "key", "k"), SCANAPP_ANTHROPIC_URL="https://made-up.invalid/v1", SARVAM_API_KEY="",
                      CLINIC_PORTAL_DIR=os.path.join(w, "portal"), FINANCE_LOCAL_URL="http://127.0.0.1:9", FINANCE_RENEWALS_STATE=no("s"), READER_WATCH_STATE=no("r"),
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


if PROBE:
    import time as _t
    _FIX = 1798617000.0; _LT, _GM = _t.localtime, _t.gmtime; _t.time = lambda: _FIX
    _t.localtime = lambda s=None: _LT(_FIX if s is None else s); _t.gmtime = lambda s=None: _GM(_FIX if s is None else s)
    A, w = build(FILES); out = {}
    for sname, kv in (("off", {}), ("shavez", {"scan__v3_shavez": "on"}), ("asnow", {"scan__v3_shavez": "on", "scan__v3_me": "on"}), ("all", {"scan__v3": "on"})):
        put(w, **kv)
        for who, tok in WHO.items():
            c = A.app.test_client()
            if tok: c.set_cookie("clinic_sso", tok)
            for u in URLS:
                r = c.get(u); out["%s|%s|%s" % (sname, who, u)] = [r.status_code, r.get_data(as_text=True)]
        c = A.app.test_client(); con = sqlite3.connect(os.path.join(w, "assets.db")); mid = con.execute("SELECT id FROM users WHERE username='manager'").fetchone()[0]
        ep = con.execute("SELECT value FROM settings WHERE key='auth_epoch'").fetchone()[0]; con.close()
        with c.session_transaction() as s: s["uid"] = mid; s["epoch"] = ep
        for u in URLS:
            r = c.get(u); out["%s|direct|%s" % (sname, u)] = [r.status_code, r.get_data(as_text=True)]
    con = sqlite3.connect(os.path.join(w, "assets.db")); out["rows"] = [200, ",".join(sorted(r[0] for r in con.execute("SELECT username FROM users WHERE role='manager'")))]; con.close()
    json.dump(out, open(PROBE, "w")); shutil.rmtree(w, ignore_errors=True); os._exit(0)

R = []


def ok(cond, name, extra=""):
    R.append(bool(cond)); print(("PASS " if cond else "FAIL ") + name + ((" -- " + str(extra)[:300]) if extra and not cond else ""))


def run(files):
    p = tempfile.mktemp(prefix="s1749_"); a = [sys.executable, "-W", "ignore", "-B", os.path.abspath(__file__), "--live", LIVE, "--shared", LIVE_SH, "--probe", p] + (["--files", files] if files else [])
    r = subprocess.run(a, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=600)
    try:
        d = json.load(open(p)); os.remove(p); return d
    except Exception:                                                  # noqa: BLE001
        print(r.stdout.decode(errors="replace")[-1500:]); return {}


old, new = run(None), run(FILES)
g = lambda d, k: d.get(k, [0, "none"])                                  # noqa: E731
SIDE = re.compile(r"<script id=s1740side>.*?</script>", re.S)
isnew = lambda k: "id=v3card" in g(new, k)[1] and "/scan/full.js" in g(new, k)[1]                       # noqa: E731
OTH = [u for u in URLS if ("lane=" in u and "pharmacy" not in u and "old=1" not in u) or u == "/intake?new=1"]; TOD = [u for u in URLS if u not in OTH and "old=1" not in u]
ok(len(old) > 300 and len(old) == len(new) and g(new, "rows")[1] == "manager" and g(new, "off|shavez|/intake")[0] == 200, "both apps ran, %d answers; the app knows one manager row only, 'manager', as on the box" % len(new), g(new, "rows"))
bad = [(s, u) for s in ("shavez", "asnow") for u in OTH if not isnew("%s|shavez|%s" % (s, u))]
ok(not bad, "Shavez's switch on: Shavez, through the portal, gets the new scanner on Clinic, NK, Other document and Personal", bad[:3])
bad = [u for u in TOD if g(new, "shavez|shavez|" + u)[0] != 200 or len(SIDE.findall(g(new, "shavez|shavez|" + u)[1])) != 1 or SIDE.sub("", g(new, "shavez|shavez|" + u)[1]) != g(old, "off|shavez|" + u)[1]]
ok(not bad, "his Sanjeevni page is today's page and today's scanner, byte for byte but for the one script", bad)
ok(all(isnew("shavez|direct|" + u) for u in OTH), "the scan app's own shared manager login (no portal sign-in) gets it too")
bad = [k for k in old if k.split("|")[0] in ("shavez", "asnow") and k.split("|")[1] in ("alisha", "manoj", "shivani", "nobody", "forged") and g(new, k) != old[k]]
ok(old and not bad, "another manager, reception, you, a stranger and a stale sign-in: byte for byte as the live file", bad[:3])
bad = [k for k in old if k.startswith(("off|", "all|")) and g(new, k) != old[k]]
ok(old and not bad, "the switch off, or everyone on: %d pages byte for byte as the live file" % len([k for k in old if k.startswith(("off|", "all|"))]), bad[:3])
print("FAILS %d of %d" % (R.count(False), len(R)))

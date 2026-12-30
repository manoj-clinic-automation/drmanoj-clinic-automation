#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1734_app.py -- S1734_SCANNER_FULL: the real scan app on a made-up root (nothing of the box's data is opened, nothing leaves the machine).
  --live DIR   the app as it is on the box          --files DIR  the kit's files laid over a copy of it (absent = the control)
Proves: every switch off -> the intake byte for byte as the live file serves it, for his login, Shavez, reception and nobody, on seven addresses;
the switches turn it on for the right login only; the new card, its words, the script; the old page behind 'Purana scanner'; the Switches card.
  --serve PORT  the same made-up app on 127.0.0.1 for the browser walk (cookie walk_u = manoj | shavez | shivani)."""
import os, re, shutil, sqlite3, subprocess, sys, tempfile, json


def opt(k, d=None):
    return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d


LIVE, FILES, PROBE, SERVE = opt("--live", "/root/assetapp"), opt("--files"), opt("--probe"), opt("--serve")
LIVE_SH = opt("--shared", os.path.join(os.path.dirname(os.path.abspath(LIVE)), "shared"))
KIT = ("asset_register.py", "switches.py", "scanner_full.js")
URLS = ("/intake", "/intake?lane=pharmacy", "/intake?lane=pharmacy&vendor=Walk%20Medicos&bill_no=W-17&amount=120&rescan_of=B-0001", "/intake?lane=owner_expense",
        "/intake?from=/scanapp/bills", "/intake?old=1", "/intake?lane=other_doc&bill_month=2020-01")
MINE = ("scan.v3_me", "scan.v3", "scan.v3_auto", "scan.v3_old_link")
U = {"manoj": {"id": 1, "username": "manoj", "display_name": "Dr Manoj", "role": "owner", "active": 1},
     "shavez": {"id": 2, "username": "shavez", "display_name": "Shavez", "role": "manager", "active": 1},
     "shivani": {"id": 3, "username": "shivani", "display_name": "Shivani", "role": "reception", "active": 1},
     "reception": {"id": 4, "username": "reception", "display_name": "Reception", "role": "reception", "active": 1}}


def build(files):
    """the made-up root; returns (module, work dir)"""
    w = tempfile.mkdtemp(prefix="walk_s1734_"); app = os.path.join(w, "app")
    for d in ("app", "app/static", "uploads", "key", "shared"):
        os.makedirs(os.path.join(w, d))
    for f in os.listdir(LIVE):
        p = os.path.join(LIVE, f)
        if os.path.isfile(p) and re.fullmatch(r"[A-Za-z0-9_]+\.(py|js|json)", f):
            shutil.copy2(p, os.path.join(app, f))
    if files is None and not opt("--keepnew") and os.path.exists(os.path.join(app, "scanner_full.js")):
        os.remove(os.path.join(app, "scanner_full.js"))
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
    A, w = build(FILES)
    WHO = {"u": None}; A.current_user = lambda: WHO["u"]; out = {}
    c = A.app.test_client()
    sets = {"off": {}} if FILES is None else {"off": {}, "me": {"scan__v3_me": "on"}, "all": {"scan__v3": "on"}, "all_plain": {"scan__v3": "on", "scan__v3_auto": "off", "scan__v3_old_link": "off"},
                                              "helpers": {"scan__v3_auto": "on", "scan__v3_old_link": "on"}}
    for sname, kv in sets.items():
        put(w, **kv)
        for who in ("manoj", "shavez", "shivani", "reception", ""):
            WHO["u"] = U.get(who)
            for u in URLS:
                r = c.get(u); out["%s|%s|%s" % (sname, who, u)] = [r.status_code, r.get_data(as_text=True)]
            r = c.get("/scan/full.js"); out["%s|%s|js" % (sname, who)] = [r.status_code, "%d %s" % (len(r.get_data()), r.headers.get("Cache-Control"))]
            r = c.get("/scan/widget.js"); out["%s|%s|old js" % (sname, who)] = [r.status_code, str(len(r.get_data()))]
    if FILES:
        FJ = os.path.join(w, "app", "scanner_full.js")
        if not os.path.exists(FJ): open(FJ, "w").close()                  # the control has none
        os.rename(FJ, os.path.join(w, "app", "x.keep")); put(w, scan__v3="on"); WHO["u"] = U["manoj"]
        r = c.get("/intake"); out["nofile|manoj|/intake"] = [r.status_code, r.get_data(as_text=True)]
        os.rename(os.path.join(w, "app", "x.keep"), os.path.join(w, "app", "scanner_full.js"))
        put(w); WHO["u"] = U["manoj"]
        SW = sys.modules.get("switches")
        with A.app.test_request_context("/"):
            A.g.user = U["manoj"]; out["card"] = [200, str(SW.card(back="/"))]
        out["taps"] = [200, json.dumps([c.post("/desk/switch", data={"key": k, "on": o, "back": "/"}).status_code for k, o in (("scan.v3_me", "1"), ("scan.v3_auto", "0"))])]
        con = sqlite3.connect(os.path.join(w, "assets.db")); out["after"] = [200, json.dumps(dict(con.execute("SELECT key,value FROM settings WHERE key LIKE 'scan.v3%'").fetchall()))]; con.close()
        WHO["u"] = U["shavez"]; out["tap_staff"] = [c.post("/desk/switch", data={"key": "scan.v3", "on": "1"}).status_code, ""]
        put(w, scan__v3="on"); WHO["u"] = U["shivani"]
        import io
        for ln, x in (("pharmacy", {}), ("clinic", {"challan": "1"}), ("pharmacy", {"summary": "1"}), ("owner_expense", {})):     # the upload door, untouched
            r = c.post("/intake/scan_submit", data=dict(x, lane=ln, client_token="ab%02d" % len(x) + ln[:1].encode().hex(), bill_scan=(io.BytesIO(b"%PDF-1.4 walk " + ln.encode() + str(x).encode()), "w.pdf")), content_type="multipart/form-data")
            j = json.loads(r.get_data(as_text=True)) if r.status_code == 200 else {}
            out["up|%s|%s" % (ln, ",".join(x))] = [r.status_code, "%s %s" % (j.get("lane"), j.get("challan"))]
    json.dump(out, open(PROBE, "w")); shutil.rmtree(w, ignore_errors=True); os._exit(0)

R = []


def ok(cond, name, extra=""):
    R.append(bool(cond)); print(("PASS " if cond else "FAIL ") + name + ((" -- " + str(extra)[:200]) if extra and not cond else ""))


def run(files):
    p = tempfile.mktemp(prefix="s1734_"); a = [sys.executable, "-W", "ignore", "-B", os.path.abspath(__file__), "--live", LIVE, "--shared", LIVE_SH, "--probe", p] + (["--files", files] if files else [])
    r = subprocess.run(a, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=600)
    try:
        d = json.load(open(p)); os.remove(p); return d
    except Exception:                                                  # noqa: BLE001
        print(r.stdout.decode(errors="replace")[-1500:]); return {}


old, new = run(None), run(FILES)
ok(len(old) >= 40 and len(new) > 100, "both apps ran on the made-up root (%d and %d answers)" % (len(old), len(new)))
V = re.compile(r"(\?v=)\d+")
g = lambda d, k: d.get(k, [0, ""])                                      # noqa: E731
same = [k for k in old if k.startswith("off|") and "js" not in k.split("|")[2]]
bad = [k for k in same if g(new, k) != old[k]]
ok(same and not bad, "every switch off: %d intake pages byte for byte as the live file serves them (4 logins and nobody)" % len(same), bad[:2])
if "--control" not in sys.argv:
    bad = [k for k in same if g(new, "helpers|" + k[4:]) != old[k]]
    ok(not bad, "only the two helper switches on: still today's page", bad[:2])
    isnew = lambda k: "id=v3card" in g(new, k)[1] and "/scan/full.js?v=" in g(new, k)[1] and "/scan/widget.js" not in g(new, k)[1]   # noqa: E731
    U4 = [u for u in URLS if u != "/intake?old=1"]
    ok(all(isnew("me|manoj|" + u) for u in U4), "scan.v3_me: his login gets the new screen")
    ok(all(g(new, "me|%s|%s" % (w, u)) == g(old, "off|%s|%s" % (w, u)) for w in ("shavez", "shivani", "reception", "") for u in URLS), "scan.v3_me: everyone else byte for byte as today")
    ok(all(isnew("all|%s|%s" % (w, u)) for w in ("manoj", "shavez", "shivani", "reception") for u in U4), "scan.v3: all four logins get the new screen")
    ok(all(g(new, "all|%s|/intake?old=1" % w) == g(old, "off|%s|/intake?old=1" % w) for w in ("manoj", "shavez", "shivani")), "Purana scanner (?old=1): today's page, byte for byte")
    ok(all(isnew("all_plain|%s|/intake?old=1" % w) for w in ("manoj", "shivani")) and '"oldUrl": ""' in g(new, "all_plain|manoj|/intake")[1] and '"auto": false' in g(new, "all_plain|manoj|/intake")[1], "the two helper switches off: no old page, no self-capture")
    p = g(new, "all|shivani|/intake")[1]; o = g(new, "all|manoj|/intake")[1]; s = g(new, "all|shavez|/intake")[1]
    ok(p.find("id=lane_line") < p.find("Yeh kaagaz kiska hai?") < p.find("data-lane=\"clinic\""), "the card's order: the month line, the question, the lanes")
    ok(">Sanjeevni</span>" in p and ">Pharmacy</span>" not in p and 'data-lane="pharmacy"' in p, "the button reads Sanjeevni; the lane's key is still pharmacy")
    ok(all(x not in p + o + s for x in ("id=challan_btn", "id=summary_btn", "Open camera")) and "dabao, camera khulega" in p, "no challan, summary or Open camera button on the card")
    ok("data-lane=owner_expense" not in p and "data-lane=owner_expense" in o and "data-lane=owner_expense" in s and "sirf Dr MK aur aap" in s, "Personal expense: his and Shavez's, never reception's")
    ok("bill_month" in p and "function _challanSet" in p and "function _summarySet" in p and '"expectAspect": 0.7048' in g(new, "all|shivani|/intake?lane=pharmacy")[1], "the page's own functions and the lane's shape hint are there")
    ok("Walk Medicos" in g(new, "all|manoj|" + URLS[2])[1] and "B-0001" in g(new, "all|manoj|" + URLS[2])[1] and "vendor=Walk" in g(new, "all|manoj|" + URLS[2])[1].split('"oldUrl"')[-1][:200], "a prefilled link keeps its vendor, bill number and rescan, also through the old link")
    ok(all(g(new, "off|%s|js" % w)[0] == 200 for w in ("manoj", "shivani", "")) and g(new, "off|shivani|old js") == g(old, "off|shivani|old js"), "the new file is served as the old one is", g(new, "off||js"))
    ok(g(new, "nofile|manoj|/intake")[1] == g(old, "off|manoj|/intake")[1], "the file missing from the disk: today's page, whatever the switch says")
    cd = g(new, "card")[1]
    ok(all('value="%s"' % k in cd for k in MINE) and "Found, not yet described" not in cd, "his Switches card lists the four, with words")
    ok(json.loads(g(new, "after")[1] or "{}") == {"scan.v3_me": "on", "scan.v3_auto": "off"} and g(new, "tap_staff")[0] in (302, 401, 403), "his tap switches; a staff login's does not", g(new, "after"))
    ok([g(new, k) for k in ("up|pharmacy|", "up|clinic|challan", "up|pharmacy|summary", "up|owner_expense|")] == [[200, "pharmacy False"], [200, "clinic True"], [200, "pharmacy False"], [200, "clinic False"]], "the upload door as before (reception's Personal expense still goes to clinic)", [v for k, v in new.items() if k.startswith("up|")])
nf = R.count(False); print("FAILS %d of %d" % (nf, len(R))); print("RESULT " + ("GREEN" if nf == 0 else "RED"))

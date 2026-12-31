#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1779.py -- S1779_MACHINES_ONLY: the real scan app on a made-up root (nothing of the box's data is opened, nothing leaves the machine).
  --live DIR  the app as it is on the box     --files DIR  the kit's file laid over a copy of it (absent = the control)
Proves: the Machines page lists the machines; papers, licences and consumables stand behind one line at its foot; a search or a filter still
finds them; their own pages, the renewals, the menu and every other page as before; nothing is written."""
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
    w = tempfile.mkdtemp(prefix="walk_s1779_"); app = os.path.join(w, "app")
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


L = "/assets"
SAME = ("/assets?q=licence", "/assets?f_cat=Document%20/%20Licence", "/assets?f_kind=Consumable", "/assets?f_status=Active", "/assets?q=zznone", "/assets/901", "/assets/903", "/assets/905", "/renewals", "/intake", "/bills", "/", "/rm", "/licences")
if PROBE:
    A, w = build(FILES)
    A._now_ist = lambda: "2027-01-01 06:00:00"
    db = os.path.join(w, "assets.db"); con = sqlite3.connect(db)
    loc = con.execute("SELECT id, visibility FROM locations ORDER BY visibility='general' DESC, id").fetchall(); g0 = [x[0] for x in loc if x[1] == "general"][0]
    for i, nm, cat, kind, hid in ((901, "Walk licence", "Document / Licence", "Asset", 0), (902, "Walk hidden licence", "Document / Licence", "Asset", 1), (903, "Walk reagent bill", "Lab Equipment", "Consumable", 0),
                             (904, "Walk centrifuge", "Lab Equipment", "Asset", 0), (905, "Walk plain", None, None, 0), (906, "Walk retired AC", "Appliance", "Asset", 0)):
        cols = {"id": i, "name": nm, "category": cat or "Other", "kind": kind or "Asset", "hidden": hid, "location_id": g0, "status": "Retired" if i == 906 else "Active", "created_at": "2026-12-01 10:00:0%d" % (i - 900)}
        con.execute("INSERT INTO assets(%s) VALUES(%s)" % (", ".join(cols), ", ".join("?" * len(cols))), list(cols.values()))
    con.commit(); before = "\n".join(con.iterdump()); con.close()
    out = {}
    def get(who, u):
        c = A.app.test_client()
        if WHO[who]: c.set_cookie("clinic_sso", WHO[who])
        r = c.get(u); return [r.status_code, r.get_data(as_text=True)]
    for who in ("manoj", "shavez", "nobody"):
        for u in (L, L + "?papers=1", L + "?papers=1&q=Walk") + SAME: out["%s|%s" % (who, u)] = get(who, u)
    con = sqlite3.connect(db); out["n"] = con.execute("SELECT COUNT(*) FROM assets").fetchone()[0]; con.close()
    con = sqlite3.connect(db); con.execute("DELETE FROM assets WHERE id IN (901,902,903)"); con.commit(); con.close(); out["none"] = get("manoj", L)
    con = sqlite3.connect(db); con.execute("UPDATE assets SET kind='Consumable' WHERE id=904"); con.commit(); con.close(); out["one"] = get("manoj", L)
    json.dump(out, open(PROBE, "w")); shutil.rmtree(w, ignore_errors=True); os._exit(0)

R = []


def ok(cond, name, extra=""):
    R.append(bool(cond)); print(("PASS " if cond else "FAIL ") + name + ((" -- " + str(extra)[:300]) if extra and not cond else ""))


def run(files):
    p = tempfile.mktemp(prefix="s1779_"); a = [sys.executable, "-W", "ignore", "-B", os.path.abspath(__file__), "--live", LIVE, "--shared", LIVE_SH, "--probe", p] + (["--files", files] if files else [])
    r = subprocess.run(a, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=600)
    try:
        d = json.load(open(p)); os.remove(p); return d
    except Exception:                                                  # noqa: BLE001
        print(r.stdout.decode(errors="replace")[-1500:]); return {}


old, new = run(None), run(FILES)
t = lambda k: (new.get(k) or [0, ""])                                  # noqa: E731
has = lambda k, *n: [x in t(k)[1] for x in n]                          # noqa: E731
A5 = ("Walk centrifuge<", "Walk plain<", "Walk retired AC<", "Walk licence<", "Walk hidden licence<", "Walk reagent bill<")
ok(t("manoj|/assets")[0] == 200 and has("manoj|/assets", *A5) == [True, True, True, False, False, False], "his Machines page: the machines, no paper and no licence", has("manoj|/assets", *A5))
ok("3 entries are papers or licences" in t("manoj|/assets")[1] and "papers=1" in t("manoj|/assets")[1], "one line at its foot says how many, with the way to them")
ok(has("manoj|/assets?papers=1", *A5) == [False, False, False, True, True, True] and "Back to the machines" in t("manoj|/assets?papers=1")[1], "behind it, exactly those", has("manoj|/assets?papers=1", *A5))
ok(has("shavez|/assets", *A5)[:3] == [True, True, True] and "2 entries are papers" in t("shavez|/assets")[1] and has("shavez|/assets?papers=1", *A5) == [False, False, False, True, False, True], "Shavez's page the same, a hidden one neither shown nor counted", (has("shavez|/assets", *A5), has("shavez|/assets?papers=1", *A5)))
ok(has("manoj|/assets?papers=1&q=Walk", *A5) == [True] * 6, "a search finds everything")
P = ["%s|%s" % (a, u) for a in ("manoj", "shavez", "nobody") for u in SAME] + ["nobody|/assets"]; bad = [k for k in P if new.get(k) != old.get(k)]
ok(len(P) == 43 and not bad and old.get("manoj|/assets/901", [0])[0] == 200 and old.get("manoj|/licences", [0])[0] == 200, "%d other pages (3 logins), their own pages, searches and filters among them, byte for byte" % len(P), (bad[:5], old.get("manoj|/licences", [0])[0]))
ok(new.get("n") == old.get("n") and "id=s1779" not in t("none")[1] and t("none")[0] == 200 and "1 entry is a paper or licence" in t("one")[1], "nothing is written; no line when there is none; one reads as one")
print("FAILS %d of %d" % (R.count(False), len(R)))

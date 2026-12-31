#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1771.py -- S1771_OT_ALMIRAH_COUNT: the real scan app on a made-up root (nothing of the box's data is opened, nothing leaves the machine).
  --live DIR  the app as it is on the box     --files DIR  the kit's file laid over a copy of it (absent = the control)
Proves: the count page offers both almirahs and a line saves on the OT almirah's shelf and side, for Shavez too; it then stands there on the
staff's shelf page and his own; the iron almirah, the counts, the sutures, the injection box as before; every other OT page byte for byte.
  --serve PORT  the same made-up app on 127.0.0.1 for the browser walk."""
import os, re, shutil, sqlite3, subprocess, sys, tempfile, json


def opt(k, d=None):
    return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d


LIVE, FILES, PROBE = opt("--live", "/root/assetapp"), opt("--files"), opt("--probe")
LIVE_SH = opt("--shared", os.path.join(os.path.dirname(os.path.abspath(LIVE)), "shared"))
KIT = ("ot_count.py",)
URLS = ("/intake", "/intake?lane=pharmacy", "/intake?lane=pharmacy&vendor=Walk%20Medicos&bill_no=W-17&amount=120&rescan_of=B-0001", "/intake?lane=owner_expense",
        "/intake?from=/scanapp/bills", "/intake?old=1", "/intake?lane=other_doc&bill_month=2020-01", "/intake?lane=clinic&new=1&open=1", "/intake?new=1", "/intake?lane=pharmacy&new=1", "/intake?lane=clinic&old=1")
MINE = ("scan.v3_me", "scan.v3", "scan.v3_auto", "scan.v3_old_link", "scan.v3_shavez", "scan.v3_sanj")
WHO = {"shavez": "shavez|manager|1", "alisha": "alisha|manager|1", "manoj": "manoj|doctor|1", "shivani": "shivani|staff|1", "nobody": "", "forged": "shavez|manager|9"}


def build(files):
    """the made-up root; returns (module, work dir)"""
    w = tempfile.mkdtemp(prefix="walk_s1771_"); app = os.path.join(w, "app")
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


OTU = ("/ot/store", "/ot/store/find", "/ot/store/find?place=rack", "/ot/store/in", "/ot/store/use", "/ot/store/kits", "/ot/store/admin", "/ot/drums", "/ot/store/dth")


def rows(html):
    m = re.search(r'<script id=ocdata type="application/json">(.*?)</script>', html, re.S)
    return json.loads(m.group(1)) if m else {"secs": []}


if opt("--serve") or PROBE:
    A, w = build(FILES)
    con = sqlite3.connect(os.path.join(w, "assets.db"))
    for k in ("ots.on", "ots.count1", "otd.on"): con.execute("INSERT OR REPLACE INTO settings(key,value) VALUES(?,'on')", (k,))
    con.commit(); con.close()
if opt("--serve"):
    print("ROOT " + w, flush=True); A.app.run("127.0.0.1", int(opt("--serve")), threaded=True); sys.exit(0)
if PROBE:
    A._now_ist = lambda: "2026-12-31 16:00:00"; sys.modules["ot_store"].TODAY = __import__("datetime").date(2026, 12, 31)
    out = {}
    def cl(who):
        c = A.app.test_client()
        if WHO[who]: c.set_cookie("clinic_sso", WHO[who])
        return c
    for who in ("manoj", "shavez", "shivani"):
        for u in OTU:
            r = cl(who).get(u); out["pg|%s|%s" % (who, u)] = [r.status_code, r.get_data(as_text=True)]
    c = cl("shavez"); r = c.get("/ot/store/count"); out["count"] = [r.status_code, r.get_data(as_text=True)]
    S = {s["key"]: s["rows"] for s in rows(out["count"][1])["secs"]}
    pick = {"inj": S["inj"][0]["id"], "ot": S["ot"][0]["id"], "iron": S["ot"][1]["id"], "sut": S["sut"][0]["id"], "box": S["box"][0]["id"]}
    out["pick"] = pick; out["names"] = {k: next(x["n"] for s in S.values() for x in s if x["id"] == v) for k, v in pick.items()}
    P = lambda b, cc=c: (lambda r: [r.status_code, r.get_json(silent=True)])(cc.post("/ot/store/count/one", json=b))    # noqa: E731
    out["rack"] = P({"id": pick["inj"], "q": 7, "exp": "03/27", "shelf": "rack:L-T"}); out["rack2"] = P({"id": pick["ot"], "shelf": "rack:R-L"})
    out["iron"] = P({"id": pick["iron"], "q": 4, "shelf": "main:M-M"}); out["sut"] = P({"id": pick["sut"], "q": 3}); out["box"] = P({"id": pick["box"], "q": 2})
    out["badcell"] = P({"id": pick["ot"], "shelf": "rack:Z-T"}); out["staff"] = P({"id": pick["ot"], "shelf": "rack:L-T"}, cl("shivani"))[0]
    r = c.get("/ot/store/find?place=rack"); out["find"] = r.get_data(as_text=True); r = cl("manoj").get("/ot/store/admin"); out["adm"] = r.get_data(as_text=True)
    con = sqlite3.connect(os.path.join(w, "assets.db")); out["db"] = {k: con.execute("SELECT place, cell, qty FROM ots_item WHERE id=?", (v,)).fetchone() for k, v in pick.items()}; con.close()
    json.dump(out, open(PROBE, "w")); shutil.rmtree(w, ignore_errors=True); os._exit(0)

R = []


def ok(cond, name, extra=""):
    R.append(bool(cond)); print(("PASS " if cond else "FAIL ") + name + ((" -- " + str(extra)[:300]) if extra and not cond else ""))


def run(files):
    p = tempfile.mktemp(prefix="s1771_"); a = [sys.executable, "-W", "ignore", "-B", os.path.abspath(__file__), "--live", LIVE, "--shared", LIVE_SH, "--probe", p] + (["--files", files] if files else [])
    r = subprocess.run(a, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=600)
    try:
        d = json.load(open(p)); os.remove(p); return d
    except Exception:                                                  # noqa: BLE001
        print(r.stdout.decode(errors="replace")[-1500:]); return {}


old, new = run(None), run(FILES)
n = lambda k: new.get(k) or [0, {}]                                     # noqa: E731
ok(n("count")[0] == 200 and "data-al=rack" in n("count")[1] and "data-al=main" in n("count")[1], "Shavez's count page opens and offers both almirahs")
d = new.get("db") or {}
ok(n("rack")[0] == 200 and d.get("inj") == ["rack", "L-T", 7] and "OT वाली अलमारी" in (n("rack")[1] or {}).get("w", ""), "a line counted at the OT almirah is saved on its shelf and side", (n("rack"), d))
ok(n("rack2")[0] == 200 and (d.get("ot") or [0, 0])[:2] == ["rack", "R-L"], "a shelf alone is saved too", n("rack2"))
ok(d.get("iron") == ["main", "M-M", 4] and (d.get("sut") or [0])[0] == "sbox" and (d.get("box") or [0])[0] == "box", "the iron almirah, the suture box and the injection box as before", d)
ok(n("badcell")[0] == 400 and new.get("staff") == 403, "a shelf that is not there is refused; a login not on the list too", (n("badcell"), new.get("staff")))
nm = (new.get("names") or {}).get("inj", "?")
ok(nm in (new.get("find") or "") and "OT almirah" in (new.get("adm") or ""), "the line stands under the OT almirah on the staff's shelf page and his own")
P = [k for k in old if k.startswith("pg|")]; bad = [k for k in P if new.get(k) != old[k]]
ok(len(P) == 27 and not bad and old["pg|shavez|/ot/store"][0] == 200 and old["pg|shivani|/ot/store"][0] == 403, "%d other OT pages (3 logins) byte for byte" % len(P), bad[:4])
print("FAILS %d of %d" % (R.count(False), len(R)))

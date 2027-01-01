#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1793.py -- S1793_SCAN_WHOLE_PHOTO: the real scan app on a made-up root (nothing of the box's data is opened, nothing leaves the machine).
  --live DIR  the app as it is on the box     --files DIR  the kit's files laid over a copy of it (absent = the control)
Proves: a second scan's answer names the first bill; a private paper or another lane's is not named; the widget served is the kit's; every other
page as before. The outline itself is proved by walk_outline.js (node, not on the box)."""
import os, re, shutil, sqlite3, subprocess, sys, tempfile, json


def opt(k, d=None):
    return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d


LIVE, FILES, PROBE = opt("--live", "/root/assetapp"), opt("--files"), opt("--probe")
LIVE_SH = opt("--shared", os.path.join(os.path.dirname(os.path.abspath(LIVE)), "shared"))
KIT = ("asset_register.py", "scanner_widget.js")
URLS = ("/intake", "/intake?lane=pharmacy", "/intake?lane=pharmacy&vendor=Walk%20Medicos&bill_no=W-17&amount=120&rescan_of=B-0001", "/intake?lane=owner_expense",
        "/intake?from=/scanapp/bills", "/intake?old=1", "/intake?lane=other_doc&bill_month=2020-01", "/intake?lane=clinic&new=1&open=1", "/intake?new=1", "/intake?lane=pharmacy&new=1", "/intake?lane=clinic&old=1")
MINE = ("scan.v3_me", "scan.v3", "scan.v3_auto", "scan.v3_old_link", "scan.v3_shavez", "scan.v3_sanj")
WHO = {"shavez": "shavez|manager|1", "alisha": "alisha|manager|1", "manoj": "manoj|doctor|1", "shivani": "shivani|staff|1", "nobody": "", "forged": "shavez|manager|9"}


def build(files):
    """the made-up root; returns (module, work dir)"""
    w = tempfile.mkdtemp(prefix="walk_s1793_"); app = os.path.join(w, "app")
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


SAME = ("/intake", "/bills", "/assets", "/renewals", "/bills/501", "/intake/slip/501?json=1", "/scan/full.js")
if PROBE:
    A, w = build(FILES)
    A._now_ist = lambda: "2027-01-01 19:32"
    db = os.path.join(w, "assets.db"); con = sqlite3.connect(db); cols = [r[1] for r in con.execute("PRAGMA table_info(bills)")]
    def bill(i, stamp, **k):
        b = dict(id=i, stamp_no=stamp, kind="Pharmacy", lane="pharmacy", status="captured", submitted_by="Shavez", submitted_at="2027-01-01 18:37", created_at="2027-01-01 13:07:00", ocr_status="done"); b.update(k)
        b = {x: y for x, y in b.items() if x in cols}; con.execute("INSERT INTO bills(%s) VALUES(%s)" % (", ".join(b), ", ".join("?" * len(b))), list(b.values()))
    bill(501, "B-0501", vendor="WALK PHARMA", bill_no="A000123", total_amount=10641); bill(502, "B-0502", status="rejected", dup_of=501)
    bill(503, "B-0503", vendor="SECRET SHOP", bill_no="9", total_amount=5, subgroup="personal"); bill(504, "B-0504", status="rejected", dup_of=503)
    bill(505, "B-0505", vendor="OTHER LANE", bill_no="8", total_amount=6, lane="clinic", kind="Consumable"); bill(506, "B-0506", status="rejected", dup_of=505)
    con.commit(); con.close(); out = {}
    def get(who, u):
        c = A.app.test_client()
        if WHO[who]: c.set_cookie("clinic_sso", WHO[who])
        r = c.get(u); return [r.status_code, r.get_data(as_text=True)]
    for who in ("manoj", "shavez", "nobody"):
        for u in SAME + ("/intake/slip/502", "/intake/slip/502?json=1", "/intake/slip/504?json=1", "/intake/slip/506?json=1", "/scan/widget.js"): out["%s|%s" % (who, u)] = get(who, u)
    with A.app.test_request_context():
        A.g.user = {"role": "manager", "display_name": "Shavez", "username": "shavez"}
        out["reply"] = A._scan_reply_s441(A.get_db(), 502, False).get_json()
    json.dump(out, open(PROBE, "w")); shutil.rmtree(w, ignore_errors=True); os._exit(0)


R = []


def ok(cond, name, extra=""):
    R.append(bool(cond)); print(("PASS " if cond else "FAIL ") + name + ((" -- " + str(extra)[:300]) if extra and not cond else ""))


def run(files):
    p = tempfile.mktemp(prefix="s1793_"); a = [sys.executable, "-W", "ignore", "-B", os.path.abspath(__file__), "--live", LIVE, "--shared", LIVE_SH, "--probe", p] + (["--files", files] if files else [])
    r = subprocess.run(a, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=600)
    try:
        d = json.load(open(p)); os.remove(p); return d
    except Exception:                                                  # noqa: BLE001
        print(r.stdout.decode(errors="replace")[-1500:]); return {}


old, new = run(None), run(FILES)
t = lambda k: (new.get(k) or [0, ""])                                  # noqa: E731
has = lambda k, *n: [x in t(k)[1] for x in n]                          # noqa: E731
J = lambda who, i: (json.loads(t("%s|/intake/slip/%d?json=1" % (who, i))[1] or "{}") if t("%s|/intake/slip/%d?json=1" % (who, i))[0] == 200 else {})     # noqa: E731
LINE = "WALK PHARMA \u00b7 A000123 \u00b7 \u20b910,641 \u00b7 01-Jan 18:37"
ok(J("shavez", 502).get("first_line") == LINE and J("shavez", 502).get("first_stamp") == "B-0501", "the answer names the first bill", J("shavez", 502))
ok((new.get("reply") or {}).get("first_line") == LINE, "so does the answer at the upload", new.get("reply"))
ok(LINE in t("shavez|/intake/slip/502")[1] and "Doosra bill daalna tha?" in t("shavez|/intake/slip/502")[1], "and the slip page, with what to do for another bill")
ok(J("shavez", 504).get("first_line") == "" and J("shavez", 506).get("first_line") == "", "a private paper and another lane's are not named", [J("shavez", 504), J("shavez", 506)])
w_ = open(os.path.join(FILES or LIVE, "scanner_widget.js"), encoding="utf-8").read()
ok(t("shavez|/scan/widget.js") == [200, w_] and "boxOnPaper" in w_ and "partOfBill" in w_ and "it.dupLine" in w_, "the scanner served is the kit's, with the whole-photo rules")
cut = lambda k, d: re.sub(r'"first_line": ?"",? ?|[?&]v=\d+', "", d.get(k, [0, ""])[1])                       # noqa: E731
P = ["%s|%s" % (a, u) for a in ("manoj", "shavez", "nobody") for u in SAME]; bad = [k for k in P if re.sub(r"\s", "", cut(k, new)) != re.sub(r"\s", "", cut(k, old)) or new.get(k, [0])[0] != old.get(k, [1])[0]]
ok(not bad and old.get("shavez|/intake", [0])[0] == 200, "%d other pages (3 logins) as before" % len(P), bad)
print("FAILS %d of %d" % (R.count(False), len(R)))

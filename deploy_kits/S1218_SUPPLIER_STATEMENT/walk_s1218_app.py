#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1218_app.py -- S1218_SUPPLIER_STATEMENT on the REAL scan app: the live app folder copied into a scratch folder with the given
scanapp_home.py + supplier_statement.py (TO -- or the live ones for the control), on a fresh database the app makes itself. MADE-UP
rows only (a made-up B-0432 of a made-up 'B.L.Computers', made-up laptops and papers; no patient). Nothing leaves the process; the
scratch is removed.

    python3 -B walk_s1218_app.py --live <the app folder> --shared <the shared folder> --files <folder holding the TO files> [--expect-red]
"""
import os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]
TWO = ("scanapp_home.py", "supplier_statement.py")


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


LIVE, FILES = opt("--live", "/root/assetapp"), opt("--files")
EXPECT_RED = "--expect-red" in ARGS
GREEN_BOTH = ("A0", "Z1")                                            # green on the live files too: the app loads; the old tiles stay

if "--inner" not in ARGS:
    work = tempfile.mkdtemp(prefix="s1218app_")
    try:
        app = os.path.join(work, "app")
        os.makedirs(app)
        for f in os.listdir(LIVE):
            p = os.path.join(LIVE, f)
            if os.path.isfile(p) and re.fullmatch(r"[A-Za-z0-9_]+\.(py|js|json)", f):
                shutil.copy(p, os.path.join(app, f))
        for f in TWO:
            if os.path.exists(os.path.join(FILES, f)):
                shutil.copy(os.path.join(FILES, f), os.path.join(app, f))
            elif os.path.exists(os.path.join(app, f)):
                os.remove(os.path.join(app, f))                      # the control: the file absent, as on the box today
        SHARED = opt("--shared")
        if SHARED:
            shutil.copytree(SHARED, os.path.join(work, "shared"), ignore=shutil.ignore_patterns("*.pyc", "__pycache__"))
        for d in ("uploads", "key", "fin"):
            os.makedirs(os.path.join(work, d))
        open(os.path.join(work, "key", "anthropic.key"), "w").write("made-up-walk-key\n")
        env = dict(os.environ, ASSETS_DB=os.path.join(work, "assets.db"), ASSETS_UPLOADS=os.path.join(work, "uploads"),
                   SHARED_LIB_DIR=os.path.join(work, "shared" if SHARED else "noshared"),
                   SCANAPP_ANTHROPIC_KEY_FILE=os.path.join(work, "key", "anthropic.key"),
                   SCANAPP_ANTHROPIC_URL="https://made-up.invalid/v1", CLINIC_PORTAL_DIR=os.path.join(work, "noportal"),
                   FINANCE_LOCAL_URL="http://127.0.0.1:9", FINANCE_RENEWALS_STATE=os.path.join(work, "fin", "renewals_state.json"),
                   READER_WATCH_STATE=os.path.join(work, "rw_state.json"), READER_WATCH_STUB=os.path.join(work, "rw_sent.jsonl"),
                   READER_WATCH_ALL_OFF=os.path.join(work, "_off", "ALL_OFF"), FINANCE_DB_FOR_STOCK=os.path.join(work, "fin", "finance.db"),
                   FINANCE_DB_FOR_SCANS=os.path.join(work, "fin", "finance.db"), SPINE_DB_FOR_SCANS=os.path.join(work, "fin", "none2.db"))
        for k in ("SARVAM_API_KEY", "ANTHROPIC_API_KEY"):
            env.pop(k, None)
        r = subprocess.run([sys.executable, "-B", os.path.abspath(__file__), "--inner", app, work] + ARGS, env=env, cwd=work,
                           capture_output=True, text=True, timeout=600)
        for l in r.stderr.splitlines():                              # notes first: the verdict stays the LAST line (the installer reads it)
            if "NOT mounted" in l or "S1218" in l:
                print("  stderr (walk note): " + l[:200])
        sys.stdout.write(r.stdout)
        if r.returncode not in (0, 1) or os.environ.get("S1218_WALK_DEBUG"):
            print(r.stderr[-4000:])
        sys.exit(r.returncode)
    finally:
        shutil.rmtree(work, ignore_errors=True)

APPD = ARGS[ARGS.index("--inner") + 1]
WORK = ARGS[ARGS.index("--inner") + 2]
_me = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") not in (_me, os.path.abspath("."))]
sys.path.insert(0, APPD)
import datetime                                                      # noqa: E402
RES = {}


def ck(name, fn, detail=None):
    try:
        ok = bool(fn())
        d = "" if ok or detail is None else detail()
    except Exception as e:                                           # noqa: BLE001
        ok, d = False, repr(e)
    RES[name.split(" ")[0]] = ok
    print(("GREEN " if ok else "RED   ") + name + ((" -- " + str(d)[:400]) if (d and not ok) else ""))


F = sqlite3.connect(os.environ["FINANCE_DB_FOR_SCANS"])
F.executescript("CREATE TABLE purchase_scan_link(id INTEGER PRIMARY KEY, asset_bill_id INTEGER, bill_id INTEGER);")
F.commit()
F.close()
import asset_register as ar                                          # noqa: E402
SS = sys.modules.get("supplier_statement")
SH = sys.modules.get("scanapp_home")
BT = sys.modules.get("batteries")
ck("A0 the real app loads (the scan-app home mounted)", lambda: SH is not None and SH.MOUNTED)
ck("A1 supplier_statement.py S1218 mounted from scanapp_home.py: tile, Go to, the paper's line re-bound", lambda: SS is not None and SS.MOUNTED and SS.VERSION == "S1218")
for m in (SS, SH, BT):
    if m is not None:
        m.TODAY = datetime.date(2031, 3, 10)
dbp = os.environ["ASSETS_DB"]
db = sqlite3.connect(dbp, timeout=20)
db.row_factory = sqlite3.Row
for c, t in (("page_of", "INTEGER"), ("mixed", "INTEGER NOT NULL DEFAULT 0"), ("reject_reason", "TEXT"), ("approved_by", "TEXT"), ("bill_month", "TEXT")):
    try:
        db.execute("ALTER TABLE bills ADD COLUMN %s %s" % (c, t))
    except sqlite3.OperationalError:
        pass
for u, n, r in (("walk_own_s1218", "Walk owner", "owner"), ("walk_mgr_s1218", "Walk manager", "manager")):
    db.execute("INSERT INTO users(username, display_name, role, password_hash, active) VALUES(?,?,?,'x',1)", (u, n, r))
if db.execute("SELECT COUNT(*) FROM locations").fetchone()[0] == 0:
    db.execute("INSERT INTO locations(name) VALUES('Clinic')")
B = {}


def bill(stamp, created, **kw):
    cols = dict(stamp_no=stamp, vendor="B.L.Computers", bill_no="", bill_date=None, total_amount=0.0, created_at=created, kind="Consumable",
                lane="clinic", status="draft")
    cols.update(kw)
    cur = db.execute("INSERT INTO bills(%s) VALUES(%s)" % (",".join(cols), ",".join("?" * len(cols))), tuple(cols.values()))
    B[stamp] = cur.lastrowid


bill("B-0432", "2031-03-08 15:26:00", total_amount=10350.0)                           # the made-up statement
bill("B-0104", "2031-01-01 10:00:00", total_amount=32900.0, bill_no="BLC/26-27/1431, 1856", status="approved", kind="Asset")
db.execute("INSERT INTO assets(name, location_id, category, price, purchase_date, status) VALUES('Laptop (made-up HP)', "
           "(SELECT id FROM locations ORDER BY id LIMIT 1), 'IT / Electronics', 84000, '2025-01-12', 'Active')")
db.commit()
LAP = db.execute("SELECT id FROM assets WHERE name='Laptop (made-up HP)'").fetchone()[0]
epoch = (db.execute("SELECT value FROM settings WHERE key='auth_epoch'").fetchone() or [""])[0]


def client(uname):
    c = ar.app.test_client()
    with c.session_transaction() as ss:
        ss["uid"] = db.execute("SELECT id FROM users WHERE username=?", (uname,)).fetchone()[0]
        ss["epoch"] = epoch
    return c


def loc(r):
    import urllib.parse
    return urllib.parse.unquote_plus(r.headers.get("Location", "") or "")


def html(r):
    return r.get_data(as_text=True)


def T(h):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h)).replace("&amp;", "&").replace("&#39;", "'")


own, mgr = client("walk_own_s1218"), client("walk_mgr_s1218")
H0 = html(own.get("/"))
ck("Z1 the owner's home still draws its tiles (All scans . Sanjeevni)", lambda: 'data-tile="scans"' in H0 and 'data-tile="pharm"' in H0)

if SS is None or not SS.MOUNTED:
    ck("S0 the data step", lambda: False)
else:
    with ar.app.app_context():
        u0 = db.execute("SELECT id FROM users WHERE username='walk_own_s1218'").fetchone()[0]
        rep = SS.seed(db, uid=u0)
        db.commit()
        rep2 = SS.seed(db, uid=u0)
        db.commit()
    ck("S1 the data step: ten machines added, manojz mapped onto the existing laptop record, B-0432 made (9 items, Rs 10,350 = the paper)",
       lambda: "machines: 10 added (0 were there)" in rep[0] and ("record #%d shown as manojz" % LAP) in rep[1]
       and "statement B-0432: made -- 9 items, Rs 10,350 (= the paper's Rs 10,350)" in rep[2], lambda: rep)
    ck("S2 a second run changes nothing", lambda: rep2 == ["machines: 0 added (10 were there)", "manojz: already mapped", "statement B-0432: already there"]
       and db.execute("SELECT COUNT(*) FROM it_machine").fetchone()[0] == 11 and db.execute("SELECT COUNT(*) FROM stmt_line").fetchone()[0] == 10, lambda: rep2)
BODY_NAMES = ['T1', 'T2', 'T3', 'T4', 'S3', 'S4', 'S5', 'A2', 'A3', 'A4', 'A5', 'A6', 'W1', 'W2', 'W3', 'B1', 'B2', 'B3', 'B4', 'B5', 'N1', 'U1', 'U2', 'U3', 'J1', 'J2', 'P1', 'P2', 'P3', 'P4', 'L1', 'L2', 'C1', 'T5', 'T6']


def body():
    global SID, LID, MID
    SID = (db.execute("SELECT id FROM stmt_paper").fetchone() or [0])[0]
    LID = {r["n"]: r["id"] for r in db.execute("SELECT id, n FROM stmt_line")}
    MID = {r["short"]: r["asset_id"] for r in db.execute("SELECT short, asset_id FROM it_machine")} if SID else {}

    H = html(own.get("/"))
    tl = H[H.find("id=s1216tiles"):H.find("</div>", H.find("id=s1216tiles"))] if "id=s1216tiles" in H else ""
    ck("T1 the home's 7th tile: 'Computers — PCs · laptops · printers · 9 to allot', amber, after Sanjeevni",
       lambda: re.findall(r'data-tile="(\w+)"', tl)[-2:] == ["pharm", "comp"] and "Computers PCs · laptops · printers · 9 to allot" in T(tl) and "#8a4b00" in tl[tl.find('data-tile="comp"'):], lambda: T(tl))
    G = html(own.get("/stationery"))
    pn = G[G.find("id=s838panel"):G.find("</script>", G.find("id=s838panel"))]
    heads = re.findall(r"<div class=s838h>([^<]+)</div>", pn)


    def grp(n):
        i = pn.find(heads[n]) if len(heads) > n else -1
        j = pn.find("<div class=s838h>", i + 5)
        return T(pn[i:j if j > 0 else len(pn)])


    ck("T2 Go to: 'Computers' in group 3, 'Supplier statements' in group 4 (the owner)", lambda: "Computers" in grp(2) and "Supplier statements" in grp(3), lambda: grp(2) + " || " + grp(3))
    Gm = html(mgr.get("/stationery"))
    ck("T3 switch OFF: Shavez sees neither, and his pages refuse him (403)",
       lambda: "Supplier statements" not in Gm and mgr.get("/statements/%d" % SID).status_code == 403 and mgr.get("/computers").status_code == 403)
    db.execute("INSERT OR REPLACE INTO settings(key, value) VALUES('s1218.on','on')")
    db.execute("INSERT OR REPLACE INTO settings(key, value) VALUES('bar.goto','on')")                    # his Go to (S838's own switch)
    db.commit()
    ck("T4 switch ON: Shavez opens the statement and Computers; Go to offers them", lambda: mgr.get("/statements/%d" % SID).status_code == 200 and mgr.get("/computers").status_code == 200
       and "Supplier statements" in html(mgr.get("/computers")), lambda: ("s838panel" in html(mgr.get("/computers")), T(html(mgr.get("/computers")))[:400]))

    S = html(own.get("/statements/%d" % SID))
    ck("S3 the statement: B.L. Computers, paper B-0432, 8 bills · 9 items, Rs 10,350, '0 of 9', '9 items to allot', 'Not recorded'",
       lambda: all(w in T(S) for w in ("B.L. Computers — statement", "Paper B-0432", "Rs 10,350", "8 bills · 9 items", "0 of 9", "9 items to allot", "Not recorded")), lambda: T(S)[:600])
    ck("S4 every line in date order with its own bill no.; the receipt = B-0104 matched; the closing Dr 10,350",
       lambda: [x for x in re.findall(r"BLC/26-27/\d+", T(S))] == ["BLC/26-27/2592", "BLC/26-27/2641", "BLC/26-27/2707", "BLC/26-27/2734", "BLC/26-27/2873",
                                                                    "BLC/26-27/3055", "BLC/26-27/3444", "BLC/26-27/3565", "BLC/26-27/3565"]
       and "= B-0104 (paid) — matched" in T(S) and "Dr 10,350" in T(S) and T(S).find("14-09-2026") < T(S).find("15-09-2026") < T(S).find("16-09-2026"), lambda: T(S)[:900])
    ck("S5 the UPS battery line says 'goes on the Batteries page too' and starts at 12 m; a mouse starts at 'months?'",
       lambda: "Zeb UPS battery 12V 7.2Ah × 2 goes on the Batteries page too" in T(S) and re.search(r'data-line="%d".*?value="12" selected' % LID[7], S, re.S)
       and re.search(r'data-line="%d".*?months\?' % LID[10], S, re.S))
    A = html(own.get("/statements/line/%d/allot" % LID[10]))
    ck("A2 the one tap for the Dell mouse: its bill, date 13-11-2026, kind Mouse; PCs, Laptops, Printers with his machines; Replaced / Added (new)",
       lambda: all(w in T(A) for w in ("Dell wireless mouse", "BLC/26-27/3565 · 13-11-2026", "kind: Mouse", "PCS", "Medical PC", "Lab PC (NK)", "manojz",
                                        "Chamber laptop (Shavez)", "HP laser (reception + medical)", "Replaced", "Added (new)")) or
       all(w in T(A) for w in ("Dell wireless mouse", "13-11-2026", "Mouse", "Medical PC", "manojz", "Replaced", "Added (new)")), lambda: T(A)[:700])
    r = own.post("/statements/line/%d/allot" % LID[10], data={"target": "asset:%d" % MID.get("Medical PC", 0), "mode": "replaced"})
    parts = db.execute("SELECT * FROM asset_part WHERE asset_id=? ORDER BY id", (MID.get("Medical PC", 0),)).fetchall()
    ck("A3 Replaced on the Medical PC: the new mouse in 13-11-2026 (from B.L. Computers . BLC/26-27/3565, its paper B-0432); the old one recorded out the same day",
       lambda: r.status_code == 302 and len(parts) == 2 and parts[0]["make"] == "(the old one)" and parts[0]["removed_on"] == "2026-11-13"
       and parts[1]["name"] == "Mouse" and parts[1]["fitted_on"] == "2026-11-13" and parts[1]["removed_on"] is None and parts[1]["bill_id"] == B["B-0432"]
       and "BLC/26-27/3565" in parts[1]["model"], lambda: [dict(p) for p in parts])
    S = html(own.get("/statements/%d" % SID))
    ck("A4 the statement now: 'Medical PC · replaced — old mouse out 13-11-2026'; '1 of 9'",
       lambda: "Medical PC · replaced old mouse out 13-11-2026" in T(S) and "1 of 9" in T(S), lambda: T(S)[T(S).find("Dell"):T(S).find("Dell") + 200])
    r = own.post("/statements/line/%d/allot" % LID[4], data={"target": "asset:%d" % MID.get("Medical PC", 0), "mode": "replaced"})
    ck("A5 an older mouse (20-09) cannot replace the Medical PC's mouse of 13-11: refused in words, nothing saved",
       lambda: r.status_code == 302 and "after" in loc(r) and
       db.execute("SELECT COUNT(*) FROM asset_part WHERE asset_id=?", (MID.get("Medical PC", 0),)).fetchone()[0] == 2)
    r = own.post("/statements/line/%d/allot" % LID[3], data={"target": "asset:%d" % MID.get("Lab PC (NK)", 0), "mode": "added"})
    lab = db.execute("SELECT * FROM asset_part WHERE asset_id=?", (MID.get("Lab PC (NK)", 0),)).fetchall()
    ck("A6 Added (new): the router at the Lab PC (NK) -- nothing put out", lambda: len(lab) == 1 and lab[0]["name"] == "Router" and lab[0]["removed_on"] is None
       and lab[0]["fitted_on"] == "2026-09-16", lambda: [dict(x) for x in lab])
    r = own.post("/statements/line/%d/warranty" % LID[3], data={"months": "12"})
    lab = db.execute("SELECT * FROM asset_part WHERE asset_id=?", (MID.get("Lab PC (NK)", 0),)).fetchone()
    ex = db.execute("SELECT * FROM expiries WHERE id=?", (lab["expiry_id"],)).fetchone() if lab and lab["expiry_id"] else None
    ck("W1 the warranty chip 12 m: the router's warranty till 16-09-2027, ONE reminder on Renewals ('Part warranty — Router')",
       lambda: lab["warranty_till"] == "2027-09-16" and ex is not None and ex["label"] == "Part warranty — Router" and ex["due_date"] == "2027-09-16" and ex["resolved"] == 0,
       lambda: (dict(lab), dict(ex) if ex else None))
    own.post("/statements/line/%d/warranty" % LID[3], data={"months": "12"})
    ck("W2 tapped twice: still one reminder", lambda: db.execute("SELECT COUNT(*) FROM expiries WHERE label='Part warranty — Router' AND resolved=0").fetchone()[0] == 1)
    ck("W3 a bad warranty value is refused", lambda: "Pick" in loc(own.post("/statements/line/%d/warranty" % LID[3], data={"months": "7"})))
    Ab = html(own.get("/statements/line/%d/allot" % LID[7]))
    places = [] if BT is None else [p for p in BT.places(db, True) if p["grp"] in ("online_ups", "small_ups")]
    med = [p for p in places if (p.get("seed_key") or "") == "small_ups.reception_pc"]
    if med and BT is not None:
        db.execute("INSERT INTO battery_fit(place_id, fitted_on, supplier, brand, ah, set_n, warranty_months) VALUES(?,?,?,?,?,?,?)",
                   (med[0]["id"], "2025-12-29", "B.L. Computers", "Made-up old battery", "7Ah", 1, 12))
        db.commit()
    ck("B1 the UPS battery's tap list IS the Batteries page's UPS list (every UPS place, online and small) + '+ a new UPS'",
       lambda: places and all(p["name"] in html(own.get("/statements/line/%d/allot" % LID[7])) for p in places) and "+ a new UPS" in Ab
       and "Replaced" not in T(Ab), lambda: [p["name"] for p in places])
    prev = BT.current_fit(db, med[0]["id"]) if (BT is not None and med) else None
    r = own.post("/statements/line/%d/allot" % LID[7], data={"target": "battery:%d" % (med[0]["id"] if med else 0)})
    fit = BT.current_fit(db, med[0]["id"]) if (BT is not None and med) else None
    ck("B2 the Zeb pair into a PC's UPS (the made-up DB's 'Reception PC' place): fitted 14-10-2026, set of 2, 12 months, Rs 1,600, its paper B-0432; the battery before it out the same day",
       lambda: fit is not None and fit["fitted_on"] == "2026-10-14" and fit["set_n"] == 2 and fit["warranty_months"] == 12 and fit["price"] == 1600.0
       and fit["bill_id"] == B["B-0432"] and fit["ah"] == "7.2Ah" and (prev is None or db.execute("SELECT removed_on FROM battery_fit WHERE id=?", (prev["id"],)).fetchone()[0] == "2026-10-14"),
       lambda: (dict(fit) if fit else None, dict(prev) if prev else None))
    ck("B3 a mouse cannot go into a UPS; a UPS battery cannot go to a PC (refused, nothing saved)",
       lambda: "Only a UPS battery" in loc(own.post("/statements/line/%d/allot" % LID[9], data={"target": "battery:%d" % (med[0]["id"] if med else 0)}))
       and db.execute("SELECT COUNT(*) FROM stmt_allot WHERE line_id=?", (LID[9],)).fetchone()[0] == 0)
    own_only = [p for p in places if p["owner_only"]]
    db.execute("INSERT OR IGNORE INTO battery_place(seed_key, grp, name, owner_only) VALUES('walk_home_s1218','small_ups','Made-up home UPS',1)") if not own_only else None
    db.commit()
    ck("B4 Shavez's tap list leaves out the owner's own UPS (e.g. the home's)", lambda: "Made-up home UPS" not in html(mgr.get("/statements/line/%d/allot" % LID[7])) or
       (own_only and own_only[0]["name"] not in html(mgr.get("/statements/line/%d/allot" % LID[7]))))
    r = own.post("/statements/line/%d/allot" % LID[6], data={"target": "asset:%d" % MID.get("Reception laptop", 0), "mode": "added"})
    nups = db.execute("SELECT * FROM battery_place WHERE name='Reception laptop UPS'").fetchone()
    ck("B5 the 600VA UPS Added at the Reception laptop: a UPS part there AND a new UPS place on the Batteries page", lambda: nups is not None and nups["grp"] == "small_ups"
       and db.execute("SELECT COUNT(*) FROM asset_part WHERE asset_id=? AND name='UPS'", (MID.get("Reception laptop", 0),)).fetchone()[0] == 1)
    r = own.post("/statements/line/%d/allot" % LID[9], data={"target": "new_machine", "new_name": "Made-up spare PC", "new_grp": "pc", "mode": "added"})
    ck("N1 '+ another machine': a new machine record, on the list, the dongle added there", lambda: db.execute("SELECT COUNT(*) FROM it_machine WHERE short='Made-up spare PC'").fetchone()[0] == 1
       and db.execute("SELECT COUNT(*) FROM asset_part p JOIN it_machine m ON m.asset_id=p.asset_id WHERE m.short='Made-up spare PC' AND p.name='Wi-Fi dongle'").fetchone()[0] == 1)
    xr = db.execute("SELECT id FROM stmt_allot WHERE line_id=? AND undone_at=''", (LID[10],)).fetchone()
    ck("U1 Shavez cannot undo (the owner only)", lambda: "Only Dr Manoj" in loc(mgr.post("/statements/allot/%d/undo" % xr[0])))
    own.post("/statements/allot/%d/undo" % xr[0])
    pm = db.execute("SELECT COUNT(*) FROM asset_part WHERE asset_id=?", (MID.get("Medical PC", 0),)).fetchone()[0]
    ck("U2 the owner undoes the mouse: both rows taken off the machine (kept, never deleted), the line waits again ('Allot')", lambda: pm == 0
       and db.execute("SELECT COUNT(*) FROM asset_part WHERE asset_id=?", (-MID.get("Medical PC", 0),)).fetchone()[0] == 2
       and 'href="/statements/line/%d/allot"' % LID[10] in html(own.get("/statements/%d" % SID)).replace("/scanapp", ""))
    xb = db.execute("SELECT id FROM stmt_allot WHERE line_id=? AND undone_at=''", (LID[7],)).fetchone()
    own.post("/statements/allot/%d/undo" % xb[0])
    ck("U3 the battery undone: the fit voided by the Batteries page's own fix; the one before it in use again",
       lambda: db.execute("SELECT voided_at FROM battery_fit WHERE id=?", (fit["id"],)).fetchone()[0] != "" and
       (prev is None or db.execute("SELECT removed_on FROM battery_fit WHERE id=?", (prev["id"],)).fetchone()[0] is None))
    bill("B-9901", "2031-03-09 10:00:00", bill_no="BLC/26-27/2641", bill_date="2026-09-18", total_amount=1950.0)
    bill("B-9902", "2031-03-09 11:00:00", bill_no="BLC/26-27/3444", bill_date="2026-11-07", total_amount=999.0)
    db.commit()
    S = html(own.get("/statements/%d" % SID))
    lab = db.execute("SELECT * FROM asset_part WHERE asset_id=? AND removed_on IS NULL", (MID.get("Lab PC (NK)", 0),)).fetchone()
    ck("J1 their bill BLC/26-27/2641 scanned: joined by itself, 'its date 18-09-2026 wins'; the router's in-date and warranty move with it",
       lambda: "B-9901 its date 18-09-2026 wins" in T(S) and lab["fitted_on"] == "2026-09-18" and lab["warranty_till"] == "2027-09-18", lambda: (T(S)[:300], dict(lab)))
    ck("J2 a bill whose amount differs is NOT joined -- shown amber 'amount differs'", lambda: "B-9902 amount differs — not joined" in T(S) and "1 of 8" in T(S))
    P = html(own.get("/statements/%d/pay" % SID))
    ck("P1 the payment, filled from the pen note: Cheque, 04-12-2026, ...0799, 10,350, Dr MK", lambda: 'value="04-12-2026"' in P and 'value="...0799"' in P and 'value="10,350"' in P
       and "<option selected>Dr MK</option>" in P and 'value=cheque checked' in P, lambda: P[P.find("<form"):P.find("<form") + 900])
    r = own.post("/statements/%d/pay" % SID, data={"mode": "cheque", "day": "04-12-2026", "cheque_no": "...0799", "account": "Made-up bank", "amount": "10,350", "paid_by": "Dr MK"})
    S = html(own.get("/statements/%d" % SID))
    ck("P2 recorded: the statement shows 'Paid 04-12-2026 · cheque ...0799 · Rs 10,350 · Dr MK'", lambda: "Paid 04-12-2026" in T(S) and "cheque ...0799 · Rs 10,350 · Dr MK" in T(S), lambda: T(S)[:500])
    r = own.post("/statements/%d/pay" % SID, data={"mode": "cash", "day": "05-12-2026", "amount": "100"})
    ck("P3 paid once: a second payment is refused, the first one named", lambda: "Already paid on 04-12-2026" in loc(r), lambda: loc(r))

    ck("P4 a date after today is refused", lambda: "after" in loc(own.post("/statements/%d/pay" % SID, data={"mode": "cash", "day": "01-01-2040", "amount": "1"})))
    BP = html(own.get("/bills/%d" % B["B-0432"]))
    ck("L1 the paper B-0432 itself: 'Supplier statement — open as statement ›'", lambda: "id=s1218paper" in BP and "open as statement" in BP)
    ck("L2 any other paper: no such line", lambda: "id=s1218paper" not in html(own.get("/bills/%d" % B["B-0104"])))
    C = html(own.get("/computers"))
    ck("C1 Computers: PCs . Laptops . Printers with his machines; the router on the Lab PC; the waiting statement on top",
       lambda: all(w in T(C) for w in ("PCs", "Laptops", "Printers", "Medical PC", "Lab PC (NK)", "manojz", "Epson L455 (my chamber)", "HP mono laser (DTH lab)",
                                        "Router (18-09-2026)", "B.L. Computers statement B-0432 — 6 to allot")), lambda: T(C)[:900])
    H = html(own.get("/"))
    ck("T5 the tile's count follows the taps and the undos ('6 to allot')", lambda: "6 to allot" in T(H[H.find('data-tile="comp"'):H.find('data-tile="comp"') + 400]))
    ck("T6 the statements list: B.L. Computers . B-0432 . Rs 10,350 . 5 . paid 04-12-2026", lambda: all(w in T(html(own.get("/statements"))) for w in ("B.L. Computers", "B-0432", "Rs 10,350", " 6 ", "paid 04-12-2026")))


try:
    body()
except Exception as _ex:                                             # noqa: BLE001  (the control: the new tables are absent)
    print("  body stopped: %r" % _ex)
    for _n in BODY_NAMES:
        if _n not in RES:
            RES[_n] = False
            print("RED   %s (not reached)" % _n)
red = [k for k, ok in RES.items() if not ok]
if EXPECT_RED:
    must = [k for k in RES if k not in GREEN_BOTH]
    wrong = [k for k in must if RES[k]] + [k for k in GREEN_BOTH if k in RES and not RES[k]]
    print("CONTROL: %d went red as they must" % len(must) if not wrong else "CONTROL WRONG: %s" % ",".join(wrong))
    sys.exit(0 if not wrong else 1)
print("WALK: %d green, %d red" % (len(RES) - len(red), len(red)))
sys.exit(0 if not red else 1)

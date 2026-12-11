#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1219_app.py -- S1219_STATEMENT_PAYMENT_PLACES on the REAL scan app: the live app folder copied into a scratch folder with the given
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
GREEN_BOTH = ("A0", "A1", "Z1")                                            # green on the live files too: the app loads; the old tiles stay

if "--inner" not in ARGS:
    work = tempfile.mkdtemp(prefix="s1219app_")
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
            if "NOT mounted" in l or "S1218" in l or "S1219" in l:
                print("  stderr (walk note): " + l[:200])
        sys.stdout.write(r.stdout)
        if r.returncode not in (0, 1) or os.environ.get("S1219_WALK_DEBUG"):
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
for u, n, r in (("walk_own_s1219", "Walk owner", "owner"), ("walk_mgr_s1219", "Walk manager", "manager")):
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


bill("B-0432", "2031-03-08 15:26:00", total_amount=10350.0, doc_kind="challan", challan_state="awaiting")   # as the desk left it (F-2109)                           # the made-up statement
bill("B-0104", "2031-01-01 10:00:00", total_amount=32900.0, bill_no="BLC/26-27/1431, 1856", status="approved", kind="Asset", doc_kind="receipt")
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
ck("A2 S1219 present in supplier_statement.py (its data step and the ledger)", lambda: SS is not None and getattr(SS, "VERSION_S1219", "") == "S1219" and callable(getattr(SS, "heal_s1219", None)))
SD = sys.modules.get("sorting_desk")
own, mgr = client("walk_own_s1219"), client("walk_mgr_s1219")
H0 = html(own.get("/"))
ck("Z1 the owner's home still draws its tiles (All scans . Sanjeevni . Computers)", lambda: 'data-tile="scans"' in H0 and 'data-tile="pharm"' in H0)
BODY = ['D1', 'D2', 'D3', 'D4', 'D5', 'D6', 'P1', 'P2', 'P3', 'Q1', 'Q2', 'Q3', 'N1', 'N2', 'F1', 'F2', 'G1', 'G2', 'G3', 'G4', 'V1', 'V2', 'V3', 'M1']


def as_owner(fn):
    from flask import g
    with ar.app.test_request_context("/s1219/walk"):
        u = db.execute("SELECT * FROM users WHERE username='walk_own_s1219'").fetchone()
        g.user = {"id": u["id"], "username": u["username"], "role": "owner", "display_name": "Walk owner"}
        return fn()


def body():
    with ar.app.app_context():
        u0 = db.execute("SELECT id FROM users WHERE username='walk_own_s1219'").fetchone()[0]
        SS.seed(db, uid=u0)
        db.commit()
    SID = db.execute("SELECT id FROM stmt_paper").fetchone()[0]
    LID = {r["n"]: r["id"] for r in db.execute("SELECT id, n FROM stmt_line")}
    MID = {r["short"]: r["asset_id"] for r in db.execute("SELECT short, asset_id FROM it_machine")}
    CL = db.execute("SELECT id FROM entities WHERE name='Dr Manoj Clinic'").fetchone()[0]
    db.execute("UPDATE assets SET entity_id=? WHERE id=?", (CL, MID["Medical PC"]))          # as S1218 seeded it (the Clinic)
    db.execute("INSERT OR REPLACE INTO settings(key, value) VALUES('batteries.since','2000-01-01 00:00:00')")
    db.commit()
    # ---- S1218's live state, made up: LAB UPS SMALL 2026 under the Clinic, its extra place, the Zeb pair on it, the payment beside the paper
    def s1218_state():
        db.execute("BEGIN IMMEDIATE")
        _m, ups = SS.add_machine(db, "LAB UPS SMALL 2026", "other", "Dr Manoj Clinic", "LAB UPS SMALL 2026", 500)
        a = db.execute("SELECT * FROM assets WHERE id=?", (ups,)).fetchone()
        np_ = SS._new_ups_place(db, "LAB UPS SMALL 2026 UPS", "Added from B.L. Computers's statement B-0432")
        pr = db.execute("INSERT INTO asset_part(asset_id, name, make, fitted_on, by_whom, at, asset_created_at, bill_id, bill_created_at) VALUES(?,?,?,?,?,?,?,?,?)",
                        (ups, "UPS", "Artis Powersafe 600VA UPS", "2026-10-03", "walk", "2031-03-10 10:00", a["created_at"], B["B-0432"], "2031-03-08 15:26:00")).lastrowid
        db.execute("INSERT INTO stmt_allot(line_id, target, target_id, target_created_at, mode, day, new_row, place_made, by_whom, at) VALUES(?,?,?,?,?,?,?,?,?,?)",
                   (LID[6], "asset", ups, a["created_at"], "added", "2026-10-03", pr, np_, "walk", "2031-03-10 10:00"))
        fid = db.execute("INSERT INTO battery_fit(place_id, fitted_on, supplier, brand, ah, set_n, warranty_months, price, bill_id, bill_created_at) VALUES(?,?,?,?,?,?,?,?,?,?)",
                         (np_, "2026-10-14", "B.L. Computers", "Zeb UPS battery 12V 7.2Ah", "7.2Ah", 2, 12, 1600.0, B["B-0432"], "2031-03-08 15:26:00")).lastrowid
        db.execute("INSERT INTO stmt_allot(line_id, target, target_id, target_created_at, mode, day, new_row, by_whom, at) VALUES(?,?,?,?,?,?,?,?,?)",
                   (LID[7], "battery", np_, "", "added", "2026-10-14", fid, "walk", "2031-03-10 10:00"))
        db.execute("INSERT INTO stmt_pay(stmt_id, mode, day, cheque_no, account, amount, paid_by, by_whom, at) VALUES(?,?,?,?,?,?,?,?,?)",
                   (SID, "cheque", "2026-12-04", "...0799", "MADE-UP YES SAVINGS", 10350.0, "Dr MK", "walk", "2031-03-10 10:00"))
        db.commit()
        return ups, np_, fid
    UPS, NP, FID = s1218_state()
    if BT is not None:
        BT.auto_places(db)                                            # the Batteries page's own load: the machine's own place
    OWNP = db.execute("SELECT * FROM battery_place WHERE asset_id=? AND active=1", (UPS,)).fetchone()

    def run_heal():
        db.commit()
        db.execute("BEGIN IMMEDIATE")
        try:
            rep = as_owner(lambda: SS.heal_s1219(db))
            db.commit()
            return rep
        except Exception:
            db.rollback()
            raise
    rep = run_heal()
    ents = {r["name"]: r["id"] for r in db.execute("SELECT id, name FROM entities")}
    ck("D1 the data step: 'Sanjeevni Medicos' a place of its own; the Medical PC moved there; LAB UPS SMALL 2026 moved to NK Pathology (its battery place NK's)",
       lambda: "Sanjeevni Medicos" in ents and db.execute("SELECT entity_id FROM assets WHERE id=?", (MID["Medical PC"],)).fetchone()[0] == ents["Sanjeevni Medicos"]
       and db.execute("SELECT entity_id FROM assets WHERE id=?", (UPS,)).fetchone()[0] == ents["NK Pathology"]
       and OWNP is not None and db.execute("SELECT payer FROM battery_place WHERE id=?", (OWNP["id"],)).fetchone()[0] == "nk", lambda: rep)
    ck("D2 F-2110: the extra place 'LAB UPS SMALL 2026 UPS' retired (kept); the Zeb pair moved onto the UPS's own place; the tap follows",
       lambda: db.execute("SELECT active FROM battery_place WHERE id=?", (NP,)).fetchone()[0] == 0
       and db.execute("SELECT place_id FROM battery_fit WHERE id=?", (FID,)).fetchone()[0] == OWNP["id"]
       and db.execute("SELECT target_id FROM stmt_allot WHERE line_id=? AND undone_at=''", (LID[7],)).fetchone()[0] == OWNP["id"], lambda: rep)
    pp = db.execute("SELECT * FROM paper_payment WHERE voided_at=''").fetchall()
    al = db.execute("SELECT * FROM paper_payment_bill WHERE voided_at=''").fetchall()
    b = db.execute("SELECT * FROM bills WHERE id=?", (B["B-0432"],)).fetchone()
    ck("D3 F-2109: the payment is now the PAPER's own -- one paper_payment, cheque 04-12-2026 Rs 10,350, ref '...0799 · MADE-UP YES SAVINGS', all of it on B-0432",
       lambda: len(pp) == 1 and pp[0]["paid_on"] == "2026-12-04" and pp[0]["amount"] == 10350.0 and pp[0]["mode"] == "cheque" and "0799" in pp[0]["ref"]
       and "MADE-UP YES SAVINGS" in pp[0]["ref"] and len(al) == 1 and al[0]["bill_id"] == B["B-0432"] and al[0]["amount"] == 10350.0, lambda: ([dict(x) for x in pp], rep))
    ck("D4 B-0432 filed ONCE by the desk's own Save: a bill (no longer a challan awaiting its bill), My expense -- Dr MK",
       lambda: (b["doc_kind"] or "") == "bill" and b["challan_state"] is None and b["lane"] == "owner_expense" and (b["pe_who"] or "") in ("", "mk"),
       lambda: dict(b))
    ck("D5 the statement keeps only a pointer to it (stmt_pay.paper_payment_id)", lambda: db.execute("SELECT paper_payment_id FROM stmt_pay WHERE voided_at=''").fetchone()[0] == pp[0]["id"])
    rep2 = run_heal()
    ck("D6 a second run changes nothing (no second payment; 'already')", lambda: db.execute("SELECT COUNT(*) FROM paper_payment").fetchone()[0] == 1
       and any("already the paper's" in x for x in rep2) and any("already Sanjeevni" in x for x in rep2) and any("already NK Pathology" in x for x in rep2), lambda: rep2)
    # ---- the pages
    for ln, tgt, mode in ((10, "asset:%d" % MID["Medical PC"], "replaced"), (3, "asset:%d" % MID["Lab PC (NK)"], "added"),
                          (1, "asset:%d" % MID["Reception laptop"], "replaced")):
        own.post("/statements/line/%d/allot" % LID[ln], data={"target": tgt, "mode": mode})
    S = html(own.get("/statements/%d" % SID))
    ck("P1 the statement: 'Paid 04-12-2026 — nothing due' on the closing line; the payment box carries the account and 'Filed once: My expense — Dr MK'",
       lambda: "Paid 04-12-2026 — nothing due" in T(S) and "MADE-UP YES SAVINGS" in T(S) and "Filed once: My expense — Dr MK" in T(S) and "Closing balance — due" not in T(S), lambda: T(S)[:900])
    ck("P2 the desk itself reads B-0432 as PAID (the paper's own state)", lambda: as_owner(lambda: SD.paid_state(db, db.execute("SELECT * FROM bills WHERE id=?", (B["B-0432"],)).fetchone()))["state"] == "paid")
    ck("P3 B-0432 no longer waits on Bills awaited (not a challan awaiting)", lambda: db.execute("SELECT COUNT(*) FROM bills WHERE id=? AND doc_kind='challan' AND COALESCE(challan_state,'awaiting')='awaiting'", (B["B-0432"],)).fetchone()[0] == 0)
    ck("Q1 his view: 'Where the money went' -- Clinic R&M Rs 1,800 · NK new Rs 5,800 · Sanjeevni R&M Rs 650",
       lambda: "id=s1219places" in S and "Clinic R&M Rs 1,800" in T(S) and "NK new Rs 5,800" in T(S) and "Sanjeevni R&M Rs 650" in T(S), lambda: T(S)[T(S).find("Where the money"):T(S).find("Where the money") + 300])
    ck("Q2 each line shows its place (his view): the mouse '· Sanjeevni', the router '· NK Pathology'", lambda: "Medical PC · replaced · Sanjeevni" in T(S) and "Lab PC (NK) · added (new) · NK Pathology" in T(S),
       lambda: T(S)[T(S).find("Dell"):T(S).find("Dell") + 200])
    db.execute("INSERT OR REPLACE INTO settings(key, value) VALUES('s1218.on','on')")
    db.commit()
    Sm = html(mgr.get("/statements/%d" % SID))
    ck("Q3 Shavez (switch on) sees the statement but NOT the place totals (his view only, D1363)", lambda: "Rs 10,350" in T(Sm) and "id=s1219places" not in Sm and "Sanjeevni R&M" not in T(Sm))
    r = own.post("/statements/line/%d/allot" % LID[9], data={"target": "new_machine", "new_name": "Made-up spare PC", "new_grp": "pc", "mode": "added"})
    ck("N1 F-2111: '+ another machine' with no place is refused in words; nothing made", lambda: "Tap where the new machine is" in loc(r)
       and db.execute("SELECT COUNT(*) FROM it_machine WHERE short='Made-up spare PC'").fetchone()[0] == 0, lambda: loc(r))
    A = html(own.get("/statements/line/%d/allot" % LID[9]))
    r = own.post("/statements/line/%d/allot" % LID[9], data={"target": "new_machine", "new_name": "Made-up spare PC", "new_grp": "pc", "mode": "added", "new_place": "sanj"})
    ck("N2 the place asked (Clinic / NK Pathology / Sanjeevni / Home, none ticked); Sanjeevni tapped -> the new machine is Sanjeevni's",
       lambda: "id=s1219place" in A and all(w in T(A) for w in ("Clinic", "NK Pathology", "Sanjeevni", "Home")) and "checked" not in A[A.find("id=s1219place"):A.find("</div>", A.find("id=s1219place"))]
       and db.execute("SELECT a.entity_id FROM assets a JOIN it_machine m ON m.asset_id=a.id WHERE m.short='Made-up spare PC'").fetchone()[0] == ents["Sanjeevni Medicos"])
    xr = db.execute("SELECT id FROM stmt_allot WHERE line_id=? AND undone_at=''", (LID[6],)).fetchone()
    own.post("/statements/allot/%d/undo" % xr[0])
    own.post("/statements/line/%d/allot" % LID[6], data={"target": "new_machine", "new_name": "Made-up UPS 2031", "new_grp": "other", "mode": "added", "new_place": "nk"})
    ck("F1 F-2110: a new machine whose name says UPS -- NO second battery place is made here (the Batteries page makes its own)",
       lambda: db.execute("SELECT COUNT(*) FROM battery_place WHERE name LIKE 'Made-up UPS 2031%'").fetchone()[0] == 0
       and db.execute("SELECT place_made FROM stmt_allot WHERE line_id=? AND undone_at=''", (LID[6],)).fetchone()[0] is None)
    xr = db.execute("SELECT id FROM stmt_allot WHERE line_id=? AND undone_at=''", (LID[6],)).fetchone()
    own.post("/statements/allot/%d/undo" % xr[0])
    own.post("/statements/line/%d/allot" % LID[6], data={"target": "asset:%d" % MID["Chamber laptop (Shavez)"], "mode": "added"})
    ck("F2 but a UPS Added at a machine whose name does not say UPS still gets its place ('Chamber laptop (Shavez) UPS')",
       lambda: db.execute("SELECT COUNT(*) FROM battery_place WHERE name='Chamber laptop (Shavez) UPS' AND active=1").fetchone()[0] == 1)
    bill("B-9901", "2031-03-09 10:00:00", bill_no="BLC/26-27/2641", bill_date="2026-09-18", total_amount=1950.0)       # one of the statement's own bills
    bill("B-9903", "2031-03-09 12:00:00", bill_no="BLC/26-27/4010", bill_date="2026-12-09", total_amount=500.0)        # a new bill, not paid
    db.execute("INSERT INTO vendors(name) VALUES('B.L.Computers')")
    db.commit()
    Lg = html(own.get("/statements/supplier/%d" % SID))
    ck("G1 the ledger: every paper of the supplier -- B-0104 receipt, B-0432 'Statement (stands for its bills)' paid, B-9901 'one of the statement's own bills', B-9903 not paid",
       lambda: all(w in T(Lg) for w in ("every paper and payment", "B-0104", "Receipt", "B-0432", "Statement (stands for its bills)", "Paid 04-12-2026",
                                         "B-9901", "one of the statement's own bills", "B-9903", "not paid yet")), lambda: T(Lg)[:1200])
    ck("G2 the balance: Billed Rs 10,850 · Paid Rs 10,350 · Balance due Rs 500 (B-9901 not counted twice; the receipt not a bill)",
       lambda: "Billed Rs 10,850" in T(Lg) and "Paid Rs 10,350" in T(Lg) and "Balance due Rs 500" in T(Lg), lambda: T(Lg)[:500])
    vid = db.execute("SELECT id FROM vendors WHERE name='B.L.Computers'").fetchone()[0]
    Vp = html(own.get("/vendors/%d" % vid))
    ck("G3 linked from the statement, Supplier statements, Computers and the supplier's vendor page",
       lambda: "/statements/supplier/%d" % SID in html(own.get("/statements/%d" % SID)) and "/statements/supplier/%d" % SID in html(own.get("/statements"))
       and "/statements/supplier/%d" % SID in html(own.get("/computers")) and "id=s1219vendor" in Vp, lambda: T(Vp)[:300])
    ck("G4 another vendor's page carries no ledger link", lambda: (db.execute("INSERT INTO vendors(name) VALUES('Made-up Other Traders')") and db.commit()) is None
       and "id=s1219vendor" not in html(own.get("/vendors/%d" % db.execute("SELECT id FROM vendors WHERE name='Made-up Other Traders'").fetchone()[0])))
    own.post("/statements/%d/pay" % SID, data={"do": "void"})
    S = html(own.get("/statements/%d" % SID))
    ck("V1 the owner removes the payment on the statement: the paper's own payment voided too (kept); the statement says 'Not recorded'; the desk says unpaid",
       lambda: db.execute("SELECT COUNT(*) FROM paper_payment WHERE voided_at=''").fetchone()[0] == 0 and db.execute("SELECT COUNT(*) FROM paper_payment").fetchone()[0] == 1
       and "Not recorded" in T(S) and as_owner(lambda: SD.paid_state(db, db.execute("SELECT * FROM bills WHERE id=?", (B["B-0432"],)).fetchone()))["state"] == "unpaid")
    r = own.post("/statements/%d/pay" % SID, data={"mode": "cheque", "day": "04-12-2026", "cheque_no": "...0799", "account": "MADE-UP YES SAVINGS", "amount": "10,350", "paid_by": "Dr MK"})
    S = html(own.get("/statements/%d" % SID))
    ck("V2 recorded again from the statement: ONE live paper payment, the statement points at it, 'nothing due'",
       lambda: db.execute("SELECT COUNT(*) FROM paper_payment WHERE voided_at=''").fetchone()[0] == 1 and "Paid 04-12-2026 — nothing due" in T(S)
       and db.execute("SELECT paper_payment_id FROM stmt_pay WHERE voided_at=''").fetchone()[0] == db.execute("SELECT id FROM paper_payment WHERE voided_at=''").fetchone()[0], lambda: (loc(r), T(S)[:400]))
    r = own.post("/statements/%d/pay" % SID, data={"mode": "cash", "day": "05-12-2026", "amount": "100", "paid_by": "Clinic"})
    ck("V3 paid once: a second payment refused, nothing written", lambda: "Already paid on 04-12-2026" in loc(r) and db.execute("SELECT COUNT(*) FROM paper_payment").fetchone()[0] == 2)
    ck("M1 the statements list and Computers still draw (S1218's pages intact)", lambda: own.get("/statements").status_code == 200 and own.get("/computers").status_code == 200
       and "B-0432" in T(html(own.get("/statements"))))


try:
    body()
except Exception as _ex:                                             # noqa: BLE001  (the control: the S1219 pieces are absent)
    import traceback
    print("  body stopped: %r" % _ex)
    if os.environ.get("S1219_WALK_DEBUG"):
        traceback.print_exc(file=sys.stdout)
    for _n in BODY:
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

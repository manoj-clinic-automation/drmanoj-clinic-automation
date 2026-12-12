#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1229_app.py -- S1229_LICENCES_ONE_LIST on the REAL scan app: the live app folder copied into a scratch folder with the given
scanapp_home.py + licences.py (TO -- or the live ones for the control), on a fresh database the app makes itself. MADE-UP rows only
(made-up licences shaped like the live ones, a made-up vendor with a made-up phone built at run time; no patient). Nothing leaves the
process; the scratch is removed.

    python3 -B walk_s1229_app.py --live <the app folder> --shared <the shared folder> --files <folder holding the TO files> [--expect-red]
"""
import os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]
TWO = ("scanapp_home.py", "licences.py")


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


LIVE, FILES = opt("--live", "/root/assetapp"), opt("--files")
EXPECT_RED = "--expect-red" in ARGS
GREEN_BOTH = ("A0", "H0", "H1")                                      # green on the live files too: the app, the renewals page, the old Done

if "--inner" not in ARGS:
    work = tempfile.mkdtemp(prefix="s1229app_")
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
            if "NOT mounted" in l or "S1229" in l:
                print("  stderr (walk note): " + l[:200])
        sys.stdout.write(r.stdout)
        if r.returncode not in (0, 1) or os.environ.get("S1229_WALK_DEBUG"):
            print(r.stderr[-4000:])
        sys.exit(r.returncode)
    finally:
        shutil.rmtree(work, ignore_errors=True)

APPD = ARGS[ARGS.index("--inner") + 1]
WORK = ARGS[ARGS.index("--inner") + 2]
_me = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") not in (_me, os.path.abspath("."))]
sys.path.insert(0, APPD)
import io, urllib.parse                                              # noqa: E402,E401
RES = {}
BODY_NAMES = []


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
LI = sys.modules.get("licences")
RN = sys.modules.get("renewals_one")
SH = sys.modules.get("scanapp_home")
for m in (LI, RN):
    if m is not None:
        m.TODAY = "2026-12-12"
ck("A0 the real app loads (the scan-app home and the renewals list mounted)", lambda: SH is not None and SH.MOUNTED and RN is not None and RN.MOUNTED)
ck("A1 licences.py S1229 mounted from scanapp_home.py: Sanjeevni, renew_item, the renewals link, Go to re-bound",
   lambda: LI is not None and LI.MOUNTED and LI.VERSION == "S1229" and "Sanjeevni" in RN.GROUPS)
dbp = os.environ["ASSETS_DB"]
db = sqlite3.connect(dbp, timeout=20)
db.row_factory = sqlite3.Row
for u, n, r in (("walk_own_s1229", "Walk owner", "owner"), ("walk_mgr_s1229", "Walk manager", "manager")):
    db.execute("INSERT INTO users(username, display_name, role, password_hash, active) VALUES(?,?,?,'x',1)", (u, n, r))
if db.execute("SELECT COUNT(*) FROM locations").fetchone()[0] == 0:
    db.execute("INSERT INTO locations(name) VALUES('Clinic')")
LOC = db.execute("SELECT id FROM locations ORDER BY id LIMIT 1").fetchone()[0]
ENT = {r["name"]: r["id"] for r in db.execute("SELECT id, name FROM entities")}
CLIN = next((i for n, i in ENT.items() if "clinic" in n.lower()), None)
NKP = next((i for n, i in ENT.items() if n.lower().startswith("nk")), None)
PHONE = "9" + "0" * 8 + "1"                                          # made up at run time (no number in the repository)
db.execute("INSERT INTO vendors(name, phone, email) VALUES('ENVIRAD MEDICARE PVT LTD', ?, 'renew@made-up.invalid')", (PHONE,))
db.execute("INSERT INTO vendors(name) VALUES('Envirad')")
db.execute("INSERT INTO vendors(name, phone) VALUES('Fujifilm India Pvt Ltd', ?)", (PHONE,))
db.execute("INSERT INTO vendors(name) VALUES('Fujifilm')")
db.execute("INSERT INTO vendors(name) VALUES('Made-up Nagar Office')")
A = {}


def asset(key, name, ent, vendor="", cat="Document / Licence"):
    cur = db.execute("INSERT INTO assets(name, location_id, category, vendor, status, entity_id) VALUES(?,?,?,?, 'Active', ?)",
                     (name, LOC, cat, vendor, ent))
    A[key] = cur.lastrowid


asset("ng_nk", "Nagar nigam licence", NKP, "Nagar nigam")
asset("ng_cl", "Nagar nigam licence", CLIN, "Nagar nigam")
asset("env_nk", "Envirad medicare", NKP, "Envirad")
asset("env_cl", "Envirad medicare", CLIN, "Envirad")
asset("lab_nk", "Lab (NK) — Labmate ERP licence (lab PC, under AMC)", NKP, "", "Lab Equipment")
asset("lab_dth", "DTH lab — Labmate ERP licence (lab laptop)", NKP, "", "Lab Equipment")
asset("fdr", "X-ray FDR detector panel", CLIN, "Fujifilm", "Dr MK Clinic Equipment")
for k, d in (("ng_nk", "2027-03-31"), ("ng_cl", "2027-03-31"), ("env_nk", "2026-12-31"), ("env_cl", "2027-03-31")):
    db.execute("INSERT INTO expiries(entity, entity_id, label, due_date, threshold_days) VALUES('asset', ?, 'Warranty', ?, 60)", (A[k], d))
db.execute("INSERT INTO attachments(entity, entity_id, stored_name, orig_name) VALUES('asset', ?, 'made_up.jpg', 'made_up.jpg')", (A["env_nk"],))
db.commit()
R = {}
for key, what, grp, exp, every in (("ng_cl", "Nagar Nigam renewal - Clinic", "Civic", "2027-01-01", 12),
                                   ("ng_nk", "Nagar Nigam renewal - NK Pathology", "Civic", "2027-01-01", 12),
                                   ("x2", "Biomedical waste authorization x2 (Clinic + NK Pathology)", "NK Pathology", "2027-04-01", 12),
                                   ("marg", "Marg ERP licence", "NK Pathology", "2028-12-03", 12),
                                   ("doc", "Docterz EMR 5-year plan", "Clinic", "2027-09-25", 60),
                                   ("gen", "Genset service", "Clinic", "2027-05-28", 6),
                                   ("arms", "Arms licence renewal - Made-up", "Personal", "2026-12-26", 60),
                                   ("ind", "Professional Indemnity - Made-up", "Clinic", "2027-04-27", 12)):
    R[key] = RN.add_item(db, what, grp, exp, every_months=every, who="walk")
db.commit()
epoch = (db.execute("SELECT value FROM settings WHERE key='auth_epoch'").fetchone() or [""])[0]


def client(uname):
    c = ar.app.test_client()
    with c.session_transaction() as ss:
        ss["uid"] = db.execute("SELECT id FROM users WHERE username=?", (uname,)).fetchone()[0]
        ss["epoch"] = epoch
    return c


def loc(r):
    return urllib.parse.unquote(r.headers.get("Location", "") or "")


def html(r):
    return r.get_data(as_text=True)


def T(h):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h)).replace("&amp;", "&").replace("&#39;", "'")


def row(k):
    return db.execute("SELECT * FROM renewal_item WHERE id=?", (R[k],)).fetchone()


def open_what(w):
    return db.execute("SELECT * FROM renewal_item WHERE closed=0 AND what=?", (w,)).fetchone()


own, mgr = client("walk_own_s1229"), client("walk_mgr_s1229")
H = html(own.get("/renewals?all=1"))
ck("H0 the renewals page draws (its own list, untouched rows)", lambda: "Docterz EMR 5-year plan" in T(H), lambda: T(H)[:300])
BODY_NAMES = ["D1", "D2", "D3", "D4", "D5", "D6", "D7", "L1", "L2", "L3", "L4", "L5", "L6", "I1", "I2", "S1", "K1", "K2", "K3", "R1", "R2",
              "R3", "N1", "N2", "N3", "N4", "G1", "G2", "H2"]
NK_WHAT = "Biomedical waste agreement — NK Pathology (Envirad)"
CL_WHAT = "Biomedical waste agreement — Clinic (Envirad)"


def body():
    n, lines = LI.heal_s1229(db)
    db.commit()
    print("\n".join("      " + l for l in lines))
    ck("D1 Nagar Nigam: both rows valid till 31-03-2027, linked to their assets; the assets' own dates retired (marked resolved)",
       lambda: row("ng_cl")["expires_on"] == "2027-03-31" and row("ng_nk")["expires_on"] == "2027-03-31"
       and db.execute("SELECT asset_id FROM lic_meta WHERE item_id=?", (R["ng_cl"],)).fetchone()[0] == A["ng_cl"]
       and db.execute("SELECT asset_id FROM lic_meta WHERE item_id=?", (R["ng_nk"],)).fetchone()[0] == A["ng_nk"]
       and db.execute("SELECT COUNT(*) FROM expiries WHERE entity_id IN (?,?) AND resolved=1", (A["ng_cl"], A["ng_nk"])).fetchone()[0] == 2)
    nk, cl = open_what(NK_WHAT), open_what(CL_WHAT)
    ck("D2 Envirad: the 'x2' row closed (kept); NK Pathology 31-12-2026 and Clinic 31-03-2027 opened, Envirad's full vendor, remind 30, On my tap",
       lambda: row("x2")["closed"] == 1 and "split into two rows" in row("x2")["note"] and nk["expires_on"] == "2026-12-31" and nk["grp"] == "NK Pathology"
       and cl["expires_on"] == "2027-03-31" and cl["grp"] == "Clinic" and nk["remind_days"] == 30
       and db.execute("SELECT v.name FROM lic_meta m JOIN vendors v ON v.id=m.vendor_id WHERE m.item_id=?", (nk["id"],)).fetchone()[0] == "ENVIRAD MEDICARE PVT LTD"
       and db.execute("SELECT vmode FROM lic_meta WHERE item_id=?", (nk["id"],)).fetchone()[0] == "tap")
    ck("D3 Marg ERP licence: Sanjeevni, valid till 03-12-2027 (the change kept in renewal_fix)",
       lambda: row("marg")["grp"] == "Sanjeevni" and row("marg")["expires_on"] == "2027-12-03"
       and db.execute("SELECT COUNT(*) FROM renewal_fix WHERE item_id=?", (R["marg"],)).fetchone()[0] == 1)
    ck("D4 the vendor doubles: the assets name the full vendor; the double marked 'merged into', not deleted",
       lambda: db.execute("SELECT vendor FROM assets WHERE id=?", (A["env_nk"],)).fetchone()[0] == "ENVIRAD MEDICARE PVT LTD"
       and db.execute("SELECT vendor FROM assets WHERE id=?", (A["fdr"],)).fetchone()[0] == "Fujifilm India Pvt Ltd"
       and "merged into ENVIRAD MEDICARE PVT LTD" in db.execute("SELECT notes FROM vendors WHERE name='Envirad'").fetchone()[0])
    ck("D5 still to add: the two Labmate licences (linked to their assets), the drug licence, GST registration",
       lambda: [p["what"] for p in db.execute("SELECT what FROM lic_pending ORDER BY id")] == [
           "Labmate ERP licence — lab PC (under AMC)", "Labmate ERP licence — DTH laptop", "Drug licence", "GST registration"]
       and db.execute("SELECT asset_id FROM lic_pending WHERE what LIKE '%DTH%'").fetchone()[0] == A["lab_dth"])
    n2, l2 = LI.heal_s1229(db, dry=True)
    n3, l3 = LI.heal_s1229(db)
    db.commit()
    ck("D6 a second run (dry, then real) changes nothing: 'DATA: 0 changes'", lambda: n2 == 0 and n3 == 0 and l3[-1] == "DATA: 0 changes", lambda: (l2, l3))
    ck("D7 the Personal / Vehicle / R&M rows and Docterz untouched", lambda: row("arms")["expires_on"] == "2026-12-26" and row("gen")["grp"] == "Clinic"
       and row("doc")["expires_on"] == "2027-09-25")
    L = html(own.get("/licences"))
    t = T(L)
    ck("L1 the list (board 1): Dr Manoj Clinic . NK Pathology . Civic . Sanjeevni . Software & web subscriptions, in that order",
       lambda: [t.find(w) for w in ("Dr Manoj Clinic (", "NK Pathology (", "Civic (Nagar Nigam) (", "Sanjeevni (", "Software & web subscriptions (")]
       == sorted(t.find(w) for w in ("Dr Manoj Clinic (", "NK Pathology (", "Civic (Nagar Nigam) (", "Sanjeevni (", "Software & web subscriptions ("))
       and t.find("Dr Manoj Clinic (") > 0, lambda: t[:700])
    ck("L2 NK's Envirad: 31-12-2026 · 19 days · red · its scan on the asset; Envirad named as the issuer", lambda: re.search(
        r"Biomedical waste agreement — NK Pathology \(Envirad\) ENVIRAD MEDICARE PVT LTD 31-12-2026 19 days scan on the asset On my tap · WhatsApp \+ e-mail", t)
       and 'class="red"' in L, lambda: t[t.find("NK Pathology ("):t.find("NK Pathology (") + 400])
    ck("L3 not on the list: the arms licence (Personal is never a licence of the clinic's here), Genset service (R&M), the 'x2' row",
       lambda: "Arms licence" not in t and "Genset service" not in t and "x2" not in t)
    ck("L4 the chips: 1 due inside 30 days or over; still to add 4", lambda: "1 due inside 30 days or over" in t and "4 still to add" in t, lambda: t[:400])
    ck("L5 a manager is refused while the switch is OFF (403)", lambda: mgr.get("/licences").status_code == 403)
    own.post("/licences/switch", data={"on": "1"})
    M = T(html(mgr.get("/licences")))
    ck("L6 switched ON by the owner: the manager sees it, without the switch and without any Personal row", lambda: "Licences & agreements" in M and
       "Shavez sees this page" not in M and mgr.post("/licences/switch", data={"on": "0"}).status_code == 403, lambda: M[:300])
    I = html(own.get("/licences/%d" % nk["id"]))
    ti = T(I)
    ck("I1 one licence (board 2): Valid till 31-12-2026 · 19 days left · issued by Envirad, phone ✓ e-mail ✓ · its asset page · the paper panel",
       lambda: "31-12-2026" in ti and "19 days" in ti and "phone ✓ · e-mail ✓" in ti and "Its asset page" in ti and "s1142f" in I, lambda: ti[:600])
    ck("I2 a manager may not open a Personal row (404)", lambda: mgr.get("/licences/%d" % R["arms"]).status_code == 404)
    own.post("/licences/%d/settings" % nk["id"], data={"mk": "1", "remind": "60", "vmode": "auto", "v_wa": "1", "issuer": "ENVIRAD MEDICARE PVT LTD"})
    mm = db.execute("SELECT * FROM lic_meta WHERE item_id=?", (nk["id"],)).fetchone()
    ck("S1 settings saved: Shavez off, remind 60 days (the renewals row itself), Automatic, WhatsApp only; written in the history",
       lambda: mm["remind_sh"] == 0 and mm["vmode"] == "auto" and mm["v_em"] == 0 and open_what(NK_WHAT)["remind_days"] == 60
       and "settings changed" in T(html(own.get("/licences/%d" % nk["id"]))))
    r = own.post("/licences/%d/ask" % nk["id"], data={"ch": "wa"})
    ck("K1 Ask on WhatsApp: opens wa.me to the vendor's number with the message ready (valid till 31-12-2026); logged",
       lambda: r.status_code == 302 and loc(r).startswith("https://wa.me/91" + PHONE + "?text=Namaste, this is Dr Manoj Agarwal Clinic")
       and "valid till 31-12-2026" in loc(r) and db.execute("SELECT COUNT(*) FROM lic_event WHERE item_id=? AND what='asked'", (nk["id"],)).fetchone()[0] == 1,
       lambda: loc(r)[:200])
    r = own.post("/licences/%d/ask" % nk["id"], data={"ch": "em"})
    ck("K2 Ask by e-mail: a mailto with the subject 'Renewal — ...'", lambda: loc(r).startswith("mailto:renew@made-up.invalid?subject=Renewal — " + NK_WHAT), lambda: loc(r)[:200])
    r = own.post("/licences/%d/ask" % R["ng_cl"], data={"ch": "wa"})
    ck("K3 no phone for the issuer: refused in words (400), nothing logged", lambda: r.status_code == 400 and "no WhatsApp number" in T(html(r))
       and db.execute("SELECT COUNT(*) FROM lic_event WHERE item_id=? AND what='asked'", (R["ng_cl"],)).fetchone()[0] == 0)
    r = own.post("/licences/%d/renewed" % nk["id"], data={"renewed_on": "2026-12-11", "new_till": "2027-12-31", "paid": "1,500",
                                                          "account": "NK account", "how": "renewed"})
    new = open_what(NK_WHAT)
    ck("R1 Renewed ✓: the old period closed (renewed 11-12-2026), the new one 31-12-2027 open; the settings followed; the next page opens on the paper",
       lambda: new["expires_on"] == "2027-12-31" and db.execute("SELECT renewed_on, closed FROM renewal_item WHERE id=?", (nk["id"],)).fetchone()[:] == ("2026-12-11", 1)
       and db.execute("SELECT vmode, vendor_id IS NOT NULL FROM lic_meta WHERE item_id=?", (new["id"],)).fetchone()[:] == ("auto", 1)
       and loc(r).endswith("/licences/%d?paper=1#paper" % new["id"]), lambda: (loc(r), dict(new)))
    hi = T(html(own.get("/licences/%d" % new["id"])))
    ck("R2 the history: valid till 31-12-2026 · renewed 11-12-2026 · Rs 1,500 · NK account; asked (WhatsApp)",
       lambda: "Valid till 31-12-2026 · renewed 11-12-2026 · Rs 1,500 · NK account" in hi and "asked the vendor (WhatsApp)" in hi, lambda: hi[hi.find("History"):][:500])
    did, tgt = RN.done_item(db, R["ng_nk"], "renewed", new_expiry="2028-03-31", who="walk")
    db.commit()
    ck("R3 a Done on the renewals page carries the licence too (the asset link follows)",
       lambda: db.execute("SELECT asset_id FROM lic_meta WHERE item_id=?", (tgt,)).fetchone()[0] == A["ng_nk"])
    pend = db.execute("SELECT id FROM lic_pending WHERE what='Drug licence'").fetchone()[0]
    ck("N1 Add (board 3) opened from 'still to add': the name and the place filled", lambda: 'value="Drug licence"' in html(own.get("/licences/add?pending=%d" % pend))
       and 'value="Sanjeevni" checked' in html(own.get("/licences/add?pending=%d" % pend)))
    r = own.post("/licences/add", data={"pending": str(pend), "how": "file", "what": "Drug licence", "grp": "Sanjeevni", "issuer": "Made-up Nagar Office",
                                         "number": "DL-20-" + "12345" + "6", "valid_from": "2025-01-01", "valid_till": "2029-12-31", "remind": "90", "mk": "1",
                                         "vmode": "off", "file": (io.BytesIO(b"%PDF-1.4 made up"), "made_up.pdf")}, content_type="multipart/form-data")
    dl = open_what("Drug licence")
    ck("N2 saved: the row (Sanjeevni, 31-12-2029, remind 90, every 5 years, number …3456), the paper kept, the issuer joined, 'still to add' closed",
       lambda: dl is not None and dl["grp"] == "Sanjeevni" and dl["expires_on"] == "2029-12-31" and dl["remind_days"] == 90 and dl["every_months"] == 60
       and dl["last4"] == "3456" and RN.paper_of(db, dl["id"]) is not None
       and db.execute("SELECT closed_at IS NOT NULL FROM lic_pending WHERE id=?", (pend,)).fetchone()[0] == 1
       and loc(r).endswith("/licences/%d" % dl["id"]), lambda: (loc(r), dict(dl) if dl else None, T(html(r))[:300]))
    r = own.post("/licences/add", data={"how": "later", "what": "", "grp": "Clinic", "valid_till": "2027-01-01"})
    ck("N3 nothing typed for 'what': refused in words (400), nothing saved", lambda: r.status_code == 400 and "say what it is" in T(html(r)))
    r = own.post("/licences/add", data={"how": "scan", "what": "Made-up certificate", "grp": "Clinic", "valid_till": "2027-06-30"})
    ck("N4 'Scan it now': saved, then the scanner opens for that row", lambda: "/renewals/one/keep/" in loc(r) and "/scan" in loc(r), lambda: loc(r))
    gt = html(own.get("/"))
    ck("G1 Go to: 'Licences & agreements' for the owner", lambda: "Licences & agreements" in T(gt) or "Licences &amp; agreements" in gt, lambda: T(gt)[:200])
    H2 = html(own.get("/renewals?all=1"))
    ck("G2 the renewals page: 'Licences & agreements ›' on top", lambda: "id=s1229link" in H2)
    ck("H1 the renewals list's own Done form is still there", lambda: "s1130" in H2)
    ck("H2 the renewals page carries the Sanjeevni row (Marg) and the state file is written", lambda: "Marg ERP licence" in T(H2)
       and os.path.exists(os.environ["FINANCE_RENEWALS_STATE"]))


try:
    body()
except Exception as _ex:                                             # noqa: BLE001  (the control: licences.py absent)
    import traceback
    print("  body stopped: %r" % _ex)
    if os.environ.get("S1229_WALK_DEBUG"):
        traceback.print_exc(file=sys.stdout)
    for _n in BODY_NAMES:
        if _n not in RES:
            RES[_n] = False
            print("RED   %s (not reached)" % _n)
if "H1" not in RES:
    H2 = html(own.get("/renewals?all=1"))
    ck("H1 the renewals list's own Done form is still there", lambda: "s1130" in H2)
red = [k for k, ok in RES.items() if not ok]
if EXPECT_RED:
    must = [k for k in RES if k not in GREEN_BOTH]
    wrong = [k for k in must if RES[k]] + [k for k in GREEN_BOTH if k in RES and not RES[k]]
    print("CONTROL: %d went red as they must" % len(must) if not wrong else "CONTROL WRONG: %s" % ",".join(wrong))
    sys.exit(0 if not wrong else 1)
print("WALK: %d green, %d red" % (len(RES) - len(red), len(red)))
sys.exit(0 if not red else 1)

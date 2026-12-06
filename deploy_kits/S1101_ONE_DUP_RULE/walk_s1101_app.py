#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1101_app.py -- S1101_ONE_DUP_RULE on the REAL scan app: the app folder and the shared folder copied into a scratch folder,
with the given asset_register.py / claude_reader.py / scan_checks_s441.py (TO -- or the live files for the control), on a fresh database
the app makes itself. Made-up rows only (dated 2031, made-up dealers); the reader's answer is made up in the process (nothing leaves it).
The scratch is removed.

    python3 -B walk_s1101_app.py --live <the app folder> --shared <the shared folder> --files <folder holding the files to test> [--expect-red]
"""
import datetime, json, os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


LIVE, FILES, SHARED = opt("--live", "/root/assetapp"), opt("--files"), opt("--shared", "/root/shared")
EXPECT_RED = "--expect-red" in ARGS
APP_FILES = ("asset_register.py", "claude_reader.py")
PARTS = ("clinic_papers", "sorting_desk", "asset_machine", "stationery", "batteries", "xray_costs", "procroom")
# green on the live files too: the app loads, a true double is still caught, a true look-alike still asked, a real dealer kept
GREEN_BOTH = ("A0", "N1", "N2", "N3", "N4", "N5")

if "--inner" not in ARGS:
    work = tempfile.mkdtemp(prefix="s1101app_")
    try:
        app = os.path.join(work, "app")
        os.makedirs(app)
        for f in os.listdir(LIVE):
            p = os.path.join(LIVE, f)
            if os.path.isfile(p) and re.fullmatch(r"[A-Za-z0-9_]+\.(py|js|json)", f):
                shutil.copy(p, os.path.join(app, f))
        for f in APP_FILES:
            p = os.path.join(FILES, f)
            if os.path.isfile(p):
                shutil.copy(p, os.path.join(app, f))
        shutil.copytree(SHARED, os.path.join(work, "shared"), ignore=shutil.ignore_patterns("*.pyc", "__pycache__", "*.bak_*"))
        p = os.path.join(FILES, "scan_checks_s441.py")
        if os.path.isfile(p):
            shutil.copy(p, os.path.join(work, "shared", "scan_checks_s441.py"))
        for d in ("uploads", "key"):
            os.makedirs(os.path.join(work, d))
        open(os.path.join(work, "key", "anthropic.key"), "w").write("made-up-walk-key\n")
        fin, spn = os.path.join(work, "finance.db"), os.path.join(work, "spine.db")
        for p_ in (fin, spn):
            sqlite3.connect(p_).close()
        env = dict(os.environ, ASSETS_DB=os.path.join(work, "assets.db"), ASSETS_UPLOADS=os.path.join(work, "uploads"),
                   SHARED_LIB_DIR=os.path.join(work, "shared"),
                   SCANAPP_ANTHROPIC_KEY_FILE=os.path.join(work, "key", "anthropic.key"),
                   SCANAPP_ANTHROPIC_URL="https://made-up.invalid/v1", CLINIC_PORTAL_DIR=os.path.join(work, "noportal"),
                   FINANCE_LOCAL_URL="http://127.0.0.1:9", FINANCE_DB_FOR_SCANS=fin, SPINE_DB_FOR_SCANS=spn,
                   READER_WATCH_STATE=os.path.join(work, "rw_state.json"), READER_WATCH_STUB=os.path.join(work, "rw_sent.jsonl"),
                   READER_WATCH_ALL_OFF=os.path.join(work, "_off", "ALL_OFF"))
        for k in ("SARVAM_API_KEY", "ANTHROPIC_API_KEY"):
            env.pop(k, None)
        r = subprocess.run([sys.executable, "-B", os.path.abspath(__file__), "--inner", app, work] + ARGS, env=env, cwd=work,
                           capture_output=True, text=True, timeout=600)
        sys.stdout.write(r.stdout)
        for l in r.stderr.splitlines():
            if "S1101" in l or "S1091" in l or "NOT mounted" in l or "Traceback" in l:
                print("  stderr: " + l[:200])
        if r.returncode not in (0, 1) or os.environ.get("S1101_WALK_DEBUG"):
            print(r.stderr[-3000:])
        bad = [l for l in r.stderr.splitlines() if re.search(r"S1091 (start settle failed|clear|triple)|S1101 (held|sweep|NOT mounted)", l)]
        if bad and r.returncode == 0 and not EXPECT_RED:
            print("RED   Z1 the app wrote an S1091/S1101 failure: " + bad[0][:200])
            sys.exit(1)
        sys.exit(r.returncode)
    finally:
        shutil.rmtree(work, ignore_errors=True)
# ------------------------------------------------------------------------------------------------ inside the scratch process
APPD = ARGS[ARGS.index("--inner") + 1]
WORK = ARGS[ARGS.index("--inner") + 2]
_me = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") not in (_me, os.path.abspath("."))]   # never the kit's own copies
sys.path.insert(0, APPD)
RES = {}


def ck(name, fn, detail=None):
    try:
        ok = bool(fn())
        d = "" if ok or detail is None else detail()
    except Exception as e:                                           # noqa: BLE001
        ok, d = False, repr(e)
    RES[name.split(" ")[0]] = ok
    print(("GREEN " if ok else "RED   ") + name + ((" -- " + str(d)[:300]) if (d and not ok) else ""))


import asset_register as ar                                          # noqa: E402

S = ar.S441
SD = sys.modules.get("sorting_desk")
mods = {m: sys.modules.get(m) for m in PARTS}
ck("A0 the real app loads with its parts mounted and the shared checks", lambda: all(mods.values()) and S is not None,
   lambda: [m for m, x in mods.items() if x is None])
dbp = os.environ["ASSETS_DB"]
db = sqlite3.connect(dbp, timeout=20)
db.row_factory = sqlite3.Row
db.execute("CREATE TABLE IF NOT EXISTS claude_reading(bill_id INTEGER PRIMARY KEY, at TEXT, model TEXT, ok INTEGER NOT NULL DEFAULT 0, doc_kind TEXT, data TEXT, error TEXT)")
S.ensure(db)
db.commit()
NOW = datetime.datetime(2031, 3, 20, 12, 0, 0)
N = [0]
FPC = iter("%016x" % (0x1111111111111111 * (i % 15 + 1) ^ (i * 0x0F0F0F0F)) for i in range(1, 400))


def mk(vendor, no, amt, kind="Pharmacy", dk=None, date="2031-02-10", lane="pharmacy", status="captured", at="2031-03-12 18:00:00", **kw):
    N[0] += 1
    cur = db.execute("INSERT INTO bills(kind, vendor, bill_no, bill_date, total_amount, status, lane, doc_kind, created_at, submitted_at, "
                     "stamp_no, ocr_status, source_stored, scanned_by, fpc) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                     (kind, vendor, no, date, amt, status, lane, dk, at, at, "B-%05d" % (92000 + N[0]), "read", "walk1101_%d.pdf" % N[0],
                      "walker%d" % N[0], next(FPC)))
    i = cur.lastrowid
    for k, v in kw.items():
        db.execute("UPDATE bills SET %s=? WHERE id=?" % k, (v, i))
    db.commit()
    return i


def stmt(vendor, amt, month="2031-02", **kw):
    return mk(vendor, None, amt, kind="Summary", dk="summary", date=month + "-28", **kw)


def row(i):
    return db.execute("SELECT * FROM bills WHERE id=?", (i,)).fetchone()


def q_of(i):
    return db.execute("SELECT * FROM scan_question WHERE bill_id=? AND kind='twin'", (i,)).fetchone()


def sp(a, b, image=False):
    return S.same_paper(db, row(a), row(b), image=image)


def safe(fn, *a, **k):
    try:
        return fn(*a, **k) if fn else None
    except Exception as e:                                           # noqa: BLE001
        print("  (call failed: %r)" % e)
        return None


def same_img(i, j):
    db.execute("UPDATE bills SET fpc=(SELECT fpc FROM bills WHERE id=?) WHERE id=?", (j, i))
    db.commit()


# ---- R: the rule itself -----------------------------------------------------------------------------------------------------------------
r1b = mk("WALK DAANS PHARMA", "A000243", 5377)
r1s = stmt("WALK DAANS PHARMA", 5377)
ck("R01 a statement and the month's only bill (same dealer, same total): two papers", lambda: sp(r1s, r1b)[0] == "two", lambda: sp(r1s, r1b))
r2a, r2b = stmt("WALK DEEP PHARMA", 32114, month="2031-01"), stmt("WALK DEEP PHARMA", 32114, month="2031-02")
ck("R02 two statements of one dealer, two months: two papers", lambda: sp(r2b, r2a)[0] == "two", lambda: sp(r2b, r2a))
r3a, r3b = mk("WALK YUVI SURGICALS", "YS/0803/2031-32", 1400), mk("WALK YUVI SURGICALS", "YS/0803/2031-32", 1410)
ck("R03 the same bill number, a new total, two different images: a corrected re-issue -- two papers, never asked",
   lambda: sp(r3b, r3a)[0] == "two" and "re-issue" in sp(r3b, r3a)[1], lambda: sp(r3b, r3a))
r4a, r4b = mk("WALK GUNA PHARMA", "GPPL-31-1032", 1400), mk("WALK GUNA PHARMA", "GPPL-31-1032", 1410)
same_img(r4b, r4a)
ck("R04 the same bill number, two totals, the SAME image: one question naming both totals",
   lambda: sp(r4b, r4a)[0] == "ask" and "1,400" not in sp(r4b, r4a)[1] and "Rs 1400" in sp(r4b, r4a)[1] and "Rs 1410" in sp(r4b, r4a)[1],
   lambda: sp(r4b, r4a))
r5a, r5b = mk("WALK SAIS AGENCIES", "IP007443", 4774), mk("WALK SAIS AGENCIES", "IP009290", 4774, date="2031-02-27")
ck("R05 the same dealer and amount, two bill numbers: two papers", lambda: sp(r5b, r5a)[0] == "two", lambda: sp(r5b, r5a))
r6a, r6b = mk("WALK TRUE PHARMA", "TP-55", 2200), mk("WALK TRUE PHARMA", "TP-55", 2200)
ck("R06 the same dealer, bill number and amount: ONE paper", lambda: sp(r6b, r6a)[0] == "one", lambda: sp(r6b, r6a))
r7a, r7b = mk("WALK MAHA DRUG", "MD7701", 2500), mk(None, "MD7701", 2500)
ck("R07 the dealer not read on one side: asked", lambda: sp(r7b, r7a)[0] == "ask" and "dealer" in sp(r7b, r7a)[1], lambda: sp(r7b, r7a))
r8a, r8b = mk("WALK SHRE AGENCIES", "SA-901", 1000), mk("WALK SHRE AGENCIES", None, 1000)
ck("R08 the bill number not read on one side: asked", lambda: sp(r8b, r8a)[0] == "ask" and "bill number" in sp(r8b, r8a)[1], lambda: sp(r8b, r8a))
r9a, r9b = mk("WALK KEDAR PHARMACEUTICAL", "A000211", 5360), mk("WALK JANTA PHARMACEUTICALS", "A000211", 5360)
ck("R09 two dealers read and different: two papers", lambda: sp(r9b, r9a)[0] == "two" and "dealers" in sp(r9b, r9a)[1], lambda: sp(r9b, r9a))
r10a, r10b = mk("WALK RAJ MEDICOSE", "RM12001", 1800), mk("WALK RAJ MEDICOSE", "RM12001", 2600)
ck("R10 two amounts more than 2% apart: two papers", lambda: sp(r10b, r10a)[0] == "two" and "amounts" in sp(r10b, r10a)[1], lambda: sp(r10b, r10a))
r11a, r11b = mk("WALK MANN PHARMA", "MP-12", 900, date="2031-02-03"), mk("WALK MANN PHARMA", "MP-12", 900, date="2031-02-19")
ck("R11 two dates read and different (two images): two papers", lambda: sp(r11b, r11a)[0] == "two" and "dates" in sp(r11b, r11a)[1], lambda: sp(r11b, r11a))
r12a = mk("WALK YUVI SURGICALS", None, None, kind="Consumable", lane="clinic", status="draft")
db.execute("INSERT INTO claude_reading(bill_id, at, model, ok, doc_kind, data) VALUES(?,?,?,?,?,?)",
           (r12a, "2031-03-12 18:01", "walk", 1, "estimate", json.dumps({"doc_kind": "estimate"})))
db.execute("UPDATE bills SET vendor='WALK YUVI SURGICALS', total_amount=640 WHERE id=?", (r12a,))
r12b = mk("WALK YUVI SURGICALS", "YS-77", 640, kind="Consumable", lane="clinic", status="draft")
db.commit()
ck("R12 an estimate (from the reading) and a bill: two papers", lambda: sp(r12b, r12a)[0] == "two" and "estimate" in sp(r12b, r12a)[1],
   lambda: sp(r12b, r12a))
r13a, r13b, r13c = stmt("DRUG DEAL BAREILLY", 1557), stmt("DRUG DEAL", 1557), stmt("L.K. DRUG HOUSE", 1557)
ck("R13 DRUG DEAL is a dealer's own name: it differs from L.K. DRUG HOUSE (two dealers); DRUG DEAL BAREILLY agrees with DRUG DEAL",
   lambda: sp(r13c, r13a) == ("two", "two dealers") and sp(r13b, r13a)[0] == "ask", lambda: (sp(r13c, r13a), sp(r13b, r13a)))
r14a, r14b = mk("WALK EMPTY", None, None), mk("WALK EMPTY", None, None)
ck("R14 nothing in common (no number, no amount, two images): two papers", lambda: sp(r14b, r14a) == ("two", "nothing in common"),
   lambda: sp(r14b, r14a))
r15a, r15b = stmt("WALK TWIN STMT", 6100), stmt("WALK TWIN STMT", 6100)
ck("R15 the same statement twice (one dealer, month, total; no number): asked, never set aside by rule",
   lambda: sp(r15b, r15a)[0] == "ask", lambda: sp(r15b, r15a))
r16a, r16b = mk("WALK FORM PRESS", "FP-1", 900), mk("WALK FORM PRESS", "FP-2", 900)
same_img(r16b, r16a)
ck("R16 a different bill on the same printed form (same image, two numbers): two papers", lambda: sp(r16b, r16a)[0] == "two",
   lambda: sp(r16b, r16a))
ck("R17 the image flag alone (both unread) is something in common: asked", lambda: sp(r14b, r14a, image=True)[0] == "ask",
   lambda: sp(r14b, r14a, image=True))

r18a, r18b = mk(None, None, 1000), mk(None, None, 1010)
ck("R18 no dealer and no number on either side, amounts within 2%: nothing to go on -- two papers, not a question",
   lambda: sp(r18b, r18a) == ("two", "nothing in common"), lambda: sp(r18b, r18a))
r19a, r19b = mk("WALK YEAR PHARMA", "INV-45/2031", 650, date=None), mk("WALK YEAR PHARMA", "INV-46/2031", 650)
ck("R19 two bill numbers that share only the year: never ONE paper -- asked", lambda: sp(r19b, r19a)[0] == "ask", lambda: sp(r19b, r19a))

# ---- the pass (S441 check 2/3) reads the rule ---------------------------------------------------------------------------------------
p1a = mk("WALK PASS PHARMA", "PP-501", 3100)
p1b = mk("WALK PASS PHARMA", "PP-501", 3100)
S.run_pass(db, only=p1b, now=NOW)
ck("N1 a true second scan (same dealer, number, amount) is set aside by the pass, a duplicate of the first",
   lambda: row(p1b)["status"] == "rejected" and row(p1b)["dup_of"] == p1a, lambda: (row(p1b)["status"], row(p1b)["dup_of"]))
ck("C1 ... its reason names the rule", lambda: "S1101" in (row(p1b)["dup_why"] or ""), lambda: row(p1b)["dup_why"])
p2a = mk("WALK REIS PHARMA", "RP-77", 1380)
p2b = mk("WALK REIS PHARMA", "RP-77", 1410)
S.run_pass(db, only=p2b, now=NOW)
ck("C2 the pass: a corrected re-issue (same number, a new total inside 2%, two images) -- no question, both kept",
   lambda: q_of(p2b) is None and row(p2b)["status"] == "captured" and row(p2a)["status"] == "captured",
   lambda: (dict(q_of(p2b)) if q_of(p2b) else None, row(p2b)["status"]))
p3a = mk("WALK OCRN PHARMA", "ON-88", 1400)
p3b = mk("WALK OCRN PHARMA", "ON-88", 1410)
same_img(p3b, p3a)
S.run_pass(db, only=p3b, now=NOW)
ck("C3 the pass: the same image read with two totals -- ONE twin question naming both totals, nothing set aside",
   lambda: q_of(p3b) is not None and q_of(p3b)["cand_id"] == p3a and "Rs 1400" in q_of(p3b)["detail"] and row(p3b)["status"] == "captured",
   lambda: (dict(q_of(p3b)) if q_of(p3b) else None, row(p3b)["status"]))
p4a = mk("WALK SAIS AGENCIES 2", "IP107443", 4774)
p4b = mk("WALK SAIS AGENCIES 2", "IP109290", 4774)
S.run_pass(db, only=p4b, now=NOW)
ck("C4 the pass: the same dealer and amount with two bill numbers -- no question, nothing set aside",
   lambda: q_of(p4b) is None and row(p4b)["status"] == "captured", lambda: (dict(q_of(p4b)) if q_of(p4b) else None, row(p4b)["status"]))
n3a, n3b = stmt("WALK GEMINI DISTRIBUTORS", 6200), stmt("WALK GEMINI DISTRIBUTORS", 6200)
S.run_pass(db, only=n3b, now=NOW)
ck("N3 the same statement scanned twice is still asked about", lambda: q_of(n3b) is not None and q_of(n3b)["cand_id"] == n3a,
   lambda: dict(q_of(n3b)) if q_of(n3b) else None)
pg1 = mk("WALK PAGE PHARMA", "PG-1", None, lane="clinic", kind="Consumable", status="draft", at="2031-03-14 10:00:00", scanned_by="walkpage")
pg2 = mk(None, None, 1234, lane="clinic", kind="Consumable", status="draft", at="2031-03-14 10:02:00", scanned_by="walkpage")
S.run_pass(db, only=pg2, now=NOW)
ck("N4 a forgotten page (the same person, 2 minutes, no header) is still joined to its bill",
   lambda: row(pg2)["page_of"] == pg1, lambda: (row(pg2)["page_of"], row(pg2)["status"]))

# ---- the asset app: the triple reads the rule; the image look-alike held till read --------------------------------------------------
t1a = mk("WALK TRIP PHARMA", "TR-9", 760)
t1b = mk("WALK TRIP PHARMA", "TR-9", 760)
ar._dup_after_ocr(db, t1b)
db.commit()
ck("N5 the reading: a true double (same dealer, number, amount) is set aside at once", lambda: row(t1b)["status"] == "rejected" and row(t1b)["dup_of"] == t1a,
   lambda: (row(t1b)["status"], row(t1b)["dup_of"]))
t2a = mk("WALK TRIP PHARMA 2", "TQ-10", 1400)
t2b = mk("WALK TRIP PHARMA 2", "TQ-10", 1410)
ar._dup_after_ocr(db, t2b)
db.commit()
ck("C5 the reading: a corrected re-issue is neither set aside nor amber", lambda: row(t2b)["status"] == "captured" and (row(t2b)["dup_flag"] or "") != "maybe",
   lambda: (row(t2b)["status"], row(t2b)["dup_flag"], row(t2b)["dup_why"]))
t3a = mk("WALK NEAR PHARMA", "NP-31", 990)
t3b = mk("WALK NEAR PHARMA", None, 990)
ar._dup_after_ocr(db, t3b)
db.commit()
ck("N2 the reading: the number unread on one side -- the amber for the checker",
   lambda: row(t3b)["dup_flag"] == "maybe" and row(t3b)["dup_cand"] == t3a, lambda: (row(t3b)["dup_flag"], row(t3b)["dup_why"]))
ck("C17 ... the amber says why in the rule's words", lambda: "rule: may be one paper" in (row(t3b)["dup_why"] or ""), lambda: row(t3b)["dup_why"])
a1 = mk("WALK APPR PHARMA", "AP-1", 1500, status="approved")
a2 = mk("WALK APPR PHARMA", "AP-1", 1510, status="draft", lane="clinic", kind="Consumable")
db.execute("UPDATE bills SET lane='clinic', kind='Consumable' WHERE id=?", (a1,))
db.commit()
ck("C6 Approve's guard: a corrected re-issue of an approved bill is not 'already approved'",
   lambda: ar._dup_by_triple(db, a2, approved_only=True)[0] is None, lambda: ar._dup_by_triple(db, a2, approved_only=True))
a3 = mk("WALK APPR PHARMA", "AP-1", 1500, status="draft", lane="clinic", kind="Consumable")
ck("C7 Approve's guard: the same bill already approved is still refused", lambda: ar._dup_by_triple(db, a3, approved_only=True)[0]["id"] == a1,
   lambda: ar._dup_by_triple(db, a3, approved_only=True))

# held: the capture's look-alike
h1a = mk("WALK HOLD PHARMA", "HP-1", 700, at="2031-03-15 09:00:00")
h1b = mk(None, None, None, at="2031-03-15 09:01:00", ocr_status="reading")
ar._mark_maybe(db, h1b, row(h1a), "image (a re-scan of the same paper? 4 bits)")
db.commit()
ck("C8 at capture, a look-alike image is HELD: no amber, the flag left empty, held in its reason",
   lambda: (row(h1b)["dup_flag"] or "") == "" and (row(h1b)["dup_why"] or "").startswith("held: ") and row(h1b)["dup_cand"] == h1a,
   lambda: (row(h1b)["dup_flag"], row(h1b)["dup_why"], row(h1b)["dup_cand"]))
db.execute("UPDATE bills SET vendor='WALK HOLD PHARMA', bill_no='HP-2', total_amount=700, ocr_status='read' WHERE id=?", (h1b,))
db.commit()
ar._dup_after_ocr(db, h1b)
db.commit()
ck("C9 ... read as another bill number on the same form: settled by the rule, never shown, the flag left for the after-the-fact checks",
   lambda: (row(h1b)["dup_flag"] or "") == "" and (row(h1b)["dup_why"] or "").startswith("S1101: two bill numbers"), lambda: (row(h1b)["dup_flag"], row(h1b)["dup_why"]))
h2a = mk("WALK HOLD PHARMA 2", "HQ-1", 800, at="2031-03-15 09:00:00")
h2b = mk(None, None, None, at="2031-03-15 09:01:00", ocr_status="reading")
ar._mark_maybe(db, h2b, row(h2a), "image (a re-scan of the same paper? 3 bits)")
db.execute("UPDATE bills SET vendor='WALK HOLD PHARMA 2', bill_no=NULL, total_amount=800, ocr_status='read' WHERE id=?", (h2b,))
db.commit()
ar._dup_after_ocr(db, h2b)
db.commit()
ck("C10 ... read with the number unread and the same dealer and amount: the amber for the checker, in the rule's words",
   lambda: row(h2b)["dup_flag"] == "maybe" and row(h2b)["dup_cand"] == h2a and "not read" in (row(h2b)["dup_why"] or ""),
   lambda: (row(h2b)["dup_flag"], row(h2b)["dup_why"]))
h3a = mk("WALK HOLD PHARMA 3", "HR-1", 810)
h3b = mk(None, None, None, ocr_status="reading", at=datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
ar._mark_maybe(db, h3b, row(h3a), "image (a re-scan of the same paper? 2 bits)")
db.commit()
safe(getattr(ar, '_s1101_sweep', None), db)
ck("C11 a held look-alike not yet read and only minutes old stays held (nothing shown)",
   lambda: (row(h3b)["dup_flag"] or "") == "" and (row(h3b)["dup_why"] or "").startswith("held: "), lambda: (row(h3b)["dup_flag"], row(h3b)["dup_why"]))
db.execute("UPDATE bills SET submitted_at='2026-12-01 10:00:00' WHERE id=?", (h3b,))
db.commit()
safe(getattr(ar, '_s1101_sweep', None), db)
ck("C12 ... held more than 10 minutes with no reading: the amber, as today", lambda: row(h3b)["dup_flag"] == "maybe" and row(h3b)["dup_cand"] == h3a,
   lambda: (row(h3b)["dup_flag"], row(h3b)["dup_why"]))
x1 = mk("WALK EXACT PHARMA", "EX-1", 500)
x2 = mk("WALK EXACT PHARMA", "EX-1", 500)
ar._mark_dup(db, x2, row(x1), "image (the same capture, 3 bits)")
db.commit()
ck("C13 the same capture again is still set aside at once (no hold)", lambda: row(x2)["status"] == "rejected" and row(x2)["dup_of"] == x1)

# the desk: a D710 hold with a held look-alike reads as before; hold_first reads the rule
d1a = mk("WALK DESK STORE", "DS-1", 450, lane="clinic", kind="Consumable", status="approved")
d1b = mk("WALK DESK STORE", "DS-1", 450, lane="clinic", kind="Consumable", status="draft")
ar._mark_maybe(db, d1b, row(d1a), "image (a re-scan of the same paper? 4 bits)")
db.execute("INSERT INTO bill_audit(bill_id, at, who, action, detail) VALUES(?,?,?,?,?)", (d1b, "2031-03-15 10:00", "walk", "d710_not_accepted", "{}"))
db.commit()
ck("C14 the desk: a D710-held paper with a held look-alike is still held (the D710 hold reads an empty flag)",
   lambda: SD.held(row(d1b), SD._marks(db, d1b)), lambda: (row(d1b)["dup_flag"], row(d1b)["dup_why"]))
ck("C15 the desk: hold_first finds the accepted paper by the rule", lambda: SD.hold_first(db, row(d1b))["id"] == d1a,
   lambda: SD.hold_first(db, row(d1b)))

y1 = mk("WALK TAP PHARMA", "TP-301", 455, date="2031-02-01")
y2 = mk("WALK TAP PHARMA", "TP-301", 455, date="2031-02-07")
for x in (y1, y2):
    S._verdict(db, x, "clear")
cy = db.execute("INSERT INTO scan_question(bill_id, kind, cand_id, detail, asked_at) VALUES(?,?,?,?,?)", (y2, "twin", y1, "walk", "2031-03-12 18:00"))
db.commit()
S.answer(db, cy.lastrowid, "same", "Walk Shavez")
db.row_factory = sqlite3.Row
ck("C18 a person's 'same' on a pair the rule would call two (dates read differently) is the person's: set aside as answered",
   lambda: row(y2)["status"] == "rejected" and row(y2)["dup_of"] == y1 and q_of(y2)["answer"] == "same", lambda: (row(y2)["status"], dict(q_of(y2))))
z1 = mk("WALK DIFF PHARMA", "DF-11", 380)
z2 = mk("WALK DIFF PHARMA", "DF-11", 380)
db.execute("INSERT INTO scan_question(bill_id, kind, cand_id, detail, asked_at, answer, answered_by, answered_at) VALUES(?,?,?,?,?,?,?,?)",
           (z2, "twin", z1, "walk", "2031-03-12 18:00", "different", "Walk Reception", "2031-03-12 18:05"))
db.commit()
ck("C19 the triple passes over a pair a person called 'different'", lambda: ar._dup_by_triple(db, z2) == (None, None),
   lambda: [dict(x) if x else None for x in ar._dup_by_triple(db, z2)])

# ---- S1091's own start pass keeps its own narrow rule -----------------------------------------------------------------------------
k1 = mk("WALK KEEP PHARMA", "KP-5", 1200)
k2 = mk("WALK KEEP PHARMA", "KP-5", 1210)
db.execute("UPDATE bills SET status='rejected', dup_of=?, dup_flag='yes', dup_why='S441 person: the same paper (walk)', "
           "reject_reason='duplicate of x', approved_by='server (S441 double-scan rule)', approved_at='2031-03-12 18:12' WHERE id=?", (k1, k2))
db.commit()
S.s1091_settle(db, who="walk (S1091 settle)")
ck("C16 the app's start pass (S1091) does not widen: a person's 'same' on a re-issue pair stays as the person left it",
   lambda: row(k2)["status"] == "rejected" and row(k2)["dup_of"] == k1, lambda: (row(k2)["status"], row(k2)["dup_of"]))

# ---- the one-time pass: check, apply, again, undo --------------------------------------------------------------------------------------
# P: an open question the rule calls two; an amber the rule calls two; a server set-aside of a re-issue; a checker's set-aside; a
#    question the rule calls one; a person's 'same' (stays)
q1a = mk("WALK PQ PHARMA", "PQ-1", 2000); q1b = mk("WALK PQ PHARMA", "PQ-2", 2000)
S._ask(db, q1b, "twin", q1a, "near: made before the kit")
m1a = mk("WALK PM PHARMA", "PM-1", 3000); m1b = mk("WALK PM PHARMA", "PM-9", 3000)
db.execute("UPDATE bills SET dup_flag='maybe', dup_cand=?, dup_why='vendor+amount, bill number unread' WHERE id=?", (m1a, m1b))
s1a = mk("WALK PS PHARMA", "PS-1", 1380); s1b = mk("WALK PS PHARMA", "PS-1", 1405)
db.execute("UPDATE bills SET status='rejected', dup_of=?, dup_flag='yes', dup_why='S441 sure: supplier + bill-number tail + amount within 2%', "
           "reject_reason='duplicate of x', approved_by='server (S441 double-scan rule)', approved_at='2031-03-12 18:30' WHERE id=?", (s1a, s1b))
c1a = mk("WALK PC PHARMA", "PC-1", 600); c1b = mk("WALK PC PHARMA", "PC-2", 600)
db.execute("UPDATE bills SET status='rejected', dup_of=?, dup_flag='yes', dup_why='checker', approved_by='server (duplicate guard)' WHERE id=?", (c1a, c1b))
e1a = mk("WALK PE PHARMA", "PE-1", 1600); e1b = mk("WALK PE PHARMA", "PE-1", 1612)
db.execute("UPDATE bills SET status='rejected', dup_of=?, dup_flag='yes', dup_why='S441 sure: supplier + bill-number tail + amount within 2%', "
           "reject_reason='duplicate of x', approved_by='server (S441 double-scan rule)', approved_at='2031-03-12 18:30' WHERE id=?", (e1a, e1b))
db.execute("INSERT INTO bill_audit(bill_id, at, who, action, detail) VALUES(?,?,?,?,?)", (e1b, "2031-03-13 10:00", "Walk Shavez", "desk_dup_same", "{}"))
o1a = mk("WALK PO PHARMA", "PO-1", 700); o1b = mk("WALK PO PHARMA", "PO-1", 700)
S._ask(db, o1b, "twin", o1a, "near: made before the kit")
db.commit()
CHG = (q1b, m1b, s1b, s1a, c1b, o1b, e1b)


def snap():
    return [tuple(row(i)) for i in CHG] + [tuple(x) for x in db.execute("SELECT * FROM scan_question ORDER BY id")]


before = snap()
nq0 = db.execute("SELECT COUNT(*) FROM bill_audit").fetchone()[0]
rc = safe(getattr(S, 's1101_pass', None), db, apply=False, days=36500)
ck("P01 --check lists what it would do and writes nothing",
   lambda: snap() == before and db.execute("SELECT COUNT(*) FROM bill_audit").fetchone()[0] == nq0
   and row(q1b)["stamp_no"] in rc["questions_two"] and row(s1b)["stamp_no"] in rc["restored"], lambda: rc)
ra = safe(getattr(S, 's1101_pass', None), db, apply=True, days=36500)
ck("P02 apply: an open question the rule calls two papers is answered 'different'", lambda: q_of(q1b)["answer"] == "different",
   lambda: dict(q_of(q1b)))
ck("P03 apply: an amber the rule calls two papers is cleared", lambda: row(m1b)["dup_flag"] == "no", lambda: (row(m1b)["dup_flag"], row(m1b)["dup_why"]))
ck("P04 apply: the server's own set-aside of a corrected re-issue is put back (pharmacy: captured), the pair recorded as two",
   lambda: row(s1b)["status"] == "captured" and row(s1b)["dup_of"] is None and row(s1b)["stamp_no"] in ra["restored_pharmacy"]
   and db.execute("SELECT answer FROM scan_question WHERE bill_id=? AND cand_id=?", (s1b, s1a)).fetchone()[0] == "different",
   lambda: (row(s1b)["status"], ra))
ck("P05 apply: a checker's own Duplicate tap stays, named", lambda: row(c1b)["status"] == "rejected" and row(c1b)["stamp_no"] in ra["person_kept"],
   lambda: (row(c1b)["status"], ra["person_kept"]))
ck("P06 apply: a question the rule calls ONE paper is left open (the pass sets nothing new aside)",
   lambda: q_of(o1b)["answer"] is None and row(o1b)["status"] == "captured" and row(o1b)["stamp_no"] in ra["questions_one"], lambda: ra)
ck("P12 apply: a server set-aside a person confirmed on the desk ('same') stays, named",
   lambda: row(e1b)["status"] == "rejected" and row(e1b)["stamp_no"] in ra["person_kept"], lambda: (row(e1b)["status"], ra["person_kept"]))
ck("P07 apply: the person's 'same' of C16 stays", lambda: row(k2)["status"] == "rejected" and row(k2)["stamp_no"] in ra["person_kept"], lambda: ra)
ra2 = safe(getattr(S, 's1101_pass', None), db, apply=True, days=36500)
ck("P08 apply a second time changes nothing", lambda: not ra2["questions_two"] and not ra2["ambers_cleared"] and not ra2["restored"], lambda: ra2)
ck("P09 the question rows keep their shape: Scan ka kaam (open_questions) reads them, the answered ones gone",
   lambda: all(o["q"] != q_of(q1b)["id"] for o in S.open_questions(db, days=36500)) and any(o["q"] == q_of(o1b)["id"] for o in S.open_questions(db, days=36500)),
   lambda: S.open_questions(db, days=36500)[:3])
u1a = mk("WALK PU PHARMA", "PU-1", 900); u1b = mk("WALK PU PHARMA", "PU-7", 900)
S._ask(db, u1b, "twin", u1a, "near: an old question")
db.commit()
S.settle_differing_s826(db)
db.commit()
ck("P10 after the pass, the server's settle reads the rule: a question of two papers is answered by itself",
   lambda: q_of(u1b)["answer"] == "different" and "S1101" in (q_of(u1b)["answered_by"] or ""), lambda: dict(q_of(u1b)))
nu = safe(getattr(S, 's1101_undo', None), db)
ck("P11 undo: every change put back as it was", lambda: [x for x in snap()[:len(CHG)]] == before[:len(CHG)] and q_of(q1b)["answer"] is None
   and db.execute("SELECT COUNT(*) FROM scan_question WHERE detail='S1101 restore'").fetchone()[0] == 0, lambda: (nu, snap()[:len(CHG)], before[:len(CHG)]))

reds = [k for k, v in RES.items() if not v]
if EXPECT_RED:
    must = [k for k in RES if k not in GREEN_BOTH]
    red_must = [k for k in must if not RES[k]]
    both_bad = [k for k in GREEN_BOTH if k in RES and not RES[k]]
    if len(red_must) >= 30 and not both_bad:
        print("CONTROL: %d went red as they must" % len(red_must))
        sys.exit(0)
    print("CONTROL FAILED: red %s, green-both red %s" % (red_must, both_bad))
    sys.exit(1)
print("WALK: %d green, %d red" % (len(RES) - len(reds), len(reds)))
sys.exit(0 if not reds else 1)

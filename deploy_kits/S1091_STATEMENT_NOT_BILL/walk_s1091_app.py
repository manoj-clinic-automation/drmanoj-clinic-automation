#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1091_app.py -- S1091_STATEMENT_NOT_BILL on the REAL scan app: the app folder and the shared folder copied into a scratch folder,
with the given asset_register.py / claude_reader.py / scan_checks_s441.py (TO -- or the live files for the control), on a fresh database
the app makes itself. Made-up rows only (dated 2031, made-up dealers); the reader's answer is made up in the process (nothing leaves it).
The scratch is removed.

    python3 -B walk_s1091_app.py --live <the app folder> --shared <the shared folder> --files <folder holding the files to test> [--expect-red]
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
GREEN_BOTH = ("A0", "W17", "N1", "N2", "N3", "N4")

if "--inner" not in ARGS:
    work = tempfile.mkdtemp(prefix="s1091app_")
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
            if "S1091" in l or "NOT mounted" in l or "Traceback" in l:
                print("  stderr: " + l[:200])
        if r.returncode not in (0, 1) or os.environ.get("S1091_WALK_DEBUG"):
            print(r.stderr[-3000:])
        bad = [l for l in r.stderr.splitlines() if re.search(r"S1091 (start settle failed|clear|triple)", l)]
        if bad and r.returncode == 0 and not EXPECT_RED:
            print("RED   R1 the app wrote an S1091 failure: " + bad[0][:200])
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
cr = sys.modules.get("claude_reader") or __import__("claude_reader")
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


def mk(vendor, no, amt, kind="Pharmacy", dk=None, date="2031-02-10", lane="pharmacy", status="captured", at="2031-03-12 18:00:00", **kw):
    N[0] += 1
    cur = db.execute("INSERT INTO bills(kind, vendor, bill_no, bill_date, total_amount, status, lane, doc_kind, created_at, submitted_at, "
                     "stamp_no, ocr_status, source_stored) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                     (kind, vendor, no, date, amt, status, lane, dk, at, at, "B-%05d" % (91000 + N[0]), "read", "walk1091_%d.pdf" % N[0]))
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


def amber(i, cand, why="image (a re-scan of the same paper? 5 bits)"):
    db.execute("UPDATE bills SET dup_flag='maybe', dup_cand=?, dup_why=? WHERE id=?", (cand, why, i))
    db.commit()


# ---- the 03-Dec shapes (made-up dealers) ----------------------------------------------------------------------------------------
# W01 a one-bill month: the statement and the month's only bill -- same dealer, same total; the S441 pass asks nothing
b1 = mk("WALK DAANS PHARMA", "A000243", 5377, date="2031-02-10")
s1 = stmt("WALK DAANS PHARMA", 5377)
S.run_pass(db, only=s1, now=NOW)
ck("W01 a statement and its month's only bill: no 'same paper?' question, not set aside",
   lambda: q_of(s1) is None and row(s1)["status"] != "rejected", lambda: (dict(q_of(s1)) if q_of(s1) else None, row(s1)["status"]))

# W02 a question already open (made before the kit): reception answers 'same' -> both kept, answered 'different'
b2 = mk("WALK SINGH AGENCIES", "T005681", 1292, date="2031-02-26")
s2 = stmt("WALK SINGH AGENCIES", 1292)
S._ask(db, s2, "twin", b2, "near: made before the kit")
db.commit()
qid2 = q_of(s2)["id"]
S.answer(db, qid2, "same", "Walk Reception")
ck("W02 'same' on a statement vs a bill: both kept, the answer reads 'different'",
   lambda: row(s2)["status"] != "rejected" and row(b2)["status"] != "rejected" and q_of(s2)["answer"] == "different",
   lambda: (row(s2)["status"], row(b2)["status"], q_of(s2)["answer"]))

# W03 S409's triple near-miss (vendor + amount, number unread): a statement vs a bill -> no amber
b3 = mk("WALK DAANS PHARMA", "A000217", 8603, date="2031-01-12", at="2031-01-12 18:00:00")
s3 = stmt("WALK DAANS PHARMA", 8603, month="2031-01")
ar._dup_after_ocr(db, s3)
db.commit()
ck("W03 S409's vendor+amount near-miss: a statement is no second scan of a bill",
   lambda: (row(s3)["dup_flag"] or "") != "maybe", lambda: (row(s3)["dup_flag"], row(s3)["dup_why"]))

# W04 an image amber, statement vs bill -> cleared after the reading
b4 = mk("WALK MANN PHARMA", "A000516", 2495)
s4 = stmt("WALK SHIVA FORMULATIONS", 50851)
amber(s4, b4)
ar._dup_after_ocr(db, s4)
db.commit()
ck("W04 an image look-alike, statement vs bill: the amber clears itself",
   lambda: row(s4)["dup_flag"] == "no" and "S1091" in (row(s4)["dup_why"] or ""), lambda: (row(s4)["dup_flag"], row(s4)["dup_why"]))

# W05 two statements of one dealer, two months -> cleared
s5a = stmt("WALK DEEP PHARMA", 32114, month="2031-01")
s5b = stmt("WALK DEEP PHARMA", 30213, month="2031-02")
amber(s5b, s5a)
ar._dup_after_ocr(db, s5b)
db.commit()
ck("W05 two statements of one dealer, two months: the amber clears itself", lambda: row(s5b)["dup_flag"] == "no",
   lambda: (row(s5b)["dup_flag"], row(s5b)["dup_why"]))

# W06 two statements, one dealer, the month unread on one, two amounts -> cleared ('two amounts')
s6a = mk("WALK RADH MEDICAL", None, 4038, kind="Summary", dk="summary", date=None)
s6b = stmt("WALK RADH MEDICAL", 3163)
amber(s6b, s6a)
ar._dup_after_ocr(db, s6b)
db.commit()
ck("W06 two statements of one dealer, two amounts: the amber clears itself", lambda: row(s6b)["dup_flag"] == "no",
   lambda: (row(s6b)["dup_flag"], row(s6b)["dup_why"]))

# W07 a bill's amber waits on a statement not yet read; the statement's reading clears it
s7 = stmt("WALK AA PHARMACEUTICALS", 9876)
b7 = mk("WALK BASS PHARMA DISTRIBUTORS", "A019995", 2032)
amber(b7, s7)
ar._dup_after_ocr(db, s7)
db.commit()
ck("W07 a bill's amber waiting on a statement clears when the statement is read", lambda: row(b7)["dup_flag"] == "no",
   lambda: (row(b7)["dup_flag"], row(b7)["dup_why"]))

# W08 a return slip (stock voucher) vs a statement -> cleared
v8 = mk(None, "R-0003", None, kind="Stock voucher", dk="stock_voucher")
s8 = stmt("WALK DEEP PHARMA", 32114, month="2031-01")
amber(v8, s8)
ar._dup_after_ocr(db, v8)
db.commit()
ck("W08 a return slip vs a statement: the amber clears itself", lambda: row(v8)["dup_flag"] == "no",
   lambda: (row(v8)["dup_flag"], row(v8)["dup_why"]))

# W09 the start settle: the 03-Dec set-aside (a person's 'same' on a question), an open question, an old amber -> put right
b9 = mk("WALK GUP AGENCIES", "G-77", 4100)
s9 = stmt("WALK GUP AGENCIES", 4100)
db.execute("UPDATE bills SET status='rejected', dup_of=?, dup_flag='yes', dup_why='S441 person: the same paper (Walk Reception)', "
           "reject_reason='duplicate of x', approved_by='server (S441 double-scan rule)', approved_at='2031-03-12 18:12:22' WHERE id=?", (b9, s9))
db.execute("INSERT INTO scan_question(bill_id, kind, cand_id, detail, asked_at, answer, answered_by, answered_at) VALUES(?,?,?,?,?,?,?,?)",
           (s9, "twin", b9, "near", "2031-03-12 18:01:00", "same", "Walk Reception", "2031-03-12 18:12:22"))
b9q = mk("WALK KED PHARMACEUTICAL", "A000211", 5360)
s9q = stmt("WALK KED PHARMACEUTICAL", 5360)
S._ask(db, s9q, "twin", b9q, "near: open")
b9a = mk("WALK YOG AGENCIES", "T021838", 3822)
s9a = stmt("WALK ESSK AGENCIES", 9281)
amber(s9a, b9a)
b9c = mk("WALK LKD HOUSE", "RT-1", 3242)
s9c = stmt("WALK LKD HOUSE", 3242)
db.execute("UPDATE bills SET status='rejected', dup_of=?, dup_flag='yes', dup_why='checker', approved_by='server (duplicate guard)' WHERE id=?", (b9c, s9c))
db.commit()
has = hasattr(S, "s1091_settle")
r9 = S.s1091_settle(db, who="walk (S1091 settle)") if has else None
ck("W09 the settle: the statement set aside by a 'same' answer is put back, filed, the pair recorded as two papers",
   lambda: row(s9)["status"] == "captured" and row(s9)["dup_of"] is None and row(b9)["dup_flag"] == "no" and q_of(s9)["answer"] == "different",
   lambda: (row(s9)["status"], row(s9)["dup_of"], q_of(s9)["answer"] if q_of(s9) else None))
ck("W10 the settle: an open question statement vs bill is answered 'different'", lambda: q_of(s9q)["answer"] == "different",
   lambda: q_of(s9q)["answer"])
ck("W11 the settle: an old amber between two kinds of paper clears", lambda: row(s9a)["dup_flag"] == "no", lambda: row(s9a)["dup_flag"])
ck("W12 the settle: a checker's own Duplicate tap stays, counted", lambda: row(s9c)["status"] == "rejected" and r9["kept_checker"] == 1,
   lambda: (row(s9c)["status"], r9))
r9b = S.s1091_settle(db, who="walk (S1091 settle)") if has else None
ck("W13 the settle a second time changes nothing", lambda: r9b == dict(questions=0, ambers=0, restored=0, kept_checker=1), lambda: r9b)
ck("W14 the settle writes its audit lines", lambda: db.execute("SELECT COUNT(*) FROM bill_audit WHERE action='restore_s1091'").fetchone()[0] == 1,
   lambda: db.execute("SELECT COUNT(*) FROM bill_audit WHERE action='restore_s1091'").fetchone()[0])

# W15-W17 a dealer name with no name of its own
RAW = {"is_summary": True, "dealer": "DRUG DEAL BAREILLY", "period_from": "2031-02-01", "period_to": "2031-02-28", "as_on": None,
       "continued": False, "lines": [{"kind": "bill", "no": "RT-1", "date": "2031-02-03", "amount": 3242}], "total_bills": 7700,
       "closing": 7700, "opening": None, "handwritten": False}
o15 = cr.clean_summary(dict(RAW))
ck("W15 a statement read as 'DRUG DEAL BAREILLY': dealer not read, the words kept", lambda: o15["dealer"] is None and o15.get("dealer_as_read") == "DRUG DEAL BAREILLY",
   lambda: (o15.get("dealer"), o15.get("dealer_as_read")))
NAMES = ["DAANSHI PHARMA", "SINGHAL AGENCIES", "L.K. DRUG HOUSE", "A.A. PHARMACEUTICALS", "ESS KAY AGENCIES EXTN", "SHIVAAZ FORMULATIONS BAREILLY",
         "RADHA MEDICAL & SCIENTIFIC", "DEEPAM PHARMA", "BASS PHARMA DISTRIBUTORS PVT LTD", "YOGENDRA AGENCIES.", "MANNAT PHARMA",
         "KEDAR PHARMACEUTICAL", "JANTA PHARMACEUTICALS", "DRUG DEAL BAREILLY", "WHOLESALE DRUG DEALERS", "MEDICAL AGENCIES", "", "M/S GUPTA MEDICOS"]
ck("W16 the reader and the checks agree on every name; the real dealers keep their names",
   lambda: all(S.s1091_no_name(n) == cr.s1091_no_name(n) for n in NAMES)
   and [n for n in NAMES if S.s1091_no_name(n)] == ["DRUG DEAL BAREILLY", "WHOLESALE DRUG DEALERS", "MEDICAL AGENCIES"],
   lambda: [(n, S.s1091_no_name(n), cr.s1091_no_name(n)) for n in NAMES])
SANJ_D = dict(RAW, dealer="SANJEEVNI MEDICOS")
ck("W17 the buyer's name still dropped as before (S754)", lambda: cr.clean_summary(SANJ_D)["dealer"] is None and cr.clean_summary(SANJ_D).get("dealer_was_buyer"))

# W18 Approve's own triple (approved bills only): a statement vs an approved bill of the same dealer and amount is no 'already approved'
b18 = mk("WALK APPR PHARMA", "AP-1", 1500, status="approved")
s18 = stmt("WALK APPR PHARMA", 1500)
ck("W18 Approve's triple passes over an approved bill of another kind", lambda: ar._dup_by_triple(db, s18, approved_only=True) == (None, None),
   lambda: [dict(x) if x else None for x in ar._dup_by_triple(db, s18, approved_only=True)])

# ---- the negative controls: what must stay as it was -----------------------------------------------------------------------------
n1a = mk("WALK TRUE PHARMA", "TP-55", 2200)
n1b = mk("WALK TRUE PHARMA", "TP-55", 2200)
ar._dup_after_ocr(db, n1b)
db.commit()
ck("N1 a true second scan of a bill (same dealer, number, amount) is still set aside", lambda: row(n1b)["status"] == "rejected" and row(n1b)["dup_of"] == n1a,
   lambda: (row(n1b)["status"], row(n1b)["dup_of"]))
n2a = mk("WALK FORM PHARMA", "FP-1", 900)
n2b = mk("WALK FORM PHARMA", None, 900)
amber(n2b, n2a)
ar._dup_after_ocr(db, n2b)
db.commit()
ck("N2 a bill's look-alike of the same dealer and amount, number unread: the amber stays for a person", lambda: row(n2b)["dup_flag"] == "maybe",
   lambda: (row(n2b)["dup_flag"], row(n2b)["dup_why"]))
n3a = stmt("WALK TWIN STMT", 6100)
n3b = stmt("WALK TWIN STMT", 6100)
S.run_pass(db, only=n3b, now=NOW)
ck("N3 the same statement scanned twice (one dealer, one month, one total) is still asked about",
   lambda: q_of(n3b) is not None and q_of(n3b)["cand_id"] == n3a, lambda: dict(q_of(n3b)) if q_of(n3b) else None)
o4 = cr.clean_summary(dict(RAW, dealer="L.K. DRUG HOUSE"))
ck("N4 a real dealer's name is kept", lambda: o4["dealer"] == "L.K. DRUG HOUSE")

reds = [k for k, v in RES.items() if not v]
if EXPECT_RED:
    must = [k for k in RES if k not in GREEN_BOTH]
    red_must = [k for k in must if not RES[k]]
    both_bad = [k for k in GREEN_BOTH if k in RES and not RES[k]]
    if len(red_must) >= 12 and not both_bad:
        print("CONTROL: %d went red as they must" % len(red_must))
        sys.exit(0)
    print("CONTROL FAILED: red %s, green-both red %s" % (red_must, both_bad))
    sys.exit(1)
print("WALK: %d green, %d red" % (len(RES) - len(reds), len(reds)))
sys.exit(0 if not reds else 1)

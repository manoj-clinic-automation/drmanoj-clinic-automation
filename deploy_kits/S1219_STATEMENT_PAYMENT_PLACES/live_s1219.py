#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""live_s1219.py -- S1219 on the LIVE SHAPE: the live app folder with the kit's supplier_statement.py, on a COPY of the live assets.db
(sqlite backup, in a scratch folder on the box; removed after). The data step is run on the COPY (never the live database), twice;
then the statement and the supplier's ledger are drawn from it. Prints paper stamps, machine names and amounts only -- no patient
detail. The last line starts 'LIVE: ' (or 'LIVE FAILED: ').

    python3 -B live_s1219.py --live <the app folder> --shared <the shared folder> --files <folder holding the kit's file> --db <assets.db> [--fin <finance.db>] [--any]
    (--any: the rehearsal's made-up database has no statement -- its payment is not required there)
"""
import os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]
TWO = ("supplier_statement.py",)


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


if "--inner" not in ARGS:
    LIVE, FILES, SRC = opt("--live", "/root/assetapp"), opt("--files"), opt("--db")
    work = tempfile.mkdtemp(prefix="s1219live_")
    try:
        os.chmod(work, 0o700)
        app = os.path.join(work, "app")
        os.makedirs(app)
        for f in os.listdir(LIVE):
            p = os.path.join(LIVE, f)
            if os.path.isfile(p) and re.fullmatch(r"[A-Za-z0-9_]+\.(py|js|json)", f):
                shutil.copy(p, os.path.join(app, f))
        for f in TWO:
            shutil.copy(os.path.join(FILES, f), os.path.join(app, f))
        SHARED = opt("--shared")
        if SHARED:
            shutil.copytree(SHARED, os.path.join(work, "shared"), ignore=shutil.ignore_patterns("*.pyc", "__pycache__"))
        for d in ("uploads", "key", "fin"):
            os.makedirs(os.path.join(work, d))
        open(os.path.join(work, "key", "anthropic.key"), "w").write("made-up-walk-key\n")
        s = sqlite3.connect("file:%s?mode=ro" % SRC, uri=True, timeout=30)
        d = sqlite3.connect(os.path.join(work, "assets.db"))
        s.backup(d)
        d.close()
        s.close()
        env = dict(os.environ, ASSETS_DB=os.path.join(work, "assets.db"), ASSETS_UPLOADS=os.path.join(work, "uploads"),
                   SHARED_LIB_DIR=os.path.join(work, "shared" if SHARED else "noshared"),
                   SCANAPP_ANTHROPIC_KEY_FILE=os.path.join(work, "key", "anthropic.key"),
                   SCANAPP_ANTHROPIC_URL="https://made-up.invalid/v1", CLINIC_PORTAL_DIR=os.path.join(work, "noportal"),
                   FINANCE_LOCAL_URL="http://127.0.0.1:9", FINANCE_RENEWALS_STATE=os.path.join(work, "fin", "renewals_state.json"),
                   READER_WATCH_STATE=os.path.join(work, "rw_state.json"), READER_WATCH_STUB=os.path.join(work, "rw_sent.jsonl"),
                   READER_WATCH_ALL_OFF=os.path.join(work, "_off", "ALL_OFF"),
                   FINANCE_DB_FOR_STOCK=opt("--fin", "/root/finance/finance.db"), FINANCE_DB_FOR_SCANS=opt("--fin", "/root/finance/finance.db"))
        for k in ("SARVAM_API_KEY", "ANTHROPIC_API_KEY"):
            env.pop(k, None)
        r = subprocess.run([sys.executable, "-B", os.path.abspath(__file__), "--inner", app, work] + ARGS, env=env, cwd=work,
                           capture_output=True, text=True, timeout=600)
        sys.stdout.write(r.stdout)
        if r.returncode != 0 and "LIVE FAILED" not in r.stdout:
            print("LIVE FAILED: " + (r.stderr.strip().splitlines() or ["(no message)"])[-1][:200])
        sys.exit(r.returncode)
    finally:
        shutil.rmtree(work, ignore_errors=True)

APPD = ARGS[ARGS.index("--inner") + 1]

APPD = ARGS[ARGS.index("--inner") + 1]
_me = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") not in (_me, os.path.abspath("."))]
sys.path.insert(0, APPD)
import asset_register as ar                                          # noqa: E402
SS = sys.modules.get("supplier_statement")
if SS is None or not SS.MOUNTED or getattr(SS, "VERSION_S1219", "") != "S1219":
    print("LIVE FAILED: supplier_statement.py S1219 did not mount on the copy")
    sys.exit(1)
sys.path.insert(0, _me)
import data_s1219                                                    # noqa: E402
rep, why = data_s1219.run(ar)
if rep is None:
    print("LIVE FAILED: the data step on the copy: " + why)
    sys.exit(1)
for line in rep:
    print("  data: " + line)
rep2, _w = data_s1219.run(ar)
if rep2 is None or data_s1219.changes(rep2):
    print("LIVE FAILED: a second run on the copy changed something: %s" % (rep2,))
    sys.exit(1)
dbp = os.environ["ASSETS_DB"]
db = sqlite3.connect(dbp, timeout=20)
db.row_factory = sqlite3.Row
pays = db.execute("SELECT COUNT(*) FROM stmt_pay WHERE voided_at=''").fetchone()[0]
carried = db.execute("SELECT COUNT(*) FROM stmt_pay WHERE voided_at='' AND paper_payment_id IS NOT NULL").fetchone()[0]
if pays != carried and "--any" not in ARGS:
    print("LIVE FAILED: %d of %d statement payments are not the paper's own on the copy -- %s" % (pays - carried, pays, "; ".join(l for l in rep if "NOT" in l)))
    sys.exit(1)
db.execute("INSERT INTO users(username, display_name, role, password_hash, active) VALUES('live_own_s1219','Live check','owner','x',1)")
db.commit()
epoch = (db.execute("SELECT value FROM settings WHERE key='auth_epoch'").fetchone() or [""])[0]
c = ar.app.test_client()
with c.session_transaction() as ss_:
    ss_["uid"] = db.execute("SELECT id FROM users WHERE username='live_own_s1219'").fetchone()[0]
    ss_["epoch"] = epoch


def T(h):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h)).replace("&amp;", "&")


paths = [("/", 'data-tile="comp"'), ("/computers", "Computers — PCs, laptops, printers"), ("/statements", "Supplier statements")]
sids = [r[0] for r in db.execute("SELECT id FROM stmt_paper ORDER BY id")]
for sid in sids:
    paths += [("/statements/%d" % sid, "— statement"), ("/statements/supplier/%d" % sid, "every paper and payment"), ("/statements/%d/pay" % sid, "Payment —")]
pages = {}
for path, word in paths:
    r = c.get(path)
    P = r.get_data(as_text=True)
    if r.status_code != 200 or word not in P:
        print("LIVE FAILED: %s on the copy: %s%s" % (path, r.status_code, "" if word in P else ", '%s' not drawn" % word))
        sys.exit(1)
    pages[path] = P
HIS = "Clinic R&M Rs 3,050 . NK R&M Rs 2,650 . NK new Rs 4,200 . Sanjeevni new Rs 450"
summary = "no statement"
for sid in sids:
    S = T(pages["/statements/%d" % sid])
    st = db.execute("SELECT b.stamp_no FROM stmt_paper s JOIN bills b ON b.id=s.bill_id WHERE s.id=?", (sid,)).fetchone()
    stamp = st[0] if st else "#%d" % sid
    i = S.find("Payment")
    print("  statement %s: %s" % (stamp, S[i:i + 150].strip()))
    closing = "— nothing due" in S
    print("  statement %s: closing line -- %s" % (stamp, "paid, nothing due" if closing else "due (not paid on the paper)"))
    k = S.find("Where the money went")
    places = S[k + len("Where the money went — your view only"):S.find("Replaced =", k)].strip() if k >= 0 else "(no tap yet)"
    print("  statement %s: where the money went -- %s" % (stamp, places))
    print("  statement %s: his figures 20:5x -- %s" % (stamp, "MATCH" if places.replace(" ", "") == HIS.replace(" . ", "").replace(" ", "") else "differ (his: %s)" % HIS))
    L = T(pages["/statements/supplier/%d" % sid])
    bal = "nothing due" if "Nothing due" in L else L[L.find("Balance due"):L.find("Balance due") + 30]
    print("  ledger %s: %s" % (stamp, bal))
    b = db.execute("SELECT b.doc_kind, b.lane, b.challan_state FROM stmt_paper s JOIN bills b ON b.id=s.bill_id WHERE s.id=?", (sid,)).fetchone()
    summary = "%s %s . %s . the paper a %s on %s . ledger %s" % (stamp, "paid, nothing due" if closing else "NOT shown paid", "%d of %d payments the paper's own" % (carried, pays),
                                                               b["doc_kind"] or "bill", b["lane"] or "?", bal)
print("LIVE: %s . pages 200" % summary)

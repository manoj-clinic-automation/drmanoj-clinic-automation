#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""live_s1218.py -- S1218_SUPPLIER_STATEMENT on the LIVE SHAPE: the live app folder with the kit's two files, on a COPY of the live
assets.db (sqlite backup, in a scratch folder on the box; removed after). The data step is run on the COPY (never the live database);
then the owner's statement, Computers page and home are drawn from it. Prints machine names, the supplier's bill numbers and counts
only -- no patient detail. The last line starts 'LIVE: ' (or 'LIVE FAILED: ').

    python3 -B live_s1218.py --live <the app folder> --shared <the shared folder> --files <folder holding the kit's files> --db <assets.db> [--fin <finance.db>] [--any]
    (--any: the rehearsal's made-up database has no B-0432 -- the statement is not required there)
"""
import os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]
TWO = ("scanapp_home.py", "supplier_statement.py")


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


if "--inner" not in ARGS:
    LIVE, FILES, SRC = opt("--live", "/root/assetapp"), opt("--files"), opt("--db")
    work = tempfile.mkdtemp(prefix="s1218live_")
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
_me = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") not in (_me, os.path.abspath("."))]
sys.path.insert(0, APPD)
import asset_register as ar                                          # noqa: E402
SS = sys.modules.get("supplier_statement")
if SS is None or not SS.MOUNTED:
    print("LIVE FAILED: supplier_statement.py S1218 did not mount on the copy")
    sys.exit(1)
sys.path.insert(0, _me)
import data_s1218                                                    # noqa: E402
rep, why = data_s1218.run(ar)
if rep is None:
    print("LIVE FAILED: the data step on the copy: " + why)
    sys.exit(1)
for line in rep:
    print("  data: " + line)
made = any(l.startswith("statement B-0432: made") or l.startswith("statement B-0432: already") for l in rep)
if not made and "--any" not in ARGS:
    print("LIVE FAILED: the statement was not made on the copy -- " + rep[-1])
    sys.exit(1)
rep2, _w = data_s1218.run(ar)
if rep2 is None or not rep2[0].startswith("machines: 0 added"):
    print("LIVE FAILED: a second run on the copy changed something: %s" % (rep2,))
    sys.exit(1)
dbp = os.environ["ASSETS_DB"]
db = sqlite3.connect(dbp, timeout=20)
db.row_factory = sqlite3.Row
db.execute("INSERT INTO users(username, display_name, role, password_hash, active) VALUES('live_own_s1218','Live check','owner','x',1)")
db.commit()
epoch = (db.execute("SELECT value FROM settings WHERE key='auth_epoch'").fetchone() or [""])[0]
c = ar.app.test_client()
with c.session_transaction() as ss_:
    ss_["uid"] = db.execute("SELECT id FROM users WHERE username='live_own_s1218'").fetchone()[0]
    ss_["epoch"] = epoch
sid = db.execute("SELECT id FROM stmt_paper ORDER BY id LIMIT 1").fetchone()
paths = [("/", 'data-tile="comp"'), ("/computers", "Computers — PCs, laptops, printers"), ("/statements", "Supplier statements")]
if sid:
    paths.append(("/statements/%d" % sid[0], "— statement"))
    paths.append(("/statements/%d/pay" % sid[0], "Payment —"))
pages = {}
for path, word in paths:
    r = c.get(path)
    P = r.get_data(as_text=True)
    if r.status_code != 200 or word not in P:
        print("LIVE FAILED: %s on the copy: %s%s" % (path, r.status_code, "" if word in P else ", '%s' not drawn" % word))
        sys.exit(1)
    pages[path] = P


def T(h):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h)).replace("&amp;", "&")


H = pages["/"]
i = H.rfind("<a", 0, max(H.find('data-tile="comp"'), 0))
print("  home: the 7th tile -- " + T(H[i:H.find("</a>", i)]).strip()[:120])
mach = [r["short"] for r in db.execute("SELECT short FROM it_machine ORDER BY sort, id")]
print("  computers: %d machines -- %s" % (len(mach), ", ".join(mach)))
if sid:
    S = T(pages["/statements/%d" % sid[0]])
    vchs = re.findall(r"BLC/26-27/\d+", S)
    print("  statement: %s" % S[S.find("— statement"):S.find("— statement") + 160])
    print("  statement lines: %d bill lines (%s)" % (len(vchs), ", ".join(sorted(set(vchs)))))
mz = any(l.startswith("manojz: the register") or l.startswith("manojz: already") for l in rep)
print("LIVE: %d machines on the list . manojz %s . %s . pages 200" % (len(mach), "mapped" if mz else "NOT mapped",
                                                                     next((l for l in rep if l.startswith("statement")), "no statement")))

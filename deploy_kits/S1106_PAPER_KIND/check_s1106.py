#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_s1106.py -- kit S1106_PAPER_KIND: what its heal WOULD do, on a COPY of the live database, with the kit's files, in a scratch
folder (the app imported there; the live database read once, never written; nothing leaves the process).
    python3 -B check_s1106.py --live <app folder> --shared <shared folder> --files <kit folder> --db <assets.db> --fin <finance.db> [--apply-copy]
Prints one line: the estimates it would mark and the summaries it would read again (stamps only)."""
import os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


if "--inner" not in ARGS:
    work = tempfile.mkdtemp(prefix="s1106chk_")
    try:
        app, sh = os.path.join(work, "app"), os.path.join(work, "sh")
        os.makedirs(app)
        for f in os.listdir(opt("--live")):
            p = os.path.join(opt("--live"), f)
            if os.path.isfile(p) and re.fullmatch(r"[A-Za-z0-9_]+\.(py|js|json)", f):
                shutil.copy(p, os.path.join(app, f))
        for f in ("asset_register.py", "sorting_desk.py"):
            shutil.copy(os.path.join(opt("--files"), f), os.path.join(app, f))
        shutil.copytree(opt("--shared"), sh, ignore=shutil.ignore_patterns("*.pyc", "__pycache__", "*.bak_*"))
        shutil.copy(os.path.join(opt("--files"), "scan_checks_s441.py"), os.path.join(sh, "scan_checks_s441.py"))
        os.makedirs(os.path.join(work, "up"))
        s = sqlite3.connect("file:%s?mode=ro" % opt("--db"), uri=True, timeout=10)
        d = sqlite3.connect(os.path.join(work, "copy.db"))
        s.backup(d); s.close(); d.close()
        env = dict(os.environ, ASSETS_DB=os.path.join(work, "copy.db"), ASSETS_UPLOADS=os.path.join(work, "up"), SHARED_LIB_DIR=sh,
                   SCANAPP_ANTHROPIC_URL="https://made-up.invalid/v1", SCANAPP_ANTHROPIC_KEY_FILE=os.path.join(work, "nokey"),
                   CLINIC_PORTAL_DIR=os.path.join(work, "noportal"), FINANCE_LOCAL_URL="http://127.0.0.1:9", FINANCE_DB_FOR_SCANS=opt("--fin"),
                   READER_WATCH_STATE=os.path.join(work, "rw.json"), READER_WATCH_STUB=os.path.join(work, "rw.jsonl"),
                   READER_WATCH_ALL_OFF=os.path.join(work, "_off", "ALL_OFF"))
        for k in ("SARVAM_API_KEY", "ANTHROPIC_API_KEY"):
            env.pop(k, None)
        r = subprocess.run([sys.executable, "-B", "-W", "ignore", os.path.abspath(__file__), "--inner", app] + ARGS, env=env, cwd=work,
                           capture_output=True, text=True, timeout=300)
        out = [l for l in r.stdout.splitlines() if l.startswith("S1106 ")]
        print(out[-1] if out else "S1106 CHECK FAILED (%s)" % (r.stderr.strip().splitlines() or ["no output"])[-1][:160])
    finally:
        shutil.rmtree(work, ignore_errors=True)
    sys.exit(0)

sys.path.insert(0, ARGS[ARGS.index("--inner") + 1])
import asset_register as ar                                          # noqa: E402
ar.CLAUDE._post = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("no network in the check"))
db = sqlite3.connect(ar.DB_PATH)
ph0 = {r[0]: r[1] for r in db.execute("SELECT id, kind FROM bills WHERE lane='pharmacy'")}
h = ar.s1106_heal(apply=False)
moved = 0
if "--apply-copy" in ARGS:
    ar.s1106_heal(apply=True, recognise=False)                       # estimates only (no re-reading on a copy)
    ph1 = {r[0]: r[1] for r in db.execute("SELECT id, kind FROM bills WHERE lane='pharmacy'")}
    moved = len([k for k in ph0 if ph1.get(k) != ph0[k]])
    est_ph = 0
    for s_ in h["estimates"]:
        r_ = db.execute("SELECT lane FROM bills WHERE stamp_no=? OR ('#' || id)=?", (s_, s_)).fetchone()
        est_ph += 1 if (r_ and r_[0] == "pharmacy") else 0
    if moved != est_ph:
        print("S1106 CHECK FAILED (pharmacy rows re-kinded %d, estimates on the pharmacy lane %d)" % (moved, est_ph))
        sys.exit(0)
print("S1106 check: estimates to mark %d (%s) . summaries to read again %d (%s)%s" % (
    len(h["estimates"]), " ".join(h["estimates"]) or "-", len(h["summaries"]), " ".join(h["summaries"]) or "-",
    (" . pharmacy rows re-kinded on the copy %d" % moved) if "--apply-copy" in ARGS else ""))

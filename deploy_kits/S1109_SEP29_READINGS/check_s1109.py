#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_s1109.py -- kit S1109_SEP29_READINGS: the 29-Sep batch's junk lines, B-0086's supplier and B-0100's move -- on a COPY of the live
database, with the kit's asset_register.py, in a scratch folder (the live database read once, never written; nothing leaves the process;
the reader is never called).
    python3 -B check_s1109.py --live <app folder> --shared <shared folder> --files <kit folder> --db <assets.db> --fin <finance.db> [--apply-copy]
Prints the list (lines starting '  - '), then one line 'S1109 check: ...'. --apply-copy also applies on the copy and checks again."""
import os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


if "--inner" not in ARGS:
    work = tempfile.mkdtemp(prefix="s1109chk_")
    try:
        app = os.path.join(work, "app")
        os.makedirs(app)
        for f in os.listdir(opt("--live")):
            p = os.path.join(opt("--live"), f)
            if os.path.isfile(p) and re.fullmatch(r"[A-Za-z0-9_]+\.(py|js|json)", f):
                shutil.copy(p, os.path.join(app, f))
        shutil.copy(os.path.join(opt("--files"), "asset_register.py"), os.path.join(app, "asset_register.py"))
        sh = os.path.join(work, "sh")
        shutil.copytree(opt("--shared"), sh, ignore=shutil.ignore_patterns("*.pyc", "__pycache__", "*.bak_*"))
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
        for l in r.stdout.splitlines():
            if l.startswith("  - "):
                print(l)
        out = [l for l in r.stdout.splitlines() if l.startswith("S1109 ")]
        print(out[-1] if out else "S1109 CHECK FAILED (%s)" % (r.stderr.strip().splitlines() or ["no output"])[-1][:160])
    finally:
        shutil.rmtree(work, ignore_errors=True)
    sys.exit(0)

sys.path.insert(0, ARGS[ARGS.index("--inner") + 1])
import asset_register as ar                                          # noqa: E402
ar.CLAUDE._post = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("no network in the check"))
ar._s550_claude_before_s1109 = lambda *a, **k: None                  # the reader is never called by the check
fin = opt("--fin")
h = ar.s1109_pass("check", fin_db=fin)
for l in h["lines"]:
    print("  - " + l)
tail = ""
if "--apply-copy" in ARGS:
    a = ar.s1109_pass("apply", reread=False, fin_db=fin)
    h2 = ar.s1109_pass("check", fin_db=fin)
    if h2["lines"]:
        print("S1109 CHECK FAILED (after the apply on the copy %d junk line(s) are still there)" % len(h2["lines"]))
        sys.exit(0)
    u = ar.s1109_undo()
    h3 = ar.s1109_pass("check", fin_db=fin)
    if len(h3["lines"]) != len(h["lines"]):
        print("S1109 CHECK FAILED (the undo on the copy brought back %d of %d lines)" % (len(h3["lines"]), len(h["lines"])))
        sys.exit(0)
    tail = " . on the copy: applied (%d change(s)), none left, undone (%d row(s) back)" % (a["changed"], u)
print("S1109 check: the 29-Sep batch %d paper(s) . junk lines %d . B-0086: %s . B-0100: %s%s" % (
    h["batch"], len(h["lines"]), h["gunina"], h["desk"], tail))

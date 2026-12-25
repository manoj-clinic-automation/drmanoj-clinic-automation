#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""nightly_push.py -- kit S1636_NIGHTLY_PUSH (the parent, S779, 25-Dec-2026; the doctor plan's D8 (h)). NEW. Runs on manojz.

WHAT IT DOES. At the end of NIGHTLY.bat (03:10, or the morning catch-up) it reads the five reports the nightly writes in
D:\\Downloads\\_kbtools -- REBUILD, MAINTENANCE, CANON_SUMS, UNREAD_LISTS, PC_STATE_BACKUP -- and sends each one's clock time
and VERDICT line to the server, so the clinic doctor sees a night that went wrong the same morning (check 'nightly',
doctor_core.py). It reads them exactly as day_open.py's section 1 does: the 'when :' line, the 'VERDICT :' line, the file's age.

THE ROAD. The door manojz already posts to after every pull: POST /finance/api/pipeline-status (finance_app.py), with the same
scoped token pipeline_status.py uses, read from the LOCAL token file only (marg_gate.read_token -- read-only, no network to the
medical PC, nothing written there). It is sent as source 'manojz-nightly', so the pull's own heartbeat (source 'manojz') and
every reader of it are untouched. No new door, no new key, no new secret.

RULES. It never changes the nightly's exit code and never fails it: every step is guarded and it always exits 0. It sends
system words only -- report names, times, verdict lines (any run of six or more digits turned into '#'); never a patient
anything. The token is never printed. One line of what happened: NIGHTLY_PUSH_LATEST.txt beside this file.
Off: D:\\Downloads\\_kbtools\\_off\\S1636_PUSH_OFF (any file of that name).

    python nightly_push.py --tools D:\\Downloads\\_kbtools --rc 1 --phase ""      what NIGHTLY.bat runs
    python nightly_push.py --dry-run                                                 gather and PRINT, send nothing
    python nightly_push.py --selftest                                                prove the reading offline
"""
import argparse
import datetime
import json
import os
import re
import sys
import tempfile

VERSION = "S1636.1"
KIT = "S1636_NIGHTLY_PUSH"
REPORTS = ("REBUILD_REPORT_LATEST.txt", "MAINTENANCE_REPORT_LATEST.txt", "CANON_SUMS_LATEST.txt",
           "UNREAD_LISTS_LATEST.txt", "PC_STATE_BACKUP_LATEST.txt")
CORE = REPORTS[:3]
MARGPULL = os.environ.get("S1636_MARGPULL", r"D:\Downloads\margsync\MargPull")
HERE = os.path.dirname(os.path.abspath(__file__))


def clean(s, n=120):
    return re.sub(r"\d{6,}", "#", " ".join(str(s or "").split()))[:n]


def read_report(path, now=None):
    """{when, verdict, missing, age_h} for one report, as day_open.py section 1 reads it."""
    now = now or datetime.datetime.now()
    if not os.path.isfile(path):
        return {"missing": True, "when": "", "verdict": "", "age_h": None}
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            txt = fh.read(200000)
    except OSError as ex:
        return {"missing": False, "when": "", "verdict": "", "age_h": None, "error": type(ex).__name__}
    when = re.search(r"^when\s*:\s*(\S+ \S+)", txt, re.M)
    ver = re.search(r"^VERDICT\s*:\s*(.*)$", txt, re.M)
    mt = datetime.datetime.fromtimestamp(os.path.getmtime(path))
    return {"missing": False, "when": clean(when.group(1), 20) if when else mt.strftime("%Y-%m-%d %H:%M:%S"),
            "verdict": clean(ver.group(1), 120) if ver else "(no VERDICT line)",
            "age_h": round((now - mt).total_seconds() / 3600.0, 2)}


def gather(tools, rc, phase, now=None):
    now = now or datetime.datetime.now()
    return {"source": "manojz-nightly", "at": now.replace(microsecond=0).isoformat(), "kit": KIT, "reporter": VERSION,
            "phase": clean(phase, 20) or "night", "rc": rc,
            "reports": {n[:-len("_LATEST.txt")]: read_report(os.path.join(tools, n), now) for n in REPORTS}}


def send(payload, url=None, token_file=None):
    """(status words) -- through pipeline_status.py's own address and post(), the token from the local file alone.
    url / token_file exist only for the kit's walk (a loopback server, a made-up token)."""
    if MARGPULL not in sys.path:
        sys.path.insert(0, MARGPULL)
    import pipeline_status as PS                                 # noqa: E402 -- read-only use: its address and its post()
    import marg_gate                                             # noqa: E402 -- read-only use: read_token()
    tok = marg_gate.read_token(token_file or PS.DEF_TOKEN)
    if not tok:
        return "no token in the local file -- nothing sent"
    st, _body = PS.post(payload, url or PS.DEF_URL, tok, timeout=25)
    return "sent: HTTP %s" % st


def say(tools, line):
    try:
        p = os.path.join(tools, "NIGHTLY_PUSH_LATEST.txt")
        with open(p + ".tmp", "w", encoding="utf-8") as fh:
            fh.write("%s  %s  %s\n" % (datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), VERSION, line))
        os.replace(p + ".tmp", p)
    except OSError:
        pass
    print("nightly_push: " + line)


def selftest():
    bad = []

    def ck(c, m):
        print(("ok   " if c else "FAIL ") + m)
        if not c:
            bad.append(m)
    d = tempfile.mkdtemp(prefix="s1636_")
    with open(os.path.join(d, "REBUILD_REPORT_LATEST.txt"), "w") as fh:
        fh.write("REBUILD\nwhen       : 2026-12-26 03:12:01\nVERDICT    : OK -- 1234567 rows\n")
    with open(os.path.join(d, "CANON_SUMS_LATEST.txt"), "w") as fh:
        fh.write("CANON\nVERDICT    : FAIL -- 3 not ok\n")
    p = gather(d, 2, "")
    r = p["reports"]
    ck(p["source"] == "manojz-nightly", "the source is manojz-nightly, never the pull's 'manojz'")
    ck(sorted(r) == sorted(n[:-11] for n in REPORTS), "all five reports are named")
    ck(r["REBUILD_REPORT"]["when"] == "2026-12-26 03:12:01", "the when line is read")
    ck(r["REBUILD_REPORT"]["verdict"] == "OK -- # rows", "a long number is turned into #")
    ck(r["CANON_SUMS"]["verdict"].startswith("FAIL") and r["CANON_SUMS"]["when"], "no when line: the file's time is used")
    ck(r["MAINTENANCE_REPORT"]["missing"] is True, "a report not there says missing")
    ck(p["phase"] == "night" and p["rc"] == 2, "phase and rc carried")
    ck(len(json.dumps(p)) < 4000, "the payload is small")
    print("%d failed" % len(bad))
    return 1 if bad else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="the nightly's five reports to the server (S1636)")
    ap.add_argument("--tools", default=HERE)
    ap.add_argument("--rc", default="")
    ap.add_argument("--phase", default="")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    try:
        rc = int(a.rc) if str(a.rc).strip().lstrip("-").isdigit() else None
        payload = gather(a.tools, rc, a.phase)
    except Exception as ex:                                      # noqa: BLE001 -- never fails the nightly
        say(a.tools, "could not gather (%s) -- nothing sent" % type(ex).__name__)
        return 0
    if a.dry_run:
        print(json.dumps(payload, indent=2))
        return 0
    if os.path.exists(os.path.join(a.tools, "_off", "S1636_PUSH_OFF")):
        say(a.tools, "off (_off\\S1636_PUSH_OFF) -- nothing sent")
        return 0
    try:
        say(a.tools, send(payload))
    except Exception as ex:                                      # noqa: BLE001
        say(a.tools, "not sent (%s: %s)" % (type(ex).__name__, clean(ex, 100)))
    return 0


if __name__ == "__main__":
    sys.exit(main())

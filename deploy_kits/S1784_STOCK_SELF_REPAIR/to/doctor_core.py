#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""doctor_core.py -- kit S1621_DOCTOR_CARD (the parent, S775, 25-Dec-2026; the doctor plan's D5; CLINIC_DOCTOR_PROTOCOL_v1 §3, §7, §8). NEW.

HIS WORDS: "a loop of automatic resolution as far as possible and automatic detection and escalation comes only when needed";
"for all the systems... comprehensive"; "at one place". The Doctor card needs no mock-up and no FINAL (25-Dec 14:47).

WHAT IT IS. ONE findings table over the watchers that already exist. It builds no new watcher: each check below is a small reader
(an adapter) of a file or a table a watcher already writes, and every thing a check sees becomes ONE row of `clinic_finding`, the
protocol's §3 shape. Read-only on everything it reads; the only thing it writes is its own three tables in finance.db.

THE TABLE'S NAME. The protocol (§3) names it doctor_finding; finance.db already holds a table of that name -- the pharmacy data
doctor's (data_doctor.py, S1085: run_id, code, sev, item, detail). So the clinic doctor's table is clinic_finding, the protocol's
shape column for column (plus what / need / note / closed_at, the card's words), and data_doctor.py is not touched.

THE CHECKS (each is listed once in deploy_kits/KB_canon_all/DOCTOR_CHECKS.md):
  errors          logs/error_watch.json (S1616 + S1618, nightly 06:40) -> one finding per page + answer, by the protocol's §7 table
  freshness       freshness.json (hourly) -> a STALE / NEVER / ERROR leg; S1 for a backup or a device road, else S2
  services        /root/deploy/clinic_doctor.log (the 5-minute self-repair) -> a part restarted by itself in 24 h = TREATED;
                  clinic_doctor_status.json 'still_bad' -> S1
  watchman        /root/wa/watchdog_state.json -> a service the watchman holds as DOWN, S1
  certs           /root/deploy/cert_doctor_state.json -> a site due (S3) / failed to renew (S2)
  attendance      /root/att_silence_watch.state.json -> the machine silent or no punch now: S2, S1 after 14:00
  phone           phone_check_run (daily 10:00) -> the newest check FAILED: S1
  pharmacy-data   the data doctor's newest run (doctor_run / doctor_finding) -> one finding per RED rule, S2
  crawl           logs/page_crawl.json (S1622, nightly 05:40: every page's addresses asked of the server by OPTIONS) -> a save to a
                  missing address or one that refuses POST = S1; a GET address missing or refusing GET = S2; an address made of
                  Jinja's reserved names = S1; an app whose addresses could not be judged (5 or more, a quarter or more) = S3
  jobs            S1624: the run mark every clinic cron line stamps at its end (/root/finance/pulse/<key>, job_marks.py) -> a job that
                  missed its slot S2 / ended with an error S2 (S1 for a backup or the money road); a line with no mark S3; a timer that
                  failed S2. Treats (allow-list 2 and 4): a missed backup or nightly reader, a failed backup, a missed day report -> run
                  once more, the finding 'treated' (job_marks.treat; off: /root/finance/_off/S1624_RERUN_OFF)
  health          S1627: the finance health page's own rows (/finance/health: the reception PC, the medical PC and its link, manojz's
                  pipeline, the Marg report and backup, the backup, the outbox, the bank-statement road, the parts loaded) and the lab
                  PC's row (the Clinic PCs page) -- read in the finance app through a door only the box's cron token opens
                  (/finance/console/api/doctor/rows). A system row amber or red -> one finding (red S1 for a backup, the Marg backup or a
                  part not loaded, else S2; amber S2). The owner's own rows (days to approve, the cash drawer, renewals, the cash/UPI
                  notes) are his work, not faults: not findings.
  phones          S1627: the lab mobile (lab.db lab_msg_kv 'seen', its every poll) silent 60 minutes or more inside the lab's
                  hours (08:30-20:30) -> S2, NK Pathology
  sites           S1627: logs/doctor_probe.json (doctor_probe.py --sites, hourly :12): each clinic site over HTTPS by its public name,
                  the certificate checked, its own page's word on it; wrong two hours running = the site's severity (S1 for the
                  portal, the register, the finance app, the scan app), one hour = S2 at most
  mails           S1632: logs/doctor_probe.json (doctor_probe.py --mails, hourly :47): today's Daily Clinic Report, Clinic Accounts daily
                  and UPI reconciliation mails, each by its time (13:00 / 13:15 / 13:30) -- S2 when one has not come
  nightly         S1636: manojz's nightly (NIGHTLY.bat, 03:10 or the morning catch-up) sends its five reports' times and verdicts
                  through pipeline-status as source 'manojz-nightly' (nightly_push.py). From 09:00, no push since 03:00 while the PC's
                  10-minute pull is posting = S2 (the night did not run); the PC not posting either = S3, said as asleep, never red
                  (a catch-up run is a run). A core report missing or red, or one not renewed that night = S2; another missing = S3
  messages        S1637: the reception phone's message queue (supplier_msg, read-only): a message the phone took and never reported as
                  sent for over an hour (it may have gone: a person decides Send again / Remove -- never sent again by the doctor, F-960),
                  one that failed five times (on no list), or messages waiting over two hours for the phone in its hours -> S2
  selftests       S1627: logs/doctor_probe.json (doctor_probe.py --selftests, nightly 03:55): the staff ledger's 342 checks on a fixed
                  clock (F-2340) and the job pulse's self-test; a failure -> S2
  S1669 (D10, D11 -- the doctor's deep reviews of Sanjeevni and the Scan App; every other project's file and table read only):
  pharm-bank      the Sanjeevni bank card's own matching (sanjeevni_approvals.bank_view): a 'bad' row older than 3 days -> S2, needs him
  pharm-cash      darpan_kal's own pending reader: counter cash not logged as received, over 3 clinic days S3, over 7 S2
  medical-pc      the medical PC's beat at the Marg door in owner_notice's window S2; reports waiting an hour, the agent, the stick, the
                  offsite copy (manojz's newest pull) S3
  order-day       order_day_watch's row of the last order day: told 'nothing recorded' and still nothing the morning after -> S2
  spine-compare   spine_state.json + spine_compare_latest.txt: the gate, the last failure S2; EXCEPT up 10 in a week, a recent sale
                  day's line counts S3; MRP information only
  scan-reader     claude_reader.state(): stopped / no key S2; documents waiting a day, reader_watch asleep S3
  scan-stationery numbers to enter over 3 days S3; the NK receipt book's give_from gone, a book given twice S2; the Booking slip's
                  silent fallback S3
  scan-widget     scanner_widget.js: its public addresses, node --check, each scanning page still loading it -> S3
  S1681 (D12 -- the doctor's deep review of the parent itself; the portal's files and finance.db read only; no S1):
  bank-sms        the reception phone's bank-SMS road: no SMS of any kind for 2 clinic days S3; the ICICI settlement SMS past its own
                  longest gap of 60 days S3, two days more S2; the door refused the phone in 24 h S2 (refused.log)
  staff-push      push_subs.json + clinic_users.json + today's punches: a login at the clinic (or the reception mobile) with no device that
                  allowed notifications -- S2 for reception, shivani, alisha, shavez, S3 others; a login's devices fell (one gone) S3 a day
  money-flags     clinic_money_flag + recon_exception: a bank credit with no counter money over 3 days S2; other open flags over 14
                  clinic days S3; an old reconciliation lane over 30 days S3 once (docterz_vs_upi his parking: accepted by rule)
  statements      stmt_slot / stmt_file / card_stmt: a regular monthly slot empty for last month by the 10th S3; a card statement 7
                  days past its usual date S3; files unplaced, or locked with no password, over 7 days S3
  day-check       day_check.check_day on the days the register's push left open: no tick over 3 clinic days S3; a missing payment
                  ('pmiss') over 3 days S2; 'don't know' waiting for him S3; a day with both papers the check could not judge S2
  speed           (S1702) speed_probe.py opens seven pages as the owner every 5 min 08:00-20:55: a page over 5 s twice in an hour S2,
                  over 2 s three times S3; the probe silent 30 min in its hours S3.  staff-push + a login whose messages today reached
                  none of its phones (ring_common's push_outcomes.json) S2 for the duty four, S3 for any other
  errors          + an install's read-back (a GET to a save-only door: the six known, or once within 2 minutes after its app's
                  restart, F-2464) and the two designed 'busy' 503s of the medical PC's doors are accepted by rule
  doctor          the doctor on itself: a source above its age, or not readable -> S2, naming the source (F-2430)
A check whose source is missing or too old changes none of its own findings on that run (it cannot say "cleared" from no
evidence); the doctor's own finding says why.

LIFE OF A FINDING (§3). check + key is unique among the rows not closed. A thing seen again touches its row (last_seen, count,
evidence); a thing a check no longer sees is closed on that run: state 'fixed', kit '' -- "cleared by itself" -- or the kit of
clinic_fix when a kit was recorded for it; a thing that comes back re-opens the same row (state open, count +1). 'accepted' (by
him or by the parent, with a reason) is never re-opened by a check; 'accepted by rule' (the §7 table's designed refusals) is
judged again on every run.

  GET  /finance/console/api/doctor          the card's data (his login alone: the console's own gate); ?project=parent|sanj|nk|scan
  POST /finance/console/api/doctor          {act: accept, id, text} (it stays -- a reason needed) . {act: reopen, id}
  GET  /finance/console/doctor.js           the card; owner_console.html hands it a place (doctorPut), above the Clean-up plan
  python3 doctor_core.py --run              cron every 15 minutes (# S1621_DOCTOR_CARD); off: /root/finance/_off/S1621_DOCTOR_OFF
  python3 doctor_core.py --list [--all]     the open findings in text
  python3 doctor_core.py --line             the morning line (the health mail's first line)
  python3 doctor_core.py --fixed <check> "<key>" --kit <KIT> --since "YYYY-MM-DD HH:MM"   a kit's close records what it fixed
No patient data: an address, a count, a time, a unit, a leg's name, a rule's code -- never a name, a number, a clinic ID."""
import datetime as dt
import json
import os
import re
import sqlite3
import sys

KIT = "S1621_DOCTOR_CARD"                 # + S1622_NIGHTLY_CRAWL: the 'crawl' check + S1623_DOCTOR_RING: the S1 rung + S1624_JOB_PULSE: 'jobs' + S1627_DOCTOR_WIDE: health, phones, sites, selftests + S1632_DOCTOR_MAILS: 'mails' + S1636_NIGHTLY_PUSH: 'nightly' + S1637_DOCTOR_MESSAGES: 'messages' + S1645_DOCTOR_SLIPS_ROAD: 'slips-book', 'road' + S1647_DOCTOR_LAB_URINE: 'lab-urine' + S1650_DOCTOR_LAB_LOCK: 'lab-lock', 'lab-centre', the lab PC's morning (D1690) + S1652_ONCE_ONLY_SAVE: 'once' (and mounts once_save) + S1669_DOCTOR_PHARMACY_1: pharm-bank, pharm-cash, medical-pc, order-day, spine-compare, scan-reader, scan-stationery, scan-widget, and F-2464's accept rule + S1681_DOCTOR_CLINIC_1: bank-sms, staff-push, money-flags, statements, day-check (D12) + S1702: speed, staff-push reach
FIN = os.path.dirname(os.path.abspath(__file__))
DB = os.environ.get("DOCTOR_DB") or os.path.join(FIN, "finance.db")
E = os.environ.get
SRC = {
    "errors": E("DOCTOR_ERRORS") or os.path.join(FIN, "logs", "error_watch.json"),
    "freshness": E("DOCTOR_FRESH") or os.path.join(FIN, "freshness.json"),
    "services": E("DOCTOR_DLOG") or "/root/deploy/clinic_doctor.log",
    "services_status": E("DOCTOR_DSTAT") or "/root/deploy/clinic_doctor_status.json",
    "watchman": E("DOCTOR_WSTATE") or "/root/wa/watchdog_state.json",
    "certs": E("DOCTOR_CERT") or "/root/deploy/cert_doctor_state.json",
    "attendance": E("DOCTOR_ATT") or "/root/att_silence_watch.state.json",
    "crawl": E("DOCTOR_CRAWL") or os.path.join(FIN, "logs", "page_crawl.json"),       # S1622
    "probe": E("DOCTOR_PROBE") or os.path.join(FIN, "logs", "doctor_probe.json"),     # S1627: sites + selftests
    "lab_db": E("DOCTOR_LAB_DB") or "/root/labdata/lab.db",                           # S1627: the lab mobile's last poll
    "rows_url": E("DOCTOR_ROWS_URL") or "http://127.0.0.1:8106/finance/console/api/doctor/rows",   # S1627: the health page's rows
    "bundle_log": E("DOCTOR_BUNDLE_LOG") or "/root/state_backup/code_bundle.log",     # S1645: the money road's sibling (S1638)
    "fin_unit": E("DOCTOR_FIN_UNIT") or "clinic-finance",                             # S1650: whose journal carries 'BUSY lab.db'
    "medical_seen": E("DOCTOR_MEDICAL_SEEN") or "/root/marg_ingest/medical_seen.json",  # S1669: the medical PC's beat at the Marg door
    "spine_state": E("DOCTOR_SPINE_STATE") or os.path.join(FIN, "spine", "spine_state.json"),
    "spine_cmp": E("DOCTOR_SPINE_CMP") or os.path.join(FIN, "spine", "spine_compare_latest.txt"),
    "asset_dir": E("DOCTOR_ASSET_DIR") or "/root/assetapp",                           # S1669: the Scan App's own readers (read only)
    "assets_db": E("DOCTOR_ASSETS_DB") or "/root/assetapp/assets.db",
    "reader_log": E("DOCTOR_READER_LOG") or "/root/assetapp/reader_watch.log",
    "all_off": E("DOCTOR_ALL_OFF") or os.path.join(FIN, "_off", "ALL_OFF"),
    "widget": E("DOCTOR_WIDGET") or "/root/assetapp/scanner_widget.js",
    "root": E("DOCTOR_ROOT") or "/root",
    "restarts": E("DOCTOR_RESTARTS") or "",                                           # S1669: a walk's stand-in for the journals
    "speed": E("DOCTOR_SPEED") or os.path.join(FIN, "logs", "speed_probe.json"),                # S1702: speed_probe.py's runs
    "push_out": E("DOCTOR_PUSH_OUT") or "/root/portal/push_outcomes.json",                     # S1702: ring_common's outcomes per login
}
OFF = E("DOCTOR_OFF") or os.path.join(FIN, "_off", "S1621_DOCTOR_OFF")
RING_OFF = E("DOCTOR_RING_OFF") or os.path.join(FIN, "_off", "S1623_RING_OFF")
PORTAL_DIR = E("DOCTOR_PORTAL_DIR") or "/root/portal"
QUIET = (22, 0), (6, 30)               # S1623: an S1 found at night rings at 06:30, not in his sleep
CARD_URL = "https://followup.dr-manoj.in/finance/console#s-doctor"
MAX_AGE_H = {"errors": 26, "freshness": 10, "services_status": 0.5, "watchman": 0.5, "certs": 3, "attendance": 0.5, "phone": 50,
             "pharmacy-data": 26, "crawl": 26, "sites": 3, "selftests": 26, "mails": 3}
SEEN_H = 72            # an error-watch line whose last time is older than this is no longer seen
RECENT_H = 24          # ... and one within this reaches staff "today"
TREAT_H = 24           # a restart by itself stays on the card (treated) this long
PROJECTS = (("parent", "Clinic"), ("sanj", "Sanjeevni"), ("nk", "NK Pathology"), ("scan", "Scan App"))
SEV = ("S1", "S2", "S3")
SCHEMA = (
    "CREATE TABLE IF NOT EXISTS clinic_finding (id INTEGER PRIMARY KEY, \"check\" TEXT NOT NULL, key TEXT NOT NULL, first_seen TEXT NOT NULL, "
    "last_seen TEXT NOT NULL, count INTEGER NOT NULL DEFAULT 1, severity TEXT NOT NULL, state TEXT NOT NULL DEFAULT 'open', evidence TEXT NOT NULL DEFAULT '', "
    "kit TEXT NOT NULL DEFAULT '', project TEXT NOT NULL DEFAULT 'parent', what TEXT NOT NULL DEFAULT '', need TEXT NOT NULL DEFAULT '', "
    "note TEXT NOT NULL DEFAULT '', closed_at TEXT NOT NULL DEFAULT '', updated_at TEXT NOT NULL DEFAULT '')",
    "CREATE INDEX IF NOT EXISTS clinic_finding_ck ON clinic_finding (\"check\", key)",
    "CREATE TABLE IF NOT EXISTS clinic_fix (\"check\" TEXT NOT NULL, key TEXT NOT NULL, kit TEXT NOT NULL, since TEXT NOT NULL, PRIMARY KEY (\"check\", key))",
    "CREATE TABLE IF NOT EXISTS clinic_check (\"check\" TEXT PRIMARY KEY, last_run TEXT NOT NULL, ok INTEGER NOT NULL, note TEXT NOT NULL DEFAULT '', source_at TEXT NOT NULL DEFAULT '')",
    "CREATE TABLE IF NOT EXISTS clinic_finding_log (id INTEGER PRIMARY KEY, at TEXT NOT NULL, by_whom TEXT NOT NULL, finding INTEGER NOT NULL, act TEXT NOT NULL, detail TEXT NOT NULL DEFAULT '')",
    "CREATE TABLE IF NOT EXISTS clinic_kv (k TEXT PRIMARY KEY, v TEXT NOT NULL DEFAULT '', at TEXT NOT NULL DEFAULT '')")     # S1669: a check's own small memory
COLS = ("id", "check", "key", "first_seen", "last_seen", "count", "severity", "state", "evidence", "kit", "project", "what", "need", "note",
        "closed_at", "updated_at", "rung_at")
LIVE = ("open", "treated", "accepted")
BY_RULE = "by rule: "
# what the kits before this one fixed (the protocol's §7 'fixed with the kit when the kit lands'); the next kits add theirs by --fixed
SEED_FIX = (("errors", "POST /scanapp/rm/vehicles/%3CTemplateReference%20None%3E 405", "S1613", "2026-12-25 11:45:00"),
            ("errors", "GET /finance/api/lab/msg/next 500", "S1620", "2026-12-25 17:22:00"),
            ("errors", "POST /finance/lab/j/api 500", "S1620", "2026-12-25 17:22:00"))


def now():
    v = E("DOCTOR_NOW", "")
    return dt.datetime.fromisoformat(v) if v else (dt.datetime.utcnow() + dt.timedelta(hours=5, minutes=30)).replace(microsecond=0)


def stamp(t=None):
    return (t or now()).strftime("%Y-%m-%d %H:%M:%S")


def parse(s):
    """A time as the watchers write it (IST): 2026-12-25 17:06:06 . 2026-12-25T17:06:06 . 25-Dec-2026 17:06:06 IST -> datetime or None."""
    s = str(s or "").strip()
    try:
        return dt.datetime.fromisoformat(s[:19].replace("T", " "))
    except ValueError:
        pass
    try:
        return dt.datetime.strptime(s[:20], "%d-%b-%Y %H:%M:%S")
    except ValueError:
        return None


def hours(a, b):
    return (a - b).total_seconds() / 3600.0


def ago(h):
    return "%d min" % round(h * 60) if h < 1.5 else ("%d h" % round(h) if h < 48 else "%d days" % round(h / 24))


def ensure(con):
    for s in SCHEMA:
        con.execute(s)
    if "rung_at" not in [r[1] for r in con.execute("PRAGMA table_info(clinic_finding)")]:      # S1623: when his phone was told
        con.execute("ALTER TABLE clinic_finding ADD COLUMN rung_at TEXT NOT NULL DEFAULT ''")
    if con.execute("SELECT 1 FROM clinic_fix LIMIT 1").fetchone() is None:
        con.executemany("INSERT OR IGNORE INTO clinic_fix (\"check\", key, kit, since) VALUES (?,?,?,?)", SEED_FIX)
    con.commit()


def log(con, by, fid, act, detail=""):
    con.execute("INSERT INTO clinic_finding_log (at, by_whom, finding, act, detail) VALUES (?,?,?,?,?)", (stamp(), by, fid, act, detail[:400]))


# ============================================================================================ the core: one run of one check
def reconcile(con, check, items, t=None):
    """items: what the check sees now -- [{key, severity, what, evidence, project, last, count?, state? ('open'|'treated'|
    'accepted'), need?, note?}]. Opens, touches, re-opens and closes the check's rows by the protocol's §3. -> (opened, touched, closed)."""
    t = t or now()
    at = stamp(t)
    fixes = {r[0]: (r[1], parse(r[2])) for r in con.execute("SELECT key, kit, since FROM clinic_fix WHERE \"check\"=?", (check,))}
    rows = {}
    for r in con.execute("SELECT %s FROM clinic_finding WHERE \"check\"=? ORDER BY id" % ", ".join('"check"' if c == "check" else c for c in COLS), (check,)):
        d = dict(zip(COLS, r))
        if d["key"] not in rows or d["state"] in LIVE:
            rows[d["key"]] = d                                       # the live row of a key, else its newest closed one
    seen, opened, touched, closed = set(), 0, 0, 0
    for it in items:
        k = it["key"][:200]
        last = it.get("last") or at
        fx = fixes.get(k)
        if fx and fx[1] and parse(last) and parse(last) < fx[1]:
            if k not in rows:                                        # fixed before the doctor first looked: kept as history
                con.execute("INSERT INTO clinic_finding (\"check\", key, first_seen, last_seen, count, severity, state, evidence, kit, project, what, "
                            "closed_at, updated_at) VALUES (?,?,?,?,?,?,'fixed',?,?,?,?,?,?)",
                            (check, k, it.get("first") or last, last, int(it.get("count") or 1), it["severity"], it["evidence"][:300], fx[0],
                             it.get("project") or "parent", it.get("what", "")[:160], fx[1].strftime("%Y-%m-%d %H:%M:%S"), at))
            continue                                                 # not seen: a live row of it closes below with the kit
        seen.add(k)
        st = it.get("state") or "open"
        note = it.get("note", "")
        r = rows.get(k)
        if r and r["state"] in LIVE:
            if r["state"] == "accepted" and not r["note"].startswith(BY_RULE):
                st, note = "accepted", r["note"]                       # his (or the parent's) word stands
            cnt = int(it["count"]) if it.get("count") else r["count"] + (1 if r["last_seen"] != last else 0)
            con.execute("UPDATE clinic_finding SET last_seen=?, count=?, severity=?, state=?, evidence=?, project=?, what=?, need=?, note=?, updated_at=? "
                        "WHERE id=?", (last, cnt, it["severity"], st, it["evidence"][:300], it.get("project") or r["project"], it.get("what", "")[:160],
                                       it.get("need", "")[:200], note[:300], at, r["id"]))
            if r["state"] != st:
                log(con, "doctor", r["id"], st, it["evidence"][:200])
            touched += 1
        elif r:                                                      # it came back: the same row, re-opened
            con.execute("UPDATE clinic_finding SET last_seen=?, count=count+1, severity=?, state=?, evidence=?, project=?, what=?, need=?, note=?, kit='', "
                        "closed_at='', rung_at='', updated_at=? WHERE id=?", (last, it["severity"], st, ("seen again after %s: " % r["kit"] if r["kit"] else "back: ")
                                                                   + it["evidence"][:280], it.get("project") or r["project"], it.get("what", "")[:160],
                                                                   it.get("need", "")[:200], note[:300], at, r["id"]))
            log(con, "doctor", r["id"], "reopen", it["evidence"][:200])
            opened += 1
        else:
            cur = con.execute("INSERT INTO clinic_finding (\"check\", key, first_seen, last_seen, count, severity, state, evidence, project, what, need, note, "
                              "updated_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                              (check, k, it.get("first") or last, last, int(it.get("count") or 1), it["severity"], st, it["evidence"][:300],
                               it.get("project") or "parent", it.get("what", "")[:160], it.get("need", "")[:200], note[:300], at))
            log(con, "doctor", cur.lastrowid, "open" if st == "open" else st, it["evidence"][:200])
            opened += 1
    for k, r in rows.items():
        if r["state"] in ("open", "treated") or (r["state"] == "accepted" and r["note"].startswith(BY_RULE)):
            if k in seen:
                continue
            kit = fixes.get(k, ("", None))[0]
            con.execute("UPDATE clinic_finding SET state='fixed', kit=?, closed_at=?, updated_at=? WHERE id=?", (kit, at, at, r["id"]))
            log(con, "doctor", r["id"], "fixed", ("by %s" % kit) if kit else "cleared by itself")
            closed += 1
    return opened, touched, closed


def mark_check(con, check, ok, note, source_at=""):
    con.execute("INSERT INTO clinic_check (\"check\", last_run, ok, note, source_at) VALUES (?,?,?,?,?) ON CONFLICT(\"check\") DO UPDATE SET "
                "last_run=excluded.last_run, ok=excluded.ok, note=excluded.note, source_at=excluded.source_at", (check, stamp(), 1 if ok else 0, note[:200], source_at))


# ============================================================================================ the adapters (each read-only)
class Blind(Exception):
    """The check cannot judge: its source is missing, unreadable or too old -- said in words."""


def _json(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except FileNotFoundError:
        raise Blind("%s is not there" % path)
    except (OSError, ValueError) as ex:
        raise Blind("%s could not be read (%s)" % (path, type(ex).__name__))


def _fresh(name, at, t):
    a = parse(at)
    if a is None:
        raise Blind("%s carries no time" % name)
    h = hours(t, a)
    if h > MAX_AGE_H[name]:
        raise Blind("%s was last written %s ago (more than %s h)" % (name, ago(h), MAX_AGE_H[name]))
    return stamp(a)


def project_of(page):
    p = page.lower()
    if p.startswith(("/finance/lab", "/finance/api/lab", "/lab")):
        return "nk"
    if p.startswith(("/scanapp", "/rm", "/bills", "/assets", "/stationery", "/procroom", "/ot/", "/renewals")):
        return "scan"
    if p.startswith(("/finance/api/marg", "/finance/darpan", "/finance/amir", "/finance/porders", "/finance/stock", "/finance/api/supplier-msg",
                     "/finance/purchase", "/finance/orders", "/finance/spine", "/finance/sale", "/finance/expiry", "/finance/returns")):
        return "sanj"
    return "parent"


def rule_errors(x, t):
    """The protocol's §7 table for one error-watch line -> (severity, state, what, note) or None (not a finding)."""
    st, m, last = str(x.get("status")), str(x.get("method")), parse(x.get("last"))
    recent = bool(last and hours(t, last) <= RECENT_H)
    crash, verdict = int(x.get("crash") or 0), str(x.get("verdict") or "")
    two_days = str(x.get("first", ""))[:10] != str(x.get("last", ""))[:10]
    if st.startswith("5"):
        if verdict == "cause":
            return ("S1" if recent else "S2"), "open", "The server failed on this page", ""
        if st == "503":
            return "S3", "open", "A service was restarting (busy for seconds)", ""
        return ("S1" if recent and two_days else "S2"), "open", "The server failed on this page (no trace kept)", ""
    if st == "413":
        return "S2", "open", "An upload was too big for the server", ""
    if crash:
        return ("S1" if recent else "S2"), "open", "A save on this page crashed", ""
    if st in ("400", "404") or (st == "405" and verdict in ("designed", "not known")):
        if verdict == "designed":
            return "S3", "accepted", "The page refused entries with its own message", BY_RULE + "a designed refusal is not a fault"
        if verdict == "not known" or (st == "400" and not verdict):
            return "S3", "accepted", "Refusals counted before the refusal log began", BY_RULE + "before the log (17:04 25-Dec)"
    if m == "POST" and st in ("405", "404"):
        return ("S1" if recent else "S2"), "open", "A save on this page cannot reach the server", ""
    if st == "405":
        return "S3", "open", "A visit to an address that only saves (a probe or an old link)", ""
    return "S3", "open", "The page answered %s" % st, ""


def check_errors(t):
    d = _json(SRC["errors"])
    src = _fresh("errors", d.get("at"), t)
    out = []
    for x in (d.get("report") or {}).get("rows") or []:
        last = parse(x.get("last"))
        if not last or hours(t, last) > SEEN_H:
            continue
        r = rule_errors(x, t)
        if r is None:
            continue
        sev, state, what, note = r
        state, note = readback_rule(x, state, note, t)                  # S1669: F-2464 + D10 K
        why = str(x.get("why") or x.get("words") or "")
        why = re.sub(r"\d{6,}", "#", why)                               # no long number, ever
        out.append(dict(key="%s %s %s" % (x.get("method"), x.get("page"), x.get("status")), severity=sev, state=state, note=note,
                        what="%s — %s" % (what, x.get("page")), project=project_of(str(x.get("page") or "")), count=int(x.get("count") or 1),
                        first=str(x.get("first") or "")[:19], last=stamp(last),
                        evidence=("%s %s answered %s x%d (%s to %s)%s" % (x.get("method"), x.get("page"), x.get("status"), int(x.get("count") or 0),
                                                                          str(x.get("first", ""))[5:16], str(x.get("last", ""))[5:16],
                                                                          ("; " + why[:150]) if why else ""))))
    return out, src


# S1669 (F-2464, D1702): a GET to a save-only door made by an install to prove the door is there is the install's read-back, not a
# visit: the six known ones by key, and any other seen once within 2 minutes after its app's restart (an install restarts it).
# (D10 K) the medical PC's two doors answer 503 'busy, the PC retries' by design.
READBACK_KEYS = ("GET /scanapp/stationery/books/give 405", "GET /scanapp/stationery/numbers/save 405", "GET /scanapp/ot/store/count/one 405",
                 "GET /scanapp/rm/batch 405", "GET /scanapp/stationery/numbers/undo 405", "GET /scanapp/stationery/sets/void 405")
READBACK_S = 120
DESIGNED_BUSY = ("/finance/api/marg-file", "/finance/api/supplier-msg/next")
APP_UNIT = (("/scanapp", "assetapp"), ("/finance", "clinic-finance"), ("/portal", "clinic-portal"), ("/register", "staff-register"))
_RESTARTS = {}


def _restarts(unit):
    """Times (IST) the unit's gunicorn started in the last 4 days, from its journal (a walk hands a JSON file instead)."""
    if unit in _RESTARTS:
        return _RESTARTS[unit]
    out = []
    if SRC["restarts"]:
        try:
            out = [parse(x) for x in (json.load(open(SRC["restarts"], encoding="utf-8")).get(unit) or [])]
        except (OSError, ValueError):
            out = []
    else:
        import subprocess                                            # noqa: PLC0415
        try:
            p = subprocess.run(["journalctl", "-u", unit, "--since", "4 days ago", "--utc", "-o", "short-iso", "--no-pager"],
                               capture_output=True, text=True, timeout=40)
            for ln in p.stdout.splitlines() if p.returncode == 0 else []:
                if "Starting gunicorn" in ln:
                    a = parse(ln.split(" ", 1)[0][:19])
                    if a:
                        out.append(a + dt.timedelta(hours=5, minutes=30))
        except Exception:                                            # noqa: BLE001 -- no journal: the rule by time does not apply
            out = []
    _RESTARTS[unit] = [a for a in out if a]
    return _RESTARTS[unit]


def readback_rule(x, state, note, t):
    page, st, m = str(x.get("page") or ""), str(x.get("status")), str(x.get("method"))
    if st == "503" and page in DESIGNED_BUSY and state == "open":
        return "accepted", BY_RULE + "the medical PC's door was busy for seconds and the PC retried (designed)"
    if state != "open" or m != "GET" or st != "405":
        return state, note
    key = "%s %s %s" % (m, page, st)
    if key in READBACK_KEYS:
        return "accepted", BY_RULE + "an install's read-back of a save-only door (F-2464)"
    seen = parse(x.get("first")) or parse(x.get("last"))
    unit = next((u for pre, u in APP_UNIT if page.startswith(pre)), "")
    if int(x.get("count") or 1) == 1 and seen and unit and any(0 <= (seen - a).total_seconds() <= READBACK_S for a in _restarts(unit)):
        return "accepted", BY_RULE + "a GET to a save-only door within 2 minutes of an install's restart (F-2464)"
    return state, note


_DEVICE = re.compile(r"\b(PC|phone|phones|laptop|heartbeat|arriving|sending|mobile)\b", re.I)


def check_freshness(t):
    d = _json(SRC["freshness"])
    src = _fresh("freshness", d.get("generated_iso"), t)
    out = []
    for l in d.get("legs") or []:
        v = str(l.get("verdict") or "")
        if v == "OK" or not v:
            continue
        g, n = str(l.get("group") or ""), str(l.get("name") or "")
        sev = "S1" if g == "Backups" or _DEVICE.search(n) else "S2"
        out.append(dict(key=n[:120], severity=sev, what="Not fresh — %s" % n, project="sanj" if g == "Marg lane" else ("nk" if g == "Lab" else "parent"),
                        evidence="%s (%s): %s, last %s, allowed %s h" % (n, g, v, l.get("age_words") or l.get("last_iso") or "never", l.get("max_age_h")),
                        last=src))
    return out, src


def check_services(t):
    s = _json(SRC["services_status"])
    src = _fresh("services_status", s.get("at"), t)
    out = {}
    try:
        with open(SRC["services"], encoding="utf-8", errors="replace") as fh:
            fh.seek(0, 2)
            fh.seek(max(0, fh.tell() - 200000))
            lines = fh.read().splitlines()
    except FileNotFoundError:
        lines = []                                                   # the automatic run writes its log only when something was wrong
    for ln in lines:
        p = [x.strip() for x in ln.split("|")]
        if len(p) < 4 or p[1] != "auto":
            continue
        a = parse(p[0])
        if not a or hours(t, a) > TREAT_H:
            continue
        m = re.match(r"restarted: (.*)", p[3])
        for u in [x.strip() for x in (m.group(1) if m else "").split(",") if x.strip() and x.strip() != "-"]:
            k = "restart " + u[:60]
            o = out.setdefault(k, dict(key=k, severity="S2", state="treated", what="Restarted by itself — %s" % u, project="parent", count=0,
                                       first=stamp(a), last=stamp(a), evidence=""))
            o["count"] += 1
            o["last"] = max(o["last"], stamp(a))
            o["evidence"] = "the 5-minute self-repair restarted %s %d time(s) in 24 h, last %s (%s)" % (u, o["count"], o["last"][5:16], p[2])
    for u in s.get("still_bad") or []:
        k = "down " + str(u)[:60]
        out[k] = dict(key=k, severity="S1", what="Not answering — %s" % u, project="parent", last=src,
                      evidence="the self-repair could not bring %s back (status %s, %s)" % (u, s.get("verdict"), str(s.get("at"))[:17]))
    return list(out.values()), src


def check_watchman(t):
    try:
        mt = dt.datetime.fromtimestamp(os.path.getmtime(SRC["watchman"]))
    except OSError:
        raise Blind("%s is not there" % SRC["watchman"])
    d = _json(SRC["watchman"])
    src = _fresh("watchman", d.get("updated") or stamp(mt), t)
    return [dict(key="down " + str(u)[:60], severity="S1", what="Down — %s" % u, project="parent", last=src,
                 evidence="the watchman holds %s as DOWN (its state %s)" % (u, src[5:16])) for u in d.get("down_alerted") or []], src


def check_certs(t):
    d = _json(SRC["certs"])
    src = _fresh("certs", d.get("last_run_iso"), t)
    out = []
    for s in d.get("failed") or []:
        out.append(dict(key=str(s)[:80], severity="S2", what="Certificate not renewed — %s" % s, project="parent", last=src,
                        evidence="cert doctor: %s still due after its night's steps" % s))
    for s in d.get("due") or []:
        if s not in (d.get("failed") or []):
            out.append(dict(key=str(s)[:80], severity="S3", state="treated", what="Certificate due, renewing itself — %s" % s, project="parent",
                            last=src, evidence="cert doctor: %s due; it renews itself from 22:00 IST" % s))
    return out, src


def check_attendance(t):
    d = _json(SRC["attendance"])
    src = _fresh("attendance", d.get("last_run_iso"), t)
    f, o = parse(d.get("last_failure_iso")), parse(d.get("last_ok_iso"))
    if f and (not o or f > o):
        c = parse(d.get("last_contact_iso"))
        return [dict(key="machine", severity="S1" if t.hour >= 14 else "S2", what="The attendance machine is silent", project="parent", last=src,
                     need="Is the attendance machine switched on and on the Wi-Fi?",
                     evidence="the silence watch reads no contact or no punch now (machine last heard %s)" % (stamp(c)[5:16] if c else "not known"))], src
    return [], src


def check_phone(con, t):
    if con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='phone_check_run'").fetchone() is None:
        raise Blind("phone_check_run is not in finance.db")
    r = con.execute("SELECT day, result, step, decided_at, started_at FROM phone_check_run ORDER BY id DESC LIMIT 1").fetchone()
    if r is None:
        raise Blind("phone_check_run holds no run")
    src = _fresh("phone", r[3] or r[4], t)
    if r[1] == "fail":
        return [dict(key="reception", severity="S1", what="The reception phone's daily check FAILED", project="parent", last=src,
                     need="Look at the reception phone's WhatsApp: today's check message did not get through",
                     evidence="phone check %s: FAILED at step '%s' (%s)" % (r[0], r[2] or "?", str(r[3] or "")[11:16]))], src
    return [], src


def check_pharmacy(con, t):
    if con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='doctor_run'").fetchone() is None:
        raise Blind("the data doctor's doctor_run is not in finance.db")
    r = con.execute("SELECT id, at FROM doctor_run ORDER BY id DESC LIMIT 1").fetchone()
    if r is None:
        raise Blind("the data doctor has no run")
    src = _fresh("pharmacy-data", r[1], t)
    out = []
    for code, n in con.execute("SELECT code, COUNT(*) FROM doctor_finding WHERE run_id=? AND sev='red' GROUP BY code ORDER BY code", (r[0],)):
        out.append(dict(key=str(code)[:60], severity="S2", what="Pharmacy data — rule %s" % code, project="sanj", last=src, count=1,
                        evidence="the data doctor's run of %s: %d line(s) red under %s" % (str(r[1])[:16].replace("T", " "), n, code)))
    return out, src


SAVES = ("POST", "PUT", "DELETE", "PATCH")


def check_crawl(t):
    """S1622: the nightly crawl's report -> findings (CLINIC_DOCTOR_PROTOCOL_v1 §2: a page that sends where the server does not take it)."""
    d = _json(SRC["crawl"])
    src = _fresh("crawl", d.get("at"), t)
    out = []
    for x in d.get("missing") or []:
        m, a = str(x.get("method") or ""), str(x.get("addr") or "")
        save = m in SAVES
        out.append(dict(key="%s %s" % (m or "ANY", a[:160]), severity="S1" if save else "S2", project=project_of(a), last=src,
                        what=("A save sends to an address that does not exist — %s" if save else "A page uses an address that does not exist — %s") % a,
                        evidence="page code %s uses %s %s: the server answers 404 (the crawl of %s)" % (", ".join((x.get("where") or [])[:2]), m or "it",
                                                                                                         a, src[5:16])))
    for x in d.get("wrong") or []:
        m, a = str(x.get("method") or ""), str(x.get("addr") or "")
        save = m in SAVES
        out.append(dict(key="%s %s" % (m, a[:160]), severity="S1" if save else "S2", project=project_of(a), last=src,
                        what=("A save cannot reach the server: the address does not take %s — %s" if save else "A page asks in a way the address does not take (%s) — %s")
                        % (m, a), evidence="page code %s sends %s to %s, which takes %s only (the crawl of %s)" % (
                            ", ".join((x.get("where") or [])[:2]), m, a, "/".join(x.get("allow") or []) or "nothing", src[5:16])))
    for w in d.get("lint") or []:
        out.append(dict(key="reserved " + str(w)[:120], severity="S1", project=project_of("/scanapp" if str(w).startswith("assetapp") else "/x"), last=src,
                        what="A form's address is made from a name Jinja reserves (the petrol-page fault) — %s" % w,
                        evidence="%s builds an address from self / super / loop / caller: the page posts to '<TemplateReference ...>' (F-2428)" % w))
    per = d.get("per_app") or {}
    for app, n in sorted((d.get("not_judged") or {}).items()):
        tot = int(per.get(app) or n)
        if n >= 5 and n * 4 >= tot:
            out.append(dict(key="not judged " + str(app)[:40], severity="S3", project=project_of("/" + str(app)), last=src,
                            what="The crawl could not judge the /%s addresses" % app,
                            evidence="%d of %d /%s addresses answered neither 200 nor 404 to OPTIONS (a gate, a redirect, no answer)" % (n, tot, app)))
    if not d.get("token"):
        out.append(dict(key="no token", severity="S3", project="parent", last=src, what="The crawl ran without the finance app's token",
                        evidence="FINANCE_CRON_TOKEN was not read from clinic-finance's unit: the /finance addresses could not pass its gate"))
    return out, src


def check_jobs(con, t):
    """S1624: the run marks (job_marks.py) -> findings, after the allow-list's items 2 and 4. Blind until the marks have begun."""
    sys.path.insert(0, FIN)
    import job_marks                                                 # noqa: PLC0415
    try:
        items = job_marks.doctor_items(con, t)
    except RuntimeError as ex:
        raise Blind(str(ex))
    return items, stamp(t)


# ---------------------------------------------------------------------------------------- S1627_DOCTOR_WIDE: four more limbs
HEALTH_SYS = {"push": ("sanj", "S2"), "upi": ("parent", "S2"), "backup": ("parent", "S1"), "pipeline": ("parent", "S2"), "outbox": ("parent", "S2"),
              "watcher": ("sanj", "S2"), "medical": ("sanj", "S2"), "link": ("sanj", "S2"), "tailscale": ("sanj", "S3"), "margbackup": ("sanj", "S1"),
              "gasdrift": ("parent", "S3"), "reception": ("parent", "S2"), "stmtroad": ("parent", "S2"), "mounts": ("parent", "S1"), "labpc": ("nk", "S2")}
HEALTH_OWNER = ("days", "drawer", "renewals", "upisplit", "corrlist", "margmonth", "flags", "nevfired")    # his work, not faults


def _cron_token():
    sys.path.insert(0, FIN)
    import page_crawl                                                # noqa: PLC0415 -- S1622's own reader of the unit file
    return page_crawl._token()


LABPC_GRACE = (10, 30)       # S1650 (D1690, F-2460): the lab PC is switched off at night and on in the morning


def labpc_morning(d, t):
    """S1650: True when the lab PC's amber/red row only says it has not been switched on yet today -- its last heartbeat is from
    before today and it is not yet 10:30 IST. D1690: silent until its first start of the day is normal, never a finding."""
    r, heard = d.get("labpc"), parse(d.get("labpc_heard"))
    if not isinstance(r, dict) or heard is None or t is None:
        return False
    return heard.date() < t.date() and (t.hour, t.minute) < LABPC_GRACE


def health_items(d, src, t=None):
    """The health page's rows (+ the lab PC's) -> findings. A system row amber/red is one finding; his own rows never are."""
    out = []
    rows = list((d.get("health") or {}).get("checks") or [])
    if isinstance(d.get("labpc"), dict) and not labpc_morning(d, t):
        rows.append(d["labpc"])
    for r in rows:
        k, st = str(r.get("key") or ""), str(r.get("state") or "")
        if st not in ("warn", "bad") or k in HEALTH_OWNER:
            continue
        proj, base = HEALTH_SYS.get(k, ("parent", ""))
        if not base:
            sev, what = "S3", "A health-page row the doctor does not know is %s — %s" % ("red" if st == "bad" else "amber", r.get("label") or k)
        else:
            sev = base if (st == "bad" or base == "S3") else ("S2" if base in ("S1", "S2") else base)
            if st == "warn" and sev == "S1":
                sev = "S2"
            what = "%s — %s" % ("Red on the health page" if st == "bad" else "Amber on the health page", r.get("label") or k)
        det = re.sub(r"\d{6,}", "#", str(r.get("detail") or ""))[:220]
        out.append(dict(key=k[:60], severity=sev, project=proj, last=src, what=what[:160],
                        evidence="%s (%s): %s" % (r.get("label") or k, st, det)))
    return out


def check_health(t):
    import urllib.request                                            # noqa: PLC0415
    try:
        tok = _cron_token()
    except Exception as ex:                                          # noqa: BLE001
        raise Blind("the box's cron token could not be read (%s)" % type(ex).__name__)
    if not tok:
        raise Blind("the box's cron token could not be read from clinic-finance's unit")
    try:
        req = urllib.request.Request(SRC["rows_url"], headers={"X-Finance-Cron": tok})
        with urllib.request.urlopen(req, timeout=40) as r:
            d = json.loads(r.read().decode("utf-8"))
    except Exception as ex:                                          # noqa: BLE001
        raise Blind("the health page's rows could not be read (%s)" % type(ex).__name__)
    if not d.get("ok") or not isinstance(d.get("health"), dict):
        raise Blind("the health page's rows came back empty (%s)" % str(d.get("error") or "no health")[:80])
    src = stamp(t)
    return health_items(d, src, t), src


LAB_OPEN, LAB_SHUT, LAB_SILENT_MIN = (8, 30), (20, 30), 60


def check_phones(t):
    """The lab mobile asks the server for its next message every minute or so (lab_msg.py writes 'seen' each time)."""
    p = SRC["lab_db"]
    if not os.path.exists(p):
        raise Blind("%s is not there" % p)
    try:
        c = sqlite3.connect("file:%s?mode=ro" % p, uri=True, timeout=10)
        try:
            r = c.execute("SELECT v FROM lab_msg_kv WHERE k='seen'").fetchone()
        finally:
            c.close()
    except sqlite3.Error as ex:
        raise Blind("lab.db's lab_msg_kv could not be read (%s)" % type(ex).__name__)
    src = stamp(t)
    seen = parse(r[0]) if r else None
    if seen is None or not (LAB_OPEN <= (t.hour, t.minute) < LAB_SHUT):
        return [], src                                               # not set up yet, or the lab is shut: nothing to judge
    start = t.replace(hour=LAB_OPEN[0], minute=LAB_OPEN[1], second=0)
    m = int((t - max(seen, start)).total_seconds() // 60)
    if m < LAB_SILENT_MIN:
        return [], src
    return [dict(key="lab mobile", severity="S2", project="nk", last=src, what="The lab mobile has gone quiet",
                 need="", evidence="the lab mobile last asked the server %s (%d minutes in the lab's hours); patient messages wait until it asks"
                 % (stamp(seen)[5:16], m))], src


def check_sites(t):
    d = _json(SRC["probe"]).get("sites") or {}
    src = _fresh("sites", d.get("at"), t)
    out = []
    for r in d.get("rows") or []:
        if r.get("ok"):
            continue
        n = int(r.get("bad_n") or 1)
        sev = str(r.get("sev") or "S2")
        if n < 2 and sev == "S1":
            sev = "S2"
        out.append(dict(key=str(r.get("name"))[:60], severity=sev, project=str(r.get("project") or "parent"), last=src,
                        what="A site does not answer as itself — %s" % r.get("name"),
                        evidence="%s: %s (%s hour%s running, %s ms)" % (r.get("url"), str(r.get("why") or "wrong")[:160], n, "" if n == 1 else "s",
                                                                       r.get("ms"))))
    return out, src


def check_selftests(t):
    d = _json(SRC["probe"]).get("selftests") or {}
    src = _fresh("selftests", d.get("at"), t)
    return [dict(key=str(r.get("name"))[:60], severity="S2", project="parent", last=src, what="A self-test of the code fails — %s" % r.get("name"),
                 evidence="%s: exit %s after %ss; %s" % (r.get("what") or r.get("name"), r.get("rc"), r.get("secs"), str(r.get("line") or "")[:180]))
            for r in d.get("rows") or [] if not r.get("ok")], src


def check_mails(t):
    """S1632: the Apps Script report mails (doctor_probe.py --mails, hourly): today's of each by its time."""
    d = _json(SRC["probe"]).get("mails")
    if not isinstance(d, dict):
        raise Blind("the mails part of %s has not been written yet" % SRC["probe"])
    src = _fresh("mails", d.get("at"), t)
    if d.get("error"):
        raise Blind("Gmail could not be read: %s" % str(d["error"])[:200])
    return [dict(key="mail " + str(r.get("name"))[:50], severity="S2", project="parent", last=src,
                 what="A report mail did not come — %s" % r.get("name"),
                 evidence="%s (it usually comes before noon); the Apps Script that sends it may have stopped or need re-authorising"
                          % (r.get("why") or "not come"))
            for r in d.get("rows") or [] if not r.get("ok")], src


# ---------------------------------------------------------------------------------------- S1636_NIGHTLY_PUSH: manojz's night
NIGHT_FROM = E("DOCTOR_NIGHT_FROM") or "2026-12-26 09:00:00"     # a missed night is judged from here (the first push: 26-Dec 03:10)
NIGHT_AT, NIGHT_DUE, AWAKE_H = 3, 9, 0.5                         # the night starts 03:00; judged from 09:00; the pull posts every 10 min
NIGHT_CORE = ("REBUILD_REPORT", "MAINTENANCE_REPORT", "CANON_SUMS")
NIGHT_WORDS = {"REBUILD_REPORT": "the manifest rebuild", "MAINTENANCE_REPORT": "the maintenance run (server code, the SSD mirror)",
               "CANON_SUMS": "the canon gate", "UNREAD_LISTS": "the unread-lists count", "PC_STATE_BACKUP": "your PC's own state backup"}


def check_nightly(con, t):
    """S1636: manojz's nightly, as nightly_push.py sends it (pipeline_status, source 'manojz-nightly'); the pull's own posts
    (source 'manojz') say whether the PC is on."""
    if con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='pipeline_status'").fetchone() is None:
        raise Blind("pipeline_status is not in finance.db")
    r = con.execute("SELECT received_at, payload_json FROM pipeline_status WHERE source='manojz-nightly' ORDER BY id DESC LIMIT 1").fetchone()
    a = con.execute("SELECT received_at FROM pipeline_status WHERE source='manojz' ORDER BY id DESC LIMIT 1").fetchone()
    pushed, alive = (parse(r[0]) if r else None), (parse(a[0]) if a else None)
    due = t.replace(hour=NIGHT_AT, minute=0, second=0, microsecond=0)
    if t.hour < NIGHT_DUE:
        due -= dt.timedelta(days=1)
    out, src = [], stamp(pushed) if pushed else stamp(t)
    since = parse(NIGHT_FROM)
    if (pushed is None or pushed < due) and since and t >= since:
        last = ("the newest came %s" % stamp(pushed)[5:16]) if pushed else "none has come yet"
        if alive and hours(t, alive) <= AWAKE_H:
            out.append(dict(key="night", severity="S2", project="parent", last=stamp(t), what="Last night's nightly did not run on your PC",
                            evidence="no nightly report has come since %s (%s), though your PC is on: its 10-minute pull posted at %s"
                                     % (stamp(due)[5:16], last, stamp(alive)[5:16])))
        else:
            out.append(dict(key="night", severity="S3", project="parent", last=stamp(t), what="Your PC was asleep or off: last night's nightly waits for it",
                            evidence="no nightly report since %s (%s); your PC's 10-minute pull last posted %s -- the nightly runs when it wakes, and a "
                                     "catch-up run counts" % (stamp(due)[5:16], last, stamp(alive)[5:16] if alive else "never")))
    if r:
        try:
            p = json.loads(r[1])
        except ValueError:
            raise Blind("the newest nightly push could not be read")
        for name, x in sorted(((p.get("reports") or {}) if isinstance(p, dict) else {}).items()):
            if not isinstance(x, dict):
                continue
            core, words = name in NIGHT_CORE, NIGHT_WORDS.get(name, name)
            v = str(x.get("verdict") or "")
            if x.get("missing"):
                sev, what, ev = ("S2" if core else "S3"), "A nightly report was not written — %s" % words, "%s_LATEST.txt is not on your PC" % name
            elif v.upper().startswith(("FAIL", "RED", "(NO VERDICT")):
                sev, what, ev = "S2", "A nightly report is red — %s" % words, "%s %s: %s" % (name, x.get("when") or "", v)
            elif x.get("age_h") is not None and float(x.get("age_h") or 0) > 24:
                sev, what, ev = "S2", "A nightly report was not renewed last night — %s" % words, "%s last written %s (%s h before the push)" % (
                    name, x.get("when") or "", x.get("age_h"))
            else:
                continue
            out.append(dict(key="report " + name[:40], severity=sev, project="parent", last=src, what=what[:160],
                            evidence=re.sub(r"\d{6,}", "#", "%s; sent %s by %s" % (ev, src[5:16], p.get("reporter") or "?"))[:280]))
    return out, src


# ---------------------------------------------------------------------------------------- S1637_DOCTOR_MESSAGES: the phone's queue
MSG_STUCK_MIN, MSG_WAIT_MIN, MSG_MAX_TRIES, MSG_DAYS = 60, 120, 5, 30   # handed within 37 min, sent within 1 min (calibrated 25-Nov..24-Dec)
MSG_HOURS = (8, 30), (21, 0)                                            # the reception phone's working hours for 'waiting'
MSG_SKIP = ("test", "check", "amir_visit")                              # his own tests, the phone check, his visit report
MSG_WORDS = {"neft": "payment notice", "cheque": "payment notice", "order": "order to a supplier", "summary": "month-summary reminder",
             "summary_diff": "month-summary reminder", "stationery": "stationery order", "procroom": "procedure-room order",
             "renewal": "renewal message", "xray_film": "X-ray film order", "gst": "GST message to the accountant"}
MSG_PROJECT = {"stationery": "scan", "procroom": "scan", "renewal": "scan", "xray_film": "parent", "gst": "parent"}
MSG_PAGE = "https://followup.dr-manoj.in/finance/porders"


def check_messages(con, t):
    """S1637: the reception phone's message queue (supplier_msg, Sanjeevni's table; read-only). Kinds and counts only -- never a
    number, a name or a text."""
    if con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='supplier_msg'").fetchone() is None:
        raise Blind("supplier_msg is not in finance.db")
    since = (t - dt.timedelta(days=MSG_DAYS)).strftime("%Y-%m-%d")
    q = ",".join("?" * len(MSG_SKIP))
    rows = con.execute("SELECT id, kind, status, queued_at, handed_at, attempts FROM supplier_msg WHERE to_number IS NOT NULL AND "
                       "status IN ('queued','failed') AND kind NOT IN (%s) AND substr(queued_at,1,10)>=?" % q, MSG_SKIP + (since,)).fetchall()
    src, groups = stamp(t), {}
    start = t.replace(hour=MSG_HOURS[0][0], minute=MSG_HOURS[0][1], second=0, microsecond=0)
    open_now = MSG_HOURS[0] <= (t.hour, t.minute) < MSG_HOURS[1]
    for mid, kind, st, qd, hd, tries in rows:
        kind, qa, ha = str(kind or ""), parse(qd), parse(hd)
        if st == "failed" and int(tries or 0) >= MSG_MAX_TRIES:
            g = "dead"
        elif ha is not None and kind != "order" and hours(t, ha) * 60 >= MSG_STUCK_MIN:
            g = "stuck"
        elif ha is None and st == "queued" and qa is not None and open_now and (t - max(qa, start)).total_seconds() / 60 >= MSG_WAIT_MIN:
            g = "waiting"
        else:
            continue
        x = groups.setdefault((g, kind), dict(n=0, first=qa, ids=[]))
        x["n"] += 1
        x["ids"].append(int(mid))
        if qa and (x["first"] is None or qa < x["first"]):
            x["first"] = qa
    out = []
    for (g, kind), x in sorted(groups.items()):
        words, n, first = MSG_WORDS.get(kind, kind or "message"), x["n"], stamp(x["first"])[5:16] if x["first"] else "?"
        ids = ", ".join("#%d" % i for i in x["ids"][:6]) + (" ..." if n > 6 else "")
        if g == "stuck":
            what = "The reception phone took a message and never said it went — %s" % words
            need, ev = ("On the Orders page, the phone's card: Send again, or Remove (it may already have gone) — %s" % MSG_PAGE,
                        "%d %s taken by the phone over %d min ago and never reported sent (first queued %s; rows %s)" % (n, words, MSG_STUCK_MIN, first, ids))
        elif g == "dead":
            what, need = "A message failed five times and will not be tried again — %s" % words, ""
            ev = "%d %s failed %d times; no list shows it (first queued %s; rows %s)" % (n, words, MSG_MAX_TRIES, first, ids)
        else:
            what, need = "Messages are waiting for the reception phone — %s" % words, ""
            ev = "%d %s queued and not taken by the phone for over %d min in its hours (first queued %s; rows %s); is the phone on and its app running?" % (
                n, words, MSG_WAIT_MIN, first, ids)
        out.append(dict(key="%s %s" % (g, kind[:40]), severity="S2", project=MSG_PROJECT.get(kind, "sanj"), last=src, what=what[:160],
                        need=need[:200], evidence=re.sub(r"\d{6,}", "#", ev)[:280]))
    return out, src


# ---------------------------------------------------------------------------------------- S1645_DOCTOR_SLIPS_ROAD: two more limbs
ROAD_FROM = E("DOCTOR_ROAD_FROM") or "2026-12-27 00:00:00"     # S1638's first night: before it a bundle with no road line is not a fault
SLIP_WORDS = {"opd": "OPD", "xp": "X-ray & Proc"}


def check_slips(con, t):
    """S1645 ('slips-book', after S1644's book key): every live parchi has its book; the book in use is open, one a series, its range
    as the set-book form gave it, and not run out; no number twice inside a book. Counts and numbers of books only -- no patient."""
    if con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='slip_book_log'").fetchone() is None:
        raise Blind("slip_book_log is not in finance.db (S1644 not in)")
    out, src = [], stamp(t)
    page = "https://followup.dr-manoj.in/finance/slips/desk"
    n0 = con.execute("SELECT COUNT(*) FROM slip WHERE book_id=0 AND state<>'void'").fetchone()[0]
    if n0:
        out.append(dict(key="no book", severity="S2", project="parent", last=src, what="Parchis saved without their book",
                        evidence="%d live slip row(s) carry book_id 0 -- written by code that does not know the book key (S1644)" % n0))
    dup = con.execute("SELECT COUNT(*) FROM (SELECT 1 FROM slip WHERE state<>'void' GROUP BY series, book_id, slip_no HAVING COUNT(*)>1)").fetchone()[0]
    if dup:
        out.append(dict(key="twice", severity="S1", project="parent", last=src, what="A parchi number is saved twice inside one book",
                        evidence="%d number(s) live twice in the same book: the book key's index is missing" % dup))
    for b in con.execute("SELECT series, first_no, last_no, book_id FROM slip_book ORDER BY series").fetchall():
        s, word = b[0], SLIP_WORDS.get(b[0], b[0])
        opens = con.execute("SELECT COUNT(*) FROM slip_book_log WHERE series=? AND ended_day=''", (s,)).fetchone()[0]
        if b[3] is None:
            out.append(dict(key="pointer " + s, severity="S2", project="parent", last=src, what="The %s book in use has no book row" % word,
                            evidence="slip_book.book_id is empty for %s: the book key's backfill did not finish" % s))
            continue
        r = con.execute("SELECT first_no, last_no, ended_day FROM slip_book_log WHERE id=?", (b[3],)).fetchone()
        if r is None or (int(r[0]), int(r[1])) != (int(b[1]), int(b[2])) or r[2]:
            out.append(dict(key="pointer " + s, severity="S2", project="parent", last=src, what="The %s book in use and its book row disagree" % word,
                            evidence="slip_book %d-%d vs book row %s" % (b[1], b[2], ("%s-%s ended %s" % (r[0], r[1], r[2] or "-")) if r else "missing")))
        if opens != 1:
            out.append(dict(key="open " + s, severity="S2", project="parent", last=src, what="%s has %d open books (one expected)" % (word, opens),
                            evidence="slip_book_log: %d row(s) of %s with no ended_day" % (opens, s)))
        m = con.execute("SELECT MAX(slip_no) FROM slip WHERE series=? AND book_id=? AND state<>'void'", (s, b[3])).fetchone()[0]
        if m is not None and int(m) >= int(b[2]):
            out.append(dict(key="full " + s, severity="S3", project="parent", last=src, what="The %s book has run out" % word,
                            need="Shavez sets the new book's three numbers on the parchi desk: " + page,
                            evidence="the book %d-%d is written up to %d" % (b[1], b[2], m)))
    return out, src


def check_road(t):
    """S1645 ('road'): the money road's sibling on Drive (S1638, AF-51). code_bundle.log after the night's bundle: shipped, or its
    WARNING line -> S3. Words of the log only (no number of six digits or more)."""
    try:
        with open(SRC["bundle_log"], "rb") as fh:
            fh.seek(0, 2)
            fh.seek(max(0, fh.tell() - 65536))
            lines = fh.read().decode("utf-8", "replace").splitlines()
    except OSError as ex:
        raise Blind("%s cannot be read: %s" % (SRC["bundle_log"], type(ex).__name__))
    k = max([i for i, l in enumerate(lines) if "shipped -> code_nightly.tar.gz" in l] or [-1])
    if k < 0:
        raise Blind("no night's bundle in %s" % SRC["bundle_log"])
    m = re.match(r"\[(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)\]", lines[k])
    at = m.group(1) if m else ""
    after = lines[k + 1:]
    ok_line = [l for l in after if "S1638 code_money_road.tar.gz" in l]
    bad = [l for l in after if ("S1638 WARNING" in l) or ("code_money_road.tar.gz" in l and ("WARNING" in l or "missing" in l))]
    if bad:
        return [dict(key="money road", severity="S3", project="parent", last=at or stamp(t),
                     what="The money road's files were not copied to Drive last night",
                     evidence=re.sub(r"\d{6,}", "#", bad[-1].strip())[:240])], at or stamp(t)
    if not ok_line and at >= ROAD_FROM:
        return [dict(key="money road", severity="S3", project="parent", last=at,
                     what="The money road's files were not copied to Drive last night",
                     evidence="code_bundle.log: the bundle shipped %s and no S1638 line followed it (an older code_bundle.py?)" % at)], at
    return [], at or stamp(t)


# ---------------------------------------------------------------------------------------- S1647_DOCTOR_LAB_URINE: NK's urine-later (S1643)
URINE_WINDOW = 7          # S1643's WINDOW: after it an open row should have become not_done
URINE_CHECK_DAYS = 3


def check_urine(t):
    """S1647 ('lab-urine', NK's messages/nk_S783_to_parent_watch): NK's lab.db opened read-only. (1) an open row with a later urine
    bill of its IPD in its window and no link -- by NK's own candidates(); (2) a linked row whose later bill is another IPD's or dated
    before the booking; (3) money 'twice', and 'check' older than 3 days; (4) open past the window (the 5-minute tick not moving it).
    Row ids, Lab Nos. and days only -- never an IPD, a name or a phone."""
    p = SRC["lab_db"]
    if not os.path.isfile(p):
        raise Blind("%s is not there" % p)
    c = sqlite3.connect("file:%s?mode=ro" % p, uri=True, timeout=10)
    try:
        c.execute("PRAGMA busy_timeout=4000")
        if c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='lab_urine_wait'").fetchone() is None:
            raise Blind("lab_urine_wait is not in lab.db yet (S1643's first tick)")
        today, src, out = stamp(t)[:10], stamp(t), []
        def ago(day):
            try:
                return (dt.date.fromisoformat(today) - dt.date.fromisoformat(str(day)[:10])).days
            except ValueError:
                return 0
        cols = ("id", "ipd", "lab0", "day0", "at0", "bk0", "state", "bk1", "lab1", "day1", "money", "link_at", "no_bk", "rec_ans", "rec_day")
        R = [dict(zip(cols, r)) for r in c.execute("SELECT %s FROM lab_urine_wait" % ", ".join(cols))]
        late = [r for r in R if r["state"] == "open" and ago(r["day0"]) > URINE_WINDOW]
        if late:
            out.append(dict(key="open past window", severity="S2", project="nk", last=src, what="Urine pending past %d days — the lab's urine tick may not be running" % URINE_WINDOW,
                            evidence="%d open row(s) older than %d days (rows %s; oldest booked %s); S1643's 5-minute tick should have made them not_done"
                                     % (len(late), URINE_WINDOW, ", ".join("#%d" % r["id"] for r in late[:6]), min(r["day0"] for r in late))))
        tw = [r for r in R if r["state"] == "linked" and r["money"] == "twice" and ago(r["day1"] or r["day0"]) <= 14]
        if tw:
            out.append(dict(key="twice", severity="S2", project="nk", last=src, what="Urine charged twice on a later bill",
                            evidence="%d linked row(s) with money 'twice' in 14 days (Lab No. %s); the lab corrects it in Labmate"
                                     % (len(tw), ", ".join("%s→%s" % (r["lab0"], r["lab1"]) for r in tw[:6]))))
        ck = [r for r in R if r["state"] == "linked" and r["money"] == "check" and ago(r["link_at"] or r["day1"] or r["day0"]) > URINE_CHECK_DAYS]
        if ck:
            out.append(dict(key="check", severity="S3", project="nk", last=src, what="A urine charge waits to be checked over %d days" % URINE_CHECK_DAYS,
                            evidence="%d linked row(s) with money 'check' older than %d days (Lab No. %s)" % (len(ck), URINE_CHECK_DAYS,
                                                                                                    ", ".join("%s→%s" % (r["lab0"], r["lab1"]) for r in ck[:6]))))
        try:
            sys.path.insert(0, FIN)
            import lab_urine_later as U                      # noqa: PLC0415 -- NK's own reader, called read-only
        except Exception as ex:                              # noqa: BLE001
            out.append(dict(key="reader", severity="S3", project="nk", last=src, what="The doctor cannot use NK's urine reader",
                            evidence="lab_urine_later could not be imported: %s" % type(ex).__name__))
            return out, src
        linked = [r for r in R if r["state"] == "linked" and ago(r["day0"]) <= 30]
        opened = [r for r in R if r["state"] == "open" and 1 <= ago(r["day0"]) <= URINE_WINDOW]
        lo = min([r["day0"] for r in linked + opened] or [today])
        B = U.bills(c, lo)
        bad = [r for r in linked if r["bk1"] in B and (B[r["bk1"]]["ipd"] != r["ipd"] or str(B[r["bk1"]]["day"]) < str(r["day0"]))]
        if bad:
            out.append(dict(key="wrong link", severity="S2", project="nk", last=src, what="A later urine Lab No. is linked to the wrong booking",
                            evidence="%d linked row(s) whose later bill is another patient's or dated before the booking (rows %s)"
                                     % (len(bad), ", ".join("#%d" % r["id"] for r in bad[:6]))))
        nm = U.names(c)
        used = set(r["bk1"] for r in R if r["bk1"] and r["state"] == "linked")
        un = [r for r in opened if U.candidates(r, B, used, nm)]
        if un:
            out.append(dict(key="unlinked", severity="S2", project="nk", last=src, what="A later urine Lab No. is left unlinked",
                            evidence="%d open row(s) with a later indoor urine bill in their %d days and no link (rows %s; Lab No. %s)"
                                     % (len(un), URINE_WINDOW, ", ".join("#%d" % r["id"] for r in un[:6]), ", ".join(str(r["lab0"]) for r in un[:6]))))
        return out, src
    finally:
        c.close()

# ---------------------------------------------------------------------------------------- S1650_DOCTOR_LAB_LOCK: D9 (F-2432) + NK S771's watch
LOCK_LONG_S = 15            # a Labmate copy read under lab.db's write lock longer than this keeps staff taps waiting (they wait 20 s)
WAL_BIG_MB = 64             # D9 §2: a -wal this large by day means the checkpoint is starved (fix 6 decides on this)
CENTRE_DAYS = 2             # NK S771: a centre slip 'on its way' (state here) older than this never arrived, or arrived and was not tapped


def _busy_today(t):
    """'BUSY lab.db' lines (S1620's answers) in finance's journal since today's midnight IST -- a count only, never a line's text."""
    import subprocess                                                # noqa: PLC0415
    since = t.replace(hour=0, minute=0, second=0) - dt.timedelta(hours=5, minutes=30)          # journalctl reads UTC
    try:
        p = subprocess.run(["journalctl", "-u", SRC["fin_unit"], "--since", since.strftime("%Y-%m-%d %H:%M:%S"), "--utc", "-o", "cat",
                            "--no-pager"], capture_output=True, text=True, timeout=40)
    except Exception:                                                # noqa: BLE001
        return None
    if p.returncode != 0:
        return None
    return sum(1 for ln in p.stdout.splitlines() if "BUSY lab.db" in ln)


def check_lab_lock(t):
    """S1650 ('lab-lock', D9 step 0 every 15 minutes): NK's lab.db opened read-only. lab_reader.py parses each full Labmate copy inside
    BEGIN IMMEDIATE, so copies.seconds is how long lab.db's write lock was held. Today's full reads over 15 s -> S2; S1620's 'busy'
    answers in finance's journal today -> S3; a -wal file over 64 MB -> S3. Counts, seconds and times only."""
    p = SRC["lab_db"]
    if not os.path.isfile(p):
        raise Blind("%s is not there" % p)
    today, src, out = stamp(t)[:10], stamp(t), []
    try:
        c = sqlite3.connect("file:%s?mode=ro" % p, uri=True, timeout=10)
        try:
            c.execute("PRAGMA busy_timeout=4000")
            R = c.execute("SELECT kind, status, read_at, seconds FROM copies WHERE read_at >= ? AND status IN ('read','delta')",
                          (today,)).fetchall()
        finally:
            c.close()
    except sqlite3.Error as ex:
        raise Blind("lab.db's copies could not be read (%s)" % type(ex).__name__)
    full = [r for r in R if r[1] == "read" and r[3] is not None]
    delta = [r for r in R if r[1] == "delta" and r[3] is not None]
    long_ = sorted([r for r in full + delta if float(r[3]) > LOCK_LONG_S], key=lambda r: -float(r[3]))
    try:
        wal = os.path.getsize(p + "-wal") / 1048576.0
    except OSError:
        wal = 0.0
    def avg(rs):
        return (sum(float(r[3]) for r in rs) / len(rs)) if rs else 0.0
    base = ("today %d full copies read (avg %.1f s, longest %.1f s), %d deltas (avg %.1f s); lab.db-wal %.1f MB"
            % (len(full), avg(full), max([float(r[3]) for r in full] or [0]), len(delta), avg(delta), wal))
    if long_:
        out.append(dict(key="long lock", severity="S2", project="nk", last=src,
                        what="lab.db is held by the Labmate copy read longer than staff pages wait",
                        evidence=("%d read(s) today held lab.db's write lock over %d s (longest %.1f s at %s); staff taps wait 20 s, the "
                                  "mobile 4 s. %s. The fix is D9 kit 1 (parse first, lock second)"
                                  % (len(long_), LOCK_LONG_S, float(long_[0][3]), str(long_[0][2])[11:16], base))[:280]))
    n = _busy_today(t)
    if n:
        out.append(dict(key="busy answers", severity="S3", project="nk", last=src, what="Lab pages answered 'busy, press again' today",
                        evidence="%d 'BUSY lab.db' answer(s) in %s's journal since midnight (S1620's words to staff instead of a crash). %s"
                                 % (n, SRC["fin_unit"], base)))
    if wal > WAL_BIG_MB:
        out.append(dict(key="wal large", severity="S3", project="nk", last=src, what="lab.db's write-ahead log is large",
                        evidence="lab.db-wal is %.0f MB (over %d MB): the checkpoint is starved by the day's readers (D9 fix 6)" % (wal, WAL_BIG_MB)))
    return out, src


def check_lab_centre(t):
    """S1650 ('lab-centre', NK S771's watch, S1619): a centre's slip entered on reception's form before NK has it waits as a
    lab_collect 'centre' row in state 'here' with no Lab No.; one older than 2 days never arrived, or arrived and was not tapped.
    Row ids and days only."""
    p = SRC["lab_db"]
    if not os.path.isfile(p):
        raise Blind("%s is not there" % p)
    src = stamp(t)
    edge = (t.date() - dt.timedelta(days=CENTRE_DAYS)).isoformat()
    try:
        c = sqlite3.connect("file:%s?mode=ro" % p, uri=True, timeout=10)
        try:
            c.execute("PRAGMA busy_timeout=4000")
            if c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='lab_collect'").fetchone() is None:
                raise Blind("lab_collect is not in lab.db")
            R = c.execute("SELECT id, day FROM lab_collect WHERE kind='centre' AND state='here' AND cancelled_at IS NULL AND day < ?"
                          " ORDER BY day", (edge,)).fetchall()
        finally:
            c.close()
    except sqlite3.Error as ex:
        raise Blind("lab.db's lab_collect could not be read (%s)" % type(ex).__name__)
    if not R:
        return [], src
    return [dict(key="centre waiting", severity="S2", project="nk", last=src, what="A centre's sample is 'on its way' for over %d days" % CENTRE_DAYS,
                 evidence="%d centre row(s) still 'on its way' with no Lab No. (rows %s; oldest %s): never reached NK, or reached and not "
                          "tapped 'aa gaye -> Lab No.' at reception" % (len(R), ", ".join("#%d" % r[0] for r in R[:6]), R[0][1]))], src


# ---------------------------------------------------------------------------------------- S1652_ONCE_ONLY_SAVE: D7b item 6
ONCE_REPLAYS_MANY = 20      # retries / second sends caught in a day above this: something upstream is busy too often (F-2432)


def check_once(t):
    """S1652 ('once'): once_save.db read only. A covered save whose first run took its key and never finished, older than 5 minutes ->
    S2 (a person may be missing an entry: the login and the page are named, never the details); more than 20 second sends caught today
    -> S3. Before the first keyed save there is nothing to read: no finding."""
    try:
        sys.path.insert(0, FIN)
        import once_save as O                                        # noqa: PLC0415
    except Exception as ex:                                          # noqa: BLE001
        raise Blind("once_save could not be imported (%s)" % type(ex).__name__)
    src = stamp(t)
    try:
        d = O.stats(E("DOCTOR_ONCE_DB") or O.DB, src)
    except sqlite3.Error as ex:
        raise Blind("save_once.db could not be read (%s)" % type(ex).__name__)
    if d is None:
        return [], src
    out = []
    if d["half"]:
        h = d["half"]
        out.append(dict(key="half-way", severity="S2", project="parent", last=src, what="A staff save stopped half-way",
                        evidence="%d save(s) took their key and never finished today (%s); the page told the person to check -- look for "
                                 "the entry" % (len(h), "; ".join("%s %s at %s" % (x["login"] or "?", x["path"], x["at"][11:16]) for x in h[:4]))))
    if d["replays"] > ONCE_REPLAYS_MANY:
        out.append(dict(key="many replays", severity="S3", project="parent", last=src, what="Many saves were sent twice today",
                        evidence="%d second sends caught today over %d keyed saves (each written once); a busy server or a weak network"
                                 % (d["replays"], d["keys"])))
    return out, src


# ---------------------------------------------------------------------------------------- S1669_DOCTOR_PHARMACY_1: D10 (sanj) + D11 (scan)
#  Eight read-only checks from the doctor's deep reviews (D10_SANJEEVNI_REVIEW §4, D11_SCANAPP_REVIEW §4; D1701, D1702). Every other
#  project's table and file is read only: finance.db and assets.db opened mode=ro for their modules' own readers, which are imported by
#  path under names of their own (never into the finance app's modules). Words, counts, days and amounts -- never a patient field.
PHARM_BANK_DAYS = 3             # pharm-bank: a 'bad' row of the bank card older than this -> S2 (it needs his word, nothing is lost: never S1)
CASH_S3_DAYS, CASH_S2_DAYS = 3, 7   # pharm-cash: unlogged counter cash older than these clinic days (Sundays not counted)
MED_WAIT_MIN = 60               # medical-pc: reports waiting on the PC this long -> S3
MED_STICK_D = 2.0               # medical-pc: the Marg backup on the stick older than this -> S3 (over 3 d the health page's row says it, S2)
SPINE_EXCEPT_RISE, SPINE_DAYS, SPINE_RECENT_D = 10, 7, 30
READER_LOG_MIN = 15             # scan-reader: reader_watch's log not written this long while it is on -> S3 (it runs every 5 minutes)
ODR_PENDING_H = 24              # scan-reader: other documents waiting for the reader over a day -> S3
NUMFOR_DAYS = 3                 # scan-stationery: a numbered line without its number range this long -> S3
WIDGET_URLS = tuple(u for u in (E("DOCTOR_WIDGET_URLS") or "https://followup.dr-manoj.in/finance/scan/widget.js "
                                "https://followup.dr-manoj.in/scanapp/scan/widget.js").split() if u)
WIDGET_SURFACES = (("assetapp/asset_register.py", "scanner_widget_js"), ("assetapp/renewals_one.py", "scanner_widget_js"), ("assetapp/asset_register.py", "scanner_full_js"),
                   ("assetapp/rm.py", "scanner_widget_js"), ("staff_ledger.py", "SCANNER_JS"),
                   ("finance/finance_app.py", "/finance/scan/widget.js"), ("finance/surgery_cases.py", "/finance/scan/widget.js"))
BANK_URL = "https://followup.dr-manoj.in/finance/approvals#bankCard"
CASH_URL = "https://followup.dr-manoj.in/finance/darpan/kal"
READER_URL = "https://followup.dr-manoj.in/scanapp/admin#claude-reads"
NUMS_URL = "https://followup.dr-manoj.in/scanapp/stationery"


def _ro(path, rows=False):
    if not os.path.isfile(path):
        raise Blind("%s is not there" % path)
    c = sqlite3.connect("file:%s?mode=ro" % path, uri=True, timeout=10)
    c.execute("PRAGMA busy_timeout=4000")
    if rows:
        c.row_factory = sqlite3.Row
    return c


def _mod(name, folder):
    """Another project's module, imported read-only by path under a name of the doctor's own (no bytecode written)."""
    import importlib.util                                            # noqa: PLC0415
    sys.dont_write_bytecode = True
    key = "doctor_ro_" + name
    if key in sys.modules:
        return sys.modules[key]
    path = os.path.join(folder, name + ".py")
    if not os.path.isfile(path):
        raise Blind("%s is not there" % path)
    if folder not in sys.path:
        sys.path.append(folder)                                      # its own sibling imports (after the doctor's own folder)
    spec = importlib.util.spec_from_file_location(key, path)
    m = importlib.util.module_from_spec(spec)
    sys.modules[key] = m
    try:
        spec.loader.exec_module(m)
    except Exception:
        sys.modules.pop(key, None)
        raise
    return m


def kv_get(con, k, default=None):
    r = con.execute("SELECT v FROM clinic_kv WHERE k=?", (k,)).fetchone()
    return default if r is None else r[0]


def kv_put(con, k, v, t=None):
    con.execute("INSERT INTO clinic_kv (k, v, at) VALUES (?,?,?) ON CONFLICT(k) DO UPDATE SET v=excluded.v, at=excluded.at", (k, str(v), stamp(t)))


def _rs(p):
    """Rupees in the Indian grouping from paise."""
    s = "%d" % round(int(p or 0) / 100.0)
    head, tail = s[:-3], s[-3:]
    while len(head) > 2:
        tail, head = head[-2:] + "," + tail, head[:-2]
    return "Rs " + (head + "," + tail if head else tail)


def clinic_days(day, t):
    """Clinic days (Monday to Saturday) after `day` up to today -- a Sunday is not counted."""
    try:
        d = dt.date.fromisoformat(str(day)[:10])
    except ValueError:
        return 0
    n, x = 0, d + dt.timedelta(days=1)
    while x <= t.date():
        n += x.weekday() != 6
        x += dt.timedelta(days=1)
    return n


def check_pharm_bank(t):
    """S1669 ('pharm-bank', D10 A, F-2472): the Sanjeevni bank card's own matching (sanjeevni_approvals.bank_view, as
    /finance/sanjeevni/api/bank builds deposits[]) on finance.db read only. A statement receipt the books hold no deposit for, or a
    book deposit the statement does not show, older than 3 days -> S2 with his one line: record it or say what it was."""
    A = _mod("sanjeevni_approvals", FIN)
    c = _ro(DB)
    try:
        v = A.bank_view(c, stamp(t)[:7])
    finally:
        c.close()
    src, out = stamp(t), []
    old = [d for d in v.get("deposits") or [] if d.get("status") == "bad" and (t.date() - dt.date.fromisoformat(str(d["date"])[:10])).days > PHARM_BANK_DAYS]
    for side, what, need in (("bank", "A bank receipt has no deposit in the books",
                              "Say what this money was, or record the deposit, on the Bank card: " + BANK_URL),
                             ("pool", "A deposit in the books is not in the bank statement",
                              "Check the deposit slip, or remove the entry, on the Bank card: " + BANK_URL)):
        rs = [d for d in old if d.get("source") == side]
        if rs:
            out.append(dict(key="%s not matched" % side, severity="S2", project="sanj", last=src, what=what, need=need,
                            evidence="%d row(s) on the Sanjeevni bank card: %s" % (len(rs), "; ".join(
                                "Rs %s on %s (%d days)" % (d["amount"], d.get("day") or d["date"], (t.date() - dt.date.fromisoformat(d["date"][:10])).days)
                                for d in rs[:4]))))
    return out, src


def check_pharm_cash(t):
    """S1669 ('pharm-cash', D10 B): darpan_kal's own pending reader (the owner's receipt log, kind 'unlogged') on finance.db read only.
    Counter cash filed and not logged as received: older than 3 clinic days S3, older than 7 S2 (Sundays not counted)."""
    K = _mod("darpan_kal", FIN)
    c = _ro(DB, rows=True)
    try:
        days = [d for d in K._pending_days(c, ("owner", None)) if d.get("kind") == "unlogged"]
    finally:
        c.close()
    src = stamp(t)
    old = [(d, clinic_days(d["date"], t)) for d in days]
    old = [(d, n) for d, n in old if n > CASH_S3_DAYS]
    if not old:
        return [], src
    sev = "S2" if any(n > CASH_S2_DAYS for _d, n in old) else "S3"
    tot = sum(int(d.get("expected_p") or 0) for d, _n in old)
    return [dict(key="unlogged", severity=sev, project="sanj", last=src, what="Counter cash not yet logged as received",
                 need="Log the counter cash you received on your receipt log: " + CASH_URL,
                 evidence="%d day(s) filed by the counter and not logged as received, %s in all: %s" % (len(old), _rs(tot), "; ".join(
                     "%s %s (%d clinic days)" % (d["date"][8:10] + "-" + MON3[int(d["date"][5:7]) - 1], _rs(d.get("expected_p")), n)
                     for d, n in old[:6])))], src


MON3 = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def _setting_fin(con, key, default):
    try:
        r = con.execute("SELECT value FROM setting WHERE key=?", (key,)).fetchone()
        return default if r is None or r[0] in (None, "") else str(r[0])
    except sqlite3.Error:
        return default


def _hm(v, default):
    try:
        h, m = str(v).split(":")
        return int(h) * 60 + int(m)
    except (ValueError, AttributeError):
        return default


def check_medical(con, t):
    """S1669 ('medical-pc', D10 C): the medical PC's beat at the Marg door (/root/marg_ingest/medical_seen.json, owner_notice's own
    window settings): silent past medical_quiet_min inside the window after today's first beat S2; not heard by medical_first_by S2;
    reports waiting on it an hour S3. From manojz's newest pull (pcs_fresh / backup, 2 h at most): the agent not up to date S3, the
    Marg backup on the stick 2-3 days old S3 (older: the health page's row), the offsite copy not complete S3. owner_notice keeps
    pushing; these are in addition."""
    d = _json(SRC["medical_seen"])
    last, first = parse(d.get("at")), parse(d.get("first_at"))
    if last is None:
        raise Blind("%s carries no time" % SRC["medical_seen"])
    src, out = stamp(last), []
    w = d.get("waiting")
    n, m = t, t.hour * 60 + t.minute
    start = _hm(_setting_fin(con, "owner_notice.medical_from", "09:00"), 540)
    end = _hm(_setting_fin(con, "owner_notice.medical_to_sunday" if n.weekday() == 6 else "owner_notice.medical_to", "14:00" if n.weekday() == 6 else "20:00"), 1200)
    quiet = int(_setting_fin(con, "owner_notice.medical_quiet_min", "20") or 20)
    first_by = _hm(_setting_fin(con, "owner_notice.medical_first_by", "11:00"), 660)
    shut = con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='day_entry'").fetchone() and con.execute(
        "SELECT 1 FROM day_entry WHERE unit='medical' AND business_date=? AND status='closed_holiday'", (n.date().isoformat(),)).fetchone()
    if start <= m < end and not shut:
        if last.date() == n.date() and last.hour * 60 + last.minute >= start:
            gap = (n - last).total_seconds() / 60
            if gap >= quiet:
                out.append(dict(key="silent", severity="S2", project="sanj", last=stamp(n), what="The medical PC has gone quiet",
                                need="Is the medical PC on and its internet working?",
                                evidence="the medical PC's last beat at the Marg door was %s (%d min ago, inside its hours); reports made on it "
                                         "now wait there" % (stamp(last)[11:16], gap)))
        elif m >= first_by:
            out.append(dict(key="not heard", severity="S2", project="sanj", last=stamp(n), what="The medical PC has not been heard today",
                            need="Is the medical PC switched on today?",
                            evidence="no beat from the medical PC since %s; it is usually on by %02d:%02d" % (stamp(last)[5:16], first_by // 60, first_by % 60)))
    k = "medical.waiting_since"
    if isinstance(w, int) and w > 0 and last.date() == n.date():
        since = parse(kv_get(con, k)) or n
        if kv_get(con, k) is None:
            kv_put(con, k, stamp(n), t)
        if (n - since).total_seconds() / 60 >= MED_WAIT_MIN:
            out.append(dict(key="waiting", severity="S3", project="sanj", last=stamp(n), what="Reports are waiting on the medical PC",
                            evidence="the medical PC has said %d report(s) waiting to be sent since %s" % (w, stamp(since)[11:16])))
    elif kv_get(con, k) is not None:
        con.execute("DELETE FROM clinic_kv WHERE k=?", (k,))
    r = None
    if con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='pipeline_status'").fetchone():
        r = con.execute("SELECT received_at, payload_json FROM pipeline_status WHERE source='manojz' ORDER BY id DESC LIMIT 1").fetchone()
    p = None
    if r and parse(r[0]) and hours(n, parse(r[0])) <= 2:
        try:
            p = json.loads(r[1])
        except ValueError:
            p = None
    if isinstance(p, dict):
        md = ((p.get("pcs_fresh") or {}).get("medical") or {})
        st = str(md.get("agent_state") or "")
        if st and not st.startswith("up to date"):
            out.append(dict(key="agent", severity="S3", project="sanj", last=src, what="The medical PC's agent is not up to date",
                            evidence="the medical PC says: agent %s, %s" % (md.get("agent") or "?", st[:120])))
        if md.get("kit_behind"):
            out.append(dict(key="kit behind", severity="S3", project="sanj", last=src, what="The medical PC's kit files are behind",
                            evidence="%d kit file(s) behind the copy on Drive" % len(md.get("kit_behind") or [])))
        b = p.get("backup") or {}
        age = b.get("stick_age_days")
        if age is not None and MED_STICK_D < float(age) <= 3:
            out.append(dict(key="stick", severity="S3", project="sanj", last=src, what="The medical PC's backup stick is behind",
                            evidence="the Marg backup on the stick is %.1f days old (the hourly backup should keep it under a day)" % float(age)))
        if b.get("reported") and b.get("offsite_complete") is False:
            out.append(dict(key="offsite", severity="S3", project="sanj", last=src, what="The Marg backup's offsite copy is not complete",
                            evidence="the medical PC's offsite copy (Drive MargBackups) is not complete: %s files, %s GB" % (b.get("offsite_files"), b.get("offsite_gb"))))
    return out, src


def check_order_day(con, t):
    """S1669 ('order-day', D10 C): order_day_watch's own row for the last order day before today, judged again by its own state():
    told at 17:00 that nothing was recorded, and still nothing recorded the morning after -> S2. Its silent rows are nothing."""
    if con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='order_day_watch'").fetchone() is None:
        raise Blind("order_day_watch is not in finance.db")
    r = con.execute("SELECT day, state, kc_due, n_dealers FROM order_day_watch WHERE day<? ORDER BY day DESC LIMIT 1", (stamp(t)[:10],)).fetchone()
    src = stamp(t)
    if r is None or r[1] != "told":
        return [], src
    W = _mod("order_day_watch", FIN)
    st = W.state(con, r[0])
    if not st.get("order_day") or st.get("recorded"):
        return [], src
    return [dict(key="nothing recorded", severity="S2", project="sanj", last=src, what="An order day passed with no order recorded",
                 need="Ask Darpan whether the orders went by phone, and record them on the Orders page: https://followup.dr-manoj.in/finance/porders",
                 evidence="%s: %d line(s) due from %d dealer(s) on K-C's list; no order sheet and no purchase order recorded since (told at 17:00)"
                          % (r[0], st.get("kc_due") or 0, st.get("n_dealers") or 0))], src


def check_spine(con, t):
    """S1669 ('spine-compare', D10 D): spine_state.json and spine_compare_latest.txt (read only). The gate below its full count S2;
    the last failure after the last success S2; the 'EXCEPT n' items up by more than 10 on seven days before (a small history kept in
    clinic_kv) S3; a sale day of the last 30 whose line counts differ S3. The MRP line is information only (D1701), never a finding."""
    s = _json(SRC["spine_state"])
    at = parse(s.get("at"))
    if at is None or hours(t, at) > 30:
        raise Blind("the spine's state was last written %s" % (stamp(at) if at else "never"))
    src, out = stamp(at), []
    g = re.match(r"\s*(\d+)\s*/\s*(\d+)", str(s.get("gate") or ""))
    if not g or int(g.group(1)) < int(g.group(2)):
        fs, good = parse(s.get("failing_since")), parse(s.get("last_success_iso"))
        long_ = fs is not None and hours(t, fs) >= 1                  # S1784 (F-2566): an hour still, and it could not repair itself: his phone, once
        out.append(dict(key="gate", severity="S1" if long_ else "S2", project="sanj", last=src,
                        what=("The pharmacy's stock figures have stood still since %s" % stamp(good or fs)[11:16]) if long_ else "The item spine's gate is not green",
                        evidence="spine gate %s (failed: %s)" % (s.get("gate"), ", ".join(str(x) for x in (s.get("failed") or [])[:4]) or "-")))
    asd = [a for a in s.get("aside") or [] if isinstance(a, dict)]    # S1784: reports the build left out by itself
    if asd and s.get("passed"):
        first = min((parse(a.get("since")) for a in asd if parse(a.get("since"))), default=None)
        old_ = first is not None and hours(t, first) > 24
        ask = ""
        try:
            sys.path.insert(0, FIN)
            import stock_ask                                          # noqa: PLC0415
            ask = stock_ask.said(con, asd)
        except Exception as ex:                                       # noqa: BLE001 -- the finding stands without it
            print("S1784 stock_ask not read: %s" % type(ex).__name__, file=sys.stderr)
        out.append(dict(key="aside", severity="S2", project="sanj", last=src, state="open" if old_ else "treated",
                        what="A Marg report did not fit and was set aside; the stock goes on without it",
                        evidence="%s, since %s%s" % (", ".join(str(a.get("name"))[:70] for a in asd[:3]), stamp(first)[5:16] if first else "-", ("; " + ask) if ask else ""),
                        need="Amir to export the purchase reports from Marg again" if old_ else ""))
    lf, ls = parse(s.get("last_failure_iso")), parse(s.get("last_success_iso"))
    if lf and (ls is None or lf > ls):
        out.append(dict(key="failed", severity="S2", project="sanj", last=src, what="The item spine's last build failed",
                        evidence="last failure %s, last success %s" % (stamp(lf)[5:16], stamp(ls)[5:16] if ls else "never")))
    mx = re.search(r"EXCEPT (\d+) item", str(s.get("status") or ""))
    if mx:
        nx, day = int(mx.group(1)), stamp(at)[:10]
        kv_put(con, "spine.except." + day, nx, t)
        then = (at.date() - dt.timedelta(days=SPINE_DAYS)).isoformat()
        old = con.execute("SELECT k, v FROM clinic_kv WHERE k LIKE 'spine.except.%' AND k<=? ORDER BY k DESC LIMIT 1", ("spine.except." + then,)).fetchone()
        con.execute("DELETE FROM clinic_kv WHERE k LIKE 'spine.except.%' AND k<?", ("spine.except." + (at.date() - dt.timedelta(days=40)).isoformat(),))
        if old and nx - int(old[1]) > SPINE_EXCEPT_RISE:
            out.append(dict(key="except rise", severity="S3", project="sanj", last=src, what="More items differ from Marg's closing stock",
                            evidence="the spine's stock differs from Marg's closing on %d items, %d on %s (up %d in a week)" % (nx, int(old[1]), old[0][-10:], nx - int(old[1]))))
    try:
        with open(SRC["spine_cmp"], encoding="utf-8", errors="replace") as fh:
            txt = fh.read(20000)
    except OSError:
        txt = ""
    md = re.search(r"days line counts differ: \[([^\]]*)\]", txt)
    if md:
        edge = (t.date() - dt.timedelta(days=SPINE_RECENT_D)).isoformat()
        ds = [x.strip(" '\"") for x in md.group(1).split(",") if x.strip(" '\"") >= edge]
        if ds:
            out.append(dict(key="sale lines", severity="S3", project="sanj", last=src, what="A sale day's line count differs from the spine",
                            evidence="the nightly compare: sale line counts differ on %s" % ", ".join(ds[:6])))
    return out, src


def check_scan_reader(t):
    """S1669 ('scan-reader', D11 A): the scan app's reader, through its own claude_reader.state() on assets.db read only: stopped or
    no key S2 (reader_watch has rung his phone; the card and the morning line now say it too); off by his tap: nothing. While on:
    other documents waiting for the reader over a day (otherdoc_read's own candidates) S3; reader_watch's log not written for 15
    minutes while it is on S3 (the watcher asleep -- its state file is written only when it tells, so its log is read)."""
    CR = _mod("claude_reader", SRC["asset_dir"])
    c = _ro(SRC["assets_db"], rows=True)
    src, out = stamp(t), []
    try:
        st = str(CR.state(c) or "")
        if st.startswith("stopped") or st == "no key":
            why = "there is no reader key on the server" if st == "no key" else st.split(":", 1)[-1].strip()
            out.append(dict(key="stopped", severity="S2", project="scan", last=src, what="The scan app's paper reader has stopped",
                            need="The reader's key or credit needs attention: " + READER_URL,
                            evidence="the reader says '%s': new scans wait unread until it reads again (they are read after)" % why[:120]))
        if st != "on":
            return out, src
        try:
            on = (c.execute("SELECT value FROM settings WHERE key='odr.on'").fetchone() or ["on"])[0]
        except sqlite3.Error:
            on = "on"
        if str(on or "on").strip().lower() != "off":
            O = _mod("otherdoc_read", SRC["asset_dir"])
            try:
                ids = [r[0] for r in O.candidates(c, 500)]
            except sqlite3.Error:                                    # its tables not made yet (no paper ever put to the reader)
                ids = []
            edge = (t - dt.timedelta(hours=ODR_PENDING_H + 5.5)).strftime("%Y-%m-%d %H:%M:%S")       # bills.created_at is UTC
            old = [i for i in ids if (c.execute("SELECT COALESCE(created_at,'') FROM bills WHERE id=?", (i,)).fetchone() or [""])[0] < edge]
            if old:
                out.append(dict(key="documents waiting", severity="S3", project="scan", last=src, what="Scanned documents wait for the reader",
                                evidence="%d other document(s) not read for over a day (papers %s)" % (len(old), ", ".join("#%d" % i for i in old[:6]))))
        try:
            won = (c.execute("SELECT value FROM settings WHERE key='reader_watch.on'").fetchone() or ["on"])[0]
        except sqlite3.Error:
            won = "on"
    finally:
        c.close()
    if str(won or "on").strip().lower() != "off" and not os.path.exists(SRC["all_off"]):
        try:
            age = (time_now() - os.path.getmtime(SRC["reader_log"])) / 60
        except OSError:
            age = None
        if age is None or age > READER_LOG_MIN:
            out.append(dict(key="watcher asleep", severity="S3", project="scan", last=src, what="The reader's watcher is not running",
                            evidence="reader_watch.log %s (it runs every 5 minutes)" % ("is not there" if age is None else "last written %d min ago" % age)))
    return out, src


def time_now():
    v = E("DOCTOR_NOW_EPOCH", "")
    import time                                                      # noqa: PLC0415
    return float(v) if v else time.time()


def check_scan_stationery(t):
    """S1669 ('scan-stationery', D11 C; the Scan App's own watch list): the Scan App's readers on assets.db read only -- a numbered
    line without its number range over 3 days S3 (stk_numbers.pending); the NK receipt book's start setting stationery.give_from.<id>
    gone S2; a book given twice (two live stk_book_issue rows, one start number) S2; the Booking slip's books unreadable from NK's
    lab.db while its prints stand -- the silent fallback -- S3 (stk_numbers.booking_state None)."""
    src, out = stamp(t), []
    c = _ro(SRC["assets_db"], rows=True)
    try:
        try:
            ST = _mod("stationery", SRC["asset_dir"])
            SN = _mod("stk_numbers", SRC["asset_dir"])
            SG = _mod("stk_give", SRC["asset_dir"])
            SN.ST = SG.ST = ST
            SG.SN = SN
        except Exception as ex:                                      # noqa: BLE001
            return [dict(key="reader", severity="S3", project="scan", last=src, what="The doctor cannot use the Scan App's stationery readers",
                         evidence="stationery / stk_numbers / stk_give could not be imported: %s" % type(ex).__name__)], src
        old = [x for x in SN.pending(c) if x.get("day") and (t.date() - dt.date.fromisoformat(str(x["day"])[:10])).days > NUMFOR_DAYS]
        if old:
            out.append(dict(key="numbers to enter", severity="S3", project="scan", last=src, what="Numbered books came and their numbers are not entered",
                            need="Type the first and last numbers of these books under 'Numbers to enter': " + NUMS_URL,
                            evidence="%d line(s) waiting over %d days: %s" % (len(old), NUMFOR_DAYS, "; ".join(
                                "%s (%s %s, %s)" % (x["name"], x["books"], "book" if x["books"] == 1 else "books", x.get("dmy") or x["day"]) for x in old[:4]))))
        for iid, (name, _size) in sorted(SG.items(c).items()):
            if SG.give_from(c, iid) is None:
                out.append(dict(key="give_from %d" % iid, severity="S2", project="scan", last=src, what="The NK receipt book's start number is missing",
                                evidence="settings has no stationery.give_from.%d for %s: the give button would offer the oldest printed book" % (iid, name)))
        try:
            twice = c.execute("SELECT item_id, from_no, COUNT(*) FROM stk_book_issue WHERE COALESCE(voided_at,'')='' GROUP BY item_id, from_no "
                              "HAVING COUNT(*)>1").fetchall()
        except sqlite3.Error:
            twice = []
        if twice:
            out.append(dict(key="given twice", severity="S2", project="scan", last=src, what="A numbered book is recorded as given twice",
                            evidence="; ".join("item %d book %d given %d times" % (r[0], r[1], r[2]) for r in twice[:4])))
        meta = ST.s1214_meta(c)
        for it in ST.item_rows(c, active_only=True):
            kind, _w, s, _x = ST._s1214_kind(meta, it["id"])
            if kind != "numbered" or s != "lab_booking":
                continue
            size = ST._s1357_book(s, it["name"])
            if SN.live_prints(c, it["id"], "from_no, to_no") and size and SN.booking_state(c, it["id"], size) is None:
                out.append(dict(key="booking fallback", severity="S3", project="scan", last=src, what="The Booking slip's books left cannot be read",
                                evidence="%s: NK's lab.db could not be read, so the Stationery page shows 'books that last came' instead" % it["name"]))
    finally:
        c.close()
    return out, src


def _node():
    import shutil                                                    # noqa: PLC0415
    return E("DOCTOR_NODE") or shutil.which("node") or next((p for p in ("/usr/local/bin/node", "/usr/bin/node") if os.path.exists(p)), "")


def check_scan_widget(t):
    """S1669 ('scan-widget', D11 E): scanner_widget.js -- its public addresses answer 200 with the file's own bytes, the file parses
    (node --check, where node is on the box -- it is not today), and each of its surfaces' code still loads it. Any miss S3. Nothing
    is run in a browser (that is the Scan App's)."""
    import hashlib, subprocess, urllib.request                       # noqa: PLC0415,E401
    src, out = stamp(t), []
    p = SRC["widget"]
    try:
        body = open(p, "rb").read()
    except OSError:
        raise Blind("%s cannot be read" % p)
    md = hashlib.md5(body).hexdigest()
    node = _node()
    if node:
        r = subprocess.run([node, "--check", p], capture_output=True, text=True, timeout=60)
        if r.returncode != 0:
            last = [ln for ln in (r.stderr or "").splitlines() if ln.strip()][-1:] or ["?"]
            out.append(dict(key="parse", severity="S3", project="scan", last=src, what="The scanner widget's code does not parse",
                            evidence="node --check scanner_widget.js: %s" % last[0][:200]))
    # no node on the box (as at S1660): the parse step is left out -- never a finding; the addresses and surfaces are still judged
    for u in WIDGET_URLS:
        why = ""
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "clinic-doctor S1669"}), timeout=30) as r:
                got = r.read()
                if r.status != 200:
                    why = "answered %s" % r.status
                elif hashlib.md5(got).hexdigest() != md:
                    why = "answered with other bytes than the file on the box (%d against %d)" % (len(got), len(body))
        except Exception as ex:                                      # noqa: BLE001
            why = "did not answer (%s)" % type(ex).__name__
        if why:
            out.append(dict(key="url " + u.split("//", 1)[-1][:80], severity="S3", project="scan", last=src, what="The scanner widget does not load",
                            evidence="%s %s" % (u, why)))
    for rel, mark in WIDGET_SURFACES:
        f = os.path.join(SRC["root"], rel)
        try:
            n = open(f, encoding="utf-8", errors="replace").read().count(mark)
        except OSError:
            n = -1
        if n <= 0:
            out.append(dict(key="surface " + rel + (" full" if mark == "scanner_full_js" else ""), severity="S3", project="scan", last=src, what="A scanning page no longer loads the scanner widget",
                            evidence="/root/%s %s" % (rel, "is not there" if n < 0 else "no longer carries '%s'" % mark)))
    return out, src


# ---------------------------------------------------------------------------------------- S1681_DOCTOR_CLINIC_1: D12 (the parent's own review)
#  Five read-only checks from the parent's deep review (D12_PARENT_REVIEW §3-§4, D1717): the witnesses of the parent's own engines.
#  finance.db opened mode=ro; the portal's push_subs.json / clinic_users.json read as files; day_check and presence imported by path
#  under the doctor's own names. Words, counts, days, logins and amounts -- never a patient field, a phone number, an SMS text or a key.
#  No new S1 (D1717). The doctor's own memory (clinic_kv) is the only thing written.
SRC.update({
    "push_subs": E("DOCTOR_PUSH_SUBS") or os.path.join(PORTAL_DIR, "push_subs.json"),
    "users": E("DOCTOR_USERS") or os.path.join(PORTAL_DIR, "clinic_users.json"),
    "presence": E("DOCTOR_PRESENCE") or "",                                    # a walk's stand-in for presence.today()
    "refused": E("DOCTOR_REFUSED") or os.path.join(FIN, "logs", "refused.log"),
})
SMS_QUIET_H = 48                # bank-sms: no SMS of any kind for this long, over 2 clinic days -> S3 (the phone or its macro)
SETTLE_BY = 11                  # bank-sms: the settlement SMS is judged for today only after 11:00 (it comes about 07:18)
SETTLE_LOOK_D = 60              # bank-sms: the usual longest gap is learned from this many days of the settlement SMS
SETTLE_GAP_MIN, SETTLE_GAP_MAX = 2, 7
PUSH_DUTY = ("reception", "shivani", "alisha", "shavez")     # staff-push: their duty pushes carry money lines -> S2
PUSH_DROP_H = 24                # staff-push: a phone dropped as dead stays on the card this long
FLAG_OLD_CD = 14                # money-flags: an open clinic money flag older than this many clinic days -> S3
BANK_EXTRA_D = 3                # money-flags: a bank credit with no counter money open longer than this -> S2, needs a person
LANE_OLD_D = 30                 # money-flags: an old reconciliation lane with open rows older than this -> S3 once per lane
LANE_PARKED = {"docterz_vs_upi": "parked by his word (D996, AF-40)"}
STMT_DUE_DAY = 10               # statements: last month's statement by the 10th
CARD_LATE_D = 7                 # statements: a card statement this many days past its usual date
SHELF_OLD_D = 7                 # statements: unplaced / locked files older than this
DAYCHK_OPEN_CD = 3              # day-check: a line open over this many clinic days
DAYCHK_LOOK_D = 30              # day-check: the days looked at
DAYCHK_EVERY_MIN = 60           # day-check: the day check is read again at most once an hour (the items kept between)
FLAG_WORDS = {"total_diff": "the day's total did not match", "not_filled": "the counter sheet not filled", "no_docterz": "no Docterz export",
              "not_in_bank": "money not seen in the bank", "mpr_missing": "the bank's MPR did not come", "sms_diff": "the bank SMS differs",
              "bank_extra": "a bank credit with no counter money"}
MATCH_URL = "https://followup.dr-manoj.in/finance/clinic/match"
PACKS_URL = "https://followup.dr-manoj.in/finance/packs"
CHECK_URL = "https://followup.dr-manoj.in/finance/clinic/check/"


def _dm(iso):
    s = str(iso or "")
    return ("%d-%s" % (int(s[8:10]), MON3[int(s[5:7]) - 1])) if len(s) >= 10 and s[4] == "-" else s[:10]


def _day(s):
    try:
        return dt.date.fromisoformat(str(s)[:10])
    except ValueError:
        return None


def _tables(c, names):
    have = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    miss = [n for n in names if n not in have]
    if miss:
        raise Blind("finance.db has no %s" % ", ".join(miss))


def check_bank_sms(t):
    """S1681 ('bank-sms', D12 A, F-2492): the reception phone's bank-SMS road (MacroDroid -> /finance/api/bank-sms -> bank_sms.py) on
    finance.db read only. No SMS of any kind for 2 clinic days S3 (the phone, its macro or its number); the ICICI settlement SMS not come
    for longer than its own longest gap of the last 60 days S3, two days more S2 (the POS stand-in would start guessing); the door
    refused the phone in the last 24 h S2 (home_frame's refused.log). Kinds, counts and times only -- never an SMS text or the key."""
    c = _ro(DB)
    try:
        _tables(c, ("bank_sms_yes", "bank_sms_settlement", "bank_sms_ignored"))
        last = {tb: parse(c.execute("SELECT MAX(received_at) FROM %s" % tb).fetchone()[0]) for tb in ("bank_sms_yes", "bank_sms_settlement",
                                                                                                         "bank_sms_ignored")}
        days = sorted({_day(r[0]) for r in c.execute("SELECT received_at FROM bank_sms_settlement WHERE received_at>=?",
                                                      (stamp(t - dt.timedelta(days=SETTLE_LOOK_D)),)) if _day(r[0])})
    finally:
        c.close()
    src, out = stamp(t), []
    words = {"bank_sms_yes": "Yes Bank", "bank_sms_settlement": "ICICI settlement", "bank_sms_ignored": "set aside"}
    seen = [v for v in last.values() if v]
    newest = max(seen) if seen else None
    said = "; ".join("%s %s" % (words[k], ("%s %s" % (_dm(stamp(v)), stamp(v)[11:16])) if v else "never") for k, v in last.items())
    if newest is None or (hours(t, newest) > SMS_QUIET_H and clinic_days(stamp(newest), t) >= 2):
        out.append(dict(key="no sms", severity="S3", project="parent", last=src, what="No bank SMS has reached the server for two clinic days",
                        need="Check the reception phone: is it on, and is the MacroDroid bank-SMS forward still running?",
                        evidence="the last bank SMS of each kind: %s" % said))
    ls = last["bank_sms_settlement"]
    if ls is not None and len(days) >= 3:
        gaps = [(b - a).days for a, b in zip(days, days[1:])]
        usual = max(SETTLE_GAP_MIN, min(SETTLE_GAP_MAX, max(gaps)))
        gap = (t.date() - ls.date()).days - (0 if t.hour >= SETTLE_BY else 1)
        if gap > usual:
            sev = "S2" if gap > usual + 2 else "S3"
            out.append(dict(key="settlement sms", severity=sev, project="parent", last=src,
                            what="The ICICI settlement SMS has stopped coming",
                            need=("Check that ICICI's POS settlement SMS still reaches the reception phone (the POS stand-in waits on it)"
                                  if sev == "S2" else ""),
                            evidence="the last settlement SMS %s %s (%d days); in the last %d days it was never more than %d days apart; "
                                     "other bank SMS: %s" % (_dm(stamp(ls)), stamp(ls)[11:16], (t.date() - ls.date()).days, SETTLE_LOOK_D, usual,
                                                             said)))
    ref, lastref = 0, ""
    for p in (SRC["refused"] + ".1", SRC["refused"]):
        try:
            with open(p, encoding="utf-8", errors="replace") as fh:
                for ln in fh:
                    f = ln.rstrip("\n").split(" ", 7)
                    if len(f) < 7 or f[0] not in ("refused", "plain", "failed") or not f[5].split("?")[0].startswith("/finance/api/bank-sms"):
                        continue
                    a = parse(f[1] + " " + f[2])
                    if a and 0 <= hours(t, a) <= 24:
                        ref, lastref = ref + 1, max(lastref, stamp(a))
        except OSError:
            continue
    if ref:
        out.append(dict(key="door refused", severity="S2", project="parent", last=lastref or src, what="The server refused the phone's bank SMS",
                        need="Check the reception phone's MacroDroid bank-SMS forward (its address or key may have changed)",
                        evidence="/finance/api/bank-sms refused %d time(s) in the last 24 h, the last at %s" % (ref, _dm(lastref) + " " + lastref[11:16])))
    return out, src


def _presence(t):
    """Today's people at the clinic: presence.today() (the call-back clock's own reader), or the walk's stand-in. None: not known."""
    try:
        if SRC["presence"]:
            d = _json(SRC["presence"])
        else:
            CC = _mod("calls_console", PORTAL_DIR)
            PR = _mod("presence", PORTAL_DIR)
            d = PR.today(CC, t)
        return (d.get("people") or {}) if d.get("ok") else None
    except Exception:                                                # noqa: BLE001 -- duty not known: the punched-in rule is left out
        return None


def check_staff_push(con, t):
    """S1681 ('staff-push', D12 B, F-2493): the portal's push_subs.json (the devices each login allowed) and clinic_users.json (active),
    read as files, with today's punches (presence.today). A login at the clinic today -- or the reception mobile's own login -- with no
    device that allowed notifications hears nothing: S2 for reception, shivani, alisha, shavez (their duty pushes carry money lines),
    S3 for any other. A login's devices falling since the last run (ring_common drops a phone the push service calls gone) S3 for a day.
    The count is the file's rows per login, never the endpoints; a finding names the login, never a phone."""
    subs = (_json(SRC["push_subs"]).get("users") or {})
    users = (_json(SRC["users"]).get("users") or {})
    if not isinstance(subs, dict) or not isinstance(users, dict) or not users:
        raise Blind("the portal's logins or devices could not be read as lists")
    n = {u: len([s for s in (subs.get(u) or []) if isinstance(s, dict) and s.get("endpoint")]) for u in set(users) | set(subs)}
    active = sorted(u for u, v in users.items() if isinstance(v, dict) and v.get("active"))
    ppl = _presence(t)
    src, out = stamp(t), []
    for u in active:
        here = u == "reception" or bool(ppl and (ppl.get(u) or {}).get("in"))
        if here and n.get(u, 0) == 0:
            sev = "S2" if u in PUSH_DUTY else "S3"
            out.append(dict(key="no device: %s" % u, severity=sev, project="parent", last=src,
                            what="A login hears no notifications: no phone of %s has allowed them" % u,
                            need="Ask %s to open the clinic app on the phone and press Allow for notifications" % u,
                            evidence="%s is %s today with 0 devices allowed (the pushes to %s reach nobody)"
                                     % (u, "the reception mobile's login" if u == "reception" else "at the clinic", u)))
    for u in sorted(n):
        k = "staff-push.n.%s" % u
        prev = kv_get(con, k)
        if prev is not None and prev.isdigit() and int(prev) > n[u]:
            kv_put(con, "staff-push.drop.%s" % u, "%s|%s|%d" % (stamp(t), prev, n[u]), t)
        kv_put(con, k, n[u], t)
    for r in con.execute("SELECT k, v FROM clinic_kv WHERE k LIKE 'staff-push.drop.%'").fetchall():
        try:
            at, a, b = r[1].split("|")
        except ValueError:
            continue
        u = r[0][len("staff-push.drop."):]
        if parse(at) and hours(t, parse(at)) <= PUSH_DROP_H and u in active:
            out.append(dict(key="dropped: %s" % u, severity="S3", project="parent", last=at,
                            what="A phone of %s stopped taking notifications" % u,
                            need="Ask %s to open the clinic app on that phone and press Allow again" % u,
                            evidence="%s's allowed devices fell from %s to %s at %s %s (the push service called one gone)" % (u, a, b, _dm(at), at[11:16])))
    try:                                                             # S1702: messages tried today that reached none of a person's phones
        po = _json(SRC["push_out"])
    except Blind:                                                    # no push yet since the kit (the file is made by the first one)
        po = {}
    if isinstance(po, dict) and po.get("day") == t.date().isoformat():
        for u, e in sorted((po.get("logins") or {}).items()):
            if not isinstance(e, dict) or u not in active or n.get(u, 0) == 0 or e.get("reached"):
                continue
            sends, last = int(e.get("sends") or 0), str(e.get("last") or "")
            if sends and last and (t.hour * 60 + t.minute) - (int(last[:2]) * 60 + int(last[3:5])) >= 15:
                out.append(dict(key="unreached: %s" % u, severity="S2" if u in PUSH_DUTY else "S3", project="parent", last=src,
                                what="Messages to %s today reached none of their phones" % u,
                                need="Ask %s to open the clinic app on the phone and press Allow for notifications again" % u,
                                evidence="%d message(s) to %s today, none reached a phone (%d device(s) on file refused them; the last at %s)"
                                         % (sends, u, int(e.get("devices_failed") or 0), last)))
    return out, src


def check_money_flags(t):
    """S1681 ('money-flags', D12 C): clinic_money_flag and recon_exception on finance.db read only. A bank credit with no counter money
    open over 3 days S2 (needs a person: say what it was); the other open flags over 14 clinic days S3 (owner rows: needs you); an old
    reconciliation lane with open rows older than 30 days S3, once per lane -- docterz_vs_upi is his parking (accepted by rule)."""
    c = _ro(DB, rows=True)
    try:
        _tables(c, ("clinic_money_flag", "recon_exception"))
        fl = [dict(r) for r in c.execute("SELECT business_date, code, amount_p, owner FROM clinic_money_flag "
                                          "WHERE status IN ('open','explained','cannot','to_owner')")]
        ln = [dict(r) for r in c.execute("SELECT kind, COUNT(*) n, MIN(business_date) lo, MAX(business_date) hi FROM recon_exception "
                                          "WHERE status='open' GROUP BY kind")]
    finally:
        c.close()
    src, out = stamp(t), []
    be = sorted((r for r in fl if r["code"] == "bank_extra" and _day(r["business_date"]) and (t.date() - _day(r["business_date"])).days > BANK_EXTRA_D),
                key=lambda r: r["business_date"], reverse=True)
    if be:
        out.append(dict(key="bank_extra", severity="S2", project="parent", last=src, what="Money came into the bank with no counter money beside it",
                        need="Say what this money was, on the Morning match page: " + MATCH_URL,
                        evidence="%d credit(s) open over %d days, %s in all: %s" % (len(be), BANK_EXTRA_D, _rs(sum(int(r["amount_p"] or 0) for r in be)),
                                                                                 "; ".join("%s %s" % (_rs(r["amount_p"]), _dm(r["business_date"])) for r in be[:5]))))
    old = [r for r in fl if r["code"] != "bank_extra" and clinic_days(r["business_date"], t) > FLAG_OLD_CD]
    if old:
        by = {}
        for r in old:
            by.setdefault(r["code"], []).append(r)
        own = [r for r in old if r["owner"]]
        out.append(dict(key="old flags", severity="S3", project="parent", last=src, what="Old money flags are still open",
                        need=("Answer the %d old flag(s) that wait for you on the Morning match page: %s" % (len(own), MATCH_URL)) if own else "",
                        evidence="%d open over %d clinic days, the oldest %s: %s" % (len(old), FLAG_OLD_CD, _dm(min(r["business_date"] for r in old)), "; ".join(
                            "%s %d" % (FLAG_WORDS.get(k, k), len(v)) for k, v in sorted(by.items(), key=lambda kv: -len(kv[1]))))))
    for r in ln:
        lo = _day(r["lo"])
        if lo is None or (t.date() - lo).days <= LANE_OLD_D:
            continue
        pk = LANE_PARKED.get(r["kind"])
        out.append(dict(key="lane %s" % r["kind"], severity="S3", project="parent", last=src, what="An old reconciliation lane still holds open rows",
                        state="accepted" if pk else "open", note=(BY_RULE + pk) if pk else "",
                        evidence="recon_exception '%s': %d open row(s), %s to %s; no page works this lane now" % (r["kind"], r["n"], _dm(r["lo"]), _dm(r["hi"]))))
    return out, src


def _months_back(d, k):
    y, m = d.year, d.month - k
    while m <= 0:
        y, m = y - 1, m + 12
    return "%04d-%02d" % (y, m)


def check_statements(t):
    """S1681 ('statements', D12 D): stmt_slot, stmt_file and card_stmt on finance.db read only. A monthly slot that had its statement in
    at least two of the three months before last month, with none for last month by the 10th S3 (needs you); a card slot 7 days past
    its usual statement date (its own history) S3 (needs you); files fetched over 7 days ago and placed nowhere S3; locked files no
    password opens, over 7 days S3 (needs you: which bank they are). Slot names and dates only -- never an account number."""
    c = _ro(DB, rows=True)
    try:
        _tables(c, ("stmt_slot", "stmt_file", "card_stmt"))
        slots = [dict(r) for r in c.execute("SELECT id, key, bank, holder_label, kind FROM stmt_slot")]
        per = {}
        for r in c.execute("SELECT slot_id, period_to FROM stmt_file WHERE slot_id IS NOT NULL AND slot_id<>'' AND period_to IS NOT NULL"):
            per.setdefault(str(r[0]), set()).add(str(r[1])[:7])
        cards = {}
        for r in c.execute("SELECT slot_key, statement_date FROM card_stmt WHERE statement_date IS NOT NULL"):
            if _day(r[1]):
                cards.setdefault(r[0], set()).add(_day(r[1]))
        loose = [dict(r) for r in c.execute("SELECT read_status, fetched_at FROM stmt_file WHERE (slot_id IS NULL OR slot_id='') "
                                             "AND (read_status IS NULL OR read_status=?)", ("locked -- no password",))]
    finally:
        c.close()
    src, out = stamp(t), []
    lm = _months_back(t.date(), 1)
    if t.day >= STMT_DUE_DAY:
        for s in slots:
            if s["kind"] == "card":
                continue
            have = per.get(str(s["id"]), set())
            if sum(1 for k in (2, 3, 4) if _months_back(t.date(), k) in have) >= 2 and not any(m >= lm for m in have):
                nm = s["holder_label"] or s["key"]
                out.append(dict(key="monthly %s" % s["key"], severity="S3", project="parent", last=src,
                                what="A bank statement has not come: %s" % nm,
                                need="Fetch the %s statement for %s, or say it stopped: %s" % (nm, MON3[int(lm[5:]) - 1] + " " + lm[:4], PACKS_URL),
                                evidence="%s: the newest statement ends %s; none for %s by the %dth" % (s["key"], max(have) if have else "never",
                                                                                                      MON3[int(lm[5:]) - 1] + " " + lm[:4], STMT_DUE_DAY)))
    for s in slots:
        if s["kind"] != "card":
            continue
        ds = sorted(cards.get(s["key"], ()))
        if len(ds) < 3:
            continue
        dom = max(set(d.day for d in ds[-6:]), key=lambda x: sum(1 for d in ds[-6:] if d.day == x))
        last = ds[-1]
        y, m = (last.year, last.month + 1) if last.month < 12 else (last.year + 1, 1)
        nxt = dt.date(y, m, min(dom, 28))
        if (t.date() - nxt).days > CARD_LATE_D:
            nm = s["holder_label"] or s["key"]
            out.append(dict(key="card %s" % s["key"], severity="S3", project="parent", last=src, what="A card statement has not come: %s" % nm,
                            need="Fetch the %s statement of %s, or say where it comes now: %s" % (nm, MON3[nxt.month - 1] + " " + str(nxt.year), PACKS_URL),
                            evidence="%s: the last statement is dated %s; it usually comes about the %d of the month; due %s, now %d days late"
                                     % (s["key"], _dm(last.isoformat()), dom, _dm(nxt.isoformat()), (t.date() - nxt).days)))
    for kind, sev, what, need in ((None, "S3", "Statements fetched but placed nowhere", ""),
                                  ("locked -- no password", "S3", "Locked statements no stored password opens",
                                   "Say which bank these locked statements are from (the mail's sender says), on the packs page: " + PACKS_URL)):
        rs = [r for r in loose if r["read_status"] == kind and parse(r["fetched_at"]) and hours(t, parse(r["fetched_at"])) > SHELF_OLD_D * 24]
        if rs:
            lo = min(stamp(parse(r["fetched_at"])) for r in rs)
            out.append(dict(key="locked" if kind else "unplaced", severity=sev, project="parent", last=src, what=what, need=need,
                            evidence="%d file(s) on the statement shelf over %d days, fetched %s to %s" % (
                                len(rs), SHELF_OLD_D, _dm(lo), _dm(max(stamp(parse(r["fetched_at"])) for r in rs)))))
    return out, src


def check_day_check(con, t):
    """S1681 ('day-check', D12 E): the day check's own reader (day_check.check_day, imported by path; finance.db read only) for the
    days of the last 30 the register's push left open or that hold a live 'don't know' tick, and for the days whose Docterz export and
    register are both in with no push.
    A line with no tick open over 3 clinic days S3; a payment missing on a slip ('pmiss') open over 3 days S2 (needs a person); a line
    marked 'don't know' over 3 clinic days S3 (needs you); a day the check could not judge though both are in, after a day S2.
    Read again at most once an hour (the last items kept in clinic_kv). Keys, days and counts only -- a line's key holds a clinic ID
    and is never written."""
    k_at, k_items = "day-check.at", "day-check.items"
    last = parse(kv_get(con, k_at, ""))
    if last is not None and 0 <= hours(t, last) * 60 < DAYCHK_EVERY_MIN:
        try:
            return json.loads(kv_get(con, k_items, "[]")), stamp(last)
        except ValueError:
            pass
    c = _ro(DB, rows=True)
    try:
        _tables(c, ("register_push", "docterz_export", "clinic_register_day", "day_check_tick"))
        lo = (t.date() - dt.timedelta(days=DAYCHK_LOOK_D)).isoformat()
        today = t.date().isoformat()
        pushed = {r[0]: r[1] for r in c.execute("SELECT day, outcome FROM register_push WHERE day>=? AND day<?", (lo, today))}
        exp = {r[0] for r in c.execute("SELECT DISTINCT business_date FROM docterz_export WHERE business_date>=? AND business_date<?", (lo, today))}
        reg = {r[0] for r in c.execute("SELECT business_date FROM clinic_register_day WHERE business_date>=? AND business_date<?", (lo, today))}
        dk = {r[0] for r in c.execute("SELECT DISTINCT day FROM day_check_tick WHERE state='live' AND act='dunno' AND day>=? AND day<?", (lo, today))}
        days = sorted({d for d, o in pushed.items() if o == "open"} | dk | {d for d in (exp & reg) if d not in pushed and (t.date() - _day(d)).days >= 2})
        DC = _mod("day_check", FIN) if days else None
        staff, pm, dn, nj = [], [], [], []
        for d in days:
            try:
                ck = DC.check_day(c, d)
            except Exception as ex:                                  # noqa: BLE001 -- the engine could not judge: said, not raised
                ck = dict(state="error: %s" % type(ex).__name__)
            if ck.get("state") != "checked":
                if d in exp and d in reg and (t.date() - _day(d)).days >= 2:
                    nj.append((d, str(ck.get("state"))))
                continue
            for x in ck.get("cards") or []:
                tk = x.get("tick") or None
                key = str(x.get("key") or "")
                if tk and str(tk.get("act")) == "dunno":
                    if clinic_days(d, t) > DAYCHK_OPEN_CD:
                        dn.append(d)
                elif not tk:
                    if key.startswith("pmiss:"):
                        if (t.date() - _day(d)).days > DAYCHK_OPEN_CD:
                            pm.append(d)
                    elif clinic_days(d, t) > DAYCHK_OPEN_CD:
                        staff.append(d)
    finally:
        c.close()
    src, out = stamp(t), []

    def _by(ds):
        z = {}
        for d in ds:
            z[d] = z.get(d, 0) + 1
        return "; ".join("%s %d" % (_dm(d), n) for d, n in sorted(z.items()))
    if pm:
        out.append(dict(key="pmiss", severity="S2", project="parent", last=src, what="A payment is missing on a parchi, days old",
                        need="Shavez or reception to enter the missing payment on the day check: %s%s" % (CHECK_URL, max(pm)),
                        evidence="%d line(s) open over %d days: %s" % (len(pm), DAYCHK_OPEN_CD, _by(pm))))
    if staff:
        out.append(dict(key="open lines", severity="S3", project="parent", last=src, what="Day-check lines are still open, days old",
                        evidence="%d line(s) with no tick over %d clinic days: %s (%s<day>)" % (len(staff), DAYCHK_OPEN_CD, _by(staff), CHECK_URL)))
    if dn:
        out.append(dict(key="dunno", severity="S3", project="parent", last=src, what="Lines marked 'don't know' wait for your word",
                        need="Your word on the line(s) marked 'don't know': %s%s" % (CHECK_URL, min(dn)),
                        evidence="%d line(s) over %d clinic days: %s" % (len(dn), DAYCHK_OPEN_CD, _by(dn))))
    if nj:
        out.append(dict(key="not judged", severity="S2", project="parent", last=src, what="The day check could not judge a day that has both its papers",
                        evidence="the Docterz export and the register are in, the check says: %s" % "; ".join("%s %s" % (_dm(d), s[:40]) for d, s in nj[:5])))
    kv_put(con, k_at, src, t)
    kv_put(con, k_items, json.dumps(out), t)
    return out, src


# ---------------------------------------------------------------------------------------- S1702_SPEED_REACH_PAGES: the speed of the pages
SPEED_SLOW, SPEED_VSLOW, SPEED_HOURS = 2.0, 5.0, (8, 21)       # seconds; the probe's hours (speed_probe.py, every 5 min 08:00-20:55)


def check_speed(t):
    """S1702 ('speed', D8 g, F-2227): speed_probe.py's runs -- seven pages opened as the owner every five minutes. In the last hour: a page over
    5 s twice -> S2; over 2 s three times -> S3. The probe silent for 30 minutes inside its hours -> S3. Seconds and addresses only."""
    inside = SPEED_HOURS[0] <= t.hour < SPEED_HOURS[1]
    try:
        d = _json(SRC["speed"])
    except Blind:
        d = {}
    if not d:
        if not inside or (t.hour, t.minute) < (8, 30):
            return [], stamp(t)
        raise Blind("the speed probe has not written %s yet" % SRC["speed"])
    at = parse(d.get("at"))
    src, out = d.get("at") or stamp(t), []
    if inside and (t.hour, t.minute) >= (8, 30) and (not at or hours(t, at) > 0.5):
        out.append(dict(key="probe silent", severity="S3", project="parent", last=src, what="The speed probe has not run for over 30 minutes",
                        evidence="its last run %s (cron every 5 min 08:00-20:55)" % (d.get("at") or "never")))
    by = {}
    for day_runs in (d.get("runs") or {}).values():
        for r in day_runs:
            ra = parse(r.get("at"))
            if not ra or hours(t, ra) > 1.0 or ra > t:
                continue
            for p, s, _c in r.get("rows") or []:
                if isinstance(s, (int, float)):
                    by.setdefault(p, []).append(s)
    for p, xs in sorted(by.items()):
        vs, sl = [x for x in xs if x > SPEED_VSLOW], [x for x in xs if x > SPEED_SLOW]
        if len(vs) >= 2:
            out.append(dict(key="very slow " + p, severity="S2", project=_speed_project(p), last=src, what="A page is very slow — %s" % p,
                            evidence="%d of %d opens over %g s in the last hour, the worst %.1f s" % (len(vs), len(xs), SPEED_VSLOW, max(xs))))
        elif len(sl) >= 3:
            out.append(dict(key="slow " + p, severity="S3", project=_speed_project(p), last=src, what="A page is slow — %s" % p,
                            evidence="%d of %d opens over %g s in the last hour, the worst %.1f s" % (len(sl), len(xs), SPEED_SLOW, max(xs))))
    return out, src


def _speed_project(p):
    return "nk" if p.startswith("/finance/lab") else "parent"


CHECKS = (("errors", check_errors), ("freshness", check_freshness), ("services", check_services), ("watchman", check_watchman),
          ("certs", check_certs), ("attendance", check_attendance), ("phone", check_phone), ("pharmacy-data", check_pharmacy),
          ("crawl", check_crawl), ("jobs", check_jobs), ("health", check_health), ("phones", check_phones), ("sites", check_sites),
          ("selftests", check_selftests), ("mails", check_mails), ("nightly", check_nightly), ("messages", check_messages),
          ("slips-book", check_slips), ("road", check_road), ("lab-urine", check_urine), ("lab-lock", check_lab_lock),
          ("lab-centre", check_lab_centre), ("once", check_once),
          ("pharm-bank", check_pharm_bank), ("pharm-cash", check_pharm_cash), ("medical-pc", check_medical), ("order-day", check_order_day),
          ("spine-compare", check_spine), ("scan-reader", check_scan_reader), ("scan-stationery", check_scan_stationery),
          ("scan-widget", check_scan_widget),
          ("bank-sms", check_bank_sms), ("staff-push", check_staff_push), ("money-flags", check_money_flags),
          ("statements", check_statements), ("day-check", check_day_check), ("speed", check_speed))
WITH_CON = ("phone", "pharmacy-data", "jobs", "nightly", "messages", "slips-book", "medical-pc", "order-day", "spine-compare", "staff-push", "day-check")


def run_all(con, t=None, only=None):
    t = t or now()
    ensure(con)
    said, blind = [], []
    for name, fn in CHECKS:
        if only and name not in only:
            continue
        try:
            items, src = fn(con, t) if name in WITH_CON else fn(t)
            o, k, c = reconcile(con, name, items, t)
            mark_check(con, name, True, "%d seen: %d new, %d again, %d closed" % (len(items), o, k, c), src)
            said.append("%s %d/%d/%d" % (name, o, k, c))
        except Blind as b:
            mark_check(con, name, False, str(b))
            blind.append(dict(key=name, severity="S2", what="The doctor cannot read its %s check" % name, project="parent", last=stamp(t),
                              evidence=str(b)[:280]))
            said.append("%s BLIND" % name)
        except Exception as ex:                                      # noqa: BLE001 -- one broken reader never stops the others
            con.rollback()
            mark_check(con, name, False, "the reader failed: %s" % type(ex).__name__)
            blind.append(dict(key=name, severity="S2", what="The doctor's %s check failed" % name, project="parent", last=stamp(t),
                              evidence="the reader failed: %s: %s" % (type(ex).__name__, re.sub(r"\d{6,}", "#", str(ex))[:200])))
            said.append("%s FAILED" % name)
        con.commit()
    if not only:
        reconcile(con, "doctor", blind, t)
        mark_check(con, "doctor", True, "%d source(s) not readable" % len(blind), stamp(t))
        con.commit()
    return "; ".join(said)


# ============================================================================================ the ladder's phone rung (S1623, protocol §4)
def quiet(t):
    a, b = QUIET
    hm = (t.hour, t.minute)
    return hm >= a or hm < b


def _push(title, body):
    """His own devices (the portal's Web Push, as the Clean-up plan's morning line). -> sent count."""
    sys.path.insert(0, PORTAL_DIR)
    import ring_common as rc                                         # noqa: PLC0415
    s, _f = rc.push_user("manoj", {"title": title, "body": body, "url": "/finance/console#s-doctor", "tag": "s1623-doctor", "ttl": 21600})
    return s


def _ntfy(title, body):
    """His private ntfy topic (as the error watch and the tax reminders). -> True when it took the message."""
    import urllib.request                                            # noqa: PLC0415
    sys.path.insert(0, FIN)
    import reports_watch                                             # noqa: PLC0415
    url = reports_watch._conf_url()
    if not url:
        return False
    urllib.request.urlopen(urllib.request.Request(url, data=body.encode("utf-8"), method="POST", headers={
        "Title": title.encode("ascii", "replace").decode("ascii"), "Priority": "high", "Tags": "rotating_light"}), timeout=20).read()
    return True


def ring(con, t=None, pusher=None, ntfy=None):
    """Every open S1 not yet told (new, re-opened, or promoted to S1) -> ONE message to his phone, all of them in it; never in the quiet
    hours (it waits for 06:30); a message no device or topic took leaves nothing marked, so the next run tries again. -> words."""
    t = t or now()
    ensure(con)
    if os.path.exists(RING_OFF):
        return "ring off"
    todo = rows(con, "state='open' AND severity='S1' AND rung_at=''")
    if not todo:
        return "nothing to ring"
    if quiet(t):
        return "%d S1 waiting for 06:30" % len(todo)
    todo.sort(key=lambda r: r["last_seen"], reverse=True)
    lines = ["%s (%s)" % (r["what"], dict(PROJECTS).get(r["project"], r["project"])) for r in todo[:4]]
    if len(todo) > 4:
        lines.append("and %d more" % (len(todo) - 4))
    title = "Clinic doctor: %d urgent" % len(todo)
    body = re.sub(r"\d{6,}", "#", "\n".join(lines) + "\nClaude fixes these at the next session. " + CARD_URL)[:900]
    how = ""
    try:
        if (pusher or _push)(title, body):
            how = "phone"
    except Exception as ex:                                          # noqa: BLE001 -- ntfy next
        how = ""
        print("S1623 push not sent: %s" % type(ex).__name__, file=sys.stderr)
    if not how:
        try:
            if (ntfy or _ntfy)(title, body):
                how = "ntfy"
        except Exception as ex:                                      # noqa: BLE001
            print("S1623 ntfy not sent: %s" % type(ex).__name__, file=sys.stderr)
    if not how:
        return "%d S1 NOT told (no device and no topic took it); tried again next run" % len(todo)
    at = stamp(t)
    for r in todo:
        con.execute("UPDATE clinic_finding SET rung_at=? WHERE id=?", (at, r["id"]))
        log(con, "doctor", r["id"], "rang", how)
    con.commit()
    return "rang %d S1 by %s" % (len(todo), how)


# ============================================================================================ reading (the card, the line)
def rows(con, where="1=1", args=()):
    return [dict(zip(COLS, r)) for r in con.execute("SELECT %s FROM clinic_finding WHERE %s" % (", ".join('"check"' if c == "check" else c for c in COLS), where), args)]


def card(con, t=None, project=None):
    t = t or now()
    ensure(con)
    pw, pa = ("1=1", ()) if not project else ("project=?", (project,))
    live = rows(con, "state IN ('open','treated','accepted') AND " + pw, pa)
    o = [r for r in live if r["state"] == "open"]
    o.sort(key=lambda r: r["last_seen"], reverse=True)                # newest first, then by severity (a stable sort keeps the order)
    o.sort(key=lambda r: SEV.index(r["severity"]) if r["severity"] in SEV else 9)
    need = [r for r in o if r["need"]]
    since = stamp(t - dt.timedelta(days=7))
    fixed = rows(con, "state='fixed' AND closed_at>=? AND " + pw, (since,) + pa)
    fixed.sort(key=lambda r: r["closed_at"], reverse=True)
    checks = [dict(zip(("check", "last_run", "ok", "note", "source_at"), r)) for r in con.execute(
        "SELECT \"check\", last_run, ok, note, source_at FROM clinic_check ORDER BY \"check\"")]
    n = {s: sum(1 for r in o if r["severity"] == s) for s in SEV}
    return dict(ok=True, kit=KIT, at=stamp(t), counts=n, open_n=len(o), needs=need, open=[r for r in o if not r["need"]],
                treated=sorted((r for r in live if r["state"] == "treated"), key=lambda r: r["last_seen"], reverse=True),
                accepted=sorted((r for r in live if r["state"] == "accepted"), key=lambda r: r["last_seen"], reverse=True),
                fixed=fixed[:40], checks=checks, projects=[dict(key=k, name=v) for k, v in PROJECTS], line=line(con, t, project))


def line(con, t=None, project=None):
    """The morning line: one sentence, plain English."""
    pw, pa = ("1=1", ()) if not project else ("project=?", (project,))
    o = rows(con, "state='open' AND " + pw, pa)
    tr = con.execute("SELECT COUNT(*) FROM clinic_finding WHERE state='treated' AND " + pw, pa).fetchone()[0]
    nd = [r for r in o if r["need"]]
    n = {s: sum(1 for r in o if r["severity"] == s) for s in SEV}
    if not o:
        s = "Doctor: nothing open"
    else:
        s = "Doctor: %d open (S1 %d · S2 %d · S3 %d)" % (len(o), n["S1"], n["S2"], n["S3"])
        top = sorted(o, key=lambda r: (SEV.index(r["severity"]) if r["severity"] in SEV else 9, r["last_seen"]))[0]
        if top["severity"] != "S3":
            s += "; first: %s" % top["what"]
    if tr:
        s += "; %d treated by itself" % tr
    s += "; needs you: %s." % ("; ".join(r["need"] for r in nd[:2]) if nd else "nothing")
    return s[:300]


# ============================================================================================ his buttons
def change(con, b, by):
    ensure(con)
    act = str(b.get("act") or "")
    try:
        fid = int(b.get("id"))
    except (TypeError, ValueError):
        raise ValueError("no such finding")
    r = con.execute("SELECT state, note FROM clinic_finding WHERE id=?", (fid,)).fetchone()
    if r is None:
        raise ValueError("no such finding")
    at = stamp()
    if act == "accept":
        why = " ".join(str(b.get("text") or "").split())[:300]
        if len(why) < 3:
            raise ValueError("say in a few words why it stays")
        if r[0] not in ("open", "treated", "accepted"):
            raise ValueError("this finding is closed")
        con.execute("UPDATE clinic_finding SET state='accepted', note=?, updated_at=? WHERE id=?", ("%s (%s, %s)" % (why, by, at[:16]), at, fid))
        say = "It stays. The doctor will not raise it again."
    elif act == "reopen":
        if r[0] != "accepted":
            raise ValueError("only a finding that stays can be watched again")
        con.execute("UPDATE clinic_finding SET state='open', note='', updated_at=? WHERE id=?", (at, fid))
        say = "Watched again."
    else:
        raise ValueError("no such button")
    log(con, by, fid, act, str(b.get("text") or "")[:200])
    con.commit()
    return say


# ============================================================================================ the doors
def init(app, db_getter, require_fn, unit="packs"):
    from flask import Blueprint, Response, jsonify, request            # noqa: PLC0415
    bp = Blueprint("doctor_card", __name__)

    def out(d, code=200):
        r = jsonify(d)
        r.headers["Cache-Control"] = "no-store"
        return r, code

    def pj():
        p = request.args.get("project") or ""
        return p if p in dict(PROJECTS) else None

    @bp.route("/finance/console/api/doctor")
    def doctor_get():
        _u, err = require_fn("checker", unit=unit)
        if err:
            return err
        con = db_getter()
        try:
            return out(card(con, project=pj()))
        except sqlite3.Error as e:
            print("S1621 doctor card not read: %r" % (e,), file=sys.stderr)
            return out(dict(ok=False, error="not read, try again in a minute"), 503)

    @bp.route("/finance/console/api/doctor", methods=["POST"])
    def doctor_post():
        u, err = require_fn("checker", unit=unit)
        if err:
            return err
        b = request.get_json(silent=True)
        if not isinstance(b, dict):
            return out(dict(ok=False, error="nothing was sent"), 400)
        con = db_getter()
        try:
            say = change(con, b, str((u or {}).get("user") or "manoj"))
        except ValueError as e:
            con.rollback()
            return out(dict(ok=False, error=str(e)), 400)
        except sqlite3.Error as e:
            con.rollback()
            print("S1621 doctor change not saved: %r" % (e,), file=sys.stderr)
            return out(dict(ok=False, error="not saved, try again in a minute"), 503)
        return out(dict(card(con), note=say, id=b.get("id")))

    @bp.route("/finance/console/api/doctor/rows")
    def doctor_rows():
        """S1627: the health page's rows and the lab PC's row, for the doctor's 15-minute run on this box. Only the box's own cron
        token opens it (no login does): the rows name systems, never a patient."""
        import hmac                                                  # noqa: PLC0415
        fa = sys.modules.get("finance_app")
        tok = str(getattr(fa, "CRON_TOKEN", "") or os.environ.get("FINANCE_CRON_TOKEN", ""))
        given = str(request.headers.get("X-Finance-Cron") or "")
        if not tok or not given or not hmac.compare_digest(given, tok):
            return out(dict(ok=False, error="not permitted"), 403)
        d = dict(ok=True, kit="S1627_DOCTOR_WIDE", at=stamp())
        try:
            d["health"] = fa._health_state(db_getter()) if fa is not None and hasattr(fa, "_health_state") else None
        except Exception as e:                                       # noqa: BLE001 -- said, not raised
            d["health"], d["health_error"] = None, type(e).__name__
        try:
            pk = sys.modules.get("pc_kits")
            d["labpc"] = pk._lab_row() if pk is not None and hasattr(pk, "_lab_row") else None
            try:                                                     # S1650: the heartbeat's own time, for the morning rule (D1690)
                with open(getattr(pk, "LAB_BEAT", "/root/labdata/lab_heartbeat.json"), encoding="utf-8") as fh:
                    d["labpc_heard"] = str((json.load(fh) or {}).get("received_ist") or "")[:19]
            except Exception:                                        # noqa: BLE001 -- no time: the row is judged as before
                d["labpc_heard"] = ""
        except Exception as e:                                       # noqa: BLE001
            d["labpc"], d["labpc_error"] = None, type(e).__name__
        return out(d)

    @bp.route("/finance/console/doctor.js")
    def doctor_js():
        _u, err = require_fn("checker", unit=unit)
        if err:
            return err
        r = Response(JS, mimetype="application/javascript")
        r.headers["Cache-Control"] = "no-cache"
        return r

    app.register_blueprint(bp)
    print("doctor_core mounted S1621", file=sys.stderr)
    try:                                                             # S1652: the once-only key on the parent's money saves
        sys.path.insert(0, FIN)
        import once_save                                             # noqa: PLC0415

        def _who():
            fa = sys.modules.get("finance_app")
            try:
                return str((fa.current_user() or {}).get("user") or "").strip().lower() if fa is not None else ""
            except Exception:                                        # noqa: BLE001
                return ""
        once_save.init(app, _who)
    except Exception as ex:                                          # noqa: BLE001 -- the saves then work exactly as before
        print("doctor_core: once_save NOT mounted: %r" % (ex,), file=sys.stderr)


JS = r"""/* S1621_DOCTOR_CARD -- the Doctor card on the Command console, beside the Clean-up plan (the same machinery as plan.js). Drawn once and
kept: the console hands it a place at every drawing (doctorPut). English; no patient data reaches it. */
(function(){
var D=null,node=null,host=null,opened={},openRow=0,folds={},draft={},said={};
var MON=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'],PN={parent:'Clinic',sanj:'Sanjeevni',nk:'NK Pathology',scan:'Scan App'};
var CN={errors:'Pages refused or failed',freshness:'Feeds and backups on time',services:'The server\u2019s parts',watchman:'The watchman',certs:'Certificates',attendance:'Attendance machine',phone:'Reception phone check','pharmacy-data':'Pharmacy data',crawl:'Pages and their addresses',jobs:'Scheduled jobs',health:'The health page',phones:'The lab mobile',sites:'The sites answer',selftests:'The code\u2019s self-tests',mails:'The daily report mails',nightly:'Your PC\u2019s nightly',messages:'The reception phone\u2019s messages','slips-book':'The parchi books',road:'The money road\u2019s copy','lab-urine':'NK urine done later','lab-lock':'NK lab.db held long','lab-centre':'NK centre samples on the way',once:'Saves sent twice','pharm-bank':'Sanjeevni bank receipts','pharm-cash':'Counter cash received','medical-pc':'The medical PC','order-day':'Order days','spine-compare':'The item spine against Marg','scan-reader':'The scan app\u2019s reader','scan-stationery':'Stationery numbers','scan-widget':'The scanner widget','bank-sms':'The bank SMS from the phone','staff-push':'Staff phones that get notifications','money-flags':'Old money flags','statements':'Bank and card statements','day-check':'The day check\u2019s open lines',speed:'How fast the pages open',doctor:'The doctor itself'};
function el(t,c,x){var e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e;}
function dh(s){var m=/^\d{4}-(\d\d)-(\d\d)[ T](\d\d:\d\d)?/.exec(String(s||''));return m?(Number(m[2])+'-'+MON[Number(m[1])-1]+(m[3]?' '+m[3]:'')):'';}
var css=el('style',null,
'.dc .in{background:var(--paper,#fff);border-top:1px solid var(--line)}.dc .gh{display:flex;justify-content:space-between;align-items:baseline;padding:12px 12px 6px;font-size:.75rem;font-weight:700;letter-spacing:.05em;text-transform:uppercase;color:var(--muted)}'+
'.dc .ln{padding:10px 12px;font-size:.92rem;border-top:1px solid var(--line)}.dc .rw{display:grid;grid-template-columns:44px minmax(0,1fr) auto;gap:10px;align-items:center;width:100%;min-height:46px;padding:8px 12px;border:0;border-top:1px solid var(--line);background:var(--paper,#fff);color:var(--fg);font:inherit;text-align:left;cursor:pointer}'+
'.dc .rw.nd{background:var(--warn-soft)}.dc .sv{font-size:.75rem;font-weight:700;border-radius:6px;padding:2px 6px;text-align:center;background:var(--chip);color:var(--muted)}.dc .sv.S1{background:var(--bad-soft);color:var(--bad)}.dc .sv.S2{background:var(--warn-soft);color:var(--warn)}'+
'.dc .wh{display:block;font-size:.92rem;line-height:1.35;overflow-wrap:anywhere}.dc .ny{display:block;font-size:.84rem;font-weight:600;color:var(--warn)}.dc .sm{display:block;font-size:.76rem;color:var(--muted);overflow-wrap:anywhere}.dc .rt{color:var(--muted)}'+
'.dc .op{padding:4px 12px 12px;display:flex;flex-direction:column;gap:8px;background:var(--paper,#fff)}.dc .op .ev{font-size:.84rem;color:var(--fg);overflow-wrap:anywhere}.dc .op .r{display:flex;gap:8px;flex-wrap:wrap}'+
'.dc .op button{font:inherit;font-size:.86rem;font-weight:600;min-height:42px;padding:0 16px;border-radius:8px;border:1px solid var(--accent);background:var(--paper,#fff);color:var(--accent);cursor:pointer}.dc .op button.s{background:var(--accent);color:#fff}.dc .op button:disabled{opacity:.55}'+
'.dc .op input{flex:1 1 180px;min-width:0;font:inherit;font-size:1rem;min-height:42px;border:1px solid var(--line);border-radius:8px;padding:0 12px}.dc .op .sd{font-size:.82rem;font-weight:600;color:var(--warn)}'+
'.dc details.fd{border-top:1px solid var(--line)}.dc details.fd>summary{list-style:none;cursor:pointer;display:flex;justify-content:space-between;align-items:center;gap:8px;min-height:46px;padding:0 12px;font-size:.88rem;font-weight:600}.dc details.fd>summary::-webkit-details-marker{display:none}.dc details.fd>summary span+span{color:var(--muted);white-space:nowrap}'+
'.dc .dn{display:grid;grid-template-columns:96px minmax(0,1fr);gap:10px;padding:7px 12px;border-top:1px solid var(--line);font-size:.86rem;color:var(--muted)}.dc .no{padding:8px 12px;border-top:1px solid var(--line);font-size:.86rem;color:var(--muted)}.dc .cnt.b{color:var(--bad);background:var(--bad-soft)}'+
'@media (min-width:600px){.dc .op{padding-left:66px}}');
document.head.appendChild(css);
function post(b,box){if(box)box.querySelectorAll('button').forEach(function(x){x.disabled=true;});
 return fetch('/finance/console/api/doctor',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)}).then(function(r){return r.json().catch(function(){return {ok:false,error:'the server answered '+r.status};});}).catch(function(){return {ok:false,error:'the server did not answer'};})
 .then(function(d){said={};if(d&&d.ok){D=d;said[b.id]=d.note||'Saved.';delete draft[b.id];}else said[b.id]='Not saved: '+((d&&d.error)||'try again');draw();});}
function row(f){var w=el('div'),b=el('button','rw'+(f.need?' nd':'')),m=el('span'),o=openRow===f.id;b.type='button';b.setAttribute('aria-expanded',o?'true':'false');
 b.appendChild(el('span','sv '+f.severity,f.state==='open'?f.severity:(f.state==='treated'?'self':'stays')));
 m.appendChild(el('span','wh',f.what||f.key));if(f.need)m.appendChild(el('span','ny','Needs you: '+f.need));
 m.appendChild(el('span','sm',[PN[f.project]||f.project,CN[f.check]||f.check,'seen '+dh(f.last_seen)+(f.count>1?(' · '+f.count+' times since '+dh(f.first_seen)):'')].join(' · ')));b.appendChild(m);
 b.appendChild(el('span','rt',o?'\u25B4':'\u25BE'));b.onclick=function(){openRow=o?0:f.id;said={};draw();};w.appendChild(b);
 if(o){var x=el('div','op');x.appendChild(el('div','ev',f.evidence));if(f.note)x.appendChild(el('div','sm','Why it stays: '+f.note));
  var q=el('div','r');
  if(f.state==='accepted'){var z=el('button',null,'Watch it again');z.type='button';z.onclick=function(){post({act:'reopen',id:f.id},x);};q.appendChild(z);}
  else{var i=el('input','dcnote');i.type='text';i.maxLength=300;i.placeholder='If it is fine as it is: why, in a few words';i.setAttribute('aria-label','Why it stays');i.value=draft[f.id]||'';i.oninput=function(){draft[f.id]=i.value;};
   var sv=el('button','s','It stays');sv.type='button';sv.onclick=function(){post({act:'accept',id:f.id,text:i.value},x);};i.onkeydown=function(e){if(e.key==='Enter'){e.preventDefault();sv.click();}};q.appendChild(i);q.appendChild(sv);}
  x.appendChild(q);if(said[f.id])x.appendChild(el('span','sd',said[f.id]));w.appendChild(x);}
 return w;}
function fold(k,t,n,kids){var d=el('details','fd'),s=el('summary');s.appendChild(el('span',null,t));s.appendChild(el('span',null,n+' \u25BE'));d.appendChild(s);kids.forEach(function(x){d.appendChild(x);});if(folds[k])d.open=true;d.addEventListener('toggle',function(){folds[k]=d.open;});return d;}
function gh(t,r){var g=el('div','gh');g.appendChild(el('span',null,t));g.appendChild(el('span',null,r));return g;}
function draw(){if(!node){node=el('details','sec dc');node.id='s-doctor';node.addEventListener('toggle',function(e){if(e.target===node)opened.c=node.open;});}
 node.textContent='';var s=el('summary');s.appendChild(el('span','caret','\u25B8'));var nm=el('span','name');nm.appendChild(el('span','nm','Doctor'));s.appendChild(nm);node.appendChild(s);
 if(!D){s.appendChild(el('span','cnt','not read'));var z=el('div','in');z.appendChild(el('div','no','The doctor could not be read just now. It is asked for again in two minutes.'));node.appendChild(z);put();return;}
 var c=D.counts||{};if(D.needs.length)s.appendChild(el('span','cnt w',D.needs.length+(D.needs.length===1?' needs you':' need you')));
 if(c.S1)s.appendChild(el('span','cnt b',c.S1+' urgent'));if(D.open_n)s.appendChild(el('span','cnt',D.open_n+' open'));else s.appendChild(el('span','cnt g','all well'));
 var b=el('div','in');b.appendChild(el('div','ln',D.line));
 b.appendChild(gh('Needs you',String(D.needs.length)));if(D.needs.length)D.needs.forEach(function(f){b.appendChild(row(f));});else b.appendChild(el('div','no','Nothing. What is open below is Claude\u2019s to fix at the next session.'));
 b.appendChild(gh('Open, most urgent first',String(D.open.length)));if(D.open.length)D.open.forEach(function(f){b.appendChild(row(f));});else b.appendChild(el('div','no','Nothing open.'));
 b.appendChild(fold('tr','Treated by itself',String(D.treated.length),D.treated.length?D.treated.map(row):[el('div','no','Nothing in the last day.')]));
 b.appendChild(fold('ac','It stays (known, not a fault)',String(D.accepted.length),D.accepted.length?D.accepted.map(row):[el('div','no','None.')]));
 b.appendChild(fold('fx','Fixed, last 7 days',String(D.fixed.length),D.fixed.length?D.fixed.map(function(f){var d=el('div','dn');d.appendChild(el('span',null,dh(f.closed_at)));d.appendChild(el('span',null,'\u2713 '+(f.what||f.key)+(f.kit?(' \u2014 by '+f.kit):' \u2014 cleared by itself')));return d;}):[el('div','no','None.')]));
 b.appendChild(fold('ck','The checks',String(D.checks.length),D.checks.map(function(k){var d=el('div','dn');d.appendChild(el('span',null,dh(k.last_run)));d.appendChild(el('span',null,(k.ok?'\u2713 ':'\u26A0 ')+(CN[k.check]||k.check)+' \u2014 '+k.note));return d;})));
 node.appendChild(b);put();}
function put(){if(!host||!node)return;if(node.parentNode!==host)host.appendChild(node);if(opened.c!==undefined)node.open=opened.c;else if(D&&(D.needs.length||(D.counts||{}).S1))node.open=true;}
window.doctorPut=function(h){host=h;put();};if(window.doctorHost)host=window.doctorHost;
var busy=false,first=true;
function load(){if(busy)return;var a=document.activeElement;if(D&&a&&a.className==='dcnote')return;busy=true;
 fetch('/finance/console/api/doctor',{credentials:'same-origin',cache:'no-store'}).then(function(r){return (r.ok&&(r.headers.get('Content-Type')||'').indexOf('json')>=0)?r.json():null;}).catch(function(){return null;}).then(function(d){busy=false;
  if(d&&d.ok)D=d;else if(D)return;if(first&&location.hash==='#s-doctor')opened.c=true;draw();if(first&&location.hash==='#s-doctor')setTimeout(function(){node.scrollIntoView({block:'start'});},400);first=false;});}
load();setInterval(function(){if(!document.hidden)load();},120000);document.addEventListener('visibilitychange',function(){if(!document.hidden)load();});
})();
"""


def main(argv):
    if argv[:1] == ["--run"]:
        if os.path.exists(OFF):
            print("%s doctor: off (%s)" % (stamp(), OFF))
            return 0
        con = sqlite3.connect(DB, timeout=30)
        try:
            print("%s doctor %s: %s | %s | %s" % (stamp(), KIT, run_all(con), ring(con), line(con)))
            try:                                                     # S1784: a purchase report set aside -> Amir is asked for it again, once a day
                import stock_ask                                     # noqa: PLC0415
                print("%s %s" % (stamp(), stock_ask.tick(con)))
            except Exception as ex:                                  # noqa: BLE001 -- never the doctor's own run
                print("S1784 stock_ask failed: %s" % type(ex).__name__, file=sys.stderr)
        finally:
            con.close()
        return 0
    if argv[:1] in (["--list"], ["--line"], ["--fixed"]):
        con = sqlite3.connect(DB, timeout=30)
        try:
            ensure(con)
            if argv[0] == "--fixed":
                try:
                    ck, key = argv[1], argv[2]
                    kit, since = argv[argv.index("--kit") + 1], argv[argv.index("--since") + 1]
                except (IndexError, ValueError):
                    print("by hand: --fixed <check> \"<key>\" --kit <KIT> --since \"YYYY-MM-DD HH:MM\"")
                    return 2
                if parse(since) is None:
                    print("not recorded: the time is not as YYYY-MM-DD HH:MM")
                    return 2
                con.execute("INSERT INTO clinic_fix (\"check\", key, kit, since) VALUES (?,?,?,?) ON CONFLICT(\"check\", key) DO UPDATE SET kit=excluded.kit, "
                            "since=excluded.since", (ck, key, kit[:40], stamp(parse(since))))
                con.commit()
                print("recorded: %s / %s fixed by %s since %s" % (ck, key, kit, stamp(parse(since))))
                return 0
            if argv[0] == "--line":
                print(line(con))
                return 0
            w = "1=1" if "--all" in argv else "state IN ('open','treated','accepted')"
            for r in sorted(rows(con, w), key=lambda r: (r["state"], r["severity"], r["last_seen"])):
                print("%-4d %-8s %-2s %-13s %-6s %s | %s" % (r["id"], r["state"], r["severity"], r["check"], r["project"], r["key"][:70], r["evidence"][:90]))
            print(line(con))
        finally:
            con.close()
        return 0
    print("by hand: --run | --list [--all] | --line | --fixed <check> \"<key>\" --kit <KIT> --since \"YYYY-MM-DD HH:MM\"")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

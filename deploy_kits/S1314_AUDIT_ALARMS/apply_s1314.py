#!/usr/bin/env python3
"""apply_s1314.py -- kit S1314_AUDIT_ALARMS (session S697, the parent, 14-Dec-2026). Run ONLY by install_S1314_AUDIT_ALARMS.sh.

The owner's 'Yes, build now' (07:3x 14-Dec) on the weekly audit's asks (AUDIT_RUN_2026-12-14_slice1):
  A. AF-19: a read-only view msgs_inbound (the inbound rows' time only) in the WhatsApp inbox store, so freshness.py can watch
     that patient messages keep arriving -- /root/wa/wa_inbox/inbox.db. No row in the inbox changes; the store gains one view.
  B. AF-47 + AF-19: two legs appended to /root/finance/freshness_legs.json (the config file; freshness.py is NOT changed):
     'online booking watcher' (online_booking_state.json last_ok, 2 h) and 'WhatsApp from patients arriving' (msgs_inbound.ts, 30 h).
  C. AF-16: /root/wa/clinic_health_report.py gains ONE information line 'BACKUP COPIES' in the 08:00 mail: tonight's off-box
     copy's file count against this month's keep-forever copy's (from the backup's own summary log). It never raises ATTENTION.
Each file: FROM pin checked, backup .bak_S1314_<from8> kept, TO pin checked after writing. --undo puts back only what is this kit's.
Prints no patient data. Exit 0 = done / already done; 2 = refused (nothing changed by the refused part)."""
import hashlib, json, os, py_compile, shutil, sqlite3, sys

DRY = os.environ.get("DRY", "0") == "1"
UNDO = "--undo" in sys.argv
INBOX = os.environ.get("S1314_INBOX", "/root/wa/wa_inbox/inbox.db")
LEGS = os.environ.get("S1314_LEGS", "/root/finance/freshness_legs.json")
HEALTH = os.environ.get("S1314_HEALTH", "/root/wa/clinic_health_report.py")
TAG = "S1314"

LEGS_FROM, LEGS_TO = "330f943d", os.environ.get("S1314_LEGS_TO", "")
HEALTH_FROM, HEALTH_TO = "648608c8", os.environ.get("S1314_HEALTH_TO", "")

NEW_LEGS = [
    {"name": "online booking watcher", "group": "Console and calls", "kind": "state_json",
     "target": "/root/finance/online_booking_state.json", "field": "last_ok", "max_age_h": 2,
     "note": "S1314 (audit AF-47) · online_booking.py every 3 minutes reads the 'paid online' booking mails and shows staff whom "
             "to call · red when it has not finished a good run for 2 hours"},
    {"name": "WhatsApp from patients arriving", "group": "Console and calls", "kind": "sqlite_max",
     "target": "/root/wa/wa_inbox/inbox.db", "table": "msgs_inbound", "column": "ts",
     "max_age_h": 30,
     "note": "S1314 (audit AF-19) · the newest patient WhatsApp in the inbox store (a read-only view of the inbound rows) · "
             "red when none has arrived for 30 hours: MyOperator's push or the receiver has likely stopped"},
]
LEG_NAMES = [l["name"] for l in NEW_LEGS]

VIEW_SQL = "CREATE VIEW IF NOT EXISTS msgs_inbound AS SELECT ts FROM msgs WHERE dir = 'in'"

H_BLOCK = '''# S1314 (audit AF-16): the backup's own summary log -> one information line in the mail (never ATTENTION)
STATE_SUMMARY = os.environ.get("S1314_STATE_SUMMARY", "/root/state_backup/clinic_state_backup.summary.log")


def backup_gap_line():
    """Tonight's off-box copy against this month's keep-forever copy, in files. The keep-forever copy is retaken on the
    1st; a store added since then is only in the nightly until then -- shown, so it is seen, never counted as a fault."""
    import re as _re
    try:
        with open(STATE_SUMMARY, errors="replace") as f:
            rows = [l.strip() for l in f if " OK files=" in l]
    except Exception as e:
        return u"\\u2014 the backup summary could not be read (%s)" % str(e)[:50]
    if not rows:
        return u"\\u2014 no backup summary yet"

    def _files(l):
        m = _re.search(r"files=(\\d+)", l)
        return int(m.group(1)) if m else None
    n = _files(rows[-1])
    mon = [l for l in rows if "monthly=yes" in l]
    if n is None:
        return u"\\u2014 the newest backup line has no file count"
    if not mon:
        return u"nightly %d files \\u00b7 no keep-forever copy recorded yet" % n
    m, mday = _files(mon[-1]), mon[-1][:10]
    if m is None:
        return u"nightly %d files \\u00b7 the keep-forever line has no file count" % n
    s = u"nightly of %s: %d files \\u00b7 keep-forever copy of %s: %d files" % (rows[-1][:10], n, mday, m)
    if n > m:
        s += u" \\u00b7 %d more files than the keep-forever copy (it is retaken on the 1st)" % (n - m)
    return s


'''
H_ANCHOR_BLOCK = "# ---------------------------------------------------------------------------\n# Report assembly\n"
H_ANCHOR_CALL = "    # --- watchman actions in last 24h ---\n"
H_CALL = ("    # --- S1314 (AF-16): the two backup copies, information only ---\n"
          "    try:\n"
          "        backup_line = backup_gap_line()\n"
          "    except Exception as _bx:                             # never costs the mail\n"
          "        backup_line = u\"\\u2014 could not be read (%s)\" % str(_bx)[:50]\n\n")
H_ANCHOR_LINE = "    lines.extend(fresh_extra)\n"
H_LINE = "    lines.append(\"BACKUP COPIES ............ %s\" % backup_line)\n"


def md5(p):
    with open(p, "rb") as f:
        return hashlib.md5(f.read()).hexdigest()


def say(*a):
    print("      " + " ".join(str(x) for x in a), flush=True)


def refuse(msg):
    print("!! " + msg, flush=True)
    sys.exit(2)


def part_view():
    if not os.path.exists(INBOX):
        refuse("the WhatsApp inbox store %s is not there -- nothing changed" % INBOX)
    con = sqlite3.connect(INBOX, timeout=20)
    try:
        has = con.execute("SELECT sql FROM sqlite_master WHERE type='view' AND name='msgs_inbound'").fetchone()
        if UNDO:
            if has and DRY:
                say("DRY: would drop the view msgs_inbound")
            elif has:
                con.execute("DROP VIEW msgs_inbound"); con.commit(); say("view msgs_inbound dropped")
            else:
                say("view msgs_inbound: not there")
            return
        if not con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='msgs'").fetchone():
            refuse("the inbox store has no msgs table -- nothing changed")
        if has:
            say("view msgs_inbound: ALREADY there")
        elif DRY:
            say("DRY: would add the view msgs_inbound")
        else:
            con.execute(VIEW_SQL); con.commit(); say("view msgs_inbound added")
        if not DRY:
            r = con.execute("SELECT count(*), max(ts) FROM msgs_inbound").fetchone()
            say("inbound rows %d, newest %s" % (r[0], str(r[1])[:16]))
    finally:
        con.close()


def part_legs():
    cur = md5(LEGS)
    bak = LEGS + ".bak_%s_%s" % (TAG, LEGS_FROM)
    if UNDO:
        if LEGS_TO and cur.startswith(LEGS_TO) and os.path.exists(bak):
            if DRY:
                say("DRY: would put back", bak)
            else:
                shutil.copy2(bak, LEGS); say("freshness_legs.json put back", md5(LEGS)[:8])
        elif cur.startswith(LEGS_FROM):
            say("freshness_legs.json: already as before")
        else:
            refuse("freshness_legs.json is %s, neither this kit's nor the one before -- left as it is" % cur[:8])
        return
    with open(LEGS, encoding="utf-8") as f:
        raw = f.read()
    d = json.loads(raw)
    names = [l.get("name") for l in d.get("legs", [])]
    if all(n in names for n in LEG_NAMES):
        say("freshness_legs.json: ALREADY has both legs (%s)" % cur[:8]); return
    if not cur.startswith(LEGS_FROM):
        refuse("freshness_legs.json is %s, not %s -- nothing changed (read the live file again)" % (cur[:8], LEGS_FROM))
    if any(n in names for n in LEG_NAMES):
        refuse("freshness_legs.json has one of the two legs already -- nothing changed")
    if json.dumps(d, indent=1, ensure_ascii=False) != raw:
        refuse("freshness_legs.json is not in the shape it was read in -- nothing changed")
    d["legs"].extend(NEW_LEGS)
    out = json.dumps(d, indent=1, ensure_ascii=False)
    if DRY:
        say("DRY: would add 2 legs (%d -> %d)" % (len(names), len(d["legs"]))); return
    shutil.copy2(LEGS, bak)
    tmp = LEGS + ".s1314tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(out)
    json.load(open(tmp, encoding="utf-8"))
    os.replace(tmp, LEGS)
    now = md5(LEGS)
    if LEGS_TO and not now.startswith(LEGS_TO):
        shutil.copy2(bak, LEGS)
        refuse("freshness_legs.json came out %s, not %s -- put back" % (now[:8], LEGS_TO))
    say("freshness_legs.json %s -> %s (%d legs)" % (LEGS_FROM, now[:8], len(d["legs"])))


def part_health():
    cur = md5(HEALTH)
    bak = HEALTH + ".bak_%s_%s" % (TAG, HEALTH_FROM)
    if UNDO:
        if HEALTH_TO and cur.startswith(HEALTH_TO) and os.path.exists(bak):
            if DRY:
                say("DRY: would put back", bak)
            else:
                shutil.copy2(bak, HEALTH); say("clinic_health_report.py put back", md5(HEALTH)[:8])
        elif cur.startswith(HEALTH_FROM):
            say("clinic_health_report.py: already as before")
        else:
            refuse("clinic_health_report.py is %s, neither this kit's nor the one before -- left as it is" % cur[:8])
        return
    with open(HEALTH, encoding="utf-8") as f:
        src = f.read()
    if "def backup_gap_line" in src:
        say("clinic_health_report.py: ALREADY has the line (%s)" % cur[:8]); return
    if not cur.startswith(HEALTH_FROM):
        refuse("clinic_health_report.py is %s, not %s -- nothing changed" % (cur[:8], HEALTH_FROM))
    for a in (H_ANCHOR_BLOCK, H_ANCHOR_CALL, H_ANCHOR_LINE):
        if src.count(a) != 1:
            refuse("clinic_health_report.py: an anchor is not there exactly once -- nothing changed")
    new = src.replace(H_ANCHOR_BLOCK, H_BLOCK + H_ANCHOR_BLOCK, 1)
    new = new.replace(H_ANCHOR_CALL, H_CALL + H_ANCHOR_CALL, 1)
    new = new.replace(H_ANCHOR_LINE, H_ANCHOR_LINE + H_LINE, 1)
    if DRY:
        say("DRY: would add the BACKUP COPIES line"); return
    tmp = HEALTH + ".s1314tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(new)
    try:
        py_compile.compile(tmp, doraise=True, cfile=tmp + "c")
    except py_compile.PyCompileError as e:
        os.remove(tmp)
        refuse("the new clinic_health_report.py does not compile -- nothing changed (%s)" % str(e)[:120])
    finally:
        if os.path.exists(tmp + "c"):
            os.remove(tmp + "c")
    shutil.copy2(HEALTH, bak)
    shutil.copymode(HEALTH, tmp)
    os.replace(tmp, HEALTH)
    now = md5(HEALTH)
    if HEALTH_TO and not now.startswith(HEALTH_TO):
        shutil.copy2(bak, HEALTH)
        refuse("clinic_health_report.py came out %s, not %s -- put back" % (now[:8], HEALTH_TO))
    say("clinic_health_report.py %s -> %s" % (HEALTH_FROM, now[:8]))


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "all"
    if what == "all" and not UNDO:                       # every file at a known pin BEFORE anything is written
        lc = md5(LEGS)
        if not lc.startswith(LEGS_FROM) and not (LEGS_TO and lc.startswith(LEGS_TO)):
            refuse("freshness_legs.json is %s, not %s -- nothing changed (read the live file again)" % (lc[:8], LEGS_FROM))
        hc = md5(HEALTH)
        if not hc.startswith(HEALTH_FROM) and not (HEALTH_TO and hc.startswith(HEALTH_TO)):
            refuse("clinic_health_report.py is %s, not %s -- nothing changed (read the live file again)" % (hc[:8], HEALTH_FROM))
    if what in ("view", "all") and not UNDO:
        part_view()
    if what in ("legs", "all"):
        part_legs()
    if what in ("health", "all"):
        part_health()
    if what in ("view", "all") and UNDO:
        part_view()

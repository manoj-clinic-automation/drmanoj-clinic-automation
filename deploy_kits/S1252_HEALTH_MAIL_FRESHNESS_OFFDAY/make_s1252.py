#!/usr/bin/env python3
"""make_s1252.py -- S1252_HEALTH_MAIL_FRESHNESS_OFFDAY (the parent, S682, 13-Dec-2026). Remakes both TOs from the LIVE bytes.
  python3 make_s1252.py <live clinic_health_report.py> <live docterz_missing_alert.py> <outdir>
Refuses (exit 2) unless each FROM pin matches and every anchor occurs exactly once."""
import hashlib, os, sys
FROM = {"clinic_health_report.py": "670d8388", "docterz_missing_alert.py": "475db691"}


def rep(t, old, new, what):
    if t.count(old) != 1:
        sys.stderr.write("anchor %s found %d times\n" % (what, t.count(old)))
        sys.exit(2)
    return t.replace(old, new)


def health(t):
    t = rep(t, '''import os
import sys
import subprocess
import datetime
''', '''import os
import sys
import json
import time
import subprocess
import datetime
''', "imports")
    t = rep(t, '''# Disk thresholds (percent used)''', '''# S1252 (F-1993): the server's watched feeds -- freshness.py's own record, read-only
FRESH_JSON    = os.environ.get("S1252_FRESH_JSON", "/root/finance/freshness.json")
FRESH_STATE   = os.environ.get("S1252_FRESH_STATE", "/root/finance/freshness.state.json")
FRESH_OLD_H   = 30

# Disk thresholds (percent used)''', "fresh consts")
    t = rep(t, '''# ---------------------------------------------------------------------------
# Report assembly''', '''def freshness_lines(now, attention):
    """S1252 (F-1993): one line for the mail + detail lines. When the Marg feeds died on 02-Dec, freshness.py shouted STALE two
    mornings and this mail said ALL GREEN. A STALE / NEVER / ERROR leg, or a record older than 30 h, goes to ANYTHING NEEDING YOU;
    a leg shouted today or yesterday that is fine now is named, not counted."""
    extra = []
    try:
        with open(FRESH_JSON) as f:
            fj = json.load(f)
    except Exception as e:
        attention.append("Data feeds: the freshness record could not be read (%s)" % str(e)[:60])
        return u"\\u26a0\\ufe0f the freshness record could not be read", extra
    legs = fj.get("legs") or []
    cn = fj.get("counts") or {}
    bad = [l for l in legs if str(l.get("verdict", "")).upper() not in ("OK", "PARKED")]
    try:
        age = (time.time() - float(fj.get("generated_epoch") or 0)) / 3600.0
    except (TypeError, ValueError):
        age = 999.0
    gen = str(fj.get("generated_iso", "?")).replace("T", " ")[:16]
    for l in bad[:10]:
        extra.append(u"  \\u26a0\\ufe0f %s: %s (last %s)" % (l.get("name", "?"), l.get("verdict", "?"), l.get("age_words", "?")))
    try:
        with open(FRESH_STATE) as f:
            st = json.load(f)
        days = (now.strftime("%Y-%m-%d"), (now - datetime.timedelta(days=1)).strftime("%Y-%m-%d"))
        shout = sorted({k.rsplit("|", 1)[0] for k in (st.get("shouted") or {}) if k.rsplit("|", 1)[-1] in days})
    except Exception:
        shout = []
    if shout:
        extra.append(u"  shouted stale today/yesterday: %s" % ", ".join(shout[:6]))
    if bad:
        attention.append("Data feeds: %d stale -- %s" % (len(bad), ", ".join(str(l.get("name", "?")) for l in bad[:6])))
        return u"\\u26a0\\ufe0f %d of %s stale (checked %s)" % (len(bad), cn.get("total", len(legs)), gen), extra
    if age > FRESH_OLD_H:
        attention.append("Data feeds: the freshness check has not run for %.0f h" % age)
        return u"\\u26a0\\ufe0f the freshness check is %.0f h old" % age, extra
    return u"\\u2705 all %s fresh (checked %s)" % (cn.get("total", len(legs)), gen), extra


# ---------------------------------------------------------------------------
# Report assembly''', "fresh fn")
    t = rep(t, '''    # --- watchman actions in last 24h ---
    actions = watchdog_actions_last_24h()''', '''    # --- S1252 (F-1993): the server's watched feeds ---
    try:
        fresh_line, fresh_extra = freshness_lines(now, attention)
    except Exception as _fx:                             # a record of the wrong shape never costs the mail
        fresh_line, fresh_extra = u"\\u26a0\\ufe0f the freshness record could not be read", []
        attention.append("Data feeds: the freshness record could not be read (%s)" % str(_fx)[:60])

    # --- watchman actions in last 24h ---
    actions = watchdog_actions_last_24h()''', "fresh call")
    t = rep(t, '''    lines.append("SIGN-INS (24h) ........... %s" % signin_line)
''', '''    lines.append("SIGN-INS (24h) ........... %s" % signin_line)
    lines.append("DATA FEEDS ............... %s" % fresh_line)
    lines.extend(fresh_extra)
''', "fresh lines")
    return t


def alert(t):
    t = rep(t, '''    if st["fu_row"]:
        signs.append("a follow-up log came")''', '''    if st["fu_row"] and st["slips"] is None:                           # S1252: on 10-Dec (his off day, no slip) a follow-up log
        signs.append("a follow-up log came")                           # alone raised two alerts -- a sign only when the slip table cannot be read''', "judge")
    t = rep(t, '''    """(missing kinds, worked, sign) -- the clinic worked when the consultation report came, when any follow-up log of the day
    came, or when a slip was logged that day."""''', '''    """(missing kinds, worked, sign) -- the clinic worked when the consultation report came or when a slip was logged that day
    (S1252: a follow-up log alone only when the slip table cannot be read)."""''', "judge doc")
    return t


def main():
    hp, ap, out = sys.argv[1], sys.argv[2], sys.argv[3]
    os.makedirs(out, exist_ok=True)
    for path, fn, name in ((hp, health, "clinic_health_report.py"), (ap, alert, "docterz_missing_alert.py")):
        b = open(path, "rb").read()
        if hashlib.md5(b).hexdigest()[:8] != FROM[name]:
            sys.stderr.write("%s is %s, not %s\n" % (name, hashlib.md5(b).hexdigest()[:8], FROM[name]))
            sys.exit(2)
        t = fn(b.decode("utf-8"))
        open(os.path.join(out, name), "wb").write(t.encode("utf-8"))
        print(name, hashlib.md5(t.encode("utf-8")).hexdigest())


if __name__ == "__main__":
    main()

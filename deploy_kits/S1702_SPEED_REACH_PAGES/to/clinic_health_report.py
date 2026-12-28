#!/root/wa/venv/bin/python3
# -*- coding: utf-8 -*-
"""
clinic_health_report.py  --  Daily clinic health report (READ-ONLY).

Deliverable 3, step 1 (Session 63). Takes NO action on the box. It only
READS what the other layers already know and sends one daily summary:
  - the 9 always-on services (systemctl is-active)
  - the 3 timer-job heartbeats (/root/wa/heartbeats/*.hb)
  - disk usage (df /)
  - the follow-up list freshness (followup-push heartbeat)
  - actions the watchman took in the last 24h (/root/wa/watchdog.log)

Delivery: ntfy one-liner + Gmail detail. Reuses the watchman's env
(/root/wa/.env: WATCHDOG_SMTP_*, ntfy topic). Same DNA as the watchman:
read-only, fail-loud. No PHI. No anti-spam file needed (it's a once-daily
digest, not an alerter -- it is MEANT to send every day).

Run by hand any time (safe, read-only):
    cd /root/wa && /root/wa/venv/bin/python3 clinic_health_report.py

Intended schedule: 08:00 IST daily (via its own systemd .timer, installed
later after this is proven).
"""

import os
import sys
import json
import time
import subprocess
import datetime
import smtplib
import urllib.request
from email.mime.text import MIMEText

def _ntfy_url_from_env_file():
    """Read the alert topic from /root/wa/.env  (S231/F-358: never hard-coded).

    Returns "" if absent.  Callers MUST treat "" as loud -- never silent."""
    try:
        with open("/root/wa/.env", "r") as _f:
            for _line in _f:
                _line = _line.strip()
                if _line.startswith("WATCHDOG_NTFY_URL="):
                    return _line.split("=", 1)[1].strip().strip('"').strip("'")
    except Exception:
        pass
    return ""


# ---------------------------------------------------------------------------
# Constants (all match the live box, confirmed Session 63)
# ---------------------------------------------------------------------------
WA_DIR        = "/root/wa"
ENV_PATH      = os.path.join(WA_DIR, ".env")
HB_DIR        = os.path.join(WA_DIR, "heartbeats")
WATCHDOG_LOG  = os.path.join(WA_DIR, "watchdog.log")
NTFY_URL      = os.environ.get("WATCHDOG_NTFY_URL", "") or _ntfy_url_from_env_file()
LOG_PATH      = os.path.join(WA_DIR, "health_report.log")
IST           = datetime.timezone(datetime.timedelta(hours=5, minutes=30))

# The nine always-on services (per SOP_VPS_Services / KB v1.30)
SERVICES = [
    "wa-receiver",
    "wa-send-api",
    "call-api",
    "call-hook",
    "clinic-portal",
    "clinic-followup-receiver",
    # "wa-notifier" retired at S549 -- the phone alert is sent by wa-receiver itself (wa_alert.py)
    "attendance-dashboard",
    "attlistener",
]

# The three timer jobs -> their heartbeat files + human labels
TIMER_JOBS = [
    ("clinic-followup-push",   "followup-push.hb",     "Follow-up push"),
    ("call-recording-archive", "recording-archive.hb", "Recording archive"),
    ("call-transcription",     "transcription.hb",     "Transcription"),
]

# S1252 (F-1993): the server's watched feeds -- freshness.py's own record, read-only
FRESH_JSON    = os.environ.get("S1252_FRESH_JSON", "/root/finance/freshness.json")
FRESH_STATE   = os.environ.get("S1252_FRESH_STATE", "/root/finance/freshness.state.json")
FRESH_OLD_H   = 30

# Disk thresholds (percent used)
DISK_WARN = 80
DISK_CRIT = 90


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def log(msg):
    line = "%s  %s" % (datetime.datetime.now(IST).strftime("%Y-%m-%d %H:%M:%S"), msg)
    try:
        with open(LOG_PATH, "a") as f:
            f.write(line + "\n")
    except Exception:
        pass
    print(line)


def load_env(path):
    """Read KEY=VALUE lines from .env. Never prints values."""
    env = {}
    try:
        with open(path) as f:
            for raw in f:
                s = raw.strip()
                if not s or s.startswith("#") or "=" not in s:
                    continue
                k, v = s.split("=", 1)
                env[k.strip()] = v.strip().strip('"').strip("'")
    except Exception as e:
        log("WARN could not read .env: %s" % e)
    return env


def svc_is_active(name):
    """Return True if systemctl reports the service active. Read-only."""
    try:
        r = subprocess.run(
            ["systemctl", "is-active", name],
            capture_output=True, text=True, timeout=15,
        )
        return r.stdout.strip() == "active"
    except Exception as e:
        log("WARN is-active %s failed: %s" % (name, e))
        return False


def read_heartbeat(fname):
    """Return (exists, iso_string, age_hours) for a heartbeat file."""
    path = os.path.join(HB_DIR, fname)
    if not os.path.exists(path):
        return (False, None, None)
    try:
        with open(path) as f:
            stamp = f.read().strip()
        # Heartbeats are UTC 'YYYY-MM-DDTHH:MM:SSZ'
        dt = datetime.datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%SZ")
        dt = dt.replace(tzinfo=datetime.timezone.utc)
        age = (datetime.datetime.now(datetime.timezone.utc) - dt).total_seconds() / 3600.0
        return (True, stamp, age)
    except Exception as e:
        log("WARN reading heartbeat %s: %s" % (fname, e))
        return (True, "unreadable", None)


def disk_percent_used():
    """Return integer percent used on / (read-only via df)."""
    try:
        r = subprocess.run(["df", "-P", "/"], capture_output=True, text=True, timeout=15)
        last = r.stdout.strip().splitlines()[-1]
        pct = [p for p in last.split() if p.endswith("%")][0]
        return int(pct.rstrip("%"))
    except Exception as e:
        log("WARN df failed: %s" % e)
        return None


def watchdog_actions_last_24h():
    """Return a list of watchdog.log lines from the last 24h that mention
    an action (restart/recover/down). Read-only."""
    out = []
    undated = [0]
    if not os.path.exists(WATCHDOG_LOG):
        return out
    cutoff = datetime.datetime.now(IST) - datetime.timedelta(hours=24)
    try:
        with open(WATCHDOG_LOG) as f:
            for line in f:
                s = line.strip()
                if not s:
                    continue
                low = s.lower()
                if not any(k in low for k in ("restart", "recover", "down", "alert")):
                    continue
                # S758 (AF-36): the watchman writes '[YYYY-MM-DD HH:MM:SS] ...' -- the bracket made every line unparseable,
                # and every unparseable line was shown 'to be safe', so the mail listed July's events as the last 24 hours.
                try:
                    ts = datetime.datetime.strptime(s.lstrip("[")[:19], "%Y-%m-%d %H:%M:%S")
                    ts = ts.replace(tzinfo=IST)
                    if ts >= cutoff:
                        out.append(s)
                except Exception:
                    undated[0] += 1                  # counted, not shown: a line with no time cannot be placed in the window
    except Exception as e:
        log("WARN reading watchdog log: %s" % e)
    if undated[0]:
        out.append("(%d watchman line(s) with no readable time were left out -- S758)" % undated[0])
    return out


def freshness_lines(now, attention):
    """S1252 (F-1993): one line for the mail + detail lines. When the Marg feeds died on 02-Dec, freshness.py shouted STALE two
    mornings and this mail said ALL GREEN. A STALE / NEVER / ERROR leg, or a record older than 30 h, goes to ANYTHING NEEDING YOU;
    a leg shouted today or yesterday that is fine now is named, not counted."""
    extra = []
    try:
        with open(FRESH_JSON) as f:
            fj = json.load(f)
    except Exception as e:
        attention.append("Data feeds: the freshness record could not be read (%s)" % str(e)[:60])
        return u"\u26a0\ufe0f the freshness record could not be read", extra
    legs = fj.get("legs") or []
    cn = fj.get("counts") or {}
    bad = [l for l in legs if str(l.get("verdict", "")).upper() not in ("OK", "PARKED")]
    try:
        age = (time.time() - float(fj.get("generated_epoch") or 0)) / 3600.0
    except (TypeError, ValueError):
        age = 999.0
    gen = str(fj.get("generated_iso", "?")).replace("T", " ")[:16]
    for l in bad[:10]:
        extra.append(u"  \u26a0\ufe0f %s: %s (last %s)" % (l.get("name", "?"), l.get("verdict", "?"), l.get("age_words", "?")))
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
        return u"\u26a0\ufe0f %d of %s stale (checked %s)" % (len(bad), cn.get("total", len(legs)), gen), extra
    if age > FRESH_OLD_H:
        attention.append("Data feeds: the freshness check has not run for %.0f h" % age)
        return u"\u26a0\ufe0f the freshness check is %.0f h old" % age, extra
    return u"\u2705 all %s fresh (checked %s)" % (cn.get("total", len(legs)), gen), extra


# S1314 (audit AF-16): the backup's own summary log -> one information line in the mail (never ATTENTION)
STATE_SUMMARY = os.environ.get("S1314_STATE_SUMMARY", "/root/state_backup/clinic_state_backup.summary.log")


def backup_gap_line():
    """Tonight's off-box copy against this month's keep-forever copy, in files. The keep-forever copy is retaken on the
    1st; a store added since then is only in the nightly until then -- shown, so it is seen, never counted as a fault."""
    import re as _re
    try:
        with open(STATE_SUMMARY, errors="replace") as f:
            rows = [l.strip() for l in f if " OK files=" in l]
    except Exception as e:
        return u"\u2014 the backup summary could not be read (%s)" % str(e)[:50]
    if not rows:
        return u"\u2014 no backup summary yet"

    def _files(l):
        m = _re.search(r"files=(\d+)", l)
        return int(m.group(1)) if m else None
    n = _files(rows[-1])
    mon = [l for l in rows if "monthly=yes" in l]
    if n is None:
        return u"\u2014 the newest backup line has no file count"
    if not mon:
        return u"nightly %d files \u00b7 no keep-forever copy recorded yet" % n
    m, mday = _files(mon[-1]), mon[-1][:10]
    if m is None:
        return u"nightly %d files \u00b7 the keep-forever line has no file count" % n
    s = u"nightly of %s: %d files \u00b7 keep-forever copy of %s: %d files" % (rows[-1][:10], n, mday, m)
    if n > m:
        s += u" \u00b7 %d more files than the keep-forever copy (it is retaken on the 1st)" % (n - m)
    return s


# ---------------------------------------------------------------------------
# S1702: yesterday's page speed (speed_probe.py, seven pages every 5 min 08:00-20:55)
# ---------------------------------------------------------------------------
SPEED_FILE = "/root/finance/logs/speed_probe.json"


def _s1702_speed_line(now):
    try:
        with open(SPEED_FILE, encoding="utf-8") as fh:
            d = json.load(fh)
        y = (now.date() - datetime.timedelta(days=1)).isoformat()
        s = (d.get("days") or {}).get(y) or {}
        if not s.get("n"):
            return u"\u2014 no readings for %s" % y
        mark = u"\u2705" if not s.get("vslow") and s.get("slow", 0) <= max(3, s["n"] // 50) else u"\u26a0\ufe0f"
        return u"%s typical %.1f s \u00b7 slow (over 2 s) %d of %d opens \u00b7 very slow (over 5 s) %d \u00b7 slowest %s %.1f s" % (
            mark, s.get("median", 0), s.get("slow", 0), s["n"], s.get("vslow", 0), s["worst"][0], s["worst"][1])
    except Exception as ex:                                            # noqa: BLE001 -- never costs the mail
        return u"\u2014 could not be read (%s)" % type(ex).__name__


# ---------------------------------------------------------------------------
# S1691: the doctor's section of the mail (read-only; doctor_core's own line stays the card's)
# ---------------------------------------------------------------------------
DOCTOR_URL = "https://followup.dr-manoj.in/finance/console#s-doctor"
NEED_SHOWN = 10          # the 'needs you' items printed in full; the rest are counted


def _s1691_ist(stamp):
    """A heartbeat's UTC 'YYYY-MM-DDTHH:MM:SSZ' as '27-Dec 07:00 IST'. Unreadable -> as it came."""
    try:
        d = datetime.datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.timezone.utc)
        return d.astimezone(IST).strftime("%d-%b %H:%M IST")
    except Exception:                                                  # noqa: BLE001
        return str(stamp)


def _s1691_split(need):
    """'Say what this money was ...: https://x/y' -> ('Say what this money was ...', 'https://x/y')."""
    p = need.find("https://")
    if p < 0:
        return need.strip(), ""
    url = need[p:].split()[0].rstrip(".,;)")
    text = (need[:p] + need[p + len(url):]).strip().rstrip(":").strip()
    return text, url


def doctor_section(con, dc):
    """The clinic doctor's open findings, laid out: totals, what needs him (each with its page),
    what is S1/S2 and only watched, and one line per project. No patient data: the doctor's
    own 'what' and 'need' texts carry none."""
    sev = dc.SEV
    names = dict(dc.PROJECTS)
    o = dc.rows(con, "state='open'")
    tr = con.execute("SELECT COUNT(*) FROM clinic_finding WHERE state='treated'").fetchone()[0]
    rank = lambda r: (sev.index(r["severity"]) if r["severity"] in sev else 9, r["first_seen"])
    n = {s: sum(1 for r in o if r["severity"] == s) for s in sev}
    out = []
    if not o:
        out.append(u"DOCTOR \u2014 nothing open \u2705")
    else:
        out.append(u"DOCTOR \u2014 %d open  (S1 urgent: %d \u00b7 S2: %d \u00b7 S3 minor: %d)" % (len(o), n["S1"], n["S2"], n["S3"]))
    out.append(DOCTOR_URL)
    nd = sorted((r for r in o if r["need"]), key=rank)
    if nd:
        out.append("")
        out.append("NEEDS YOU (%d):" % len(nd))
        for i, r in enumerate(nd[:NEED_SHOWN], 1):
            text, url = _s1691_split(r["need"])
            out.append(u"  %d. [%s \u00b7 %s] %s" % (i, r["severity"], names.get(r["project"], r["project"]), r["what"]))
            if text:
                out.append(u"     \u2192 %s" % text)
            if url:
                out.append(u"     %s" % url)
        if len(nd) > NEED_SHOWN:
            out.append("  ... and %d more on the console." % (len(nd) - NEED_SHOWN))
    w = sorted((r for r in o if not r["need"] and r["severity"] in ("S1", "S2")), key=rank)
    if w:
        out.append("")
        out.append("BEING WATCHED (S1 / S2, nothing for you to do):")
        for r in w:
            out.append(u"  \u2022 [%s \u00b7 %s] %s" % (r["severity"], names.get(r["project"], r["project"]), r["what"]))
    if o:
        out.append("")
        out.append("BY PROJECT:")
        for key, name in dc.PROJECTS:
            m = [r for r in o if r["project"] == key]
            if m:
                c = {s: sum(1 for r in m if r["severity"] == s) for s in sev}
                out.append(u"  %-13s S1 %d \u00b7 S2 %d \u00b7 S3 %d" % (name, c["S1"], c["S2"], c["S3"]))
            else:
                out.append(u"  %-13s nothing open" % name)
    if tr:
        out.append("")
        out.append("Put right by itself and still on the card: %d" % tr)
    return out


# ---------------------------------------------------------------------------
# Report assembly
# ---------------------------------------------------------------------------
def build_report():
    now = datetime.datetime.now(IST)
    attention = []          # human-readable items needing the doctor
    lines = []

    # --- services ---
    down = [s for s in SERVICES if not svc_is_active(s)]
    if down:
        attention.append("Service(s) DOWN: " + ", ".join(down))
        svc_line = u"\u26a0\ufe0f  %d of %d down (%s)" % (len(down), len(SERVICES), ", ".join(down))
    else:
        svc_line = u"\u2705 all %d active" % len(SERVICES)

    # --- timer jobs ---
    timer_lines = []
    for unit, hb, label in TIMER_JOBS:
        exists, stamp, age = read_heartbeat(hb)
        if not exists:
            timer_lines.append(u"  \u2014 %s: no heartbeat yet" % label)
            # Not necessarily a fault (overnight jobs seed later) -> not attention here.
        elif age is None:
            timer_lines.append(u"  \u26a0\ufe0f %s: heartbeat unreadable" % label)
            attention.append("%s heartbeat unreadable" % label)
        else:
            timer_lines.append(u"  \u2705 %s: last ran %s (%.1fh ago)" % (label, _s1691_ist(stamp), age))   # S1691: IST, never UTC

    # --- disk ---
    pct = disk_percent_used()
    if pct is None:
        disk_line = u"\u26a0\ufe0f could not read disk"
        attention.append("Disk usage unreadable")
    elif pct >= DISK_CRIT:
        disk_line = u"\u26a0\ufe0f %d%% used (CRITICAL)" % pct
        attention.append("Disk %d%% used (>= %d%%)" % (pct, DISK_CRIT))
    elif pct >= DISK_WARN:
        disk_line = u"\u26a0\ufe0f %d%% used (warning)" % pct
        attention.append("Disk %d%% used (>= %d%%)" % (pct, DISK_WARN))
    else:
        disk_line = u"\u2705 %d%% used" % pct

    # --- S1038 (AF-43): the sign-in doors' wrong tries in the last 24h (/root/portal/signin_log.db, read-only) ---
    try:
        if "/root/portal" not in sys.path:
            sys.path.insert(0, "/root/portal")
        import signin_guard                              # noqa: PLC0415
        sg = signin_guard.summary(24)
        if sg is None:
            signin_line = u"\u2014 no record yet"
        else:
            signin_line = u"%d wrong, %d paused tries" % (sg["fail"], sg["blocked"])
            if sg["top_n"]:
                signin_line += u" (most: %s %d)" % (sg["top"], sg["top_n"])
            if sg["paused"] or sg["fail"] >= 20:
                signin_line = u"\u26a0\ufe0f " + signin_line
                attention.append("Sign-in: %d wrong passwords in 24 h, %d paused -- someone may be guessing" % (sg["fail"], sg["paused"]))
            else:
                signin_line = u"\u2705 " + signin_line
    except Exception as _ex:
        signin_line = u"\u26a0\ufe0f could not read the sign-in record"
        attention.append("Sign-in record unreadable (%s)" % str(_ex)[:80])

    # --- S1252 (F-1993): the server's watched feeds ---
    try:
        fresh_line, fresh_extra = freshness_lines(now, attention)
    except Exception as _fx:                             # a record of the wrong shape never costs the mail
        fresh_line, fresh_extra = u"\u26a0\ufe0f the freshness record could not be read", []
        attention.append("Data feeds: the freshness record could not be read (%s)" % str(_fx)[:60])

    # --- S1314 (AF-16): the two backup copies, information only ---
    try:
        backup_line = backup_gap_line()
    except Exception as _bx:                             # never costs the mail
        backup_line = u"\u2014 could not be read (%s)" % str(_bx)[:50]

    # --- watchman actions in last 24h ---
    actions = watchdog_actions_last_24h()

    # --- overall ---
    overall_ok = not attention
    overall = u"\u2705 ALL GREEN" if overall_ok else u"\u26a0\ufe0f ATTENTION NEEDED"

    # --- assemble email body ---
    lines.append("CLINIC HEALTH REPORT \u2014 %s IST" % now.strftime("%Y-%m-%d %H:%M"))
    lines.append("")
    lines.append("OVERALL: %s" % overall)
    lines.append("")
    lines.append("SERVICES (%d always-on) ... %s" % (len(SERVICES), svc_line))
    lines.append("TIMER JOBS (3):")
    lines.extend(timer_lines)
    lines.append("DISK SPACE ............... %s" % disk_line)
    lines.append("SIGN-INS (24h) ........... %s" % signin_line)
    lines.append("DATA FEEDS ............... %s" % fresh_line)
    lines.extend(fresh_extra)
    lines.append("BACKUP COPIES ............ %s" % backup_line)
    lines.append("PAGE SPEED (yesterday) ... %s" % _s1702_speed_line(now))      # S1702
    lines.append("")
    lines.append("ACTIONS TAKEN BY WATCHMAN (last 24h):")
    if actions:
        for a in actions:
            lines.append("  \u2022 %s" % a)
    else:
        lines.append("  \u2022 none")
    lines.append("")
    lines.append("ANYTHING NEEDING YOU:")
    if attention:
        for a in attention:
            lines.append("  \u2022 %s" % a)
    else:
        lines.append("  \u2022 nothing \u2014 all green")
    lines.append("")
    lines.append("(Read-only daily digest. Absence of this report = the reporter or box is down.)")

    try:                                                               # S1621 -> S1691: the doctor's section heads the mail, laid out
        import sqlite3 as _s1621_sq                                    # noqa: PLC0415
        sys.path.insert(0, "/root/finance")
        import doctor_core as _s1621_dc                                # noqa: PLC0415 -- read-only here
        _c = _s1621_sq.connect("file:/root/finance/finance.db?mode=ro", uri=True, timeout=10)
        try:
            lines[0:0] = doctor_section(_c, _s1621_dc) + ["", "-" * 60, ""]
        finally:
            _c.close()
    except Exception as _ex_s1621:                                     # noqa: BLE001 -- the mail goes without the section
        lines[0:0] = ["DOCTOR \u2014 not read (%s)" % type(_ex_s1621).__name__, DOCTOR_URL, "", "-" * 60, ""]
    body = "\n".join(lines)
    ntfy_one = (u"\u2705 Clinic all green" if overall_ok
                else u"\u26a0\ufe0f Clinic: %d item(s) need you \u2014 check email" % len(attention))
    subject = "Clinic health %s \u2014 %s" % (
        ("OK" if overall_ok else "ATTENTION"), now.strftime("%Y-%m-%d"))
    return subject, body, ntfy_one, overall_ok


# ---------------------------------------------------------------------------
# Delivery (reuses watchman env; same rules)
# ---------------------------------------------------------------------------
def send_ntfy(title_ascii, body):
    # ntfy title must be ASCII-only (emoji in header breaks it); emoji in body only.
    req = urllib.request.Request(
        NTFY_URL,
        data=body.encode("utf-8"),
        headers={"Title": title_ascii, "Priority": "default"},
    )
    urllib.request.urlopen(req, timeout=20).read()


def send_email(env, subject, body):
    host = env.get("WATCHDOG_SMTP_HOST", "smtp.gmail.com")
    port = int(env.get("WATCHDOG_SMTP_PORT", "587"))
    user = env.get("WATCHDOG_SMTP_USER", "")
    pw   = env.get("WATCHDOG_SMTP_PASS", "")
    to   = env.get("WATCHDOG_SMTP_TO", user)
    if not (user and pw):
        log("WARN SMTP creds missing in .env -- email skipped")
        return
    msg = MIMEText(body, _charset="utf-8")
    msg["Subject"] = subject
    msg["From"] = user
    msg["To"] = to
    s = smtplib.SMTP(host, port, timeout=30)
    try:
        s.starttls()
        s.login(user, pw)
        s.sendmail(user, [x.strip() for x in to.split(",")], msg.as_string())
    finally:
        s.quit()


def main():
    try:
        env = load_env(ENV_PATH)
        subject, body, ntfy_one, ok = build_report()

        # ntfy title = ASCII summary line (no emoji in header)
        ntfy_title = "Clinic health: %s" % ("OK" if ok else "ATTENTION")
        try:
            send_ntfy(ntfy_title, ntfy_one + "\n\n" + body)
        except Exception as e:
            log("WARN ntfy send failed: %s" % e)

        try:
            send_email(env, subject, body)
        except Exception as e:
            log("WARN email send failed: %s" % e)

        log("REPORT sent (%s)" % ("OK" if ok else "ATTENTION"))
    except Exception as e:
        # fail-loud: try to shout even if assembly broke
        log("ERROR health report crashed: %s" % e)
        try:
            urllib.request.urlopen(urllib.request.Request(
                NTFY_URL,
                data=("Clinic health report FAILED to run: %s" % e).encode("utf-8"),
                headers={"Title": "Clinic health report ERROR", "Priority": "high"},
            ), timeout=20).read()
        except Exception:
            pass
        sys.exit(1)


if __name__ == "__main__":
    main()

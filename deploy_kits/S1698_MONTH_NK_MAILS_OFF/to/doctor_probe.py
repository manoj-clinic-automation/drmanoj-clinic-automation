#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""doctor_probe.py -- kit S1627_DOCTOR_WIDE (the parent, S776, 25-Dec-2026; the doctor plan's D8 (e) and (i); CLINIC_DOCTOR_PROTOCOL_v1 §2).
NEW. Read-only. Writes one file: /root/finance/logs/doctor_probe.json (its two parts, each with its own time), read by doctor_core.py's
checks 'sites' and 'selftests'.

  --sites       (hourly, cron :12) each clinic site asked once over HTTPS, by its public name, with the certificate checked: it must
                answer 200 and show its own page (a known word on it). LiteSpeed answers 200 for a site whose app behind it is wrong --
                the word is what tells. Two failed hours in a row = the site's own severity; one = S2 at most (one blip never rings his
                phone).
  --selftests   (nightly, cron 03:55) the code's own self-tests, each in its own process with a time limit:
                  staff_ledger  /root/staff_ledger.py's 342-check selftest on a FIXED clock (15-Nov-2026: F-2340 -- it fails from
                                December by its own date arithmetic, not by a fault); every path it could touch pointed at a temporary
                                folder first (LEDGER_DIR, ATT_BASE, the register's db, the policy file). Run from a temporary folder, so the
                                ledger's neighbours in /root are not on its path: the selftest's check 85 still tests the advances
                                page from before S1335 (ledger_advances.py replaced it, 14-Dec), so with that file importable it
                                fails for that reason alone -- a stale check, its own fault, not tonight's.
                  job_pulse     /root/finance/job_pulse.py --selftest (no files, no crontab, no network)
  --mails       (hourly, cron :47; S1632, the doctor plan's D8 (d)) the Apps Script report mails: has today's mail of each come?
                Gmail is asked READ-ONLY through google_mail_read.py's own token (S863, drmka.ortho@gmail.com): by subject, from the
                account itself, Trash included (he deletes them after reading -- D698), and only each message's date is fetched
                (fields=internalDate) -- never a body, a snippet or another sender. A mail not come by its time is the check
                'mails' (S2). Before its time a mail is not judged.
No patient data: an address, a word, a status code, a count."""
import datetime as dt
import json
import os
import re
import shutil
import ssl
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

KIT = "S1627_DOCTOR_WIDE"                  # + S1632_DOCTOR_MAILS (--mails)
FIN = os.path.dirname(os.path.abspath(__file__))
E = os.environ.get
OUT = E("PROBE_OUT") or os.path.join(FIN, "logs", "doctor_probe.json")
IST = dt.timedelta(hours=5, minutes=30)
# (name, address, a word its own page carries, severity when it is wrong two hours running, project) -- calibrated 25-Dec 20:2x
SITES = (
    ("clinic portal", "https://followup.dr-manoj.in/portal/login", "Clinic Portal", "S1", "parent"),
    ("staff register", "https://followup.dr-manoj.in/register/login", "Staff Daily Register", "S1", "parent"),
    ("finance app", "https://followup.dr-manoj.in/finance/healthz", '"ok":true', "S1", "parent"),
    ("scan app and assets", "https://assets.dr-manoj.in/", "Scan app", "S1", "scan"),
    ("attendance", "https://attendance.dr-manoj.in/", "Attendance", "S2", "parent"),
    ("the website", "https://drmanojagarwal.com/", "Manoj Agarwal", "S2", "parent"),
    ("the website (www)", "https://www.drmanojagarwal.com/", "Manoj Agarwal", "S2", "parent"),
    ("GutLog", "https://health.dr-manoj.in/", "GutLog", "S3", "parent"),
    ("RxGuard", "https://rx.dr-manoj.in/", "RxGuard", "S3", "parent"),
)
LEDGER = E("PROBE_LEDGER") or "/root/staff_ledger.py"
JOB_PULSE = E("PROBE_JOB_PULSE") or os.path.join(FIN, "job_pulse.py")
PY = E("PROBE_PY") or sys.executable
FIXED_DAY = "2026-11-15"
# S1632: (name, Gmail query, the IST time by which today's has come -- usual time in the comment) -- calibrated on 16-25 Dec 2026, every
# day Sundays included. Only mails the account sends itself; the lab's sender is excluded besides (the S776 slip: its subjects carry names).
MAILS = ()          # S1698 (the parent, S804, 27-Dec-2026; the owner 15:03): the Apps Scripts' report mails were switched off -- the console
                    # shows their work; the scripts' data is watched by its own legs (Google Sheets pull, bank statement match). Was:
#   MAILS = (
#       ("Daily Clinic Report", 'subject:"Daily Clinic Report" from:drmka.ortho@gmail.com -from:nkpathology@gmail.com', (13, 0)),   # ~11:39
#       ("Clinic Accounts daily", 'subject:"Clinic Accounts" subject:Daily from:drmka.ortho@gmail.com -from:nkpathology@gmail.com', (13, 15)),  # ~11:53
#       ("UPI reconciliation", 'subject:"UPI reconciliation" from:drmka.ortho@gmail.com -from:nkpathology@gmail.com', (13, 30)),   # ~12:04
#   )
GMR = E("PROBE_GMR") or os.path.join(FIN, "google_mail_read.py")
GMAIL_API = E("PROBE_GMAIL_API") or "https://gmail.googleapis.com/gmail/v1/users/me"
TIMEOUT_S = 15


def now():
    v = E("DOCTOR_NOW", "")
    return dt.datetime.fromisoformat(v) if v else (dt.datetime.utcnow() + IST).replace(microsecond=0)


def stamp(t=None):
    return (t or now()).strftime("%Y-%m-%d %H:%M:%S")


def _load():
    try:
        with open(OUT, encoding="utf-8") as fh:
            d = json.load(fh)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _save(d):
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    tmp = OUT + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(d, fh, ensure_ascii=False, indent=1, sort_keys=True)
    os.replace(tmp, OUT)


# ================================================================================================ the sites
def fetch(url, ctx=None, timeout=TIMEOUT_S):
    """-> (status, text, why). status 0 = no answer; why names a certificate / connection fault in words."""
    req = urllib.request.Request(url, headers={"User-Agent": "clinic-doctor/%s" % KIT, "Accept": "text/html,application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=ctx or ssl.create_default_context()) as r:
            return r.status, r.read(400000).decode("utf-8", "replace"), ""
    except urllib.error.HTTPError as e:
        return e.code, "", "it answered %s" % e.code
    except urllib.error.URLError as e:
        rs = e.reason
        if isinstance(rs, ssl.SSLCertVerificationError) or "CERTIFICATE" in str(rs).upper():
            m = re.search(r"Hostname mismatch|certificate has expired|self.signed|unable to get local issuer", str(rs), re.I)
            return 0, "", "its certificate is not right (%s)" % (m.group(0) if m else "not trusted")
        return 0, "", "no answer (%s)" % type(rs).__name__
    except (OSError, ValueError) as e:
        return 0, "", "no answer (%s)" % type(e).__name__


def sites(t=None, getter=None):
    t = t or now()
    prev = {r.get("name"): r for r in (_load().get("sites") or {}).get("rows") or []}
    rows = []
    for name, url, word, sev, proj in SITES:
        t0 = time.time()
        st, text, why = (getter or fetch)(url)
        ms = int((time.time() - t0) * 1000)
        ok = st == 200 and word.lower() in (text or "").lower()
        if st == 200 and not ok:
            why = "it answered 200 but not with its own page (no '%s' on it)" % word
        bad_n = 0 if ok else int((prev.get(name) or {}).get("bad_n") or 0) + 1
        rows.append(dict(name=name, url=url, ok=ok, status=st, why=why, ms=ms, bad_n=bad_n, sev=sev, project=proj,
                         since=(prev.get(name) or {}).get("since") if (not ok and bad_n > 1) else (None if ok else stamp(t))))
    d = _load()
    d["sites"] = dict(at=stamp(t), kit=KIT, rows=rows)
    _save(d)
    return rows


# ================================================================================================ the self-tests
SHIM = r'''
import sys, datetime as _dt, importlib.util, types
DAY = _dt.date.fromisoformat(sys.argv[2])
class FD(_dt.date):
    @classmethod
    def today(cls): return cls(DAY.year, DAY.month, DAY.day)
class FT(_dt.datetime):
    @classmethod
    def now(cls, tz=None):
        r = _dt.datetime.now(tz)
        return cls(DAY.year, DAY.month, DAY.day, r.hour, r.minute, r.second, tzinfo=r.tzinfo)
    @classmethod
    def today(cls): return cls.now()
shim = types.ModuleType("datetime"); shim.__dict__.update(_dt.__dict__); shim.date = FD; shim.datetime = FT
spec = importlib.util.spec_from_file_location("staff_ledger", sys.argv[1]); m = importlib.util.module_from_spec(spec)
sys.modules["staff_ledger"] = m
spec.loader.exec_module(m)
m.datetime = shim
m.selftest()
'''


def _run(argv, env, timeout, cwd):
    t0 = time.time()
    try:
        p = subprocess.run(argv, capture_output=True, text=True, env=env, timeout=timeout, cwd=cwd)
        return p.returncode, (p.stdout or "") + (p.stderr or ""), round(time.time() - t0, 1)
    except subprocess.TimeoutExpired:
        return 124, "timed out after %d s" % timeout, round(time.time() - t0, 1)
    except OSError as e:
        return 127, "could not start: %s" % type(e).__name__, 0.0


def _last_line(text, pat):
    for ln in reversed((text or "").splitlines()):
        if re.search(pat, ln):
            return re.sub(r"\d{6,}", "#", ln.strip())[:200]
    return ""


def selftests(t=None):
    t = t or now()
    rows = []
    tmp = tempfile.mkdtemp(prefix="s1627_st_")
    try:
        env = dict(os.environ, LEDGER_DIR=os.path.join(tmp, "ledger"), ATT_BASE=os.path.join(tmp, "att"), TMPDIR=tmp,
                   STAFF_REGISTER_DB=os.path.join(tmp, "register_absent.db"), LEDGER_POLICY_SETTINGS=os.path.join(tmp, "policy_absent.json"),
                   PYTHONDONTWRITEBYTECODE="1", TZ="Asia/Kolkata")
        for k in ("LEDGER_DIR", "ATT_BASE"):
            os.makedirs(env[k], exist_ok=True)
        shim = os.path.join(tmp, "fixed_clock.py")
        with open(shim, "w", encoding="utf-8") as fh:
            fh.write(SHIM)
        if os.path.exists(LEDGER):
            rc, out, s = _run([PY, "-B", shim, LEDGER, FIXED_DAY, os.path.dirname(LEDGER)], env, 900, tmp)
            ok = rc == 0 and "SELFTEST PASSED" in out
            m = re.search(r"SELFTEST PASSED\D+(\d+)", out)
            rows.append(dict(name="staff_ledger", ok=ok, rc=rc, secs=s, checks=int(m.group(1)) if m else None,
                             line=_last_line(out, r"SELFTEST PASSED|FAILED|Error|Traceback") or ("exit %d" % rc),
                             what="the staff ledger's own self-test (fixed clock %s)" % FIXED_DAY))
        else:
            rows.append(dict(name="staff_ledger", ok=False, rc=127, secs=0, checks=None, line="%s is not there" % LEDGER,
                             what="the staff ledger's own self-test"))
        if os.path.exists(JOB_PULSE):
            rc, out, s = _run([PY, "-B", JOB_PULSE, "--selftest"], env, 300, tmp)
            rows.append(dict(name="job_pulse", ok=rc == 0, rc=rc, secs=s, checks=None, line=_last_line(out, r"\S") or ("exit %d" % rc),
                             what="the job pulse's own self-test"))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    d = _load()
    d["selftests"] = dict(at=stamp(t), kit=KIT, rows=rows)
    _save(d)
    return rows


# ================================================================================================ the report mails (S1632)
def _gmr():
    import importlib.util                                            # noqa: PLC0415
    spec = importlib.util.spec_from_file_location("google_mail_read", GMR)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def mail_days(q, at, get):
    """The IST dates (newest first) of the mails matching q in the last 3 days. Only ids and dates are asked for."""
    import urllib.parse                                              # noqa: PLC0415
    lst = get("%s/messages?%s" % (GMAIL_API, urllib.parse.urlencode(dict(q=q + " newer_than:3d", maxResults=20, includeSpamTrash="true",
                                                                          fields="messages/id"))), at)
    out = []
    for m in (lst or {}).get("messages") or []:
        mid = re.sub(r"[^0-9A-Za-z]", "", str(m.get("id") or ""))
        if not mid:
            continue
        g = get("%s/messages/%s?%s" % (GMAIL_API, mid, urllib.parse.urlencode(dict(format="minimal", fields="internalDate"))), at)
        try:
            out.append(dt.datetime.utcfromtimestamp(int(g.get("internalDate")) / 1000.0) + IST)
        except (TypeError, ValueError):
            continue
    return sorted(out, reverse=True)


def mails(t=None, gmr=None):
    t = t or now()
    d = _load()
    rows, err = [], ""
    try:
        g = gmr or _gmr()
        at = g.access_token()
        if not at:
            raise RuntimeError("Gmail is not connected on the server (google_mail_read.py connect)")
        for name, q, (hh, mm) in MAILS:
            due = t.replace(hour=hh, minute=mm, second=0, microsecond=0)
            got = [x for x in mail_days(q, at, g._get) if x.date() == t.date()]
            came = stamp(got[0]) if got else None
            if t < due:
                rows.append(dict(name=name, ok=True, due=due.strftime("%H:%M"), came=came, why="not due yet" if not came else ""))
            else:
                rows.append(dict(name=name, ok=bool(came), due=due.strftime("%H:%M"), came=came,
                                 why="" if came else "today's has not come by %s" % due.strftime("%H:%M")))
    except Exception as ex:                                          # noqa: BLE001 -- the check says it cannot read
        err = re.sub(r"\d{6,}", "#", "%s: %s" % (type(ex).__name__, ex))[:240]
        rows = []
    d["mails"] = dict(at=stamp(t), kit="S1632_DOCTOR_MAILS", rows=rows, error=err)
    _save(d)
    return rows, err


def main(argv):
    if argv[:1] == ["--sites"]:
        rows = sites()
        print("%s %s sites: %s" % (stamp(), KIT, "; ".join("%s %s" % (r["name"], "ok" if r["ok"] else "WRONG (%s)" % r["why"]) for r in rows)))
        return 0
    if argv[:1] == ["--selftests"]:
        rows = selftests()
        print("%s %s selftests: %s" % (stamp(), KIT, "; ".join("%s %s %ss" % (r["name"], "ok" if r["ok"] else "FAILED", r["secs"]) for r in rows)))
        return 0
    if argv[:1] == ["--mails"]:
        rows, err = mails()
        print("%s S1632 mails: %s" % (stamp(), err or "; ".join("%s %s" % (r["name"], ("came " + r["came"][11:16]) if r["came"] else
                                                                       (r["why"] or "ok")) for r in rows)))
        return 0
    print("by hand: --sites | --selftests | --mails")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
cert_doctor.py  --  the certificates section of clinic-doctor: it watches AND corrects by itself
Dr. Manoj Agarwal Clinic . Bareilly . kit S983_CERT_DOCTOR (session S548, 28-Nov-2026) . D1111, D1118, F-1761

WHY
  28-Nov-2026: followup.dr-manoj.in served a certificate with 10 days left while CyberPanel's renewal had
  long succeeded (F-1731). The owner (28-Nov 14:05): a certificates section in clinic-doctor that monitors
  AND corrects by itself.

WHAT IT LOOKS AT (every run)
  Every site the web server hosts -- read from LiteSpeed's own list of virtual hosts (httpd_config.conf),
  never a hand list -- except a site cert_watch.py marks as not watched (the retired drmanojagarwal.in).
  For each: the certificate the site SERVES (asked the way a browser asks), and the one in the file its
  vhost names. A site serving a certificate with DAYS (12) or fewer days left is DUE.

WHAT IT DOES FOR A DUE SITE (three steps, each at most once a night; then it reads what the site serves again)
  1 RELOAD  the file already holds a newer, matching certificate -> the web server is restarted once.
  2 LAND    cert_land.py (S974) is run: a renewed pair in acme.sh's folder is copied in, with every guard of its own
            (newer . fresh . key matches . right name . not staging), and read back.
  3 RENEW   CyberPanel's own nightly renewal (renew.py, the road every site already uses) is run once more,
            then LAND again, then RELOAD if the file is now newer than what is served.
  --auto (hourly, from cron) acts only at night, 22:00-04:59 IST, never while an install runs or the switch
  /root/deploy/_off/CERT_DOCTOR_OFF exists. A run by hand (clinic-doctor) acts at once.
  A line to the owner's phone only when it fixed something, or when all three steps were tried that night and
  a site is still due (once a night). Its log line only when something was not right.
  The state file feeds the health page (leg "certificate doctor") and clinic-doctor's status.

  python3 cert_doctor.py --look   the look only: nothing restarted, renewed or written
  python3 cert_doctor.py --auto   the hourly run
  python3 cert_doctor.py --now    look and act at once (what clinic-doctor does when run by hand)
No key or certificate text is ever printed -- only site names, days and verdicts. Stdlib only; Python 3.6+.
"""
import datetime as dt
import fcntl
import importlib.util
import json
import os
import signal
import subprocess
import sys
import time
import urllib.request

KIT = "S983_CERT_DOCTOR"
VERSION = "1.1"                                  # S989: LiteSpeed writes virtualHost; a site with no certificate is said
WA = os.environ.get("CERT_DOCTOR_WA", "/root/wa")                       # cert_land.py and cert_watch.py live here
STATE = os.environ.get("CERT_DOCTOR_STATE", "/root/deploy/cert_doctor_state.json")
LOG = os.environ.get("CERT_DOCTOR_LOG", "/root/deploy/cert_doctor.log")
LOCK = os.environ.get("CERT_DOCTOR_LOCK", "/run/clinic-cert-doctor.lock")
OFF = os.environ.get("CERT_DOCTOR_OFF", "/root/deploy/_off/CERT_DOCTOR_OFF")
BUILD_LOCK = os.environ.get("CERT_DOCTOR_BUILD_LOCK", "/root/deploy/.claude_code_build.lock")
ALERT_ENV = os.environ.get("CERT_DOCTOR_ALERT_ENV", "/root/wa/.env")    # the watchman's phone address (never printed)
PUSH_LOG = os.environ.get("CERT_DOCTOR_PUSH_LOG")                       # walk only: the phone line written here
SERVED_DIR = os.environ.get("CERT_DOCTOR_SERVED_DIR")                   # walk only: "served" = <dir>/<site>.pem
EPOCH = os.environ.get("CERT_DOCTOR_EPOCH")                             # walk only: a fixed clock
DAYS = int(os.environ.get("CERT_DOCTOR_DAYS", "12"))
NIGHT_FROM, NIGHT_TO = 22, 5                                            # --auto acts 22:00-04:59 IST
RENEW = os.environ.get("CERT_DOCTOR_RENEW", "/usr/local/CyberCP/bin/python /usr/local/CyberCP/plogical/renew.py")
RENEW_LOG = os.environ.get("CERT_DOCTOR_RENEW_LOG", "/root/cyberpanel_renew.log")
LAND = os.environ.get("CERT_DOCTOR_LAND",
                      "/usr/bin/flock -w 120 /root/wa/cert_land.lock /root/wa/venv/bin/python3 -B /root/wa/cert_land.py")
RENEW_TIMEOUT = int(os.environ.get("CERT_DOCTOR_RENEW_TIMEOUT", "900"))
LAND_TIMEOUT = int(os.environ.get("CERT_DOCTOR_LAND_TIMEOUT", "300"))
CAFILE = os.environ.get("CERT_DOCTOR_CAFILE")                           # walk only: its own made-up CA (else the system's)

OK, DUE, EXPIRED, NO_ANSWER, NO_CERT, WRONG = "ok", "due", "expired", "no answer", "no certificate set", "wrong name"
STEPS = ("reload", "land", "renew")
VHOST = __import__("re").compile(r"^\s*virtualhost\s+([^\s{]+)", __import__("re").I)   # S989
SKIP_VHOSTS = ("Example",)                                              # S989: LiteSpeed's own sample host, never a clinic site
CHECK_FILES = []                                                        # --look: prove every OK site's file too


# ---------------------------------------------------------------- clock (IST for every word he reads)
def epoch():
    return float(EPOCH) if EPOCH else time.time()


def ist(ts=None):
    return dt.datetime.utcfromtimestamp(epoch() if ts is None else ts) + dt.timedelta(hours=5, minutes=30)


def ist_words(ts=None):
    return ist(ts).strftime("%d-%b-%Y %H:%M IST")


def now_iso():
    """Box-local time, as every other state file on this box writes it (the health page reads it so)."""
    return dt.datetime.fromtimestamp(epoch()).strftime("%Y-%m-%dT%H:%M:%S")


def night_key(ts=None):
    """One night = 22:00 one evening until 21:59 the next day (named by its evening): each step is tried once a night,
    and a night's failure stays red through the clinic day that follows it, until the next night tries again."""
    return (ist(ts) - dt.timedelta(hours=NIGHT_FROM)).strftime("%Y-%m-%d")


def is_night(ts=None):
    h = ist(ts).hour
    return h >= NIGHT_FROM or h < NIGHT_TO


# ---------------------------------------------------------------- the two files this works with (one code path)
def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_CL = []


def cl():
    """cert_land.py (S974): its certificate reader, vhost parser, key check and web-server restart are used as they are."""
    if not _CL:
        _CL.append(_load("cert_land_for_s983", os.path.join(WA, "cert_land.py")))
    return _CL[0]


def not_watched():
    """cert_watch.py's sites marked watch=False (the retired domain): never looked at here either (one list)."""
    cw = _load("cert_watch_for_s983", os.path.join(WA, "cert_watch.py"))   # a failure here stops the run (never a guess)
    return set(h for (h, watch, _l) in cw.SITES if not watch)


def vhosts():
    """Every virtual host the web server hosts, from its own configuration, in its order."""
    conf = os.path.join(cl().LSWS, "conf", "httpd_config.conf")
    text = (cl().read(conf) or b"").decode("utf-8", "replace")
    if not text:
        raise RuntimeError("the web server's list of sites could not be read")
    names = []
    for line in text.splitlines():                       # S989 (F at S551): the real file says "virtualHost x {" and
        m = VHOST.match(line)                            # "virtualHost Example{" -- any case, the brace touching or not
        if m and m.group(1) not in names and m.group(1) not in SKIP_VHOSTS:
            names.append(m.group(1))
    skip = not_watched()
    return [n for n in names if n not in skip]


def served(site):
    if SERVED_DIR:
        return cl().read(os.path.join(SERVED_DIR, site + ".pem"))
    return cl().served_pem(site)


def days(end):
    return int(((end or 0) - epoch()) // 86400)


def browser_ok(certf):
    """The file's certificate is one a browser accepts: it verifies against the trusted CAs with the chain in its own file.
    CyberPanel writes a self-signed certificate into these same files when an issue fails -- that one must never go live."""
    cmd = ["openssl", "verify"] + (["-CAfile", CAFILE] if CAFILE else []) + ["-untrusted", certf, certf]
    rc, out = cl().run(cmd, timeout=20)
    return rc == 0 and out.strip().endswith(b"OK")


def look_site(site):
    c = cl()
    r = {"site": site, "state": None, "served_days": None, "file_days": None, "file_newer": False, "file_pair_ok": False}
    keyf, certf = c.vhost_files(site)
    if not certf or not os.path.isfile(certf):
        r["state"] = NO_CERT
        return r
    fi = c.cert_info(c.read(certf))
    si = c.cert_info(served(site))
    if fi:
        r["file_days"] = days(fi["end"])
    if not si:
        r["state"] = NO_ANSWER
        return r
    r["served_days"] = days(si["end"])
    if not c.name_matches(site, si["names"]):
        r["state"] = WRONG                               # the web server hands out another site's certificate (cert_watch tells)
        return r
    r["file_newer"] = bool(fi) and fi["end"] > si["end"]
    r["state"] = OK if r["served_days"] > DAYS else (EXPIRED if r["served_days"] < 0 else DUE)
    if r["file_newer"] and is_due(r):                    # only then is the file a candidate to go live: prove it first
        r["file_pair_ok"] = (bool(keyf) and c.key_pub(c.read(keyf)) == fi["pub"] and c.name_matches(site, fi["names"])
                             and not c.is_staging(fi["issuer"]) and browser_ok(certf))
        r["file_refused"] = not r["file_pair_ok"]
    if CHECK_FILES and r["state"] == OK and fi:         # the look proves the check itself works on this box (a GOOD file passes)
        r["file_verified"] = browser_ok(certf)
    return r


def relook(rows):
    for r in rows:
        r.update(look_site(r["site"]))
    return rows


def is_due(r):
    return r["state"] in (DUE, EXPIRED)


# ---------------------------------------------------------------- acting
def sh(cmd, timeout, logfile=None):
    """-> the exit code (99 = could not run at all, 98 = stopped at its time limit); the caller logs a step that did
    not end 0. It runs in its own process group, so a step stopped at its limit is stopped with everything it started."""
    out = None
    try:
        out = open(logfile, "ab") if logfile else subprocess.DEVNULL
        p = subprocess.Popen(cmd.split(), stdout=out, stderr=subprocess.STDOUT, start_new_session=True)
        try:
            return p.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            for sg in (signal.SIGTERM, signal.SIGKILL):
                try:
                    os.killpg(p.pid, sg)
                except OSError:
                    pass
                time.sleep(5)
            p.wait()
            return 98
    except Exception:                                    # noqa: BLE001
        return 99
    finally:
        if logfile and out is not None:
            out.close()


def restart_web():
    cl().restart_web()


def log(line):
    try:
        with open(LOG, "a") as fh:
            fh.write(line + "\n")
    except OSError:
        pass


def alert_url():
    try:
        with open(ALERT_ENV) as fh:
            for line in fh:
                line = line.strip()
                if line.startswith("WATCHDOG_NTFY_URL="):
                    return line.split("=", 1)[1].strip().strip('"').strip("'")
    except OSError:
        pass
    return ""


def phone(title, body, priority):
    if PUSH_LOG:
        with open(PUSH_LOG, "a") as fh:
            fh.write(json.dumps({"title": title, "body": body, "priority": priority}) + "\n")
        return True
    url = alert_url()
    if not url:
        log("%s | phone line NOT SENT: no alert address in the watchman's settings | %s" % (ist_words(), title))
        return False
    try:
        req = urllib.request.Request(url, data=body.encode("utf-8"), method="POST", headers={
            "Title": title.encode("ascii", "ignore").decode("ascii"), "Priority": priority,
            "Tags": "lock" if priority != "high" else "rotating_light"})
        urllib.request.urlopen(req, timeout=15)
        return True
    except Exception as exc:                             # noqa: BLE001
        log("%s | phone line NOT SENT (%s) | %s" % (ist_words(), type(exc).__name__, title))
        return False


def load_state():
    try:
        with open(STATE) as fh:
            d = json.load(fh)
            return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def save_state(st):
    tmp = STATE + ".tmp"
    with open(tmp, "w") as fh:
        json.dump(st, fh, indent=1, sort_keys=True)
    os.replace(tmp, STATE)


def site_tried(st, site, step):
    return ((st.get("tried") or {}).get(site) or {}).get(step) == night_key()


def repair(rows, st, by_hand, say, save):
    """The three steps, in order; each at most once a night FOR EACH due site (by hand: at once). A step run marks
    every site due at that moment; the state is saved after every step (a crash never repeats one). -> steps run."""
    tried = st.setdefault("tried", {})
    nk = night_key()
    done = []

    def want(step):
        return [r for r in rows if is_due(r) and (by_hand or not site_tried(st, r["site"], step))]

    def mark(step, who, acted=True, rc=0):
        for r in who:                                    # a step looked at counts as tried, even when it had nothing to do
            tried.setdefault(r["site"], {})[step] = nk
        if acted:
            done.append(step)
        if rc != 0:
            log("%s | step %s ended %s | %s" % (ist_words(), step, rc, ",".join(r["site"] for r in who)))
        save()

    who = want("reload")
    if who:
        if any(r["file_newer"] and r["file_pair_ok"] for r in who):
            say("          the file already holds a newer certificate -- restarting the web server ...")
            restart_web()
            mark("reload", who)
            relook(who)
        else:
            mark("reload", who, acted=False)
    who = want("land")
    if who:
        say("          landing a renewed copy (cert_land) ...")
        rc = sh(LAND, LAND_TIMEOUT)
        mark("land", who, rc=rc)
        relook(who)
    who = want("renew")
    if who:
        say("          asking CyberPanel to renew (a few minutes; by hand it can take up to about 25) ...")
        rc = sh(RENEW, RENEW_TIMEOUT, RENEW_LOG)
        mark("renew", who, rc=rc)
        rc2 = sh(LAND, LAND_TIMEOUT)
        if rc2 != 0:
            log("%s | step land (after renew) ended %s" % (ist_words(), rc2))
        relook(who)
        if any(is_due(r) and r["file_newer"] and r["file_pair_ok"] for r in who):
            restart_web()
            relook(who)
    return done


# ---------------------------------------------------------------- one run
def run(mode, say=print):
    """mode: look (nothing acted, nothing written) . auto (the hourly run) . now (by hand: act at once)."""
    auto, look_only = mode == "auto", mode == "look"
    res = {"mode": mode, "ran": False, "sites": [], "due": [], "expired": [], "fixed": [], "failed": [], "waiting": [],
           "no_answer": [], "steps": [], "busy": False}
    if auto:
        if os.path.exists(OFF):
            return res
        if os.path.exists(BUILD_LOCK):
            try:
                if epoch() - os.path.getmtime(BUILD_LOCK) < 3600:
                    return res
            except OSError:
                return res
    lk = None
    if not look_only:
        try:
            lk = open(LOCK, "w")
            fcntl.flock(lk, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            res["busy"] = True
            say("   the certificate check is already running; its result shows in a few minutes")
            return res
    res["ran"] = True
    del CHECK_FILES[:]
    if look_only:
        CHECK_FILES.append(1)
    st = load_state()
    rows = [look_site(s) for s in vhosts()]
    was_due = [r["site"] for r in rows if is_due(r)]
    before = dict((r["site"], r["served_days"]) for r in rows)
    for r in rows:
        if r["state"] == OK:
            bad_file = r.get("file_verified") is False
            say("   OK     %-26s %d days%s" % (r["site"], r["served_days"],
                                             " -- !! its file does not pass the browser check" if bad_file else ""))
            if bad_file:
                res.setdefault("file_check_failed", []).append(r["site"])
        elif is_due(r):
            say("   %-6s %-26s %d days left%s" % ("DUE" if r["state"] == DUE else "EXPIRED", r["site"], r["served_days"],
                                                   " (the file holds %d)" % r["file_days"] if r["file_newer"] else ""))
        elif r["state"] == NO_ANSWER:
            say("   ??     %-26s did not answer (the web server's check above covers this)" % r["site"])
        elif r["state"] == WRONG:
            say("   !!     %-26s serves a certificate for another name (the certificate watch reports it)" % r["site"])
        elif r["state"] == NO_CERT:                       # S989: said, never silent
            say("   --     %-26s no certificate set for it on the web server" % r["site"])
    if not rows:                                          # S989: an empty list is a fault of this check, never 'all well'
        say("   !!     no site could be read from the web server's list -- this check sees nothing (tell Claude)")
        res["no_sites"] = True
    act = (not look_only) and bool(was_due) and (mode == "now" or is_night())
    if act:
        res["steps"] = repair(rows, st, mode == "now", say, lambda: save_state(st))
    nk = night_key()
    for r in rows:
        all_tried = all(site_tried(st, r["site"], s) for s in STEPS)
        if r["site"] in was_due and r["state"] == OK:
            res["fixed"].append(r["site"])
            say("          %s: FIXED -- now %d days" % (r["site"], r["served_days"]))
        elif is_due(r):
            res["due"].append(r["site"])
            if r["state"] == EXPIRED:
                res["expired"].append(r["site"])
            if look_only:
                pass
            elif mode == "now" or all_tried:
                res["failed"].append(r["site"])
                if act:
                    say("          %s: STILL %d days -- not fixed" % (r["site"], r["served_days"]))
            else:
                res["waiting"].append(r["site"])
        elif r["state"] == NO_ANSWER:
            res["no_answer"].append(r["site"])
        elif r["state"] == WRONG:
            res.setdefault("wrong", []).append(r["site"])
    res["sites"] = [dict((k, r[k]) for k in ("site", "state", "served_days", "file_days")) for r in rows]
    if look_only:
        return res
    if mode == "auto" and res["waiting"]:
        say("   due: %s -- it renews itself from 22:00 IST tonight" % ", ".join(res["waiting"]))
    # the phone: fixed, or all three steps tried this night and still due (once a night)
    told = st.get("told") or {}
    if res["fixed"]:
        phone("Clinic certificate renewed by itself",
              "%s. Nothing for you to do." % "; ".join("%s had %d days left and now serves a certificate good for %d days"
                                                       % (s, before[s], [r for r in rows if r["site"] == s][0]["served_days"])
                                                       for s in res["fixed"]), "default")
    if res["failed"] and (told.get("night") != nk or told.get("sites") != res["failed"] or mode == "now"):
        phone("Clinic certificate could NOT renew itself",
              "%s. The server tried a web-server restart, the renewed copy and CyberPanel's renewal -- none of them "
              "worked. Open a Claude session and say: certificate." % "; ".join(
                  "%s has %d days left" % (s, [r for r in rows if r["site"] == s][0]["served_days"]) for s in res["failed"]),
              "high")
        told = {"night": nk, "sites": res["failed"]}
    st["told"] = told
    st["kit"], st["version"] = KIT, VERSION
    st["last_run_iso"], st["last_run_ist"] = now_iso(), ist_words()
    st["sites"] = res["sites"]
    st["due"], st["failed"], st["waiting"], st["fixed"] = res["due"], res["failed"], res["waiting"], res["fixed"]
    st.setdefault("last_ok_iso", "")
    with_cert = [r for r in rows if r["state"] != NO_CERT]
    none_answered = bool(with_cert) and all(r["state"] == NO_ANSWER for r in with_cert)
    if res["failed"] or none_answered or not rows:
        st["last_fail_iso"] = now_iso()
        st["last_fail"] = ["%s: %s days left, not fixed" % (s, before.get(s)) for s in res["failed"]] + \
                          (["no site answered -- what they serve could not be read"] if none_answered else []) + \
                          (["no site read from the web server's list"] if not rows else [])
    else:
        st["last_ok_iso"] = now_iso()
    if res["fixed"]:
        st["last_fixed_iso"], st["last_fixed"] = now_iso(), res["fixed"]
    save_state(st)
    refused = [r["site"] for r in rows if r.get("file_refused")]
    if was_due or res["no_answer"] or res["steps"]:
        log("%s | %s | %d sites | due %s | steps %s | fixed %s | not fixed %s | waiting %s | no answer %s | newer file refused %s" % (
            ist_words(), mode, len(rows), ",".join(was_due) or "-", ",".join(res["steps"]) or "-",
            ",".join(res["fixed"]) or "-", ",".join(res["failed"]) or "-", ",".join(res["waiting"]) or "-",
            ",".join(res["no_answer"]) or "-", ",".join(refused) or "-"))
    return res


def main(argv):
    mode = "auto" if "--auto" in argv else ("now" if "--now" in argv else "look")
    try:
        if mode != "auto":
            print("%s %s -- %s -- %s" % (KIT, VERSION, ist_words(), "look only: nothing is changed" if mode == "look"
                                         else "acting now on any site with %d days or fewer" % DAYS))
        res = run(mode, say=(lambda s: None) if mode == "auto" else print)
        if mode != "auto":
            print("   due %d . fixed %d . not fixed %d%s" % (len(res["due"]), len(res["fixed"]), len(res["failed"]),
                  (" . file checks failed %d" % len(res.get("file_check_failed", []))) if mode == "look" else ""))
        return 1 if res["failed"] else 0
    except Exception as ex:                              # noqa: BLE001 -- a crash must turn the health leg red
        if mode != "look":
            try:
                st = load_state()
                st["last_fail_iso"] = now_iso()
                st["last_fail"] = ["the job itself failed: %s" % type(ex).__name__]
                st.setdefault("last_ok_iso", "")
                save_state(st)
            except Exception:                            # noqa: BLE001
                pass
            log("%s | %s | !! the job itself failed: %s" % (ist_words(), mode, type(ex).__name__))
        print("%s %s: !! the job itself failed: %s: %s" % (KIT, VERSION, type(ex).__name__, str(ex)[:160]))
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
vm_disk_check.py  (kit S1015_WORK_DISK_CLEARS, S571, 30-Nov-2026; D1166, F-1838)  --  THE WORK DISK CLEARS ITSELF.

The owner, 30-Nov-2026 15:39: "can you build a system for tackling VM memory issues, a permanent fix?"
The device VM's scratch disk (sessiondata.vhdx, ~10 GB) fills with finished chats' folders; at ~95 % the device
shell dies (F-1435, F-1838). His own recipe (S568, 14:17): with the Claude app closed, stop the Claude services,
remove sessiondata.vhdx; the app makes a fresh, empty one the next time it starts.

This runs on manojz from NIGHTLY.bat (03:10, 07:30 and at log-on), first thing, and NEVER changes the nightly's result.
Each run:
  1 finds  %LOCALAPPDATA%\Claude-Data\*\vm_bundles\claudevm.bundle\sessiondata.vhdx
  2 reads  its ceiling (the virtual size, from the file's own VHDX header) and its size on disk -> percent full
  3 looks   for the Claude app: any process whose name holds 'claude' in a user session (session 0 = services, not the app)
  4 lists   the Claude services (name holds 'claude') and whether this run is an administrator -- logged every run
  5 acts    ONLY when the disk is at or over --threshold (80) % AND the app is closed:
             a. rename the file aside (fails if anything holds it open) -> delete it;
             b. if it is held: stop the Claude services that are running, look again for the app (abort if it came up),
                retry the rename a few times, delete, then START BACK every service it stopped;
             c. anything it cannot read safely (no ceiling, no process list) = NO action, said in the log.
  6 writes VM_DISK_LATEST.txt (this run, whole) and appends one line to reports\VM_DISK_LOG.txt (the history, last 400).
day_open.py section 7 reads VM_DISK_LATEST.txt.

  python vm_disk_check.py                       the nightly's call (acts when it should)
  python vm_disk_check.py --dry-run             measure and say what it would do; touch nothing
  python vm_disk_check.py --threshold 80        percent at which it acts
Exit 0 always (the nightly must never fail on this); --exit-code returns 0 OK . 2 WARN . 3 RED (the walk uses it).
"""
import argparse
import csv
import glob
import io
import json
import os
import struct
import subprocess
import sys
import time
import uuid

VERSION = "S1015-VMDISK-1.1"
REGION_META = uuid.UUID("8B7CA206-4790-4B9A-B8FE-575F050F886E")     # VHDX region table: the metadata region
META_VDSIZE = uuid.UUID("2FA54224-CD1B-4876-B211-5DBED83BF4B8")     # VHDX metadata item: Virtual Disk Size
GIB = 1024 ** 3
SANE_MIN, SANE_MAX = 1 * GIB, 2048 * GIB                            # a ceiling outside this is not believed
ASIDE = ".s1015_removing"
RC_OK, RC_WARN, RC_FAIL = 0, 2, 3


def human(n):
    if n is None:
        return "?"
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if abs(n) < 1024 or unit == "TB":
            return ("%d %s" % (n, unit)) if unit == "B" else ("%.1f %s" % (n, unit))
        n /= 1024.0


# ---------------------------------------------------------------- the file's own ceiling
LOCKED = "locked"


def vhdx_ceiling(path):
    """(ceiling or None, reason). reason LOCKED = the file could not even be opened for reading (held by the VM)."""
    try:
        with open(path, "rb"):
            pass
    except FileNotFoundError:
        return None, "gone"
    except OSError:
        return None, LOCKED
    v = vhdx_virtual_size(path)
    return v, ("" if v else "header not readable")


def vhdx_virtual_size(path):
    """The VHDX's virtual size in bytes, read from its own header (MS-VHDX 2.2-2.6). None if anything is off."""
    try:
        with open(path, "rb") as f:
            if f.read(8) != b"vhdxfile":
                return None
            for rt_off in (192 * 1024, 256 * 1024):                     # the two region-table copies
                f.seek(rt_off)
                rt = f.read(64 * 1024)
                if len(rt) < 16 or rt[:4] != b"regi":
                    continue
                count = struct.unpack_from("<I", rt, 8)[0]
                if count > 2047:
                    continue
                for i in range(count):
                    e = 16 + 32 * i
                    guid = uuid.UUID(bytes_le=bytes(rt[e:e + 16]))
                    off, length = struct.unpack_from("<QI", rt, e + 16)
                    if guid != REGION_META:
                        continue
                    f.seek(off)
                    meta = f.read(min(length, 1024 * 1024))
                    if len(meta) < 32 or meta[:8] != b"metadata":
                        return None
                    n = struct.unpack_from("<H", meta, 10)[0]
                    for j in range(min(n, 2047)):
                        m = 32 + 32 * j
                        if m + 32 > len(meta):
                            break
                        mid = uuid.UUID(bytes_le=bytes(meta[m:m + 16]))
                        moff, mlen = struct.unpack_from("<II", meta, m + 16)
                        if mid == META_VDSIZE and mlen >= 8 and moff + 8 <= len(meta):
                            v = struct.unpack_from("<Q", meta, moff)[0]
                            return v if SANE_MIN <= v <= SANE_MAX else None
                    return None
            return None
    except (OSError, struct.error, ValueError):
        return None


# ---------------------------------------------------------------- what is running (Windows)
def run(cmd, timeout=60):
    """(returncode, stdout text). Never raises."""
    try:
        p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=timeout)
        return p.returncode, p.stdout.decode("utf-8", "replace")
    except Exception as ex:                                             # noqa -- a missing tool is an answer too
        return -1, "%s: %s" % (type(ex).__name__, ex)


def parse_tasklist(text):
    """tasklist /FO CSV /NH -> [(image, pid, session_no)]."""
    rows = []
    for r in csv.reader(io.StringIO(text)):
        if len(r) >= 4:
            try:
                rows.append((r[0], int(r[1]), int(r[3].replace(",", "").strip() or "0")))
            except ValueError:
                continue
    return rows


MIN_PROCS = 10                                                       # a real Windows list always holds System, smss, csrss ...
APP_WORDS = ("claude", "cowork")


def trusted(rc, rows):
    """A process list is believed only when the command worked AND it looks like a whole Windows list."""
    return rows if rc == 0 and rows is not None and len(rows) >= MIN_PROCS else None


def claude_app(rows):
    """The Claude app = a process whose name holds 'claude' (or 'cowork') in a USER session (session 0 is the services')."""
    return [r for r in rows if any(w in r[0].lower() for w in APP_WORDS) and r[2] != 0]


PS_SERVICES = ("Get-CimInstance Win32_Service | Where-Object { $_.Name -match 'claude|cowork' -or $_.DisplayName -match 'claude|cowork' } | "
               "Select-Object Name,DisplayName,State,StartMode | ConvertTo-Json -Compress")


def parse_services(text):
    text = (text or "").strip()
    if not text:
        return []
    try:
        j = json.loads(text)
    except ValueError:
        return None
    if isinstance(j, dict):
        j = [j]
    return [{"Name": s.get("Name"), "DisplayName": s.get("DisplayName"), "State": s.get("State"),
             "StartMode": s.get("StartMode")} for s in j if isinstance(s, dict) and s.get("Name")]


class Windows(object):
    """The real machine. The walk swaps this for a stand-in."""

    def processes(self):
        rc, out = run(["tasklist", "/FO", "CSV", "/NH"])
        return trusted(rc, parse_tasklist(out) if rc == 0 else None)

    def services(self):
        rc, out = run(["powershell", "-NoProfile", "-NonInteractive", "-Command", PS_SERVICES])
        return parse_services(out) if rc == 0 else None

    def is_admin(self):
        try:
            import ctypes
            return bool(ctypes.windll.shell32.IsUserAnAdmin())
        except Exception:                                               # noqa
            return None

    def stop_service(self, name):
        rc, out = run(["powershell", "-NoProfile", "-NonInteractive", "-Command",
                       "Stop-Service -Name '%s' -ErrorAction Stop" % name.replace("'", "''")], timeout=90)
        return rc == 0, out.strip()[:300]

    def start_service(self, name):
        rc, out = run(["powershell", "-NoProfile", "-NonInteractive", "-Command",
                       "Start-Service -Name '%s' -ErrorAction Stop" % name.replace("'", "''")], timeout=90)
        return rc == 0, out.strip()[:300]

    def sleep(self, s):
        time.sleep(s)


def find_disks(base):
    pat = os.path.join(base, "*", "vm_bundles", "claudevm.bundle", "sessiondata.vhdx")
    return sorted(glob.glob(pat))


def try_aside(path, log):
    """Rename aside then delete. 'gone' | 'held' (Windows sharing violation, 32) | 'other'. Left exactly as it was unless gone."""
    aside = path + ASIDE
    try:
        os.rename(path, aside)
    except FileNotFoundError:
        log("    already gone (another run took it): %s" % path)
        return "gone"
    except OSError as ex:
        we = getattr(ex, "winerror", None)
        log("    rename aside refused: winerror %s, %s" % (we, getattr(ex, "strerror", None) or ex))
        return "held" if we == 32 else "other"
    try:
        os.remove(aside)
        log("    removed: %s" % path)
        return "gone"
    except OSError as ex:
        log("    rename aside ok but the delete failed (%s) -- putting it back" % ex)
        try:
            os.rename(aside, path)
            log("    put back: %s" % path)
        except OSError as ex2:
            log("    COULD NOT PUT BACK (%s): %s is left as %s" % (ex2, path, aside))
        return "other"


# ---------------------------------------------------------------- the one run
def check(a, win, log):
    """Returns (state, summary, rc). state: OK | WAITING | REMOVED | FAILED | UNKNOWN | NONE."""
    if not a.dry_run:
        pending_restart(a, win, log)
    disks = find_disks(a.base)
    procs = win.processes()
    svcs = win.services()
    admin = win.is_admin()
    app = claude_app(procs) if procs is not None else None
    log("base       : %s" % a.base)
    log("threshold  : %d %%%s" % (a.threshold, "   (DRY RUN -- touches nothing)" if a.dry_run else ""))
    log("admin      : %s" % {True: "yes", False: "no", None: "unknown"}[admin])
    if procs is None:
        log("Claude app : process list NOT readable -- no action can be taken this run")
    else:
        log("Claude app : %s" % ("OPEN (%d process(es): %s)" % (len(app), ", ".join(sorted(set(r[0] for r in app))))
                                 if app else "closed"))
    if svcs is None:
        log("services   : NOT readable")
    elif not svcs:
        log("services   : none with 'claude' in the name")
    else:
        for s in svcs:
            log("service    : %s (%s) %s, start %s" % (s["Name"], s["DisplayName"], s["State"], s["StartMode"]))

    # a half-done earlier run's aside copy: scratch, gone with the app closed
    for d in glob.glob(os.path.join(a.base, "*", "vm_bundles", "claudevm.bundle", "sessiondata.vhdx" + ASIDE)):
        if app == [] and not a.dry_run:
            try:
                os.remove(d)
                log("left over  : removed %s" % d)
            except OSError as ex:
                log("left over  : %s could not be removed (%s)" % (d, ex))
        else:
            log("left over  : %s (kept: app open, unknown, or dry run)" % d)

    if not disks:
        log("disk       : no sessiondata.vhdx under the base (the app makes one when a chat starts)")
        return "NONE", "no scratch disk found (nothing to do)", RC_OK
    worst = ("OK", None, RC_OK)
    order = {"OK": 0, "NONE": 0, "HELD": 0, "REMOVED": 1, "WAITING": 2, "UNKNOWN": 3, "FAILED": 4}
    for disk in disks:
        res = one_disk(a, win, log, disk, app, procs, svcs)
        if order[res[0]] >= order[worst[0]]:
            worst = res
    return worst


def one_disk(a, win, log, disk, app, procs, svcs):
    try:
        size = os.path.getsize(disk)
    except OSError as ex:
        log("disk       : %s not readable (%s)" % (disk, ex))
        return "UNKNOWN", "the disk file could not be read", RC_WARN
    log("disk       : %s" % disk)
    ceil, why = vhdx_ceiling(disk)
    remembered = False
    if ceil:
        remember(a, disk, ceil)
    elif why == LOCKED and recall(a, disk):
        remembered = True
        ceil = recall(a, disk)
        log("             held by the VM: the ceiling as read from this file's header on an earlier run")
    if ceil:
        pct = 100.0 * size / ceil
        head = "sessiondata.vhdx %s of %s (%.0f %%)" % (human(size), human(ceil), pct)
        log("             %s" % head)
        if pct < a.threshold:
            return "OK", head + " -- under %d %%, nothing to do" % a.threshold, RC_OK
    else:
        head = "sessiondata.vhdx %s, ceiling not read (%s)" % (human(size), why)
        log("             " + head)
        if why != LOCKED:
            return "UNKNOWN", head + " -- no action (never on a guess)", RC_WARN
    if procs is None:
        return "UNKNOWN", head + " -- the process list could not be read; nothing done", RC_WARN
    if app and not ceil:
        return "HELD", head + " -- held by the running VM, no ceiling read yet; nothing to judge (the VM's own measure is day_open's)", RC_OK
    if app:
        return "WAITING", head + " -- waits for a run with the Claude app closed%s" % (
            " -- NEAR FULL: close the Claude app once (or restart the PC) so the next run can clear it"
            if ceil and pct >= 90 else ""), RC_WARN
    if a.dry_run:
        return "WAITING", head + " -- app closed: WOULD %s (dry run)" % ("remove it" if ceil else "stop the services and read it"), RC_WARN
    now = win.processes()                                              # looked at again just before acting (log-on race)
    if now is None or claude_app(now):
        return "WAITING", head + " -- the Claude app came up (or the list failed) just before acting", RC_WARN
    if ceil and remembered:                                            # never remove on a remembered ceiling alone
        ceil2, why2 = vhdx_ceiling(disk)
        if why2 == "gone":
            return "NONE", "sessiondata.vhdx went away before acting (another run, or the app) -- nothing to do", RC_OK
        if ceil2:
            remember(a, disk, ceil2)
            size = os.path.getsize(disk)
            pct = 100.0 * size / ceil2
            head = "sessiondata.vhdx %s of %s (%.0f %%)" % (human(size), human(ceil2), pct)
            if pct < a.threshold:
                return "OK", head + " -- under %d %% on a fresh read" % a.threshold, RC_OK
            ceil = ceil2
        elif why2 != LOCKED:
            return "UNKNOWN", head + " -- the header is not readable on a fresh read (%s); no action" % why2, RC_WARN
        else:
            log("action     : held by the VM with the app closed -- stopping the Claude services to read it")
            return held_path(a, win, log, disk, svcs, head)
    if ceil:
        log("action     : over %d %% with the app closed -- removing (his S568 recipe)" % a.threshold)
        first = try_aside(disk, log)
        if first == "gone":
            return "REMOVED", head + " -- REMOVED (the app makes a fresh one)", RC_OK
        if first != "held":
            return "FAILED", head + " -- could not be moved (not a lock; see the page)", RC_WARN
    else:
        log("action     : the file is held by the VM with the app closed -- stopping the Claude services to read it")
    return held_path(a, win, log, disk, svcs, head)


def held_path(a, win, log, disk, svcs, head):
    """His recipe's second half: stop the Claude services, read, remove if over the line, start back every one that ran."""
    running = [s["Name"] for s in (svcs or []) if (s.get("State") or "").lower() == "running"]
    if not running:
        return "FAILED", head + " -- held open, and no running Claude service to stop", RC_WARN
    refused = []
    result = None
    try:
        write_restart(a, running)                                      # a run killed half-way: the next run starts them
        for name in running:
            ok, msg = win.stop_service(name)
            log("    stop service %s: %s" % (name, "ok" if ok else "REFUSED -- " + msg))
            if not ok:
                refused.append(name)
        for attempt in range(4):
            win.sleep(5)
            again = win.processes()
            if again is None or claude_app(again):
                log("    the Claude app came up (or the list failed) -- stop, nothing removed")
                result = ("WAITING", head + " -- the Claude app came up while the services were stopped; nothing removed", RC_WARN)
                break
            ceil, why = vhdx_ceiling(disk)
            if not ceil:
                log("    still not readable (%s)" % why)
                if why == "gone":
                    result = ("REMOVED", head + " -- gone (another run took it)", RC_OK)
                    break
                continue
            remember(a, disk, ceil)
            size = os.path.getsize(disk)
            pct = 100.0 * size / ceil
            head = "sessiondata.vhdx %s of %s (%.0f %%)" % (human(size), human(ceil), pct)
            log("    read: " + head)
            if pct < a.threshold:
                result = ("OK", head + " -- under %d %%, nothing to do (services started back)" % a.threshold, RC_OK)
                break
            res = try_aside(disk, log)
            if res == "gone":
                result = ("REMOVED", head + " -- REMOVED with the Claude services stopped, started back", RC_OK)
                break
            if res != "held":
                result = ("FAILED", head + " -- could not be moved (not a lock; see the page)", RC_WARN)
                break
    finally:
        start_back(a, win, log, running)                               # every one that ran: Start on a running one does nothing
    if result:
        return result
    why = ("service stop refused for %s (likely not an administrator)" % ", ".join(refused)) if refused else "still held after the services stopped"
    return "FAILED", head + " -- could NOT be cleared (%s)" % why, RC_WARN


def _state(a):
    return os.path.join(a.tools, "VM_DISK_STATE.json")


def recall(a, disk):
    try:
        with open(_state(a), encoding="utf-8") as f:
            v = json.load(f).get("ceilings", {}).get(disk)
        return v if isinstance(v, int) and SANE_MIN <= v <= SANE_MAX else None
    except (OSError, ValueError, AttributeError):
        return None


def remember(a, disk, ceil):
    try:
        try:
            with open(_state(a), encoding="utf-8") as f:
                st = json.load(f)
        except (OSError, ValueError):
            st = {}
        if not isinstance(st, dict):
            st = {}
        st.setdefault("ceilings", {})[disk] = ceil
        with open(_state(a), "w", encoding="utf-8") as f:
            json.dump(st, f)
    except (OSError, AttributeError, TypeError):
        pass


def restart_file(a):
    return os.path.join(a.tools, "VM_DISK_RESTART.json")


def read_restart(a):
    try:
        with open(restart_file(a), encoding="utf-8") as f:
            v = json.load(f).get("services") or []
        return [n for n in v if isinstance(n, str)]
    except (OSError, ValueError, AttributeError):
        return []


def write_restart(a, names, replace=False):
    """The list of services to start back. Adds to what is there (a name leaves only when it has started)."""
    keep = [] if replace else read_restart(a)
    allnames = keep + [n for n in names if n not in keep]
    try:
        if allnames:
            with open(restart_file(a), "w", encoding="utf-8") as f:
                json.dump({"services": allnames, "when": time.time()}, f)
        elif os.path.isfile(restart_file(a)):
            os.remove(restart_file(a))
    except OSError:
        pass


def start_back(a, win, log, names):
    """Start every listed service; the list file keeps only those that failed, so the next run tries them again."""
    failed, done = [], []
    for name in names:
        ok, msg = win.start_service(name)
        log("    start service %s again: %s" % (name, "ok" if ok else "FAILED -- " + msg))
        (done if ok else failed).append(name)
    left = [n for n in read_restart(a) + failed if n not in done]
    left = [n for i, n in enumerate(left) if n not in left[:i]]
    write_restart(a, left, replace=True)
    if left:
        log("    kept for the next run: %s" % ", ".join(left))
    return failed


def pending_restart(a, win, log):
    """A run killed between stop and start left the list behind: start them now."""
    p = restart_file(a)
    if not os.path.isfile(p):
        return
    try:
        with open(p, encoding="utf-8") as f:
            names = json.load(f).get("services") or []
    except (OSError, ValueError):
        names = []
    log("left over  : services a cut run stopped: %s -- starting them" % (", ".join(names) or "(none readable)"))
    start_back(a, win, log, names)


def none_for_days(hist, when, days):
    """True when the newest runs found no disk, unbroken, and the first of that streak is `days` days old (less an hour)."""
    try:
        with open(hist, encoding="utf-8", errors="replace") as f:
            rows = [l.split(" IST | ", 1) for l in f.read().splitlines() if " IST | " in l]
        def t(x):
            return time.mktime(time.strptime(x.strip()[:19], "%Y-%m-%d %H:%M:%S"))
        now = t(when)
        first = None
        for r in reversed(rows):
            st = r[1].split("|")[0].strip()
            if st != "NONE" and not (st == "UNKNOWN" and "no scratch disk found for" in r[1]):
                break
            first = t(r[0])
    except (OSError, ValueError, IndexError):
        return False
    return first is not None and now - first >= days * 86400 - 3600


def main(argv=None, win=None):
    ap = argparse.ArgumentParser(description="the device VM's scratch disk clears itself (S1015)")
    ap.add_argument("--tools", default=r"D:\Downloads\_kbtools")
    ap.add_argument("--base", default=os.path.join(os.environ.get("LOCALAPPDATA", ""), "Claude-Data"))
    ap.add_argument("--threshold", type=int, default=80)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--exit-code", action="store_true")
    a = ap.parse_args(argv)
    win = win or Windows()
    lines = []
    when = time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(time.time() + 19800))   # IST from UTC, whatever the clock's zone

    def log(s):
        lines.append(s)

    try:
        state, summary, rc = check(a, win, log)
    except Exception as ex:                                             # noqa -- never fail the nightly
        state, summary, rc = "UNKNOWN", "the check itself failed: %s: %s" % (type(ex).__name__, ex), RC_WARN
        log("ERROR      : " + summary)
    if state == "NONE" and none_for_days(os.path.join(a.tools, "reports", "VM_DISK_LOG.txt"), when, 3):
        state, rc = "UNKNOWN", RC_WARN
        summary = "no scratch disk found for 3 days running -- the Claude folder may have moved; the check finds nothing to clear"
    page = ["VM DISK CHECK -- %s (kit S1015_WORK_DISK_CLEARS)" % VERSION,
            "when       : %s IST" % when,
            "STATE      : %s" % state,
            "SUMMARY    : %s" % summary,
            ""] + lines
    text = "\n".join(page) + "\n"
    try:
        with open(os.path.join(a.tools, "VM_DISK_LATEST.txt"), "w", encoding="utf-8") as f:
            f.write(text)
        rep = os.path.join(a.tools, "reports")
        if not os.path.isdir(rep):
            os.makedirs(rep)
        hist = os.path.join(rep, "VM_DISK_LOG.txt")
        old = []
        if os.path.isfile(hist):
            with open(hist, encoding="utf-8", errors="replace") as f:
                old = f.read().splitlines()
        old.append("%s IST | %-7s | %s" % (when, state, summary))
        with open(hist, "w", encoding="utf-8") as f:
            f.write("\n".join(old[-400:]) + "\n")
    except OSError as ex:
        text += "could not write the log: %s\n" % ex
    try:
        sys.stdout.write(text)
    except Exception:                                                   # noqa -- a cp1252 console; the files are written
        pass
    return rc if a.exit_code else 0


if __name__ == "__main__":
    sys.exit(main())

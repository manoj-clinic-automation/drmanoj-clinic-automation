#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
lab_agent.py  --  S655.  Runs ON THE NK PATHOLOGY LAB PC (LABPC). Derived from reception_agent.py S456.1 by
make_lab_agent.py (anchored edits; see the kit). The reception PC's own watches (Docterz, X-ray, Chrome, the
Claude app) are carried but switched off by config.json; ONE job is new -- the Labmate snapshot (job 8).

Why it exists. On 01-Oct-2026 Google Drive for desktop stopped starting on
this PC and nothing said so: the Docterz exports and the X-rays simply
stopped arriving, and it took the owner sitting at the desk to find out. A
Claude session linked to this PC can read and write files here but has no
shell, so even a one-line repair needed him at the keyboard.

Five jobs:

  1. REPORT IN. Every five minutes a heartbeat is written to this folder and
     to the clinic Google Drive (Clinic Data Archive\\FromReception). A stale
     heartbeat is itself the alarm -- it is what Drive being down looks like.
     THE HEARTBEAT CARRIES COUNTS AND DATES ONLY, NEVER A FILE NAME: on this
     PC the file names are patients.

  2. WATCH. Google Drive running and My Drive present; the two Docterz
     reports landing in Clinic Records\\Docterz exports; Chrome's download
     folder still pointing there; the X-ray inbox emptying; disk space; the
     Claude desktop app (the owner's only way in from his own PC).

  3. KEEP THE DOORS OPEN. Google Drive and the Claude app are started again
     when they are found not running.

  4. RUN JOBS. A script dropped into  jobs\\in  is run and its output written
     to  jobs\\out . Writing into that folder already needs the owner's
     Claude account and his folder grant on this PC, so local jobs need no
     further proof. A job arriving through the clinic DRIVE is different --
     anyone holding that Google account could put one there -- so a Drive job
     runs ONLY with an Ed25519 signature from a key listed in
     authorized_keys.txt. That file is empty at install: the Drive door is
     shut until a key is enrolled from a linked session.

  5. REPORT STRAIGHT TO THE SERVER (S449, the owner, 02-Oct-2026: "direct
     upload from the reception PC to server"). The same heartbeat, and the
     two Docterz reports themselves, are posted over HTTPS to the clinic
     server, so nothing depends on Google Drive alone. Every request is
     signed with a key made ON THIS PC (upload_key.txt) that never leaves
     it; the server holds only the public half. Only a file that is one of
     the two Docterz reports -- by its name AND its first line -- is ever
     read or sent, and only to the clinic's own server.

  6. A SECOND JOB DOOR, THROUGH THE SERVER (S453, D661). Google Drive is what
     failed on this PC on 01-Oct, and until now it was also the only road a
     job could arrive by. Once a minute the agent asks the clinic server --
     over the same signed road as job 5 -- whether a job is waiting. The
     server only relays: a job from it is held to EXACTLY the Drive door's
     rules (an Ed25519 signature from a key in authorized_keys.txt, the
     signing time in its name, a name used once), so the server itself
     cannot make this PC run anything. The result goes back the same way.

  7. SAY HOW CURRENT WINDOWS IS (S456, F-700). On 03-Oct-2026 the owner
     learned from a photograph that this PC's Windows had had no security
     fix since November 2025. The heartbeat now carries the build, the date
     of the system files and the day the last cumulative update went in --
     three registry keys and one file's date, read at most every six hours.

Modelled on medical_agent.py (S205.1). Stdlib only. It writes only inside its
own folder and the Drive FromLab / ToLab folders. Apart from the
two Docterz reports of job 5 it reads folder listings, never a patient file.

The agent may be replaced while the PC runs: put the new file beside this one
as  lab_agent.py.new . It is compiled first, the running copy is kept
as .prev, and agent_guard.py puts .prev back if the new one dies.

S1205 (session 665, 09-Dec-2026, the owner: "Do lab pc agent setup now"; F-2084): the Labmate copy is sent every
snapshot_work_minutes (15) inside snapshot_work_hours (07:30-21:30, this PC's clock) and every snapshot_every_hours
(3) outside them; a copy whose files are byte-for-byte unchanged in size and modified time since the last copy the
server kept is not sent (snapshot_skip_unchanged). Captdata.mdb is no longer copied (empty since Oct-2023, S664).
The reception-only Docterz / Chrome warning is no longer raised on this PC (watch_docterz false).

S1209 (session 666, 09-Dec-2026, F at the S666 close): Windows does not move the modified time of a file Labmate holds
OPEN, so on 09-Dec only two copies went (09:38, 10:54) and a slip number typed at 10:5x never reached the server.
'Unchanged' is now judged on the file's CONTENT (sha256 of size + bytes), never on its modified time; and each copy
says it is as of the moment it was taken (SNAPSHOT.txt "modified" = the copy's time; the file's own time kept as
"file_modified"), so the server applies a changed bill from a copy whose file time did not move.
"""

import base64
import binascii
import csv
import datetime as dt
import hashlib
import io
import json
import os
import re
import shutil
import string
import subprocess
import sys
import time

AGENT_VERSION = "S655.8"      # S1318 (session 701): the S1313 SMALL UPDATE on the DTH laptop too (dthpc_ names, site dth), the same file runs on LABPC (labpc_). S655.7: S1259b: on site dth the shared folder is also found where Drive for desktop keeps a shortcut's target (X:\\.shortcut-targets-by-id\\<id>\\NK DTH Link). S655.6: S1259 (session 672): on site dth, My Drive is the one holding archive_rel ("NK DTH Link", shared to the NK account) -- never the clinic Drive. S655.5: S1258 (session 672): config "site" -- "lab" (LABPC, as before) or "dth" (the DTH laptop: Drive ToDTH/FromDTH, copies dthpc_). S655.4: S1250 (session 672): a copy ~1 minute after Labmate goes still (the closing-time gap). S655.3: S1209 (session 666): unchanged judged by content; a copy as of its own time. S1205: 15-minute copies

ROOT = os.path.dirname(os.path.abspath(__file__))


def P(*parts):
    return os.path.join(ROOT, *parts)


AGENT_FILE = P("lab_agent.py")
NEW_FILE = P("lab_agent.py.new")
PREV_FILE = P("lab_agent.py.prev")
UPDATE_MARKER = P("update_pending.json")
RESTART_FLAG = P("RESTART.flag")
CONFIG_FILE = P("config.json")
AGENT_LOG = P("agent.log")
CRASH_FILE = P("agent_crash.txt")
LOCAL_BEAT_TXT = P("heartbeat.txt")
LOCAL_BEAT_JSON = P("heartbeat.json")
KEYS_FILE = P("authorized_keys.txt")
SEEN_FILE = P("drive_jobs_seen.json")
UPLOAD_KEY_FILE = P("upload_key.txt")       # this PC's own signing secret (S449)
UPLOAD_SENT_FILE = P("upload_sent.json")    # md5 of every report already sent
SERVER_RESULTS_FILE = P("server_results.json")   # results the server has not had yet (S453)
OFF_ALL = P("_off", "ALL_OFF.txt")
OFF_JOBS = P("_off", "JOBS_OFF.txt")
JOBS_IN = P("jobs", "in")
JOBS_RUNNING = P("jobs", "running")
JOBS_OUT = P("jobs", "out")
JOBS_DONE = P("jobs", "done")
JOBS_WORK = P("jobs", "work")

EXIT_RESTART = 42          # agent_guard.py restarts at once on this code

DEFAULTS = {
    "tick_seconds": 5,
    "beat_seconds": 300,
    "drive_jobs_seconds": 60,
    "job_timeout_default": 600,
    "job_timeout_max": 7200,
    "job_output_max_bytes": 4 * 1024 * 1024,
    "keep_done": 200,
    "repair_drive": True,
    "keep_claude_running": False,
    "repair_chrome_download": False,
    "repair_grace_seconds": 180,
    "repair_min_gap_seconds": 1800,
    "claude_start_command": None,
    "disk_warn_gb": 10,
    "xray_stuck_hours": 24,
    "docterz_rel": ["Clinic Records", "Docterz exports"],
    "xray_inbox_rel": ["Clinic Records", "X-ray inbox"],
    "xray_check_rel": ["Clinic Records", "X-ray check"],
    "archive_rel": ["Clinic Data Archive"],
    "direct_upload": True,
    "server_url": "https://followup.dr-manoj.in",
    "upload_days": 4,
    "upload_max_files": 2,
    "share_name": "Labmate982",
    "server_jobs": True,
    "server_jobs_seconds": 60,
    # S655 -- the Labmate snapshot (job 8)
    "labmate_dir": "E:\\Labmate982",
    "labmate_files": ["lab.mdb"],                       # S1205: Captdata.mdb dropped (empty since Oct-2023)
    "snapshot_enabled": True,
    "snapshot_every_hours": 3,
    "snapshot_work_minutes": 15,                        # S1205
    "snapshot_work_hours": "07:30-21:30",               # S1205: this PC's clock (IST)
    "snapshot_skip_unchanged": True,                    # S1205
    "watch_docterz": False,                             # S1205: a reception check, not a lab one
    "snapshot_start_delay_seconds": 90,
    "site": "lab",                                      # S1258: "lab" = LABPC; "dth" = the DTH laptop
    "snapshot_look_seconds": 30,                        # S1250: how often Labmate is looked at
    "snapshot_settle_seconds": 60,                      # S1250: still this long after a change -> a copy
    "snapshot_min_gap_seconds": 300,                    # S1250: never two copies closer than this
    "snapshot_retry_minutes": 20,
    "snapshot_part_bytes": 4 * 1024 * 1024,
    "snapshot_zip_max_mb": 60,
    # S1313 -- the small update between full copies (lab_delta.py beside this file, at low priority)
    "delta_enabled": True,
    "delta_source": "labpc",                            # the name's prefix: labpc_ here, dthpc_ on the DTH laptop
    "delta_look_seconds": 15,
    "delta_settle_seconds": 20,                         # still this long after a change -> an update
    "delta_min_gap_seconds": 110,                       # never two updates closer than this
    "delta_days": 2,
    "delta_tests": True,                                # the bills' booked tests ride along (52 s of the ~75 s)
    "delta_timeout_seconds": 240,
    "delta_retry_minutes": 5,
}

JOB_EXTS = (".ps1", ".cmd", ".bat", ".py")
JOB_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,119}$")
DRIVE_JOB_PREFIX = "drive__"
SERVER_JOB_PREFIX = "server__"
SERVER_RESULT_MAX = 900 * 1024
SIG_CONTEXT = b"clinic-lab-job-v1\n"
DRIVE_JOB_MAX_BYTES = 1024 * 1024
# A Drive job's name begins with the time it was signed (the PC's own clock,
# IST): 20261002T143000_name.ps1. The name is part of what is signed, so the
# stamp cannot be changed afterwards -- and a job older than this is refused
# even if the list of names already used were ever lost.
DRIVE_JOB_STAMP_RE = re.compile(r"^(\d{8})T(\d{6})_")
DRIVE_JOB_MAX_AGE_HOURS = 48
DRIVE_JOB_MAX_AHEAD_HOURS = 2

IS_WIN = os.name == "nt"
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def now():
    return dt.datetime.now()


def iso(ts=None):
    d = now() if ts is None else dt.datetime.fromtimestamp(ts)
    return d.isoformat(timespec="seconds")


def log(msg):
    """Log to the FILE first, then the console if there is one.

    Under pythonw.exe there is no console and sys.stdout is None (the lesson
    medical_agent.py v1 paid for). The file is the record.
    """
    line = "%s  %s\n" % (now().strftime("%Y-%m-%d %H:%M:%S"), msg)
    try:
        if os.path.exists(AGENT_LOG) and os.path.getsize(AGENT_LOG) > 512 * 1024:
            with open(AGENT_LOG, "r", encoding="utf-8", errors="replace") as fh:
                tail = fh.readlines()[-2000:]
            with open(AGENT_LOG, "w", encoding="utf-8") as fh:
                fh.writelines(tail)
        with open(AGENT_LOG, "a", encoding="utf-8") as fh:
            fh.write(line)
    except OSError:
        pass
    try:
        if sys.stdout is not None:
            sys.stdout.write(line)
            sys.stdout.flush()
    except Exception:                                          # noqa: BLE001
        pass


def load_config():
    cfg = dict(DEFAULTS)
    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as fh:
            got = json.load(fh)
        if isinstance(got, dict):
            for k, v in got.items():
                if k in DEFAULTS:
                    cfg[k] = v
    except (OSError, ValueError):
        pass
    for k in ("tick_seconds", "beat_seconds", "drive_jobs_seconds",
              "job_timeout_default", "job_timeout_max", "keep_done",
              "job_output_max_bytes", "repair_grace_seconds",
              "repair_min_gap_seconds", "disk_warn_gb", "xray_stuck_hours",
              "upload_days", "upload_max_files"):
        try:
            cfg[k] = max(1, int(float(cfg[k])))
        except (TypeError, ValueError):
            cfg[k] = DEFAULTS[k]
    # the guard stops an agent that is silent for 15 minutes: a slower
    # heartbeat than this would make it kill a healthy one
    cfg["beat_seconds"] = min(cfg["beat_seconds"], 600)
    cfg["tick_seconds"] = min(cfg["tick_seconds"], 60)
    for k in ("snapshot_every_hours", "snapshot_start_delay_seconds", "snapshot_retry_minutes",
              "snapshot_part_bytes", "snapshot_zip_max_mb"):
        try:
            cfg[k] = max(1, int(float(cfg[k])))
        except (TypeError, ValueError):
            cfg[k] = DEFAULTS[k]
    cfg["snapshot_part_bytes"] = max(256 * 1024, min(cfg["snapshot_part_bytes"], 4 * 1024 * 1024))
    if cfg.get("site") not in ("lab", "dth"):           # S1258
        cfg["site"] = DEFAULTS["site"]
    for k, lo, hi in (("snapshot_look_seconds", 15, 600), ("snapshot_settle_seconds", 30, 1800),   # S1250
                      ("snapshot_min_gap_seconds", 120, 3600)):
        try:
            cfg[k] = max(lo, min(int(float(cfg[k])), hi))
        except (TypeError, ValueError):
            cfg[k] = DEFAULTS[k]
    for k, lo, hi in (("delta_look_seconds", 10, 300), ("delta_settle_seconds", 10, 600),     # S1313
                      ("delta_min_gap_seconds", 60, 3600), ("delta_days", 1, 7), ("delta_timeout_seconds", 90, 900),
                      ("delta_retry_minutes", 1, 60)):
        try:
            cfg[k] = max(lo, min(int(float(cfg[k])), hi))
        except (TypeError, ValueError):
            cfg[k] = DEFAULTS[k]
    if cfg.get("delta_source") not in ("labpc", "dthpc"):
        cfg["delta_source"] = DEFAULTS["delta_source"]
    cfg["delta_source"] = "dthpc" if cfg.get("site") == "dth" else "labpc"    # S1318: the name is the computer's
    try:                                                # S1205: never more often than every 5 minutes
        cfg["snapshot_work_minutes"] = max(5, min(int(float(cfg["snapshot_work_minutes"])), 180))
    except (TypeError, ValueError):
        cfg["snapshot_work_minutes"] = DEFAULTS["snapshot_work_minutes"]
    if not (isinstance(cfg["snapshot_work_hours"], str)
            and re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d-([01]\d|2[0-3]):[0-5]\d", cfg["snapshot_work_hours"])):
        cfg["snapshot_work_hours"] = DEFAULTS["snapshot_work_hours"]
    if not (isinstance(cfg["labmate_files"], list) and cfg["labmate_files"]
            and all(isinstance(x, str) and re.fullmatch(r"[A-Za-z0-9_.\-]{1,60}", x) for x in cfg["labmate_files"])):
        cfg["labmate_files"] = DEFAULTS["labmate_files"]
    if not isinstance(cfg["labmate_dir"], str):
        cfg["labmate_dir"] = DEFAULTS["labmate_dir"]
    for k in ("docterz_rel", "xray_inbox_rel", "xray_check_rel", "archive_rel"):
        if not (isinstance(cfg[k], list) and cfg[k]
                and all(isinstance(x, str) for x in cfg[k])):
            cfg[k] = DEFAULTS[k]
    # the direct upload goes to the clinic's own server and nowhere else
    url = str(cfg.get("server_url") or "").rstrip("/")
    if not (url.startswith("https://") or url.startswith("http://127.0.0.1:")):
        url = DEFAULTS["server_url"]
    cfg["server_url"] = url
    cfg["upload_max_files"] = min(cfg["upload_max_files"], 5)
    return cfg


def _md5(path):
    h = hashlib.md5()
    try:
        with open(path, "rb") as fh:
            for c in iter(lambda: fh.read(1 << 20), b""):
                h.update(c)
    except OSError:
        return None
    return h.hexdigest()


def _decode(raw):
    """Bytes from a Windows child process -> text, without ever raising."""
    if not raw:
        return ""
    for enc in ("utf-8", "oem", "mbcs"):
        try:
            return raw.decode(enc)
        except (UnicodeDecodeError, LookupError):
            continue
    return raw.decode("latin-1", errors="replace")


def run_quiet(cmd, timeout=30):
    """Run a short helper command with no console window: (rc, text)."""
    try:
        p = subprocess.run(cmd, stdin=subprocess.DEVNULL,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           timeout=timeout, creationflags=NO_WINDOW)
        return p.returncode, _decode(p.stdout)
    except Exception as ex:                                    # noqa: BLE001
        return -1, "%s: %s" % (ex.__class__.__name__, ex)


def quiet_errors():
    """No 'there is no disk in the drive' box when a drive letter is probed."""
    if not IS_WIN:
        return
    try:
        import ctypes
        ctypes.windll.kernel32.SetErrorMode(0x0001 | 0x8000)
    except Exception:                                          # noqa: BLE001
        pass


def uptime_hours():
    if not IS_WIN:
        return None
    try:
        import ctypes
        fn = ctypes.windll.kernel32.GetTickCount64
        fn.restype = ctypes.c_ulonglong
        return round(fn() / 3600000.0, 1)
    except Exception:                                          # noqa: BLE001
        return None


# --------------------------------------------------------------------------
# S456 (F-700): how current this PC's Windows is -- its build, the date of
# its system files and the day its last cumulative update went in. Read from
# the registry and from one file's date: no PowerShell, no Windows Update
# call, nothing downloaded, nothing changed. At most once every six hours.
# Never raises: a value it cannot read is None.
# --------------------------------------------------------------------------
WIN_EVERY = 6 * 3600
_WIN_CACHE = {"at": 0.0, "value": None}
_CV_KEY = r"SOFTWARE\Microsoft\Windows NT\CurrentVersion"
_CBS_KEY = (r"SOFTWARE\Microsoft\Windows\CurrentVersion"
            r"\Component Based Servicing\Packages")


def _filetime_date(high, low):
    """A Windows FILETIME (two 32-bit halves, UTC) as YYYY-MM-DD, or None."""
    try:
        ft = (int(high) << 32) | (int(low) & 0xFFFFFFFF)
        if ft <= 0:
            return None
        d = dt.datetime(1601, 1, 1) + dt.timedelta(microseconds=ft // 10)
        return d.strftime("%Y-%m-%d") if 2000 <= d.year <= 2100 else None
    except (TypeError, ValueError, OverflowError):
        return None


def windows_facts(cv, rollups, kernel_mtime):
    """Pure: what the heartbeat says about Windows, from what was read.
    cv = the CurrentVersion values; rollups = [(package name, CurrentState,
    InstallTimeHigh, InstallTimeLow)] of the cumulative-update packages;
    kernel_mtime = the date of ntoskrnl.exe in seconds, or None."""
    cv = cv if isinstance(cv, dict) else {}
    build, ubr = str(cv.get("CurrentBuild") or "").strip(), cv.get("UBR")
    product = str(cv.get("ProductName") or "").strip()
    try:
        if int(build) >= 22000 and product.startswith("Windows 10"):
            product = "Windows 11" + product[len("Windows 10"):]   # the registry still says 10
    except ValueError:
        pass
    out = {"product": product or None,
           "release": str(cv.get("DisplayVersion") or cv.get("ReleaseId") or "").strip() or None,
           "build": ("%s.%s" % (build, ubr)) if (build and ubr is not None) else (build or None),
           "system_files_dated": None,
           "update_installed": None,
           "update_is_this_build": None}
    try:
        if kernel_mtime:
            day = dt.datetime(1970, 1, 1) + dt.timedelta(seconds=float(kernel_mtime))
            if 2000 <= day.year <= 2100:
                out["system_files_dated"] = day.strftime("%Y-%m-%d")
    except (TypeError, ValueError, OverflowError):
        pass
    same, anyone = None, None
    for row in rollups or []:
        try:
            name, state, high, low = row
        except (TypeError, ValueError):
            continue
        if state != 112:                                   # 112 = installed
            continue
        day = _filetime_date(high, low)
        if not day:
            continue
        ver = str(name).split("~")[-1].split(".")          # e.g. 19041.6466.1.9
        if ubr is not None and len(ver) > 1 and ver[1] == str(ubr):
            same = max(same or day, day)
        anyone = max(anyone or day, day)
    out["update_installed"] = same or anyone
    if same or anyone:
        out["update_is_this_build"] = bool(same)
    return out


def _read_windows_raw():
    """(CurrentVersion values, cumulative-update packages, ntoskrnl's date)."""
    import winreg
    access = winreg.KEY_READ | getattr(winreg, "KEY_WOW64_64KEY", 0)
    cv, rollups, kernel = {}, [], None
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, _CV_KEY, 0, access) as k:
            for name in ("ProductName", "DisplayVersion", "ReleaseId",
                         "CurrentBuild", "UBR"):
                try:
                    cv[name] = winreg.QueryValueEx(k, name)[0]
                except OSError:
                    pass
    except OSError:
        pass
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, _CBS_KEY, 0, access) as k:
            for i in range(100000):
                try:
                    name = winreg.EnumKey(k, i)
                except OSError:
                    break
                if not name.startswith("Package_for_RollupFix~"):
                    continue
                vals = []
                try:
                    with winreg.OpenKey(k, name, 0, access) as p:
                        for v in ("CurrentState", "InstallTimeHigh", "InstallTimeLow"):
                            try:
                                vals.append(winreg.QueryValueEx(p, v)[0])
                            except OSError:
                                vals.append(None)
                except OSError:
                    continue
                rollups.append((name, vals[0], vals[1], vals[2]))
    except OSError:
        pass
    root = os.environ.get("SystemRoot") or "C:\\Windows"
    for sub in ("System32", "Sysnative"):
        try:
            kernel = os.path.getmtime(os.path.join(root, sub, "ntoskrnl.exe"))
            break
        except OSError:
            continue
    return cv, rollups, kernel


def windows_state(force=False):
    """The cached reading: a dict, or None off Windows / when it failed."""
    if force or not _WIN_CACHE["at"] or time.time() - _WIN_CACHE["at"] > WIN_EVERY:
        value = None
        if IS_WIN:
            try:
                value = windows_facts(*_read_windows_raw())
            except Exception:                                  # noqa: BLE001
                value = None
        _WIN_CACHE["value"], _WIN_CACHE["at"] = value, time.time()
    return _WIN_CACHE["value"]


# --------------------------------------------------------------------------
# Ed25519 (RFC 8032), pure Python. Verify is what the agent needs; keygen and
# sign are here so a session can sign a Drive job with this same file and no
# third-party package. Proven offline against the RFC's own test vectors.
# --------------------------------------------------------------------------
_EP = 2 ** 255 - 19
_EL = 2 ** 252 + 27742317777372353535851937790883648493


def _einv(x):
    return pow(x, _EP - 2, _EP)


_ED = -121665 * _einv(121666) % _EP
_EI = pow(2, (_EP - 1) // 4, _EP)


def _eadd(a, b):
    A = (a[1] - a[0]) * (b[1] - b[0]) % _EP
    B = (a[1] + a[0]) * (b[1] + b[0]) % _EP
    C = 2 * a[3] * b[3] * _ED % _EP
    D = 2 * a[2] * b[2] % _EP
    E, F, G, H = B - A, D - C, D + C, B + A
    return (E * F % _EP, G * H % _EP, F * G % _EP, E * H % _EP)


def _emul(s, pt):
    q = (0, 1, 1, 0)
    while s > 0:
        if s & 1:
            q = _eadd(q, pt)
        pt = _eadd(pt, pt)
        s >>= 1
    return q


def _eeq(a, b):
    if (a[0] * b[2] - b[0] * a[2]) % _EP:
        return False
    if (a[1] * b[2] - b[1] * a[2]) % _EP:
        return False
    return True


def _erecover_x(y, sign):
    if y >= _EP:
        return None
    x2 = (y * y - 1) * _einv(_ED * y * y + 1) % _EP
    if x2 == 0:
        return None if sign else 0
    x = pow(x2, (_EP + 3) // 8, _EP)
    if (x * x - x2) % _EP:
        x = x * _EI % _EP
    if (x * x - x2) % _EP:
        return None
    if (x & 1) != sign:
        x = _EP - x
    return x


_EGY = 4 * _einv(5) % _EP
_EGX = _erecover_x(_EGY, 0)
_EG = (_EGX, _EGY, 1, _EGX * _EGY % _EP)


def _ecompress(pt):
    zi = _einv(pt[2])
    x, y = pt[0] * zi % _EP, pt[1] * zi % _EP
    return int.to_bytes(y | ((x & 1) << 255), 32, "little")


def _edecompress(s):
    if len(s) != 32:
        return None
    y = int.from_bytes(s, "little")
    sign = y >> 255
    y &= (1 << 255) - 1
    x = _erecover_x(y, sign)
    if x is None:
        return None
    return (x, y, 1, x * y % _EP)


def _esecret_expand(secret):
    if len(secret) != 32:
        raise ValueError("an Ed25519 secret is 32 bytes")
    h = hashlib.sha512(secret).digest()
    a = int.from_bytes(h[:32], "little")
    a &= (1 << 254) - 8
    a |= (1 << 254)
    return a, h[32:]


def ed_public(secret):
    a, _ = _esecret_expand(secret)
    return _ecompress(_emul(a, _EG))


def ed_sign(secret, msg):
    a, prefix = _esecret_expand(secret)
    pub = _ecompress(_emul(a, _EG))
    r = int.from_bytes(hashlib.sha512(prefix + msg).digest(), "little") % _EL
    rs = _ecompress(_emul(r, _EG))
    h = int.from_bytes(hashlib.sha512(rs + pub + msg).digest(), "little") % _EL
    s = (r + h * a) % _EL
    return rs + int.to_bytes(s, 32, "little")


def ed_verify(public, msg, sig):
    try:
        if len(public) != 32 or len(sig) != 64:
            return False
        A = _edecompress(public)
        if not A:
            return False
        rs = sig[:32]
        R = _edecompress(rs)
        if not R:
            return False
        s = int.from_bytes(sig[32:], "little")
        if s >= _EL:
            return False
        h = int.from_bytes(hashlib.sha512(rs + public + msg).digest(),
                           "little") % _EL
        return _eeq(_emul(s, _EG), _eadd(R, _emul(h, A)))
    except Exception:                                          # noqa: BLE001
        return False


def job_message(name, content):
    """Exactly what is signed: a fixed context, the job's name, its bytes."""
    return SIG_CONTEXT + name.encode("utf-8") + b"\n" + content


def authorized_keys():
    """[(32 raw bytes, label)] from authorized_keys.txt; [] shuts the door."""
    out = []
    try:
        with open(KEYS_FILE, "r", encoding="utf-8-sig",
                  errors="replace") as fh:
            for line in fh:
                # a file saved by Notepad or PowerShell as UTF-16 still reads
                line = line.replace("\x00", "").replace("\ufffd", "").strip()
                if not line or line.startswith("#"):
                    continue
                parts = line.split(None, 1)
                hx = parts[0].lower()
                if len(hx) == 64 and re.fullmatch(r"[0-9a-f]{64}", hx):
                    out.append((bytes.fromhex(hx),
                                parts[1].strip() if len(parts) > 1 else ""))
    except OSError:
        pass
    return out


# --------------------------------------------------------------------------
# S449 -- straight to the clinic server, signed with this PC's own key
# --------------------------------------------------------------------------
UPLOAD_CONTEXT = b"clinic-lab-upload-v1\n"
UPLOAD_MAX_BYTES = 5 * 1024 * 1024
UPLOAD_NAME_BAD = re.compile(r"[^A-Za-z0-9 ._()\-]")
REPORT_MARKS = {"consultation": (b"Consultation Date", b"Mode Of Payment"),
                "followup": (b"Appointment ID", b"Mobile No")}


def upload_message(kind, ts, name, mtime, body):
    """Exactly what is signed (the server's reception_door.py builds the same
    bytes): a fixed context, the kind, this PC's clock, the file's name and
    time, and the SHA-256 of the body."""
    return (UPLOAD_CONTEXT + kind.encode("ascii") + b"\n"
            + str(ts).encode("ascii") + b"\n" + name.encode("utf-8") + b"\n"
            + str(mtime).encode("ascii") + b"\n"
            + hashlib.sha256(body).hexdigest().encode("ascii"))


def upload_secret(make=True):
    """This PC's signing secret, made here the first time and never sent
    anywhere. None if it cannot be read or made."""
    try:
        with open(UPLOAD_KEY_FILE, "r", encoding="ascii", errors="replace") as fh:
            hx = fh.read().strip()
        if re.fullmatch(r"[0-9a-fA-F]{64}", hx):
            return bytes.fromhex(hx)
    except OSError:
        pass
    if not make or os.path.exists(UPLOAD_KEY_FILE):
        return None                  # a damaged key is never silently replaced
    try:
        secret = os.urandom(32)
        with open(UPLOAD_KEY_FILE, "w", encoding="ascii") as fh:
            fh.write(secret.hex() + "\n")
        if IS_WIN:                   # this user, SYSTEM and Administrators only
            run_quiet(["icacls", UPLOAD_KEY_FILE, "/inheritance:r", "/grant:r",
                       "%s:F" % os.environ.get("USERNAME", ""),
                       "*S-1-5-18:F", "*S-1-5-32-544:F"], timeout=20)
        log("direct upload: a new signing key was made on this PC")
        return secret
    except OSError as ex:
        log("direct upload: could not make the signing key: %s" % ex)
        return None


def upload_public():
    secret = upload_secret()
    return ed_public(secret).hex() if secret else None


def _post_signed(cfg, path, kind, body, name="", mtime="", timeout=15,
                 max_answer=65536):
    """(http code or None, answer dict or None, short error or None)."""
    secret = upload_secret()
    if not secret:
        return None, None, "this PC has no signing key (upload_key.txt)"
    try:
        import urllib.error
        import urllib.request
    except Exception as ex:                                    # noqa: BLE001
        return None, None, "no HTTPS support in this Python: %s" % ex

    class _NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *a, **k):                   # noqa: ARG002
            return None              # a login page is not an answer

    ts = int(time.time())
    sig = ed_sign(secret, upload_message(kind, ts, name, mtime, body))
    req = urllib.request.Request(
        cfg["server_url"] + path, data=body, method="POST",
        headers={"Content-Type": "application/octet-stream",
                 "User-Agent": "LabAgent/%s" % AGENT_VERSION,
                 "X-Rx-Time": str(ts), "X-Rx-Sig": sig.hex(),
                 "X-Rx-Name": name, "X-Rx-Mtime": str(mtime)})
    code, raw = None, b""
    try:
        with urllib.request.build_opener(_NoRedirect).open(req, timeout=timeout) as r:
            code, raw = r.status, r.read(max_answer)
    except urllib.error.HTTPError as ex:
        code = ex.code
        try:
            raw = ex.read(65536)
        except Exception:                                      # noqa: BLE001
            raw = b""
    except Exception as ex:                                    # noqa: BLE001
        return None, None, ("%s: %s" % (ex.__class__.__name__, ex))[:160]
    try:
        ans = json.loads(raw.decode("utf-8", errors="replace"))
        if not isinstance(ans, dict):
            ans = None
    except ValueError:
        ans = None
    if code == 200 and ans and ans.get("ok"):
        return code, ans, None
    return code, ans, ("the server answered %s%s" % (
        code, (" -- %s" % str(ans.get("message") or ans.get("status"))[:110])
        if ans else " (its direct-upload door is not there yet)"))[:160]


def enroll(code):
    """`--enroll <code>`: run by the setup file from the Clinic PCs page (S450).
    Gives the server this PC's PUBLIC key under the page's one-time code, then
    posts one signed heartbeat to prove the direct road works. Prints plain
    lines; 0 only when both worked."""
    quiet_errors()
    ensure_dirs()
    cfg = load_config()
    pub = upload_public()
    if not pub:
        sys.stdout.write("this PC could not make its signing key\n")
        return 1
    try:
        import urllib.error
        import urllib.request
        req = urllib.request.Request(
            cfg["server_url"] + "/finance/api/lab/enroll-not-a-door", method="POST",
            data=json.dumps({"pc_key": pub, "agent": AGENT_VERSION,
                             "computer": os.environ.get("COMPUTERNAME", "")}).encode("utf-8"),
            headers={"Content-Type": "application/json", "X-Kit-Code": str(code),
                     "User-Agent": "LabAgent/%s" % AGENT_VERSION})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                code_, raw = r.status, r.read(65536)
        except urllib.error.HTTPError as ex:
            code_, raw = ex.code, ex.read(65536)
        try:
            ans = json.loads(raw.decode("utf-8", errors="replace"))
        except ValueError:
            ans = {}
        if code_ != 200 or not isinstance(ans, dict) or not ans.get("ok"):
            sys.stdout.write("the server did not take this PC's key: %s %s\n" % (
                code_, str((ans or {}).get("message") or "")[:160]))
            return 1
    except Exception as ex:                                    # noqa: BLE001
        sys.stdout.write("the server could not be reached: %s: %s\n"
                         % (ex.__class__.__name__, str(ex)[:160]))
        return 1
    st = new_state()
    beat, _procs = build_beat(st, cfg)
    _c, _a, err = _post_signed(cfg, "/finance/api/lab/heartbeat",
                               "heartbeat", json.dumps(beat).encode("utf-8"))
    if err:
        sys.stdout.write("the key is enrolled, but the first report was not accepted: %s\n" % err)
        return 1
    sys.stdout.write("the server knows this PC and accepted its first report\n")
    return 0


def _sent_read():
    try:
        with open(UPLOAD_SENT_FILE, "r", encoding="utf-8") as fh:
            got = json.load(fh)
        return got if isinstance(got, dict) else {}
    except (OSError, ValueError):
        return {}


def _sent_write(sent):
    try:
        keep = dict(sorted(sent.items(), key=lambda kv: kv[1].get("at", ""))[-500:])
        _write(UPLOAD_SENT_FILE, json.dumps(keep, indent=1))
        return True
    except OSError as ex:
        log("direct upload: could not record what was sent: %s" % ex)
        return False


def report_candidates(folders, days, cache):
    """[(path, kind, mtime, md5)] -- files that are one of the two Docterz
    reports by NAME and by FIRST LINE, changed in the last `days` days and no
    longer being written. Nothing else in a folder is ever opened."""
    out, t = [], time.time()
    for folder in folders:
        try:
            names = os.listdir(folder) if folder else []
        except OSError:
            continue
        for n in names:
            kind = _report_kind(n.lower())
            if not kind:
                continue
            p = os.path.join(folder, n)
            try:
                size, m = os.path.getsize(p), os.path.getmtime(p)
            except OSError:
                continue
            if not (0 < size <= UPLOAD_MAX_BYTES) or t - m > days * 86400 or t - m < 20:
                continue
            key = (p, size, m)
            if key not in cache:
                try:
                    with open(p, "rb") as fh:
                        raw = fh.read()
                except OSError:
                    continue         # Drive still bringing it down; next pass
                head = raw[:4096]
                cache[key] = hashlib.md5(raw).hexdigest() if all(
                    mark in head for mark in REPORT_MARKS[kind]) else None
            if cache[key]:
                out.append((p, kind, m, cache[key]))
    out.sort(key=lambda r: r[2])
    return out


def direct_pass(st, cfg, beat):
    """After each heartbeat: the same heartbeat to the server, then any report
    it has not had. Never raises; what happened goes into the next heartbeat."""
    up = st["upload"]
    if not cfg.get("direct_upload"):
        return
    code, ans, err = _post_signed(cfg, "/finance/api/lab/heartbeat",
                                  "heartbeat", json.dumps(beat).encode("utf-8"))
    if err:
        up["fail_streak"] += 1
        if up["last_error"] != err:
            log("direct upload: heartbeat not accepted -- %s" % err)
        up["last_error"] = err
        return                       # the server is not there: no report is tried
    if up["fail_streak"] or up["ok_at"] is None:
        log("direct upload: the server accepted the heartbeat")
    up["ok_at"], up["fail_streak"], up["last_error"] = iso(), 0, None
    if beat.get("switched_off"):
        return
    try:
        snapshot_pass(st, cfg)
    except Exception as ex:                                    # noqa: BLE001
        st["snapshot"]["fail_streak"] += 1
        st["snapshot"]["last_error"] = ("%s: %s" % (ex.__class__.__name__, ex))[:160]
        log("snapshot FAILED: %s" % st["snapshot"]["last_error"])




# --------------------------------------------------------------------------
# S655 -- job 8: the Labmate snapshot, straight to the server in signed parts
# --------------------------------------------------------------------------
# Why. The lab PC is switched off every evening and on again at ~08:30 IST, so
# a night-time job can never run here. At start-up (yesterday is complete) and
# every few hours while the PC is on, lab.mdb and Captdata.mdb are copied,
# zipped and posted to the clinic server in 4 MB parts, each part signed like
# every other request; the server checks the whole file's SHA-256 before it
# keeps it. Labmate itself is never opened and never stopped: a Jet database
# that is open for use is still readable, and the start-up copy is taken
# before the staff begin. The staff's own Backupdata zip is left exactly as it
# is. Nothing here reads a patient record: the files travel whole, as bytes.
SNAP_DIR = P("snapshot")
SNAP_SENT_FILE = P("snapshot_sent.json")
SNAP_NAME_RE = re.compile(r"^(labpc|dthpc)_\d{8}_\d{4}\.zip$")   # S1258: dthpc_ = the DTH laptop


def labmate_facts(cfg):
    """Counts, sizes and dates of the Labmate folder -- never a record."""
    d = str(cfg.get("labmate_dir") or "")
    res = {"dir": d, "folder_present": os.path.isdir(d), "files": {}, "missing": [],
           "staff_zip_newest": None, "staff_zip_modified": None, "staff_zips": 0}
    if not res["folder_present"]:
        return res
    for n in cfg["labmate_files"]:
        p = os.path.join(d, n)
        try:
            res["files"][n] = {"mb": round(os.path.getsize(p) / 1048576.0, 1),
                               "modified": iso(os.path.getmtime(p))}
        except OSError:
            res["missing"].append(n)
    newest = None
    try:
        for n in os.listdir(d):
            if re.fullmatch(r"\d{8}_\d+A\.zip", n, re.IGNORECASE):
                res["staff_zips"] += 1
                m = os.path.getmtime(os.path.join(d, n))
                if newest is None or m > newest[1]:
                    newest = (n, m)
    except OSError:
        pass
    if newest:
        res["staff_zip_newest"], res["staff_zip_modified"] = newest[0], iso(newest[1])
    return res


def snap_interval(cfg, ts=None):
    """S1205: seconds to the next copy -- snapshot_work_minutes inside snapshot_work_hours, else snapshot_every_hours."""
    lt = time.localtime(ts if ts is not None else time.time())
    a, b = cfg["snapshot_work_hours"].split("-")
    m = lt.tm_hour * 60 + lt.tm_min
    lo, hi = int(a[:2]) * 60 + int(a[3:]), int(b[:2]) * 60 + int(b[3:])
    inside = lo <= m < hi if lo <= hi else (m >= lo or m < hi)
    return cfg["snapshot_work_minutes"] * 60 if inside else cfg["snapshot_every_hours"] * 3600


def file_sha256(p):
    """S1209: the file's content fingerprint (read in 1 MB pieces; Labmate keeps it open for reading by others)."""
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def labmate_stamp(cfg):
    """S1209: {file: [bytes, sha256]} of the Labmate files now -- what 'unchanged' is judged on (S1205 used the
    modified time, which Windows does not move while Labmate holds the file open)."""
    d = str(cfg.get("labmate_dir") or "")
    out = {}
    for n in cfg["labmate_files"]:
        try:
            p = os.path.join(d, n)
            out[n] = [os.path.getsize(p), file_sha256(p)]
        except OSError:
            pass
    return out


def snapshot_facts(st, cfg):
    s = st["snapshot"]
    return {"enabled": bool(cfg.get("snapshot_enabled") and cfg.get("direct_upload")),
            "every_hours": cfg.get("snapshot_every_hours"),
            "work_minutes": cfg.get("snapshot_work_minutes"), "work_hours": cfg.get("snapshot_work_hours"),
            "skipped_unchanged": s.get("skipped", 0),
            "settle_seconds": cfg.get("snapshot_settle_seconds"), "min_gap_seconds": cfg.get("snapshot_min_gap_seconds"),
            "sent_when_still": s.get("settled", 0),                              # S1250
            "delta": delta_facts(st, cfg),                                       # S1313
            "last_sent": s["last_sent"], "last_name": s["last_name"],
            "next_due": iso(s["due_at"]) if s.get("due_at") else None,
            "sent_since_start": s["sent"], "failed_in_a_row": s["fail_streak"],
            "last_error": s["last_error"]}


def _snap_sent_read():
    try:
        with open(SNAP_SENT_FILE, "r", encoding="utf-8") as fh:
            got = json.load(fh)
        return got if isinstance(got, dict) else {}
    except (OSError, ValueError):
        return {}


def _snap_sent_write(sent):
    keep = dict(sorted(sent.items())[-200:])
    _write(SNAP_SENT_FILE, json.dumps(keep, indent=1))


def _copy_whole(src, dst, tries=4):
    """A plain copy, repeated when the file was being written during the read:
    the copy is kept only when size and bytes read agree."""
    last = None
    for i in range(tries):
        try:
            size, mt = os.path.getsize(src), os.path.getmtime(src)
            with open(src, "rb") as a, open(dst, "wb") as b:
                shutil.copyfileobj(a, b, 1 << 20)
            if os.path.getsize(dst) == size and os.path.getsize(src) == size and os.path.getmtime(src) == mt:
                return size
            last = "the file changed while it was being copied"
        except OSError as ex:
            last = "%s: %s" % (ex.__class__.__name__, ex)
        time.sleep(2 + 3 * i)
    raise OSError(last or "copy failed")


def build_snapshot(cfg):
    """(zip path, name, sha256, size, [files]) -- or raises with the reason."""
    import zipfile
    d = str(cfg.get("labmate_dir") or "")
    if not os.path.isdir(d):
        raise OSError("the Labmate folder %s is not there" % d)
    os.makedirs(SNAP_DIR, exist_ok=True)
    for old in os.listdir(SNAP_DIR):
        try:
            os.remove(os.path.join(SNAP_DIR, old))
        except OSError:
            pass
    stamp = now().strftime("%Y%m%d_%H%M")
    name = "%s_%s.zip" % ("dthpc" if cfg.get("site") == "dth" else "labpc", stamp)   # S1258
    zpath = os.path.join(SNAP_DIR, name)
    done = []
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED, allowZip64=True) as z:
        for n in cfg["labmate_files"]:
            src = os.path.join(d, n)
            if not os.path.isfile(src):
                continue
            tmp = os.path.join(SNAP_DIR, n + ".copy")
            taken = time.time()                         # S1209: the copy is as of this moment
            size = _copy_whole(src, tmp)
            sha = file_sha256(tmp)
            z.write(tmp, n)
            os.remove(tmp)
            done.append({"name": n, "bytes": size, "modified": iso(max(taken, os.path.getmtime(src))),
                         "file_modified": iso(os.path.getmtime(src)), "sha256": sha})
        z.writestr("SNAPSHOT.txt", json.dumps({"taken": iso(), "computer": os.environ.get("COMPUTERNAME", ""),
                                               "agent": AGENT_VERSION, "files": done}, indent=1))
    if not done:
        os.remove(zpath)
        raise OSError("none of the Labmate files was found in %s" % d)
    size = os.path.getsize(zpath)
    if size > cfg["snapshot_zip_max_mb"] * 1048576:
        os.remove(zpath)
        raise OSError("the snapshot zip is %d MB, more than snapshot_zip_max_mb" % (size // 1048576))
    h = hashlib.sha256()
    with open(zpath, "rb") as fh:
        for c in iter(lambda: fh.read(1 << 20), b""):
            h.update(c)
    return zpath, name, h.hexdigest(), size, done


def send_snapshot(cfg, zpath, name, sha, size, files):
    """Posts the zip in parts, then the finish line. Returns None, or the error."""
    part = cfg["snapshot_part_bytes"]
    total = (size + part - 1) // part
    mtime = int(os.path.getmtime(zpath))
    # what the server already holds of this name (a resumed send after a dropped line)
    code, ans, err = _post_signed(cfg, "/finance/api/lab/snap/status", "snap-status",
                                  json.dumps({"name": name, "parts": total}).encode("utf-8"), name, mtime)
    if err:
        return "status: " + err
    have = set(int(x) for x in (ans.get("have") or []) if str(x).isdigit())
    if ans.get("status") == "DONE":
        return None
    with open(zpath, "rb") as fh:
        for i in range(total):
            fh.seek(i * part)
            chunk = fh.read(part)
            if i in have:
                continue
            pname = "%s.part%03dof%03d" % (name, i + 1, total)
            code, ans, err = _post_signed(cfg, "/finance/api/lab/snap/part", "snap-part", chunk, pname, mtime,
                                          timeout=120)
            if err:
                return "part %d of %d: %s" % (i + 1, total, err)
    fin = {"name": name, "parts": total, "sha256": sha, "bytes": size, "files": files, "agent": AGENT_VERSION}
    code, ans, err = _post_signed(cfg, "/finance/api/lab/snap/finish", "snap-finish",
                                  json.dumps(fin).encode("utf-8"), name, mtime, timeout=120)
    if err:
        return "finish: " + err
    if ans.get("status") not in ("KEPT", "ALREADY"):
        return "finish: the server said %s" % ans.get("status")
    return None


def snapshot_once(st, cfg):
    """(name, None) when a snapshot was built and the server kept it; (None, error) otherwise."""
    s = st["snapshot"]
    s["last_try"] = time.time()
    pend = s.get("pending")
    if pend and os.path.isfile(pend["zpath"]) and time.time() - pend["built"] < 6 * 3600:
        zpath, name, sha, size, files = pend["zpath"], pend["name"], pend["sha"], pend["size"], pend["files"]
        log("snapshot: trying %s again (built %s)" % (name, iso(pend["built"])))
    else:
        s["pending"] = None
        try:
            zpath, name, sha, size, files = build_snapshot(cfg)
        except Exception as ex:                                    # noqa: BLE001
            s["fail_streak"] += 1
            s["last_error"] = ("build: %s" % ex)[:160]
            log("snapshot: could not build -- %s" % s["last_error"])
            return None, s["last_error"]
        log("snapshot: built %s (%d MB, %s)" % (name, size // 1048576, ", ".join(f["name"] for f in files)))
    err = send_snapshot(cfg, zpath, name, sha, size, files)
    if err:
        # the zip is kept: the next try (snapshot_retry_minutes later) sends only the parts the server lacks
        s["pending"] = {"zpath": zpath, "name": name, "sha": sha, "size": size, "files": files,
                        "built": s.get("pending", {}).get("built") if s.get("pending") else time.time()}
        s["fail_streak"] += 1
        s["last_error"] = err[:160]
        log("snapshot: NOT kept by the server -- %s" % err)
        return None, err
    s["pending"] = None
    try:
        os.remove(zpath)
    except OSError:
        pass
    s["fail_streak"], s["last_error"] = 0, None
    s["last_sent"], s["last_name"], s["sent"] = iso(), name, s["sent"] + 1
    s["last_ok_ts"] = time.time()
    s["due_at"] = time.time() + snap_interval(cfg)
    s["last_stamp"] = {f["name"]: [f["bytes"], f.get("sha256")] for f in files}           # S1209: by content
    sent = _snap_sent_read()
    sent[name] = {"at": iso(), "sha256": sha, "bytes": size, "files": [f["name"] for f in files],
                  "stamp": s["last_stamp"]}
    _snap_sent_write(sent)
    log("snapshot: the server kept %s (sha256 %s); next due %s" % (name, sha[:16], iso(s["due_at"])))
    return name, None


def snapshot_pass(st, cfg):
    """Called after each accepted heartbeat. Sends when due; after a failure
    waits snapshot_retry_minutes before the next try."""
    s = st["snapshot"]
    if not (cfg.get("snapshot_enabled") and cfg.get("direct_upload")):
        return
    t = time.time()
    if t - st["started_ts"] < cfg["snapshot_start_delay_seconds"]:
        return                       # let the PC finish waking up
    due = s["due_at"]
    if s.get("last_ok_ts"):                             # S1205: the interval of NOW (working hours or not)
        due = min(due, s["last_ok_ts"] + snap_interval(cfg, t))
    if t < due:
        return
    if s["fail_streak"] and t - s["last_try"] < cfg["snapshot_retry_minutes"] * 60:
        return
    if delta_minute_taken(st):                          # S1313: a small update already has this minute's name
        return
    if cfg.get("snapshot_skip_unchanged") and not s.get("pending"):
        if "last_stamp" not in s:                       # after a restart: the last copy the server kept
            sent = _snap_sent_read()
            last = sent[max(sent)] if sent else {}
            s["last_stamp"] = last.get("stamp") if isinstance(last, dict) else None
        now_stamp = labmate_stamp(cfg)
        if now_stamp and s.get("last_stamp") == now_stamp:
            s["skipped"] = s.get("skipped", 0) + 1
            s["last_ok_ts"] = t                         # nothing new: the server's last copy is still the latest
            s["due_at"] = t + snap_interval(cfg, t)
            return
    snapshot_once(st, cfg)


def snapshot_look(st, cfg):
    """S1250 (S655.4): the closing-time gap. Every snapshot_look_seconds Labmate's content is looked at; once it has
    changed since the copy the server last kept and then stayed the same for snapshot_settle_seconds, a copy goes at
    once -- never two closer than snapshot_min_gap_seconds -- instead of waiting for the 15-minute turn. So the last
    entries of the evening leave about a minute after the staff stop typing, before the PC is switched off.
    The 15-minute pass after each heartbeat is unchanged. Returns True when a copy was sent and kept."""
    s = st["snapshot"]
    if not (cfg.get("snapshot_enabled") and cfg.get("direct_upload")):
        return False
    t = time.time()
    if t - st["started_ts"] < cfg["snapshot_start_delay_seconds"]:
        return False
    if s.get("pending"):
        return False                                    # a copy waiting to go again: the regular pass owns it
    if s["fail_streak"] and t - s["last_try"] < cfg["snapshot_retry_minutes"] * 60:
        return False
    if "last_stamp" not in s:                           # after a restart: the last copy the server kept
        sent = _snap_sent_read()
        last = sent[max(sent)] if sent else {}
        s["last_stamp"] = last.get("stamp") if isinstance(last, dict) else None
    now_stamp = labmate_stamp(cfg)
    if not now_stamp:
        return False
    if now_stamp == s.get("last_stamp"):                # the server already has this content
        s["look_stamp"], s["look_since"] = now_stamp, t
        return False
    if now_stamp != s.get("look_stamp"):                # changed since the last look: wait for it to go still
        s["look_stamp"], s["look_since"] = now_stamp, t
        return False
    if t - s.get("look_since", t) < cfg["snapshot_settle_seconds"]:
        return False
    if t - (s.get("last_ok_ts") or 0) < cfg["snapshot_min_gap_seconds"]:
        return False
    if delta_minute_taken(st):                          # S1313: a small update already has this minute's name
        return False
    log("snapshot: Labmate still for %d s after a change -- sending now" % int(t - s.get("look_since", t)))
    s["settled"] = s.get("settled", 0) + 1
    name, _err = snapshot_once(st, cfg)
    return bool(name)


# --------------------------------------------------------------------------
# S1313 (S655.5) -- the SMALL UPDATE. His word 06:45-06:52 14-Dec: a Labmate
# entry on the clinic's pages within a minute or two. Every delta_look_seconds
# Lab.mdb is looked at; once it has changed since the last update and stayed
# the same for delta_settle_seconds, lab_delta.py (beside this file) is started
# at low priority: from its own copy of Lab.mdb it writes the day's bills, their
# receipts and the new log lines into a small zip (DELTA.json); the agent then
# sends it by the copies' own signed road. Never two within
# delta_min_gap_seconds; never while one is being built; never in the minute a
# full copy took (the server keeps one file per name). The full copies go on as
# before -- they carry the tests and results, and they are the backup.
# --------------------------------------------------------------------------
DELTA_DIR = P("delta")
DELTA_PY = P("lab_delta.py")
DELTA_LIBS = P("libs", "access_libs.zip")
DELTA_STATE = P("delta_state.json")
BELOW_NORMAL = 0x00004000


def delta_name(cfg, ts=None):
    return "%s_%s.zip" % (cfg.get("delta_source") or "labpc",
                          time.strftime("%Y%m%d_%H%M", time.localtime(ts if ts is not None else time.time())))


def delta_minute_taken(st, ts=None):
    """True when a small update was sent under this minute's name (a full copy then waits for the next minute)."""
    d = st.get("delta") or {}
    name = d.get("last_name")
    return bool(name) and name[6:] == time.strftime("%Y%m%d_%H%M", time.localtime(ts if ts is not None else time.time())) + ".zip"


def _delta_state_read():
    try:
        with open(DELTA_STATE, "r", encoding="utf-8") as fh:
            got = json.load(fh)
        return got if isinstance(got, dict) else {}
    except (OSError, ValueError):
        return {}


def delta_facts(st, cfg):
    d = st.get("delta") or {}
    return {"enabled": bool(cfg.get("delta_enabled") and cfg.get("direct_upload")) and os.path.isfile(DELTA_PY)
            and os.path.isfile(DELTA_LIBS), "sent_since_start": d.get("sent", 0), "last_sent": d.get("last_sent"),
            "last_name": d.get("last_name"), "building": bool(d.get("proc")), "failed_in_a_row": d.get("fail_streak", 0),
            "last_error": d.get("last_error"), "last_bills": d.get("last_bills"), "last_seconds": d.get("last_seconds")}


def _delta_fail(d, why):
    d["fail_streak"] = d.get("fail_streak", 0) + 1
    d["last_error"] = str(why)[:160]
    d["proc"] = None
    log("delta: %s" % d["last_error"])


def delta_look(st, cfg):
    """Returns True when an update was sent and kept."""
    d = st["delta"]
    if not (cfg.get("delta_enabled") and cfg.get("direct_upload")):
        return False
    if not (os.path.isfile(DELTA_PY) and os.path.isfile(DELTA_LIBS)):
        return False
    t = time.time()
    if t - st["started_ts"] < cfg["snapshot_start_delay_seconds"]:
        return False
    p = d.get("proc")
    if p is not None:                                   # one is being built
        if p["popen"].poll() is None:
            if t - p["started"] > cfg["delta_timeout_seconds"]:
                try:
                    kill_tree(p["popen"].pid)
                except Exception:                                       # noqa: BLE001
                    pass
                _delta_fail(d, "the builder took more than %d s -- stopped" % cfg["delta_timeout_seconds"])
            return False
        out = p["out"]
        d["proc"] = None
        if os.path.isfile(out + ".err"):
            try:
                why = open(out + ".err", encoding="utf-8", errors="replace").read()
            except OSError:
                why = "?"
            _delta_fail(d, "build: " + why)
            return False
        try:
            meta = json.load(open(out + ".json", encoding="utf-8"))
        except (OSError, ValueError):
            _delta_fail(d, "build: no result (exit %s)" % p["popen"].returncode)
            return False
        name = os.path.basename(out) + ".zip"
        files = [{"name": "DELTA.json", "bytes": meta.get("bytes"), "modified": meta.get("asof")}]
        err = send_snapshot(cfg, meta["zip"], name, meta["sha256"], meta["bytes"], files)
        for x in (".zip", ".json"):
            try:
                os.remove(out + x)
            except OSError:
                pass
        if err:
            _delta_fail(d, "not kept by the server -- %s" % err)
            return False
        d["fail_streak"], d["last_error"] = 0, None
        d["sent"] = d.get("sent", 0) + 1
        d["last_sent"], d["last_name"], d["last_ok_ts"] = iso(), name, time.time()
        d["last_stamp"] = p["stamp"]
        d["last_bills"], d["last_seconds"] = meta.get("bills"), meta.get("seconds")
        d["max_log_id"] = max(int(d.get("max_log_id") or 0), int(meta.get("max_log_id") or 0))
        try:
            _write(DELTA_STATE, json.dumps({"max_log_id": d["max_log_id"], "last_name": name, "at": iso()}))
        except OSError:
            pass
        log("delta: the server kept %s (%s bills, %s log lines, built in %s s)"
            % (name, meta.get("bills"), meta.get("log_lines"), meta.get("seconds")))
        return True
    if d.get("fail_streak") and t - d.get("last_try", 0) < cfg["delta_retry_minutes"] * 60:
        return False
    if "max_log_id" not in d:                           # after a restart: where the last update ended
        d["max_log_id"] = int(_delta_state_read().get("max_log_id") or 0)
    stamp = labmate_stamp({"labmate_dir": cfg["labmate_dir"], "labmate_files": ["lab.mdb"]})
    if not stamp:
        return False
    sn = st.get("snapshot") or {}
    if sn.get("last_stamp") == stamp and d.get("last_stamp") != stamp:
        d["last_stamp"] = stamp                         # a full copy already carried this content
    if stamp == d.get("last_stamp"):
        d["look_stamp"], d["look_since"] = stamp, t
        return False
    if stamp != d.get("look_stamp"):
        d["look_stamp"], d["look_since"] = stamp, t
        return False
    if t - d.get("look_since", t) < cfg["delta_settle_seconds"]:
        return False
    if t - (d.get("last_ok_ts") or 0) < cfg["delta_min_gap_seconds"]:
        return False
    name = delta_name(cfg, t)
    if name == sn.get("last_name") or name == d.get("last_name"):
        return False                                    # this minute's name is taken: the next look
    os.makedirs(DELTA_DIR, exist_ok=True)
    out = os.path.join(DELTA_DIR, name[:-4])
    src = os.path.join(cfg["labmate_dir"], "lab.mdb")
    cmd = [sys.executable, DELTA_PY, "--src", src, "--out", out, "--libs", DELTA_LIBS, "--source",
           cfg["delta_source"], "--days", str(cfg["delta_days"]), "--after-log-id", str(d.get("max_log_id") or 0),
           "--agent", AGENT_VERSION] + ([] if cfg.get("delta_tests") else ["--no-tests"])
    d["last_try"] = t
    try:
        po = subprocess.Popen(cmd, cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                              stdin=subprocess.DEVNULL, creationflags=(NO_WINDOW | BELOW_NORMAL) if IS_WIN else 0)
    except OSError as ex:
        _delta_fail(d, "could not start the builder: %s" % ex)
        return False
    d["proc"] = {"popen": po, "out": out, "started": t, "stamp": stamp}
    log("delta: Labmate still for %d s after a change -- building %s" % (int(t - d.get("look_since", t)), name))
    return False


# --------------------------------------------------------------------------
# where does the clinic Drive live today?  (searched fresh, never cached --
# the letter moves when Drive is switched between streaming and mirroring)
# --------------------------------------------------------------------------
def find_my_drive(cfg=None):
    """S1259: on site "dth" only a My Drive that holds archive_rel (the one shared folder) counts -- the DTH laptop
    never uses the clinic Drive. On LABPC (site "lab") the rule is as before."""
    if cfg is None:
        cfg = load_config()
    dth = cfg.get("site") == "dth"
    want = list(cfg.get("archive_rel") or [])
    roots = ["%s:\\My Drive" % c for c in string.ascii_uppercase]
    roots.append(os.path.join(os.environ.get("USERPROFILE", ""), "My Drive"))
    for r in roots:
        try:
            if dth:
                if want and os.path.isdir(os.path.join(r, *want)):
                    return r
                # S1259b: a folder shared to this account and added to My Drive appears there as a shortcut FILE; Drive
                # for desktop keeps the folder itself at <drive>\.shortcut-targets-by-id\<id>\<name>. Return that <id>
                # folder as the root, so root\<name>\FromDTH is the shared folder's own FromDTH.
                if want and len(r) > 2 and r[1] == ":":
                    sc = r[:2] + "\\.shortcut-targets-by-id"
                    try:
                        for e in sorted(os.listdir(sc)):
                            if os.path.isdir(os.path.join(sc, e, *want)):
                                return os.path.join(sc, e)
                    except OSError:
                        pass
                continue
            if os.path.isdir(os.path.join(r, "Clinic Records")) or \
               os.path.isdir(os.path.join(r, "Clinic Data Archive")):
                return r
        except OSError:
            continue
    return None


def drive_sub(my_drive, rel, make=False):
    if not my_drive:
        return None
    p = os.path.join(my_drive, *rel)
    try:
        if os.path.isdir(p):
            return p
        if make and os.path.isdir(os.path.dirname(p)):
            os.makedirs(p, exist_ok=True)
            return p
    except OSError:
        pass
    return None


def drive_out(my_drive, cfg):
    """S1258: FromLab for LABPC, FromDTH for the DTH laptop -- each machine its own folder, never the other's."""
    return drive_sub(my_drive, list(cfg["archive_rel"]) + ["FromDTH" if cfg.get("site") == "dth" else "FromLab"], True)


def drive_in(my_drive, cfg):
    """S1258: ToLab for LABPC, ToDTH for the DTH laptop -- a job put for one machine never runs on the other."""
    return drive_sub(my_drive, list(cfg["archive_rel"]) + ["ToDTH" if cfg.get("site") == "dth" else "ToLab"], True)


# --------------------------------------------------------------------------
# what is running
# --------------------------------------------------------------------------
def process_names():
    """{image name, lower-cased: [pids]} from tasklist, or None if unknown."""
    rc, text = run_quiet(["tasklist", "/FO", "CSV", "/NH"], timeout=40)
    if rc != 0:
        return None
    out = {}
    try:
        for row in csv.reader(io.StringIO(text)):
            if len(row) >= 2 and row[1].strip().isdigit():
                out.setdefault(row[0].strip().lower(), []).append(int(row[1]))
    except csv.Error:
        return None
    return out or None


def kill_tree(pid):
    run_quiet(["taskkill", "/PID", str(pid), "/T", "/F"], timeout=20)


# --------------------------------------------------------------------------
# the watches -- COUNTS AND DATES ONLY
# --------------------------------------------------------------------------
def _files(folder):
    """[(lower-cased name, mtime)] for the plain files in a folder."""
    out = []
    try:
        names = os.listdir(folder)
    except OSError:
        return None
    for n in names:
        if n.lower() == "desktop.ini":
            continue
        p = os.path.join(folder, n)
        try:
            if os.path.isfile(p):
                out.append((n.lower(), os.path.getmtime(p)))
        except OSError:
            continue
    return out


def _report_kind(low):
    if low.endswith(".csv"):
        if low.startswith("consultation_report"):
            return "consultation"
        if low.startswith("followup_logs"):
            return "followup"
    return None


def scan_reports(folder):
    res = {"present": False}
    files = _files(folder) if folder else None
    if files is None:
        return res
    today = dt.date.today()
    res = {"present": True, "other_files": 0}
    for kind in ("consultation", "followup"):
        res[kind + "_today"] = 0
        res[kind + "_newest"] = None
        res[kind + "_days_old"] = None
    newest = {}
    for low, m in files:
        kind = _report_kind(low)
        if not kind:
            res["other_files"] += 1
            continue
        try:
            day = dt.date.fromtimestamp(m)
        except (OSError, OverflowError, ValueError):
            res["other_files"] += 1  # a file with no usable date
            continue
        if day == today:
            res[kind + "_today"] += 1
        if m > newest.get(kind, 0):
            newest[kind] = m
    for kind, m in newest.items():
        res[kind + "_newest"] = iso(m)
        res[kind + "_days_old"] = (today - dt.date.fromtimestamp(m)).days
    return res


def scan_xray(inbox, check):
    res = {"inbox_present": False}
    files = _files(inbox) if inbox else None
    if files is not None:
        res["inbox_present"] = True
        res["inbox_waiting"] = len(files)
        res["inbox_oldest_hours"] = None
        if files:
            oldest = min(m for _, m in files)
            res["inbox_oldest_hours"] = round((time.time() - oldest) / 3600.0, 1)
        res["last_filed"] = None
        filed = os.path.join(inbox, "_filed")
        try:
            subs = [os.path.getmtime(os.path.join(filed, d))
                    for d in os.listdir(filed)
                    if os.path.isdir(os.path.join(filed, d))]
            if subs:
                res["last_filed"] = iso(max(subs))
        except OSError:
            pass
    cf = _files(check) if check else None
    res["check_waiting"] = None if cf is None else len(cf)
    return res


def chrome_download_dirs():
    """{profile folder: download folder or None} read from Chrome's own
    Preferences files. None means Chrome's default, the Downloads folder."""
    base = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Google", "Chrome",
                        "User Data")
    out = {}
    try:
        profs = [d for d in os.listdir(base)
                 if d == "Default" or d.startswith("Profile ")]
    except OSError:
        return None
    for prof in sorted(profs):
        try:
            # read and CLOSE before parsing: Chrome replaces this file and
            # must never find it held open
            with open(os.path.join(base, prof, "Preferences"), "rb") as fh:
                raw = fh.read()
            pref = json.loads(raw.decode("utf-8", errors="replace"))
            dl = pref.get("download") or {}
            out[prof] = dl.get("default_directory")
        except (OSError, ValueError):
            continue
    return out


def chrome_set_download_dir(target, procs=None):
    """Point every Chrome profile's download folder at `target`.

    ONLY while Chrome is closed: Chrome owns its Preferences file while it
    runs and would write its own copy back. The file is read strictly, the
    one value is changed, the original is kept beside it once as
    Preferences.before_clinicagent, and the new file goes in by rename.
    Returns [(profile, what happened)]; nothing here ever raises.
    """
    out = []
    if not target or not os.path.isdir(target):
        return [("*", "the Docterz exports folder is not there -- nothing changed")]
    if procs is None:
        procs = process_names()
    if procs is None:
        return [("*", "the process list could not be read -- nothing changed")]
    if "chrome.exe" in procs:
        return [("*", "Chrome is running -- nothing changed")]
    base = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Google", "Chrome",
                        "User Data")
    try:
        profs = sorted(d for d in os.listdir(base)
                       if d == "Default" or d.startswith("Profile "))
    except OSError:
        return [("*", "Chrome has no profile on this PC yet -- nothing changed")]
    for prof in profs:
        path = os.path.join(base, prof, "Preferences")
        try:
            with open(path, "rb") as fh:
                raw = fh.read()
            pref = json.loads(raw.decode("utf-8"))      # strict: never guess
            if not isinstance(pref, dict):
                raise ValueError("not a settings object")
            dl = pref.get("download")
            if not isinstance(dl, dict):
                dl = pref["download"] = {}
            if _same_path(dl.get("default_directory"), target) and \
               not dl.get("prompt_for_download"):
                out.append((prof, "already set"))
                continue
            dl["default_directory"] = target
            dl["prompt_for_download"] = False
            keep = path + ".before_clinicagent"
            if not os.path.exists(keep):
                with open(keep, "wb") as fh:
                    fh.write(raw)
            tmp = path + ".clinicagent.tmp"
            with open(tmp, "wb") as fh:
                fh.write(json.dumps(pref, separators=(",", ":"),
                                    ensure_ascii=False).encode("utf-8"))
            again = process_names()
            if again is None or "chrome.exe" in again:
                os.remove(tmp)
                out.append((prof, "Chrome started meanwhile -- nothing changed"))
                continue
            _replace(tmp, path)
            out.append((prof, "SET to %s" % target))
        except Exception as ex:                                # noqa: BLE001
            out.append((prof, "left alone (%s: %s)" % (ex.__class__.__name__, ex)))
    return out or [("*", "Chrome has no profile on this PC yet -- nothing changed")]


def _same_path(a, b):
    if not a or not b:
        return False

    def norm(p):
        return str(p).replace("/", "\\").rstrip("\\").lower()
    return norm(a) == norm(b)


def disk_free_gb(path):
    try:
        return round(shutil.disk_usage(path).free / (1024.0 ** 3), 1)
    except OSError:
        return None


def share_ready(name):
    """Is the owner's read-only share there? None when it cannot be asked.

    Read from the registry, where Windows keeps its shares. NOT `net share
    <name>`: without administrator rights that prints the share and then
    fails with "System error 5", so it said NO for a share that was there
    (the live walk of S449.2, 02-Oct-2026).
    """
    if not IS_WIN or not re.fullmatch(r"[A-Za-z0-9_$-]{1,40}", str(name or "")):
        return None
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                            r"SYSTEM\CurrentControlSet\Services\LanmanServer\Shares") as k:
            try:
                winreg.QueryValueEx(k, str(name))
                return True
            except FileNotFoundError:
                return False
    except Exception:                                          # noqa: BLE001
        return None


def is_off(path):
    """The switch is the FILE. A file whose first word is ON counts as absent,
    because a linked session can write a file here but cannot delete one."""
    try:
        with open(path, "r", encoding="utf-8-sig", errors="replace") as fh:
            word = re.sub(r"[^A-Za-z]", "", fh.read(64))
        return not word.upper().startswith("ON")
    except OSError:
        return False


def build_beat(st, cfg):
    procs = process_names()
    my_drive = find_my_drive()
    reports_dir = drive_sub(my_drive, cfg["docterz_rel"])
    inbox = drive_sub(my_drive, cfg["xray_inbox_rel"])
    check = drive_sub(my_drive, cfg["xray_check_rel"])
    chrome = chrome_download_dirs()
    downloads = os.path.join(os.environ.get("USERPROFILE", ""), "Downloads")
    keys = authorized_keys()

    beat = {
        "agent_version": AGENT_VERSION,
        "written_at": iso(),
        "agent_started": st["started_at"],
        "computer": os.environ.get("COMPUTERNAME", ""),
        "user": os.environ.get("USERNAME", ""),
        "python": sys.version.split()[0],
        "pc_uptime_hours": uptime_hours(),
        "windows": windows_state(),
        "switched_off": is_off(OFF_ALL),
        "jobs_off": is_off(OFF_JOBS),
        "google_drive_running": None if procs is None
        else "googledrivefs.exe" in procs,
        "my_drive": my_drive,
        "claude_app_running": None if procs is None else "claude.exe" in procs,
        "chrome_running": None if procs is None else "chrome.exe" in procs,
        "docterz_exports": scan_reports(reports_dir),
        "downloads_folder": scan_reports(downloads),
        "chrome_download_dirs": chrome,
        "chrome_saves_to_exports": None,
        "xray": scan_xray(inbox, check),
        "disk_free_gb_c": disk_free_gb(os.path.splitdrive(ROOT)[0] + "\\"
                                       if IS_WIN else ROOT),
        "owner_view": {
            "tailscale_running": None if procs is None
            else "tailscaled.exe" in procs,
            "share_ready": share_ready(cfg.get("share_name")),
        },
        "jobs": {
            "waiting": _count(JOBS_IN),
            "running": st["job"]["name"] if st.get("job") else None,
            "done_since_start": st["jobs_done"],
            "last": st.get("last_job"),
        },
        "drive_jobs": {
            "keys_enrolled": len(keys),
            "key_fingerprints": [hashlib.sha256(k).hexdigest()[:16]
                                 for k, _ in keys],
            "refused_since_start": st["drive_refused"],
        },
        "repairs": st["repairs"][-5:],
        "agent_md5": _md5(AGENT_FILE),
        "direct_upload": {
            "enabled": bool(cfg.get("direct_upload")),
            "server": cfg.get("server_url"),
            "public_key": upload_public(),
            "last_accepted": st["upload"]["ok_at"],
            "failed_in_a_row": st["upload"]["fail_streak"],
            "last_error": st["upload"]["last_error"],
            "reports_sent_since_start": st["upload"]["reports_sent"],
            "last_report_sent": st["upload"]["last_report_at"],
        },
        "server_jobs": {
            "enabled": bool(cfg.get("direct_upload") and cfg.get("server_jobs")),
            "last_answer": st["server_jobs"]["ok_at"],
            "taken_since_start": st["server_jobs"]["taken"],
            "results_waiting": len(st["server_results"]),
            "last_error": st["server_jobs"]["last_error"],
        },
        "labmate": labmate_facts(cfg),
        "snapshot": snapshot_facts(st, cfg),
    }
    if chrome is not None and reports_dir:
        beat["chrome_saves_to_exports"] = any(
            _same_path(v, reports_dir) for v in chrome.values())

    # one list of things a person should look at, in plain words
    att = []
    if beat["switched_off"]:
        att.append("the agent is SWITCHED OFF (_off\\ALL_OFF.txt): no jobs, no repairs")
    if beat["google_drive_running"] is False:
        att.append("Google Drive is NOT running")
    if not my_drive:
        att.append("My Drive is not visible on this PC")
    if beat["chrome_saves_to_exports"] is False and cfg.get("watch_docterz"):     # S1205
        att.append("Chrome is NOT saving into Docterz exports")
    if beat["claude_app_running"] is False and cfg.get("keep_claude_running"):
        att.append("the Claude app is not running (no way in from the owner's PC)")
    free = beat["disk_free_gb_c"]
    if free is not None and free < float(cfg["disk_warn_gb"]):
        att.append("disk space is low: %.1f GB free" % free)
    old = beat["xray"].get("inbox_oldest_hours")
    if old is not None and old > float(cfg["xray_stuck_hours"]):
        att.append("%d X-ray file(s) waiting in the inbox, the oldest %.0f h"
                   % (beat["xray"].get("inbox_waiting", 0), old))
    du = beat["direct_upload"]
    if du["enabled"] and du["failed_in_a_row"] >= 3:
        att.append("the server has not accepted the direct upload %d times in a row (%s)"
                   % (du["failed_in_a_row"], du["last_error"]))
    lm = beat["labmate"]
    if not lm.get("folder_present"):
        att.append("the Labmate folder %s is not there" % cfg.get("labmate_dir"))
    elif lm.get("missing"):
        att.append("Labmate file(s) not found: %s" % ", ".join(lm["missing"]))
    sn = beat["snapshot"]
    if sn.get("enabled") and sn.get("failed_in_a_row", 0) >= 3:
        att.append("the Labmate snapshot has failed %d times in a row (%s)"
                   % (sn["failed_in_a_row"], sn.get("last_error")))
    beat["attention"] = att
    return beat, procs


def _count(folder):
    try:
        return len([n for n in os.listdir(folder)
                    if os.path.isfile(os.path.join(folder, n))])
    except OSError:
        return None


def _yn(v):
    return "unknown" if v is None else ("yes" if v else "NO")


def _windows_words(w):
    if not isinstance(w, dict):
        return "not read"
    return ("%s %s build %s | system files dated %s | last cumulative "
            "update installed %s"
            % (w.get("product") or "?", w.get("release") or "",
               w.get("build") or "?", w.get("system_files_dated") or "unknown",
               w.get("update_installed") or "unknown"))


def human(beat):
    r, d, x = beat["docterz_exports"], beat["downloads_folder"], beat["xray"]

    def rep(s):
        if not s.get("present"):
            return "folder not found"
        return ("consultation newest %s (%s today) | follow-up newest %s "
                "(%s today) | other files %s"
                % (s.get("consultation_newest") or "never",
                   s.get("consultation_today"),
                   s.get("followup_newest") or "never",
                   s.get("followup_today"), s.get("other_files")))
    lines = [
        "LAB PC AGENT %s  --  written %s" % (beat["agent_version"],
                                                    beat["written_at"]),
        "",
        "ATTENTION: " + ("nothing" if not beat["attention"] else ""),
    ]
    for a in beat["attention"]:
        lines.append("   * " + a)
    lines += [
        "",
        "AGENT   : up since %s, PC up %s h, user %s on %s"
        % (beat["agent_started"], beat["pc_uptime_hours"], beat["user"],
           beat["computer"]),
        "SWITCH  : %s" % ("OFF" if beat["switched_off"] else
                          ("on, jobs off" if beat["jobs_off"] else "on")),
        "DRIVE   : running %s | My Drive at %s"
        % (_yn(beat["google_drive_running"]), beat["my_drive"] or "NOT FOUND"),
        "CLAUDE  : app running %s" % _yn(beat["claude_app_running"]),
        "CHROME  : saves into Docterz exports %s"
        % _yn(beat["chrome_saves_to_exports"]),
        "REPORTS : Docterz exports -- " + rep(r),
        "          Downloads       -- " + rep(d),
        "X-RAY   : inbox waiting %s (oldest %s h) | last filed %s | check %s"
        % (x.get("inbox_waiting"), x.get("inbox_oldest_hours"),
           x.get("last_filed"), x.get("check_waiting")),
        "DISK    : %s GB free" % beat["disk_free_gb_c"],
        "WINDOWS : " + _windows_words(beat.get("windows")),
        "VIEW    : Tailscale running %s | the owner's read-only share %s"
        % (_yn((beat.get("owner_view") or {}).get("tailscale_running")),
           _yn((beat.get("owner_view") or {}).get("share_ready"))),
        "JOBS    : waiting %s | running %s | done since start %s"
        % (beat["jobs"]["waiting"], beat["jobs"]["running"],
           beat["jobs"]["done_since_start"]),
        "DRIVE JOBS: %s" % ("door SHUT (no key enrolled)"
                            if not beat["drive_jobs"]["keys_enrolled"] else
                            "%d key(s) enrolled, %d refused since start"
                            % (beat["drive_jobs"]["keys_enrolled"],
                               beat["drive_jobs"]["refused_since_start"])),
    ]
    du = beat.get("direct_upload") or {}
    lines.append("SERVER  : direct upload %s | last accepted %s | reports sent since start %s%s"
                 % ("on" if du.get("enabled") else "OFF",
                    du.get("last_accepted") or "not yet",
                    du.get("reports_sent_since_start"),
                    (" | %s" % du["last_error"]) if du.get("last_error") else ""))
    sv = beat.get("server_jobs") or {}
    lines.append("SERVER JOBS: %s | the server last answered %s | taken since start %s%s"
                 % ("on" if sv.get("enabled") else "OFF",
                    sv.get("last_answer") or "not yet", sv.get("taken_since_start"),
                    (" | %s" % sv["last_error"]) if sv.get("last_error") else ""))
    lm, sn = beat.get("labmate") or {}, beat.get("snapshot") or {}
    lines.append("LABMATE : folder %s | %s" % (
        "present" if lm.get("folder_present") else "NOT FOUND",
        " | ".join("%s %s MB, %s" % (n, f.get("mb"), f.get("modified") or "?")
                   for n, f in sorted((lm.get("files") or {}).items())) or "no file read"))
    lines.append("STAFF ZIP: newest %s (%s)" % (lm.get("staff_zip_newest") or "none",
                                                  lm.get("staff_zip_modified") or "-"))
    lines.append("SNAPSHOT: %s | last sent %s (%s) | next due %s | sent since start %s%s" % (
        "on" if sn.get("enabled") else "OFF", sn.get("last_sent") or "not yet", sn.get("last_name") or "-",
        sn.get("next_due") or "-", sn.get("sent_since_start"),
        (" | %s" % sn["last_error"]) if sn.get("last_error") else ""))
    dl = sn.get("delta") or {}                                                  # S1313
    lines.append("UPDATES : %s | last sent %s (%s, %s bills, %s s) | sent since start %s%s" % (
        "on" if dl.get("enabled") else "OFF", dl.get("last_sent") or "not yet", dl.get("last_name") or "-",
        dl.get("last_bills") if dl.get("last_bills") is not None else "-",
        dl.get("last_seconds") if dl.get("last_seconds") is not None else "-", dl.get("sent_since_start", 0),
        (" | %s" % dl["last_error"]) if dl.get("last_error") else ""))
    for rp in beat["repairs"]:
        lines.append("REPAIR  : " + rp)
    return "\r\n".join(lines) + "\r\n"


def _replace(src, dst, tries=6):
    """os.replace, patient with a virus scanner holding the file a moment."""
    for i in range(tries):
        try:
            os.replace(src, dst)
            return
        except PermissionError:
            if i == tries - 1:
                raise
            time.sleep(0.25)


def _write(path, data):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="") as fh:
        fh.write(data)
    _replace(tmp, path)


def write_beat(beat, cfg):
    text, blob = human(beat), json.dumps(beat, indent=2)
    for path, data in ((LOCAL_BEAT_TXT, text), (LOCAL_BEAT_JSON, blob)):
        try:
            _write(path, data)
        except OSError as ex:
            log("could not write %s: %s" % (path, ex))
    out = drive_out(beat["my_drive"], cfg)
    if not out:
        log("clinic Drive FromLab folder not found -- heartbeat is LOCAL ONLY")
        return False
    ok = True
    for name, data in (("heartbeat.json", blob), ("heartbeat.txt", text)):
        try:
            # written in place, not by rename: Drive keeps one file with a
            # history, where a rename would leave a new file every 5 minutes
            with open(os.path.join(out, name), "w", encoding="utf-8",
                      newline="") as fh:
                fh.write(data)
        except OSError as ex:
            ok = False
            log("could not write %s to Drive: %s" % (name, ex))
    return ok


# --------------------------------------------------------------------------
# keeping the doors open
# --------------------------------------------------------------------------
def _spawn(cmd):
    subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                     stderr=subprocess.DEVNULL, creationflags=NO_WINDOW)


def _cmd_exe():
    return os.path.join(os.environ.get("SystemRoot", r"C:\Windows"),
                        "System32", "cmd.exe")


def _start_detached(target):
    """Open a program or shortcut the way a double-click does, through
    `start`, so it is NOT a child of this agent: stopping the agent (the
    guard and the installer stop the whole tree) must never take Google
    Drive or the Claude app down with it."""
    _spawn([_cmd_exe(), "/d", "/c", "start", "", target])


def start_google_drive():
    base = os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"),
                        "Google", "Drive File Stream")
    bat = os.path.join(base, "launch.bat")
    if os.path.isfile(bat):
        _start_detached(bat)
        return "launch.bat"
    try:
        vers = sorted((d for d in os.listdir(base)
                       if os.path.isfile(os.path.join(base, d,
                                                      "GoogleDriveFS.exe"))),
                      key=lambda v: [int(x) if x.isdigit() else 0
                                     for x in v.split(".")])
    except OSError:
        vers = []
    if vers:
        _start_detached(os.path.join(base, vers[-1], "GoogleDriveFS.exe"))
        return vers[-1]
    return None


def find_claude_shortcut():
    for env in ("APPDATA", "PROGRAMDATA"):
        base = os.path.join(os.environ.get(env, ""), "Microsoft", "Windows",
                            "Start Menu", "Programs")
        for r, _ds, fs in os.walk(base):
            for f in fs:
                if f.lower() == "claude.lnk":
                    return os.path.join(r, f)
    return None


def start_claude(cfg):
    cmd = cfg.get("claude_start_command")
    if isinstance(cmd, list) and cmd:
        _spawn([str(c) for c in cmd])
        return "configured command"
    lnk = find_claude_shortcut()
    if lnk:
        _start_detached(lnk)
        return "Start-menu shortcut"
    return None


def repairs(st, cfg, beat, procs):
    if procs is None or beat["switched_off"]:
        return
    t = time.time()
    if t - st["started_ts"] < float(cfg["repair_grace_seconds"]):
        return                       # at logon everything is still starting
    gap = float(cfg["repair_min_gap_seconds"])
    for key, wanted, running, starter, label in (
            ("drive", cfg["repair_drive"], beat["google_drive_running"],
             start_google_drive, "Google Drive"),
            ("claude", cfg["keep_claude_running"], beat["claude_app_running"],
             lambda: start_claude(cfg), "the Claude app")):
        if not wanted or running is not False:
            continue
        if t - st["repair_at"].get(key, 0) < gap:
            continue
        st["repair_at"][key] = t
        try:
            how = starter()
        except Exception as ex:                                # noqa: BLE001
            how = None
            log("could not start %s: %s: %s" % (label, ex.__class__.__name__, ex))
        note = ("%s  %s was not running -- %s"
                % (iso(), label, ("started it (%s)" % how) if how
                   else "and I found no way to start it"))
        st["repairs"].append(note)
        log(note)
    # Chrome saving somewhere else: put right, but only while Chrome is closed
    if cfg.get("repair_chrome_download") and \
       beat.get("chrome_saves_to_exports") is False and \
       "chrome.exe" not in procs and t - st["repair_at"].get("chrome", 0) >= gap:
        st["repair_at"]["chrome"] = t
        target = drive_sub(beat.get("my_drive"), cfg["docterz_rel"])
        res = chrome_set_download_dir(target, procs)
        note = "%s  Chrome was not saving into Docterz exports -- %s" % (
            iso(), "; ".join("%s: %s" % r for r in res))
        st["repairs"].append(note)
        log(note)


# --------------------------------------------------------------------------
# jobs
# --------------------------------------------------------------------------
def job_command(path):
    ext = os.path.splitext(path)[1].lower()
    sysroot = os.environ.get("SystemRoot", r"C:\Windows")
    if ext == ".ps1":
        return [os.path.join(sysroot, "System32", "WindowsPowerShell", "v1.0",
                             "powershell.exe"),
                "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
                "-File", path]
    if ext in (".cmd", ".bat"):
        return [os.path.join(sysroot, "System32", "cmd.exe"), "/d", "/c", path]
    if ext == ".py":
        exe = sys.executable or "python"
        if exe.lower().endswith("pythonw.exe"):
            exe = exe[:-len("pythonw.exe")] + "python.exe"
        return [exe, path]
    return None


def job_timeout(path, cfg):
    """`timeout=900` on a COMMENT line (#, REM or ::) within the first ten
    lines, else the default. Only a comment counts: the live walk of S448.1
    took `p.wait(timeout=30)` in a job's own code for the directive."""
    t = int(cfg["job_timeout_default"])
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            head = [fh.readline() for _ in range(10)]
        for line in head:
            m = re.match(r"\s*(?:#|rem\b|::)\s*timeout\s*[=:]\s*(\d{1,6})\b",
                         line, re.I)
            if m:
                t = int(m.group(1))
                break
    except OSError:
        pass
    return max(5, min(t, int(cfg["job_timeout_max"])))


def _job_name_ok(name):
    return bool(JOB_NAME_RE.match(name)) and \
        os.path.splitext(name)[1].lower() in JOB_EXTS


def write_result(name, header, body):
    lines = ["JOB: %s" % name] + header + ["AGENT: %s" % AGENT_VERSION,
                                           "-" * 60, ""]
    _write(os.path.join(JOBS_OUT, name + ".out.txt"),
           "\r\n".join(lines) + body)


def refuse_local(name, why):
    """A file in jobs\\in that will never run is said so, once, and moved."""
    src = os.path.join(JOBS_IN, name)
    safe = re.sub(r"[^A-Za-z0-9._-]", "_", name)[:100] or "unnamed"
    try:
        os.replace(src, os.path.join(
            JOBS_DONE, "%s__REFUSED__%s" % (now().strftime("%Y%m%d-%H%M%S"), safe)))
    except OSError:
        return
    try:
        write_result(safe, ["REFUSED: %s" % why, "ENDED: %s" % iso()], "")
    except OSError:
        pass
    log("job refused: %s (%s)" % (safe, why))


def poll_local_jobs(st, cfg):
    """Start the next job in jobs\\in, oldest name first, one at a time."""
    if st.get("job"):
        return
    try:
        names = sorted(n for n in os.listdir(JOBS_IN)
                       if os.path.isfile(os.path.join(JOBS_IN, n)))
    except OSError:
        return
    seen = {}
    for name in names:
        low = name.lower()
        if low == "desktop.ini" or low.endswith((".tmp", ".part", ".crdownload")):
            continue
        path = os.path.join(JOBS_IN, name)
        try:
            sig = (os.path.getsize(path), os.path.getmtime(path))
        except OSError:
            continue
        seen[name] = sig
        # a file still being written is left for the next look -- and that
        # is decided BEFORE its name is judged, so an upload passing through
        # a temporary name is never taken away half-written
        if st["job_sizes"].get(name) != sig or abs(time.time() - sig[1]) < 2:
            continue
        if not _job_name_ok(name):
            refuse_local(name, "the name must be letters, digits, . _ - and "
                               "end in .ps1 .cmd .bat or .py")
            continue
        if start_job(st, cfg, name):
            break
    st["job_sizes"] = seen


def start_job(st, cfg, name):
    src = os.path.join(JOBS_IN, name)
    run_path = os.path.join(JOBS_RUNNING, name)
    try:
        os.replace(src, run_path)
    except OSError:
        return False                 # still held by whoever is writing it
    cmd = job_command(run_path)
    timeout = job_timeout(run_path, cfg)
    raw_path = os.path.join(JOBS_RUNNING, name + ".raw")
    started = time.time()
    fh = None
    try:
        os.remove(os.path.join(JOBS_OUT, name + ".out.txt"))
    except OSError:
        pass                         # no earlier result under this name
    try:
        fh = open(raw_path, "wb")
        proc = subprocess.Popen(cmd, cwd=JOBS_WORK, stdin=subprocess.DEVNULL,
                                stdout=fh, stderr=subprocess.STDOUT,
                                creationflags=NO_WINDOW)
    except Exception as ex:                                    # noqa: BLE001
        try:
            if fh is not None:
                fh.close()
        except Exception:                                      # noqa: BLE001
            pass
        log("job %s could not start: %s: %s" % (name, ex.__class__.__name__, ex))
        finish_files(st, cfg, name, started, None, False,
                     "COULD NOT START: %s: %s" % (ex.__class__.__name__, ex))
        return True
    st["job"] = {"name": name, "proc": proc, "fh": fh, "started": started,
                 "timeout": timeout, "raw": raw_path, "md5": _md5(run_path)}
    log("job started: %s (pid %d, timeout %ds, md5 %s)"
        % (name, proc.pid, timeout, st["job"]["md5"]))
    return True


def poll_running_job(st, cfg):
    job = st.get("job")
    if not job:
        return
    rc = job["proc"].poll()
    timed_out = False
    if rc is None:
        if time.time() - job["started"] < job["timeout"]:
            return
        timed_out = True
        log("job %s passed its %ds limit -- stopping it" % (job["name"],
                                                             job["timeout"]))
        kill_tree(job["proc"].pid)
        try:
            job["proc"].wait(timeout=8)
        except Exception:                                      # noqa: BLE001
            try:
                job["proc"].kill()
            except Exception:                                  # noqa: BLE001
                pass
        rc = job["proc"].poll()
    try:
        job["fh"].close()
    except Exception:                                          # noqa: BLE001
        pass
    st["job"] = None
    finish_files(st, cfg, job["name"], job["started"], rc, timed_out, None,
                 job.get("md5"))


def finish_files(st, cfg, name, started, rc, timed_out, error, md5=None):
    raw_path = os.path.join(JOBS_RUNNING, name + ".raw")
    cap = int(cfg["job_output_max_bytes"])
    body = ""
    try:
        size = os.path.getsize(raw_path)
        with open(raw_path, "rb") as fh:
            if size <= cap:
                body = _decode(fh.read())
            else:
                head = fh.read(cap // 4)
                fh.seek(size - (cap - cap // 4))
                body = (_decode(head)
                        + "\r\n\r\n[... %d bytes cut from the middle ...]\r\n\r\n"
                        % (size - cap) + _decode(fh.read()))
    except OSError:
        pass
    header = ["STARTED: %s" % iso(started), "ENDED: %s" % iso(),
              "SECONDS: %.1f" % (time.time() - started),
              "EXIT: %s" % ("none" if rc is None else rc),
              "TIMED_OUT: %s" % ("yes" if timed_out else "no"),
              "SCRIPT_MD5: %s" % (md5 or "unknown")]
    if error:
        header.append("ERROR: %s" % error)
    try:
        write_result(name, header, body)
        try:
            os.remove(raw_path)
        except OSError:
            pass                     # swept at the next start
    except OSError as ex:
        # the raw output is the only copy left: keep it, beside the results
        log("could not write the result of %s: %s" % (name, ex))
        try:
            _replace(raw_path, os.path.join(JOBS_OUT, name + ".raw.txt"))
        except OSError:
            pass
    try:
        os.replace(os.path.join(JOBS_RUNNING, name), os.path.join(
            JOBS_DONE, "%s__%s" % (now().strftime("%Y%m%d-%H%M%S"), name)))
    except OSError:
        pass
    st["jobs_done"] += 1
    st["last_job"] = {"name": name, "ended": iso(), "exit": rc,
                      "timed_out": timed_out}
    log("job finished: %s exit %s%s" % (name, rc,
                                         " (TIMED OUT)" if timed_out else ""))
    if name.startswith(DRIVE_JOB_PREFIX):
        st["drive_results"].append(name)
    if name.startswith(SERVER_JOB_PREFIX):
        st["server_results"].append(name)
        _server_results_write(st["server_results"])
    prune(JOBS_DONE, int(cfg["keep_done"]))
    prune(JOBS_OUT, int(cfg["keep_done"]))


def prune(folder, keep):
    try:
        files = sorted((os.path.getmtime(os.path.join(folder, n)), n)
                       for n in os.listdir(folder)
                       if os.path.isfile(os.path.join(folder, n)))
    except OSError:
        return
    for _, n in files[:-keep] if keep > 0 and len(files) > keep else []:
        try:
            os.remove(os.path.join(folder, n))
        except OSError:
            pass


# --------------------------------------------------------------------------
# jobs that arrive through the clinic Drive -- signed, or not run
# --------------------------------------------------------------------------
def _seen_read():
    try:
        with open(SEEN_FILE, "r", encoding="utf-8") as fh:
            got = json.load(fh)
        return got if isinstance(got, dict) else {}
    except (OSError, ValueError):
        return {}


def _seen_write(seen):
    """True if the list reached the disk. Accepted names are kept for 30
    days -- far beyond the 48 hours in which a job can still be accepted --
    and are never pushed out by a flood of refused ones."""
    try:
        cutoff = (now() - dt.timedelta(days=30)).isoformat(timespec="seconds")
        good = {k: v for k, v in seen.items()
                if not v.get("refused") and v.get("at", "") >= cutoff}
        bad = sorted(((k, v) for k, v in seen.items() if v.get("refused")),
                     key=lambda kv: kv[1].get("at", ""))[-2000:]
        keep = dict(bad)
        keep.update(good)
        _write(SEEN_FILE, json.dumps(keep, indent=1))
        return True
    except OSError as ex:
        log("could not record the Drive jobs seen: %s" % ex)
        return False


def drive_job_stamp_verdict(name):
    """None if the name carries a signing time inside the window."""
    m = DRIVE_JOB_STAMP_RE.match(name)
    if not m:
        return "the name must begin with the signing time, YYYYMMDDTHHMMSS_"
    try:
        when = dt.datetime.strptime(m.group(1) + m.group(2), "%Y%m%d%H%M%S")
    except ValueError:
        return "the signing time in the name is not a real date"
    age_h = (now() - when).total_seconds() / 3600.0
    if age_h > DRIVE_JOB_MAX_AGE_HOURS:
        return "signed more than %d hours ago" % DRIVE_JOB_MAX_AGE_HOURS
    if age_h < -DRIVE_JOB_MAX_AHEAD_HOURS:
        return "its signing time is in the future"
    return None


def poll_drive_jobs(st, cfg):
    """Copy correctly signed jobs from ToLab\\jobs into jobs\\in.

    Every refusal is written down once, in FromLab\\results, and never
    retried: a name is used once. With no key enrolled nothing is even read.
    The name is recorded as used BEFORE the job is queued; if that record
    cannot be written the job is not queued at all.
    """
    keys = authorized_keys()
    if not keys:
        return
    my_drive = find_my_drive()
    inn, out = drive_in(my_drive, cfg), drive_out(my_drive, cfg)
    if not inn or not out:
        return
    jobs_dir = os.path.join(inn, "jobs")
    res_dir = os.path.join(out, "results")
    try:
        os.makedirs(jobs_dir, exist_ok=True)
        os.makedirs(res_dir, exist_ok=True)
        names = sorted(os.listdir(jobs_dir))
    except OSError:
        return
    seen = _seen_read()
    for name in names:
        path = os.path.join(jobs_dir, name)
        if name.lower().endswith(".sig") or not os.path.isfile(path):
            continue
        if name in seen or not os.path.isfile(path + ".sig"):
            continue                 # used already, or its signature not here yet
        try:
            if time.time() - os.path.getmtime(path + ".sig") < 5:
                continue             # the signature may still be arriving
        except OSError:
            continue
        verdict, content = None, b""
        if not _job_name_ok(name):
            verdict = "the name is not allowed"
        else:
            try:
                if os.path.getsize(path) > DRIVE_JOB_MAX_BYTES:
                    verdict = "the job is larger than 1 MB"
                else:
                    with open(path, "rb") as fh:
                        content = fh.read()
                    with open(path + ".sig", "r", encoding="ascii",
                              errors="replace") as fh:
                        sig_hex = fh.read().strip()
                    sig = bytes.fromhex(sig_hex) if re.fullmatch(
                        r"[0-9a-fA-F]{128}", sig_hex) else b""
                    msg = job_message(name, content)
                    if not any(ed_verify(k, msg, sig) for k, _ in keys):
                        verdict = "the signature does not match an enrolled key"
                    else:
                        verdict = drive_job_stamp_verdict(name)
            except OSError:
                continue             # Drive still bringing the file down
        seen[name] = {"at": iso(), "sha256": hashlib.sha256(content).hexdigest(),
                      "refused": verdict}
        if not _seen_write(seen):
            del seen[name]
            log("drive job %s NOT taken: its name could not be recorded" % name)
            continue
        if verdict:
            st["drive_refused"] += 1
            log("DRIVE JOB REFUSED: %s -- %s" % (name, verdict))
            try:
                _write(os.path.join(res_dir, re.sub(
                    r"[^A-Za-z0-9._-]", "_", name)[:100] + ".REFUSED.txt"),
                    "REFUSED %s\r\n%s\r\n" % (iso(), verdict))
            except OSError:
                pass
            continue
        try:
            tmp = os.path.join(JOBS_IN, DRIVE_JOB_PREFIX + name + ".tmp")
            with open(tmp, "wb") as fh:
                fh.write(content)
            _replace(tmp, os.path.join(JOBS_IN, DRIVE_JOB_PREFIX + name))
            log("drive job accepted: %s (sha256 %s)"
                % (name, seen[name]["sha256"][:16]))
        except OSError as ex:
            log("could not queue the drive job %s: %s" % (name, ex))
            continue
        # taken: move it out of the way so the folder shows what is waiting
        try:
            done_dir = os.path.join(jobs_dir, "_taken")
            os.makedirs(done_dir, exist_ok=True)
            os.replace(path, os.path.join(done_dir, name))
            os.replace(path + ".sig", os.path.join(done_dir, name + ".sig"))
        except OSError:
            pass
    # results of finished Drive jobs go back up
    for name in list(st["drive_results"]):
        src = os.path.join(JOBS_OUT, name + ".out.txt")
        try:
            shutil.copyfile(src, os.path.join(
                res_dir, name[len(DRIVE_JOB_PREFIX):] + ".out.txt"))
            st["drive_results"].remove(name)
        except OSError as ex:
            log("could not send the result of %s to Drive: %s" % (name, ex))


# --------------------------------------------------------------------------
# S453 -- the second job door: the clinic server relays, this PC decides
# --------------------------------------------------------------------------
def _server_results_read():
    try:
        with open(SERVER_RESULTS_FILE, "r", encoding="utf-8") as fh:
            got = json.load(fh)
        return [n for n in got if isinstance(n, str)][:50] if isinstance(got, list) else []
    except (OSError, ValueError):
        return []


def _server_results_write(names):
    try:
        _write(SERVER_RESULTS_FILE, json.dumps(list(names)[:50]))
    except OSError:
        pass


def poll_server_jobs(st, cfg):
    """Send back the results the server has not had, then ask it for the next
    job. A job from the server is held to exactly the Drive door's rules; the
    list of used names is the same one, so a job sent by both roads runs once.
    Never raises."""
    sj = st["server_jobs"]
    if not cfg.get("direct_upload") or not cfg.get("server_jobs"):
        return
    keys = authorized_keys()
    if not keys:
        return                       # no key enrolled: this door is shut too
    for name in list(st["server_results"]):
        raw = None
        try:
            with open(os.path.join(JOBS_OUT, name + ".out.txt"), "rb") as fh:
                raw = fh.read()
        except OSError:
            pass
        if raw is None:
            raw = b"the result of this job is no longer on the PC\r\n"
        if len(raw) > SERVER_RESULT_MAX:
            raw = (raw[:SERVER_RESULT_MAX // 4]
                   + b"\r\n\r\n[... cut from the middle to fit the server's limit ...]\r\n\r\n"
                   + raw[-(SERVER_RESULT_MAX - SERVER_RESULT_MAX // 4):])
        code, _ans, err = _post_signed(cfg, "/finance/api/lab/jobs/result",
                                       "job-result", raw,
                                       name[len(SERVER_JOB_PREFIX):], timeout=20)
        if err and code != 400:
            sj["last_error"] = err
            return                   # the server is not there: the next pass tries again
        st["server_results"].remove(name)
        _server_results_write(st["server_results"])
        log("server job: the result of %s %s" % (name, "was sent" if not err else
                                                 "was not wanted (%s)" % err))
    # a 1 MB job is 1.4 MB of base64: read enough to refuse it by its own rule
    code, ans, err = _post_signed(cfg, "/finance/api/lab/jobs/next",
                                  "jobs-next", b"", timeout=20,
                                  max_answer=2 * 1024 * 1024)
    if err:
        if sj["last_error"] != err:
            log("server jobs: not answered -- %s" % err)
        sj["last_error"] = err
        return
    if sj["last_error"] or sj["ok_at"] is None:
        log("server jobs: the server answers")
    sj["ok_at"], sj["last_error"] = iso(), None
    if (ans or {}).get("status") != "JOB":
        return
    name = str(ans.get("name") or "")
    if not _job_name_ok(name):
        if not sj.get("warned_name"):
            sj["warned_name"] = True
            log("SERVER JOB IGNORED: the server offered a name that is not allowed")
        return

    def ack(word):
        _post_signed(cfg, "/finance/api/lab/jobs/ack", "jobs-ack",
                     word.encode("utf-8")[:500], name, timeout=10)

    seen = _seen_read()
    if name in seen:                 # here already, by this road or by Drive
        ack("taken" if not seen[name].get("refused")
            else "refused earlier: %s" % seen[name]["refused"])
        return
    verdict, content = None, b""
    try:
        content = base64.b64decode(str(ans.get("job") or ""), validate=True)
        sig_hex = str(ans.get("sig") or "").strip()
        sig = bytes.fromhex(sig_hex) if re.fullmatch(r"[0-9a-fA-F]{128}",
                                                      sig_hex) else b""
    except (ValueError, binascii.Error):
        content, sig, verdict = b"", b"", "the job did not arrive whole"
    if not verdict:
        if len(content) > DRIVE_JOB_MAX_BYTES:
            verdict = "the job is larger than 1 MB"
        elif not any(ed_verify(k, job_message(name, content), sig)
                     for k, _ in keys):
            verdict = "the signature does not match an enrolled key"
        else:
            verdict = drive_job_stamp_verdict(name)
    seen[name] = {"at": iso(), "sha256": hashlib.sha256(content).hexdigest(),
                  "refused": verdict, "road": "server"}
    if not _seen_write(seen):
        log("server job %s NOT taken: its name could not be recorded" % name)
        return                       # offered again at the next pass
    if verdict:
        st["drive_refused"] += 1
        log("SERVER JOB REFUSED: %s -- %s" % (name, verdict))
        ack(verdict)
        return
    try:
        tmp = os.path.join(JOBS_IN, SERVER_JOB_PREFIX + name + ".tmp")
        with open(tmp, "wb") as fh:
            fh.write(content)
        _replace(tmp, os.path.join(JOBS_IN, SERVER_JOB_PREFIX + name))
    except OSError as ex:
        log("could not queue the server job %s: %s" % (name, ex))
        ack("this PC could not queue the job: %s" % ex)
        return
    sj["taken"] += 1
    log("server job accepted: %s (sha256 %s)" % (name, seen[name]["sha256"][:16]))
    ack("taken")


# --------------------------------------------------------------------------
# replacing this file safely
# --------------------------------------------------------------------------
def _compiles(path):
    import py_compile
    import tempfile
    fd, tmp = tempfile.mkstemp(suffix=".pyc")
    os.close(fd)
    try:
        py_compile.compile(path, cfile=tmp, doraise=True)
        return True, ""
    except Exception as ex:                                    # noqa: BLE001
        return False, "%s: %s" % (ex.__class__.__name__, ex)
    finally:
        try:
            os.remove(tmp)
        except OSError:
            pass


def take_update():
    """lab_agent.py.new -> this file. True means: leave now, code 42."""
    if not os.path.isfile(NEW_FILE):
        return False
    try:
        if time.time() - os.path.getmtime(NEW_FILE) < 3:
            return False             # still being written
    except OSError:
        return False
    new_md5 = _md5(NEW_FILE)
    if new_md5 == _md5(AGENT_FILE):
        try:
            os.remove(NEW_FILE)
        except OSError:
            pass
        log("update ignored: the new file is the one already running")
        return False
    ok, why = _compiles(NEW_FILE)
    if not ok:
        log("UPDATE REFUSED: the new agent does not compile -- %s" % why)
        try:
            os.replace(NEW_FILE, P("lab_agent.py.rejected"))
        except OSError:
            pass
        return False
    try:
        shutil.copyfile(AGENT_FILE, PREV_FILE)
        _write(UPDATE_MARKER, json.dumps(
            {"at": iso(), "from_md5": _md5(AGENT_FILE), "to_md5": new_md5,
             "from_version": AGENT_VERSION}))
        os.replace(NEW_FILE, AGENT_FILE)
    except OSError as ex:
        log("UPDATE FAILED while swapping files: %s" % ex)
        return False
    log("update installed (md5 %s) -- restarting under the guard" % new_md5)
    return True


def confirm_update():
    """A first heartbeat written means the new agent runs: keep it."""
    if os.path.exists(UPDATE_MARKER):
        try:
            os.remove(UPDATE_MARKER)
            log("update confirmed: this version wrote its first heartbeat")
        except OSError:
            pass


# --------------------------------------------------------------------------
def ensure_dirs():
    for d in (JOBS_IN, JOBS_RUNNING, JOBS_OUT, JOBS_DONE, JOBS_WORK, P("_off")):
        os.makedirs(d, exist_ok=True)
    if not os.path.exists(KEYS_FILE):
        _write(KEYS_FILE,
               "# One line per key that may send jobs through the clinic Drive:\r\n"
               "#   <64 hex characters of an Ed25519 public key>  <label>\r\n"
               "# Empty means the Drive door is shut. Local jobs need no key.\r\n")


def recover_orphans(st, cfg):
    """A job cut short by a restart is reported, never silently re-run."""
    try:
        names = [n for n in os.listdir(JOBS_RUNNING) if not n.endswith(".raw")]
    except OSError:
        return
    for name in names:
        log("job %s was running when the agent last stopped" % name)
        finish_files(st, cfg, name, time.time(), None, False,
                     "the agent restarted while this job was running; "
                     "it was NOT run again")
    try:
        for n in os.listdir(JOBS_RUNNING):
            if n.endswith(".raw"):
                os.remove(os.path.join(JOBS_RUNNING, n))
    except OSError:
        pass


def selftest():
    """Read-only. Prints what the agent can see; changes nothing but its own
    folders. Run by the installer and safe to run by hand."""
    quiet_errors()
    ensure_dirs()
    cfg = load_config()
    st = new_state()
    beat, procs = build_beat(st, cfg)
    sys.stdout.write(human(beat).replace("\r\n", "\n"))
    sys.stdout.write("\nprocess list read: %s\n" % _yn(procs is not None))
    lnk = find_claude_shortcut()
    sys.stdout.write("Claude app: %s\n"
                     % ("not kept running (config.json)" if not cfg.get("keep_claude_running")
                        else "started by the command in config.json" if cfg.get("claude_start_command")
                        else "started from its Start-menu shortcut" if lnk
                        else "NO WAY TO START IT -- set claude_start_command "
                             "in config.json"))
    vec = bytes.fromhex(
        "9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60")
    pub = ed_public(vec)
    ok = (pub.hex() == "d75a980182b10ab7d54bfed3c964073a"
                       "0ee172f3daa62325af021a68f707511a"
          and ed_verify(pub, b"", ed_sign(vec, b""))
          and not ed_verify(pub, b"x", ed_sign(vec, b"")))
    sys.stdout.write("signature check (RFC 8032 vector): %s\n"
                     % ("ok" if ok else "FAILED"))
    sys.stdout.write("direct upload: %s, this PC's public key %s\n"
                     % ("on" if cfg.get("direct_upload") else "OFF",
                        beat["direct_upload"]["public_key"] or "NOT MADE"))
    return 0 if ok else 1


def new_state():
    return {"started_at": iso(), "started_ts": time.time(), "job": None,
            "job_sizes": {}, "jobs_done": 0, "last_job": None,
            "drive_refused": 0, "drive_results": [], "repairs": [],
            "repair_at": {},
            "upload": {"ok_at": None, "fail_streak": 0, "last_error": None,
                       "reports_sent": 0, "last_report_at": None},
            "upload_cache": {},
            "server_jobs": {"ok_at": None, "last_error": None, "taken": 0},
            "server_results": _server_results_read(),
            "snapshot": {"last_sent": None, "last_name": None, "last_try": 0.0, "sent": 0,
                         "fail_streak": 0, "last_error": None, "due_at": time.time()},
            "delta": {"sent": 0, "last_sent": None, "last_name": None, "last_ok_ts": 0.0, "last_try": 0.0,
                      "fail_streak": 0, "last_error": None, "proc": None}}


def main():
    quiet_errors()
    ensure_dirs()
    st = new_state()
    cfg = load_config()
    log("=" * 60)
    log("lab_agent %s starting (python %s, pid %d)"
        % (AGENT_VERSION, sys.version.split()[0], os.getpid()))
    recover_orphans(st, cfg)
    last_beat = 0.0
    last_drive = 0.0
    last_server = 0.0
    last_look = 0.0
    last_delta = 0.0                                    # S1313
    last_tick = time.time()
    while True:
        cfg = load_config()
        # The PC slept, or its clock was corrected. Time that passed while
        # nothing ran is not charged to a running job, and a heartbeat is
        # written at once -- before the guard can mistake silence for death.
        t = time.time()
        gap = t - last_tick
        if gap > 120 or gap < 0:
            log("the clock jumped %+ds (sleep or a clock correction)" % int(gap))
            if st.get("job") and gap > 0:
                st["job"]["started"] += gap
            last_beat = 0.0
            last_drive = 0.0
        last_tick = t
        off = is_off(OFF_ALL)
        jobs_off = off or is_off(OFF_JOBS)

        poll_running_job(st, cfg)
        if not jobs_off:
            poll_local_jobs(st, cfg)
            if time.time() - last_drive >= cfg["drive_jobs_seconds"]:
                last_drive = time.time()
                try:
                    poll_drive_jobs(st, cfg)
                except Exception as ex:                        # noqa: BLE001
                    log("drive job pass FAILED: %s: %s"
                        % (ex.__class__.__name__, ex))
            if time.time() - last_server >= cfg["server_jobs_seconds"]:
                last_server = time.time()
                try:
                    poll_server_jobs(st, cfg)
                except Exception as ex:                        # noqa: BLE001
                    log("server job pass FAILED: %s: %s"
                        % (ex.__class__.__name__, ex))
                # time spent talking to the server is not a clock jump
                last_tick = time.time()

        if time.time() - last_beat >= cfg["beat_seconds"]:
            try:
                beat, procs = build_beat(st, cfg)
                write_beat(beat, cfg)
                confirm_update()
                repairs(st, cfg, beat, procs)
                try:
                    direct_pass(st, cfg, beat)
                except Exception as ex:                        # noqa: BLE001
                    log("direct upload FAILED: %s: %s"
                        % (ex.__class__.__name__, ex))
                # time spent talking to the server is not a clock jump
                last_tick = time.time()
            except Exception as ex:                            # noqa: BLE001
                log("heartbeat FAILED: %s: %s" % (ex.__class__.__name__, ex))
                try:
                    _write(LOCAL_BEAT_TXT, "HEARTBEAT FAILED %s\r\n%s: %s\r\n"
                           % (iso(), ex.__class__.__name__, ex))
                except OSError:
                    pass
            last_beat = time.time()

        if not off and time.time() - last_look >= cfg["snapshot_look_seconds"]:     # S1250
            last_look = time.time()
            try:
                snapshot_look(st, cfg)
            except Exception as ex:                                    # noqa: BLE001
                log("snapshot look FAILED: %s: %s" % (ex.__class__.__name__, ex))
            last_look = last_tick = time.time()     # time spent looking or sending is not a clock jump

        if not off and time.time() - last_delta >= cfg["delta_look_seconds"]:      # S1313
            last_delta = time.time()
            try:
                delta_look(st, cfg)
            except Exception as ex:                                    # noqa: BLE001
                log("delta look FAILED: %s: %s" % (ex.__class__.__name__, ex))
                st["delta"]["proc"] = None
            last_delta = last_tick = time.time()

        if not st.get("job") and not off:
            if os.path.exists(RESTART_FLAG):
                try:
                    os.remove(RESTART_FLAG)
                except OSError as ex:
                    # a flag that cannot be removed would restart for ever
                    if not st.get("flag_warned"):
                        st["flag_warned"] = True
                        log("RESTART.flag cannot be removed (%s) -- ignored" % ex)
                else:
                    log("restart asked for (RESTART.flag)")
                    return EXIT_RESTART
            if take_update():
                return EXIT_RESTART

        time.sleep(cfg["tick_seconds"])


def install_keys(src):
    """Add to authorized_keys.txt every key in `src` that is not there yet.
    Public keys only -- this is how a reinstall gets the Drive door back."""
    ensure_dirs()
    have = {k for k, _ in authorized_keys()}
    global KEYS_FILE
    mine, KEYS_FILE = KEYS_FILE, src
    try:
        new = [(k, lab) for k, lab in authorized_keys() if k not in have]
    finally:
        KEYS_FILE = mine
    if new:
        with open(KEYS_FILE, "a", encoding="utf-8", newline="") as fh:
            for k, lab in new:
                fh.write("%s  %s\r\n" % (k.hex(), lab))
    return len(new), len(have) + len(new)


def cli(argv):
    if argv[1] == "--selftest":
        return selftest()
    if argv[1] == "--set-chrome-download":
        quiet_errors()
        cfg = load_config()
        target = drive_sub(find_my_drive(), cfg["docterz_rel"])
        for prof, what in chrome_set_download_dir(target):
            sys.stdout.write("Chrome %s: %s\n" % (prof, what))
        return 0
    if argv[1] == "--enroll" and len(argv) > 2:
        sys.stdout.write("the lab PC is not enrolled by a code: its public key goes to the server in the kit\n")
        return 2
    if argv[1] == "--public-key":
        quiet_errors()
        ensure_dirs()
        so, sys.stdout = sys.stdout, None     # the key is the only line printed (a log line must not precede it)
        try:
            pub = upload_public()
        finally:
            sys.stdout = so
        sys.stdout.write((pub or "NO KEY") + "\n")
        return 0 if pub else 1
    if argv[1] == "--snapshot-now":
        quiet_errors()
        ensure_dirs()
        cfg = load_config()
        st = new_state()
        st["snapshot"]["due_at"] = 0.0
        name, err = snapshot_once(st, cfg)
        sys.stdout.write("snapshot: %s\n" % (err or ("sent %s" % name)))
        return 1 if err else 0
    if argv[1] == "--install-keys" and len(argv) > 2:
        added, total = install_keys(argv[2])
        sys.stdout.write("Drive-door keys: %d added from the kit, %d enrolled%s\n"
                         % (added, total, "" if total else " (the Drive door is shut)"))
        return 0
    sys.stdout.write("unknown option\n")
    return 2


if __name__ == "__main__":
    if len(sys.argv) > 1:
        sys.exit(cli(sys.argv))
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except BaseException:                                      # noqa: BLE001
        import traceback
        blob = ("lab_agent %s CRASHED at %s\n\n%s"
                % (AGENT_VERSION, iso(), traceback.format_exc()))
        for path in (CRASH_FILE, AGENT_LOG):
            try:
                with open(path, "a", encoding="utf-8") as fh:
                    fh.write(blob + "\n")
            except OSError:
                pass
        try:
            out = drive_out(find_my_drive(), load_config())
            if out:
                with open(os.path.join(out, "agent_crash.txt"), "w",
                          encoding="utf-8") as fh:
                    fh.write(blob)
        except Exception:                                      # noqa: BLE001
            pass
        raise

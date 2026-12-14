#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_agent_s1313.py -- builds the DTH laptop agent S655.8 from S655.7 (62b884b5) by anchored edits; each anchor must occur
exactly once. python3 make_agent_s1313.py <S655.4 file> <out file>"""
import hashlib
import sys

src, dst = sys.argv[1], sys.argv[2]
s = open(src, encoding="utf-8").read()
assert hashlib.md5(s.encode("utf-8")).hexdigest().startswith("62b884b5"), "not S655.7"


def rep(a, b):
    global s
    n = s.count(a)
    assert n == 1, "anchor found %d times: %r" % (n, a[:80])
    s = s.replace(a, b)


rep('AGENT_VERSION = "S655.7"      # S1259b',
    'AGENT_VERSION = "S655.8"      # S1318 (session 701): the S1313 SMALL UPDATE on the DTH laptop too (dthpc_ names, site dth),'
    ' the same file runs on LABPC (labpc_). S655.7: S1259b')

rep('''    "snapshot_zip_max_mb": 60,
}''', '''    "snapshot_zip_max_mb": 60,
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
}''')

rep('''    try:                                                # S1205: never more often than every 5 minutes''',
    '''    for k, lo, hi in (("delta_look_seconds", 10, 300), ("delta_settle_seconds", 10, 600),     # S1313
                      ("delta_min_gap_seconds", 60, 3600), ("delta_days", 1, 7), ("delta_timeout_seconds", 90, 900),
                      ("delta_retry_minutes", 1, 60)):
        try:
            cfg[k] = max(lo, min(int(float(cfg[k])), hi))
        except (TypeError, ValueError):
            cfg[k] = DEFAULTS[k]
    if cfg.get("delta_source") not in ("labpc", "dthpc"):
        cfg["delta_source"] = DEFAULTS["delta_source"]
    cfg["delta_source"] = "dthpc" if cfg.get("site") == "dth" else "labpc"    # S1318: the name is the computer's
    try:                                                # S1205: never more often than every 5 minutes''')

rep('''            "snapshot": {"last_sent": None, "last_name": None, "last_try": 0.0, "sent": 0,
                         "fail_streak": 0, "last_error": None, "due_at": time.time()}}''',
    '''            "snapshot": {"last_sent": None, "last_name": None, "last_try": 0.0, "sent": 0,
                         "fail_streak": 0, "last_error": None, "due_at": time.time()},
            "delta": {"sent": 0, "last_sent": None, "last_name": None, "last_ok_ts": 0.0, "last_try": 0.0,
                      "fail_streak": 0, "last_error": None, "proc": None}}''')

rep('''            "sent_when_still": s.get("settled", 0),                              # S1250''',
    '''            "sent_when_still": s.get("settled", 0),                              # S1250
            "delta": delta_facts(st, cfg),                                       # S1313''')

rep('''    if cfg.get("snapshot_skip_unchanged") and not s.get("pending"):
        if "last_stamp" not in s:                       # after a restart: the last copy the server kept''',
    '''    if delta_minute_taken(st):                          # S1313: a small update already has this minute's name
        return
    if cfg.get("snapshot_skip_unchanged") and not s.get("pending"):
        if "last_stamp" not in s:                       # after a restart: the last copy the server kept''')

rep('''    log("snapshot: Labmate still for %d s after a change -- sending now" % int(t - s.get("look_since", t)))''',
    '''    if delta_minute_taken(st):                          # S1313: a small update already has this minute's name
        return False
    log("snapshot: Labmate still for %d s after a change -- sending now" % int(t - s.get("look_since", t)))''')

DELTA = r'''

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
# where does the clinic Drive live today?  (searched fresh, never cached --'''

rep('''

# --------------------------------------------------------------------------
# where does the clinic Drive live today?  (searched fresh, never cached --''', DELTA)

rep('''    last_look = 0.0
    last_tick = time.time()''', '''    last_look = 0.0
    last_delta = 0.0                                    # S1313
    last_tick = time.time()''')

rep('''            last_look = last_tick = time.time()     # time spent looking or sending is not a clock jump
''', '''            last_look = last_tick = time.time()     # time spent looking or sending is not a clock jump

        if not off and time.time() - last_delta >= cfg["delta_look_seconds"]:      # S1313
            last_delta = time.time()
            try:
                delta_look(st, cfg)
            except Exception as ex:                                    # noqa: BLE001
                log("delta look FAILED: %s: %s" % (ex.__class__.__name__, ex))
                st["delta"]["proc"] = None
            last_delta = last_tick = time.time()
''')

rep('''        (" | %s" % sn["last_error"]) if sn.get("last_error") else ""))
    for rp in beat["repairs"]:''', '''        (" | %s" % sn["last_error"]) if sn.get("last_error") else ""))
    dl = sn.get("delta") or {}                                                  # S1313
    lines.append("UPDATES : %s | last sent %s (%s, %s bills, %s s) | sent since start %s%s" % (
        "on" if dl.get("enabled") else "OFF", dl.get("last_sent") or "not yet", dl.get("last_name") or "-",
        dl.get("last_bills") if dl.get("last_bills") is not None else "-",
        dl.get("last_seconds") if dl.get("last_seconds") is not None else "-", dl.get("sent_since_start", 0),
        (" | %s" % dl["last_error"]) if dl.get("last_error") else ""))
    for rp in beat["repairs"]:''')

open(dst, "w", encoding="utf-8", newline="").write(s)
print("built %s md5 %s" % (dst, hashlib.md5(s.encode("utf-8")).hexdigest()))

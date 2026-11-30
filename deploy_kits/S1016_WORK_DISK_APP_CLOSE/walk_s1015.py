#!/usr/bin/env python3
# walk_s1015.py -- kit S1015_WORK_DISK_CLEARS. Made-up folders only; a stand-in Windows; never the real Claude folder.
#   python walk_s1015.py <path to vm_disk_check.py> [<path to day_open.py>] [<path to NIGHTLY.bat>]
import importlib.util, os, shutil, struct, sys, tempfile, uuid
GIB = 1024 ** 3
P, F = [], []
def ok(name, cond, why=""):
    (P if cond else F).append(name)
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else "  -- " + why))

def load(path):
    spec = importlib.util.spec_from_file_location("vdc_%d" % len(P + F), path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m

def make_vhdx(path, vsize, apparent, first_table_ok=True):
    """A VHDX laid out per MS-VHDX: file id, two region tables, a metadata region holding Virtual Disk Size."""
    with open(path, "wb") as f:
        f.write(b"vhdxfile" + b"\0" * (64 * 1024 - 8))
        meta_off, meta_len = 1024 * 1024, 1024 * 1024
        def table():
            t = bytearray(64 * 1024); t[0:4] = b"regi"; struct.pack_into("<I", t, 8, 2)
            bat = uuid.UUID("2DC27766-F623-4200-9D64-115E9BFD4A08")      # a BAT entry first, as real files have
            t[16:32] = bat.bytes_le; struct.pack_into("<QII", t, 32, 2 * 1024 * 1024, 1024 * 1024, 1)
            t[48:64] = uuid.UUID("8B7CA206-4790-4B9A-B8FE-575F050F886E").bytes_le
            struct.pack_into("<QII", t, 64, meta_off, meta_len, 1); return bytes(t)
        f.seek(192 * 1024); f.write(table() if first_table_ok else b"XXXX" + b"\0" * 100)
        f.seek(256 * 1024); f.write(table())
        m = bytearray(meta_len); m[0:8] = b"metadata"; struct.pack_into("<H", m, 10, 2)
        m[32:48] = uuid.UUID("CAA16737-FA36-4D43-B3B6-33F0AA44E76B").bytes_le   # file parameters first
        struct.pack_into("<II", m, 48, 65536, 8)
        m[64:80] = uuid.UUID("2FA54224-CD1B-4876-B211-5DBED83BF4B8").bytes_le
        struct.pack_into("<II", m, 80, 65536 + 8, 8)
        struct.pack_into("<II", m, 65536, 32 * 1024 * 1024, 0)
        struct.pack_into("<Q", m, 65536 + 8, vsize)
        f.seek(meta_off); f.write(bytes(m))
        f.truncate(apparent)                                                 # sparse: the size on disk the check reads

class Win(object):
    def __init__(s, procs, svcs, admin=False, can_stop=True, app_after_stop=False):
        s.procs, s.svcs, s.admin, s.can_stop, s.app_after_stop = procs, svcs, admin, can_stop, app_after_stop
        s.stopped, s.started, s.held = [], [], set()
    def processes(s):
        if s.procs is None: return None
        if s.app_after_stop and s.stopped: return s.procs + [("claude.exe", 999, 1)]
        return list(s.procs)
    def services(s): return s.svcs
    def is_admin(s): return s.admin
    def stop_service(s, n):
        if not s.can_stop: return False, "Cannot open service (access denied)"
        s.stopped.append(n); s.held.clear(); return True, ""
    def start_service(s, n): s.started.append(n); return True, ""
    def sleep(s, x): pass
    # S1016: the app's processes (pid, session, path), closing and opening
    path = "C:/Users/u/AppData/Local/AnthropicClaude/app-1/claude.exe"
    me = 1; aumid = []; lnk = []; can_close = True; can_launch = True; closed = 0; launched = None; awake = []
    def my_session(s): return s.me
    def app_procs(s):
        if s.procs is None: return None
        return [(p[1], p[2], s.path if "claude" in p[0] else "C:/Windows/" + p[0]) for p in s.procs]
    def start_apps(s): return list(s.aumid)
    def shortcuts(s): return list(s.lnk)
    def close_app(s, pids):
        if not s.can_close: return False
        s.closed += 1; s.procs = [p for p in s.procs if p[1] not in pids]; s.app_after_stop = False
        if getattr(s, "unlock_on_close", False): s.held.clear()
        return True
    newpath = None
    def launch(s, t):
        s.launched = t
        if not s.can_launch: return False, "cannot start"
        if s.newpath: s.path = s.newpath
        s.procs = s.procs + [("claude.exe", 555, s.me)]; return True, ""
    def keep_awake(s, on): s.awake.append(on)

def setup(root, pct=None, vsize=10 * GIB, **kw):
    base = os.path.join(root, "Claude-Data"); b = os.path.join(base, "claude_test01", "vm_bundles", "claudevm.bundle")
    os.makedirs(b); tools = os.path.join(root, "_kbtools"); os.makedirs(tools)
    disk = os.path.join(b, "sessiondata.vhdx")
    if pct is not None: make_vhdx(disk, vsize, int(vsize * pct / 100.0), **kw)
    open(os.path.join(b, "rootfs.vhdx"), "wb").write(b"vhdxfile")           # a sibling that must never be touched
    return base, tools, disk, b

SVC = [{"Name": "ClaudeVMService", "DisplayName": "Claude VM", "State": "Running", "StartMode": "Auto"}]
APP = [("claude.exe", 100, 1), ("claude.exe", 101, 1), ("explorer.exe", 5, 1)]
NOAPP = [("explorer.exe", 5, 1), ("claude-svc.exe", 77, 0)]                # a service-side process is NOT the app

def main():
    mod_path = sys.argv[1]; m = load(mod_path)
    real_rename = os.rename
    def runit(root, win, extra=()):
        base, tools = os.path.join(root, "Claude-Data"), os.path.join(root, "_kbtools")
        import contextlib, io as _io
        with contextlib.redirect_stdout(_io.StringIO()):
            hour = [] if any(str(x) == "--at-hour" for x in extra) else ["--at-hour", "12"]
            rc = m.main(["--base", base, "--tools", tools, "--exit-code"] + hour + list(extra), win=win)
        page = open(os.path.join(tools, "VM_DISK_LATEST.txt"), encoding="utf-8").read()
        return rc, page
    T = tempfile.mkdtemp(prefix="walk_s1015_")
    try:
        # A -- the header reader
        d = os.path.join(T, "a"); os.makedirs(d)
        p = os.path.join(d, "x.vhdx"); make_vhdx(p, 10 * GIB, 3 * GIB)
        ok("A1 ceiling read from the header = 10 GiB", m.vhdx_virtual_size(p) == 10 * GIB, str(m.vhdx_virtual_size(p)))
        p2 = os.path.join(d, "y.vhdx"); make_vhdx(p2, 10 * GIB, GIB, first_table_ok=False)
        ok("A2 second region table used when the first is bad", m.vhdx_virtual_size(p2) == 10 * GIB)
        p3 = os.path.join(d, "z.vhdx"); open(p3, "wb").write(b"not a vhdx" * 100)
        ok("A3 not a VHDX -> no ceiling", m.vhdx_virtual_size(p3) is None)
        p4 = os.path.join(d, "w.vhdx"); make_vhdx(p4, 100 * 1024 * GIB, GIB)
        ok("A4 an unbelievable ceiling -> no ceiling", m.vhdx_virtual_size(p4) is None)
        # B -- decisions
        r = os.path.join(T, "b1"); _, _, disk, b = setup(r, 50); rc, pg = runit(r, Win(NOAPP, SVC))
        ok("B1 50 % -> OK, kept", rc == 0 and "STATE      : OK" in pg and os.path.exists(disk), pg[:300])
        r = os.path.join(T, "b2"); _, _, disk, b = setup(r, 85); rc, pg = runit(r, Win(APP, SVC))
        ok("B2 85 %, app OPEN -> WAITING, kept", rc == 2 and "waits for a run with the Claude app closed" in pg and os.path.exists(disk))
        class Race(Win):
            def processes(s):
                s.n = getattr(s, "n", 0) + 1
                return list(NOAPP) if s.n == 1 else list(APP)
        r = os.path.join(T, "b2r"); _, _, disk, b = setup(r, 85); w = Race(NOAPP, SVC); rc, pg = runit(r, w)
        ok("B2r the app comes up between the first look and acting (log-on race) -> WAITING, kept", "just before acting" in pg and os.path.exists(disk) and w.stopped == [], pg[:400])
        r = os.path.join(T, "b3"); _, _, disk, b = setup(r, 85); w = Win(NOAPP, SVC); rc, pg = runit(r, w)
        ok("B3 85 %, app closed (a session-0 claude process is not the app) -> REMOVED", rc == 0 and "REMOVED" in pg and not os.path.exists(disk), pg)
        ok("B3b no service touched when the file was free", w.stopped == [] and w.started == [])
        ok("B3c the sibling rootfs.vhdx untouched", os.path.exists(os.path.join(b, "rootfs.vhdx")))
        ok("B3d nothing left aside", not os.path.exists(disk + m.ASIDE))
        r = os.path.join(T, "b4"); _, _, disk, b = setup(r, 85); rc, pg = runit(r, Win(NOAPP, SVC), ["--dry-run"])
        ok("B4 dry run -> says WOULD remove, kept", "WOULD remove" in pg and os.path.exists(disk))
        r = os.path.join(T, "b5"); _, _, disk, b = setup(r, 85); rc, pg = runit(r, Win(None, SVC))
        ok("B5 process list unreadable -> UNKNOWN, kept", "UNKNOWN" in pg and os.path.exists(disk))
        r = os.path.join(T, "b6"); _, _, disk, b = setup(r, None); open(disk, "wb").write(b"\0" * 9000); rc, pg = runit(r, Win(NOAPP, SVC))
        ok("B6 ceiling unreadable -> UNKNOWN, kept", "UNKNOWN" in pg and os.path.exists(disk))
        r = os.path.join(T, "b7"); setup(r, None); rc, pg = runit(r, Win(NOAPP, SVC))
        ok("B7 no disk -> NONE", rc == 0 and "STATE      : NONE" in pg)
        r = os.path.join(T, "b8"); _, _, disk, b = setup(r, 79.5); rc, pg = runit(r, Win(NOAPP, SVC))
        ok("B8 79.5 % -> under the line, kept", os.path.exists(disk) and "STATE      : OK" in pg)
        r = os.path.join(T, "b9"); _, _, disk, b = setup(r, 80); rc, pg = runit(r, Win(NOAPP, SVC))
        ok("B9 exactly 80 % -> removed", not os.path.exists(disk))
        # C -- a held file
        def held_run(r, w):
            def fake(src, dst):
                if w.held and src.endswith("sessiondata.vhdx"):
                    e = PermissionError(13, "being used by another process"); e.winerror = 32; raise e
                return real_rename(src, dst)
            os.rename = fake
            try: return runit(r, w)
            finally: os.rename = real_rename
        r = os.path.join(T, "c1"); _, _, disk, b = setup(r, 90); w = Win(NOAPP, SVC); w.held.add(1); rc, pg = held_run(r, w)
        ok("C1 held -> services stopped, removed, started back", "REMOVED" in pg and not os.path.exists(disk) and w.stopped == ["ClaudeVMService"] and w.started == ["ClaudeVMService"], pg)
        r = os.path.join(T, "c2"); _, _, disk, b = setup(r, 90); w = Win(NOAPP, SVC, can_stop=False); w.held.add(1); rc, pg = held_run(r, w)
        ok("C2 held, stop refused -> FAILED (rc 2, a WARN as day_open judges it), kept, the running service asked to start (a no-op)", rc == 2 and "FAILED" in pg and "not an administrator" in pg and os.path.exists(disk) and w.started == ["ClaudeVMService"], pg)
        r = os.path.join(T, "c3"); _, _, disk, b = setup(r, 90); w = Win(NOAPP, SVC, app_after_stop=True); w.held.add(1)
        w.stop_service = lambda n, w=w: (w.stopped.append(n), True, "")[1:]        # stop does NOT free the file
        rc, pg = held_run(r, w)
        ok("C3 the app came up after the stop -> nothing removed, services started back", os.path.exists(disk) and w.started == ["ClaudeVMService"] and "came up" in pg, pg)
        stopped_svc = [{"Name": "ClaudeVMService", "DisplayName": "Claude VM", "State": "Stopped", "StartMode": "Manual"}]
        r = os.path.join(T, "c4"); _, _, disk, b = setup(r, 90); w = Win(NOAPP, stopped_svc); w.held.add(1); rc, pg = held_run(r, w)
        ok("C4 held, no running service -> FAILED, a stopped service never started", "FAILED" in pg and "no running Claude service" in pg and w.started == [] and os.path.exists(disk))
        # C5-C9 -- a file the VM holds against READING (the header cannot be opened)
        import builtins
        real_open = builtins.open
        def lock_run(r, w, extra=()):
            def fake_open(path, *aa, **kk):
                if w.held and str(path).endswith("sessiondata.vhdx"): raise PermissionError(13, "sharing violation")
                return real_open(path, *aa, **kk)
            def fake(src, dst):
                if w.held and src.endswith("sessiondata.vhdx"):
                    e = PermissionError(13, "in use"); e.winerror = 32; raise e
                return real_rename(src, dst)
            m.open = fake_open; os.rename = fake
            try: return runit(r, w, extra)
            finally: os.rename = real_rename; del m.open
        r = os.path.join(T, "c5"); _, tools, disk, b = setup(r, 90); w = Win(NOAPP, SVC); w.held.add(1); rc, pg = lock_run(r, w)
        ok("C5 unreadable while held, app closed -> services stopped, read, REMOVED, started back", "REMOVED" in pg and not os.path.exists(disk) and w.stopped == ["ClaudeVMService"] and w.started == ["ClaudeVMService"], pg)
        ok("C5b no restart list left behind", not os.path.exists(os.path.join(tools, "VM_DISK_RESTART.json")))
        ok("C5c the ceiling remembered for later held runs", "10737418240" in real_open(os.path.join(tools, "VM_DISK_STATE.json")).read())
        r = os.path.join(T, "c6"); _, tools, disk, b = setup(r, 90); w = Win(APP, SVC); w.held.add(1); rc, pg = lock_run(r, w)
        ok("C6 held, app open, nothing remembered -> HELD (no warning), kept, no service touched", rc == 0 and "STATE      : HELD" in pg and os.path.exists(disk) and w.stopped == [], pg)
        import json as _j
        r = os.path.join(T, "c7"); _, tools, disk, b = setup(r, 85); real_open(os.path.join(tools, "VM_DISK_STATE.json"), "w").write(_j.dumps({"ceilings": {disk: 10 * GIB}}))
        w = Win(APP, SVC); w.held.add(1); rc, pg = lock_run(r, w)
        ok("C7 held, app open, ceiling remembered, 85 % -> WAITING", "WAITING" in pg and "earlier run" in pg and os.path.exists(disk))
        r = os.path.join(T, "c7b"); _, tools, disk, b = setup(r, 40); real_open(os.path.join(tools, "VM_DISK_STATE.json"), "w").write(_j.dumps({"ceilings": {disk: 10 * GIB}}))
        w = Win(APP, SVC); w.held.add(1); rc, pg = lock_run(r, w)
        ok("C7b held, app open, remembered, 40 % -> OK", "STATE      : OK" in pg)
        r = os.path.join(T, "c8"); _, tools, disk, b = setup(r, 40); real_open(os.path.join(tools, "VM_DISK_RESTART.json"), "w").write(_j.dumps({"services": ["ClaudeVMService"]}))
        w = Win(NOAPP, SVC); rc, pg = runit(r, w)
        ok("C8 a cut run's stopped services started at the next run, list removed", w.started == ["ClaudeVMService"] and not os.path.exists(os.path.join(tools, "VM_DISK_RESTART.json")))
        class Partial(Win):
            def stop_service(s, n): s.stopped.append(n); s.held.clear(); return True, ""
        r = os.path.join(T, "c9"); _, tools, disk, b = setup(r, 50); w = Partial(NOAPP, SVC); w.held.add(1); rc, pg = lock_run(r, w)
        ok("C9 held, read after the stop shows 50 % -> OK, kept, started back", "STATE      : OK" in pg and os.path.exists(disk) and w.started == ["ClaudeVMService"], pg)
        r = os.path.join(T, "c10"); _, tools, disk, b = setup(r, 90); w = Win(NOAPP, SVC)
        def gone(src, dst): raise FileNotFoundError(2, "gone")
        os.rename = gone
        try: rc, pg = runit(r, w)
        finally: os.rename = real_rename
        ok("C10 another run took it first (not found) -> REMOVED, no service touched", "REMOVED" in pg and w.stopped == [])
        r = os.path.join(T, "c11"); _, tools, disk, b = setup(r, 90); w = Win(NOAPP, SVC)
        def denied(src, dst):
            e = PermissionError(13, "access denied"); e.winerror = 5; raise e
        os.rename = denied
        try: rc, pg = runit(r, w)
        finally: os.rename = real_rename
        ok("C11 access denied (not a lock) -> FAILED, no service stopped, kept", "FAILED" in pg and w.stopped == [] and os.path.exists(disk))
        # D -- logs, left-overs, never fail
        r = os.path.join(T, "d1"); _, tools, disk, b = setup(r, 40)
        for i in range(405): m.main(["--base", os.path.join(r, "Claude-Data"), "--tools", tools], win=Win(NOAPP, SVC))
        hist = open(os.path.join(tools, "reports", "VM_DISK_LOG.txt"), encoding="utf-8").read().splitlines()
        ok("D1 history one line per run, capped at 400", len(hist) == 400 and "| OK      |" in hist[-1], str(len(hist)))
        r = os.path.join(T, "d2"); _, _, disk, b = setup(r, 40); open(disk + m.ASIDE, "wb").write(b"x"); rc, pg = runit(r, Win(NOAPP, SVC))
        ok("D2 a left-over aside copy removed with the app closed", not os.path.exists(disk + m.ASIDE) and os.path.exists(disk))
        r = os.path.join(T, "d3"); _, _, disk, b = setup(r, 40); open(disk + m.ASIDE, "wb").write(b"x"); rc, pg = runit(r, Win(APP, SVC))
        ok("D3 left-over kept while the app is open", os.path.exists(disk + m.ASIDE))
        class Boom(Win):
            def processes(s): raise RuntimeError("boom")
        r = os.path.join(T, "d4"); _, tools, disk, b = setup(r, 90)
        rc = m.main(["--base", os.path.join(r, "Claude-Data"), "--tools", tools], win=Boom(NOAPP, SVC))
        pg = open(os.path.join(tools, "VM_DISK_LATEST.txt"), encoding="utf-8").read()
        ok("D4 an error inside -> UNKNOWN, exit 0, kept", rc == 0 and "UNKNOWN" in pg and os.path.exists(disk))
        ok("D5 parse_tasklist reads real tasklist CSV", m.parse_tasklist('"claude.exe","4120","Console","1","210,332 K"\n"svchost.exe","900","Services","0","5,000 K"\n') == [("claude.exe", 4120, 1), ("svchost.exe", 900, 0)])
        ok("D6 parse_services: one object, a list, empty, garbage", m.parse_services('{"Name":"A","DisplayName":"Claude","State":"Running","StartMode":"Auto"}')[0]["Name"] == "A" and len(m.parse_services('[{"Name":"A"},{"Name":"B"}]')) == 2 and m.parse_services("") == [] and m.parse_services("oops") is None)
        ok("D7 a short or failed process list is not believed", m.trusted(0, [("a", 1, 0)] * 3) is None and m.trusted(1, [("a", 1, 0)] * 12) is None and len(m.trusted(0, [("a", 1, 0)] * 12)) == 12)
        r = os.path.join(T, "d8"); _, tools, disk, b = setup(r, None); os.makedirs(os.path.join(tools, "reports"))
        import time as _t
        now = _t.time() + 19800
        real_open(os.path.join(tools, "reports", "VM_DISK_LOG.txt"), "w").write("".join("%s IST | NONE    | no scratch disk found\n" % _t.strftime("%Y-%m-%d %H:%M:%S", _t.gmtime(now - h * 3600)) for h in (80, 60, 40, 20)))
        rc, pg = runit(r, Win(NOAPP, SVC))
        ok("D8 no disk found for 3 days running -> UNKNOWN (WARN)", "UNKNOWN" in pg and "3 days" in pg, pg[:300])
        r = os.path.join(T, "d9"); setup(r, None); rc, pg = runit(r, Win(NOAPP, SVC))
        ok("D9 no disk on the first day -> NONE", "STATE      : NONE" in pg)
        r2 = os.path.join(T, "d8"); rc, pg = runit(r2, Win(NOAPP, SVC))
        ok("D8b the run after the 3-day warning keeps warning", "UNKNOWN" in pg and "3 days" in pg, pg[:300])
        class StartFails(Win):
            def start_service(s, n): s.started.append(n); return False, "StopPending"
        r = os.path.join(T, "c12"); _, tools, disk, b = setup(r, 90); w = StartFails(NOAPP, SVC); w.held.add(1); rc, pg = held_run(r, w)
        rf = os.path.join(tools, "VM_DISK_RESTART.json")
        ok("C12 a start that fails keeps the service on the list for the next run", os.path.exists(rf) and "ClaudeVMService" in real_open(rf).read() and "kept for the next run" in pg, pg)
        w2 = Win(NOAPP, SVC); rc, pg = runit(r, w2)
        ok("C12b the next run starts it and clears the list", w2.started == ["ClaudeVMService"] and not os.path.exists(rf))
        r = os.path.join(T, "c15"); _, tools, disk, b = setup(r, 90); rf = os.path.join(tools, "VM_DISK_RESTART.json")
        real_open(rf, "w").write(_j.dumps({"services": ["OldClaudeSvc"]}))
        class OldFails(Win):
            def start_service(s, n):
                s.started.append(n); return (False, "still failing") if n == "OldClaudeSvc" else (True, "")
        w = OldFails(NOAPP, SVC); w.held.add(1); rc, pg = held_run(r, w)
        ok("C15 a service still failing from an earlier run stays on the list through another held run", "OldClaudeSvc" in real_open(rf).read() and "ClaudeVMService" not in real_open(rf).read() and "REMOVED" in pg, pg)
        r = os.path.join(T, "c13"); _, tools, disk, b = setup(r, 90); real_open(os.path.join(tools, "VM_DISK_STATE.json"), "w").write(_j.dumps({"ceilings": {disk: 10 * GIB}}))
        w = Win(NOAPP, SVC); w.held.add(1)
        state = {"n": 0}
        def fake_open2(path, *aa, **kk):
            if str(path).endswith("sessiondata.vhdx"):
                state["n"] += 1
                if state["n"] <= 2 or w.held: raise PermissionError(13, "sharing violation")
            return real_open(path, *aa, **kk)
        def fake_ren(src, dst):
            if w.held and src.endswith("sessiondata.vhdx"):
                e = PermissionError(13, "in use"); e.winerror = 32; raise e
            return real_rename(src, dst)
        m.open = fake_open2; os.rename = fake_ren
        try: rc, pg = runit(r, w)
        finally: os.rename = real_rename; del m.open
        ok("C13 remembered ceiling, app closed, still unreadable -> services path (never a removal on memory alone)", w.stopped == ["ClaudeVMService"] and "REMOVED" in pg and w.started == ["ClaudeVMService"], pg)
        r = os.path.join(T, "c14"); _, tools, disk, b = setup(r, None); make_vhdx(disk, 20 * GIB, 9 * GIB)
        real_open(os.path.join(tools, "VM_DISK_STATE.json"), "w").write(_j.dumps({"ceilings": {disk: 10 * GIB}}))
        w = Win(NOAPP, SVC); st14 = {"n": 0}
        def fake_open3(path, *aa, **kk):
            if str(path).endswith("sessiondata.vhdx"):
                st14["n"] += 1
                if st14["n"] == 1: raise PermissionError(13, "sharing violation")   # held at the first look, free after
            return real_open(path, *aa, **kk)
        m.open = fake_open3
        try: rc, pg = runit(r, w)
        finally: del m.open
        ok("C14 the VM let go after the first look: a fresh read (45 %) wins over the remembered ceiling (90 %) -> kept", os.path.exists(disk) and "fresh read" in pg and "(45 %)" in pg, pg)
        # N -- S1016: at night the app is closed, the disk cleared, the app opened again
        AUM = ["shell:AppsFolder\\Claude_pzs8sxrjxfjjc!Claude"]
        def night(r, w, extra=()): return lock_run(r, w, ["--at-hour", "3"] + list(extra))
        def W(**kw):
            w = Win(list(APP), SVC, **{k: v for k, v in kw.items() if k in ("can_stop",)}); w.aumid = list(AUM)
            for k, v in kw.items():
                if k != "can_stop": setattr(w, k, v)
            return w
        rf = lambda tools: os.path.join(tools, "VM_DISK_REOPEN.json")
        r = os.path.join(T, "n1"); _, tools, disk, b = setup(r, 85); w = W(); rc, pg = night(r, w)
        ok("N1 night 03 h, 85 %, app open -> app closed, REMOVED, opened again by the Start-menu entry, services untouched, kept awake then let go", "REMOVED" in pg and not os.path.exists(disk) and w.closed == 1 and w.launched == AUM[0] and w.stopped == [] and not os.path.exists(rf(tools)) and w.awake == [True, False], pg)
        r = os.path.join(T, "n2"); _, tools, disk, b = setup(r, 85); w = W(); rc, pg = lock_run(r, w, ["--at-hour", "10"])
        ok("N2 day 10 h -> WAITING, app untouched", "WAITING" in pg and os.path.exists(disk) and w.closed == 0)
        r = os.path.join(T, "n2b"); _, tools, disk, b = setup(r, 85); w = W(); rc, pg = lock_run(r, w, ["--at-hour", "6"])
        ok("N2b 06 h is no longer night -> app untouched", w.closed == 0)
        r = os.path.join(T, "n3"); _, tools, disk, b = setup(r, 60); w = W(); rc, pg = night(r, w)
        ok("N3 night, 60 % -> OK, app untouched", "STATE      : OK" in pg and w.closed == 0)
        r = os.path.join(T, "n4"); _, tools, disk, b = setup(r, 85); w = W(unlock_on_close=True); w.held.add(1); rc, pg = night(r, w)
        ok("N4 night, held, nothing remembered, 8.5 GB of the known 10 -> app closed, header read for real, REMOVED, reopened", "REMOVED" in pg and not os.path.exists(disk) and w.closed == 1 and w.launched == AUM[0], pg)
        r = os.path.join(T, "n5"); _, tools, disk, b = setup(r, 50); w = W(unlock_on_close=True); w.held.add(1); rc, pg = night(r, w)
        ok("N5 night, held, 5 GB -> HELD, app untouched", "STATE      : HELD" in pg and w.closed == 0)
        r = os.path.join(T, "n6"); _, tools, disk, b = setup(r, 85); w = W(aumid=[], path="C:\\Program Files\\WindowsApps\\Claude_1\\app\\claude.exe"); rc, pg = night(r, w)
        ok("N6 a Store install with no Start-menu entry found -> never its raw exe: WAITING, app untouched", "no known way" in pg and w.closed == 0 and os.path.exists(disk), pg)
        r = os.path.join(T, "n7"); _, tools, disk, b = setup(r, 85); w = W(can_close=False); rc, pg = night(r, w)
        ok("N7 the app would not close -> WAITING, nothing removed, no reopen list left", "would not close" in pg and os.path.exists(disk) and not os.path.exists(rf(tools)))
        r = os.path.join(T, "n8"); _, tools, disk, b = setup(r, 85); w = W(can_stop=False); w.held.add(1)
        real_open(os.path.join(tools, "VM_DISK_STATE.json"), "w").write(_j.dumps({"ceilings": {disk: 10 * GIB}})); rc, pg = night(r, w)
        ok("N8 still held after the app closed, stop refused -> FAILED, kept, app opened again, 7-day pause", "FAILED" in pg and os.path.exists(disk) and w.launched == AUM[0] and not os.path.exists(rf(tools)) and "7 days" in pg, pg)
        w2 = W(can_stop=False); w2.held.add(1); rc, pg = night(r, w2)
        ok("N8b the next night inside the pause -> WAITING, app untouched", "not closing it again" in pg and w2.closed == 0, pg[:400])
        r = os.path.join(T, "n9"); _, tools, disk, b = setup(r, 85); w = W(can_launch=False); rc, pg = night(r, w)
        ok("N9 the app would not open again -> STATE FAILED (a WARN), said loudly, the reopen list kept", "STATE      : FAILED" in pg and "COULD NOT BE OPENED AGAIN" in pg and os.path.exists(rf(tools)) and not os.path.exists(disk), pg)
        rc, pg = lock_run(r, w, ["--at-hour", "7"])
        ok("N9b the next run still cannot open it -> FAILED 'STILL CLOSED'", "STATE      : FAILED" in pg and "STILL CLOSED" in pg and os.path.exists(rf(tools)), pg)
        r9 = os.path.join(T, "n9d"); _, tools9, disk9, b9 = setup(r9, 40); real_open(rf(tools9), "w").write(_j.dumps({"ways": AUM, "folder": None, "session": 1}))
        w9 = W(can_launch=False); w9.procs = [p for p in w9.procs if "claude" not in p[0]]; rc9, pg9 = lock_run(r9, w9, ["--at-hour", "9"])
        ok("N9d with a disk present (40 %), the app still closed -> FAILED 'STILL CLOSED', not OK", "STATE      : FAILED" in pg9 and "STILL CLOSED" in pg9, pg9)
        w.can_launch = True; rc, pg = lock_run(r, w, ["--at-hour", "8"])
        ok("N9c a later run opens it and clears the list", w.launched == AUM[0] and "open again" in pg and not os.path.exists(rf(tools)) and "STILL CLOSED" not in pg, pg)
        r = os.path.join(T, "n10"); _, tools, disk, b = setup(r, 85); w = W(); rc, pg = night(r, w, ["--no-close-app"])
        ok("N10 --no-close-app -> WAITING, app untouched", "WAITING" in pg and w.closed == 0)
        r = os.path.join(T, "n11"); _, tools, disk, b = setup(r, None); make_vhdx(disk, 20 * GIB, int(8.5 * GIB)); w = W(unlock_on_close=True); w.held.add(1); rc, pg = night(r, w)
        ok("N11 the real ceiling (20 GiB) read after closing says 42 % -> nothing removed, app opened again", os.path.exists(disk) and "nothing removed" in pg and w.launched == AUM[0], pg)
        r = os.path.join(T, "n12"); _, tools, disk, b = setup(r, 85); w = W(); rc, pg = night(r, w, ["--dry-run"])
        ok("N12 dry run at night -> says it WOULD, touches nothing", "WOULD close the app" in pg and w.closed == 0 and os.path.exists(disk))
        r = os.path.join(T, "n13"); _, tools, disk, b = setup(r, 85); w = W(aumid=[], lnk=["C:/ProgramData/Claude.lnk"]); rc, pg = night(r, w)
        ok("N13 no Start-menu app entry, a shortcut -> closed, REMOVED, opened by the shortcut", "REMOVED" in pg and w.launched == "C:/ProgramData/Claude.lnk")
        r = os.path.join(T, "n14"); _, tools, disk, b = setup(r, 85); w = W(me=2); rc, pg = night(r, w)
        ok("N14 the app runs in another session than this run -> left alone", "own session" in pg and w.closed == 0)
        r = os.path.join(T, "n15"); _, tools, disk, b = setup(r, 85); w = W(); w.procs = w.procs + [("claude.exe", 777, 1)]
        w.app_procs = lambda w=w: [(p[1], p[2], ("C:/Users/u/.local/bin/claude.exe" if p[1] == 777 else w.path) if "claude" in p[0] else "C:/Windows/x") for p in w.procs]
        killed = []
        orig = w.close_app
        def ca(pids, w=w): killed.extend(pids); return orig(pids)
        w.close_app = ca; rc, pg = night(r, w)
        ok("N15 a Claude Code (CLI) claude.exe in another folder is never closed", 777 not in killed and 100 in killed, str(killed))
        r = os.path.join(T, "n16"); _, tools, disk, b = setup(r, 85); w = W(newpath="C:/Users/u/AppData/Local/AnthropicClaude/app-2.0.1/claude.exe"); w.path = "C:/Users/u/AppData/Local/AnthropicClaude/app-1.9.0/claude.exe"; rc, pg = night(r, w)
        ok("N16 an update: closed from app-1.9.0, back from app-2.0.1 -> REMOVED, reopen list cleared, not 'could not open'", "REMOVED" in pg and "COULD NOT" not in pg and not os.path.exists(rf(tools)), pg)
        r = os.path.join(T, "n17"); _, tools, disk, b = setup(r, 40); real_open(rf(tools), "w").write(_j.dumps({"ways": AUM, "folder": "c:\\users\\u\\appdata\\local\\anthropicclaude", "session": 1}))
        w = W(me=3); w.procs = [("explorer.exe", 5, 3), ("claude.exe", 900, 3)] + [("svc%d.exe" % i, 50 + i, 0) for i in range(10)]; rc, pg = lock_run(r, w, ["--at-hour", "9"])
        ok("N17 signed out and in (session 1 -> 3), the app open in 3 -> list cleared, no relaunch, not STILL CLOSED", w.launched is None and not os.path.exists(rf(tools)) and "STILL CLOSED" not in pg, pg)
        r = os.path.join(T, "n18"); _, tools, disk, b = setup(r, 85); w = W()
        w.procs = w.procs + [("claude.exe", 701, 1), ("claude.exe", 702, 1), ("claude.exe", 703, 1)]
        w.app_procs = lambda w=w: [(p[1], p[2], ("C:/Users/u/.local/bin/claude.exe" if p[1] in (701, 702, 703) else w.path) if "claude" in p[0] else "C:/Windows/x") for p in w.procs]
        got = []; orig18 = w.close_app
        def ca18(pids, w=w): got.extend(pids); return orig18(pids)
        w.close_app = ca18; rc, pg = night(r, w)
        ok("N18 three Claude Code processes outnumber the app's two -> only the app's are closed", sorted(got) == [100, 101], str(got))
        r = os.path.join(T, "n19"); _, tools, disk, b = setup(r, 85); w = W()
        def boom(pids): raise RuntimeError("taskkill exploded")
        w.close_app = boom; rc, pg = night(r, w)
        ok("N19 an error while closing -> FAILED with its name, the app made sure of, awake let go", "STATE      : FAILED" in pg and "RuntimeError" in pg and w.awake[-1] is False, pg)
        ok("N20 a beta version folder and an uppercase Store path read to their roots", m.app_root("C:/Users/u/AppData/Local/AnthropicClaude/app-1.2.0-beta/claude.exe") == "c:\\users\\u\\appdata\\local\\anthropicclaude" and m.app_root("C:\\PROGRAM FILES\\WINDOWSAPPS\\CLAUDE_1.2.0.0_X64__PZS8SXRJXFJJC\\APP\\CLAUDE.EXE") == "c:\\program files\\windowsapps\\claude__pzs8sxrjxfjjc\\app")
        r = os.path.join(T, "n21"); _, tools, disk, b = setup(r, 85); w = W(); w.procs = w.procs + [("Update.exe", 808, 1)]
        w.app_procs = lambda w=w: [(p[1], p[2], ("C:/Users/u/AppData/Local/AnthropicClaude/Update.exe" if p[1] == 808 else w.path) if ("claude" in p[0] or p[1] == 808) else "C:/Windows/x") for p in w.procs]
        got21 = []; o21 = w.close_app
        def ca21(pids, w=w): got21.extend(pids); return o21(pids)
        w.close_app = ca21; rc, pg = night(r, w)
        ok("N21 Claude's Update.exe in the same install root is never closed", 808 not in got21 and 100 in got21, str(got21))
        # E -- day_open reads the page; NIGHTLY calls it first and never counts it
        if len(sys.argv) > 2 and os.path.isfile(sys.argv[2]):
            src = open(sys.argv[2], encoding="utf-8").read()
            ok("E1 day_open section 7 reads VM_DISK_LATEST.txt", "VM_DISK_LATEST.txt" in src and "S1015" in src)
            do = load(sys.argv[2])
            for st, want in (("OK", 0), ("REMOVED", 0), ("NONE", 0), ("HELD", 0), ("WAITING", 2), ("UNKNOWN", 2), ("FAILED", 2)):
                ok("E2 day_open judges %s -> %d" % (st, want), do.s1015_judge(st, 1.0) == want)
            ok("E3 day_open: a page 3 days old -> WARN", do.s1015_judge("OK", 72.0) == 2)
            ok("E4 day_open: no page yet -> no verdict", do.s1015_judge(None, None) == 0)
        if len(sys.argv) > 3 and os.path.isfile(sys.argv[3]):
            bat = open(sys.argv[3], encoding="utf-8", errors="replace").read()
            i_call, i_guard = bat.find("vm_disk_check.py"), bat.find('if /I "%~1"=="morning"')
            ok("E5 NIGHTLY.bat calls the check before the morning guard", 0 < i_call < i_guard, "%d %d" % (i_call, i_guard))
            line = [l for l in bat.splitlines() if "vm_disk_check.py" in l and not l.strip().upper().startswith("REM")]
            ok("E6 the call never sets WORST", line and all("WORST" not in l for l in line) and "S1015" in bat)
    finally:
        os.rename = real_rename
        shutil.rmtree(T, ignore_errors=True)
    print("\nWALK S1015: %d pass, %d fail" % (len(P), len(F)))
    return 0 if not F else 1

if __name__ == "__main__":
    sys.exit(main())

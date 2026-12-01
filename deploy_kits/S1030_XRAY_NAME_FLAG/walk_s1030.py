#!/usr/bin/env python3
"""S1030 walk: python walk_s1030.py <reception_agent.py> [<records.py of the server, for the rule's parity>]
Part 1 -- the name rule and the pass on a made-up "My Drive" (no network, no Windows); Part 2 -- the agent's REAL main() loop (tick 0.2 s,
a made-up server) flags a badly named photo by itself and logs no name and no FAILED line. Last line: "RESULT <passed>/<all> GREEN|RED"."""
import http.server as hs, importlib.util, json, os, re, shutil, sys, tempfile, threading, time
AGENT = os.path.abspath(sys.argv[1]); REC = sys.argv[2] if len(sys.argv) > 2 else ""
res = []
def ok(n, c, why=""):
    res.append(bool(c)); print(("PASS " if c else "FAIL ") + n + (("  [%s]" % why) if why != "" else ""))
root = tempfile.mkdtemp(prefix="w1030_"); shutil.copy(AGENT, os.path.join(root, "reception_agent.py"))
try:
    spec = importlib.util.spec_from_file_location("ra1030", os.path.join(root, "reception_agent.py"))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    ok("A01 the agent says S1030.1", m.AGENT_VERSION == "S1030.1")
    J = m.xn_judge
    ok("A02 one number = fine; a second view whose sister carries the ID = fine",
       J(["RAM KUMAR 1234.jpg", "RAM KUMAR ..jpg"]) == {"RAM KUMAR 1234.jpg": "", "RAM KUMAR ..jpg": ""})
    ok("A03 no number and no sister = 'none'; two numbers = 'many'",
       J(["SITA DEVI.jpg", "12 MOHAN 3456.jpg"]) == {"SITA DEVI.jpg": "none", "12 MOHAN 3456.jpg": "many"})
    ok("A04 a sister with two numbers does not lend an ID", J(["GITA 12 34.jpg", "GITA.jpg"]) == {"GITA 12 34.jpg": "many", "GITA.jpg": "none"})
    ok("A04b two sisters with two different IDs: the no-number photo is flagged (the server sends it to Check karein)",
       J(["RAM 1234.jpg", "RAM 5678.jpg", "RAM ..jpg"])["RAM ..jpg"] == "none")
    d1, d2 = time.mktime((2026, 11, 30, 10, 0, 0, 0, 0, -1)), time.mktime((2026, 12, 1, 10, 0, 0, 0, 0, -1))
    ok("A04c a sister from another day does not lend its ID; one from the same day does",
       J(["RAM 1234.jpg", "RAM ..jpg"], {"RAM 1234.jpg": d1, "RAM ..jpg": d2})["RAM ..jpg"] == "none" and
       J(["RAM 1234.jpg", "RAM ..jpg"], {"RAM 1234.jpg": d2, "RAM ..jpg": d2 + 60})["RAM ..jpg"] == "")
    # the box queue: boxes asked for while one is open all come, one after another
    import threading
    gate = threading.Event(); BOXES = []
    def fake_box(t):
        BOXES.append(t); gate.wait(5)
    real_box = m.xn_box; m.xn_box = fake_box; qst = {"xn": {}}
    m.xn_show(qst, "A"); time.sleep(0.2); m.xn_show(qst, "B"); m.xn_show(qst, "C"); gate.set()
    t0 = time.time()
    while time.time() - t0 < 5 and (len(BOXES) < 3 or qst["xn"].get("open")):
        time.sleep(0.05)
    m.xn_show(qst, "D"); time.sleep(0.3)
    ok("A04d boxes asked for while one is open are not lost: A, B, C come in turn, then D opens anew",
       BOXES == ["A", "B", "C", "D"] and not qst["xn"]["open"], BOXES)
    tst = {"xn": {}}; real_thread = threading.Thread
    class NoThread:
        def __init__(self, *a, **k): pass
        def start(self): raise RuntimeError("no threads")
    threading.Thread = NoThread; m.xn_show(tst, "E"); threading.Thread = real_thread
    ok("A04e a thread that cannot start leaves no box 'open' for ever", tst["xn"]["open"] is False)
    m.xn_box = real_box
    if REC:
        rs = importlib.util.spec_from_file_location("recrule", REC); src = open(REC, encoding="utf-8").read()
        ns = {"re": re}
        for name in ("IMG", "_NUM"):
            mm = re.search(r"^%s = (re\.compile\(.*\))$" % name, src, re.M); exec("%s = %s" % (name, mm.group(1)), ns)
        for fn in ("xray_id", "xray_stem"):
            mm = re.search(r"^def %s\(name\):\n(?:    .*\n|\n)+?(?=\n\S|\ndef )" % fn, src, re.M); exec(mm.group(0), ns)
        names = ["A 1.jpg", "B 123456789.jpg", "C 12345678.JPG", "D-0042.png", "E 12 34.jpg", "F.jpg", "G 1234 ..jpg", "H 1234.dcm",
                 "1234 I.jpeg", "J1234.jpg", "K 1234x.jpg", "L.1234.tif", "M 99 .jpg", "N 0.jpg", "O 1234.txt", "P 2026-11-30.jpg"]
        ok("A05 the rule is the server's own: xray_id and xray_stem agree on 16 names",
           all(m.xn_id(n) == ns["xray_id"](n) and m.xn_stem(n) == ns["xray_stem"](n) for n in names))
    # the pass on a made-up My Drive
    drive = os.path.join(root, "G", "My Drive"); inbox = os.path.join(drive, "Clinic Records", "X-ray inbox"); os.makedirs(inbox)
    SHOWN = []; m.xn_show = lambda st, text: SHOWN.append(text)
    cfg = dict(m.DEFAULTS); st = {"my_drive": drive}
    def put(n):
        open(os.path.join(inbox, n), "w").write("x")
    put("RAM KUMAR 1234.jpg"); put("RAM KUMAR ..jpg"); put("SITA DEVI.jpg"); put("notes.txt")
    t = 1000.0
    a = m.xray_name_pass(st, cfg, t)
    b = m.xray_name_pass(st, cfg, t + 11)
    c = m.xray_name_pass(st, cfg, t + 33)
    ok("A06 nothing judged until the folder has stood still 20 s; then only the bad photo, once, on screen",
       a == [] and b == [] and c == [("SITA DEVI.jpg", "none")] and len(SHOWN) == 1 and "SITA DEVI.jpg" in SHOWN[0] and "notes.txt" not in SHOWN[0])
    d = m.xray_name_pass(st, cfg, t + 44)
    ok("A07 the same photo is not flagged again", d == [] and len(SHOWN) == 1)
    os.rename(os.path.join(inbox, "SITA DEVI.jpg"), os.path.join(inbox, "SITA DEVI 5678.jpg"))
    m.xray_name_pass(st, cfg, t + 55); e = m.xray_name_pass(st, cfg, t + 77)
    ok("A08 renamed with an ID: judged again, silence", e == [] and len(SHOWN) == 1)
    put("X 12 34.jpg"); m.xray_name_pass(st, cfg, t + 88); f = m.xray_name_pass(st, cfg, t + 110)
    ok("A09 a new photo with two numbers: flagged, the box says which", f == [("X 12 34.jpg", "many")] and "do number" in SHOWN[-1])
    put("Y.jpg"); g = m.xray_name_pass(st, cfg, t + 115)
    ok("A10 never more often than every 10 s", g == [])
    cfg2 = dict(cfg, xray_name_flag=False); put("Z.jpg")
    ok("A11a the switch written as text \"false\" is off too", m.xray_name_pass({"my_drive": drive}, dict(cfg, xray_name_flag="false"), t + 210) == [])
    ok("A11 the switch xray_name_flag=false: nothing", m.xray_name_pass({"my_drive": drive}, cfg2, t + 200) == [] and m.xray_name_pass({"my_drive": drive}, cfg2, t + 300) == [])
    os.rename(os.path.join(inbox, "X 12 34.jpg"), os.path.join(root, "X 12 34.jpg"))
    m.xray_name_pass(st, cfg, t + 400); m.xray_name_pass(st, cfg, t + 422)
    os.rename(os.path.join(root, "X 12 34.jpg"), os.path.join(inbox, "X 12 34.jpg"))
    m.xray_name_pass(st, cfg, t + 433); h = m.xray_name_pass(st, cfg, t + 455)
    ok("A11b a photo moved away and put back with the same bad name is flagged again", h == [("X 12 34.jpg", "many")])
    ok("A12 no My Drive yet / no inbox: nothing, no fault", m.xray_name_pass({"my_drive": None}, cfg, t) == [] and
       m.xray_name_pass({"my_drive": os.path.join(root, "none")}, cfg, t + 500) == [])
    txt = m.xn_text([("N%d.jpg" % i, "none") for i in range(9)])
    ok("A13 the box lists at most 6 names and says how many more", txt.count(".jpg") == 7 and "aur 3" in txt and "12345.jpg" in txt and "Check karein" in txt)
    open(os.path.join(root, "config.json"), "w").write('{"xray_name_every_seconds": "x", "xray_name_settle_seconds": "20.5"}')
    try:
        c3 = m.load_config()
        ok("A14 a bad number in config.json falls back to the default, never a fault every tick",
           c3["xray_name_every_seconds"] == 10 and c3["xray_name_settle_seconds"] == 20)
    except Exception as ex:                                   # noqa: BLE001
        ok("A14 a bad number in config.json falls back to the default, never a fault every tick", False, type(ex).__name__)
    # part 2: the real loop
    root2 = tempfile.mkdtemp(prefix="w1030m_"); shutil.copy(AGENT, os.path.join(root2, "reception_agent.py"))
    spec2 = importlib.util.spec_from_file_location("ra1030m", os.path.join(root2, "reception_agent.py"))
    m2 = importlib.util.module_from_spec(spec2); spec2.loader.exec_module(m2)
    home = os.path.join(root2, "home"); os.makedirs(os.path.join(home, "Downloads")); os.environ["USERPROFILE"] = home
    drive2 = os.path.join(root2, "G", "My Drive"); inbox2 = os.path.join(drive2, "Clinic Records", "X-ray inbox"); os.makedirs(inbox2)
    os.makedirs(os.path.join(drive2, "Clinic Records", "Docterz exports"))
    m2.find_my_drive = lambda: drive2; m2.windows_state = lambda force=False: None
    class H(hs.BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def do_POST(self):
            self.rfile.read(int(self.headers.get("Content-Length") or 0)); raw = b'{"ok": true, "status": "TAKEN"}'
            self.send_response(200); self.send_header("Content-Length", str(len(raw))); self.end_headers(); self.wfile.write(raw)
    srv = hs.HTTPServer(("127.0.0.1", 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
    json.dump({"server_url": "http://127.0.0.1:%d" % srv.server_address[1], "tick_seconds": 0.2, "server_jobs": False, "repair_drive": False,
               "repair_chrome_download": False, "keep_claude_running": False, "xray_name_every_seconds": 1, "xray_name_settle_seconds": 2},
              open(os.path.join(root2, "config.json"), "w"))
    open(os.path.join(inbox2, "WALKNAME SECRETWORD.jpg"), "w").write("x")
    threading.Thread(target=m2.main, daemon=True).start()
    deadline = time.time() + 30; lg = ""
    while time.time() < deadline:
        time.sleep(0.5)
        try:
            lg = open(os.path.join(root2, "agent.log"), encoding="utf-8").read()
        except OSError:
            lg = ""
        if "flagged on screen" in lg:
            break
    ok("B01 the real loop flags a badly named photo by itself", "1 new photo(s), 1 flagged on screen" in lg)
    ok("B02 the log holds no photo name, no FAILED line", "SECRETWORD" not in lg and "WALKNAME" not in lg and "FAILED" not in lg and "Traceback" not in lg)
except Exception as ex:                                       # noqa: BLE001
    import traceback; tb = traceback.extract_tb(sys.exc_info()[2])[-1]
    ok("Z99 the walk ran to its end", False, "%s at %s:%s" % (type(ex).__name__, os.path.basename(tb.filename), tb.lineno))
bad = res.count(False)
print("RESULT %d/%d %s" % (len(res) - bad, len(res), "GREEN" if not bad else "RED"))
sys.stdout.flush(); os._exit(1 if bad else 0)

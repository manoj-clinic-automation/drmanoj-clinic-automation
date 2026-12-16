#!/usr/bin/env python3
"""walk_s1400.py <old portal dir> <new portal dir> <dir with portal_console.py> -- the pages of the OLD files against the NEW, byte for byte, on a
made-up console.db + inbox.db + finance.db of live shape (numbers 5xxxxxxxxx that belong to nobody; a frozen clock). 'RESULT S1400 n/9'.
walk_s1400.py live <old> <new>   -- on the server: the owner's page from the REAL stores, opened READ ONLY, old file against new. Prints times and
'equal' only: no name, no number, nothing written."""
import hashlib, json, os, shutil, sqlite3, subprocess, sys, tempfile, time, datetime as dt
sys.dont_write_bytecode = True
K = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, K)
URLS = ["/portal/console", "/portal/console?span=yesterday", "/portal/console?day=2026-12-09", "/portal/console?day=2026-07-01", "/portal/console?span=7",
        "/portal/console?span=30", "/portal/console?q=knee", "/portal/console?q=Made%20Up%2012&span=7", "/portal/console?q=zzzz"]
STAFF = ["/portal/console/staff", "/portal/console/staff/api/lists"]

def dump(code, root, out, short=""):
    import fixture_s1400 as fx, walk_s948 as W
    W.CODE = code; sys.path.insert(0, code)
    app, cc = W.build_app(root, root + "/console.db", root + "/inbox.db", fx.NOW)[:2]
    was = cc._CFG; cc._CFG = lambda k, d="": root + "/finance.db" if k == "FINANCE_DB_PATH" else was(k, d)
    cc._H["spam_phones"] = lambda: [fx.ph(3), fx.ph(6100)]
    cl = app.test_client(); res, ms = {}, {}
    def get(tag, u, user, role):
        h = {"X-Test-User": user, "X-Test-Role": role}
        best = 9e9
        for _ in range(3 if tag == "A" and u in (URLS[0], URLS[4]) and not short else 1):
            t = time.time(); r = cl.get(u, headers=h); best = min(best, time.time() - t)
        b = r.get_data(); k = "%s %s %s" % (tag, user, u)
        res[k] = [r.status_code, r.headers.get("Content-Type"), r.headers.get("Cache-Control"), len(b), hashlib.md5(b).hexdigest()]; ms[k] = int(best * 1000)
    def every(tag):
        for u in (URLS[:1] if short else URLS): get(tag, u, "manoj", "doctor")
        for u in STAFF: get(tag, u, "shivani", "staff")
        get(tag, "/portal/console/staff?as=alisha", "manoj", "doctor")
    os.environ["CALLS_FRESH_OFF"] = root + "/off"; import calls_fresh as F
    F.CALLS_DB, F.OFF = root + "/calls.db", root + "/off"
    open(F.OFF, "w").close(); every("A")                       # the reading alone
    os.remove(F.OFF); every("B")                                # the newest calls laid over it (S1394)
    F.CALLS_DB = root + "/nothing.db"; was2 = cc._CFG
    cc._CFG = lambda k, d="": {"FINANCE_DB_PATH": root + "/no_fin.db", "PORTAL_INBOX_DB": root + "/no_inbox.db"}.get(k) or was2(k, d)
    get("C", "/portal/console", "manoj", "doctor")              # finance.db and the inbox not there
    json.dump({"res": res, "ms": ms}, open(out, "w"))

def build(root):
    import fixture_s1400 as fx
    fx.make(root, days=90, perday=50, npat=3500)
    c = sqlite3.connect(root + "/console.db"); t0 = fx.NOW - dt.timedelta(hours=2)
    def call(i, n, jk, fn="", phone=True, day=0, ans=1):
        e = (t0 - dt.timedelta(days=day, minutes=i)).strftime("%Y-%m-%dT%H:%M:%S+05:30")
        c.execute("INSERT INTO calls (client_ref_id,ref_id,session_id,category,status,direction,answered,total_duration,customer_talk_duration,customer_ring_duration,recording_filename,ended_at_ist,phone10,join_key) "
                  "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)", ("IN-odd%d" % i, "odd%d" % i, "so%d" % i, "incoming", "bridged" if ans else "missed", "In", ans, "90", "70", "9", fn, e, fx.ph(n) if phone else "", jk))
    # the rows `has_rec` turns on: a join key with no file name, and its recording: linked / empty link / NULL link / two rows / none; blank and NULL keys
    for i, (n, links) in enumerate([(20, ["https://x.example/a"]), (21, [""]), (22, [None]), (23, ["", "https://x.example/b"]), (24, [])]):
        for d in (0, 5, 40):
            jk = "%s_%d" % (fx.ph(n), 1760000000 + i * 10 + d); call(i + d * 10, n, jk, day=d)
            for l in links: c.execute("INSERT INTO recordings VALUES ('', ?, ?, '')", (jk, l))
            c.execute("INSERT INTO fu_all VALUES (?,?,?,?,?,?,?)", ("o%d_%d" % (i, d), "s", "Made Up Odd", fx.ph(n), "Hip", (fx.NOW - dt.timedelta(days=d + 1)).strftime("%Y-%m-%d"), "Pending"))
    c.execute("INSERT INTO recordings VALUES ('', '', 'https://x.example/blank', '')"); c.execute("INSERT INTO recordings VALUES ('', NULL, 'https://x.example/null', '')")
    call(900, 25, ""); call(901, 26, None); call(902, 27, None, phone=False); c.commit(); c.close()
    c = sqlite3.connect(root + "/inbox.db")                      # odd senders: a number abroad, a BSUID, too short, none, 0- and 00-prefixed
    for i, p in enumerate(["44" + "7700" + "900123", "IN.AbC" + "12345" * 3, "12345", "", None, "0" + fx.ph(30), "0091" + fx.ph(31), "9715" + "0" * 7 + "1"]):
        for d in (0, 6, 30):
            c.execute("INSERT INTO msgs (mid,phone,dir,ts,mtype,body,status,sent_by,src) VALUES (?,?,?,?,?,?,?,?,?)", ("odd%d_%d" % (i, d), p, "in", (t0 - dt.timedelta(days=d)).strftime("%Y-%m-%d %H:%M:%S"), "text", "odd sender", "", "", "x"))
    c.commit(); c.close()
    c = sqlite3.connect(root + "/wa_awaiting.db"); c.execute("CREATE TABLE mark (id INTEGER PRIMARY KEY, phone TEXT, act TEXT, upto TEXT, by_whom TEXT, at TEXT)")
    for n, a in ((30, "not_patient"), (40, "not_patient"), (41, "done")): c.execute("INSERT INTO mark (phone,act,upto,by_whom,at) VALUES (?,?,?,?,?)", (fx.ph(n), a, "2026-12-15 20:00:00", "manoj", "2026-12-15 20:05:00"))
    c.commit(); c.close()
    c = sqlite3.connect(root + "/calls.db"); c.execute("CREATE TABLE call_log_raw (client_ref_id TEXT PRIMARY KEY, ref_id, session_id, category, status, total_duration, customer_result, customer_talk_duration,"
        " customer_ring_duration, recording_filename, ended_at_ist, captured_at_ist, source_event, phone10, events INTEGER, first_written_at TEXT, written_at TEXT)")
    for i, (n, cat, st) in enumerate([(50, "obd", "bridged"), (51, "incoming", "missed"), (9000, "incoming", "missed"), (9000, "obd", "missed"), (20, "incoming", "bridged")]):
        e = "2026-12-16T11:2%d:10+05:30" % i
        c.execute("INSERT INTO call_log_raw VALUES (%s)" % ",".join("?" * 17), ("%s_n%d" % (fx.ph(n), i) if cat == "obd" else "IN-n%d" % i, "new%d" % i, "sn%d" % i, cat, st, 40, "", 30, 8, "f%d.mp3" % i if st == "bridged" else "", e, e, "call.summary", "" if cat == "obd" else "91" + fx.ph(n), 1, e, e))
    c.commit(); c.close()

def run(code, root, out, WA, short=""):
    open(root + "/finance_patient_match.py", "w").write("import hashlib\ndef salt(): return 'salt'\ndef fingerprint(m,s): return hashlib.sha256(('%s|%s'%(s,m)).encode()).hexdigest()[:32]\n")
    e = dict(os.environ, RING_PORTAL_DIR=root, FINANCE_DB=root + "/finance.db", FINANCE_DIR=root, S1400_WA_DIR=WA, PYTHONDONTWRITEBYTECODE="1", TZ="Asia/Kolkata", PYTHONHASHSEED="0")
    p = subprocess.run([sys.executable, "-W", "ignore", "-B", os.path.abspath(__file__), "dump", code, root, out, short], env=e, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if p.returncode or not os.path.exists(out): raise RuntimeError(p.stdout.decode()[-400:])
    return json.load(open(out))

MUTANTS = (("a recording with no link counted", " AND COALESCE(rr.recording_link,'')<>'')) AS has_rec", ")) AS has_rec"),
           ("the follow-up list's calls turned about", "if phone_of(row) not in phones:                      # S1400", "if phone_of(row) in phones:                      # S1400"),
           ("every sender let into the follow-up list", "(phones is None or key in phones):   # S871", "(True):   # S871"),
           ("a short number let in", "if 10 <= len(key) <= 15 and", "if 0 <= len(key) <= 15 and"))

def walk(old, new, WA):
    os.environ["S1400_WA_DIR"] = WA
    root = tempfile.mkdtemp(prefix="s1400w_"); R = []
    def ok(n, c, why=""):
        R.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ("" if c else " -- " + str(why)[:300]))
    try:
        build(root); pins = {f: hashlib.md5(open(os.path.join(root, f), "rb").read()).hexdigest() for f in ("console.db", "inbox.db", "finance.db", "calls.db", "wa_awaiting.db")}
        a, b = run(old, root, root + "/a.json", WA), run(new, root, root + "/b.json", WA)
        diff = lambda x, y: [k for k in x["res"] if x["res"][k] != y["res"].get(k)]
        hits = lambda x, y: [k for k in y["res"] if x["res"].get(k) != y["res"][k]]
        ok("1 %d answers (his page in nine views, the staff console, its lists) the same, byte for byte, the reading alone" % sum(1 for k in a["res"] if k[0] == "A"), not [k for k in diff(a, b) if k[0] == "A"], diff(a, b))
        ok("2 ... and with the newest calls laid over it, and with finance.db and the inbox away", not [k for k in diff(a, b) if k[0] != "A"] and len(a["res"]) == len(b["res"]), diff(a, b))
        big = [k for k, v in a["res"].items() if v[0] == 200 and v[3] > 50000 and "manoj /portal/console" in k]
        ok("3 the pages compared are real ones (200, full), and the laid-over calls change them", len(big) >= 14 and a["res"]["A manoj /portal/console"] != a["res"]["B manoj /portal/console"], len(big))
        d = "A manoj /portal/console"; w = d + "?span=7"
        ok("4 faster: today %d -> %d ms, 7 days %d -> %d ms" % (a["ms"][d], b["ms"][d], a["ms"][w], b["ms"][w]), b["ms"][d] < 0.7 * a["ms"][d] and b["ms"][w] < a["ms"][w])
        src = open(os.path.join(new, "calls_console.py"), encoding="utf-8").read()
        for i, (n, x, y) in enumerate(MUTANTS):
            m = root + "/mut%d" % i; shutil.copytree(new, m)
            if src.count(x) != 1: ok("%d control: %s" % (i + 5, n), False, "the line is not there"); continue
            open(m + "/calls_console.py", "w", encoding="utf-8").write(src.replace(x, y))
            ok("%d control: %s -> seen by the walk" % (i + 5, n), bool(hits(a, run(m, root, root + "/m%d.json" % i, WA, "short"))), "NOT seen")
        ok("9 no store was written", all(hashlib.md5(open(os.path.join(root, f), "rb").read()).hexdigest() == h for f, h in pins.items()))
    except Exception as ex:                                       # noqa: BLE001
        ok("the walk ran", False, repr(ex))
    finally:
        shutil.rmtree(root, ignore_errors=True)
    print("RESULT S1400 %d/9" % sum(R))

def live_one(code, at):
    sys.path.insert(0, code); import flask, calls_console as cc, calls_fresh as F
    now = dt.datetime.strptime(at, "%Y-%m-%dT%H:%M:%S"); app = flask.Flask("s1400"); app.add_template_filter(lambda i: cc._MON[int(i[5:7])] if i else "", "month")
    con = os.environ.get("S1400_CONSOLE_DB", "/root/wa/console.db"); cc._CFG = lambda k, d="": os.environ.get("S1400_" + k) or d
    cc._H["console_meta"] = lambda: {"ok": True, "built_at": at}
    out = []
    for args in ({}, {"day": (now - dt.timedelta(days=7)).strftime("%Y-%m-%d")}, {"span": "7"}):
        best = 9e9
        for _ in range(3):
            t = time.time(); c = sqlite3.connect("file:%s?mode=ro" % con, uri=True); c.row_factory = sqlite3.Row
            with app.test_request_context("/"): h = cc.render(F.overlay(c), args, now=now)
            c.close(); best = min(best, time.time() - t)
        out.append([len(h), hashlib.md5(h.encode("utf-8")).hexdigest(), int(best * 1000)])
    print("ONE " + json.dumps(out))

def live(old, new):
    why = "no answer"
    for _ in range(4):                                             # a WhatsApp or a call arriving between the two readings: read both again
        at = dt.datetime.now(dt.timezone(dt.timedelta(hours=5, minutes=30))).strftime("%Y-%m-%dT%H:%M:%S"); r = []
        for d in (old, new):
            p = subprocess.run([sys.executable, "-W", "ignore", "-B", os.path.abspath(__file__), "live_one", d, at], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            x = [l for l in p.stdout.decode().splitlines() if l.startswith("ONE ")]
            if not x: print("LIVE NO -- " + p.stderr.decode().strip().splitlines()[-1].split(":")[0][:80]); return
            r.append(json.loads(x[0][4:]))
        if [v[:2] for v in r[0]] == [v[:2] for v in r[1]] and min(v[0] for v in r[0]) > 20000:
            print("LIVE equal . the real page, old file against new: today %d -> %d ms . a day last week %d -> %d . 7 days %d -> %d (%d KB)" % (
                r[0][0][2], r[1][0][2], r[0][1][2], r[1][1][2], r[0][2][2], r[1][2][2], r[0][2][0] // 1024)); return
        why = "sizes %s" % [[v[0] for v in y] for y in r]
    print("LIVE DIFFERENT -- " + why)

if __name__ == "__main__":
    m = sys.argv[1]
    if m == "dump": dump(*sys.argv[2:6])
    elif m == "live_one": live_one(*sys.argv[2:4])
    elif m == "live": live(os.path.abspath(sys.argv[2]), os.path.abspath(sys.argv[3]))
    else: walk(*[os.path.abspath(x) for x in sys.argv[1:4]])

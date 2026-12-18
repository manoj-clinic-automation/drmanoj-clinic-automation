#!/usr/bin/env python3
"""walk_s1477.py <old docterz_ingest.py> <new docterz_ingest.py> -- a made-up Drive folder, a made-up box folder, a made-up finance.db; no network, no real store,
no patient. While the job runs, a second connection keeps asking for the write lock, as a page does: the longest it is refused is the finding.
'RESULT S1477 n/14'."""
import contextlib, importlib.util, io, json, os, shutil, sqlite3, sys, tempfile, threading, time, types
sys.dont_write_bytecode = True
if importlib.util.find_spec("openpyxl") is None: sys.modules["openpyxl"] = types.ModuleType("openpyxl")
SLOW = 0.25                                                         # one made-up download


class Run:
    """One finance.db and one folder, worked by one file of the job again and again."""
    def __init__(s, path, src=None):
        s.T = tempfile.mkdtemp(prefix="s1477_"); os.makedirs(s.T + "/out"); s.db = s.T + "/f.db"; s.drive = {}; s.reads = []; s.bad = set()
        os.environ.update(DOCTERZ_LOCAL_OUTPUTS=s.T + "/out", DOCTERZ_NOSHEET_FILE=s.T + "/no.json", DOCTERZ_SEEN_FILE=s.T + "/seen.json")
        p = s.T + "/job.py"; open(p, "w", encoding="utf-8").write(src if src is not None else open(path, encoding="utf-8").read())
        sp = importlib.util.spec_from_file_location("job_%d" % id(s), p); s.m = importlib.util.module_from_spec(sp); sp.loader.exec_module(s.m); m = s.m
        m.list_day_files = lambda: [(v[0], k, v[1]) for k, v in s.drive.items()]
        def fetch(fid):
            s.reads.append(fid); time.sleep(SLOW)
            if fid in s.bad: raise RuntimeError("download HTTP 500 for " + fid)
            return s.drive[fid][2]
        m.fetch_bytes = fetch; m.find_tender_file = lambda: None
        def parse(raw):
            d = json.loads(raw.decode())
            if not d: raise RuntimeError("no 'Day Revenue' sheet (sheets: x)")
            return d
        m.parse_bytes = parse
    def day(s, day, rs, n): 
        return json.dumps(dict(business_date=day, cons_count=n, cons_amount_p=rs * 100, xray_count=0, xray_amount_p=0, proc_count=0, proc_amount_p=0, total_count=n, total_amount_p=rs * 100, morning=1, evening=1,
            free_revisits=0, free_concession=0, f93_phantom_rows=0, tender={"Cash": rs * 100}, sheet_total_p=None, sheet_cash_p=None, sheet_online_p=None, variance_note="",
            lines=[dict(section="cons", sn=i + 1, patient="Made Up", clinic_id="X%d" % i, amount_p=100, mode="Cash", shift="M") for i in range(n)])).encode()
    def put(s, fid, mtime, day, rs, n, title=None): s.drive[fid] = [title or "Staff_Action_Today_%s.xlsx" % fid, mtime, s.day(day, rs, n) if day else b"{}"]
    def box(s, name, when, day, rs, n):
        p = s.T + "/out/Staff_Action_Today_%s.xlsx" % name; open(p, "wb").write(s.day(day, rs, n)); os.utime(p, (when, when))
    def go(s, *a):
        s.reads = []; worst = [0.0]; stop = threading.Event()
        def page():
            c = sqlite3.connect(s.db, timeout=0, isolation_level=None); since = None
            while not stop.is_set():
                try: c.execute("BEGIN IMMEDIATE"); c.execute("ROLLBACK"); since = None
                except sqlite3.OperationalError: since = since or time.time(); worst[0] = max(worst[0], time.time() - since)
                time.sleep(0.005)
            c.close()
        t = threading.Thread(target=page); t.start(); o = io.StringIO(); was = sys.argv; sys.argv = ["job", "--db", s.db] + list(a); t0 = time.time()
        try:
            with contextlib.redirect_stdout(o): rc = s.m.main()
        except BaseException as ex: rc = repr(ex)                   # noqa: BLE001
        finally: sys.argv = was; stop.set(); t.join()
        s.out = o.getvalue(); s.took = time.time() - t0; s.worst = worst[0]; return rc
    def rows(s, what="business_date, total_amount_p/100, total_count, source_id", t="clinic_day_revenue"):
        c = sqlite3.connect(s.db); r = c.execute("SELECT %s FROM %s ORDER BY 1,2,3" % (what, t)).fetchall(); c.close(); return r
    def is_(s, day): return {r[0]: r[1:] for r in s.rows()}.get(day)
    def end(s): shutil.rmtree(s.T, ignore_errors=True)


def folder(r):
    """Five plain days, one day in two files (the later modified is the fuller), one without a sheet, two days the box made itself."""
    for i in range(1, 6): r.put("2026-10-0%d" % i, "2026-10-0%dT15:40:00.000Z" % i, "2026-10-0%d" % i, 1000 * i, i)
    r.put("early", "2026-10-07T15:45:39.169Z", "2026-10-07", 11000, 16); r.put("later", "2026-10-08T08:05:00.000Z", "2026-10-07", 14000, 18); r.put("june", "2026-06-01T00:00:00.000Z", None, 0, 0)
    r.box("2026-12-10", 1796870000, "2026-12-09", 11100, 14); r.put("pc-copy", "2026-12-20T10:00:00.000Z", "2026-12-09", 9999, 9)


def walk(old, new):
    R = []; src = open(new, encoding="utf-8").read()
    def ok(n, c, why=""): R.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ("" if c else " -- " + str(why)[:400]))
    try:
        o = Run(old); folder(o); seen = []; block = []; rd = []
        for _ in range(4): o.go(); seen.append(o.is_("2026-10-07")[:2]); block.append(o.worst); rd.append(len(o.reads))
        ok("01 control, the old file: the day in two files changes its figures run after run, and a page is refused through the downloads", len(set(seen[1:])) == 2 and max(block[1:]) > SLOW * 0.8 and min(rd[1:]) >= 2, (seen, block, rd))
        r = Run(new); folder(r); rc = r.go(); first = r.worst, r.took
        ok("02 the first run takes every day; the later of two files stands; the box's own before the PC's later copy", rc == 0 and len(r.rows()) == 7 and r.is_("2026-10-07") == (14000, 18, "later") and r.is_("2026-12-09")[0] == 11100, (rc, r.rows(), r.out[-300:]))
        ok("03 a page is never refused for longer than a tenth of a second, though the run takes seconds", first[0] < 0.1 and first[1] > SLOW * 8, first)
        n = []; f = []
        for _ in range(3): r.go(); n.append(len(r.reads)); f.append(r.is_("2026-10-07")[:2])
        ok("04 the next runs read no file at all, and the day's figures stand still", n == [0, 0, 0] and set(f) == {(14000, 18)}, (n, f, r.out))
        a = {x[0]: x[1:] for x in o.rows("business_date, source_file, source_id, source_mtime, cons_count, cons_amount_p, total_count, total_amount_p, tender_json, morning, variance_note")}
        b = {x[0]: x[1:] for x in r.rows("business_date, source_file, source_id, source_mtime, cons_count, cons_amount_p, total_count, total_amount_p, tender_json, morning, variance_note")}
        ok("05 every day that has one file: the same row as the old job's", all(a[d] == b[d] for d in a if d != "2026-10-07") and len(a) == len(b) == 7, [d for d in a if a[d] != b.get(d)])
        ok("06 the day's lines go with the file that stands", len([1 for x in r.rows("business_date, sn, section", "clinic_day_line") if x[0] == "2026-10-07"]) == 18)
        r.put("early", "2026-10-09T09:00:00.000Z", "2026-10-07", 15000, 19); r.go(); z = list(r.reads); r.go()
        ok("07 the file that lost is corrected later: read once, takes the day, and stands", z == ["early"] and r.is_("2026-10-07") == (15000, 19, "early") and r.reads == [], (z, r.is_("2026-10-07"), r.reads))
        r.put("new", "2026-12-18T15:40:00.000Z", "2026-12-18", 500, 1); r.box("2026-12-20", 1797700000, "2026-12-19", 700, 2); r.go()
        ok("08 tonight's new files are taken as before", r.is_("2026-12-18") == (500, 1, "new") and r.is_("2026-12-19")[0] == 700 and r.reads == ["new"], r.rows())
        r.put("x1", "2026-12-21T15:40:00.000Z", "2026-12-21", 900, 3); r.put("x2", "2026-12-22T15:40:00.000Z", "2026-12-22", 800, 2); r.bad = {"x1"}; rc = r.go(); mid = r.is_("2026-12-21"), r.is_("2026-12-22"); r.bad = set(); rc2 = r.go()
        ok("09 a download that fails: the other day is taken, the job says it failed, and it is tried again", rc == 1 and mid == (None, (800, 2, "x2")) and rc2 == 0 and r.is_("2026-12-21") == (900, 3, "x1"), (rc, mid, rc2))
        before = r.rows(); sv = open(r.T + "/seen.json").read(); r.put("y1", "2026-12-23T15:40:00.000Z", "2026-12-23", 100, 1); r.put("y2", "2026-12-24T15:40:00.000Z", "2026-12-24", 200, 1); real = r.m.upsert_lines
        def broke(con, d):
            if d["business_date"] == "2026-12-24": raise RuntimeError("made-up fault")
            real(con, d)
        r.m.upsert_lines = broke; rc = r.go(); half = r.rows(); r.m.upsert_lines = real; r.go()
        ok("10 a fault in the middle of the writing: nothing half-written, the lock let go, whole on the next run", "made-up" in str(rc) and half == before and sv == open(r.T + "/seen.json").read() and r.is_("2026-12-24") == (200, 1, "y2") and r.worst < 0.1, (rc, half == before))
        csv = "business_date,clinic_id,invoice_no,tender,amount_p,source_file\n2026-10-01,X1,I1,Cash,100,a\n2026-10-01,X1,I1,UPI,200,a\n"; open(r.T + "/out/Day_Tenders.csv", "w").write(csv); r.go(); w1 = r.out; r.go(); w2 = r.out
        open(r.T + "/out/Day_Tenders.csv", "w").write(csv + "2026-10-02,X2,I2,Cash,300,a\n"); r.go()
        ok("11 the split legs: written when they come or change, left alone when the same", "2 legs across 1" in w1 and "2 legs, unchanged" in w2 and len(r.rows("business_date, tender, amount_p", "clinic_day_tender")) == 3, (w1[-300:], w2[-200:]))
        r.put("z", "2026-12-25T15:40:00.000Z", "2026-12-25", 100, 1); r.go("--dry-run"); dry = r.is_("2026-12-25"); r.go(); al = r.go("--all")
        ok("12 a dry run writes nothing; --all reads everything again and changes no day", dry is None and r.is_("2026-12-25") and al == 0 and len(r.reads) == len(r.drive) and r.is_("2026-10-07") == (15000, 19, "early") and r.is_("2026-12-09")[0] == 11100 and r.worst < 0.1, (dry, al, len(r.reads), r.worst))
        muts = (("the later file no longer wins", "or rank(fid, mtime) > rank(cid, cm)", "or rank(fid, mtime) < rank(cid, cm)"), ("the file that lost is forgotten", "        seen.update(lost)\n", ""), ("the lock taken before the downloads", "    parsed = []\n", '    parsed = []\n    con.execute("BEGIN IMMEDIATE")\n'))
        hit = []
        for n_, x, y in muts:
            if src.count(x) != 1: hit.append((n_, "not there")); continue
            q = Run(new, src.replace(x, y)); folder(q); q.go(); w = q.worst; g = q.is_("2026-10-07") if os.path.exists(q.db) and "Error" not in str(q.out) else None; q.go()
            hit.append((n_, w > 0.1 or (g or (0,))[0] != 14000 or len(q.reads) > 0)); q.end()
        ok("13 three mutants, each seen", [h[1] for h in hit] == [True] * 3, hit)
        ok("14 its last line says how long the database was held", "the database held 0.0" in r.out and "s in all" in r.out, r.out[-200:]); o.end(); r.end()
    except Exception as ex:                                         # noqa: BLE001
        import traceback; ok("the walk ran", False, repr(ex) + traceback.format_exc()[-500:])
    print("RESULT S1477 %d/14" % sum(R))

if __name__ == "__main__": walk(*[os.path.abspath(x) for x in sys.argv[1:3]])

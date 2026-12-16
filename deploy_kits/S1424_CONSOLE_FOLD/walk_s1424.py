#!/usr/bin/env python3
# walk_s1424.py OLD.py NEW.py FIN_DIR [finance.db]  -- S1424: the folded owner_console.py answers exactly as the one before it.
#  Made-up lines only in 1-4 (no database, no person). 5 (with a finance.db): the whole reading made by both files from the same database,
#  old - new - old; nothing is printed of it but the names of the parts. Nothing is written but the walk's own temp folder.
#  WALK_N: how many made-up cases a section (default 400).
import contextlib, copy, datetime as dt, io, json, os, random, re, sqlite3, sys, tempfile, types
OLD, NEW, FIN = sys.argv[1], sys.argv[2], os.path.abspath(sys.argv[3])
DB = sys.argv[4] if len(sys.argv) > 4 else ""
N = int(os.environ.get("WALK_N", "400"))
sys.dont_write_bytecode = True
sys.path.insert(0, FIN)
TMP = tempfile.mkdtemp(prefix="walk_s1424_")
os.environ["CONSOLE_SNAPSHOT"] = os.path.join(TMP, "reading.dat")       # never the service's own reading
os.environ["FINANCE_DB"] = os.path.join(TMP, "none.db")                 # no reader imported here can reach the live database
ok = total = 0


def t(name, good, why=""):
    global ok, total
    total += 1
    ok += bool(good)
    print(("ok   " if good else "FAIL ") + name + ("" if good else "  -- " + str(why)[:300]))


def load(path, name):
    """the file's own bytes, run as if it stood in the finance folder"""
    m = types.ModuleType(name)
    m.__file__ = os.path.join(FIN, "owner_console.py")
    with contextlib.redirect_stderr(io.StringIO()):
        exec(compile(open(path, encoding="utf-8").read(), m.__file__, "exec"), m.__dict__)
    return m


O, W = load(OLD, "oc_old"), load(NEW, "oc_new")
NOW = dt.datetime(2031, 3, 12, 11, 40)

# ------------------------------------------------------------------ the made-up world: the same for both files, drawn from one seed
TEXTS = ["Purchase orders: 3 items short", "Purchase orders · 2 order messages · 4 orthotic items short · an order is out · asked the server 41 min ago",
         "Purchase orders · 1 payment message · orthotic shortages not read · asked the server 3 min ago", "Review queue · 5 exceptions open · 2 days awaiting approval",
         "Purchase orders · never asked · 1 orthotic item short", "2 Sanjeevni days to approve", "Darpan's cash not marked received, 3 days", "1 pharmacy alert open",
         "4 scan amounts to settle", "Docterz Consultation report of Tue 11-Mar not in", "Docterz Follow-up log of Tue 11-Mar in 20:40", "No consultations on Sun 9-Mar",
         "Call list: 90 made", "Any Docterz CSV", "Nothing is waiting for you.", "Nothing open on the approvals page.", "This week: 4 of 6", "Paracip above its 90-day pace",
         "X-ray pictures on the reception PC: 2 waiting to be filed · 1 to check", "Petty book: no entry yet", "plain line", "Mar so far: clinic ₹1 (3 days)", ""]
LINKS = [None, "open", "corrections", "approvals", "purchase orders", "review queue", "packs", "Aaj ki reports", "bill check", "X"]
HREFS = [None, "/a", "/b?since={since}", "/finance/x?d={since}&k=1"]


class World:
    def __init__(self, seed):
        self.r = random.Random(seed)

    def line(self):
        r = self.r
        l = dict(dot=r.choice("bwgn"), text=r.choice(TEXTS), b=r.choice([None, None, "Clinic ₹5", "Older — 2", "GST:"]), who=r.choice([None, "who"]),
                 href=r.choice(HREFS), link=r.choice(LINKS), sub=r.random() < .15, fig=r.choice([None, 0, 3, "2"]))
        if r.random() < .3:
            l["act"] = dict(since=r.choice(["2031-03-02", "2031-03-02T09:00", "", None, "x"]))
        return l

    def lines(self, k=6):
        return [self.line() for _ in range(self.r.randint(0, k))]

    def cx(self):
        r = self.r
        items = [dict(person=r.choice(["manoj", "manoj", "shavez"]), kind=r.choice(["sql", "sql", "fetch"]), n=r.choice([0, 1, 4]), n_all=r.choice([1, 4, 9]), err=r.choice([None, None, None, "x"]),
                      late=r.random() < .4, days=r.choice([None, 0, 3, 7, 8, 30]), en=r.choice(TEXTS[:10] + ["plain line"]), door="/d", tile=r.choice(["", "Packs", "Purchase orders"]), id="i%d" % i)
                 for i in range(r.randint(0, 6))]
        heads = [dict(key=k, sub=dict(total=r.choice([0, 1000, 2500]))) for k in ("clinic", "sanj", "physio")]
        c = dict(now=NOW, today="2031-03-12", yday="2031-03-11", lwd="2031-03-11", clinic_day="2031-03-11", sanj_day="2031-03-11",
                 tile=dict(needs_n=1, sanj="₹7", sanj_word="Tue · ok", sanj_cls="g", clinic="₹5", clinic_word=r.choice(["Tue · matched", "", "2 flags"]), clinic_cls=r.choice([None, "g", "w"]),
                           wait_flagged=r.choice([0, 2]), sys_word="fine", sys_cls="g"),
                 aaj=r.choice([None, dict(items=items, floor="2031-01-01"), dict(items=items, floor="2031-01-01"), dict(items=items, floor="2031-01-01")]), panel=r.choice([None, 1]),
                 needs_you=r.choice([None] + [dict(lines=[dict(cls=r.choice(["bad", "warn", "info", "ok"]), text=r.choice(TEXTS), target=r.choice(["days", "bank", "?"])) for _ in range(r.randint(0, 6))],
                                                    n_items=r.choice([None, 3]))] * 4), darpan_err=r.choice([None, None, "x"]),
                 month=r.choice([None, dict(months=[dict(state="running", ym="2031-03", revenue=dict(heads=heads, total=dict(total=r.choice([0, 3500, sum(h["sub"]["total"] for h in heads)]))))])]),
                 att=None)
        if r.random() < .5:
            c["s1272_moved"] = self.lines(3)
        if r.random() < .5:
            c["s1277_sources"] = r.choice([(4, 4, []), (3, 5, ["rm"]), (6, 6, [])])
        if r.random() < .5:
            c["s1272_topics"] = set(r.sample(["approve", "dcash", "palert", "scanamt"], 2))
        if r.random() < .03:
            c.pop("tile")
        return c


def maybe(r, p, val):
    if r.random() < p:
        raise RuntimeError("made-up fault %d" % r.randint(1, 9))
    return val


def fakes(M, seed):
    """every reader the sections ask, replaced by the same made-up one in both files; a fault now and then"""
    w = World(seed + 1)
    r = w.r
    M.piece = lambda lines, what, fn: lines.extend(w.lines(2))
    M._work_people_panel = M._work_people_aaj = M._work_people_map = lambda *a: (r.randint(0, 2), 5)
    M._sec_needs_map = lambda con, cx: maybe(r, .05, dict(ok=True, name="Needs you", chip=r.choice(["2", "0", "x"]), cls="w", word=r.choice(["1 late", "waiting"]), open=True, lines=w.lines()))
    for n in ("_s785_xray_line", "_s786_booking_line", "_s846_nid_line"):
        setattr(M, n, lambda con: r.choice([None, w.line()]))
    M._needs_detail = lambda *a: None
    M.s1245_sj_line = lambda: maybe(r, .1, r.choice(["", "", "Diesel late (Mon)", "a battery problem"]))
    M.s1079_rm_line = lambda: maybe(r, .15, r.choice(["", "R&M: 3 open", "R&M: 3 open"]))
    M._s1264_esc = r.choice([None] + [types.SimpleNamespace(section=lambda con, cx, L: maybe(r, .1, dict(ok=True, name="Waiting on staff", lines=w.lines())))] * 5)
    M.s1273_now = lambda: NOW

    def door():
        items = [dict(source="rm", kind=r.choice(["licence", "upkeep", "gst", "new"]), what="thing %d" % i, due=r.choice(["2031-03-01", "2031-03-12", "2031-04-30", None]), days=r.choice([-11, 0, 49, None]),
                      state=r.choice(["red", "amber", "todo"]), staff=r.random() < .2, who=r.choice([["sukhveer"], "x", None]), url=r.choice(["/scanapp/rm/vehicles", "/scanapp/rm", "/finance/packs#d_gst", "/finance/lab/activity", "/y", None]), note="n")
                 for i in range(r.randint(0, 5))]
        return maybe(r, .1, dict(ok=r.random() < .95, error="no", sources=[dict(key=k, ok=r.random() < .9, error="e") for k in ("licences", "renewals", "rm", "staff_jobs")], items=items))
    M.s1277_door = door
    mods = dict(purchase_statement=dict(s1043_owner=lambda con: maybe(r, .1, r.choice([None, dict(dot="w", text="bill-wise 3 of 9", href="/p")]))),
                morning_entry=dict(filled_late=lambda con, d: maybe(r, .1, r.choice([[], [("Made Up", 2, "2031-03-01", "2031-03-04", "2031-03-12", "09:10", "09:12")], [("Made Up", 1, "2031-03-01", "2031-03-01", "2031-03-12", "09:10", "09:10")]]))),
                clinic_money=dict(match_day=lambda con, d: maybe(r, .1, dict(explained=r.choice([[], [dict(code="tender_swap", text="cash as UPI. ")]])))),
                packs=dict(_s1103_ensure=lambda con: maybe(r, .05, None), _setting=lambda con, k: r.choice(["", "1"]),
                           _s1103_view=lambda con, d: [dict(state="open", status=r.choice(["over", "due", "notdue", "done"]), due=r.choice(["2031-03-18", "2031-06-30", "2031-02-01"]), key="k", title="CMP-08", hemant_words="told")] * r.randint(0, 2)),
                lab_due=dict(read=lambda: maybe(r, .1, dict(ok=True, sources=[dict(key="lab", ok=r.random() < .9)], items=r.choice([[], [dict(what="Labmate changes to check today — 2", state="amber", due="2031-03-12", days=0, url="/finance/lab/activity")]])))),
                bank_mpr_status={}, clinic_register={}, darpan_kal={}, sanjeevni_cash={}, bank_sms={}, escalate={})
    for k, v in mods.items():
        m = types.ModuleType(k)
        m.__dict__.update(v)
        sys.modules[k] = m


KEYS = [k for k, _f in O.ORDER]


def run(M, key, seed):
    fakes(M, seed)
    cx = World(seed).cx()
    err = io.StringIO()
    con = sqlite3.connect(":memory:")
    con.row_factory = sqlite3.Row
    with contextlib.redirect_stderr(err):
        try:
            out = dict(M.ORDER)[key](con, cx)
        except Exception as e:
            out = "raised %s: %s" % (type(e).__name__, e)
    con.close()
    cx.pop("now")
    return repr((out, sorted(cx.items(), key=lambda x: x[0]) if "s1272_topics" not in cx else sorted(dict(cx, s1272_topics=sorted(cx["s1272_topics"])).items()), err.getvalue()))


real = dict(sys.modules)
t("1 the order the sections are read in: the same %d" % len(KEYS), KEYS == [k for k, _f in W.ORDER], [k for k, _f in W.ORDER])
t("1 every section in the order is the file's own final one", all(f is getattr(W, "sec_" + k) for k, f in W.ORDER))
dif = [n for n in ("S1277_LATER", "S1277_PAGE", "S1277_SRC", "S1277_KIND", "S1272_LEFT", "S1272_RIGHT", "S1272_OPEN", "S1278_DAYS", "VERSION", "MAX_AGE", "TARGET_DOOR", "SANJ_PAGES") if repr(getattr(O, n)) != repr(getattr(W, n))]
t("1 the file's fixed lists: the same", not dif, dif)
for key in ("needs", "waiting", "work", "money", "sanj", "papers", "due", "cards"):
    bad = kinds = None
    seen = set()
    for s in range(N):
        a, b = run(O, key, s), run(W, key, s)
        seen.add(a)
        if a != b:
            i = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
            bad = "case %d: old ..%s.. new ..%s.." % (s, a[max(0, i - 40):i + 60], b[max(0, i - 40):i + 60])
            break
    t("2 %s: %d made-up cases, %d different answers, old = new (answer, the notes it leaves, what it says in the log)" % (key, N, len(seen)), bad is None and len(seen) > N / 40, bad or len(seen))


def day(M, seed):
    """all the sections one after another on one cx, as build() asks them"""
    fakes(M, seed)
    if M._s1264_esc is None and seed % 2:
        fakes(M, seed + 7)
    cx = World(seed).cx()
    cx.setdefault("tile", {})
    con = sqlite3.connect(":memory:")
    con.row_factory = sqlite3.Row
    out = {}
    with contextlib.redirect_stderr(io.StringIO()):
        for k, f in M.ORDER:
            if k in ("month", "att", "system"):
                continue
            try:
                out[k] = f(con, cx)
            except Exception as e:
                out[k] = "raised %r" % (e,)
    con.close()
    return repr((out, cx["tile"]))


bad = [s for s in range(N) if day(O, s) != day(W, s)]
t("3 the whole page, section after section on one reading: %d made-up days, old = new" % N, not bad, bad[:5])
for k in list(sys.modules):
    if k not in real:
        del sys.modules[k]
sys.modules.update(real)
O, W = load(OLD, "oc_old"), load(NEW, "oc_new")                         # fresh, with their own readers

# ------------------------------------------------------------------ 4 the doors
try:
    import flask
    from flask import jsonify

    def mount(M, let):
        M.s1273_now = lambda: dt.datetime(2031, 3, 12, 22, 0)
        app = flask.Flask("walk")
        p = os.path.join(TMP, "made_up.db")
        con = sqlite3.connect(p, check_same_thread=False)
        con.executescript("CREATE TABLE IF NOT EXISTS docterz_export(id INTEGER PRIMARY KEY, kind, business_date, status, taken_at, rows, drive_id);"
                          "CREATE TABLE IF NOT EXISTS clinic_day_revenue(business_date, total_amount_p); DELETE FROM docterz_export; DELETE FROM clinic_day_revenue;"
                          "INSERT INTO docterz_export(kind,business_date,status,taken_at,rows,drive_id) VALUES('consultation','2031-03-12','current','2031-03-12T20:58:00',3,'x');"
                          "INSERT INTO clinic_day_revenue VALUES('2031-03-12', 12300);")
        con.row_factory = sqlite3.Row
        M._kick = lambda p: False
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            M.init(app, lambda: con, lambda role, unit=None: ({"user": "x"}, None) if let else (None, (jsonify(ok=False, error="not_permitted"), 403)))
        return app, err.getvalue()
    res = {}
    for nm, M in (("old", O), ("new", W)):
        app, err = mount(M, True)
        rules = [(str(r), r.endpoint, sorted(r.methods)) for r in app.url_map.iter_rules()]
        c = app.test_client()
        ans = [(u, c.get(u).status_code, c.get(u).get_data()) for u in ("/finance/console", "/finance/console/api/state", "/finance/console/api/tile", "/finance/console/month", "/finance/console/api/month", "/finance/console/api/revenue-tile")]
        app2, _e = mount(M, False)
        c2 = app2.test_client()
        no = [(u, c2.get(u).status_code, c2.get(u).get_data()) for u, _s, _b in ans]
        res[nm] = (rules, ans, no, err)
    a, b = res["old"], res["new"]
    t("4 the doors: the same %d, in the same order" % len(a[0]), a[0] == b[0], set(map(str, a[0])) ^ set(map(str, b[0])))
    t("4 the act door and the revenue tile's door are among them", any("/finance/console/api/act" in x[0] for x in b[0]) and any("revenue-tile" in x[0] for x in b[0]))
    t("4 the six doors answer the same bytes (200)", a[1] == b[1] and all(s == 200 for _u, s, _b in b[1]), [(u, s) for u, s, _b in b[1]])
    t("4 and refuse the same without his login (403)", a[2] == b[2] and all(s == 403 for _u, s, _b in b[2]), [(u, s) for u, s, _b in b[2]])
    t("4 what the mounting says in the log: the same", a[3] == b[3], (a[3][:100], b[3][:100]))
except ImportError as e:
    t("4 the doors", False, e)

# ------------------------------------------------------------------ 5 the whole reading, from the same database
if DB:
    import subprocess
    one = os.path.join(TMP, "one.db")
    s = sqlite3.connect("file:%s?mode=ro" % DB, uri=True, timeout=30)
    d = sqlite3.connect(one)
    s.backup(d)
    d.close()
    s.close()
    code = ("import sys,types,json,os\nsys.dont_write_bytecode=True\nfin=sys.argv[2]\nsys.path.insert(0,fin)\nm=types.ModuleType('owner_console')\n"
            "m.__file__=os.path.join(fin,'owner_console.py')\nsys.modules['owner_console']=m\n"
            "exec(compile(open(sys.argv[1],encoding='utf-8').read(),m.__file__,'exec'),m.__dict__)\n"
            "s=m.build(sys.argv[3],None)\n[s.pop(k,None) for k in ('built_epoch','took_s','as_of')]\njson.dump(s,open(sys.argv[4],'w'),ensure_ascii=False,default=str)\n")

    def read(p, out):
        r = subprocess.run([sys.executable, "-W", "ignore", "-B", "-c", code, p, FIN, one, out], capture_output=True, text=True, timeout=240)
        if r.returncode:
            return None, r.stderr.strip().splitlines()[-1:]
        s = json.load(open(out, encoding="utf-8"))
        (s.get("month") or {}).pop("built", None)                        # the second it was made, and how long it took: never equal
        for x in s["sections"]["system"]["lines"]:
            x["text"] = re.sub(r"took [\d.]+ seconds", "took N seconds", str(x.get("text")))
        return s, None
    why, good, n = "the database's own minute kept moving", False, 0
    for _try in range(4):
        a, e1 = read(OLD, os.path.join(TMP, "a.json"))
        b, e2 = read(NEW, os.path.join(TMP, "b.json"))
        c, e3 = read(OLD, os.path.join(TMP, "c.json"))
        if None in (a, b, c):
            why = e1 or e2 or e3
            break
        n = len(a["sections"])
        if a == b:
            good = True
            break
        parts = [k for k in a["sections"] if a["sections"][k] != b["sections"].get(k)] + [k for k in a if k != "sections" and a[k] != b.get(k)]
        if a == c:
            why = "parts that differ: %s" % parts
            break
    t("5 the whole reading made by both from one copy of the database: %d parts, equal" % n, good, why)
    t("5 no part of it failed that did not fail before", good and a["failed"] == b["failed"], why)
import shutil
shutil.rmtree(TMP, ignore_errors=True)
print("RESULT S1424 %d/%d" % (ok, total))
sys.exit(0 if ok == total else 1)

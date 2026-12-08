#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1200.py -- S1200_SUMMARY_MISREAD on COPIES (nothing live is opened for writing).
  python3 walk_s1200.py FINANCE_DB_COPY ASSETS_DB_COPY|- KIT_TO_DIR LIVE_FINANCE_DIR [MUTANT]
A · the old file and the new one side by side on the copy, the rule off and on: off = the old, to the row; on = every change a dealer that
moved from 'differs' to 'agrees' and the walk's own reading says its summary's lines were misread (printed total = Marg, lines do not add up).
B · made-up summaries (ids from 990101) in five shapes. C · the snapshot: the paper in place for each dealer that differs, nothing when off.
MUTANT (the control): noissue | nototal | always | nopanel. Last line: WALK ok/total."""
import json, os, shutil, sqlite3, subprocess, sys, tempfile

FIN, ASSETS, KTO, LIVE = sys.argv[1:5]
MUT = sys.argv[5] if len(sys.argv) > 5 else ""
W = tempfile.mkdtemp(prefix="w1200_")
OK, ALL = [0], [0]
MONTHS = ("2026-10", "2026-11")


def check(name, cond, note=""):
    ALL[0] += 1
    OK[0] += bool(cond)
    print(("ok   " if cond else "RED  ") + name + (" " + note if note else ""))


def code_dir(kind):
    d = os.path.join(W, "code_" + kind)
    if not os.path.isdir(d):
        os.makedirs(d)
        for f in os.listdir(LIVE):
            p = os.path.join(LIVE, f)
            if os.path.isfile(p) and os.path.splitext(f)[1] in (".py", ".json", ".sql", ".html", ".txt"):
                shutil.copy2(p, d)
        if kind == "new":
            for f in os.listdir(KTO):
                shutil.copy2(os.path.join(KTO, f), d)
    return d


def copy(src, name):
    d = os.path.join(W, name)
    s = sqlite3.connect("file:%s?mode=ro" % src, uri=True)
    t = sqlite3.connect(d)
    s.backup(t)
    t.close()
    s.close()
    return d


RUN = r'''
import hashlib, json, os, sqlite3, sys
sys.path.insert(0, sys.argv[1])
import purchase_app as pa
pa._assets_db = sys.argv[3]
import scan_register as SR
mut = os.environ.get("W1200_MUT", "")
if mut and hasattr(SR, "s1200_check"):
    o = SR.s1200_check
    if mut == "noissue":
        def m(d):
            s = d.get("summary") or {}
            tb = s.get("total_bills_p"); lines = [x for x in (s.get("lines") or []) if x.get("kind") == "bill" and x.get("amount_p") is not None]
            if tb is None or not lines: return False, None, None
            bp = sum(int(x["amount_p"]) for x in lines); cr = sum(int(x["amount_p"]) for x in (s.get("lines") or []) if x.get("kind") == "credit" and x.get("amount_p") is not None)
            if abs(bp - int(tb)) <= 100 or abs(int(tb) - cr - int(d.get("net_p") or 0)) > 100: return False, None, None
            return True, int(tb) - cr, bp
        SR.s1200_check = m
    elif mut == "nototal":
        def m(d):
            r = o(d)
            if r[0]: return r
            s = d.get("summary") or {}; lines = [x for x in (s.get("lines") or []) if x.get("kind") == "bill" and x.get("amount_p") is not None]
            if lines and all(i.get("kind") == "amount" for i in (d.get("issues") or [])) and d.get("issues"):
                return True, int(d.get("net_p") or 0), sum(int(x["amount_p"]) for x in lines)
            return r
        SR.s1200_check = m
    elif mut == "always":
        SR.s1200_check = lambda d: (True, int(d.get("net_p") or 0), 0)
    elif mut == "nopanel":
        SR._s750_panel = lambda d, prefix: ""
con = sqlite3.connect(sys.argv[2], timeout=30)
con.row_factory = sqlite3.Row
out = {}
for m in sys.argv[4].split(","):
    ds = SR.s750_dealers(con, m)
    out[m] = {d.get("key") or ("?%d" % i): dict(state=d.get("state"), holds=bool(d.get("holds")), why=list(d.get("why") or [])[:4],
              fig=(d.get("summary") or {}).get("figure_p"), net=d.get("net_p"), s1200=d.get("s1200"),
              tb=(d.get("summary") or {}).get("total_bills_p"),
              lines=sum(int(x["amount_p"]) for x in ((d.get("summary") or {}).get("lines") or []) if x.get("kind") == "bill" and x.get("amount_p") is not None),
              credits=sum(int(x["amount_p"]) for x in ((d.get("summary") or {}).get("lines") or []) if x.get("kind") == "credit" and x.get("amount_p") is not None))
              for i, d in enumerate(ds)}
    h = SR.s756_snapshot(con, m, "/finance/purchase") or ""
    out[m]["__snap"] = dict(n_panel=h.count("Show the summary paper"), sha=hashlib.sha1(h.encode("utf-8")).hexdigest()[:10],
                            srcs=sorted(set(__import__("re").findall(r'data-src="[^"]*/api/s738/scan/(\d+)"', h.split("Differs — yours")[1] if "Differs — yours" in h else ""))))
print("RUNJSON " + json.dumps(out, default=str))
'''


def run(kind, db, adb, mut=""):
    env = dict(os.environ, W1200_MUT=mut, PYTHONHASHSEED="0", TZ="Asia/Kolkata", PYTHONDONTWRITEBYTECODE="1")
    p = subprocess.run([sys.executable, "-W", "ignore", "-B", "-c", RUN, code_dir(kind), db, adb, ",".join(MONTHS)], capture_output=True,
                       text=True, env=env, cwd=W, timeout=500)
    ln = [x for x in p.stdout.splitlines() if x.startswith("RUNJSON ")]
    if not ln:
        print("   run failed:", (p.stderr or p.stdout)[-700:])
        return None
    return json.loads(ln[-1][8:])


def setv(db, k, v):
    c = sqlite3.connect(db)
    c.execute("INSERT OR REPLACE INTO setting (key, value) VALUES (?,?)", (k, v))
    c.commit()
    c.close()


def oracle_misread(x):
    """The walk's own reading: printed total less credits = Marg (Rs 1), the read bill lines do not add up to the printed total."""
    return x.get("tb") is not None and abs(int(x["tb"]) - int(x["credits"]) - int(x["net"] or 0)) <= 100 and abs(int(x["lines"]) - int(x["tb"])) > 100


def make_assets(fin, path):
    a = sqlite3.connect(path)
    a.execute("CREATE TABLE IF NOT EXISTS bills (id INTEGER PRIMARY KEY, stamp_no TEXT, vendor TEXT, bill_no TEXT, bill_date TEXT, bill_month TEXT, "
              "total_amount REAL, submitted_at TEXT, created_at TEXT, ocr_status TEXT, dup_of INTEGER, lane TEXT, status TEXT, kind TEXT, doc_kind TEXT, rescan_of INTEGER)")
    a.execute("CREATE TABLE IF NOT EXISTS claude_reading (bill_id INTEGER PRIMARY KEY, ok INTEGER, doc_kind TEXT, data TEXT, error TEXT)")
    a.commit()
    a.close()


# ---------------------------------------------------------------- the made-up summaries
def marg_bills(fin, month):
    c = sqlite3.connect(fin)
    c.row_factory = sqlite3.Row
    sys.path.insert(0, code_dir("new"))
    rows = c.execute("SELECT supplier, bill_no, bill_date, amount_p FROM purchase_bill WHERE month=? AND amount_p>0 ORDER BY supplier, bill_date", (month,)).fetchall()
    by = {}
    for r in rows:
        by.setdefault(r["supplier"], []).append(dict(r))
    c.close()
    return by


def add_summary(adb, sid, vendor, lines, total_bills, month):
    a = sqlite3.connect(adb)
    cols = [r[1] for r in a.execute("PRAGMA table_info(bills)")]
    tpl = a.execute("SELECT * FROM bills WHERE kind='Summary' LIMIT 1").fetchone()
    d = dict(zip(cols, tpl)) if tpl else {c: None for c in cols}
    d.update(id=sid, vendor=vendor, kind="Summary", status="captured", dup_of=None, bill_month=month, created_at="2026-12-03 18:06:00")
    for k in ("stamp_no",):
        if k in d:
            d[k] = "B-%d" % sid
    for k in ("rescan_of", "doc_kind", "bill_no", "total_amount"):
        if k in d:
            d[k] = None
    a.execute("INSERT INTO bills (%s) VALUES (%s)" % (",".join(d), ",".join("?" * len(d))), list(d.values()))
    data = dict(doc_kind="summary", is_summary=True, dealer=vendor, lines=lines, period_to=month + "-28")
    if total_bills is not None:
        data["total_bills"] = total_bills
    rc = [r[1] for r in a.execute("PRAGMA table_info(claude_reading)")]
    row = dict(bill_id=sid, ok=1, doc_kind="summary", data=json.dumps(data), error=None)
    row = {k: v for k, v in row.items() if k in rc}
    extra = [c for c in rc if c not in row]
    if extra:
        t2 = a.execute("SELECT * FROM claude_reading LIMIT 1").fetchone()
        if t2:
            for c, v in zip(rc, t2):
                if c in extra:
                    row[c] = v
    a.execute("INSERT OR REPLACE INTO claude_reading (%s) VALUES (%s)" % (",".join(row), ",".join("?" * len(row))), list(row.values()))
    a.commit()
    a.close()


# ================================================================ A · side by side on the copy
adb0 = os.path.join(W, "a0.db")
if ASSETS == "-":
    make_assets(FIN, adb0)
else:
    adb0 = copy(ASSETS, "a0.db")
fa = copy(FIN, "fa.db")
old = run("old", fa, adb0)
setv(fa, "summary.misread_rule", "0")
off = run("new", fa, adb0)
setv(fa, "summary.misread_rule", "1")
on = run("new", fa, adb0, MUT)
check("A1 the old file, the new one off and on all read the copy", old is not None and off is not None and on is not None)
if old and off and on:
    check("A2 the rule off: every dealer and the snapshot exactly as the old file", old == off)
    bad, moved = [], []
    for m in MONTHS:
        for k, x in on[m].items():
            if k == "__snap":
                continue
            y = old[m].get(k) or {}
            if (x["state"], x["holds"]) != (y.get("state"), y.get("holds")):
                if y.get("state") == "differs" and x["state"] == "agrees" and not x["holds"] and oracle_misread(y):
                    moved.append("%s %s" % (m, k))
                else:
                    bad.append("%s %s: %s -> %s" % (m, k, y.get("state"), x["state"]))
    print("   side by side: %d dealer(s) agree by the paper's own total: %s" % (len(moved), "; ".join(moved[:6])))
    check("A3 every change is a misread summary by the walk's own reading", not bad, "; ".join(bad[:4]))

# ================================================================ B · made-up summaries
adb = copy(adb0, "b.db") if ASSETS != "-" else adb0
fb = copy(FIN, "fb.db")
setv(fb, "summary.misread_rule", "1")
by = marg_bills(FIN, "2026-11")
names = [k for k, v in sorted(by.items(), key=lambda kv: -len(kv[1])) if len(v) >= 3][:5]
check("B0 five dealers with three or more November bills in Marg", len(names) == 5, "(%d)" % len(names))
cases = {}
if len(names) == 5:
    def ln_of(b, delta=0):
        return dict(kind="bill", no=b["bill_no"], date=str(b["bill_date"])[:10], amount=(b["amount_p"] + delta) / 100.0)
    n1, n2, n3, n4, n5 = names
    tot = lambda n: sum(b["amount_p"] for b in by[n]) / 100.0
    L1 = [ln_of(b, -800 if i < 2 else 0) for i, b in enumerate(by[n1])]                       # M1 two lines read Rs 8 less; printed total = Marg
    add_summary(adb, 990101, n1, L1, tot(n1), "2026-11")
    L2 = [ln_of(b, 5000 if i == 0 else 0) for i, b in enumerate(by[n2])]                      # M2 the dealer's figure is Rs 50 more: total = lines
    add_summary(adb, 990102, n2, L2, sum(x["amount"] for x in L2), "2026-11")
    L3 = [ln_of(b, -800 if i == 0 else 0) for i, b in enumerate(by[n3])]                      # M3 a line misread AND the printed total differs from Marg
    add_summary(adb, 990103, n3, L3, tot(n3) + 100, "2026-11")
    L4 = [ln_of(b, -800 if i == 0 else 0) for i, b in enumerate(by[n4])][:-1]                 # M4 total = Marg, but a Marg bill missing from the lines
    add_summary(adb, 990104, n4, L4, tot(n4), "2026-11")
    L5 = [ln_of(b, -800 if i == 0 else 0) for i, b in enumerate(by[n5])]                      # M5 no printed total read
    add_summary(adb, 990105, n5, L5, None, "2026-11")
    cases = dict(M1=n1, M2=n2, M3=n3, M4=n4, M5=n5)
    r = run("new", fb, adb, MUT)
    if r:
        nov = r["2026-11"]
        from_name = {}
        sys.path.insert(0, code_dir("new"))
        import purchase_app as _pa
        def get(n):
            return nov.get(_pa.supplier_key(n)) or {}
        x1, x2, x3, x4, x5 = (get(cases[k]) for k in ("M1", "M2", "M3", "M4", "M5"))
        check("M1 two lines read Rs 8 less, the paper's printed total = Marg: agrees, holds nothing", x1.get("state") == "agrees" and not x1.get("holds")
              and (x1.get("s1200") or {}).get("misread") == 2, "(%s, %s)" % (x1.get("state"), x1.get("s1200")))
        check("M1b ... and says so: the paper's own total, the lines' sum, 2 lines misread", any("2 lines misread" in w for w in x1.get("why") or []))
        check("M2 the dealer's figure truly differs (the lines add up to the printed total): differs, holds", x2.get("state") == "differs" and x2.get("holds"),
              "(%s)" % x2.get("state"))
        check("M3 a misread line but the printed total differs from Marg too: differs", x3.get("state") == "differs", "(%s)" % x3.get("state"))
        check("M4 the printed total = Marg but a Marg bill is missing from the lines: differs", x4.get("state") == "differs", "(%s)" % x4.get("state"))
        check("M5 no printed total read: differs, as before", x5.get("state") == "differs", "(%s)" % x5.get("state"))
        sn = nov["__snap"]
        want = sorted({"990102", "990103", "990104", "990105"})
        check("C1 the paper in place for every dealer that differs (the four made-up)", set(want) <= set(sn["srcs"]) and "990101" not in sn["srcs"],
              "(%s panels; scans %s)" % (sn["n_panel"], sn["srcs"][:8]))
        setv(fb, "summary.misread_rule", "0")
        r0 = run("new", fb, adb)
        r_old = run("old", fb, adb)
        if r0 and r_old:
            check("C2 the rule off on the made-up world: the old file's states and snapshot, to the byte", r0 == r_old)
            check("C3 ... and the old shape: M1 differs, no paper in place", (r_old["2026-11"].get(_pa.supplier_key(n1)) or {}).get("state") == "differs"
                  and r_old["2026-11"]["__snap"]["n_panel"] == 0)
shutil.rmtree(W, ignore_errors=True)
print("WALK %d/%d" % (OK[0], ALL[0]))

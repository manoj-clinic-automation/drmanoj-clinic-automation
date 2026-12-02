#!/usr/bin/env python3
# walk_s1078.py · kit S1078_MONTH_PAGE · the console (with its month page) built twice on COPIES of the database by owner_console's own
# builder: the FROM files and the new month_read.py; then the returns note through the module with a stand-in count (the copy's
# returns cannot be judged without the spine). Usage: walk_s1078.py NEW_FINANCE_DIR COPY_DB --from OLD_FINANCE_DIR [--control]
import copy, datetime as dt, json, os, re, shutil, sqlite3, subprocess, sys, tempfile
a = sys.argv[1:]
NEW, DB, OLD = a[0], a[1], a[a.index("--from") + 1]
CONTROL = "--control" in a
res = []


def ck(name, ok, info=""):
    res.append(bool(ok)); print("%s %s %s" % ("ok " if ok else "RED", name, info))


def build(fin, tag, work):
    db = os.path.join(work, tag + ".db")
    s = sqlite3.connect("file:%s?mode=ro" % DB, uri=True); d = sqlite3.connect(db); s.backup(d); d.close(); s.close()
    out = os.path.join(work, tag + ".json")
    subprocess.run([sys.executable, "-W", "ignore", "-B", os.path.join(fin, "owner_console.py"), "--build", "--db", db, "--out", out],
                   cwd=fin, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"), capture_output=True, text=True, timeout=400)
    j = json.load(open(out))
    return j.get("snapshot") or j


def grp(m, key):
    return next(g for g in m["groups"] if g["key"] == key)


work = tempfile.mkdtemp(prefix="s1078walk_")
try:
    So, Sn = build(OLD, "old", work), build(NEW, "new", work)
    Mo, Mn = So["month"]["months"], Sn["month"]["months"]
except Exception as e:                                            # noqa: BLE001
    print("RED setup %r" % (e,)); print("S1078 walk 0/7"); sys.exit(1)
run = next(m for m in Mn if m["state"] == "running"); end = next(m for m in Mn if m["state"] == "ended")
today = dt.date.today()
last = (dt.date(int(run["ym"][:4]) + (run["ym"][5:7] == "12"), 1 if run["ym"][5:7] == "12" else int(run["ym"][5:7]) + 1, 1) - dt.timedelta(days=1))
rt = [r["text"] for r in grp(run, "darpan")["rows"]]
if last > today:
    ck("W01 the running month's expiry clear-out and vehicle check open on its own last day", any(t.startswith("Expiry clear-out opens ") for t in rt) and
       any(t.startswith("Vehicle check opens ") for t in rt) and not any(t == "Vehicle check done" for t in rt), " | ".join(t[:40] for t in rt[:2]))
else:
    ck("W01 (the month's last day: the check is the month's own -- nothing to re-word)", True)
et = [r["text"] for r in grp(end, "darpan")["rows"]]; eo = [r["text"] for r in grp(next(m for m in Mo if m["state"] == "ended"), "darpan")["rows"]]
ck("W02 the ended month's jobs as before, '0 lines done' read 'nothing to clear'", [("Expiry clear-out · nothing to clear" if re.fullmatch(r"Expiry clear-out · 0 lines? done", t) else t) for t in eo] == et
   and not any(re.fullmatch(r"Expiry clear-out · 0 lines? done", t) for t in et + rt))
it = [r["text"] for m in Mn for r in grp(m, "ipd")["rows"]]
ck("W03 the IPD count says all months", any(t.startswith("IPD case register (all months) · ") for t in it) and not any(t.startswith("IPD cases on record") for t in it))
ok4 = False
try:
    sys.path.insert(0, NEW)
    import month_read as MR
    MR.s1078_pending = lambda con, ym: (2, 216600)
    rv = dict(heads=[dict(key="sanj", rows=[dict(label="− Counter returns · 35", note="")])])
    keep = MR._revenue_before_s1078
    MR._revenue_before_s1078 = lambda *x: copy.deepcopy(rv)
    got = MR.revenue(None, None, "2026-11", today, "ended", [], None)
    MR._revenue_before_s1078 = keep
    ok4 = got["heads"][0]["rows"][0]["note"] == "2 of them wait for your OK · ₹2,166"
except Exception as e:                                            # noqa: BLE001
    print("   returns note: %r" % (e,))
ck("W04 the Counter returns row names the returns waiting for his OK", ok4)


def mask(x):
    return re.sub(r"\d", "#", json.dumps(x, sort_keys=True, ensure_ascii=False))


def strip(months):
    m = copy.deepcopy(months)
    for mo in m:
        mo["groups"] = [g for g in mo["groups"] if g["key"] not in ("darpan", "ipd")]
        mo["summary"].pop("done", None); mo["summary"].pop("waiting", None); mo["summary"].pop("first_act", None)
        for h in mo["revenue"]["heads"]:
            for r in h.get("rows") or []:
                if str(r.get("label") or "").startswith("− Counter returns"):
                    r["note"] = ""
    return m
ck("W05 the rest of both months unchanged (digits masked: a clock may tick)", mask(strip(Mo)) == mask(strip(Mn)))
oth = [k for k in So.get("sections", {}) if mask(So["sections"][k]) != mask(Sn["sections"].get(k))]
ck("W06 the console's sections unchanged", not oth, ",".join(oth))
ck("W07 the groups keep their order (the pack is still the sixth: read_month reads groups[5])", [g["key"] for g in run["groups"]] == [g["key"] for g in next(m for m in Mo if m["state"] == "running")["groups"]])
shutil.rmtree(work, ignore_errors=True)
g = sum(res)
if CONTROL:
    print("CONTROL: %d of %d went red as they must" % (len(res) - g, len(res)) if len(res) - g >= 3 else "CONTROL: only %d of %d red" % (len(res) - g, len(res)))
else:
    print("S1078 walk %d/%d" % (g, len(res)))

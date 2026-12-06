#!/usr/bin/env python3
# walk_s1115.py -- kit S1115_RESOLVER_STEADY. args: FIN_DIR COPY.db ASSETS.db OUT.json [--control]
# W01 on the real copy: every group of dealer names that read the same words resolves to ONE name under ten different program starts
# (hash seeds), and to a name with orders when one has them. W02 on a made-up table: the order prefers orders, then bills, then length.
# Then a DUMP (hash seed fixed by the installer) of each pharmacy scan's resolved dealer and the tracker's pairs -- compare_s1115.py.
import collections, datetime as dt, json, os, sqlite3, subprocess, sys
FIN, DB, ASSETS, OUT = [os.path.abspath(x) for x in sys.argv[1:5]]
CONTROL = "--control" in sys.argv
sys.path.insert(0, FIN)
os.environ["ASSETS_DB"] = ASSETS
import purchase_app as PA  # noqa: E402
PA._assets_db = ASSETS
import order_sheet as OS, order_track as OT  # noqa: E402
res = []
def ok(tag, cond, msg):
    res.append((tag, bool(cond))); print("%s %s  %s" % ("ok  " if cond else "RED ", tag, msg))
real = sqlite3.connect(DB); real.row_factory = sqlite3.Row             # a copy (the installer's); answers() may lay its table
canon = set()
for q in ("SELECT DISTINCT supplier FROM purchase_bill", "SELECT DISTINCT vendor FROM purchase_order WHERE status IN ('draft','sent','received')",
          "SELECT DISTINCT supplier FROM order_sheet_line"):
    try:
        canon |= {PA.supplier_key(r[0]) for r in real.execute(q) if r[0]}
    except sqlite3.Error:
        pass
grp = collections.defaultdict(list)
for k in canon:
    grp[tuple(sorted(set(PA._vendor_tokens_s439(k))))].append(k)
grp = {t: sorted(ks) for t, ks in grp.items() if len(ks) > 1 and t}
probe = {" ".join(t): ks for t, ks in grp.items()}
code = ("import json,sqlite3,sys; sys.path.insert(0,%r); import order_sheet as OS; c=sqlite3.connect(%r); "
        "f=OS._resolver(c); print(json.dumps({p: f({'id':0,'vendor':p}) for p in %r}))") % (FIN, DB, sorted(probe))
picks = []
for seed in range(1, 11):
    env = dict(os.environ, PYTHONHASHSEED=str(seed))
    r = subprocess.run([sys.executable, "-W", "ignore", "-B", "-c", code], capture_output=True, text=True, env=env, cwd="/tmp")
    picks.append(json.loads((r.stdout.strip().splitlines() or ["{}"])[-1]) if r.returncode == 0 else {"error": r.stderr[-200:]})
bad = []
for p, ks in probe.items():
    got = {d.get(p) for d in picks}
    has_orders = [k for k in ks if real.execute("SELECT 1 FROM purchase_order WHERE vendor=? LIMIT 1", (k,)).fetchone()]
    one = got.pop() if len(got) == 1 else None
    if one is None or (has_orders and one not in has_orders):
        bad.append((p, sorted(x for x in {d.get(p) for d in picks} if x), has_orders))
ok("W01", probe and not bad, "same-word dealer names, 10 program starts: %d group(s) %s; unsteady or orderless pick: %s"
   % (len(probe), "; ".join("%s -> %s" % (p, picks[0].get(p)) for p in sorted(probe)) or "none on this copy", bad or "none"))
mem = sqlite3.connect(":memory:")
mem.executescript("CREATE TABLE purchase_order (vendor TEXT, created_at TEXT); CREATE TABLE purchase_bill (supplier_norm TEXT);"
                  "INSERT INTO purchase_order VALUES ('ZETA MED', '2026-12-01'), ('ZETA MED OLD', '2026-10-01');"
                  "INSERT INTO purchase_bill VALUES ('ZETA MED PVT LTD'), ('ZETA MED PVT LTD'), ('ZETA MED PVT');")
f = getattr(OS, "_s1115_order", None)
got = f(mem, {"ZETA MED PVT LTD", "ZETA MED PVT", "ZETA MED", "ZETA MED OLD", "ZETA"}) if f else None
ok("W02", got == ["ZETA MED", "ZETA MED OLD", "ZETA MED PVT LTD", "ZETA MED PVT", "ZETA"],
   "the order: newest orders, older orders, most bills, longest: %s" % got)
# the DUMP
dump = dict(sup={}, match=[])
try:
    sup = OS._resolver(real)
    acon = sqlite3.connect("file:%s?mode=ro" % ASSETS, uri=True); acon.row_factory = sqlite3.Row
    since = (dt.date.today() - dt.timedelta(days=60)).isoformat()
    last = {}
    for r in acon.execute("SELECT b.id, b.vendor, b.created_at, b.stamp_no, c.data FROM bills b JOIN claude_reading c ON c.bill_id=b.id "
                          "WHERE b.kind='Pharmacy' AND c.ok=1 AND substr(b.created_at,1,10)>=? ORDER BY b.id, c.at", (since,)):
        last[r["id"]] = dict(r)
    acon.close()
    for sid, r in sorted(last.items()):
        sn = sup(r)
        dump["sup"][str(sid)] = sn
        try:
            names = [str(i.get("name") or "") for i in (json.loads(r["data"] or "{}").get("items") or []) if isinstance(i, dict) and i.get("name")]
        except ValueError:
            names = []
        if not sn or not names:
            continue
        day = str(r["created_at"])[:10]
        lo = (dt.date.fromisoformat(day) - dt.timedelta(days=45)).isoformat()
        items = sorted({x[0] for x in real.execute("SELECT l.item FROM purchase_order_line l JOIN purchase_order o ON o.id=l.order_id WHERE o.vendor=? "
                                                     "AND substr(o.created_at,1,10) BETWEEN ? AND ?", (sn, lo, day))})
        if items:
            for it, (rn, _st) in sorted(OT.match_lines(real, sn, items, [(n, r["stamp_no"] or "#%d" % sid) for n in names]).items()):
                dump["match"].append([sn, sid, it, rn])
except Exception as e:  # noqa: BLE001
    dump["error"] = repr(e)[:200]
json.dump(dump, open(OUT, "w"), default=str)
print("      dump: scans %d . tracker pairs %d%s" % (len(dump["sup"]), len(dump["match"]), " (" + dump["error"] + ")" if "error" in dump else ""))
n_ok = sum(1 for _t, v in res if v)
print(("CONTROL: %d/%d went red as they must" % (len(res) - n_ok, len(res))) if CONTROL else ("S1115 walk %d/%d" % (n_ok, len(res))))

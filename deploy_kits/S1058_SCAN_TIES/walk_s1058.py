#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# walk_s1058.py · kit S1058_SCAN_TIES (K1b) on a COPY of the database.
#   python3 walk_s1058.py NEW_FINANCE_DIR COPY_DB --from OLD_FINANCE_DIR [--control]   -> "S1058 walk N/N" | "CONTROL: k of k went red as they must"
import datetime as dt, hashlib, importlib, os, shutil, sqlite3, sys

args = sys.argv[1:]
NEW, DB = args[0], args[1]
OLD = args[args.index("--from") + 1] if "--from" in args else None
CONTROL = "--control" in args
HERE = os.path.dirname(os.path.abspath(__file__))
NOW = dt.datetime.fromisoformat(os.environ["S1058_NOW"]) if os.environ.get("S1058_NOW") else dt.datetime.now().replace(microsecond=0)
STAND = {374: dict(day="2026-12-01", stamp_no="B-0374")} if os.environ.get("S1058_STAND_IN") else None
res, must_red = [], {"W01", "W06", "W08"}
MODS = ("order_flow", "order_track", "order_judge", "order_sheet", "order_s778", "order_rules", "order_sheetcheck", "porders", "stock_figure",
        "stock_record", "purchase_app", "med_names", "provisional_s781", "scan_register")


def ok(code, cond, what):
    res.append((code, bool(cond)))
    print(("ok   " if cond else "RED  ") + code + " " + what)


def md5(p):
    return hashlib.md5(open(p, "rb").read()).hexdigest()


def load(d):
    for m in [m for m in list(sys.modules) if m.split(".")[0] in MODS]:
        del sys.modules[m]
    sys.path[:] = [d] + [p for p in sys.path if p not in (NEW, OLD, HERE, "")]
    return importlib.import_module("order_flow")


def stand(F):
    if STAND is not None:
        import scan_register as SR
        SR.asset_scans = lambda con=None: dict(STAND)


def reading(F, con):
    stand(F)
    G = F.groups(con, NOW, with_bills=False)
    rows = {}
    for g in ("late", "way", "arr", "gap", "done"):
        for r in G[g]:
            rows[r["id"]] = dict(g=g, r=r, lines=[(l["item"], l["state"], l["how"]) for l in r["lines"]],
                                 scans=[(x.get("scan"), x.get("via")) for x in (r.get("scans") or [])])
    return G, rows


con = sqlite3.connect("file:%s?mode=ro" % DB, uri=True)
con.row_factory = sqlite3.Row
m0 = md5(DB)
Fo = load(OLD)
Gb, B = reading(Fo, con)
F = load(NEW)
J = importlib.import_module("order_judge")
ok("W01", getattr(J, "KIT_S1058", "") == "S1058_SCAN_TIES", "the judge carries S1058 (scan ties)")
Ga, A = reading(F, con)
diff_other = [i for i in B if A.get(i) is None or A[i]["g"] != B[i]["g"] or A[i]["lines"] != B[i]["lines"]]
ok("W02", not diff_other, "groups and every line exactly as before (%d orders)%s" % (len(B), (": " + ", ".join(map(str, diff_other[:5]))) if diff_other else ""))
lost = [i for i in B if B[i]["scans"] and A[i]["scans"] != B[i]["scans"]]
ok("W03", not lost, "no order that had a scan lost or changed it")
gained = [(i, A[i]["scans"]) for i in A if not B[i]["scans"] and A[i]["scans"]]
for i, sc in gained:
    print("CHANGE o%s %s %s: no scan -> %s" % (i, A[i]["r"]["vendor"][:22], A[i]["r"]["day"], sc))
bad = [i for i, sc in gained if sc[0][1] not in ("same delivery", "unreadable")]
ok("W04", not bad, "every scan the judge gave says how (same delivery / unreadable): %d given" % len(gained))
ok("W05", md5(DB) == m0, "the copy is unchanged by the reading")
# W06 -- by hand: an ambiguous day gives nothing; one order + one unreadable scan gives it; a same-day tie is borrowed
if hasattr(J, "scan_ties"):
    t0 = dt.datetime(2026, 12, 1, 18, 0)
    rows = [dict(id=1, sn="A", arrived=True, in_marg=False, arrived_at=t0, scans=[dict(scan=9, stamp="B-9", via="tie")]),
            dict(id=2, sn="A", arrived=True, in_marg=False, arrived_at=t0, scans=[]),
            dict(id=3, sn="B", arrived=True, in_marg=False, arrived_at=t0, scans=[]),
            dict(id=4, sn="C", arrived=True, in_marg=False, arrived_at=t0 + dt.timedelta(days=1), scans=[]),
            dict(id=5, sn="D", arrived=True, in_marg=False, arrived_at=t0 + dt.timedelta(days=1), scans=[]),
            dict(id=6, sn="A", arrived=True, in_marg=False, arrived_at=t0 + dt.timedelta(days=1), scans=[])]
    J._unreadable = lambda c, assets=None: {"2026-12-01": [(77, "B-77")], "2026-12-02": [(78, "B-78")]}
    J.scan_ties(con, rows)
    ok("W06", rows[1]["scans"][0]["via"] == "same delivery" and rows[2]["scans"][0]["scan"] == 77 and not rows[3]["scans"] and not rows[4]["scans"] and not rows[5]["scans"],
       "by hand: same dealer same day borrows the tie (another day never) · one order + one unreadable scan takes it · two orders + one scan: neither")
else:
    ok("W06", False, "by hand: no scan_ties in the judge")
# W07 -- the two pages draw the words
try:
    h_o = "".join(F.order_row(con, A[i]["r"]) for i, _ in gained)
    h_r = "".join(F.rec_row(con, A[i]["r"]) for i, _ in gained)
    need = all(("One bill for this delivery" in h_o) if sc[0][1] == "same delivery" else ("unreadable, rescan asked" in h_o and "Dobara scan karo" in h_r) for i, sc in gained)
    ok("W07", need and F.owner_body(con, NOW) is not None and F.rec_body(con, NOW) is not None, "his page and reception's page draw the scan words")
except Exception as e:                                            # noqa: BLE001
    ok("W07", False, "the pages draw: %r" % (e,))
# W08 -- the matcher's new rule, by hand
try:
    PA = importlib.import_module("purchase_app")
    PA._why_before_s1058 = lambda s, b, t, l: ("number_differs", "x", None)
    PA._S1058_TIES = {377: 118}
    a1 = PA._why_s439(dict(id=377, _likely=569, bill_no="IP009260"), [], {569: 141}, "2026-11-28")
    a2 = PA._why_s439(dict(id=300, _likely=569, bill_no="X"), [], {569: 141}, "2026-11-28")
    a3 = PA._why_s439(dict(id=377, _likely=570, bill_no="X"), [], {569: 141}, "2026-11-28")
    PA._S1058_TIES = None
    ok("W08", a1[0] == "no_bill_yet" and a1[2] is None and a2[0] == "number_differs" and a3[0] == "number_differs",
       "by hand: a tied scan whose look-alike bill has its own scan waits for Marg; untied or a free look-alike: asked as before")
except Exception as e:                                            # noqa: BLE001
    ok("W08", False, "the matcher's rule: %r" % (e,))
# W09 -- the real pass on two copies (old code / new code): only tied number_differs scans move (needs the scan app's database)
try:
    d_o, d_n = DB + ".po", DB + ".pn"
    shutil.copyfile(DB, d_o); shutil.copyfile(DB, d_n)
    st = {}
    for d, path in ((OLD, d_o), (NEW, d_n)):
        load(d)
        PA = importlib.import_module("purchase_app")
        c = sqlite3.connect(path); c.row_factory = sqlite3.Row
        r = PA._rematch(c, "walk S1058")
        st[d] = None if r is None else {x[0]: (x[1], x[2]) for x in c.execute("SELECT asset_bill_id, why, likely_bill FROM purchase_scan_state")}
        c.close()
    os.remove(d_o); os.remove(d_n)
    if st[OLD] is None or st[NEW] is None:
        print("NOTE W09 skipped: the scan app's database is not reachable here")
    else:
        ties = {int(x[0]) for x in con.execute("SELECT asset_bill_id FROM order_scan_tie")}
        moved = {k: (st[OLD].get(k), st[NEW].get(k)) for k in set(st[OLD]) | set(st[NEW]) if st[OLD].get(k) != st[NEW].get(k)}
        for k, v in moved.items():
            print("CHANGE scan #%s: %s -> %s" % (k, v[0], v[1]))
        good = all(k in ties and v[0] and v[0][0] == "number_differs" and v[1] and v[1][0] == "no_bill_yet" and v[1][1] is None for k, v in moved.items())
        ok("W09", good, "the real pass: %d scan(s) moved, each a tied 'number differs' now waiting for Marg" % len(moved))
except Exception as e:                                            # noqa: BLE001
    ok("W09", False, "the real pass: %r" % (e,))
print("NOTE scans: %s" % ("the walk's stand-in for B-0374's day" if STAND else "the scan app's own"))
n, g = len(res), sum(1 for _c, v in res if v)
if CONTROL:
    reds = [c for c, v in res if not v and c in must_red]
    print("CONTROL: %d of %d went red as they must" % (len(reds), len(must_red)) if len(reds) == len(must_red) else "CONTROL: only %s of %s went red" % (reds, sorted(must_red)))
else:
    print("S1058 walk %d/%d" % (g, n))

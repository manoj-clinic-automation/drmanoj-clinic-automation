#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# walk_s1057.py · kit S1057_TRACKER_JUDGE · the order tracker's own judgement (K1a), proved on a COPY of the database.
#   python3 walk_s1057.py NEW_FINANCE_DIR COPY_DB --from OLD_FINANCE_DIR      -> last line "S1057 walk N/N"
#   python3 walk_s1057.py OLD_FINANCE_DIR COPY_DB --from OLD_FINANCE_DIR --control  -> "CONTROL: k of k went red as they must"
# Reads the copy only (its md5 is checked unchanged); a second copy beside it takes the C3 test rows. Prints every line it changed.
import datetime as dt, hashlib, importlib, json, os, shutil, sqlite3, sys

args = sys.argv[1:]
NEW, DB = args[0], args[1]
OLD = args[args.index("--from") + 1] if "--from" in args else None
CONTROL = "--control" in args
NOW = dt.datetime.now().replace(microsecond=0) if not os.environ.get("S1057_NOW") else dt.datetime.fromisoformat(os.environ["S1057_NOW"])
res, must_red = [], {"W01", "W11", "S01"}
HERE = os.path.dirname(os.path.abspath(__file__))           # the kit's own folder is never on the import path


def ok(code, cond, what):
    res.append((code, bool(cond)))
    print(("ok   " if cond else "RED  ") + code + " " + what)


def md5(p):
    return hashlib.md5(open(p, "rb").read()).hexdigest()


def load(d):
    for m in [m for m in list(sys.modules) if m.split(".")[0] in ("order_flow", "order_track", "order_judge", "order_sheet", "order_s778",
                                                                  "order_rules", "order_sheetcheck", "porders", "stock_figure", "stock_record",
                                                                  "purchase_app", "med_names", "provisional_s781")]:
        del sys.modules[m]
    sys.path[:] = [d] + [p for p in sys.path if p not in (NEW, OLD, HERE, "")]
    F = importlib.import_module("order_flow")
    return F


def stand_in(con):
    """No spine in reach (the VM): the engine's rate by 30 days of Marg sales; cover by the dealer's rule without the learnt rhythm."""
    import order_sheetcheck as SC, order_rules as OR
    def _p(con2, items, day):
        out = {}
        since = (day - dt.timedelta(days=30)).isoformat()
        for it in items:
            pk = con.execute("SELECT pack FROM stock_of_record WHERE item=?", (it,)).fetchone()
            pk = int(pk[0] or 1) if pk else 1
            r = con.execute("SELECT SUM(CASE WHEN is_return THEN -1 ELSE 1 END*(COALESCE(qty_strips,0)*?+COALESCE(qty_loose,0))) FROM mi_sale_line "
                            "WHERE item_name=? AND bill_date>=?", (pk, it, since)).fetchone()
            out[SC.norm(it)] = dict(rate_per_day=float(r[0] or 0) / 30.0)
        return out
    SC._pace = _p
    OR.cover_days = lambda con2, r, single_source, today=None: OR.cover_days_before_s644(con2, r, single_source)


def reading(F, con, stand=False):
    if stand:
        stand_in(con)
    G = F.groups(con, NOW, with_bills=False)
    rows = {}
    for g in ("late", "way", "arr", "gap", "done"):
        for r in G[g]:
            rows[r["id"]] = dict(g=g, vendor=r["vendor"], via=r.get("via"), lines={l["id"]: (l["item"], l["state"], l["how"]) for l in r["lines"]},
                                 missing=[l["item"] for l in r["missing"]])
    return G, rows


def spine_ok(con):
    try:
        import order_sheetcheck as SC
        p = SC._pace(con, ["PARACETAMOL"], NOW.date())
        return isinstance(p, dict)
    except Exception:                                             # noqa: BLE001
        return False


con = sqlite3.connect("file:%s?mode=ro" % DB, uri=True)
con.row_factory = sqlite3.Row
m0 = md5(DB)
Fo = load(OLD)
STAND = not spine_ok(con)
Gb, B = reading(Fo, con, STAND)
F = load(NEW)
try:
    J = importlib.import_module("order_judge")
    ok("W01", getattr(J, "KIT", "") == "S1057_TRACKER_JUDGE", "the judge module loads (S1057_TRACKER_JUDGE)")
except Exception as e:                                            # noqa: BLE001
    J = None
    ok("W01", False, "the judge module loads: %r" % (e,))
Ga, A = reading(F, con, STAND)
ok("W02", isinstance(Ga.get("counts"), dict), "groups() reads: before %s · after %s" % (
    {k: Gb["counts"][k] for k in ("late", "way", "arr", "gap", "done", "gap_meds", "team")}, {k: Ga["counts"][k] for k in ("late", "way", "arr", "gap", "done", "gap_meds", "team")}))
done_b = [i for i, r in B.items() if r["g"] == "done"]
ok("W03", all(A.get(i) == B[i] for i in done_b), "every one of the %d done orders unchanged" % len(done_b))
bad_t, worse, changed, judged = [], [], [], {}
for i in sorted(set(B) | set(A)):
    b, a = B.get(i), A.get(i)
    if not b or not a:
        bad_t.append("order %s appears/vanishes" % i)
        continue
    for lid, (item, st, how) in a["lines"].items():
        bs = b["lines"].get(lid)
        if bs == (item, st, how):
            continue
        changed.append("CHANGE o%s %s %s: %s %s -> %s %s (%s -> %s)" % (i, a["vendor"][:18], item, bs[1], bs[2] or "", st, how, b["g"], a["g"]))
        if bs[1] in ("short", "part", "oos") and st == "settled" and (how.startswith("came later, on bill") or how.startswith("came from ") or how.startswith("not needed now")):
            continue
        if st in ("awaiting", "open") and a["g"] in ("arr", "way", "late") and b["g"] == "gap":
            judged[i] = a["g"]
            continue
        if st in ("short", "part", "oos") and bs[1] not in ("short", "part", "oos", "open", "awaiting"):
            worse.append("o%s %s %s -> %s" % (i, item, bs[1], st))
        bad_t.append("o%s %s: %s -> %s" % (i, item, bs, (st, how)))
for c in changed:
    print(c)
ok("W04", not bad_t, "every changed line is an allowed move (%d changed)%s" % (len(changed), (": " + "; ".join(bad_t[:3])) if bad_t else ""))
ok("W05", not worse, "no line became short / part / out of stock")
ok("W06", Ga["counts"]["gap_meds"] <= Gb["counts"]["gap_meds"], "still-missing medicines %d -> %d" % (Gb["counts"]["gap_meds"], Ga["counts"]["gap_meds"]))
bad_via = [i for i, g in judged.items() if g in ("way", "late") and str(A[i].get("via")) != "whatsapp"]
ok("W07", not bad_via, "an order re-judged as not arrived is a WhatsApp order (rule 6): %d re-judged" % len([1 for g in judged.values() if g in ("way", "late")]))
ok("W08", md5(DB) == m0, "the copy is unchanged (read only)")
pages = []
for fn in ("owner_body", "rec_body", "dar_view", "needs_you_line"):
    try:
        out = getattr(F, fn)(con, NOW)
        pages.append(fn if out is not None else fn + ":None")
    except Exception as e:                                        # noqa: BLE001
        pages.append("%s:%r" % (fn, e))
ok("W09", all(":" not in p for p in pages), "the four readers draw: " + " · ".join(pages))
if J is not None:
    keep = J._bills
    J._bills = lambda c: (_ for _ in ()).throw(RuntimeError("walk: a fault"))
    _, A2 = reading(F, con, False)
    J._bills = keep
    ok("W10", A2 == B, "a fault inside the judge: the page reads exactly as before")
    s = dict(day="2026-11-20", sn="D1")
    bills = {"X": [("2026-11-20", "OWN", "D1", "D1"), ("2026-11-28", "O8", "D2", "D2")]}
    x1 = dict(bill="OWN"); J._close_by_bill(s, x1, bills, {"X"}, {}, 7)
    x2 = dict(bill=""); J._close_by_bill(s, x2, {"X": [("2026-11-27", "O7", "D2", "D2")]}, {"X"}, {}, 7)
    x3 = dict(bill=""); J._close_by_bill(s, x3, {"X": [("2026-11-19", "OLD", "D1", "D1")]}, {"X"}, {}, 7)
    ok("W12", "came_later" not in x1 and "came from" in x2.get("came_later", "") and "came_later" not in x3,
       "rules 1-3 by hand: its own bill never re-closes it · another dealer on day 7 closes, day 8 does not · an older bill never")
else:
    ok("W10", False, "a fault inside the judge (no judge)")
    ok("W12", False, "rules 1-3 by hand (no judge)")
# W11 -- C3: a lapsed '.CASH' sheet line is not a dealer
d2 = DB + ".c3"
shutil.copyfile(DB, d2)
c2 = sqlite3.connect(d2)
c2.row_factory = sqlite3.Row
cols = [r[1] for r in c2.execute("PRAGMA table_info(order_sheet_line)")]
try:
    import order_sheet as OS
    tdy = OS.today().isoformat()
    base = dict(c2.execute("SELECT * FROM order_sheet_line ORDER BY id DESC LIMIT 1").fetchone())
    for sup in (".CASH", "WALK DEALER S1057"):
        r = dict(base); r.pop("id", None)
        r.update(supplier=sup, supplier_norm=sup, state="lapsed", lapsed_at=tdy, line_date=tdy)
        for k in ("entry_no", "item_printed"):
            if k in r:
                r[k] = ("S1057 WALK %s" % sup) if k == "item_printed" else (int(c2.execute("SELECT COALESCE(MAX(entry_no),0) FROM order_sheet_line").fetchone()[0]) + 1
                                                                          if str(r[k]).lstrip("-").isdigit() else "S1057W%s" % sup)
        ks = [k for k in r if k in cols]
        c2.execute("INSERT INTO order_sheet_line (%s) VALUES (%s)" % (",".join(ks), ",".join("?" * len(ks))), [r[k] for k in ks])
    c2.commit()
    txt = " | ".join(x["text"] for x in OS.owner_lines(c2))
    ok("W11", "WALK DEALER S1057" in txt and ".CASH" not in txt, "C3: a lapsed '.CASH' line is no 'never placed' order; a dealer's still is")
except Exception as e:                                            # noqa: BLE001
    ok("W11", False, "C3: %r" % (e,))
finally:
    c2.close()
    os.remove(d2)
# the 02-Dec copy's own shape (S594 review) -- checked only when the copy holds it
def st(rows, oid, item):
    for _lid, (it, s, h) in (rows.get(oid) or {}).get("lines", {}).items():
        if it == item:
            return s, h
    return None, None
shape = st(B, 107, "XEPOD 200")[0] == "short" and st(B, 136, "DFO MR")[0] == "short"
if shape:
    closed = all((st(A, o, it)[1] or "").startswith("came later, on bill") for o, it in ((107, "XEPOD 200"), (107, "C2CALZ"), (120, "VINDON"), (42, "CALFLIP CQ")))
    ok("S01", closed and A[136]["g"] in ("way", "late") and A[140]["g"] == "arr" and st(A, 112, "DFO 4X GEL")[0] == "short",
       "the 02-Dec shape: XEPOD 200 + C2CALZ (bill 253), VINDON (4418), CALFLIP CQ (3780) came later; Gunina 30-Nov on the way; Mannat 30-Nov arrived, Marg will confirm; DFO 4X GEL still missing")
else:
    must_red.discard("S01")
    print("NOTE the 02-Dec shape checks skipped (the copy is a later day's)")
print("NOTE pace: %s" % ("the walk's stand-in (no spine in reach)" if STAND else "the engine's own rate (the spine)"))
print("NOTE still missing after: %s" % ", ".join("%s (o%s)" % (m, i) for i, r in A.items() if r["g"] == "gap" for m in r["missing"]))
n, g = len(res), sum(1 for _c, v in res if v)
if CONTROL:
    reds = [c for c, v in res if not v and c in must_red]
    print("CONTROL: %d of %d went red as they must" % (len(reds), len(must_red)) if len(reds) == len(must_red) else "CONTROL: only %s of %s went red" % (reds, sorted(must_red)))
else:
    print("S1057 walk %d/%d" % (g, n))

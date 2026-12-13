#!/usr/bin/env python3
# walk_s1255.py <layout dir> <finance.db COPY> -- S1255's walk on a COPY. "OK/FAIL name", then "WALK n/m", "FAILS k".
import os
import sqlite3
import sys

LAY, DB = sys.argv[1], sys.argv[2]
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p or ".") != _HERE]
sys.path.insert(0, LAY)
for extra in ["/root/shared", "/root/marg_ingest"] + os.environ.get("WALK_EXTRA_PATH", "").split(":"):
    if extra and os.path.isdir(extra):
        sys.path.insert(1, extra)
RES = []


def case(name, ok, why=""):
    RES.append(bool(ok))
    print(("OK %s" % name) if ok else ("FAIL %s: %s" % (name, why)))


import stock_watch as W                                         # noqa: E402

con = sqlite3.connect(DB)
con.execute("UPDATE stock_trace SET status='open', seen_by=NULL, seen_at=NULL WHERE id=37 AND item_norm='CROCAL'")   # the copy only: as it stood
paid = getattr(W, "_s1255_paid", None)
# E1 -- Shivaaz bill 4043 (02-Nov): 48 on the Marg match = 40 paid + 8 free; reception tapped 40 -> not short
a = dict(item="CROCAL", billed_qty=48, supplied=40, billed_bill_no="4043", billed_date="2026-11-02", pack_size=10, vendor="SHIVAAZ FORMULATIONS")
p = paid(con, [a])[0] if paid else a
case("E1_free_not_short", int(p["billed_qty"]) <= int(p["supplied"]), "billed %s vs tapped %s" % (p["billed_qty"], p["supplied"]))
# E2 -- a real short stays short: the same bill, 30 tapped
a2 = dict(a, supplied=30)
p2 = paid(con, [a2])[0] if paid else a2
case("E2_real_short_kept", int(p2["billed_qty"]) > int(p2["supplied"]) and int(p2["billed_qty"]) == 40, "billed %s vs tapped %s" % (p2["billed_qty"], p2["supplied"]))
# E3 -- the owner's tap-vs-bill lines: CROCAL bill 4043 (tap 40, bill 48) is no difference
con.execute("UPDATE purchase_order_line SET arrived_at='2099-01-01T00:00:00' WHERE item LIKE 'CROCAL%' AND billed_bill_no='4043'")   # among the newest 20
tv = W.tap_vs_bill_lines(con)
has = any(r["item"].upper().startswith("CROCAL") and r.get("bill_no") == "4043" for r in tv)
present_before = con.execute("SELECT 1 FROM purchase_order_line WHERE item LIKE 'CROCAL%' AND billed_bill_no='4043' AND billed_qty<>supplied").fetchone() is not None
case("E3_tap_vs_bill", present_before and not has, "row on the copy %s; listed %s" % (present_before, has))
# E4 -- Amir's list carries no 'ask the dealer' line
v = W.amir_view(con)
fx = [f["fix"] for f in (v.get("fixes") or [])] if isinstance(v, dict) else []
open37 = con.execute("SELECT 1 FROM stock_trace WHERE id=37 AND status IN ('open','seen')").fetchone() is not None
case("E4_no_poochhein_for_amir", bool(v.get("ok")) and open37 and not any("poochhein" in str(x) for x in fx), "ok %s, trace 37 open %s, fixes %s" % (v.get("ok"), open37, fx[:3]))
# E5 -- the data step closes trace 37 once
f = getattr(W, "s1255_close_crocal", None)
n1 = f(con, "walk") if f else 0
n2 = f(con, "walk") if f else 0
st = con.execute("SELECT status FROM stock_trace WHERE id=37").fetchone()
case("E5_crocal_closed_once", n1 == 1 and n2 == 0 and st and st[0] == "fixed", "first %s second %s status %s" % (n1, n2, st and st[0]))
# E6 -- switched off: as before (the dealer line back on Amir's list for an open trace)
con.execute("UPDATE stock_trace SET status='open' WHERE id=37")
offd = os.path.join(LAY, "_off")
os.makedirs(offd, exist_ok=True)
open(os.path.join(offd, "S1255_OFF"), "w").write("walk")
v2 = W.amir_view(con)
os.remove(os.path.join(offd, "S1255_OFF"))
case("E6_off_is_old", any("poochhein" in str(x.get("fix")) for x in (v2.get("fixes") or [])) and f is not None, "off list %s" % [x.get("fix") for x in (v2.get("fixes") or [])][:2])
con.close()
print("WALK %d/%d" % (sum(RES), len(RES)))
print("FAILS %d" % (len(RES) - sum(RES)))

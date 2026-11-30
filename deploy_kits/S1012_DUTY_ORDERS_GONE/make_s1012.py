#!/usr/bin/env python3
"""make_s1012.py -- S1012_DUTY_ORDERS_GONE (F-1686): the duty map's two late-order duties learn S958's ONE not-needed rule.
usage: python make_s1012.py <DUTY_MAP.json FROM> <DUTY_MAP.json TO>   (byte-for-byte: only the two due_sql strings, version, kit)
The floor's own piece (aaj_seed.REWRITE) is NOT touched: the not-needed lines are read by a NEW CTE 'LN' placed after S, which
reads main.purchase_order_line itself (the floor stays on the orders, CTE o). And S628's rule (F-991, the same gap found on the
copy): a line that came on another dealer's bill is 'came' and makes its order arrived. S958's rule (order_track.gone): a line is no longer
awaited when order_s778_na holds an 'asked'/'stop'/'came' row (not cleared) or order_d1053_later holds a row, kind late/oline,
ref '<x>:<line id>'; a carry when its own id is so named (kind carry) or its from_line is a gone line."""
import json, sys
SRC, DST = sys.argv[1:3]
raw = open(SRC, encoding="utf-8").read()
m = json.loads(raw)

def gone_line(x):
    ref = "CAST(trim(substr(g.ref, instr(g.ref, ':') + 1)) AS INTEGER)"
    return ("(EXISTS (SELECT 1 FROM order_s778_na g WHERE g.kind IN ('late','oline') AND g.status IN ('asked','stop','came') AND g.cleared_at IS NULL "
            "AND instr(g.ref, ':') > 0 AND %s = %s) OR EXISTS (SELECT 1 FROM order_d1053_later g WHERE g.kind IN ('late','oline') "
            "AND instr(g.ref, ':') > 0 AND %s = %s))" % (ref, x, ref, x))

def gone_carry(x):
    ok = "trim(g.ref) <> '' AND trim(g.ref) NOT GLOB '*[^0-9]*' AND CAST(trim(g.ref) AS INTEGER) = %s" % x
    return ("(EXISTS (SELECT 1 FROM order_s778_na g WHERE g.kind = 'carry' AND g.status IN ('asked','stop','came') AND g.cleared_at IS NULL AND %s) "
            "OR EXISTS (SELECT 1 FROM order_d1053_later g WHERE g.kind = 'carry' AND %s))" % (ok, ok))

LN = (", LN AS (SELECT l.order_id AS oid, l.packs AS packs, l.supplied AS supplied, COALESCE(l.missing,0) AS miss, "
      "(l.billed_qty IS NOT NULL AND COALESCE(l.billed_bill_no,'') <> '') AS billed, "
      "((l.supplied IS NOT NULL OR COALESCE(l.missing,0) = 1) AND COALESCE(l.arrived_by,'') <> 'marg') AS tapped, "
      "(trim(COALESCE(l.other_bill_no,'')) <> '') AS other "
      "FROM main.purchase_order_line l WHERE l.order_id IN (SELECT id FROM o) AND NOT " + gone_line("l.id") + ")")
# S628 (F-991): a line that came on ANOTHER dealer's bill is 'came' (never open), and it makes the order arrived (in Marg)
FINAL_OLD = ("EXISTS (SELECT 1 FROM L WHERE L.oid = S.id AND NOT L.billed AND ((L.tapped AND L.miss = 0 AND COALESCE(L.supplied,0) < L.packs) "
             "OR (NOT L.tapped AND (S.tap OR NOT S.arr))))")
FINAL_NEW = ("EXISTS (SELECT 1 FROM LN L WHERE L.oid = S.id AND NOT L.billed AND NOT L.other AND ((L.tapped AND L.miss = 0 AND COALESCE(L.supplied,0) < L.packs) "
             "OR (NOT L.tapped AND (S.tap OR NOT (S.arr OR EXISTS (SELECT 1 FROM main.purchase_order_line x WHERE x.order_id = S.id "
             "AND trim(COALESCE(x.other_bill_no,'')) <> ''))))))")
CAR_OLD = "car(n, since) AS (SELECT COUNT(*), MIN(substr(at,1,10)) FROM order_carry WHERE done_at IS NULL AND dropped_at IS NULL)"
CAR_NEW = ("car(n, since) AS (SELECT COUNT(*), MIN(substr(c.at,1,10)) FROM order_carry c WHERE c.done_at IS NULL AND c.dropped_at IS NULL "
           "AND NOT " + gone_carry("c.id") + " AND NOT (COALESCE(c.from_line_id, 0) <> 0 AND " + gone_line("c.from_line_id") + "))")

def one(s, before):
    assert s.count(before) == 1, before[:60]
    return s

done = []
for du in m["duties"]:
    if du.get("id") == "reception.order_arrival":
        s = du["due_sql"]
        a = ") SELECT COUNT(*) AS n, MIN(S.d0) AS since FROM S JOIN due"
        one(s, a); one(s, FINAL_OLD)
        s = s.replace(a, ")" + LN + " SELECT COUNT(*) AS n, MIN(S.d0) AS since FROM S JOIN due").replace(FINAL_OLD, FINAL_NEW)
        du["due_sql"] = s; done.append(du["id"])
    elif du.get("id") == "shavez.order_followup":
        s = du["due_sql"]
        a = " AS arr FROM o), late(n, since) AS"
        one(s, a); one(s, FINAL_OLD); one(s, CAR_OLD)
        s = s.replace(a, " AS arr FROM o)" + LN + ", late(n, since) AS").replace(FINAL_OLD, FINAL_NEW).replace(CAR_OLD, CAR_NEW)
        du["due_sql"] = s; done.append(du["id"])
assert sorted(done) == ["reception.order_arrival", "shavez.order_followup"], done
old_v = m["version"]
m["version"] = old_v + 1
m["kit"] = "S1012_DUTY_ORDERS_GONE"
# keep the file's own layout: re-dump with the same indent the FROM uses
indent = 2 if raw.startswith("{\n  ") else (1 if raw.startswith("{\n ") else None)
out = json.dumps(m, ensure_ascii=False, indent=indent)
if raw.endswith("\n"):
    out += "\n"
open(DST, "w", encoding="utf-8").write(out)
print("made: version %d -> %d, kit S1012_DUTY_ORDERS_GONE, duties %s" % (old_v, m["version"], ", ".join(done)))

#!/usr/bin/env python3
# compare_s1122.py -- kit S1122: the live version beside this kit on the same real data (copies). Allowed: a NEGATIVE Marg entry leaving
# row 4 / the 'for you' list; a no-scan bill moving from row 4 to row 2 as a bill-number typo (and onto Amir's list as kind 'number');
# a return slip taking a Marg return whose separate 'marg' entry then goes, the item names equal once spacing is folded. Anything else ->
# exit 1 (the installer stops). args: OLD.json NEW.json DB
import json, re, sqlite3, sys
O, N = json.load(open(sys.argv[1])), json.load(open(sys.argv[2]))
con = sqlite3.connect("file:%s?mode=ro" % sys.argv[3], uri=True)
neg = lambda b: (con.execute("SELECT amount_p FROM purchase_bill WHERE id=?", (b,)).fetchone() or [0])[0] < 0   # noqa: E731
fold = lambda s: re.sub(r"[^0-9a-z]", "", str(s or "").lower())                                                 # noqa: E731
bad, seen = [], {"neg": 0, "typo": 0, "slip": 0}
for m in sorted(set(O["months"]) | set(N["months"])):
    o, n = O["months"].get(m), N["months"].get(m)
    if o is None or n is None:
        bad.append("%s: read on one side only" % m); continue
    typo = set(n["typo"])
    for b in set(o["rec"]) - set(n["rec"]):
        if neg(b):
            seen["neg"] += 1
        elif b in typo:
            seen["typo"] += 1
        else:
            bad.append("%s: bill %d left row 4" % (m, b))
    for b in set(n["rec"]) - set(o["rec"]):
        bad.append("%s: bill %d came to row 4" % (m, b))
    for b in set(o["you"]) ^ set(n["you"]):
        if not (b in o["you"] and neg(b)):
            bad.append("%s: bill %d moved on 'for you'" % (m, b))
    for b in set(o["amir"]) ^ set(n["amir"]):
        if not (b in n["amir"] and b in typo and b in o["rec"]):
            bad.append("%s: bill %d moved on row 2" % (m, b))
    if o["confirm"] != n["confirm"]:
        bad.append("%s: row 3 changed" % m)
op = {p[0]: p for p in O["pend"]}; np_ = {p[0]: p for p in N["pend"]}
for k in sorted(set(op) | set(np_)):
    a, b = op.get(k), np_.get(k)
    if a == b:
        continue
    if a and b and k.startswith("own:") and a[1] is None and b[1] is not None:
        gone = [p for p in O["pend"] if p[0].startswith("mret:") and p[1] == b[1] and p[0] not in np_]
        lines = [r[0] for r in con.execute("SELECT l.item FROM purchase_line l JOIN purchase_bill x ON x.supplier_norm=l.supplier_norm "
                                          "AND lower(trim(x.bill_no))=lower(trim(l.bill_no)) AND x.bill_date=l.bill_date WHERE x.id=?", (b[1],))]
        if gone and any(fold(i) == fold(b[3]) for i in lines):
            seen["slip"] += 1; continue
        bad.append("pending %s took Marg return %s unexplained" % (k, b[1])); continue
    if a and not b and k.startswith("mret:") and any(p[1] == a[1] and p[0].startswith("own:") for p in N["pend"]):
        continue
    bad.append("pending %s: %s -> %s" % (k, a, b))
of = {tuple(x) for x in O["fixes"]}; nf = {tuple(x) for x in N["fixes"]}
for x in of ^ nf:
    if not (x in nf and x[1] == "number"):
        bad.append("Amir's list %s %s" % ("+" if x in nf else "-", x))
if len(N.get("err") or []) > len(O.get("err") or []):
    bad.append("errors: %s" % (N["err"][:2],))
print("      side by side: negative entries off row 4 %d . number typos to Amir %d . slips taking their Marg return %d . unexplained %d"
      % (seen["neg"], seen["typo"], seen["slip"], len(bad)))
for x in bad[:10]:
    print("        UNEXPLAINED %s" % x)
print("COMPARE %s" % ("CLEAN" if not bad else "UNEXPLAINED %d" % len(bad)))
sys.exit(0 if not bad else 1)

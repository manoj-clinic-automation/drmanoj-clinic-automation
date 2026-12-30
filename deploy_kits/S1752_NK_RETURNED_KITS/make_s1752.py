#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_s1752.py LIVE_DIR OUT_DIR -- anchored edits of the live files; each anchor exactly once, each file at its pin."""
import hashlib
import os
import sys

SRC, OUT = sys.argv[1:3]
PINS = {"lab_expense.py": "2aaa4abdb7bf7523dba16b2dc7d184d6", "lab_test_costs.py": "d78bb6f7ec5a22871006cc63d897bb64"}
EDITS = {
    "lab_expense.py": [
        ('KIT = "S1748_NK_OUTSIDE_LABS"\n', 'KIT = "S1752_NK_RETURNED_KITS"\n'),
        ('A MONTH THAT IS NOT COMPLETE IS SAID (basis \'part\')',
         'GOODS RETURNED WITH NO CHANGED BILL (S1752; his word 20:29, 30-Dec-2026, on Gaurav 2217): a row of lab_expense_entry, kind \'return\', names the bill, its total and\n'
         'what went back. It is taken off the reagents of the bill\'s month and said beside the supplier, with the bill\'s own total. It ends by itself, so that nothing is taken\n'
         'off twice: when a credit note is joined to the bill, when the bill\'s amount is changed, or when a later paper with the same number comes (the later one counts).\n'
         'A MONTH THAT IS NOT COMPLETE IS SAID (basis \'part\')'),
        ('"SELECT b.id, b.vendor, b.total_amount, COALESCE(b.doc_kind,\'bill\') dk,', '"SELECT b.id, b.vendor, b.bill_no, b.total_amount, COALESCE(b.doc_kind,\'bill\') dk,'),
        ('        x = dict(id=r["id"], ym=r["ym"], vendor=who(r["vendor"]), kind=k, p=', '        x = dict(id=r["id"], ym=r["ym"], vendor=who(r["vendor"]), no=str(r["bill_no"] or "").strip(), kind=k, p='),
        ('            out.append(dict(id=r["id"], ym=r["ym"], vendor=who(r["vendor"]), kind=kind_of(r["vendor"], items.get(r["hid"], []))[0],',
         '            out.append(dict(id=r["id"], against=r["hid"], ym=r["ym"], vendor=who(r["vendor"]), kind=kind_of(r["vendor"], items.get(r["hid"], []))[0],'),
        ('def regular(B):\n', '''def returned(con, B):
    """What went back to a supplier who gave no changed bill: [{ym, vendor, p (to take off), said}]."""
    try:
        rows = con.execute("SELECT what, amount_p FROM lab_expense_entry WHERE kind='return' AND gone_at IS NULL ORDER BY id").fetchall()
    except sqlite3.OperationalError:
        return []
    out = []
    for what, p in rows:
        j = json.loads(what)
        b = next((x for x in B if x["id"] == j["bill"]), None)
        if b is None or b["kind"] != "reag" or any(x.get("against") == j["bill"] for x in B):
            continue                                                       # the paper is gone, or its credit note is in
        new = [x for x in B if x["id"] > b["id"] and x["vendor"] == b["vendor"] and x.get("no") == b["no"] and x["p"]]
        if new:                                                            # the changed bill came: it counts, the first one does not
            out.append(dict(ym=b["ym"], vendor=b["vendor"], p=b["p"], said="bill %s: the later paper with this number counts, not the first of %s" % (b["no"], F._rs(b["p"]))))
        elif b["p"] == j["total_p"]:
            out.append(dict(ym=b["ym"], vendor=b["vendor"], p=int(p), said="bill %s of %s less %s: %s" % (b["no"], F._rs(b["p"]), F._rs(p), j["said"])))
    return out


def regular(B):
'''),
        ('    said, miss, run, done = [" · ".join("%s %s" % (v, F._rs(p)) for v, p in sorted(by.items()))] if by else [],',
         '    back = [x for x in returned(R.con, B) if x["ym"] == m]                 # S1752\n'
         '    for x in back:\n'
         '        by[x["vendor"]] = by.get(x["vendor"], 0) - x["p"]\n'
         '    net = tot("reag") - sum(x["p"] for x in back)\n'
         '    said, miss, run, done = [" · ".join("%s %s%s" % (v, F._rs(p), "".join(" (%s)" % x["said"] for x in back if x["vendor"] == v)) for v, p in sorted(by.items()))] if by else [],'),
        ('        basis, amount = "feed", tot("reag")\n        said.append("you marked', '        basis, amount = "feed", net\n        said.append("you marked'),
        ('        basis, amount = "part" if miss or run else "feed", tot("reag")\n', '        basis, amount = "part" if miss or run else "feed", net\n'),
    ],
    "lab_test_costs.py": [
        ('KIT = "S1722_LAB_COST_LIST"\n', 'KIT = "S1752_NK_RETURNED_KITS"\n'),
        ('The bills are the Scan App\'s (assets.db: bills, bill_items, lane lab_purchase), opened read-only.',
         'The bills are the Scan App\'s (assets.db: bills, bill_items, lane lab_purchase), opened read-only; a page joined to a bill is read as part of it (S1752).'),
        ('    (r"TYPH(OID|IDOT)", "lm:G08S02T23", None),', '    (r"TYPHOID CARD IG", "lm:G08S02T23", 1), (r"TYPH(OID|IDOT)", "lm:G08S02T23", None),'),
        ('RETURNED = {"2217": re.compile(r"FINOVA", re.I)}', 'RETURNED = {"2217": re.compile(r"(TSH|B\\s*-?12|HBA1C)\\b.*FINOVA", re.I)}'),
        ('FROM bills b JOIN bill_items i ON i.bill_id=b.id "\n', 'FROM bills b JOIN bills p ON p.id=b.id OR p.page_of=b.id JOIN bill_items i ON i.bill_id=p.id "\n'),
        ('''"WHERE b.lane='lab_purchase' AND COALESCE(b.status,'')<>'rejected' AND b.dup_of IS NULL AND b.bill_date IS NOT NULL ORDER''',
         '''"WHERE b.lane='lab_purchase' AND COALESCE(b.status,'')<>'rejected' AND b.dup_of IS NULL AND b.page_of IS NULL AND b.bill_date IS NOT NULL ORDER'''),
    ],
}
for f, es in EDITS.items():
    s = open(os.path.join(SRC, f), encoding="utf-8", newline="").read()
    h = hashlib.md5(s.encode("utf-8")).hexdigest()
    if h != PINS[f]:
        sys.exit("STOP %s is at %s, not at its pin" % (f, h))
    for a, b in es:
        if s.count(a) != 1:
            sys.exit("STOP %s: an anchor occurs %d times: %r" % (f, s.count(a), a[:90]))
        s = s.replace(a, b)
    compile(s, f, "exec")
    open(os.path.join(OUT, f), "w", encoding="utf-8", newline="").write(s)
    print(f, hashlib.md5(s.encode("utf-8")).hexdigest())
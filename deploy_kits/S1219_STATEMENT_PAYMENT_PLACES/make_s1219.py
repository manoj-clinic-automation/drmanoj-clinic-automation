#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_s1219.py -- builds the S1219 supplier_statement.py from the LIVE S1218 bytes (a65baa9a) by exact, counted edits.
    python3 make_s1219.py <live supplier_statement.py> <out>"""
import hashlib, sys

SRC, OUT = sys.argv[1], sys.argv[2]
FROM = "a65baa9ae8cdf8728a524b467abfd5ff"
raw = open(SRC, "rb").read()
if hashlib.md5(raw).hexdigest() != FROM:
    sys.exit("REFUSED: %s is not a65baa9a" % SRC)
t = raw.decode("utf-8")
EDITS = []


def ed(old, new, n=1):
    EDITS.append((old, new, n))


# E1 -- the S1219 note at the head of the module
ed('''import datetime
import json
import re
import sqlite3
import sys
''', '''# S1219_STATEMENT_PAYMENT_PLACES (the Scan App, S675, 11-Dec-2026; his words 20:48-20:53 11-Dec, D1363; F-2109, F-2110, F-2111):
#   (1) the statement's payment IS the paper's payment: written through the sorting desk's own Save (paid by Dr MK -> the paper
#       filed once under My expense - Dr MK, as a bill, with its 'Paid?'), or the desk's record_payment (paid by the Clinic);
#       stmt_pay keeps only a pointer (paper_payment_id) and the account -- one record of the money (A-D275).
#   (2) his own pages only: each line's place = the machine's place; Replaced = R&M of that place, Added = new equipment of it;
#       the four totals on the statement (the accountants see the paper and its payment only, D1363).
#   (3) '+ another machine' asks the place (Clinic / NK Pathology / Sanjeevni / Home), never defaulted (F-2111).
#   (4) no battery place is made where batteries.auto_places makes one from the machine's name (F-2110).
#   (5) the supplier's ledger: /statements/supplier/<sid> -- every paper of the supplier, each payment, the balance; linked from
#       the statement, Supplier statements, Computers and the supplier's vendor page (re-bound at load, no edit).
#   heal_s1219(db): the data step (installer, once, guarded; a second run changes nothing).
import datetime
import json
import re
import sqlite3
import sys
''')

# E2 -- the version of this kit
ed('''VERSION = "S1218"
''', '''VERSION = "S1218"
VERSION_S1219 = "S1219"
''')

# E3 -- the places (D1363, F-2111): the word he sees -> the register's entity
ed('''WARRANTY_CHOICES = (0, 6, 12, 24)
''', '''WARRANTY_CHOICES = (0, 6, 12, 24)
SANJEEVNI = "Sanjeevni Medicos"
PLACES = (("clinic", "Clinic", CLINIC), ("nk", "NK Pathology", NK), ("sanj", "Sanjeevni", SANJEEVNI), ("home", "Home", "Personal"))
PLACE_ENT = {k: e for k, _w, e in PLACES}
ENT_WORD = {e: w for _k, w, e in PLACES}
''')

# E4 -- ensure: stmt_pay gains the pointer to the paper's payment (additive)
ed('''    for d in DDL:
        try:
            db.execute(d)
        except sqlite3.OperationalError as ex:
            if "already exists" not in str(ex).lower():
                raise
    db.commit()
''', '''    for d in DDL:
        try:
            db.execute(d)
        except sqlite3.OperationalError as ex:
            if "already exists" not in str(ex).lower():
                raise
    try:                                                              # S1219: the paper's payment (S560 paper_payment) it points at
        db.execute("ALTER TABLE stmt_pay ADD COLUMN paper_payment_id INTEGER")
    except sqlite3.OperationalError as ex:
        if "duplicate column" not in str(ex).lower():
            raise
    db.commit()
''')

# E5 -- F-2110: no UPS place where auto_places makes one
ed('''    if kind == "UPS" and mode == "added":                             # a new UPS: its battery place appears on the Batteries page
''', '''    if kind == "UPS" and mode == "added" and not auto_will(db, a):    # a new UPS: its battery place (S1219 F-2110: not where auto_places makes one)
''')

# E6 -- F-2111: '+ another machine' asks the place
ed('''            uid = g.user["id"] if hasattr(g, "user") and g.user else None
            _mid, aid = add_machine(db, nm, grp, CLINIC, nm, 500, who=_who(), uid=uid)
''', '''            uid = g.user["id"] if hasattr(g, "user") and g.user else None
            ent = PLACE_ENT.get((f.get("new_place") or "").strip())          # S1219 F-2111: asked, never defaulted
            if not ent:
                raise Refused("Tap where the new machine is: Clinic, NK Pathology, Sanjeevni or Home.")
            ensure_entity(db, ent)
            _mid, aid = add_machine(db, nm, grp, ent, nm, 500, who=_who(), uid=uid)
''')

# E7 -- record_pay: the paper's payment first, then the pointer
ed('''        p = db.execute("SELECT * FROM stmt_pay WHERE stmt_id=? AND voided_at=''", (sid,)).fetchone()
        if p is not None:
            raise Refused("Already paid on %s (%s%s) -- recorded once." % (dmy(p["day"]), p["mode"], (" " + p["cheque_no"]) if p["cheque_no"] else ""))
        db.execute("INSERT INTO stmt_pay(stmt_id, mode, day, cheque_no, account, amount, paid_by, by_whom, at) VALUES(?,?,?,?,?,?,?,?,?)",
                   (sid, mode, d.isoformat(), chq if mode == "cheque" else "", acct, amt, by, _who(), _now()))
''', '''        p = db.execute("SELECT * FROM stmt_pay WHERE stmt_id=? AND voided_at=''", (sid,)).fetchone()
        if p is not None and _pp_id(p) and _pp(db, _pp_id(p)) is None:    # S1219: its payment was removed on the desk -- the pointer goes
            db.execute("UPDATE stmt_pay SET voided_at=?, voided_by=? WHERE id=?", (_now(), "S1219 (the paper's payment was removed)", p["id"]))
            p = None
        if p is not None:
            raise Refused("Already paid on %s (%s%s) -- recorded once." % (dmy(p["day"]), p["mode"], (" " + p["cheque_no"]) if p["cheque_no"] else ""))
        ppid = paper_pay(db, _paper(db, s["bill_id"], s["bill_created_at"]), mode, d, amt, chq if mode == "cheque" else "", acct, by)
        db.execute("INSERT INTO stmt_pay(stmt_id, mode, day, cheque_no, account, amount, paid_by, by_whom, at, paper_payment_id) VALUES(?,?,?,?,?,?,?,?,?,?)",
                   (sid, mode, d.isoformat(), chq if mode == "cheque" else "", acct, amt, by, _who(), _now(), ppid))
''')

# E8 -- void_pay: the paper's payment is removed with it (voided, kept)
ed('''    db.execute("UPDATE stmt_pay SET voided_at=?, voided_by=? WHERE id=?", (_now(), _who(), p["id"]))
    _audit(db, "s1218_pay_removed", {"stmt": sid, "pay": p["id"]})
''', '''    db.execute("UPDATE stmt_pay SET voided_at=?, voided_by=? WHERE id=?", (_now(), _who(), p["id"]))
    pp = _pp(db, _pp_id(p))                                           # S1219: the paper's own payment goes with it (voided, kept)
    sd = sys.modules.get("sorting_desk")
    if pp is not None and sd is not None:
        s = db.execute("SELECT * FROM stmt_paper WHERE id=?", (sid,)).fetchone()
        b = _paper(db, s["bill_id"], s["bill_created_at"]) if s is not None else None
        if b is not None:
            sd._s560_void_own(db, pp, b, "removed on the statement page")
            sd._s560_void_allocs(db, pp["id"])
    _audit(db, "s1218_pay_removed", {"stmt": sid, "pay": p["id"]})
''')

# E9 -- where_words: the machine's place
ed('''        under = ("old %s out %s" % (kind, dmy(x["day"]))) if x["mode"] == "replaced" else "nothing put out"
    else:''', '''        under = ("old %s out %s" % (kind, dmy(x["day"]))) if x["mode"] == "replaced" else "nothing put out"
        place = place_of(db, x)
    else:''')
ed('''        under = ("the old set out %s" % dmy(x["day"])) if x["mode"] == "replaced" else "the first battery recorded here"
    return {"name": name, "href": href, "mode": "replaced" if x["mode"] == "replaced" else "added (new)", "under": under, "id": x["id"]}
''', '''        under = ("the old set out %s" % dmy(x["day"])) if x["mode"] == "replaced" else "the first battery recorded here"
        place = place_of(db, x)
    return {"name": name, "href": href, "mode": "replaced" if x["mode"] == "replaced" else "added (new)", "under": under, "id": x["id"],
            "place": place}
''')

# E10 -- stmt_view: the payment read through the paper; the closing line; the places; the filing
ed('''    pay = db.execute("SELECT * FROM stmt_pay WHERE stmt_id=? AND voided_at=''", (s["id"],)).fetchone()
    return {"s": s, "stamp": b["stamp_no"] or ("#%d" % b["id"]), "paper_href": _href(b["id"]), "rows": rows, "n_bill": n_bill,
            "n_items": n_bill, "n_inv": len(vchs), "n_done": n_done, "n_left": n_bill - n_done, "n_join": n_join, "total": inr(bill_total),
            "pay": None if pay is None else {"day": dmy(pay["day"]), "mode": pay["mode"], "cheque_no": pay["cheque_no"], "account": pay["account"],
                                              "amount": inr(pay["amount"]), "paid_by": pay["paid_by"]},
            "months_choices": WARRANTY_CHOICES}
''', '''    pv = pay_view(db, s, b)                                           # S1219: the paper's payment (paper_payment), the statement follows it
    return {"s": s, "stamp": b["stamp_no"] or ("#%d" % b["id"]), "paper_href": _href(b["id"]), "rows": rows, "n_bill": n_bill,
            "n_items": n_bill, "n_inv": len(vchs), "n_done": n_done, "n_left": n_bill - n_done, "n_join": n_join, "total": inr(bill_total),
            "pay": pv, "closing": closing_word(db, b, pv), "places": place_totals(db, s), "filed": filed_word(b),
            "ledger_href": _ledger_href(s), "months_choices": WARRANTY_CHOICES}
''')

# E11 -- STMT_TPL: the ledger link, the filing, the place of each line, the closing line, the four totals (his only)
ed('''<p class=m style="margin:0 0 4px"><a href="{{url_for('s1218_statements')}}">‹ Supplier statements</a> · <a href="{{v.paper_href}}">the paper {{v.stamp}}</a></p>''',
   '''<p class=m style="margin:0 0 4px"><a href="{{url_for('s1218_statements')}}">‹ Supplier statements</a> · <a href="{{v.paper_href}}">the paper {{v.stamp}}</a>{% if v.ledger_href %} · <a href="{{v.ledger_href}}">{{v.s['vendor']}} — every paper and payment ›</a>{% endif %}</p>''')
ed('''<div class=m style="color:#1E5A45">{{v.pay.mode}}{% if v.pay.cheque_no %} {{v.pay.cheque_no}}{% endif %} · Rs {{v.pay.amount}} · {{v.pay.paid_by}} · <a href="{{url_for('s1218_pay', sid=v.s['id'])}}">see</a></div></div>''',
   '''<div class=m style="color:#1E5A45">{{v.pay.mode}}{% if v.pay.cheque_no %} {{v.pay.cheque_no}}{% endif %}{% if v.pay.account %} · {{v.pay.account}}{% endif %} · Rs {{v.pay.amount}} · {{v.pay.paid_by}} · <a href="{{url_for('s1218_pay', sid=v.s['id'])}}">see</a>{% if v.filed %}<div>{{v.filed}}</div>{% endif %}</div></div>''')
ed('''<td>{% if r.where %}{% if r.where.href %}<a href="{{r.where.href}}" style="color:#1E5A45;font-weight:600">{{r.where.name}}</a>{% else %}<b style="color:#1E5A45">{{r.where.name}}</b>{% endif %} · {{r.where.mode}}''',
   '''<td>{% if r.where %}{% if r.where.href %}<a href="{{r.where.href}}" style="color:#1E5A45;font-weight:600">{{r.where.name}}</a>{% else %}<b style="color:#1E5A45">{{r.where.name}}</b>{% endif %} · {{r.where.mode}}{% if is_owner and r.where.place %} · <span class=m>{{r.where.place}}</span>{% endif %}''')
ed('''<tr style="font-weight:700"><td colspan=3>Closing balance — due to {{v.s['vendor']}}</td><td class=n>Dr {{v.total}}</td><td colspan=3 class=m style="font-weight:400">{{v.n_inv}} bills = Rs {{v.total}}</td></tr>''',
   '''{% if v.closing %}<tr style="font-weight:700;color:#1E5A45"><td colspan=3>{{v.closing}}</td><td class=n>Rs {{v.total}}</td><td colspan=3 class=m style="font-weight:400">{{v.n_inv}} bills = Rs {{v.total}}</td></tr>
{% else %}<tr style="font-weight:700"><td colspan=3>Closing balance — due to {{v.s['vendor']}}</td><td class=n>Dr {{v.total}}</td><td colspan=3 class=m style="font-weight:400">{{v.n_inv}} bills = Rs {{v.total}}</td></tr>{% endif %}''')
ed('''<p class=m style="margin:10px 0 0">Dates and bill numbers come from the statement — never typed; a bill of theirs, when scanned, joins its line by bill no. and its date wins. The warranty goes on the Renewals list (a UPS battery: BL Computers' 1 year).</p></div>
</div>"""''', '''<p class=m style="margin:10px 0 0">Dates and bill numbers come from the statement — never typed; a bill of theirs, when scanned, joins its line by bill no. and its date wins. The warranty goes on the Renewals list (a UPS battery: BL Computers' 1 year).</p></div>
{% if is_owner and v.places %}<div class=box id=s1219places><div style="font-weight:700;margin:0 0 6px">Where the money went — your view only</div>
<div style="display:flex;flex-wrap:wrap;gap:8px 18px">{% for p in v.places %}<div><span class=m>{{p.word}}</span> <b>Rs {{p.amount}}</b></div>{% endfor %}</div>
<p class=m style="margin:8px 0 0">Replaced = repair &amp; maintenance of that machine's place · Added = new equipment of that place. The accountants see only the paper and its payment.</p></div>{% endif %}
</div>"""''')

# E12 -- ALLOT_TPL: the place of a new machine, asked (no default)
ed('''<select name=new_grp style="height:40px">{% for k, w in group_word %}<option value="{{k}}">{{w}}</option>{% endfor %}</select></div>''',
   '''<select name=new_grp style="height:40px">{% for k, w in group_word %}<option value="{{k}}">{{w}}</option>{% endfor %}</select></div>
<div id=s1219place style="margin:8px 0 0;display:flex;gap:6px 14px;flex-wrap:wrap" class=m>Where is it?{% for k, w, _e in places %} <label style="margin:0"><input type=radio name=new_place value="{{k}}"> {{w}}</label>{% endfor %}</div>''')
ed('''                   group_word=GROUP_WORD, day=dmy(eff_day(l, joins(db, s))), amount=inr(l["amount"]), msg=msg,''',
   '''                   group_word=GROUP_WORD, places=PLACES, day=dmy(eff_day(l, joins(db, s))), amount=inr(l["amount"]), msg=msg,''')

# E13 -- LIST_TPL / COMP_TPL: the ledger links
ed('''{% for r in rows %}<tr><td><a href="{{url_for('s1218_stmt', sid=r.id)}}">{{r.vendor}}</a></td>''',
   '''{% for r in rows %}<tr><td><a href="{{url_for('s1218_stmt', sid=r.id)}}">{{r.vendor}}</a><div class=m><a href="{{url_for('s1219_ledger', sid=r.id)}}">every paper and payment ›</a></div></td>''')
ed('''<p class=m>Each machine's page shows what came in, what went out, when, and from which bill. The details of each PC (model, Windows) come next.</p>''',
   '''{% for w in ledgers %}<p class=m style="margin:0 0 6px"><a href="{{w.href}}">{{w.vendor}} — every paper and payment ›</a></p>{% endfor %}
<p class=m>Each machine's page shows what came in, what went out, when, and from which bill. The details of each PC (model, Windows) come next.</p>''')
ed('''    return AR.page(COMP_TPL, groups=groups, waiting=waiting, flow=AR._flow("Computers", url_for("dashboard")))''',
   '''    ledgers = [{"vendor": s["vendor"], "href": url_for("s1219_ledger", sid=s["id"])} for s, _b in statements(db)]
    return AR.page(COMP_TPL, groups=groups, waiting=waiting, ledgers=ledgers, flow=AR._flow("Computers", url_for("dashboard")))''')

# E14 -- the mount: the ledger page and the vendor page's link
ed('''    ar.app.add_url_rule("/statements/<int:sid>/pay", "s1218_pay", gate(page_pay), methods=["GET", "POST"])
''', '''    ar.app.add_url_rule("/statements/<int:sid>/pay", "s1218_pay", gate(page_pay), methods=["GET", "POST"])
    ar.app.add_url_rule("/statements/supplier/<int:sid>", "s1219_ledger", gate(page_ledger))          # S1219: the supplier's ledger
    vv = ar.app.view_functions.get("vendor_view")
    if vv is not None and "vendor_view" not in OLD:                   # S1219: the vendor page carries the ledger link (re-bound, no edit)
        OLD["vendor_view"] = vv
        ar.app.view_functions["vendor_view"] = vendor_view
''')

# E15 -- the new S1219 functions, before the re-bound pieces
ed('''# ---------------------------------------------------------------------------------------------- the re-bound pieces
''', open(sys.argv[3] if len(sys.argv) > 3 else "s1219_block.py", encoding="utf-8").read() + '''
# ---------------------------------------------------------------------------------------------- the re-bound pieces
''')

for old, new, n in EDITS:
    c = t.count(old)
    if c != n:
        sys.exit("REFUSED: an anchor is found %d times (expected %d): %r" % (c, n, old[:90]))
    t = t.replace(old, new)
open(OUT, "w", encoding="utf-8").write(t)
print("BUILT %s: %d edits, md5 %s" % (OUT, len(EDITS), hashlib.md5(t.encode("utf-8")).hexdigest()))

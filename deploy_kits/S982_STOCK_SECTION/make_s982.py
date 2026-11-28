#!/usr/bin/env python3
"""make_s982.py -- builds S982_STOCK_SECTION's TO files from the live FROM bytes. Every anchor must occur EXACTLY once.
usage: python3 make_s982.py FROM_DIR OUT_DIR"""
import hashlib, os, sys

IMP = ("\n# S982_STOCK_SECTION (28-Nov-2026, Sanjeevni session 547; D1113 s2.5): a bill whose WHOLE customer name is STOCK -- Darpan's\n"
       "# batch swap -- is its own section, never home / procedure, never 'other without cash', never a counter return (stock_adj.py).\n"
       "try:\n    import stock_adj as _s982\nexcept Exception:                                        # noqa: BLE001 -- fail-soft: the page as before\n"
       "    _s982 = None\nKIT_S982 = \"S982_STOCK_SECTION\"\n")

E = {}
E["day_resync.py"] = [
 ('\n\ndef label_bills(con, e, home_w, proc_w):',
  IMP + 'S982_HEAD = "stock_adjustment"\nif _s982 is not None:\n    WORD_SETTINGS = WORD_SETTINGS + ((_s982.NAME_KEY, _s982.NAME_DEFAULT, _s982.NAME_NOTE),)\n\n\n'
  'def _s982_head(con, text, home_w, proc_w):\n    """S982: STOCK (the whole name) first, then the home / procedure words."""\n'
  '    if _s982 is not None and _s982.is_stock_name(text, _s982.names(con)):\n        return S982_HEAD\n'
  '    return head_for(text, home_w, proc_w)\n\n\ndef label_bills(con, e, home_w, proc_w):'),
 ('            head = head_for(text, home_w, proc_w)\n', '            head = _s982_head(con, text, home_w, proc_w)\n'),
 ('            head = head_for(r["bill_name"], home_w, proc_w)\n', '            head = _s982_head(con, r["bill_name"], home_w, proc_w)\n'),
 ('            reason = "%s credit note %s: goods returned, no cash moved (owner 20-Sep-2026, %s)" % (\n                head.replace("_", " "), bill, KIT)\n',
  '            if head == S982_HEAD:\n'
  '                reason = "%s%s: the batch swap\'s STOCK return -- goods on the newer batch, no cash moved (%s)" % (\n'
  '                    _s982.ADJ_WORD, bill, _s982.KIT)\n'
  '            else:\n'
  '                reason = "%s credit note %s: goods returned, no cash moved (owner 20-Sep-2026, %s)" % (\n                    head.replace("_", " "), bill, KIT)\n'),
 ('        con.execute("INSERT OR IGNORE INTO day_noncash_bill (day_entry_id, unit, bill_date, head, bill_no, amount_p, "\n'
  '                    "note, entered_by, entered_at, noncash_uid) VALUES (?,?,?,?,?,?,?,?,?,?)",\n'
  '                    (eid, UNIT, bdate, head, bill, amt,\n',
  '        con.execute("INSERT OR IGNORE INTO day_noncash_bill (day_entry_id, unit, bill_date, head, head_text, bill_no, amount_p, "\n'
  '                    "note, entered_by, entered_at, noncash_uid) VALUES (?,?,?,?,?,?,?,?,?,?,?)",\n'
  '                    (eid, UNIT, bdate, (_s982.HEAD if head == S982_HEAD else head),           # S982: STOCK rides head \'other\'\n'
  '                     (_s982.MARK if head == S982_HEAD else None), bill, amt,\n'),
]
E["returns_kinds.py"] = [
 ('\n\ndef classify(con, unit, date, bill):',
  IMP + 'S982_WHY = "a STOCK bill -- the batch swap, not a customer\'s return"\n\n\n'
  'def _s982_is_stock(con, text):\n    if _s982 is None or not text:\n        return False\n    nm = _s982.names(con)\n'
  '    return any(_s982.is_stock_name(p, nm) for p in str(text).split(" | "))\n\n\ndef classify(con, unit, date, bill):'),
 ('    h = head_for(cn_text(con, unit, date, b), home, proc)\n    if h:\n',
  '    _t982 = cn_text(con, unit, date, b)\n    if _s982_is_stock(con, _t982):\n        return "noncash", S982_WHY\n'
  '    h = head_for(_t982, home, proc)\n    if h:\n'),
 ('    counter, noncash = dict(n=0, p=0), dict(n=0, p=0)\n',
  '    counter, noncash = dict(n=0, p=0), dict(n=0, p=0)\n    stock = dict(n=0, p=0)                              # S982: the STOCK returns -- neither kind\n'),
 ('        tgt = noncash if k["kind"] == "noncash" else counter\n',
  '        n["stock"] = (k["why"] == S982_WHY) or _s982_is_stock(con, cn_text(con, unit, n["date"], n["bill"]))\n'
  '        if n["stock"]:\n            n["needs_ok"] = n["pending_ok"] = pend = False\n'
  '        tgt = stock if n["stock"] else (noncash if k["kind"] == "noncash" else counter)\n'),
 ('    out = dict(counter=counter, noncash=noncash, pending_ok=pending, pending_ok_p=pending_p, month_open=recompute,\n',
  '    out = dict(counter=counter, noncash=noncash, stock=stock, pending_ok=pending, pending_ok_p=pending_p, month_open=recompute,\n'),
]
E["sanjeevni_cash.py"] = [
 ('\nVERSION = "1.2"\n', '\nVERSION = "1.2"\n' + IMP),
 ('                        home_p=0, proc_p=0, other_p=0, received_elsewhere_p=rul.get(ym, 0),\n',
  '                        home_p=0, proc_p=0, other_p=0, stock_p=0, stock_back_p=0, received_elsewhere_p=rul.get(ym, 0),\n'),
 ('    for ym, head, amt in con.execute(\n'
  '            "SELECT substr(e.business_date,1,7), b.head, SUM(b.amount_p) FROM day_noncash_bill b "\n'
  '            "JOIN day_entry e ON e.id=b.day_entry_id WHERE b.unit=? GROUP BY 1, 2", (unit,)):\n'
  '        if ym in rows:\n'
  '            k = {"home_medicine": "home_p", "procedure_medicine": "proc_p"}.get(head, "other_p")\n'
  '            rows[ym][k] += int(amt or 0)\n',
  '    for ym, head, htext, amt in con.execute(\n'
  '            "SELECT substr(e.business_date,1,7), b.head, b.head_text, SUM(b.amount_p) FROM day_noncash_bill b "\n'
  '            "JOIN day_entry e ON e.id=b.day_entry_id WHERE b.unit=? GROUP BY 1, 2, 3", (unit,)):\n'
  '        if ym in rows:\n'
  '            k = "stock_p" if (_s982 is not None and _s982.is_stock_row(head, htext)) else \\\n'
  '                {"home_medicine": "home_p", "procedure_medicine": "proc_p"}.get(head, "other_p")\n'
  '            rows[ym][k] += int(amt or 0)\n'
  '    if _s982 is not None:                               # S982: the STOCK returns put back to the drawer (a note; the pair nets out of sale)\n'
  '        try:\n'
  '            for ym, amt in con.execute("SELECT substr(e.business_date,1,7), SUM(a.amount_p) FROM cash_adjustment a JOIN day_entry e "\n'
  '                                       "ON e.id=a.day_entry_id WHERE e.unit=? AND substr(a.reason,1,?)=? GROUP BY 1",\n'
  '                                       (unit, len(_s982.ADJ_WORD), _s982.ADJ_WORD)):\n'
  '                if ym in rows:\n'
  '                    rows[ym]["stock_back_p"] += int(amt or 0)\n'
  '        except sqlite3.OperationalError:\n'
  '            pass\n'),
 ('        m["cash_income_p"] = m["cash_p"] - m["home_p"] - m["proc_p"] - m["other_p"]\n',
  '        m["cash_income_p"] = m["cash_p"] - m["home_p"] - m["proc_p"] - m["other_p"] \\\n'
  '            - (m["stock_p"] - m["stock_back_p"])          # S982: a STOCK pair nets to 0; a lone STOCK sale is never cash income\n'),
]
E["sanjeevni_approvals.py"] = [
 ('                        home=rs(m["home_p"]), procedure=rs(m["proc_p"]), other=rs(m["other_p"]),\n',
  '                        home=rs(m["home_p"]), procedure=rs(m["proc_p"]), other=rs(m["other_p"]),\n'
  '                        stock_p=int(m.get("stock_p") or 0), stock=rs(int(m.get("stock_p") or 0)),        # S982: the STOCK bills\n'
  '                        stock_back=rs(int(m.get("stock_back_p") or 0)),\n'),
]
E["finance_approvals.html"] = [
 ("' · other without cash ₹'+esc(m.other)+", "' · other without cash ₹'+esc(m.other)+(m.stock_p?' · stock adjustment ₹'+esc(m.stock)+' (STOCK bills, the batch swap; their returns ₹'+esc(m.stock_back)+' -- no cash)':'')+"),
]
E["sanjeevni_day.py"] = [
 ('HEADS = {"home_medicine": "Home medicine", "procedure_medicine": "Procedure medicine", "other": "Other, without cash"}\n',
  'HEADS = {"home_medicine": "Home medicine", "procedure_medicine": "Procedure medicine", "other": "Other, without cash"}\n' + IMP +
  'S982_LABEL = "Stock adjustment (STOCK bill, the batch swap)"\n\n\n'
  'def _s982_row(h, t):\n    return _s982 is not None and _s982.is_stock_row(h, t)\n\n\n'
  'def _s982_name(nc):\n    if _s982_row(nc[0], nc[1]):\n        return S982_LABEL\n'
  '    return HEADS.get(nc[0], "") + ((" -- " + nc[1]) if nc and nc[1] else "")\n'),
 ('        x["name"] = names.get(k) or (HEADS.get(nc[0], "") + ((" -- " + nc[1]) if nc and nc[1] else "") if nc else "")\n',
  '        x["name"] = names.get(k) or (_s982_name(nc) if nc else "")\n'),
 ('    without = [dict(bill=b, head=HEADS.get(h, h), note=t or "", amount=rs(a), typed=typed.get(b) or "",\n',
  '    without = [dict(bill=b, head=(S982_LABEL if _s982_row(h, t) else HEADS.get(h, h)), note=("" if _s982_row(h, t) else (t or "")),\n'
  '                    amount=rs(a), typed=typed.get(b) or "",\n'),
]
E["darpan_app.py"] = [
 ('\nfrom flask import Blueprint, jsonify, request, send_file\n', '\nfrom flask import Blueprint, jsonify, request, send_file\n' + IMP),
 ('            "SELECT b.head, b.bill_no, b.amount_p FROM day_noncash_bill b "\n'
  '            "JOIN day_entry e ON e.id=b.day_entry_id "\n'
  '            "WHERE e.unit=? AND e.business_date=?", (_unit, iso)):\n'
  '        heads.setdefault(r["head"], []).append(\n',
  '            "SELECT b.head, b.head_text, b.bill_no, b.amount_p FROM day_noncash_bill b "\n'
  '            "JOIN day_entry e ON e.id=b.day_entry_id "\n'
  '            "WHERE e.unit=? AND e.business_date=?", (_unit, iso)):\n'
  '        heads.setdefault("stock" if (_s982 is not None and _s982.is_stock_row(r["head"], r["head_text"])) else r["head"], []).append(\n'),
 ('    proc_p = sum(x["amount_p"] for x in proc)\n\n',
  '    proc_p = sum(x["amount_p"] for x in proc)\n'
  '    stock = heads.get("stock", [])                    # S982: the STOCK bills (the batch swap) -- their own section, never cash\n'
  '    stock_p = sum(x["amount_p"] for x in stock)\n'
  '    stock_back_p = 0\n'
  '    if _s982 is not None:\n'
  '        _e982 = con.execute("SELECT id FROM day_entry WHERE unit=? AND business_date=?", (_unit, iso)).fetchone()\n'
  '        if _e982 is not None:\n'
  '            stock_back_p = _s982.day_stock(con, _e982[0])["back_p"]\n\n'),
 ('    net_cash_p = day_sale_p - upi_p - home_p - proc_p\n',
  '    net_cash_p = day_sale_p - upi_p - home_p - proc_p - (stock_p - stock_back_p)\n'),
 ('                       procedure=dict(total_p=proc_p, bills=proc),\n',
  '                       procedure=dict(total_p=proc_p, bills=proc),\n'
  '                       stock=dict(total_p=stock_p, back_p=stock_back_p, net_p=stock_p - stock_back_p, bills=stock),\n'),
]
E["darpan_kal.py"] = [
 ('\nfrom flask import Blueprint, jsonify, request, send_file\n', '\nfrom flask import Blueprint, jsonify, request, send_file\n' + IMP),
 ('               home_bills=[], proc_bills=[], online_txns=[], bills_n=0,\n',
  '               home_bills=[], proc_bills=[], online_txns=[], bills_n=0,\n'
  '               stock_p=0, stock_back_p=0, stock_net_p=0, stock_bills=[],      # S982\n'),
 ('        for b in con.execute("SELECT head, bill_no, amount_p FROM day_noncash_bill WHERE day_entry_id=?",\n',
  '        for b in con.execute("SELECT head, head_text, bill_no, amount_p FROM day_noncash_bill WHERE day_entry_id=?",\n'),
 ('            if b["head"] == "procedure_medicine":\n                proc.append(row)\n            elif b["head"] == "home_medicine":\n                home.append(row)\n',
  '            if b["head"] == "procedure_medicine":\n                proc.append(row)\n            elif b["head"] == "home_medicine":\n                home.append(row)\n'
  '            elif _s982 is not None and _s982.is_stock_row(b["head"], b["head_text"]):\n                out["stock_bills"].append(row)   # S982\n'),
 ('    _oth, _tak, out["owner_any"] = _s879_owner(con, iso)\n',
  '    if _s982 is not None:                              # S982: the STOCK bills (the batch swap) -- their own line, never in the cash\n'
  '        out["stock_p"] = sum(x["amount_p"] for x in out["stock_bills"])\n'
  '        out["stock_back_p"] = _s982.day_stock(con, e["id"])["back_p"]\n'
  '        out["stock_net_p"] = out["stock_p"] - out["stock_back_p"]\n'
  '        out["adjust_p"] -= out["stock_back_p"]         # the +/- line keeps the home / procedure returns only\n'
  '    _oth, _tak, out["owner_any"] = _s879_owner(con, iso)\n'),
 ('    out["expected_p"] = out["net_sale_p"] - out["home_p"] - out["proc_p"] - out["online_p"] + out["adjust_p"] - out["owner_p"]\n',
  '    out["expected_p"] = out["net_sale_p"] - out["home_p"] - out["proc_p"] - out["online_p"] + out["adjust_p"] - out["owner_p"] \\\n'
  '        - out["stock_net_p"]\n'),
 ('                             home_p=0, proc_p=0, other_p=0, to_manoj_p=0, to_bhawna_p=0, to_bank_p=0, to_other_p=0, back_p=0)\n',
  '                             home_p=0, proc_p=0, other_p=0, stock_p=0, to_manoj_p=0, to_bhawna_p=0, to_bank_p=0, to_other_p=0, back_p=0)\n'),
 ('    for r in con.execute("SELECT substr(e.business_date,1,7) ym, b.head, SUM(b.amount_p) a FROM day_noncash_bill b "\n'
  '                         "JOIN day_entry e ON e.id=b.day_entry_id WHERE b.unit=? GROUP BY ym, b.head", (_unit,)):\n'
  '        if r["ym"] in rows:\n'
  '            key = {"home_medicine": "home_p", "procedure_medicine": "proc_p"}.get(r["head"], "other_p")\n',
  '    for r in con.execute("SELECT substr(e.business_date,1,7) ym, b.head, b.head_text, SUM(b.amount_p) a FROM day_noncash_bill b "\n'
  '                         "JOIN day_entry e ON e.id=b.day_entry_id WHERE b.unit=? GROUP BY ym, b.head, b.head_text", (_unit,)):\n'
  '        if r["ym"] in rows:\n'
  '            key = "stock_p" if (_s982 is not None and _s982.is_stock_row(r["head"], r["head_text"])) else \\\n'
  '                {"home_medicine": "home_p", "procedure_medicine": "proc_p"}.get(r["head"], "other_p")\n'),
 ('        m["net_cash_p"] = m["cash_p"] - m["home_p"] - m["proc_p"] - m["other_p"] + m["adjust_p"]\n',
  '        m["net_cash_p"] = m["cash_p"] - m["home_p"] - m["proc_p"] - m["other_p"] - m.get("stock_p", 0) + m["adjust_p"]\n'),
 ('        heads = {"home_medicine": 0, "procedure_medicine": 0, "other": 0}\n'
  '        for b in con.execute("SELECT b.head, SUM(b.amount_p) a FROM day_noncash_bill b JOIN day_entry e ON e.id=b.day_entry_id "\n'
  '                             "WHERE e.unit=? AND e.business_date=? GROUP BY b.head", (_unit, iso)):\n'
  '            heads[b["head"]] = int(b["a"] or 0)\n',
  '        heads = {"home_medicine": 0, "procedure_medicine": 0, "other": 0, "stock": 0}\n'
  '        for b in con.execute("SELECT b.head, b.head_text, SUM(b.amount_p) a FROM day_noncash_bill b JOIN day_entry e ON e.id=b.day_entry_id "\n'
  '                             "WHERE e.unit=? AND e.business_date=? GROUP BY b.head, b.head_text", (_unit, iso)):\n'
  '            hk = "stock" if (_s982 is not None and _s982.is_stock_row(b["head"], b["head_text"])) else b["head"]\n'
  '            heads[hk] = heads.get(hk, 0) + int(b["a"] or 0)\n'),
 ('                        other_p=heads["other"], adjust_p=int(r["adjust_p"] or 0),\n',
  '                        other_p=heads["other"], stock_p=heads["stock"] - _bk982, adjust_p=int(r["adjust_p"] or 0) - _bk982,\n'),
 ('    for r in con.execute("SELECT d.business_date, d.revenue_p, d.upi_in_p, d.cash_in_p, d.noncash_p, d.adjust_p, d.expense_p, "\n',
  '    for r in con.execute("SELECT d.business_date, d.day_entry_id, d.revenue_p, d.upi_in_p, d.cash_in_p, d.noncash_p, d.adjust_p, d.expense_p, "\n'),
 ('            heads[hk] = heads.get(hk, 0) + int(b["a"] or 0)\n',
  '            heads[hk] = heads.get(hk, 0) + int(b["a"] or 0)\n'
  '        _bk982 = _s982.day_stock(con, r["day_entry_id"])["back_p"] if _s982 is not None else 0   # S982: the STOCK return, on its own line\n'),
 ('    for m in rows.values():\n        m["net_cash_p"] = m["cash_p"] - m["home_p"] - m["proc_p"] - m["other_p"] - m.get("stock_p", 0) + m["adjust_p"]\n',
  '    if _s982 is not None:                              # S982: the STOCK returns leave the +/- column; the stock column is their net\n'
  '        try:\n'
  '            for r in con.execute("SELECT substr(e.business_date,1,7) ym, SUM(a.amount_p) a FROM cash_adjustment a JOIN day_entry e "\n'
  '                                 "ON e.id=a.day_entry_id WHERE e.unit=? AND substr(a.reason,1,?)=? GROUP BY ym",\n'
  '                                 (_unit, len(_s982.ADJ_WORD), _s982.ADJ_WORD)):\n'
  '                if r["ym"] in rows:\n'
  '                    rows[r["ym"]]["stock_p"] -= int(r["a"] or 0)\n'
  '                    rows[r["ym"]]["adjust_p"] -= int(r["a"] or 0)\n'
  '        except sqlite3.OperationalError:\n'
  '            pass\n'
  '    for m in rows.values():\n        m["net_cash_p"] = m["cash_p"] - m["home_p"] - m["proc_p"] - m["other_p"] - m.get("stock_p", 0) + m["adjust_p"]\n'),
]
E["darpan_kal.html"] = [
 ("   (c.adjust_p?'<div class=\"row\"><span class=\"k\">'+(c.adjust_p>0?'+':'−')+' सुधार",
  "   (c.stock_net_p?'<div class=\"row\"><span class=\"k\">'+(c.stock_net_p>0?'−':'+')+' STOCK bill (batch badla — cash नहीं)</span><span class=\"v\">'+R(Math.abs(c.stock_net_p))+'</span></div>':'')+\n"
  "   (c.adjust_p?'<div class=\"row\"><span class=\"k\">'+(c.adjust_p>0?'+':'−')+' सुधार"),
 ("  (c.adjust_p?'<div class=\"row\"><span class=\"k\">'+(c.adjust_p>0?'+':'−')+' adjustment (home",
  "  ((c.stock_p||c.stock_back_p)?'<div class=\"row\"><span class=\"k\">'+(c.stock_net_p>=0?'−':'+')+' STOCK bills (the batch swap, no cash) <span class=\"muted\">sale '+R(c.stock_p)+' · return '+R(c.stock_back_p)+'</span></span><span class=\"v\">'+R(Math.abs(c.stock_net_p))+'</span></div>':'')+\n"
  "  (c.adjust_p?'<div class=\"row\"><span class=\"k\">'+(c.adjust_p>0?'+':'−')+' adjustment (home"),
]
E["darpan_month.html"] = [
 ('<th class="n">− Other</th>', '<th class="n">− Other</th><th class="n">− Stock adj.</th>'),
 ('home_p:0,proc_p:0,other_p:0,', 'home_p:0,proc_p:0,other_p:0,stock_p:0,'),
 ("<td class=\"n\">'+R(m.other_p)+'</td>", "<td class=\"n\">'+R(m.other_p)+'</td><td class=\"n\">'+R(m.stock_p||0)+'</td>"),
 ("<td class=\"n\">'+R(T.other_p)+'</td>", "<td class=\"n\">'+R(T.other_p)+'</td><td class=\"n\">'+R(T.stock_p)+'</td>"),
]
E["darpan_month.html"] += [
 ('<th class="n">− Proc.</th>', '<th class="n">− Proc.</th><th class="n">− Stock</th>'),
 ("<td class=\"n\">'+R(x.proc_p)+'</td>", "<td class=\"n\">'+R(x.proc_p)+'</td><td class=\"n\">'+R(x.stock_p||0)+'</td>"),
]
E["bank_match.py"] = [
 ('\n\ndef run_day(con, unit, iso, final=False, now=None):',
  '\n\nKIT_S982 = "S982_STOCK_SECTION"\n\n\n'
  'def _s982_drop(con, unit, iso, bills):\n'
  '    """S982 (D1113): a bill whose whole customer name is STOCK -- Darpan\'s batch swap -- moves no money: never looked for in the bank."""\n'
  '    try:\n        import stock_adj                                  # noqa: PLC0415\n'
  '        st = {b for (_d, b) in stock_adj.stock_bills(con, unit, iso, iso)}\n'
  '    except Exception:                                    # noqa: BLE001 -- fail-soft: the match as before\n        return bills\n'
  '    return [b for b in bills if str(b.get("bill") or "").strip().upper() not in st] if st else bills\n\n\n'
  'def run_day(con, unit, iso, final=False, now=None):'),
 ('    bills, sales_in = bills_for(con, unit, iso)\n',
  '    bills, sales_in = bills_for(con, unit, iso)\n    bills = _s982_drop(con, unit, iso, bills)             # S982: a STOCK bill is never looked for\n'),
]
E["batch_swap.py"] = [
 ('    lines = [tuple(r) for r in lines]\n',
  '    lines = [tuple(r) for r in lines]\n'
  '    _stk, _known = None, set()                            # S982 (kit B, F-1754): the bill\'s NAME decides once the day\'s names are in\n'
  '    try:\n        import stock_adj as _sa                           # noqa: PLC0415\n'
  '        _stk = _sa.stock_bills(con, _sa.UNIT, since, "9999-12-31")\n'
  '        _txt = _sa.text_bills(con, _sa.UNIT, since, "9999-12-31")\n'
  '        _known = {k[0] for k in _stk}                    # the days that hold a bill NAMED STOCK\n'
  '    except Exception:                                    # noqa: BLE001 -- fail-soft: S979\'s judge as it was\n'
  '        _stk, _known, _txt = None, set(), set()\n'
  '    _rec = {}                                             # S982 (S6): a bill line another case already holds is never this one\'s\n'
  '    for _o in _rows(con, "1=1"):\n'
  '        for _dk, _bk in (("sale_date", "sale_bill"), ("ret_date", "ret_bill")):\n'
  '            if _o.get(_dk) and _o.get(_bk):\n'
  '                _rec[(_o[_dk], str(_o[_bk]).strip().upper(), _o["k20"])] = _o["id"]\n'),
 ('            if ln[0] < day0 or ln in used:\n                continue\n',
  '            if ln[0] < day0 or ln in used:\n                continue\n'
  '            _lk = (ln[0], str(ln[1]).strip().upper())\n'
  '            if _stk is not None and ln[0] in _known and _lk in _txt and _lk not in _stk:\n'
  '                continue                                  # S982: a STOCK day, and this bill\'s customer text is known and is not STOCK\n'
  '            if _rec.get(_lk + (c["k20"],), c["id"]) != c["id"]:\n'
  '                continue                                  # S982 (S6): another case already holds this line\n'),
 ('                ret = rets[0] if rets else None               # with his sale in, a matching return since the found day is his other bill\n',
  '                ret = rets[0] if rets else None               # with his sale in, a matching return since the found day is his other bill\n'
  '            if sale is None and ret is None and rets and _stk is not None and (rets[0][0], str(rets[0][1]).strip().upper()) in _stk:\n'
  '                ret = rets[0]                                 # S982: a return on a bill NAMED STOCK is his, even alone (half: red)\n'),
]
# ---------------------------------------------------------------- S982 review round 1 (cold review M1-M3, S1-S4, S6, S7)
E["sanjeevni_day.py"] += [
 ('        if not x["name"] and x["is_return"] and any(k and k in r for r in adj_reasons):\n',
  '        if not x["name"] and x["is_return"] and _s982 is not None and any(k and r.startswith(_s982.ADJ_WORD + k + ":") for r in adj_reasons):\n'
  '            x["name"] = S982_LABEL                       # S982: the batch swap\'s STOCK return, never a home-medicine return\n'
  '        if not x["name"] and x["is_return"] and any(k and k in r for r in adj_reasons):\n'),
 ('               for b, (h, t, a) in nc_by_bill.items() if b not in rul]\n'
  '    without_p = sum(a for b, (h, t, a) in nc_by_bill.items() if b not in rul)\n',
  '               for b, (h, t, a) in nc_by_bill.items() if b not in rul and not _s982_row(h, t)]\n'
  '    without_p = sum(a for b, (h, t, a) in nc_by_bill.items() if b not in rul and not _s982_row(h, t))\n'
  '    stock_sd = _s982.day_stock(con, eid) if _s982 is not None else dict(sale_p=0, back_p=0, net_p=0, sales=[], backs=[])\n'
  '    stock_view = dict(sale=rs(stock_sd["sale_p"]), back=rs(stock_sd["back_p"]), net=rs(stock_sd["net_p"]), net_p=stock_sd["net_p"],\n'
  '                      abs=rs(abs(stock_sd["net_p"])), sign=("-" if stock_sd["net_p"] >= 0 else "+"),\n'
  '                      list=[dict(bill=x["bill"], amount=rs(x["amount_p"]), kind="sale") for x in stock_sd["sales"]] +\n'
  '                           [dict(bill=x["bill"], amount=rs(x["amount_p"]), kind="return") for x in stock_sd["backs"]])   # S982\n'),
 ('    cash_received_p = revenue - upi_books - without_p          # the owner\'s figure (15-Sep: 11,291)\n',
  '    cash_received_p = revenue - upi_books - without_p - stock_sd["net_p"]   # the owner\'s figure (15-Sep: 11,291); S982: never a STOCK rupee\n'),
 ('                without_cash=dict(total=rs(without_p), list=without),\n',
  '                without_cash=dict(total=rs(without_p), list=without), stock=stock_view,\n'),
]
E["sale_check.html"] = [
 ('    \'<div class="row tot"><span class="k"><b>= Cash mila (hona chahiye)</b></span>',
  '    (d.stock&&(d.stock.list||[]).length?line((d.stock.sign==="-"?"−":"+")+" STOCK bill (batch badla — cash nahi)",d.stock.abs,d.stock.list.length+" bill",""):"")+\n'
  '    \'<div class="row tot"><span class="k"><b>= Cash mila (hona chahiye)</b></span>'),
]
E["finance_approvals.html"] += [
 ('    h+=line("=","Cash received",v.cash_received,"",null,true);\n',
  '    if(v.stock&&(v.stock.list||[]).length) h+=line(v.stock.sign==="-"?"−":"+","STOCK bills (the batch swap, no cash)",v.stock.abs,"sale ₹"+v.stock.sale+" · return ₹"+v.stock.back,null);\n'
  '    h+=line("=","Cash received",v.cash_received,"",null,true);\n'),
 ('var cr=m.rows.filter(function(r){return r.kind!=="noncash"}), nr=m.rows.filter(function(r){return r.kind==="noncash"});',
  'var cr=m.rows.filter(function(r){return r.kind!=="noncash"&&r.kind!=="stock"}), nr=m.rows.filter(function(r){return r.kind==="noncash"}), sr=m.rows.filter(function(r){return r.kind==="stock"});'),
 ("nr.map(line).join('');\n    }\n    h+='</tbody></table></div></details>';",
  "nr.map(line).join('');\n    }\n    if(sr.length) h+='<tr><td colspan=\"6\" class=\"mut\">STOCK bills (the batch swap) — not a return, never in the counter %: '+sr.length+'</td></tr>'+sr.map(line).join('');\n    h+='</tbody></table></div></details>';"),
 ('var cn=notes.filter(function(n){return n.kind!=="noncash"});', 'var cn=notes.filter(function(n){return n.kind!=="noncash"&&!n.stock});'),
 ('var nc=notes.filter(function(n){return n.kind==="noncash"});', 'var nc=notes.filter(function(n){return n.kind==="noncash"&&!n.stock});'),
 ("'<div class=\"mut\">none this month</div>')+'</details>';\n    var S=K.settings||{};",
  "'<div class=\"mut\">none this month</div>')+'</details>';\n    var sk=notes.filter(function(n){return n.stock});\n"
  "    if(sk.length) h+='<details style=\"margin:8px 0\"><summary><b>STOCK bills — the batch swap · '+sk.length+'</b> <span class=\"mut\">not a customer\\'s return; never in the counter %</span></summary><div class=\"tblwrap\"><table>'+head+'<tbody>'+sk.map(function(n){return cnLineHtml(n,j,notes.indexOf(n))}).join(\"\")+'</tbody></table></div></details>';\n"
  "    var S=K.settings||{};"),
]
E["sale_check.py"] = [
 ('                cash_received=v["cash_received"], cash_received_p=v["cash_received_p"],\n',
  '                stock=v.get("stock"),                    # S982: the STOCK line (the batch swap) reaches Bhati\'s page\n'
  '                cash_received=v["cash_received"], cash_received_p=v["cash_received_p"],\n'),
]
E["darpan_card.html"] = [
 ("  '(sale − UPI − ghar − procedure)</span></span><span class=\"v\">'+", "  '(sale − UPI − ghar − procedure − STOCK)</span></span><span class=\"v\">'+"),
 ('             ["Orthotics",j.categories.orthotics,"items"]];',
  '             ["Orthotics",j.categories.orthotics,"items"]].concat(j.categories.stock&&(j.categories.stock.total_p||j.categories.stock.back_p)?\n'
  '             [["STOCK bill (batch badla) — bikri "+R(j.categories.stock.total_p)+", wapasi "+R(j.categories.stock.back_p)+", cash par asar",{total_p:j.categories.stock.net_p,bills:j.categories.stock.bills},"bills"]]:[]);'),
 ("   '<tr><td>− ghar/procedure bills</td>", "   '<tr><td>− ghar/procedure/STOCK bills</td>"),
]
E["returns_kinds.py"] += [
 ('                return int(m["sale_p"]) - int(m["home_p"]) - int(m["proc_p"])\n',
  '                return int(m["sale_p"]) - int(m["home_p"]) - int(m["proc_p"]) \\\n'
  '                    - (int(m.get("stock_p") or 0) - int(m.get("stock_back_p") or 0))     # S982: never a STOCK rupee in the % base\n'),
 ('    nc = n.get("kind") == "noncash"\n    if n.get("pending_ok"):\n',
  '    nc = n.get("kind") == "noncash"\n'
  '    if n.get("stock"):                                   # S982: Darpan\'s batch-swap bill -- its own group, never checked, never your OK\n'
  '        return dict(key="%s|%s" % (n["date"], n["bill"]), bill=n["bill"], date=n["date"], day=_s760_day(n["date"]), amount_p=amt,\n'
  '                    kind="stock", kind_why=S982_WHY, kind_source="name", status="ok", pending_ok=False, historical=hist,\n'
  '                    verdict=n.get("verdict"), approval=None, word="STOCK bill — the batch swap", tone="ok", in_question=[], bought=good,\n'
  '                    n_items=len(lines), q_p=None, recover_p=None, amount_unread=False, whole=True, whys=[], big=False, short_p=None, cant="",\n'
  '                    name="", clinic_id="", patient_text="STOCK", population="", money_from="", sys_note="")\n'
  '    if n.get("pending_ok"):\n'),
]

ADD_KIT = {"batch_swap.py": ('\ndef now_ist():', '\nKIT_S982 = "S982_STOCK_SECTION"\n\n\ndef now_ist():')}


def main(src, out):
    os.makedirs(out, exist_ok=True)
    for f, edits in E.items():
        t = open(os.path.join(src, f), encoding="utf-8").read()
        if f in ADD_KIT:
            edits = edits + [ADD_KIT[f]]
        for a, b in edits:
            n = t.count(a)
            if n != 1:
                sys.exit("ANCHOR %s x%d: %r" % (f, n, a[:90]))
            t = t.replace(a, b)
        open(os.path.join(out, f), "w", encoding="utf-8").write(t)
        print("%-24s %s -> %s  (%d edits)" % (f, hashlib.md5(open(os.path.join(src, f), "rb").read()).hexdigest()[:8],
                                            hashlib.md5(t.encode("utf-8")).hexdigest()[:8], len(edits)))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])

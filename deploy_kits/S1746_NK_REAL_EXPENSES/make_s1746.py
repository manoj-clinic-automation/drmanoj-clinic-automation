#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_s1746.py LIVE_DIR OUT_DIR -- S1746_NK_REAL_EXPENSES: anchored edits on the live bytes; every anchor must occur exactly once, else it stops."""
import hashlib
import os
import sys

SRC, OUT = sys.argv[1], sys.argv[2]
PIN = {"expense_feed.py": "ac1fd3a3", "group_revenue.py": "8cb20957", "lab_month.py": "c9a23030"}
E = {
    "expense_feed.py": [
        ('KIT = "S1744_SHARED_STAFF_PAY"', 'KIT = "S1746_NK_REAL_EXPENSES"'),
        ("           wait   the owner's door is not made yet: no figure, and it says what it waits for\n",
         "           wait   the owner's door is not made yet: no figure, and it says what it waits for\n"
         "           part   S1746: a figure that is there but not whole yet (bills still missing); it is counted, and every page says so\n"),
        ("    lab          NK's expenses sheet (lab_costs.month); its salaries give way to the register's from the first locked month on\n",
         "    lab          NK's expenses sheet (lab_costs.month); its salaries give way to the register's from the first locked month on; its reagent figure is not taken\n"
         "    lab_bills    S1746: NK's scanned bills in the pathology lane (lab_expense.month_bills): reagents, advertisements, any other\n"
         "    lab_misc     S1746: what he types by hand on NK's My revenue page (lab_expense.misc; table lab_expense_entry)\n"),
        ("ONCE ONLY. The pathology lane's bills stand INSIDE the sheet's standard for reagents until NK says the lane is complete: they are named, not added. The\n",
         "ONCE ONLY. The pathology lane's bills are NK's reagents (S1746, in place of the sheet's 53,700); what has its own line (waste, a machine's AMC) is left out of them. The\n"),
        ('    "failed TEXT NOT NULL DEFAULT \'{}\')",\n)',
         '    "failed TEXT NOT NULL DEFAULT \'{}\')",\n'
         '    "CREATE TABLE IF NOT EXISTS lab_expense_entry (id INTEGER PRIMARY KEY AUTOINCREMENT, ym TEXT NOT NULL, kind TEXT NOT NULL, what TEXT NOT NULL DEFAULT \'\', "\n'
         '    "amount_p INTEGER NOT NULL DEFAULT 0, who TEXT NOT NULL, at TEXT NOT NULL, gone_at TEXT, gone_by TEXT)",\n)'),
        ('        dth = h["lab"] == "DTH"\n', '        if h["id"] == "reag":                                             # S1746: the scanned bills (lab_bills) stand here now\n            continue\n        dth = h["lab"] == "DTH"\n'),
        ('    return out\n\n\nWAITS = ', '    return out\n\n\ndef s_lab_bills(R, m):\n    import lab_expense as X                                               # noqa: PLC0415\n    return X.month_bills(R, m)\n\n\n'
         'def s_lab_misc(R, m):\n    import lab_expense as X                                               # noqa: PLC0415\n    return X.misc(R, m)\n\n\nWAITS = '),
        (', row("lab", "lanes", "Outsourced tests · lab consumables", None, "wait", "the bills in the pathology lane", WAITS)]', ']'),
        ('    p, _n = tot("pathology", "lab")\n    out.append(row("lab", "lanes", "Outsourced tests · lab consumables", None, "wait", "the bills in the pathology lane",\n'
         '                   "bills of ₹ %s are scanned for this month: they stand inside the standard for reagents until the lane is complete" % _rs(p)))\n',
         '    seen.add(("pathology", "lab"))                                       # S1746: NK reads these bills itself (lab_bills)\n'),
        ('("lab", "NK\'s expenses sheet", s_lab), ', '("lab", "NK\'s expenses sheet", s_lab), ("lab_bills", "NK\'s scanned bills", s_lab_bills), ("lab_misc", "NK\'s typed expenses", s_lab_misc),\n           '),
        ('def read_all(by="night", path=None, only=None):\n    """Every month from every source, then one short write.',
         'def read_all(by="night", path=None, only=None, ms=None, wait=0):\n    """only / ms (S1746): these sources, these months alone -- a tap on a page; the night\'s record in expense_run stays as it is. wait: seconds for another reading to end.\n    Every month from every source, then one short write.'),
        ('    lk = open(LOCK, "a")\n    try:\n        fcntl.flock(lk, fcntl.LOCK_EX | fcntl.LOCK_NB)\n    except OSError:\n        lk.close()\n        return dict(ok=False, error="busy")\n',
         '    lk = open(LOCK, "a")\n    while True:\n        try:\n            fcntl.flock(lk, fcntl.LOCK_EX | fcntl.LOCK_NB)\n            break\n        except OSError:\n            if time.time() - t0 >= wait:\n                lk.close()\n                return dict(ok=False, error="busy")\n            time.sleep(0.3)\n'),
        ('        for src, _label, fn in SOURCES:\n            for m in months():\n', '        for src, _label, fn in SOURCES:\n            if only and src not in only:\n                continue\n            for m in ms or months():\n'),
        ('            c.execute("INSERT INTO expense_run (at, by_whom, secs, rows, failed) VALUES (?,?,?,?,?)", (at, by, secs, n, json.dumps(failed, ensure_ascii=False)))\n',
         '            if not only:\n                c.execute("INSERT INTO expense_run (at, by_whom, secs, rows, failed) VALUES (?,?,?,?,?)", (at, by, secs, n, json.dumps(failed, ensure_ascii=False)))\n'),
    ],
    "group_revenue.py": [
        ('KIT = "S1745_ONE_EXPENSE_FIGURE"', 'KIT = "S1746_NK_REAL_EXPENSES"'),
        ('        b = "wait" if all(r["basis"] == "wait" for r in rs) else "std"', '        b = "wait" if all(r["basis"] == "wait" for r in rs) else "part" if any(r["basis"] == "part" for r in have) else "std"'),
        ('        for h in sorted(k for k in left if k != "lanes") + ["lanes"]:\n', '        for h in sorted(k for k in left if k != "misc") + ["misc"]:         # S1746: the scanned bills and what he typed, a line each\n'),
        ('    ap = [r for (u, _h), r in R.items() if r["basis"] == "apart" and (u == unit or (unit == "lab" and u == "dth"))]\n',
         '    ap = [r for (u, _h), r in R.items() if r["basis"] == "apart" and (u == unit or (unit == "lab" and u == "dth"))]\n'
         '    left = [x for x in L if x["p"] is None or x["basis"] == "part"]        # S1746: a line whose bills are not all in is counted, and is not final\n'),
        ('n=sum(1 for x in L if x["p"] is not None), of=len(L), left=[x for x in L if x["p"] is None], apart=', 'n=len(L) - len(left), of=len(L), left=left, dth_paid=soft(dth_paid, "DTH\'s payment", m) if unit == "lab" else None, dth_due=soft(dth_owed, "DTH\'s list") if unit == "lab" else None, apart='),
        ('.c-wait{background:#EEF1F4;color:#4B5968}', '.c-wait{background:#EEF1F4;color:#4B5968}.c-part{background:#FBE7DF;color:#7A2A0C}'),
        ('"wait": "<span class=\'chip c-wait\'>to come</span>"}', '"wait": "<span class=\'chip c-wait\'>to come</span>", "part": "<span class=\'chip c-part\'>incomplete</span>"}'),
        ('"lab": ("Revenue — net revenue of the lab", "NK\'s monthly accounts (billed basis; collection charges already taken off)")}[u]',
         '"lab": ("Revenue — work done in the month", "NK\'s monthly accounts: the lab\'s work, our share of the work done for DTH, sugar tests; collection charges already taken off. Not what DTH paid")}[u]'),
        ('" — net, %s still to come" % ("1 line" if len(U["left"]) == 1 else "%d lines" % len(U["left"]))', '" — net, %s not final" % ("1 line" if len(U["left"]) == 1 else "%d lines" % len(U["left"]))'),
        ('    return "<section><h2>%s</h2><div class=box><table class=t><thead><tr><th style=\'width:34%%\'>Line</th>',
         '    if u == "lab":                                                        # S1746, his words 30-Dec-2026: what DTH pays is another thing than the work done\n'
         '        d, e = U.get("dth_paid"), (V or {}).get("dth_paid")\n'
         '        g = lambda z: "not read" if z is None else inr(z["credited"]) if z["n"] else "not entered"                                         # noqa: E731\n'
         '        h += tr("alt", "Not added: DTH\'s payment received in the month", "DTH\'s own payment statements, entered on NK\'s DTH payments page", "", g(d), g(e) if two else "",\n'
         '                esc("its cash patients of the month before, and the Ayushman and TPA cases it has paid" + ((" · still due today, its unpaid Ayushman and TPA cases, our share: this year ₹ %s, older years ₹ %s" % tuple(inr(z) for z in U["dth_due"])) if U.get("dth_due") else "")))\n'
         '    return "<section><h2>%s</h2><div class=box><table class=t><thead><tr><th style=\'width:34%%\'>Line</th>'),
        ('<b>%d of %d</b> lines have a figure%s</span></div>"', '<b>%d of %d</b> lines are final%s</span></div>"'),
        ('"every line has its figure" if not x["left"] else "%d of %d lines have a figure" % (x["n"], x["of"])', '"every line is final" if not x["left"] else "%d of %d lines are final" % (x["n"], x["of"])'),
        ('to come</span> not read yet, so not in the net</p>"', 'to come</span> not read yet, so not in the net &nbsp; <span class=\'chip c-part\'>incomplete</span> counted, but some bills are still missing, so the net will come down</p>"'),
        ('def dth_owed():\n',
         'def dth_paid(m):\n    """What DTH paid in a month, by its closed payment statements (paise), as NK\'s My revenue has it; n = 0 when none is entered."""\n'
         '    import lab_month as LM                                                # noqa: PLC0415\n'
         '    c = sqlite3.connect("file:%s?mode=ro" % LM.J.LAB_DB, uri=True, timeout=10)\n    try:\n        d = LM.dth_paid(c, m)\n    finally:\n        c.close()\n'
         '    return dict((k, v if k in ("n", "open") else int(round(100 * v))) for k, v in d.items())\n\n\ndef dth_owed():\n'),
        ('    gross = x["cash"] + x["upi"]\n    ca = gross - x["chg"]\n',
         '    gross = x["cash"] + x["upi"]\n    ca = gross - x["chg"]\n    dp = soft(dth_paid, "DTH\'s payment", m)                                 # S1746: the collection basis takes what DTH paid, never the work done\n    dc = dp["credited"] if dp and dp["n"] else None\n'),
        ('("", ["+ DTH, our share", inr(x["dth"]), "—", "%d %% of DTH\'s bills of ₹ %s · what DTH cuts and the TDS: when its own statement is fed" % (int(round(100 * x["share"])), inr(x["dth_bills"]))])',
         '("", ["+ DTH\'s payment received", inr(dc) if dc is not None else "not entered", "—", "its cash patients of the month before and its Ayushman and TPA list, after TDS%s · the work done for DTH this month, our share ₹ %s, is on the billed basis" % ("" if dc is not None else "; no statement of this month is entered yet, so it is not in the total", inr(x["dth"]))])'),
        ('("tot", ["Net collection, %s" % A, inr(ca + x["dth"] + x["sugar"]), inr(got), ""])', '("tot", ["Net collection, %s%s" % (A, "" if dc is not None else ", without DTH"), inr(ca + (dc or 0) + x["sugar"]), inr(got), ""])'),
        ('our share of DTH, the sugar tests. Billed basis."', 'our share of the work done for DTH in the month, the sugar tests. What DTH pays (its cash patients of the month before, and its Ayushman and TPA list) is shown apart and never added."'),
    ],
    "lab_month.py": [
        ('KIT = "S1521_LAB_DTH_PAYMENTS"', 'KIT = "S1746_NK_REAL_EXPENSES"'),
        ('app since the Excel join it, and DTH\'s closed statements stand in My revenue and the year."""',
         'app since the Excel join it, and DTH\'s closed statements stand in My revenue and the year.\n'
         'S1746_NK_REAL_EXPENSES (session 829, 30-Dec-2026): My revenue carries the month\'s expenses (lab_expense.section, Net profit\'s own lines from the one table expense_month) with the\n'
         'miscellaneous ones he types, the net after them, and DTH\'s payment as a section of its own: work done and payment received are two figures, never added."""'),
        ('    out = {}\n    for r in pay().left(c):\n', '    out, part = {}, {}                                                     # S1746: our part of a month is looked up once, not once a case\n    for r in pay().left(c):\n'),
        ('        e[2] += (r["ours"] or 0) * ours(m or START)\n', '        if m not in part:\n            part[m] = ours(m or START)\n        e[2] += (r["ours"] or 0) * part[m]\n'),
        ('def to_type(n, m):\n',
         'def dth_paid(c, m):\n'
         '    """What DTH paid in month m by its closed statements (rupees): {n, open, total, tds, credited, cash, cases, sugar, other}; open = entered, not closed, so not counted."""\n'
         '    d = dict.fromkeys(("n", "open"), 0)\n    d.update(dict.fromkeys(("total", "tds", "credited", "cash", "cases", "sugar", "other"), 0.0))\n'
         '    if not J.has(c, "dthpay_stmt"):\n        return d\n'
         '    for t, s, cr, su, ca, ot, end in c.execute("SELECT total, tds, credited, sugar, cash, other, closed_at FROM dthpay_stmt WHERE gone_at IS NULL AND substr(paid_on,1,7)=?", (m,)):\n'
         '        if not end:\n            d["open"] += 1\n            continue\n'
         '        d["n"] += 1\n        t, s, su, ca, ot = (x or 0 for x in (t, s, su, ca, ot))\n'
         '        for k, v in (("total", t), ("tds", s), ("credited", t - s if cr is None else cr), ("cash", ca), ("sugar", su), ("other", ot), ("cases", t - su - ca - ot)):\n            d[k] = round(d[k] + v, 2)\n'
         '    return d\n\n\n'
         'def paid_section(c, m):\n'
         '    """DTH\'s payment, apart from the work done (his words, 30-Dec-2026)."""\n'
         '    d, p = dth_paid(c, m), step(m, -1)\n'
         '    h = "<section id=dthpaid><h2>6 · What DTH paid in %s, not part of the figures above</h2>" % esc(name(m))\n'
         '    h += "<div class=sm>DTH pays for its cash patients of the month before (%s), and the Ayushman and TPA cases it has paid, of whichever month. The work done for DTH this month stands in section 2.</div>" % esc(name(p))\n'
         '    if d["n"]:\n'
         '        h += two([("", "DTH\'s cash patients of %s" % esc(name(p)), inr(d["cash"])), ("", "Ayushman and TPA cases paid, by its payment list", inr(d["cases"]))] + [("", w, inr(d[k])) for k, w in (("sugar", "Sugar tests"), ("other", "Other")) if d[k]]\n'
         '                 + [("su", "Paid by DTH, %d statement%s" % (d["n"], "" if d["n"] == 1 else "s"), inr(d["total"])), ("", "less TDS and what it cut", "− " + inr(d["total"] - d["credited"])), ("to", "Came into the bank", inr(d["credited"]))])\n'
         '    else:\n        h += "<div class=bad>No payment of DTH is entered for %s yet.</div>" % esc(name(m))\n'
         '    if d["open"]:\n        h += "<div class=bad>%d statement%s entered but not closed, so not counted.</div>" % (d["open"], " is" if d["open"] == 1 else "s are")\n'
         '    if p >= START:\n        D, left = days(c, span(p))\n        if not left:\n            q = month(D, p)\n'
         '            h += "<div class=sm>To compare: by the work done, our share of DTH\'s cash patients of %s is ₹%s.</div>" % (esc(name(p)), inr((q["dth"]["DTH OPD"]["net"] + q["dth"]["DTH IPD"]["net"]) * q["share"]))\n'
         '    O, fy = owed(c), fy_of(J.today()[:7])\n    f = lambda ys: [sum(e[i] for y in ys for x in O[y].values() for e in x.values()) for i in (0, 2)]                  # noqa: E731\n    a, b = f([y for y in O if y == fy]), f([y for y in O if y != fy])\n'
         '    h += two([("", "Still due today: Ayushman and TPA cases of this year not marked as paid, %s cases, our share" % inr(a[0]), inr(a[1])), ("", "Older years, %s cases, our share" % inr(b[0]), inr(b[1]))])\n'
         '    return h + "<div class=np><a class=b href=\'/finance/lab/dthpay\'>Enter DTH\'s payment</a> <a class=b href=\'%s/due\'>What DTH still owes</a></div></section>" % BASE\n\n\n'
         'def spent_section(m, net):\n'
         '    """(the expenses and the net after them, the net or None); the revenue stands even when they cannot be read."""\n'
         '    try:\n        import lab_expense as X                                            # noqa: PLC0415\n        return X.section(sys.modules[__name__], m, net, LS.is_owner(LS.user()))\n'
         '    except Exception as ex:                                                # noqa: BLE001 -- said on the page\n        print("lab_month: S1746 expenses not read: %r" % (ex,), file=sys.stderr)\n'
         '        return "<section id=expenses><h2>4 · Expenses of the month</h2><div class=bad>The expenses could not be read just now.</div></section>", None\n\n\n'
         'def to_type(n, m):\n'),
        ('    h = head("My revenue", m, "")\n    h += tiles((("k", "Net revenue of the lab", M["net"], "lab + DTH + sugar, collection charges taken off"), ',
         '    h = head("My revenue", m, "")\n    spent, after = spent_section(m, M["net"])\n'
         '    h += tiles((("k", "Net revenue, work done", M["net"], "lab + DTH + sugar, collection charges taken off"),) + ((("", "Net profit%s" % (", not final" if "Not final:" in spent else ""), after, "after the month\'s expenses, section 4"),) if after is not None else ()) + ('),
        ('"<div class=sm>%s</div></section>" % paid_line(c, m)\n', '"<div class=sm>This is the work done, billed this month. What DTH has paid is another figure: <a href=\'#dthpaid\'>section 6</a>.</div></section>"\n'),
        ('<h2>3 · Net revenue, %s</h2>', '<h2>3 · Net revenue by work done, %s</h2>'),
        ('("to", "Net revenue", inr(M["net"]))]) + "</section>"\n    return shell("My revenue"', '("to", "Net revenue", inr(M["net"]))]) + "</section>"\n    h += spent + paid_section(c, m)\n    return shell("My revenue"'),
        ('    bp.add_url_rule(BASE + "/do", "s1517_do", do, methods=["POST"])\n',
         '    bp.add_url_rule(BASE + "/do", "s1517_do", do, methods=["POST"])\n    try:\n        import lab_expense as X                                            # noqa: PLC0415\n        bp.add_url_rule(BASE + "/expense", "s1746_expense", X.api, methods=["POST"])\n'
         '    except Exception as ex:                                                # noqa: BLE001 -- the accounts open without it\n        print("lab_month: S1746 lab_expense NOT mounted: %r" % (ex,), file=sys.stderr)\n'),
    ],
}
os.makedirs(OUT, exist_ok=True)
for f, edits in E.items():
    b = open(os.path.join(SRC, f), "rb").read()
    assert hashlib.md5(b).hexdigest().startswith(PIN[f]), "%s is not at its pin" % f
    s = b.decode("utf-8")
    for a, z in edits:
        assert s.count(a) == 1, "%s: anchor %d times: %s" % (f, s.count(a), a[:90])
        s = s.replace(a, z)
    compile(s, f, "exec")
    with open(os.path.join(OUT, f), "wb") as fh:
        fh.write(s.encode("utf-8"))
    print(f, hashlib.md5(s.encode("utf-8")).hexdigest())

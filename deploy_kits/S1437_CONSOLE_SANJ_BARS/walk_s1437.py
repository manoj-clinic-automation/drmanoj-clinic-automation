#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1437.py <layout folder> <copy of finance.db> -- the Sanjeevni section as bars, on made-up lines and reports, then one whole reading on the
copy. The old file is the red control. Prints 'WALK n/m'. Figures and item names only; no patient is read."""
import datetime as dt, json, os, shutil, sqlite3, subprocess, sys, tempfile
LAY, DB = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
sys.path.insert(0, LAY)
import owner_console as M
import reports_tile as RT
ok_n = all_n = 0
def ck(name, fn):
    global ok_n, all_n
    all_n += 1
    try:
        r = fn()
    except Exception as e:
        r = "%s: %s" % (type(e).__name__, str(e)[:140])
    if r is True:
        ok_n += 1; print("ok   " + name)
    else:
        print("RED  %s -- %s" % (name, str(r)[:260]))
NOW = dt.datetime(2026, 12, 17, 13, 0)
def db(files=(), alerts=(), told=False, late=None):
    c = sqlite3.connect(":memory:"); c.row_factory = sqlite3.Row
    c.executescript("CREATE TABLE mi_file(type,verdict,reason,received_at,pc_verdict);CREATE TABLE marg_report_alert(day,key,kind,text,made_at,sent_at);"
                    "CREATE TABLE order_day_watch(day,state);CREATE TABLE setting(key,value);")
    c.executemany("INSERT INTO mi_file(type,verdict,received_at) VALUES(?,?,?)", files)
    c.executemany("INSERT INTO marg_report_alert(day,key,kind) VALUES(?,?,?)", alerts)
    if told: c.execute("INSERT INTO order_day_watch VALUES('2026-12-17','told')")
    if late: c.execute("INSERT INTO setting VALUES('reports.late_hhmm',?)", (late,))
    return c
FILES = [("PURCHASE_BILLWISE", "VERIFIED", "2026-12-17T08:54:00"), ("PURCHASE_ITEMWISE", "VERIFIED", "2026-12-17T08:56:00"), ("ORDER_PENDING", "VERIFIED", "2026-12-16T14:41:00"),
         ("STOCK_VALUATION", "VERIFIED", "2026-12-03T20:14:00"), ("BATCH_STOCK", "VERIFIED", "2026-12-05T15:20:00")]
def row(key, state, **k): return dict(dict(key=key, state=state, pair=key in ("SALE_BILLWISE", "STOCK_CLOSING"), at="09:52"), **k)
def lists(a=3, b=3, c=3): return [dict(key="SALT_WISE_ITEM_LIST", last="2026-12-09", age_days=a, limit=8), dict(key="CATEGORY_WISE_ITEM_LIST", last="2026-12-02", age_days=b, limit=35),
                                  dict(key="ITEM_MASTER", last="2026-12-03", age_days=c, limit=35)]
def status(rows=None, ol=None):
    return dict(due_day="2026-12-16", rows=rows if rows is not None else [row("SALE_BILLWISE", "ok", count="13 bills"), row("STOCK_CLOSING", "ok", at="09:54", count="395 items")], owner_lists=ol or lists())
def sec(lines, con=None, st=None, now=NOW, pages=(), month=False, seen=(), need=True):
    """sec_sanj itself, his pages and the report states made up."""
    con = con or db(FILES); cx = dict(now=now, tile={}, needs_you=dict(lines=lines, n_items=len(lines)) if need else None, s1272_topics=set(seen))
    def status_(c, t, n):
        if st == "fault": raise RuntimeError("made-up fault")
        return st or status()
    RT.status = status_
    M._sanj_pages = lambda c, x: (list(pages), 0)
    if month: cx["_m"] = M.s1437_month_lines(cx)
    r = M.sec_sanj(con, cx); r["_cx"] = cx
    return r
def N(t, target="stock", cls="warn", **k): return dict(cls=cls, target=target, text=t, **k)
def bar(r, k): return next(b for b in r["bars"] if b["k"] == k)
def alll(b): return b["lines"] + (b.get("more") or {}).get("lines", [])
def txt(l): return str(l["text"]).replace("\u2011", "-")
def find(r, word): return next(((b["k"], l) for b in r["bars"] for l in alll(b) if word in txt(l)), (None, {}))
CASES = [
 ("2 unrecognised file(s) refused since 17-12 08:57 (newest 08:57)", "checks-marg", None, "reports", "/finance/reports/aaj", "b"),
 ("Report refused today 08:57: PURCHASE_BILLWISE -- x (Shavez / Amir to export it again)", "checks-marg", None, "reports", "/finance/reports/aaj", "b"),
 ("Report needed: Marg Stock Issue + Stock Receive \u2014 to confirm Amir's 2 fixes (A, B)", "stock", "/finance/stockcheck/#dk2", "reports", "/finance/stockcheck/#s1073h2", "w"),
 ("Marg's Stock Register for you to take \u2014 1 item: X", "checks-marg", "/finance/sanjeevni/marg-watch/take", "reports", "/finance/sanjeevni/marg-watch/take", "w"),
 ("Sale report missing for 2 counter day(s) since 14-12 (Shavez)", "checks-marg", None, "reports", "/finance/reports/aaj", "b"),
 ("Below zero: 5 items \u2014 not ordered until counted: A \u00b7 B", "stock", "/finance/stockcheck/", "stock", "/finance/stockcheck/#s1073h3", "b"),
 ("Darpan's counts: 1 differ \u2014 A 1 strip short (12-Dec)", "stock", None, "stock", "/finance/stockcheck/#s1073h3", "w"),
 ("Full count due since 06-Nov \u2014 Amir to pick a Sunday", "stock", None, "stock", "/finance/stock/page/hub", "w"),
 ("Expiry watch: 2 stop selling on 1-Jan", "expiry", "/finance/sanjeevni/expiry", "stock", "/finance/sanjeevni/expiry", "w"),
 ("Amir's one-time Marg jobs not done: 6 -- since 27-11 (20 days): A, B", "checks-marg", None, "amir", "/finance/amir/step/6", "w"),
 ("Marg entry differs: KT \u2014 Marg took 1 strip more than voucher 9", "stock", None, "amir", "/finance/stockcheck/#s1073h2", "w"),
 ("Returns waiting for your OK \u2014 7 \u00b7 \u20b92,770 \u00b7 oldest 08-Oct", "returns", None, "money", "/finance/approvals#returnsCard", "w"),
 ("Bank details to type for RAMA -- Amir says its bill is scanned", "checks-marg", None, "money", "/finance/purchase/page/book", "w"),
 ("Bank details to type for KUSH -- Amir says its bill is scanned", "checks-marg", None, "money", "/finance/purchase/page/book", "w"),
 ("Darpan: 2 items where his word and the data differ", "checks-kal", None, "money", "/finance/darpan/kal", "w"),
 ("63 owed back to Darpan", "checks-kal", None, "money", "/finance/darpan/kal", "w"),
 ("Purchase orders: 1 a dealer keeps not sending \u2014 your grouped page", "porders", "/finance/porders/flow", "orders", "/finance/porders/flow", "w"),
 ("An order of 06-12-2026 to SINGHAL was never placed (1 item)", "porders", None, "orders", "/finance/porders?old=1", "w"),
 ("A line no rule names", "scans", "/finance/sanjeevni/not-in-marg", "orders", "/finance/sanjeevni/not-in-marg", "w"),
 ("Another line no rule names", "", None, "money", "/finance/approvals", "w")]
def cases():
    r = sec([N(t, tg, **({"href": h} if h else {})) for t, tg, h, _b, _p, _d in CASES]); bad = []
    for t, _tg, _h, b, p, d in CASES:
        k, l = find(r, t.replace(" -- ", " \u2014 ").replace("(s)", "s")[:29])
        if (k, l.get("href"), l.get("dot")) != (b, p, d): bad.append((t[:30], k, l.get("href"), l.get("dot")))
    return True if not bad else bad[:3]
ck("W01 every line of the list in its own bar, opening its own page, red only where it is wrong or stops work", cases)
def lost():
    r = sec([N(t, tg, **({"href": h} if h else {})) for t, tg, h, _b, _p, _d in CASES]); n = sum(b["n"] for b in r["bars"])
    due = sec([N("63 owed back to Darpan", "checks-kal")], st=status(ol=lists(a=8)))      # a list due today is one more to act on
    if (due["chip"], due["_cx"]["tile"]["sanj_open"]) != ("2 to act", 2): return due["chip"], due["_cx"]["tile"]
    return (n == len(CASES) and r["chip"] == "%d to act" % len(CASES) and r["_cx"]["tile"]["sanj_open"] == len(CASES)) or (n, r["chip"])
ck("W02 no line lost, none twice; the chip and the tile count the same", lost)
ck("W03 the worst colour first, his pages last", lambda: (lambda s: (s == "".join(sorted(s[:-1], key="bwgn".index)) + "n" and s[0] == "b") or s)("".join(b["cls"] for b in sec([N("Below zero: 5 items \u2014 x", "stock"), N("63 owed back to Darpan", "checks-kal")])["bars"])))
ck("W04 the banner: the most urgent first, the same thing counted once, the rest as a number", lambda: (lambda b: b.startswith("5 items below zero, not ordered until counted") and b.endswith("1 more") or b)(
    bar(sec([N("Full count due since 06-Nov \u2014 x"), N("Self-check: look at A"), N("Expiry watch: 2 stop selling", "expiry"), N("Below zero: 5 items \u2014 x")]), "stock")["banner"]))
ck("W05 two dealers' bank details are one banner word", lambda: "details for 2 dealers" in bar(sec([N("Bank details to type for RAMA -- x", "checks-marg"), N("Bank details to type for KUSH -- x", "checks-marg")]), "money")["banner"])
ck("W06 rupees owed carry their sign", lambda: txt(find(sec([N("63 owed back to Darpan", "checks-kal")]), "owed")[1]) == "\u20b963 owed back to Darpan")
def daily(state, now, **k):
    b = bar(sec([], st=status([row("SALE_BILLWISE", state, **k), row("STOCK_CLOSING", "ok", at="09:54", count="395 items")]), now=now), "reports")
    l = next(x for x in alll(b) if txt(x).startswith("Bill-wise sale")); return l["dot"], txt(l), b["cls"]
ck("W07 a daily report in and correct is green, with its count", lambda: daily("ok", NOW, count="13 bills") == ("g", "Bill-wise sale of 16-Dec \u2014 in 09:52, correct \u00b7 13 bills", "g") or daily("ok", NOW, count="13 bills"))
ck("W08 not in: grey before 10:00, red from 10:00", lambda: (daily("due", dt.datetime(2026, 12, 17, 9, 59))[0], daily("due", dt.datetime(2026, 12, 17, 10, 0))[0]) == ("n", "b"))
ck("W09 refused, wrong or unreadable is red and says why", lambda: all(daily(s, NOW, s500=dict(why_en="half the items missing"))[0] == "b" and "half the items missing" in daily(s, NOW, s500=dict(why_en="half the items missing"))[1] for s in ("refused", "bad", "held")))
ck("W10 his own hour is used, not a fixed one", lambda: bar(sec([], con=db(FILES, late="11:30"), st=status([row("SALE_BILLWISE", "due"), row("STOCK_CLOSING", "ok")]), now=dt.datetime(2026, 12, 17, 11, 0)), "reports")["cls"] == "g")
def salt(a): k, l = find(sec([], st=status(ol=lists(a=a))), "Salt-wise"); return l["dot"], txt(l)
ck("W11 the weekly list: in time green, on its day 'due today', then overdue by its days", lambda: (salt(3)[0] == "g" and "next by 22-Dec" in salt(3)[1] and salt(8)[0] == "w" and "due today" in salt(8)[1] and "overdue by 3 days" in salt(11)[1]) or (salt(3), salt(8), salt(11)))
def batch(now, files): return next(x["dot"] for x in alll(bar(sec([], con=db(files), now=now), "reports")) if txt(x).startswith("Batch stock"))
ck("W12 a monthly report: in this month green; not in, grey to the 7th and amber after", lambda: (batch(NOW, FILES), batch(dt.datetime(2027, 1, 5, 12), FILES), batch(dt.datetime(2027, 1, 8, 12), FILES)) == ("g", "n", "w"))
ck("W13 Amir's purchase reports: last good times; owed on his day amber; refused red", lambda: (lambda g, d, r: (g["dot"] == "g" and "bill-wise today 08:54, item-wise today 08:56" in txt(g) and d["dot"] == "w" and r["dot"] == "b") or (g, d, r))(
    *[find(sec([], st=status(status()["rows"] + [row("PURCHASE_BILLWISE", s)] if s else None)), "Purchase reports")[1] for s in (None, "due", "refused")]))
ck("W14 the order sheet: grey, amber only when the day closed with no order, green once in", lambda: [find(sec([], con=c), "Order sheet")[1]["dot"] for c in (db(FILES), db(FILES, told=True), db(FILES + [("ORDER_PENDING", "VERIFIED", "2026-12-17T12:00:00")], told=True))] == ["n", "w", "g"])
AL = [("2026-12-04", "SALE_BILLWISE", "late"), ("2026-12-09", "SALE_BILLWISE", "late"), ("2026-12-09", "STOCK_CLOSING", "late"), ("2026-11-30", "SALE_BILLWISE", "late"), ("2026-12-10", "SALE_BILLWISE", "reader")]
def morn():
    l = find(sec([], con=db(FILES + [("SALE_BILLWISE", "VERIFIED", "2026-12-04T10:01:00"), ("SALE_BILLWISE", "VERIFIED", "2026-12-09T10:48:00")], AL)), "so far")[1]
    return ("on 2 of 17 mornings" in txt(l) and "1 did not come that day" in txt(l) and [r[2] for r in l["table"]["rows"]] == ["10:01", "10:48", "not that day"]) or l
ck("W15 the late mornings: the days the server itself alerted, this month only, when each came", morn)
def dup():
    r = sec([N("Salt list not received for 12 days -- 3 salt corrections unproven (Amir)", "checks-marg")], st=status(ol=lists(a=12))); a = sum("alt" in txt(x) and "list" in txt(x) for x in bar(r, "reports")["lines"])
    r2 = sec([N("Darpan's order sheet refused today: x", "porders", cls="bad")], con=db(FILES, told=True)); return (a == 1 and bar(r2, "reports")["cls"] == "b") or (a, bar(r2, "reports"))
ck("W16 a report said by its own line is not said twice, and the redder word stands", dup)
ck("W17 an unrecognised file of an earlier day is amber", lambda: find(sec([N("2 unrecognised file(s) refused since 16-12 08:57 (newest 08:57)", "checks-marg")]), "unrecognised")[1]["dot"] == "w")
MON_ = [N("November 2026: 1 statement not on the shelf (HDFC Business Regalia)", "bank"), N("Shavez's month-end checklist for November 2026: 10 items open", "bank")]
def month():
    r = sec(MON_, month=True); m = r["_cx"]["_m"]; r0 = sec(MON_)
    return ([x["href"] for x in m] == ["/finance/packs#d_shelf", "/finance/packs#d_chk"] and find(r, "November")[0] is None and find(r, "month-end")[0] is None and find(r0, "month-end")[0] == "money") or (m, find(r, "November"))
ck("W18 the two month-end lines go to The month with their own page -- and stay here if that section failed", month)
def notes():
    p = [N("A this month: 12,468 so far, %d%% above its 90-day pace (13,184 a month)" % n, "porders") for n in (72, 86)] + [N("Goods tapped as arrived on 20-11 from L.K.: no bill scanned, nothing in Marg", "porders", cls="info"), N("Goods tapped as arrived on 03-12 from BASS: no bill scanned, nothing", "porders", cls="info")]
    b = bar(sec(p), "pages"); t = [txt(x) for x in b["more"]["lines"]]
    return (len(t) == 2 and "86%, A 72%" in t[0] and "L.K. (20-11), Bass (03-12)" in t[1] and all(x["dot"] == "n" for x in b["more"]["lines"]) and sec(p)["chip"] == "clear") or t
ck("W19 the information in two short notes, nothing to act on", notes)
def fault():
    r = sec([N("Below zero: 5 items \u2014 x")], st="fault"); b = bar(r, "reports"); r1 = None
    return (b["cls"] == "n" and "could not be read" in txt(alll(b)[0]) and bar(r, "stock")["n"] == 1) or b
ck("W20 the reports unread: that bar says so in grey, the others stand", fault)
def unread():
    r = sec([], need=False); return ("bars" not in r and "could not be read" in txt(r["lines"][0]) and r["cls"] == "n" and r["chip"] == "not read") or r
ck("W21 the list unread: the section as before, saying so", unread)
def broke():
    keep = M.s1437_bars; M.s1437_bars = lambda *a: 1 / 0
    try: r = sec([N("Below zero: 5 items \u2014 x")])
    finally: M.s1437_bars = keep
    return ("bars" not in r and "could not be read" in txt(r["lines"][0]) and any("Below zero" in txt(l) for l in r["lines"])) or r
ck("W22 the bars themselves failing: the plain lines as before, and one line says it", broke)
ck("W23 what Needs you already shows stays out, and is counted", lambda: (lambda r: (find(r, "to approve")[0] is None and r["word"].endswith("1 already in Needs you")) or r["word"])(sec([N("3 days to approve (x)", "days", cls="bad")], seen={"approve"})))
ck("W24 the closed section says its colours and its first things", lambda: (lambda r: (r["cls"] == "b" and r["word"].startswith("1 red \u00b7 1 amber \u2014 5 items below zero")) or r["word"])(sec([N("Below zero: 5 items \u2014 x"), N("63 owed back to Darpan", "checks-kal")])))
H = open(os.path.join(LAY, "owner_console.html"), encoding="utf-8").read()
ck("W25 the page draws the bars, and the plain lines where there are none", lambda: H.count("function barsIn(") == 1 and "if(x.bars&&x.bars.length)barsIn(body,k,x.bars); else" in H and all(("details.sbar.%s>summary" % c) in H for c in "bwg"))
def whole():
    d = tempfile.mkdtemp(prefix="w1437_"); out = os.path.join(d, "r.json")
    try:
        p = subprocess.run([sys.executable, "-W", "ignore", "-B", os.path.join(LAY, "owner_console.py"), "--build", "--db", DB, "--out", out], capture_output=True, text=True, timeout=400, cwd=LAY)
        s = json.load(open(out, encoding="utf-8")); x = s["sections"]["sanj"]
        texts = [txt(l) for b in x["bars"] for l in alll(b)]; mon = [txt(l) for l in s["sections"]["month"]["lines"]]
        plain = [txt(l) for l in x["lines"] if l.get("dot") in ("b", "w") and not l.get("grp") and not l.get("ingrp")]
        miss = [t for t in plain if t not in texts and "\u20b9" + t not in texts and not any(w in t for w in ("alt list", "Marg lists", "Batch Stock", "valuation", "purchase exports"))]
        nolink = [t for b in x["bars"] for l in b["lines"] for t in [txt(l)] if not str(l.get("href") or "").startswith("/finance/")]
        if miss or nolink or not any(b["k"] == "reports" for b in x["bars"]): return (miss[:3], nolink[:3])
        twice = [t for t in mon if t in texts]
        print("     reading: %s | %s | %s" % (x["chip"], x["cls"], x["word"])); return not twice or twice
    finally: shutil.rmtree(d, ignore_errors=True)
ck("W26 one whole reading on the copy: bars made, every line to act on is there with its page, none also under The month", whole)
print("WALK %d/%d" % (ok_n, all_n))

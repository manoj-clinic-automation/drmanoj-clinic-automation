#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_expense.py -- S1746_NK_REAL_EXPENSES (NK Pathology, session 829, 30-Dec-2026; D1768). His words, 30-Dec-2026: the reagents come from the scanned NK bills,
not from a fixed figure; bills still missing will be scanned soon; "add a miscellaneous expenses section which can be filled manually".

  month_bills(R, ym)   the lab's scanned bills of a month as rows for expense_feed.py (the one writer of expense_month): reagents, advertisements, any other
  misc(con, ym)        what he typed by hand for a month, as one row for the same table
  section(...)         the expense section of NK's My revenue page: the SAME lines as on Net profit (group_revenue.lines), then the net after expenses
  api()                POST /finance/lab/month/expense, his login only: type a miscellaneous expense, take it back, mark a month's bills as complete, read the bills now

WHICH BILLS. The Scan App's pathology lane, by the Scan App's own rules (expense_doors.lane_rows): live papers, no duplicate, no joined page, no receipt or
statement, a challan only when it is final; the month by its own MONTH_OF, read out of clinic_papers.py so that there is one rule. The lane's total is set beside the
door's own; when the two differ the month says so. assets.db is opened read-only.
ONCE ONLY. A paper that is already on a line of its own is left out and named: the waste company's bill (Biomedical waste), a machine's AMC (spread over its year).
A machine bought on NK's bills is NK's, a line of its own in the month it was bought (S1748; his word 19:21, 30-Dec-2026: NK paid for the electrolyte machine).
WHAT OUTSIDE LABS CHARGE (S1748; outside(R, ym), the feed's source 'lab_out'): first Agilus's own bills (agilus_line, by the test's date), all of them; then every
test Labmate has as sent out that is on no such bill, at its rate: the cost he typed in the test master, else what Agilus last billed for it. A bill's line and a test
are one when they are the same test within ten days, so nothing counts twice. A test without a rate is counted by number and named, never taken as 0; he types the
rate on My revenue and it is kept in the test master (lab_master.save), the one place for a test's cost. DTH's patients are in it: the outside lab charges NK for them too.
A bill of MDC or Charak scanned in the pathology lane takes the place of the rates of that lab's tests in its month.
GOODS RETURNED WITH NO CHANGED BILL (S1752; his word 20:29, 30-Dec-2026, on Gaurav 2217): a row of lab_expense_entry, kind 'return', names the bill, its total and
what went back. It is taken off the reagents of the bill's month and said beside the supplier, with the bill's own total. It ends by itself, so that nothing is taken
off twice: when a credit note is joined to the bill, when the bill's amount is changed, or when a later paper with the same number comes (the later one counts).
A MONTH THAT IS NOT COMPLETE IS SAID (basis 'part'): a supplier who bills nearly every month has none in it, or a paper has no amount. He can mark it complete."""
import ast
import datetime as dt
import html
import json
import os
import re
import sqlite3

import expense_feed as F

KIT = "S1752_NK_RETURNED_KITS"
ASSETS = os.environ.get("LAB_ASSETS_DB") or "/root/assetapp/assets.db"
PAPERS = os.environ.get("LAB_CLINIC_PAPERS") or "/root/assetapp/clinic_papers.py"
SRC, TYPED = "the scanned bills of NK Pathology", "typed by you on My revenue"
OFTEN = 4                                                                  # a supplier with bills in so many months is expected in every month
KINDS = (("outlab", r"agilus|\bsrl\b|\bmdc\b|charak"), ("ads", r"shivam comm|amar ujala|advert|newspaper|wanted"), ("waste", r"envirad|medical waste|biomedical"), ("amc", r"m[eé]rieux|\bamc\b|annual maintenance"),
         ("stationery", r"stationer"), ("reag", r"aastha|gaurav|prachi|reagent|\bkits?\b|strips?\b|vial|\btubes?\b|control|calibrat|diluent|cartridge|serum|media\b"))
MACHINE = re.compile(r"\bmachine\b|analy[sz]er", re.I)
esc = lambda x: html.escape(str(x if x is not None else ""), quote=True)   # noqa: E731
_M = {"at": None, "sql": ""}


# ------------------------------------------------------------------------------------------------- the scanned bills
def month_of():
    """The Scan App's own SQL for the month of a paper (clinic_papers.MONTH_OF), read out of its file: only the plain assignments it is made of are run."""
    at = os.stat(PAPERS).st_mtime_ns
    if _M["at"] != at:
        with open(PAPERS, encoding="utf-8") as fh:
            tree = ast.parse(fh.read())
        ns = {"__builtins__": {}}
        for x in tree.body:
            if isinstance(x, ast.Assign) and len(x.targets) == 1 and isinstance(x.targets[0], ast.Name) and re.match(r"^[A-Z0-9_]+$", x.targets[0].id) and not any(isinstance(y, (ast.Call, ast.Attribute)) for y in ast.walk(x.value)):
                try:
                    exec(compile(ast.Module([x], []), "clinic_papers", "exec"), ns)                                                     # noqa: S102 -- constants only: no call, no attribute, no builtins
                except Exception:                                          # noqa: BLE001 -- a constant made of something else: not needed here
                    continue
                if x.targets[0].id == "MONTH_OF":
                    break
        if not isinstance(ns.get("MONTH_OF"), str):
            raise RuntimeError("the Scan App's month rule could not be read")
        _M.update(at=at, sql=ns["MONTH_OF"])
    return _M["sql"]


def kind_of(vendor, items):
    """(what a bill is for, True when it bought a machine)."""
    v, t = str(vendor or "").lower(), " ".join(items).lower()
    machine = bool(items) and bool(MACHINE.search(items[0]))
    for k, rx in KINDS:
        if re.search(rx, v):
            return ("machine" if machine else k), machine
    for k, rx in KINDS:
        if re.search(rx, t):
            return ("machine" if machine else k), machine
    return ("machine" if machine else "other"), machine


def who(v):
    w = re.sub(r"[^A-Za-z ]", "", str(v or "")).split()
    return " ".join(x.capitalize() for x in w[:1]) or "No name"


def open_bills():
    a = sqlite3.connect("file:%s?mode=ro" % ASSETS, uri=True, timeout=15)
    a.row_factory = sqlite3.Row
    return a


def bills(a):
    """Every paper of the lane that counts: [{ym, vendor, kind, p or None, id}], and the papers with no amount that may still become a bill."""
    mo = month_of()
    live = "b.status<>'rejected' AND b.dup_of IS NULL AND b.page_of IS NULL"
    held = set(r[0] for r in a.execute("SELECT bill_id FROM rm_job_paper WHERE COALESCE(voided_at,'')=''"))
    held |= set(r[0] for r in a.execute("SELECT bill_id FROM assets WHERE bill_id IS NOT NULL AND COALESCE(kind,'Asset')<>'Consumable' AND COALESCE(category,'')<>'Document / Licence'"))
    items = {}
    for i, n in a.execute("SELECT bill_id, item_name FROM bill_items ORDER BY id"):
        items.setdefault(i, []).append(str(n or ""))
    out, blank = [], []
    for r in a.execute("SELECT b.id, b.vendor, b.bill_no, b.total_amount, COALESCE(b.doc_kind,'bill') dk, COALESCE(b.challan_state,'') cs, " + mo + " ym FROM bills b WHERE b.lane='lab_purchase' AND " + live + " ORDER BY b.id"):
        if r["id"] in held or r["dk"] in ("receipt", "statement", "credit_note"):
            continue
        k, _m = kind_of(r["vendor"], items.get(r["id"], []))
        x = dict(id=r["id"], ym=r["ym"], vendor=who(r["vendor"]), no=str(r["bill_no"] or "").strip(), kind=k, p=None if r["total_amount"] is None else int(round(float(r["total_amount"]) * 100)))
        if r["dk"] == "challan" and r["cs"] != "final":
            if x["p"] is None and k != "stationery":
                blank.append(x)
            continue
        out.append(x)
        if x["p"] is None and k != "stationery":
            blank.append(x)
    for r in a.execute("SELECT b.id, b.total_amount, h.vendor, h.id hid, " + mo + " ym FROM credit_note c JOIN bills b ON b.id=c.cn_bill_id AND COALESCE(b.created_at,'')=c.cn_created_at JOIN bills h ON h.id=c.against_bill_id "
                       "AND COALESCE(h.created_at,'')=c.against_created_at WHERE c.voided_at='' AND b.doc_kind='credit_note' AND " + live + " AND h.status<>'rejected' AND h.dup_of IS NULL AND h.lane='lab_purchase'"):
        if r["hid"] not in held and r["total_amount"] is not None:
            out.append(dict(id=r["id"], against=r["hid"], ym=r["ym"], vendor=who(r["vendor"]), kind=kind_of(r["vendor"], items.get(r["hid"], []))[0], p=-abs(int(round(float(r["total_amount"]) * 100)))))
    return out, blank


def returned(con, B):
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
    """The reagent suppliers who bill nearly every month."""
    by = {}
    for x in B:
        if x["kind"] == "reag" and x["p"]:
            by.setdefault(x["vendor"], set()).add(x["ym"])
    return sorted(v for v, ms in by.items() if len(ms) >= OFTEN)


def marked(con, m):
    try:
        return con.execute("SELECT 1 FROM lab_expense_entry WHERE kind='complete' AND ym=? AND gone_at IS NULL LIMIT 1", (m,)).fetchone() is not None
    except sqlite3.OperationalError:
        return False


def month_bills(R, m):
    """expense_feed's source 'lab_bills'."""
    got = getattr(R, "_lab_bills", None)
    if got is None:
        a = open_bills()
        try:
            got = R._lab_bills = bills(a)
        finally:
            a.close()
    B, blank = got
    mine = [x for x in B if x["ym"] == m and x["p"] is not None]
    tot = lambda *k: sum(x["p"] for x in mine if x["kind"] in k)           # noqa: E731
    reag = [x for x in mine if x["kind"] == "reag"]
    by = {}
    for x in reag:
        by[x["vendor"]] = by.get(x["vendor"], 0) + x["p"]
    back = [x for x in returned(R.con, B) if x["ym"] == m]                 # S1752
    for x in back:
        by[x["vendor"]] = by.get(x["vendor"], 0) - x["p"]
    net = tot("reag") - sum(x["p"] for x in back)
    said, miss, run, done = [" · ".join("%s %s%s" % (v, F._rs(p), "".join(" (%s)" % x["said"] for x in back if x["vendor"] == v)) for v, p in sorted(by.items()))] if by else [], [], m == F.today().isoformat()[:7], marked(R.con, m)
    no = [v for v in regular(B) if v not in by]
    if no:
        miss.append("no bill of %s" % " or ".join(no))
    n = sum(1 for x in blank if x["ym"] == m)
    if n:
        miss.append("%d paper%s with no amount" % (n, "" if n == 1 else "s"))
    door = R.scan("/papers/api/lanes", m)
    if door is not None:                                                   # the lane's own total, by the Scan App itself
        d = next((int(x["paid_p"] or 0) + int(x["unpaid_p"] or 0) for x in door["lanes"] if x["lane"] == "pathology" and x["unit"] == "lab"), 0)
        s = sum(x["p"] for x in mine)
        if min(abs(d - s), abs(d - s + tot("stationery"))) > 100:
            miss.append("the Scan App counts ₹ %s for the lab, this reading ₹ %s" % (F._rs(d), F._rs(s)))
            done = False
    if done:
        basis, amount = "feed", net
        said.append("you marked this month's bills as complete")
    elif not reag:
        basis, amount = "wait", None
        miss = (["no reagent bill is scanned for this month yet"] + [x for x in miss if not x.startswith("no bill of")])
    else:
        basis, amount = "part" if miss or run else "feed", net
    if miss and not done:
        said.append(("INCOMPLETE: " if reag else "") + ", ".join(miss))
    elif run and reag and not done:
        said.append("the month is still running")
    out = [F.row("lab", "reag", "Reagents, kits and consumables", amount, basis, SRC, " · ".join(said)[:215])]
    for k, h, nm in (("ads", "bills_ads", "Advertisements for staff"), ("other", "bills_other", "Other scanned bills of the lab")):
        if any(x["kind"] == k for x in mine):
            out.append(F.row("lab", h, nm, tot(k), "feed", SRC, " · ".join("%s %s" % (x["vendor"], F._rs(x["p"])) for x in mine if x["kind"] == k)[:215]))
    if tot("machine"):
        out.append(F.row("lab", "bills_machine", "Machine bought, one time", tot("machine"), "feed", SRC, " · ".join("%s %s" % (x["vendor"], F._rs(x["p"])) for x in mine if x["kind"] == "machine")[:215]))
    return out


# ------------------------------------------------------------------------------------------------- the tests that go to outside labs (S1748)
# (what the outside lab charges as one thing, its name, the test master's ids in it, its name on Agilus's bill)
ONE = (("iron", "Iron and TIBC", ("lm:G02S01T61", "lm:G01S01T33", "iron studies"), r"IRON"), ("lbc", "LBC (liquid Pap)", ("x:lbc",), r"\bLBC\b"),
       ("ana", "ANA", ("lm:G08S01T34",), r"\bANA\b|ANTI NUCLEAR"), ("psa", "PSA", ("lm:G08S01T51",), r"PROSTATE"), ("hla", "HLA-B27", ("lm:G08S01T98",), r"HLA"),
       ("e2", "Estradiol (E2)", ("lm:G06S01T13",), r"ESTRADIOL"), ("ca125", "CA 125", ("lm:G08S01T90",), r"CA 125"), ("ige", "Total IgE", ("x:total ige",), r"\bIGE\b"),
       ("ferritin", "Ferritin", ("x:ferritin",), r"FERRITIN"), ("cortisol", "Cortisol", ("x:cortisol",), r"CORTISOL"), ("testo", "Testosterone", ("x:testosterone",), r"TESTOSTERONE"),
       ("prog", "Progesterone", ("lm:G06S01T11",), r"PROGESTERONE"), ("homa", "HOMA", ("x:homa",), r"HOMEOSTATIC|\bHOMA\b"), ("apla", "APLA total profile", ("x:apla",), r"\bAPLA\b"),
       ("tb", "TB Gold (IGRA)", ("x:tb gold",), r"IGRA|TBFERON"), ("dual", "Dual marker", ("x:dual marker",), r"DOUBLE|DUAL"), ("fshlh", "FSH and LH", (), r"FSH & LH"))
ALSO = {"LBC": "x:lbc"}                                                    # Labmate books it on the PAP smear's code
NEAR = 10                                                                  # days between Labmate's bill and the outside lab's


def sent(LM, c, M):
    """Every test sent out since the first month: [{day, key, name, lab, id}], as Labmate has it; a pair the outside lab charges as one is one."""
    J, code = LM.J, {}
    for t in M["tests"]:
        for k in [k[3:] for k in t["keys"] if k.startswith("lm:")] + [x[0] for x in t["lm"]] + [x[0] for x in t.get("twin", [])]:
            code.setdefault(k, t["id"])
    of, D, left = dict((i, (k, n)) for k, n, ids, _rx in ONE for i in ids), {}, 0
    D, left = LM.days(c, [d for m in F.months() for d in LM.span(m)])
    if left:
        raise RuntimeError("%d days of the lab are still to be read" % left)
    out = []
    for d in sorted(D):
        for r in D[d]["rows"]:
            if r["w"] or not r["k"]:
                continue
            got = {}
            for x in J.tests_of(c, *r["k"].split("|", 1)):
                if not x[3]:
                    continue
                i = ALSO.get(x[1]) or code.get(x[0]) or ""
                t = M["by"].get(i)
                key, name = of.get(i) or (i or "code:" + x[0], t["name"] if t else x[1])
                lab = t["w"] if t and t["w"] != "NK" else "Agilus"
                got[key] = dict(day=d, key=key, name=name, lab=lab, id=i if t else "")
            pair = [k for k in ("lm:G06S01T03", "lm:G06S01T05") if k in got]
            if len(pair) == 2:
                for k in pair:
                    got.pop(k)
                got["fshlh"] = dict(day=d, key="fshlh", name="FSH and LH", lab="Agilus", id="")
            out += got.values()
    return out


def agilus(con):
    """Agilus's own bills, line by line: [{day, key or '', p}]."""
    out = []
    for d, t, p in con.execute("SELECT test_date, test, amount_paise FROM agilus_line WHERE amount_paise IS NOT NULL AND test_date IS NOT NULL ORDER BY test_date, id"):
        s = re.sub(r"[^A-Z0-9& ]+", " ", str(t or "").upper())
        out.append(dict(day=d[:10], p=int(p), key=next((k for k, _n, _i, rx in ONE if re.search(rx, s)), "")))
    return out


def out_all(R):
    """The whole of it, worked out once a run: {ym: {key: {...}}}, the bills' lines of each month."""
    if getattr(R, "_lab_out", None) is not None:
        return R._lab_out
    import lab_master as LA                                                # noqa: PLC0415
    import lab_month as LM                                                 # noqa: PLC0415
    c = sqlite3.connect("file:%s?mode=ro" % LM.J.LAB_DB, uri=True, timeout=20)
    try:
        M = LA.master(c)
        S = sent(LM, c, M)
    finally:
        c.close()
    A, day, last = agilus(R.con), dt.date.fromisoformat, {}
    for a in A:
        if a["key"]:
            last[a["key"]] = (a["p"], "Agilus's bill of %s" % a["day"])
    for s in S:                                                            # the nearest free line of the same test
        fit = [a for a in A if a["key"] == s["key"] and not a.get("used") and abs((day(a["day"]) - day(s["day"])).days) <= NEAR]
        if fit:
            min(fit, key=lambda a: abs((day(a["day"]) - day(s["day"])).days))["used"] = s["billed"] = True
    ids = dict((k, i) for k, _n, i, _rx in ONE)

    def rate(k, i):
        for x in ids.get(k) or (i,):
            v = (M["by"].get(x) or {}).get("cost") or {}
            if v.get("now_by") and v.get("now") is not None:               # typed by him or Dr Bhawna; a figure of the first list alone is not a rate
                return int(round(v["now"] * 100)), "typed"
        return last.get(k) or (None, "")
    got = dict((m, {}) for m in F.months())
    for s in S:
        e = got[s["day"][:7]].setdefault(s["key"], dict(name=s["name"], lab=s["lab"], id=s["id"] or (ids.get(s["key"]) or ("",))[-1], n=0, billed=0, rate=rate(s["key"], s["id"])))
        e["n"] += 1
        e["billed"] += int(bool(s.get("billed")))
    R._lab_out = got, dict((m, [a for a in A if a["day"][:7] == m]) for m in got)
    return R._lab_out


def outside(R, m):
    """expense_feed's source 'lab_out': one row, and the month's tests in lab_outside_month."""
    got, bl = out_all(R)
    a = open_bills()
    try:
        B, _blank = getattr(R, "_lab_bills", None) or bills(a)
    finally:
        a.close()
    paper = {}
    for x in B:
        if x["ym"] == m and x["kind"] == "outlab" and x["p"] and x["vendor"].lower() not in ("agilus", "srl"):                                   # Agilus's bills come by e-mail and are counted already
            paper[x["vendor"].lower()] = paper.get(x["vendor"].lower(), 0) + x["p"]
    F.ensure(R.con)
    R.con.execute("DELETE FROM lab_outside_month WHERE ym=?", (m,))
    ag, est, k, no = sum(x["p"] for x in bl[m]), 0, 0, []
    for key, e in sorted(got[m].items()):
        R.con.execute("INSERT INTO lab_outside_month (ym, key, name, lab, n, billed, rate_p, rate_from, save_id) VALUES (?,?,?,?,?,?,?,?,?)", (m, key, e["name"], e["lab"], e["n"], e["billed"], e["rate"][0], e["rate"][1], e["id"]))
        n = e["n"] - e["billed"]
        if not n or e["lab"].lower() in paper:
            continue
        if e["rate"][0] is None:
            no.append((n, e["name"]))
        else:
            est, k = est + n * e["rate"][0], k + n
    p, said = ag + est + sum(paper.values()), []
    if bl[m]:
        said.append("Agilus billed %s for %d test%s" % (F._rs(ag), len(bl[m]), "" if len(bl[m]) == 1 else "s"))
    said += ["%s's scanned bill %s" % (v.upper() if len(v) < 4 else v.capitalize(), F._rs(x)) for v, x in sorted(paper.items())]
    if k:
        said.append("%d %stest%s at the lab's rate %s" % (k, "more " if bl[m] else "", "" if k == 1 else "s", F._rs(est)))
    if no:
        n = sum(x for x, _n in no)
        said.append("INCOMPLETE: %d test%s without a rate: %s" % (n, "" if n == 1 else "s", ", ".join("%s %d" % (nm, x) for x, nm in sorted(no, reverse=True))))
    return [F.row("lab", "outside", "Tests sent to outside labs", None if no and not p else p, "wait" if no and not p else "part" if no else "feed", "Agilus's bills, and the rates outside labs charge", " · ".join(said)[:215] or "no test was sent out")]


def no_rate(con, m):
    """The tests sent out that have no rate yet, over all months: [{id, name, lab, n, here}], and the rates in use."""
    try:
        xs = con.execute("SELECT key, MAX(name), MAX(lab), SUM(n), SUM(n - billed), SUM(CASE WHEN ym=? THEN n ELSE 0 END), MAX(rate_p), MAX(rate_from), MAX(save_id) FROM lab_outside_month GROUP BY key ORDER BY 5 DESC, 2", (m,)).fetchall()
    except sqlite3.OperationalError:
        return [], []
    f = lambda r: dict(key=r[0], name=r[1], lab=r[2], n=r[3], left=r[4], here=r[5], rate=r[6], how=r[7], id=r[8])                          # noqa: E731
    return [f(r) for r in xs if r[6] is None and r[4]], [f(r) for r in xs if r[6] is not None]


def save_rates(u, j):
    """The rates he typed, into the test master (one store). -> (what went wrong or '', how many)"""
    import lab_master as LA                                                # noqa: PLC0415
    con = sqlite3.connect("file:%s?mode=ro" % F.DB, uri=True, timeout=20)
    try:
        may = set(x["id"] for x in no_rate(con, "")[0] if x["id"])
    finally:
        con.close()
    want = {}
    for i, v in (j if isinstance(j, dict) else {}).items():
        s = str(v if v is not None else "").replace(",", "").replace("₹", "").strip()
        if not s:
            continue
        if i not in may:
            return "This test has its rate already. Open the page again.", 0
        if not re.match(r"^\d{1,5}(\.\d{1,2})?$", s) or not 0 < float(s) <= 50000:
            return "Please type the rate as a number of rupees.", 0
        want[i] = {"now": s, "em": s}
    if not want:
        return "Please type a rate first.", 0
    c = LA.P.con_ro()
    try:
        ver = LA.master(c)["ver"]
    finally:
        c.close()
    r, code = LA.save({"ver": ver, "rates": {}, "cards": {}, "costs": want, "packs": []}, u)
    return ("" if code == 200 else (r.get_json(silent=True) or {}).get("error") or "Not saved."), len(want)


def out_html(LM, con, m, own):
    """On My revenue: the tests without a rate, a box for each; the rates in use folded below."""
    no, have = no_rate(con, m)
    if not no and not have:
        return ""
    h = "<h2 id=outside>Tests sent to outside labs%s</h2>" % (": %d without a rate" % len(no) if no else "")
    if no:
        h += "<div class=sm>Type what the outside lab charges us for one test. It is used for every month, on this page and on Net profit.</div>"
        h += LM.table(["Test", "Lab", ">Sent since April", ">This month"] + (["Charges us ₹"] if own else []), [("", [esc(x["name"]), esc(x["lab"]), str(x["n"]), str(x["here"])] + (
            ["<input class=xr data-i='%s' inputmode=decimal style='width:110px' aria-label='What the outside lab charges for %s'>" % (esc(x["id"]), esc(x["name"])) if x["id"] else "not in the test list"] if own else [])) for x in no])
        if own:
            h += ("<div class='f np'><button class='b g' onclick=\"var o={};document.querySelectorAll('.xr').forEach(function(i){if(i.value.trim())o[i.dataset.i]=i.value});ex({rates:o},this)\">Save the rates</button></div>")
    if have:
        h += "<details><summary>Rates in use · %d</summary>%s<div class=sm>To change one, type it under “Costs us” in <a href='/finance/lab/tests/costs'>What each test costs us</a>.</div></details>" % (len(have), LM.table(
            ["Test", "Lab", ">Sent since April", ">Charges us ₹", "From"], [("", [esc(x["name"]), esc(x["lab"]), str(x["n"]), LM.inr(x["rate"] / 100.0), esc("typed" if x["how"] == "typed" else x["how"])]) for x in have]))
    return h


# ------------------------------------------------------------------------------------------------- what he types by hand
def typed(con, m):
    try:
        return [dict(id=r[0], what=r[1], p=int(r[2]), at=r[3]) for r in con.execute("SELECT id, what, amount_p, at FROM lab_expense_entry WHERE kind='misc' AND ym=? AND gone_at IS NULL ORDER BY id", (m,))]
    except sqlite3.OperationalError:
        return []


def misc(R, m):
    """expense_feed's source 'lab_misc'."""
    xs = typed(R.con, m)
    return [F.row("lab", "misc", "Miscellaneous, typed by hand", sum(x["p"] for x in xs), "feed", TYPED, " · ".join("%s %s" % (x["what"], F._rs(x["p"])) for x in xs)[:215] or "nothing typed for this month")]


def act(con, u, j):
    """One tap -> (what went wrong or '', the months to read again, the sources)."""
    now, cur = F.now().strftime("%Y-%m-%d %H:%M:%S"), F.today().isoformat()[:7]
    if j.get("read"):
        return "", None, ("lab_bills", "lab_out")
    if "rates" in j:
        bad, _n = save_rates(u, j["rates"])
        return bad, None, ("lab_out",)
    if "drop" in j:
        r = con.execute("SELECT ym FROM lab_expense_entry WHERE id=? AND kind='misc' AND gone_at IS NULL", (int(j["drop"]) if str(j["drop"]).isdigit() else 0,)).fetchone()
        if not r:
            return "This line is not there any more. Open the page again.", None, ()
        con.execute("UPDATE lab_expense_entry SET gone_at=?, gone_by=? WHERE id=?", (now, u, int(j["drop"])))
        return "", [r[0]], ("lab_misc",)
    m = str(j.get("m") or "")
    if not re.match(r"^20\d\d-(0[1-9]|1[0-2])$", m) or not F.START <= m <= cur:
        return "This month is not right. Open the page again.", None, ()
    if "complete" in j:
        if str(j["complete"]) == "1":
            if m == cur:
                return "The month is still running.", None, ()
            if not marked(con, m):
                con.execute("INSERT INTO lab_expense_entry (ym, kind, what, amount_p, who, at) VALUES (?, 'complete', '', 0, ?, ?)", (m, u, now))
        else:
            con.execute("UPDATE lab_expense_entry SET gone_at=?, gone_by=? WHERE ym=? AND kind='complete' AND gone_at IS NULL", (now, u, m))
        return "", [m], ("lab_bills",)
    what = re.sub(r"\s+", " ", str(j.get("what") or "")).strip()[:80]
    if len(what) < 2:
        return "Please type what it was for.", None, ()
    try:
        p = int(round(float(str(j.get("amount") or "").replace(",", "").replace("₹", "").strip()) * 100))
    except (ValueError, OverflowError):
        return "Please type the rupees as a number.", None, ()
    if not 0 < p <= 500000000:
        return "Please type the rupees as a number.", None, ()
    con.execute("INSERT INTO lab_expense_entry (ym, kind, what, amount_p, who, at) VALUES (?, 'misc', ?, ?, ?, ?)", (m, what, p, u, now))
    return "", [m], ("lab_misc",)


def api():
    from flask import jsonify, request                                     # noqa: PLC0415
    import lab_staff as LS                                                 # noqa: PLC0415
    u = LS.user()
    j = request.get_json(silent=True) if request.is_json else None
    if not isinstance(j, dict):
        return jsonify(ok=False, error="JSON only"), 415
    if not LS.is_owner(u):
        return jsonify(ok=False, error="Only Dr Manoj can do this."), 403
    c = F.connect()
    try:
        F.ensure(c)
        bad, ms, src = act(c, u, j)
    finally:
        c.close()
    if bad:
        return jsonify(ok=False, error=bad), 400
    d = F.read_all("NK, %s" % u, only=src, ms=ms, wait=10)
    if not d.get("ok") or d.get("failed"):
        return jsonify(ok=False, error="Kept, but the expense table could not be refreshed just now. It is read again tonight." if not j.get("read") else "The bills could not be read just now."), 503
    return jsonify(ok=True)


# ------------------------------------------------------------------------------------------------- the section on My revenue
JS = ("<script>function ex(b,el){var s=document.getElementById('exsay');if(el)el.disabled=true;s.className='sm';s.textContent='Saving…';fetch('/finance/lab/month/expense',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)})"
      ".then(function(r){return r.json()}).then(function(j){if(j.ok)location.reload();else{if(el)el.disabled=false;s.textContent=j.error||'Not saved.';s.className='bad'}}).catch(function(){if(el)el.disabled=false;s.textContent='No connection. Not saved.';s.className='bad'})}</script>")


def section(LM, m, net, own):
    """(html, the net after expenses or None). LM = lab_month, whose table() and inr() draw it; the lines are Net profit's own."""
    import group_revenue as G                                              # noqa: PLC0415 -- one list of lines for both pages
    con = sqlite3.connect("file:%s?mode=ro" % F.DB, uri=True, timeout=20)
    try:
        L, xs, done, last, tail = G.lines("lab", F.month_rows(con, m)), typed(con, m), marked(con, m), F.last_run(con), out_html(LM, con, m, own)
    finally:
        con.close()
    run = m == F.today().isoformat()[:7]
    h = "<section id=expenses><h2>4 · Expenses of the month%s</h2>" % (", so far" if run else "")
    if not L:
        return h + "<div class=bad>The expenses have not been read yet.</div></section>", None
    word = {"feed": "", "std": "your set figure", "wait": "<b class=bad>to come</b>", "part": "<b class=bad>incomplete</b>"}
    rows = [("", [esc(x["name"]) + ("<div class=sm>%s</div>" % esc(x["note"]) if x["note"] else ""), word.get(x["basis"], ""), "—" if x["p"] is None else LM.inr(x["p"] / 100.0)]) for x in L]
    exp = sum(x["p"] for x in L if x["p"] is not None) / 100.0
    short = [x["name"].split(":")[0].split(" — ")[0] for x in L if x["p"] is None or x["basis"] == "part"]
    h += LM.table(["Expense", "", ">₹"], rows + [("to", ["Expenses" + (" so far" if run or short else ""), "", LM.inr(exp)])])
    if short:
        h += "<div class=bad role=status>Not final: %s. The net below will come down when the rest is in.</div>" % esc(", ".join(short))
    h += "<div class=sm>The same lines and figures as on Net profit. Scanned bills are read every night%s.</div>" % (", last on %s" % esc(last["at"][:16]) if last else "")
    if own:
        ask = any(x["key"] == "reag" and x["basis"] in ("part", "wait") for x in L)
        h += "<div class='f np'><button class=b onclick='ex({read:1},this)'>Read the scanned bills now</button>%s</div>" % (
            "<button class=b onclick=\"ex({m:'%s',complete:0},this)\">Not complete after all</button>" % m if done else "<button class=b onclick=\"ex({m:'%s',complete:1},this)\">All bills of this month are scanned</button>" % m if ask and not run else "")
        h += tail + "<h2>Miscellaneous expenses, typed by hand</h2>"
        if xs:
            h += LM.table(["What for", ">₹", ""], [("", [esc(x["what"]), LM.inr(x["p"] / 100.0), "<button class='b np' onclick='ex({drop:%d},this)'>Remove</button>" % x["id"]]) for x in xs])
        h += ("<div class='f np'><label>What for<input id=exw maxlength=80></label><label>Amount ₹<input id=exa inputmode=decimal style='width:130px'></label><button class='b g' onclick=\"ex({m:'%s',what:document.getElementById('exw').value,amount:document.getElementById('exa').value},this)\">Add to %s</button></div>"
              % (m, esc(LM.name(m)))) + "<div id=exsay role=status class=sm></div>" + JS
    else:
        h += tail
    h += "</section>"
    after = round(net - exp, 2)
    h += "<section class=z><h2>5 · Net profit of the lab%s</h2>%s<div class=sm>Work done in the month less the expenses of the same month.</div></section>" % (
        ", so far" if run or short else "", LM.two([("", "Net revenue, by work done", LM.inr(net)), ("", "less expenses", "− " + LM.inr(exp)), ("to", "Net profit", LM.inr(after))]))
    return h, after


if __name__ == "__main__":                                                 # reads only: every paper of the lane, what it was taken for
    a_ = open_bills()
    B_, k_ = bills(a_)
    for x_ in sorted(B_, key=lambda z: (z["ym"] or "", z["id"])):
        print(json.dumps(x_, ensure_ascii=False))
    print("no amount:", [(x_["id"], x_["ym"], x_["vendor"]) for x_ in k_], "regular:", regular(B_), dt.date.today())

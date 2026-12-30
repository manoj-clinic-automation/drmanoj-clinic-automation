#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_s1748.py LIVE_DIR OUT_DIR -- anchored edits of the live files; each anchor exactly once, each file at its pin."""
import hashlib
import os
import sys

SRC, OUT = sys.argv[1:3]
PINS = {"expense_feed.py": "2e63907d112e5c3d258764ef61b2f591", "group_revenue.py": "1d32e790e6dc6cc162b7bc4f109eb7ef", "lab_month.py": "1acaab0778b0b00e3c9899b03d7e7bb3", "lab_expense.py": "210419b1c67167771f97e34f067f7fb8"}
EDITS = {
    "expense_feed.py": [
        ('KIT = "S1746_NK_REAL_EXPENSES"\n', 'KIT = "S1748_NK_OUTSIDE_LABS"\n'),
        ('    procroom     the Scan App\'s /procroom/api/fy: the Procedure',
         '    lab_out      S1748: what outside labs charge for the tests NK sends (lab_expense.outside): Agilus\'s own bills, then the rate of each test not on a bill\n'
         '    procroom     the Scan App\'s /procroom/api/fy: the Procedure'),
        ('    "amount_p INTEGER NOT NULL DEFAULT 0, who TEXT NOT NULL, at TEXT NOT NULL, gone_at TEXT, gone_by TEXT)",\n',
         '    "amount_p INTEGER NOT NULL DEFAULT 0, who TEXT NOT NULL, at TEXT NOT NULL, gone_at TEXT, gone_by TEXT)",\n'
         '    "CREATE TABLE IF NOT EXISTS lab_outside_month (ym TEXT NOT NULL, key TEXT NOT NULL, name TEXT NOT NULL, lab TEXT NOT NULL, n INTEGER NOT NULL, billed INTEGER NOT NULL, "\n'
         '    "rate_p INTEGER, rate_from TEXT NOT NULL DEFAULT \'\', save_id TEXT NOT NULL DEFAULT \'\', PRIMARY KEY (ym, key))",\n'),
        ('def s_lab_misc(R, m):\n', 'def s_lab_out(R, m):\n    import lab_expense as X                                               # noqa: PLC0415\n    return X.outside(R, m)\n\n\ndef s_lab_misc(R, m):\n'),
        ('("lab_misc", "NK\'s typed expenses", s_lab_misc),\n', '("lab_misc", "NK\'s typed expenses", s_lab_misc),\n           ("lab_out", "NK\'s tests sent to outside labs", s_lab_out),\n'),
    ],
    "group_revenue.py": [
        ('KIT = "S1746_NK_REAL_EXPENSES"\n', 'KIT = "S1748_NK_OUTSIDE_LABS"\n'),
        ('        take("reag", None, ["reag"])\n', '        take("reag", None, ["reag"])\n        take("outside", None, ["outside"])                                 # S1748: what outside labs charge\n'),
    ],
    "lab_month.py": [
        ('NOT_YET = "Not taken off in these figures: what we pay outside labs for the tests we send out."',
         'NOT_YET = "What outside labs charge for the tests we send out is not taken off here: it stands with the month\'s expenses."             # S1748'),
        ('NOT taken off, and the pages say so: what outside labs are paid.', 'What outside labs are paid stands with the expenses (S1748), not here.'),
    ],
    "lab_expense.py": [
        ('KIT = "S1746_NK_REAL_EXPENSES"\n', 'KIT = "S1748_NK_OUTSIDE_LABS"\n'),
        ('A MONTH THAT IS NOT COMPLETE IS SAID (basis \'part\')',
         'A machine bought on NK\'s bills is NK\'s, a line of its own in the month it was bought (S1748; his word 19:21, 30-Dec-2026: NK paid for the electrolyte machine).\n'
         'WHAT OUTSIDE LABS CHARGE (S1748; outside(R, ym), the feed\'s source \'lab_out\'): first Agilus\'s own bills (agilus_line, by the test\'s date), all of them; then every\n'
         'test Labmate has as sent out that is on no such bill, at its rate: the cost he typed in the test master, else what Agilus last billed for it. A bill\'s line and a test\n'
         'are one when they are the same test within ten days, so nothing counts twice. A test without a rate is counted by number and named, never taken as 0; he types the\n'
         'rate on My revenue and it is kept in the test master (lab_master.save), the one place for a test\'s cost. DTH\'s patients are in it: the outside lab charges NK for them too.\n'
         'A bill of MDC or Charak scanned in the pathology lane takes the place of the rates of that lab\'s tests in its month.\n'
         'A MONTH THAT IS NOT COMPLETE IS SAID (basis \'part\')'),
        ('KINDS = (("ads",', 'KINDS = (("outlab", r"agilus|\\bsrl\\b|\\bmdc\\b|charak"), ("ads",'),
        ('What was bought for the DTH lab stands apart with that lab\'s lines.\n', ''),
        ('        out.append(F.row("dth", "bills_machine", "Machine bought, scanned bill", tot("machine"), "apart", SRC, ',
         '        out.append(F.row("lab", "bills_machine", "Machine bought, one time", tot("machine"), "feed", SRC, '),
        ('# ------------------------------------------------------------------------------------------------- what he types by hand\n', '''# ------------------------------------------------------------------------------------------------- the tests that go to outside labs (S1748)
# (what the outside lab charges as one thing, its name, the test master's ids in it, its name on Agilus's bill)
ONE = (("iron", "Iron and TIBC", ("lm:G02S01T61", "lm:G01S01T33", "iron studies"), r"IRON"), ("lbc", "LBC (liquid Pap)", ("x:lbc",), r"\\bLBC\\b"),
       ("ana", "ANA", ("lm:G08S01T34",), r"\\bANA\\b|ANTI NUCLEAR"), ("psa", "PSA", ("lm:G08S01T51",), r"PROSTATE"), ("hla", "HLA-B27", ("lm:G08S01T98",), r"HLA"),
       ("e2", "Estradiol (E2)", ("lm:G06S01T13",), r"ESTRADIOL"), ("ca125", "CA 125", ("lm:G08S01T90",), r"CA 125"), ("ige", "Total IgE", ("x:total ige",), r"\\bIGE\\b"),
       ("ferritin", "Ferritin", ("x:ferritin",), r"FERRITIN"), ("cortisol", "Cortisol", ("x:cortisol",), r"CORTISOL"), ("testo", "Testosterone", ("x:testosterone",), r"TESTOSTERONE"),
       ("prog", "Progesterone", ("lm:G06S01T11",), r"PROGESTERONE"), ("homa", "HOMA", ("x:homa",), r"HOMEOSTATIC|\\bHOMA\\b"), ("apla", "APLA total profile", ("x:apla",), r"\\bAPLA\\b"),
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
        if not re.match(r"^\\d{1,5}(\\.\\d{1,2})?$", s) or not 0 < float(s) <= 50000:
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
            h += ("<div class='f np'><button class='b g' onclick=\\"var o={};document.querySelectorAll('.xr').forEach(function(i){if(i.value.trim())o[i.dataset.i]=i.value});ex({rates:o},this)\\">Save the rates</button></div>")
    if have:
        h += "<details><summary>Rates in use · %d</summary>%s<div class=sm>To change one, type it under “Costs us” in <a href='/finance/lab/tests/costs'>What each test costs us</a>.</div></details>" % (len(have), LM.table(
            ["Test", "Lab", ">Sent since April", ">Charges us ₹", "From"], [("", [esc(x["name"]), esc(x["lab"]), str(x["n"]), LM.inr(x["rate"] / 100.0), esc("typed" if x["how"] == "typed" else x["how"])]) for x in have]))
    return h


# ------------------------------------------------------------------------------------------------- what he types by hand
'''),
        ('        return "", None, ("lab_bills",)\n', '        return "", None, ("lab_bills", "lab_out")\n    if "rates" in j:\n        bad, _n = save_rates(u, j["rates"])\n        return bad, None, ("lab_out",)\n'),
        ('        h += "<h2>Miscellaneous expenses, typed by hand</h2>"\n',
         '        h += tail + "<h2>Miscellaneous expenses, typed by hand</h2>"\n'),
        ('L, xs, done, last = G.lines("lab", F.month_rows(con, m)), typed(con, m), marked(con, m), F.last_run(con)\n',
         'L, xs, done, last, tail = G.lines("lab", F.month_rows(con, m)), typed(con, m), marked(con, m), F.last_run(con), out_html(LM, con, m, own)\n'),
        ('    h += "</section>"\n    after = round(net - exp, 2)\n', '    else:\n        h += tail\n    h += "</section>"\n    after = round(net - exp, 2)\n'),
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
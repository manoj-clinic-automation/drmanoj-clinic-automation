#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_dthmoney.py -- S1760_NK_DTH_MONEY (NK Pathology, session 829, 31-Dec-2026). His words that morning: "What matters is what amount we received in our bank and what TDS was
deposited", and his nine columns: "nk cash, nk upi, nk total, collection centre, dth payment, dth tds, salary, total of upi + dth payment + dth tds, net cash after salary and collection
centre ... monthly with running totals of the work done till now as a part of the dashboard and as an Excel sheet"; "for the entire financial year".

1. WHAT DTH PAID, as he gives it: NK's own table lab_dth_month (lab.db), one row for a MONTH OF WORK: what came into the bank and the TDS. DTH pays the month after. He enters and
   corrects it on the dashboard; each change is kept in lab_dth_month_log. Shavez's statements (lab_dthpay: the Ayushman and TPA cases) are another thing and are not touched.
2. THE NINE COLUMNS, on the dashboard and as an Excel file. Nothing is counted here a second time: cash, UPI and the centres' part are lab_month.whole's, the salary is the line of Net profit
   (group_revenue.lines). Made here: a salary not made yet is taken as the last one made (in a running month for the days gone), and it is marked as an estimate.

  python3 lab_dthmoney.py load <file of "YYYY-MM paid tds" lines> <lab.db>          the installer's step: a month that is there already is left as it is."""
import calendar
import io
import re
import sqlite3
import sys
import zipfile
from xml.sax.saxutils import escape as xesc

TABLES = ("CREATE TABLE IF NOT EXISTS lab_dth_month (month TEXT PRIMARY KEY, paid REAL, tds REAL, who TEXT, at TEXT NOT NULL)",
          "CREATE TABLE IF NOT EXISTS lab_dth_month_log (id INTEGER PRIMARY KEY AUTOINCREMENT, month TEXT NOT NULL, was_paid REAL, was_tds REAL, paid REAL, tds REAL, who TEXT, at TEXT NOT NULL)")
FIRST = "2026-04"
YM = re.compile(r"^20\d\d-(0[1-9]|1[0-2])$")
KEYS = ("cash", "upi", "nk", "cen", "paid", "tds", "sal", "sum", "net")
HEADS = (("NK cash", ""), ("NK UPI", "by the bank"), ("NK total", "Cash + UPI"), ("Collection centre", "CC"), ("DTH payment", "received"), ("DTH TDS", ""), ("Salary", ""), ("Total", "UPI + DTH + TDS"), ("Net cash", "Cash − Salary − CC"))
NOTES = ("CC = collection centre: worked out from the bills. What was really paid to the centres is not recorded.",
         "NK cash is as reception entered it, NK UPI is what the bank received. NK total is before the centres' part.",
         "DTH payment and TDS stand against the month of the work; DTH pays the month after. DTH payment is the amount received, after TDS.")


def have(c):
    return bool(c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='lab_dth_month'").fetchone())


def every(c):
    """{month of work: {"paid", "tds"}} as he gave it."""
    return dict((m, {"paid": p, "tds": t or 0.0}) for m, p, t in c.execute("SELECT month, paid, tds FROM lab_dth_month WHERE paid IS NOT NULL")) if have(c) else {}


def of(c, m):
    return every(c).get(m)


def put(c, m, paid, tds, who, at):
    for s in TABLES:
        c.execute(s)
    was = c.execute("SELECT paid, tds FROM lab_dth_month WHERE month=?", (m,)).fetchone() or (None, None)
    if tuple(was) == (paid, tds):
        return
    c.execute("INSERT INTO lab_dth_month (month, paid, tds, who, at) VALUES (?,?,?,?,?) ON CONFLICT(month) DO UPDATE SET paid=excluded.paid, tds=excluded.tds, who=excluded.who, at=excluded.at", (m, paid, tds, who, at))
    c.execute("INSERT INTO lab_dth_month_log (month, was_paid, was_tds, paid, tds, who, at) VALUES (?,?,?,?,?,?,?)", (m,) + tuple(was) + (paid, tds, who, at))


def save(c, j, who, at, now):
    """His own entry from the dashboard: what is wrong with it, or ''. Both boxes empty = not entered."""
    m = str(j.get("dth") or "")
    if not YM.match(m) or not FIRST <= m <= now:
        return "Not saved: the month is not known."
    out = []
    for k in ("paid", "tds"):
        v = re.sub(r"[,\s₹]", "", str(j.get(k) if j.get(k) is not None else ""))
        if not v:
            out.append(None)
        elif re.match(r"^\d{1,8}(\.\d{1,2})?$", v):
            out.append(float(v))
        else:
            return "Not saved: please type the %s as a number." % ("amount received" if k == "paid" else "TDS")
    if (out[0] is None) != (out[1] is None):
        return "Not saved: please type both figures. If there was no TDS, type 0."
    if out[0] is not None and (out[0] <= 0 or out[1] > out[0]):
        return "Not saved: please check the two figures."
    put(c, m, out[0], out[1], who, at)
    c.commit()
    return ""


# ------------------------------------------------------------------------------------------------------------ the nine columns
def salary(S, m, today):
    """(rupees or None, an estimate?)"""
    p = lambda x: next((l["p"] for l in (S.get(x) or {}).get("lines", ()) if l["key"] == "salaries"), None)                              # noqa: E731
    if p(m):
        return p(m) / 100.0, False
    old = [x for x in sorted(S) if x < m and p(x)]
    if not old:
        return None, False
    v = p(old[-1]) / 100.0
    if m == today[:7]:
        v = v * int(today[8:10]) / calendar.monthrange(int(m[:4]), int(m[5:7]))[1]
    return v, True


def rows(c, Y, S, today):
    """[{month, the nine columns in whole rupees or None, est: the salary is an estimate, open: the days whose UPI is as entered}]"""
    H, out = every(c), []
    for x in Y:
        h, (s, est) = H.get(x["m"]) or {}, salary(S or {}, x["m"], today)
        r = dict(m=x["m"], cash=x["cash"], upi=x["upi"], cen=x["chg"]["cen"], paid=h.get("paid"), tds=h.get("tds"), sal=s, est=est, open=x["upi_open"], ent=x["upi_in"])
        r.update((k, int(round(r[k]))) for k in ("cash", "upi", "cen", "paid", "tds", "sal", "ent") if r[k] is not None)
        r["nk"], r["sum"] = r["cash"] + r["upi"], r["upi"] + (r["paid"] or 0) + (r["tds"] or 0)
        r["net"] = None if s is None else r["cash"] - r["sal"] - r["cen"]
        out.append(r)
    return out


def add(R, k):
    """A column's total; a salary that is not known leaves its total unknown, a payment of DTH not made yet does not."""
    if k in ("sal", "net") and any(r[k] is None for r in R):
        return None
    return sum(r[k] or 0 for r in R)


def section(LM, R, fy, m, at):
    inr, esc, now = LM.inr, LM.esc, at[:7]
    mon = lambda x: LM.MON[int(x[5:7]) - 1]                                # noqa: E731
    small = lambda t, k="sm": "<span class=%s>%s</span>" % (k, t)          # noqa: E731

    def cell(r, k):
        if r[k] is None:
            return small("in " + mon(LM.step(r["m"], 1))) if k in ("paid", "tds") and LM.step(r["m"], 1) >= now else small("not entered" if k in ("paid", "tds") else "not known", "bad")
        return inr(r[k]) + ("<div class=sm>estimate</div>" if k == "sal" and r["est"] else "")
    tot = lambda X, k: small("not known", "bad") if add(X, k) is None else inr(add(X, k))                                                # noqa: E731
    hd = ["Month"] + [">" + a + ("<div class=sm>%s</div>" % b if b else "") for a, b in HEADS]
    one = [("", ["<a href='%s?m=%s'>%s</a>" % (LM.BASE, r["m"], mon(r["m"]))] + [cell(r, k) for k in KEYS]) for r in R] + [("to", ["Till now"] + [tot(R, k) for k in KEYS])]
    run = [("to" if i == len(R) else "", ["to " + mon(R[i - 1]["m"])] + [tot(R[:i], k) for k in KEYS]) for i in range(1, len(R) + 1)]
    say = list(NOTES)
    if any(r["est"] for r in R):
        say.append("A salary marked estimate is not made yet: it is the last salary made%s." % (", for the days gone" if any(r["est"] and r["m"] == now for r in R) else ""))
    if R and R[-1]["open"]:
        say.append("₹%s of %s's UPI is as entered, the bank has not reported those days yet." % (inr(R[-1]["open"]), mon(R[-1]["m"])))
    odd = [mon(r["m"]) for r in R if r["paid"] and abs(r["tds"] - 0.1 * (r["paid"] + r["tds"])) > 2]
    pick = next((r["m"] for r in R if r["paid"] is None and LM.step(r["m"], 1) <= now), None) or next((r["m"] for r in reversed(R) if r["paid"] is not None), now)          # the first month still to enter, else the last entered
    opt = "".join("<option value=%s data-p='%s' data-t='%s'%s>%s</option>" % (r["m"], "" if r["paid"] is None else r["paid"], "" if r["tds"] is None else r["tds"], " selected" if r["m"] == pick else "", esc(LM.name(r["m"]))) for r in reversed(R))
    return (CSS + "<section id=nine><div class=tp><h2>Month by month, %s</h2><div class=np><a class='b g' href='%s/dashboard/year.xlsx?m=%s'>Excel, whole year</a></div></div>"
            "<div class='vw np'><button class='b g' data-n=one aria-pressed=true>Each month</button><button class=b data-n=run aria-pressed=false>Running total</button></div>"
            "<div data-nine=one>%s</div><div data-nine=run hidden>%s</div><div class=sm>%s</div>%s"
            "<details class=np id=dthin><summary>Enter or correct what DTH paid</summary><div class=f><label>Month of the work<select id=dm>%s</select></label><label>Amount received ₹<input id=dp inputmode=decimal size=10></label>"
            "<label>TDS ₹<input id=dt inputmode=decimal size=8></label><button class='b g' id=ds>Save</button></div><div id=de class=bad role=status></div></details></section>" % (
                esc(fy), LM.BASE, m, LM.table(hd, one, "n9"), LM.table(hd, run, "n9"), "<br>".join(esc(x) for x in say),
                "<div class=bad>TDS is not 10%% of DTH's whole payment in %s. Please check.</div>" % ", ".join(odd) if odd else "", opt) + JS % LM.BASE)


CSS = ("<style>.n9 table{min-width:900px}.n9 th{white-space:normal}.n9 th .sm{font-size:11px;font-weight:400}.n9 td .sm{font-size:12px}.n9 th:first-child,.n9 td:first-child{position:sticky;left:0;background:#fff;min-width:62px;z-index:1;box-shadow:1px 0 0 #D5DCDC}"
       ".n9 tr.to td:first-child{background:#E1EEEE}.n9 td:last-child{font-weight:700}#dthin[open] summary{margin-bottom:10px}</style>")
JS = ("<script>(function(){var q=function(i){return document.getElementById(i)};document.querySelectorAll('[data-n]').forEach(function(b){b.onclick=function(){document.querySelectorAll('[data-n]').forEach(function(x){var o=x===b;x.classList.toggle('g',o);x.setAttribute('aria-pressed',String(o))});"
      "document.querySelectorAll('[data-nine]').forEach(function(x){x.hidden=x.getAttribute('data-nine')!==b.getAttribute('data-n')})}});"
      "var s=q('dm');function fill(){var o=s.options[s.selectedIndex];q('dp').value=o.getAttribute('data-p');q('dt').value=o.getAttribute('data-t');q('de').textContent=''}s.onchange=fill;fill();"
      "function go(){if(location.hash==='#dthin')q('dthin').open=true}go();window.addEventListener('hashchange',go);"
      "q('ds').onclick=function(){var b=this;b.disabled=true;fetch('%s/do',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({dth:s.value,paid:q('dp').value,tds:q('dt').value})}).then(function(r){return r.json()}).then(function(j){if(j.ok){location.hash='';location.reload()}else{q('de').textContent=j.error;b.disabled=false}})"
      ".catch(function(){q('de').textContent='Not saved. Please try again.';b.disabled=false})}})();</script>")


# ------------------------------------------------------------------------------------------------------------ the Excel file: real formulas, with their values beside them (a phone's preview shows them)
N0, BOLD, TITLE, HEAD, HEADL, TXT, AMT, TXTT, AMTT, AMTE, TXTE, SMALL, DIFF, DIFFT = range(14)
_INR = xesc("[>=10000000]##\\,##\\,##\\,##0;[>=100000]##\\,##\\,##0;##,##0")
_X = "<?xml version='1.0' encoding='UTF-8' standalone='yes'?>"
_xf = lambda num, font, fill, box, al="": "<xf numFmtId='%d' fontId='%d' fillId='%d' borderId='%d' xfId='0' applyNumberFormat='1' applyFont='1' applyFill='1' applyBorder='1' applyAlignment='1'><alignment vertical='center'%s/></xf>" % (num, font, fill, box, al)          # noqa: E731
STYLES = (_X + "<styleSheet xmlns='http://schemas.openxmlformats.org/spreadsheetml/2006/main'><numFmts count='2'><numFmt numFmtId='170' formatCode='" + _INR + "'/><numFmt numFmtId='171' formatCode='+#,##0;-#,##0;0'/></numFmts>"
          "<fonts count='6'>" + "".join("<font>%s<sz val='%d'/><color rgb='FF%s'/><name val='Calibri'/></font>" % f for f in (("", 11, "1C2B2B"), ("<b/>", 11, "1C2B2B"), ("<b/>", 14, "1C2B2B"), ("<b/>", 11, "FFFFFF"), ("<i/>", 11, "1C2B2B"), ("<i/>", 10, "4A5656"))) + "</fonts>"
          "<fills count='5'><fill><patternFill patternType='none'/></fill><fill><patternFill patternType='gray125'/></fill>" + "".join("<fill><patternFill patternType='solid'><fgColor rgb='FF%s'/></patternFill></fill>" % x for x in ("0B5F5F", "DCEBEB", "FFF3D6")) + "</fills>"
          "<borders count='2'><border><left/><right/><top/><bottom/><diagonal/></border><border>" + "".join("<%s style='thin'><color rgb='FFC9D3D3'/></%s>" % (x, x) for x in ("left", "right", "top", "bottom")) + "<diagonal/></border></borders>"
          "<cellStyleXfs count='1'><xf numFmtId='0' fontId='0' fillId='0' borderId='0'/></cellStyleXfs><cellXfs count='14'>"
          + _xf(0, 0, 0, 0) + _xf(0, 1, 0, 0) + _xf(0, 2, 0, 0) + _xf(0, 3, 2, 1, " horizontal='center' wrapText='1'") + _xf(0, 3, 2, 1) + _xf(0, 0, 0, 1, " wrapText='1'") + _xf(170, 0, 0, 1) + _xf(0, 1, 3, 1) + _xf(170, 1, 3, 1) + _xf(170, 4, 4, 1) + _xf(0, 4, 4, 1, " horizontal='right'")
          + _xf(0, 5, 0, 0) + _xf(171, 0, 0, 1) + _xf(171, 1, 3, 1) + "</cellXfs><cellStyles count='1'><cellStyle name='Normal' xfId='0' builtinId='0'/></cellStyles></styleSheet>")


def _sheet(widths, R, tall):
    """R: rows of (value, style[, formula]) or None."""
    def cell(ref, x):
        if x is None:
            return ""
        v, st, f = (tuple(x) + (None,))[:3]
        if v is None and not f:
            return "<c r='%s' s='%d'/>" % (ref, st)
        if isinstance(v, str):
            return "<c r='%s' s='%d' t='inlineStr'><is><t xml:space='preserve'>%s</t></is></c>" % (ref, st, xesc(v))
        return "<c r='%s' s='%d'>%s<v>%s</v></c>" % (ref, st, "<f>%s</f>" % xesc(f) if f else "", v)
    body = "".join("<row r='%d'%s>%s</row>" % (i, " ht='50' customHeight='1'" if i in tall else "", "".join(cell(chr(65 + k) + str(i), x) for k, x in enumerate(r))) for i, r in enumerate(R, 1))
    return (_X + "<worksheet xmlns='http://schemas.openxmlformats.org/spreadsheetml/2006/main'><sheetPr><pageSetUpPr fitToPage='1'/></sheetPr><sheetViews><sheetView showGridLines='0' workbookViewId='0'><pane xSplit='1' ySplit='4' topLeftCell='B5' activePane='bottomRight' state='frozen'/></sheetView></sheetViews>"
            "<cols>%s</cols><sheetData>%s</sheetData><pageSetup paperSize='9' orientation='landscape' fitToWidth='1' fitToHeight='1'/></worksheet>" % ("".join("<col min='%d' max='%d' width='%d' customWidth='1'/>" % (i, i, w) for i, w in enumerate(widths, 1)), body))


def xlsx(LM, R, fy, at):
    """The whole financial year, April to March: the months till now with their figures, the months to come empty and outside every total."""
    a0 = "20%s-04" % fy[2:4]
    ms, now, L = [LM.step(a0, i) for i in range(12)], at[:7], dict(zip(KEYS, "BCDEFGHIJ"))
    H = dict((r["m"], r) for r in R)
    hd = lambda w: [(w, HEADL)] + [(a + ("\n" + b if b else ""), HEAD) for a, b in HEADS]                                               # noqa: E731
    X = [[("NK Pathology, financial year %s, month by month" % fy, TITLE)], [("Made on %s from the live figures. Till now = up to that moment. Shaded = an estimate, or not in yet; the months to come are empty and in no total." % LM.J.dm(at[:10]) + " " + at[11:16], SMALL)], [], hd("Month")]
    for i, m in enumerate(ms):
        r, n = H.get(m), 5 + i
        if not r:
            X.append([(LM.name(m) + ", to come", TXTE)] + [(None, TXTE)] * 9)
            continue
        F = {"nk": "B%d+C%d" % (n, n), "sum": "SUM(C%d,F%d,G%d)" % (n, n, n), "net": "B%d-H%d-E%d" % (n, n, n)}
        out = [(LM.name(m) + (", till now" if m == now else ""), TXT)]
        for k in KEYS:
            if r[k] is None:
                out.append((("in " + LM.name(LM.step(m, 1)).split()[0] if LM.step(m, 1) >= now else "not entered") if k in ("paid", "tds") else "not known", TXTE))
            else:
                out.append((r[k], AMTE if k == "sal" and r["est"] else AMT, F.get(k)))
        X.append(out)
    tot = lambda Q, k, f: (add(Q, k), AMTT, f) if add(Q, k) is not None else ("not known", TXTE)                                         # noqa: E731
    X += [[("Total till now", TXTT)] + [tot(R, k, "SUM(%s5:%s16)" % (L[k], L[k])) for k in KEYS], [], [("Running total: every month up to and including this one", BOLD)], hd("Up to")]
    for i, m in enumerate(ms):
        if m in H:
            Q = [r for r in R if r["m"] <= m]
            last = m == R[-1]["m"]
            X.append([(LM.name(m), TXTT if last else TXT)] + [(add(Q, k), AMTT if last else AMT, "SUM(%s$5:%s%d)" % (L[k], L[k], 5 + i)) if add(Q, k) is not None else ("not known", TXTE) for k in KEYS])
        else:
            X.append([(LM.name(m) + ", to come", TXTE)] + [(None, TXTE)] * 9)
    X += [[]] + [[(t, N0)] for t in NOTES + ("A shaded salary is not made yet: it is the last salary made, in a running month for the days gone.", "Reagents and the other expenses are not taken off in this sheet.")]
    Z = [[("UPI: as reception entered it, and as the bank received it", TITLE)], [("By the day the patient paid. A day the bank has not reported yet is taken as entered.", SMALL)], [], [(w, HEADL if i == 0 else HEAD) for i, w in enumerate(("Month", "UPI entered", "UPI by the bank", "Bank more (+) or less (-)"))]]
    for i, r in enumerate(R):
        n = 5 + i
        Z.append([(LM.name(r["m"]), TXT), (r["ent"], AMT), (r["upi"], AMT, "'Month by month'!C%d" % (5 + ms.index(r["m"]))), (r["upi"] - r["ent"], DIFF, "C%d-B%d" % (n, n))])
    e, n = 4 + len(R), 5 + len(R)
    a, b = sum(r["ent"] for r in R), sum(r["upi"] for r in R)
    Z.append([("Total till now", TXTT), (a, AMTT, "SUM(B5:B%d)" % e), (b, AMTT, "SUM(C5:C%d)" % e), (b - a, DIFFT, "C%d-B%d" % (n, n))])
    names, f = ("Month by month", "UPI entered and bank"), io.BytesIO()
    ns, rel = "http://schemas.openxmlformats.org/", "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    with zipfile.ZipFile(f, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", _X + "<Types xmlns='%spackage/2006/content-types'><Default Extension='rels' ContentType='application/vnd.openxmlformats-package.relationships+xml'/><Default Extension='xml' ContentType='application/xml'/>" % ns
                   + "".join("<Override PartName='/xl/%s.xml' ContentType='application/vnd.openxmlformats-officedocument.spreadsheetml.%s+xml'/>" % x for x in (("workbook", "sheet.main"), ("styles", "styles"), ("worksheets/sheet1", "worksheet"), ("worksheets/sheet2", "worksheet"))) + "</Types>")
        z.writestr("_rels/.rels", _X + "<Relationships xmlns='%spackage/2006/relationships'><Relationship Id='rId1' Type='%s/officeDocument' Target='xl/workbook.xml'/></Relationships>" % (ns, rel))
        z.writestr("xl/workbook.xml", _X + "<workbook xmlns='%sspreadsheetml/2006/main' xmlns:r='%s'><sheets>%s</sheets><calcPr calcId='0' fullCalcOnLoad='1'/></workbook>" % (ns, rel, "".join("<sheet name='%s' sheetId='%d' r:id='rId%d'/>" % (w, i, i) for i, w in enumerate(names, 1))))
        z.writestr("xl/_rels/workbook.xml.rels", _X + "<Relationships xmlns='%spackage/2006/relationships'>%s</Relationships>" % (ns, "".join("<Relationship Id='rId%d' Type='%s/%s' Target='%s.xml'/>" % (i, rel, t, p) for i, t, p in ((1, "worksheet", "worksheets/sheet1"), (2, "worksheet", "worksheets/sheet2"), (3, "styles", "styles")))))
        z.writestr("xl/styles.xml", STYLES)
        z.writestr("xl/worksheets/sheet1.xml", _sheet([30, 13, 14, 14, 14, 14, 13, 13, 19, 21], X, (4, 20)))
        z.writestr("xl/worksheets/sheet2.xml", _sheet([30, 18, 18, 20], Z, (4,)))
    return f.getvalue()


def load(path, db, at):
    rs = []
    for ln in open(path, encoding="utf-8"):
        x = ln.split()
        if x:
            if len(x) != 3 or not YM.match(x[0]):
                raise SystemExit("not a month and two amounts")
            rs.append((x[0], float(x[1]), float(x[2])))
    c = sqlite3.connect(db, timeout=60)
    try:
        there, n = every(c), 0
        for m, p, t in rs:
            if m not in there:
                put(c, m, p, t, "manoj", at)
                n += 1
        c.commit()
    finally:
        c.close()
    return len(rs), n


if __name__ == "__main__":
    if len(sys.argv) != 4 or sys.argv[1] != "load":
        sys.exit("lab_dthmoney.py load <file> <lab.db>")
    import datetime as dt
    print("lab_dth_month: %d months in the file, %d written" % load(sys.argv[2], sys.argv[3], (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=5, minutes=30)).strftime("%Y-%m-%d %H:%M:%S")))

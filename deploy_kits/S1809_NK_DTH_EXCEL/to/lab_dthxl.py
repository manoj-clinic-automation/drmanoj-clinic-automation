# -*- coding: utf-8 -*-
"""lab_dthxl.py -- S1809, NK Pathology: the month's DTH Excel from our own records. Dr Manoj, 2-Jan-2027: "system fills all dth monthly excel sheets"; "if your sheet is only based on labmate data, then it will not
be a proper sheet"; YES to "a download button for this Excel on the DTH payments page, visible only to your login".
Each sample is what the DTH staff entered, else reception, else Labmate (the column FROM says which). The sheet TO CHECK lists where these do not agree. Reads only, writes nothing; the file is made at the tap and kept nowhere.
On lab_dthpay's page: box(u) the button, get(c, u) the file, both for the owner alone. Months: from FROM_M to the last finished one."""
import collections
import datetime as dt
import io

from flask import Response, request

import lab_dthfix as F
import lab_journey as J
import lab_staff as LS

FROM_M = "2026-12"
MON = ("JANUARY", "FEBRUARY", "MARCH", "APRIL", "MAY", "JUNE", "JULY", "AUGUST", "SEPTEMBER", "OCTOBER", "NOVEMBER", "DECEMBER")


def d_(s):
    return dt.datetime.strptime(s[:10], "%Y-%m-%d") if s else None


def discharges(c, month):
    ans, slip = LS.answers(c), {}
    if LS.has(c, "lab_dis_slip"):
        slip = {r[0]: r[1:] for r in c.execute("SELECT did, slip_no, checked_at FROM lab_dis_slip WHERE gone_at IS NULL AND did IS NOT NULL")}
    return [(r[1], r[2], LS.SCHEME_EN.get(r[3], r[3]), r[4], r[5] or LS.admission_info(c, ans, r[4], r[8])["uhid"], r[6], slip.get(r[0], ("",))[0], r[7], "Checked" if slip.get(r[0], ("", None))[1] else "") for r in c.execute("SELECT id, dod, name, scheme, ipd, uhid, doa, total, fy FROM lab_discharge WHERE cancelled_at IS NULL AND substr(dod,1,7)=? AND scheme IN ('ayushman','tpa') ORDER BY dod, id", (month,))]


def sheet(wb, title, head, rows, widths, dates=(), need=(), total=None):
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side  # noqa: PLC0415
    HD, YL, LN = PatternFill("solid", fgColor="CFE6E4"), PatternFill("solid", fgColor="FFF2CC"), Side(style="thin", color="A9BAB3")
    w = wb.create_sheet(title); w.append(head)
    for r in rows: w.append([d_(v) if i in dates else v for i, v in enumerate(r)])
    for x in w[1]: x.font, x.fill, x.alignment = Font(bold=True), HD, Alignment(horizontal="center", vertical="center", wrap_text=True)
    for r in w.iter_rows(min_row=2, max_row=len(rows) + 1):
        for i, x in enumerate(r):
            if i in dates: x.number_format = "d-mmm-yy"
            if i in need and x.value in (None, ""): x.fill = YL
    if total is not None and rows:
        w.append([]); w.append(["TOTAL"] + [None] * (total - 1) + [sum(r[total] or 0 for r in rows)])
        for x in w[w.max_row]: x.font = Font(bold=True)
    for r in w.iter_rows():
        for x in r:
            x.border = Border(LN, LN, LN, LN)
            if x.data_type == "f":                                          # a name is never a formula
                x.data_type = "s"
    for i, v in enumerate(widths): w.column_dimensions["ABCDEFGHIJ"[i]].width = v
    w.freeze_panes, w.print_title_rows, w.page_setup.fitToHeight = "A2", "1:1", 0
    w.page_setup.fitToWidth, w.sheet_properties.pageSetUpPr.fitToPage, w.page_setup.paperSize = 1, True, 9
    return w


CR = {"dth_ayushman": "ayushman", "dth_tpa": "tpa"}
NM = {"dth_opd": "OPD paid", "dth_ipd": "IPD paid", "dth_ayushman": "Ayushman", "dth_tpa": "TPA", None: "not DTH"}

def rows(c, month):
    E, _ = F.look(c, month + "-01")
    M, ent = F.money(c), {}
    for e in E:
        if e["bk"]: ent.setdefault(e["bk"], e)
    rec = {r[0]: r[1:] for r in c.execute("SELECT m.bkey, s.kind, s.receipt_no, s.ipd_no FROM lab_match m JOIN lab_sample s ON s.id=m.sample_id WHERE m.bkey IS NOT NULL AND s.cancelled_at IS NULL")}
    rcd = dict(c.execute("SELECT id, receipt_no FROM lab_collect"))
    ans, out, chk, n = LS.answers(c), [], [], 0
    for src, ref, day, name, net, co, oth, ipd in c.execute("SELECT source, refno, substr(bill_date,1,10), name, net, company, oth_refno, ipd_no FROM bills WHERE cancelled=0 AND substr(bill_date,1,7)=? AND net>0 ORDER BY bill_date, CAST(srlno AS INTEGER), refno", (month,)):
        bk = LS.bkey(src, ref)
        e, s, lk = ent.get(bk), rec.get(bk), F.family(co)
        lk = lk if lk in NM else None
        sk = s[0] if s and (s[0] or "").startswith("dth") else None
        k = e["kind"] if e else sk or lk
        if k not in NM or not k: continue
        said = "DTH entry" if e else "Reception" if sk else "Labmate only"
        a = lambda f: (ans.get(("bill", bk, f)) or {}).get("value")
        rr = [x for x in ((rcd.get(e["id"]) if e else None), s[1] if s else None, LS.receipt_of(oth), a("receipt")) if x]
        ii = [x for x in (e["ipd"] if e else None, s[2] if s else None, ipd, a("ipd")) if x]
        if len(rr) > 1 and len(str(rr[0])) < len(str(rr[1])): rr = [rr[1], rr[0]] + rr[2:]      # a short number beside a full one is a typing slip
        r = {"rcs": list(dict.fromkeys(map(str, rr))), "day": day, "name": name, "net": net, "kind": k, "rc": rr[0] if rr else None, "ipd": ii[0] if ii else None, "src": said}
        out.append(r)
        t = []
        if lk != k: t.append("%s says %s, Labmate says %s" % (said, NM[k], NM[lk]))
        if e and sk and sk != k: t.append("DTH entry says %s, reception says %s" % (NM[k], NM[sk]))
        if k in ("dth_opd", "dth_ipd"):
            if not rr: t.append("No receipt number")
            if len({str(x) for x in rr}) > 1: t.append("Receipt number differs: " + " / ".join(dict.fromkeys(map(str, rr))))
        if k != "dth_opd" and not ii: t.append("No IPD number")
        if len({str(x) for x in ii}) > 1: t.append("IPD differs: " + " / ".join(dict.fromkeys(map(str, ii))))
        chk += [(day, name, r["ipd"], r["rc"], net, x) for x in t]
    for e in E:
        if not e["bk"] and e["day"][:7] == month: chk.append((e["day"], None, e["ipd"], rcd.get(e["id"]), None, "DTH entry, %s: no bill in Labmate" % NM[e["kind"]]))
    seen = collections.defaultdict(list)
    for r in out:
        if r["rc"] and r["kind"] in ("dth_opd", "dth_ipd"): seen[str(r["rc"])].append(r)
    for rc, L in list(seen.items()):                                       # two patients on one number, and one of them has another number elsewhere: that one is used (and listed)
        if len({(x["ipd"], x["name"]) for x in L}) > 1:
            for r in L:
                o = [x for x in r["rcs"] if x != rc and x not in seen]
                if o: r["rc"] = o[0]; seen[o[0]].append(r); seen[rc] = [x for x in seen[rc] if x is not r]; break
    for rc, L in list(seen.items()):
        if len({(x["ipd"], x["name"]) for x in L}) > 1:
            for r in L: chk.append((r["day"], r["name"], r["ipd"], rc, r["net"], "Receipt number on %d patients" % len(L)))
    return out, sorted(chk, key=lambda x: (x[0], str(x[2]))), M

def build(c, month, out):
    from openpyxl import Workbook                                          # noqa: PLC0415
    R, chk, M = rows(c, month)
    dis = discharges(c, month)
    ans = LS.answers(c)
    wb = Workbook(); wb.remove(wb.active)
    P = [r for r in R if r["kind"] in ("dth_opd", "dth_ipd")]; C = [r for r in R if r["kind"] in CR]
    g = collections.OrderedDict()
    for r in P: x = g.setdefault(r["day"], [set(), 0]); x[0].add(r["rc"] or id(r)); x[1] += r["net"]
    sheet(wb, "Paid_Date wise summary", ["Date", "No of receipts", "Total amount"], [(k, len(v[0]), v[1]) for k, v in g.items()], [12, 15, 15], (0,), (), 2)
    p = collections.OrderedDict()
    for r in C: k = (r["name"], LS.SCHEME_EN[CR[r["kind"]]], r["ipd"]); p[k] = p.get(k, 0) + r["net"]
    sheet(wb, "Credit_summary", ["Patient name", "Category", "IPD", "Total amount"], [k + (v,) for k, v in sorted(p.items(), key=lambda x: (x[0][1], x[0][0] or ""))], [28, 13, 10, 14], (), (2,), 3)
    sheet(wb, "PAID", ["DATE", "AMOUNT", "RECEIPT NUMBER", "NAME OF PATIENT", "OPD/IPD", "IPD", "FROM"], [(r["day"], r["net"], r["rc"], r["name"], r["kind"][4:].upper(), r["ipd"], r["src"]) for r in P], [12, 11, 17, 28, 10, 10, 14], (0,), (2,), 1)
    sheet(wb, "CREDIT", ["DATE", "NAME OF PATIENT", "AYUSHMAN/TPA", "AMOUNT", "IPD", "UHID", "FROM"], [(r["day"], r["name"], LS.SCHEME_EN[CR[r["kind"]]], r["net"], r["ipd"], LS.admission_info(c, ans, r["ipd"], LS.fy_of(r["day"]))["uhid"] if r["ipd"] else None, r["src"]) for r in C], [12, 28, 16, 11, 10, 12, 14], (0,), (4, 5), 3)
    sheet(wb, "DISCHARGE", ["S NO", "DISCHARGE DATE", "NAME OF PATIENT", "AYUSHMAN/TPA", "IPD", "UHID", "ADMISSION DATE", "BOOKING SLIP NO", "AMOUNT", "LAB CHECK"], [(i + 1,) + r for i, r in enumerate(dis)], [7, 13, 28, 15, 9, 10, 13, 13, 11, 11], (1, 6), (5, 7), 8)
    sheet(wb, "OTHERS", ["DATE", "NAME OF PATIENT", "AMOUNT", "IPD", "UHID", "DESCRIPTION"], [], [12, 28, 11, 10, 12, 34])
    sheet(wb, "TO CHECK", ["DATE", "NAME OF PATIENT", "IPD", "RECEIPT", "AMOUNT", "WHAT TO CHECK"], chk, [12, 28, 10, 10, 11, 60], (0,))
    wb.save(out)
    return R, P, C, chk, dis


def months():
    """The finished months, the newest first."""
    out, (y, m) = [], map(int, J.today()[:7].split("-"))
    while True:
        y, m = (y, m - 1) if m > 1 else (y - 1, 12)
        k = "%04d-%02d" % (y, m)
        if k < FROM_M:
            return out
        out.append(k)


def box(u, base):
    if not LS.is_owner(u) or not months():
        return ""
    return "<section id=dthxl><h2>Monthly DTH Excel</h2><div class=f>%s</div><div class=sm>Made from our own records at the tap. It has patient names. The last sheet, TO CHECK, lists what does not agree.</div></section>" % " ".join(
        "<a class='b%s' href='%s/excel?m=%s'>%s %s</a>" % ("" if i else " g", base, k, MON[int(k[5:]) - 1].title(), k[:4]) for i, k in enumerate(months()[:12]))


def get(c, u):
    m = request.args.get("m") or ""
    if not LS.is_owner(u):
        return Response("", 403, {"Cache-Control": "no-store"})
    if m not in months():
        return Response("", 404, {"Cache-Control": "no-store"})
    f = io.BytesIO()
    build(c, m, f)
    return Response(f.getvalue(), mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff", "Content-Disposition": "attachment; filename=\"DTH %s %s SYSTEM.xlsx\"" % (MON[int(m[5:]) - 1], m[:4])})

# -*- coding: utf-8 -*-
"""lab_dthxl.py -- S1809, NK Pathology: the month's DTH Excel from our own records. Dr Manoj, 2-Jan-2027: "system fills all dth monthly excel sheets"; "if your sheet is only based on labmate data, then it will not
be a proper sheet"; YES to "a download button for this Excel on the DTH payments page, visible only to your login".
Each sample is what the DTH staff entered, else reception, else Labmate (the column FROM says which). The sheet TO CHECK lists where these do not agree. Reads only, writes nothing; the file is made at the tap and kept nowhere.
The lab PC (S1813, his "Set it up, and this will be a regular feature in the lab PC, and the system generated one will be read only"): pc() gives that PC, by its own signature, the running month and the one
before, as locked sheets; C:/ClinicLabAgent/dth_excel.py there places them. Nothing else is given by that door.
On lab_dthpay's page: box(u) the button, get(c, u) the file, both for the owner alone. Months: from FROM_M to the last finished one."""
import base64
import collections
import datetime as dt
import hashlib
import io
import json
import os

from flask import Response, jsonify, request

import lab_dthfix as F
import lab_journey as J
import lab_staff as LS

FROM_M = "2026-12"
PC_FROM, PC_URL = "2027-01", "/finance/api/lab/dthxl"
PC_STAFF = True                                                            # the lab PC also makes the staff's own blank Excel of the month from their template; False when they stop typing
PC_STATE = os.path.join(os.environ.get("LAB_HOME", "/root/labdata"), "dthxl_pc.json")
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

def build(c, month, out, lock=None):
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
    if lock is not None:
        lock.append(locked(wb))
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


def locked(wb):
    """The lab PC's copy: every sheet locked, the first says what it is. Returns the tag: the same while the figures and the day are the same."""
    from openpyxl.styles import Font                                       # noqa: PLC0415
    tag = hashlib.sha256((J.today() + repr([[s.title] + list(s.iter_rows(values_only=True)) for s in wb])).encode("utf-8")).hexdigest()[:24]
    s, n = wb.worksheets[0], J.stamp()
    for i, t in enumerate(("FILLED BY THE SYSTEM - READ ONLY", "Up to date: %d %s %s, %s" % (int(n[8:10]), MON[int(n[5:7]) - 1][:3], n[:4], n[11:16]),
                           "From the DTH entries, then reception, then Labmate. Correct a mistake there: it comes here by itself.")):
        s.cell(row=i + 1, column=5, value=t).font = Font(bold=i < 2, color="9E2318" if i == 0 else "1E2A2A")
    for s in wb:
        s.protection.sheet, s.protection.autoFilter, s.protection.sort, s.protection.formatColumns = True, False, False, False
    return tag


def pc_months():
    """The running month and the one before (a late correction still reaches it), from January 2027."""
    t = J.today()[:7]
    y, m = map(int, t.split("-"))
    return [k for k in (t, "%04d-%02d" % ((y, m - 1) if m > 1 else (y - 1, 12))) if k >= PC_FROM]


def pc_place(k):
    y, m = int(k[:4]), int(k[5:])
    a = y if m >= 4 else y - 1
    return "%d-%02d" % (a, (a + 1) % 100), "DTH PATHOLOGY STATEMENT %s %d SYSTEM.xlsx" % (MON[m - 1][:3], y)


def pc():
    """POST, signed by the lab PC's own key (lab_door): {have: {month: tag}, state: {...}} -> the running months; the bytes only where the tag is another one."""
    import lab_door as D                                                   # noqa: PLC0415
    label, body, _name, _mtime, err = D._signed("dthxl", 65536)
    if err:
        return err
    if D._is_dth(label):
        return D._no("REFUSED", "this file is for the lab PC", 403)
    try:
        j = json.loads(body.decode("utf-8"))
        have, state = dict(j.get("have") or {}), dict(j.get("state") or {})
    except (ValueError, TypeError, AttributeError, UnicodeDecodeError):
        return D._no("REFUSED", "not a JSON object", 400)
    out, c = [], J.con()
    try:
        for k in pc_months():
            f, g = io.BytesIO(), []
            build(c, k, f, g)
            d, n = pc_place(k)
            out.append({"m": k, "dir": d, "file": n, "tag": g[0], "b64": None if have.get(k) == g[0] else base64.b64encode(f.getvalue()).decode("ascii")})
    finally:
        c.close()
    try:
        t = "%s.%d.tmp" % (PC_STATE, os.getpid())
        with open(t, "w", encoding="utf-8") as fh:
            json.dump({"at": J.stamp(), "state": {str(a)[:20]: str(b)[:200] for a, b in list(state.items())[:12]}}, fh)
        os.chmod(t, 0o600)
        os.replace(t, PC_STATE)
    except OSError:                                                        # the file goes out all the same
        pass
    d, n = pc_place(J.today()[:7])
    return jsonify(ok=True, months=out, staff={"m": J.today()[:7], "dir": d, "file": n.replace(" SYSTEM", "")} if PC_STAFF else None)


def pc_line():
    """For his box: what the lab PC last said."""
    from html import escape                                                # noqa: PLC0415
    try:
        with open(PC_STATE, encoding="utf-8") as fh:
            d = json.load(fh)
        n, s = d["at"], d["state"]
        return "<div class=sm>On the lab PC: %s. Last checked %d %s, %s.</div>" % (
            escape(s.get("file") or "no file yet") + (" (%s)" % escape(s["note"]) if s.get("note") else ""), int(n[8:10]), MON[int(n[5:7]) - 1][:3].title(), n[11:16])
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return ""


def box(u, base):
    if not LS.is_owner(u) or not months():
        return ""
    return "<section id=dthxl><h2>Monthly DTH Excel</h2><div class=f>%s</div><div class=sm>Made from our own records at the tap. It has patient names. The last sheet, TO CHECK, lists what does not agree.</div>%s</section>" % (" ".join(
        "<a class='b%s' href='%s/excel?m=%s'>%s %s</a>" % ("" if i else " g", base, k, MON[int(k[5:]) - 1].title(), k[:4]) for i, k in enumerate(months()[:12])), pc_line())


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

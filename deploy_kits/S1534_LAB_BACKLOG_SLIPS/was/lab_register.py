#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_register.py -- S1531_LAB_REGISTER_SHEET (NK Pathology, session 753, 21-Dec-2026). NK PATHOLOGY'S FILE.

HIS WORDS (21-Dec, 18:48 - 20:09): the morning list's old patients show no year; some register amounts differ; show the source of the data and the
day's Lab No. where there is one; "why not give them a tool sheet for PC, for ease and speed?"; mainly on the lab PC, and on any connected PC -- his and
reception's; "build in fresh one with a desktop icon on the lab PC" (20:07); "start, build the register sheet" (20:09). Plan: S740_REGISTER_SHEET_PLAN.

  GET  /finance/lab/register        THE REGISTER SHEET, one page for a PC (a phone too): every unpaid, discharged Ayushman / TPA row of the discharge
                                    workbook (lab_k2's admissions, loaded once) not yet answered, in the paper register's order (year, kind, S.No); a year
                                    filter, a count at the top; each row: year, S.No, patient, IPD, admitted / discharged WITH the year, the workbook's
                                    amount and its source, the lab visits found (Labmate with the day's Lab No., or the DTH statement, or a name-only match
                                    to check) and their total; a row where the workbook and the lab visits differ is shaded (first, if chosen).
                                    Per row: "Same", or the amount the register shows and a short note -- saved at once. Print.
                                    ?show=differs (him and Dr Bhawna): every row where the register differs -- workbook, lab visits, register side by side.
  POST /finance/lab/register/do     {a: 'same' | 'amount', key, amount, note} (JSON only)

THE ANSWERS are the morning list's own (lab_answer, kind 'register', key = the workbook row's id, field 'same' = haan / nahi; S1531 adds the fields
'amount' and 'note'), so nothing answered on the phone, on Dr Bhawna's page or on his fix page is asked again; a 'No' given on the phone without a
figure is shown again for the register's amount. A row marked paid under DTH payments (S1521) is not shown, as on the discharge register.
WHO: him (darpan.owners), Dr Bhawna (lab.desk.logins), reception (lab.reception.logins, while the journey is on) and the lab staff (lab.staff.logins,
while lab.staff.on); the finance setting lab.register.logins, when written, names the logins instead ('-' = him alone). His and Dr Bhawna's pages in
English, the others' in Hindi.
AT MOUNT (after lab_dthpay): the register card leaves the morning list -- the install writes lab.staff.register_per_day = 0 (the old value kept for the
undo); the morning list, reception's lab tabs, his NK page and Dr Bhawna's DTH tabs get a link here; the dates on the morning list's cards carry the
year when it is not this year (lab_staff.dm). Labmate and the workbook are never written. lab_staff.py is not changed.
"""
import datetime as dt
import html
import json
import os
import re
import sys

from flask import Response, jsonify, request

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import lab_journey as J                                                    # noqa: E402
import lab_journey_web as W                                                # noqa: E402
import lab_staff as LS                                                     # noqa: E402

KIT = "S1531_LAB_REGISTER_SHEET"     # + S1532_LAB_REGISTER_LIVE (his 04:58 22-Dec: Labmate looked at live, not only the join of 08-Dec)
BASE = "/finance/lab/register"
SCHEMES = {"ayushman": ("आयुष्मान", "Ayushman"), "tpa": ("TPA", "TPA")}
MON = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
ISO = re.compile(r"^\d{4}-\d{2}-\d{2}")
DASH = "—"
NOTE_MAX = 120
esc = lambda x: html.escape(str(x if x is not None else ""), quote=True)   # noqa: E731


# ------------------------------------------------------------------------------------------------------------ who
def _set(v):
    return set(w.strip().lower() for w in (v or "").split(",") if w.strip())


def logins():
    """The logins besides his; None = the default (Dr Bhawna, reception, the lab staff)."""
    v = LS.setting("lab.register.logins", None)
    if v is None or not str(v).strip():
        return None
    return set() if str(v).strip() == "-" else _set(v)


def boss(u):
    return bool(u) and (LS.is_owner(u) or u in W.desk_logins())


def may(u):
    if not u:
        return False
    if LS.is_owner(u):
        return True
    named = logins()
    if named is not None:
        return u in named
    return u in W.desk_logins() or (W.on() and u in W.rec_logins()) or LS.is_staff(u)


def eng(u):
    return boss(u)


# ------------------------------------------------------------------------------------------------------------ small words
def dmy(d):
    """'3 Oct 2025' -- always with the year."""
    d = str(d or "")
    return "%d %s %s" % (int(d[8:10]), MON[int(d[5:7]) - 1], d[:4]) if ISO.match(d) else DASH


def inr(v):
    return J.inr(v) if v is not None else DASH


def fy_key(fy):
    return str(fy or "")


# ------------------------------------------------------------------------------------------------------------ the rows
def _paid_on_app(c):
    try:
        import lab_discharge as LD                                         # noqa: PLC0415 -- S1521's marks, as the discharge register reads them
        return LD.dth_paid(c) or {}
    except Exception:                                                      # noqa: BLE001
        return {}


def digits(s):
    m = re.search(r"\d+", str(s or ""))
    return m.group(0).lstrip("0") if m else ""


def _day(d, n=0):
    try:
        return (dt.date.fromisoformat(str(d)[:10]) + dt.timedelta(days=n)).isoformat()
    except ValueError:
        return ""


def visits(c, rows, ans=None):
    """{admission id: [visit]}: (1) lab_k2's join of 08-Dec (admission_bill): a Labmate bill (its day, Lab No., amount; IPD or name-only) or a DTH
    statement line; (2) S1532 -- Labmate LIVE: the bills of the row's IPD and year, the staff's IPD answers included (lab_staff.ipd_bills), not yet
    joined; (3) when still none, a bill of the same name within the stay (two days before admission to a day after discharge) -- 'name only, check'.
    A bill joined to one row is never shown under another."""
    out = {}
    ids = set(r[0] for r in rows)
    if not ids:
        return out
    taken = set()
    has_bills = J.has(c, "bills")
    if J.has(c, "admission_bill"):
        for aid, kind, ref, d, amt, match in c.execute("SELECT admission_id, kind, ref, date, amount, match FROM admission_bill ORDER BY date, rowid").fetchall():
            if kind == "labmate" and ref:
                taken.add(str(ref))
            if aid not in ids:
                continue
            v = {"date": (d or "")[:10], "amount": amt, "match": match or "", "kind": kind or "", "lab_no": "", "gone": False}
            if kind == "labmate" and ref and ":" in str(ref):
                src, rn = str(ref).split(":", 1)
                b = c.execute("SELECT srlno, cancelled FROM bills WHERE source=? AND refno=?", (src, rn)).fetchone() if has_bills else None
                if b:
                    v["lab_no"] = str(b[0] or "").strip()
                    v["gone"] = bool(b[1])
            out.setdefault(aid, []).append(v)
    if not has_bills:
        return out
    ans = LS.answers(c) if ans is None else ans
    for (aid, fy, sch, sno, month, nm, doa, dod, ipd, uh, amt) in rows:
        live = [x for x in out.get(aid, []) if not x["gone"]]
        ip = digits(ipd)
        if ip and fy:
            for r in LS.ipd_bills(c, ans, ip, fy):                       # (source, refno, bill_date, srlno, name, net, company)
                k = "%s:%s" % (r[0], r[1])
                if k in taken:
                    continue
                taken.add(k)
                v = {"date": str(r[2] or "")[:10], "amount": r[5], "match": "ipd", "kind": "labmate", "lab_no": str(r[3] or "").strip(), "gone": False}
                out.setdefault(aid, []).append(v)
                live.append(v)
        key = LS.name_key(nm)
        lo = str(doa or dod or "")[:10]
        if live or not key or not ISO.match(lo):
            continue
        hi = str(dod or "")[:10]
        if not ISO.match(hi) or hi < lo or hi > _day(lo, 60):              # an Excel discharge date that cannot be right: two weeks from admission
            hi = _day(lo, 15)
        for (src, rn, d, srl, bn, net) in c.execute("SELECT source, refno, bill_date, srlno, name, net FROM bills WHERE cancelled=0 AND substr(bill_date,1,10)"
                                                    " BETWEEN ? AND ? ORDER BY bill_date, refno", (_day(lo, -2), _day(hi, 1))).fetchall():
            k = "%s:%s" % (src, rn)
            if k in taken or LS.name_key(bn) != key:
                continue
            taken.add(k)
            out.setdefault(aid, []).append({"date": str(d or "")[:10], "amount": net, "match": "name", "kind": "labmate", "lab_no": str(srl or "").strip(), "gone": False})
    for aid in out:
        out[aid].sort(key=lambda v: v["date"])
    return out


def status(ans, aid):
    """'same' | 'differs' | 'no_amount' (a 'No' without a figure) | 'left'; with the answer rows."""
    k = str(aid)
    s, a, n = ans.get(("register", k, "same")), ans.get(("register", k, "amount")), ans.get(("register", k, "note"))
    if s and s["value"] == "haan":
        st = "same"
    elif s and s["value"] == "nahi":
        st = "differs" if a and str(a["value"] or "").strip() else "no_amount"
    else:
        st = "left"
    return st, s, a, n


def load(c, ans=None):
    """Every unpaid, discharged Ayushman / TPA row of the workbook, in the register's order, with its visits and its answer."""
    ans = LS.answers(c) if ans is None else ans
    if not J.has(c, "admissions"):
        return []
    rows = c.execute("SELECT id, fy, scheme, sno, month, name, doa, dod, ipd, uhid, amount FROM admissions WHERE source='excel'"
                     " AND scheme IN ('ayushman','tpa') AND COALESCE(TRIM(paid_month),'')='' AND COALESCE(dod,'')<>''"
                     " ORDER BY fy, scheme, CASE WHEN sno IS NULL THEN 1 ELSE 0 END, sno, id").fetchall()
    here = _paid_on_app(c)
    rows = [r for r in rows if not here.get("x%d" % r[0])]
    vs = visits(c, rows, ans)
    out = []
    for aid, fy, sch, sno, month, nm, doa, dod, ipd, uh, amt in rows:
        v = vs.get(aid, [])
        live = [x for x in v if not x["gone"]]
        total = round(sum(float(x["amount"] or 0) for x in live), 2) if live else None
        st, s, a, n = status(ans, aid)
        reg = None
        if st == "differs":
            try:
                reg = float(str(a["value"]).replace(",", ""))
            except (TypeError, ValueError):
                reg = None
        out.append({"id": aid, "fy": fy or "", "scheme": sch, "sno": sno, "name": nm or "", "doa": doa or "", "dod": dod or "", "ipd": str(ipd or ""),
                    "uhid": uh or "", "amount": amt, "visits": v, "lab": total,
                    "gap": (total is not None and amt is not None and abs(total - float(amt or 0)) >= 1),
                    "none": not live, "check": any(x["match"] == "name" for x in live),
                    "st": st, "said": s, "reg": reg, "note": (n["value"] if n else "") or ""})
    return out


def counts(rows):
    left = [r for r in rows if r["st"] in ("left", "no_amount")]
    return {"left": len(left), "gap": sum(1 for r in left if r["gap"]), "none": sum(1 for r in left if r["none"]),
            "done": sum(1 for r in rows if r["st"] in ("same", "differs")), "differs": sum(1 for r in rows if r["st"] == "differs"),
            "all": len(rows)}


def left_count(c):
    """For the links: how many rows are still to answer (None when it cannot be read)."""
    try:
        return counts(load(c))["left"]
    except Exception:                                                      # noqa: BLE001
        return None


# ------------------------------------------------------------------------------------------------------------ the page
CSS = """
*{box-sizing:border-box}body{margin:0;font:15px/1.45 'Noto Sans Devanagari',system-ui,Segoe UI,Arial,sans-serif;color:#13302f;background:#f4f7f6}
.top{background:#0B5F5F;color:#fff;padding:12px 18px;display:flex;flex-wrap:wrap;gap:10px 18px;align-items:center;position:sticky;top:0;z-index:2}
.top h1{font-size:20px;margin:0}.top .n{font-size:15px;opacity:.92}.top a{color:#fff}.top .sp{flex:1}
.pill{background:#fff;color:#0B5F5F;border-radius:999px;padding:3px 12px;font-weight:700}
.bar{display:flex;flex-wrap:wrap;gap:8px;align-items:center;padding:10px 18px;background:#fff;border-bottom:1px solid #d5e2e0}
.bar a,.bar button{border:1px solid #b9cfcc;background:#fff;color:#13302f;border-radius:8px;padding:6px 12px;text-decoration:none;font:inherit;cursor:pointer}
.bar a.on{background:#0B5F5F;color:#fff;border-color:#0B5F5F}.bar .gap{width:14px}
.key{font-size:13px;color:#46605d;padding:6px 18px}.key i{display:inline-block;width:14px;height:14px;background:#fff4cc;border:1px solid #e6c65c;vertical-align:-2px;margin-right:4px}
.wrap{padding:8px 12px 40px}table{width:100%;border-collapse:collapse;background:#fff}
th{position:sticky;top:58px;background:#e6efed;text-align:left;font-size:13px;padding:7px 8px;border-bottom:2px solid #b9cfcc;z-index:1}
td{padding:8px;border-bottom:1px solid #dfe8e6;vertical-align:top}td.r,th.r{text-align:right;white-space:nowrap}
tr.gap td{background:#fff9e0}tr.done td{opacity:.55}tr.yr td{background:#0B5F5F;color:#fff;font-weight:700;padding:6px 10px}
.nm{font-weight:700}.sm{font-size:12.5px;color:#4b6461}.nw{white-space:nowrap}.v{white-space:nowrap}.v s{color:#999}
.chk{color:#a35400;font-weight:700}.no{color:#a33}.tot{font-weight:700;border-top:1px solid #cfdcda;margin-top:3px;padding-top:2px}
.ans{min-width:250px}.ans input{font:inherit;padding:6px 8px;border:1px solid #b9cfcc;border-radius:7px}.ans .amt{width:110px}.ans .note{width:150px}
.b{font:inherit;border:0;border-radius:8px;padding:7px 13px;cursor:pointer;background:#e6efed;color:#13302f;font-weight:600}.b.g{background:#1f8a4c;color:#fff}.b.t{background:#0B5F5F;color:#fff}
.ok{color:#1f6b3d;font-weight:700}.df{color:#a33;font-weight:700}.err{color:#a33;font-size:13px}.row2{display:flex;gap:6px;flex-wrap:wrap;margin-top:6px}
.three{display:grid;grid-template-columns:repeat(3,minmax(80px,auto));gap:2px 14px}.three b{display:block}
@media(max-width:820px){th{display:none}td{display:block;border:0;padding:3px 10px}tr{display:block;border-bottom:1px solid #cfdcda;padding:6px 0}tr.yr td{padding:6px 10px}}
@media print{.top,.bar,.key,.b,.ans input,.noprint{display:none!important}th{position:static}body{background:#fff;font-size:12px}tr.done td{opacity:1}td{padding:4px}}
"""

JS = """
function post(o,b){var t=b.closest('tr'),e=t.querySelector('.err');if(e)e.textContent='';b.disabled=true;
fetch('%BASE%/do',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify(o)})
.then(function(r){return r.json().then(function(j){return [r.ok,j]})}).then(function(x){b.disabled=false;var j=x[1];
if(!x[0]||!j.ok){if(e)e.textContent=j.error||'?';return}
t.querySelector('.ans').innerHTML=j.cell;t.className=j.cls;var n=document.getElementById('nleft');if(n&&j.left!=null)n.textContent=j.left})
.catch(function(){b.disabled=false;if(e)e.textContent='%NET%'})}
function same(k,b){post({a:'same',key:k},b)}
function amt(k,b){var t=b.closest('tr');post({a:'amount',key:k,amount:t.querySelector('.amt').value,note:t.querySelector('.note').value},b)}
function again(b){var t=b.closest('tr');t.querySelector('.edit').style.display='block';b.style.display='none'}
"""


def _T(en):
    return (lambda h, e: e) if en else (lambda h, e: h)


def who_word(login):
    return LS.who_name(login) if login else ""


def said_line(r, en):
    """What was said of the row, and who said it, when."""
    T = _T(en)
    s = r["said"] or {}
    by = ("%s, %s" % (esc(who_word(s.get("who"))), esc(str(s.get("at") or "")[:16]))) if s else ""
    if r["st"] == "same":
        return "<span class=ok>✓ %s</span> <span class=sm>%s</span>" % (T("रजिस्टर में वैसा ही", "Same in the register"), by)
    if r["st"] == "differs":
        return "<span class=df>%s %s</span>%s <span class=sm>%s</span>" % (T("रजिस्टर में", "The register shows"), inr(r["reg"]),
                                                                           (" · " + esc(r["note"])) if r["note"] else "", by)
    if r["st"] == "no_amount":
        return "<span class=df>%s</span> <span class=sm>%s</span>" % (T("फ़ोन पर 'नहीं' कहा — रजिस्टर की रकम लिखिए", "Said 'No' on the phone — write the register's amount"), by)
    return ""


def answer_cell(r, en, can=True):
    T = _T(en)
    k = json.dumps(str(r["id"]))
    form = ("<div class=row2><button class='b g' onclick='same(%s,this)'>%s</button></div><div class=row2><input class=amt inputmode=decimal aria-label='%s' placeholder='%s'"
            " value='%s'><input class=note maxlength=%d aria-label='%s' placeholder='%s' value='%s'><button class='b t' onclick='amt(%s,this)'>%s</button></div><div class=err></div>" % (
                esc(k), T("वैसा ही है", "Same"), T("रजिस्टर में ₹", "Register ₹"), T("रजिस्टर में ₹", "Register ₹"),
                esc("%g" % r["reg"] if r["reg"] is not None else ""), NOTE_MAX, T("नोट", "Note"), T("नोट (छोटा)", "Note (short)"), esc(r["note"]), esc(k), T("सेव", "Save")))
    if not can:
        return said_line(r, en) or "<span class=sm>%s</span>" % T("अभी नहीं देखा", "Not answered yet")
    if r["st"] in ("same", "differs"):
        return "%s<div class=noprint><button class=b onclick='again(this)'>%s</button><div class=edit style='display:none'>%s</div></div>" % (
            said_line(r, en), T("बदलें", "Change"), form)
    return (said_line(r, en) + form) if r["st"] == "no_amount" else form


def visit_lines(r, en):
    T = _T(en)
    if r["none"] and not r["visits"]:
        return "<span class=no>%s</span>" % T("कोई लैब विज़िट नहीं मिली", "No lab visit found")
    out = []
    for v in r["visits"]:
        if v["kind"] == "statement":
            src = T("DTH statement (Lab No. नहीं)", "DTH statement (no Lab No.)")
        elif v["match"] == "name":
            src = "Labmate · <span class=chk>%s</span>" % T("सिर्फ़ नाम से मिला — जाँचें", "name only — check")
        else:
            src = "Labmate"
        ln = (" · Lab No. <b>%s</b>" % esc(v["lab_no"])) if v["lab_no"] else ""
        line = "%s%s · %s · <span class=sm>%s</span>" % (dmy(v["date"]), ln, inr(v["amount"]), src)
        if v["gone"]:
            line = "<s>%s</s> <span class=sm>%s</span>" % (line, T("Labmate में रद्द", "cancelled in Labmate"))
        out.append("<div class=v>%s</div>" % line)
    if r["lab"] is not None:
        out.append("<div class=tot>%s %s</div>" % (T("लैब विज़िट कुल", "Lab visits total"), inr(r["lab"])))
    elif r["visits"]:
        out.append("<div class=no>%s</div>" % T("सब रद्द — कोई विज़िट नहीं बची", "all cancelled — no visit left"))
    return "".join(out)


def doubt(r, en):
    """S1532: an Excel date or IPD that cannot be right, said on the row."""
    T = _T(en)
    w = []
    if r["doa"] and r["dod"] and str(r["dod"])[:10] < str(r["doa"])[:10]:
        w.append(T("Excel में डिस्चार्ज की तारीख भर्ती से पहले — जाँचें", "Excel: discharge before admission — check"))
    if r["ipd"] and r["doa"] and r["ipd"].strip() == str(r["doa"])[:4]:
        w.append(T("Excel में IPD की जगह साल लिखा है — जाँचें", "Excel: the year written as the IPD — check"))
    return "".join("<div class=chk>%s</div>" % x for x in w)


def row_html(r, en, can):
    T = _T(en)
    sch = SCHEMES.get(r["scheme"], ("", ""))[1 if en else 0]
    src = "Excel: %s %s, S.No %s" % (SCHEMES.get(r["scheme"], ("", r["scheme"]))[1], esc(r["fy"]), esc(r["sno"] if r["sno"] is not None else DASH))
    cls = " ".join(x for x in ("gap" if r["gap"] or r["none"] else "", "done" if r["st"] in ("same", "differs") else "") if x)
    return ("<tr class='%s' id='r%d'><td class=nw><b>%s</b><div class=sm>%s · S.No %s</div></td>"
            "<td><div class=nm>%s</div><div class=sm>IPD %s%s</div></td>"
            "<td class=nw>%s<div class=sm>→ %s</div></td>"
            "<td class=r><b>%s</b><div class=sm>%s</div></td>"
            "<td>%s</td><td class=ans>%s</td></tr>") % (
        cls, r["id"], esc(r["fy"]), esc(sch), esc(r["sno"] if r["sno"] is not None else DASH),
        esc(r["name"] or DASH), esc(r["ipd"] or DASH), (" · UHID %s" % esc(r["uhid"])) if r["uhid"] else "",
        dmy(r["doa"]) + doubt(r, en), dmy(r["dod"]), inr(r["amount"]), src, visit_lines(r, en), answer_cell(r, en, can))


def differs_html(rows, en):
    """His and Dr Bhawna's view: every row where the register differs -- three amounts side by side."""
    T = _T(en)
    xs = [r for r in rows if r["st"] in ("differs", "no_amount")]
    if not xs:
        return "<div class=wrap><p>%s</p></div>" % T("अभी कोई नहीं।", "None yet.")
    body = ""
    for r in xs:
        three = "<div class=three><span>%s<b>%s</b></span><span>%s<b>%s</b></span><span>%s<b class=df>%s</b></span></div>" % (
            T("Excel", "Workbook"), inr(r["amount"]), T("लैब विज़िट", "Lab visits"), inr(r["lab"]) if r["lab"] is not None else T("नहीं मिली", "none found"),
            T("रजिस्टर", "Register"), inr(r["reg"]) if r["reg"] is not None else T("रकम नहीं लिखी", "no amount written"))
        s = r["said"] or {}
        body += "<tr><td class=nw><b>%s</b><div class=sm>%s · S.No %s</div></td><td><div class=nm>%s</div><div class=sm>IPD %s · %s → %s</div></td><td>%s</td><td>%s<div class=sm>%s, %s</div></td></tr>" % (
            esc(r["fy"]), esc(SCHEMES.get(r["scheme"], ("", ""))[1]), esc(r["sno"] if r["sno"] is not None else DASH), esc(r["name"] or DASH), esc(r["ipd"] or DASH),
            dmy(r["doa"]), dmy(r["dod"]), three, esc(r["note"]) or DASH, esc(who_word(s.get("who"))), esc(str(s.get("at") or "")[:16]))
    return ("<div class=wrap><table><thead><tr><th>%s</th><th>%s</th><th>%s</th><th>%s</th></tr></thead><tbody>%s</tbody></table></div>" % (
        T("साल", "Year"), T("मरीज़", "Patient"), T("Excel · लैब विज़िट · रजिस्टर", "Workbook · lab visits · register"), T("नोट", "Note"), body))


def page(c, u):
    en, can = eng(u), True
    T = _T(en)
    rows = load(c)
    n = counts(rows)
    fy = (request.args.get("fy") or "").strip()[:7]
    show = (request.args.get("show") or "left").strip()
    show = show if show in ("left", "done", "all") or (show == "differs" and boss(u)) else "left"
    first = (request.args.get("first") or "") == "gap"
    fys = sorted(set(r["fy"] for r in rows if r["fy"]))
    left_by_fy = dict((y, sum(1 for r in rows if r["fy"] == y and r["st"] in ("left", "no_amount"))) for y in fys)

    def link(**kw):
        q = {"fy": fy, "show": show, "first": "gap" if first else ""}
        q.update(kw)
        s = "&amp;".join("%s=%s" % (k, esc(v)) for k, v in q.items() if v)
        return BASE + ("?" + s if s else "")
    top = ("<div class=top><h1>%s</h1><span class=n><span class=pill id=nleft>%d</span> %s · %s %d · %s %d</span><span class=sp></span>"
           "<span class=n>%s</span></div>") % (
        T("रजिस्टर शीट", "Register sheet"), n["left"], T("बाकी", "to answer"), T("Excel और लैब में फ़र्क", "workbook and lab differ"), n["gap"],
        T("लैब विज़िट नहीं मिली", "no lab visit"), n["none"], esc(who_word(u)))
    chips = "<a class='%s' href='%s'>%s</a>" % ("on" if not fy else "", link(fy=""), T("सब साल", "All years"))
    chips += "".join("<a class='%s' href='%s'>%s · %d</a>" % ("on" if fy == y else "", link(fy=y), esc(y), left_by_fy[y]) for y in fys)
    shows = [("left", T("बाकी", "To answer")), ("done", T("हो गए", "Answered")), ("all", T("सब", "All"))]
    if boss(u):
        shows.append(("differs", "Register differs · %d" % n["differs"]))
    chips += "<span class=gap></span>" + "".join("<a class='%s' href='%s'>%s</a>" % ("on" if show == k else "", link(show=k), w) for k, w in shows)
    chips += "<span class=gap></span><a class='%s' href='%s'>%s</a>" % ("on" if first else "", link(first="" if first else "gap"), T("फ़र्क वाले पहले", "Differences first"))
    chips += "<span class=gap></span><button onclick='window.print()'>%s</button>" % T("प्रिंट", "Print")
    bar = "<div class=bar>%s</div>" % chips
    key = "<div class=key><i></i>%s</div>" % T("पीला = Excel की रकम और मिली लैब विज़िट अलग, या कोई विज़िट नहीं मिली। रजिस्टर देखकर 'वैसा ही है' दबाइए, या रजिस्टर की रकम लिखकर सेव कीजिए।",
                                              "Shaded = the workbook's amount and the lab visits found differ, or no visit was found. Tap 'Same', or write the register's amount and save.")
    if show == "differs":
        body = differs_html([r for r in rows if not fy or r["fy"] == fy], en)
    else:
        xs = [r for r in rows if (not fy or r["fy"] == fy) and (show == "all" or (show == "left") == (r["st"] in ("left", "no_amount")))]
        if first:
            xs = sorted(xs, key=lambda r: 0 if (r["gap"] or r["none"]) else 1)
        trs, last = "", None
        for r in xs:
            if not first and r["fy"] != last:
                trs += "<tr class=yr><td colspan=6>%s</td></tr>" % esc(r["fy"] or DASH)
                last = r["fy"]
            trs += row_html(r, en, can)
        body = ("<div class=wrap><table><thead><tr><th>%s</th><th>%s</th><th>%s</th><th class=r>%s</th><th>%s</th><th>%s</th></tr></thead><tbody>%s</tbody></table></div>" % (
            T("साल · S.No", "Year · S.No"), T("मरीज़ · IPD", "Patient · IPD"), T("भर्ती → डिस्चार्ज", "Admitted → discharged"), T("Excel की रकम", "Workbook ₹"),
            T("मिली लैब विज़िट (दिन · Lab No. · रकम · कहाँ से)", "Lab visits found (day · Lab No. · amount · source)"), T("रजिस्टर में", "In the register"), trs) if trs else
            "<div class=wrap><p>%s</p></div>" % T("यहाँ कुछ बाकी नहीं।", "Nothing here."))
    js = JS.replace("%BASE%", BASE).replace("%NET%", T("नेटवर्क नहीं — फिर दबाइए", "No network — tap again"))
    h = ("<!doctype html><html lang='%s'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>%s — NK Pathology</title>"
         "<link rel='stylesheet' href='%s'><style>%s</style></head><body>%s%s%s%s<script>%s</script></body></html>") % (
        "en" if en else "hi", T("रजिस्टर शीट", "Register sheet"), LS.DEVA, CSS, top, bar, key, body, js)
    return Response(h, mimetype="text/html", headers={"Cache-Control": "no-store"})


# ------------------------------------------------------------------------------------------------------------ the taps
def _bad(msg, code=400):
    return jsonify({"ok": False, "error": msg}), code


def do():
    u = LS.user()
    if not may(u):
        return _bad("अनुमति नहीं", 403)
    if not request.is_json:
        return _bad("JSON only", 415)
    en = eng(u)
    T = _T(en)
    j = request.get_json(silent=True) or {}
    a, key = str(j.get("a") or ""), str(j.get("key") or "").strip()[:12]
    if not key.isdigit():
        return _bad("?")
    try:
        c = LS.con_rw()
    except Exception:                                                      # noqa: BLE001
        return _bad(T("लैब का डेटा अभी नहीं मिला", "The lab's data could not be read"), 503)
    try:
        ans = LS.answers(c)
        if key not in set(str(r["id"]) for r in load(c, ans)):                # only a row of the sheet: unpaid, discharged, not paid on DTH payments
            return _bad(T("यह लाइन शीट में नहीं है", "This row is not on the sheet"), 404)
        prev = ans.get(("register", key, "same"))
        old = prev["value"] if prev else None
        if a == "same":
            LS.answer(c, "register", key, "same", "haan", u, "sheet", old=old)
        elif a == "amount":
            try:
                v = J.money(j.get("amount"))
            except ValueError:
                return _bad(T("रकम सही लिखिए", "Write the amount"))
            if not str(j.get("amount") or "").strip():
                return _bad(T("रकम लिखिए", "Write the amount"))
            note = re.sub(r"\s+", " ", str(j.get("note") or "")).strip()[:NOTE_MAX]
            pa, pn = ans.get(("register", key, "amount")), ans.get(("register", key, "note"))
            LS.answer(c, "register", key, "amount", "%g" % v, u, "sheet", old=pa["value"] if pa else None)
            if note or pn:
                LS.answer(c, "register", key, "note", note, u, "sheet", old=pn["value"] if pn else None)
            LS.answer(c, "register", key, "same", "nahi", u, "sheet", old=old)
        else:
            return _bad("?")
        c.commit()
        rows = load(c)
        r = [x for x in rows if str(x["id"]) == key]
        cell = answer_cell(r[0], en) if r else ""
        cls = ("done" + (" gap" if r and (r[0]["gap"] or r[0]["none"]) else "")) if r else "done"
        return jsonify({"ok": True, "cell": cell, "cls": cls, "left": counts(rows)["left"]})
    finally:
        c.close()


# ------------------------------------------------------------------------------------------------------------ the links elsewhere, and the year
def dm_year(iso, _old=None):
    """The morning list's short day ('14 Dec'), with the year when it is not this year ('3 Oct 2025')."""
    f = _old or _DM_OLD
    s = f(iso)
    d = str(iso or "")
    if ISO.match(d) and d[:4] != LS.today()[:4] and s != LS.DASH:
        s = "%s %s" % (s, d[:4])
    return s


_DM_OLD = getattr(LS.dm, "_orig", LS.dm)                                  # never this file's own, on a second import


def _link_hi(c):
    n = left_count(c)
    return ("<section><a class='big' href='%s' style='display:block;text-align:center'>रजिस्टर शीट%s ›</a></section>" % (
        BASE, (" · %d बाकी" % n) if n else ""))


def _w_subah(fn):
    def w(*a, **k):
        r = fn(*a, **k)
        try:
            if request.args.get("batch") or getattr(r, "status_code", 0) != 200 or not may(LS.user()):
                return r
            h = r.get_data(as_text=True)
            mark = "<div class='bd'>"                                      # the top of the list (lab_journey_web takes the old 'sample came' button away)
            if mark in h:
                c = J.con()
                try:
                    h = h.replace(mark, mark + _link_hi(c), 1)
                finally:
                    c.close()
                r.set_data(h)
        except Exception:                                                  # noqa: BLE001 -- the morning list as it was
            pass
        return r
    w.__name__ = fn.__name__
    return w


def _wrap(state):
    vf = state.app.view_functions
    for ep, fn in list(vf.items()):
        if ep.rsplit(".", 1)[-1] == "s1198_subah" and not getattr(fn, "_s1531", False):
            vf[ep] = _w_subah(fn)
            vf[ep]._s1531 = True


def _tabs(active, n_rep=None, _old=None):
    """Reception's lab tabs: + the register sheet for a login that has it."""
    h = (_old or _TABS_OLD)(active, n_rep)
    try:
        if may(LS.user()):
            i = h.rfind("</div>")
            if i >= 0:
                h = h[:i] + "<a class='' href='%s'>Register</a>" % BASE + h[i:]
    except RuntimeError:
        pass
    return h


_TABS_OLD = None


def _ltabs(active, n_pend=None, n_rep=None, _old=None):
    """The lab staff's tabs (morning list, pending, reports, discharge): + the register sheet."""
    h = (_old or _LTABS_OLD)(active, n_pend, n_rep)
    try:
        if may(LS.user()):
            i = h.rfind("</div>")
            if i >= 0:
                h = h[:i] + "<a class='' href='%s'>रजिस्टर</a>" % BASE + h[i:]
    except RuntimeError:
        pass
    return h


_LTABS_OLD = None


def frame(fn):
    def w():
        u = LS.user()
        if not may(u):
            import lab_tools as LT                                         # noqa: PLC0415
            return LT.closed("रजिस्टर शीट")
        try:
            c = J.con()
        except Exception as ex:                                            # noqa: BLE001
            return W.broken("Register sheet", ex)
        try:
            return fn(c, u)
        finally:
            c.close()
    w.__name__ = "r" + fn.__name__
    return w


def attach(bp, fin_db_getter=None):
    """Called by lab_door.py, after lab_dthpay (S1521)."""
    global _TABS_OLD, _LTABS_OLD
    if LS._fin_db is None and fin_db_getter is not None:
        LS._fin_db = fin_db_getter
    if not getattr(LS.dm, "_s1531", False):
        dm_year._orig, dm_year._s1531 = LS.dm, True
        LS.dm = dm_year
    if not getattr(W.rec_tabs, "_s1531", False):
        _TABS_OLD = W.rec_tabs
        _tabs._s1531 = True
        W.rec_tabs = _tabs
    if not getattr(W.lab_tabs, "_s1531", False):
        _LTABS_OLD = W.lab_tabs
        _ltabs._s1531 = True
        W.lab_tabs = _ltabs
    import lab_owner as O                                                  # noqa: PLC0415
    btn = '<a class=bt href="/finance/lab/dthpay">DTH payments</a>'
    if btn in O.BODY and BASE not in O.BODY:
        O.BODY = O.BODY.replace(btn, btn + '<a class=bt href="%s">Register sheet</a>' % BASE, 1)          # his page, the DTH box
    try:
        import lab_bhawna_more as BM                                       # noqa: PLC0415
        if not getattr(BM.dtabs, "_s1531", False):
            old_tabs = BM.dtabs
            BM.dtabs = lambda on, it: old_tabs(on, it) + "<a class='kbt' href='%s'>Register sheet</a>" % BASE                 # Dr Bhawna's DTH pages
            BM.dtabs._s1531 = True
    except Exception:                                                      # noqa: BLE001
        pass
    bp.add_url_rule(BASE, "s1531_page", frame(page))
    bp.add_url_rule(BASE + "/do", "s1531_do", do, methods=["POST"])
    bp.record(_wrap)
    return bp

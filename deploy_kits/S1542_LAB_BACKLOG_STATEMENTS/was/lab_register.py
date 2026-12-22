#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_register.py -- S1531_LAB_REGISTER_SHEET + S1532_LAB_REGISTER_LIVE + S1534_LAB_BACKLOG_SLIPS (NK Pathology, session 753, 22-Dec-2026).
NK PATHOLOGY'S FILE.

HIS WORDS (22-Dec, 06:35 - 07:07): the DTH requisition slips are kept at NK till the payment; the DTH registers stay; old WhatsApp photos and the lab
reception register before April 2026 are not there; "make flow purely mechanical for staff"; the slip carries a tick, Ayushman or TPA; the staff never
reopen the old Excel files for the backlog; "settling backlog first, decide it". Mock-up X7kjcVsueQKV4DkkaXhbrA.

THE BACKLOG = the unpaid, discharged Ayushman / TPA rows of the discharge workbook (lab_k2's admissions, loaded once, never written).
  the staff, by the place they stand in, one month at a time:
    at NK    the DTH slip bundle of the month: how many slips carry this IPD, and which box is ticked
    at DTH   the DTH register, ONLY for a row the slips did not settle (or whose IPD the Excel has wrong: there they copy the IPD)
  They are shown no amount and no count of ours, and decide nothing.
  the system: slips = Labmate's visits (as bills, or as days), the tick = the kind, the workbook = Labmate's amount -> settled. A row whose workbook and
    Labmate already agree by the IPD is settled without anybody's work. The rest go to him and Dr Bhawna with the reason and what the slips point to.
  they decide: Labmate's amount, the Excel's, another, or no test; the kind as ticked. A decision can be opened again.
  Rows the staff once called 'same as the register' while Labmate differs are among them (his 07:21).

  GET  /finance/lab/register        the page (staff: Hindi; him and Dr Bhawna: English, their list first)
  POST /finance/lab/register/do     {a: slips | dth | decide | reopen} (JSON only)

THE ANSWERS are lab_answer rows of kind 'register', key = the workbook row's id: slips, tick, dth, ipd (the staff's); final, kind, final_note (the
decision; final '' = opened again); the earlier same / amount / note are read as before.
A DECISION REACHES the receivable and the DTH payments (lab_dthpay.cases / left, wrapped at mount) and the discharge register and its Excel download
(lab_discharge.lab_con: a TEMP view over admissions on that read-only connection). The admissions table itself is never written.
WHO: him, Dr Bhawna (lab.desk.logins), reception and the lab / DTH staff (lab.staff.logins); the setting lab.register.logins names others ('-' = him
alone). Deciding is his and Dr Bhawna's.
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

KIT = "S1534_LAB_BACKLOG_SLIPS"      # on S1531_LAB_REGISTER_SHEET, S1532_LAB_REGISTER_LIVE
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


# ------------------------------------------------------------------------------------------------------------ the answers and where a row stands
FIELDS = ("same", "amount", "note", "slips", "tick", "dth", "ipd", "final", "kind", "final_note")


def said(ans, aid, f):
    r = ans.get(("register", str(aid), f))
    return str(r["value"] if r and r["value"] is not None else "").strip()


def num(v):
    try:
        return float(str(v).replace(",", "").strip())
    except (TypeError, ValueError):
        return None


def bad_ipd(ipd, doa):
    """No IPD in the Excel, or the year written in its place."""
    return not digits(ipd) or str(ipd).strip() == str(doa or "")[:4]


def load(c, ans=None):
    """Every unpaid, discharged Ayushman / TPA row of the workbook, with its visits, what was said of it and its stage."""
    ans = LS.answers(c) if ans is None else ans
    if not J.has(c, "admissions"):
        return []
    rows = c.execute("SELECT id, fy, scheme, sno, month, name, doa, dod, ipd, uhid, amount FROM admissions WHERE source='excel'"
                     " AND scheme IN ('ayushman','tpa') AND COALESCE(TRIM(paid_month),'')='' AND COALESCE(dod,'')<>''"
                     " ORDER BY fy, scheme, CASE WHEN sno IS NULL THEN 1 ELSE 0 END, sno, id").fetchall()
    here = _paid_on_app(c)
    rows = [r for r in rows if not here.get("x%d" % r[0])]
    typed = dict((r[0], digits(said(ans, r[0], "ipd"))) for r in rows)
    rows = [tuple(r[:8]) + (typed[r[0]] if typed[r[0]] and bad_ipd(r[8], r[6]) else ("" if bad_ipd(r[8], r[6]) else r[8]),) + tuple(r[9:]) for r in rows]
    raw = dict(c.execute("SELECT id, ipd FROM admissions WHERE source='excel'").fetchall())
    vs = visits(c, rows, ans)
    out = []
    for aid, fy, sch, sno, month, nm, doa, dod, ipd, uh, amt in rows:
        live = [x for x in vs.get(aid, []) if not x["gone"]]
        total = round(sum(float(x["amount"] or 0) for x in live), 2) if live else None
        n = said(ans, aid, "slips")
        r = {"id": aid, "fy": fy or "", "scheme": sch, "sno": sno, "name": nm or "", "doa": doa or "", "dod": dod or "", "ipd": str(ipd or ""),
             "xl_ipd": str(raw.get(aid) or ""), "amount": amt, "visits": vs.get(aid, []), "live": live, "lab": total,
             "gap": total is not None and abs(total - float(amt or 0)) >= 1, "none": not live,
             "byname": any(x["match"] == "name" for x in live), "stmt": any(x["kind"] == "statement" for x in live),
             "same": said(ans, aid, "same"), "reg": num(said(ans, aid, "amount")), "slips": int(n) if n.isdigit() else None,
             "tick": said(ans, aid, "tick"), "dth": said(ans, aid, "dth"), "final": num(said(ans, aid, "final")), "kind": said(ans, aid, "kind"),
             "note": said(ans, aid, "final_note"), "who": ans.get(("register", str(aid), "final")) or ans.get(("register", str(aid), "dth"))
             or ans.get(("register", str(aid), "slips")) or {}}
        r["stage"] = stage(r)
        out.append(r)
    return out


def counted_right(r):
    """The slips are Labmate's visits: as many as its bills, or as its days (two bills of one day can come from one slip)."""
    return bool(r["live"]) and r["slips"] in (len(r["live"]), len(set(v["date"] for v in r["live"])))


def stage(r):
    """auto     workbook = Labmate by the IPD: settled, nobody's work        slip     the slip bundle is to be counted (NK)
    settled  the slips, the tick and the amounts agree                      reg      the DTH register is to be looked at (DTH)
    boss     his and Dr Bhawna's list     closed  decided by them
    A row the staff once called 'same as the register' is settled only where Labmate agrees too (his 07:21: add all such cases)."""
    if r["final"] is not None:
        return "closed"
    begun = r["slips"] is not None or r["dth"]
    if not begun:
        if r["same"] == "nahi" and r["reg"] is not None:
            return "boss"
        if r["same"] != "nahi" and r["live"] and not r["gap"] and not r["stmt"] and (r["same"] == "haan" or not r["byname"]):
            return "auto"
        if r["same"] == "haan" and r["live"] and not r["gap"]:
            return "auto"
    if not r["ipd"]:                                                      # no IPD to look for in the bundle: the DTH register first
        return "boss" if r["dth"] == "no" else "reg"
    if r["slips"] is None:
        return "slip"
    if counted_right(r):
        return "settled" if r["tick"] == r["scheme"] and not r["gap"] and not r["stmt"] else "boss"
    return "boss" if r["dth"] else "reg"


def why(r):
    """The reasons a row is on their list, and what the slips point to: ([words], suggestion key)."""
    w, k = [], ""
    n = len(r["live"])
    if r["slips"] is not None:
        if r["stmt"]:
            w.append("%d slip%s; Labmate has no copy of these months, only DTH's statement (%d line%s)" % (r["slips"], "" if r["slips"] == 1 else "s", n, "" if n == 1 else "s"))
        else:
            w.append("%d slip%s in the bundle, %d visit%s in Labmate" % (r["slips"], "" if r["slips"] == 1 else "s", n, "" if n == 1 else "s"))
    if r["slips"] and r["tick"] == "none":
        w.append("no box is ticked on the slip")
    elif r["slips"] and r["tick"] and r["tick"] != r["scheme"]:
        w.append("the slip is ticked %s, the Excel says %s" % (SCHEMES[r["tick"]][1], SCHEMES[r["scheme"]][1]))
    if r["dth"]:
        w.append("the name is in DTH's register" if r["dth"] == "yes" else "the name is not in DTH's register")
    if r["reg"] is not None:
        w.append("the staff read %s in the register" % inr(r["reg"]))
    if r["gap"]:
        w.append("the amounts differ")
    if counted_right(r) and not r["stmt"]:
        k = "lab"
    elif not n and r["slips"] == 0 and r["dth"] == "no":
        k = "zero"
    if r["slips"] is None and not r["ipd"]:
        w.append("without an IPD its slips could not be looked for")
    return w, k


def counts(rows):
    k = dict((s, sum(1 for r in rows if r["stage"] == s)) for s in ("auto", "slip", "settled", "reg", "boss", "closed"))
    k["left"] = k["slip"] + k["reg"]
    k["all"] = len(rows)
    return k


def left_count(c):
    """For the links: how many rows still need the staff (None when it cannot be read)."""
    try:
        return counts(load(c))["left"]
    except Exception:                                                      # noqa: BLE001
        return None


# ------------------------------------------------------------------------------------------------------------ the page
CSS = """
*{box-sizing:border-box}body{margin:0;font:16px/1.5 'Noto Sans Devanagari',system-ui,Segoe UI,Arial,sans-serif;color:#13302f;background:#f4f7f6}
.top{background:#0B5F5F;color:#fff;padding:12px 18px;display:flex;flex-wrap:wrap;gap:8px 16px;align-items:center}.top h1{font-size:21px;margin:0}.top .sp{flex:1}
.pill{background:#fff;color:#0B5F5F;border-radius:999px;padding:2px 12px;font-weight:700}
.bar{display:flex;flex-wrap:wrap;gap:8px;align-items:center;padding:10px 18px;background:#fff;border-bottom:1px solid #d5e2e0}
.bar a,.b{display:inline-flex;align-items:center;min-height:44px;border:1px solid #9db8b4;background:#fff;color:#13302f;border-radius:8px;padding:6px 14px;text-decoration:none;font:inherit;cursor:pointer}
.bar a.on,.b.t{background:#0B5F5F;color:#fff;border-color:#0B5F5F;font-weight:700}.b.on,.b.g{background:#1a7a42;color:#fff;border-color:#1a7a42;font-weight:700}
.how{margin:14px 18px 0;background:#e9f2f0;border-radius:12px;padding:12px 16px}.how b{font-weight:700}
.list{padding:14px 18px 40px;display:flex;flex-direction:column;gap:12px;max-width:1180px}
.cd{background:#fff;border:1px solid #d5e2e0;border-radius:12px;padding:14px 16px}.hd{display:flex;flex-wrap:wrap;gap:4px 18px;align-items:baseline}.nm{font-size:18px;font-weight:700}
.sm{font-size:14px;color:#46605d}.st{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:10px;margin-top:10px}.st>div{background:#f4f8f7;border-radius:10px;padding:10px 12px}
.rw{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-top:8px}input{font:inherit;min-height:44px;padding:6px 10px;border:1px solid #7f9b97;border-radius:8px;width:110px}
.ok{color:#17683a;font-weight:700}.go{color:#8a4a00;font-weight:700}.err{color:#a32020;font-weight:700}
.am{display:flex;flex-wrap:wrap;gap:6px 26px;margin-top:8px}.am span{display:block;font-size:13px;color:#46605d}.am b{font-size:18px}
table{border-collapse:collapse;width:100%;background:#fff}th,td{text-align:left;padding:7px 8px;border-bottom:1px solid #dfe8e6;vertical-align:top;font-size:15px}th{font-size:13px;color:#46605d}.r{text-align:right;white-space:nowrap}.w{overflow-x:auto}
:focus-visible{outline:3px solid #e39a2d;outline-offset:1px}
@media print{.bar,.b,.how .np,.np{display:none!important}.top{background:#fff;color:#000}body{background:#fff;font-size:13px}.cd{break-inside:avoid;border-color:#888}}
"""

JS = """
function post(o,b){var t=b.closest('[data-row]')||b.parentNode,e=t.querySelector('.err');if(e)e.textContent='';b.disabled=true;
fetch('%BASE%/do',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify(o)})
.then(function(r){return r.json()}).then(function(j){b.disabled=false;if(!j.ok){if(e)e.textContent=j.error||'?';return}
if(j.reload){location.reload();return}t.innerHTML=j.html;var n=document.getElementById('nleft');if(n)n.textContent=j.left})
.catch(function(){b.disabled=false;if(e)e.textContent='%NET%'})}
function tick(b){[].forEach.call(b.parentNode.querySelectorAll('.tk'),function(x){x.classList.remove('on');x.setAttribute('aria-pressed','false')});b.classList.add('on');b.setAttribute('aria-pressed','true')}
function slips(k,b){var t=b.closest('[data-row]'),o=t.querySelector('.tk.on');post({a:'slips',key:k,n:t.querySelector('.n').value,tick:o?o.getAttribute('data-v'):''},b)}
function dth(k,v,b){var i=b.closest('[data-row]').querySelector('.ip');post({a:'dth',key:k,v:v,ipd:i?i.value:''},b)}
function dec(k,v,b){var t=b.closest('[data-row]'),q=t.querySelector('.kd'),n=t.querySelector('.fn');post({a:'decide',key:k,v:v,amount:v==='other'?t.querySelector('.am2').value:'',kind:q&&q.checked?q.value:'',note:n?n.value:''},b)}
"""


def _T(en):
    return (lambda h, e: e) if en else (lambda h, e: h)


def who_word(login):
    return LS.who_name(login) if login else ""


def month_of(r):
    return str(r["doa"] or r["dod"])[:7]


def mon_word(m):
    return "%s %s" % (MON[int(m[5:7]) - 1], m[:4]) if re.match(r"^\d{4}-(0[1-9]|1[0-2])$", m or "") else DASH


def head(r, en):
    T = _T(en)
    return "<div class=hd><span class=nm>%s</span><span>IPD <b>%s</b></span><span>%s %s → %s %s</span><span class=sm>%s %s, S.No %s</span></div>" % (
        esc(r["name"] or DASH), esc(r["ipd"]) if r["ipd"] else T("पता नहीं (पुरानी एंट्री में ग़लत)", "not known (wrong in the Excel)"),
        T("भर्ती", "Admitted"), dmy(r["doa"]), T("डिस्चार्ज", "discharged"), dmy(r["dod"]), SCHEMES[r["scheme"]][1 if en else 0], esc(r["fy"]), esc(r["sno"] if r["sno"] is not None else DASH))


def slip_card(r, en):
    """At NK: count, tick, save. No amount, no count of ours is shown."""
    T, k = _T(en), esc(json.dumps(str(r["id"])))
    m, m2 = month_of(r), str(r["dod"])[:7]
    more = "<div class=sm>%s</div>" % (T("वहाँ न मिलें तो %s का बंडल भी देखिए", "Not there? Look in the %s bundle too") % mon_word(m2)) if ISO.match(str(r["dod"])) and m < m2 <= _day(str(r["doa"] or r["dod"]), 92)[:7] else ""
    tk = "".join("<button type=button class='b tk%s' data-v='%s' aria-pressed='%s' onclick='tick(this)'>%s</button>" % (" on" if r["tick"] == v else "", v, "true" if r["tick"] == v else "false", w)
                 for v, w in (("ayushman", T("आयुष्मान", "Ayushman")), ("tpa", "TPA"), ("none", T("टिक नहीं", "No tick"))))
    return "%s<div class=st><div>1. %s<div class=rw><label>%s <input class=n inputmode=numeric value='%s'></label></div>%s</div><div>2. %s<div class=rw>%s</div></div></div><div class=rw><button class='b t' onclick='slips(%s,this)'>%s</button><span class=sm>%s</span><span class=err role=alert></span></div>" % (
        head(r, en), T("<b>%s</b> के बंडल में IPD <b>%s</b> की पर्चियाँ गिनिए", "Count the slips of IPD <b>%s</b> in the <b>%s</b> bundle") % ((mon_word(m), esc(r["ipd"])) if not en else (esc(r["ipd"]), mon_word(m))),
        T("कितनी", "How many"), "" if r["slips"] is None else r["slips"], more, T("पर्ची पर किस पर टिक लगा है", "Which box is ticked on the slip"), tk, k, T("सेव", "Save"), T("एक भी न मिले तो 0 लिखिए", "None found: write 0"))


def reg_card(r, en):
    """At DTH: is the name in the register on these days; for a row without an IPD, the IPD written there."""
    T, k = _T(en), esc(json.dumps(str(r["id"])))
    q = T("DTH रजिस्टर में <b>%s से %s</b> तक यह नाम देखिए", "Look for this name in DTH's register, <b>%s to %s</b>") % (dmy(r["doa"] or r["dod"]), dmy(r["dod"]) if str(r["dod"]) >= str(r["doa"]) else dmy(_day(r["doa"], 15)))
    if not r["ipd"]:
        b = "<label>%s <input class=ip inputmode=numeric></label><button class='b t' onclick=\"dth(%s,'yes',this)\">%s</button>" % (T("वहाँ लिखा IPD", "The IPD written there"), k, T("सेव", "Save"))
    else:
        b = "<button class='b g' onclick=\"dth(%s,'yes',this)\">%s</button>" % (k, T("नाम है", "It is there"))
    return "%s<div class=st><div>%s<div class=rw>%s<button class=b onclick=\"dth(%s,'no',this)\">%s</button></div></div></div><span class=err role=alert></span>" % (head(r, en), q, b, k, T("नाम नहीं है", "It is not there"))


def after(r, en):
    """What the one who saved reads."""
    T = _T(en)
    s = r["stage"]
    w = {"settled": ("ok", T("✓ मिल गया, लाइन पक्की", "✓ Agrees: settled")), "closed": ("ok", T("✓ फ़ैसला हो गया", "✓ Decided")), "slip": ("go", T("IPD मिल गया → अब NK में पर्चियाँ गिननी हैं", "IPD found → now count the slips at NK")),
         "reg": ("go", T("सेव हो गया → अब DTH रजिस्टर में देखना है", "Saved → now DTH's register")), "boss": ("go", T("सेव हो गया → आगे डॉ. साहब देखेंगे", "Saved → on the list to decide"))}.get(s, ("ok", T("✓ सेव हो गया", "✓ Saved")))
    return "%s<div class=rw><span class=%s>%s</span></div>" % (head(r, en), w[0], w[1])


def evidence(r):
    v = "; ".join("%s%s %s%s" % (dmy(x["date"]), (" Lab No. %s" % esc(x["lab_no"])) if x["lab_no"] else "", inr(x["amount"]), " (DTH statement)" if x["kind"] == "statement" else " (by name only)" if x["match"] == "name" else "") for x in r["live"])
    return v or "none found"


def boss_card(r):
    k = esc(json.dumps(str(r["id"])))
    w, hint = why(r)
    lab, xl = r["lab"], float(r["amount"] or 0)
    btn = lambda v, t, on: "<button class='b%s' onclick=\"dec(%s,'%s',this)\">%s</button>" % (" g" if on else "", k, v, t)     # noqa: E731
    out = (btn("lab", "Labmate %s" % inr(lab), hint == "lab") if lab is not None and not r["stmt"] else "") + (btn("lab", "DTH statement %s" % inr(lab), False) if r["stmt"] else "")
    out += btn("xl", "Excel %s" % inr(xl), False) + btn("zero", "No test, ₹0", hint == "zero")
    out += "<label>Other ₹ <input class=am2 inputmode=decimal></label>" + btn("other", "Save", False)
    kd = "<label class=rw><input type=checkbox class=kd value='%s' checked style='width:22px;min-height:22px'> Count it as %s, as ticked on the slip</label>" % (r["tick"], SCHEMES[r["tick"]][1]) if r["tick"] in SCHEMES and r["slips"] and r["tick"] != r["scheme"] else ""
    tip = {"lab": "The slips agree with Labmate.", "zero": "No slip, no visit and no register entry: it points to no test."}.get(hint, "")
    s = r["who"]
    return "%s<div class=am><div><span>Excel</span><b>%s</b></div><div><span>%s</span><b>%s</b></div><div><span>Slips</span><b>%s</b></div></div><div class=sm>Lab visits: %s</div><div class=rw><span class=go>%s</span></div>%s%s<div class=rw>%s</div><div class=rw><label>Note <input class=fn maxlength=%d style='width:260px'></label><span class=sm>%s</span></div><span class=err role=alert></span>" % (
        head(r, True), inr(xl), "DTH statement" if r["stmt"] else "Labmate", inr(lab) if lab is not None else "none", r["slips"] if r["slips"] is not None else DASH, evidence(r), esc(("; ".join(w) or "to decide")[:1].upper() + ("; ".join(w) or "to decide")[1:]),
        "<div class=ok>%s</div>" % tip if tip else "", kd, out, NOTE_MAX, "%s, %s" % (esc(who_word(s.get("who"))), esc(str(s.get("at") or "")[:16])) if s else "")


def table(rows, en, last):
    return "<div class=w><table><thead><tr><th>Year</th><th>S.No</th><th>Patient</th><th>IPD</th><th>Admitted → discharged</th><th class=r>Excel</th><th class=r>Lab visits</th><th>%s</th></tr></thead><tbody>%s</tbody></table></div>" % (last[0], "".join(
        "<tr data-row=%d><td>%s</td><td>%s %s</td><td>%s</td><td>%s</td><td>%s → %s</td><td class=r>%s</td><td class=r>%s</td><td>%s</td></tr>" % (r["id"], esc(r["fy"]), SCHEMES[r["scheme"]][1], esc(r["sno"] if r["sno"] is not None else DASH), esc(r["name"]), esc(r["ipd"] or DASH),
                                                                                                                                         dmy(r["doa"]), dmy(r["dod"]), inr(r["amount"]), inr(r["lab"]) if r["lab"] is not None else DASH, last[1](r)) for r in rows))


def decided(r):
    return "<b>%s</b>%s%s<div class=sm>%s, %s</div><button class=b onclick='post({a:\"reopen\",key:\"%d\"},this)'>Open again</button><span class=err role=alert></span>" % (
        inr(r["final"]), " as %s" % SCHEMES[r["kind"]][1] if r["kind"] in SCHEMES and r["kind"] != r["scheme"] else "", " · " + esc(r["note"]) if r["note"] else "", esc(who_word(r["who"].get("who"))), esc(str(r["who"].get("at") or "")[:16]), r["id"])


def page(c, u):
    en, bs = eng(u), boss(u)
    T = _T(en)
    rows = load(c)
    n = counts(rows)
    views = ([("boss", "To decide", n["boss"])] if bs else []) + [("slip", T("NK में: पर्चियाँ", "At NK: slips"), n["slip"]), ("reg", T("DTH में: रजिस्टर", "At DTH: register"), n["reg"])]
    views += [("closed", "Decided", n["closed"]), ("ok", "Settled", n["auto"] + n["settled"])] if bs else [("mine", T("गिने हुए", "Counted"), sum(1 for r in rows if r["slips"] is not None and r["stage"] != "closed"))]
    v = (request.args.get("v") or "").strip()
    if v not in [x[0] for x in views]:
        v = "boss" if bs else "slip" if n["slip"] or not n["reg"] else "reg"
    m = (request.args.get("m") or "").strip()[:7]
    q = lambda a, b="": BASE + "?v=" + a + (("&amp;m=" + esc(b)) if b else "")                                                # noqa: E731
    tabs = "<div class=bar>%s<span style='flex:1'></span><button class=b onclick='window.print()'>%s</button></div>" % ("".join("<a class='%s' href='%s'>%s · %d</a>" % ("on" if v == a else "", q(a), w, k) for a, w, k in views), T("प्रिंट", "Print"))
    body = ""
    if v in ("slip", "reg", "mine"):
        xs = [r for r in rows if (r["stage"] == v if v != "mine" else r["slips"] is not None and r["stage"] != "closed")]
        if v != "mine":
            ms = sorted(set(month_of(r) for r in xs))
            if m not in ms:
                m = ms[0] if ms else ""
            tabs += "<div class=bar><span class=sm>%s</span>%s</div>" % (T("महीना", "Month"), "".join("<a class='%s' href='%s'>%s · %d</a>" % ("on" if x == m else "", q(v, x), mon_word(x), sum(1 for r in xs if month_of(r) == x)) for x in ms)) if ms else ""
            xs = [r for r in xs if month_of(r) == m]
        if xs and v == "slip":
            body = "<div class=how>%s</div>" % T("<b>%s का DTH पर्चियों का बंडल निकालिए।</b> हर नाम पर: IPD की पर्चियाँ गिनिए, टिक देखिए, सेव दबाइए। पर्चियाँ वापस बंडल में रखिए, कोई पर्ची फेंकनी नहीं है।", "<b>Take out the %s bundle of DTH slips.</b> For each name: count the slips of the IPD, see the tick, save. Put the slips back; none is thrown away.") % mon_word(m)
        elif xs and v == "reg":
            body = "<div class=how>%s</div>" % T("<b>DTH का %s का रजिस्टर खोलिए।</b> हर नाम पर बताइए: नाम है या नहीं।", "<b>Open DTH's register of %s.</b> For each name: is it there or not.") % mon_word(m)
        elif xs:
            body = "<div class=how>%s</div>" % T("गिनती ग़लत लिख दी हो तो यहाँ बदलकर सेव कीजिए।", "A wrong count is changed and saved here.")
        f = reg_card if v == "reg" else slip_card
        body += "<div class=list>%s</div>" % ("".join("<div class=cd data-row=%d>%s</div>" % (r["id"], f(r, en)) for r in xs) or "<div class=cd>%s</div>" % T("यहाँ सब हो गया।", "Nothing is left here."))
    elif v == "boss":
        xs = [r for r in rows if r["stage"] == "boss"]
        body = "<div class=list>%s</div>" % ("".join("<div class=cd data-row=%d>%s</div>" % (r["id"], boss_card(r)) for r in xs) or "<div class=cd>Nothing to decide now. A case comes here when the slips, the tick or the amounts do not agree.</div>")
    elif v == "closed":
        xs = [r for r in rows if r["stage"] == "closed"]
        body = "<div class=list>%s</div>" % (table(xs, en, ("Decided", decided)) if xs else "<div class=cd>None yet.</div>")
    else:
        xs = [r for r in rows if r["stage"] in ("auto", "settled")]
        body = "<div class=list>%s</div>" % (table(xs, en, ("How", lambda r: "%d slips counted" % r["slips"] if r["stage"] == "settled" else "Excel and Labmate agree")) if xs else "<div class=cd>None yet.</div>")
    top = "<div class=top><h1>%s</h1><span class=pill><span id=nleft>%d</span> %s</span><span class=sp></span><span>%s</span></div>" % (T("पुराने केस: पर्ची मिलान", "DTH backlog: slip check"), n["left"], T("बाकी", "with the staff"), esc(who_word(u)))
    js = JS.replace("%BASE%", BASE).replace("%NET%", T("नेटवर्क नहीं, फिर दबाइए", "No network, tap again"))
    h = ("<!doctype html><html lang='%s'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>%s — NK Pathology</title>"
         "<link rel='stylesheet' href='%s'><style>%s</style></head><body>%s%s%s<script>%s</script></body></html>") % (
        "en" if en else "hi", T("पर्ची मिलान", "DTH backlog"), LS.DEVA, CSS, top, tabs, body, js)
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
    if not key.isdigit() or a not in ("slips", "dth", "decide", "reopen"):
        return _bad("?")
    if a in ("decide", "reopen") and not boss(u):
        return _bad(T("अनुमति नहीं", "Not allowed"), 403)
    try:
        c = LS.con_rw()
    except Exception:                                                      # noqa: BLE001
        return _bad(T("लैब का डेटा अभी नहीं मिला", "The lab's data could not be read"), 503)
    try:
        ans = LS.answers(c)

        def put(k, f, v):
            old = ans.get(("register", k, f))
            LS.answer(c, "register", k, f, v, u, "sheet", old=old["value"] if old else None)
        r = next((x for x in load(c, ans) if str(x["id"]) == key), None)
        if not r:                                                          # only a row of the backlog: unpaid, discharged, not paid on DTH payments
            return _bad(T("यह लाइन लिस्ट में नहीं है", "This row is not on the list"), 404)
        if a in ("slips", "dth") and r["stage"] in ("closed", "auto"):
            return _bad(T("इस लाइन का फ़ैसला हो चुका है", "This row is already settled"), 409)
        if a == "slips":
            n, tick = str(j.get("n") if j.get("n") is not None else "").strip(), str(j.get("tick") or "")
            if not re.match(r"^\d{1,2}$", n):
                return _bad(T("कितनी पर्चियाँ, संख्या लिखिए", "Write how many slips"))
            if int(n) and tick not in ("ayushman", "tpa", "none"):
                return _bad(T("टिक किस पर है, बटन दबाइए", "Tap which box is ticked"))
            if not r["ipd"]:
                return _bad(T("पहले DTH रजिस्टर से IPD", "The IPD from DTH's register first"))
            put(key, "slips", str(int(n)))
            put(key, "tick", tick if int(n) else "")
        elif a == "dth":
            v, ip = str(j.get("v") or ""), digits(j.get("ipd"))
            if v not in ("yes", "no"):
                return _bad("?")
            if v == "yes" and not r["ipd"]:
                if not ip or len(ip) > 7:
                    return _bad(T("रजिस्टर में लिखा IPD लिखिए", "Write the IPD from the register"))
                put(key, "ipd", ip)                                        # the bundle comes next
            put(key, "dth", v)
        elif a == "decide":
            v = str(j.get("v") or "")
            if r["stage"] != "boss":
                return _bad("This row is not waiting for a decision", 409)
            if v == "other":
                if not str(j.get("amount") or "").strip():
                    return _bad("Write the amount")
                try:
                    amt = J.money(j.get("amount"))
                except ValueError:
                    return _bad("Write the amount")
            elif v == "lab" and r["lab"] is not None:
                amt = r["lab"]
            elif v in ("xl", "zero"):
                amt = float(r["amount"] or 0) if v == "xl" else 0.0
            else:
                return _bad("?")
            kind = str(j.get("kind") or "")
            put(key, "kind", kind if kind in SCHEMES and kind == r["tick"] else "")
            put(key, "final_note", re.sub(r"\s+", " ", str(j.get("note") or "")).strip()[:NOTE_MAX])
            put(key, "final", "%.2f" % amt)
        else:
            if r["stage"] != "closed":
                return _bad("This row is not decided", 409)
            put(key, "final", "")
        c.commit()
        rows = load(c)
        if a == "reopen":
            return jsonify({"ok": True, "reload": True})
        r = next(x for x in rows if str(x["id"]) == key)
        return jsonify({"ok": True, "html": after(r, en), "stage": r["stage"], "left": counts(rows)["left"]})
    finally:
        c.close()


# ------------------------------------------------------------------------------------------------------------ a decision reaches the other pages
def fixes(c):
    """{workbook row: (amount or None, kind or '', IPD or '')}: what was decided, and an IPD read from DTH's register."""
    if not J.has(c, "lab_answer"):
        return {}
    x = {}
    for k, f, v in c.execute("SELECT key, field, value FROM lab_answer WHERE kind='register' AND field IN ('final','kind','ipd') ORDER BY id"):
        if str(k).isdigit():
            x.setdefault(int(k), {})[f] = str(v or "").strip()
    out = {}
    for k, e in x.items():
        amt = num(e.get("final"))
        if amt is not None or e.get("ipd"):
            out[k] = (amt, e.get("kind", "") if amt is not None and e.get("kind") in SCHEMES else "", digits(e.get("ipd")))
    return out


def _w_cases(fn):
    def cases(c, *a, **k):
        xs = fn(c, *a, **k)
        try:
            fx = fixes(c)
            for r in xs if fx else ():
                f = fx.get(int(r["key"][1:])) if r["key"][0] == "x" else None
                if f:
                    r["ours"] = f[0] if f[0] is not None else r["ours"]
                    r["scheme"] = f[1] or r["scheme"]
                    r["ipd"] = f[2] if f[2] and bad_ipd(r["ipd"], r["doa"]) else r["ipd"]
                    r["dropped"] = f[0] == 0
        except Exception as ex:                                            # noqa: BLE001 -- the list as the workbook has it, and said in the log
            print("lab_register: the decisions were not applied to DTH's cases: %r" % ex, file=sys.stderr)
        return xs
    return cases


def _w_left(fn):
    return lambda c: [r for r in fn(c) if not r.get("dropped")]


def _w_con(fn):
    """The discharge register's read-only connection: `admissions` with the decisions laid over it, for this connection alone."""
    def lab_con(*a, **k):
        c = fn(*a, **k)
        try:
            fx = fixes(c)
            if fx and J.has(c, "admissions"):
                c.execute("PRAGMA query_only=0")                           # the file stays mode=ro: only this connection's own temp tables
                c.execute("CREATE TEMP TABLE reg_fix (id INTEGER PRIMARY KEY, amount REAL, scheme TEXT, ipd TEXT)")
                doa = dict(c.execute("SELECT id, doa FROM main.admissions").fetchall())
                ipd = dict(c.execute("SELECT id, ipd FROM main.admissions").fetchall())
                c.executemany("INSERT INTO reg_fix VALUES (?,?,?,?)", [(i, f[0], f[1] or None, f[2] if f[2] and bad_ipd(ipd.get(i), doa.get(i)) else None) for i, f in fx.items()])
                cs = ", ".join("COALESCE(f.%s, a.%s) AS %s" % (x, x, x) if x in ("amount", "scheme", "ipd") else "a.%s" % x for x in [q[1] for q in c.execute("PRAGMA main.table_info(admissions)")])
                c.execute("CREATE TEMP VIEW admissions AS SELECT %s FROM main.admissions a LEFT JOIN reg_fix f ON f.id=a.id" % cs)
                c.commit()
        except Exception as ex:                                            # noqa: BLE001
            print("lab_register: the decisions were not applied to the discharge register: %r" % ex, file=sys.stderr)
        finally:
            c.execute("PRAGMA query_only=1")
        return c
    return lab_con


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
    return ("<section><a class='big' href='%s' style='display:block;text-align:center'>पुराने केस: पर्ची मिलान%s ›</a></section>" % (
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
                h = h[:i] + "<a class='' href='%s'>DTH backlog</a>" % BASE + h[i:]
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
                h = h[:i] + "<a class='' href='%s'>पुराने केस</a>" % BASE + h[i:]
    except RuntimeError:
        pass
    return h


_LTABS_OLD = None


def frame(fn):
    def w():
        u = LS.user()
        if not may(u):
            import lab_tools as LT                                         # noqa: PLC0415
            return LT.closed("पुराने केस: पर्ची मिलान")
        try:
            c = J.con()
        except Exception as ex:                                            # noqa: BLE001
            return W.broken("DTH backlog", ex)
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
    import lab_discharge as LD                                             # noqa: PLC0415
    import lab_dthpay as P                                                 # noqa: PLC0415
    if not getattr(P.cases, "_s1534", False):                              # S1534: what was decided reaches the receivable, DTH payments, the discharge register
        P.cases, P.left, LD.lab_con = _w_cases(P.cases), _w_left(P.left), _w_con(LD.lab_con)
        P.cases._s1534 = True
    import lab_owner as O                                                  # noqa: PLC0415
    btn = '<a class=bt href="/finance/lab/dthpay">DTH payments</a>'
    if btn in O.BODY and BASE not in O.BODY:
        O.BODY = O.BODY.replace(btn, btn + '<a class=bt href="%s">DTH backlog</a>' % BASE, 1)          # his page, the DTH box
    try:
        import lab_bhawna_more as BM                                       # noqa: PLC0415
        if not getattr(BM.dtabs, "_s1531", False):
            old_tabs = BM.dtabs
            BM.dtabs = lambda on, it: old_tabs(on, it) + "<a class='kbt' href='%s'>DTH backlog</a>" % BASE                 # Dr Bhawna's DTH pages
            BM.dtabs._s1531 = True
    except Exception:                                                      # noqa: BLE001
        pass
    bp.add_url_rule(BASE, "s1531_page", frame(page))
    bp.add_url_rule(BASE + "/do", "s1531_do", do, methods=["POST"])
    bp.record(_wrap)
    return bp

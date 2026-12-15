#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_centre.py -- S1350_LAB_SARAN_CENTRE (NK Pathology, session 708, 15-Dec-2026). His FINAL 05:43 on the canvas
L52jRA3pChfrw53VVwxyMY (Saran Hospital -- its own centre; cash only; the other rows stay 'Lab counter'):

  * Saran Hospital (Dr G.S. Khanduja) is recognised from Labmate's own bill: the referrer or the company says KHANDUJ or
    SARAN (never a DTH / Ayushman / TPA company). Everywhere NK names a bill's centre it now says 'Saran Hospital'.
  * Its balances sit on the hospital, not the patient: off reception's 'take balance' lists (where = 'centre'), and the
    report goes without the balance check. The money is settled once a month against the statement.
  * GET  /finance/lab/centre/saran[?m=YYYY-MM]   the month's statement, A4 black and white (Dr Bhawna, the owner)
    GET  /finance/lab/centre/saran/pay           cash received for a month (Dr Bhawna, the owner)
    POST /finance/lab/centre/api {month, cash, date}
  * His balances page gains the Saran account (this month so far, the last statement, Statement / Cash received).
  * A month paid in full closes its Saran rows; a part payment carries the rest to the next statement.
  * Module lab.centre_statement live (list version 6).
Writes ONLY its own table lab_centre_pay in lab.db. Labmate is never written.
"""
import datetime as dt
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import lab_journey as J                                                    # noqa: E402

KIT = "S1350_LAB_SARAN_CENTRE"                 # + S1381_LAB_SARAN_START (15-Dec-2026)
SARAN = "Saran Hospital"
SARAN_DOC = "Dr G.S. Khanduja"
SARAN_RX = re.compile(r"KHANDUJ|SARAN", re.I)
SCHEME_RX = re.compile(r"AYUSH|TPA|CASHLESS|DTH", re.I)
PAGE = "/finance/lab/centre/saran"
PAY_PAGE = "/finance/lab/centre/saran/pay"
API = "/finance/lab/centre/api"
START = "2026-09"                      # S1381: his word 15-Dec 18:27 "from Sept" -- used when the setting is absent
START_KEY = "lab.saran.start"          # S1381: the first month the account shows, a setting (YYYY-MM)
CACHE_S = 60
SCHEMA = (
    "CREATE TABLE IF NOT EXISTS lab_centre_pay (id INTEGER PRIMARY KEY AUTOINCREMENT, centre TEXT NOT NULL, month TEXT"
    " NOT NULL, cash REAL NOT NULL, paid_on TEXT, who TEXT, at TEXT NOT NULL)",
)
_cache = {"at": 0.0, "key": None, "acc": None}


def start():
    """S1381: the first month of Saran's account -- the setting lab.saran.start (YYYY-MM), else START."""
    v = ""
    try:
        LS = sys.modules.get("lab_staff")
        if LS is not None:
            v = str(LS.setting(START_KEY, "") or "").strip()
    except Exception:                                                      # noqa: BLE001
        v = ""
    return v if re.match(r"^20\d\d-(0[1-9]|1[0-2])$", v) else START


def ensure(c):
    for s in SCHEMA:
        c.execute(s)
    c.commit()


def is_saran(refby, company):
    co = "%s" % (company or "")
    if SCHEME_RX.search(co):
        return False
    return bool(SARAN_RX.search("%s" % (refby or "")) or SARAN_RX.search(co))


# ------------------------------------------------------------------------------------------------ the month's bills
def month_bills(c, month):
    """Saran's bills of one month (lab PC, not cancelled, not the sugar bulk) with a balance on Labmate's bill."""
    if not J.has(c, "bills"):
        return []
    cols = J.cols(c, "bills")
    want = [x for x in ("age", "sex", "refby", "req_no") if x in cols]
    sel = ["source", "refno", "bill_date", "srlno", "name", "company", "net", "bal"] + want
    out = []
    for r in c.execute("SELECT %s FROM bills WHERE cancelled=0 AND source=? AND bill_date LIKE ? AND bal>?"
                       " ORDER BY bill_date, refno" % ", ".join(sel), (J.MACHINE, month + "%", J.BAL_MIN)):
        b = dict(zip(sel, r))
        if J.is_bulk(b["srlno"]):
            continue
        b["req"] = J.norm_num(b.get("req_no")) or None
        f = J.family_of(b["req"], J.books(c)) if b["req"] else None
        if f:                                              # a slip book's own centre wins, as the ledger does
            continue
        if not is_saran(b.get("refby"), b.get("company")):
            continue
        b["key"] = J.bkey(b["source"], b["refno"])
        out.append(b)
    return out


def _months(upto):
    s = start()
    out, y, m = [], int(s[:4]), int(s[5:7])
    while "%04d-%02d" % (y, m) <= upto:
        out.append("%04d-%02d" % (y, m))
        m += 1
        if m == 13:
            y, m = y + 1, 1
    return out


def paid_by_month(c):
    ensure(c)
    out = {}
    for m, cash in c.execute("SELECT month, cash FROM lab_centre_pay WHERE centre=?", (SARAN,)):
        out[m] = round(out.get(m, 0) + float(cash or 0), 2)
    return out


def account(c):
    """Every month from START to now: {month, n, due, paid, carry_in, total, left, settled}. Kept CACHE_S seconds."""
    ensure(c)
    k = (c.execute("SELECT COUNT(*), MAX(id) FROM lab_centre_pay").fetchone(),
         c.execute("SELECT COUNT(*), MAX(asof) FROM bills").fetchone() if J.has(c, "bills") else None, J.today(), start())
    now = time.time()
    if _cache["key"] == k and now - _cache["at"] < CACHE_S and _cache["acc"] is not None:
        return _cache["acc"]
    paid = paid_by_month(c)
    rows, carry = [], 0.0
    for m in _months(J.today()[:7]):
        bl = month_bills(c, m)
        due = round(sum(float(b["bal"] or 0) for b in bl), 2)
        p = paid.get(m, 0.0)
        total = round(due + carry, 2)
        left = round(total - p, 2)
        if bl or p or carry:
            rows.append({"month": m, "n": len(bl), "due": due, "paid": p, "carry_in": round(carry, 2), "total": total,
                         "left": left, "settled": left <= J.BAL_MIN})
        carry = max(0.0, left)
    _cache.update(at=now, key=k, acc=rows)
    return rows


def settled_months(c):
    return set(r["month"] for r in account(c) if r["settled"])


def add_pay(c, who, month, cash, paid_on=None):
    ensure(c)
    if not re.match(r"^\d{4}-\d{2}$", str(month or "")):
        raise ValueError("Month needed")
    try:
        v = round(float(str(cash).replace(",", "").strip()), 2)
    except (TypeError, ValueError):
        raise ValueError("Cash amount needed")
    if v <= 0:
        raise ValueError("Cash amount needed")
    d = str(paid_on or J.today())[:10]
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", d) or d > J.today():
        raise ValueError("Date paid: today or earlier")
    cur = c.execute("INSERT INTO lab_centre_pay (centre, month, cash, paid_on, who, at) VALUES (?,?,?,?,?,?)",
                    (SARAN, month, v, d, who, J.stamp()))
    J.add_event(c, "centre_pay", who, None, None, value=str(v), detail="%s %s %s" % (SARAN, month, d))
    c.commit()
    _cache["key"] = None
    return cur.lastrowid


# ------------------------------------------------------------------------------------------------ the rebinds
def _wrap_centre(fn):
    def centre_of_ref(refby, company=None):
        if is_saran(refby, company):
            return SARAN
        return fn(refby, company)
    centre_of_ref._s1350 = True
    return centre_of_ref


def _wrap_bal_row(fn):
    def _bal_row(c, b, marks, today_s):
        r = fn(c, b, marks, today_s)
        try:
            if r.get("centre") == SARAN:
                r["where"], r["holder"] = "centre", SARAN
                if r["state"] == "open" and (r["day"] or "")[:7] in settled_months(c):
                    r["state"] = "closed"
        except Exception:                                                  # noqa: BLE001 -- the row as before
            pass
        return r
    _bal_row._s1350 = True
    return _bal_row


def _wrap_hand_over(fn):
    def hand_over(c, who, sid, to, time_hm=None, bal_how=None, bk=None, staff_for_balance=None):
        key = bk
        if not key and sid:
            m = c.execute("SELECT bkey FROM lab_match WHERE sample_id=?", (sid,)).fetchone()
            key = m[0] if m and m[0] else None
        r = J.bal_of(c, key) if key else None
        if r and r.get("centre") == SARAN and bal_how not in ("cash", "upi"):
            return J._hand_over_s1281(c, who, sid, to, time_hm=time_hm, bal_how=bal_how, bk=bk,
                                      staff_for_balance=staff_for_balance)
        return fn(c, who, sid, to, time_hm=time_hm, bal_how=bal_how, bk=bk, staff_for_balance=staff_for_balance)
    hand_over._s1350 = True
    return hand_over


# ------------------------------------------------------------------------------------------------ the pages
def _web():
    import lab_staff as LS                                                 # noqa: PLC0415
    import lab_journey_web as W                                            # noqa: PLC0415
    return LS, W


def may(u):
    LS, W = _web()
    return LS.is_owner(u) or W.may_desk(u)


def _mname(m):
    try:
        return dt.date(int(m[:4]), int(m[5:7]), 1).strftime("%B %Y")
    except ValueError:
        return m


def _inr(x):
    v = int(round(float(x or 0)))
    s = str(abs(v))
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        s = ",".join(parts) + "," + tail
    return ("-" if v < 0 else "") + s


ST_CSS = ("@page{size:A4;margin:14mm}body{margin:0;font-family:Arial,Helvetica,sans-serif;color:#000;background:#fff}"
          ".pg{max-width:182mm;margin:0 auto;padding:10px}.hd{display:flex;justify-content:space-between;border-bottom:2px"
          " solid #000;padding-bottom:8px}.sm{font-size:12px}h1{font-size:18px;margin:12px 0}.box{display:grid;"
          "grid-template-columns:repeat(4,1fr);border:1px solid #000;font-size:12px;margin-bottom:12px}.box div{padding:"
          "7px 9px;border-right:1px solid #000}.box div:last-child{border-right:0}.box b{font-size:16px;display:block}"
          "table{width:100%;border-collapse:collapse;font-size:12px}th{text-align:left;border-bottom:1px solid #000;"
          "padding:5px 4px}td{padding:5px 4px;border-bottom:1px solid #ccc}td.n,th.n{text-align:right}tr.tot td{border-top:"
          "2px solid #000;font-weight:700}.pay{border:1px solid #000;padding:9px 11px;font-size:12px;line-height:1.6;"
          "margin-top:12px}.sig{display:grid;grid-template-columns:1fr 1fr;gap:60px;margin-top:60px;font-size:12px}.sig div"
          "{border-top:1px solid #000;padding-top:6px}.np{margin:10px 0}.np a{margin-right:12px;font-size:13px}"
          "@media print{.np{display:none}}")


def statement_html(c, month, made_by=""):
    LS, _W = _web()
    e = LS.esc
    acc = dict((r["month"], r) for r in account(c))
    a = acc.get(month) or {"n": 0, "due": 0, "paid": 0, "carry_in": 0, "total": 0, "left": 0}
    bl = month_bills(c, month)
    pays = c.execute("SELECT cash, paid_on, who FROM lab_centre_pay WHERE centre=? AND month=? ORDER BY id",
                     (SARAN, month)).fetchall()
    rows = []
    for b in bl:
        ts = ", ".join(t[1] for t in J.tests_of(c, b["source"], b["refno"])[:6])
        agesex = "/".join(x for x in (str(b.get("age") or "").replace("Yr.", "").replace("Yr", "").strip(),
                                      str(b.get("sex") or "").strip()) if x)
        rows.append("<tr><td>%s</td><td>%s</td><td>%s %s</td><td>%s</td><td class='n'>%s</td></tr>" % (
            e(J.dm((b["bill_date"] or "")[:10])), e(J.norm_num(b["srlno"])), e(b["name"] or "—"), e(agesex), e(ts or "—"),
            _inr(b["bal"])))
    pl = "".join("%s · ₹ %s · cash · entered by %s<br>" % (e(J.dm(p[1] or "")), _inr(p[0]), e((p[2] or "").capitalize()))
                 for p in pays) or "None yet.<br>"
    left = a["left"]
    nxt = (dt.date(int(month[:4]), int(month[5:7]), 28) + dt.timedelta(days=4)).strftime("%B")
    tail = ("<b>Still due: ₹ %s</b> — carried to the %s statement" % (_inr(left), nxt)) if left > J.BAL_MIN else \
        "<b>Paid in full.</b>"
    prev = (dt.date(int(month[:4]), int(month[5:7]), 1) - dt.timedelta(days=1)).strftime("%Y-%m")
    nx = (dt.date(int(month[:4]), int(month[5:7]), 28) + dt.timedelta(days=4)).strftime("%Y-%m")
    nav = "<div class='np'><a href='%s?m=%s'>‹ %s</a>%s<a href='%s'>Cash received →</a><a href='/finance/lab/balances'>" \
          "Lab balances</a></div>" % (PAGE, prev, _mname(prev), ("<a href='%s?m=%s'>%s ›</a>" % (PAGE, nx, _mname(nx)))
                                      if nx <= J.today()[:7] else "", PAY_PAGE)
    return ("<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,"
            "initial-scale=1'><title>%s statement %s — NK Pathology</title><style>%s</style></head><body><div class='pg'>%s"
            "<div class='hd'><div><div style='font-size:22px;font-weight:800'>NK Pathology</div><div class='sm'>Bareilly · "
            "Lab statement</div></div><div class='sm' style='text-align:right'>Statement SH-%s<br>Made %s%s</div></div>"
            "<h1>%s · %s — %s</h1><div class='box'><div>Bills<b>%d</b></div><div>This month<b>₹ %s</b></div><div>Carried "
            "from earlier<b>₹ %s</b></div><div>Total due<b>₹ %s</b></div></div><table><tr><th>Date</th><th>Lab No.</th><th>"
            "Patient</th><th>Tests</th><th class='n'>Amount</th></tr>%s<tr class='tot'><td colspan='4'>Total for %s · %d "
            "bills</td><td class='n'>₹ %s</td></tr></table><div class='pay'><b>Cash received against this statement</b><br>"
            "%s%s</div><div class='sm' style='margin-top:8px'>Amounts are the balance on Labmate's own bill. A bill the "
            "patient paid at the counter does not appear here.</div><div class='sig'><div>For NK Pathology · Dr Bhawna "
            "Agarwal</div><div>Received for %s</div></div></div></body></html>" % (
                SARAN, e(month), ST_CSS, nav, e(month), e(J.dm(J.today())), (" · " + e(made_by.capitalize())) if made_by
                else "", SARAN, SARAN_DOC, _mname(month), a["n"], _inr(a["due"]), _inr(a["carry_in"]), _inr(a["total"]),
                "".join(rows) or "<tr><td colspan='5'>No Saran Hospital bill this month.</td></tr>", _mname(month), a["n"],
                _inr(a["due"]), pl, tail, SARAN))


def statement_page():
    from flask import Response, request                                    # noqa: PLC0415
    LS, _W = _web()
    u = LS.user()
    if not may(u):
        return Response("This page is not open for this login.", status=403, mimetype="text/plain")
    m = str(request.args.get("m") or "")
    if not re.match(r"^\d{4}-\d{2}$", m) or m > J.today()[:7] or m < start():
        t = dt.date.fromisoformat(J.today())
        m = (t.replace(day=1) - dt.timedelta(days=1)).strftime("%Y-%m")
    c = J.con()
    try:
        return Response(statement_html(c, m, u), mimetype="text/html", headers={"Cache-Control": "no-store"})
    finally:
        c.close()


def pay_page():
    from flask import Response                                             # noqa: PLC0415
    LS, _W = _web()
    u = LS.user()
    if not may(u):
        return Response("This page is not open for this login.", status=403, mimetype="text/plain")
    e = LS.esc
    c = J.con()
    try:
        acc = account(c)
    finally:
        c.close()
    open_ = [r for r in acc if r["left"] > J.BAL_MIN and r["month"] < J.today()[:7]]
    cur = open_[0] if open_ else (acc[-1] if acc else None)
    opts = "".join("<option value='%s'%s>%s — due ₹ %s</option>" % (r["month"], " selected" if cur and r["month"] ==
                                                                     cur["month"] else "", _mname(r["month"]),
                                                                     _inr(max(0, r["left"])))
                   for r in reversed(acc)) or "<option value='%s'>%s</option>" % (J.today()[:7], _mname(J.today()[:7]))
    lines = "".join("<div class='row'><span>%s</span><span>₹ %s due · ₹ %s received</span><b>%s</b></div>" % (
        _mname(r["month"]), _inr(r["total"]), _inr(r["paid"]), "Paid" if r["settled"] else "₹ %s left" % _inr(r["left"]))
        for r in reversed(acc[-6:])) or "<div class='row'>No Saran Hospital bills yet.</div>"
    body = ("<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,"
            "initial-scale=1'><title>Saran Hospital — cash received</title><style>body{margin:0;background:#F4F6F5;"
            "font-family:system-ui,sans-serif;color:#161C1A}.w{max-width:460px;margin:0 auto;padding:14px 12px}a{color:"
            "#0E6E5C}.b{background:#fff;border:1px solid #E2E8E5;border-radius:12px;padding:10px 12px;margin:10px 0}"
            ".row{display:flex;justify-content:space-between;gap:8px;font-size:14px;padding:6px 0;border-bottom:1px solid"
            " #EEF1EF}input,select{width:100%%;min-height:44px;box-sizing:border-box;border:1px solid #CDE5D3;"
            "border-radius:8px;padding:0 10px;font-size:15px;margin:4px 0 8px}button{width:100%%;min-height:48px;border:0;"
            "background:#2E7D3A;color:#fff;border-radius:10px;font-size:15px;font-weight:700}label{font-size:12px;"
            "color:#5B6661}#msg{min-height:20px;font-size:14px;margin-top:8px}</style></head><body><div class='w'>"
            "<a href='/finance/lab/balances'>← Lab balances</a><h1 style='font-size:20px;margin:8px 0 2px'>%s</h1>"
            "<div style='font-size:13px;color:#3B4642'>%s · centre account</div><div class='b'>%s</div>"
            "<div class='b'><b style='color:#2E7D3A'>Cash received</b><br><label for='m'>Against the statement of</label>"
            "<select id='m'>%s</select><label for='cash'>Cash ₹</label><input id='cash' inputmode='numeric'>"
            "<label for='d'>Date paid</label><input id='d' type='date' value='%s' max='%s'><button id='sv' "
            "onclick='save()'>Save</button><div id='msg'></div></div><a href='%s'>Statement →</a></div><script>"
            "function save(){var b=document.getElementById('sv'),m=document.getElementById('msg');b.disabled=true;"
            "fetch('%s',{method:'POST',headers:{'Content-Type':'application/json'},credentials:'same-origin',"
            "body:JSON.stringify({month:document.getElementById('m').value,cash:document.getElementById('cash').value,"
            "date:document.getElementById('d').value})}).then(function(r){return r.json().then(function(j){return [r.status,"
            "j]})}).then(function(x){if(x[0]==200&&x[1].ok){m.textContent='Saved';setTimeout(function(){location.reload()},"
            "700)}else{m.textContent=x[1].message||'Not saved';b.disabled=false}}).catch(function(){m.textContent="
            "'Not saved — no connection';b.disabled=false})}</script></body></html>" % (
                SARAN, SARAN_DOC, lines, opts, e(J.today()), e(J.today()), PAGE, API))
    return Response(body, mimetype="text/html", headers={"Cache-Control": "no-store"})


def api():
    from flask import jsonify, request                                     # noqa: PLC0415
    LS, _W = _web()
    u = LS.user()
    if not may(u):
        return jsonify({"ok": False, "message": "Only Dr Bhawna or Dr Manoj"}), 403
    j = request.get_json(silent=True) or {}
    c = J.con()
    try:
        rid = add_pay(c, u, j.get("month"), j.get("cash"), j.get("date"))
        return jsonify({"ok": True, "id": rid})
    except ValueError as ex:
        return jsonify({"ok": False, "message": str(ex)}), 400
    finally:
        c.close()


def account_section(c):
    acc = account(c)
    this = J.today()[:7]
    cur = [r for r in acc if r["month"] == this]
    last = [r for r in acc if r["month"] < this]
    cn = cur[0] if cur else {"n": 0, "due": 0}
    ln = ""
    if last:
        x = last[-1]
        ln = " · %s statement ₹ %s — %s" % (_mname(x["month"]).split()[0], _inr(x["total"]), "paid" if x["settled"] else (
            "₹ %s received, ₹ %s carried" % (_inr(x["paid"]), _inr(x["left"])) if x["paid"] else "not paid yet"))
    return ("<section><div class='cd' style='border:1px solid #C9D7EC'><div class='row'><b class='f1' style='color:#1D4F91'>"
            "%s · %s — centre account</b></div><div class='sm2'>%s so far: %d bills · ₹ %s%s</div><div class='row' "
            "style='margin-top:8px;gap:8px'><a class='bt' href='%s' style='background:#1b2430'>Statement →</a><a class='bt' "
            "href='%s' style='background:#2E7D3A'>Cash received</a></div></div></section>" % (
                SARAN, SARAN_DOC, _mname(this).split()[0], cn["n"], _inr(cn["due"]), ln, PAGE, PAY_PAGE))


def _wrap_balances(fn):
    def w(*a, **k):
        r = fn(*a, **k)
        try:
            if getattr(r, "status_code", 200) == 200 and hasattr(r, "get_data"):
                h = r.get_data(as_text=True)
                i = h.find("<section><h2 class='am'>With the patient")
                if i >= 0:
                    c = J.con()
                    try:
                        sec = account_section(c)
                    finally:
                        c.close()
                    r.set_data(h[:i] + sec + h[i:])
        except Exception:                                                  # noqa: BLE001 -- the page as before
            pass
        return r
    w.__name__ = getattr(fn, "__name__", "w")
    w._s1350 = True
    return w


def _record(state):
    vf = state.app.view_functions
    for ep, fn in list(vf.items()):
        if ep.rsplit(".", 1)[-1] == "s1334_balances" and not getattr(fn, "_s1350", False):
            vf[ep] = _wrap_balances(fn)


def _wrap_modules(W):
    old = W.modules

    def modules(u):
        mods = old(u)
        for m in mods:
            if m["id"] == "lab.centre_statement":
                who = W._logins(W.desk_logins(), {"owner"})
                m.update(state="live", door=None, method=None, page=PAGE, page_pay=PAY_PAGE, who=who,
                         what="Saran Hospital (Dr G.S. Khanduja): the monthly statement, A4 (?m=YYYY-MM), and cash received",
                         for_you=bool(W.LS.is_owner(u) or (u and u in who)))
        return mods
    modules._s1350 = True
    return modules


def attach(bp, fin_db_getter=None):
    """Called by lab_door.py at import time."""
    LS, W = _web()
    if LS._fin_db is None and fin_db_getter is not None:
        LS._fin_db = fin_db_getter
    if not getattr(J.centre_of_ref, "_s1350", False):
        J.centre_of_ref = _wrap_centre(J.centre_of_ref)
    if not getattr(J._bal_row, "_s1350", False):
        J._bal_row = _wrap_bal_row(J._bal_row)
    if not getattr(J.hand_over, "_s1350", False):
        J.hand_over = _wrap_hand_over(J.hand_over)
    if not getattr(W.modules, "_s1350", False):
        W.modules = _wrap_modules(W)
        W.MODULES_VERSION = 6
    bp.add_url_rule(PAGE, "s1350_statement", statement_page)
    bp.add_url_rule(PAY_PAGE, "s1350_pay", pay_page)
    bp.add_url_rule(API, "s1350_api", api, methods=["POST"])
    bp.record(_record)
    return bp


def counts(lab_db):
    """The installer's read-only look at the live copy: per month, bills whose referrer / company says KHANDUJ or
    SARAN, and the spellings -- numbers and the doctor / hospital names only, never a patient."""
    import sqlite3                                                         # noqa: PLC0415
    try:
        c = sqlite3.connect("file:%s?mode=ro" % lab_db, uri=True, timeout=10)
        try:
            cols = [r[1] for r in c.execute("PRAGMA table_info(bills)")]
            rb = "refby" if "refby" in cols else "''"
            rows = c.execute("SELECT substr(bill_date,1,7), %s, company, bal FROM bills WHERE cancelled=0 AND source=?"
                             % rb, (J.MACHINE,)).fetchall()
        finally:
            c.close()
    except Exception as ex:                                                # noqa: BLE001
        print("      the count could not be read (%s)" % type(ex).__name__)
        return 0
    by_m, spell = {}, {}
    for m, ref, co, bal in rows:
        if not is_saran(ref, co):
            continue
        x = by_m.setdefault(m, [0, 0, 0.0])
        x[0] += 1
        if float(bal or 0) > J.BAL_MIN:
            x[1] += 1
            x[2] += float(bal or 0)
        for f, v in (("referrer", ref), ("company", co)):
            if v and SARAN_RX.search(str(v)):
                spell["%s: %s" % (f, str(v).strip().upper())] = spell.get("%s: %s" % (f, str(v).strip().upper()), 0) + 1
    for m in sorted(by_m)[-6:]:
        print("      %s  bills %d  with a balance %d  ₹ %s" % (m, by_m[m][0], by_m[m][1], _inr(by_m[m][2])))
    for s, n in sorted(spell.items(), key=lambda x: -x[1])[:8]:
        print("      %s  (%d)" % (s, n))
    if not by_m:
        print("      no bill says KHANDUJ or SARAN yet")
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "counts":
        sys.exit(counts(sys.argv[2]))
    print("usage: lab_centre.py counts <lab.db>")
    sys.exit(2)

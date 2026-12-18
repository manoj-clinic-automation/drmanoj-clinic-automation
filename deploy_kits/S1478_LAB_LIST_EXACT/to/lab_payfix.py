# -*- coding: utf-8 -*-
"""lab_payfix.py -- S1478_LAB_LIST_EXACT (NK Pathology, session 737, 18-Dec-2026). His 20:31: 'payment came today, but it was marked twice. So, how to undo or edit these wrong entries?'

  /finance/lab/payments/fix   the balance payments entered in the last two weeks, those that look entered twice first; 'Take out' with a second tap. Him and Dr Bhawna.
A payment taken out is counted nowhere: not in the day's cash, the statement, the balance or the staff member's account; the right one is then entered as always. The row stays, with who took
it out, when and why (lab_bal kind 'taken_x' and a row 'undo'), and 'Put back' undoes it. The same amount for the same bill and day is not taken a second time from staff.
Labmate is never written."""
import json
import os
import re
import sys

from flask import Response, jsonify, request

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import lab_bhawna_pages as B                                               # noqa: E402
import lab_journey as J                                                    # noqa: E402
import lab_journey_web as W                                                # noqa: E402
import lab_look as LK                                                      # noqa: E402
import lab_staff as LS                                                     # noqa: E402

KIT = "S1478_LAB_LIST_EXACT"
PAGE, DO, DAYS = "/finance/lab/payments/fix", "/finance/lab/payments/fix/do", 14
WHY = ("Entered twice", "Wrong amount", "Wrong patient", "Not received")
esc = LK.esc


def _cols(c):
    return "ref" in J.cols(c, "lab_bal")


def rows(c, days=DAYS):
    """[{id, on, bkey, row, cash, upi, from, who, at, day, twin, why, by}], the newest first; twin = the same amount stands a second time for the bill"""
    import datetime as dt                                                  # noqa: PLC0415
    since = (dt.date.fromisoformat(J.today()) - dt.timedelta(days=days)).isoformat()
    got = c.execute("SELECT id, kind, bkey, cash, upi, IFNULL(from_who, IFNULL(staff, 'Patient')), who, at, IFNULL(paid_on, substr(at,1,10)) FROM lab_bal WHERE kind IN ('taken','taken_x') AND at>=? ORDER BY id DESC", (since,)).fetchall()
    un = dict((r[0], r[1:]) for r in c.execute("SELECT ref, reason, who, at FROM lab_bal WHERE kind='undo' ORDER BY id").fetchall())
    n = {}
    for r in got:
        if r[1] == "taken":
            k = (r[2], round(r[3] or 0, 2) + round(r[4] or 0, 2))
            n[k] = n.get(k, 0) + 1
    out = []
    for i, kind, bk, cash, upi, fw, who, at, day in got:
        x = un.get(i) or (None, None, None)
        out.append({"id": i, "on": kind == "taken", "bkey": bk, "row": J.bal_of(c, bk) or {}, "cash": cash or 0, "upi": upi or 0, "from": fw, "who": who, "at": at, "day": day,
                    "twin": kind == "taken" and n.get((bk, round(cash or 0, 2) + round(upi or 0, 2)), 0) > 1, "why": x[0], "by": x[1], "un_at": x[2]})
    return out


def _upto(at):
    """two seconds later: the rows of one save"""
    import datetime as dt                                                  # noqa: PLC0415
    try:
        return (dt.datetime.strptime(at[:19], "%Y-%m-%d %H:%M:%S") + dt.timedelta(seconds=2)).strftime("%Y-%m-%d %H:%M:%S")
    except (TypeError, ValueError):
        return at


def _twin_of(c, who, staff, at, row, total, sign):
    """The staff member's own account moved with the payment (S1418): it moves back with it."""
    if not staff:
        return
    note = "Lab No. %s · %s" % (row.get("lab_no"), J.dm(row.get("day")))
    r = c.execute("SELECT sample_id, amount FROM staff_balance WHERE kind='paid' AND staff=? AND note=? AND at>=? AND at<=? AND amount>0 ORDER BY id LIMIT 1", (staff, note, at, _upto(at))).fetchone()
    if r:
        c.execute("INSERT INTO staff_balance (staff, sample_id, amount, kind, who, at, note) VALUES (?,?,?, 'paid', ?, ?, ?)", (staff, r[0], sign * min(r[1], total), who, J.stamp(), note + (" · taken out" if sign < 0 else " · put back")))


def take_out(c, who, rid, why):
    r = c.execute("SELECT bkey, cash, upi, staff, at, kind FROM lab_bal WHERE id=?", (rid,)).fetchone()
    if not r or r[5] != "taken":
        raise ValueError("That payment is not there any more. Please open the page again.")
    if why not in WHY:
        raise ValueError("Please pick why.")
    bk, cash, upi, staff, at, _k = r
    tot, row = round((cash or 0) + (upi or 0), 2), J.bal_of(c, bk) or {}
    c.execute("UPDATE lab_bal SET kind='taken_x' WHERE id=? AND kind='taken'", (rid,))
    c.execute("INSERT INTO lab_bal (bkey, kind, ref, reason, who, at) VALUES (?, 'undo', ?, ?, ?, ?)", (bk, rid, why, who, J.stamp()))
    c.execute("UPDATE lab_bal SET kind='part_wait_x' WHERE kind='part_wait' AND ref=?", (rid,))
    _twin_of(c, who, staff, at, row, tot, -1)
    for eid, v in c.execute("SELECT id, value FROM lab_event WHERE kind='bal_taken' AND bkey=? AND at>=? AND at<=?", (bk, at, _upto(at))).fetchall():      # the patient's own list of steps: the row in lab_bal keeps it all
        try:
            x = json.loads(v or "{}")
        except ValueError:
            x = {}
        if round((x.get("cash") or 0) + (x.get("upi") or 0), 2) == tot:
            c.execute("DELETE FROM lab_event WHERE id=?", (eid,))
            break
    c.commit()
    return tot


def put_back(c, who, rid):
    r = c.execute("SELECT bkey, cash, upi, staff, at, kind, IFNULL(paid_on, substr(at,1,10)) FROM lab_bal WHERE id=?", (rid,)).fetchone()
    if not r or r[5] != "taken_x":
        raise ValueError("That payment is not there any more. Please open the page again.")
    bk, cash, upi, staff, at, _k, day = r
    row, tot = J.bal_of(c, bk) or {}, round((cash or 0) + (upi or 0), 2)
    if tot > (row.get("due") or 0) + J.BAL_MIN:
        raise ValueError("Only %s is due now, so %s cannot be put back." % (J.inr(row.get("due") or 0), J.inr(tot)))
    c.execute("UPDATE lab_bal SET kind='taken' WHERE id=?", (rid,))
    c.execute("DELETE FROM lab_bal WHERE kind='undo' AND ref=?", (rid,))
    c.execute("UPDATE lab_bal SET kind='part_wait' WHERE kind='part_wait_x' AND ref=?", (rid,))
    _twin_of(c, who, staff, at, row, tot, 1)
    left = round((row.get("due") or 0) - tot, 2)
    c.execute("INSERT INTO lab_event (sample_id, bkey, kind, value, who, at) VALUES (NULL, ?, 'bal_taken', ?, ?, ?)", (bk, json.dumps({"cash": cash or 0, "upi": upi or 0, "staff": staff, "paid_on": day, "left": left}, ensure_ascii=False), who, at))
    c.commit()
    return tot


_take = J.bal_take


def bal_take(c, who, bk, cash=None, upi=None, staff=None, paid_on=None, **kw):
    """The same amount for the same bill on the same day is one payment entered again: said, and not kept. He and Dr Bhawna can, ten minutes later."""
    r = J.bal_of(c, bk)
    tot = round(J.money(cash) + J.money(upi), 2)
    day = J.paid_on_ok(r, paid_on) if r else None
    if tot > 0 and r:
        x = c.execute("SELECT who, at FROM lab_bal WHERE bkey=? AND kind='taken' AND IFNULL(paid_on, substr(at,1,10))=? AND ROUND(IFNULL(cash,0)+IFNULL(upi,0),2)=? ORDER BY id DESC LIMIT 1", (bk, day, tot)).fetchone()
        if x:
            t = J.parse_t(x[1])
            mine = W.may_bal_page(who)
            if not mine:
                raise ValueError("%s पहले ही चढ़ चुका है: %s, %s। दूसरी बार है तो Dr Bhawna से पूछें।" % (J.inr(tot), LK.t12(x[1]), W.display(x[0])))
            if t and (J.now() - (t if t.tzinfo else t.replace(tzinfo=J.now().tzinfo))).total_seconds() < 600:
                raise ValueError("%s is already entered for this bill, at %s by %s. A second payment of the same amount can be entered after ten minutes." % (J.inr(tot), LK.t12(x[1]), W.display(x[0])))
    return _take(c, who, bk, cash=cash, upi=upi, staff=staff, paid_on=paid_on, **kw)


SCR = """
function ask(id,el){var w=document.getElementById('w'+id).value,t=el.textContent;if(!w){alert('Please pick why.');return}if(!el.getAttribute('data-y')){el.setAttribute('data-y','1');el.textContent='Yes, take it out';setTimeout(function(){el.removeAttribute('data-y');el.textContent=t},6000);return}go({a:'out',id:id,why:w},el)}
function go(b,el){el.disabled=true;fetch('%s',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)}).then(function(r){return r.json()}).then(function(j){if(j.ok){location.reload()}else{alert(j.error||'Not saved.');el.disabled=false}}).catch(function(){alert('Not saved: no connection.');el.disabled=false})}
""" % DO


def _card(x):
    r, how = x["row"], " and ".join(w for w in (("%s cash" % J.inr(x["cash"])) if x["cash"] else "", ("%s UPI" % J.inr(x["upi"])) if x["upi"] else "") if w)
    top = "<div class='row'><b class='f1'>%s <span class='mu'>Lab No. %s · %s</span></b><b>%s</b></div>" % (esc(r.get("name") or "—"), esc(r.get("lab_no") or ""), esc(J.dm(r["day"]) if r.get("day") else ""), esc(how))
    by = "From %s · entered by %s, %s" % (x["from"], W.display(x["who"]), LK.when(J.parse_t(x["at"])))
    if not x["on"]:
        return "<div class='cd'>%s<div class='sm2 mu'>%s</div><div class='sm2'>Taken out: %s · %s, %s</div><div class='row'><button type='button' class='bt' onclick=\"go({a:'back',id:%d},this)\">Put back</button></div></div>" % (
            top, esc(by), esc(x["why"] or ""), esc(W.display(x["by"] or "")), esc(LK.when(J.parse_t(x["un_at"])) if x["un_at"] else ""), x["id"])
    left = "%s of %s paid · %s still due" % (J.inr(r.get("taken") or 0), J.inr(r.get("lab_bal") or 0), J.inr(r.get("due") or 0)) if r else ""
    return "<div class='cd'>%s<div class='sm2'>%s</div><div class='sm2 mu'>%s</div><div class='row'><select class='in' id='w%d' aria-label='Why' style='flex:1;min-height:44px'>%s</select><button type='button' class='bt no' onclick=\"ask(%d,this)\">Take out %s</button></div></div>" % (
        top, esc(by), esc(left), x["id"], "".join("<option%s>%s</option>" % (" selected" if x["twin"] and w == WHY[0] else "", w) for w in (("",) + WHY)), x["id"], esc(J.inr(x["cash"] + x["upi"])))


def page():
    u = LS.user()
    if not W.may_bal_page(u):
        return W.closed("Payments")
    try:
        c = J.con()
    except Exception as ex:                                                # noqa: BLE001
        return W.broken("Payments", ex)
    try:
        xs = rows(c) if _cols(c) else []
        tw, on, off = [x for x in xs if x["twin"]], [x for x in xs if x["on"] and not x["twin"]], [x for x in xs if not x["on"]]
        h = "<div class='sm2 mu'>A payment taken out is counted nowhere. Then enter the right one as always. The bill in Labmate is not touched.</div>"
        if tw:
            h += "<section><h2 class='am'>Looks entered twice · %d</h2>%s</section>" % (len(tw), "".join(_card(x) for x in tw))
        h += "<section><h2>Balance payments of the last %d days · %d</h2>%s</section>" % (DAYS, len(on), "".join(_card(x) for x in on) or "<div class='cd'>None.</div>")
        if off:
            h += "<section><h2>Taken out · %d</h2>%s</section>" % (len(off), "".join(_card(x) for x in off))
        r = W.shell("Correct a payment — NK Pathology", LS.header("Correct a payment", back=B.MONEY) + "<div class='bd'>%s</div>" % h, 200, "en")
        r.set_data(r.get_data(as_text=True).replace("</style>", W.BAL_CSS + "</style>", 1).replace("</script>", SCR + "</script>", 1))
        return r
    finally:
        c.close()


def do():
    u = LS.user()
    j = request.get_json(silent=True) if request.is_json else None
    if not isinstance(j, dict):
        return jsonify(ok=False, error="JSON only"), 415
    if not W.may_bal_page(u):
        return jsonify(ok=False, error="Only Dr Bhawna or Dr Manoj"), 403
    c = J.con()
    try:
        i = int(j.get("id") or 0)
        t = take_out(c, u, i, str(j.get("why") or "")) if j.get("a") == "out" else put_back(c, u, i) if j.get("a") == "back" else None
        if t is None:
            return jsonify(ok=False, error="Nothing to do."), 400
        try:
            import lab_names as N                                          # noqa: PLC0415
            N._forget(J)                                                   # the kept lists of older days are made again
        except Exception:                                                  # noqa: BLE001
            pass
        return jsonify(ok=True, total=t)
    except (ValueError, TypeError) as ex:
        return jsonify(ok=False, error=str(ex) or "Not done"), 400
    finally:
        c.close()


LINK = "<a href='%s' style='display:block;margin:10px 0 0;padding:11px 14px;min-height:44px;background:#fff;border:1px solid #7C8F88;border-radius:9px;color:#073F3F;font-weight:700;font-size:15px;text-decoration:none'>Payment entered twice or wrong? Correct it ›</a>" % PAGE


def after(resp):
    """The way to it, on the three pages where a balance payment is seen."""
    try:
        if request.path not in (W.PAY_PAGE, B.MONEY, B.DUES) or resp.status_code != 200 or (resp.mimetype or "") != "text/html" or not W.may_bal_page(LS.user()):
            return resp
        t = resp.get_data(as_text=True)
        m = re.search(r"<div class='bd'>" if request.path == W.PAY_PAGE else r"</nav>", t)
        if m and PAGE not in t:
            resp.set_data(t[:m.end()] + LINK + t[m.end():])
    except Exception:                                                      # noqa: BLE001 -- the page as it was
        pass
    return resp


def attach(bp, fin_db_getter=None):
    """Called by lab_door.py, after lab_bhawna_pages."""
    if LS._fin_db is None and fin_db_getter is not None:
        LS._fin_db = fin_db_getter
    J.bal_take = bal_take
    bp.add_url_rule(PAGE, "s1478_payfix", page)
    bp.add_url_rule(DO, "s1478_payfix_do", do, methods=["POST"])
    bp.after_request(after)
    assert Response is not None
    return bp

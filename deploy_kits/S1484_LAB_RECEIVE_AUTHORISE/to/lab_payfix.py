# -*- coding: utf-8 -*-
"""lab_payfix.py -- S1480_LAB_FIX_PAYMENT, after S1478_LAB_LIST_EXACT (NK Pathology, session 737, 18-Dec-2026). His 20:31: 'payment came today, but it was marked twice. So, how to undo or edit these wrong entries?'

  /finance/lab/payments/fix   S1480 (his 20:57: 'the screen seemed somewhat confusing ... could not find where to write off'): one card a patient's bill -- bill, paid, still due; every
balance payment of the last two weeks with 'Take out'; what is left with 'Write off', which can be undone. Those that look entered twice first. Him and Dr Bhawna.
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

KIT = "S1480_LAB_FIX_PAYMENT"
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
    if c.execute("SELECT 1 FROM lab_bal WHERE kind='letgo' AND bkey=?", (bk,)).fetchone():      # what was written off was the rest beside this payment: due again, he says anew
        off_back(c, who, bk)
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
    import lab_pay as P                                                    # noqa: PLC0415
    b, d = P.info(c, bk), J.item_of(c, None, bk)
    if tot > max(row.get("due") or 0, b["gross"] - P.had(c, d) if b and d else 0) + J.BAL_MIN:      # S1484: nothing due in Labmate, and still room in the whole bill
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


def written(c, days=DAYS):
    """{bill: {id, reason, who, at}} -- the balances written off in the last two weeks"""
    import datetime as dt                                                  # noqa: PLC0415
    since = (dt.date.fromisoformat(J.today()) - dt.timedelta(days=days)).isoformat()
    return dict((r[1], {"id": r[0], "reason": r[2], "who": r[3], "at": r[4]}) for r in c.execute("SELECT id, bkey, reason, who, at FROM lab_bal WHERE kind='letgo' AND at>=? ORDER BY id", (since,)))


def write_off(c, who, bk, why):
    r = J.bal_of(c, bk)
    if not r or r["state"] != "open":
        raise ValueError("Nothing is due on this bill now. Please open the page again.")
    if len(why.strip()) < 3:
        raise ValueError("Please write why.")
    return J.bal_letgo(c, who, bk, why)


def off_back(c, who, bk):
    """A write-off taken back: the rest is due again. The row stays, marked."""
    r = c.execute("SELECT id, at FROM lab_bal WHERE kind='letgo' AND bkey=? ORDER BY id DESC LIMIT 1", (bk,)).fetchone()
    if not r:
        raise ValueError("That is not written off any more. Please open the page again.")
    c.execute("UPDATE lab_bal SET kind='letgo_x' WHERE kind='letgo' AND bkey=?", (bk,))
    c.execute("INSERT INTO lab_bal (bkey, kind, ref, reason, who, at) VALUES (?, 'undo', ?, 'Due again', ?, ?)", (bk, r[0], who, J.stamp()))
    c.execute("DELETE FROM lab_event WHERE kind='bal_letgo' AND bkey=?", (bk,))      # the patient's own list of steps: the row in lab_bal keeps it all
    c.commit()
    return (J.bal_of(c, bk) or {}).get("due") or 0


def bills(c):
    """[{bkey, row, pays, off, twin}] -- one entry a patient's bill: entered twice first, then what was taken out and is still due, then the latest"""
    by, wr = {}, written(c)
    for x in (rows(c) if _cols(c) else []):
        by.setdefault(x["bkey"], {"bkey": x["bkey"], "row": x["row"], "pays": [], "off": None, "twin": False, "at": x["at"]})["pays"].append(x)
    for bk, w in wr.items():
        e = by.setdefault(bk, {"bkey": bk, "row": J.bal_of(c, bk) or {}, "pays": [], "off": None, "twin": False, "at": w["at"]})
        e["off"], e["at"] = w, max(e["at"] or "", w["at"] or "")
    for e in by.values():
        e["twin"] = any(x["twin"] for x in e["pays"])
        e["rest"] = 0 if e["off"] or not e["row"] else max(0, e["row"].get("due") or 0)
    top = lambda e: 2 if e["twin"] else 1 if e["rest"] > J.BAL_MIN and any(not x["on"] for x in e["pays"]) else 0      # noqa: E731
    return sorted(by.values(), key=lambda e: (top(e), e["at"] or ""), reverse=True)


CSS = (".px{gap:0!important;padding:12px 14px!important}.px .pn{display:flex;gap:8px;align-items:baseline;font-size:17px}.px .pn b{flex:1}.px .wh{font-size:14px;color:#3F4F49}"
       ".px .n3{display:grid;grid-template-columns:repeat(3,1fr);margin:10px 0 4px;border:1px solid #C9D5D0;border-radius:9px;text-align:center}.px .n3 div{padding:7px 4px}.px .n3 div+div{border-left:1px solid #C9D5D0}"
       ".px .n3 b{display:block;font-size:18px;font-variant-numeric:tabular-nums}.px .n3 span{font-size:13px;color:#3F4F49}.px .n3 .du b{color:#9E2318}"
       ".px .py{display:flex;gap:10px;align-items:center;border-top:1px solid #DCE5E1;padding:9px 0;font-size:15px;line-height:1.35}.px .py>div{flex:1;min-width:0}.px .py .wh{display:block}"
       ".px .py.gone .am{text-decoration:line-through;color:#5A6A64}.px .lb{flex:none;min-height:44px;padding:0 14px;border-radius:9px;border:1px solid #7C8F88;background:#fff;color:#101C19;font:inherit;font-size:15px;font-weight:700}"
       ".px .lb.rd{border-color:#9E2318;color:#9E2318}.px .lb.rf{border-color:#9E2318;background:#9E2318;color:#fff}.px .as{background:#F3F7F5;border-radius:9px;padding:10px;margin:0 0 9px}.px .as>b,.px .as>label{display:block;font-weight:700;font-size:15px;margin-bottom:7px}"
       ".px .as .g2{display:grid;grid-template-columns:1fr 1fr;gap:7px}.px .as .g2 .lb{min-width:0;padding:0 6px}.px .as .r1{display:grid;gap:7px}.px .rs+.as{margin-top:8px}.px .as input{width:100%;box-sizing:border-box;min-width:0;min-height:44px;border:1px solid #7C8F88;border-radius:9px;padding:0 10px;font:inherit;font-size:16px;background:#fff}"
       ".px .tw{color:#6B4200;font-weight:700;font-size:14px;margin:6px 0 8px}.px .rs{display:flex;gap:10px;align-items:center;border-top:1px solid #DCE5E1;padding:10px 0 2px;font-size:15px}.px .rs>div{flex:1;min-width:0}.px [hidden]{display:none!important}")
SCR = """
function ope(i){var e=document.getElementById(i),o=e.hidden;document.querySelectorAll('.as').forEach(function(x){x.hidden=true});e.hidden=!o;if(o){var n=e.querySelector('input');if(n)n.focus()}}
function wof(k,bk,el){var v=document.getElementById(k).value.trim();if(v.length<3){alert('Please write why.');document.getElementById(k).focus();return}go({a:'off',bk:bk,why:v},el)}
function go(b,el){el.disabled=true;fetch('%s',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)}).then(function(r){return r.json()}).then(function(j){if(j.ok){location.reload()}else{alert(j.error||'Not saved.');el.disabled=false}}).catch(function(){alert('Not saved: no connection.');el.disabled=false})}
""" % DO


def _pay(x):
    amt = " and ".join(w for w in (("%s cash" % J.inr(x["cash"])) if x["cash"] else "", ("%s UPI" % J.inr(x["upi"])) if x["upi"] else "") if w)
    by = "from %s · entered by %s, %s" % (x["from"] if x["from"] not in ("Patient", "मरीज़", "") else "the patient", W.display(x["who"]), LK.when(J.parse_t(x["at"])))
    if not x["on"]:
        return "<div class='py gone'><div><b class='am'>%s</b> taken out<span class='wh'>%s · %s, %s</span></div><button type='button' class='lb' onclick=\"go({a:'back',id:%d},this)\">Put back</button></div>" % (
            esc(amt), esc(x["why"] or ""), esc(W.display(x["by"] or "")), esc(LK.when(J.parse_t(x["un_at"])) if x["un_at"] else ""), x["id"])
    tot = J.inr(x["cash"] + x["upi"])
    return ("<div class='py'><div><b class='am'>%s</b><span class='wh'>%s</span></div><button type='button' class='lb rd' onclick=\"ope('t%d')\">Take out</button></div>"
            "<div class='as' id='t%d' hidden><b>Why take out %s?</b><div class='g2'>%s</div></div>" % (
                esc(amt), esc(by), x["id"], x["id"], esc(tot), "".join("<button type='button' class='lb' onclick=\"go({a:'out',id:%d,why:'%s'},this)\">%s</button>" % (x["id"], w, w) for w in WHY)))


def _bill(e, i):
    r, bk = e["row"], esc(json.dumps(e["bkey"]))
    net, due = r.get("net") or 0, e["off"] and (r.get("due") or 0) or e["rest"]
    paid, left = max(0, net - due, sum(x["cash"] + x["upi"] for x in e["pays"] if x["on"])), 0 if e["off"] else due
    net = max(net, paid)                                                   # S1484: a payment on a bill Labmate has as a discount
    h = "<div class='cd px'><div class='pn'><b>%s</b></div><div class='wh'>Lab No. %s · %s</div>" % (esc(B.nice(r.get("name")) or "No name yet"), esc(r.get("lab_no") or ""), esc(J.dm(r["day"]) if r.get("day") else ""))
    h += "<div class='n3'><div><b>%s</b><span>bill</span></div><div><b>%s</b><span>paid</span></div><div%s><b>%s</b><span>still due</span></div></div>" % (esc(J.inr(net)), esc(J.inr(paid)), " class='du'" if left > J.BAL_MIN else "", esc(J.inr(left)))
    if e["twin"]:
        h += "<div class='tw'>The same amount stands twice. If it was paid once, take one out.</div>"
    h += "".join(_pay(x) for x in e["pays"])
    if e["off"]:
        w = e["off"]
        h += "<div class='rs'><div><b>%s written off</b><span class='wh' style='display:block'>%s · %s, %s</span></div><button type='button' class='lb' onclick=\"go({a:'due',bk:%s},this)\">Undo</button></div>" % (
            esc(J.inr(due) if due else "The rest was"), esc(w["reason"] or ""), esc(W.display(w["who"] or "")), esc(LK.when(J.parse_t(w["at"])) if w["at"] else ""), bk)
    elif left > J.BAL_MIN and not e["twin"]:                               # first which of the two payments is right, then what is left
        d = J.inr(left)
        h += ("<div class='rs'><div>If %s is not to be taken</div><button type='button' class='lb rd' onclick=\"ope('o%d')\">Write off %s</button></div>"
              "<div class='as' id='o%d' hidden><label for='y%d'>Why write off %s?</label><div class='r1'><input id='y%d' maxlength='120' placeholder='Reason'><button type='button' class='lb rf' onclick=\"wof('y%d',%s,this)\">Write off %s</button></div></div>" % (
                  esc(d), i, esc(d), i, i, esc(d), i, i, bk, esc(d)))
    return h + "</div>"


def page():
    u = LS.user()
    if not W.may_bal_page(u):
        return W.closed("Payments")
    try:
        c = J.con()
    except Exception as ex:                                                # noqa: BLE001
        return W.broken("Payments", ex)
    try:
        es = bills(c)
        tw = [e for e in es if e["twin"]]
        rest = [e for e in es if not e["twin"]]
        h = "<div class='sm2'>Take out a wrong payment, or write off what is not to be taken. To change an amount, take it out and enter it again on <a href='%s'>Balances</a>.</div>" % B.DUES
        if tw:
            h += "<section><h2 class='am'>Looks entered twice · %d</h2>%s</section>" % (len(tw), "".join(_bill(e, i) for i, e in enumerate(tw)))
        h += "<section><h2>%s · %d</h2>%s</section>" % ("Other balance payments, last %d days" % DAYS if tw else "Balance payments, last %d days" % DAYS, len(rest), "".join(_bill(e, 1000 + i) for i, e in enumerate(rest)) or "<div class='cd'>None.</div>")
        r = W.shell("Correct a payment — NK Pathology", LS.header("Correct a payment", back=B.DUES) + "<div class='bd'>%s</div>" % h, 200, "en")
        r.set_data(r.get_data(as_text=True).replace("</style>", CSS + "</style>", 1).replace("</script>", SCR + "</script>", 1))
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
        i, bk, a = int(j.get("id") or 0), str(j.get("bk") or ""), j.get("a")
        t = (take_out(c, u, i, str(j.get("why") or "")) if a == "out" else put_back(c, u, i) if a == "back" else write_off(c, u, bk, str(j.get("why") or "")) if a == "off" else off_back(c, u, bk) if a == "due" else None)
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


def words(t):
    """His word for it is 'write off' (20:57): the balances pages say it too."""
    t = re.sub(r"Why let (\S+) go\?", r"Why write off \1?", t)
    t = t.replace("Let go if you agree", "Write it off if you agree").replace("Let go", "Write off")
    return t.replace("let go", "written off")


LINK = "<a href='%s' style='display:block;margin:10px 0 0;padding:11px 14px;min-height:44px;background:#fff;border:1px solid #7C8F88;border-radius:9px;color:#073F3F;font-weight:700;font-size:15px;text-decoration:none'>Payment entered twice or wrong? Correct it ›</a>" % PAGE


def after(resp):
    """The way to it, on the three pages where a balance payment is seen."""
    try:
        if request.path not in (W.PAY_PAGE, B.MONEY, B.DUES, W.BAL_PAGE, W.BACKLOG) or resp.status_code != 200 or (resp.mimetype or "") != "text/html" or not W.may_bal_page(LS.user()):
            return resp
        t0 = resp.get_data(as_text=True)
        t = t0 if request.path == W.PAY_PAGE else words(t0)
        m = re.search(r"<div class='bd'>" if request.path == W.PAY_PAGE else r"</nav>", t) if request.path in (W.PAY_PAGE, B.MONEY, B.DUES) else None
        if m and PAGE not in t:
            t = t[:m.end()] + LINK + t[m.end():]
        if t != t0:
            resp.set_data(t)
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

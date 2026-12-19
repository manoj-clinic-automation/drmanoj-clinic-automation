#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_pay.py -- S1484_LAB_RECEIVE_AUTHORISE (NK Pathology, session 740, 19-Dec-2026; D1546 - D1548, the drawing's boards UNPAID 1 to 3 and FULL DISCOUNT 1 to 3).

  /finance/lab/r/pay[?k=bill|s=entry]   reception: 'Receive payment' for ANY patient it looks after, whatever Labmate says -- a bill marked as a full discount there too. Found by name, or
                                        by day and Lab No.; Cash, UPI, Paid by, Paid on. Afterwards 'Change' takes it back (her own, the same day).
  POST /finance/lab/r/pay/do            pay . change . ok / ok_x (Authorise and its Undo: him and Dr Bhawna)

THE MONEY. One road stays: while Labmate shows a balance, a payment is lab_journey.bal_take's, as before (a staff member's, part payments and all). Where Labmate shows none (F-2324), the row
is the same kind, lab_bal 'taken', so the day statement counts it under 'Balances received' on its Paid on day, and once when Labmate later gets it too (_twice). A sample Labmate does not
have yet: the money goes into reception's own entry. Never more than the bill's full amount; where Labmate says otherwise she is asked once. DTH is never asked for money here.
UNPAID AND FULL DISCOUNT ARE TWO THINGS: 'Paid' stands on no card where nothing was paid.
AUTHORISE: a full discount of a patient who is not DTH (and a part discount only where a slip was added) waits for him or Dr Bhawna: lab_bal 'disc_ok', undone 'disc_ok_x'. The amount
is kept with it: a discount changed in Labmate afterwards waits again. Labmate is never written."""
import datetime as dt
import json
import re

from flask import jsonify, request

import lab_bhawna_pages as B
import lab_card as C
import lab_journey as J
import lab_journey_web as W
import lab_look as LK
import lab_staff as LS

KIT = "S1484_LAB_RECEIVE_AUTHORISE"
PAGE, DO = W.R + "/pay", W.R + "/pay/do"
BACK_DAYS = 45                                 # a discount older than this is not asked about
PICK_DAYS = 14                                 # 'Paid on': the days to choose from
esc, inr = LK.esc, J.inr


# ------------------------------------------------------------------------------------------------------------ one bill
def info(c, bk):
    k = ("refno", "bill_date", "srlno", "name", "company", "refby", "p_charge", "disc", "net", "receipt", "bal", "cancelled")
    src, _, ref = (bk or "").partition("|")
    r = c.execute("SELECT %s FROM bills WHERE source=? AND refno=?" % ", ".join(k), (src, ref)).fetchone() if ref else None
    if not r:
        return None
    b = dict(zip(k, r))
    for x in ("p_charge", "disc", "net", "receipt", "bal"):
        b[x] = float(b[x] or 0)
    b.update(day=(b["bill_date"] or "")[:10], gross=b["p_charge"] or b["net"] + b["disc"], dth=bool(W._co_tag(b["company"])[0]))
    return b


def had(c, d):
    """What is in our own system for this patient."""
    return round(sum(x[0] + x[1] for x in C.paid_rows(c, d)), 2)


def how(cash, upi):
    return B.say_money(cash, upi)


def entered(c, d):
    return "; ".join("%s, %s%s" % (how(x[0], x[1]), x[4] or LK.when(x[2]), ", %s" % W.display(x[3]) if x[3] else "") for x in C.paid_rows(c, d))


def receive(c, who, d, cash=None, upi=None, paid_on=None, by=None, sure=False, final=False):
    """{"id", "said", "part"} saved, or {"ask": the question} and nothing saved."""
    if W.is_dth(d):
        raise ValueError("DTH: the hospital pays for this patient. Nothing is taken here.")
    cash, upi = J.money(cash), J.money(upi)
    tot = round(cash + upi, 2)
    if tot <= 0:
        raise ValueError("Please write the amount in figures.")
    by = re.sub(r"[^\w .]", "", (by or "").strip())[:40] or "Patient"
    staff = None if by.lower() in ("patient", "other") else by
    if not d["bkey"]:
        return _entry(c, who, d, cash, upi, paid_on, sure)
    b, bk = info(c, d["bkey"]), d["bkey"]
    if not b or b["cancelled"]:
        raise ValueError("This bill is not there any more. Please open the page again.")
    if b["dth"]:
        raise ValueError("DTH: the hospital pays for this patient. Nothing is taken here.")
    day = J.paid_on_ok({"day": b["day"]}, paid_on)
    if c.execute("SELECT 1 FROM lab_bal WHERE bkey=? AND kind='taken' AND IFNULL(paid_on, substr(at,1,10))=? AND ROUND(IFNULL(cash,0)+IFNULL(upi,0),2)=?", (bk, day, tot)).fetchone():
        raise ValueError("%s is already entered for this patient on %s: %s. If it was paid a second time, please ask Dr Bhawna." % (inr(tot), J.dm(day), entered(c, d)))
    r = J.bal_of(c, bk)
    if r and r["state"] == "open" and tot <= r["due"] + J.BAL_MIN:         # the road of before
        J.bal_take(c, who, bk, cash=cash, upi=upi, staff=staff, paid_on=day, final=final, from_who=by)
        i = c.execute("SELECT MAX(id) FROM lab_bal WHERE bkey=? AND kind='taken'", (bk,)).fetchone()[0]
        return {"id": i, "said": _said(cash, upi, day), "part": bool(not final and r["due"] - tot > J.BAL_MIN)}
    if r and r["state"] == "letgo":
        raise ValueError("The rest of this bill was written off. Dr Bhawna can make it due again.")
    ours = had(c, d)
    left = round(b["gross"] + _fee(c, bk) - ours, 2)
    if tot > left + J.BAL_MIN:
        raise ValueError("Already entered for this bill: %s. %s" % (entered(c, d), "Only %s more can be entered." % inr(left) if left > J.BAL_MIN else "Nothing more can be entered. If that is wrong, Dr Bhawna can correct it.")
                         if ours else "The whole bill is %s. Please check the amount." % inr(b["gross"]))
    if staff and d["sid"]:
        held = J.owed_left(c).get((staff, d["sid"]), 0)
        if held > J.BAL_MIN and tot <= held + J.BAL_MIN:                   # he holds this patient's balance: off his account, the road of before
            J.staff_paid(c, who, staff, d["sid"], cash, upi, day)
            return {"id": None, "said": _said(cash, upi, day), "part": False}
    if not sure:
        if b["net"] < 0.5 and b["disc"] > 0.5:
            ask = "Labmate has a full discount of %s on this bill." % inr(b["disc"])
        elif r and r["state"] == "open":
            ask = "Only %s is due in Labmate." % inr(r["due"])
        else:
            ask = "Labmate shows nothing due on this bill."
        return {"ask": "%s Save %s as paid all the same?" % (ask, how(cash, upi))}
    i = c.execute("INSERT INTO lab_bal (bkey, kind, cash, upi, staff, who, at, paid_on, from_who, reason) VALUES (?,'taken',?,?,?,?,?,?,?,'not due in Labmate')",
                  (bk, cash or None, upi or None, staff, who, J.stamp(), day, by)).lastrowid
    J.add_event(c, "bal_taken", who, None, bk, value=json.dumps({"cash": cash, "upi": upi, "staff": staff, "paid_on": day, "left": 0}, ensure_ascii=False))
    c.commit()
    return {"id": i, "said": _said(cash, upi, day), "part": False}


def _fee(c, bk):
    """S1491: the home collection charge is in our money and not in Labmate's bill."""
    s = W._rec_entry(c, bk)
    return W.home_charge(c, s, {"source": bk.split("|")[0], "refno": bk.split("|")[1]}) if s and s["kind"] == "lab" else 0.0


def _said(cash, upi, day):
    return "%s received%s" % (how(cash, upi), "" if day == J.today() else ", paid on %s" % J.dm(day))


def _entry(c, who, d, cash, upi, paid_on, sure):
    """Labmate does not have the bill yet: reception's own entry takes the money, off its balance first."""
    s = J.sample(c, d["sid"]) if d["sid"] else None
    if not s or s["kind"] != "lab":
        raise ValueError("This patient is not there any more. Please open the page again.")
    if (paid_on or J.today())[:10] != s["day"]:
        raise ValueError("The lab has not entered this bill in Labmate yet. A payment of another day can be saved after that.")
    ours, tot = float(s["cash"] or 0) + float(s["upi"] or 0), cash + upi
    if ours > 0.5 and not sure:
        return {"ask": "%s is already entered for this patient. Add %s to it?" % (how(s["cash"] or 0, s["upi"] or 0), how(cash, upi))}
    c.execute("UPDATE lab_sample SET cash=IFNULL(cash,0)+?, upi=IFNULL(upi,0)+?, balance=MAX(0, IFNULL(balance,0)-?) WHERE id=?", (cash, upi, tot, s["id"]))
    J.add_event(c, "entry_paid", who, s["id"], None, value=json.dumps({"cash": cash, "upi": upi, "bal": min(tot, float(s["balance"] or 0))}))
    i = c.execute("SELECT last_insert_rowid()").fetchone()[0]
    c.commit()
    return {"id": "e%d" % i, "said": _said(cash, upi, s["day"]), "part": False}


def change(c, who, i):
    """Her own payment of today, taken back: then she enters it again."""
    if str(i).startswith("e"):
        e = c.execute("SELECT sample_id, value, who, at FROM lab_event WHERE id=? AND kind='entry_paid'", (J.as_int(str(i)[1:]),)).fetchone()
        if not e or e[2] != who or (e[3] or "")[:10] != J.today():
            raise ValueError("This payment cannot be changed here now. Please ask Dr Bhawna.")
        if c.execute("SELECT 1 FROM lab_match WHERE sample_id=? AND bkey IS NOT NULL", (e[0],)).fetchone():
            raise ValueError("The lab has entered this bill now. Please ask Dr Bhawna to correct the payment.")
        v = json.loads(e[1] or "{}")
        c.execute("UPDATE lab_sample SET cash=MAX(0, IFNULL(cash,0)-?), upi=MAX(0, IFNULL(upi,0)-?), balance=IFNULL(balance,0)+? WHERE id=?", (v.get("cash") or 0, v.get("upi") or 0, v.get("bal") or 0, e[0]))
        c.execute("UPDATE lab_event SET kind='entry_paid_x' WHERE id=?", (J.as_int(str(i)[1:]),))
        c.commit()
        return
    r = c.execute("SELECT who, at FROM lab_bal WHERE id=? AND kind='taken'", (J.as_int(i),)).fetchone()
    if not r or r[0] != who or (r[1] or "")[:10] != J.today():
        raise ValueError("This payment cannot be changed here now. Please ask Dr Bhawna.")
    import lab_payfix as PF                                                # noqa: PLC0415
    PF.take_out(c, who, J.as_int(i), "Wrong amount")


# ------------------------------------------------------------------------------------------------------------ the discounts to authorise
def auth(c, bk, disc=None):
    """{"who", "at"} when the discount of this bill, as it stands, is authorised."""
    r = c.execute("SELECT cash, who, at, kind FROM lab_bal WHERE bkey=? AND kind IN ('disc_ok','disc_ok_x') ORDER BY id DESC LIMIT 1", (bk,)).fetchone()
    if not r or r[3] != "disc_ok" or (disc is not None and abs((r[0] or 0) - disc) > 0.5):
        return None
    return {"who": r[1], "at": r[2]}


def _slip(c, bk):
    try:
        import lab_slip as SL                                              # noqa: PLC0415
        m = c.execute("SELECT sample_id FROM lab_match WHERE bkey=?", (bk,)).fetchone()
        return SL.of(c, {"sid": m[0] if m else None, "bkey": bk})
    except Exception:                                                      # noqa: BLE001
        return None


def asks(c, b, bk, paid):
    """Is this discount one that he or Dr Bhawna authorises?"""
    return not b["dth"] and b["disc"] > 0.5 and ((b["net"] < 0.5 and paid < 0.5) or (b["net"] >= 0.5 and _slip(c, bk) is not None))


def waiting(c):
    """[{bkey, row}] the discounts nobody has authorised yet, the newest first."""
    t = J.today()
    since = max(LS.setting("lab.journey.since", "") or t, (dt.date.fromisoformat(t) - dt.timedelta(days=BACK_DAYS)).isoformat())
    out = []
    for (ref,) in c.execute("SELECT refno FROM bills WHERE source=? AND cancelled=0 AND bill_date>=? AND IFNULL(disc,0)>0.5 ORDER BY bill_date DESC, refno DESC", (J.MACHINE, since)).fetchall():
        bk = J.bkey(J.MACHINE, ref)
        b = info(c, bk)
        if J.is_bulk(b["srlno"]) or b["dth"] or (b["net"] >= 0.5 and _slip(c, bk) is None) or auth(c, bk, b["disc"]):
            continue
        d = J.item_of(c, None, bk)
        if d and not W.is_dth(d) and asks(c, b, bk, had(c, d)):
            out.append({"bkey": bk, "b": b, "d": d, "slip": _slip(c, bk)})
    return out


def authorise(c, who, bk, yes=True):
    b = info(c, bk)
    if not b or b["cancelled"]:
        raise ValueError("This bill is not there any more. Please open the page again.")
    if b["dth"] or b["disc"] <= 0.5:
        raise ValueError("There is no discount to authorise on this bill.")
    c.execute("INSERT INTO lab_bal (bkey, kind, cash, who, at) VALUES (?,?,?,?,?)", (bk, "disc_ok" if yes else "disc_ok_x", b["disc"], who, J.stamp()))
    c.commit()


def auth_line(c, u, d, M):
    """The line under the money on his and Dr Bhawna's card: Authorise, or who did it and Undo."""
    bk = d["bkey"]
    b = info(c, bk) if bk else None
    if not b or b["dth"] or W.is_dth(d) or not W.may_desk(u):
        return ""
    a, k = auth(c, bk, b["disc"]), esc(json.dumps(bk))
    if a and b["disc"] > 0.5:
        return "<div class='c-s'><span>Discount authorised by %s · %s</span><button type='button' class='lk3' style='margin:-9px 0;font-size:14px' onclick=\"jpost({a:'ok_x',bk:%s},this,null,'%s')\">Undo</button></div>" % (esc(W.display(a["who"])), esc(LK.day_s(J.parse_t(a["at"]))), k, DO)
    if asks(c, b, bk, M["paid"]):
        return "<button type='button' class='kbt go' style='width:100%%;margin-top:8px' onclick=\"jpost({a:'ok',bk:%s},this,null,'%s')\">Authorise%s</button>" % (k, DO, "" if M["full"] else " the discount")
    return ""


def you_section(c, xs):
    """On her page 'You'."""
    if not xs:
        return ""
    return B.h2("Discount to authorise · %d" % len(xs), "am") + "".join(
        "<div class='cr'><a class='ln1' href='%s?k=%s' style='text-decoration:none;color:inherit'><b>%s</b>%s</a><div class='sm3'>%s</div><div class='r2'><a class='kbt' href='%s?k=%s'>Open%s</a>%s</div></div>" % (
            B.PATIENT, esc(x["bkey"]), esc(B.name(x["d"])), LK.chip("Full discount %s" % inr(x["b"]["disc"]) if x["b"]["net"] < 0.5 else "%s off %s" % (inr(x["b"]["disc"]), inr(x["b"]["gross"])), "A"),
            esc(" · ".join(y for y in ("Lab No. %s" % x["d"]["lab_no"], J.dm(x["d"]["day"]), B.tests_s(x["d"]), B.doctor(x["d"])) if y)), B.PATIENT, esc(x["bkey"]), ", with the slip" if x["slip"] else "",
            LK.btn("Authorise", "jpost({a:'ok',bk:%s},this,null,'%s')" % (json.dumps(x["bkey"]), DO), "gn")) for x in xs)


# ------------------------------------------------------------------------------------------------------------ the sums of before, with such a payment in them
_pays, _tw, _chip, _money = J.payments_on, W._twice, W.pay_chip, W.day_money


def payments_on(c, day):
    """A payment on a bill with nothing due in Labmate: 'Bal was' is what was paid; one on a bill outside 1 NKP is no longer left out of the day."""
    out = _pays(c, day)
    have = set(p["id"] for p in out)
    for p in out:
        r = p["row"]
        if not str(p["id"]).startswith("s") and (r.get("lab_bal") or 0) < p["cash"] + p["upi"] - 0.5:
            p["row"] = dict(r, lab_bal=round(p["cash"] + p["upi"] + (r.get("due") or 0), 2), net=r.get("net") or (info(c, p["bkey"]) or {}).get("gross") or 0)
    for rid, bk, cash, upi, fw, who, at, pd, staff in c.execute(
            "SELECT id, bkey, cash, upi, from_who, who, at, IFNULL(paid_on, substr(at,1,10)), staff FROM lab_bal WHERE kind='taken' AND IFNULL(paid_on, substr(at,1,10))=? ORDER BY id", (day,)).fetchall():
        b = info(c, bk) if rid not in have else None
        if not b or b["cancelled"] or b["dth"]:
            continue
        tot = round((cash or 0) + (upi or 0), 2)
        due = round(max(0.0, b["bal"] - sum(x["cash"] + x["upi"] for x in J._bal_marks(c, [bk]).get(bk, []) if x["kind"] == "taken")), 2)
        out.append({"id": rid, "bkey": bk, "row": {"bkey": bk, "lab_no": J.norm_num(b["srlno"]), "day": b["day"], "name": b["name"] or "", "net": b["net"] or b["gross"], "lab_bal": max(b["bal"], tot + due), "due": due,
                                                   "state": "open" if due > J.BAL_MIN else "taken", "doctor": b["refby"] or "", "taken": tot},
                    "cash": cash or 0, "upi": upi or 0, "from_who": fw or staff or "Patient", "staff": staff, "who": who, "at": at, "late": (at or "")[:10] > pd, "old": b["day"] < day})
    return out


def _twice(c, b, taken, got):
    """More was received than Labmate's bill says (its discount was not given after all): only what stands in Labmate ABOVE reception's own entry can be the same money a second time."""
    v = _tw(c, b, taken, got)
    if v <= 0:
        return v
    s = W._rec_entry(c, J.bkey(J.MACHINE, b["refno"]))
    e = sum(W._rec_money(c, s, J.bkey(J.MACHINE, b["refno"]))) if s and s["kind"] == "lab" else 0
    if e > 0.5 and e + sum(x["cash"] + x["upi"] for x in taken) > float(b.get("net") or 0) + 0.5:
        v = min(v, max(0.0, round(got - e, 2)))
    return v


def waived(r):
    """An old balance he or Dr Bhawna said is not to be taken: the line is closed and nothing was paid for it."""
    return bool(r and r["state"] == "closed" and (r.get("bk") or {}).get("kind") == "bk_waive" and r["due"] > J.BAL_MIN)


def pay_chip(c, d):
    """Never 'Paid' where nothing was paid; what our own system holds is said where it is more than Labmate's bill."""
    h = _chip(c, d)
    if not d.get("bkey") or W.is_dth(d):
        return h
    try:                                                                   # S1491: the one sum; a patient whose money reception has not entered says so
        import lab_disc as D                                               # noqa: PLC0415
        if D.unentered(c, d):
            return LK.chip("पैसा नहीं लिखा", "R")
        S = D.state(c, d["bkey"])
        if D.ours_to_say(S):
            return LK.chip("Balance %s" % inr(S["bal"]), "R") if S["bal"] else LK.chip("Paid %s" % inr(S["paid"]), "G") if S["paid"] > 0.5 else LK.chip("बैलेंस नहीं लेना", "N") if S["off"] else LK.chip("Full discount", "A") if S["pend"] or S["disc"] else h
    except ImportError:
        pass
    try:
        r = J.bal_of(c, d["bkey"])
        if r and r["state"] == "closed":
            if waived(r):
                return LK.chip("बैलेंस नहीं लेना", "N")
            ours = had(c, d)
            if ours > r["net"] + 0.5:
                return LK.chip("Paid %s" % inr(ours), "G")
            if r["net"] < 0.5:
                return LK.chip("Full discount", "A") if (info(c, d["bkey"]) or {}).get("disc", 0) > 0.5 else ""
    except Exception:                                                      # noqa: BLE001
        pass
    return h


def day_money(c, day, pays=None):
    """+ r['later']: the balances taken on our page for that bill, on any day (the day list says 'Full discount' only where there is none)."""
    M = _money(c, day, pays)
    took = W._taken(c, [r["bkey"] for r in M["rows"] if r["bkey"]])
    for r in M["rows"]:
        r["later"] = round(sum(x["cash"] + x["upi"] for x in took.get(r["bkey"], [])), 2)
    return M


# ------------------------------------------------------------------------------------------------------------ reception's page
CSS = (".pf{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px 8px}.pf .bi{width:100%;margin-top:3px;min-height:46px;font-weight:700}.pf label{font-size:14px;font-weight:700;color:#101C19}.pl{background:#F3F6F5;border-radius:8px;padding:7px 10px;display:flex;flex-wrap:wrap;align-items:baseline;gap:2px 12px}"
       ".pl b{font-size:19px;font-weight:800}.pl span{font-size:15px;font-weight:800}.ph{display:flex;align-items:baseline;gap:8px}.ph b{flex:1;font-size:17px;font-weight:800}.ph span{font-size:14px;font-weight:700}")
JS = r"""
function pySave(el,w,sure){var b={a:'pay',cash:val('pc'),upi:val('pu'),by:val('pb'),day:val('pd'),sure:sure?1:0};for(var k in w){b[k]=w[k]}el.disabled=true;
fetch('%DO%',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)}).then(function(r){return r.json()}).then(function(j){el.disabled=false;
if(j.ask){ask2(j.ask,'Yes, save',function(){pySave(el,w,1)},'No');return}if(!j.ok){alert(j.error||'Not saved.');return}
document.getElementById('pform').hidden=true;var d=document.getElementById('pdone');d.hidden=false;if(j.line)document.getElementById('pline').innerHTML=j.line;document.getElementById('psaid').textContent=j.said+(j.part?'. The rest stays due; Dr Bhawna approves the part payment.':'');
var c=document.getElementById('pchg');c.hidden=!j.id;c.onclick=function(){c.disabled=true;jpost({a:'change',id:j.id},c,function(){location.reload()},'%DO%')}}).catch(function(){el.disabled=false;alert('Not saved: no connection. Please try again.')})}
""".replace("%DO%", DO)


def _frame(body, code=200):
    r = B.page("Receive payment", B.head("Receive payment", "<span class='r'>%s</span>" % esc(W.display(LS.user())), PAGE if request.args.get("k") or request.args.get("s") else W.R), body, code)
    r.set_data(r.get_data(as_text=True).replace("</style></head>", CSS + "</style></head>", 1).replace("</body>", "<script>" + JS + "</script></body>", 1))
    r.headers["Cache-Control"] = "no-store"
    return r


def line_of(c, d):
    """The money as the card says it: the amount, then only what applies."""
    M = C.money(c, d)
    h = "<b>%s</b>" % inr(M["amount"]) if M["amount"] > 0.5 else ""
    for on, t, col in ((M["full"], "Full discount", B.AMB), (not M["full"] and M["disc"] > 0.5, "Discount %s" % inr(M["disc"]), B.AMB), (M.get("pend", 0) > 0.5, "Discount pending %s" % inr(M.get("pend", 0)), B.AMB), (M["paid"] > 0.5, "Paid %s" % inr(M["paid"]), B.GRN), (M["bal"] > 0.5, "Balance %s" % inr(M["bal"]), B.RED),
                       (M["off"] > 0.5, "Written off %s" % inr(M["off"]), B.SUB)):
        h += "<span style='color:%s'>%s</span>" % (col, t) if on else ""
    return h or "<span style='color:%s'>No money entered yet</span>" % B.AMB, M


def who_line(d):
    return " · ".join(x for x in (B.tests_s(d) or "Not in Labmate yet", B.doctor(d), J.dm(d["day"])) if x)


def _form(c, d):
    h, M = line_of(c, d)
    top = "<div><div class='ph'><b>%s</b><span>Lab No. %s</span></div><div class='sm3'>%s</div></div><div class='pl' id='pline'>%s</div>" % (esc(B.name(d)), esc(d["lab_no"]), esc(who_line(d)), h)
    if W.is_dth(d) or M["tag"]:
        return _frame("<div class='cr' style='gap:10px'>%s<div class='sm3'>DTH: the hospital pays for this patient. Nothing is taken here.</div></div>" % top)
    t = J.today()
    d0 = max(d["day"] or t, (dt.date.fromisoformat(t) - dt.timedelta(days=PICK_DAYS - 1)).isoformat())
    days = [(dt.date.fromisoformat(d0) + dt.timedelta(days=k)).isoformat() for k in range((dt.date.fromisoformat(t) - dt.date.fromisoformat(d0)).days + 1)] if d["bkey"] else [d["day"]]
    names = ["Patient"] + [n for n in J.OTHER_STAFF] + ["Other"]
    due = int(round(M["bal"])) if M["bal"] > 0.5 else ""
    w = esc(json.dumps({"bk": d["bkey"]} if d["bkey"] else {"sid": d["sid"]}))
    old = entered(c, d)
    return _frame("<div class='cr' style='gap:10px'>%s%s<div id='pform' style='display:flex;flex-direction:column;gap:10px'><div class='pf'><label>Cash ₹<input class='bi' id='pc' inputmode='numeric' autocomplete='off' value='%s'></label>"
                  "<label>UPI ₹<input class='bi' id='pu' inputmode='numeric' autocomplete='off'></label><label>Paid by<select class='bi' id='pb'>%s</select></label><label>Paid on<select class='bi' id='pd'>%s</select></label></div>"
                  "<button type='button' class='kbt go' style='min-height:48px' onclick=\"pySave(this,%s)\">Save payment</button></div>"
                  "<div id='pdone' hidden style='display:flex;align-items:center;gap:8px'><b id='psaid' role='status' style='flex:1;font-size:15px;color:#1B5E38'></b><button type='button' class='kbt' id='pchg'>Change</button></div></div>" % (
                      top, "<div class='sm3'>Already entered: %s</div>" % esc(old) if old else "", due, "".join("<option>%s</option>" % esc(n) for n in names),
                      "".join("<option value='%s'%s>%s</option>" % (x, " selected" if x == days[-1] else "", "%s%s" % (J.dm(x), ", today" if x == t else "")) for x in reversed(days)), w))


def page():
    u = LS.user()
    if not W.may_rec(u):
        return _frame(B.none("This page is for reception."), 403)
    try:
        c = J.con()
    except Exception:                                                      # noqa: BLE001
        return _frame(B.none("The lab's data could not be read just now. Please try again in a minute."), 503)
    try:
        k, sid = request.args.get("k") or "", J.as_int(request.args.get("s"))
        if k or sid:
            d = J.item_of(c, sid, None) if sid else (J.item_of(c, None, k) if "|" in k else None)
            return _form(c, d) if d else _frame(B.none("This patient is not in the lab's data. The bill may have been cancelled in Labmate."), 404)
        q = (request.form.get("q") or "") if request.method == "POST" else ""      # a name is never put in an address
        h = ("<form method='post' action='%s' class='cr'><label class='lbl3' for='q'>Patient's name, or day and Lab No.</label><div class='r2'><input id='q' name='q' class='bi' maxlength='40' autocomplete='off' placeholder='Farhan, or 14 Dec 3' value='%s'>"
             "<button class='kbt go' style='flex:none'>Find</button></div></form>" % (PAGE, esc(q)))
        if q:
            hits, no = B.find(c, q)
            rows = []
            for src, ref in hits:
                d = J.item_of(c, None, J.bkey(src, ref))
                if d:
                    rows.append("<a class='cr' style='text-decoration:none;color:inherit;gap:3px' href='%s?k=%s'><span class='ph'><b>%s</b><span>Lab No. %s</span></span><span class='sm3'>%s</span><span class='c-l pl' style='background:none;padding:0'>%s</span></a>" % (
                        PAGE, esc(d["bkey"]), esc(B.name(d)), esc(d["lab_no"]), esc(who_line(d)), line_of(c, d)[0]))
            h += "".join(rows) or B.none(no)
        return _frame(h)
    finally:
        c.close()


def do():
    u = LS.user()
    bad = lambda t, code=400: (jsonify(ok=False, error=t), code)           # noqa: E731
    j = request.get_json(silent=True) if request.is_json else None
    if not isinstance(j, dict):
        return bad("JSON only", 415)
    a = j.get("a")
    if not (W.may_desk(u) if a in ("ok", "ok_x") else W.may_rec(u)):
        return bad("This is not for this login.", 403)
    c = J.con()
    try:
        if a in ("ok", "ok_x"):
            authorise(c, u, str(j.get("bk") or ""), a == "ok")
            return jsonify(ok=True)
        if a == "change":
            change(c, u, j.get("id"))
            return jsonify(ok=True)
        if a == "pay":
            sid, bk = J.as_int(j.get("sid")), str(j.get("bk") or "")
            d = J.item_of(c, sid, None) if sid else (J.item_of(c, None, bk) if "|" in bk else None)
            if not d:
                return bad("This patient is not there any more. Please open the page again.")
            r = receive(c, u, d, j.get("cash"), j.get("upi"), j.get("day"), j.get("by"), bool(j.get("sure")), final=LS.is_owner(u))
            if "ask" not in r:
                r["line"] = line_of(c, J.item_of(c, sid, None) if sid else J.item_of(c, None, bk))[0]
            return jsonify(ok=True, **r)
        return bad("Unknown.")
    except (ValueError, TypeError) as ex:
        return bad(str(ex) or "Not saved.")
    finally:
        c.close()


# ------------------------------------------------------------------------------------------------------------ the way to it from reception's cards
def _open_money(c, d):
    """This patient's money is not settled: a balance, a full discount, nothing written."""
    h = W.pay_chip(c, d)
    return "Balance " in h or "Full discount" in h or "नहीं लिखा" in h


def _entry_first(c, d):
    """S1491: money only Labmate has: reception's own entry comes first."""
    try:
        import lab_disc as D                                               # noqa: PLC0415
    except ImportError:
        return ""
    got = D.unentered(c, d)
    return D.entry_link(c, d, got) if got else ""


def _with_button(h, d, c):
    try:
        if c is None or not h.endswith("</div>") or not (d["sid"] or d["bkey"]) or not W.may_rec(LS.user()) or not _open_money(c, d):
            return h
        e = _entry_first(c, d)
        a = e or "<a class='kbt' href='%s?%s' style='text-decoration:none'>Receive payment</a>" % (PAGE, "k=%s" % esc(d["bkey"]) if d["bkey"] else "s=%d" % d["sid"])
        i = h.find("<div class='ku'>")
        return h[:i + 16] + a + h[i + 16:] if i >= 0 else h[:-6] + "<div class='ku'>%s</div></div>" % a
    except Exception:                                                      # noqa: BLE001 -- the card as it was
        return h


def _wrap_row(fn):
    def w(d, c=None, *a, **k):
        return _with_button(fn(d, c, *a, **k), d, c)
    w.__name__, w._s1484 = getattr(fn, "__name__", "w"), True
    return w


def after(resp):
    """On reception's Balance page: a payment of any patient, not only of those with a balance."""
    try:
        if request.path == W.BAL_REC and resp.status_code == 200 and (resp.mimetype or "") == "text/html" and W.may_rec(LS.user()):
            t = resp.get_data(as_text=True)
            if PAGE not in t.split("<div class='bd'>", 1)[0]:
                resp.set_data(t.replace("<div class='bd'>", "<div class='bd'><a class='bt' style='display:flex;align-items:center;justify-content:center;margin-bottom:8px' href='%s'>Receive payment from any patient ›</a>" % PAGE, 1))
    except Exception:                                                      # noqa: BLE001 -- the page as it was
        pass
    return resp


def attach(bp, fin_db_getter=None):
    """Called by lab_door.py, after lab_slip and lab_call."""
    if LS._fin_db is None and fin_db_getter is not None:
        LS._fin_db = fin_db_getter
    import lab_call as CL                                                  # noqa: PLC0415
    J.payments_on, W._twice, W.pay_chip, W.day_money = payments_on, _twice, pay_chip, day_money
    for k in ("_row_rec", "_old_row"):
        if not getattr(getattr(W, k), "_s1484", False):
            setattr(W, k, _wrap_row(getattr(W, k)))
    if PAGE not in CL.STAFF_PAGES:
        CL.STAFF_PAGES = CL.STAFF_PAGES + (PAGE,)
    bp.add_url_rule(PAGE, "s1484_pay", page, methods=["GET", "POST"])
    bp.add_url_rule(DO, "s1484_pay_do", do, methods=["POST"])
    bp.after_request(after)
    return bp

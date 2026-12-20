#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_disc.py -- S1491_LAB_MARK_DISCOUNT (NK Pathology, session 740, 19-Dec-2026; his 13:43, 14:54 and 15:44, 'Ok, build' 15:55).

ONE SUM FOR ONE BILL (state): left = bill + home collection charge - paid - written off. Of what is left, what Labmate still has due or reception wrote in its Balance box is BALANCE; the rest is
DISCOUNT, and from START on no discount counts till Dr Bhawna or he marks it: until then it is 'pending' and stays due. Where reception entered the payment, its entry is what was paid.
  POST /finance/lab/b/disc/do   mark (Mark discount: the amount, changeable) . unmark (Undo) . take (Take balance: lab_pay.receive, the one road of a payment). Him and Dr Bhawna.
KEPT in lab_bal, kind 'mark': cash = the whole discount the bill may have from now, reason = the amount of this tap; 'mark_x' takes the last one back. S1484's 'disc_ok' counts as a mark.
A bill of before START keeps the discount it has; asked are only those S1484 asked about (a full discount, or a slip), from lab.journey.since on.
The day statement counts an approved discount of its own day from S1498 on (his 21:10); the rest of its sum waits for 1 January, after his yes.
S1510 (session 746, 20-Dec, his 'Proceed' 11:39 -- D1568 step 2): the one sum worked out BESIDE the old on every bill since 1 December, seen nowhere on a
page: GET /finance/lab/b/api/one_sum (him and Dr Bhawna, JSON, lab numbers and amounts only) lists each bill whose amount would change -- what Labmate
has (received, discount, still due) beside the one sum (paid, discount approved, discount pending, balance) and why. Nothing is written.
NO POP-UPS (his point 18: his app's browser shows none): every lab page gets window.alert as a band on the page, ask2() as two buttons on the page and armed() for a second tap.
Off: LAB_DISC_SINCE=off, or the setting lab.disc.since = off: every page as S1489 left it. Labmate is never written."""
import datetime as dt
import json
import os

from flask import jsonify, request

import lab_bhawna_pages as B
import lab_journey as J
import lab_journey_web as W
import lab_look as LK
import lab_staff as LS

KIT = "S1491_LAB_MARK_DISCOUNT"
START = "2026-12-19"
EARLY = "2026-12-01"                           # his point 17: the discounts since this day
DO = B.BASE + "/disc/do"
MARKS = ("mark", "mark_x", "disc_ok", "disc_ok_x")
esc, inr = LK.esc, J.inr


def start():
    v = (os.environ.get("LAB_DISC_SINCE") or LS.setting("lab.disc.since", "") or START).strip()
    return "" if v.lower() == "off" else v[:10]


def on():
    return bool(start())


# ------------------------------------------------------------------------------------------------------------ one bill
def on_day(c, bk, day):
    """S1498: what the day statement counts: the discount that stood approved when that day ended; None for a day before START, or with nothing approved by then."""
    m = allowed(c, bk, day) if on() and day >= start() else None
    return m["amt"] if m else None


def allowed(c, bk, upto=None):
    """{"amt", "who", "at", "x"} of the last mark that stands (at the end of the day `upto`, where one is given), x = all that was marked; or None."""
    st = []
    for kind, cash, who, at, x in c.execute("SELECT kind, cash, who, at, reason FROM lab_bal WHERE bkey=? AND kind IN ('mark','mark_x','disc_ok','disc_ok_x') ORDER BY id", (bk,)).fetchall():
        if upto and (at or "")[:10] > upto:
            continue
        if kind in ("mark", "disc_ok"):
            try:
                x = float(x) if kind == "mark" else float(cash or 0)
            except (TypeError, ValueError):
                x = float(cash or 0)
            st.append({"amt": float(cash or 0), "who": who, "at": at, "x": x})
        elif st:
            st.pop()
    return dict(st[-1], x=sum(y["x"] for y in st)) if st else None


def raw(c, bk):
    """The ledger's line as Labmate and the payments alone make it, before this rule; None outside 1 NKP."""
    wire()
    b = _rows(c, bk=bk)
    return _line(c, b[0], J._bal_marks(c, [b[0]["key"]]), J.today()) if b else None


def _slip(c, bk):
    try:
        import lab_slip as SL                                              # noqa: PLC0415
        m = c.execute("SELECT sample_id FROM lab_match WHERE bkey=?", (bk,)).fetchone()
        return SL.of(c, {"sid": m[0] if m else None, "bkey": bk})
    except Exception:                                                      # noqa: BLE001
        return None


def state(c, bk, r0=None):
    """{"gross", "fee", "paid", "off", "disc", "pend", "bal", "mark", "base", "new", "seen", "net"} of one bill of our own patients, or None (DTH, a centre's month account, the sugar series, cancelled)."""
    import lab_pay as P                                                    # noqa: PLC0415
    b = P.info(c, bk) if on() and bk else None
    if not b or b["cancelled"] or b["dth"] or J.is_bulk(b["srlno"]):
        return None
    r0 = r0 or raw(c, bk)
    if not r0 or r0.get("where") == "centre":
        return None
    new, m = b["day"] >= start(), allowed(c, bk)
    bkk = (r0.get("bk") or {}).get("kind")
    off = r0["due"] if r0["state"] == "letgo" or (r0["state"] == "closed" and bkk == "bk_waive" and r0["due"] > J.BAL_MIN) else 0.0
    due0, due1 = (r0["due"] if r0["state"] == "open" else 0.0,) * 2
    s = W._rec_entry(c, bk)
    s = s if s and s["kind"] == "lab" else None
    e = sum(W._rec_money(c, s, bk)) if s else 0.0
    more = sum(x["cash"] + x["upi"] for x in J._bal_marks(c, [bk]).get(bk, []) if x["kind"] == "taken")
    if s:
        more += sum(x[0] or 0 for x in c.execute("SELECT amount FROM staff_balance WHERE kind='paid' AND sample_id=? AND IFNULL(note,'')=''", (s["id"],)).fetchall())
    ours, wrote = round(e + more, 2), float((s or {}).get("balance") or 0)
    seen = e > 0.5 or wrote > 0.5                                          # reception entered this patient's money
    lab = round(b["net"] - due0 - off, 2)                                  # what Labmate has as received, ours with it
    paid = ours if new and seen else max(ours, lab)
    fee = W.home_charge(c, s, {"source": bk.split("|")[0], "refno": b["refno"]}) if s and e > 0.5 else 0.0
    gross = max(b["gross"], b["net"])
    if new and seen:                                                       # reception's entry is the payment: what Labmate's bill still wants after it
        due1 = max(0.0, round(b["net"] + fee - ours - off, 2))
    left = max(0.0, round(gross + fee - paid - off, 2))
    left = left if left > J.BAL_MIN else 0.0
    S = {"gross": gross, "fee": fee, "paid": max(0.0, paid), "off": off, "mark": m, "new": new, "seen": seen, "net": b["net"], "day": b["day"], "lab": max(0.0, lab), "over": max(0.0, round(paid - gross - fee, 2))}
    if m:
        bal = max(0.0, round(left - m["amt"], 2))
        S.update(bal=bal if bal > J.BAL_MIN else 0.0, pend=0.0, disc=round(min(left, m["amt"]), 2), base=m["amt"])
        return S
    owes = max(0.0, round(wrote + float((s or {}).get("cash") or 0) + float((s or {}).get("upi") or 0) - ours, 2)) if new else 0.0
    bal = min(left, max(due1, owes))
    rest = round(left - bal, 2)
    rest = rest if rest > J.BAL_MIN else 0.0
    asked = rest > 0 and (new or (b["day"] >= (LS.setting("lab.journey.since", "") or start()) and b["disc"] > 0.5 and (b["net"] < 0.5 or _slip(c, bk) is not None)))
    S.update(bal=bal if bal > J.BAL_MIN else 0.0, pend=rest if asked else 0.0, disc=0.0 if asked else rest, base=0.0 if asked or new else rest)
    return S


def ours_to_say(S):
    """This rule has something to say of the bill: it is of START or after, asked about, or marked."""
    return bool(S and (S["new"] or S["mark"] or S["pend"]))


def cleared(c, bk):
    """What Labmate still has due and a mark has made a discount: the lab is to put it into Labmate (S1485)."""
    wire()
    if not on() or not allowed(c, bk):
        return 0.0
    r0 = raw(c, bk)
    S = state(c, bk, r0)
    return max(0.0, round(r0["due"] - S["bal"], 2)) if S and r0["state"] == "open" else 0.0


# ------------------------------------------------------------------------------------------------------------ the balance ledger, with it
_line, _rows = None, None


def _wrap_row(fn):
    def _bal_row(c, b, marks, today_s):
        r = fn(c, b, marks, today_s)
        try:
            k = b["key"]
            if r["state"] == "letgo" or r.get("where") == "centre" or (r["state"] == "closed" and r.get("bk")) or not on():
                return r
            if not any(x["kind"] in MARKS for x in marks.get(k, [])) and not (r["day"] >= start() and (W._rec_entry(c, k) or {}).get("kind") == "lab"):
                return r
            S = state(c, k, dict(r))
            if not S or (not S["mark"] and not S["seen"]):
                return r
            if abs(S["bal"] - (r["due"] if r["state"] == "open" else 0)) > 0.5:
                r["lab_bal"], r["due"] = round(S["bal"] + r["taken"], 2), S["bal"]
                r["state"] = "open" if S["bal"] > J.BAL_MIN else "closed"
        except Exception:                                                  # noqa: BLE001 -- the line as before
            pass
        return r
    _bal_row._s1350 = _bal_row._s1491 = True
    return _bal_row


def _wrap_rows(fn):
    def _bal_bill_rows(c, bk=None, since=None):
        out = fn(c, bk=bk, since=since)
        if bk or not on():
            return out
        have = set(b["key"] for b in out)
        more = [r[0] for r in c.execute("SELECT DISTINCT bkey FROM lab_bal WHERE kind='mark'").fetchall()]
        more += [r[0] for r in c.execute("SELECT m.bkey FROM lab_match m JOIN lab_sample s ON s.id=m.sample_id WHERE m.bkey IS NOT NULL AND s.kind='lab' AND s.cancelled_at IS NULL AND s.day>=? AND (IFNULL(s.balance,0)>0.5 OR"
                                           " (IFNULL(s.cash,0)+IFNULL(s.upi,0)>0.5 AND EXISTS (SELECT 1 FROM bills b WHERE b.source||'|'||b.refno=m.bkey AND IFNULL(b.net,0)>IFNULL(s.cash,0)+IFNULL(s.upi,0)+0.5)))", (start(),)).fetchall()]
        for k in dict.fromkeys(more):
            if k not in have:
                have.add(k)
                out += fn(c, bk=k)
        return out
    _bal_bill_rows._s1491 = True
    return _bal_bill_rows


# ------------------------------------------------------------------------------------------------------------ what waits
def waiting(c):
    """[{bkey, st, row}] the discounts nobody has marked yet, the newest first."""
    if not on():
        return []
    t = J.today()
    s0 = min(start(), LS.setting("lab.journey.since", "") or start())
    s0 = max(s0, (dt.date.fromisoformat(t) - dt.timedelta(days=90)).isoformat())
    done, out = {}, []
    for k, kind in c.execute("SELECT bkey, kind FROM lab_bal WHERE kind IN ('mark','mark_x','disc_ok','disc_ok_x') ORDER BY id").fetchall():
        done[k] = max(0, done.get(k, 0) + (1 if kind in ("mark", "disc_ok") else -1))
    less = dict(c.execute("SELECT m.bkey, IFNULL(s.cash,0)+IFNULL(s.upi,0)+IFNULL(s.balance,0) FROM lab_match m JOIN lab_sample s ON s.id=m.sample_id WHERE m.bkey IS NOT NULL AND s.kind='lab' AND s.cancelled_at IS NULL AND s.day>=?", (start(),)).fetchall())
    for ref, day, net, disc in c.execute("SELECT refno, bill_date, IFNULL(net,0), IFNULL(disc,0) FROM bills WHERE source=? AND cancelled=0 AND bill_date>=? ORDER BY bill_date DESC, CAST(srlno AS INTEGER) DESC", (J.MACHINE, s0)).fetchall():
        k = J.bkey(J.MACHINE, ref)
        if done.get(k) or not (disc > 0.5 or (k in less and 0.5 < less[k] < net - 0.5)):
            continue
        S = state(c, k)
        if S and S["pend"]:
            out.append({"bkey": k, "st": S, "row": J.bal_of(c, k)})
    return out


def early(c):
    """[(day, lab no, name, doctor, bill, discount)] every discount from 1 December to the day before START that nobody was asked about: his point 17, to look at, nothing to do."""
    if not on() or J.today() > "2027-01-31":
        return []
    asked = set(x["bkey"] for x in waiting(c))
    q = "SELECT refno, bill_date, srlno, name, refby, p_charge, net, disc, company FROM bills WHERE source=? AND cancelled=0 AND bill_date>=? AND bill_date<? AND IFNULL(disc,0)>0.5 ORDER BY bill_date DESC, CAST(srlno AS INTEGER) DESC"
    return [((r[1] or "")[:10], J.norm_num(r[2]), r[3] or "", r[4] or "", float(r[5] or 0) or float(r[6] or 0) + float(r[7] or 0), float(r[7] or 0)) for r in c.execute(q, (J.MACHINE, EARLY, start())).fetchall()
            if J._is_nkp(r[8]) and not J.is_bulk(r[2]) and J.bkey(J.MACHINE, r[0]) not in asked and not allowed(c, J.bkey(J.MACHINE, r[0]))]


# ------------------------------------------------------------------------------------------------------------ the taps
def mark(c, who, bk, amt, seen=None):
    S = state(c, bk)
    if not S:
        raise ValueError("This bill is not there any more. Please open the page again.")
    open_ = round(S["pend"] + S["bal"], 2)
    if open_ <= J.BAL_MIN or (seen is not None and abs(float(seen) - open_) > 0.5):
        raise ValueError("This patient's figures have changed. Please open the page again.")
    x = J.money(amt)
    if x <= 0:
        raise ValueError("Please write the amount in figures.")
    if x > open_ + J.BAL_MIN:
        raise ValueError("Only %s is left on this bill." % inr(open_))
    c.execute("INSERT INTO lab_bal (bkey, kind, cash, reason, who, at) VALUES (?,'mark',?,?,?,?)", (bk, round(S["base"] + x, 2), "%g" % x, who, J.stamp()))
    c.commit()


def unmark(c, who, bk):
    if not allowed(c, bk):
        raise ValueError("This is undone already. Please open the page again.")
    c.execute("INSERT INTO lab_bal (bkey, kind, who, at) VALUES (?,'mark_x',?,?)", (bk, who, J.stamp()))
    c.commit()


def take(c, who, bk, cash, upi, day, by):
    import lab_pay as P                                                    # noqa: PLC0415
    S, d = state(c, bk), J.item_of(c, None, bk)
    if not S or not d:
        raise ValueError("This bill is not there any more. Please open the page again.")
    tot, open_ = round(J.money(cash) + J.money(upi), 2), round(S["pend"] + S["bal"], 2)
    if tot > open_ + J.BAL_MIN:
        raise ValueError("Only %s is left on this bill." % inr(open_) if open_ > J.BAL_MIN else "Nothing is left on this bill now. Please open the page again.")
    return P.receive(c, who, d, cash, upi, day, by, sure=True, final=True)["said"]


def do():
    u = LS.user()
    j = request.get_json(silent=True) if request.is_json else None
    if not isinstance(j, dict):
        return jsonify(ok=False, error="JSON only"), 415
    if not W.may_desk(u):
        return jsonify(ok=False, error="This is for Dr Bhawna and Dr Manoj."), 403
    c = J.con()
    try:
        bk, a, said = str(j.get("bk") or ""), j.get("a"), ""
        if not on() or a not in ("mark", "unmark", "take"):
            return jsonify(ok=False, error="Unknown."), 400
        if a == "mark":
            mark(c, u, bk, j.get("amt"), j.get("open"))
        elif a == "unmark":
            unmark(c, u, bk)
        else:
            said = take(c, u, bk, j.get("cash"), j.get("upi"), str(j.get("day") or "") or None, str(j.get("by") or ""))
        return jsonify(ok=True, html=taps(c, bk, said))
    except (ValueError, TypeError) as ex:
        return jsonify(ok=False, error=str(ex) or "Not saved."), 400
    finally:
        c.close()


# ------------------------------------------------------------------------------------------------------------ what is drawn
CSS = (".dk{display:flex;flex-direction:column;gap:8px}.dk[hidden],.dk [hidden]{display:none!important}.dkb{flex:1;min-height:50px;border-radius:9px;border:1px solid #6B817A;background:#fff;color:#101C19;font:inherit;font-size:14px;font-weight:700;line-height:1.25;padding:4px 8px;cursor:pointer}"
       ".dkb b{display:block;font-size:15px;font-weight:800}.dkb.go{background:#0B5F5F;border-color:#0B5F5F;color:#fff}.dkb.hot{background:#FFE2A6;border-color:#B9862B;color:#4A2E00;font-size:15px}.dkb.no{flex:none;min-width:60px;font-size:15px}.dkr{display:flex;gap:8px;align-items:flex-end}"
       ".dkd{display:flex;align-items:center;gap:8px;font-size:14px;font-weight:700;color:#1B5E38;min-height:30px}.dkd span{flex:1}.dkl{font-size:14px;font-weight:700;color:#101C19}.dkl .bi{width:100%;margin-top:2px;font-weight:700;flex:none}.dkt{display:flex;gap:10px;align-items:flex-start}.dkt>div{flex:1;min-width:0;display:flex;flex-direction:column;gap:3px}"
       ".dks{width:50px;height:58px;flex:none;border:1px solid #6B817A;border-radius:7px;padding:0;overflow:hidden;background:#fff;cursor:pointer}.dks img{width:100%;height:100%;object-fit:cover;display:block}.dki{width:100%;border-radius:8px;border:1px solid #A9BAB3;display:block}.dkn{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}"
       ".dkn>div{border-radius:9px;padding:6px 10px}.dkn span{display:block;font-size:13px;font-weight:600;color:#2C3A36}.dkn b{font-size:18px;font-weight:800}")
JS = r"""
function dkP(e,n){var k=e.closest('.dk');[].forEach.call(k.querySelectorAll('[data-p]'),function(x){x.hidden=x.dataset.p!==n});if(n!=='0'){var i=k.querySelector("[data-p='"+n+"'] input");if(i&&n==='t'){i.focus();i.select()}}}
function dkV(k,n){var x=k.querySelector("[name='"+n+"']");return x?x.value.trim():''}
function dkS(e,a){var k=e.closest('.dk'),b={a:a,bk:k.dataset.bk,open:+k.dataset.o};if(a==='mark')b.amt=dkV(k,'amt');if(a==='take'){b.cash=dkV(k,'cash');b.upi=dkV(k,'upi');b.by=dkV(k,'by');b.day=dkV(k,'day')}
jpost(b,e,function(j){var d=document.createElement('div');d.innerHTML=j.html;k.replaceWith(d.firstElementChild)},'%DO%')}
function dkI(e){var i=e.closest('.dkc').querySelector('.dki');if(!i.src)i.src=i.dataset.src;i.hidden=!i.hidden;e.setAttribute('aria-expanded',!i.hidden)}
""".replace("%DO%", DO)


def _names(r):
    """The people a balance can come from, as the Balances page had them; the one who holds it first."""
    n = ["Patient"] + [x for x in [r.get("holder")] if x and r.get("where") != "centre"]
    for _a, _z, en, _h, tk in J.FAMILIES:
        if en == r.get("centre"):
            n += [x for x in tk if x not in n and x != "मरीज़"]
    return n + [x for x in J.OTHER_STAFF if x not in n and x != "मरीज़"], r["holder"] if r.get("holder") and r.get("where") != "centre" else "Patient"


def taps(c, bk, said=""):
    """Mark discount and Take balance of one bill, each on its own amount; what was marked, with Undo. The server's own word after every tap."""
    S = state(c, bk)
    if not S:
        return "<div class='dk'></div>"
    m, p, q = S["mark"], int(round(S["pend"])), int(round(S["bal"]))
    h = "<div class='dkd' role='status'><span>%s</span></div>" % esc(said) if said else ""
    if m:
        h += "<div class='dkd'><span>Discount %s approved · %s, %s</span><button type='button' class='lk3' style='font-size:14px' onclick=\"dkS(this,'unmark')\">Undo</button></div>" % (inr(m["x"]), esc(W.display(m["who"])), esc(LK.when(J.parse_t(m["at"]))))
    if p + q:
        r = J.bal_of(c, bk) or {}
        names, pick = _names(r)
        t = J.today()
        d0 = max(S["day"] or t, (dt.date.fromisoformat(t) - dt.timedelta(days=90)).isoformat())
        h += ("<div class='dkr' data-p='0'><button type='button' class='dkb go' onclick=\"dkP(this,'m')\">Mark discount<b>%s</b></button><button type='button' class='dkb' onclick=\"dkP(this,'t')\">Take balance<b>%s</b></button></div>"
              "<div data-p='m' hidden><div class='dkr'><label class='dkl' style='width:104px;flex:none'>Discount ₹<input class='bi' name='amt' inputmode='numeric' autocomplete='off' value='%d'></label><button type='button' class='dkb hot' onclick=\"dkS(this,'mark')\">Tap again to mark</button>"
              "<button type='button' class='dkb no' onclick=\"dkP(this,'0')\">No</button></div><div class='sm3' style='margin-top:5px'>%s</div></div>"
              "<div data-p='t' hidden><div class='f2'><label class='dkl'>Cash ₹<input class='bi' name='cash' inputmode='numeric' autocomplete='off' value='%d'></label><label class='dkl'>UPI ₹<input class='bi' name='upi' inputmode='numeric' autocomplete='off'></label>"
              "<label class='dkl'>Received from<select class='bi' name='by'>%s</select></label><label class='dkl'>Date paid<input class='bi' type='date' name='day' value='%s' min='%s' max='%s'></label></div>"
              "<div class='dkr' style='margin-top:8px'><button type='button' class='dkb go' onclick=\"dkS(this,'take')\">Save</button><button type='button' class='dkb no' onclick=\"dkP(this,'0')\">No</button></div></div>") % (
            inr(p or q), inr(q or p), p or q, "%s is left on this bill. What you do not mark stays as balance." % inr(p + q), q or p, "".join("<option%s>%s</option>" % (" selected" if n == pick else "", esc(n)) for n in names), t, d0, t)
    return "<div class='dk' data-bk='%s' data-o='%d'>%s</div>" % (esc(bk), p + q, h)


def card(c, x, i=0):
    """One patient on the Balances page: what is left, the slip to check it with, the two taps."""
    import lab_slip as SL                                                  # noqa: PLC0415
    bk, r = x["bkey"], x["row"]
    S = x.get("st") or state(c, bk)
    sl, p, q = _slip(c, bk), S["pend"], S["bal"]
    age = x.get("age") or 0
    line = "Bill %s, %s" % (inr(S["gross"] + S["fee"]), "paid %s" % inr(S["paid"]) if S["paid"] > 0.5 else "nothing paid")
    if S["disc"] > 0.5:
        line += ", discount %s" % inr(S["disc"])
    if S["new"] and not S["seen"] and S["paid"] > 0.5:
        line += " in Labmate. Reception has not entered it"
    if p and not sl:
        line += " · no slip"
    note = ""
    if r.get("waive"):
        note = "<div class='sm3' style='color:%s'>%s says: not to take (%s). Mark it as discount if you agree.</div>" % (B.AMB, esc(W.display(r["waive"]["who"])), esc(J.dm((r["waive"]["at"] or "")[:10])))
    both = "<div style='display:flex;flex-wrap:wrap;gap:2px 12px;font-size:14px;font-weight:800'><span style='color:%s'>Discount %s</span><span style='color:%s'>Balance %s</span></div>" % (B.AMB, inr(p), B.RED, inr(q)) if p and q else ""
    sub = " · ".join(y for y in ("Lab No. %s" % r["lab_no"], J.dm(r["day"]), B.doctor_s(r.get("doctor")), B.where_report(c, r) if q else "", "%d days" % age if age > 1 else "") if y)
    return ("<div class='cr du dkc' data-a='%d' data-v='%d'><div class='dkt'><div><a class='ln1' href='%s?k=%s' style='min-height:30px'><b>%s</b><span class='amt' style='color:%s'>%s</span></a><div class='sm3'>%s</div><div class='sm3' style='color:#101C19;font-weight:700'>%s</div>%s%s</div>%s</div>%s%s</div>") % (
        age, int(round(p + q)), B.PATIENT, esc(bk), esc(B.nice(r["name"]) or "No name yet"), B.AMB if p and not q else B.RED if q and not p else "#101C19", inr(p + q), esc(sub), esc(line), both, note,
        "<button type='button' class='dks' aria-label='Open the slip photo' aria-expanded='false' onclick='dkI(this)'><img alt='' loading='lazy' src='%s?id=%d'></button>" % (SL.IMG, sl["id"]) if sl else "",
        "<img class='dki' alt='The slip' data-src='%s?id=%d' hidden>" % (SL.IMG, sl["id"]) if sl else "", taps(c, bk))


def numbers(owe, pend):
    tot = lambda xs: inr(sum(xs))                                          # noqa: E731
    return "<div class='dkn'><div style='background:#FFF3F1'><span>Patients owe · %d</span><b style='color:%s'>%s</b></div><div style='background:#FFF4D6'><span>Discount pending · %d</span><b style='color:%s'>%s</b></div></div>" % (
        len(owe), B.RED, tot(x["row"]["due"] for x in owe), len(pend), B.AMB, tot(x["st"]["pend"] for x in pend))


def early_fold(c):
    xs = early(c)
    if not xs:
        return ""
    return "<details class='cr fd3' style='gap:0;padding:0 12px'><summary><span>Discounts of %s to %s</span><em>%d · %s</em></summary><div class='sm3' style='padding-bottom:6px'>Given in Labmate before this rule. They stay as they are.</div>%s<div style='height:8px'></div></details>" % (
        J.dm(EARLY), J.dm((dt.date.fromisoformat(start()) - dt.timedelta(days=1)).isoformat()), len(xs), inr(sum(x[5] for x in xs)),
        "".join("<div style='display:flex;gap:8px;border-top:1px solid #DCE5E1;padding:6px 0;font-size:14px'><span style='flex:1;min-width:0'><b>%s</b><br><span class='sm3'>%s</span></span><span style='text-align:right;white-space:nowrap'><b>%s</b><br><span class='sm3'>of %s</span></span></div>" % (
            esc(B.nice(n)), esc(" · ".join(y for y in ("Lab No. %s" % no, J.dm(d), B.doctor_s(doc)) if y)), inr(x), inr(g)) for d, no, n, doc, g, x in xs))


# ------------------------------------------------------------------------------------------------------------ reception: a patient whose money it has not entered
def unentered(c, d):
    """What Labmate has as received of a bill of START or after that reception did not enter, or 0."""
    if not on() or d["sid"] or not d["bkey"] or W.is_dth(d) or (d["day"] or "") < start():
        return 0.0
    S = state(c, d["bkey"])
    return S["lab"] if S and not S["seen"] and S["lab"] > 0.5 else 0.0


def entry_link(c, d, got):
    """The line and the button on reception's card: today's and yesterday's open the entry form with the numbers in it."""
    t = dt.date.fromisoformat(J.today())
    q = {t.isoformat(): "", (t - dt.timedelta(days=1)).isoformat(): "?din=kal"}.get(d["day"])
    if q is None:
        return ""
    ref = d["bkey"].split("|", 1)
    req = c.execute("SELECT req_no FROM bills WHERE source=? AND refno=?", tuple(ref)).fetchone()
    return ("<div style='flex:1 1 100%%;font-size:14px;font-weight:700;color:#9E2318'>Labmate में %s। आपकी एंट्री बाकी है।</div><a class='kbt' style='text-decoration:none;display:flex;align-items:center;justify-content:center' href='%s%s#lab=%s&amp;slip=%s'>एंट्री करें</a>" % (
        inr(got), W.R, q, esc(d["lab_no"]), esc(J.norm_num(req[0] if req else "") or "")))


ENTRY_JS = ("<script>(function(){function f(){var m=/#lab=(\\d+)&slip=(\\d*)/.exec(location.hash),l=document.getElementById('lab'),s=document.getElementById('slip'),c=document.getElementById('cash');if(!m||!l||!s||!c)return;l.value=m[1];s.value=m[2];if(window.org)org();"
            "l.scrollIntoView({block:'center'});c.focus();history.replaceState(null,'',location.pathname+location.search)}addEventListener('hashchange',f);f()})()</script>")
# ------------------------------------------------------------------------------------------------------------ no pop-ups: every lab page
SHIM = r"""<script>/*s1491*/(function(){var w=window;
function bar(t,bs,ms){function go(){var o=document.getElementById('nkbar');if(o)o.remove();var d=document.createElement('div');d.id='nkbar';d.setAttribute('role','alert');
d.style.cssText='position:fixed;left:8px;right:8px;bottom:calc(10px + env(safe-area-inset-bottom));z-index:2147483000;max-width:520px;margin:0 auto;background:#101C19;color:#fff;border-radius:12px;padding:12px 14px;font:600 16px/1.4 system-ui,sans-serif;box-shadow:0 6px 24px rgba(0,0,0,.35)';
var p=document.createElement('div');p.textContent=t;p.style.whiteSpace='pre-line';d.appendChild(p);var r=document.createElement('div');r.style.cssText='display:flex;gap:8px;margin-top:10px';
bs.forEach(function(b,i){var x=document.createElement('button');x.type='button';x.textContent=b[0];x.style.cssText='flex:1;min-height:46px;border-radius:9px;border:1px solid #8FA39C;font:700 15px system-ui,sans-serif;cursor:pointer;'+(i?'background:transparent;color:#fff':'background:#fff;color:#101C19');
x.onclick=function(){d.remove();if(b[1])b[1]()};r.appendChild(x)});d.appendChild(r);document.body.appendChild(d);if(ms)setTimeout(function(){if(d.parentNode)d.remove()},ms)}document.body?go():document.addEventListener('DOMContentLoaded',go)}
w.alert=function(t){bar(String(t==null?'':t),[['OK']],12000)};
w.ask2=function(t,yes,fy,no,fn){bar(t,[[yes,fy],[no,fn]])};
w.armed=function(el,word){if(el.dataset.k2){delete el.dataset.k2;return true}el.dataset.k2='1';var h=el.innerHTML,b=el.style.background,c=el.style.color;el.textContent=word;el.style.background='#FFE2A6';el.style.color='#4A2E00';
setTimeout(function(){if(!el.disabled){delete el.dataset.k2;el.innerHTML=h;el.style.background=b;el.style.color=c}},6000);return false}})()</script>"""


def after(resp):
    try:
        if resp.status_code not in (200, 403, 404) or resp.direct_passthrough or resp.is_streamed or (resp.mimetype or "") != "text/html":
            return resp
        t0 = t = resp.get_data(as_text=True)
        if "/*s1491*/" not in t and "</head>" in t:
            t = t.replace("</head>", SHIM + "</head>", 1)
        if on() and request.path in (B.DUES, B.PATIENT) and "class='dk'" in t:
            t = t.replace("</style></head>", CSS + "</style></head>", 1) if "</style></head>" in t else t.replace("</head>", "<style>" + CSS + "</style></head>", 1)
            t = t.replace("</body>", "<script>" + JS + "</script></body>", 1)
        if on() and request.path == W.R and "id='cash'" in t:
            t = t.replace("</body>", ENTRY_JS + "</body>", 1)
        if t != t0:
            resp.set_data(t)
    except Exception:                                                      # noqa: BLE001 -- the page as it was
        pass
    return resp


def wire():
    """The ledger with this rule in it: once, whoever asks first (the pages, or a timed job without them)."""
    global _line, _rows
    if _line is None:
        _line, _rows = J._bal_row, J._bal_bill_rows
        J._bal_row, J._bal_bill_rows = _wrap_row(_line), _wrap_rows(_rows)


def attach(bp, fin_db_getter=None):
    """Called by lab_door.py after lab_correct: the ledger is wrapped after lab_centre's own."""
    if LS._fin_db is None and fin_db_getter is not None:
        LS._fin_db = fin_db_getter
    wire()
    bp.add_url_rule(DO, "s1491_do", do, methods=["POST"])
    bp.add_url_rule(SUM, "s1510_one_sum", one_sum)                         # S1510: the one sum beside the old, read only
    bp.after_request(after)
    return bp


# ------------------------------------------------------------------------------------------------------------ S1510: the one sum beside the old (D1568 step 2)
SUM = B.BASE + "/api/one_sum"
SUM_FROM = EARLY                                                           # every bill since 1 December


def beside(c, bk):
    """{"old", "new", "why", "differ"} of one bill: what Labmate has (received, discount, still due) beside the one sum (paid, discount approved,
    discount pending, balance); None where this rule has no word on the bill (DTH, a centre's month account, the sugar series, cancelled)."""
    import lab_pay as P                                                    # noqa: PLC0415
    r0 = raw(c, bk) if on() else None
    if not r0:
        return None
    S = state(c, bk, dict(r0))
    b = P.info(c, bk) if S else None
    if not S or not b:
        return None
    old = {"paid": round(S["lab"], 2), "disc": round(float(b["disc"] or 0), 2), "due": round(r0["due"] if r0["state"] == "open" else 0.0, 2)}
    new = {"paid": round(S["paid"], 2), "fee": round(S["fee"], 2), "disc": round(S["disc"], 2), "pend": round(S["pend"], 2), "bal": round(S["bal"], 2)}
    why = []
    if S["seen"] and abs(S["paid"] - S["fee"] - S["lab"]) > 0.5:
        why.append("reception entered %s, Labmate has %s" % (inr(S["paid"] - S["fee"]), inr(S["lab"])))
    if S["new"] and not S["seen"] and S["lab"] > 0.5:
        why.append("only in Labmate, reception has not entered it")
    if S["fee"] > 0.5:
        why.append("home collection charge %s" % inr(S["fee"]))
    if S["pend"] > 0.5:
        why.append("discount %s not approved yet: it stays due" % inr(S["pend"]))
    if S["mark"] and abs(S["disc"] - old["disc"]) > 0.5:
        why.append("discount approved %s, Labmate has %s" % (inr(S["disc"]), inr(old["disc"])))
    differ = (abs(old["paid"] - (new["paid"] - new["fee"])) > 0.5 or abs(old["disc"] - new["disc"]) > 0.5
              or abs(old["due"] - (new["bal"] + new["pend"])) > 0.5)
    if differ and not why:
        why.append("Labmate %s received, %s discount, %s due" % (inr(old["paid"]), inr(old["disc"]), inr(old["due"])))
    return {"old": old, "new": new, "why": why, "differ": differ, "only_lab": bool(S["new"] and not S["seen"] and S["lab"] > 0.5)}


def one_sum():
    """GET ?from=YYYY-MM-DD&to=YYYY-MM-DD: every bill of those days beside the one sum; the rows only where the amount would change."""
    import re                                                              # noqa: PLC0415
    import time                                                            # noqa: PLC0415
    if not W.may_desk(LS.user()):
        return jsonify(ok=False, error="This is for Dr Bhawna and Dr Manoj."), 403
    if not on():
        return jsonify(ok=False, error="The discount rule is off (lab.disc.since)."), 409
    t0, t = time.time(), J.today()
    a, z = str(request.args.get("from") or SUM_FROM)[:10], str(request.args.get("to") or t)[:10]
    if not (re.match(r"^\d{4}-\d{2}-\d{2}$", a) and re.match(r"^\d{4}-\d{2}-\d{2}$", z)) or a > z:
        return jsonify(ok=False, error="from and to: YYYY-MM-DD, from first."), 400
    c = J.con()
    try:
        wire()
        days, n_all, n_diff = {}, 0, 0
        q = "SELECT refno, bill_date, srlno FROM bills WHERE source=? AND cancelled=0 AND bill_date>=? AND bill_date<? ORDER BY bill_date, CAST(srlno AS INTEGER)"
        for ref, day, srl in c.execute(q, (J.MACHINE, a, z + "~")).fetchall():
            if J.is_bulk(srl):
                continue
            x = beside(c, J.bkey(J.MACHINE, ref))
            if x is None:
                continue
            d = days.setdefault((day or "")[:10], {"day": (day or "")[:10], "bills": 0, "differ": 0, "old": {"paid": 0.0, "disc": 0.0, "due": 0.0},
                                                  "new": {"paid": 0.0, "fee": 0.0, "disc": 0.0, "pend": 0.0, "bal": 0.0}, "only_lab": 0, "rows": []})
            d["bills"] += 1
            d["only_lab"] += 1 if x["only_lab"] else 0
            n_all += 1
            for k in d["old"]:
                d["old"][k] = round(d["old"][k] + x["old"][k], 2)
            for k in d["new"]:
                d["new"][k] = round(d["new"][k] + x["new"][k], 2)
            if x["differ"]:
                d["differ"] += 1
                n_diff += 1
                d["rows"].append({"lab_no": J.norm_num(srl), "old": x["old"], "new": x["new"], "why": x["why"]})
        return jsonify(ok=True, kit="S1510", asof=J.stamp(), **{"from": a, "to": z}, bills=n_all, differ=n_diff,
                       days=[days[k] for k in sorted(days)], took=round(time.time() - t0, 2))
    finally:
        c.close()

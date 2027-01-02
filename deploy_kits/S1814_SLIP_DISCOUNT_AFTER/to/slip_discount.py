#!/usr/bin/python3
# -*- coding: utf-8 -*-
"""slip_discount.py -- kit S1814_SLIP_DISCOUNT_AFTER (session S831, 2-Jan-2027; D1799). THE PARENT. NEW.
Mounted by parchi_desk.init(); lives beside slip_adjust.py / desk_money.py / slip_balance.py. Flask only inside init().

THE OWNER, 2-Jan-2027 14:54: "In Slip's desk, I occasionally need to add the discounts after the slip has been generated. Shavez should also be
able to do it. It will be subject to my approval, and I can also do it."   15:13: "Keep the November rule as such."

THE RULES
  where      the saved slip's own "Theek karein" / "Correct" panel: "Chhoot" / "Discount" beside each X-ray / procedure line, and on an OPD slip.
  who        manoj (slip_adjust.owner_logins) and shavez. Every door refuses every other login (403).
  his own    stands at once (D1441). Shavez's within his own limit of 28-Nov (slip_adjust.own_limits: a consultation 300, an X-ray 100, a
             procedure 500 rupees, per line) stands at once too and the owner is told of it; above it, it waits for the owner's OK (D1799).
  the OK     on the slip desk: the red "Discounts" button of the "To settle" row holds every discount that waits, whoever wrote it: OK, or Refuse.
             slip_adjust.decide does it, so "Chhoot / Radd manzoori" and the console show the same thing. The writer's phone rings.
  a change   he may change or take off any discount; Shavez only his own of today that the owner has not answered.
  refused    the full rate stands again, as every page already reads a rejected discount.
  never      on a cancelled or refunded slip, a line with cash given back, a line marked "pay later" (there he forgives), a slip older than
             slip_log.LATE_DAYS, or an earlier day's line whose full money Docterz already carries -- that is a refund, not a discount.
IT HAS NO TABLE OF ITS OWN: every row is slip_adjust's, written by slip_adjust's own functions, with its audit.
No patient name, number or secret in this file (F-185).
"""
import datetime as dt
import json
import re
import sqlite3
import sys

VERSION = "S1814 1"
API = "/finance/slips/desk/api/discount"
DESK = "/finance/slips/desk?disc=1"
STAFF = ("shavez",)
NOTE = "desk"                                             # the word the desk's own list and the discounts page already know
PUSHER = None                                             # the walk hands in a stub: (who, title, body, url, tag) -> (sent, why)
_U = {"db": None, "require": None, "unit": "slips"}


class DiscountError(Exception):
    def __init__(self, en, hi):
        Exception.__init__(self, en)
        self.en, self.hi = en, hi


def _SL():
    import slip_log                                       # noqa: PLC0415 -- beside this file, mounted first
    return slip_log


def _SA():
    import slip_adjust                                    # noqa: PLC0415
    return slip_adjust


def _DM():
    import desk_money                                     # noqa: PLC0415
    return desk_money


def _q(con, sql, a=()):
    cur = con.execute(sql, a)
    cols = [c[0] for c in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]


def _rs(p):
    return _SL()._rs(p)


def _dm(iso):
    try:
        return dt.date.fromisoformat(str(iso)[:10]).strftime("%d-%b")
    except (ValueError, TypeError):
        return str(iso or "")


def role_of(con, login):
    """'owner' | 'staff' | '' -- who may write a discount on a saved slip."""
    w = str(login or "").strip().lower()
    if not w:
        return ""
    try:
        own = _SA().owner_logins(con)
    except Exception:                                     # noqa: BLE001
        own = ["manoj"]
    return "owner" if w in own else ("staff" if w in STAFF else "")


def _name(con, r):
    n = (r.get("name_seen") or r.get("no_id_name") or "").strip()
    if not n and r.get("clinic_id"):
        try:
            p = _SL().patient(con, r["clinic_id"])
            n = ((p[0] if p else "") or "").strip()
        except Exception:                                 # noqa: BLE001
            n = ""
    return n


# ---------------------------------------------------------------- reading
def waiting(con):
    """Every discount / free that waits for the owner, oldest first (cash given back and radd stay on their own page)."""
    return _q(con, "SELECT a.*, s.series, s.slip_no, s.clinic_id AS cid, s.clinic_id, s.name_seen, s.no_id_name, i.name AS iname, i.side, i.price_p "
                   "FROM slip_adjust a JOIN slip s ON s.id=a.slip_id LEFT JOIN slip_item i ON i.id=a.item_id WHERE a.state='pending' "
                   "AND a.kind IN ('discount','free') AND COALESCE(a.refund_t,'')<>'cash' AND s.state='ok' ORDER BY a.id")


def _card(con, r, who):
    rate = int(r["price_p"] or 0)
    if r["item_id"] is None:                              # an OPD fee has no slip line: the fee as the desk's refund box reads it
        try:
            rate = int(_DM().slip_lines(con, _q(con, "SELECT * FROM slip WHERE id=?", (r["slip_id"],))[0])[0]["rate_p"] or 0)
        except Exception:                                 # noqa: BLE001
            rate = 0
    return dict(id=r["id"], no=r["slip_no"], opd=r["series"] == "opd", name=_name(con, r), cid=r["cid"] or "", day=_dm(r["day"]),
                by=str(r["made_by"] or "").title(), at=str(r["made_at"] or "")[11:16], on=_dm(r["made_at"]),
                what="OPD" if r["item_id"] is None else ((r["iname"] or "") + ((" " + r["side"]) if r["side"] else "")),
                rate=rate // 100, amt=int(r["amount_p"] or 0) // 100, left=max(0, rate - int(r["amount_p"] or 0)) // 100 if rate else None,
                off=_may_off(r, who, False))


def _may_off(a, who, owner):
    w = str(who or "").lower()
    mine = str(a["made_by"]).lower() == w and (a["state"] == "pending" or (a["state"] == "approved" and str(a["checked_by"]).lower() == w))
    return bool(owner or (mine and str(a["made_at"])[:10] == _SL()._today()))


def limits(con):
    """Shavez's own limits in rupees, by the line's kind -- what the panel says beside the box."""
    try:
        return {k: int(v) // 100 for k, v in _SA().own_limits(con).items() if k in ("consult", "xray", "proc")}
    except Exception:                                     # noqa: BLE001
        return {}


def desk_state(con, day, who, opd, xp):
    """Laid on the desk's state(): each line's discount says whether it waits or was refused (every login -- so nobody puts a refused discount in
    Docterz); a refused one no longer lowers the row's total. For the two logins, what waits. Never raises."""
    try:
        rl = role_of(con, who)
        by_item, by_slip = {}, {}
        for a in _q(con, "SELECT a.* FROM slip_adjust a JOIN slip s ON s.id=a.slip_id WHERE s.day=? AND a.state<>'replaced' "
                         "AND a.kind IN ('discount','free') ORDER BY a.id", (day,)):
            if a["item_id"] is None:
                by_slip[a["slip_id"]] = a
            else:
                by_item[a["item_id"]] = a
        for e in xp:
            hit = False
            for it in e.get("items") or []:
                a = by_item.get(it.get("i"))
                if not a:
                    continue
                it["ds"] = "cash" if (a.get("refund_t") or "") == "cash" and a["state"] != "rejected" else a["state"]
                it["da"] = int(a["amount_p"] or 0)
                it["dm"] = 1 if rl and _may_off(a, who, rl == "owner") else 0
                if a["state"] == "rejected":
                    it["d"], hit = 0, True
            if hit:
                e["total"] = sum(i["p"] - i["d"] for i in e["items"])
        for e in opd:
            a = by_slip.get(e["id"])
            if a:
                e["ds"] = "cash" if (a.get("refund_t") or "") == "cash" and a["state"] != "rejected" else a["state"]
                e["da"] = int(a["amount_p"] or 0)
                e["dm"] = 1 if rl and _may_off(a, who, rl == "owner") else 0
        if not rl:
            return None
        rows = waiting(con)
        if rl == "staff":
            rows = [r for r in rows if str(r["made_by"]).lower() == str(who).lower()]
        return dict(n=len(rows), rows=[_card(con, r, who) for r in rows[:30]])
    except Exception:                                     # noqa: BLE001 -- the desk as it was
        return None


# ---------------------------------------------------------------- writing
def _tx(con, work):
    """One immediate transaction: the checks and the write together, or neither."""
    _SL().ensure(con)
    _SA().ensure(con)
    con.commit()
    con.execute("BEGIN IMMEDIATE")
    try:
        r = work()
        con.commit()
        return r
    except BaseException:
        try:
            con.rollback()
        except Exception:                                 # noqa: BLE001
            pass
        raise


def _slip(con, slip_id):
    r = _q(con, "SELECT * FROM slip WHERE id=? AND state='ok'", (int(slip_id or 0),))
    if not r:
        raise DiscountError("This slip was not found -- reload the page.", "Parchi nahi mili — page taaza karein.")
    s, SL = r[0], _SL()
    if (SL._now().date() - dt.date.fromisoformat(s["day"])).days > SL.LATE_DAYS:
        raise DiscountError("This slip is older than %d days." % SL.LATE_DAYS, "Yeh parchi %d din se purani hai." % SL.LATE_DAYS)
    return s


def _live(con, s, line):
    """The line's own discount in force, or None; refuses a radd, cash given back, a balance."""
    adj = _q(con, "SELECT * FROM slip_adjust WHERE slip_id=? AND state IN ('pending','approved') ORDER BY id", (s["id"],))
    if any(a["kind"] == "cancel" for a in adj):
        raise DiscountError("This slip is refunded or cancelled.", "Is parchi ka refund / radd likha hai.")
    iid = None if line == "opd" else int(line)
    mine = [a for a in adj if a["item_id"] == iid and a["kind"] in ("discount", "free")]
    if any((a.get("refund_t") or "") == "cash" for a in mine):
        raise DiscountError("Cash was given back on this line.", "Is line par cash wapas likha hai.")
    if iid is not None:
        try:
            import slip_balance                           # noqa: PLC0415
            tied = any(b["item_id"] == iid for b in slip_balance.on_slip(con, s["id"]))
        except ImportError:
            tied = False
        if tied:
            raise DiscountError("This line is marked pay later -- use Forgive in Balances.", "Yeh line pay later hai — Balances mein Sir maaf karenge.")
    return mine[-1] if mine else None


def _full_in_docterz(con, s, line, rate_p):
    """An earlier day's line whose full money Docterz already carries."""
    if s["day"] == _SL()._today() or not s.get("clinic_id"):
        return False
    try:
        if line == "opd":
            r = con.execute("SELECT COALESCE(SUM(amount_p),0) FROM clinic_day_line WHERE business_date=? AND clinic_id=? AND section='consult'",
                            (s["day"], s["clinic_id"])).fetchone()
            return int(r[0] or 0) >= rate_p > 0
        import slip_balance                               # noqa: PLC0415
        kind = con.execute("SELECT kind FROM slip_item WHERE id=?", (int(line),)).fetchone()[0]
        return slip_balance._billed(con, s, kind, int(line))
    except Exception:                                     # noqa: BLE001 -- no Docterz table: nothing is known
        return False


def add(con, who, slip_id, line, amount_r):
    """Write (or change) the discount of one line of a saved slip. -> dict(state, amount_p, slip_no, ...)."""
    rl = role_of(con, who)
    line = str(line or "").strip()
    digits = re.sub(r"[,\s]", "", str(amount_r or ""))
    amt = int(digits) * 100 if re.fullmatch(r"\d{1,6}", digits) else 0
    if amt <= 0:
        raise DiscountError("Write the discount in rupees, like 100.", "Chhoot rupaye mein likhein, jaise 100.")
    if line != "opd" and not line.isdigit():
        raise DiscountError("Pick the line.", "Line chunein.")

    def work():
        SA, s = _SA(), _slip(con, slip_id)
        if (line == "opd") != (s["series"] == "opd"):
            raise DiscountError("This line was not found -- reload the page.", "Yeh line nahi mili — page taaza karein.")
        was = _live(con, s, line)
        if was and not _may_off(was, who, rl == "owner"):
            raise DiscountError("A discount of %s is already on this line." % _rs(was["amount_p"]),
                                "Is line par %s chhoot pehle se hai — Sir badlenge." % _rs(was["amount_p"]))
        ln = next((x for x in _DM().slip_lines(con, s) if x["key"] == line), None)
        if ln is None:
            raise DiscountError("This line was not found -- reload the page.", "Yeh line nahi mili — page taaza karein.")
        rate = int(ln["rate_p"] or 0)
        if rate <= 0:
            raise DiscountError("This line has no rate.", "Is line ka rate nahi hai.")
        if amt > rate:
            raise DiscountError("The discount is more than the rate, %s." % _rs(rate), "Chhoot rate %s se zyada hai." % _rs(rate))
        if _full_in_docterz(con, s, line, rate):
            raise DiscountError("Docterz of %s has the full money for this line. If cash went back, use Refund / Discount at the top, and tap Refund."
                                % _dm(s["day"]), "%s ke Docterz mein is line ke poore paise hain. Cash wapas diya ho to upar Paise wapas mein Refund likhein."
                                % _dm(s["day"]))
        con.execute("UPDATE slip_adjust SET state='replaced' WHERE slip_id=? AND item_id IS ? AND state='rejected' AND kind IN ('discount','free')",
                    (s["id"], None if line == "opd" else int(line)))       # a refused one under a new one is history, not a verdict on it
        if line == "opd":
            aid = SA.add_opd_discount(con, who, s["id"], amt, rate, note=NOTE, _commit=False)
        else:
            aid = SA.add_discount(con, who, s["id"], int(line), amt, amt == rate, (was or {}).get("reason") or "other", NOTE, _commit=False)
        lim = int(SA.own_limits(con).get(ln["head"], 0) or 0)
        own = rl != "owner" and who.lower() in SA.own_logins(con) and amt <= lim
        if own:                                           # the 28-Nov rule, as the Refund / Discount box has it
            SA.own_ok(con, who, aid, note="own limit (S1814)", _commit=False)
        st = con.execute("SELECT state FROM slip_adjust WHERE id=?", (aid,)).fetchone()[0]
        return dict(id=aid, state=st, own=own, limit_p=lim, amount_p=amt, rate_p=rate, slip_no=s["slip_no"], opd=line == "opd", label="OPD" if line == "opd" else ln["label"],
                    name=_name(con, s), today=s["day"] == _SL()._today())
    r = _tx(con, work)
    if r["state"] == "pending" or r["own"]:
        r["told"] = _ring(con, "owner", "Discount %s by %s · %s" % (_rs(r["amount_p"]), who.title(), "within the own limit" if r["own"] else "needs your OK"),
              "%s %s · %s · %s of %s" % ("OPD" if r["opd"] else "Slip", r["slip_no"], r["name"] or "no name", r["label"], _rs(r["rate_p"])), r["id"],
                          "/finance/slips/discounts" if r["own"] else DESK)
    return r


def remove(con, who, slip_id, line):
    """The discount taken off: the full rate stands. The owner any; Shavez his own of today that the owner has not answered."""
    rl = role_of(con, who)
    line = str(line or "").strip()
    if line != "opd" and not line.isdigit():
        raise DiscountError("Pick the line.", "Line chunein.")

    def work():
        SA, s = _SA(), _slip(con, slip_id)
        a = _live(con, s, line)
        if a is None:
            raise DiscountError("No discount is on this line now.", "Is line par ab chhoot nahi hai.")
        if not _may_off(a, who, rl == "owner"):
            raise DiscountError("Only Dr Manoj can take this off.", "Yeh Sir hi hata sakte hain.")
        now = SA._stamp()
        con.execute("UPDATE slip_adjust SET state='replaced', checked_by=?, checked_at=?, check_note='taken off (S1814)' WHERE id=?", (who, now, a["id"]))
        if a["item_id"] is not None:
            con.execute("UPDATE slip_item SET discount_p=0 WHERE id=?", (a["item_id"],))
        con.execute("UPDATE slip SET updated_by=?, updated_at=? WHERE id=?", (who, now, s["id"]))
        SA._audit_safe(con, a["id"], "slip_discount_off", json.dumps({"state": a["state"], "amount_p": a["amount_p"]}), json.dumps({"state": "replaced"}), who)
        return dict(slip_no=s["slip_no"], amount_p=int(a["amount_p"] or 0), by=a["made_by"], id=a["id"])
    return _tx(con, work)


def settle(con, who, aid, yes, note=""):
    """The owner's OK or refusal, through slip_adjust's own decide()."""
    SA = _SA()
    _SL().ensure(con)
    SA.ensure(con)
    if role_of(con, who) != "owner":
        raise DiscountError("Only Dr Manoj gives the OK.", "Manzoori sirf Sir dete hain.")
    a = next((x for x in waiting(con) if x["id"] == int(aid or 0)), None)
    if a is None:
        raise DiscountError("Already settled -- the page is fresh now.", "Yeh pehle hi tay ho chuka.")
    SA.decide(con, who, a["id"], bool(yes), (note or "").strip()[:120] or ("" if yes else "refused on the slip desk"))
    if str(a["made_by"]).lower() != who.lower():
        say = "Chhoot manzoor" if yes else "Chhoot na-manzoor — poora rate"
        _ring(con, a["made_by"], "%s · parchi %s · %s" % (say, a["slip_no"], _rs(a["amount_p"])),
              "%s · %s%s" % (_name(con, a), "OPD" if a["item_id"] is None else (a["iname"] or ""), (" · Sir: " + note.strip()[:80]) if (note or "").strip() else ""), a["id"])
    return a


def _ring(con, to, title, body, aid, url=DESK):
    try:
        logins = [x for x in _SA().owner_logins(con)] if to == "owner" else [str(to or "").lower()]
        if PUSHER is not None:
            return PUSHER(logins, title, body, url, "disc-%s" % aid)
        import day_check                                  # noqa: PLC0415 -- their own devices only, only from the live db
        return day_check._s962_push(con, logins, title, body, url, "disc-%s" % aid)
    except Exception as ex:                               # noqa: BLE001
        return 0, "ring: %s" % str(ex)[:80]


# ---------------------------------------------------------------- the box on the desk
def desk_box(con, who):
    """The "To settle" row's Discounts box -- his login and Shavez's only."""
    rl = role_of(con, who)
    return BOX_HTML.replace("__B__", json.dumps(dict(own=rl == "owner", api=API))) if rl else ""


BOX_HTML = r"""<style>
#dscnote .dc{border:1px solid #9c2a20;border-radius:10px;background:#fff7f6;padding:10px 12px;margin:0 0 8px;display:flex;flex-direction:column;gap:6px;font-size:14.5px;color:#1d2b36}
#dscnote .dt{display:flex;justify-content:space-between;gap:10px;flex-wrap:wrap}#dscnote .da{font-weight:700;color:#9c2a20;white-space:nowrap}
#dscnote .db{display:flex;gap:8px;flex-wrap:wrap;align-items:center}#dscnote h4{margin:0 0 8px;font-size:15px;color:#9c2a20}
#dscnote button{font:inherit;min-height:40px;padding:0 16px;border:1px solid #9aa8b2;border-radius:8px;background:#fff;color:#1d2b36;cursor:pointer}
#dscnote button.g{border:0;background:#1f6b3a;color:#fff;font-weight:700}#dscnote button:disabled{opacity:.5}
#dscnote input{font:inherit;font-size:15px;min-height:38px;padding:5px 10px;border:1px solid #9aa8b2;border-radius:8px;flex:1 1 180px;width:auto;height:auto}
@media(max-width:760px){#dscnote button,#dscnote input{min-height:44px;font-size:16px}#dscnote{margin:0 0 10px}}
</style><div id="dscnote"></div>
<script>(function(){var B=__B__,OWN=B.own,N=document.getElementById('dscnote'),F=0,busy=false,last=null,seen='',want=/[?&]disc=1/.test(location.search);
function esc(s){return String(s==null?'':s).replace(/[&<>"]/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c];});}
function rs(n){return '₹'+Number(n||0).toLocaleString('en-IN');}
function card(x){return '<div class="dc"><div class="dt"><div><b>'+esc(x.name||(OWN?'(no name)':'(naam nahi)'))+'</b>'+(x.cid?' · ID '+esc(x.cid):'')+' · '+(x.opd?'OPD':(OWN?'slip':'parchi'))+' '+esc(x.no)+' · '+esc(x.day)+'</div><div class="da">'+(OWN?'discount ':'chhoot ')+rs(x.amt)+'</div></div>'+
 '<div>'+(x.opd?(OWN?'Consultation':'OPD fees'):esc(x.what))+(x.rate?' · '+rs(x.rate)+' − '+rs(x.amt)+' = <b>'+rs(x.left)+'</b>':'')+' · '+(OWN?'by ':'')+esc(x.by)+' '+esc(x.on)+' '+esc(x.at)+'</div>'+
 (OWN?(F===x.id?'<div class="db"><input id="dsci" maxlength="100" placeholder="a word for '+esc(x.by)+' (not needed)"><button type="button" data-a="no2" data-id="'+x.id+'">Refuse</button><button type="button" data-a="x">Cancel</button></div>'
  :'<div class="db"><button type="button" class="g" data-a="ok" data-id="'+x.id+'">OK</button><button type="button" data-a="no" data-id="'+x.id+'">Refuse…</button></div>')
  :(x.off?'<div class="db"><button type="button" data-a="off" data-id="'+x.id+'">Galti? Chhoot hatao</button></div>':''))+'</div>';}
function draw(){var s=last,h=s&&s.n?'<div class="box" style="padding:10px 12px"><h4>'+(OWN?'Discounts that need your OK · '+s.n:'Chhoot — Sir ki manzoori baaki · '+s.n)+'</h4>'+s.rows.map(card).join('')+'</div>':'';
 if(h===seen)return;seen=h;N.setAttribute('data-n',s?s.n:0);N.innerHTML=h;var i=document.getElementById('dsci');if(i)i.focus();
 if(h&&want){want=false;setTimeout(function(){var k=document.querySelector('[data-b="dscnote"]');if(k&&k.getAttribute('aria-expanded')!=='true')k.click();N.scrollIntoView({block:'nearest'});},250);}}
function sum(s){if(busy||F)return;last=s;draw();}
function post(p,b){if(busy)return;busy=true;N.querySelectorAll('button').forEach(function(x){x.disabled=true;});
 fetch(B.api+p,{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)}).then(function(r){return r.json();}).catch(function(){return {ok:false,err:OWN?'No connection -- try again.':'Connection nahi — dobara try karein.'};})
 .then(function(r){busy=false;F=0;seen='';if(window.DESK){if(DESK.say)DESK.say(!!r.ok,r.ok?r.msg:(r.err||'?'));DESK.refresh();}draw();});}
N.addEventListener('click',function(e){var b=e.target.closest('button');if(!b||busy)return;var a=b.getAttribute('data-a'),id=Number(b.getAttribute('data-id'))||0;
 if(a==='ok')post('/ok',{id:id});else if(a==='no'){F=id;draw();}else if(a==='x'){F=0;draw();}
 else if(a==='no2')post('/refuse',{id:id,text:(document.getElementById('dsci')||{}).value||''});
 else if(a==='off'){if(!b._s){b._s=1;b.textContent='Pakka? Hatao';return;}post('/off',{id:id});}});
window.DSC={sum:sum};
})();</script>"""


# ---------------------------------------------------------------- the doors
def init(app, db_getter, require_fn, audit_fn=None, unit="slips"):
    """Mount the doors (called by parchi_desk.init); touches no database (F-303)."""
    from flask import jsonify, request                    # noqa: PLC0415

    _U.update(db=db_getter, require=require_fn, unit=unit)

    def door(name, fn):
        def view():
            u, err = require_fn("maker", "checker", unit=_U["unit"])
            if err:
                return jsonify(ok=False, err="Not allowed."), 403
            who = str((u or {}).get("user", "") or "").strip()
            con = db_getter()
            rl = role_of(con, who)
            if not rl:
                return jsonify(ok=False, err="Yeh sirf Sir aur Shavez ke liye hai."), 403
            f = request.get_json(force=True, silent=True) or {}
            if not isinstance(f, dict):
                f = {}
            try:
                return jsonify(ok=True, msg=fn(con, who, f, rl == "owner"))
            except DiscountError as ex:
                return jsonify(ok=False, err=ex.en if rl == "owner" else ex.hi), 200
            except _SA().AdjustError as ex:               # slip_adjust's own refusal, in its own words
                return jsonify(ok=False, err=str(ex)), 200
            except sqlite3.OperationalError:
                return jsonify(ok=False, err="The system is busy -- try again." if rl == "owner" else "System busy hai — dobara try karein."), 503
        view.__name__ = "s1814_discount_%s" % name
        app.add_url_rule(API + "/" + name, view.__name__, view, methods=["POST"])

    def num(v):
        return int(re.sub(r"[^0-9]", "", str(v or ""))[:12] or 0)

    def d_add(con, who, f, eng):
        r = add(con, who, num(f.get("slip_id")), f.get("line"), f.get("amount"))
        doc = ((" Put it in Docterz too, today." if eng else " Docterz mein bhi aaj chhoot lagaiye.") if r["today"] else "")
        if r["own"]:
            return ("Parchi %s: chhoot %s likhi — manzoor (aapki limit %s).%s" % (r["slip_no"], _rs(r["amount_p"]), _rs(r["limit_p"]),
                                                                                " Sir ko suchna gayi." if r["told"][0] else " Sir ko bata dein.")) + doc
        if r["state"] == "approved":
            return "Slip %s: discount %s." % (r["slip_no"], _rs(r["amount_p"])) + doc
        return "Parchi %s: chhoot %s likhi — Sir ki manzoori ke liye gayi." % (r["slip_no"], _rs(r["amount_p"])) + doc

    def d_remove(con, who, f, eng):
        r = remove(con, who, num(f.get("slip_id")), f.get("line"))
        return ("Slip %s: discount %s taken off." if eng else "Parchi %s: chhoot %s hata di.") % (r["slip_no"], _rs(r["amount_p"]))

    def d_off(con, who, f, eng):
        a = next((x for x in waiting(con) if x["id"] == num(f.get("id"))), None)
        if a is None:
            raise DiscountError("Already settled -- the page is fresh now.", "Yeh pehle hi tay ho chuka.")
        return d_remove(con, who, dict(slip_id=a["slip_id"], line="opd" if a["item_id"] is None else a["item_id"]), eng)

    def d_ok(con, who, f, eng):
        a = settle(con, who, num(f.get("id")), True)
        return "OK — slip %s, discount %s." % (a["slip_no"], _rs(a["amount_p"]))

    def d_refuse(con, who, f, eng):
        a = settle(con, who, num(f.get("id")), False, str(f.get("text") or ""))
        return "Refused — slip %s is at its full rate again." % a["slip_no"]

    for n, fn in (("add", d_add), ("remove", d_remove), ("off", d_off), ("ok", d_ok), ("refuse", d_refuse)):
        door(n, fn)
    try:                                                  # a double tap writes one row (S1652 / S1659)
        import once_save                                  # noqa: PLC0415
        once_save.cover(r"^/finance/slips/desk/api/discount/add$", owner="parent")
    except Exception as ex:                               # noqa: BLE001 -- a second row would only replace the first
        print("slip_discount: once_save not joined: %s" % ex, file=sys.stderr)
    return True

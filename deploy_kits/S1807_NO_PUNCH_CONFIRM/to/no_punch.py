#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""no_punch.py -- kit S1495_SALARY_MONTH_FLOW (the parent, session 741, 19-Dec-2026): THE DAYS WITHOUT A PUNCH, ON THE STAFF'S OWN SCREENS.

The owner's drawing, FINAL 19-Dec-2026 18:51 (claude.ai artifact 4PfcJgadXMCrn7vSjEjYum), and his word of 20:52: the days come on the 1st.
  * from the 1st of the next month each staff member sees the days of the month just ended on which the machine has no punch of theirs, in
    the name line of their home and on 'Meri attendance', until that month's salary is locked. Nothing is shown while a month is running. Yellow = no punch. A tap sends the request and the day turns blue; a second tap takes
    it back until Shavez has approved it. Refused = grey, and it stays. Approved by the owner = gone.
  * Shavez approves first (his red bar and his Aaj ka kaam), then the owner (his Command console). Shavez's own days go to the owner.
  * an approved day counts as present from that day's duty start, so there is no late mark.

NO NEW RECORD. A request is an ordinary row of the register's present_request table (S196), answered through the register's own
verify_present / decide_present; so the salary sheets, the review page and the month-end correction sheet read it as they always did.
Not listed: clinic holidays, rostered off days, sanctioned leave, outstation days, part-time staff, a month whose salary is locked.
Hooked in by install(app, staff_register); a fault here leaves the register running without these doors.

S1807_NO_PUNCH_CONFIRM (session 831, 2-Jan-2027, his 'Build' 10:50; D1797): every staff member ANSWERS the whole list. A line above the dates says what
a tap does; a green button under them, pressed twice, says "on the remaining days I did not work". Kept in no_punch_confirm (who, when, which days);
'badalna hai' takes it back until the attendance of the month is approved. It is the staff's word only: no day, no minute and no rupee is read from
it. The owner sees it in the attendance step of the salary page (answers()); it never holds his approval.
"""
import datetime
import json
import sys

from flask import make_response, request

VERSION = "S1807 1"
FROM_YM = "2026-12"                                   # the first month shown
ASKED = "No punch that day (asked on the attendance card)"
MON3 = ("", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
SR = None
CONFIRM = """CREATE TABLE IF NOT EXISTS no_punch_confirm (id INTEGER PRIMARY KEY, ym TEXT NOT NULL, staff_id INTEGER NOT NULL, by_user TEXT NOT NULL,
  at TEXT NOT NULL, days TEXT NOT NULL, undone_at TEXT NOT NULL DEFAULT '')"""          # one row a confirmation; taken back = undone_at, never deleted


def _months(con):
    """The month just ended, from the 1st of the next one until its salary is locked. The running month is never shown (his word 20:52)."""
    ym = SR._ym_shift(SR._today()[:7], -1)
    if ym < FROM_YM:
        return []
    r = con.execute("SELECT status FROM locked_run WHERE ym=?", (ym,)).fetchone()
    return [] if r and r["status"] == "locked" else [ym]


def _part_time():
    try:
        P, _e = SR._policy_module()
        return P.dates_only_names(P.load_settings()) if P else set()
    except Exception:                                                    # noqa: BLE001
        return set()


def _start(d, sid, prefill):
    """The duty start the SALARY reads for that day ('HH:MM'); None when the salary reads the day as off."""
    ac = sys.modules.get("att_correction")
    sh = (SR.load_staff_shifts() or {}).get(sid)
    if ac is None or sh is None:
        return prefill
    t = ac._salary_start(datetime.date.fromisoformat(d), d[:7], sh)
    return t.strftime("%H:%M") if t else None


def _excused(con, sid, d):
    r = con.execute("SELECT * FROM daily_register WHERE staff_id=? AND reg_date=?", (sid, d)).fetchone()
    if r and (r["leave_kind"] or r["absence_type"] == "leave_sanctioned" or int(r["outstation_nights"] or 0) > 0):
        return True
    return bool(con.execute("SELECT 1 FROM leave_sanction WHERE staff_id=? AND status='approved' AND from_date<=? AND to_date>=?",
                            (sid, d, d)).fetchone())


def open_days(con, sid, found=None):
    """({date: duty start} with no punch, no leave and no request yet, feed readable?)"""
    row = con.execute("SELECT name FROM staff WHERE staff_id=?", (sid,)).fetchone()
    if row and (row["name"] or "").strip().lower() in _part_time():
        return {}, True
    today, out = SR._today(), {}
    for ym in _months(con):
        blocks, ok = found or SR.absent_worklist(con, ym)
        if not ok:
            return {}, False
        for b in blocks:
            if b["sid"] != sid:
                continue
            for r in b["rows"]:
                if r["d"] < today and not _excused(con, sid, r["d"]):
                    t = _start(r["d"], sid, r["prefill"])
                    if t:
                        out[r["d"]] = t
    return out, True


def my_days(con, sid):
    """([{d, s}], feed readable?) in date order. s: open | sent (pending) | seen (Shavez approved) | no (refused)."""
    days, ok = open_days(con, sid)
    out = [{"d": d, "s": "open"} for d in days]
    for ym in _months(con):
        for r in con.execute("SELECT reg_date, status FROM present_request WHERE staff_id=? AND reg_date LIKE ? AND reason=? AND status<>'approved'",
                             (sid, ym + "-%", ASKED)):
            out.append({"d": r["reg_date"], "s": {"pending": "sent", "verified": "seen"}.get(r["status"], "no")})
    return sorted(out, key=lambda x: x["d"]), ok


# ------------------------------------------------------------------------------------ S1807: the staff's word on the whole list
def _word(con, sid, ym):
    """The standing confirmation of the month: {at, days} or None."""
    try:
        r = con.execute("SELECT at, days FROM no_punch_confirm WHERE staff_id=? AND ym=? AND undone_at='' ORDER BY id DESC LIMIT 1", (sid, ym)).fetchone()
    except Exception:                                                    # noqa: BLE001 -- nobody has confirmed anything yet: no table
        return None
    return {"at": r["at"], "days": set(json.loads(r["days"] or "[]"))} if r else None


def _approved(con, ym):
    try:
        return bool(con.execute("SELECT 1 FROM pack_approval WHERE ym=? AND sheet='sheet1'", (ym,)).fetchone())
    except Exception:                                                    # noqa: BLE001
        return False


def confirmed(con, sid, ym, days):
    """The standing word, when it covers every day still without a request; a day it does not know asks again."""
    w = _word(con, sid, ym)
    return w if w and days and set(days) <= w["days"] else None


def confirm(user, seen, back):
    """'On the remaining days I did not work', or that word taken back. seen: the days on the screen that was pressed."""
    con = SR.get_db()
    try:
        sid = SR.staff_for_user(con, user)
        if not sid:
            raise PermissionError("Yeh login kisi staff se juda nahi hai")
        yms = _months(con)
        if not yms:
            raise PermissionError("Is mahine ki attendance band ho chuki hai")
        ym = yms[0]
        days, ok = open_days(con, sid)
        if not ok:
            raise PermissionError("Punch machine ki jaankari abhi nahi mil rahi")
        con.execute(CONFIRM)
        if back:
            if not _word(con, sid, ym):
                return
            if _approved(con, ym):
                raise PermissionError("Attendance approve ho chuki hai. Ab badal nahi sakte")
            con.execute("UPDATE no_punch_confirm SET undone_at=? WHERE staff_id=? AND ym=? AND undone_at=''", (SR._now(), sid, ym))
            SR._audit(con, "no_punch_confirm", "%s/%s" % (ym, sid), "no_punch_word_back", "", "", user)
        else:
            if not days or sorted(days) != sorted(seen):
                raise PermissionError("List badal gayi hai. Dobara dekhiye")
            if confirmed(con, sid, ym, days):
                return
            con.execute("UPDATE no_punch_confirm SET undone_at=? WHERE staff_id=? AND ym=? AND undone_at=''", (SR._now(), sid, ym))
            con.execute("INSERT INTO no_punch_confirm(ym, staff_id, by_user, at, days) VALUES(?,?,?,?,?)", (ym, sid, user, SR._now(), json.dumps(sorted(days))))
            SR._audit(con, "no_punch_confirm", "%s/%s" % (ym, sid), "no_punch_word", "", "not at work: " + ", ".join(x[8:10] for x in sorted(days)), user)
        con.commit()
    finally:
        con.close()


def answers(con, ym):
    """For the owner's attendance step: [{name, n, asked: [d], no: [d], left: [d], at}] of everyone with a no-punch day; None = nothing to show.
    at = when he confirmed the days left; '' = not yet. Everything asked, nothing left = answered."""
    if ym < FROM_YM:
        return None
    found = SR.absent_worklist(con, ym)
    if not found[1]:
        return None
    asked = {}
    for r in con.execute("SELECT staff_id, reg_date, status FROM present_request WHERE reg_date LIKE ? AND reason=? ORDER BY reg_date", (ym + "-%", ASKED)):
        asked.setdefault(r["staff_id"], []).append((r["reg_date"], r["status"]))
    names = {b["sid"]: b["name"] for b in found[0]}
    for sid in asked:
        if sid not in names:
            r = con.execute("SELECT name FROM staff WHERE staff_id=?", (sid,)).fetchone()
            names[sid] = r["name"] if r else str(sid)
    out = []
    for sid, name in sorted(names.items(), key=lambda x: x[1]):
        left = {}
        if (name or "").strip().lower() not in _part_time():
            for b in found[0]:
                for x in b["rows"] if b["sid"] == sid else ():
                    if x["d"] < SR._today() and not _excused(con, sid, x["d"]) and _start(x["d"], sid, x["prefill"]):
                        left[x["d"]] = 1
        a = asked.get(sid, [])
        if left or a:
            w = confirmed(con, sid, ym, left)
            out.append({"name": name, "n": len(left) + len(a), "asked": [d for d, s in a if s != "rejected"], "no": [d for d, s in a if s == "rejected"],
                        "left": sorted(left), "at": w["at"] if w else ""})
    return out


def ask(user, d, back):
    """The staff member's own tap. Returns the day's new state."""
    con = SR.get_db()
    try:
        sid = SR.staff_for_user(con, user)
        if not sid:
            raise PermissionError("Yeh login kisi staff se juda nahi hai")
        r = con.execute("SELECT id, status, reason FROM present_request WHERE staff_id=? AND reg_date=?", (sid, d)).fetchone()
        if confirmed(con, sid, d[:7], open_days(con, sid)[0]):
            raise PermissionError("Pehle 'badalna hai' dabaiye")
        if back:
            if not r or r["reason"] != ASKED or r["status"] != "pending":
                raise PermissionError("Ab wapas nahi ho sakta")
            con.execute("DELETE FROM present_request WHERE id=? AND status='pending'", (r["id"],))
            SR._audit(con, "present_request", "%s/%s" % (d, sid), "no_punch_back", "pending", "", user)
            con.commit()
            return "open"
        if r:
            raise PermissionError("Is din ki request pehle se hai")
        days, ok = open_days(con, sid)
        if not ok:
            raise PermissionError("Punch machine ki jaankari abhi nahi mil rahi")
        if d not in days:
            raise PermissionError("Is din ki request nahi ho sakti")
        con.execute("INSERT INTO present_request(reg_date, staff_id, req_user, req_ts, reason, status) VALUES(?,?,?,?,?,'pending')",
                    (d, sid, user, "%s %s:00" % (d, days[d]), ASKED))
        SR._audit(con, "present_request", "%s/%s" % (d, sid), "no_punch_ask", "", "asked %s, in %s" % (SR._now(), days[d]), user)
        con.commit()
        return "sent"
    finally:
        con.close()


def _is_checker(login):
    return SR._register_role(login, None) == "checker"


def waiting(con, u):
    """What waits for this login: Shavez the new ones (never his own); the owner what Shavez approved, and Shavez's own."""
    caps = u.get("caps") or {}
    if not (caps.get("present") or caps.get("check")):
        return []
    out = []
    for r in con.execute("SELECT p.id, p.reg_date, p.req_user, p.status, p.verify_user, s.name FROM present_request p JOIN staff s ON s.staff_id=p.staff_id "
                         "WHERE p.reason=? AND p.status IN ('pending','verified') ORDER BY p.reg_date, s.name", (ASKED,)):
        own = r["req_user"] == u["user"]
        if caps.get("present"):
            if own or not (r["status"] == "verified" or _is_checker(r["req_user"])):
                continue
        elif own or r["status"] != "pending":
            continue
        out.append({"id": r["id"], "name": (r["name"] or "").split(" ")[0], "d": r["reg_date"],
                    "day": "%d %s" % (int(r["reg_date"][8:10]), MON3[int(r["reg_date"][5:7])]),
                    "by": (r["verify_user"] or "").capitalize() if r["status"] == "verified" else ""})
    return out


def answer(u, rid, yes):
    """Approve / Reject in place. Shavez's yes goes on to the owner; his no, and the owner's word, end it."""
    con = SR.get_db()
    try:
        if not any(w["id"] == rid for w in waiting(con, u)):
            raise PermissionError("already answered")
    finally:
        con.close()
    if (u.get("caps") or {}).get("present"):
        SR.decide_present(rid, u["user"], "approve" if yes else "reject")
        return "Approved." if yes else "Rejected."
    if yes:
        SR.verify_present(rid, u["user"])
        return "Sir ko bhej diya"
    con = SR.get_db()
    try:
        con.execute("UPDATE present_request SET status='rejected', decide_user=?, decide_ts=?, decide_note='attendance card' WHERE id=? AND status='pending' "
                    "AND req_user<>?", (u["user"], SR._now(), rid, u["user"]))
        SR._audit(con, "present_request", rid, "reject", "pending", "rejected", u["user"])
        con.commit()
    finally:
        con.close()
    return "Mana kar diya"


# ------------------------------------------------------------------------------------------------------------ the doors ---
def _json(d, code=200):
    r = make_response(json.dumps(d, ensure_ascii=False), code)
    r.headers["Content-Type"] = "application/json; charset=utf-8"
    r.headers["Cache-Control"] = "no-store"
    return r


def _user():
    u = SR.current_user(request)
    return u if u and u.get("role") is not None and (u.get("caps") or {}).get("active") else None


def _punch(con, sid):
    t = SR.punch_times_for_day(SR._today())
    got = (t or {}).get(sid) or []
    return got[0].strftime("%H:%M").lstrip("0") if got else ""


def api_mine():
    u = _user()
    if not u:
        return _json({"ok": False}, 403)
    con = SR.get_db()
    try:
        sid = SR.staff_for_user(con, u["user"])
        if not sid:
            return _json({"ok": True, "days": [], "at": "", "today": SR._today()})
        days, ok = my_days(con, sid)
        left = [x["d"] for x in days if x["s"] == "open"]
        w = confirmed(con, sid, left[0][:7], left) if left else None
        return _json({"ok": ok, "days": days, "at": _punch(con, sid), "today": SR._today(),
                      "word": {"at": w["at"], "back": not _approved(con, left[0][:7])} if w else None})
    finally:
        con.close()


def api_ask():
    u = _user()
    if not u:
        return _json({"ok": False, "error": "login"}, 403)
    b = request.get_json(silent=True) or {}
    try:
        return _json({"ok": True, "s": ask(u["user"], str(b.get("d") or "")[:10], bool(b.get("back")))})
    except PermissionError as ex:
        return _json({"ok": False, "error": str(ex)})


def api_confirm():
    u = _user()
    if not u:
        return _json({"ok": False, "error": "login"}, 403)
    b = request.get_json(silent=True) or {}
    try:
        confirm(u["user"], [str(x)[:10] for x in b.get("days") or []][:62], bool(b.get("back")))
        return _json({"ok": True})
    except PermissionError as ex:
        return _json({"ok": False, "error": str(ex)})


def api_waiting():
    u = _user()
    if not u:
        return _json({"ok": False}, 403)
    con = SR.get_db()
    try:
        rows = waiting(con, u)
    finally:
        con.close()
    return _json({"ok": True, "n": len(rows), "rows": rows})


def api_console():
    """The owner's console reads this door by itself (its SCAN_DOORS list), each line with its two buttons."""
    u = _user()
    if not u or not u["caps"].get("present"):
        return _json({"ok": False}, 403)
    con = SR.get_db()
    try:
        rows = waiting(con, u)
    finally:
        con.close()
    return _json({"ok": True, "lines": [{"level": "flag", "b": "%s · %s" % (r["name"], r["day"]),
                                         "text": "no punch. %s" % ("%s approved." % r["by"] if r["by"] else "Shavez's own day."), "url": "",
                                         "acts": [["ok", "Approve"], ["no", "Reject"]], "act": {"url": "/register/nopunch/api/answer", "id": r["id"]}}
                                        for r in rows]})


def api_answer():
    u = _user()
    if not u:
        return _json({"ok": False, "error": "login"}, 403)
    b = request.get_json(silent=True) or {}
    try:
        return _json({"ok": True, "note": answer(u, int(b.get("id") or 0), {"ok": True, "no": False}[str(b.get("act") or "")])})
    except PermissionError as ex:
        return _json({"ok": False, "error": str(ex)})
    except (KeyError, ValueError):
        return _json({"ok": False, "error": "bad request"}, 400)


# One script for every screen. It looks for what the page has: a home's name line (.hd with #day), the 'Meri attendance' card (#npme), the
# Aaj ka kaam page (#tasks). With nothing to show, the page is left exactly as it is. Never in the owner's ?as= preview.
JS = r"""/* S1495 no punch days */(function(){
if(/[?&]as=/.test(location.search))return;
var M=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'],open=false,say='',busy=false,D=null,W=null,sure=0;
function $(i){return document.getElementById(i);}
function el(t,c,x){var e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e;}
function j(u,b){return fetch(u,b?{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)}:{credentials:'same-origin',cache:'no-store'})
 .then(function(r){return r.json();}).catch(function(){return null;});}
function dm(d){return Number(d.slice(8,10))+' '+M[Number(d.slice(5,7))-1];}
var css=el('style');css.textContent='.npc{font:inherit;font-size:13px;font-weight:800;line-height:1.2;border:0;border-radius:8px;background:#f5c451;color:#2b1d00;padding:5px 9px;margin:-4px 0;position:relative;white-space:nowrap;cursor:pointer;flex:none}.npc::after{content:"";position:absolute;inset:-9px -4px}'
+'.hd.npon #day{display:none}.hd.npon{flex-wrap:nowrap}.hd.npon .nm,.hd.npon h1{min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.hd.npon .pg{font-size:0;gap:0}.hd.npon .pg i,.hd.npon .pg .tr{display:none}.hd.npon .pg b{font-size:13px}'
+'#npd{font-weight:400;color:#5B6661;font-size:14px}.hd:has(.kaam) #npd{font-size:12px}.npr{display:flex;flex-wrap:wrap;gap:8px}.npr[hidden]{display:none}'
+'.npb{font:inherit;font-size:15px;font-weight:800;border:0;border-radius:10px;min-width:48px;min-height:44px;padding:0 10px;background:#f5c451;color:#2b1d00;cursor:pointer}.npb.sent,.npb.seen{background:#2563eb;color:#fff}.npb.no{background:#b9c2be;color:#3b4642}.npb:disabled{cursor:default}'
+'.nps{flex-basis:100%;font-size:13px;font-weight:700}.npl{flex-basis:100%;background:#fff;color:#101C19;border-radius:10px;padding:9px 11px;font-size:14px;line-height:1.5;font-weight:500}.npb.done{background:#5B6661;color:#fff}.npg{flex-basis:100%;font:inherit;font-size:15px;font-weight:800;min-height:48px;border:0;border-radius:10px;padding:6px 12px;background:#0E6E5C;color:#fff;cursor:pointer}.npg.q{background:#8a4b00}.npu{flex-basis:100%;font:inherit;font-size:14px;font-weight:700;min-height:44px;border:0;background:none;color:#1D5B8C;text-decoration:underline;cursor:pointer}.npw{display:flex;align-items:center;gap:8px;min-height:48px;padding:3px 0}.npw span{flex:1;min-width:0;font-size:14px;line-height:1.3}.npw button{font:inherit;font-size:13px;font-weight:800;min-height:44px;border-radius:8px;padding:0 12px;cursor:pointer;border:1px solid #0E6E5C;background:#0E6E5C;color:#fff}.npw button.n{border-color:#B9C2BE;background:#fff;color:#3B4642}'
+'.npbox{border:2px solid #8a9aa6;border-radius:10px;background:#fff;padding:6px 14px;margin:12px 0}.npwait #alldone{display:none}';
document.head.appendChild(css);
function tap(d,b){if(busy)return;busy=true;say='';b.disabled=true;j('/register/nopunch/api/ask',{d:d.d,back:d.s==='sent'}).then(function(r){busy=false;sure=0;if(r&&r.ok)d.s=r.s;else say=(r&&r.error)||'Nahi hua. Dobara dabaiye.';draw();if(!(r&&r.ok))setTimeout(mine,1500);});}
function word(b){if(busy)return;busy=true;say='';b.disabled=true;var back=!!W;j('/register/nopunch/api/confirm',{back:back,days:D.filter(function(x){return x.s==='open';}).map(function(x){return x.d;})}).then(function(r){
 busy=false;sure=0;if(!(r&&r.ok)){say=(r&&r.error)||'Nahi hua. Dobara dabaiye.';draw();}mine();});}
function days(box){box.textContent='';var left=D.filter(function(x){return x.s==='open';}).length,l=el('div','npl');l.lang='hi';
 if(W)l.textContent='आपका जवाब दर्ज हो गया।';else if(!left)l.textContent='सब तारीखें भेज दीं।';
 else{l.appendChild(document.createTextNode('जिस दिन आप काम पर थे, सिर्फ वही तारीख दबाइए।'));l.appendChild(el('br'));l.appendChild(document.createTextNode('फिर नीचे हरा बटन दबाइए।'));}
 box.appendChild(l);var two=D.some(function(x){return x.d.slice(0,7)!==D[0].d.slice(0,7);});
 D.forEach(function(d){var b=el('button','npb '+(d.s==='open'?(W?'done':''):d.s),two?dm(d.d):String(Number(d.d.slice(8,10))));b.type='button';
  b.setAttribute('aria-label',dm(d.d)+': '+({open:W?'kaam nahi kiya':'punch nahi. Request bhejiye',sent:'request bhej di. Wapas lijiye',seen:'Shavez ne approve kiya, Sir ke paas',no:'manzoor nahi hui'})[d.s]);
  if(!W&&(d.s==='open'||d.s==='sent'))b.onclick=function(){tap(d,b);};else b.disabled=true;box.appendChild(b);});
 if(say)box.appendChild(el('div','nps',say));
 if(W){if(W.back){var u=el('button','npu','बदलना है');u.type='button';u.onclick=function(){word(u);};box.appendChild(u);}}
 else if(left){var q=Date.now()<sure,g=el('button','npg'+(q?' q':''),q?'पक्का? फिर से दबाइए':(left===D.length?(left===1?'इस दिन मैंने काम नहीं किया':'इन '+left+' दिन मैंने काम नहीं किया'):'बाकी '+left+' दिन मैंने काम नहीं किया'));g.type='button';
  g.onclick=function(){if(Date.now()<sure){word(g);return;}say='';sure=Date.now()+8000;draw();setTimeout(function(){if(sure&&Date.now()>=sure&&!busy){sure=0;draw();}},8100);};box.appendChild(g);}}
function title(){var m=D.length?D[0].d.slice(0,7):'';return (D.every(function(x){return x.d.slice(0,7)===m;})?M[Number(m.slice(5,7))-1]+' ':'')+'No Punch ('+D.length+')';}
var at='',today='';
function draw(){if(!D)return;var me=$('npme'),h=document.querySelector('.hd'),day=$('day');
 if(me){me.hidden=!D.length;if(D.length){me.querySelector('.npt').textContent=title();days(me.querySelector('.npr'));}return;}
 if(!h||!day)return;var c=$('npc'),s=$('npd'),r=$('npr');
 if(!D.length){if(c){c.remove();s.remove();r.remove();h.classList.remove('npon');}return;}
 if(!c){c=el('button','npc');c.id='npc';c.type='button';c.onclick=function(){open=!open;draw();};s=el('span');s.id='npd';day.parentNode.insertBefore(s,day);
  (h.children[0]).insertAdjacentElement('afterend',c);r=el('div','npr');r.id='npr';h.insertAdjacentElement('afterend',r);h.classList.add('npon');}
 s.textContent='· '+dm(today)+(at&&!h.querySelector('.kaam')?' · '+at:'');c.textContent='No Punch '+(W?'\u2713':D.length);c.setAttribute('aria-expanded',open?'true':'false');r.hidden=!open;if(open)days(r);}
function mine(){if(busy||!($('npme')||document.querySelector('.hd #day')))return;j('/register/nopunch/api/mine').then(function(d){if(!d||!d.ok||busy||Date.now()<sure)return;D=d.days||[];W=d.word||null;at=d.at||'';today=d.today;draw();});}
/* Shavez: Approve / Reject in place. His home draws the rows itself with window.npRow; the Aaj ka kaam page gets a card here. */
window.npRow=function(w,done){var r=el('div','npw'),t=el('span');t.appendChild(el('b',null,w.name+' · '+w.day));t.appendChild(el('br'));t.appendChild(document.createTextNode('punch nahi. Present the?'));r.appendChild(t);
 [['ok','Approve',''],['no','Reject','n']].forEach(function(k){var b=el('button',k[2],k[1]);b.type='button';b.onclick=function(){r.querySelectorAll('button').forEach(function(x){x.disabled=true;});
  j('/register/nopunch/api/answer',{id:w.id,act:k[0]}).then(function(d){t.lastChild.textContent=(d&&d.ok)?d.note:('Nahi hua. '+((d&&d.error)||'Dobara dabaiye.'));setTimeout(done,1200);});};r.appendChild(b);});return r;};
function wait(){var T=$('tasks');if(!T||!$('alldone'))return;j('/register/nopunch/api/waiting').then(function(d){var o=$('npbox');if(o)o.remove();var n=d&&d.ok&&d.rows.length;document.body.classList.toggle('npwait',!!n);if(!n)return;
 var b=el('div','npbox');b.id='npbox';b.appendChild(el('b',null,'Attendance request · '+n));d.rows.forEach(function(w){b.appendChild(window.npRow(w,wait));});T.parentNode.insertBefore(b,T);});}
function all(){if(document.hidden)return;mine();wait();}
if(window.npReady)window.npReady();all();setInterval(all,120000);document.addEventListener('visibilitychange',all);
})();
"""


def script():
    r = make_response(JS)
    r.headers["Content-Type"] = "application/javascript; charset=utf-8"
    r.headers["Cache-Control"] = "no-cache"
    return r


# 'Meri attendance': today's punch on one line, then the days
ME_ROW = ('<div style="display:flex;justify-content:space-between;align-items:baseline"><span style="font-size:17px;font-weight:700">{{ d[8:]|int }} '
          "{{ ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][d[5:7]|int - 1] }}</span>"
          '<span style="font-size:20px;font-weight:800">{% for t in times %}{{ " · " if loop.index > 1 }}{{ (t[:2]|int + 11) % 12 + 1 }}:{{ t[3:5] }} {{ "am" if t[:2]|int < 12 else "pm" }}{% endfor %}</span></div>')
ME_CARD = ('  <div class="card" id="npme" hidden><div class="npt" style="font-size:16px;font-weight:700;margin-bottom:10px"></div><div class="npr"></div></div>\n'
           '  <script src="/register/nopunch.js" defer></script>\n')
_ME_A = '''  <div class="card" style="text-align:center">
    <div style="font-size:13px;color:var(--muted)">Aaj</div>
    <div style="font-size:22px;font-weight:700;margin:4px 0 12px">{{ d }}</div>
'''
_ME_B = '''  {% if ex and (ex.row or ex.can or ex.why == 'too_early') %}
'''


def me_html(h):
    """The register's self page with the two pieces put in; a page whose anchors moved is left as it was (the days then show on the homes only)."""
    if h.count(_ME_A) != 1 or h.count(_ME_B) != 1:
        return h
    i = h.index(_ME_A)
    j = h.index(_ME_B)
    card = h[i:j]
    return h[:i] + "  {% if times and not holiday and not feed_down %}<div class=\"card\">" + ME_ROW + "</div>\n  {% else %}\n" + card + "  {% endif %}\n" + ME_CARD + h[j:]


def install(app, sr):
    global SR
    SR = sr
    P = sr.APP_PREFIX
    for path, ep, fn, m in (("/nopunch.js", "nopunch_js", script, "GET"), ("/nopunch/api/mine", "nopunch_mine", api_mine, "GET"),
                            ("/nopunch/api/ask", "nopunch_ask", api_ask, "POST"), ("/nopunch/api/confirm", "nopunch_confirm", api_confirm, "POST"),
                            ("/nopunch/api/waiting", "nopunch_waiting", api_waiting, "GET"),
                            ("/nopunch/api/console", "nopunch_console", api_console, "GET"), ("/nopunch/api/answer", "nopunch_answer", api_answer, "POST")):
        app.add_url_rule(P + path, ep, fn, methods=[m])
    sr.ME_HTML = me_html(sr.ME_HTML)
    return True

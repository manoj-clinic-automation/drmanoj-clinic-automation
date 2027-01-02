#!/usr/bin/python3
# -*- coding: utf-8 -*-
# S654_SLIP_TOOLS (session 354, 25-Oct-2026; D789): No. / Hatao on the day's rows -- api_renumber / api_void below.
# S998_DESK_REFUND (S560, 29-Nov-2026; D1109): desk_money.py's Refund / Discount box at the top, its doors mounted by init().
"""parchi_desk.py -- kit S637_PARCHI_DESK (session S347, 24-Oct-2026; D775). PARENT.
Mounted by slip_log.init() and lives beside it. Flask and the standard library only.

THE OWNER, 23/24-Oct-2026 (D775): "all the entries need to be on one page only" · "Parchi - a warning helps in duplicate
entries cases, remaining ones go to shavez, and i also get have this desk available to me, if any need is there due to
staff absence" · "Flow should be quick and easy as much as possible, with minimum typing, by taps".

THE DESK. One laptop page for Shavez and the owner -- OPD, X-ray/Proc and Blood test side by side, the day's list below;
no page reload, no tabs (it stacks on a phone).
    OPD        the next parchi number filled, the clinic ID typed, the name shown, Enter saves.
    X-ray/Proc the patient tapped from the day's OPD chips (live: a chip appears the moment an OPD parchi saves, on any
               screen), items tapped from tiles (most-used first, a search box above them), side R/L tapped, the rate
               filled, Chhoot only on a tap. The same item twice on one parchi warns at once -- Keep / Remove.
    Blood test the patient tapped, Save.
    Undo       takes back your own last entry of the day.
No Paid / Done ticks: Paid comes from Docterz at night; billed is done (D774's rule, applied to X-rays too).

EVERY PARCHI RULE STAYS. Each save goes through slip_log.log_slip and slip_log.items_from_form exactly as the old pages
do: the book and its numbers, gaps (a big jump asks "yes, this number"), the late day (LATE_DAYS), a new or far-ahead
clinic ID, the chhoot / free with a reason going to slip_adjust for approval. The blood test keeps its one-per-day rule.
Only the screen is new; the phone menu and the old pages stay as the fallback.

It writes no table of its own. Undo voids the slip (a same-day correction, audited), the "missing" numbers that save
created, and any chhoot that save sent for approval; a blood test is voided as the old page does.
S757 (S413, 09-Nov-2026, D875): the page carries a strip to Check karein when X-ray photos or lab reports wait for this login
(it asks GET /finance/checks/api/mine), and ?lab=<key> -- from a lab report that came with no blood slip -- shows that patient
with one button that writes the blood slip on the visit day (check_screens.lab_slip_day decides; nothing else may) and goes back.
S840 (S465/S467, 14-Nov-2026, D979 item 4, A-D55): the green strip also says "X-ray upload baaki N" (Check karein's own 7-day
strip, check_screens.day_strip); a box "X-ray, pichhle 7 din" under the day's skipped numbers; the three clinic-ID boxes take a
NAME too -- a list under the box (GET /finance/slips/desk/api/find, check_screens.find_people: id, name, the mobile's last four,
came that day) -- and a name is never saved as a clinic ID (the page refuses it; the save and blood doors refuse a clinic ID with a
letter that the master does not know).
S844 (S469, 15-Nov-2026, F-1424; the owner's "Start with this", 12:34 IST): a slip saved before S840 with a NAME in the clinic-ID
box (the old pages took letters) cannot match its X-ray photo, its Docterz line or its follow-up. The desk lists every live slip
whose clinic ID holds a letter the master does not know -- "Parchi par naam likha hai, clinic ID nahi" -- each with the patients
that name may be (check_screens.find_people on the slip's day: id, name, the mobile's last four, came that day) and one tap to set
the right ID, or the ID typed (POST /finance/slips/desk/api/set_id: digits only, a patient the clinic knows, the slip's old value
guarded and audited). Cancelled and spoilt numbers are left as they are -- nothing waits on them. The old pages' doors
(/finance/slips/save, /finance/slips/blood, /finance/slips/pending/new, the lab report's 'noid_pick') now refuse a clinic ID with a
letter that the master does not know, as S840's desk doors do -- by a guard here (before the door runs), so slip_log.py is not
touched; on any fault in the guard the door runs as before.
S960 (S527, 26-Nov-2026, D1080 -- the Morning Match's evening check): at the top of today's desk, once an evening Docterz
export of today is here, evening_check.desk_box() -- the day's slips Docterz does not carry, each with "Paise nahi liye", the
box re-reading itself every 30 seconds and showing only while the desk is on today; its two doors are mounted by init() below
(a failure there is printed: 'evening_check NOT mounted'). Any fault in the box: the desk as it was.
S1438 (S727, 17-Dec-2026; his FINAL 14:27): every saved slip has ONE button, "Theek karein" / "Correct" -- the patient and the X-ray / procedure
lines changed in place, with the number and "Hatao" inside it (slip_correct.py beside this file, its doors mounted by init(); without it the two
old buttons stand). A slip the day's records show to be another patient's is named at the top, one tap. The list no longer redraws under an open
form: the 8-second refresh wiped a half-typed reason.
S1465 (S735, 18-Dec-2026; his "too spread out", FINAL 13:56): on a PC (761px and up) the desk is ONE compact screen -- the top row holds the day,
Undo, Refund / Discount and, for him, "Charge list: add / edit" (desk_charges.py beside this file); every notice box is a small button on a "To
settle" row, red when it needs an answer; OPD, X-ray / Procedure and Blood stand side by side with the day's list under each, one line a slip;
between 761 and 1420px Blood stands right under OPD and the two lists share one box with two buttons. A phone keeps its own look and order.
The OPD clinic-ID box holds the NEXT NEW ID (next_id): Enter takes it, a click selects it so typing replaces it; api_save refuses one another
screen has just used (auto_id). A change on the charge list reaches every open desk by itself (state's tv, GET /finance/slips/desk/api/tiles).
S1732 (S824, 30-Dec-2026, D1760; his FINAL 05:36): balances. An X-ray / procedure line can be saved "Pay later -- balance" by him or Shavez only
(slip_balance.py beside this file: its box, its doors, its tables); the day's row says so to every login; a slip whose balance has money on it is
not taken off. Without slip_balance.py the desk is as it was.
S1814 (S831, 2-Jan-2027, D1799; his 14:54): a discount on a slip already saved -- "Chhoot" / "Discount" beside each line in the slip's own "Theek karein" /
"Correct", by him or Shavez; Shavez's above his own limit waits for his OK in the "To settle" row (slip_discount.py beside this file). Without it the desk is as it was.
No patient name, no number, no secret in this file (F-185).
"""
import datetime as dt
import hashlib
import json
import re

from flask import Blueprint, jsonify, request

bp = Blueprint("parchi_desk", __name__)
_db = _require = _audit = None
UNIT = "slips"
POLL_S = 8


def init(app, db_getter, require_fn, audit_fn=None, unit="slips"):
    """Mount only; touches no database (F-303)."""
    global _db, _require, _audit, UNIT
    _db, _require, _audit, UNIT = db_getter, require_fn, audit_fn, unit
    app.register_blueprint(bp)
    try:                                                 # S960 (D1080): the evening check's two doors on the desk
        import evening_check                             # noqa: PLC0415
        evening_check.init(app, db_getter, require_fn, audit_fn, unit)
    except Exception as _ex_s960:                        # noqa: BLE001 -- the desk as it was, and said
        import sys as _sys                               # noqa: PLC0415
        print("evening_check NOT mounted: %s" % _ex_s960, file=_sys.stderr)
    try:                                                 # S998 (D1109): the desk's Refund / Discount panel, its three doors
        import desk_money                                # noqa: PLC0415
        desk_money.init(app, db_getter, require_fn, audit_fn, unit)
    except Exception as _ex_s998:                        # noqa: BLE001 -- the desk as it was, and said
        import sys as _sys                               # noqa: PLC0415
        print("desk_money NOT mounted: %s" % _ex_s998, file=_sys.stderr)
    global _BAL
    try:                                                 # S1732 (D1760): balances -- pay later, received, forgiven
        import slip_balance                              # noqa: PLC0415
        _BAL = slip_balance if slip_balance.init(app, db_getter, require_fn, audit_fn, unit) else None
    except Exception as _ex_s1732:                       # noqa: BLE001 -- the desk as it was, and said
        import sys as _sys                               # noqa: PLC0415
        print("slip_balance NOT mounted: %s" % _ex_s1732, file=_sys.stderr)
    global _DSC
    try:                                                 # S1814 (D1799): a discount on a saved slip, his OK
        import slip_discount                             # noqa: PLC0415
        _DSC = slip_discount if slip_discount.init(app, db_getter, require_fn, audit_fn, unit) else None
    except Exception as _ex_s1814:                       # noqa: BLE001 -- the desk as it was, and said
        import sys as _sys                               # noqa: PLC0415
        print("slip_discount NOT mounted: %s" % _ex_s1814, file=_sys.stderr)
    try:                                                 # S1002 (D1109 screen 4): "X-ray hua, parchi nahi", its two doors
        import xray_noslip                               # noqa: PLC0415
        xray_noslip.init(app, db_getter, require_fn, audit_fn, unit)
    except Exception as _ex_s1002:                       # noqa: BLE001 -- the desk as it was, and said
        import sys as _sys                               # noqa: PLC0415
        print("xray_noslip NOT mounted: %s" % _ex_s1002, file=_sys.stderr)
    global _FIX
    try:                                                 # S1438: correct a saved slip, its five doors
        import slip_correct                              # noqa: PLC0415
        _FIX = slip_correct.init(app, db_getter, _gate, _eng, state, _day_arg)
    except Exception as _ex_s1438:                       # noqa: BLE001 -- the desk as it was, and said
        import sys as _sys                               # noqa: PLC0415
        print("slip_correct NOT mounted: %s" % _ex_s1438, file=_sys.stderr)
    try:                                                 # S1465: his charge list on the desk, its one reading door
        import desk_charges                              # noqa: PLC0415
        desk_charges.init(app, db_getter, _gate)
    except Exception as _ex_s1465:                       # noqa: BLE001 -- the desk as it was, and said
        import sys as _sys                               # noqa: PLC0415
        print("desk_charges NOT mounted: %s" % _ex_s1465, file=_sys.stderr)
    return bp


_FIX = False
_BAL = None                                              # S1732: slip_balance, once mounted
_DSC = None                                              # S1814: slip_discount, once mounted


def _dsc_role(con, who):
    """S1814: 'owner' | 'staff' | '' -- who may write a discount on a saved slip."""
    try:
        return _DSC.role_of(con, who) if _DSC else ""
    except Exception:                                    # noqa: BLE001
        return ""


def _bal_role(con, who):
    """S1732: 'owner' | 'staff' | '' -- who may mark a balance on this desk."""
    try:
        return _BAL.role_of(con, who) if _BAL else ""
    except Exception:                                    # noqa: BLE001
        return ""


def _bal_going(con, who, sid):
    """S1732: a slip about to be taken off -- the words that stop it, or None (its unpaid balance goes with it)."""
    if not _BAL:
        return None
    try:
        _BAL.slip_going(con, who, sid)
        return None
    except _BAL.BalanceError as ex:
        return str(ex)


def _s1438_sig(s):
    try:
        import slip_correct                              # noqa: PLC0415
        return slip_correct.sig_of(s, s.get("items") or [])
    except Exception:                                    # noqa: BLE001
        return ""


def _SL():
    import slip_log                                      # noqa: PLC0415 -- beside this file, mounted first
    return slip_log


def _gate():
    u, err = _require("maker", "checker", unit=UNIT)
    return u, err


def _eng(u):
    return "checker" in set((u or {}).get("roles") or []) and "maker" not in set((u or {}).get("roles") or [])


# ---------------------------------------------------------------- the day, as the desk shows it
def state(con, day, who):
    SL = _SL()
    SL.ensure(con)
    SL.blood_ensure(con)
    SL.fill_new_names(con)
    today = SL._today()
    rows = SL.day_slips(con, day)
    opd, xp, miss = [], [], []
    for s in rows:
        if s["state"] == "missing":
            miss.append(dict(series=s["series"], no=s["slip_no"]))
            continue
        if s["state"] != "ok":
            continue
        name = s.get("name_seen") or s.get("no_id_name") or ((SL.patient(con, s["clinic_id"]) or ("", ""))[0] if s["clinic_id"] else "")
        e = dict(id=s["id"], no=s["slip_no"], cid=s["clinic_id"], name=name, new=bool(s["is_new"]), noid=bool(s["no_id_name"]),
                 by=s["logged_by"], at=(s["logged_at"] or "")[11:16], ts=s["logged_at"] or "", v=_s1438_sig(s))
        if s["series"] == "opd":
            opd.append(e)
        else:
            e["items"] = [dict(i=it["id"], n=it["name"], side=it.get("side") or "", p=int(it.get("price_p") or 0), d=int(it.get("discount_p") or 0), kd=it.get("kind") or "")
                          for it in s.get("items", [])]
            e["total"] = sum(i["p"] - i["d"] for i in e["items"])
            xp.append(e)
    blood = []
    for r in con.execute("SELECT * FROM blood_order WHERE day=? AND state='ok' ORDER BY id", (day,)):
        blood.append(dict(id=r["id"], cid=r["clinic_id"], name=r["name_seen"] or "", by=r["logged_by"], at=(r["logged_at"] or "")[11:16],
                          ts=r["logged_at"] or ""))
    last = None
    if day == today:
        me = (who or "").lower()
        cands = [("slip", e["id"], e["ts"], "OPD %d" % e["no"]) for e in opd if (e["by"] or "").lower() == me]
        cands += [("slip", e["id"], e["ts"], "X-ray/Proc %d" % e["no"]) for e in xp if (e["by"] or "").lower() == me]
        cands += [("blood", b["id"], b["ts"], "Blood %s" % b["cid"]) for b in blood if (b["by"] or "").lower() == me]
        cands = [c for c in cands if (c[2] or "")[:10] == today]          # typed today, not merely belonging to today
        if cands:
            k = max(cands, key=lambda c: (c[2], c[0] == "blood", c[1]))
            last = dict(kind=k[0], id=k[1], label=k[3])
    bal = _BAL.desk_state(con, day, who, xp) if _BAL else None   # S1732: the rows' words, the button's figures
    dsc = _DSC.desk_state(con, day, who, opd, xp) if _DSC else None   # S1814: each discount's state on its row; what waits
    return dict(bal=bal, dsc=dsc, day=day, today=today, day_word=SL._day_word(day), nx_opd=SL.next_no(con, "opd"), nx_xp=SL.next_no(con, "xp"),
                opd=opd, xp=xp, blood=blood, missing=miss, last=last,
                nx_id=_next_id_safe(con) if day == today else None, tv=tiles_ver(con))


ID_STEP = 5                                              # S1465: a new ID this far past the last one is still the series; further on it is a typing slip


def next_id(con):
    """S1465: the next new clinic ID -- one above the highest issued before today (slip_log.highest_id) and the new ones written since: the slips
    and blood tests of the late days, and today's Docterz export. An ID far past the run (a digit mistyped) does not move it. None: unknown."""
    SL = _SL()
    today = SL._today()
    hi = SL.highest_id(con, today)
    if not hi:
        return None
    since = (dt.date.fromisoformat(today) - dt.timedelta(days=SL.LATE_DAYS)).isoformat()
    seen = set()
    for q, a in (("SELECT DISTINCT clinic_id FROM slip WHERE state='ok' AND day>=? AND clinic_id GLOB '[0-9]*'", since),
                 ("SELECT DISTINCT clinic_id FROM blood_order WHERE state='ok' AND day>=? AND clinic_id GLOB '[0-9]*'", since),
                 ("SELECT DISTINCT clinic_id FROM clinic_day_line WHERE business_date>=? AND clinic_id GLOB '[0-9]*'", today)):
        try:
            seen.update(SL._int(r[0]) for r in con.execute(q, (a,)))
        except Exception:                                # noqa: BLE001 -- a missing table adds nothing
            pass
    cur = int(hi)
    for n in sorted(x for x in seen if x is not None and x > hi):
        if n - cur > ID_STEP:
            break
        cur = n
    return cur + 1


def tiles_ver(con):
    """S1465: changes when a line of the charge list does (name, charge, side, on or off)."""
    try:
        xr, pr = _SL().services(con)
        return hashlib.md5(json.dumps([[r["id"], r["name"], r["price_p"], bool(r["side"])] for r in xr + pr]).encode()).hexdigest()[:10]
    except Exception:                                    # noqa: BLE001
        return ""


def _next_id_safe(con):
    try:
        return next_id(con)
    except Exception:                                    # noqa: BLE001 -- the box stays empty, as it was
        return None


def tiles(con):
    SL = _SL()
    xr, pr = SL.services(con)
    use = SL.usage_counts(con)
    out = []
    for kind, rows in (("xray", xr), ("proc", pr)):
        rows = sorted(rows, key=lambda r: (-int(use.get(r["id"], 0)), r["name"].lower()))
        for r in rows:
            out.append(dict(id=r["id"], k=kind, n=r["name"], p=int(r["price_p"] or 0), s=1 if r["side"] else 0,
                            a=SL._aliases(kind, r["name"]).lower(), u=int(use.get(r["id"], 0))))
    return out


def _j(**kw):
    return jsonify(**kw)


def _day_arg(v):
    SL = _SL()
    return SL._late_day(v or "")


# ---------------------------------------------------------------- the doors
@bp.route("/finance/slips/desk")
def page():
    u, err = _gate()
    SL = _SL()
    if err:
        return SL._shell("Parchi desk", SL._denied(), "en")
    con = _db()
    day = _day_arg(request.args.get("day")) or SL._today()
    st = state(con, day, SL._who(u))
    eng = _eng(u)
    days = []
    t = SL._now().date()
    for i in range(SL.LATE_DAYS + 1):
        d = (t - dt.timedelta(days=i)).isoformat()
        days.append((d, ("Today" if eng else "Aaj") if i == 0 else (("Yesterday" if eng else "Kal") if i == 1 else SL._dmy(d)[:6])))
    boot = json.dumps(dict(state=st, tv=st.get("tv") or "", tiles=tiles(con), eng=eng, fix=bool(_FIX), bal=_bal_role(con, SL._who(u)), disc=_dsc_role(con, SL._who(u)), dlim=_DSC.limits(con) if _DSC else {}, poll=POLL_S, days=days,
                           reasons=[dict(k=k, hi=h, en=e) for k, h, e in _reasons()]),
                      ensure_ascii=False).replace("</", "<\\/")
    html = PAGE.replace("__C1__", "344" if eng else "372").replace("__FX__", "48" if eng else "78")   # S1465
    html = html.replace("__BOOT__", boot).replace("__LANG__", "en" if eng else "hi").replace(
        "__TITLE__", "Parchi desk" if eng else "Parchi desk")
    strip = _s840_strip(con)                             # S840 (D979 item 4): Check karein's 7-day X-ray strip; None if unread
    up = sum(int(s_["x"]["pending"]) for s_ in strip) if strip else 0
    try:
        html = html.replace('<div id="missing"></div>', '<div id="missing"></div>' + _s840_box(strip, eng, up), 1)
    except Exception:                                    # noqa: BLE001 -- the desk as it was
        pass
    try:                                                 # S844 (F-1424): old slips with a name as the clinic ID, one tap to fix
        html = html.replace('<div id="missing"></div>', '<div id="missing"></div>' + _s844_box(_s844_items(con), eng), 1)
    except Exception:                                    # noqa: BLE001 -- the desk as it was
        pass
    try:                                                 # S1002 (D1109 screen 4): X-ray photos with no X-ray slip; the film gap
        import xray_noslip                               # noqa: PLC0415
        html = html.replace('<div id="missing"></div>', '<div id="missing"></div>' + xray_noslip.desk_box(con, eng), 1)
    except Exception:                                    # noqa: BLE001 -- the desk as it was
        pass
    try:                                                 # S960 (D1080): the evening check at the very top (shown on today only)
        import evening_check                             # noqa: PLC0415
        html = html.replace('<div id="missing"></div>', '<div id="missing"></div>' + evening_check.desk_box(con, eng), 1)
    except Exception:                                    # noqa: BLE001 -- the desk as it was
        pass
    try:                                                 # S998 (D1109): Refund / Discount at the very top of the desk
        import desk_money                                # noqa: PLC0415
        html = html.replace('<div id="missing"></div>', '<div id="missing"></div>' + desk_money.desk_box(con, eng), 1)
    except Exception:                                    # noqa: BLE001 -- the desk as it was
        pass
    if _BAL:                                             # S1732: the Balances button and its box (his login and Shavez's only)
        try:
            html = html.replace('<div id="missing"></div>', '<div id="missing"></div>' + _BAL.desk_box(con, SL._who(u)), 1)
        except Exception:                                # noqa: BLE001 -- the desk as it was
            pass
    if _DSC:                                             # S1814: the discounts that wait, in the "To settle" row (his login and Shavez's only)
        try:
            html = html.replace('<div id="missing"></div>', '<div id="missing"></div>' + _DSC.desk_box(con, SL._who(u)), 1)
        except Exception:                                # noqa: BLE001 -- the desk as it was
            pass
    if _FIX:
        try:                                             # S1438: a slip that is another patient's, named, above everything else
            import slip_correct                          # noqa: PLC0415
            html = html.replace('<div id="missing"></div>', '<div id="missing"></div>' + slip_correct.desk_box(con, eng), 1)
        except Exception:                                # noqa: BLE001 -- the desk as it was
            pass
    try:                                                 # S1465: his charge list, from the desk (his login only)
        import desk_charges                              # noqa: PLC0415
        html = html.replace('<div id="missing"></div>', '<div id="missing"></div>' + desk_charges.box(u), 1)
    except Exception:                                    # noqa: BLE001 -- the desk without the button
        pass
    try:                                                 # S757 (D875): the Check karein strip; a lab report's blood slip
        html = html.replace("</body>", _s757_extra(con, eng, u, up) + "</body>", 1)
    except Exception:                                    # noqa: BLE001 -- the desk as it was
        pass
    html = html.replace("</body>", '<script src="/scanapp/procroom/desk.js" defer></script></body>', 1)   # S1236 (the Scan App's): Saamaan
    return html


def _s840_strip(con):
    """S840: check_screens.day_strip (S836) -- the last 7 days' X-rays and their states, the same lists Check karein shows."""
    try:
        import check_screens                             # noqa: PLC0415
        check_screens._rec()
        return check_screens.day_strip(con)
    except Exception:                                    # noqa: BLE001 -- the desk without the box
        return None


_S840_ST = {"pending": ("photo baaki", "photo pending"), "notdue": ("abhi samay hai", "not due yet"),
            "issue": ("photo atki — Check karein", "picture stuck — Check karein"), "filing": ("file ho rahi", "being filed"),
            "notdone": ("X-ray nahi hua", "X-ray not done"), "answered": ("jawab diya", "answered")}


def _s840_box(strip, eng, up):
    """S840: "X-ray, pichhle 7 din" -- per day with an X-ray: how many, how many filed, and every one not yet filed by name."""
    import html as _h                                    # noqa: PLC0415
    if not strip:
        return ""
    k = 1 if eng else 0
    days = []
    for d in strip:
        x = d["x"]
        if not x["n"] and not x["unplaced"]:
            continue
        head = "%s%s &middot; %d X-ray &middot; %d %s" % (_h.escape(d["dshort"]), (" (Today)" if eng else " (Aaj)") if d["today"] else "",
                                                          x["n"], x["filed"], "filed" if eng else "file")
        if x["unplaced"]:
            head += " &middot; %d %s" % (x["unplaced"], "pictures without a name" if eng else "photo bina naam")
        rows = []
        for r_ in x["rows"]:
            if r_["st"] in ("filed", "in"):
                continue
            sh = r_.get("sh_en" if eng else "sh") or ""
            rows.append('<div style="padding:2px 0 2px 10px"><b>%s</b> %s%s &middot; <span style="color:%s">%s</span></div>'
                        % (_h.escape(r_["cid"]), _h.escape(r_["name"]), (" &middot; " + _h.escape(sh)) if sh else "",
                           "#9c2a20" if r_["st"] in ("pending", "issue") else "#3c464e", _S840_ST.get(r_["st"], (r_["st"], r_["st"]))[k]))
        days.append('<div style="padding:6px 0;border-bottom:1px solid #e1e7eb"><div style="font-weight:600">%s</div>%s</div>' % (head, "".join(rows)))
    if not days:
        return ""
    title = ("X-rays, the last 7 days" if eng else "X-ray, pichhle 7 din") + (
        (" &mdash; %d photos to upload" if eng else " &mdash; upload baaki %d") % up if up else "")
    return ('<details id="s840x" data-up="%d" class="box" style="margin:0 0 10px"%s><summary style="font-size:18px;font-weight:700;color:#14456e;'
            'cursor:pointer;min-height:40px">%s</summary><div style="font-size:15px">%s</div><p class="sm"><a href="/finance/checks">%s</a></p>'
            '</details>' % (int(up or 0), " open" if up else "", title, "".join(days), "Check karein &rarr;"))


def _s757_extra(con, eng, u, up=0):
    import html as _h                                    # noqa: PLC0415
    upw = json.dumps((("X-ray photos to upload: %d" if eng else "X-ray upload baaki %d") % up) if up else "")
    out = ['<div id="s757s" hidden style="position:sticky;top:0;z-index:20;background:#0F5E57;color:#fff;padding:8px 14px;'
           'font:600 15px/1.3 system-ui,sans-serif"><a href="/finance/checks" style="color:#fff;text-decoration:none">'
           '<span id="s757t"></span><span id="s840u"></span> &rarr;</a></div>'
           '<script>(function(){var s=document.getElementById("s757s");document.body.insertBefore(s,document.body.firstChild);'
           'var U=' + upw.replace("</", "<\\/") + ',ut=document.getElementById("s840u"),tt=document.getElementById("s757t");'
           'if(U){ut.textContent=U;s.hidden=false;}'
           'fetch("/finance/checks/api/mine",{credentials:"same-origin",cache:"no-store"}).then(function(r){return r.ok?r.json():null;})'
           '.then(function(d){if(d&&d.open>0){tt.textContent=d.text;if(U)ut.textContent=" \u00b7 "+U;s.hidden=false;}}).catch(function(){});})();</script>']
    key = (request.args.get("lab") or "")[:80]
    if key:
        import check_screens                             # noqa: PLC0415
        it = check_screens.lab_item(con, key) if check_screens._lab_ok(con, u) else None   # the lab logins only
        if it and not it["wrong"]:
            day = check_screens._short(it["slip_day"])
            out.append(
                '<div id="s757l" style="margin:12px;border:2px solid #1D4ED8;border-radius:12px;background:#EEF2FF;padding:12px 14px;'
                'font:16px/1.4 system-ui,sans-serif;display:flex;flex-wrap:wrap;gap:10px;align-items:center">'
                '<span style="flex:1;min-width:240px"><b>%s</b> &middot; ID %s<br><span style="font-size:14px;color:#1E3A8A">%s</span></span>'
                '<button id="s757go" style="min-height:48px;padding:0 18px;border:0;border-radius:10px;background:#1D4ED8;color:#fff;'
                'font-weight:700;font-size:16px">%s</button><a href="/finance/checks" style="font-size:15px">%s</a>'
                '<span id="s757m" style="width:100%%;color:#9c2a20;font-weight:600"></span></div>'
                '<script>(function(){var b=document.getElementById("s757l");document.body.insertBefore(b,document.body.firstChild.nextSibling);'
                'document.getElementById("s757go").onclick=function(){var g=this;g.disabled=true;fetch("/finance/slips/desk/api/blood",'
                '{method:"POST",credentials:"same-origin",headers:{"Content-Type":"application/json"},body:JSON.stringify({clinic_id:%s,lab_key:%s})})'
                '.then(function(r){return r.json();}).then(function(r){if(r.ok){location.href="/finance/checks?ok="+encodeURIComponent(r.msg);}'
                'else{g.disabled=false;document.getElementById("s757m").textContent=r.err||"";}}).catch(function(){g.disabled=false;});};})();</script>'
                % (_h.escape(it["name"]), _h.escape(it["cid"]),
                   _h.escape(("Lab report of %s came with no blood slip. Use this button — the slip is written on %s by itself." if eng else
                              "%s ki lab report aayi, blood parchi nahi bani. Yahi button dabaiye — parchi apne aap %s ki banegi.") % (it["dshort"], day)),
                   "Save the blood slip" if eng else "Blood parchi save karein", "Back" if eng else "Wapas",
                   json.dumps(it["cid"]), json.dumps(key)))
    return "".join(out)


# ---------------------------------------------------------------- S844 (F-1424): a name saved as the clinic ID
S844_MAX = 30


def _s844_wrong(con, cid):
    """A clinic ID that is a typed name: it holds a letter and the master (or Docterz) does not know it."""
    return bool(cid) and bool(re.search(r"[A-Za-z]", cid)) and not _SL().patient(con, cid)


def _s844_items(con):
    """The live slips (state 'ok') whose clinic ID is a typed name -- newest first, each with up to 4 likely patients."""
    out = []
    for s in con.execute("SELECT id, series, slip_no, day, clinic_id FROM slip WHERE state='ok' AND clinic_id<>'' "
                         "AND clinic_id GLOB '*[A-Za-z]*' ORDER BY day DESC, slip_no DESC LIMIT 200"):
        if not _s844_wrong(con, s["clinic_id"]):
            continue
        pats = []
        try:
            import check_screens                         # noqa: PLC0415
            check_screens._rec()
            for p in check_screens.find_people(con, s["clinic_id"], s["day"]):
                pid = str(p.get("id") or "")
                if not re.fullmatch(r"\d{1,12}", pid):
                    continue
                m = re.sub(r"\D", "", str(p.get("mobile") or ""))
                pats.append(dict(id=pid, name=str(p.get("name") or ""), m4=m[-4:] if len(m) >= 4 else "", came=bool(p.get("came"))))
        except Exception:                                # noqa: BLE001 -- the row stands, the ID can still be typed
            pats = []
        pats.sort(key=lambda p: not p["came"])
        out.append(dict(sid=s["id"], series=s["series"], no=s["slip_no"], day=s["day"], typed=s["clinic_id"], pats=pats[:4]))
        if len(out) >= S844_MAX:
            break
    return out


def _s844_box(items, eng):
    """S844: the box on the desk -- each slip, the name it carries, the likely patients as buttons, a box to type the ID."""
    import html as _h                                    # noqa: PLC0415
    if not items:
        return ""
    E = _h.escape
    rows = []
    for it in items:
        kind = "OPD" if it["series"] == "opd" else "X-ray/Proc"
        btns = "".join(
            '<button type="button" class="s844p" data-sid="%d" data-cid="%s" style="min-height:44px;margin:4px 6px 0 0;padding:4px 12px;'
            'border:1px solid #14456e;border-radius:10px;background:#fff;color:#14456e;font-size:15px;text-align:left">%s &middot; ID %s%s%s</button>'
            % (it["sid"], E(p["id"]), E(p["name"]), E(p["id"]), (" &middot; &hellip;" + E(p["m4"])) if p["m4"] else "",
               ((" &middot; came that day" if eng else " &middot; us din aaye") if p["came"] else "")) for p in it["pats"])
        rows.append(
            '<div class="s844r" style="padding:8px 0;border-bottom:1px solid #e1e7eb"><div><b>%s</b> &middot; %s %s %d &middot; %s <b>%s</b></div>'
            '<div>%s</div><div style="margin-top:6px"><input class="s844i" data-sid="%d" inputmode="numeric" autocomplete="off" placeholder="%s" '
            'style="min-height:40px;width:150px;font-size:16px"> <button type="button" class="s844s" data-sid="%d" style="min-height:40px;'
            'padding:0 14px;border:0;border-radius:8px;background:#14456e;color:#fff;font-size:15px">%s</button> '
            '<span class="s844m" data-sid="%d" style="color:#9c2a20;font-weight:600"></span></div></div>'
            % (E(_short(it["day"])), kind, "slip" if eng else "parchi", it["no"], "written:" if eng else "likha:", E(it["typed"]),
               ("%s" % btns) if btns else '<span class="sm">%s</span>' % ("no likely patient found -- type the ID" if eng else
                                                                          "koi milta mareez nahi mila -- ID likhiye"),
               it["sid"], "Clinic ID" if eng else "Clinic ID likhiye", it["sid"], "Save" if eng else "Save karein", it["sid"]))
    title = ("Slips with a name instead of a clinic ID &mdash; %d" if eng else "Parchi par naam likha hai, clinic ID nahi &mdash; %d") % len(items)
    note = ("Tap the right patient, or type the clinic ID. The slip then matches its X-ray photo, Docterz line and follow-up." if eng else
            "Sahi mareez par tap kijiye, ya clinic ID likhiye. Phir yeh parchi apni X-ray photo, Docterz aur follow-up se judegi.")
    js = ('<script>(function(){function go(sid,cid,b){var m=document.querySelector(\'.s844m[data-sid="\'+sid+\'"]\');if(!cid){m.textContent=%s;return;}'
          'if(b)b.disabled=true;fetch("/finance/slips/desk/api/set_id",{method:"POST",credentials:"same-origin",headers:{"Content-Type":"application/json"},'
          'body:JSON.stringify({sid:sid,clinic_id:cid})}).then(function(r){return r.json();}).then(function(r){if(r.ok){location.reload();}'
          'else{if(b)b.disabled=false;m.textContent=r.err||"";}}).catch(function(){if(b)b.disabled=false;});}'
          '[].forEach.call(document.querySelectorAll(".s844p"),function(b){b.onclick=function(){go(+b.getAttribute("data-sid"),b.getAttribute("data-cid"),b);};});'
          '[].forEach.call(document.querySelectorAll(".s844s"),function(b){b.onclick=function(){var sid=+b.getAttribute("data-sid");'
          'var i=document.querySelector(\'.s844i[data-sid="\'+sid+\'"]\');go(sid,(i.value||"").trim(),b);};});})();</script>'
          % json.dumps("Type the clinic ID." if eng else "Clinic ID likhiye."))
    return ('<details id="s844x" class="box" open style="margin:0 0 10px;border:2px solid #b45309"><summary style="font-size:18px;font-weight:700;'
            'color:#7c2d12;cursor:pointer;min-height:40px">%s</summary><div style="font-size:15px">%s</div><p class="sm">%s</p></details>%s'
            % (title, "".join(rows), note, js))


def _short(day):
    try:
        return dt.date.fromisoformat(str(day)[:10]).strftime("%d-%b")
    except (ValueError, TypeError):
        return str(day or "")


@bp.route("/finance/slips/desk/api/set_id", methods=["POST"])
def api_set_id():
    """S844: set the right clinic ID on one live slip whose clinic ID is a typed name. Digits only; a patient the clinic knows;
    the old value guarded (the row changes only if it still holds it) and audited."""
    u, err = _gate()
    if err:
        return err
    SL = _SL()
    con = _db()
    SL.ensure(con)
    eng = _eng(u)
    f = _body()
    sid = SL._int(f.get("sid"))
    cid = SL._clean_id(f.get("clinic_id"))
    if not sid or not cid or not re.fullmatch(r"\d{1,12}", cid):
        return _j(ok=False, err="Type the clinic ID -- numbers only." if eng else "Clinic ID likhiye -- sirf number.")
    s = con.execute("SELECT id, day, clinic_id FROM slip WHERE id=? AND state='ok'", (sid,)).fetchone()
    if not s or not _s844_wrong(con, s["clinic_id"]):
        return _j(ok=False, err="This slip is already fixed or was not found -- reload the page." if eng else
                  "Yeh parchi theek ho chuki hai ya mili nahi -- page dobara kholiye.")
    p = SL.patient(con, cid)
    if not p:
        return _j(ok=False, err=("ID %s is not one the clinic knows -- check it." if eng else "ID %s hamari list mein nahi hai -- dobara dekhiye.") % cid)
    who, now = SL._who(u), SL._stamp()
    new = 1 if SL.is_new_id(con, cid, s["day"]) else 0
    cur = con.execute("UPDATE slip SET clinic_id=?, name_seen=?, is_new=?, updated_by=?, updated_at=? WHERE id=? AND state='ok' AND clinic_id=?",
                      (cid, (p[0] or "")[:80], new, who, now, sid, s["clinic_id"]))
    if cur.rowcount != 1:
        con.rollback()
        return _j(ok=False, err="Changed meanwhile -- reload the page." if eng else "Beech mein badal gayi -- page dobara kholiye.")
    SL._audit_safe(con, sid, "slip_set_id_s844", json.dumps({"clinic_id": s["clinic_id"]}, ensure_ascii=False),
                   json.dumps({"clinic_id": cid}), who)
    con.commit()
    return _j(ok=True, msg=("Slip fixed: ID %s." if eng else "Parchi theek: ID %s.") % cid)


_S844_MSG = "Naam clinic ID nahi hai -- clinic ID ka number likhiye, ya list se mareez chuniye."


@bp.before_app_request
def _s844_guard():
    """S844: the old pages' doors refuse a clinic ID with a letter the master does not know (as S840's desk doors do). Reads the
    same field the door reads, the same way; on any fault it lets the door run as before."""
    try:
        if request.method != "POST":
            return None
        p = request.path
        if p not in ("/finance/slips/save", "/finance/slips/blood", "/finance/slips/pending/new", "/finance/slips/pending/act",
                     "/finance/slips/radd"):                   # S852 (F-1430): the radd door too
            return None
        SL = _SL()
        f = request.form
        if p == "/finance/slips/save":
            if f.get("noid") == "1":
                return None
            v = SL._clean_id(f.get("clinic_id") or f.get("pick"))
        elif p == "/finance/slips/blood":
            if f.get("act") == "void":
                return None
            v = SL._clean_id(f.get("clinic_id") or f.get("pick"))
        elif p == "/finance/slips/pending/new":
            v = SL._clean_id(f.get("clinic_id"))
        elif p == "/finance/slips/radd":                     # S852 (F-1430): only where the door would WRITE the ID onto a
            v = SL._clean_id(f.get("clinic_id"))              # slip with none; a slip already carrying an ID is left as before
            try:
                had = _db().execute("SELECT clinic_id FROM slip WHERE id=?", (int(f.get("slip_id") or 0),)).fetchone()
            except Exception:                                 # noqa: BLE001
                had = None
            if had is None or str(had[0] or ""):
                return None
        else:
            if f.get("act") != "noid_pick":
                return None
            v = SL._clean_id(f.get("cid2")) or SL._clean_id(f.get("cid"))
        if not (v and re.search(r"[A-Za-z]", v)) or SL.patient(_db(), v):
            return None
        if p == "/finance/slips/save":
            return SL._form_err(_S844_MSG)
        if p == "/finance/slips/radd":                           # S852: back to the list the radd came from, the reason said
            import slip_adjust                                   # noqa: PLC0415
            return slip_adjust._back(f.get("back") if f.get("back") in ("list", "late") else "list",
                                     err="Naam clinic ID nahi hai -- Docterz wali clinic ID ka number likhiye.")
        if p == "/finance/slips/blood":
            return SL._shell("Blood test", '<div class="bad">%s</div><p><a href="/finance/slips/blood">&larr; Wapas</a></p>' % _S844_MSG, "hi",
                             back="/finance/slips/blood", back_label="\u2190 Wapas")
        return SL._pend_back("blood", err=_S844_MSG)
    except Exception:                                    # noqa: BLE001 -- the door as it was
        return None


def _reasons():
    try:
        import slip_adjust                               # noqa: PLC0415
        return slip_adjust.REASONS
    except Exception:                                    # noqa: BLE001
        return (("staff", "Staff / ghar wale", "staff / family"), ("poor", "Garib mareez", "poor patient"),
                ("redo", "Dobara / redo", "repeat / redo"), ("doctor", "Doctor ke kehne par", "doctor's instruction"),
                ("other", "Kuch aur", "other"))


@bp.route("/finance/slips/desk/api/state")
def api_state():
    u, err = _gate()
    if err:
        return err
    SL = _SL()
    day = _day_arg(request.args.get("day")) or SL._today()
    return _j(ok=True, state=state(_db(), day, SL._who(u)))


@bp.route("/finance/slips/desk/api/tiles")
def api_tiles():
    """S1465: the charge list as the desk shows it -- asked when state's tv changes."""
    u, err = _gate()
    if err:
        return err
    con = _db()
    return _j(ok=True, tiles=tiles(con), tv=tiles_ver(con))


@bp.route("/finance/slips/desk/api/patient")
def api_patient():
    u, err = _gate()
    if err:
        return err
    SL = _SL()
    con = _db()
    SL.ensure(con)
    cid = SL._clean_id(request.args.get("id"))
    if not cid:
        return _j(ok=False)
    day = _day_arg(request.args.get("day")) or SL._today()
    p = SL.patient(con, cid)
    new = SL.is_new_id(con, cid, day)
    if p:
        return _j(ok=True, known=True, name=p[0], new=new, far=False, old=_s846_old(con, cid, day))
    hi = SL.highest_id(con)
    n = SL._int(cid)
    far = bool(hi and n is not None and n > hi + SL.ID_JUMP)
    return _j(ok=True, known=False, name="", new=new, far=far, highest=hi, old=_s846_old(con, cid, day))


def _s846_old(con, cid, day):
    """S846 (the owner, 16-Nov-2026): the patient's earlier slips still not in Docterz -- [{day, kind}] (up to 3). [] on any fault."""
    try:
        import not_in_docterz                             # noqa: PLC0415
        return [dict(day=o["day"], kind=o["kind"]) for o in not_in_docterz.open_for_patient(con, cid, day)][:3]
    except Exception:                                    # noqa: BLE001
        return []


@bp.route("/finance/slips/desk/api/find")
def api_find():
    """S840 (A-D55): patients by NAME for the desk's three clinic-ID boxes -- up to 8: id, name, the mobile's last four, came that
    day (check_screens.find_people, which never returns a merged patient). A name only (3+ characters with a letter); an ID is
    looked up by /api/patient as before. Never a full mobile number."""
    u, err = _gate()
    if err:
        return err
    q = str(request.args.get("q") or "").strip()[:60]
    if len(q) < 3 or not re.search(r"[A-Za-z]", q):
        return _j(ok=True, pats=[])
    day = _day_arg(request.args.get("day")) or _SL()._today()
    try:
        import check_screens                             # noqa: PLC0415
        check_screens._rec()
        rows = check_screens.find_people(_db(), q, day)
    except Exception:                                    # noqa: BLE001
        return _j(ok=False, pats=[])
    out = []
    for p in rows[:8]:
        m = re.sub(r"\D", "", str(p.get("mobile") or ""))
        out.append(dict(id=str(p.get("id") or ""), name=str(p.get("name") or ""), m4=m[-4:] if len(m) >= 4 else "", came=bool(p.get("came"))))
    return _j(ok=True, pats=out)


def _body():
    try:
        return request.get_json(force=True, silent=True) or {}
    except Exception:                                    # noqa: BLE001
        return {}


@bp.route("/finance/slips/desk/api/save", methods=["POST"])
def api_save():
    """One parchi through log_slip, exactly the old pages' rules. JSON in, JSON out."""
    u, err = _gate()
    if err:
        return err
    SL = _SL()
    con = _db()
    SL.ensure(con)
    f = _body()
    series = f.get("series") if f.get("series") in SL.SERIES_NAME else ""
    if not series:
        return _j(ok=False, err="Galat form.")
    eng = _eng(u)
    noid = bool(f.get("noid"))
    cid = "" if noid else SL._clean_id(f.get("clinic_id"))
    nm = (str(f.get("no_id_name") or "")).strip()[:60] if noid else ""
    if not noid and str(f.get("clinic_id") or "").strip() and not cid:
        return _j(ok=False, err="Clinic ID mein sirf number likhein.")
    if cid and re.search(r"[A-Za-z]", cid) and not SL.patient(con, cid):   # S840 (A-D55): a typed name never becomes a clinic ID
        return _j(ok=False, err=("A name is not a clinic ID -- pick the patient from the list under the box." if eng else
                                 "Naam clinic ID nahi hai -- box ke neeche list mein se mareez chunein."))
    if cid and not SL.patient(con, cid) and not f.get("id_ok"):
        hi, n = SL.highest_id(con), SL._int(cid)
        if hi and n is not None and n > hi + SL.ID_JUMP:
            return _j(ok=False, ask="id_ok", err="ID %s sabse bade ID %d se bahut aage hai — dobara dekhein; sahi ho to "
                                                  "'ID sahi hai' dabayein." % (cid, hi))
    day = _day_arg(f.get("day"))
    if day is None:
        return _j(ok=False, err="Din sahi chunein — aaj se %d din pehle tak." % SL.LATE_DAYS)
    if f.get("today_pick") and day != SL._today():            # S667: the page said "Aaj" but its day is an old one
        return _j(ok=False, err=("The page was still on %s -- it is on today now. Press Save again." if eng else
                                 "Page abhi tak %s par tha -- ab Aaj par hai. Dobara Save dabayein.") % SL._dmy(day)[:6],
                  state=state(con, SL._today(), SL._who(u)))
    if "today_pick" not in f and day != SL._today():          # S667: a desk opened before this kit -- one F5 makes it the new page
        return _j(ok=False, err=("This page is out of date -- press F5 once, then Save again." if eng else
                                 "Yeh page purana hai -- ek baar F5 dabayein, phir Save karein."))
    if series == "opd" and f.get("auto_id") and cid and day == SL._today():   # S1465: the prefilled ID, taken by Enter -- still the next one?
        nx = _next_id_safe(con)
        if nx is not None and str(nx) != cid:
            return _j(ok=False, err=("ID %s was just used on another screen. The next new ID is %d -- check, then press Enter." if eng else
                                     "ID %s abhi doosri screen par lag gaya. Agla naya ID %d hai -- dekh kar Enter dabayein.") % (cid, nx),
                      state=state(con, day, SL._who(u)))
    later = [it for it in (f.get("items") or []) if isinstance(it, dict) and it.get("balance") and not it.get("free")] if series == "xp" else []   # S1732
    if later and not _bal_role(con, SL._who(u)):
        return _j(ok=False, err="Only Dr Manoj and Shavez can mark a balance.")
    form = {}
    if series == "xp":
        nx = np_ = 0
        for it in (f.get("items") or [])[: SL.MAX_XRAY + SL.MAX_PROC]:
            kind = "xray" if it.get("k") == "xray" else "proc"
            if kind == "xray":
                i, nx = nx, nx + 1
                if i >= SL.MAX_XRAY:
                    return _j(ok=False, err="Ek parchi par %d se zyada X-ray nahi." % SL.MAX_XRAY)
            else:
                i, np_ = np_, np_ + 1
                if i >= SL.MAX_PROC:
                    return _j(ok=False, err="Ek parchi par %d se zyada procedure nahi." % SL.MAX_PROC)
            key = "%s%d" % (kind, i)
            form[key] = str(it.get("id") or "")
            form[key + "_side"] = str(it.get("side") or "")
            if it.get("free"):
                form[key + "_free"] = "1"
            if it.get("disc"):
                form[key + "_disc"] = str(it.get("disc"))
            form[key + "_why"] = str(it.get("why") or "")
    try:
        items = SL.items_from_form(con, form) if series == "xp" else []
        sid, note = SL.log_slip(con, SL._who(u), series, SL._int(f.get("slip_no")), cid, nm, items,
                                confirm_gap=bool(f.get("gap_ok")), day=day)
    except SL.SlipError as ex:
        msg = str(ex)
        return _j(ok=False, err=msg, ask="gap_ok" if "Haan, yahi number" in msg else "")
    bal_w = ""
    if later:                                            # S1732: the slip is saved; its lines to pay later are marked beside it
        try:
            got = _BAL.mark(con, SL._who(u), sid, _BAL.pick_items(con, sid, later))
            bal_w = " · balance %s%s" % (_BAL.rs(sum(x["amount_p"] for x in got)), "" if got[0]["state"] == "open" else " (waiting Dr Manoj's OK)")
        except Exception as ex:                          # noqa: BLE001 -- never lost silently: the slip stands, the mark is said
            bal_w = " · BALANCE NOT MARKED: %s Open the slip's Correct button and tap Pay later." % (
                str(ex) if isinstance(ex, _BAL.BalanceError) else "the system was busy.")
    r = con.execute("SELECT slip_no FROM slip WHERE id=?", (sid,)).fetchone()
    who_ = cid or nm
    p = SL.patient(con, cid) if cid else None
    msg = ("Slip %d saved — %s%s." if eng else "Parchi %d save — %s%s.") % (r["slip_no"], who_, (" · " + p[0]) if p else "")
    return _j(ok=True, msg=msg + bal_w + ((" " + note) if note else ""), id=sid, state=state(con, day, SL._who(u)))


@bp.route("/finance/slips/desk/api/blood", methods=["POST"])
def api_blood():
    """The blood test, with the old page's rule: one per patient per day."""
    u, err = _gate()
    if err:
        return err
    SL = _SL()
    con = _db()
    SL.ensure(con)
    SL.blood_ensure(con)
    f = _body()
    cid = SL._clean_id(f.get("clinic_id"))
    if not cid:
        return _j(ok=False, err="Mareez chunein ya clinic ID likhein.")
    if re.search(r"[A-Za-z]", cid) and not SL.patient(con, cid):        # S840 (A-D55): a typed name never becomes a clinic ID
        return _j(ok=False, err=("A name is not a clinic ID -- pick the patient from the list under the box." if _eng(u) else
                                 "Naam clinic ID nahi hai -- box ke neeche list mein se mareez chunein."))
    day = SL._today()
    lab_key = str(f.get("lab_key") or "")[:80]           # S757 (D875): the slip for a lab report that came with none
    if lab_key:
        try:
            import check_screens                         # noqa: PLC0415
            lab_day = check_screens.lab_slip_day(con, lab_key, cid) if check_screens._lab_ok(con, u) else None
        except Exception:                                # noqa: BLE001
            lab_day = None
        if not lab_day:
            return _j(ok=False, err="Yeh lab report ab list mein nahi hai (shayad ho chuki hai).")
        day = lab_day
    if con.execute("SELECT 1 FROM blood_order WHERE day=? AND clinic_id=? AND state='ok'", (day, cid)).fetchone():
        return _j(ok=False, err="ID %s ka blood test %s pehle se likha hai." % (cid, "us din" if lab_key else "aaj"))
    p = SL.patient(con, cid)
    c = con.execute("INSERT INTO blood_order(day, clinic_id, name_seen, logged_by, logged_at) VALUES (?,?,?,?,?)",
                    (day, cid, p[0] if p else "", SL._who(u), SL._stamp()))
    SL._audit_safe(con, c.lastrowid, "blood_order", None, json.dumps({"cid": cid, "via": "desk", "lab": lab_key} if lab_key
                                                                     else {"cid": cid, "via": "desk"}), SL._who(u))
    con.commit()
    return _j(ok=True, msg="Blood test: %s%s" % (cid, (" · " + p[0]) if p else ""), state=state(con, day, SL._who(u)))


@bp.route("/finance/slips/desk/api/undo", methods=["POST"])
def api_undo():
    """Your own last entry of today, only. A parchi: voided as a same-day correction, with the 'missing' numbers its save
    created and any chhoot it sent for approval. A blood test: voided as the old page does."""
    u, err = _gate()
    if err:
        return err
    SL = _SL()
    con = _db()
    SL.ensure(con)
    SL.blood_ensure(con)
    who = SL._who(u)
    today = SL._today()
    st = state(con, today, who)
    f = _body()
    last = st.get("last")
    if not last or last["kind"] != f.get("kind") or int(last["id"]) != int(f.get("id") or 0):
        return _j(ok=False, err="Sirf aapki aaj ki aakhri entry wapas ho sakti hai.", state=st)
    now = SL._stamp()
    if last["kind"] == "blood":
        con.execute("UPDATE blood_order SET state='void' WHERE id=? AND state='ok'", (last["id"],))
        SL._audit_safe(con, last["id"], "blood_void", None, json.dumps({"via": "desk undo"}), who)
    else:
        s = con.execute("SELECT * FROM slip WHERE id=? AND state='ok'", (last["id"],)).fetchone()
        if s is None:
            return _j(ok=False, err="Parchi pehle hi badal chuki.", state=st)
        no_go = _bal_going(con, who, s["id"])             # S1732
        if no_go:
            con.rollback()
            return _j(ok=False, err=no_go, state=st)
        con.execute("UPDATE slip SET state='void', note=?, updated_by=?, updated_at=? WHERE id=?",
                    ("same-day correction (desk undo)", who, now, s["id"]))
        gaps = con.execute("SELECT id FROM slip WHERE series=? AND state='missing' AND logged_by=? AND logged_at=? AND day=?",
                           (s["series"], s["logged_by"], s["logged_at"], s["day"])).fetchall()
        for g in gaps:
            con.execute("UPDATE slip SET state='void', note='desk undo', updated_by=?, updated_at=? WHERE id=?", (who, now, g["id"]))
        try:
            con.execute("UPDATE slip_adjust SET state='replaced' WHERE slip_id=? AND state='pending'", (s["id"],))
        except Exception:                                # noqa: BLE001 -- no slip_adjust table: nothing to take back
            pass
        SL._audit_safe(con, s["id"], "slip_void", json.dumps({"state": "ok"}),
                       json.dumps({"state": "void", "why": "desk undo", "gaps": len(gaps)}), who)
    con.commit()
    return _j(ok=True, msg="Wapas le liya: %s." % last["label"], state=state(con, today, who))


@bp.route("/finance/slips/desk/api/renumber", methods=["POST"])
def api_renumber():
    """S654 (D789): a saved parchi of the day shown gets a new number. JSON {id, no, why} in; the day's state out."""
    u, err = _gate()
    if err:
        return err
    SL = _SL()
    con = _db()
    SL.ensure(con)
    f = _body()
    who = SL._who(u)
    day = _day_arg(f.get("day"))
    if day is None:
        return _j(ok=False, err="Din sahi chunein.")
    try:
        old, new = SL.renumber_slip(con, who, int(f.get("id") or 0), f.get("no"), f.get("why"))
    except SL.SlipError as ex:
        return _j(ok=False, err=str(ex), state=state(con, day, who))
    except (TypeError, ValueError):
        return _j(ok=False, err="Galat form.")
    return _j(ok=True, msg="Parchi %d ab %d hai." % (old, new), state=state(con, day, who))


@bp.route("/finance/slips/desk/api/void", methods=["POST"])
def api_void():
    """S654 (D789): a saved parchi of the day shown is taken off, with a reason. JSON {id, why} in; the day's state out."""
    u, err = _gate()
    if err:
        return err
    SL = _SL()
    con = _db()
    SL.ensure(con)
    f = _body()
    who = SL._who(u)
    day = _day_arg(f.get("day"))
    if day is None:
        return _j(ok=False, err="Din sahi chunein.")
    try:
        no_go = _bal_going(con, who, int(f.get("id") or 0))   # S1732
        if no_go:
            con.rollback()
            return _j(ok=False, err=no_go, state=state(con, day, who))
        no = SL.void_past_slip(con, who, int(f.get("id") or 0), f.get("why"))
    except SL.SlipError as ex:
        con.rollback()                                   # S1732: a slip that stays keeps its balance
        return _j(ok=False, err=str(ex), state=state(con, day, who))
    except (TypeError, ValueError):
        return _j(ok=False, err="Galat form.")
    return _j(ok=True, msg="Parchi %d hata di." % no, state=state(con, day, who))


# ---------------------------------------------------------------- the page
PAGE = r"""<!doctype html><html lang="__LANG__"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=5">
<title>__TITLE__</title><style>
:root{--ink:#14181c;--mut:#46525b;--line:#9fb0bb;--accent:#14456e;--paper:#fff;--bg:#e4eaee;--entry:#fffbe6;
 --ok:#2c6e2f;--okbg:#dff0d8;--bad:#9c2a20;--badbg:#fadbd8;--warn:#8a5a00;--warnbg:#fdf0d5}
*{box-sizing:border-box}[hidden]{display:none!important}
body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.45 "Segoe UI",system-ui,-apple-system,sans-serif}
.top{position:static;display:flex;flex-wrap:wrap;align-items:center;gap:10px;background:var(--accent);color:#fff;padding:8px 12px}
.top a{color:#fff;text-decoration:none;font-weight:600;border:2px solid #fff;border-radius:8px;padding:8px 12px;min-height:44px;display:inline-flex;align-items:center}
.top h1{font-size:19px;margin:0;flex:1;min-width:140px}
.top select{font-size:16px;min-height:44px;border-radius:8px;border:2px solid #fff;padding:4px 8px}
.top button.undo{background:#fff;color:var(--accent);border:0;border-radius:8px;min-height:44px;padding:6px 14px;font-weight:700;font-size:16px}
main{padding:10px;max-width:1400px;margin:0 auto}
#msg{position:sticky;top:0;z-index:4}
.ok,.bad{padding:10px 14px;margin:0 0 10px;border-radius:8px;font-size:17px}
.ok{background:var(--okbg);border-left:6px solid var(--ok)}.bad{background:var(--badbg);border-left:6px solid var(--bad)}
.box{background:var(--paper);border:2px solid var(--line);border-radius:12px;padding:12px}
.box h2{margin:0 0 8px;font-size:19px;color:var(--accent);display:flex;justify-content:space-between;align-items:baseline;gap:8px}
.box h2 small{font-size:15px;color:#3c464e;font-weight:700}
label.f{display:block;font-size:16px;color:#3c464e;margin:0 0 8px;font-weight:600}
input,select{font:inherit;font-size:19px;min-height:48px;padding:6px 10px;border:2px solid #6b7b86;border-radius:8px;background:var(--entry);width:100%}
input:focus{outline:3px solid #9dc0e0;border-color:var(--accent);background:#fff}
input.no{font-weight:700;color:var(--accent)}
.name{min-height:26px;font-weight:600;font-size:16px;margin:-2px 0 8px}.name.known{color:var(--ok)}.name.new{color:var(--warn)}.name.far{color:var(--bad)}
button{font:inherit;cursor:pointer}
button.go{background:var(--accent);color:#fff;border:0;border-radius:10px;padding:12px;font-size:19px;font-weight:700;width:100%;min-height:52px}
button.go:disabled{opacity:.5}
.chips{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 8px;max-height:156px;overflow:auto}
.chip{border:2px solid var(--line);background:#fff;border-radius:20px;padding:6px 12px;font-size:15px;min-height:42px;color:var(--ink)}
.chip.on{background:var(--accent);border-color:var(--accent);color:#fff;font-weight:700;animation:none}
.chip.fresh{animation:fl 1.6s ease-out}@keyframes fl{0%{background:#ffe9a8}100%{background:#fff}}
.chips:empty::after{content:attr(data-empty);font-size:15px;color:#3c464e}
.who{font-size:16px;color:#3c464e;margin:0 0 8px;font-weight:600}.who b{color:var(--ink)}
.tiles{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:6px;max-height:300px;overflow:auto;margin:0 0 8px}
.tile{display:flex;flex-direction:column;align-items:flex-start;gap:2px;text-align:left;border:2px solid var(--line);border-radius:10px;background:#fff;
 padding:7px 9px;min-height:56px;font-size:14px;color:var(--ink)}
.tile em{font-style:normal;font-weight:700;color:var(--accent);font-size:15px}.tile.proc{border-color:#b9a36a}
.tile:active{background:var(--entry)}
.kinds{display:flex;gap:6px;margin:0 0 6px}.kinds button{flex:1;min-height:42px;border:2px solid var(--accent);background:#fff;color:var(--accent);border-radius:8px;font-weight:600}
.kinds button.on{background:var(--accent);color:#fff}
.sel .it{background:var(--okbg);border:2px solid var(--ok);border-radius:10px;padding:8px;margin:0 0 6px}
.sel .it.dup{background:var(--warnbg);border-color:var(--warn)}
.sel .row1{display:flex;align-items:center;gap:8px}.sel .nm{flex:1;font-weight:600;min-width:0}.sel .pr{font-weight:700;white-space:nowrap}
.sel .x{min-width:44px;min-height:44px;border:2px solid var(--bad);color:var(--bad);background:#fff;border-radius:8px;font-size:18px;font-weight:700}
.sel .sd{display:flex;gap:6px;margin-top:6px}.sel .sd button,.sel .cb{min-height:46px;min-width:60px;font-size:17px;border:2px solid var(--accent);background:#fff;color:var(--accent);border-radius:8px;font-weight:700}
.sel .sd button.on{background:var(--accent);color:#fff}
.sel .ch{display:flex;flex-wrap:wrap;gap:6px;margin-top:6px;align-items:center}.sel .ch input{width:120px;min-height:42px;font-size:17px}
.sel .ch button{min-height:46px;border:2px solid #6b7b86;background:#fff;border-radius:10px;padding:6px 12px;font-size:16px;font-weight:600}.sel .ch button.on{background:var(--warn);border-color:var(--warn);color:#fff}
.dupw{background:var(--warnbg);border-left:6px solid var(--warn);padding:8px 10px;margin:6px 0 0;border-radius:6px;font-weight:600}
.dupw button{margin:6px 8px 0 0;min-height:42px;border-radius:8px;border:2px solid var(--warn);background:#fff;padding:4px 14px;font-weight:700}
.tot{font-size:19px;font-weight:700;color:#fff;background:var(--accent);border-radius:8px;text-align:right;padding:6px 10px;margin:4px 0 8px}
.sel:empty::after{content:attr(data-empty);font-size:15px;color:#3c464e}
.chk{display:flex;align-items:center;gap:8px;font-size:16px;margin:0 0 8px}.chk input{width:24px;height:24px;min-height:0}
.ask{background:var(--warnbg);border-radius:8px;padding:8px;margin:0 0 8px}.ask button{min-height:44px;border-radius:8px;border:2px solid var(--warn);background:#fff;padding:4px 14px;font-weight:700}
.lbx h2{font-size:17px}
.lr{display:flex;gap:8px;padding:6px 0;border-bottom:1px solid #e1e7eb;font-size:15px}.lr:last-child{border-bottom:0}
.lr .n{font-family:ui-monospace,Consolas,monospace;font-weight:700;color:var(--accent);min-width:52px}.lr .t{flex:1;min-width:0}.lr .m{color:#3c464e;font-size:14px;white-space:nowrap}
.miss{background:var(--warnbg);border-radius:8px;padding:6px 10px;margin:0 0 8px;font-size:15px}
.sm{font-size:15px;color:#3c464e}
.fd{display:flex;flex-direction:column;gap:4px;margin:-4px 0 8px}.fd:empty{display:none}.fd button{text-align:left;min-height:44px;border:2px solid var(--accent);background:#fff;color:var(--ink);border-radius:8px;padding:6px 10px;font-size:16px}.fd .fdn{font-size:15px;color:var(--warn);font-weight:600}
.fx{display:block;margin-top:3px}.fxb{min-height:30px;border-radius:7px;border:1px solid var(--line);background:#fff;padding:2px 8px;font-size:13px;margin-left:4px;cursor:pointer}
.fxf{flex-basis:100%;background:var(--warnbg);border-radius:8px;padding:6px 8px;margin-top:6px;font-size:14px;display:flex;flex-wrap:wrap;gap:6px;align-items:center}.fxf input{min-height:36px;font-size:15px;padding:2px 6px;border:1px solid var(--line);border-radius:6px}.fxf button{min-height:36px;border-radius:7px;border:2px solid var(--warn);background:#fff;padding:2px 12px;font-weight:700}.lr{flex-wrap:wrap}
.fxc{min-height:42px;border-radius:9px;border:2px solid var(--accent);background:#fff;color:var(--accent);padding:4px 12px;font-size:15px;font-weight:600;margin-top:3px}
.fxp{flex-basis:100%;background:#f1f6fa;border:2px solid var(--accent);border-radius:10px;padding:8px;margin-top:6px;display:flex;flex-direction:column;gap:7px;min-width:0}
.fxp h3{margin:0;font-size:15px;color:var(--ink)}.fxp .wr{display:flex;flex-wrap:wrap;gap:6px}.fxp .ps{max-height:190px;overflow:auto}
.fxp .pl{min-height:44px;border-radius:22px;padding:4px 12px;font-size:15px;font-weight:600;border:2px solid var(--line);background:#fff;color:var(--ink)}
.fxp .pl.on{background:var(--accent);border-color:var(--accent);color:#fff}
.fxp .li{display:flex;flex-wrap:wrap;align-items:center;gap:6px;background:var(--okbg);border:2px solid var(--ok);border-radius:9px;padding:2px 4px 2px 10px;font-size:15px}
.fxp .li span{flex:1;min-width:90px}.fxp .li{gap:4px}.fxp .li .xx{width:42px;min-height:44px;border:0;background:transparent;color:var(--bad);font-size:24px}
.fxp .li .sd{min-width:38px;min-height:42px;border-radius:8px;border:2px solid var(--accent);background:#fff;color:var(--accent);font-weight:700;font-size:15px}.fxp .li .sd.on{background:var(--accent);color:#fff}
.fxp .ad{min-height:44px;border-radius:9px;padding:4px 10px;font-size:15px;border:2px dashed var(--accent);background:#fff;color:var(--accent);text-align:left}
.fxp .ac{display:flex;flex-wrap:wrap;gap:6px}.fxp .ac button{min-height:46px;border-radius:9px;font-size:15px;font-weight:600;padding:4px 9px;border:2px solid #9aa5b1;background:#fff;color:#3b4a55}
.fxp .ac .sv{flex:1;min-width:70px;font-size:16px;background:var(--accent);border-color:var(--accent);color:#fff;font-weight:700}.fxp .ac .rm{color:var(--bad)}
.balx{min-height:46px;border:2px solid #6b7b86;background:#fff;border-radius:10px;padding:6px 12px;font-size:16px;font-weight:600}.sel .ch button.balx.on{border-color:var(--bad);background:#fde8e6;color:var(--bad)}.lr .bl{color:var(--bad);font-style:italic;font-weight:700}.lr .bl.gn{color:var(--ok)}@media(max-width:760px){#lo .lr .bl{display:block}.fxp .li .ad{padding:4px 8px;font-size:14px}}
.fxp .er{color:var(--bad);font-weight:600;font-size:15px}.fxp .er:empty{display:none}.fxp input{font-size:17px;min-height:46px}
/* ---- S1465: one compact screen on a PC (761px and up); a phone keeps the look above ---- */
.desk{display:flex;flex-direction:column;gap:10px}.c2{display:contents}
#b-opd{order:1}#b-xp{order:2}#b-bl{order:3}#lbo{order:4}#lbx{order:5}#lbb{order:6}
.lh,.ltabs,.stl,.xst{display:none}#opd_id{font-weight:600}
@media(min-width:761px),(min-width:600px) and (any-pointer:coarse){
body{font-size:15px;line-height:1.35}main{max-width:none;padding:8px 10px 10px}#foot,.lr>.t>br,.lr>.m>br{display:none}
#msg{position:fixed;top:64px;right:10px;z-index:30;width:min(620px,92vw)}#msg .ok,#msg .bad{margin:0;font-size:16px;box-shadow:0 4px 18px rgba(20,40,60,.3)}
.top{padding:5px 10px;gap:8px}.top h1{font-size:17px;min-width:0}.top a{min-height:34px;padding:2px 10px;border-width:1px;font-size:14px}
.top select,body .dp-head select{width:auto;min-width:104px;height:34px;min-height:0;border:1px solid #6b7b86;font-size:15px;padding:0 6px}
.top button.undo,body .dp-head .undo{min-height:34px;font-size:14px;padding:0 12px;border:1px solid var(--accent);border-radius:8px;background:#fff;color:var(--accent);font-weight:600}
body .dp-head{margin:8px 10px 0;padding:6px 10px;gap:6px 10px}body .dp-head .dp-sub,body .dp-head .dp-ic{display:none}body .dp-head .dp-ttl{flex:0 0 auto}
body .dp-head #day{margin-right:auto}.dp-head~header.top{display:none}
#s998b{min-height:34px!important;padding:0 12px!important;font-size:14px!important;border-width:1px!important}#s998w{margin:0!important}#s998p{margin:0 0 8px!important}
.box{border:1px solid #b9c6cf;border-radius:10px;padding:10px}.box h2{font-size:16px;margin:0 0 6px}
label.f{font-size:12.5px;margin:0 0 6px}label.f input{margin-top:1px}
input,select{height:36px;min-height:0;font-size:16px;padding:0 8px;border-width:1px}
.name{min-height:19px;font-size:14px;margin:-2px 0 6px}.chk{font-size:14px;margin:0 0 6px}.chk input{width:18px;height:18px}
button.go{min-height:38px;padding:4px 8px;font-size:16px;border-radius:8px}.who{font-size:12.5px;margin:0}
.chips{gap:5px;margin:0 0 6px;max-height:68px}.chip{min-height:30px;padding:0 10px;font-size:13.5px;border-width:1px}.chips:empty::after{font-size:13.5px}
.desk{display:grid;gap:10px;align-items:stretch;grid-template-columns:__C1__px minmax(0,1fr) 272px;grid-template-rows:auto 1fr;grid-template-areas:"oe c2 be" "ol c2 bl"}
.c2{grid-area:c2;display:flex;flex-direction:column;gap:10px;min-width:0}#b-opd{grid-area:oe}#b-bl{grid-area:be}#lbo{grid-area:ol;align-self:start}#lbb{grid-area:bl;align-self:start}
#opdn,#xpn,#bln{display:none}.box{min-width:0}
#b-opd,#b-bl,#b-xp{display:grid;position:relative;column-gap:8px;align-content:start}#b-opd>*,#b-bl>*,#b-xp>*{min-width:0}
#b-opd{grid-template-columns:88px minmax(0,1fr)}#b-opd>*{grid-column:1/-1}#b-opd>.sn{grid-column:1}#b-opd>.ci0{grid-column:2}
.fd{position:absolute;z-index:8;margin:0;top:100%;left:0;right:0;background:#fff;border-radius:8px;box-shadow:0 6px 20px rgba(20,40,60,.3);padding:4px;max-height:260px;overflow:auto}.fd button{min-height:34px;font-size:14px;border-width:1px;padding:2px 8px}.fd .fdn{padding:6px;font-size:13.5px}
#b-opd>.fd{grid-area:2/2/3/3;top:calc(100% - 4px)}
#b-bl{grid-template-columns:minmax(0,1fr) 92px}#b-bl>*{grid-column:1/-1}#b-bl>label.f{grid-area:4/1}#b-bl>.go{grid-area:4/2;align-self:end;margin-bottom:6px;font-size:13.5px;min-height:36px;line-height:1.15}#b-bl>.name{grid-row:5}#b-bl>.fd{grid-area:4/1/5/3;top:calc(100% - 4px)}
#b-xp{grid-template-columns:auto 88px 170px minmax(0,1fr) 280px;grid-template-areas:"h no id nm nm" "w ch ch ch ch" "q q kd kd sd" "ti ti ti ti sd";grid-template-rows:auto auto auto 1fr}
#b-xp>h2{grid-area:h;align-self:end;margin:0 4px 14px 0}#b-xp>.sn{grid-area:no}#b-xp>.who{grid-area:w;max-width:190px;align-self:center;padding-bottom:6px}#b-xp>.chips{grid-area:ch}#b-xp>.ci0{grid-area:id}#b-xp>.fd{grid-area:id;top:calc(100% - 4px);right:-120px}
#b-xp>.name{grid-area:nm;align-self:end;margin:0 0 14px}#b-xp>.xnm{grid-area:nm;align-self:end;margin:0 0 8px}#b-xp .xnm>.name{margin:0 0 2px}#b-xp .xnm>.chk{margin:0}#b-xp>#q{grid-area:q}#b-xp>.kinds{grid-area:kd;margin:0 0 6px}#b-xp>.tiles{grid-area:ti;margin:0}#b-xp>.xs{grid-area:sd}
.kinds button{flex:none;min-height:36px;padding:0 12px;border-width:1px;font-size:14px}
.tiles{grid-template-columns:repeat(auto-fill,minmax(144px,1fr));grid-auto-rows:max-content;gap:5px;align-content:start;max-height:clamp(196px,calc(100vh - 520px),301px)}
.tile{height:100%;flex-direction:row;align-items:center;justify-content:space-between;gap:6px;min-height:44px;padding:3px 7px;font-size:12.5px;line-height:1.15;border-width:1px;border-radius:7px}.tile em{font-size:13px;white-space:nowrap}
.xs{display:flex;flex-direction:column;gap:6px;background:#f1f6fa;border:1px solid #b9c6cf;border-radius:8px;padding:8px}.xst{display:block;margin:0;font-size:14px;color:var(--accent)}
.sel{flex:1;max-height:clamp(170px,calc(100vh - 560px),280px);overflow:auto}.sel:empty::after{font-size:13.5px}.sel .it{border-width:1px;border-radius:7px;padding:3px 4px 5px 8px;margin:0 0 5px;font-size:13.5px}
.sel .x{min-width:28px;min-height:28px;border:0;background:none;font-size:19px}.sel .sd,.sel .ch{display:inline-flex;margin:2px 6px 0 0;gap:4px}.sel .sd button,.sel .cb,.sel .ch button{min-height:28px;min-width:32px;font-size:13.5px;border-width:1px;border-radius:6px;padding:0 8px}.sel .ch input{width:80px;height:28px;min-height:0;font-size:14px}
.dupw{font-size:13.5px;padding:5px 7px;border-left-width:4px}.dupw button{min-height:30px;padding:0 8px;margin:4px 5px 0 0;border-width:1px}.tot{margin:0;background:none;color:var(--ink);padding:0;font-size:17px}.ask{margin:0 0 6px}.ask button{min-height:34px}
.lbx{padding:8px 10px}.lbx h2{font-size:15px;margin:0 0 2px}.lbx h2 small{color:var(--ink)}#lo,#lx,#lb,.lh{overflow:auto;scrollbar-gutter:stable}.lh{overflow:hidden;font-size:12.5px;color:#3c464e;font-weight:600;border-bottom:1px solid #b9c6cf;min-height:24px}
.lr,.lh{display:grid;gap:0 4px;align-items:center}.lr{min-height:32px;padding:0;font-size:14px}.lr>.t,.lr>.m{display:contents}.lr .by{display:none}
.lr .n{min-width:0;font-family:inherit;font-variant-numeric:tabular-nums}.lr .nm1,.lr .it1{overflow:hidden;text-overflow:ellipsis;white-space:nowrap;min-width:0}.lr .it1{color:var(--ink);font-size:14px}.lr .at{font-size:13px;color:#3c464e}.lr .tt{font-weight:700;text-align:right;color:var(--ink);padding-right:8px}.lh .r{text-align:right;padding-right:8px}
.lr>*,.lr>.t>*,.lr>.m>*{grid-row:1}.lr>.fxp,.lr>.fxf{grid-column:1/-1;grid-row:3;margin:2px 0 8px}
.fxc{min-height:28px;border:0;background:none;padding:0;margin:0;font-size:12.5px;text-decoration:underline;text-underline-offset:2px;text-align:left;white-space:nowrap}.fx{grid-column:-2;margin:0}
#lo .lr .bl{grid-column:3/-1;grid-row:2;font-size:12.5px;white-space:nowrap;padding-bottom:3px}#lo .lr,.lho{grid-template-columns:46px 42px minmax(0,1fr) 38px __FX__px}#lb .lr,.lhb{grid-template-columns:52px minmax(0,1fr) 40px}
#lx .lr,.lhx{grid-template-columns:46px 46px minmax(90px,1fr) minmax(0,2fr) 68px 88px 38px __FX__px}
#lx .lr .n{grid-column:1}#lx .lr .ci{grid-column:2}#lx .lr .nm1{grid-column:3}#lx .lr .it1{grid-column:4}#lx .lr .tt{grid-column:5}#lx .lr a.s1236{grid-column:6}#lx .lr .at{grid-column:7}#lx .lr .fxc{grid-column:8}
#lx .lr a.s1236{margin:0!important;padding:3px 6px!important;font-size:12.5px!important;text-align:center;white-space:nowrap;border-radius:6px!important}
.fxp{padding:8px;border-width:1px;font-size:14px}.fxp .pl{min-height:30px;font-size:13.5px;border-width:1px;padding:0 10px}.fxp .ps{max-height:104px}.fxp .ad,.fxp .ac button{min-height:34px;font-size:13.5px;border-width:1px}.fxp .ad{border-style:dashed}.fxp input{height:34px;min-height:0;font-size:15px}.fxp .li{border-width:1px;font-size:14px}.fxp .li .xx{min-height:30px;width:32px;font-size:20px}.fxp .li .sd{min-height:30px;min-width:32px;font-size:13.5px;border-width:1px}
.stl:not([hidden]){display:flex;flex-wrap:wrap;align-items:center;gap:6px 8px;margin:0 0 8px;font-size:14px}.stl>b{color:#3c464e}#stlb{display:contents}
.stl button{height:32px;padding:0 12px;border:1px solid var(--accent);border-radius:16px;background:#fff;color:var(--accent);font-weight:600;font-size:14px}.stl button.rd{border-color:var(--bad);color:var(--bad);font-weight:700}.stl button.am{border-color:#8a5200;color:#6b3f00}.stl button.on{background:var(--accent);border-color:var(--accent);color:#fff}.stl button.rd.on{background:var(--bad);border-color:var(--bad)}
.stl #s1236strip{margin:0!important;font-size:14px}.stl #s1236strip:empty{display:none}
.sbx:not(.so){display:none!important}.sbx{max-height:52vh;overflow:auto;margin:0 0 8px}.sbx .box,.sbx.box{margin:0!important;max-width:none}.sbx .sch{max-width:820px}.sbx button{min-height:34px!important}
}
@media(min-width:761px) and (max-width:1420px),(min-width:600px) and (max-width:1420px) and (any-pointer:coarse){
.desk{grid-template-columns:__C1__px minmax(0,1fr);grid-template-rows:auto auto auto 1fr;grid-template-areas:"oe c2" "be c2" "tb c2" "ls c2"}
.ltabs{grid-area:tb;display:flex;gap:6px}.ltabs button{flex:1;height:34px;border:1px solid var(--accent);border-radius:7px;background:#fff;color:var(--accent);font-weight:700;font-size:14px}.ltabs button.on{background:var(--accent);color:#fff}
#lbo,#lbb{grid-area:ls}.desk.sb #lbo,.desk:not(.sb) #lbb,#lbo h2,#lbb h2{display:none}#b-bl .chips{flex-wrap:nowrap;max-height:none;padding-bottom:4px}#b-bl .chip{flex:none}
#b-xp{grid-template-columns:auto 80px 150px minmax(0,1fr) 250px;grid-template-areas:"h no id nm nm" "w ch ch ch ch" "q q kd kd sd" "ti ti ti ti sd"}.tiles{grid-template-columns:repeat(auto-fill,minmax(132px,1fr))}}
@media(min-width:761px) and (max-width:1240px),(min-width:600px) and (max-width:1240px) and (any-pointer:coarse){
#b-xp{grid-template-columns:80px minmax(0,1fr) auto;grid-template-areas:"h h h" "no id id" "nm nm nm" "w w w" "ch ch ch" "q q kd" "ti ti ti" "sd sd sd";grid-template-rows:none}#b-xp>h2,#b-xp>.name{margin:0 0 6px}#b-xp>.who{max-width:none;padding:0}#b-xp>.xs{margin-top:6px}.tiles{max-height:196px}.sel{max-height:none}
#lx .lr,.lhx{grid-template-columns:46px 46px minmax(0,1fr) 64px 84px 38px __FX__px}.lhx>:nth-child(4){display:none}#lx .lr .it1{grid-column:1/-1;grid-row:2;padding-bottom:3px}#lx .lr .tt{grid-column:4}#lx .lr a.s1236{grid-column:5}#lx .lr .at{grid-column:6}#lx .lr .fxc{grid-column:7}}
@media(min-width:1421px) and (max-width:1600px){#b-xp{grid-template-areas:"h no id nm nm" "w ch ch ch ch" "q kd kd kd sd" "ti ti ti ti sd"}}
/* ---- S1815: an opened Fold (a touch screen 600 to 1100px wide): the PC's two columns at finger size; a PC and a closed phone are untouched ---- */
.fh{display:none}
@media(min-width:600px) and (max-width:1100px) and (any-pointer:coarse){
body{font-size:16px}main{padding:8px}.top{padding:6px 8px;gap:8px;flex-wrap:wrap}.top h1{font-size:17px}
.top a,.top select,body .dp-head select,.top button.undo,body .dp-head .undo,.top #balb,body .dp-head #balb,#chgb{min-height:44px!important;height:auto;font-size:15px!important;border-radius:9px}.top #s998b,#s998b{min-height:44px!important;font-size:15px!important}.top>button,.top>select,body .dp-head>button{margin-top:0!important;margin-bottom:0!important}
.stl button{min-height:44px;height:auto;border-radius:22px;font-size:15px;padding:0 14px}.sbx{max-height:64vh}.sbx button{min-height:44px!important;font-size:15px}.sbx input{min-height:44px;font-size:16px}
.desk{gap:8px;grid-template-columns:minmax(0,45fr) minmax(0,55fr)}.c2{gap:8px}
.box{padding:10px}.box h2{font-size:17px}label.f{font-size:14px}input,select{height:46px;font-size:18px;padding:0 10px}input.no{padding:0 8px}
.name{font-size:15px}.chk{font-size:15px;min-height:44px;margin:0 0 4px}.chk input{width:26px;height:26px;flex:none;margin:0}.who{font-size:14px}button.go{min-height:50px;font-size:17px;border-radius:10px}
.chips{max-height:94px;gap:6px}.chip{min-height:44px;font-size:15px;padding:0 13px}#b-bl .chips{max-height:none}#b-xp .chips:not(:empty){display:grid;grid-auto-flow:column;grid-template-rows:auto auto;justify-content:start;max-height:none;overflow-x:auto;padding-bottom:4px}#b-xp .chip{white-space:nowrap}
.fd button{min-height:46px;font-size:16px}.fd{max-height:300px}.fd .fdn{font-size:15px}
#b-bl{grid-template-columns:minmax(0,1fr)}#b-bl>label.f{grid-area:4/1}#b-bl>.fd{grid-area:4/1}#b-bl>.name{grid-row:5}#b-bl>.go{grid-area:6/1;margin:0;font-size:17px;min-height:50px}
#b-xp{grid-template-columns:88px minmax(0,1fr)}#b-xp,#b-xp>*{min-width:0}
#b-xp{grid-template-areas:"h h" "no id" "nm nm" "w w" "ch ch" "kd kd" "q q" "ti ti" "sd sd"}#b-xp>.fd{right:0}
.kinds button{flex:1;min-height:44px;font-size:15px}#b-xp>#q{margin:0 0 6px}
.tiles{grid-template-columns:repeat(auto-fill,minmax(148px,1fr));gap:6px;max-height:322px}.tile{min-height:58px;font-size:14px;line-height:1.2;padding:4px 8px}.tile em{font-size:14.5px}
.xst{font-size:15px}.sel:empty::after{font-size:15px}.sel .it{font-size:15px;padding:6px 6px 8px 10px}.sel .x{min-width:44px;min-height:44px;font-size:22px}.sel .sd,.sel .ch{display:flex;gap:6px;margin:4px 0 0}.sel .sd button,.sel .cb,.sel .ch button{min-height:44px;min-width:48px;font-size:15px;padding:0 12px}.sel .ch input{width:104px;height:44px;font-size:16px}
.dupw{font-size:15px}.dupw button,.ask button{min-height:44px;font-size:15px;padding:0 12px}.tot{font-size:18px}
.ltabs button{height:46px;font-size:15px}.lh{display:none}.lbx h2{font-size:16px}
#lo .lr,#lx .lr,#lb .lr{min-height:56px;padding:5px 0;font-size:16px;gap:0 8px}#lo .lr{grid-template-columns:auto auto minmax(0,1fr) auto}#lx .lr{grid-template-columns:auto auto minmax(0,1fr) auto auto}#lb .lr{grid-template-columns:auto minmax(0,1fr) auto;min-height:46px}
.lr .ci,.lr .at{font-size:14px;color:#3c464e}#lo .lr .n,#lx .lr .n{grid-column:1;grid-row:1}#lo .lr .nm1,#lx .lr .nm1{grid-column:2/4;grid-row:1;font-weight:600;white-space:normal;line-height:1.25}#lo .lr .ci,#lx .lr .ci{grid-column:2;grid-row:2}#lo .lr .at,#lx .lr .at{grid-column:3;grid-row:2}
#lo .lr .fxc{grid-column:4;grid-row:1/3}#lo .lr .bl{grid-column:2/-1;grid-row:3;font-size:14.5px;white-space:normal}
#lx .lr .tt{grid-column:4;grid-row:1;padding:0}#lx .lr a.s1236{grid-column:4;grid-row:2;display:flex!important;align-items:center;justify-content:center;min-height:40px;font-size:14px!important}#lx .lr .fxc{grid-column:5;grid-row:1/3}#lx .lr .it1{grid-column:2/-1;grid-row:3;white-space:normal;font-size:14.5px;padding:2px 0 0}
.fxc{min-height:44px;border:1px solid var(--accent);border-radius:9px;background:#fff;padding:0 12px;font-size:15px;text-decoration:none;text-align:center}
.lr>.fxp{position:fixed;z-index:40;top:8px;left:0;right:0;margin:0 auto;width:min(640px,calc(100vw - 16px));max-height:calc(100vh - 84px);overflow:auto;padding:12px;gap:9px;border-width:2px;background:#fff;font-size:16px;box-shadow:0 0 0 100vmax rgba(20,40,60,.5)}.lr>.fxp::before{content:"";position:fixed;inset:0;z-index:-1}
.fh{display:flex;align-items:center;justify-content:space-between;gap:10px;position:sticky;top:-12px;z-index:2;background:#fff;margin:-12px 0 0;padding:8px 0;border-bottom:1px solid var(--line)}.fh b{font-size:18px;color:var(--accent);min-width:0}.fh button{flex:none;min-height:46px;padding:0 18px;border:2px solid var(--accent);border-radius:9px;background:#fff;color:var(--accent);font-size:16px;font-weight:700}
.fxp h3{font-size:16px}.fxp .pl{min-height:44px;font-size:15px;padding:0 13px}.fxp .ps{max-height:146px}.fxp .li{font-size:16px;padding:4px 6px 4px 10px;gap:6px}.fxp .ad,.fxp .li .ad,.fxp .ac button{min-height:46px;font-size:15px;padding:4px 12px}.fxp input{height:46px;font-size:17px}.fxp .li .xx{min-height:44px;width:44px;font-size:24px}.fxp .li .sd{min-height:44px;min-width:46px;font-size:16px}.fxp .ac .sv{font-size:17px}
.fxf{font-size:15px}.fxf input,.fxf button{min-height:44px;font-size:16px}
}
@media(min-width:600px) and (max-width:799px) and (any-pointer:coarse){.top h1{display:none}.top{gap:6px}.top>a,.top>select,.top>button,.top #s998b,.top #balb,.top #chgb{padding:0 8px!important;font-size:14px!important}#lx .lr .fxc{grid-row:1}#lx .lr a.s1236{grid-column:3/-1;justify-self:end;margin:3px 0 0!important}#lx .lr .ci,#lx .lr .at{white-space:nowrap}.lr .fxc{padding:0 8px;font-size:14px}}
@media(min-width:800px) and (max-width:1100px) and (any-pointer:coarse){#b-xp{grid-template-columns:88px minmax(0,1fr) auto;grid-template-areas:"h h h" "no id id" "nm nm nm" "w w w" "ch ch ch" "q q kd" "ti ti ti" "sd sd sd"}.kinds button{flex:none;padding:0 14px}}
</style></head><body>
<header class="top"><a href="/finance/slips" id="back">&larr; Menu</a><h1 id="ttl">Parchi desk</h1>
<select id="day" aria-label="day"></select><button class="undo" id="undo" hidden></button></header>
<main><div id="msg" aria-live="polite"></div><div class="stl" id="stl" hidden><b data-t="settle">To settle</b><span id="stlb"></span></div><div id="missing"></div>
<div class="desk" id="desk">
 <section class="box" id="b-opd"><h2><span data-t="opd">OPD parchi</span><small id="opdn"></small></h2>
  <label class="f sn"><span data-t="no">Parchi no.</span><input id="opd_no" class="no" inputmode="numeric" autocomplete="off"></label>
  <label class="f ci0"><span data-t="cid">Clinic ID</span><input id="opd_id" inputmode="text" autocomplete="off"></label><div class="fd" id="opd_fd"></div>
  <div class="name" id="opd_name"></div>
  <label class="chk"><input type="checkbox" id="opd_noid"> <span data-t="noid">ID nahi hai — naam likhein</span></label>
  <label class="f" id="opd_nmw" hidden><span data-t="nm">Naam</span><input id="opd_nm" autocomplete="off" maxlength="60"></label>
  <div id="opd_ask"></div>
  <button class="go" id="opd_go" data-t="save_opd">Save (Enter)</button>
 </section>
 <div class="c2"><section class="box" id="b-xp"><h2><span data-t="xp">X-ray / Proc parchi</span><small id="xpn"></small></h2>
  <label class="f sn"><span data-t="no">Parchi no.</span><input id="xp_no" class="no" inputmode="numeric" autocomplete="off"></label>
  <div class="who" data-t="pick_pat">Mareez chunein (aaj ke OPD):</div>
  <div class="chips" id="xp_chips" data-empty=""></div>
  <label class="f ci0"><span data-t="or_id">ya clinic ID</span><input id="xp_id" inputmode="text" autocomplete="off"></label><label class="f ci0" id="xp_nmw" hidden><span data-t="nm">Naam</span><input id="xp_nm" autocomplete="off" maxlength="60"></label><div class="fd" id="xp_fd"></div>
  <div class="xnm"><div class="name" id="xp_name"></div><label class="chk"><input type="checkbox" id="xp_noid"> <span data-t="noid">ID nahi hai — naam likhein</span></label></div>
  <div class="kinds"><button data-k="all" class="on" data-t="all">Sab</button><button data-k="xray">X-ray</button><button data-k="proc" data-t="proc">Procedure</button></div>
  <input id="q" autocomplete="off" placeholder="khojein: knee, slab, ILI…">
  <div class="tiles" id="tiles"></div>
  <div class="xs"><h4 class="xst" data-t="onslip">On this slip</h4>
  <div class="sel" id="sel" data-empty=""></div>
  <div class="tot" id="tot" hidden></div>
  <div id="xp_ask"></div>
  <button class="go" id="xp_go" data-t="save_xp">Save X-ray / Proc</button></div>
 </section>
 <section class="box lbx" id="lbx"><h2><span data-t="l_xp">X-ray / Proc</span><small id="lx_n"></small></h2><div class="lh lhx"><span data-t="h_no"></span><span>ID</span><span data-t="nm"></span><span data-t="h_done"></span><span class="r" data-t="h_tot"></span><span></span><span data-t="h_at"></span><span></span></div><div id="lx"></div></section></div>
 <section class="box" id="b-bl"><h2><span data-t="blood">Blood test</span><small id="bln"></small></h2>
  <div class="who" data-t="pick_pat">Mareez chunein (aaj ke OPD):</div>
  <div class="chips" id="bl_chips" data-empty=""></div>
  <label class="f"><span data-t="or_id">ya clinic ID</span><input id="bl_id" inputmode="text" autocomplete="off"></label><div class="fd" id="bl_fd"></div>
  <div class="name" id="bl_name"></div>
  <button class="go" id="bl_go" data-t="save_bl">Save blood test</button>
 </section>
 <div class="ltabs"><button type="button" id="lt_o" class="on"></button><button type="button" id="lt_b"></button></div>
 <section class="box lbx" id="lbo"><h2><span data-t="l_opd">OPD</span><small id="lo_n"></small></h2><div class="lh lho"><span data-t="h_no"></span><span>ID</span><span data-t="nm"></span><span data-t="h_at"></span><span></span></div><div id="lo"></div></section>
 <section class="box lbx" id="lbb"><h2><span data-t="l_bl">Blood test</span><small id="lb_n"></small></h2><div class="lh lhb"><span>ID</span><span data-t="nm"></span><span data-t="h_at"></span></div><div id="lb"></div></section>
</div>
<p class="sm" id="foot"></p>
</main>
<script>
(function(){
var B=__BOOT__;var S=B.state,EN=B.eng;
var T={opd:["OPD parchi","OPD slip"],no:["Parchi no.","Slip no."],cid:["Clinic ID ya naam","Clinic ID or name"],noid:["ID nahi hai — naam likhein","No clinic ID — write the name"],
nm:["Naam","Name"],save_opd:["Save (Enter)","Save (Enter)"],xp:["X-ray / Proc parchi","X-ray / Procedure slip"],pick_pat:["Mareez chunein (aaj ke OPD):","Tap the patient (today's OPD):"],
or_id:["ya clinic ID / naam","or the clinic ID / name"],all:["Sab","All"],proc:["Procedure","Procedure"],save_xp:["Save X-ray / Proc","Save X-ray / Procedure"],blood:["Blood test","Blood test"],
save_bl:["Save blood test","Save blood test"],l_opd:["OPD","OPD slips"],l_xp:["X-ray / Proc","X-ray / Procedure slips"],l_bl:["Blood test","Blood tests"],settle:["Baaki hai","To settle"],onslip:["Is parchi par","On this slip"],h_no:["No.","No."],h_done:["Kya hua","What was done"],h_tot:["Kul","Total"],h_at:["Time","Time"]};
function t(k){return (T[k]||[k,k])[EN?1:0];}
var W={nextid:["Naya mareez: agla naya ID. Enter se save.","New patient: the next new ID. Enter saves it."],b_sch:["Galat mareez ki parchi","Wrong patient on a slip"],b_960:["Docterz check","Docterz check"],b_bal:["Balances","Balances"],b_dsc:["Chhoot manzoori","Discounts"],dwait:["manzoori baaki","waiting OK"],dno:["na-manzoor","refused"],dhead:["Chhoot","Discount"],dopd:["OPD fees","Consultation"],dsend:["Likho","Save"],dtoff:["Chhoot hatao","Take off"],dsure:["Pakka? Hatao","Sure? Take off"],dsir:["tak aap khud; usse upar Sir ki manzoori","yourself; above it, Dr Manoj's OK"],b_xns:["X-ray photo, parchi nahi","X-ray photo, no slip"],
b_844:["Clinic ID ki jagah naam","Name in place of ID"],b_840:["X-ray, pichhle 7 din","X-rays, last 7 days"],b_mis:["Chhoote number","Skipped numbers"],t_opd:["Aaj ke OPD","OPD slips"],t_bl:["Blood test","Blood tests"],
known:["purana mareez","known patient"],newp:["naya mareez — naam raat ko Docterz se","new patient — the name comes from Docterz tonight"],
far:["ID bahut aage hai — dobara dekhein","this ID is far ahead — check it"],unknown:["yeh ID master mein nahi","this ID is not in the master"],
none:["abhi koi nahi","none yet"],nochips:["aaj abhi koi OPD parchi nahi","no OPD slip yet today"],nosel:["tile dabakar X-ray / procedure chunein","tap a tile to add an X-ray or procedure"],
dup:["is parchi par do baar hai.","is on this slip twice."],keep:["Dono rakhein","Keep both"],rem:["Yeh wali hatao","Remove this one"],rep_side:["Yeh line do baar hai — dono taraf ka %s hua?","This line is here twice — was the %s done on both sides?"],rep_lr:["Haan — Left + Right","Yes — Left + Right"],rep_one:["Ek hi tha — doosri hatao","Only one — remove the second"],rep_two_q:["Yeh line do baar hai — do baar hua?","This line is here twice — was it done twice?"],rep_two:["Haan — do baar","Yes — twice"],rep_help:["Haan dabane par parchi par likha jaayega: ","Yes will write on the slip: "],save_wait:["Save (pehle upar jawab dein)","Save (answer above first)"],rep_same:["Ek hi taraf — do baar","Same side — twice"],tot:["Kul ","Total "],
chhoot:["Chhoot","Discount"],free:["Free","Free"],why:["wajah:","reason:"],undo:["Wapas: ","Undo: "],idok:["ID sahi hai","The ID is right"],
gapok:["Haan, yahi number","Yes, this number"],renum:["No.","No."],hatao:["Hatao","Remove"],newno:["Naya number","New number"],fixwhy:["wajah (zaroori)","reason (required)"],theek:["Theek","OK"],fixb:["Theek karein","Correct"],fixc:["Band karein","Close"],whose:["Parchi kis ki hai?","Whose slip is it?"],what:["Kya hua tha?","What was done?"],
another:["Koi aur…","Another…"],srch:["Khojein…","Search…"],fsave:["Save","Save"],fno:["Parchi no.","Slip no."],frem:["Parchi hatao","Remove slip"],idnm:["clinic ID ya naam","clinic ID or name"],yesdup:["Haan, Save karein","Yes, save it"],rehne:["Rehne do","Cancel"],miss:["Chhoote number (Aaj ki list mein batayein): ","Skipped numbers (answer them in today's list): "],
byname:["naam se — neeche list mein se mareez chunein","by name — pick the patient from the list below"],pickl:["Naam clinic ID nahi hai — box ke neeche list mein se mareez chunein","A name is not a clinic ID — pick the patient from the list under the box"],nof:["is naam se koi nahi mila — poora naam ya clinic ID likhein","no match — type the full name or the clinic ID"],xp_nm_need:["ID nahi hai — mareez ka naam likhein","No clinic ID — write the patient's name"],came:["aaj/kal aaya","came that day"],saving:["Save ho raha hai…","Saving…"],side:["side:","side:"],foot:["Paid / Done ki tick ab nahi: paise raat ko Docterz se aate hain, bill hua to kaam hua. Purane page menu mein hain.","No Paid / Done ticks: payment comes from Docterz at night, and billed means done. The old pages stay in the menu."]};
function w(k){return (W[k]||[k,k])[EN?1:0];}
document.querySelectorAll('[data-t]').forEach(function(e){e.textContent=t(e.getAttribute('data-t'));});
document.getElementById('xp_chips').setAttribute('data-empty',w('nochips'));document.getElementById('bl_chips').setAttribute('data-empty',w('nochips'));
document.getElementById('sel').setAttribute('data-empty',w('nosel'));document.getElementById('foot').textContent=w('foot');
if(EN){document.getElementById('q').placeholder='search: knee, slab, ILI…';}
function $(i){return document.getElementById(i);}
function esc(s){return String(s==null?'':s).replace(/[&<>"]/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c];});}
function rs(p){return '₹'+Math.round((p||0)/100).toLocaleString('en-IN');}
var day=S.day;var onToday=(S.day===S.today);   /* S667: on "Aaj", the desk follows the real day */
var ds=$('day');B.days.forEach(function(d){var o=document.createElement('option');o.value=d[0];o.textContent=d[1];if(d[0]===day)o.selected=true;ds.appendChild(o);});
function fillDays(today){var n=B.days.length;ds.innerHTML='';var t=new Date(today+'T12:00:00');
 for(var i=0;i<n;i++){var d=new Date(t.getTime()-i*864e5);var iso=d.getFullYear()+'-'+('0'+(d.getMonth()+1)).slice(-2)+'-'+('0'+d.getDate()).slice(-2);
  var o=document.createElement('option');o.value=iso;o.textContent=i===0?(EN?'Today':'Aaj'):(i===1?(EN?'Yesterday':'Kal'):(iso.slice(8,10)+'-'+['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][d.getMonth()]));
  if(iso===day)o.selected=true;ds.appendChild(o);}}
function fixClose(){document.querySelectorAll('.fxp,.fxf').forEach(function(e){e.remove();});}
ds.addEventListener('change',function(){fixClose();day=ds.value;onToday=(ds.selectedIndex===0);refresh(true);});
function msg(ok,text){var m=$('msg');m.innerHTML='<div class="'+(ok?'ok':'bad')+'">'+esc(text)+'</div>';clearTimeout(msg._t);msg._t=setTimeout(function(){m.innerHTML='';},ok?6000:15000);}
function api(path,body){var o=body?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body),credentials:'same-origin'}:{credentials:'same-origin'};
 return fetch(path,o).then(function(r){return r.json().catch(function(){return {ok:false,err:'HTTP '+r.status};});}).catch(function(e){return {ok:false,err:String(e)};});}
// ---------------- the day's state
var seenOpd={};var first=true;
function draw(st){if(onToday&&st.today&&st.today>day){day=st.today;fillDays(st.today);if(st.day!==st.today){refresh(true);return;}}
 S=st;var opdTouched=document.activeElement===$('opd_no');
 var oldDay=(st.day!==st.today);   /* S912: an old day's number is that day's paper, never today's next */
 if(!$('opd_no')._typed)$('opd_no').value=oldDay?'':(st.nx_opd||'');if(!$('xp_no')._typed)$('xp_no').value=oldDay?'':(st.nx_xp||'');
 $('opd_no').placeholder=$('xp_no').placeholder=oldDay?(EN?'that day slip no.':'us din ka number'):'';
 $('opdn').textContent=(EN?'next ':'agla ')+(st.nx_opd||'—');$('xpn').textContent=(EN?'next ':'agla ')+(st.nx_xp||'—');
 var got={};st.blood.forEach(function(b){got[b.cid]=1;});
 var ids=[],seen={};st.opd.slice().reverse().forEach(function(o){if(o.cid&&!seen[o.cid]){seen[o.cid]=1;ids.push(o);}});
 function chips(el,which){el.innerHTML='';ids.forEach(function(o){if(which==='bl'&&got[o.cid])return;var b=document.createElement('button');b.type='button';b.className='chip'+(!first&&!seenOpd[o.cid]?' fresh':'')+(pick[which]===o.cid?' on':'');
  b.textContent=(pick[which]===o.cid?'\u2713 ':'')+o.cid+(o.name?' · '+o.name:(o.new?(EN?' · new':' · naya'):''));b.addEventListener('click',function(){setPick(which,o.cid,o.name);});el.appendChild(b);});}
 chips($('xp_chips'),'xp');chips($('bl_chips'),'bl');
 ids.forEach(function(o){seenOpd[o.cid]=1;});first=false;
 var held=!!document.querySelector('.fxp,.fxf');   /* S1438: an open form is never wiped by the refresh */
 function rows(el,arr,fn,n){if(held&&el!==$('lb'))return;el.innerHTML=arr.length?arr.slice().reverse().map(fn).join(''):'<p class="sm">'+w('none')+'</p>';$(n).textContent=arr.length;}
 function fx(o){if(B.fix)return '<br><button type="button" class="fxc" data-id="'+o.id+'">'+w('fixb')+'</button>';return '<span class="fx"><button type="button" class="fxb" data-fx="renum" data-id="'+o.id+'" data-no="'+o.no+'">'+w('renum')+'</button><button type="button" class="fxb" data-fx="hatao" data-id="'+o.id+'" data-no="'+o.no+'">'+w('hatao')+'</button></span>';}
 function tip(o){return esc((o.name?o.name+' · ':'')+(EN?'entered by ':'likha: ')+(o.by||'')+' '+(o.at||''));}
 function dw(st1,a,opd){if(!st1||(!opd&&(st1==='approved'||st1==='cash')))return '';return ' <span class="bl'+(st1==='approved'||st1==='cash'?' gn':'')+'">'+(st1==='cash'?(EN?'cash back ':'cash wapas '):w('chhoot').toLowerCase()+' ')+rs(a)+(st1==='pending'?' · '+w('dwait'):(st1==='rejected'?' '+w('dno'):''))+'</span>';}   /* S1814 */
 rows($('lo'),st.opd,function(o){return '<div class="lr" data-sid="'+o.id+'" title="'+tip(o)+'"><span class="n">'+o.no+'</span><span class="t"><span class="ci">'+esc(o.cid||'')+'</span> <span class="nm1">'+esc(o.name||'')+(o.new?' <b>'+(EN?'new':'naya')+'</b>':'')+'</span>'+dw(o.ds,o.da,true)+'</span><span class="m"><span class="by">'+esc(o.by)+'</span> <span class="at">'+esc(o.at)+'</span>'+fx(o)+'</span></div>';},'lo_n');
 rows($('lx'),st.xp,function(o){var what=o.items.map(function(i){return esc(i.n+(i.side?' '+i.side:''))+(i.d?' ('+(i.ds==='cash'?(EN?'cash back':'cash wapas'):w('chhoot').toLowerCase())+' '+rs(i.d)+(i.ds==='pending'?' · '+w('dwait'):'')+')':(i.ds==='rejected'?' ('+w('chhoot').toLowerCase()+' '+rs(i.da)+' '+w('dno')+')':''));}).join(' · ');
  var bw=o.bal&&o.bal.w?'<span class="bl'+(o.bal.st==='paid'||o.bal.st==='forgiven'?' gn':'')+'">'+esc(o.bal.w)+'</span> · ':'';   /* S1732 */
  return '<div class="lr" data-sid="'+o.id+'" title="'+tip(o)+'"><span class="n">'+o.no+'</span><span class="t"><span class="ci">'+esc(o.cid||'')+'</span> <span class="nm1">'+esc(o.name||'')+'</span><br><span class="sm it1" title="'+(o.bal?esc(o.bal.w)+' · ':'')+what+'">'+bw+what+'</span></span><span class="m"><span class="tt">'+rs(o.total)+'</span><br><span class="by">'+esc(o.by)+'</span> <span class="at">'+esc(o.at)+'</span>'+fx(o)+'</span></div>';},'lx_n');
 /* S654 (D789): No. / Hatao on a saved parchi of the day shown -- a small form in the row, Theek sends it */
 if(!held)document.querySelectorAll('.fxc').forEach(function(b){b.addEventListener('click',function(){fixOpen(Number(b.getAttribute('data-id')));});});
 if(!held)document.querySelectorAll('.fxb').forEach(function(b){b.addEventListener('click',function(){var row=b.closest('.lr');if(!row||row.querySelector('.fxf'))return;
  var kind=b.getAttribute('data-fx'),id=b.getAttribute('data-id'),no=b.getAttribute('data-no');var f=document.createElement('div');f.className='fxf';
  f.innerHTML=(kind==='renum'?'<label>'+w('newno')+' <input class="fxno" inputmode="numeric" value="'+esc(no)+'" style="width:6em"></label> ':'')+'<label>'+w('fixwhy')+' <input class="fxwhy" maxlength="120" style="width:12em"></label> <button type="button" class="fxok">'+w('theek')+'</button> <button type="button" class="fxno2">'+w('rehne')+'</button>';
  row.appendChild(f);(f.querySelector('.fxno')||f.querySelector('.fxwhy')).focus();
  f.querySelector('.fxno2').addEventListener('click',function(){f.remove();draw(S);});
  f.querySelector('.fxok').addEventListener('click',function(){var body={id:Number(id),day:day,why:f.querySelector('.fxwhy').value.trim()};if(kind==='renum')body.no=f.querySelector('.fxno').value.trim();
   f.querySelector('.fxok').disabled=true;api(kind==='renum'?'/finance/slips/desk/api/renumber':'/finance/slips/desk/api/void',body).then(function(r){msg(!!r.ok,r.ok?r.msg:r.err);if(r.ok)f.remove();if(r.state)draw(r.state);if(!r.ok)f.querySelector('.fxok').disabled=false;});});
 });});
 rows($('lb'),st.blood,function(o){return '<div class="lr" title="'+tip(o)+'"><span class="n">'+esc(o.cid)+'</span><span class="t"><span class="nm1">'+esc(o.name||'')+'</span></span><span class="m"><span class="by">'+esc(o.by)+'</span> <span class="at">'+esc(o.at)+'</span></span></div>';},'lb_n');
 $('lt_o').textContent=w('t_opd')+' '+st.opd.length;$('lt_b').textContent=w('t_bl')+' '+st.blood.length;
 $('missing').innerHTML=st.missing.length?'<div class="miss">'+w('miss')+st.missing.slice(0,6).map(function(m){return (m.series==='opd'?'OPD ':'XP ')+m.no;}).join(', ')+(st.missing.length>6?' +'+(st.missing.length-6):'')+' — <a href="/finance/slips?s=list">'+(EN?"today's list":'Aaj ki list')+'</a></div>':'';
 var u=$('undo');if(st.last&&st.day===st.today){u.hidden=false;u.textContent=w('undo')+st.last.label;}else{u.hidden=true;}
 $('bl_go').disabled=(day!==st.today);
 if(window.BAL)BAL.sum(st.bal);   /* S1732 */
 if(window.DSC)DSC.sum(st.dsc);   /* S1814 */
 pre();later();if(st.tv&&st.tv!==B.tv)newTiles();   /* S1465 */
}
var tvBusy=false;
function newTiles(){if(tvBusy)return;tvBusy=true;return api('/finance/slips/desk/api/tiles').then(function(r){tvBusy=false;if(!r.ok)return;B.tiles=r.tiles;B.tv=r.tv;
 sel.forEach(function(x){B.tiles.forEach(function(y){if(y.id===x.id){x.n=y.n;x.p=y.p;x.ask=!!y.s;}});});drawTiles();drawSel();});}
function refresh(force){return api('/finance/slips/desk/api/state?day='+encodeURIComponent(day)).then(function(r){if(r.ok)draw(r.state);});}
setInterval(function(){if(!document.hidden)refresh();},(B.poll||8)*1000);
document.addEventListener('visibilitychange',function(){if(!document.hidden)refresh();});
// ---------------- the patient lookups
var pick={xp:'',bl:''};
function look(inp,out,cb){var v=inp.value.trim();if(!v){out.textContent='';out.className='name';cb&&cb(null);return;}
 if(/[A-Za-z]/.test(v)&&!SELV[v]){out.textContent=w('byname');out.className='name new';cb&&cb(null);return;}   /* S840: a name -- the list below, never /api/patient */
 api('/finance/slips/desk/api/patient?id='+encodeURIComponent(v)+'&day='+encodeURIComponent(day)).then(function(r){if(inp.value.trim()!==v)return;
  if(!r.ok){out.textContent='';out.className='name';cb&&cb(null);return;}
  if(r.known){out.textContent=r.name+' — '+w('known')+(r.new?' ('+(EN?'new ID':'naya ID')+')':'');out.className='name known';}
  else if(r.far){out.textContent=w('far');out.className='name far';}
  else if(r.new){out.textContent=w('newp');out.className='name new';}else{out.textContent=w('unknown');out.className='name new';}
  if(r.old&&r.old.length){var K={opd:'OPD',xray:'X-ray',proc:'procedure'},o=r.old[0],dd=o.day.slice(8,10)+'/'+o.day.slice(5,7);   /* S846 */
   out.textContent+=' — '+(EN?'earlier slip ('+dd+' · '+(K[o.kind]||o.kind)+') is not in Docterz — enter this visit in Docterz today'
    :'pichhli parchi ('+dd+' · '+(K[o.kind]||o.kind)+') Docterz mein nahi thi — aaj ki visit Docterz mein zaroor darj karein');out.className='name far';}
  cb&&cb(r);});}
function deb(fn){var h;return function(){clearTimeout(h);h=setTimeout(fn,250);};}
/* S840 (A-D55): a NAME typed in a clinic-ID box -- the list under it; a name is never saved as a clinic ID */
function idOnly(v){return /[A-Za-z]/.test(v)&&!SELV[v]?'':v;}
var FD={opd:[],xp:[],bl:[]},SELV={};   /* SELV: IDs picked from the server's own list (a master ID may hold a letter) */
function fdHide(wh){var el=$(wh+'_fd');if(el)el.innerHTML='';}
function fdClose(wh){fdHide(wh);FD[wh]=[];}
function fdShow(wh){var el=$(wh+'_fd');el.innerHTML='';
 if(!FD[wh].length){el.innerHTML='<div class="fdn">'+esc(w('nof'))+'</div>';return;}
 FD[wh].forEach(function(p){var b=document.createElement('button');b.type='button';
  b.textContent=p.id+' · '+p.name+(p.m4?' · …'+p.m4:'')+(p.came?' · '+w('came'):'');
  b.addEventListener('mousedown',function(e){e.preventDefault();});b.addEventListener('click',function(){fdPick(wh,p);});el.appendChild(b);});}
function fdPick(wh,p){fdClose(wh);SELV[p.id]=1;var inp=$(wh+'_id');inp.value=p.id;inp._auto='';inp._typed=true;if(wh==='opd'){look(inp,$('opd_name'));}else{setPick(wh,p.id,p.name);}inp.focus();}
function finder(wh){var inp=$(wh+'_id');
 var go=deb(function(){var v=inp.value.trim();if(!/[A-Za-z]/.test(v)||v.length<3||SELV[v]){fdClose(wh);return;}
  api('/finance/slips/desk/api/find?q='+encodeURIComponent(v)+'&day='+encodeURIComponent(day)).then(function(r){if(inp.value.trim()!==v)return;
   FD[wh]=(r&&r.ok&&r.pats)||[];fdShow(wh);});});
 inp.addEventListener('input',function(){FD[wh]=[];go();});   /* a changed box never keeps the old list's answer */
 inp.addEventListener('keydown',function(e){if(e.key==='Escape')fdClose(wh);});
 inp.addEventListener('blur',function(){setTimeout(function(){fdHide(wh);},250);});}
function idFor(wh){var v=$(wh+'_id').value.trim();if(!/[A-Za-z]/.test(v)||SELV[v])return v;
 var L=FD[wh]||[];if(L.length===1){fdPick(wh,L[0]);return null;}   /* the one match is picked; the next Save saves it */
 if(L.length)fdShow(wh);msg(false,w('pickl'));return null;}
$('opd_id').addEventListener('input',deb(function(){look($('opd_id'),$('opd_name'));}));
['opd_id','opd_no','opd_nm'].forEach(function(i){$(i).addEventListener('input',function(){$('opd_ask').innerHTML='';});});
['xp_id','xp_no'].forEach(function(i){$(i).addEventListener('input',function(){$('xp_ask').innerHTML='';});});
$('xp_id').addEventListener('input',deb(function(){pick.xp=idOnly($('xp_id').value.trim());draw(S);look($('xp_id'),$('xp_name'));}));
$('bl_id').addEventListener('input',deb(function(){pick.bl=idOnly($('bl_id').value.trim());draw(S);look($('bl_id'),$('bl_name'));}));
function setPick(which,cid,name){if(which==='xp'&&$('xp_noid').checked)xpNoid(false);pick[which]=cid;var inp=$(which+'_id');inp.value=cid;look(inp,$(which+'_name'));draw(S);}
['opd_no','xp_no'].forEach(function(i){$(i).addEventListener('input',function(){$(i)._typed=true;});});
/* S1600 (his 17:45 24-Dec): a walk-in X-ray / procedure patient not in Docterz -- the OPD box's tick, on the X-ray box too */
function xpNoid(on){$('xp_noid').checked=on;$('xp_nmw').hidden=!on;$('xp_id').disabled=on;$('xp_id').parentNode.hidden=on;
 if(on){$('xp_id').value='';pick.xp='';$('xp_name').textContent='';fdClose('xp');draw(S);$('xp_nm').focus();}else{$('xp_nm').value='';}}
$('xp_noid').addEventListener('change',function(){xpNoid($('xp_noid').checked);});
$('xp_nm').addEventListener('input',function(){$('xp_ask').innerHTML='';});
$('xp_nm').addEventListener('keydown',function(e){if(e.key==='Enter'){e.preventDefault();saveXp();}});
$('opd_noid').addEventListener('change',function(){var on=$('opd_noid').checked;$('opd_nmw').hidden=!on;$('opd_id').disabled=on;
 var e=$('opd_id');if(on){if(e._auto){e.value='';e._auto='';$('opd_name').textContent='';}$('opd_nm').focus();}else{if(!e.value)e._typed=false;pre();}});
// ---------------- S1465 (his 13:4x, 18-Dec): the OPD clinic-ID box holds the next new ID; Enter takes it, a click selects it so typing replaces it
var savedAt=0;
function preSay(){var o=$('opd_name');o.textContent=w('nextid');o.className='name new';}
function pre(){var e=$('opd_id');if($('opd_noid').checked)return;
 if(!(onToday&&S.day===S.today&&S.nx_id)){if(e._auto){e.value='';e._auto='';$('opd_name').textContent='';}return;}
 if(!e._auto&&(e.value||e._typed))return;
 var v=String(S.nx_id);if(e.value!==v||!e._auto){e.value=v;e._auto=v;preSay();if(document.activeElement===e)e.select();}}
(function(){var e=$('opd_id');e.addEventListener('input',function(){e._auto='';e._typed=true;});
 e.addEventListener('focus',function(){if(e._auto)e.select();});e.addEventListener('click',function(){if(e._auto)e.select();});
 e.addEventListener('mousedown',function(v){if(e._auto&&document.activeElement===e){v.preventDefault();e.select();}});   /* a click on selected text would unselect it after */
 e.addEventListener('blur',function(){if(!e.value.trim()){e._typed=false;setTimeout(function(){if(document.activeElement!==e)pre();},300);}});})();
// ---------------- OPD: Enter saves
function saveOpd(extra){if($('opd_go').disabled)return;var cidv=$('opd_noid').checked?$('opd_id').value.trim():idFor('opd');if(cidv===null)return;
 var b={series:'opd',slip_no:$('opd_no').value.trim(),clinic_id:cidv,day:day,today_pick:onToday,
  noid:$('opd_noid').checked,no_id_name:$('opd_nm').value.trim()};if($('opd_id')._auto&&!b.noid)b.auto_id=true;for(var k in (extra||{}))b[k]=extra[k];
 $('opd_go').disabled=true;api('/finance/slips/desk/api/save',b).then(function(r){$('opd_go').disabled=false;
  if(r.ok){savedAt=Date.now();fdClose('opd');msg(true,r.msg);$('opd_id').value='';$('opd_id')._auto='';$('opd_id')._typed=false;$('opd_name').textContent='';$('opd_nm').value='';$('opd_noid').checked=false;$('opd_nmw').hidden=true;$('opd_id').disabled=false;
   $('opd_no')._typed=false;$('opd_ask').innerHTML='';draw(r.state);$('opd_id').focus();}
  else{msg(false,r.err);if(r.state)draw(r.state);askFor('opd_ask',r.ask,function(f){var e={};e[f]=true;saveOpd(Object.assign({},extra||{},e));});}});}
function askFor(el,ask,go){var a=$(el);a.innerHTML='';if(!ask)return;var lbl=ask==='id_ok'?w('idok'):w('gapok');
 a.innerHTML='<div class="ask"><button type="button">'+esc(lbl)+'</button></div>';a.querySelector('button').addEventListener('click',function(){go(ask);});}
$('opd_go').addEventListener('click',function(){saveOpd();});
['opd_id','opd_nm','opd_no'].forEach(function(i){$(i).addEventListener('keydown',function(e){if(e.key==='Enter'){e.preventDefault();if(i==='opd_no'){$('opd_id').focus();return;}if(i==='opd_id'&&$('opd_id')._auto&&(e.repeat||Date.now()-savedAt<1000))return;saveOpd();}});});
// ---------------- X-ray / Proc: tiles, side, chhoot, the duplicate warning
var kind='all',sel=[];
document.querySelectorAll('.kinds button').forEach(function(b){b.addEventListener('click',function(){kind=b.getAttribute('data-k');
 document.querySelectorAll('.kinds button').forEach(function(x){x.classList.toggle('on',x===b);});drawTiles();});});
$('q').addEventListener('input',drawTiles);
function drawTiles(){var q=$('q').value.trim().toLowerCase();var el=$('tiles');el.innerHTML='';
 B.tiles.forEach(function(s){if(kind!=='all'&&s.k!==kind)return;if(q&&s.a.indexOf(q)<0&&s.n.toLowerCase().indexOf(q)<0)return;
  var b=document.createElement('button');b.type='button';b.className='tile'+(s.k==='proc'?' proc':'');
  b.innerHTML=esc(s.n)+'<em>'+(s.p?rs(s.p):(EN?'no rate':'rate nahi'))+'</em>';b.addEventListener('click',function(){add(s);});el.appendChild(b);});}
function add(s){var it={id:s.id,k:s.k,n:s.n,p:s.p,ask:!!s.s,side:'',disc:'',free:false,why:'',open:false,dup:false};
 var same=sel.some(function(x){return x.id===s.id;});if(same)it.dup=true;sel.push(it);drawSel();}
function sameKey(x){return x.id+'|'+x.side;}
var xpBusy=false;   /* S1003 (D1109 screen 5): a save in flight */
function repOf(x,ix){return sel.some(function(y,iy){return iy<ix&&y.id===x.id&&(y.side===x.side||y.side===''||x.side==='');});}
function drawSel(){sel.forEach(function(x,ix){x.dup=!x.repok&&repOf(x,ix);});   /* S1003: the repeat worked out afresh */
 var el=$('sel');el.innerHTML='';var tot=0;
 var lat=0;function balb(x,net){return B.bal&&!x.free&&(net>0||x.bal)?'<button type="button" class="balx'+(x.bal?' on':'')+'" data-a="bal">Pay later — balance</button>':'';}   /* S1732 */
 var counts={};sel.forEach(function(x){counts[sameKey(x)]=(counts[sameKey(x)]||0)+1;});
 sel.forEach(function(x,ix){var net=Math.max(0,x.p-(x.free?x.p:(parseInt(x.disc,10)||0)*100));tot+=net;if(x.free||net<=0)x.bal=false;if(x.bal)lat+=net;
  var d=document.createElement('div');d.className='it'+(x.dup?' dup':'');
  var h='<div class="row1"><span class="nm">'+esc(x.n)+(x.side?' <b>'+x.side+'</b>':'')+'</span><span class="pr">'+(x.p?rs(net):(EN?'no rate':'rate nahi'))+'</span><button type="button" class="x" data-a="rm">&times;</button></div>';
  if(x.ask)h+='<div class="sd">'+['R','L','B'].map(function(sd){return '<button type="button" data-a="side" data-v="'+sd+'" class="'+(x.side===sd?'on':'')+'">'+sd+'</button>';}).join('')+'</div>';
  if(x.p){if(!x.open&&!x.free&&!x.disc)h+='<div class="ch"><button type="button" class="cb" data-a="open">'+w('chhoot')+'</button>'+balb(x,net)+'</div>';
   else{h+='<div class="ch"><input inputmode="numeric" data-a="disc" placeholder="'+(EN?'Rs':'Rs')+'" value="'+esc(x.disc)+'"'+(x.free?' disabled':'')+'><button type="button" data-a="free" class="'+(x.free?'on':'')+'">'+w('free')+'</button>'+balb(x,net)+'</div>'+
    '<div class="ch"><span class="sm">'+w('why')+'</span>'+B.reasons.map(function(r){return '<button type="button" data-a="why" data-v="'+r.k+'" class="'+(x.why===r.k?'on':'')+'">'+esc(EN?r.en:r.hi)+'</button>';}).join('')+'</div>';}}
  if(x.dup){var mates=sel.filter(function(y){return y.id===x.id;}),o=sel.filter(function(y,iy){return iy!==ix&&y.id===x.id;})[0];
   var sd2=x.ask&&mates.length===2&&x.side!=='B'&&o&&o.side!=='B';   /* S1003: a repeated line asks once -- both sides, or twice */
   h+='<div class="dupw">'+esc(w(sd2?'rep_side':'rep_two_q').replace('%s',x.k==='proc'?'procedure':'X-ray'))+'<br>'+
    (sd2?'<button type="button" data-a="lr">'+esc(w('rep_lr'))+'</button>':'<button type="button" data-a="keep">'+esc(w('rep_two'))+'</button>')+
    '<button type="button" data-a="rm">'+esc(w('rep_one'))+'</button>'+
    (sd2?'<button type="button" data-a="keep" style="font-weight:400">'+esc(w('rep_same'))+'</button>':'')+   /* e.g. before and after a reduction */
    (sd2?'<div class="sm">'+esc(w('rep_help')+x.n+' — Left · '+x.n+' — Right')+'</div>':'')+'</div>';}
  d.innerHTML=h;
  d.addEventListener('click',function(e){var a=e.target.getAttribute('data-a');if(!a)return;
   if(a==='rm'){sel.splice(ix,1);}else if(a==='keep'){x.dup=false;x.repok=true;}
   else if(a==='lr'){var o2=sel.filter(function(y,iy){return iy!==ix&&y.id===x.id;})[0];   /* S1003: Left + Right */
    if(o2&&(o2.side==='R'||o2.side==='L')){x.side=o2.side==='R'?'L':'R';}
    else if(o2&&o2.side===''){if(x.side==='R'||x.side==='L'){o2.side=x.side==='R'?'L':'R';}else{o2.side='L';x.side='R';}}}
   else if(a==='side'){x.side=e.target.getAttribute('data-v');
    x.dup=sel.some(function(y,iy){return iy!==ix&&sameKey(y)===sameKey(x);});}
   else if(a==='open'){x.open=true;}else if(a==='bal'){x.bal=!x.bal;}else if(a==='free'){x.free=!x.free;if(x.free)x.disc='';}else if(a==='why'){x.why=e.target.getAttribute('data-v');}else{return;}
   drawSel();});
  var di=d.querySelector('input[data-a="disc"]');if(di)di.addEventListener('input',function(){x.disc=di.value.replace(/[^0-9]/g,'');var tt=0;sel.forEach(function(y){tt+=Math.max(0,y.p-(y.free?y.p:(parseInt(y.disc,10)||0)*100));});$('tot').textContent=w('tot')+rs(tt);});
  el.appendChild(d);});
 $('tot').hidden=!sel.length;$('tot').textContent=w('tot')+rs(tot);
 var wait=sel.some(function(x){return x.dup;}),g=$('xp_go');g.disabled=wait||xpBusy;g.textContent=wait?w('save_wait'):t('save_xp')+(lat?' · balance '+rs(lat):'');}   /* S1003 */
function saveXp(extra){if(sel.some(function(x){return x.dup;})){msg(false,w('dup'));return;}
 var xnoid=$('xp_noid').checked,cidv=xnoid?'':idFor('xp');if(cidv===null)return;
 if(xnoid&&!$('xp_nm').value.trim()){msg(false,w('xp_nm_need'));$('xp_nm').focus();return;}
 var b={series:'xp',slip_no:$('xp_no').value.trim(),clinic_id:cidv,noid:xnoid,no_id_name:xnoid?$('xp_nm').value.trim():'',day:day,today_pick:onToday,
  items:sel.map(function(x){return {id:x.id,k:x.k,side:x.side,disc:x.free?'':x.disc,free:x.free,why:x.why,balance:B.bal&&x.bal&&!x.free?1:0};})};
 for(var k in (extra||{}))b[k]=extra[k];
 xpBusy=true;$('xp_go').disabled=true;api('/finance/slips/desk/api/save',b).then(function(r){xpBusy=false;$('xp_go').disabled=false;
  if(r.ok){fdClose('xp');msg(true,r.msg);sel=[];drawSel();$('xp_id').value='';$('xp_name').textContent='';pick.xp='';$('xp_no')._typed=false;$('xp_ask').innerHTML='';$('q').value='';xpNoid(false);drawTiles();draw(r.state);}
  else{drawSel();msg(false,r.err);if(r.state)draw(r.state);askFor('xp_ask',r.ask,function(f){var e={};e[f]=true;saveXp(Object.assign({},extra||{},e));});}});}
$('xp_go').addEventListener('click',function(){saveXp();});
// ---------------- Blood
$('bl_go').addEventListener('click',function(){var cid=idFor('bl');if(cid===null)return;$('bl_go').disabled=true;
 api('/finance/slips/desk/api/blood',{clinic_id:cid}).then(function(r){$('bl_go').disabled=false;if(r.ok){fdClose('bl');msg(true,r.msg);$('bl_id').value='';$('bl_name').textContent='';pick.bl='';draw(r.state);}else msg(false,r.err);});});
// ---------------- S1438: correct a saved slip, in its own row
function fixFind(id){var o=null;S.opd.forEach(function(x){if(x.id===id)o={s:'opd',r:x};});S.xp.forEach(function(x){if(x.id===id)o={s:'xp',r:x};});return o;}
function fixOpen(id){var was=document.querySelector('.fxp'),wid=was?Number(was.getAttribute('data-id')):0;fixClose();draw(S);if(wid===id)return;
 var f=fixFind(id),row=document.querySelector('.lr[data-sid="'+id+'"]');if(!f||!row)return;var o=f.r,xp=f.s==='xp';
 var bt=row.querySelector('.fxc');if(bt)bt.textContent=w('fixc');
 var cid=o.cid||'',cname=o.name||'',lines=(o.items||[]).map(function(i){return {keep:i.i,n:i.n,side:i.side,p:i.p-i.d,b:i.b,d:i.d,ds:i.ds,dm:i.dm,kd:i.kd};}),find=false,srch=false,dupOk=false;
 var P=document.createElement('div');P.className='fxp';P.setAttribute('data-id',id);
 P.innerHTML='<div class="fh"><b>'+esc(w('renum')+' '+o.no+' · '+(cname||cid))+'</b><button type="button" class="cx">'+esc(w('fixc'))+'</button></div><h3>'+esc(w('whose'))+'</h3><div class="wr ps"></div><div class="fw" hidden><input class="fi" autocomplete="off" placeholder="'+esc(w('idnm'))+'"><div class="wr fl" style="margin-top:6px"></div></div>'+
  (xp?'<h3>'+esc(w('what'))+'</h3><div class="ls" style="display:flex;flex-direction:column;gap:6px"></div><input class="fq" hidden autocomplete="off" placeholder="knee, slab, ILI…"><div class="wr as"></div>':(B.disc?'<h3>'+esc(w('dhead'))+'</h3><div class="ls"><div class="li od"></div></div>':''))+
  '<div class="er" aria-live="polite"></div><div class="ac"><button type="button" class="sv">'+esc(w('fsave'))+'</button><button type="button" class="nb">'+esc(w('fno'))+'</button><button type="button" class="rm">'+esc(w('frem'))+'</button></div>';
 row.appendChild(P);var q=function(c){return P.querySelector(c);},er=q('.er');q('.cx').addEventListener('click',function(){fixOpen(id);});
 function btn(cls,txt,fn){var b=document.createElement('button');b.type='button';b.className=cls;b.textContent=txt;b.addEventListener('click',fn);return b;}
 function again(){dupOk=false;er.textContent='';q('.sv').textContent=w('fsave');}
 function dsc(host,key,d,ds,dm,kd){if(!B.disc||ds==='cash')return;var has=d>0&&ds!=='rejected';   /* S1814: a discount on a saved line */
  if(has&&!dm)return;
  host.appendChild(btn('ad',w('dhead')+(has?' '+rs(d)+'…':''),function(){var was=host.parentNode.querySelector('.dsf'),same=was&&was._h===host;if(was)was.remove();if(same)return;er.textContent='';
   var f=document.createElement('div');f.className='li dsf';f._h=host;f.style.cssText='background:#eef6f1;border:1px dashed #1f6b3a;border-radius:8px;padding:6px 8px;gap:8px;flex-wrap:wrap';
   var i=document.createElement('input');i.setAttribute('inputmode','numeric');i.setAttribute('aria-label',w('dhead'));i.placeholder='₹';i.value=has?Math.round(d/100):'';i.style.cssText='width:6em;min-height:38px';f.appendChild(i);
   function send(path,body,b){b.disabled=true;er.textContent='';api('/finance/slips/desk/api/discount/'+path,body).then(function(r){if(r.ok){fixClose();msg(true,r.msg);refresh(true);}else{b.disabled=false;er.textContent=r.err||'';}});}
   var s=btn('ad',w('dsend'),function(){var n=i.value.replace(/[^0-9]/g,'');if(!n){i.focus();return;}send('add',{slip_id:id,line:key,amount:n},s);});s.style.cssText='background:#1f6b3a;color:#fff;border-color:#1f6b3a;font-weight:700';f.appendChild(s);
   i.addEventListener('keydown',function(e){if(e.key==='Enter'){e.preventDefault();s.click();}});
   if(has){var o2=btn('ad',w('dtoff'),function(){if(!o2._s){o2._s=1;o2.textContent=w('dsure');return;}send('remove',{slip_id:id,line:key},o2);});f.appendChild(o2);}
   if(B.disc!=='owner'){var t2=document.createElement('span');t2.className='sm';t2.textContent='₹'+((B.dlim||{})[kd]||0)+' '+w('dsir');f.appendChild(t2);}
   host.parentNode.insertBefore(f,host.nextSibling);i.focus();i.select();}));}
 if(!xp&&B.disc){var od=q('.od'),os=document.createElement('span');os.textContent=w('dopd')+(o.ds==='cash'?' · '+(EN?'cash back ':'cash wapas ')+rs(o.da):(o.ds==='approved'?' · '+rs(o.da):''));od.appendChild(os);dsc(od,'opd',o.da||0,o.ds,o.dm,'consult');}
 function pats(){var el=q('.ps'),seen={},L=[];el.innerHTML='';if(cid||cname){L.push({cid:cid,name:cname});seen[cid]=1;}
  S.opd.slice().reverse().forEach(function(x){if(x.cid&&!seen[x.cid]){seen[x.cid]=1;L.push(x);}});
  if(o.cid&&!seen[o.cid])L.push({cid:o.cid,name:o.name});
  L.forEach(function(x,ix){el.appendChild(btn('pl'+(ix===0&&(cid||cname)?' on':''),(x.cid?x.cid+' ':'')+(x.name||''),function(){if(!x.cid)return;cid=x.cid;cname=x.name||'';again();pats();}));});
  el.appendChild(btn('pl',w('another'),function(){find=!find;q('.fw').hidden=!find;if(find)q('.fi').focus();}));}
 var look1=deb(function(){var v=q('.fi').value.trim(),el=q('.fl');el.innerHTML='';if(v.length<2)return;
  function put(list){if(q('.fi').value.trim()!==v)return;el.innerHTML='';if(!list.length){el.textContent=w('nof');return;}
   list.forEach(function(x){el.appendChild(btn('pl',x.id+' '+x.name+(x.m4?' · …'+x.m4:'')+(x.came?' · '+w('came'):''),function(){cid=x.id;cname=x.name;find=false;q('.fw').hidden=true;q('.fi').value='';el.innerHTML='';again();pats();}));});}
  if(/[A-Za-z]/.test(v))api('/finance/slips/desk/api/find?q='+encodeURIComponent(v)+'&day='+encodeURIComponent(o.day||day)).then(function(r){put((r&&r.ok&&r.pats)||[]);});
  else api('/finance/slips/desk/api/patient?id='+encodeURIComponent(v)+'&day='+encodeURIComponent(day)).then(function(r){put(r&&r.ok&&!r.far?[{id:v,name:r.known?r.name:(EN?'(new patient)':'(naya mareez)')}]:[]);});});
 q('.fi').addEventListener('input',look1);
 function its(){if(!xp)return;var el=q('.ls');el.innerHTML='';lines.forEach(function(x,ix){var d=document.createElement('div');d.className='li';var sp=document.createElement('span');
   sp.textContent=x.n+(x.keep&&x.side?' '+x.side:'')+' · '+rs(x.p)+(x.b?' · '+(x.b==='paid'?'balance paid':(x.b==='forgiven'?'balance forgiven':'balance')):'');d.appendChild(sp);
   if(x.keep&&B.bal&&!x.b&&x.p>0){var pl=btn('ad','Pay later',function(){if(!pl._s){pl._s=1;pl.textContent='Confirm: '+rs(x.p)+' to pay later';return;}pl.disabled=true;er.textContent='';   /* S1732: a saved line marked as a balance */
    api('/finance/slips/desk/api/balance/mark',{slip_id:id,items:[x.keep]}).then(function(r){if(r.ok){fixClose();msg(true,r.msg);refresh(true);}else{pl._s=0;pl.disabled=false;pl.textContent='Pay later';er.textContent=r.err||'';}});});d.appendChild(pl);}
   if(x.keep&&!x.b&&(x.p>0||x.d>0))dsc(d,String(x.keep),x.d,x.ds,x.dm,x.kd);
   if(!x.keep&&x.ask)['R','L','B'].forEach(function(sd){var b=btn('sd'+(x.side===sd?' on':''),sd,function(){x.side=x.side===sd?'':sd;again();its();});d.appendChild(b);});
   var r=btn('xx','×',function(){lines.splice(ix,1);again();its();adds();});r.setAttribute('aria-label',w('rem'));d.appendChild(r);el.appendChild(d);});}
 function adds(){if(!xp)return;var el=q('.as'),v=q('.fq').value.trim().toLowerCase();el.innerHTML='';
  var L=B.tiles.filter(function(x){return (srch||!lines.some(function(y){return y.n===x.n;}))&&(!v||x.a.indexOf(v)>=0||x.n.toLowerCase().indexOf(v)>=0);}).sort(function(a,b){return b.u-a.u;}).slice(0,srch?12:4);
  L.forEach(function(x){el.appendChild(btn('ad','+ '+x.n+(x.p?' '+rs(x.p):''),function(){lines.push({id:x.id,k:x.k,n:x.n,p:x.p,ask:!!x.s,side:''});srch=false;q('.fq').hidden=true;q('.fq').value='';again();its();adds();}));});
  if(!srch)el.appendChild(btn('ad',w('srch'),function(){srch=true;q('.fq').hidden=false;q('.fq').focus();adds();}));}
 if(xp)q('.fq').addEventListener('input',adds);
 q('.sv').addEventListener('click',function(){var b=q('.sv');b.disabled=true;er.textContent='';
  api('/finance/slips/desk/api/correct',{id:id,v:o.v,clinic_id:cid,keep:lines.filter(function(x){return x.keep;}).map(function(x){return x.keep;}),
   add:lines.filter(function(x){return !x.keep;}).map(function(x){return {id:x.id,k:x.k,side:x.side};}),dup_ok:dupOk,day:day}).then(function(r){b.disabled=false;
   if(r.ok){fixClose();if(r.state)draw(r.state);if(window.SCH){SCH.done(r.msg,r.corr);window.scrollTo(0,0);}else msg(true,r.msg);}
   else{er.textContent=r.err||'';if(r.ask==='dup_ok'){dupOk=true;b.textContent=w('yesdup');}}});});
 function old(kind){var f2=document.createElement('div');f2.className='fxf';var x=P.querySelector('.fxf');if(x)x.remove();
  f2.innerHTML=(kind==='renum'?'<label>'+w('newno')+' <input class="fxno" inputmode="numeric" value="'+esc(o.no)+'" style="width:6em"></label> ':'')+'<label>'+w('fixwhy')+' <input class="fxwhy" maxlength="120" style="width:12em"></label> <button type="button" class="fxok">'+w('theek')+'</button> <button type="button" class="fxno2">'+w('rehne')+'</button>';
  P.appendChild(f2);(f2.querySelector('.fxno')||f2.querySelector('.fxwhy')).focus();f2.querySelector('.fxno2').addEventListener('click',function(){f2.remove();});
  f2.querySelector('.fxok').addEventListener('click',function(){var body={id:id,day:day,why:f2.querySelector('.fxwhy').value.trim()},k=f2.querySelector('.fxok');if(kind==='renum')body.no=f2.querySelector('.fxno').value.trim();
   k.disabled=true;api(kind==='renum'?'/finance/slips/desk/api/renumber':'/finance/slips/desk/api/void',body).then(function(r){k.disabled=false;if(!r.ok){er.textContent=r.err||'';return;}fixClose();msg(true,r.msg);if(r.state)draw(r.state);});});}
 q('.nb').addEventListener('click',function(){old('renum');});q('.rm').addEventListener('click',function(){old('hatao');});
 pats();its();adds();}
window.DESK={say:msg,refresh:function(){return refresh(true);},tiles:function(){return newTiles();},open:function(d,id){function go(){if(S.opd.some(function(x){return x.id===id;}))ltab(false);fixOpen(id);var r=document.querySelector('.lr[data-sid="'+id+'"]');if(r)r.scrollIntoView({block:'start',behavior:'auto'});}
 fixClose();if(d===day){refresh(true).then(go);return;}
 if(!Array.prototype.some.call(ds.options,function(x){return x.value===d;}))return;ds.value=d;day=d;onToday=(ds.selectedIndex===0);refresh(true).then(go);}};
// ---------------- Undo
$('undo').addEventListener('click',function(){if(!S.last)return;api('/finance/slips/desk/api/undo',{kind:S.last.kind,id:S.last.id}).then(function(r){msg(!!r.ok,r.ok?r.msg:r.err);if(r.state)draw(r.state);});});
// ---------------- S1465: one compact screen on a PC -- the top row, the "To settle" row, the lists' height (a phone keeps its own order)
var WQ=window.matchMedia('(min-width:761px),(min-width:600px) and (any-pointer:coarse)'),OF=window.matchMedia('(min-width:600px) and (max-width:1100px) and (any-pointer:coarse)'),HOME={};   /* S1815: OF = an opened Fold */
function place(){var H=document.querySelector('.dp-head'),top=H||document.querySelector('.top'),pend=H?H.querySelector('.dp-pend'):null;
 ['day','undo','s998b','balb','chgb'].forEach(function(i){var e=$(i);if(!e)return;
  if(!HOME[i]){HOME[i]=document.createComment(i);e.parentNode.insertBefore(HOME[i],e);}
  if(WQ.matches)top.insertBefore(e,pend);else HOME[i].parentNode.insertBefore(e,HOME[i].nextSibling);});}
function num(x){var m=/(\d+)/.exec(x||'');return m?Number(m[1]):0;}
var SB=[['dscnote','b_dsc',function(e){return [num(e.getAttribute('data-n')),'rd'];}],   /* S1814 */
 ['balnote','b_bal',function(e){return [num(e.getAttribute('data-n')),'rd'];}],['schw','b_sch',function(e){return [e.querySelectorAll('.sch').length,'rd'];}],
 ['s960w','b_960',function(e){var s=e.querySelector('#s960');if(!s)return [0,''];var n=0,re=/(?:not in Docterz|jo Docterz mein nahi|slips differ|mein farq): (\d+)|(\d+) (?:job left|kaam baaki)/g,m,tx=s.textContent;
   while((m=re.exec(tx)))n+=Number(m[1]||m[2]);return /^\s*(Afternoon check: |Dopahar ka check: )?\u2713/.test(tx)&&!n?['\u2713','']:[n||'','rd'];}],
 ['xnsw','b_xns',function(e){return [num((e.querySelector('#xns div span')||{}).textContent),'rd'];}],
 ['s844x','b_844',function(e){return [e.querySelectorAll('.s844i').length,'rd'];}],
 ['missing','b_mis',function(){return [S.missing.length,'rd'];}],
 ['s840x','b_840',function(e){var n=num(e.getAttribute('data-up'));return [n||'',n?'am':''];}]];
var stOpen='',stT;
function settle(){var row=$('stl'),bar=$('stlb'),n=0,keep=document.activeElement&&bar.contains(document.activeElement)?document.activeElement.getAttribute('data-b'):'';bar.innerHTML='';
 SB.forEach(function(b){var e=$(b[0]);if(!e)return;e.classList.add('sbx');var shown=e.innerHTML.trim()!==''&&e.style.display!=='none';
  if(!shown){e.classList.remove('so');if(stOpen===b[0])stOpen='';return;}
  n++;var c=b[2](e),on=stOpen===b[0],k=document.createElement('button');k.type='button';k.className=c[1]+(on?' on':'');k.setAttribute('data-b',b[0]);k.setAttribute('aria-expanded',on?'true':'false');
  k.textContent=w(b[1])+(c[0]===''?'':(c[0]==='\u2713'?' \u2713':': '+c[0]));k.addEventListener('click',function(){stOpen=on?'':b[0];settle();});bar.appendChild(k);
  e.classList.toggle('so',on);if(e.tagName==='DETAILS'&&WQ.matches&&on)e.open=true;if(keep===b[0])k.focus();});
 var s=$('s1236strip');if(s){if(WQ.matches){if(s.parentNode!==row)row.appendChild(s);if(s.textContent)n++;}else if(s.parentNode===row){$('missing').parentNode.insertBefore(s,$('missing').nextSibling);}}
 row.hidden=!n;fit();}
function later(){clearTimeout(stT);stT=setTimeout(settle,60);}
function fit(){['lo','lx','lb'].forEach(function(i){var e=$(i);if(!WQ.matches){e.style.maxHeight='';return;}
 if(OF.matches){e.style.maxHeight=Math.max(320,window.innerHeight-110)+'px';return;}
 var r=e.getBoundingClientRect();if(!r.width)return;e.style.maxHeight=Math.max(e.querySelector('.fxp')?400:196,window.innerHeight-(r.top+window.pageYOffset)-22)+'px';});}
function ltab(b){$('desk').classList.toggle('sb',b);$('lt_o').className=b?'':'on';$('lt_b').className=b?'on':'';fit();}
$('lt_o').addEventListener('click',function(){ltab(false);});$('lt_b').addEventListener('click',function(){ltab(true);});
function wide(){['xp_id','bl_id'].forEach(function(i){$(i).parentNode.firstChild.textContent=t(WQ.matches?'cid':'or_id');});place();settle();}   /* the chips stand above the box on a phone only */
if(WQ.addEventListener)WQ.addEventListener('change',wide);window.addEventListener('resize',later);
try{var MO=new MutationObserver(later);SB.forEach(function(b){var e=$(b[0]);if(e)MO.observe(e,{childList:true,subtree:true,attributes:true,attributeFilter:['style']});});
 MO.observe(document.querySelector('main'),{childList:true});['s998w','schd'].forEach(function(i){if($(i))MO.observe($(i),{childList:true,subtree:true,attributes:true,attributeFilter:['hidden']});});
 document.addEventListener('DOMContentLoaded',function(){var x=$('s1236strip');if(x)MO.observe(x,{childList:true,characterData:true,subtree:true});later();});}catch(e){}
try{new ResizeObserver(later).observe($('b-xp'));new ResizeObserver(later).observe($('b-opd'));}catch(e){}
['opd','xp','bl'].forEach(finder);
wide();drawTiles();drawSel();draw(S);$('opd_id').focus({preventScroll:true});   /* S1438: the page opens at its top */
})();
</script></body></html>"""


# ================================================================ S1110 (S622, 06-Dec-2026; the S620 plan K1, his OK 08:43 IST on mock-up v1.1):
# HIS SLIP DESK -- /finance/slips/deskplace (desk_place.py beside this file): this desk and his X-ray photos & lab reports page as two tabs
# under one header, his login only. Mounted here, after the desk's own init, as the evening check, the refund box and the no-slip box are;
# a failure is printed ('desk_place NOT mounted') and the desk stands as it was. Nothing above is changed.
_s1110_init_was = init


def init(app, db_getter, require_fn, audit_fn=None, unit="slips"):
    """Mount only; touches no database (F-303). S1110: the desk's own init, then his Slip desk page."""
    out = _s1110_init_was(app, db_getter, require_fn, audit_fn, unit)
    try:
        import sys as _s1110_sys                         # noqa: PLC0415
        import desk_place                                # noqa: PLC0415
        desk_place.init(app, _s1110_sys.modules[__name__])
        print("desk_place mounted S1110", file=_s1110_sys.stderr)
    except Exception as _ex_s1110:                       # noqa: BLE001 -- the desk as it was, and said
        import sys as _sys                               # noqa: PLC0415
        print("desk_place NOT mounted: %s" % _ex_s1110, file=_sys.stderr)
    return out

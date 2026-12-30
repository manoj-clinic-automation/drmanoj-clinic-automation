#!/usr/bin/python3
# -*- coding: utf-8 -*-
"""desk_money.py -- kit S998_DESK_REFUND (session S560, 29-Nov-2026; D1109 screen 1). PARENT. NEW.
Mounted by parchi_desk.init(); lives beside slip_log.py / slip_adjust.py / parchi_desk.py. Flask only inside init().

THE OWNER, 28-Nov-2026 13:10-13:42 IST (D1109, his "ok" on the six screens, FINAL):
  * One button at the TOP of the parchi desk -- "Paise wapas / Chhoot" -- the same day, the moment the money goes back.
    The patient is found by name, clinic ID or parchi number; the panel holds only the slip's two money choices,
    Refund or Discount (no reason line); the amount can be part of the slip.
  * EVERY REFUND IS PAID IN CASH, even when the patient paid by UPI -- the slip records both (paid UPI, refunded cash),
    so nobody chooses a mode.
  * Shavez approves by himself, and the owner gets a notice of each one: a refund up to Rs 600; a discount up to
    Rs 300 on a consultation, Rs 100 on an X-ray, Rs 500 on a procedure (per slip line). Above these it waits for the
    owner on Chhoot / Radd manzoori, as before (slip_adjust.approve_html, unchanged in shape).

WHAT IT WRITES -- only through slip_adjust's own functions (its table, its audit):
    Refund of the whole slip (OPD; or every line of an X-ray / procedure slip)  -> slip_adjust.add_cancel(how='returned',
        tender='cash') -- the radd the day check, the evening check and the money pages already read (S442 / S962).
    Refund of part of a line (or of one line of a slip of several)              -> a discount row on that line with
        refund_t='cash' (the money went back in cash); an OPD consultation has no slip line, so its row has item_id NULL.
    Discount                                                                     -> slip_adjust.add_discount (X-ray /
        procedure line) or slip_adjust.add_opd_discount (consultation), reason 'other', note 'desk'.
    Within the login's own limit (setting slips.own_logins, default shavez,manoj; slips.own_limit, JSON paise) the row
    is approved at once by slip_adjust.own_ok (checked_by = the maker, check_note 'own limit'); above it, it stays
    pending. The owner's devices are told of each one (day_check._s962_push: his own Web Push, never a staff topic, only
    from the live database); his own entries are not told back to him.
A line that already carries a live chhoot / refund / radd is refused at the desk (one money change per line; the owner
changes an existing one on his approvals page). The check, the write and its own approval run in ONE immediate transaction.
The Rs 600 refund limit is per SLIP (earlier cash refunds on it count). A whole refund of a slip with an unpriced line goes to
the owner. The owner's own entry (slips.money_owner, default manoj) is his own approval at any amount and is not told back.
KNOWN LIMIT (to the register kit, D1109 screen 2): an OPD consultation's discount / part refund has no slip line, so the day
check and the evening check do not name it; until the register's refund line, Docterz must be edited the same evening.

DOORS (the desk's own gate: unit slips, maker / checker):
    GET  /finance/slips/desk/api/money/find?q=      -- the last LATE_DAYS days' live slips matching the name / ID / number
    POST /finance/slips/desk/api/money/write        -- {slip_id, line, act: refund|discount, amount (rupees)}
    GET  /finance/slips/desk/api/money/today        -- the day's desk money rows (for the strip under the panel)
No patient number, no secret in this file (F-185). Names reach the staff desk only (it already shows them).
"""
import datetime as dt
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
VERSION = "S998 1"
# S1004 (S563, 29-Nov-2026) F-1816: after a part refund the words say Docterz needs no change.
API = "/finance/slips/desk/api/money"
NOTIFY_DEFAULT = "manoj"
OWNER_DEFAULT = "manoj"                                   # his own desk entry is his own approval (any amount), never told back
PUSHER = None                                             # the walk hands in a stub: (who, title, body, url, tag) -> (sent, why)
FIND_MAX = 12
HEAD_EN = {"consult": "Consultation", "xray": "X-ray", "proc": "Procedure"}
_U = {"db": None, "require": None, "audit": None, "unit": "slips"}


class DeskError(Exception):
    pass


def _SL():
    if HERE not in sys.path:
        sys.path.insert(0, HERE)
    import slip_log                                       # noqa: PLC0415 -- beside this file, mounted first
    return slip_log


def _SA():
    if HERE not in sys.path:
        sys.path.insert(0, HERE)
    import slip_adjust                                    # noqa: PLC0415
    return slip_adjust


def _has(con, t):
    try:
        return con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (t,)).fetchone() is not None
    except Exception:                                     # noqa: BLE001
        return False


def _rs(p):
    return _SL()._rs(p)


def _mask(cid):
    c = str(cid or "")
    return (".." + c[-4:]) if len(c) > 4 else c


def _setting(con, key):
    try:
        r = con.execute("SELECT value FROM setting WHERE key=?", (key,)).fetchone()
        return (r[0] or "").strip() if r else ""
    except Exception:                                     # noqa: BLE001
        return ""


def owner_logins(con):
    v = _setting(con, "slips.money_owner") or OWNER_DEFAULT
    return [x.strip().lower() for x in v.replace(";", ",").split(",") if x.strip()]


def notify_logins(con):
    v = _setting(con, "slips.money_notify") or NOTIFY_DEFAULT
    return [x.strip().lower() for x in v.replace(";", ",").split(",") if x.strip()]


# ---------------------------------------------------------------- the money of a slip, as it stands
def _cdl(con, day, cid, sections):
    """The Docterz lines of that ID on that day, of those sections: [(amount_p, mode)]. [] when unread."""
    if not (cid and _has(con, "clinic_day_line")):
        return []
    try:
        return [(int(r[0] or 0), (r[1] or "")) for r in con.execute(
            "SELECT amount_p, mode FROM clinic_day_line WHERE business_date=? AND clinic_id=? AND section IN (%s) ORDER BY sn"
            % ",".join("?" * len(sections)), [day, cid] + list(sections))]
    except Exception:                                     # noqa: BLE001
        return []


def _mode_word(m):
    m = (m or "").lower()
    if "cash" in m:
        return "cash"
    return "upi" if m else ""


def _live_rows(con, slip_id):
    """slip_adjust rows on this slip still in force (pending / approved)."""
    try:
        return [dict(r) for r in con.execute("SELECT * FROM slip_adjust WHERE slip_id=? AND state IN ('pending','approved') "
                                              "ORDER BY id", (slip_id,))]
    except Exception:                                     # noqa: BLE001
        return []


def _paid_mode(con, s):
    pm = (s.get("paid_mode") or "").strip().lower()
    if pm:
        return pm
    secs = ("consult",) if s["series"] == "opd" else ("xray", "lab", "radiology", "proc", "procedure")
    for _a, m in _cdl(con, s["day"], s.get("clinic_id") or "", secs):
        w = _mode_word(m)
        if w:
            return w
    return ""


def slip_lines(con, s, live=None):
    """The slip's money lines: [{key, head, label, rate_p, disc_p, paid_p, held}] -- key 'opd' for the consultation, else the
    slip_item id as text. held = words when a live chhoot / refund / radd already sits on the line (the desk refuses it)."""
    SL = _SL()
    live = _live_rows(con, s["id"]) if live is None else live
    radd = next((a for a in live if a["kind"] == "cancel"), None)
    out = []
    if s["series"] == "opd":
        d = _cdl(con, s["day"], s.get("clinic_id") or "", ("consult",))
        fee = d[0][0] if d and d[0][0] > 0 else int(SL.usual_fee(con, s["day"]) or 0)
        disc = next((a for a in live if a["kind"] == "discount" and a.get("item_id") is None), None)
        dp = int(disc["amount_p"]) if disc else 0
        out.append(dict(key="opd", head="consult", label="OPD consultation", rate_p=fee, disc_p=dp, paid_p=max(0, fee - dp),
                        held=_held_words(disc, radd)))
        return out
    items = s.get("items")
    if items is None:
        items = [dict(r) for r in con.execute("SELECT * FROM slip_item WHERE slip_id=? ORDER BY sort", (s["id"],))]
    bal = None
    for it in items:
        disc = next((a for a in live if a.get("item_id") == it["id"] and a["kind"] in ("discount", "free")), None)
        dp = int(it.get("discount_p") or 0)
        if disc is None and dp:                           # a REJECTED chhoot puts the full rate back (as the day check reads it)
            try:
                last = con.execute("SELECT state FROM slip_adjust WHERE item_id=? AND state<>'replaced' ORDER BY id DESC LIMIT 1",
                                   (it["id"],)).fetchone()
                if last is not None and last[0] == "rejected":
                    dp = 0
            except Exception:                             # noqa: BLE001
                pass
        rate = int(it.get("price_p") or 0)
        if bal is None:                                   # S1732 (D1760): a line marked "pay later" takes no refund / discount here
            try:
                import slip_balance                       # noqa: PLC0415
                bal = {b["item_id"] for b in slip_balance.on_slip(con, s["id"])}
            except Exception:                             # noqa: BLE001
                bal = set()
        out.append(dict(key=str(it["id"]), head=it["kind"], label=(it.get("name") or HEAD_EN.get(it["kind"], "")) +
                        ((" " + it["side"]) if it.get("side") else ""), rate_p=rate, disc_p=dp, paid_p=max(0, rate - dp),
                        held=_held_words(disc, radd) or ("A balance (pay later) is on this line" if it["id"] in bal else "")))
    return out


def _held_words(disc, radd):
    if radd is not None:
        return "Refund / radd pehle se likha hai (%s)" % ("manzoor" if radd["state"] == "approved" else "manzoori baaki")
    if disc is not None:
        what = "Cash wapas" if (disc.get("refund_t") or "") == "cash" else ("Free" if disc["kind"] == "free" else "Chhoot")
        return "%s %s pehle se likha hai (%s)" % (what, _rs(disc["amount_p"]), "manzoor" if disc["state"] == "approved" else "manzoori baaki")
    return ""


def _names(con, days, cids):
    """{clinic_id: name} from the Docterz lines of those days (the name the desk shows), newest first."""
    out = {}
    if not (cids and _has(con, "clinic_day_line")):
        return out
    try:
        for r in con.execute("SELECT clinic_id, patient FROM clinic_day_line WHERE business_date IN (%s) AND clinic_id IN (%s) "
                             "AND patient<>'' ORDER BY business_date DESC" % (",".join("?" * len(days)), ",".join("?" * len(cids))),
                             list(days) + list(cids)):
            out.setdefault(r[0], (r[1] or "").strip())
    except Exception:                                     # noqa: BLE001
        pass
    return out


def find(con, q, today=None):
    """The live slips of the last LATE_DAYS days matching q -- a clinic ID or parchi number (digits) or part of a name."""
    SL = _SL()
    SL.ensure(con)
    _SA().ensure(con)
    q = re.sub(r"\s+", " ", str(q or "")).strip()
    if len(q) < 2:
        return []
    t = dt.date.fromisoformat(today) if today else SL._now().date()
    days = [(t - dt.timedelta(days=i)).isoformat() for i in range(SL.LATE_DAYS + 1)]
    rows = []
    for d in days:
        rows += [r for r in SL.day_slips(con, d) if r["state"] == "ok"]
    names = _names(con, days, sorted({r["clinic_id"] for r in rows if r.get("clinic_id")}))
    ql = q.lower()
    hits = []
    for r in rows:
        nm = (r.get("name_seen") or r.get("no_id_name") or names.get(r.get("clinic_id") or "", "") or "").strip()
        if not nm and r.get("clinic_id"):
            try:
                pr = SL.patient(con, r["clinic_id"])
                nm = ((pr[0] if pr else "") or "").strip()
            except Exception:                             # noqa: BLE001
                nm = ""
        if q.isdigit():
            ok = (r.get("clinic_id") or "") == q or str(r["slip_no"]) == q
        else:
            ok = ql in nm.lower()
        if ok:
            hits.append((r, nm))
    out = []
    for r, nm in hits[:FIND_MAX]:
        live = _live_rows(con, r["id"])
        lines = slip_lines(con, r, live)
        out.append(dict(slip_id=r["id"], series=r["series"], slip_no=r["slip_no"], day=r["day"], word=SL._day_word(r["day"]),
                        cid=r.get("clinic_id") or "", name=nm, paid=_paid_mode(con, r),
                        lines=[dict(x, rate=x["rate_p"] // 100, paidr=x["paid_p"] // 100) for x in lines],
                        total=sum(x["paid_p"] for x in lines) // 100,
                        whole=all(not x["held"] for x in lines) and all(x["disc_p"] == 0 for x in lines)))
    return out


# ---------------------------------------------------------------- the write
def write(con, who, slip_id, line, act, amount_r, at=None):
    """One desk money tap. Returns {words, state, kind, amount_p, own, told}. Raises DeskError with the staff's words."""
    SL, SA = _SL(), _SA()
    SL.ensure(con)
    SA.ensure(con)
    who = str(who or "").strip()
    if act not in ("refund", "discount"):
        raise DeskError("Refund ya Discount chunein.")
    try:
        amount_p = int(str(amount_r).replace(",", "").strip()) * 100
    except (TypeError, ValueError):
        amount_p = None
    if line == "all" and act == "refund":                 # the whole slip: the amount is the slip's own, worked out below
        amount_p = 100
    if amount_p is None or amount_p <= 0:
        raise DeskError("Rupaye likhein (jaise 300).")
    con.commit()
    con.execute("BEGIN IMMEDIATE")
    try:
        res = _write(con, who, int(slip_id), str(line or ""), act, amount_p, SL, SA)
        con.commit()                                      # the entry and its own approval land together, or neither
    except BaseException:
        try:
            con.rollback()
        except Exception:                                 # noqa: BLE001
            pass
        raise
    res["told"] = _tell(con, who, res)
    if res["own"] and who.lower() not in owner_logins(con):
        res["words"] += (" Sir ko suchna gayi." if res["told"][0] else " (Sir ko suchna nahi ja saki — unhe bata dein.)")
    return res


def _write(con, who, slip_id, line, act, amount_p, SL, SA):
    s = con.execute("SELECT * FROM slip WHERE id=? AND state='ok'", (slip_id,)).fetchone()
    if s is None:
        raise DeskError("Parchi nahi mili — page taaza karein.")
    s = dict(s)
    if (SL._now().date() - dt.date.fromisoformat(s["day"])).days > SL.LATE_DAYS:
        raise DeskError("Yeh parchi %d din se purani hai." % SL.LATE_DAYS)
    live = _live_rows(con, slip_id)
    lines = slip_lines(con, s, live)
    if line == "all":
        if act != "refund":
            raise DeskError("Puri parchi par sirf Refund.")
        pick = None
    else:
        pick = next((x for x in lines if x["key"] == line), None)
        if pick is None:
            raise DeskError("Yeh line nahi mili — page taaza karein.")
        if pick["held"]:
            raise DeskError(pick["held"] + " — Sir badlenge.")
    if any(a["kind"] == "cancel" for a in live):
        raise DeskError("Is parchi ka refund / radd pehle se likha hai.")
    lim = SA.own_limits(con)
    head = pick["head"] if pick else ("consult" if s["series"] == "opd" else (lines[0]["head"] if lines else "xray"))
    whole = (line == "all") or (act == "refund" and pick is not None and len(lines) == 1 and pick["disc_p"] == 0
                                and amount_p == pick["paid_p"])
    if act == "refund" and whole:
        if any(x["held"] or x["disc_p"] for x in lines):
            raise DeskError("Is parchi par chhoot likhi hai — puri parchi ka refund Sir likhenge.")
        if any(not x["rate_p"] for x in lines):
            raise DeskError("Is parchi ki ek line par rate nahi — puri parchi ka refund Sir likhenge.")
        total = sum(x["paid_p"] for x in lines)
        if line == "all":
            amount_p = total
        elif amount_p != total:
            raise DeskError("Rupaye parchi ke %s se alag hain." % _rs(total))
        if not (s.get("clinic_id") or "").strip():
            raise DeskError("Is parchi par Clinic ID nahi — pehle ID theek karein.")
        adj_id = SA.add_cancel(con, who, slip_id, s["clinic_id"], "returned", "desk", tender="cash", _commit=False)
        kind, limit = "refund_whole", lim["refund"]
    elif act == "refund":
        if amount_p > pick["paid_p"]:
            raise DeskError("Refund %s line ke %s se zyada nahi ho sakta." % (_rs(amount_p), _rs(pick["paid_p"])))
        if pick["key"] == "opd":
            adj_id = SA.add_opd_discount(con, who, slip_id, amount_p, pick["rate_p"], note="desk refund", refund_cash=True, _commit=False)
        else:
            adj_id = SA.add_discount(con, who, slip_id, int(pick["key"]), amount_p, False, "other", "desk refund", refund_cash=True,
                                     _commit=False)
        kind, limit = "refund_part", lim["refund"]
    else:
        if pick["rate_p"] and amount_p > pick["rate_p"]:
            raise DeskError("Chhoot %s rate %s se zyada nahi ho sakti." % (_rs(amount_p), _rs(pick["rate_p"])))
        if pick["key"] == "opd":
            adj_id = SA.add_opd_discount(con, who, slip_id, amount_p, pick["rate_p"], note="desk", _commit=False)
        else:
            adj_id = SA.add_discount(con, who, slip_id, int(pick["key"]), amount_p, False, "other", "desk", _commit=False)
        kind, limit = "discount", lim.get(head, 0)
    prior = sum(int(a["amount_p"] or 0) for a in live if a["kind"] == "discount" and (a.get("refund_t") or "") == "cash") \
        if kind.startswith("refund") else 0             # the Rs 600 is per slip: earlier cash refunds on it count
    owner = who.lower() in owner_logins(con)
    own = who.lower() in SA.own_logins(con) and (owner or amount_p + prior <= int(limit or 0))
    if own:
        SA.own_ok(con, who, adj_id, note="owner's own entry (S998)" if owner else "own limit (S998)", _commit=False)
    state = "approved" if own else "pending"
    what = "Cash wapas" if kind.startswith("refund") else "Chhoot"
    tag = "%s %s" % (what, _rs(amount_p))
    if own and owner:
        words = "Parchi %d par likha: %s · %s. Manzoor." % (s["slip_no"], tag, SL._now().strftime("%H:%M"))
    elif own:
        words = "Parchi %d par likha: %s · %s. Aap ki apni limit (%s) mein — manzoor." % (
            s["slip_no"], tag, SL._now().strftime("%H:%M"), _rs(limit))
    else:
        words = "Parchi %d par likha: %s. Limit %s se upar%s — Sir ki manzoori ke liye gaya." % (
            s["slip_no"], tag, _rs(limit), (" (is parchi par pehle %s wapas)" % _rs(prior)) if prior else "")
    if kind.startswith("refund"):
        words += " Refund cash mein." + (" (Mareez ne UPI se diya tha.)" if _paid_mode(con, s) == "upi" else "")
        words += (" Shaam ko reception Docterz mein radd kare." if kind == "refund_whole" and s["day"] == SL._today()
                  else " Docterz mein kuch badalna nahi.")   # S1004 F-1816: a part, or an earlier day's slip -- S1001
    else:
        words += " Docterz mein bhi chhoot lagaiye."
    return dict(words=words, state=state, kind=kind, amount_p=amount_p, own=own, adj_id=adj_id, slip_no=s["slip_no"],
                series=s["series"], cid=s.get("clinic_id") or "", head=head, limit_p=int(limit or 0), who=who)


def _push(con, logins, title, body, url, tag):
    if PUSHER is not None:
        return PUSHER(logins, title, body, url, tag)
    try:
        if HERE not in sys.path:
            sys.path.insert(0, HERE)
        import day_check                                  # noqa: PLC0415 -- his own devices only, only from the live db
        return day_check._s962_push(con, logins, title, body, url, tag)
    except Exception as ex:                               # noqa: BLE001
        return 0, "push: %s" % str(ex)[:80]


def _tell(con, who, res):
    """The owner's notice of each desk money tap; never his own back to him. (sent, why) -- never raises."""
    try:
        to = [x for x in notify_logins(con) if x != who.lower()]
        if not to:
            return 0, "his own entry"
        what = "Refund (cash)" if res["kind"].startswith("refund") else "Discount"
        title = "%s %s · %s%s" % (what, _rs(res["amount_p"]), who.title(), " · own limit" if res["own"] else " · waits for you")
        body = "%s %d · ID %s · %s%s" % ("OPD" if res["series"] == "opd" else "X-ray/Proc", res["slip_no"], _mask(res["cid"]),
                                        HEAD_EN.get(res["head"], ""), "" if res["own"] else " · above %s" % _rs(res["limit_p"]))
        url = "/finance/slips/discounts" if res["own"] else "/finance/slips?s=approve"
        return _push(con, to, title, body, url, "s998-%s" % res["adj_id"])
    except Exception as ex:                               # noqa: BLE001
        return 0, "tell: %s" % str(ex)[:80]


def today_rows(con, day=None):
    """The day's desk money rows (refund / discount written at the desk), for the strip under the panel."""
    SL = _SL()
    day = day or SL._today()
    try:
        _SA().ensure(con)
        rows = [dict(r) for r in con.execute(
            "SELECT a.*, s.series, s.slip_no FROM slip_adjust a JOIN slip s ON s.id=a.slip_id WHERE substr(a.made_at,1,10)=? "
            "AND a.note IN ('desk','desk refund') AND a.state<>'replaced' ORDER BY a.id DESC", (day,))]
    except Exception:                                     # noqa: BLE001
        return []
    out = []
    for r in rows:
        refund = r["kind"] == "cancel" or (r.get("refund_t") or "") == "cash"
        out.append(dict(no=r["slip_no"], series=r["series"], what="Cash wapas" if refund else "Chhoot",
                        amount=_rs(r["amount_p"]) if r["kind"] != "cancel" else "puri parchi", by=r["made_by"],
                        at=str(r["made_at"])[11:16], state={"approved": "manzoor", "pending": "Sir ki manzoori baaki",
                                                             "rejected": "na-manzoor"}.get(r["state"], r["state"])))
    return out


# ---------------------------------------------------------------- the box on the desk
def desk_box(con=None, eng=False):
    """What parchi_desk.page() puts at the very top of the desk: the button and its panel (closed until tapped)."""
    t = TEXT_EN if eng else TEXT_HI
    return BOX_HTML.replace("__T__", json.dumps(t, ensure_ascii=False).replace("</", "<\\/")).replace(
        "__API__", json.dumps(API)).replace("__BTN__", t["btn"])


TEXT_HI = dict(btn="&#8617; Paise wapas / Chhoot", find="Mareez — naam, Clinic ID ya parchi no.", none="Kuch nahi mila (pichhle 7 din).",
               refund="&#8617; Refund", disc="Chhoot", amt_r="Kitne wapas diye", amt_d="Kitni chhoot", whole="Puri parchi",
               cash="Refund hamesha <b>cash</b> mein.", upi=" Mareez ne <b>UPI</b> se diya tha — parchi par dono likha jaayega.",
               go_r="Likho — &#8377;%s cash wapas", go_d="Likho — &#8377;%s chhoot", today="Aaj desk par likhe", pick="Line chunein")
TEXT_EN = dict(btn="&#8617; Refund / Discount", find="Patient — name, clinic ID or slip no.", none="Nothing found (last 7 days).",
               refund="&#8617; Refund", disc="Discount", amt_r="Amount given back", amt_d="Discount amount", whole="Whole slip",
               cash="A refund is always paid in <b>cash</b>.", upi=" The patient paid by <b>UPI</b> — the slip records both.",
               go_r="Write — &#8377;%s cash back", go_d="Write — &#8377;%s discount", today="Written at the desk today", pick="Pick the line")

BOX_HTML = r"""<div id="s998w" style="margin:0 0 12px">
<button type="button" id="s998b" style="font:inherit;font-size:15px;font-weight:700;padding:10px 14px;min-height:44px;border-radius:10px;border:2px solid #8A5200;background:#FFF4E5;color:#6B3F00;cursor:pointer">__BTN__</button>
<div id="s998p" hidden style="margin-top:10px;background:#fff;border:1px solid #D9DEE6;border-radius:14px;padding:14px;max-width:560px">
<label style="display:flex;flex-direction:column;gap:6px;font-size:14px;color:#4D5661"><span id="s998fl"></span>
<input id="s998q" autocomplete="off" style="font:inherit;font-size:16px;padding:10px 12px;border:1px solid #C9D0D9;border-radius:10px"></label>
<div id="s998r" style="display:flex;flex-direction:column;gap:8px;margin-top:10px"></div>
<div id="s998f" hidden style="margin-top:10px;display:flex;flex-direction:column;gap:10px"></div>
<div id="s998m" aria-live="polite" style="margin-top:10px"></div>
<div id="s998t" style="margin-top:10px;font-size:13.5px;color:#4D5661"></div>
</div></div>
<script>(function(){var T=__T__,A=__API__;
var b=document.getElementById('s998b'),p=document.getElementById('s998p'),q=document.getElementById('s998q'),
r=document.getElementById('s998r'),f=document.getElementById('s998f'),m=document.getElementById('s998m'),tl=document.getElementById('s998t');
document.getElementById('s998fl').textContent=T.find.replace(/&mdash;|—/g,'—');
function esc(s){return String(s==null?'':s).replace(/[&<>"]/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c];});}
var cur=null,act='refund',line=null,tmr=null;
function note(ok,html){m.innerHTML='<div style="border-radius:12px;padding:10px;font-size:14px;background:'+(ok?'#E6F4EA;color:#14532D':'#FDECEC;color:#7A1F1F')+'">'+html+'</div>';}
function today(){fetch(A+'/today',{credentials:'same-origin'}).then(function(x){return x.json();}).then(function(j){if(!j||!j.ok||!j.rows.length){tl.innerHTML='';return;}
tl.innerHTML='<b>'+T.today+'</b><br>'+j.rows.map(function(x){return (x.series=='opd'?'OPD ':'XP ')+esc(x.no)+' · '+esc(x.what)+' '+esc(x.amount)+' · '+esc(x.by)+' '+esc(x.at)+' · '+esc(x.state);}).join('<br>');}).catch(function(){});}
b.onclick=function(){p.hidden=!p.hidden;if(!p.hidden){q.focus();today();}};
q.oninput=function(){clearTimeout(tmr);tmr=setTimeout(look,300);};
function look(){var v=q.value.trim();f.hidden=true;cur=null;if(v.length<2){r.innerHTML='';return;}
fetch(A+'/find?q='+encodeURIComponent(v),{credentials:'same-origin'}).then(function(x){return x.json();}).then(function(j){
if(!j||!j.ok){r.innerHTML='<div>'+esc((j&&j.err)||'')+'</div>';return;}if(!j.rows.length){r.innerHTML='<div style="font-size:14px;color:#4D5661">'+T.none+'</div>';return;}
r.innerHTML='';j.rows.forEach(function(s){var d=document.createElement('button');d.type='button';
d.style.cssText='text-align:left;font:inherit;border:1px solid #D9DEE6;border-radius:12px;padding:10px;background:#fff;cursor:pointer;min-height:44px';
d.innerHTML='<div style="display:flex;justify-content:space-between;gap:8px;font-size:15px;font-weight:600"><span>'+(s.series=='opd'?'OPD ':'XP ')+esc(s.slip_no)+' · '+esc(s.name||'—')+(s.cid?' · ID '+esc(s.cid):'')+'</span><span>&#8377;'+esc(s.total)+'</span></div>'+
'<div style="font-size:13.5px;color:#4D5661">'+esc(s.word)+' · '+s.lines.map(function(x){return esc(x.label);}).join(', ')+(s.paid?' · '+esc(s.paid.toUpperCase()):'')+'</div>';
d.onclick=function(){pick(s);};r.appendChild(d);});}).catch(function(){r.innerHTML='';});}
function pick(s){cur=s;act='refund';line=s.lines.length==1?s.lines[0].key:null;r.innerHTML='';draw();}
function opts(){var o=cur.lines.map(function(x){return {k:x.key,l:esc(x.label)+' · &#8377;'+x.paidr+(x.held?' — '+esc(x.held):''),dis:!!x.held,amt:x.paidr};});
if(act=='refund'&&cur.lines.length>1&&cur.whole)o.push({k:'all',l:T.whole+' · &#8377;'+cur.total,dis:false,amt:cur.total});return o;}
function draw(){var o=opts(),sel=o.filter(function(x){return x.k===line;})[0];
var h='<div style="border:2px solid #1E5FB3;border-radius:12px;padding:10px;background:#F3F7FD;font-size:15px;font-weight:600">'+(cur.series=='opd'?'OPD ':'XP ')+esc(cur.slip_no)+' · '+esc(cur.name||'—')+(cur.cid?' · ID '+esc(cur.cid):'')+' · '+esc(cur.word)+'</div>';
h+='<div style="display:flex;gap:8px">'+['refund','discount'].map(function(k){var on=act==k;return '<button type="button" data-a="'+k+'" style="font:inherit;font-size:15px;font-weight:600;padding:10px 16px;min-height:44px;border-radius:10px;border:2px solid #8A5200;background:'+(on?'#8A5200;color:#fff':'#fff;color:#6B3F00')+'">'+(k=='refund'?T.refund:T.disc)+'</button>';}).join('')+'</div>';
if(o.length>1||(o[0]&&o[0].dis))h+='<div style="font-size:14px;color:#4D5661">'+T.pick+'</div>'+o.map(function(x){return '<label style="display:flex;gap:8px;align-items:center;font-size:14.5px;min-height:36px"><input type="radio" name="s998l" value="'+esc(x.k)+'"'+(x.k===line?' checked':'')+(x.dis?' disabled':'')+'> '+x.l+'</label>';}).join('');
var amt=sel?(act=='refund'?sel.amt:''):'';var lock=line==='all';
h+='<label style="display:flex;flex-direction:column;gap:6px;font-size:14px;color:#4D5661">'+(act=='refund'?T.amt_r:T.amt_d)+'<input id="s998a" inputmode="numeric" value="'+esc(amt)+'"'+(lock?' readonly':'')+' style="font:inherit;font-size:16px;padding:10px 12px;border:1px solid #C9D0D9;border-radius:10px;width:140px"></label>';
if(act=='refund')h+='<div style="background:#F3F7FD;border-radius:10px;padding:10px;font-size:14px">'+T.cash+(cur.paid=='upi'?T.upi:'')+'</div>';
h+='<button type="button" id="s998g" style="font:inherit;font-size:16px;font-weight:700;padding:12px;min-height:48px;border-radius:10px;border:none;background:#1F7A3C;color:#fff">'+(act=='refund'?T.go_r:T.go_d).replace('%s',esc(amt||'—'))+'</button>';
f.innerHTML=h;f.hidden=false;
Array.prototype.forEach.call(f.querySelectorAll('[data-a]'),function(x){x.onclick=function(){act=x.getAttribute('data-a');if(act!='refund'&&line=='all')line=null;draw();};});
Array.prototype.forEach.call(f.querySelectorAll('input[name=s998l]'),function(x){x.onchange=function(){line=x.value;draw();};});
var ai=document.getElementById('s998a'),g=document.getElementById('s998g');
ai.oninput=function(){g.innerHTML=(act=='refund'?T.go_r:T.go_d).replace('%s',esc(ai.value||'—'));};
g.onclick=function(){if(!line){note(false,T.pick);return;}g.disabled=true;
fetch(A+'/write',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify({slip_id:cur.slip_id,line:line,act:act,amount:ai.value})})
.then(function(x){return x.json();}).then(function(j){g.disabled=false;if(j&&j.ok){note(true,'&#10003; '+esc(j.words));f.hidden=true;cur=null;q.value='';today();}else note(false,esc((j&&j.err)||'?'));})
.catch(function(){g.disabled=false;note(false,'?');});};}
})();</script>"""


# ---------------------------------------------------------------- the doors
def init(app, db_getter, require_fn, audit_fn=None, unit="slips"):
    """Mount the three doors (called by parchi_desk.init); touches no database (F-303)."""
    from flask import jsonify, request                    # noqa: PLC0415

    _U.update(db=db_getter, require=require_fn, audit=audit_fn, unit=unit)

    def _gate():
        return require_fn("maker", "checker", unit=_U["unit"])

    def api_find():
        u, err = _gate()
        if err:
            return jsonify(ok=False, err="not allowed"), 403
        try:
            return jsonify(ok=True, rows=find(db_getter(), request.args.get("q", "")[:60]))
        except Exception:                                 # noqa: BLE001
            return jsonify(ok=False, err="Abhi padh nahi paaye."), 200

    def api_write():
        u, err = _gate()
        if err:
            return jsonify(ok=False, err="not allowed"), 403
        j = request.get_json(silent=True) or {}
        try:
            sid = int(j.get("slip_id") or 0)
        except (TypeError, ValueError):
            sid = 0
        if sid <= 0:
            return jsonify(ok=False, err="Parchi chunein."), 200
        try:
            res = write(db_getter(), str((u or {}).get("user", "") or ""), sid, str(j.get("line") or "")[:20],
                        str(j.get("act") or ""), str(j.get("amount") or "")[:9])
        except (DeskError, _SA().AdjustError) as ex:
            return jsonify(ok=False, err=str(ex)), 200
        except Exception:                                 # noqa: BLE001 -- a busy database, anything else: nothing half-written
            return jsonify(ok=False, err="Abhi likh nahi paaye — dobara try karein."), 200
        return jsonify(ok=True, words=res["words"], state=res["state"])

    def api_today():
        u, err = _gate()
        if err:
            return jsonify(ok=False, err="not allowed"), 403
        try:
            return jsonify(ok=True, rows=today_rows(db_getter()))
        except Exception:                                 # noqa: BLE001
            return jsonify(ok=False, rows=[]), 200

    app.add_url_rule(API + "/find", "s998_money_find", api_find, methods=["GET"])
    app.add_url_rule(API + "/write", "s998_money_write", api_write, methods=["POST"])
    app.add_url_rule(API + "/today", "s998_money_today", api_today, methods=["GET"])
    return True

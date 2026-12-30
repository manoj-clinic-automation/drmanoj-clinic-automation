#!/usr/bin/python3
# -*- coding: utf-8 -*-
"""day_check.py -- kit S636_DAY_CHECK (session S347, 24-Oct-2026; D776 stage 1; F-1017, F-1018). PARENT.
Mounted by clinic_register.init() and lives beside it. Flask and the standard library only.

THE OWNER, 23/24-Oct-2026 (D776): "It should analyse properly, give the missing money details, and Docterz and parchi
required corrections ... for shivani alisha, shavez and myself, becomes available as soon as the morning entry is done,
and the Docterz differs becomes a clickable button" · "All 3 should be able to do Docterz corrections" ·
"1300 not billed - means Docterz entry is missing" · "is clarity here better ?" · "Here we also write which ones ?"

WHAT IT DOES. One day, patient by patient, across four records:
    the parchi    (slip / slip_item -- what was DONE)
    Docterz       (clinic_day_line / clinic_day_tender -- what was BILLED)
    the register  (clinic_register_day -- what was COLLECTED, section x cash/UPI/card; counted from the handwritten book:
                   THE REFEREE, his fact of 24-Oct)
    the bank      (upi_txn -- UPI, when the statement arrives)
and it names every correction as one line, with the buttons of the person who makes it:
    Docterz (Shivani, Alisha, Shavez):  Rs X -- Docterz entry missing      [Added] [Not paid] [Free]
                                        Payment mode wrong                 [Changed] [Not right]
                                        Rs X -- patient not found          [Found it]
    Parchi (Shavez):                    [Fix] (opens the parchi again, its number and day filled) · [Remove duplicate]
The rule (the owner's, S343): register = Docterz != parchi -> the parchi is wrong; register = parchi != Docterz -> Docterz
is short; nothing explains it -> check by hand.

IT IS WORKED OUT EVERY TIME IT IS READ. Nothing is computed ahead and stored: the register's Save, a Docterz re-export
(docterz_ingest.upsert_lines replaces the day wholesale) or a corrected parchi changes the answer the next time the page
or the owner's line is read. A TICK IS STORED, NEVER TAKEN AS PROOF: a line clears only when the next export or the
parchi shows it. "Free" and "Not paid" are the existing chhoot / radd entries of slip_adjust.py (his Approve / Reject).

ONE TABLE OF ITS OWN, created on first request (F-303):
    day_check_tick  id, day, key, act, reason, pick, who, at, state (live | undone)
It reads clinic_day_line, clinic_day_tender, clinic_day_revenue, clinic_register_day, upi_txn, slip, slip_item,
slip_adjust; it writes slip / slip_item / slip_adjust only through the three parchi buttons (Fix, Remove duplicate,
Fix the ID) and slip_adjust's own add_discount / add_cancel, every write audited.
No patient name, no number, no secret in this file (F-185).

S962 (session S529, 26-Nov-2026; D1080, the Morning Match kit C part 1; F-1678, F-1679) -- his ok of 12:58 on the
mock-up v2.1: a radd after billing is MATCHED both ways (Docterz kept the bill: 'billed . refunded' / 'billed . money
never taken'; Docterz cancelled it too: 'cancelled . refunded') -- never a false parchi card, never subtracted twice;
a slip whose patient Docterz does not carry goes to HIS back-date list by itself (no 'Added' for any staff login --
only his login can back-date); the staff see that list with 'Paise liye hi nahi' (nid_mark 'free', theirs) and
'Dr sahab ko yaad dilayein' (a push to his login, once in three hours); the day in one line on top (register = Docterz
+ slips not in Docterz - refunded / never taken + not explained); his console line reads '<day>: all matched' or the
counts. A staff 'free' answer is named as theirs, never as his.

S977 (session S544, 28-Nov-2026; D1099, D1100 -- K2a of S537_MORNING_CHECK_FINAL_BUILD_PLAN; his word 14:03 "build K2 today";
F-1732 rides in docterz_pickup.py). THE MORNING AS A REVENUE MATCH: register total against Docterz total (net of refunds / radd)
only -- his 14:31 27-Nov: "skip cash to UPI corrections, only revenue mismatch flow to be kept ... only same-day Docterz edits".
With DAYCHK_REVENUE on (the default):
  * no payment-mode card of any kind (mode / modeany / swap / regupi / bank) -- the per-tender figures stay in 'totals' and the
    bank part stays on his page, as information;
  * no Docterz edit is asked the next morning: a slip Docterz lacks whose money the register holds and that his back-date list
    does not carry is counted 'kept outside Docterz' by itself (a note; nothing written -- his own list rows keep S970's answer);
    a slip line neither billed nor in the register is a note (the evening's matter);
  * the three slip shapes the widened evening check (S972) names the same evening -- a line twice, parchi short, parchi over --
    make no morning card on a day whose export went through it;
  * register MORE, unexplained -> ONE card 'nf:' naming the day's Docterz patients with no paid bill (the export's Rs 0 lines and
    Docterz's clinical visits) -- whose was it? -- with 'Make the parchi' (the slip then settles by itself, S970);
  * register LESS, after refunds and radd -> when the gap is exactly one bill of one head and the other heads agree: reception's
    card 'less:' -- the register was written wrong (the register page), or one patient did not pay: the pick writes slip_adjust's
    own 'money never taken' radd on that patient's slip (pending his approval, as every radd); otherwise his line 'less:'.
  * breakdown(chk): the day's sum in one line for the clean push.
DAYCHK_REVENUE=0 puts the S970 morning back exactly as it was.

S978 (session S545, 28-Nov-2026; D1100 -- K2b of S537_MORNING_CHECK_FINAL_BUILD_PLAN; his "Next blank paper" 17:4x 28-Nov).
THE STAFF TAPS, on the morning's two money cards:
  * 'nf:' (register MORE): [Parchi banayein] -- a patient of the card, the service from the price-filtered list of the head (one
    is chosen for them) and the book's next number (the next blank paper, written for that patient and filed): the parchi is made
    by slip_log.log_slip itself, dated that day, and kept outside Docterz at once (nid 'outside' by the staff login when his list
    carries the slip; an OPD parchi of a patient Docterz holds at Rs 0 is placed by its 'lateslip' tick). Refused: a patient
    already billed of that head, a service not at the gap's price, a day older than 7. Its Undo voids that parchi (audited).
  * [Register galat likha -- theek karein] on 'nf:' and 'less:': the ONE register cell that holds the gap is set through
    clinic_register.s978_set_cell (audited as the Save is; the push re-run); Undo = the audited before-value. Never offered for
    cash when the drawer's count equals the register's cash.
  * [Refund tha (cash)] on 'less:': slip_adjust's own radd, how 'returned', tender cash, on the picked patient's one slip (F-1733).
  * [Pata nahi]: a 'dunno' tick -- the line leaves the staff list and goes to HIS push (register_push: 'pn:<line>').
  * [Sab ho gaya]: one tap writes the existing per-card ticks (missing / notbilled -> added; mode -> changed) -- no new state.
DAYCHK_TAPS=0 hides every new button (the K2a cards exactly as they were).
"""
import datetime as dt
import os

from flask import Blueprint, redirect, request

bp = Blueprint("day_check", __name__)
_db = _require = _audit = None
UNIT = "clinic"
SLIP_UNIT = "slips"
_done = False

DOCTERZ_USERS = ("shivani", "alisha", "shavez")          # D776: "All 3 should be able to do Docterz corrections"
PARCHI_USERS = ("shavez", "bhati")                      # slip_log.REPORT_USERS: Bhati does the slip work as Shavez does
TENDERS = ("cash", "upi", "card")
T_EN = {"cash": "cash", "upi": "UPI", "card": "card"}
T_HI = {"cash": "cash", "upi": "UPI", "card": "card"}
SEC_EN = {"consult": "consultation", "xray": "X-ray", "proc": "procedure"}
SEC_HI = {"consult": "consultation", "xray": "X-ray", "proc": "procedure"}
NOT_RIGHT = (("docterz_right", "Docterz sahi hai", "Docterz is right"),
             ("other", "Kuch aur", "something else"))      # never the words "split payment" (the owner, 13-Oct)
NOT_RIGHT_EN = {k: e for k, _h, e in NOT_RIGHT}
NOT_RIGHT_HI = {k: h for k, h, _e in NOT_RIGHT}

SCHEMA = """
CREATE TABLE IF NOT EXISTS day_check_tick (
  id      INTEGER PRIMARY KEY AUTOINCREMENT,
  day     TEXT NOT NULL,
  key     TEXT NOT NULL,
  act     TEXT NOT NULL,
  reason  TEXT NOT NULL DEFAULT '',
  pick    TEXT NOT NULL DEFAULT '',
  who     TEXT NOT NULL,
  at      TEXT NOT NULL,
  state   TEXT NOT NULL DEFAULT 'live' CHECK (state IN ('live','undone'))
);
CREATE INDEX IF NOT EXISTS day_check_tick_day ON day_check_tick(day, key);
"""


def init(app, db_getter, require_fn, audit_fn=None, unit="clinic"):
    """Mount only; touches no database (F-303)."""
    global _db, _require, _audit, UNIT
    _db, _require, _audit, UNIT = db_getter, require_fn, audit_fn, unit
    app.register_blueprint(bp)
    try:                                                  # S846: his 'Slips not in Docterz' page, beside this file
        import not_in_docterz as _s846_nid                # noqa: PLC0415
        _s846_nid.init(app, db_getter, require_fn, audit_fn)
    except Exception as _ex_s846:                         # noqa: BLE001 -- the day check works without it
        import sys as _sys                                # noqa: PLC0415
        print("not_in_docterz NOT mounted: %s" % _ex_s846, file=_sys.stderr)
    return bp


def ensure(con):
    global _done
    if _done:
        return
    con.executescript(SCHEMA)
    con.commit()
    _done = True


# ---------------------------------------------------------------- small helpers
def _now():
    return dt.datetime.now().replace(microsecond=0)


def _stamp():
    return _now().strftime("%Y-%m-%d %H:%M:%S")


def _esc(s):
    return (str(s if s is not None else "").replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))


def rs(p):
    return "Rs {:,}".format(int(round((p or 0) / 100.0)))


def _iso_ok(s):
    try:
        return dt.date.fromisoformat(s).isoformat() == s
    except (ValueError, TypeError):
        return False


def dm(iso):
    try:
        return dt.date.fromisoformat(iso).strftime("%d-%b")
    except (ValueError, TypeError):
        return iso or ""


def tender_of(mode):
    m = (mode or "").strip()
    if m == "Cash":
        return "cash"
    if m in ("Debit Card", "Credit Card"):
        return "card"
    if m in ("Online Payment", "Net Banking", "Patient APP", "Wallet"):
        return "upi"
    if m == "Split Payment":
        return "split"
    return "other" if m else ""


def _SL():
    try:
        import slip_log                                  # noqa: PLC0415
        return slip_log
    except Exception:                                    # noqa: BLE001
        return None


def _SA():
    try:
        import slip_adjust                               # noqa: PLC0415
        return slip_adjust
    except Exception:                                    # noqa: BLE001
        return None


def _CR():
    import clinic_register                               # noqa: PLC0415
    return clinic_register


def _has(con, table):
    return con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone() is not None


# ---------------------------------------------------------------- reading the four records
def _docterz(con, d):
    """(lines, legs) -- lines: every Docterz line of the day with its tender; legs: {clinic_id: [(mode, paise)]} of the
    bills paid two ways (clinic_day_tender)."""
    lines, legs = [], {}
    if not _has(con, "clinic_day_line"):
        return lines, legs
    if _has(con, "clinic_day_tender"):
        for r in con.execute("SELECT clinic_id, tender, amount_p FROM clinic_day_tender WHERE business_date=? ORDER BY rowid", (d,)):
            legs.setdefault(str(r["clinic_id"] or ""), []).append(((r["tender"] or "").strip(), int(r["amount_p"] or 0)))
    for r in con.execute("SELECT section, sn, patient, clinic_id, amount_p, mode FROM clinic_day_line WHERE business_date=? "
                         "ORDER BY section, sn", (d,)):
        cid = str(r["clinic_id"] or "")
        t = "legs" if cid in legs else tender_of(r["mode"])
        lines.append(dict(section=r["section"], sn=r["sn"], patient=(r["patient"] or "").strip(), cid=cid,
                          amount_p=int(r["amount_p"] or 0), mode=r["mode"] or "", tender=t))
    return lines, legs


def _units(paid_lines, legs):
    """Every payment as it was recorded: one unit per Docterz line, and for a bill paid two ways one unit per way, placed
    on its head the owner's way (13-Oct: "the 600 is the consultation and the rest is ... X-ray or procedure"). A
    'Wallet' unit is an online booking paid through Razorpay to another bank (12-Oct): it is UPI for the register and is
    never looked for in the clinic merchant's bank feed."""
    units = []
    for ln in paid_lines:
        if ln["tender"] != "legs":
            units.append(dict(ln, wallet=(ln["mode"].strip() == "Wallet")))
    for cid, lg in legs.items():
        mine = [ln for ln in paid_lines if ln["cid"] == cid and ln["amount_p"] > 0]
        mine.sort(key=lambda x: (x["section"] != "consult", x["sn"]))
        free = list(mine)
        for mode, amt in lg:
            hit = next((ln for ln in free if ln["amount_p"] == amt), None)
            if hit is None:
                hit = free[0] if free else (mine[0] if mine else None)
            if hit is not None and hit in free:
                free.remove(hit)
            base = hit or dict(section="consult", sn=0, patient="", cid=cid)
            units.append(dict(section=base["section"], sn=base["sn"], patient=base["patient"], cid=cid, amount_p=amt,
                              mode=mode, tender=tender_of(mode), wallet=(mode == "Wallet")))
    return units


def _register(con, d):
    """{(section, tender): paise} with dressing clubbed into procedures (the owner's ruling), or None."""
    if not _has(con, "clinic_register_day"):
        return None
    r = con.execute("SELECT * FROM clinic_register_day WHERE business_date=?", (d,)).fetchone()
    if r is None:
        return None
    out = {}
    for sec, col in (("consult", "cons"), ("xray", "xray"), ("proc", "proc"), ("proc", "dress")):
        for t in TENDERS:
            try:
                v = int(r["%s_%s_p" % (col, t)] or 0)
            except (IndexError, KeyError):
                v = 0
            out[(sec, t)] = out.get((sec, t), 0) + v
    return out


def _bank(con, d):
    """(total, [amounts], known, other_upi) -- the clinic merchant's UPI for the day; other UPI (a personal phone,
    clinic_money channel 5) is never in the bank and is taken out of the register's side before comparing."""
    try:
        total, known = _CR().bank_upi(con, d)
    except Exception:                                    # noqa: BLE001
        total, known = None, False
    amts = []
    if known:
        try:
            amts = [int(r[0] or 0) for r in con.execute("SELECT amount_p FROM upi_txn WHERE unit='clinic' AND txn_date=?", (d,))]
        except Exception:                                # noqa: BLE001
            amts = []
    oth = 0
    try:
        cm = _CR()._cm
        if cm is not None:
            oth = int(cm.other_upi_total_p(con, d) or 0)
    except Exception:                                    # noqa: BLE001
        oth = 0
    return total, amts, known, oth


def _parchi(con, d):
    """The day's parchis that count: state 'ok', with each X-ray / procedure line's expected money (rate - chhoot; a
    REJECTED chhoot puts the full rate back) and any radd (cancel) entry. Uses slip_log.day_slips when it is there."""
    if not _has(con, "slip"):
        return []
    SL = _SL()
    if SL is not None:
        rows = SL.day_slips(con, d)
    else:
        rows = [dict(r) for r in con.execute("SELECT * FROM slip WHERE day=? AND state<>'void' ORDER BY series, slip_no", (d,))]
        for r in rows:
            r["items"] = [dict(i) for i in con.execute("SELECT * FROM slip_item WHERE slip_id=? ORDER BY sort", (r["id"],))]
    adj, canc = {}, {}
    if _has(con, "slip_adjust"):
        ids = [it["id"] for r in rows for it in r.get("items", [])]
        if ids:
            for a in con.execute("SELECT * FROM slip_adjust WHERE item_id IN (%s) AND state<>'replaced' ORDER BY id"
                                 % ",".join("?" * len(ids)), ids):
                adj[a["item_id"]] = dict(a)
        for a in con.execute("SELECT * FROM slip_adjust WHERE kind='cancel' AND day=? AND state IN ('pending','approved') "
                             "ORDER BY id", (d,)):
            canc[a["slip_id"]] = dict(a)
    out, bal = [], set(_s1732(con, "covered", d))         # S1732: a line marked "pay later": nothing is expected on the slip's day
    for r in rows:
        if r["state"] != "ok":
            continue
        r["cancel"] = canc.get(r["id"])
        for it in r.get("items", []):
            a = adj.get(it["id"])
            disc = int(it.get("discount_p") or 0)
            if a and a["state"] == "rejected":
                disc = 0
            it["adjust"] = a
            it["expect_p"] = max(0, int(it.get("price_p") or 0) - disc)
            it["refund_p"] = (min(disc, int(a.get("amount_p") or 0))       # S999 (F-1813): the part given back in cash (in disc)
                              if (a and a.get("kind") == "discount" and a.get("state") in ("pending", "approved")
                                  and (a.get("refund_t") or "").strip().lower() == "cash") else 0)
            if it["id"] in bal:
                it["expect_p"], it["refund_p"], it["balance"] = 0, 0, True
        out.append(r)
    return out


def _s1732(con, fn, *a):
    """S1732 (D1760): one of slip_balance's readers; an empty answer when the file is not there. Never raises."""
    try:
        import slip_balance                              # noqa: PLC0415
        return getattr(slip_balance, fn)(con, *a)
    except Exception:                                    # noqa: BLE001
        return []


def _name(con, cid, lines, slip=None):
    for ln in lines:
        if ln["cid"] == cid and ln["patient"]:
            return ln["patient"]
    if slip is not None:
        if slip.get("no_id_name"):
            return slip["no_id_name"]
        if slip.get("name_seen"):
            return slip["name_seen"]
    SL = _SL()
    if SL is not None and cid:
        try:
            p = SL.patient(con, cid)
            if p:
                return p[0]
        except Exception:                                # noqa: BLE001
            pass
    return ""


def _item_word(it):
    return (it.get("name") or "") + ((" " + it["side"]) if it.get("side") else "")


# ---------------------------------------------------------------- the check
S846_WORDS = {"entered": ("entered in Docterz back-dated by Dr Manoj (not in this day's export yet)",
                          "Dr Manoj ne Docterz mein purani tareekh se daal diya"),
              "outside": ("kept outside Docterz by Dr Manoj", "Dr Manoj: Docterz ke bahar"),
              "free": ("free / staff / home (Dr Manoj)", "free / staff / ghar (Dr Manoj)"),
              "wrong": ("wrong slip (Dr Manoj)", "galat parchi (Dr Manoj)")}


def _s846_marks(con, d):
    """S846 (the owner, 16-Nov-2026): his answers on 'Slips not in Docterz' -- {(slip_id, kind): act}. {} when absent."""
    try:
        import not_in_docterz                         # noqa: PLC0415
        return not_in_docterz.marks_for_day(con, d)
    except Exception:                                    # noqa: BLE001 -- the day check stands without it
        return {}


def _s846_act(marks, w):
    s = w.get("slip") or {}
    if not marks or not s.get("id") or w.get("partial"):          # S474 review: a part-billed line is never his
        return None
    return marks.get((s["id"], "opd" if w.get("opd") else w.get("section")))


def _s846_note(w, act, who=""):
    en, hi = S846_WORDS.get(act, (act, act))
    wl = (who or "").strip().lower()
    if wl == "auto" and act == "outside":                 # S970: answered by itself -- the slip is made, the register holds it
        en, hi = "kept outside Docterz automatically (the slip was made)", "Docterz ke bahar, apne aap (parchi bani)"
    elif wl and wl != "manoj":                            # S962: a staff login's answer is named as theirs, never as his
        if act == "free":
            en, hi = "money never taken (%s)" % wl.title(), "paise liye hi nahi (%s)" % wl.title()
        else:
            en, hi = en.replace("Dr Manoj", wl.title()), hi.replace("Dr Manoj", wl.title())
    return ("%s %s · %s — %s" % (rs(w["amount"]), w["what_en"], _who_en(w["name"], w["cid"]), en),
            "%s %s · %s — %s" % (rs(w["amount"]), w["what_hi"], _who_en(w["name"], w["cid"]), hi))


# ---------------------------------------------------------------- S962 (D1080): the Morning Match
S962 = "S962.1"
REMIND_GAP_H = 3                                         # "Dr sahab ko yaad dilayein": once in three hours, across the days
NID_PAGE = "/finance/clinic/not-in-docterz"
LIVE_DB = os.environ.get("EVCHK_LIVE_DB", "/root/finance/finance.db")
PORTAL_DIR = os.environ.get("RING_PORTAL_DIR", "/root/portal")
PUSHER = None                                            # the walk hands in a stub: (who, title, body, url, tag) -> (sent, why)
REFUND_EN = {"billed_ret": "billed · refunded", "billed_nt": "billed · money never taken", "cancelled_ret": "cancelled · refunded"}
REFUND_HI = {"billed_ret": "bill raha · paise lautaye", "billed_nt": "bill raha · paise liye hi nahi",
             "cancelled_ret": "bill bhi cancel · paise lautaye"}


def _s962_items(con, slip_id):
    """[(kind, expected paise, word)] of one slip's X-ray / procedure lines (a REJECTED chhoot puts the full rate back)."""
    try:
        its = [dict(r) for r in con.execute("SELECT * FROM slip_item WHERE slip_id=? ORDER BY sort", (slip_id,))]
    except Exception:                                    # noqa: BLE001
        return []
    rej = set()
    if its and _has(con, "slip_adjust"):
        try:
            rej = {r[0] for r in con.execute("SELECT item_id FROM slip_adjust WHERE state='rejected' AND item_id IN (%s)"
                                             % ",".join("?" * len(its)), [i["id"] for i in its])}
        except Exception:                                # noqa: BLE001
            rej = set()
    out = []
    for it in its:
        if it.get("kind") in ("xray", "proc"):
            disc = 0 if it["id"] in rej else int(it.get("discount_p") or 0)
            out.append((it["kind"], max(0, int(it.get("price_p") or 0) - disc), _item_word(it)))
    return out


def _cancels(con, d):
    """S962: the day's radd after billing (slip_adjust kind 'cancel', pending or approved -- an approved one has taken its slip
    out of the day's parchis), each with its slip's own money. [] when anything cannot be read."""
    if not (_has(con, "slip_adjust") and _has(con, "slip")):
        return []
    try:
        rows = [dict(r) for r in con.execute("SELECT * FROM slip_adjust WHERE kind='cancel' AND day=? AND state IN "
                                             "('pending','approved') ORDER BY id", (d,))]
    except Exception:                                    # noqa: BLE001
        return []
    out, fee, seen = [], None, set()
    for a in rows:
        if a["slip_id"] in seen:
            continue
        s = con.execute("SELECT * FROM slip WHERE id=?", (a["slip_id"],)).fetchone()
        if s is None:
            continue
        seen.add(a["slip_id"])
        s = dict(s)
        if s["series"] == "opd":
            if fee is None:
                try:
                    fee = int(_SL().usual_fee(con, d) or 0) if _SL() is not None else 0
                except Exception:                        # noqa: BLE001
                    fee = 0
            items = [("consult", fee, "")]
        else:
            items = _s962_items(con, s["id"])
        how = (a.get("cancel_how") or "").strip()
        out.append(dict(slip_id=s["id"], series=s["series"], slip_no=s["slip_no"],
                        cid=str(a.get("clinic_id") or s.get("clinic_id") or "").strip(), how=how,
                        tender=((a.get("refund_t") or "").strip().lower() if how == "returned" else ""), state=a["state"],
                        made_by=a.get("made_by") or "", made_at=a.get("made_at") or "",
                        paid=(s.get("paid_mode") or "").strip().lower(), items=items, amount=sum(x[1] for x in items),
                        name=(s.get("name_seen") or s.get("no_id_name") or "").strip()))
    return out


def _s962_hold(lines, slips, cancels):
    """S962 (F-1678): the Docterz lines each radd covers. As clinic_money's S442 takes an approved radd's line out: an OPD radd
    covers one consultation of its ID; an X-ray/procedure radd that ID's X-ray and procedure lines -- unless the ID has another
    live parchi of that kind that day, when only lines of the radd's own amounts are taken.
    The register's book is written NET of a refund (read on the 23-Oct database: a refunded fee was never written), so a
    radd's line Docterz still bills is taken out of Docterz's side -- refunded or never taken alike, as clinic_money's S442
    takes it out of the expected cash / UPI; a radd Docterz cancelled too moves nothing. -> (held {(section, sn): cancel},
    refunds [the matched radds])."""
    held, refunds = {}, []
    live_opd, live_xp, live_it = {}, set(), {}
    for s in slips:
        if s.get("cancel") or not s.get("clinic_id"):
            continue
        if s["series"] == "opd":
            live_opd[s["clinic_id"]] = live_opd.get(s["clinic_id"], 0) + 1
        else:
            live_xp.add(s["clinic_id"])
            for it in s.get("items", []):
                k = (s["clinic_id"], it.get("kind"), int(it.get("expect_p") or 0))
                live_it[k] = live_it.get(k, 0) + 1
    for c in cancels:
        cid = c["cid"]
        mine = [ln for ln in lines if cid and ln["cid"] == cid and ln["amount_p"] > 0 and (ln["section"], ln["sn"]) not in held]
        take = []
        if c["series"] == "opd":
            cons = [ln for ln in mine if ln["section"] == "consult"]
            if len(cons) > live_opd.get(cid, 0):
                take = cons[:1]
        else:
            xp = [ln for ln in mine if ln["section"] in ("xray", "proc")]
            if cid in live_xp:                           # cold review: a line only while Docterz has more of that kind and
                for kind, amt, _w in c["items"]:         # amount than the live parchis of the ID carry
                    same = [ln for ln in xp if ln["section"] == kind and ln["amount_p"] == amt and ln not in take]
                    if len(same) > live_it.get((cid, kind, amt), 0):
                        take.append(same[0])
            else:
                take = xp
        for ln in take:
            held[(ln["section"], ln["sn"])] = c
        if c["how"] != "returned" and not take:
            continue                                     # money never taken and no Docterz bill: nothing to match
        t_back = c["tender"] if c["tender"] in TENDERS else ""
        word = ("billed_ret" if c["how"] == "returned" else "billed_nt") if take else "cancelled_ret"
        refunds.append(dict(c, kept=bool(take), billed=sum(ln["amount_p"] for ln in take), t_back=t_back, word=word,
                            shown=(sum(ln["amount_p"] for ln in take) if take else c["amount"]),
                            pname=(take[0]["patient"] if take and take[0]["patient"] else c["name"])))
    return held, refunds


def _s962_legs(legs, held_lines, paid_lines):
    """Cold review (S962): a bill paid two ways (clinic_day_tender) whose radd's line is out of Docterz's side -- that line's
    amount comes off the ID's legs -- a leg of the same amount in the refund's own tender first, then any leg of that amount,
    else the legs reduced, the refund's tender first, then the largest -- and an ID with no live line of any amount left loses its
    legs altogether. held_lines: [(line, its radd)]."""
    out = {k: list(v) for k, v in legs.items()}
    for ln, c in held_lines:
        lg = out.get(ln["cid"])
        if not lg:
            continue
        due = int(ln["amount_p"] or 0)
        tb = c.get("tender") if c.get("how") == "returned" else ""
        i = next((j for j, (m, a) in enumerate(lg) if a == due and tb and tender_of(m) == tb), None)
        if i is None:
            i = next((j for j, (_m, a) in enumerate(lg) if a == due), None)
        if i is not None:
            lg.pop(i)
            continue
        for j in sorted(range(len(lg)), key=lambda x: (0 if (tb and tender_of(lg[x][0]) == tb) else 1, -lg[x][1])):
            if due <= 0:
                break
            m, a = lg[j]
            cut = min(a, due)
            lg[j] = (m, a - cut)
            due -= cut
        out[ln["cid"]] = [(m, a) for m, a in lg if a > 0]
    return {k: v for k, v in out.items() if v and any(ln["cid"] == k and ln["amount_p"] > 0 for ln in paid_lines)}


def _s962_add(rows, r):
    """One back-date row per (slip, kind), as his list and its answers work (re-look): two lines of one slip's kind are joined;
    the row counts as in the register when any part of it is; 'allp' (S970) only when every part is."""
    for x in rows:
        if x["slip_id"] == r["slip_id"] and x["kind"] == r["kind"]:
            x["amount"] += r["amount"]
            x["what_en"] = "%s + %s" % (x["what_en"], r["what_en"])
            x["what_hi"] = "%s + %s" % (x["what_hi"], r["what_hi"])
            x["placed"] = x["placed"] or r["placed"]
            x["allp"] = x.get("allp", x["placed"]) and bool(r["placed"])
            x["tender"] = x["tender"] or r["tender"]
            return
    r["allp"] = bool(r["placed"])
    rows.append(r)


def _s962_nid_keys(con, d):
    """{(slip_id, kind)} -- the day's rows of his 'Slips not in Docterz' list (answered or not). set() when it cannot be read:
    then every slip keeps its staff card, as before S962."""
    try:
        import not_in_docterz                            # noqa: PLC0415
        return {(r["slip_id"], r["kind"]) for r in not_in_docterz.rows(con, d, d)}
    except Exception:                                    # noqa: BLE001
        return set()


def _s962_mark_who(con, d):
    """{(slip_id, kind): who} -- who gave each live answer of the day on the 'not in Docterz' list. {} when absent."""
    try:
        if not _has(con, "nid_mark"):
            return {}
        return {(m[0], m[1]): (m[2] or "") for m in con.execute("SELECT slip_id, kind, who FROM nid_mark WHERE day=? AND state='live'", (d,))}
    except Exception:                                    # noqa: BLE001
        return {}


def _s962_mkey(w):
    s = w.get("slip") or {}
    return (s.get("id"), "opd" if w.get("opd") else w.get("section"))


def _s962_live(con):
    try:
        path = con.execute("PRAGMA database_list").fetchone()[2]
        return bool(path) and os.path.realpath(path) == os.path.realpath(LIVE_DB)
    except Exception:                                    # noqa: BLE001
        return False


def _s962_push(con, who, title, body, url, tag):
    """(sent, why) through the call-back clock's own Web Push to his own devices (never the staff ntfy topic) -- only from
    the live database: a walk or a copy pushes nothing (A-D147)."""
    if PUSHER is not None:
        return PUSHER(who, title, body, url, tag)
    if not _s962_live(con):
        return 0, "not the live database"
    try:
        import sys                                       # noqa: PLC0415
        if PORTAL_DIR not in sys.path:
            sys.path.insert(0, PORTAL_DIR)
        import callback_clock as cc                      # noqa: PLC0415
        pusher = cc.get_pusher(None)
        if pusher is None:
            return 0, "no push road"
        s, _f = cc.push(pusher, list(who), title, body, url, tag)   # his own devices only: never the staff topic
        return s, ("" if s else "no device of his took it")
    except Exception as ex:                              # noqa: BLE001
        return 0, "send: %s" % str(ex)[:80]


def _s962_last_remind(con):
    try:
        r = con.execute("SELECT who, at FROM day_check_tick WHERE act='remind' AND state='live' AND reason IN ('sent','sending') "
                        "ORDER BY at DESC, id DESC LIMIT 1").fetchone()
        return dict(r) if r else None
    except Exception:                                    # noqa: BLE001
        return None


# ---------------------------------------------------------------- S977 (D1099, D1100): the morning as a revenue match (K2a)
S977 = "S977.1"
S972_FROM = "2026-11-27 19:50:00"                        # the evening check names the slip shapes from S972's install


def revenue_on():
    """S977: register total against Docterz total only (DAYCHK_REVENUE=0 -> the S970 morning as it was)."""
    try:
        import evening_check as _ev                      # noqa: PLC0415 -- the one settings reader (portal_config, then env)
        v = _ev.cfg("DAYCHK_REVENUE", "1")
    except Exception:                                    # noqa: BLE001
        v = os.environ.get("DAYCHK_REVENUE", "1")
    return str(v or "1").strip().lower() not in ("0", "off", "no", "false")


def _s977_shapes(s):
    out = set()
    for x in str(s or "").split(","):
        parts = x.split(":")
        if len(parts) == 3 and parts[1].isdigit():
            out.add((int(parts[1]), parts[2]))
    return out


def _s977_reached(sent):
    """True when an evening push reached somebody: 'sent N, failed F, ntfy K' with N or K above 0."""
    import re as _re                                     # noqa: PLC0415
    m = _re.match(r"sent (\d+), failed \d+, ntfy (\d+)", str(sent or ""))
    return bool(m) and (int(m.group(1)) > 0 or int(m.group(2)) > 0)


def _s977_evening_told(con, d):
    """{(slip_id, kind)} the widened evening check (S972) told reception about, AS THE DAY'S LAST EXPORT LEFT IT (second look):
    newest first -- a clean / cleared export: nothing still told; 'quiet' (clean again; its shapes empty) narrows to its lines and looks
    further back; 'missing' that reached somebody: its lines (within any later 'quiet' row's); one that reached nobody: nothing.
    set() when unreadable -- then the morning keeps its cards."""
    try:
        if not _has(con, "evening_check_push"):
            return set()
        cur = None
        for r in con.execute("SELECT outcome, sent, shapes FROM evening_check_push WHERE day=? AND at>=? AND outcome IN "
                             "('missing','clean','cleared','quiet') ORDER BY at DESC, export_id DESC", (d, S972_FROM)):
            if r[0] in ("clean", "cleared"):
                return set()
            sh = _s977_shapes(r[2])
            if r[0] == "quiet":
                cur = sh if cur is None else (cur & sh)
                continue
            if not _s977_reached(r[1]):
                return set()
            return sh if cur is None else (sh & cur)
        return set()
    except Exception:                                    # noqa: BLE001
        return set()


def _s977_cands(con, d, lines):
    """The day's Docterz patients with no paid bill -- the export's Rs 0 lines, then Docterz's clinical visits: [(cid, name)]."""
    paid = {ln["cid"] for ln in lines if ln["cid"] and ln["amount_p"] > 0}
    out, seen = [], set()
    for ln in lines:
        c = ln["cid"]
        if c and c not in paid and c not in seen:
            seen.add(c)
            out.append((c, ln["patient"]))
    if _has(con, "patient_visit"):
        try:
            vis = [str(r[0]).strip() for r in con.execute("SELECT DISTINCT clinic_id FROM patient_visit WHERE visit_date=? AND "
                                                          "clinic_id IS NOT NULL AND clinic_id<>'' ORDER BY clinic_id", (d,))]
        except Exception:                                # noqa: BLE001
            vis = []
        for c in vis:
            if c and c not in paid and c not in seen:
                seen.add(c)
                out.append((c, _name(con, c, lines)))
    return out


def _s977_names(cands, most=9):
    s = ", ".join(_who_en(nm, c) for c, nm in cands[:most])
    return s + ((" +%d" % (len(cands) - most)) if len(cands) > most else "")


def _s977_secs(sdelta):
    secs = {}
    for (s, _t), v in sdelta.items():
        secs[s] = secs.get(s, 0) + v
    return secs


def _s977_left(con, d, cards, delta, sdelta, paid_lines, lines):
    """S977 (K2.2, K2.3): what the money leaves after every slip, refund and radd -- one card, by the sign of the one figure."""
    left = sum(delta.values())
    secs = _s977_secs(sdelta)
    if left > 0:                                         # register MORE: whose money was it?
        t = max(TENDERS, key=lambda x: delta[x])
        pos = sorted(((v, s) for s, v in secs.items() if v > 0 and s in SEC_EN), reverse=True)
        sec = pos[0][1] if pos else "consult"
        cands = _s977_cands(con, d, lines)
        who_en = ("Patients of the day with no paid bill: %s" % _s977_names(cands)) if cands else "Every patient of the day has a paid bill"
        who_hi = ("Din ke bina-bill mareez: %s" % _s977_names(cands)) if cands else "Din ke sab mareez ka bill hai"
        cards.append(_card("notfound", "nf:%s:%d" % (sec, left), left, d, who="docterz", tender=t, section=sec, cands=cands,
                           cell=((sec, t) if sdelta.get((sec, t), 0) == left else None),   # S978: the register one-tap
                           en="%s %s — in the register, not in Docterz. %s — whose was it? Make the parchi; it is kept outside "
                              "Docterz by itself (no Docterz edit)" % (rs(left), SEC_EN[sec], who_en),
                           hi="%s %s — register mein hai, Docterz mein nahi. %s — kiska tha? Parchi banaiye; Docterz ke bahar "
                              "apne aap (Docterz nahi badalna)" % (rs(left), SEC_HI[sec], who_hi)))
    elif left < 0:                                       # register LESS, after refunds and radd
        g = -left
        one = [s for s, v in secs.items() if v == -g and s in SEC_EN]
        rest_ok = len(one) == 1 and all(v == 0 for s, v in secs.items() if s != one[0])
        same = [ln for ln in paid_lines if rest_ok and ln["section"] == one[0] and ln["amount_p"] == g
                and ln["tender"] in TENDERS + ("legs",)] if one else []
        if same:
            sec = one[0]
            heads = [ln for ln in paid_lines if ln["section"] == sec and ln["amount_p"] > 0]
            dsum = sum(ln["amount_p"] for ln in heads)
            cands, seen = [], set()
            for ln in same:
                if ln["cid"] and ln["cid"] not in seen:
                    seen.add(ln["cid"])
                    cands.append((ln["cid"], ln["patient"]))
            cards.append(_card("less", "less:%s:%d" % (sec, g), g, d, who="docterz", section=sec, cands=cands,
                               cell=_s978_lcell(sdelta, sec, g),   # S978: the register one-tap
                               en="Docterz has %s %s more than the register (%d bills, %s; register %s) — was the register "
                                  "written wrong, or did one patient not pay: who?" % (SEC_EN[sec], rs(g), len(heads), rs(dsum), rs(dsum - g)),
                               hi="Docterz mein %s %s zyada (%d bill, %s; register %s) — register galat likha, ya ek mareez ne "
                                  "paise nahi diye — kaun?" % (SEC_HI[sec], rs(g), len(heads), rs(dsum), rs(dsum - g))))
        else:
            cards.append(_card("hand", "less:%d" % g, g, d,
                               en="Docterz has %s more than the register — not explained (refunds and radd already counted)" % rs(g),
                               hi="Docterz mein register se %s zyada — pata nahi (wapsi aur radd gine ja chuke)" % rs(g)))
    return left


# ---------------------------------------------------------------- S978 (K2b): the staff taps
LATE_ACT = "lateslip"            # a parchi made from the 'nf:' card -- pick = the slip's id, reason = its head
REGFIX_ACT = "regfix"            # a register cell set from a card -- reason = the field, pick = 'before>after' (paise)
DUNNO_ACT = "dunno"              # 'Pata nahi': the line leaves the staff list and goes to his push (register_push 'pn:')
REG_SEC = {"consult": "cons", "xray": "xray", "proc": "proc"}
SEC_OF_REG = {v: k for k, v in REG_SEC.items()}
SEC_SERIES = {"consult": "opd", "xray": "xp", "proc": "xp"}


def taps_on():
    """S978: the staff taps (DAYCHK_TAPS=0 hides them -- the K2a cards exactly as they were)."""
    try:
        import evening_check as _ev                      # noqa: PLC0415 -- the one settings reader (portal_config, then env)
        v = _ev.cfg("DAYCHK_TAPS", "1")
    except Exception:                                    # noqa: BLE001
        v = os.environ.get("DAYCHK_TAPS", "1")
    return str(v or "1").strip().lower() not in ("0", "off", "no", "false")


def _s978_late_ids(con, d):
    """{slip_id} of the parchis made from the day's 'nf:' card, not undone. set() when unreadable."""
    try:
        if not _has(con, "day_check_tick"):
            return set()
        return {int(r[0]) for r in con.execute("SELECT pick FROM day_check_tick WHERE day=? AND act=? AND state='live'",
                                                (d, LATE_ACT)) if str(r[0] or "").isdigit()}
    except Exception:                                    # noqa: BLE001
        return set()


def _s978_lcell(sdelta, sec, g):
    """The one (section, tender) cell that is short by exactly the gap, or None."""
    ts = [t for t in TENDERS if sdelta.get((sec, t), 0) == -g]
    return (sec, ts[0]) if len(ts) == 1 else None


def _s978_push(con, d):
    """The day's push re-run at once (the register's own S968 spawn) -- never a reason for a tap to fail."""
    try:
        _CR()._s968_spawn(con, d)
    except Exception:                                    # noqa: BLE001
        pass


def _s978_cash_ok(con, d, kind, g):
    """A cash figure may be fixed from the card only when the drawer was not counted, or when the fix makes the day's handover
    (the register's cash + physio + the float, S249) equal the count (review M1). Unreadable: never."""
    try:
        CR = _CR()
        dr = CR.drawer_row(con, d)
        if dr is None or dr["counted_p"] is None:
            return True
        exp = CR.expected_handover_p(con, d)
        if exp is None:
            return False
        after = int(exp) - g if kind == "notfound" else int(exp) + g
        return int(dr["counted_p"]) == after
    except Exception:                                    # noqa: BLE001
        return False


def _s978_fixes(con, d):
    """The day's register cells set from this check and not undone: [{field, was, now, who}] (his push, review S6)."""
    out = []
    try:
        if not _has(con, "day_check_tick"):
            return out
        for r in con.execute("SELECT reason, pick, who, state FROM day_check_tick WHERE day=? AND act=? ORDER BY id",
                             (d, REGFIX_ACT)):
            try:
                was, now = (int(x) for x in str(r[1] or "").split(">"))
            except ValueError:
                continue
            out.append({"field": str(r[0] or ""), "was": was, "now": now, "who": str(r[2] or ""), "undone": r[3] == "undone"})
    except Exception:                                    # noqa: BLE001
        return []
    return out


def _s978_cell(con, c, d):
    """(field, before_p, after_p) of the ONE register cell a 'nf:' / 'less:' card's gap sits in, or None (no single cell; the cash
    proven by the drawer's count; the register not saved; a figure that would fall below zero)."""
    cell = c.get("cell")
    if not cell or cell[0] not in REG_SEC or cell[1] not in TENDERS or c.get("kind") not in ("notfound", "less"):
        return None
    if not _late_ok(d):                                  # review S2: the staff's week, as the late parchi
        return None
    try:
        row = _CR().register_row(con, d)
    except Exception:                                    # noqa: BLE001
        row = None
    if row is None:
        return None
    field = "%s_%s_p" % (REG_SEC[cell[0]], cell[1])
    try:
        was = int(row[field] or 0)
    except (IndexError, KeyError):
        return None
    g = int(c.get("amount") or 0)
    now = was - g if c["kind"] == "notfound" else was + g
    if g <= 0 or now < 0:
        return None
    if cell[1] == "cash" and not _s978_cash_ok(con, d, c["kind"], g):   # review M1: the drawer's count decides
        return None
    return field, was, now


def _s978_regbtn(con, c, d, english):
    x = _s978_cell(con, c, d)
    if x is None:
        return ""
    field, was, now = x
    sec, t = c["cell"]
    lab = ("The register was written wrong — fix it: %s %s %s → %s" % (SEC_EN[sec], T_EN[t], rs(was), rs(now)) if english else
           "Register galat likha — theek karein: %s %s %s → %s" % (SEC_HI[sec], T_HI[t], rs(was), rs(now)))
    return _btn(d, c["key"], "regfix", lab, "x",
                "<input type='hidden' name='field' value='%s'><input type='hidden' name='was' value='%d'>"
                "<input type='hidden' name='now' value='%d'>" % (field, was, now))


def _s978_services(con, d, sec, amount_p):
    """[(value, label)] of the services of the head at exactly the gap's price -- the price-filtered list (review Q2)."""
    SL = _SL()
    if SL is None or amount_p <= 0:
        return []
    if sec == "consult":
        try:
            fee = int(SL.usual_fee(con, d) or 0)
        except Exception:                                # noqa: BLE001
            fee = 0
        return [("opd", "Consultation %s" % rs(fee))] if fee and fee == amount_p else []
    try:
        xr, pr = SL.services(con)
    except Exception:                                    # noqa: BLE001
        return []
    return [(str(s["id"]), "%s %s" % (s["name"], rs(s["price_p"]))) for s in (xr if sec == "xray" else pr)
            if int(s["price_p"]) == amount_p]


def _s978_next_no(con, series):
    SL = _SL()
    try:
        return SL.next_no(con, series) if SL is not None else None
    except Exception:                                    # noqa: BLE001
        return None


def _s978_nf_btns(con, c, u, english, d):
    """S978 (K2.2): the 'nf:' card's three taps -- the late parchi, the register one-tap, 'Pata nahi'."""
    out = []
    sec, g = c.get("section") or "consult", int(c.get("amount") or 0)
    cands = c.get("cands") or []
    svcs = _s978_services(con, d, sec, g)
    if cands and svcs and _late_ok(d):
        series = SEC_SERIES.get(sec, "xp")
        no = _s978_next_no(con, series)
        pk = "".join("<option value='%s'>%s</option>" % (_esc(cid), _esc(_who_en(nm, cid))) for cid, nm in cands)
        sv = "".join("<option value='%s'%s>%s</option>" % (_esc(v), " selected" if len(svcs) == 1 else "", _esc(lab))
                     for v, lab in svcs)
        out.append(
            "<form method='post' action='/finance/clinic/check/%s/act' class='s978'>"
            "<input type='hidden' name='key' value='%s'><input type='hidden' name='act' value='lateslip'>"
            "<label>%s</label><select name='pick' class='rs'>%s</select>"
            "<label>%s</label><select name='svc' class='rs'>%s</select>"
            "<label>%s</label><input name='no' class='rs' inputmode='numeric' value='' placeholder='%s'>"
            "<button type='submit' class='tb'>%s</button></form>" % (
                d, _esc(c["key"]), "Whose was it?" if english else "Kiska tha?", pk,
                "What was done?" if english else "Kya hua?", sv,
                "Slip number — the number printed on the blank slip you take from the book (write it for this patient and file it)"
                if english else "Parchi number — book se jo khaali parchi li, us par chhapa number (is mareez ke naam likh kar rakhein)",
                ("" if no is None else (("next: %d" if english else "agla: %d") % no)),
                "Make the slip" if english else "Parchi banayein"))
    if can_parchi(u) and _late_ok(d):                    # another patient, or no single service at this price: the parchi page
        out.append("<a class='tb' href='/finance/slips?s=%s&day=%s'>%s</a>" % (
            SEC_SERIES.get(sec, "xp"), d, "The parchi page" if english else "Parchi page"))
    rb = _s978_regbtn(con, c, d, english)
    out.append(rb or "<a class='tb x' href='/finance/clinic/register/%s'>%s</a>" % (
        d, "The register was written wrong" if english else "Register galat likha"))
    out.append(_btn(d, c["key"], "dunno", "Don't know" if english else "Pata nahi", "x"))
    return out


def _s978_late(con, d, card, f, who, english):
    """S978 (K2.2): the late parchi from the 'nf:' card, by slip_log's own path, dated that day, kept outside Docterz. -> (ok, er)."""
    SL = _SL()
    if SL is None:
        return "", ("The parchi book is not reachable — tell Dr Manoj." if english else "Parchi book nahi mili — Dr sahab ko batayein.")
    pick = "".join(ch for ch in str(f.get("pick") or "") if ch.isalnum())[:12]
    if not pick or pick not in [cid for cid, _n in (card.get("cands") or [])]:
        return "", ("Pick a patient from the list." if english else "List mein se mareez chuniye.")
    if not _late_ok(d):
        return "", ("Older than 7 days — the parchi can no longer be made." if english else "7 din se purani — parchi ab nahi ban sakti.")
    sec, g = card.get("section") or "consult", int(card.get("amount") or 0)
    lines, _legs = _docterz(con, d)
    if any(ln["cid"] == pick and ln["section"] == sec and ln["amount_p"] > 0 for ln in lines):
        return "", (("This patient is already billed for %s — tap 'Don't know'." % SEC_EN.get(sec, sec)) if english else
                    ("Is mareez ka %s bill pehle se hai — 'Pata nahi' dabaiye." % SEC_HI.get(sec, sec)))
    svc = str(f.get("svc") or "")
    if svc not in [v for v, _l in _s978_services(con, d, sec, g)]:
        return "", (("That service is not at %s." % rs(g)) if english else ("Yeh kaam %s ka nahi hai." % rs(g)))
    series = SEC_SERIES.get(sec, "xp")
    items = []
    if series == "opd":
        if any(str(s.get("clinic_id") or "") == pick for s in _parchi(con, d) if s["series"] == "opd"):
            return "", ("This patient already has an OPD parchi that day — tap 'Don't know'." if english else
                        "Is mareez ki us din ki OPD parchi pehle se hai — 'Pata nahi' dabaiye.")
    else:
        xr, pr = SL.services(con)
        s = next((x for x in (xr if sec == "xray" else pr) if str(x["id"]) == svc), None)
        if s is None or int(s["price_p"]) != g:
            return "", (("That service is not at %s." % rs(g)) if english else ("Yeh kaam %s ka nahi hai." % rs(g)))
        items = [dict(kind=sec, service_id=s["id"], name=s["name"], side="", price_p=int(s["price_p"]))]
    raw = "".join(ch for ch in str(f.get("no") or "") if ch.isdigit())[:7]
    if not raw:
        return "", ("Write the slip number." if english else "Parchi number likhein.")
    nx = _s978_next_no(con, series)                      # review M3: only a blank paper of the book (the next number, or up to
    ok_no = nx is not None and int(nx) <= int(raw) <= int(nx) + SL.GAP_LIMIT   # GAP_LIMIT above it) skips the number checks
    try:
        sid, _note = SL.log_slip(con, who, series, int(raw), pick, "", items, confirm_gap=ok_no, day=d)
    except Exception as ex:                              # noqa: BLE001 -- slip_log's own refusals (number taken, book) as they are
        try:
            con.rollback()
        except Exception:                                # noqa: BLE001
            pass
        return "", str(ex)[:200]
    try:
        add_tick(con, d, "late:%d" % sid, LATE_ACT, who, reason=sec, pick=str(sid))
    except Exception:                                    # noqa: BLE001 -- review S1: never a parchi the check cannot see
        voided = False
        try:
            con.rollback()
            con.execute("UPDATE slip SET state='void', note=?, updated_by=?, updated_at=? WHERE id=? AND state='ok'",
                        ("not kept: the day check could not record it (S978)", who, _stamp(), sid))
            con.commit()
            voided = con.execute("SELECT state FROM slip WHERE id=?", (sid,)).fetchone()[0] == "void"
            if voided:
                _audit_safe(con, "slip", sid, "slip_void", {"state": "ok"}, {"state": "void", "why": "S978 tick not recorded"}, who)
        except Exception:                                # noqa: BLE001
            voided = False
        if voided:
            return "", ("It could not be recorded — nothing was kept; try again." if english else
                        "Likha nahi ja saka — kuch nahi bana; dobara dabaiye.")
        return "", (("Parchi %s was made but the check could not record it — tell Dr Manoj." % raw) if english else
                    ("Parchi %s bani par jaanch mein likhi nahi gayi — Dr sahab ko batayein." % raw))
    try:                                                 # his list carries it: answered 'kept outside Docterz' by this login
        import not_in_docterz as _nid                    # noqa: PLC0415
        _nid.mark(con, who, sid, "opd" if series == "opd" else sec, "outside")
    except Exception:                                    # noqa: BLE001 -- Docterz holds the patient (Rs 0): the late tick places it
        try:
            con.rollback()
        except Exception:                                # noqa: BLE001
            pass
    _s978_push(con, d)
    return (("Parchi %s made for that day and kept outside Docterz — the day matches by itself." % raw) if english else
            ("Parchi %s us din ki bani, Docterz ke bahar — din apne aap mil jayega." % raw)), ""


def _s978_regfix(con, d, card, f, who, english):
    """S978 (K2.4): the one register cell set through clinic_register's own audited write. -> (ok, er)."""
    x = _s978_cell(con, card, d)
    if x is None:
        return "", ("The register cannot be fixed from here — open the register." if english else
                    "Yahan se register theek nahi hoga — register kholiye.")
    field, was, now = x
    if str(f.get("field") or "") != field or str(f.get("was") or "") != str(was) or str(f.get("now") or "") != str(now):
        return "", ("The register has changed — the page is fresh now." if english else "Register badal chuka — page naya hai.")
    got = _CR().s978_set_cell(con, d, field, now, who)
    # review M2: the tick is the FIX's, never the card's -- a gap that comes back is a fresh line, pushed again
    try:
        add_tick(con, d, "regfix:%s:%d>%d" % (field, got, now), REGFIX_ACT, who, reason=field, pick="%d>%d" % (got, now))
    except Exception:                                    # noqa: BLE001 -- second look S5: never a fix the check cannot undo
        try:
            con.rollback()
            _CR().s978_set_cell(con, d, field, got, who, why="day check S978: put back, the fix could not be recorded")
        except Exception:                                # noqa: BLE001
            return "", ("The register changed but the check could not record it — tell Dr Manoj." if english else
                        "Register badla par jaanch mein likha nahi gaya — Dr sahab ko batayein.")
        return "", ("It could not be recorded — the register is as it was; try again." if english else
                    "Likha nahi ja saka — register pehle jaisa hai; dobara dabaiye.")
    return (("Register corrected: %s → %s." % (rs(got), rs(now))) if english else
            ("Register theek kiya: %s → %s." % (rs(got), rs(now)))), ""


def _s978_undo(con, d, a, tid, u, who, english):
    """S978: Undo of a late parchi (voided, audited; his-list answer undone) or of a register fix (the audited before-value)."""
    ensure(con)
    t = con.execute("SELECT * FROM day_check_tick WHERE id=? AND day=? AND state='live'", (tid, d)).fetchone()
    if t is None or t["act"] != (LATE_ACT if a == "undolate" else REGFIX_ACT):
        return "", ("Already undone." if english else "Pehle hi wapas le liya.")
    if (t["who"] or "").lower() != who and "checker" not in _roles(u):
        return "", (("Only %s can undo this." % (t["who"] or "").title()) if english else
                    ("Sirf %s wapas le sakte hain." % (t["who"] or "").title()))
    if a == "undolate":
        if not _late_ok(d):
            return "", ("Older than 7 days." if english else "7 din se purani.")
        sid = int(t["pick"] or 0)
        row = con.execute("SELECT * FROM slip WHERE id=? AND state='ok' AND day=?", (sid, d)).fetchone()
        if row is not None:
            con.execute("UPDATE slip SET state='void', note=?, updated_by=?, updated_at=? WHERE id=?",
                        ("undone (day check S978)", who, _stamp(), sid))
            _audit_safe(con, "slip", sid, "slip_void", {"state": "ok"}, {"state": "void", "why": "undone (day check S978)"}, who)
        con.execute("UPDATE day_check_tick SET state='undone' WHERE id=?", (tid,))
        _audit_safe(con, "day_check_tick", tid, "tick_undo", None, {"day": d, "key": t["key"], "act": LATE_ACT}, who)
        con.commit()
        try:
            import not_in_docterz as _nid                # noqa: PLC0415
            if _has(con, "nid_mark"):
                for m in con.execute("SELECT id FROM nid_mark WHERE slip_id=? AND state='live'", (sid,)).fetchall():
                    _nid.undo(con, who, int(m[0]))
        except Exception:                                # noqa: BLE001 -- the slip is void: his list no longer carries it
            try:
                con.rollback()
            except Exception:                            # noqa: BLE001
                pass
        _s978_push(con, d)
        if row is None:
            return ("Undone." if english else "Wapas le liya."), ""
        return (("Parchi %d taken off; the line is back." % row["slip_no"]) if english else
                ("Parchi %d hata di; line wapas aa gayi." % row["slip_no"])), ""
    if not _late_ok(d):
        return "", ("Older than 7 days." if english else "7 din se purani.")
    field = str(t["reason"] or "")
    try:
        was, now = (int(x) for x in str(t["pick"] or "").split(">"))
    except ValueError:
        return "", ("This fix cannot be read." if english else "Yeh badlav padha nahi ja saka.")
    CR = _CR()
    row = CR.register_row(con, d)
    if row is None or field not in CR.FIELDS or int(row[field] or 0) != now:
        return "", ("The register has changed since — undo it on the register page." if english else
                    "Register tab se badal chuka — register page par theek karein.")
    if field.endswith("_cash_p"):                        # second look S1: an Undo never leaves a counted drawer disagreeing
        try:
            dr = CR.drawer_row(con, d)
            exp = CR.expected_handover_p(con, d) if dr is not None else None
            if dr is not None and (exp is None or int(dr["counted_p"]) != int(exp) + (was - now)):
                return "", ("The drawer count agrees with the register as it is now — undo it on the register page." if english else
                            "Galle ki ginti ab ke register se milti hai — register page par theek karein.")
        except Exception:                                # noqa: BLE001
            return "", ("The drawer could not be read — undo it on the register page." if english else
                        "Galla padha nahi ja saka — register page par theek karein.")
    CR.s978_set_cell(con, d, field, was, who, why="day check S978 undo")
    con.execute("UPDATE day_check_tick SET state='undone' WHERE id=?", (tid,))
    _audit_safe(con, "day_check_tick", tid, "tick_undo", None, {"day": d, "key": t["key"], "act": REGFIX_ACT}, who)
    con.commit()
    return (("Register put back: %s." % rs(was)) if english else ("Register wapas: %s." % rs(was))), ""


def _s978_field_words(field, english):
    p = str(field).split("_")
    sec = SEC_OF_REG.get(p[0], p[0])
    t = p[1] if len(p) > 2 else ""
    return "%s %s" % ((SEC_EN if english else SEC_HI).get(sec, sec), (T_EN if english else T_HI).get(t, t))


def _s978_made_html(con, d, u, english):
    """What was done from this check (late parchis, register fixes), each with its Undo -- the card itself is gone by then."""
    try:
        rows = con.execute("SELECT * FROM day_check_tick WHERE day=? AND state='live' AND act IN (?,?) ORDER BY id",
                           (d, LATE_ACT, REGFIX_ACT)).fetchall()
    except Exception:                                    # noqa: BLE001
        return ""
    out = []
    for t in rows:
        if t["act"] == LATE_ACT:
            try:
                s = con.execute("SELECT slip_no, series, clinic_id FROM slip WHERE id=? AND state='ok'", (int(t["pick"] or 0),)).fetchone()
            except Exception:                            # noqa: BLE001
                s = None
            if s is None:
                continue
            txt = (("Parchi %d (%s) · ID %s — made late, kept outside Docterz" if english else
                    "Parchi %d (%s) · ID %s — baad mein bani, Docterz ke bahar") % (
                       s["slip_no"], (SEC_EN if english else SEC_HI).get(t["reason"], t["reason"]), s["clinic_id"]))
            a = "undolate"
        else:
            try:
                was, now = (int(x) for x in str(t["pick"] or "").split(">"))
            except ValueError:
                continue
            txt = "Register %s: %s → %s" % (_s978_field_words(t["reason"], english), rs(was), rs(now))
            a = "undoreg"
        btn = ""
        if _user(u) == (t["who"] or "").lower() or "checker" in _roles(u):
            btn = ("<form method='post' action='/finance/clinic/check/%s/act' class='inline'><input type='hidden' name='key' value=''>"
                   "<input type='hidden' name='act' value='%s'><input type='hidden' name='tid' value='%d'>"
                   "<button type='submit' class='tb x'>%s</button></form>" % (d, a, int(t["id"]), "Undo" if english else "Wapas"))
        out.append("<div class='cline'><span class='ct'>%s</span><span class='tk'>✓ %s %s</span><span class='cb'>%s</span></div>" % (
            _esc(txt), _esc((t["who"] or "").title()), _esc((t["at"] or "")[11:16]), btn))
    if not out:
        return ""
    return "<h3 class='grp'>%s</h3>%s" % ("Done from this check" if english else "Is jaanch se kiya", "".join(out))


def _s978_open_plain(chk):
    """The Docterz lines whose tick is a plain 'done' -- what 'Sab ho gaya' writes."""
    return [c for c in (chk.get("cards") or []) if c.get("who") == "docterz" and not c.get("tick")
            and c.get("kind") in ("missing", "notbilled", "mode")]


def _s978_saball(con, d, chk, who, keys=None):
    """Only the lines the page showed (review S4): a line that came after the page was drawn is not ticked unseen."""
    n = 0
    for c in _s978_open_plain(chk):
        if keys is not None and c["key"] not in keys:
            continue
        add_tick(con, d, c["key"], "changed" if c["kind"] == "mode" else "added", who)
        n += 1
    return n


def breakdown(chk, english=False):
    """S977 (K2.5): 'Register Rs 7,700 = Docterz Rs 7,600 + parchi bahar Rs 100 - wapas Rs 0 . 22 mareez mile'."""
    tp = chk.get("top") or {}
    bl = int(tp.get("bal") or 0)                          # S1732: old balances paid that day
    b_en, b_hi = ((" + balances received %s" % rs(bl), " + balance mila %s" % rs(bl)) if bl else ("", ""))
    if tp.get("gross"):                                  # S999: 'Register 31,000 - wapas 600 = 30,400 . Docterz 31,000 - wapas 600 = 30,400'
        g, w, dz, n, b, r = (int(tp.get(k) or 0) for k in ("reg", "wapas", "doc", "nid", "back", "desk"))
        ex_en = "".join(x for x in (" + slips kept outside %s" % rs(n) if n else "", " − never taken %s" % rs(b) if b else ""))
        ex_hi = "".join(x for x in (" + parchi bahar %s" % rs(n) if n else "", " − paise liye hi nahi %s" % rs(b) if b else ""))
        if english:
            return "Register %s − given back %s = %s · Docterz %s%s − refunded %s = %s · %d patients matched" % (
                rs(g), rs(w), rs(g - w), rs(dz), b_en + ex_en, rs(r), rs(dz + bl + n - b - r), int(chk.get("matched_n") or 0))
        return "Register %s − wapas %s = %s · Docterz %s%s − wapas %s = %s · %d mareez mile" % (
            rs(g), rs(w), rs(g - w), rs(dz), b_hi + ex_hi, rs(r), rs(dz + bl + n - b - r), int(chk.get("matched_n") or 0))
    if english:
        return "Register %s = Docterz %s%s + slips kept outside %s − refunded / never taken %s · %d patients matched" % (
            rs(tp.get("reg")), rs(tp.get("doc")), b_en, rs(tp.get("nid")), rs(tp.get("back")), int(chk.get("matched_n") or 0))
    return "Register %s = Docterz %s%s + parchi bahar %s − wapas %s · %d mareez mile" % (
        rs(tp.get("reg")), rs(tp.get("doc")), b_hi, rs(tp.get("nid")), rs(tp.get("back")), int(chk.get("matched_n") or 0))


# ---------------------------------------------------------------- S999 (D1109 screen 2, F-1813): the register's refund line
# A day whose register was saved with its own refund line (clinic_register.refund_line = 1) is GROSS: its cells are what was
# taken, its line the cash given back. On such a day the money is matched gross against gross -- a radd's bill Docterz still
# carries stays in (only money NEVER taken comes out), a radd Docterz cancelled too is counted back -- and the line itself is
# matched against the desk's refunds of the day (one card for Shavez when they differ). A day saved net is read as before.
# S998's rows are named on every day (F-1813): an OPD consultation's discount / part refund (slip_adjust, item_id NULL) and a
# part refund on an X-ray / procedure line (a discount row marked refund_t 'cash') -- Docterz keeping the full bill, or lowered.
def _s999_reg_own(con, d):
    """(gross, the register's 'Cash wapas diye' in paise) -- (False, 0) for a day saved net or not saved."""
    try:
        r = con.execute("SELECT refund_line, refund_cash_p FROM clinic_register_day WHERE business_date=?", (d,)).fetchone()
    except Exception:                                    # noqa: BLE001 -- the columns are not there yet: every day is net
        return False, 0
    if r is None or int(r[0] or 0) != 1:
        return False, 0
    return True, int(r[1] or 0)


def _s999_desk(con, d):
    """The desk's cash given back on day d (clinic_register.desk_refunds); [] when it cannot be read."""
    try:
        return _CR().desk_refunds(con, d)
    except Exception:                                    # noqa: BLE001
        return []


def _s999_opd(con, slips):
    """[{cid, slip, D, R}] -- each live OPD slip's consultation discount (D) and part given back in cash (R), from S998's rows."""
    ids = [s["id"] for s in slips if s["series"] == "opd" and not s.get("cancel") and s.get("clinic_id") and not s.get("no_id_name")]
    if not ids or not _has(con, "slip_adjust"):
        return []
    by = {}
    try:
        for a in con.execute("SELECT * FROM slip_adjust WHERE item_id IS NULL AND kind='discount' AND state IN ('pending','approved') "
                             "AND slip_id IN (%s) ORDER BY id" % ",".join("?" * len(ids)), ids):
            a = dict(a)
            b = by.setdefault(a["slip_id"], [0, 0])
            b[1 if (a.get("refund_t") or "").strip().lower() == "cash" else 0] += int(a.get("amount_p") or 0)
    except Exception:                                    # noqa: BLE001
        return []
    return [dict(cid=str(s["clinic_id"]), slip=s, D=by[s["id"]][0], R=by[s["id"]][1]) for s in slips if s["id"] in by]


def _s999_card(d, w, r, rows):
    """One card for Shavez: the register's refund line and the desk's refunds of the day differ."""
    nos = ", ".join("%s %s" % (x.get("slip_no"), rs(x["amount_p"])) for x in rows[:4])
    nos = (" (parchi %s)" % nos) if nos else ""
    if w > r:
        g = w - r
        en = ("The register has %s cash given back, the desk %s%s — %s given back has no desk entry: write it at the desk "
              "(Refund), or correct the register" % (rs(w), rs(r), nos, rs(g)))
        hi = ("Register mein %s cash wapas likha, desk par %s%s — %s ka refund desk par nahi likha: desk par "
              "Paise wapas mein likhiye, ya register theek karein" % (rs(w), rs(r), nos, rs(g)))
    else:
        g = r - w
        en = ("The desk has %s given back in cash%s, the register %s — %s is not in the register's 'Cash given back' line: "
              "correct the register, or tell Dr Manoj if the desk entry is wrong" % (rs(r), nos, rs(w), rs(g)))
        hi = ("Desk par %s cash wapas likha%s, register mein %s — %s register ki 'Cash wapas diye' line mein nahi: register "
              "theek karein, ya desk ki entry galat ho to Dr sahab ko batayein" % (rs(r), nos, rs(w), rs(g)))
    return _card("parchi", "rwap:%d:%d" % (w, r), g, d, who="parchi", en=en, hi=hi, pkind="refund_reg", slip=None, items=None,
                 cid="", to_cid=None, section="")


def _check_day_own(con, d):
    """The day's corrections. Pure read (the tick table aside). Returns a dict the page and the owner's line render."""
    ensure(con)
    lines, legs = _docterz(con, d)
    reg = _register(con, d)
    bank, bank_amts, bank_known, other_upi = _bank(con, d)
    slips = _parchi(con, d)
    cancels = _cancels(con, d)                           # S962 (F-1678): every radd of the day
    s999, s999_w = _s999_reg(con, d)                     # S999: a day saved with the register's own refund line is gross
    paid_lines = [ln for ln in lines if ln["section"] in ("consult", "xray", "proc")]
    out = dict(day=d, docterz=bool(lines), register=reg is not None, bank_known=bank_known, cards=[], notes=[])
    rev = out["rev"] = revenue_on()                      # S977 (D1099): the morning as a revenue match
    if not lines or reg is None:
        out["state"] = "no_docterz" if not lines else "no_register"
        out["counts"] = _counts([])
        return out

    # S962 (D1080, F-1678): each radd matched -- Docterz kept the bill, or cancelled it too; never subtracted twice
    held, refunds = _s962_hold(lines, slips, cancels)
    gone = held if not s999 else {k: c for k, c in held.items() if c.get("how") != "returned"}   # S999: a gross day keeps the
    nt_billed = sum(ln["amount_p"] for ln in paid_lines if (ln["section"], ln["sn"]) in gone)   # refunded bill; money never taken goes
    paid_lines = [ln for ln in paid_lines if (ln["section"], ln["sn"]) not in gone]   # the book is net of a radd
    if gone:                                             # a bill paid two ways: the radd's part comes off its legs
        legs = _s962_legs(legs, [(ln, gone[(ln["section"], ln["sn"])]) for ln in lines if (ln["section"], ln["sn"]) in gone], paid_lines)
    # --- the totals: register - Docterz, by tender and by section x tender
    units = _units(paid_lines, legs)
    doc_t = dict.fromkeys(TENDERS, 0)
    doc_st = {}
    other_p = 0
    for un in units:
        if un["tender"] in TENDERS:
            doc_t[un["tender"]] += un["amount_p"]
            doc_st[(un["section"], un["tender"])] = doc_st.get((un["section"], un["tender"]), 0) + un["amount_p"]
        elif un["amount_p"]:
            other_p += un["amount_p"]
    reg_t = {t: sum(v for (s, tt), v in reg.items() if tt == t) for t in TENDERS}
    delta = {t: reg_t[t] - doc_t[t] for t in TENDERS}
    sdelta = {k: reg.get(k, 0) - doc_st.get(k, 0) for k in set(reg) | set(doc_st)}

    def _s999_move(sec, t, amt, en, hi):                 # S999: paise put on Docterz's side (taken off when negative), named
        t = t if t in TENDERS else "cash"
        if amt:
            doc_t[t] += amt
            doc_st[(sec, t)] = doc_st.get((sec, t), 0) + amt
            delta[t] -= amt
            sdelta[(sec, t)] = sdelta.get((sec, t), 0) - amt
        out["notes"].append((en, hi))
    for b in _s1732(con, "marked", d):                   # S1732 (D1760): said once, no card, nobody asked to enter it
        out["notes"].append(("Balance (pay later): slip %s · %s · %s %s — not in Docterz, not in the register" % (
            b["slip_no"], _who_en(b["name"], b["clinic_id"]), rs(b["amount_p"]), b["what"]),
            "Balance (baad mein paise): parchi %s · %s · %s %s — na Docterz mein, na register mein" % (
                b["slip_no"], _who_en(b["name"], b["clinic_id"]), rs(b["amount_p"]), b["what"])))
    bal_in = 0                                           # S1732: old balances paid on this day stand beside Docterz
    for b in _s1732(con, "received", d):
        w = "slip %s of %s · %s · %s %s" % (b["slip_no"], dm(b["slip_day"]), _who_en(b["name"], b["clinic_id"]), rs(b["amount_p"]), T_EN[b["mode"]])
        if sum(delta.values()) > 0 and max(sum(delta.values()), sdelta.get((b["kind"], b["mode"]), 0)) >= b["amount_p"]:   # the register holds it, by head or in all
            bal_in += b["amount_p"]
            _s999_move(b["kind"], b["mode"], b["amount_p"], "Balance received: %s — counted beside Docterz" % w, "Balance mila: %s — Docterz ke saath gina" % w)
        else:                                            # the register does not hold it: said, never a card
            out["notes"].append(("Balance received: %s — but the counter register does not hold it" % w, "Balance mila: %s — par register mein nahi likha" % w))
    if s999:                                             # a radd Docterz cancelled too: the gross register still holds the money taken
        for c in refunds:
            if c.get("word") != "cancelled_ret":
                continue
            tt = c.get("paid") if c.get("paid") in TENDERS else "cash"
            try:                                         # review 4: what the slip was paid (a live chhoot off), as the desk reads it
                _hd = _CR()._s999_whole(con, dict(con.execute("SELECT * FROM slip WHERE id=?", (c["slip_id"],)).fetchone()))
                _its = [({"cons": "consult"}.get(k, k), p, "") for k, p in _hd.items()] if _hd else (c.get("items") or [])
            except Exception:                            # noqa: BLE001
                _its = c.get("items") or []
            for kind, amt, _w in _its:
                if int(amt or 0) > 0:
                    _s999_move(kind if kind in ("consult", "xray", "proc") else "proc", tt, int(amt),
                               "Parchi %s: refunded, and cancelled in Docterz too — %s taken that day is counted back on Docterz's side"
                               % (c.get("slip_no"), rs(amt)),
                               "Parchi %s: paise lautaye, Docterz mein bhi radd — us din liye %s Docterz ki taraf wapas gine"
                               % (c.get("slip_no"), rs(amt)))
    _s999_less = {}                                      # S999 (F-1813): {ID: the consultation money the desk lowered}
    try:
        _fee999 = int(_SL().usual_fee(con, d) or 0) if _SL() is not None else 0
    except Exception:                                    # noqa: BLE001
        _fee999 = 0
    for _o in _s999_opd(con, slips):
        cid, D, R_ = _o["cid"], _o["D"], _o["R"]
        _s999_less[cid] = _s999_less.get(cid, 0) + D + (0 if s999 else R_)
        cons = [ln for ln in lines if ln["cid"] == cid and ln["section"] == "consult" and ln["amount_p"] > 0
                and (ln["section"], ln["sn"]) not in held]
        if not cons:
            continue                                     # nothing billed: the OPD parchi's own line below wants the lowered fee
        C = sum(ln["amount_p"] for ln in cons)
        F = _fee999
        what_en = " and ".join(x for x in ("discount %s" % rs(D) if D else "", "%s given back in cash" % rs(R_) if R_ else "") if x)
        what_hi = " aur ".join(x for x in ("chhoot %s" % rs(D) if D else "", "%s cash wapas" % rs(R_) if R_ else "") if x)
        nm = _who_en(_o["slip"].get("name_seen") or (cons[0]["patient"] if cons else ""), cid)
        if F <= 0 or C not in (F, F - D, F - R_, F - D - R_):
            out["notes"].append(("OPD parchi %s · %s: %s at the desk; Docterz bills %s — not read, check by hand" % (
                _o["slip"]["slip_no"], nm, what_en, rs(C)), "OPD parchi %s · %s: desk par %s; Docterz mein %s — haath se dekhein" % (
                _o["slip"]["slip_no"], nm, what_hi, rs(C))))
            continue
        mv = (F - D - (0 if s999 else R_)) - C
        if mv < 0:
            _s999_move("consult", cons[0]["tender"], mv,
                       "OPD parchi %s · %s: %s at the desk; Docterz bills %s — %s counted off Docterz's side" % (
                           _o["slip"]["slip_no"], nm, what_en, rs(C), rs(-mv)),
                       "OPD parchi %s · %s: desk par %s; Docterz mein %s — %s Docterz ki taraf se ghataye" % (
                           _o["slip"]["slip_no"], nm, what_hi, rs(C), rs(-mv)))
        elif mv > 0:
            _s999_move("consult", cons[0]["tender"], mv,
                       "OPD parchi %s · %s: %s at the desk; Docterz was lowered to %s — %s counted back on Docterz's side" % (
                           _o["slip"]["slip_no"], nm, what_en, rs(C), rs(mv)),
                       "OPD parchi %s · %s: desk par %s; Docterz mein %s kiya gaya — %s Docterz ki taraf wapas gine" % (
                           _o["slip"]["slip_no"], nm, what_hi, rs(C), rs(mv)))
        else:
            out["notes"].append(("OPD parchi %s · %s: %s at the desk — matched (Docterz %s)" % (_o["slip"]["slip_no"], nm, what_en, rs(C)),
                                 "OPD parchi %s · %s: desk par %s — mil gaya (Docterz %s)" % (_o["slip"]["slip_no"], nm, what_hi, rs(C))))
    if other_p:
        out["notes"].append(("%s in Docterz under a payment mode this page does not know" % rs(other_p),
                             "%s Docterz mein anjaan mode mein" % rs(other_p)))

    cards = []
    by_cid = {}
    for ln in lines:
        by_cid.setdefault(ln["cid"], []).append(ln)
    opd = [s for s in slips if s["series"] == "opd"]
    xp = [s for s in slips if s["series"] == "xp"]

    # --- 1 · patient by patient: the parchi against Docterz
    want = []          # money the parchi says was done and Docterz has not billed: (amount, tender guess, card base)
    parchi_side = []   # parchi lines Docterz does not support (decided after the money is placed)
    xp_by = {}
    for s in xp:
        if s.get("no_id_name") or not s.get("clinic_id"):
            cards.append(_card("hand", "noid:%d" % s["id"], 0, d,
                               en="Parchi %d has no clinic ID (%s) — match it by hand" % (s["slip_no"], s.get("no_id_name") or "—"),
                               hi="Parchi %d par clinic ID nahi (%s) — haath se milayein" % (s["slip_no"], s.get("no_id_name") or "—")))
            continue
        if s.get("cancel"):
            st = s["cancel"]["state"]
            out["notes"].append(("Parchi %d: not paid — %s" % (s["slip_no"], "approved" if st == "approved" else "waiting for your approval"),
                                 "Parchi %d: paise nahi liye — %s" % (s["slip_no"], "manzoor" if st == "approved" else "manzoori baaki")))
            continue
        xp_by.setdefault(s["clinic_id"], []).append(s)
    for cid, ss in xp_by.items():
        mine = [ln for ln in by_cid.get(cid, []) if (ln["section"], ln["sn"]) not in held]   # S962: a radd's lines are matched
        name = _name(con, cid, lines, ss[0])
        for kind in ("xray", "proc"):
            its = [(s, it) for s in ss for it in s.get("items", []) if it["kind"] == kind]
            dl = [ln for ln in mine if ln["section"] == kind]
            if not its and not dl:
                continue
            p_sum = sum(it["expect_p"] for _s, it in its)
            d_sum = sum(ln["amount_p"] for ln in dl)
            _pr = sum(int(it.get("refund_p") or 0) for _s, it in its)      # S999 (F-1813): part of a line given back in cash
            if _pr and dl:
                _w_en = "%s · %s: %s given back in cash at the desk" % (_who_en(name, cid), SEC_EN[kind], rs(_pr))
                _w_hi = "%s · %s: desk par %s cash wapas" % (_who_en(name, cid), SEC_HI[kind], rs(_pr))
                if d_sum == p_sum + _pr:                 # Docterz keeps the full bill (the desk's way from S999)
                    if s999:
                        out["notes"].append((_w_en + " — Docterz keeps the full bill; the register's refund line holds it",
                                             _w_hi + " — Docterz mein pura bill; register ki wapas line mein hai"))
                    else:                                # a register written net does not hold the part given back
                        _s999_move(kind, dl[0]["tender"], -_pr, _w_en + " — counted off Docterz's side (the register is net)",
                                   _w_hi + " — Docterz ki taraf se ghataya (register net hai)")
                    p_sum = d_sum
                elif d_sum == p_sum:                     # Docterz was lowered for it (the S998 interim instruction)
                    if s999:
                        _s999_move(kind, dl[0]["tender"], _pr, _w_en + " — Docterz was lowered; counted back (the register holds it)",
                                   _w_hi + " — Docterz mein ghataya gaya; wapas gina (register mein hai)")
                    else:
                        out["notes"].append((_w_en + " — Docterz lowered for it, matched", _w_hi + " — Docterz mein ghataya, mil gaya"))
                elif s999:
                    p_sum += _pr                         # a gross day: the money taken is the line before the refund
            if p_sum == d_sum:
                continue
            if not dl:                                   # nothing billed: each parchi line is wanted money
                for s, it in its:
                    if it["expect_p"] <= 0:
                        continue
                    want.append(dict(amount=it["expect_p"], tick=s.get("paid_mode") or "", section=kind, cid=cid, name=name,
                                     slip=s, item=it, key="add:%d" % it["id"],
                                     what_en="%s %s" % (SEC_EN[kind], _item_word(it)), what_hi="%s %s" % (SEC_HI[kind], _item_word(it))))
                continue
            if not its:                                  # Docterz billed, no parchi line
                parchi_side.append(dict(kind="parchi_missing", cid=cid, name=name, section=kind, amount=d_sum,
                                        key="pmiss:%s:%s" % (cid, kind), slip=ss[0]))
                continue
            dup = _duplicate(its, p_sum - d_sum)
            if dup is not None:
                parchi_side.append(dict(kind="dup_item", cid=cid, name=name, section=kind, amount=p_sum - d_sum, slip=dup[0],
                                        items=dup[1], key="pdup:%s" % "-".join(str(i["id"]) for i in dup[1])))
            elif p_sum > d_sum:                          # the parchi has more than Docterz: money the register may hold
                s0, it0 = its[0]
                want.append(dict(amount=p_sum - d_sum, tick=s0.get("paid_mode") or "", section=kind, cid=cid, name=name,
                                 slip=s0, item=None, key="part:%s:%s" % (cid, kind), partial=(p_sum, d_sum),
                                 what_en="%s (parchi %s, Docterz %s)" % (SEC_EN[kind], rs(p_sum), rs(d_sum)),
                                 what_hi="%s (parchi %s, Docterz %s)" % (SEC_HI[kind], rs(p_sum), rs(d_sum))))
            else:                                        # Docterz has more than the parchi
                parchi_side.append(dict(kind="parchi_short", cid=cid, name=name, section=kind, amount=d_sum - p_sum,
                                        slip=its[0][0], key="pshort:%s:%s" % (cid, kind), sums=(p_sum, d_sum)))
    # Docterz X-ray / procedure lines whose patient has no X-ray/Proc parchi at all
    for ln in paid_lines:
        if (ln["section"] in ("xray", "proc") and ln["amount_p"] > 0 and ln["cid"] not in xp_by
                and (ln["section"], ln["sn"]) not in held):   # S962 (F-1678): a radd's bill is no missing parchi
            k = "pmiss:%s:%s" % (ln["cid"], ln["section"])
            if not any(p["key"] == k for p in parchi_side):
                parchi_side.append(dict(kind="parchi_missing", cid=ln["cid"], name=ln["patient"], section=ln["section"],
                                        amount=sum(x["amount_p"] for x in by_cid.get(ln["cid"], []) if x["section"] == ln["section"]
                                                   and (x["section"], x["sn"]) not in held),
                                        key=k, slip=None))
    # OPD: a consultation billed with no OPD parchi; an OPD parchi with nothing in Docterz; the same ID twice
    opd_ids = {}
    for s in opd:
        if s.get("no_id_name") or not s.get("clinic_id"):
            cards.append(_card("hand", "noid:%d" % s["id"], 0, d,
                               en="OPD parchi %d has no clinic ID (%s) — match it by hand" % (s["slip_no"], s.get("no_id_name") or "—"),
                               hi="OPD parchi %d par clinic ID nahi (%s) — haath se milayein" % (s["slip_no"], s.get("no_id_name") or "—")))
            continue
        if s.get("cancel"):
            continue
        opd_ids.setdefault(s["clinic_id"], []).append(s)
    orphan_cons = [ln for ln in paid_lines if ln["section"] == "consult" and ln["amount_p"] > 0 and ln["cid"] not in opd_ids
                   and (ln["section"], ln["sn"]) not in held]          # S962 (F-1678)
    dups = [(cid, ss) for cid, ss in opd_ids.items() if len(ss) > 1]
    paired = set()
    if len(dups) == 1 and len(orphan_cons) == 1:         # one ID written twice and one billed patient with no parchi:
        cid, ss = dups[0]                                # the second parchi is almost certainly that patient's
        ln = orphan_cons[0]
        parchi_side.append(dict(kind="opd_wrong_id", cid=cid, name=_name(con, cid, lines), slip=ss[-1], to_cid=ln["cid"],
                                to_name=ln["patient"], amount=ln["amount_p"], key="pid:%d" % ss[-1]["id"]))
        paired.add(ln["cid"])
    else:
        for cid, ss in dups:
            parchi_side.append(dict(kind="opd_dup", cid=cid, name=_name(con, cid, lines), slip=ss[-1], amount=0,
                                    key="podup:%d" % ss[-1]["id"]))
    for ln in orphan_cons:
        if ln["cid"] in paired:
            continue
        parchi_side.append(dict(kind="opd_missing", cid=ln["cid"], name=ln["patient"], amount=ln["amount_p"],
                                key="pomiss:%s" % ln["cid"], slip=None))
    try:
        fee = _SL().usual_fee(con, d) if _SL() is not None else 0
    except Exception:                                    # noqa: BLE001
        fee = 0
    _late978 = _s978_late_ids(con, d) if rev else set()   # S978: parchis made from the nf: card
    for cid, ss in opd_ids.items():
        if not by_cid.get(cid):                          # the patient is nowhere in Docterz -- not even free
            s = ss[0]
            if fee and _s999_less.get(cid, 0) >= fee:   # S999 (review 2): free at the desk -- nothing taken, nothing to bill
                out["notes"].append(("OPD parchi %s: consultation free at the desk — nothing to bill" % s["slip_no"],
                                     "OPD parchi %s: desk par consultation muft — bill nahi banta" % s["slip_no"]))
                continue
            want.append(dict(amount=max(0, (fee or 0) - _s999_less.get(cid, 0)), tick="", section="consult", cid=cid,   # S999
                             name=_name(con, cid, lines, s), slip=s,
                             item=None, key="addopd:%d" % s["id"], opd=True,
                             what_en="consultation (OPD parchi %d)" % s["slip_no"], what_hi="consultation (OPD parchi %d)" % s["slip_no"]))
        elif rev and _late978:                          # S978 (K2.2): the late parchi of a patient Docterz holds at Rs 0
            ls = [s for s in ss if s["id"] in _late978]
            if ls and not any(ln["section"] == "consult" and ln["amount_p"] > 0 and (ln["section"], ln["sn"]) not in held
                              for ln in by_cid.get(cid, [])):
                s = ls[0]
                if fee and _s999_less.get(cid, 0) >= fee:   # S999 (second look): free at the desk -- nothing to collect
                    continue
                want.append(dict(amount=max(0, (fee or 0) - _s999_less.get(cid, 0)), tick="", section="consult", cid=cid,   # S999
                                 name=_name(con, cid, lines, s), slip=s,
                                 item=None, key="addopd:%d" % s["id"], opd=True,
                                 what_en="consultation (OPD parchi %d, made late)" % s["slip_no"],
                                 what_hi="consultation (OPD parchi %d, baad mein bani)" % s["slip_no"]))

    # --- 2 · the money: wanted lines are placed while the register holds room for them (the referee)
    # S962 (D1080, F-1679): a slip whose patient Docterz does not carry is HIS to back-date -- it goes to his back-date list by
    # itself (the same rows as his 'Slips not in Docterz' page), never to a staff 'Added'. Its money is still placed.
    room = sum(delta.values())
    want.sort(key=lambda w: (0 if w["tick"] else 1, -w["amount"]))
    _s846 = _s846_marks(con, d)                           # S846: his answers on his 'Slips not in Docterz' page
    _s962w = _s962_mark_who(con, d)                       # S962: who answered
    _nid = _s962_nid_keys(con, d)                         # second look: only rows his own list carries go to it
    backdate, nid_placed = [], 0
    _guess978 = set()                                    # S978 (review S3)
    for w in want:
        _sa = _s846_act(_s846, w)
        if _sa == "outside" and _s962_mkey(w) not in _nid:   # S970 review: his list no longer carries it (Docterz's clinical
            _sa = None                                    # report knows the visit) -- an old answer hides no staff card
        _by = _s962w.get(_s962_mkey(w), "")
        if _sa in ("free", "wrong"):                 # nothing collected: nothing for the staff to do
            out["notes"].append(_s846_note(w, _sa, _by))
            continue
        if w["amount"] > 0 and room >= w["amount"]:
            t = w["tick"] if w["tick"] in TENDERS else max(TENDERS, key=lambda x: delta[x])
            if w["tick"] not in TENDERS:
                _guess978.add(w["section"])
            delta[t] -= w["amount"]
            sdelta[(w["section"], t)] = sdelta.get((w["section"], t), 0) - w["amount"]
            room -= w["amount"]
            if _sa:                                       # S846: entered back-dated / kept outside -- the money is placed, no card
                nid_placed += w["amount"]
                out["notes"].append(_s846_note(w, _sa, _by))
                continue
            if not w.get("partial") and _s962_mkey(w) in _nid:   # S962: his back-date list, with the money placed
                nid_placed += w["amount"]
                _s962_add(backdate, dict(key=w["key"], slip_id=(w.get("slip") or {}).get("id"), kind=_s962_mkey(w)[1], cid=w["cid"],
                                         name=w["name"], what_en=w["what_en"], what_hi=w["what_hi"], amount=w["amount"], tender=t,
                                         placed=True))
                continue
            if rev:                                       # S977 (D1099): no Docterz edit the next morning -- kept outside by itself
                nid_placed += w["amount"]
                out["notes"].append(("%s %s · %s — kept outside Docterz by itself (the register holds it; no Docterz edit the next "
                                     "morning)" % (rs(w["amount"]), w["what_en"], _who_en(w["name"], w["cid"])),
                                     "%s %s · %s — Docterz ke bahar, apne aap (register mein hai; agle din Docterz nahi badalna)"
                                     % (rs(w["amount"]), w["what_hi"], _who_en(w["name"], w["cid"]))))
                continue
            cards.append(_card("missing", w["key"], w["amount"], d, who="docterz", tender=t, cid=w["cid"], name=w["name"],
                               slip=w["slip"], item=w["item"], section=w["section"],
                               en="%s — Docterz entry missing · %s · %s · %s" % (rs(w["amount"]), _who_en(w["name"], w["cid"]), w["what_en"], T_EN[t]),
                               hi="%s — Docterz mein entry nahi · %s · %s · %s" % (rs(w["amount"]), _who_en(w["name"], w["cid"]), w["what_hi"], T_HI[t])))
        elif w.get("partial"):
            # register = Docterz != parchi, and Docterz has the line: the parchi carries too much
            ps, ds = w["partial"]
            parchi_side.append(dict(kind="parchi_over", cid=w["cid"], name=w["name"], section=w["section"], amount=ps - ds,
                                    slip=w["slip"], key="pover:%s:%s" % (w["cid"], w["section"]), sums=(ps, ds)))
        elif _sa:
            # S962: his answer says the money was taken (entered / kept outside), but the register does not hold it
            n_en, n_hi = _s846_note(w, _sa, _by)
            cards.append(_card("hand", "s962ans:%s" % w["key"], w["amount"], d,
                               en="%s — but the register does not hold it; check by hand" % n_en,
                               hi="%s — par register mein nahi; haath se dekhein" % n_hi))
        elif _s962_mkey(w) in _nid:
            # S962: register = Docterz != parchi -- not billed and not collected; his list, the staff can say 'money never taken'
            _s962_add(backdate, dict(key=w["key"], slip_id=(w.get("slip") or {}).get("id"), kind=_s962_mkey(w)[1], cid=w["cid"],
                                     name=w["name"], what_en=w["what_en"], what_hi=w["what_hi"], amount=w["amount"], tender="",
                                     placed=False))
        else:
            # not on his list (Docterz's clinical report knows the visit, an ID his list cannot read): the staff card, as before
            if rev:                                       # S977: neither billed nor collected -- the evening's matter, no morning card
                out["notes"].append(("%s on the parchi — not billed, not in the register · %s · %s (nothing collected)" % (
                    rs(w["amount"]), _who_en(w["name"], w["cid"]), w["what_en"]),
                    "%s parchi par — na bill hua, na register mein · %s · %s (paise nahi aaye)" % (
                    rs(w["amount"]), _who_en(w["name"], w["cid"]), w["what_hi"])))
                continue
            cards.append(_card("notbilled", w["key"], w["amount"], d, who="docterz", cid=w["cid"], name=w["name"],
                               slip=w["slip"], item=w["item"], section=w["section"],
                               en="%s on the parchi — not billed, not in the register · %s · %s" % (rs(w["amount"]), _who_en(w["name"], w["cid"]), w["what_en"]),
                               hi="%s parchi par — na bill hua, na register mein · %s · %s" % (rs(w["amount"]), _who_en(w["name"], w["cid"]), w["what_hi"])))

    if rev:                                              # S977 (D1099): money against money only -- no tender split, no mode card
        out["s977_left"] = _s977_left(con, d, cards, delta, sdelta, paid_lines, lines)
        for _c in cards:                                 # S978 (review S3): no fix on a guessed tender
            if _c.get("cell") and _c["cell"][0] in _guess978:
                _c["cell"] = None
        delta = dict.fromkeys(TENDERS, 0)                # sections 3 and 4 below then find nothing to move or name
        bank_known = False                               # the bank stays on his page as information (_bank_html)
    # --- 3 · payment modes: money in one tender of Docterz that the register holds in another
    bank_left = list(bank_amts)
    for un in units:
        if un["tender"] == "upi" and not un["wallet"] and un["amount_p"] in bank_left:
            bank_left.remove(un["amount_p"])
    tick_of = {}
    for s in xp:
        if s.get("clinic_id") and s.get("paid_mode"):
            tick_of[s["clinic_id"]] = s["paid_mode"]

    def tick_for(un):
        return tick_of.get(un["cid"], "") if un["section"] in ("xray", "proc") else ""

    # S653 (D788, F-1022 -- the owner, 25-Oct-2026: "Reception staff wrongly chooses the debit card option most of the times
    # when the payment is through UPI. The debit card option is very, very rare. And if at all there is a debit card used, then it
    # will reflect in the next day's bank MDR report"): when the move below takes a Docterz 'Debit Card' payment to UPI -- the
    # register does not hold it as card -- and the bank shows its exact amount as UPI, it IS UPI: counted so, no correction
    # asked; one plain note says so. Every other move, and its words, is exactly as before.
    as_upi = []
    moved = set()
    for _guard in range(12):
        neg = [t for t in TENDERS if delta[t] < 0]
        pos = [t for t in TENDERS if delta[t] > 0]
        if not neg or not pos:
            break
        found = []                                   # (score, (unit indexes), a, b)
        for a in neg:
            for b in pos:
                lim = min(-delta[a], delta[b])
                cand = [i for i, un in enumerate(units) if i not in moved and un["tender"] == a and 0 < un["amount_p"] <= lim
                        and tick_for(un) != a]       # a line the room saw paid that way never moves
                for i in cand:
                    un = units[i]
                    if un["amount_p"] == lim or tick_for(un) == b:
                        found.append((_score(un, a, b, lim, delta, sdelta, tick_for(un), bank_left), (i,), a, b))
                if not any(f[2] == a and f[3] == b and units[f[1][0]]["amount_p"] == lim for f in found):
                    for combo in _combos(cand, units, lim):  # two or three lines that come to it exactly
                        sc = sum(_score(units[i], a, b, lim, delta, sdelta, tick_for(units[i]), bank_left) for i in combo) / len(combo)
                        found.append((sc - 1, combo, a, b))
        if not found:
            break
        found.sort(key=lambda x: -x[0])
        top = [x for x in found if x[0] == found[0][0]]
        shapes = {(x[2], x[3], tuple(sorted(units[i]["amount_p"] for i in x[1]))) for x in top}
        if len(top) > 1 and len(shapes) == 1:        # several patients fit equally: name them, decide nothing
            sc, ix, a, b = top[0]
            amt = sum(units[i]["amount_p"] for i in ix)
            who_ = sorted({i for x in top for i in x[1]})
            names = ", ".join(_who_en(units[i]["patient"], units[i]["cid"]) for i in who_[:8]) + ((" and %d more" % (len(who_) - 8)) if len(who_) > 8 else "")
            cards.append(_card("hand", "modeany:%s:%s:%d" % (a, b, amt), amt, d,
                               en="%s paid by %s is written as %s in Docterz — %d line%s among: %s. Check by hand" % (
                                   rs(amt), T_EN[b], T_EN[a], len(ix), "" if len(ix) == 1 else "s", names),
                               hi="%s %s mein aaya, Docterz mein %s likha — inme se %d: %s. Haath se dekhein" % (
                                   rs(amt), T_HI[b], T_HI[a], len(ix), names)))
            delta[a] += amt
            delta[b] -= amt
            moved.update(who_)
            continue
        sc, ix, a, b = top[0]
        for i in ix:
            un = units[i]
            moved.add(i)
            delta[a] += un["amount_p"]
            delta[b] -= un["amount_p"]
            sdelta[(un["section"], a)] = sdelta.get((un["section"], a), 0) + un["amount_p"]
            sdelta[(un["section"], b)] = sdelta.get((un["section"], b), 0) - un["amount_p"]
            in_bank = b == "upi" and un["amount_p"] in bank_left
            if in_bank:
                bank_left.remove(un["amount_p"])
            if (a == "card" and b == "upi" and in_bank and not un["wallet"]
                    and (un.get("mode") or "").strip() == "Debit Card"):
                as_upi.append(un["amount_p"])                # S653 (D788): UPI, not a correction
                continue
            cards.append(_card("mode", "mode:%s:%s:%d:%s:%s" % (un["cid"], un["section"], un["amount_p"], a, b), un["amount_p"], d,
                               who="docterz", cid=un["cid"], name=un["patient"], section=un["section"], tender=b,
                               en="Payment mode wrong · %s · %s %s · Docterz %s, paid by %s" % (
                                   _who_en(un["patient"], un["cid"]), SEC_EN[un["section"]], rs(un["amount_p"]), un["mode"], T_EN[b]),
                               hi="Payment mode galat · %s · %s %s · Docterz mein %s, asal mein %s" % (
                                   _who_en(un["patient"], un["cid"]), SEC_HI[un["section"]], rs(un["amount_p"]), un["mode"], T_HI[b])))

    if as_upi:                                       # S653 (D788)
        out["notes"].append((
            "%s written as Debit Card in Docterz was paid by UPI (the bank has it) -- counted as UPI, nothing to change "
            "(%d bill%s). For UPI, Online Payment is the right choice in Docterz." % (rs(sum(as_upi)), len(as_upi),
                                                                                   "" if len(as_upi) == 1 else "s"),
            "%s Docterz mein Debit Card likha tha, paisa UPI se aaya (bank mein hai) -- UPI maana gaya, kuch badalna nahin "
            "(%d bill). UPI ke liye Docterz mein Online Payment chuniye." % (rs(sum(as_upi)), len(as_upi))))
    # --- 4 · what is left
    # money one tender of the register holds that another tender of Docterz has, with no patient to move: by hand
    for a in TENDERS:
        for b in TENDERS:
            if delta[a] < 0 < delta[b]:
                m = min(-delta[a], delta[b])
                ticked = [un for un in units if un["tender"] == a and tick_for(un) == a and un["amount_p"] <= m]
                why_en = (" (the room ticked %s for %s)" % (T_EN[a], ", ".join(_who_en(u_["patient"], u_["cid"]) for u_ in ticked[:4]))) if ticked else ""
                why_hi = (" (room ne %s tick kiya: %s)" % (T_HI[a], ", ".join(_who_en(u_["patient"], u_["cid"]) for u_ in ticked[:4]))) if ticked else ""
                cards.append(_card("hand", "swap:%s:%s:%d" % (a, b, m), m, d,
                                   en="%s is %s in the register and %s in Docterz — check by hand%s" % (rs(m), T_EN[b], T_EN[a], why_en),
                                   hi="%s register mein %s, Docterz mein %s — haath se dekhein%s" % (rs(m), T_HI[b], T_HI[a], why_hi)))
                delta[a] += m
                delta[b] -= m
    r_upi = reg_t["upi"] - other_upi
    for t in TENDERS:
        if delta[t] > 0:
            secs = sorted(((v, s) for (s, tt), v in sdelta.items() if tt == t and v > 0), reverse=True)
            sec = secs[0][1] if secs else "consult"
            if t == "upi" and bank_known and bank is not None and bank == r_upi - delta[t]:
                # Docterz and the bank agree; the register alone holds it: the register was most likely written wrong
                cards.append(_card("hand", "regupi:%d" % delta[t], delta[t], d,
                                   en="The register's UPI is %s more than Docterz and the bank — the register is most likely wrong" % rs(delta[t]),
                                   hi="Register ka UPI Docterz aur bank se %s zyada — register shayad galat" % rs(delta[t])))
                continue
            cards.append(_card("notfound", "nf:%s:%s:%d" % (t, sec, delta[t]), delta[t], d, who="docterz", tender=t, section=sec,
                               en="%s — Docterz entry missing, patient not found · %s · %s — find the patient: enter it in "
                                  "Docterz, and make the parchi if there is none" % (rs(delta[t]), SEC_EN[sec], T_EN[t]),   # S968
                               hi="%s — Docterz mein entry nahi, mareez nahi mila · %s · %s — mareez dhoondein: Docterz mein entry "
                                  "kijiye, parchi na ho to parchi bhi banaiye" % (rs(delta[t]), SEC_HI[sec], T_HI[t])))
        elif delta[t] < 0:
            cards.append(_card("hand", "over:%s:%d" % (t, -delta[t]), -delta[t], d,
                               en="Docterz has %s more %s than the register — check by hand" % (rs(-delta[t]), T_EN[t]),
                               hi="Docterz mein register se %s zyada %s — haath se dekhein" % (rs(-delta[t]), T_HI[t])))
    if bank_known and bank is not None and r_upi != bank and not any(c["key"].startswith("regupi:") for c in cards):
        cards.append(_card("hand", "bank:%d:%d" % (r_upi, bank), abs(r_upi - bank), d,
                           en="Bank UPI %s, register UPI %s — %s apart; check by hand" % (rs(bank), rs(r_upi), rs(abs(r_upi - bank))),
                           hi="Bank UPI %s, register UPI %s — %s ka fark; haath se dekhein" % (rs(bank), rs(r_upi), rs(abs(r_upi - bank)))))

    # --- 5 · the parchi lines (the register sides with Docterz)
    _ev_told = _s977_evening_told(con, d) if rev else set()   # S977: what the evening told reception the same day
    _ev_n = 0
    for p in parchi_side:
        _ps = p.get("slip") or {}
        if (p["kind"] in ("dup_item", "parchi_short", "parchi_over") and _ps.get("id")
                and (int(_ps["id"]), p.get("section")) in _ev_told):
            _ev_n += 1
            continue
        cards.append(_parchi_card(p, d))
    if _ev_n:
        out["notes"].append(("%d slip line%s told to reception by the evening check the same day — no morning card" % (_ev_n, "" if _ev_n == 1 else "s"),
                             "%d parchi line shaam ki jaanch ne usi din bataayi — subah koi card nahi" % _ev_n))

    if s999:                                             # review 1: on a gross day a refund is written in the line, not tapped
        for _c in cards:
            if _c.get("kind") == "less":
                _c["s999"] = True
    if s999:                                             # S999 (D1109 screen 2): the register's refund line against the desk
        _dr = _s999_desk(con, d)
        _R999 = sum(int(r["amount_p"] or 0) for r in _dr)
        out["s999"] = dict(wapas=s999_w, desk=_R999, rows=len(_dr))
        if _R999 != s999_w:
            cards.append(_s999_card(d, s999_w, _R999, _dr))
    ticks = _ticks(con, d)
    exported = _export_at(con, d)                        # S640 (D776 stage 3): when Docterz's file for the day last came in
    for c in cards:
        t = ticks.get(c["key"])
        if t is None and rev and str(c["key"]).startswith("nf:"):   # S977 (second look): a tick under the old key, with its tender
            _p = str(c["key"]).split(":")
            t = next((ticks[k] for k in ["nf:%s:%s" % (x, ":".join(_p[1:])) for x in TENDERS] if k in ticks), None)
        c["tick"], c["not_fixed"] = t, None
        if t and exported and str(t["at"]) < str(exported):
            c["tick"], c["not_fixed"] = None, t          # the export after the tick still shows the line: back to staff
    dcs = [c for c in cards if c["who"] == "docterz"]
    _rx = ("added", "changed") if rev else ("added", "changed", "found")   # S977 (review): a money-only day asks for no re-export
    out["reexport"] = bool(dcs) and all(c["tick"] for c in dcs) and any(c["tick"]["act"] in _rx for c in dcs)
    out["notright"] = sum(1 for c in dcs if c["tick"] and c["tick"]["act"] == "notright")
    out["not_fixed"] = sum(1 for c in cards if c.get("not_fixed"))
    # S962 (D1080): the day in one line -- register (written net of refunds) = Docterz + slips not in Docterz - refunded / never
    # taken (bills Docterz still carries) + Docterz entries still missing (staff) + not explained
    top = dict(reg=sum(reg.values()), doc=sum(doc_t.values()) + nt_billed - bal_in, bal=bal_in, nid=nid_placed, back=nt_billed,
               missing=sum(c["amount"] for c in cards if c["kind"] == "missing"))
    top["left"] = top["reg"] - (top["doc"] + top["bal"] + top["nid"] - top["back"] + top["missing"])
    if s999:                                             # S999: the line's own figures, for the day's sum in words
        top.update(gross=True, wapas=s999_w, desk=(out.get("s999") or {}).get("desk", 0))
    issue = {str(c.get("cid") or "") for c in cards} | {b["cid"] for b in backdate} | {r["cid"] for r in refunds}
    pts = {ln["cid"] for ln in lines if ln["cid"] and ln["amount_p"] > 0}
    out["top"], out["backdate"], out["refunds"] = top, backdate, refunds
    out["s978_fixes"] = _s978_fixes(con, d)               # S978 (review S6): his push names every register fix
    out["matched_n"] = len(pts - issue)
    out["state"] = "checked"
    out["cards"] = cards
    out["counts"] = _counts(cards)
    out["counts"]["back_n"] = len(backdate)
    out["counts"]["back_p"] = sum(b["amount"] for b in backdate)
    out["totals"] = dict(reg=reg_t, doc=doc_t, bank=bank, other_upi=other_upi)
    return out


def _score(un, a, b, lim, delta, sdelta, tick, bank_left):
    sc = 0
    if un["amount_p"] == lim:
        sc += 4
    if un["amount_p"] == -delta[a]:
        sc += 2
    if sdelta.get((un["section"], a), 0) < 0 and sdelta.get((un["section"], b), 0) > 0:
        sc += 2
    if tick == b:
        sc += 3
    elif not tick and un["section"] in ("xray", "proc"):
        sc += 1
    if b == "upi" and un["amount_p"] in bank_left and not un["wallet"]:
        sc += 2
    if un.get("wallet") and b != "upi":
        sc += 2                                          # a Wallet the bank cannot have, and the register holds elsewhere
    return sc


def _combos(cand, units, lim, most=3, cap=400):
    """Sets of two or three candidate lines whose money is exactly lim (at most cap sets)."""
    out = []
    n = len(cand)
    for x in range(n):
        for y in range(x + 1, n):
            s2 = units[cand[x]]["amount_p"] + units[cand[y]]["amount_p"]
            if s2 == lim:
                out.append((cand[x], cand[y]))
            elif most >= 3 and s2 < lim:
                for z in range(y + 1, n):
                    if s2 + units[cand[z]]["amount_p"] == lim:
                        out.append((cand[x], cand[y], cand[z]))
                        if len(out) >= cap:
                            return out
            if len(out) >= cap:
                return out
    return out


def _duplicate(its, extra):
    """(slip, [items]) when X-ray / procedure lines are written twice for one patient and the repeats come to exactly the
    extra money (one line twice, or two lines twice -- 14-Oct, ILI knee and ILI shoulder)."""
    seen, rep = set(), []
    for s, it in its:
        k = ((it.get("name") or "").strip().lower(), (it.get("side") or "").strip().lower())
        if k in seen:
            rep.append((s, it))
        seen.add(k)
    if not rep or extra <= 0:
        return None
    for s, it in rep:
        if it["expect_p"] == extra:
            return s, [it]
    if sum(it["expect_p"] for _s, it in rep) == extra:
        return rep[0][0], [it for _s, it in rep]
    return None


def _who_en(name, cid):
    if name and cid:
        return "%s (%s)" % (name, cid)
    return name or (cid and "ID %s" % cid) or "—"


def _card(kind, key, amount, d, who="hand", en="", hi="", **kw):
    c = dict(kind=kind, key=key, amount=int(amount or 0), day=d, who=who, en=en, hi=hi)
    c.update(kw)
    return c


def _parchi_card(p, d):
    k = p["kind"]
    s = p.get("slip")
    no = s["slip_no"] if s else None
    nm = _who_en(p.get("name"), p.get("cid"))
    if k == "parchi_missing":
        en = "No X-ray/Proc parchi · %s · %s %s in Docterz" % (nm, SEC_EN[p["section"]], rs(p["amount"]))
        hi = "X-ray/Proc parchi nahi · %s · Docterz mein %s %s" % (nm, SEC_HI[p["section"]], rs(p["amount"]))
    elif k == "opd_missing":
        en = "No OPD parchi · %s · consultation %s in Docterz" % (nm, rs(p["amount"]))
        hi = "OPD parchi nahi · %s · Docterz mein consultation %s" % (nm, rs(p["amount"]))
    elif k == "dup_item":
        w = " + ".join(_item_word(i) for i in p["items"])
        en = "Parchi %d · %s · %s written twice (%s extra)" % (no, nm, w, rs(p["amount"]))
        hi = "Parchi %d · %s · %s do baar likha (%s zyada)" % (no, nm, w, rs(p["amount"]))
    elif k == "parchi_over":
        ps, ds = p["sums"]
        en = "Parchi %d · %s · %s: parchi %s, Docterz and the register %s" % (no, nm, SEC_EN[p["section"]], rs(ps), rs(ds))
        hi = "Parchi %d · %s · %s: parchi %s, Docterz aur register %s" % (no, nm, SEC_HI[p["section"]], rs(ps), rs(ds))
    elif k == "opd_dup":
        en = "OPD parchi %d · ID %s written twice" % (no, p["cid"])
        hi = "OPD parchi %d · ID %s do baar likha" % (no, p["cid"])
    elif k == "opd_wrong_id":
        en = "OPD parchi %d · ID %s written twice; %s has a bill and no parchi — this parchi is most likely theirs" % (
            no, p["cid"], _who_en(p.get("to_name"), p.get("to_cid")))
        hi = "OPD parchi %d · ID %s do baar likha; %s ka bill hai, parchi nahi — yeh parchi shayad unki hai" % (
            no, p["cid"], _who_en(p.get("to_name"), p.get("to_cid")))
    else:                                                # parchi_short
        ps, ds = p["sums"]
        en = "Parchi %d · %s · %s: parchi %s, Docterz %s" % (no, nm, SEC_EN[p["section"]], rs(ps), rs(ds))
        hi = "Parchi %d · %s · %s: parchi %s, Docterz %s" % (no, nm, SEC_HI[p["section"]], rs(ps), rs(ds))
    return _card("parchi", p["key"], 0, d, who="parchi", en=en, hi=hi, pkind=k, slip=s, items=p.get("items"),
                 cid=p.get("cid"), to_cid=p.get("to_cid"), section=p.get("section"))


def _counts(cards):
    c = dict(missing_p=0, missing_n=0, notfound_p=0, modes=0, parchi=0, notbilled=0, notbilled_p=0, hand=0, less=0)
    for x in cards:
        if x["kind"] == "missing":
            c["missing_p"] += x["amount"]
            c["missing_n"] += 1
        elif x["kind"] == "notfound":
            c["missing_p"] += x["amount"]
            c["notfound_p"] += x["amount"]
        elif x["kind"] == "mode":
            c["modes"] += 1
        elif x["kind"] == "parchi":
            c["parchi"] += 1
        elif x["kind"] == "notbilled":
            c["notbilled"] += 1
            c["notbilled_p"] += x["amount"]
        elif x["kind"] == "hand":
            c["hand"] += 1
        elif x["kind"] == "less":                        # S977
            c["less"] += 1
    return c


def summary_en(chk):
    """His line (S962, the mock-up's artboard 5): '<day>: all matched', else the counts -- to back-date, staff fixing, not
    explained -- every part named, empty parts left out."""
    d = dm(chk["day"])
    if chk.get("state") == "no_docterz":
        return "%s: waiting for the Docterz export" % d
    if chk.get("state") == "no_register":
        return "%s: the register is not filled yet" % d
    c = chk["counts"]
    parts = []
    if chk.get("reexport"):                              # S640: staff have ticked every Docterz line -- his re-export is next
        parts.append("Re-export %s from Docterz" % d)
        if chk.get("notright"):
            parts.append("%d marked not right by staff" % chk["notright"])
    if c.get("back_n"):
        parts.append("%d to back-date" % c["back_n"])
    cs = chk.get("cards") or []
    n_staff = sum(1 for x in cs if x["who"] in ("docterz", "parchi") and not x.get("tick"))
    if n_staff:
        parts.append("staff fixing %d" % n_staff)
    if c["hand"]:
        parts.append("%d to check by hand" % c["hand"])
    left = (chk.get("top") or {}).get("left") or 0
    if left:
        parts.append("%s not explained" % rs(abs(left)) if left > 0 else "%s more in Docterz, not explained" % rs(-left))
    if chk.get("not_fixed"):
        parts.append("%d not fixed after the re-export" % chk["not_fixed"])
    return "%s: %s" % (d, " · ".join(parts) if parts else "all matched")


def summary_hi(chk):
    d = dm(chk["day"])
    if chk.get("state") == "no_docterz":
        return "%s: Docterz export abhi nahi aaya" % d
    if chk.get("state") == "no_register":
        return "%s: register abhi nahi bhara" % d
    c = chk["counts"]
    parts = []
    cs = chk.get("cards") or []
    n_staff = sum(1 for x in cs if x["who"] in ("docterz", "parchi") and not x.get("tick"))
    if n_staff:
        parts.append("%d cheez theek karni" % n_staff if n_staff == 1 else "%d cheezein theek karni" % n_staff)
    if c["hand"]:
        parts.append("%d haath se dekhni" % c["hand"])
    if c.get("back_n"):
        parts.append("%d Dr sahab ke paas" % c["back_n"])
    left = (chk.get("top") or {}).get("left") or 0
    if left:
        parts.append(("%s ka pata nahi" if left > 0 else "%s ka pata nahi (Docterz mein zyada)") % rs(abs(left)))
    return "%s: %s" % (d, " · ".join(parts) if parts else "sab mil gaya")


def is_clean(chk):
    return (chk.get("state") == "checked" and not chk["cards"] and not chk.get("backdate")
            and not (chk.get("top") or {}).get("left"))


# ---------------------------------------------------------------- ticks
def _ticks(con, d):
    out = {}
    for r in con.execute("SELECT * FROM day_check_tick WHERE day=? AND state='live' ORDER BY id", (d,)):
        out[r["key"]] = dict(r)
    return out


def add_tick(con, d, key, act, who, reason="", pick=""):
    ensure(con)
    now = _stamp()
    con.execute("UPDATE day_check_tick SET state='undone' WHERE day=? AND key=? AND state='live'", (d, key))
    cur = con.execute("INSERT INTO day_check_tick (day, key, act, reason, pick, who, at) VALUES (?,?,?,?,?,?,?)",
                      (d, key, act, reason[:40], pick[:40], who, now))
    _audit_safe(con, "day_check_tick", cur.lastrowid, "tick_" + act, None, {"day": d, "key": key, "reason": reason, "pick": pick}, who)
    con.commit()
    return cur.lastrowid


def undo_tick(con, d, key, who):
    ensure(con)
    con.execute("UPDATE day_check_tick SET state='undone' WHERE day=? AND key=? AND state='live'", (d, key))
    _audit_safe(con, "day_check_tick", 0, "tick_undo", None, {"day": d, "key": key}, who)
    con.commit()


def _audit_safe(con, table, row_id, action, before, after, who):
    if not _audit:
        return
    try:
        _audit(con, table, row_id, action, before=before, after=after, who=who)     # finance_app.audit dumps them itself
    except Exception:                                    # noqa: BLE001 -- the audit never blocks the work
        pass


# ---------------------------------------------------------------- who may do what
def _user(u):
    return ((u or {}).get("user") or "").lower()


def _roles(u):
    return set((u or {}).get("roles") or [])


def _gate():
    """(u, english, err): the register's people (unit clinic) or the parchi's (unit slips); a checker reads English."""
    u, err = _require("maker", "checker", unit=UNIT)
    if err:
        u2, err2 = _require("maker", "checker", unit=SLIP_UNIT)
        if err2:
            return None, True, err
        u, err = u2, None
    return u, ("checker" in _roles(u)), None


def can_docterz(u):
    return _user(u) in DOCTERZ_USERS or "checker" in _roles(u)


def can_parchi(u):
    return _user(u) in PARCHI_USERS or "checker" in _roles(u)


# ---------------------------------------------------------------- the page
def _cards_html_own(con, chk, u, english, msg=""):
    """The one-line cards with their buttons. Used on the check page and under the register's three records."""
    d = chk["day"]
    out = []
    if msg:
        out.append(msg)
    head = summary_en(chk) if english else summary_hi(chk)
    cls = "all_agree" if is_clean(chk) else ("waiting_bank" if chk.get("state") != "checked" else "docterz_differs")
    out.append("<p class='verdict %s'>%s</p>" % (cls, _esc(head)))
    if chk.get("state") != "checked":
        out.append("<p class='mut'>%s</p>" % ("The check runs as soon as both the register and the Docterz export of this day are in."
                                              if english else "Register aur Docterz export dono aate hi yeh jaanch apne aap chalti hai."))
        return "".join(out)
    out.append(_s962_html(con, chk, u, english))         # S962 (D1080): the day in one line, what matched, his back-date list
    groups = (("docterz", "Docterz — Shivani, Alisha, Shavez", "Docterz — Shivani, Alisha, Shavez"),
              ("parchi", "Parchi — Shavez", "Parchi — Shavez"),
              ("hand", "Check by hand", "Haath se dekhein"))
    for g, en, hi in groups:
        cs = [c for c in chk["cards"] if c["who"] == g]
        if not cs:
            continue
        out.append("<h3 class='grp'>%s</h3>" % _esc(en if english else hi))
        if g == "docterz" and taps_on() and can_docterz(u) and _s978_open_plain(chk):   # S978: the per-card ticks, one tap
            _pk = [x["key"] for x in _s978_open_plain(chk)]
            out.append(_btn(d, "", "saball", ("All done (%d)" if english else "Sab ho gaya (%d)") % len(_pk), "",
                            "<input type='hidden' name='keys' value='%s'>" % _esc(",".join(_pk))))
        for c in cs:
            out.append(_one_card(con, c, u, english, d))
    if taps_on():
        out.append(_s978_made_html(con, d, u, english))  # S978: late parchis and register fixes, with their Undo
    out.append(_bank_html(con, d, u, english))           # S641: the bank part, as Morning match shows it
    for en, hi in chk.get("notes", []):
        out.append("<p class='mut'>%s</p>" % _esc(en if english else hi))
    out.append("<p class='mut'>%s</p>" % (
        "A tick is kept as a note; a line goes away only when the next Docterz export or the parchi shows the change."
        if english else "Tick sirf yaad ke liye hai; line tabhi hategi jab agla Docterz export ya parchi badlav dikhaye."))
    return "".join(out)


def _s962_line(chk, english):
    tp = chk.get("top") or {}
    if not tp:
        return ""
    if english:
        bits = ["Register %s" % rs(tp["reg"]), "= Docterz %s" % rs(tp["doc"])]
        if tp.get("bal"):                                # S1732
            bits.append("+ balances received %s" % rs(tp["bal"]))
        if tp["nid"]:
            bits.append("+ slips not in Docterz %s" % rs(tp["nid"]))
        if tp["back"]:
            bits.append("− refunded / never taken %s" % rs(tp["back"]))
        if tp["missing"]:
            bits.append("+ Docterz entries still missing %s" % rs(tp["missing"]))
        if tp["left"]:
            bits.append(("+ %s not explained" if tp["left"] > 0 else "− %s not explained (more in Docterz)") % rs(abs(tp["left"])))
    else:
        bits = ["Register %s" % rs(tp["reg"]), "= Docterz %s" % rs(tp["doc"])]
        if tp.get("bal"):                                # S1732
            bits.append("+ balance mila %s" % rs(tp["bal"]))
        if tp["nid"]:
            bits.append("+ Docterz se bahar parchi %s" % rs(tp["nid"]))
        if tp["back"]:
            bits.append("− lautaye / liye hi nahi %s" % rs(tp["back"]))
        if tp["missing"]:
            bits.append("+ Docterz mein entry baaki %s" % rs(tp["missing"]))
        if tp["left"]:
            bits.append(("+ %s ka pata nahi" if tp["left"] > 0 else "− %s ka pata nahi (Docterz mein zyada)") % rs(abs(tp["left"])))
    return " ".join(bits)


def _s962_html(con, chk, u, english):
    """S962 (D1080, the mock-up's artboards 4 and 5): the day in one line; what matched (folded); his back-date list -- for the
    staff with 'Paise liye hi nahi' and 'Dr sahab ko yaad dilayein', for him a link to his page."""
    d = chk["day"]
    out = ["<p class='s962top'>%s</p>" % _esc(_s962_line(chk, english))]
    rf = chk.get("refunds") or []
    mn = chk.get("matched_n") or 0
    if mn or rf:
        head = (("✓ %d patient%s match" % (mn, "" if mn == 1 else "s")) if english else ("✓ %d mareez mil gaye" % mn))
        if rf:
            head += (" · %d refund / radd matched" % len(rf)) if english else (" · %d refund / radd mil gaya" % len(rf))
        li = []
        for r in rf:
            what = "OPD" if r["series"] == "opd" else "X-ray / procedure"
            tb = (" · %s" % ("cash" if r["t_back"] == "cash" else "UPI")) if r["t_back"] else ""
            li.append("<li>%s · %s %s%s · %s ✓</li>" % (_esc(_who_en(r["pname"], r["cid"])), what, rs(r["shown"]), tb,
                                                         _esc((REFUND_EN if english else REFUND_HI)[r["word"]])))
        out.append("<details class='s962m'><summary>%s</summary><ul>%s</ul></details>" % (_esc(head), "".join(li)))
    rows = chk.get("backdate") or []
    if not rows:
        return "".join(out)
    staff = _user(u) in PARCHI_USERS + DOCTERZ_USERS
    out.append("<h3 class='grp'>%s (%d)</h3>" % ("Your back-date list · slips not in Docterz" if english
                                                  else "Dr sahab ki back-date list · parchi hai, Docterz mein nahi", len(rows)))
    if staff:
        last = _s962_last_remind(con)
        if last:
            out.append("<p class='mut'>Yaad dilaya: %s (%s)</p>" % (_esc(str(last["at"])[5:16]), _esc((last["who"] or "").title())))
        out.append(_btn(d, "remind", "remind", "Dr sahab ko yaad dilayein"))
    for b in rows:
        txt = "%s · %s · %s%s · %s" % (_who_en(b["name"], b["cid"]), b["what_en"] if english else b["what_hi"], rs(b["amount"]),
                                        (" · " + T_EN[b["tender"]]) if (english and b["tender"]) else "",
                                        ("in the register" if b["placed"] else "NOT in the register") if english else
                                        ("Dr sahab entry karenge" if b["placed"] else "register mein bhi nahi"))
        btn = ""
        if staff and b.get("slip_id") and not b["placed"]:   # the register holds a placed row's money: never 'not taken' 
            btn = _btn(d, b["key"], "nidfree", "Paise liye hi nahi", "x",
                       "<input type='hidden' name='slip' value='%d'><input type='hidden' name='kind' value='%s'>" % (b["slip_id"], _esc(b["kind"])))
        out.append("<div class='cline'><span class='ct'>%s</span><span class='cb'>%s</span></div>" % (_esc(txt), btn))
    if english:
        out.append("<p class='navrow'><a class='tb' href='%s'>Open your list (Entered / Not entering / Free / Wrong slip)</a></p>" % NID_PAGE)
    else:
        out.append("<p class='mut'>Yeh apne aap Dr sahab ki list par jaati hain — Cash / UPI kuch nahi bharna (register mein likha hai). "
                   "Sirf jab paise liye hi nahi, ek tap.</p>")
    return "".join(out)


def _s962_act(con, d, chk, a, f, u, who, english):
    """S962: the staff's two taps on his back-date list. -> (ok, err)."""
    if who not in PARCHI_USERS + DOCTERZ_USERS:          # the named staff only (cold review)
        return "", ("Not permitted." if english else "Aapke liye nahi.")
    rows = chk.get("backdate") or []
    if a == "nidfree":
        try:
            sid = int(f.get("slip") or 0)
        except (TypeError, ValueError):
            sid = 0
        kind = (f.get("kind") or "").strip()
        if not any(b.get("slip_id") == sid and b["kind"] == kind and not b["placed"] for b in rows):
            return "", ("This line has already changed — the page is fresh now." if english else "Yeh line badal chuki hai — page naya hai.")
        import not_in_docterz                            # noqa: PLC0415
        try:
            not_in_docterz.mark(con, who, sid, kind, "free")
        except not_in_docterz.MarkError as ex:
            return "", str(ex)
        return ("Noted: money never taken." if english else "Likh liya: paise liye hi nahi."), ""
    if not rows:
        return "", ("The list is empty." if english else "List khaali hai.")
    ensure(con)
    con.commit()
    con.execute("BEGIN IMMEDIATE")                       # cold review: two taps at once -- one push
    last = _s962_last_remind(con)
    now = _now()                                         # the clock add_tick stamps with
    if last:
        try:
            at = dt.datetime.strptime(str(last["at"])[:19], "%Y-%m-%d %H:%M:%S")
        except ValueError:
            at = None
        if at is not None and now - at < dt.timedelta(hours=REMIND_GAP_H):
            con.rollback()
            return "", "Pehle hi yaad dilaya — %s (%s). %d ghante mein ek baar." % (str(last["at"])[11:16], (last["who"] or "").title(), REMIND_GAP_H)
    cur = con.execute("INSERT INTO day_check_tick (day, key, act, reason, pick, who, at) VALUES (?,?,?,?,?,?,?)",
                      (d, "remind", "remind", "sending", str(len(rows)), who, _stamp()))
    tid = cur.lastrowid
    con.commit()
    body = "%s: %d slip%s not in Docterz — your back-date list (a reminder from %s)" % (dm(d), len(rows), "" if len(rows) == 1 else "s",
                                                                                     who.title())   # his phone: English
    sent, why = _s962_push(con, ["manoj"], "Back-date list", body, NID_PAGE, "s962-remind")
    con.execute("UPDATE day_check_tick SET reason=? WHERE id=?", ("sent" if sent else "not sent", tid))
    _audit_safe(con, "day_check_tick", tid, "tick_remind", None, {"day": d, "rows": len(rows), "sent": bool(sent)}, who)
    con.commit()
    return (("Dr sahab ko yaad dila diya." if sent else "Likh liya — push nahi gaya (%s)." % why), "")


def _bank_html(con, d, u, english):
    """S641: Morning match's bank words for the day (clinic_money.bank_part), the same for staff and the owner. Its flags are
    answered where they always were -- on Morning match."""
    try:
        import clinic_money                              # noqa: PLC0415
        b = clinic_money.bank_part(con, d, u)
    except Exception:                                    # noqa: BLE001
        return ""
    if not b:
        return ""
    out = ["<h3 class='grp'>%s</h3><p>%s</p>" % ("Bank" if english else "Bank", _esc(b["line"]))]
    for f in b["flags"]:
        out.append("<div class='cline'><span class='ct'>%s</span><span class='cb'><a class='tb x' href='/finance/clinic/match/%s'>%s</a></span></div>"
                   % (_esc(f["text"]), d, "Answer on Morning match" if english else "Morning match par jawab"))
    if b["waiting"]:
        out.append("<details><summary class='mut'>%s (%d)</summary><ul>%s</ul><p class='mut'>%s</p></details>" % (
            "Waiting for the bank" if english else "Bank ka intezaar", len(b["waiting"]),
            "".join("<li class='mut'>%s</li>" % _esc(n) for n in b["waiting"]),
            "Money still on its way is not a flag; it becomes one only if it has not arrived after two banking days."))
    return "".join(out)


def _btn(d, key, act, label, cls="", extra=""):
    return ("<form method='post' action='/finance/clinic/check/%s/act' class='inline'>"
            "<input type='hidden' name='key' value='%s'><input type='hidden' name='act' value='%s'>%s"
            "<button type='submit' class='tb %s'>%s</button></form>" % (d, _esc(key), act, extra, cls, _esc(label)))


def _s1438_desk(d, english):
    return "<a class='tb' href='/finance/slips/desk?day=%s'>%s</a>" % (d, "Correct the slip" if english else "Parchi theek karein")


def _s1438_empties(c):
    """S1438 (F-2275): taking the repeated line(s) off would leave that slip with nothing on it -- a whole slip written twice, as on 16-Dec,
    when the second one was another patient's. The desk corrects it; nothing is left empty."""
    its = {i["id"] for i in (c.get("items") or [])}
    have = {i["id"] for i in ((c.get("slip") or {}).get("items") or [])}
    return bool(have) and have <= its


def _s1438_named(con, d, cid):
    try:
        import slip_correct                              # noqa: PLC0415
        return slip_correct.names_patient(con, d, cid)
    except Exception:                                    # noqa: BLE001 -- the parchi form's link, as before
        return False


def _one_card(con, c, u, english, d):
    txt = c["en"] if english else c["hi"]
    t = c.get("tick")
    btns = []
    status = ""
    if t:
        who = (t["who"] or "").title()
        word = {"added": ("Added", "Add kar diya"), "changed": ("Changed", "Badal diya"), "notright": ("Not right", "Sahi nahi"),
                "found": ("Found", "Mil gaya"), "regmistake": ("Register mistake", "Register ki galti"),
                "dunno": ("Don't know — sent to Dr Manoj", "Pata nahi — Dr sahab ko bheja"),   # S978
                "regfix": ("Register corrected", "Register theek kiya"), "lateslip": ("Parchi made", "Parchi bani")}.get(t["act"], (t["act"], t["act"]))
        extra = ""
        if t["act"] == "notright" and t["reason"]:
            extra = " — " + (NOT_RIGHT_EN if english else NOT_RIGHT_HI).get(t["reason"], t["reason"])
        if t["act"] == "found" and t["pick"]:
            extra = " — ID %s" % t["pick"]
        status = "<span class='tk'>✓ %s%s · %s %s · %s</span>" % (
            _esc(word[0] if english else word[1]), _esc(extra), _esc(who), _esc((t["at"] or "")[11:16]),
            (("Dr Manoj decides" if english else "Dr sahab dekhenge") if t["act"] == DUNNO_ACT else   # S978
             "waits for the Docterz export" if english and c["who"] == "docterz" else
             ("Docterz export ka intezaar" if c["who"] == "docterz" else ("waits for the parchi" if english else "parchi ka intezaar"))))
        if _user(u) == (t["who"] or "").lower() or "checker" in _roles(u):
            btns.append(_btn(d, c["key"], "undo", "Undo" if english else "Wapas", "x"))
    elif c["who"] == "docterz" and can_docterz(u):
        if c.get("not_fixed"):                           # S640: ticked, re-exported, still there
            nf = c["not_fixed"]
            status = "<span class='tk' style='color:#9c2a20'>%s</span>" % _esc(
                ("Not fixed — the Docterz export after %s's tick (%s) still shows it" if english else
                 "Theek nahi hua — %s ke tick (%s) ke baad ke Docterz export mein bhi hai") % ((nf["who"] or "").title(), (nf["at"] or "")[5:16]))
        if c["kind"] in ("missing", "notbilled"):
            btns.append(_btn(d, c["key"], "added", "Added" if english else "Add kar diya"))
            if c.get("slip") is not None and _SA() is not None:
                btns.append(_btn(d, c["key"], "notpaid", "Not paid" if english else "Paise nahi liye", "x",
                                 "<input type='hidden' name='slip' value='%d'>" % c["slip"]["id"]))
                if c.get("item") is not None and c["item"]["kind"] in ("xray", "proc"):
                    sa = _SA()
                    sel = "".join("<option value='%s'>%s</option>" % (k, _esc(e if english else h)) for k, h, e in sa.REASONS)
                    btns.append(_btn(d, c["key"], "free", "Free", "x",
                                     "<input type='hidden' name='slip' value='%d'><input type='hidden' name='item' value='%d'>"
                                     "<select name='reason' class='rs'>%s</select>" % (c["slip"]["id"], c["item"]["id"], sel)))
        elif c["kind"] == "mode":
            btns.append(_btn(d, c["key"], "changed", "Changed" if english else "Badal diya"))
            sel = "".join("<option value='%s'>%s</option>" % (k, _esc(e if english else h)) for k, h, e in NOT_RIGHT)
            btns.append(_btn(d, c["key"], "notright", "Not right" if english else "Sahi nahi", "x",
                             "<select name='reason' class='rs'>%s</select>" % sel))
        elif c["kind"] == "less":                        # S977 (K2.3): register wrong, or who did not pay
            _rb = _s978_regbtn(con, c, d, english) if taps_on() else ""   # S978 (K2.4): the register one-tap
            btns.append(_rb or "<a class='tb' href='/finance/clinic/register/%s'>%s</a>" % (
                d, "The register was wrong" if english else "Register galat tha"))
            if c.get("cands") and _SA() is not None:
                sel = "".join("<option value='%s'>%s</option>" % (_esc(cid), _esc(_who_en(nm, cid))) for cid, nm in c["cands"])
                btns.append(_btn(d, c["key"], "lessnp", "Did not pay" if english else "Paise nahi diye", "x",
                                 "<select name='pick' class='rs'>%s</select>" % sel))
                if taps_on() and not c.get("s999"):      # S978 (F-1733): a refund, always paid back in cash
                    btns.append(_btn(d, c["key"], "lessref", "It was a refund (cash)" if english else "Refund tha (cash)", "x",
                                     "<select name='pick' class='rs'>%s</select>" % sel))
                elif taps_on():                          # S999 (review 1): the register's own line holds a refund now
                    btns.append("<a class='tb' href='/finance/clinic/register/%s'>%s</a>" % (
                        d, "A refund: write it in 'Cash given back'" if english else "Refund tha: 'Cash wapas diye' mein likhiye"))
            if taps_on():
                btns.append(_btn(d, c["key"], "dunno", "Don't know" if english else "Pata nahi", "x"))
        elif c["kind"] == "notfound" and taps_on() and str(c["key"]).count(":") == 2:   # S978 (K2.2): the three taps
            btns.extend(_s978_nf_btns(con, c, u, english, d))
        elif c["kind"] == "notfound":
            opts = _day_people(con, d)
            if c.get("cands"):                           # S977: the day's patients with no paid bill first
                _cs = [x[0] for x in c["cands"]]
                opts = list(c["cands"]) + [o for o in opts if o[0] not in _cs]
            sel = "".join("<option value='%s'>%s</option>" % (_esc(cid), _esc("%s (%s)" % (nm, cid))) for cid, nm in opts)
            btns.append(_btn(d, c["key"], "found", "Found it" if english else "Mil gaya", "",
                             "<select name='pick' class='rs'>%s</select>" % sel))
            btns.append("<a class='tb x' href='/finance/clinic/register/%s'>%s</a>" % (d, "Register mistake" if english else "Register ki galti"))
            if can_parchi(u) and _late_ok(d):                                # S968: money with no parchi -- the parchi too
                btns.append("<a class='tb' href='/finance/slips?s=%s&day=%s'>%s</a>" % (
                    "opd" if c.get("section") == "consult" else "xp", d, "Make the parchi" if english else "Parchi banayein"))
    elif c["who"] == "parchi" and can_parchi(u):
        s = c.get("slip")
        late_ok = _late_ok(d)
        if c.get("pkind") == "dup_item" and late_ok and _s1438_empties(c):   # S1438: his second slip is most likely another patient's
            btns.append(_s1438_desk(d, english))
        elif c.get("pkind") == "dup_item":
            btns.append(_btn(d, c["key"], "dupitem", "Remove duplicate" if english else "Duplicate hatao"))
        elif c.get("pkind") == "opd_wrong_id":
            btns.append(_btn(d, c["key"], "fixid", ("Make it ID %s" if english else "ID %s karein") % c["to_cid"], "",
                             "<input type='hidden' name='slip' value='%d'><input type='hidden' name='to' value='%s'>"
                             % (s["id"], _esc(c["to_cid"]))))
            btns.append(_btn(d, c["key"], "dupslip", "Remove duplicate" if english else "Duplicate hatao", "x",
                             "<input type='hidden' name='slip' value='%d'>" % s["id"]))
        elif c.get("pkind") == "opd_dup":
            btns.append(_btn(d, c["key"], "dupslip", "Remove duplicate" if english else "Duplicate hatao", "",
                             "<input type='hidden' name='slip' value='%d'>" % s["id"]))
        elif c.get("pkind") == "parchi_missing" and late_ok and _s1438_named(con, d, c.get("cid")):
            btns.append(_s1438_desk(d, english))
        elif c.get("pkind") in ("opd_missing", "parchi_missing"):
            if late_ok:
                series = "opd" if c.get("pkind") == "opd_missing" else "xp"
                btns.append("<a class='tb' href='/finance/slips?s=%s&day=%s'>%s</a>" % (series, d, "Fix" if english else "Theek karein"))
        elif c.get("pkind") == "refund_reg":                                 # S999: the register's refund line, or the desk
            btns.append("<a class='tb' href='/finance/slips/desk'>%s</a>" % ("Desk: Refund" if english else "Desk: Paise wapas"))
            btns.append("<a class='tb x' href='/finance/clinic/register/%s'>%s</a>" % (d, "The register" if english else "Register theek karein"))
        elif c.get("pkind") in ("parchi_short", "parchi_over") and s is not None and late_ok:
            btns.append(_btn(d, c["key"], "rewrite", "Fix" if english else "Theek karein", "",
                             "<input type='hidden' name='slip' value='%d'>" % s["id"]))
        if not late_ok and c.get("pkind") in ("opd_missing", "parchi_missing", "parchi_short", "parchi_over", "dup_item", "opd_dup", "opd_wrong_id"):
            status = "<span class='mut'>%s</span>" % ("older than 7 days — the parchi can no longer be changed"
                                                      if english else "7 din se purani — parchi ab nahi badal sakti")
    return "<div class='cline'><span class='ct'>%s</span>%s<span class='cb'>%s</span></div>" % (_esc(txt), status, "".join(btns))


def _export_at(con, d):
    try:
        r = con.execute("SELECT taken_at FROM clinic_day_revenue WHERE business_date=?", (d,)).fetchone()
        return (r[0] or "") if r else ""
    except Exception:                                    # noqa: BLE001
        return ""


STAFF_DAYS = 7                                           # the staff see a week of days: the parchi's own late window


def staff_lines(con, u):
    """S640 (D776 stage 3): what one login has to correct, the day before today back STAFF_DAYS days (never before the lists'
    floor): the Docterz lines for Shivani, Alisha, Shavez; the parchi lines for Shavez and Bhati. A line ticked and waiting for
    the re-export is not theirs to do; a line the re-export did not fix is, again. {open, text, days} -- text names them."""
    who = _user(u)
    want = set()
    if who in DOCTERZ_USERS:
        want.add("docterz")
    if who in PARCHI_USERS:
        want.add("parchi")
    if not want:
        return dict(open=0, text="", days=[])
    floor = "2026-10-01"
    try:
        import aaj_floor                                 # noqa: PLC0415 -- the lists' own floor, when it says one
        floor = aaj_floor.floor_for(con, _require, u) or floor
    except Exception:                                    # noqa: BLE001
        pass
    today = dt.date.today()
    n, bits, days = 0, [], []
    for i in range(1, STAFF_DAYS + 1):
        d = (today - dt.timedelta(days=i)).isoformat()
        if d < str(floor):
            break
        chk = check_day(con, d)
        if chk.get("state") != "checked":
            continue
        mine = [c for c in chk["cards"] if c["who"] in want and not c.get("tick")]
        if not mine:
            continue
        days.append(d)
        n += len(mine)
        bits.append("%s: %s" % (dm(d), " | ".join(("Phir se — " if c.get("not_fixed") else "") + c["hi"] for c in mine)))
    text = ""
    if n:
        text = "Din ki galtiyan (%d) — %s" % (n, " ;  ".join(bits))
        if len(text) > 600:
            text = text[:590].rsplit(" ", 1)[0] + " …"
    return dict(open=n, text=text, days=days)


@bp.route("/finance/clinic/check/api/mine")
def api_mine():
    u, english, err = _gate()
    if err:
        return err
    con = _db()
    _CR()._ensure(con)
    ensure(con)
    from flask import jsonify                            # noqa: PLC0415
    return jsonify(ok=True, **staff_lines(con, u))


@bp.route("/finance/clinic/check/mine")
def mine():
    """The page a staff line opens: the oldest day that still has lines for this login (else yesterday)."""
    u, english, err = _gate()
    if err:
        return redirect("/finance/clinic/register", code=302)
    con = _db()
    _CR()._ensure(con)
    ensure(con)
    s = staff_lines(con, u)
    days = s["days"]
    if not days and english:                             # S641: his tile -- every kind of line, the last STAFF_DAYS days
        for i in range(1, STAFF_DAYS + 1):
            dd = (dt.date.today() - dt.timedelta(days=i)).isoformat()
            ck = check_day(con, dd)
            if ck.get("state") == "checked" and ck["cards"]:
                days.append(dd)
    d = days[-1] if days else (dt.date.today() - dt.timedelta(days=1)).isoformat()
    return redirect("/finance/clinic/check/%s#check" % d, code=302)


def _late_ok(d):
    SL = _SL()
    if SL is None:
        return False
    try:
        return SL._late_day(d) == d
    except Exception:                                    # noqa: BLE001
        return False


def _day_people(con, d):
    seen, out = set(), []
    for r in con.execute("SELECT clinic_id, patient FROM clinic_day_line WHERE business_date=? ORDER BY section, sn", (d,)):
        cid = str(r["clinic_id"] or "")
        if cid and cid not in seen:
            seen.add(cid)
            out.append((cid, (r["patient"] or "").strip()))
    return out


@bp.route("/finance/clinic/check/<date>")
def page(date):
    u, english, err = _gate()
    CR = _CR()
    if err:
        return CR._shell("Day check", CR._denied())
    if not _iso_ok(date):
        return CR._shell("Day check", "<div class='card'><h2>Not a date.</h2></div>")
    con = _db()
    CR._ensure(con)
    ensure(con)
    chk = check_day(con, date)
    msg = ""
    if request.args.get("ok"):
        msg = "<div class='ok'>%s</div>" % _esc(request.args.get("ok"))
    if request.args.get("err"):
        msg = "<div class='bad'>%s</div>" % _esc(request.args.get("err"))
    t = CR.three_way(con, date)
    body = (CR._compare_html(t, date).replace("<details class=\"card\">", "<details class=\"card\" open>", 1)
            + "<div class='card' id='check'><h2>%s</h2>%s</div>" % (
                ("The day's corrections — %s" if english else "Din ki galtiyan — %s") % dm(date), cards_html(con, chk, u, english, msg))
            + "<p class='navrow noprint'><a class='btn' href='/finance/clinic/register/%s'>%s</a>"
              "<a class='btn' href='/finance/clinic/register/list'>%s</a></p>" % (
                date, "the register of this day" if english else "is din ka register", "all days" if english else "sab din")
            + STYLE)
    return CR._shell(("Day check — %s" if english else "Din ki jaanch — %s") % dm(date), body)


@bp.route("/finance/clinic/check/<date>/act", methods=["POST"])
def act(date):
    u, english, err = _gate()
    if err or not _iso_ok(date):
        return redirect("/finance/clinic/register", code=303)
    con = _db()
    ensure(con)
    f = request.form
    key, a, who = (f.get("key") or "")[:120], f.get("act") or "", _user(u)
    back = "/finance/clinic/check/%s" % date

    def done(ok="", er=""):
        q = ("?ok=" + _q(ok)) if ok else (("?err=" + _q(er)) if er else "")
        return redirect(back + q + "#check", code=303)

    chk = check_day(con, date)
    card = next((c for c in chk["cards"] if c["key"] == key), None)
    if a in ("nidfree", "remind"):                     # S962: the staff's two taps on his back-date list
        try:
            return done(*_s962_act(con, date, chk, a, f, u, who, english))
        except Exception as ex:                          # noqa: BLE001 -- a locked database or a refusal reads as it is
            try:
                con.rollback()
            except Exception:                            # noqa: BLE001
                pass
            return done(er=str(ex)[:200])
    if a in ("undolate", "undoreg", "saball") and taps_on():   # S978: rows with no card of their own
        try:
            if a == "saball":
                if not can_docterz(u):
                    return done(er="Not permitted." if english else "Aapke liye nahi.")
                n = _s978_saball(con, date, chk, who, set(k for k in (f.get("keys") or "").split(",") if k))
                return done(("%d line(s) ticked." % n) if english else ("%d line tick ki." % n))
            return done(*_s978_undo(con, date, a, int(f.get("tid") or 0), u, who, english))
        except Exception as ex:                          # noqa: BLE001
            try:
                con.rollback()
            except Exception:                            # noqa: BLE001
                pass
            return done(er=str(ex)[:200])
    if a == "undo":
        undo_tick(con, date, key, who)
        if key.startswith("nf:") and key.count(":") == 2:   # S977 (re-look): a tick under the old key, with its tender
            for _t in TENDERS:
                undo_tick(con, date, "nf:%s:%s" % (_t, key[3:]), who)
        return done("Undone." if english else "Wapas le liya.")
    if card is None:
        return done(er="This line has already changed — the page is fresh now." if english else "Yeh line badal chuki hai — page naya hai.")
    try:
        if a in ("added", "changed", "notright", "found") and card["who"] == "docterz" and can_docterz(u):
            reason = f.get("reason") or ""
            if a == "notright" and reason not in NOT_RIGHT_EN:
                reason = "other"
            add_tick(con, date, key, a, who, reason=reason, pick=(f.get("pick") or "")[:12])
            if a == "found" and chk.get("rev"):          # S977 (review): no Docterz edit -- the parchi settles it
                return done("Noted. Make the parchi; the day matches by itself." if english
                            else "Likh liya. Parchi banaiye; din apne aap mil jayega.")
            return done("Noted. The line goes when the Docterz export shows it." if english
                        else "Likh liya. Docterz export mein dikhte hi line hat jayegi.")
        if a == "lessnp" and card.get("kind") == "less" and can_docterz(u):   # S977 (K2.3)
            return done(*_s977_lessnp(con, date, card, (f.get("pick") or "")[:12], who, english))
        if a == "lessref" and card.get("kind") == "less" and can_docterz(u) and taps_on() and not card.get("s999"):   # S978 (F-1733); S999
            return done(*_s977_lessnp(con, date, card, (f.get("pick") or "")[:12], who, english, how="returned"))
        if a == "lateslip" and card.get("kind") == "notfound" and can_docterz(u) and taps_on():   # S978 (K2.2)
            return done(*_s978_late(con, date, card, f, who, english))
        if a == "regfix" and card.get("kind") in ("notfound", "less") and can_docterz(u) and taps_on():   # S978 (K2.4)
            return done(*_s978_regfix(con, date, card, f, who, english))
        if (a == "dunno" and card["who"] == "docterz" and card.get("kind") in ("notfound", "less") and can_docterz(u)
                and taps_on()):                          # S978: the line goes to his push
            add_tick(con, date, key, DUNNO_ACT, who)
            _s978_push(con, date)
            return done("Sent to Dr Manoj." if english else "Dr sahab ko bheja.")
        if a in ("notpaid", "free") and card["who"] == "docterz" and can_docterz(u):
            sa = _SA()
            sid = int(f.get("slip") or 0)
            if a == "free":
                sa.add_discount(con, who, sid, int(f.get("item") or 0), None, True, f.get("reason") or "other", note="day check")
            else:
                sa.add_cancel(con, who, sid, (card.get("cid") or ""), "never_taken", note="day check")
            return done("Sent for approval." if english else "Manzoori ke liye gaya.")
        if card["who"] == "parchi" and can_parchi(u):
            if a == "dupitem":
                return done(*_remove_items(con, card, who, english))
            if a == "dupslip":
                return done(*_void_slip(con, card, int(f.get("slip") or 0), who, english, "duplicate (day check)"))
            if a == "fixid":
                return done(*_fix_id(con, card, int(f.get("slip") or 0), f.get("to") or "", who, english))
            if a == "rewrite":
                ok, er = _void_slip(con, card, int(f.get("slip") or 0), who, english, "written again (day check)")
                if er:
                    return done(er=er)
                s = card["slip"]
                return redirect("/finance/slips?s=xp&day=%s&no=%d" % (date, s["slip_no"]), code=303)
    except Exception as ex:                              # noqa: BLE001 -- slip_adjust's own refusals read as they are
        return done(er=str(ex)[:200])
    return done(er="Not permitted." if english else "Aapke liye nahi.")


def _s977_lessnp(con, d, card, pick, who, english, how="never_taken"):
    """S977 (K2.3): the picked patient did not pay -- slip_adjust's own 'money never taken' radd on that patient's one slip of
    the head (pending his approval, as every radd). Refused when the pick is not on the card, or the patient has no single slip
    of that head and amount. -> (ok, er)."""
    if not pick or pick not in [c for c, _n in (card.get("cands") or [])]:
        return "", ("Pick a patient from the list." if english else "List mein se mareez chuniye.")
    sa = _SA()
    if sa is None:
        return "", ("The radd entry is not reachable — tell Dr Manoj." if english else "Radd entry nahi ho saki — Dr sahab ko batayein.")
    sec, g = card.get("section"), int(card.get("amount") or 0)
    hit = []
    for s in _parchi(con, d):
        if str(s.get("clinic_id") or "") != pick or s.get("cancel"):
            continue
        if sec == "consult" and s["series"] == "opd":
            hit.append(s)
        elif sec in ("xray", "proc") and s["series"] == "xp":
            its = s.get("items") or []
            if its and all(it.get("kind") == sec for it in its) and sum(int(it.get("expect_p") or 0) for it in its) == g:
                hit.append(s)
    if len(hit) != 1:
        return "", (("No single parchi of this patient for this bill (%d found) — tell Dr Manoj." % len(hit)) if english else
                    ("Is bill ki ek parchi nahi mili (%d) — Dr sahab ko batayein." % len(hit)))
    # review M4: the radd must take out exactly this one bill -- tried first as the day check will read it
    lines, _legs = _docterz(con, d)
    slips = _parchi(con, d)
    for s in slips:
        if s["id"] == hit[0]["id"]:
            s["cancel"] = {"state": "pending"}
    if hit[0]["series"] == "opd":
        try:
            fee = int(_SL().usual_fee(con, d) or 0) if _SL() is not None else 0
        except Exception:                                # noqa: BLE001
            fee = 0
        items = [("consult", fee, "")]
    else:
        items = _s962_items(con, hit[0]["id"])
    trial = dict(slip_id=hit[0]["id"], series=hit[0]["series"], slip_no=hit[0]["slip_no"], cid=pick, how=how, tender=("cash" if how == "returned" else ""),
                 state="pending", made_by=who, made_at="", paid="", items=items, amount=sum(x[1] for x in items), name="")
    before, _r = _s962_hold(lines, _parchi(con, d), _cancels(con, d))
    after, _r = _s962_hold(lines, slips, _cancels(con, d) + [trial])
    took = [ln for ln in lines if (ln["section"], ln["sn"]) in after and (ln["section"], ln["sn"]) not in before]
    if len(took) != 1 or took[0]["amount_p"] != g or took[0]["section"] != sec or took[0]["cid"] != pick:
        return "", ("This patient's parchi would not take out exactly this one bill — tell Dr Manoj." if english else
                    "Is mareez ki parchi se theek yahi ek bill nahi hatega — Dr sahab ko batayein.")
    try:
        sa.add_cancel(con, who, int(hit[0]["id"]), pick, how, note=("day check S978 refund" if how == "returned" else "day check S977"),
                      tender=("cash" if how == "returned" else ""))   # S978: a refund is always paid back in cash (D1109)
    except Exception as ex:                              # noqa: BLE001 -- slip_adjust's own refusal (7 days, already radd) as it is
        try:
            con.rollback()
        except Exception:                                # noqa: BLE001
            pass
        return "", str(ex)[:200]
    if how == "returned":                                # S978
        _s978_push(con, d)
        return ("Refund noted (cash) — sent for approval; the day matches once it is in." if english else
                "Refund likh liya (cash) — manzoori ke liye gaya; din mil jayega."), ""
    return ("Sent for approval — the day matches once it is in." if english else "Manzoori ke liye gaya — din mil jayega."), ""


def _q(s):
    from urllib.parse import quote                       # noqa: PLC0415
    return quote(str(s), safe="")


def _remove_items(con, card, who, english):
    """Remove the repeated line(s) the check found -- exactly those rows, each audited whole."""
    its = card.get("items") or []
    if not its or not _late_ok(card["day"]):
        return "", ("Not this line." if english else "Yeh line nahi.")
    n = 0
    for it in its:
        row = con.execute("SELECT * FROM slip_item WHERE id=?", (it["id"],)).fetchone()
        if row is None:
            continue
        con.execute("DELETE FROM slip_item WHERE id=?", (it["id"],))
        con.execute("UPDATE slip SET updated_by=?, updated_at=? WHERE id=?", (who, _stamp(), row["slip_id"]))
        _audit_safe(con, "slip_item", it["id"], "slip_item_removed_duplicate", dict(row), None, who)
        n += 1
    con.commit()
    if not n:
        return "", ("Already removed." if english else "Pehle hi hat chuki.")
    return ("Duplicate removed." if english else "Duplicate hata diya."), ""


def _void_slip(con, card, slip_id, who, english, why):
    s = card.get("slip")
    if s is None or s["id"] != slip_id:
        return "", ("Not this parchi." if english else "Yeh parchi nahi.")
    if not _late_ok(card["day"]):
        return "", ("Older than 7 days." if english else "7 din se purani.")
    row = con.execute("SELECT * FROM slip WHERE id=? AND state='ok'", (slip_id,)).fetchone()
    if row is None:
        return "", ("Already changed." if english else "Pehle hi badal chuki.")
    con.execute("UPDATE slip SET state='void', note=?, updated_by=?, updated_at=? WHERE id=?", (why, who, _stamp(), slip_id))
    _audit_safe(con, "slip", slip_id, "slip_void", {"state": "ok"}, {"state": "void", "why": why}, who)
    con.commit()
    return ("Parchi %d taken off." % row["slip_no"] if english else "Parchi %d hata di." % row["slip_no"]), ""


def _fix_id_own(con, card, slip_id, to, who, english):
    s = card.get("slip")
    to = "".join(ch for ch in str(to) if ch.isalnum())[:12]
    if s is None or s["id"] != slip_id or not to or to != str(card.get("to_cid") or ""):
        return "", ("Not this parchi." if english else "Yeh parchi nahi.")
    row = con.execute("SELECT * FROM slip WHERE id=? AND state='ok'", (slip_id,)).fetchone()
    if row is None:
        return "", ("Already changed." if english else "Pehle hi badal chuki.")
    con.execute("UPDATE slip SET clinic_id=?, name_seen='', updated_by=?, updated_at=? WHERE id=?", (to, who, _stamp(), slip_id))
    _audit_safe(con, "slip", slip_id, "slip_id_fixed", {"clinic_id": row["clinic_id"]}, {"clinic_id": to, "via": "day check"}, who)
    con.commit()
    return ("Parchi %d now carries ID %s." % (row["slip_no"], to) if english else "Parchi %d par ab ID %s." % (row["slip_no"], to)), ""


STYLE = """<style>
h3.grp{font-size:18px;margin:16px 0 6px;color:var(--accent)}
.cline{border:2px solid var(--line);border-radius:9px;padding:10px 12px;margin:0 0 10px;background:#fff}
.cline .ct{display:block;font-size:18px;line-height:1.45;overflow-wrap:anywhere}
.cline .tk{display:block;color:#2c6e2f;font-size:16px;margin-top:4px}
.cline .cb{display:block;margin-top:6px}
.cline form.inline{display:inline-block;margin:6px 8px 0 0}
button.tb,a.tb{display:inline-block;background:var(--accent);color:#fff;border:0;border-radius:9px;padding:11px 16px;
 font-size:17px;font-weight:600;cursor:pointer;text-decoration:none;min-height:48px}
button.tb.x,a.tb.x{background:var(--paper);color:var(--accent);border:2px solid var(--accent)}
select.rs{display:block;width:100%;font-size:18px;min-height:50px;padding:6px;border:2px solid #5b6b76;border-radius:8px;
 margin:0 0 6px;background:#fff;color:var(--ink)}
.cline form.inline:has(select){display:block;margin-right:0}
.cline a.tb{margin:10px 8px 0 0}
@media (max-width:620px){button.tb,a.tb{padding:11px 12px}}
p.s962top{font-size:18px;font-weight:600;line-height:1.5;margin:8px 0 10px;overflow-wrap:anywhere}
details.s962m{margin:0 0 12px}details.s962m summary{font-size:17px;color:#2c6e2f;cursor:pointer}
.cline form.s978{display:block;margin:6px 0 0}.cline form.s978 label{display:block;font-size:16px;margin:8px 0 2px}
.cline form.s978 input.rs{box-sizing:border-box}
</style>"""


# ================================================================ S1029 (S582, 01-Dec-2026; F-1879): the day check's "ID theek karein" puts Docterz's ID on a parchi only
# when it is digits, or the ID of a patient the clinic already knows (slip_log._s1025_id_ok -- the same test as the parchi forms); else it says
# to correct the ID in Docterz. A fault in the test: as before.
def _fix_id(con, card, slip_id, to, who, english):      # was S1029: an ID with letters is refused first
    msg = ""
    try:
        SL = _SL()
        t = "".join(ch for ch in str(to) if ch.isalnum())[:12]
        if SL is not None and t and not SL._s1025_id_ok(con, t):
            msg = ("Docterz's ID here has letters; a parchi takes a clinic ID of digits only. Correct it in Docterz, then check again."
                   if english else "Docterz ki is ID mein akshar hain — parchi par sirf number wali ID lagti hai. Docterz mein theek karke dobara dekhein.")
    except Exception:                                    # noqa: BLE001
        msg = ""
    if msg:
        return "", msg
    return _fix_id_own(con, card, slip_id, to, who, english)


# ================================================================ S1034 (S584, 01-Dec-2026): a refund day whose boxes were written NET
# A day saved with the register's own refund line ('Cash wapas diye', S999) is read GROSS: its boxes are what was taken, and a radd
# Docterz cancelled too is counted back on Docterz's side. On 30-Nov the staff wrote the boxes already net of the refund AND filled
# 'Cash wapas diye' -- the gross reading then showed Docterz Rs 600 more, "not explained", though the money matched to the rupee.
# Now: when the gross reading leaves Docterz more by EXACTLY the refund line, the refund line equals the desk's refunds, and the
# same day read NET balances to the paisa, the net reading is the day's answer, with one note saying so. Anything else (or any
# fault here): the gross reading, exactly as before. The net reading is check_day's own body with _s999_reg answering "net" for
# this thread only.
import threading as _s1034_threading

_S1034_TL = _s1034_threading.local()
def _s999_reg(con, d):                                   # was S1034: the net reading takes no register refund
    if getattr(_S1034_TL, "net", False):
        return False, 0
    return _s999_reg_own(con, d)


def _check_day_net(con, d):                              # S1034: the day read gross; a refund counted twice is read again as a net day
    out = _check_day_own(con, d)
    try:
        tp = out.get("top") or {}
        if out.get("state") != "checked" or not tp.get("gross"):
            return out
        g = -int(tp.get("left") or 0)
        w = int(tp.get("wapas") or 0)
        if w <= 0 or g != w or int(tp.get("desk") or 0) != w:   # the whole refund line counted twice, nothing else
            return out
        _S1034_TL.net = True
        try:
            alt = _check_day_own(con, d)
        finally:
            _S1034_TL.net = False
        at = alt.get("top") or {}
        if alt.get("state") != "checked" or int(at.get("left") or 0) != 0:
            return out
        alt["s999"] = out.get("s999")                    # the refund line against the desk: as the gross reading found it
        for _c in alt.get("cards", []):                  # second look: the day has its refund line -- no refund tap on a card
            if _c.get("kind") == "less":
                _c["s999"] = True
        alt["s1034_net"] = dict(wapas=w, gap=g)
        at["netread"] = w
        alt["notes"].insert(0, ("The register's boxes were written after the refund (the 'Cash wapas diye' %s was already "
                                "taken out of them) — read as a net day: matched, nothing counted back" % rs(w),
                                "Register ke khaane refund ke baad likhe gaye ('Cash wapas diye' ke %s pehle hi ghata diye gaye "
                                "the) — net din ki tarah padha: mil gaya, kuch wapas nahi gina" % rs(w)))
        return alt
    except Exception:                                    # noqa: BLE001 -- S1034: any fault, the gross reading as before
        _S1034_TL.net = False
        return out


# ================================================================ S1036 (S584, 01-Dec-2026; S582's review note): slip_adjust's refusals (Hindi) read in
# English on his English day check page. Only the words change; a refusal it does not know is shown as it came. A fault: as before.
import re as _s1036_re

S1036_EN = [
    (r"Clinic ID mein sirf number likhein — Docterz mein jis ID par bill bana tha\.", "A clinic ID is digits only — the ID Docterz billed under."),
    (r"Clinic ID likhein — Docterz mein jis ID par bill bana tha\.", "Write the clinic ID — the ID Docterz billed under."),
    (r"Yeh parchi (\d+) din se purani hai\.", r"This parchi is older than \1 days."),
    (r"Is parchi ka radd pehle se likha hai\.", "This parchi's cancellation is already written."),
    (r"Is parchi par cash wapas likha hai — Sir badlenge\.", "Cash given back is written on this parchi — Sir will change it."),
    (r"Is (?:line|parchi) par cash wapas \(refund\) likha hai — Sir badlenge\.", "Cash given back (a refund) is written here — Sir will change it."),
    (r"OPD parchi nahi mili\.", "The OPD parchi was not found."),
    (r"(?<![A-Za-z] )Parchi nahi mili\.", "The parchi was not found."),
    (r"Chhoot mein rupaye likhein \(jaise 100\)\.", "Write the discount in rupees (e.g. 100)."),
    (r"Rupaye likhein \(jaise 100\)\.", "Write the rupees (e.g. 100)."),
    (r"Yeh line nahi mili\.", "The line was not found."),
    (r"Sirf likhi hui ya radd parchi\.", "Only a written or cancelled parchi."),
    (r"Chhoot sirf X-ray / procedure par\.", "A discount is for an X-ray or procedure line only."),
    (r"Chhoot ki wajah chunein\.", "Choose the reason for the discount."),
    (r"Is line ka rate nahi hai — Free likhne ke liye rate chahiye\.", "This line has no rate — a rate is needed to write it Free."),
    (r"Chunein: paise lauta diye / paise liye hi nahi\.", "Choose: money given back, or money never taken."),
    (r"Chunein: Cash mein lautaye / UPI se lautaye\.", "Choose: given back in cash, or by UPI."),
]


def s1036_en(text):
    """slip_adjust's Hindi refusal in English ('' stays '')."""
    out = str(text or "")
    for hi, en in S1036_EN:
        out = _s1036_re.sub(hi, en, out)
    return out


def cards_html(con, chk, u, english, msg=""):            # was S1036: a refusal in English on his English page
    try:
        if english and msg:
            msg = s1036_en(msg)
    except Exception:                                    # noqa: BLE001
        pass
    return _cards_html_own(con, chk, u, english, msg)


# ================================================================ S1074_NOID_JOIN (the parent's S598, 02-Dec-2026). THE OWNER, 10:45 IST: "when the
# unexplained amount is the same day, same head and same amount as a parchi with no ID, the day check joins them by itself".
# 01-Dec: parchi 1637 (X-ray, no clinic ID, Rs 400) was shown twice -- 'Parchi 1637 has no clinic ID -- match it by hand' and
# 'Rs 400 X-ray -- in the register, not in Docterz ... whose was it?' with seven Docterz patients who were not it. Now, when the
# day's one 'whose was it?' card and EXACTLY ONE no-ID parchi of the day agree -- the same head, the parchi's whole money = the
# card's amount, the parchi not cancelled -- both cards go and one note stays: 'Rs 400 X-ray -- parchi 1637 (no clinic ID:
# <name>), kept outside Docterz'; the day's sum counts it as a slip not in Docterz (top.nid), so the day reads matched. Two
# parchis that could be it, or none: the cards stay exactly as before. Read-only; nothing written. Any fault: as before.
S1074 = "S1074.1"


def _s1074_live_cancel(con, slip_id):
    try:
        return con.execute("SELECT 1 FROM slip_adjust WHERE slip_id=? AND kind='cancel' AND state NOT IN ('rejected','replaced') LIMIT 1",
                           (slip_id,)).fetchone() is not None
    except Exception:                                    # noqa: BLE001
        return True                                      # unknown: never joined


def s1074_money(con, s, sec, d):
    """The no-ID parchi's whole money when ALL of it is in the head sec, else None."""
    if s["series"] == "opd":
        if sec != "consult":
            return None
        try:
            if con.execute("SELECT 1 FROM slip_adjust WHERE slip_id=? AND state NOT IN ('rejected','replaced') LIMIT 1",
                           (s["id"],)).fetchone() is not None:
                return None                              # a chhoot / refund on it: not read here
            return int(_SL().usual_fee(con, d) or 0) or None
        except Exception:                                # noqa: BLE001
            return None
    its = [dict(r) for r in con.execute("SELECT kind FROM slip_item WHERE slip_id=?", (s["id"],))]
    if not its or any((it["kind"] if it["kind"] in ("xray", "proc") else "?") != sec for it in its):
        return None
    lines = _s962_items(con, s["id"])
    if len(lines) != len(its):
        return None
    return sum(p for _k, p, _w in lines) or None


def check_day(con, d):                                   # the day: S1034's reading (_check_day_net), then was S1074: the one no-ID join
    out = _check_day_net(con, d)
    try:
        if out.get("state") != "checked":
            return out
        cards = out.get("cards") or []
        nf = [c for c in cards if c.get("kind") == "notfound" and str(c.get("key") or "").startswith("nf:")]
        if len(nf) != 1:
            return out
        c = nf[0]
        sec, amt = c.get("section"), int(c.get("amount") or 0)
        if sec not in SEC_EN or amt <= 0:
            return out
        hits = []
        for h in cards:
            k = str(h.get("key") or "")
            if h.get("kind") != "hand" or not k.startswith("noid:"):
                continue
            try:
                sid = int(k.split(":", 1)[1])
            except ValueError:
                continue
            r = con.execute("SELECT * FROM slip WHERE id=?", (sid,)).fetchone()
            if r is None:
                continue
            s = dict(r)
            if s.get("day") != d or s.get("state") != "ok" or str(s.get("clinic_id") or "").strip() or _s1074_live_cancel(con, sid):
                continue
            pm = str(s.get("paid_mode") or "").strip().lower()
            if pm and c.get("tender") and pm != c.get("tender"):
                continue                                 # a parchi paid by UPI never answers a cash gap (cold review)
            if s1074_money(con, s, sec, d) == amt:
                hits.append((s, h))
        if len(hits) != 1:
            return out
        s, h = hits[0]
        nm = (s.get("no_id_name") or s.get("name_seen") or "").strip() or "—"
        out["cards"] = [x for x in cards if x is not c and x is not h]
        tp = out.get("top") or {}
        tp["nid"] = int(tp.get("nid") or 0) + amt
        tp["left"] = int(tp.get("left") or 0) - amt
        back_n, back_p = out["counts"].get("back_n", 0), out["counts"].get("back_p", 0)
        out["counts"] = _counts(out["cards"])
        out["counts"]["back_n"], out["counts"]["back_p"] = back_n, back_p
        dcs = [x for x in out["cards"] if x["who"] == "docterz"]   # the re-export / not-fixed words from the cards left (cold review MUST)
        _rx = ("added", "changed") if out.get("rev") else ("added", "changed", "found")
        out["reexport"] = bool(dcs) and all(x["tick"] for x in dcs) and any(x["tick"]["act"] in _rx for x in dcs)
        out["notright"] = sum(1 for x in dcs if x["tick"] and x["tick"]["act"] == "notright")
        out["not_fixed"] = sum(1 for x in out["cards"] if x.get("not_fixed"))
        out["notes"].insert(0, ("%s %s — parchi %s (no clinic ID: %s), kept outside Docterz. The register's money is this parchi's."
                                % (rs(amt), SEC_EN[sec], s["slip_no"], nm),
                                "%s %s — parchi %s (clinic ID nahi: %s), Docterz ke bahar. Register ka paisa isi parchi ka hai."
                                % (rs(amt), SEC_HI[sec], s["slip_no"], nm)))
        out["s1074"] = dict(slip=s["slip_no"], slip_id=s["id"], amount=amt, section=sec)
        return out
    except Exception:                                    # noqa: BLE001 -- S1074: any fault, the day as before
        return _check_day_net(con, d)

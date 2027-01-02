#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_correct.py -- S1485_LAB_CORRECT_LABMATE (NK Pathology, session 740, 19-Dec-2026; D1549, D1550, the drawing's board LAB STAFF): where Labmate differs from reception, the lab puts Labmate right.

  on /finance/lab/pending    'Correct in Labmate', on top: what is left from earlier days, then today's. A line goes by itself when Labmate is corrected, and stays till then, however many days.
  on /finance/lab/subah      one line that leads there, for the morning
  on /finance/lab/r          'Labmate is right, says the lab': reception corrects its own entry, or says that its figure stands
  on Dr Bhawna's 'You'       only a payment reception cannot change itself (an older day, or a balance received later)
  POST /finance/lab/fix/do   right (the lab) . ours . keep (reception, Dr Bhawna, him)

What is compared: the payment (amount, cash or UPI, the discount), a balance written off here, the booking slip, the IPD and the receipt number. The figures are the statement's own (its
functions); a DTH patient's money never. Patients of reception's start (lab.journey.since) and after. The matcher (every 2 minutes) keeps the list in lab_fix: which, since when, till when --
never a name. Labmate is never written."""
import datetime as dt
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import lab_journey as J                                                    # noqa: E402 -- the crons read this file too: no page module up here

KIT = "S1485_LAB_CORRECT_LABMATE"
DO, LAB, SUBAH, REC = "/finance/lab/fix/do", "/finance/lab/pending", "/finance/lab/subah", "/finance/lab/r"
WHAT = {"pay": "Payment", "off": "Discount", "slip": "Booking slip", "ipd": "IPD no.", "req": "IPD no.", "receipt": "DTH receipt no.", "hipd": "IPD no., by the hospital slip", "co": "Company", "nobill": "No bill in Labmate", "amt": "DTH amount", "rno": "DTH receipt no."}      # the last two: S1803, lab_dthfix
ORDER = list(WHAT)
DTHK = ("co", "nobill", "amt", "rno")                                   # what stands against the DTH entry; amt and rno are answered by the DTH staff (S1806)
REMIND = 20                                                                # the one reminder of the day, from 8 pm
LAG = 10                                                                   # minutes the matcher may need to see a correction
SCHEMA = ("CREATE TABLE IF NOT EXISTS lab_fix (key TEXT PRIMARY KEY, bkey TEXT NOT NULL, kind TEXT NOT NULL, day TEXT NOT NULL, ours TEXT, lab TEXT, first_at TEXT, gone_at TEXT,"
          " right_at TEXT, right_by TEXT, kept_at TEXT, kept_by TEXT)", "CREATE INDEX IF NOT EXISTS lab_fix_b ON lab_fix (bkey)",
          "CREATE TABLE IF NOT EXISTS lab_fix_settled (key TEXT PRIMARY KEY, ours TEXT, lab TEXT, who TEXT, at TEXT, why TEXT)")          # S1812: closed once on his word
COLS = ("key", "bkey", "kind", "day", "ours", "lab", "first_at", "gone_at", "right_at", "right_by", "kept_at", "kept_by")
ERR = {"last": None}


def inr(x):
    return J.inr(x)


# ------------------------------------------------------------------------------------------------------------ one bill: what differs
def _words(cash, upi, *more):
    import lab_bhawna_pages as B                                           # noqa: PLC0415
    return ", ".join(([B.say_money(cash, upi)] if cash + upi > 0.5 else []) + [x for x in more if x])


def _cleared(c, bk):
    try:
        import lab_disc as D                                               # noqa: PLC0415
        return D.cleared(c, bk)
    except ImportError:
        return 0.0


def pay_of(c, b, bk, s, d):
    """(ours, Labmate's, the day it arose) of the money, or None. `b` = lab_pay.info, `s` = reception's entry, `d` = the journey's item."""
    import lab_card as C                                                   # noqa: PLC0415
    import lab_journey_web as W                                            # noqa: PLC0415
    lab = bool(s and s["kind"] == "lab" and (s["cash"] or 0) + (s["upi"] or 0) + (s["balance"] or 0) > 0.5)
    rows = C.paid_rows(c, d)
    rc, ru = sum(x[0] for x in rows), sum(x[1] for x in rows)
    ours = round(rc + ru, 2)
    later = round(ours - (float(s["cash"] or 0) + float(s["upi"] or 0) if lab else 0), 2)
    owed = max(0.0, round(float(s["balance"] or 0) - later, 2)) if lab else 0.0
    dsc = _cleared(c, bk)                                                  # S1491: a balance marked as discount is to be a discount in Labmate too
    r = J.bal_of(c, bk)
    off = r["due"] if r and r["due"] > J.BAL_MIN and (r["state"] == "letgo" or (r["state"] == "closed" and (r.get("bk") or {}).get("kind") == "bk_waive" and r["bk"]["at"][:10] >= since())) else 0.0
    off = off or dsc
    if ours < 0.5 and owed < 0.5 and off < 0.5:
        return None                                                        # reception wrote no money: nothing to compare
    if r and r["state"] == "open" and r["taken"] > J.BAL_MIN:
        return None                                                        # S1487: a part is received and the rest still due: one correction, when the bill is settled
    xb = dict(b, source=bk.split("|")[0], refno=bk.split("|")[1])
    lc, lu = W._lab_money(xb, W._receipts_from(c, b["day"]).get(xb["refno"], []), J.today())
    got = round(lc + lu, 2)
    if not lab:                                                            # S1487: no money in reception's own entry: what was received later, against what Labmate still has due
        if off < 0.5 and b["bal"] < 0.5 and got > ours - 0.5:
            return None
        got = 0.0 if got > 0.5 and b["bal"] > 0.5 else got
        lc, lu = (lc, lu) if got else (0.0, 0.0)
    fee = W.home_charge(c, s, xb) if lab and ours > 0.5 else 0.0
    if len(rows) > 1 and ours > b["gross"] + fee + 0.5:
        return None                                                        # entered twice on our own pages: 'Correct a payment' has it
    same = min(abs(ours - got), abs(ours - fee - got)) < 0.5
    way = same and ours > 0.5 and ((lu > 0.5 and ru < 0.5) or (lc > 0.5 and rc < 0.5))
    if same and not way and off < 0.5:
        return None
    if ours < 0.5 and off < 0.5 and got < 0.5:
        return None                                                        # both say: not paid yet
    kind = "off" if (same and not way) or ours + owed < 0.5 else "pay"
    if kind == "off":                                                      # the payment agrees: only what was written off here
        rc = ru = lc = lu = owed = 0.0
    gave = round(b["gross"] - ours, 2) if ours > b["net"] + 0.5 and off < 0.5 and owed < 0.5 else 0.0      # paid although Labmate has it free: what is left is the discount
    mine = _words(rc, ru, "discount %s" % inr(gave) if gave > 0.5 else "", "balance %s" % inr(owed) if owed > 0.5 else "", "%s %s" % ("discount" if dsc else "written off", inr(off)) if off > 0.5 else "")
    if b["net"] < 0.5 and b["disc"] > 0.5:
        his = "Full discount"
    else:
        his = _words(lc, lu, "balance %s" % inr(b["bal"]) if b["bal"] > 0.5 else "", "discount %s" % inr(b["disc"]) if gave > 0.5 and b["disc"] > 0.5 else "") or "Not paid"
    at = [x[2].date().isoformat() for x in rows if x[2]] + ([(r["letgo"] or r["bk"] or {}).get("at", "")[:10]] if off > 0.5 else [])
    return kind, mine, his, max([b["day"]] + [x for x in at if x])


def numbers_of(b, s):
    """[(kind, ours, Labmate's)] of the slip, the IPD and the receipt number: the matcher's own comparison (lab_journey.judge)."""
    out, req = [], J.norm_num(b.get("req_no")) or None
    if s["kind"] in J.DTH_INDOOR:
        lip = J.norm_num(b.get("ipd_no")) or J.ipd_of(b.get("oth_refno"))
        if req:
            out.append(("req", "IPD %s" % s["ipd_no"], "Slip %s written" % req))
        elif lip != s["ipd_no"] and s["ipd_no"]:
            out.append(("ipd", s["ipd_no"], lip or "Not entered"))
        return out
    if s["slip_no"] and req != s["slip_no"]:
        out.append(("slip", s["slip_no"], req or "Not entered"))
    if s["kind"] == "dth_opd" and s.get("receipt_no"):
        lr = J.receipt_of(b.get("oth_refno"))
        if lr != s["receipt_no"]:
            out.append(("receipt", "R-%s" % s["receipt_no"], "R-%s" % lr if lr else "Not entered"))
    return out


def since():
    return str(J.setting_fin("lab.journey.since", "") or J.today())[:10]


def differ(c, only=None):
    """{key: {"bkey", "kind", "day", "ours", "lab"}} as it stands this minute."""
    import lab_journey_web as W                                            # noqa: PLC0415
    import lab_pay as P                                                    # noqa: PLC0415
    s0, t = since(), J.today()
    sid = dict(c.execute("SELECT m.bkey, m.sample_id FROM lab_match m JOIN lab_sample s ON s.id=m.sample_id WHERE m.bkey IS NOT NULL AND s.cancelled_at IS NULL AND s.day>=?", (s0,)).fetchall())
    keys = set(sid) | set(x[0] for x in c.execute("SELECT DISTINCT bkey FROM lab_bal WHERE kind IN ('taken','letgo','bk_waive','mark') AND at>=?", (s0,)))
    out = {}
    for bk in sorted(keys if only is None else keys & set(only)):
        b = P.info(c, bk)
        if not b or b["cancelled"] or b["day"] > t or J.is_bulk(b["srlno"]):
            continue
        s = J.sample(c, sid[bk]) if bk in sid else None
        x = c.execute("SELECT req_no, ipd_no, oth_refno FROM bills WHERE source=? AND refno=?", tuple(bk.split("|", 1))).fetchone()
        for kind, ours, lab in numbers_of(dict(zip(("req_no", "ipd_no", "oth_refno"), x)), s) if s else []:
            out["%s|%s" % (bk, kind)] = {"bkey": bk, "kind": kind, "day": b["day"], "ours": ours, "lab": lab}
        if b["dth"]:
            continue
        d = J.item_of(c, None, bk)
        m = pay_of(c, b, bk, s, d) if d and not W.is_dth(d) else None
        if m:
            out["%s|pay" % bk] = {"bkey": bk, "kind": m[0], "day": m[3], "ours": m[1], "lab": m[2]}
    try:                                                                   # S1545 (his 13:44, 22-Dec): a backlog case saved from the hospital's slip, whose IPD Labmate has otherwise
        import lab_register as G                                           # noqa: PLC0415
        for bk, ours, lab in G.for_labmate(c):
            b = P.info(c, bk) if only is None or bk in only else None
            if b and "%s|ipd" % bk not in out:
                out["%s|hipd" % bk] = {"bkey": bk, "kind": "hipd", "day": b["day"], "ours": ours, "lab": lab or "Not entered"}
    except Exception as ex:                                                # noqa: BLE001 -- the list without them, and said in the log
        print("lab_correct: the slips' IPD numbers were not read: %r" % ex, file=sys.stderr)
    if only is None:
        try:                                                               # S1803: what the DTH staff entered, against Labmate
            import lab_dthfix as F                                         # noqa: PLC0415
            out.update(F.differ(c, s0))
        except Exception as ex:                                            # noqa: BLE001 -- the list without them, and said in the log
            print("lab_correct: the DTH entries were not read: %r" % ex, file=sys.stderr)
    if J.has(c, "lab_fix_settled"):                                        # S1812: closed on the owner's word; another figure on either side brings the line back
        for k, ours, lab in c.execute("SELECT key, ours, lab FROM lab_fix_settled").fetchall():
            if k in out and (out[k]["ours"], out[k]["lab"]) == (ours, lab):
                del out[k]
    return out


# ------------------------------------------------------------------------------------------------------------ the list that is kept
def ensure(c):
    for s in SCHEMA:
        c.execute(s)


def keep(c):
    """The list brought to this minute. A line whose figures changed is the lab's again; one that differs no more is closed with its time."""
    ensure(c)
    now, cur = J.stamp(), differ(c)
    old = dict((r[0], dict(zip(COLS, r))) for r in c.execute("SELECT %s FROM lab_fix" % ", ".join(COLS)))
    for k, x in cur.items():
        o = old.get(k)
        if not o:
            c.execute("INSERT OR REPLACE INTO lab_fix (key, bkey, kind, day, ours, lab, first_at) VALUES (?,?,?,?,?,?,?)", (k, x["bkey"], x["kind"], x["day"], x["ours"], x["lab"], now))
        elif o["gone_at"]:
            c.execute("UPDATE lab_fix SET kind=?, day=?, ours=?, lab=?, first_at=?, gone_at=NULL, right_at=NULL, right_by=NULL, kept_at=NULL, kept_by=NULL WHERE key=?", (x["kind"], x["day"], x["ours"], x["lab"], now, k))
        elif (o["ours"], o["lab"], o["kind"]) != (x["ours"], x["lab"], x["kind"]):
            c.execute("UPDATE lab_fix SET kind=?, ours=?, lab=?, right_at=NULL, right_by=NULL, kept_at=NULL, kept_by=NULL WHERE key=?", (x["kind"], x["ours"], x["lab"], k))
    for k, o in old.items():
        if not o["gone_at"] and k not in cur:
            c.execute("UPDATE lab_fix SET gone_at=? WHERE key=?", (now, k))
    c.commit()
    try:                                                                   # S1806: the receipt numbers the DTH staff wrote
        import lab_dthfix as F                                             # noqa: PLC0415
        F.receipts(c, since())
        c.commit()
    except Exception as ex:                                                # noqa: BLE001 -- the morning list asks, as before
        c.rollback()
        print("lab_correct: the DTH receipts were not carried over: %r" % ex, file=sys.stderr)


def rows(c, where="gone_at IS NULL", args=()):
    if not J.has(c, "lab_fix"):
        return []
    xs = [dict(zip(COLS, r)) for r in c.execute("SELECT %s FROM lab_fix WHERE %s" % (", ".join(COLS), where), args)]
    return sorted(xs, key=lambda x: (x["day"], x["bkey"], ORDER.index(x["kind"])))


def fresh(c):
    """The open lines, worked out now; a fault leaves the matcher's last list."""
    try:
        keep(c)
        ERR["last"] = None
    except Exception as ex:                                                # noqa: BLE001
        ERR["last"] = repr(ex)[:200]
        c.rollback()
    return rows(c)


def tick(c):
    """Called by the matcher (lab_journey.tick), fail-soft there. Its cron runs python with -I, which hides packages installed for the user: they are put back, after everything else."""
    try:
        import flask                                                       # noqa: F401, PLC0415
    except ImportError:
        import site                                                        # noqa: PLC0415
        sys.path.append(site.getusersitepackages())
        sys.path.append("/usr/local/lib/python%d.%d/site-packages" % sys.version_info[:2])      # S1803: where flask lies on this server; -I hides it too, and the cron had not kept the list
    keep(c)
    return len(rows(c))


def for_lab(c):
    return [x for x in rows(c) if not x["right_at"]]


# ---- read by the crons from the kept list alone
def reminder(c, now):
    """(how many of today's, how many left from before), from 8 pm."""
    if now.hour < REMIND:
        return None
    xs, t = for_lab(c), now.date().isoformat()
    return (len([x for x in xs if x["day"] >= t]), len([x for x in xs if x["day"] < t])) if xs else None


def asked(c, refno, at):
    """Was this change of the bill's money in Labmate one that the list asked for, and did it put the bill right? (lab_activity.why_red)"""
    if not refno or not at or not J.has(c, "lab_fix"):
        return False
    for first, gone, right in c.execute("SELECT first_at, gone_at, right_at FROM lab_fix WHERE bkey=? AND kind IN ('pay','off')", (J.bkey(J.MACHINE, refno),)):
        if (first or "9") > at or (right or "9") < at:
            continue
        if gone and gone >= at:
            return True
        t = J.parse_t(at)
        if not gone and t and J.now() - t < dt.timedelta(minutes=LAG):     # just made: the matcher sees it in a minute or two
            return True
    return False


def of_day(c, day):
    """[(row, said)] for the Day check of an earlier day: what was still open when that day ended."""
    nxt = (dt.date.fromisoformat(day) + dt.timedelta(days=1)).isoformat()
    import lab_look as LK                                                  # noqa: PLC0415
    return [(x, "%s: reception %s, Labmate %s · %s" % (WHAT[x["kind"]], x["ours"], x["lab"], "put right %s" % LK.when(J.parse_t(x["gone_at"])) if x["gone_at"] else "not put right yet"))
            for x in rows(c, "day=? AND (gone_at IS NULL OR gone_at>=?)", (day, nxt))]


# ------------------------------------------------------------------------------------------------------------ the sections
JS = ("<script>function fxp(b,el,ask){if(ask&&!armed(el,'Sure? '+ask))return;el.disabled=true;fetch('" + DO + "',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)})"
      ".then(function(r){return r.json()}).then(function(j){if(!j.ok){el.disabled=false;alert(j.error||'Not saved.');return}location.reload()}).catch(function(){el.disabled=false;alert('Not saved: no connection. Please try again.')})}</script>")
LINK = "min-height:44px;margin:-6px -6px -8px 0;border:0;background:none;color:#0B5F5F;font:inherit;font-size:14px;font-weight:700;text-decoration:underline;padding:0 6px;cursor:pointer"


def _h(t, col="#9E2318"):
    return "<h2 style='margin:6px 2px 6px;padding:0;border:0;font-size:15px;font-weight:800;color:%s'>%s</h2>" % (col, t)


def _card(c, x, foot, note=""):
    import lab_bhawna_pages as B                                           # noqa: PLC0415
    import lab_pay as P                                                    # noqa: PLC0415
    b = P.info(c, x["bkey"]) or {}
    if x["kind"] == "nobill":                                              # S1803
        import lab_dthfix as F                                             # noqa: PLC0415
        t, note, hint = F.card(c, x, since())
        b = {"name": t, "day": x["day"]}
        bt = lambda a, w, ask: "<button type='button' style='%s' onclick=\"fxp(%s,this,'%s')\">%s</button>" % (LINK, _q(a=a, k=x["key"]), ask, w)      # noqa: E731
        foot = "<div style='display:flex;justify-content:flex-end;gap:14px;flex-wrap:wrap'>%s%s</div>" % (bt("drop", "No such sample came", "Remove the DTH entry"), bt("same", "Yes, it is IPD %s" % hint, "Same patient") if hint else "")
    box = lambda bg, col, who, v: ("<div style='background:%s;border-radius:8px;padding:5px 10px;display:flex;flex-direction:column;min-width:0'><span style='font-size:13px;font-weight:600;color:#2C3A36'>%s</span>"      # noqa: E731
                                   "<b style='font-size:15px;font-weight:800;color:%s;overflow-wrap:anywhere'>%s</b></div>" % (bg, who, col, J_esc(v)))
    return ("<div class='fxc' style='background:#fff;border:1px solid #A9BAB3;border-radius:12px;padding:10px 12px;display:flex;flex-direction:column;gap:5px;margin-bottom:8px;color:#101C19'><div style='display:flex;align-items:baseline;gap:8px'>"
            "<b style='flex:1;font-size:16px;font-weight:800'>%s</b><span style='font-size:13px;font-weight:700'>Lab No. %s</span></div><div style='font-size:13px;font-weight:700;color:#2C3A36'>%s</div>"
            "<div style='display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px'>%s%s</div>%s%s</div>") % (
                J_esc(B.nice(b.get("name") or "")), J_esc(J.norm_num(b.get("srlno")) or "—"), J_esc(" · ".join([WHAT[x["kind"]]] + ([J.dm(b["day"])] if b.get("day") and b["day"] != J.today() else []))),
                box("#E6F3EB", "#1B5E38", "Hospital slip" if x["kind"] == "hipd" else "DTH entry" if x["kind"] in DTHK else "Reception", x["ours"]), box("#FFF3F1", "#9E2318", "Labmate", x["lab"]), "<div style='font-size:13px;font-weight:600;color:#2C3A36'>%s</div>" % J_esc(note) if note else "", foot)


def J_esc(v):
    import lab_staff as LS                                                 # noqa: PLC0415
    return LS.esc(v)


def _q(**k):
    return J_esc(json.dumps(k))


def can_be_right(x):
    """Not where Labmate has nothing, a slip stands on an IPD patient, or the balance was written off here."""
    if x["kind"] == "co":                                                  # S1803: a patient whose kind was changed
        import lab_dthfix as F                                             # noqa: PLC0415
        return F.indoor_swap(x)
    return x["kind"] in ("pay", "slip", "ipd", "receipt", "amt", "rno") and x["lab"] != "Not entered" and "written off" not in x["ours"]


def lab_section(c):
    """What the lab corrects, on top of its page: left from earlier days first, then today's."""
    import lab_journey_web as W                                            # noqa: PLC0415
    xs, t = [x for x in fresh(c) if not x["right_at"]], J.today()
    if not xs:
        return ""

    def one(x):
        ours = "<div style='display:flex;justify-content:flex-end'><button type='button' style='%s' onclick=\"fxp(%s,this,'Send it to %s')\">Labmate is right</button></div>" % (LINK, _q(a="right", k=x["key"]), "DTH" if x["kind"] in ("amt", "rno") else "reception")
        return _card(c, x, ours if can_be_right(x) else "", "Checked by %s: %s is right" % (W.display(x["kept_by"]), "the DTH entry" if x["kind"] in DTHK else "reception") if x["kept_at"] else "")
    old, new = [x for x in xs if x["day"] < t], [x for x in xs if x["day"] >= t]
    days = sorted(set(x["day"] for x in old))
    h = _h("Correct in Labmate · left from %s · %d" % (J.dm(days[0]) if len(days) == 1 else "earlier days", len(old))) + "".join(one(x) for x in old) if old else ""
    h += _h("Correct in Labmate · today · %d" % len(new)) + "".join(one(x) for x in new) if new else ""
    return "<section id='correct'>%s</section>%s" % (h, JS)


def own_entry(c, x):
    """Can reception change this itself? A number: yes. The money: its own entry of today or yesterday, with nothing received later."""
    if x["kind"] in ("slip", "ipd", "receipt", "co"):
        return True
    import lab_card as C                                                   # noqa: PLC0415
    d = J.item_of(c, None, x["bkey"])
    s = (d or {}).get("sample")
    return bool(x["kind"] == "pay" and s and s["kind"] == "lab" and s["day"] >= (dt.date.fromisoformat(J.today()) - dt.timedelta(days=1)).isoformat() and entry_only(c, d, C))


def entry_only(c, d, C):
    s = d["sample"]
    return abs(sum(y[0] + y[1] for y in C.paid_rows(c, d)) - float(s["cash"] or 0) - float(s["upi"] or 0)) < 0.5


def said_right(c, hers):
    """The lines the lab says Labmate has right: reception's own (hers False), or Dr Bhawna's (hers True)."""
    return [x for x in rows(c, "gone_at IS NULL AND right_at IS NOT NULL AND kind NOT IN ('amt','rno')") if own_entry(c, x) != hers]


def _back(c, x, hers):
    import lab_card as C                                                   # noqa: PLC0415
    import lab_journey_web as W                                            # noqa: PLC0415
    d = J.item_of(c, None, x["bkey"]) or {}
    mine = own_entry(c, x) or (hers and x["kind"] == "pay" and d.get("sample") and d["sample"]["kind"] == "lab" and entry_only(c, d, C))
    btn = "flex:1;min-height:44px;border-radius:9px;font:inherit;font-size:15px;font-weight:700;cursor:pointer;display:flex;align-items:center;justify-content:center;text-align:center;text-decoration:none;padding:4px 8px;"
    a = ("<button type='button' style='%sborder:0;background:#0B5F5F;color:#fff' onclick=\"fxp(%s,this,'Take Labmate’s figures')\">Correct our entry</button>" % (btn, _q(a="ours", k=x["key"]))) if mine else \
        "<a style='%sborder:0;background:#0B5F5F;color:#fff' href='/finance/lab/payments/fix'>Correct the payment</a>" % btn
    return _card(c, x, "<div style='display:flex;gap:8px;margin-top:3px'><button type='button' style='%sborder:1px solid #6B817A;background:#fff;color:#101C19' onclick=\"fxp(%s,this)\">Ours is right</button>%s</div>" % (btn, _q(a="keep", k=x["key"]), a),
                 "%s says Labmate is right" % W.display(x["right_by"]))


def rec_section(c):
    xs = said_right(c, False)
    return "<section id='correct'>%s%s</section>%s" % (_h("The lab says Labmate is right · %d" % len(xs), "#6B4200"), "".join(_back(c, x, False) for x in xs), JS) if xs else ""


def you_section(c, xs):
    return _h("Reception and Labmate differ · %d" % len(xs), "#6B4200") + "".join(_back(c, x, True) for x in xs) + JS if xs else ""


# ------------------------------------------------------------------------------------------------------------ the answers
def correct_ours(c, who, x):
    """Our own entry becomes what Labmate has; the old figures stay in the sample's events."""
    bk = x["bkey"]
    if x["kind"] == "co":                                                  # S1803
        import lab_dthfix as F                                             # noqa: PLC0415
        return F.act(c, who, x, "ours", since())
    d = J.item_of(c, None, bk)
    s = (d or {}).get("sample")
    if not s:
        raise ValueError("There is no entry of reception for this patient.")
    src, ref = bk.split("|", 1)
    b = dict(zip(("req_no", "ipd_no", "oth_refno"), c.execute("SELECT req_no, ipd_no, oth_refno FROM bills WHERE source=? AND refno=?", (src, ref)).fetchone()))
    if x["kind"] == "slip":
        return J.correct_sample(c, s["id"], who, slip=J.norm_num(b["req_no"]), owner=True)
    if x["kind"] == "ipd":
        return J.correct_sample(c, s["id"], who, ipd=J.norm_num(b["ipd_no"]) or J.ipd_of(b["oth_refno"]), owner=True)
    if x["kind"] == "receipt":
        return J.correct_sample(c, s["id"], who, receipt=J.receipt_of(b["oth_refno"]), owner=True)
    import lab_card as C                                                   # noqa: PLC0415
    import lab_journey_web as W                                            # noqa: PLC0415
    import lab_pay as P                                                    # noqa: PLC0415
    if x["kind"] != "pay" or s["kind"] != "lab" or not entry_only(c, d, C):
        raise ValueError("A balance received later is corrected on 'Correct a payment'.")
    i = P.info(c, bk)
    cash, upi = W._lab_money(dict(i, source=src, refno=ref), W._receipts_from(c, i["day"]).get(ref, []), J.today())
    new = {"cash": cash or None, "upi": upi or None, "balance": i["bal"] or None}
    c.execute("UPDATE lab_sample SET cash=?, upi=?, balance=? WHERE id=?", (new["cash"], new["upi"], new["balance"], s["id"]))
    J.add_event(c, "corrected", who, s["id"], value=json.dumps(new), detail=json.dumps({k: s[k] for k in new}))
    c.commit()


def do():
    from flask import jsonify, request                                     # noqa: PLC0415
    import lab_journey_web as W                                            # noqa: PLC0415
    import lab_staff as LS                                                 # noqa: PLC0415
    u = LS.user()
    bad = lambda t, code=400: (jsonify(ok=False, error=t), code)           # noqa: E731
    j = request.get_json(silent=True) if request.is_json else None
    if not isinstance(j, dict):
        return bad("JSON only", 415)
    a = j.get("a")
    if a not in ("right", "ours", "keep", "same", "drop"):
        return bad("Unknown.")
    if not (W.may_lab(u) if a in ("right", "same", "drop") else (W.may_rec(u) or W.may_desk(u))):
        return bad("This is not for this login.", 403)
    c = J.con()
    try:
        x = next((y for y in fresh(c) if y["key"] == j.get("k")), None)
        if not x:
            return bad("This is already corrected. Please open the page again.")
        if a in ("same", "drop"):                                          # S1803
            import lab_dthfix as F                                         # noqa: PLC0415
            F.act(c, u, x, a, since())
            keep(c)
        elif a == "right":
            if not can_be_right(x):
                return bad("This one is corrected in Labmate.")
            c.execute("UPDATE lab_fix SET right_at=?, right_by=?, kept_at=NULL, kept_by=NULL WHERE key=?", (J.stamp(), u, x["key"]))
        else:
            if x["kind"] in ("amt", "rno"):                                # S1806
                return bad("The DTH staff answer this one.", 403)
            if not x["right_at"]:
                return bad("The lab has this one now. Please open the page again.")
            if a == "ours":
                if not own_entry(c, x) and not W.may_desk(u):
                    return bad("This is an older payment: Dr Bhawna corrects it.", 403)
                correct_ours(c, u, x)
                keep(c)
            else:
                c.execute("UPDATE lab_fix SET right_at=NULL, right_by=NULL, kept_at=?, kept_by=? WHERE key=?", (J.stamp(), u, x["key"]))
        c.commit()
        return jsonify(ok=True)
    except (ValueError, TypeError) as ex:
        c.rollback()
        return bad(str(ex) or "Not saved.")
    finally:
        c.close()


def after(resp):
    """The sections, put on the pages that are there."""
    from flask import request                                              # noqa: PLC0415
    try:
        p = request.path
        if p not in (LAB, SUBAH, REC) or request.method != "GET" or resp.status_code != 200 or (resp.mimetype or "") != "text/html" or (p == LAB and request.args.get("tab")) or (p == SUBAH and request.args.get("batch")) or \
                (p == REC and (request.args.get("din") or request.args.get("k"))):
            return resp
        import lab_journey_web as W                                        # noqa: PLC0415
        import lab_staff as LS                                             # noqa: PLC0415
        u = LS.user()
        if not (W.may_rec(u) if p == REC else W.may_lab(u)):
            return resp
        t = resp.get_data(as_text=True)
        if "<div class='bd'>" not in t:
            return resp
        c = J.con()
        try:
            if p == LAB:
                h = lab_section(c)
            elif p == REC:
                h = rec_section(c)
            else:
                n = len([x for x in fresh(c) if not x["right_at"]])
                h = "<a class='bt' style='display:flex;align-items:center;justify-content:center;margin-bottom:8px;background:#9E2318' href='%s#correct'>Correct in Labmate · %d ›</a>" % (LAB, n) if n else ""
        finally:
            c.close()
        if h:
            resp.set_data(t.replace("<div class='bd'>", "<div class='bd'>" + h, 1))
    except Exception as ex:                                                # noqa: BLE001 -- the page as it was
        ERR["last"] = repr(ex)[:200]
    return resp


def attach(bp, fin_db_getter=None):
    """Called by lab_door.py, after lab_pay."""
    import lab_staff as LS                                                 # noqa: PLC0415
    if LS._fin_db is None and fin_db_getter is not None:
        LS._fin_db = fin_db_getter
    bp.add_url_rule(DO, "s1485_fix_do", do, methods=["POST"])
    bp.after_request(after)
    return bp

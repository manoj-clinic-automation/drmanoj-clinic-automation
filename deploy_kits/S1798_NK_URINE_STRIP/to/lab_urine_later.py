#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_urine_later.py -- S1643_LAB_URINE_LATER (NK Pathology, session 783, 26-Dec-2026; D1686, the plan S771_DTH_URINE_LATER_PLAN.md,
his 06:51-07:12 of 26-Dec). NK PATHOLOGY'S FILE.

DTH INDOOR URINE DONE ON A LATER DAY. A DTH admitted patient (IPD paid, Ayushman, TPA) has urine booked and paid with the day's tests, but the
sample often comes a day or two later and gets a new Lab No. (Labmate, 11-Jul-2023 to 25-Dec-2026: 43 such; the later bill always carries that
day's other tests too; the kind changes in 14 of 43; gap 1-7 days, never more).

  PENDING     an indoor bill that books urine and has no urine values: "Urine pending" on the IPD -- from the next day, or the same day once the
              bill's other values are entered. Kept in lab.db table lab_urine_wait (one row per booking-day bill).
  THE LINK    only the urine line: a LATER bill of the same IPD (any of the three kinds), within 7 days, after the booking-day bill, holding urine.
              The rest of the later bill is that day's own work. The later bill is never itself a pending.
  MONEY       Labmate's bills stand as they are: the urine is counted once, on the booking-day bill, wherever the lab's pages count a bill. If the
              later bill charges the urine again (its amount = its tests with the urine at Labmate's own charges) it is shown as a difference for
              the lab to correct in Labmate; when it cannot be told, 'check'. Labmate is never written.
  NEVER CAME  after 3 days the DTH staff get one phone reminder and Dr Bhawna's desk shows it; after 7 days "urine booked, not done".

  /finance/lab/dth         (DTH staff, Hindi) the IPD tabs: "यूरिन बाकी" cards; one tap "यूरिन सैंपल लिया" -- the sample goes to NK in the usual
                           batch (today's entry of that IPD carries it, or a new one is made). No money anywhere.
  /finance/lab/r?k=dth     (reception, Hindi) the same list; the "रास्ते में" card reads "+ Lab No. X (date) का यूरिन"; when only reception enters
                           it, its form asks once for that IPD: "Lab No. X (date) का यूरिन बाकी है। क्या यह वही यूरिन है?" हाँ / नहीं. A "नहीं" keeps
                           that day's bill from being linked by itself (Dr Bhawna decides on her page).
  /finance/lab/desk        (Dr Bhawna) one line when something needs her: waiting 3+ days, not done, charged twice, to check.
  /finance/lab/urine       (Dr Bhawna and the owner, English) waiting, done on a later Lab No., not done, to check; Link / Not this / Close.
  POST /finance/lab/urine/api   every tap (JSON).
  python3 lab_urine_later.py tick   cron every 5 minutes: the scan, and the 3-day reminder (07:00-21:59).

Switch: finance setting lab.urine.on ('0' = off: the pages exactly as before, the tick does nothing); /root/labdata/_off/URINE_OFF (the tick).
The first booking day read: finance setting lab.urine.since (default 2026-12-23 -- the older cases are not pursued, his word 07:12).
Writes only lab.db: its own table lab_urine_wait, and a lab_collect row through the DTH tap exactly as the DTH screen's own Save writes one.
lab_collect.py, lab_journey_web.py, lab_journey.py and Labmate are NOT changed; mounted by lab_door.py (one MOUNTS line). No check or watcher of
the clinic doctor is built here (D1659): what to watch goes to the parent on the board.
"""
import datetime as dt
import json
import os
import re
import sqlite3
import sys

from flask import g, jsonify, request

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import lab_journey as J                                                    # noqa: E402
import lab_staff as LS                                                     # noqa: E402
import lab_journey_web as W                                                # noqa: E402
import lab_collect as LC                                                   # noqa: E402

KIT = "S1643_LAB_URINE_LATER"
PAGE = "/finance/lab/urine"
API = "/finance/lab/urine/api"
WINDOW = 7                       # days after the booking day: the later urine Lab No. is looked for; after it, "not done"
REMIND = 3                       # days: the DTH staff's one reminder, Dr Bhawna's line
FIRST = "2026-12-23"             # the first booking day read (lab.urine.since)
URX = re.compile(r"URIN|\bURINE\b", re.I)
KIND_T = {"Ayushman": "dth_ayushman", "TPA": "dth_tpa", "IPD paid": "dth_ipd"}
INDOOR = ("dth_ipd", "dth_ayushman", "dth_tpa")
OPEN = ("open",)
SCHEMA = (
    "CREATE TABLE IF NOT EXISTS lab_urine_wait (id INTEGER PRIMARY KEY AUTOINCREMENT, bk0 TEXT UNIQUE NOT NULL, ipd TEXT NOT NULL,"
    " kind TEXT, lab0 TEXT, day0 TEXT NOT NULL, at0 TEXT, codes TEXT, state TEXT NOT NULL DEFAULT 'open', bk1 TEXT, lab1 TEXT, day1 TEXT,"
    " kind1 TEXT, link_by TEXT, link_at TEXT, money TEXT, money_note TEXT, taken_by TEXT, taken_at TEXT, collect_id INTEGER, rec_ans TEXT,"
    " rec_by TEXT, rec_at TEXT, rec_day TEXT, no_bk TEXT, pushed_at TEXT, at TEXT NOT NULL, closed_at TEXT, closed_by TEXT, note TEXT)",
    "CREATE INDEX IF NOT EXISTS lab_urine_wait_ipd ON lab_urine_wait (ipd, state)",
    "CREATE INDEX IF NOT EXISTS lab_urine_wait_bk1 ON lab_urine_wait (bk1)",
)
COLS = ("id", "bk0", "ipd", "kind", "lab0", "day0", "at0", "codes", "state", "bk1", "lab1", "day1", "kind1", "link_by", "link_at", "money",
        "money_note", "taken_by", "taken_at", "collect_id", "rec_ans", "rec_by", "rec_at", "rec_day", "no_bk", "pushed_at", "at", "closed_at",
        "closed_by", "note")
STATE_EN = {"open": "waiting", "linked": "done on a later Lab No.", "same": "done on the same bill", "not_done": "urine booked, not done",
            "off": "bill cancelled", "merged": "is the later urine of an earlier Lab No.", "closed": "closed (not needed)"}


# ------------------------------------------------------------------------------------------------------ switches, who
def on():
    return str(LS.setting("lab.urine.on", "1") or "1").strip() != "0"


def since():
    v = str(LS.setting("lab.urine.since", FIRST) or FIRST).strip()
    return v if re.fullmatch(r"\d{4}-\d{2}-\d{2}", v) else FIRST


def may_desk(u):
    return LS.is_owner(u) or W.may_desk(u)


def add(day, n):
    return (dt.date.fromisoformat(day) + dt.timedelta(days=n)).isoformat()


def age(day0, t=None):
    try:
        return (dt.date.fromisoformat(t or J.today()) - dt.date.fromisoformat(day0)).days
    except (TypeError, ValueError):
        return 0


# -------------------------------------------------------------------------------------------------------------- data
def con():
    c = J.con()
    for s in SCHEMA:
        c.execute(s)
    c.commit()
    return c


def rows(c, where="1", args=()):
    if not J.has(c, "lab_urine_wait"):
        return []
    return [dict(zip(COLS, r)) for r in c.execute("SELECT %s FROM lab_urine_wait WHERE %s ORDER BY day0, at0, id" % (", ".join(COLS), where),
                                                  args)]


def one(c, rid):
    r = rows(c, "id=?", (rid,)) if rid else []
    return r[0] if r else None


def kind_of(co):
    co = ("%s" % (co or "")).upper()
    if "OPD" in co:
        return None
    if "AYUSH" in co:
        return "Ayushman"
    if "TPA" in co or "CASHLESS" in co:
        return "TPA"
    if "DTH" in co:
        return "IPD paid"
    return None


def ipd_key(ipd_no, oth):
    return J.norm_num(ipd_no) or J.norm_num(J.ipd_of(oth)) or None


def names(c):
    try:
        n = J.test_master(c)[0]
    except Exception:                                                      # noqa: BLE001 -- the codes alone still tell urine (G03)
        return {}
    return dict((k, ("%s" % v[0]) if isinstance(v, (tuple, list)) else ("%s" % v)) for k, v in n.items())


def is_ur(code, nm):
    code = "%s" % (code or "")
    return code[:3] == "G03" or bool(URX.search(nm.get(code, "") or ""))


def bills(c, lo):
    """{bkey: bill} for the indoor DTH bills from `lo` -- cancelled ones too (marked)."""
    if not (J.has(c, "bills") and J.has(c, "bill_tests")):
        return {}
    bc = J.cols(c, "bills")
    ipdc = "ipd_no" if "ipd_no" in bc else "NULL"
    othc = "oth_refno" if "oth_refno" in bc else "NULL"
    gc = "p_charge" if "p_charge" in bc else "NULL"
    out = {}
    for src, ref, bd, srl, co, net, gross, ipd, oth, canc, nm in c.execute(
            "SELECT source, refno, bill_date, srlno, company, net, %s, %s, %s, COALESCE(cancelled,0), name FROM bills WHERE bill_date>=?"
            % (gc, ipdc, othc), (lo,)):
        k, kd = ipd_key(ipd, oth), kind_of(co)
        if not k or not kd or not bd:
            continue
        out[J.bkey(src, ref)] = {"bk": J.bkey(src, ref), "src": src, "ref": ref, "day": str(bd)[:10], "at": str(bd), "lab": "%s" % (srl or ""),
                                 "kind": kd, "ipd": k, "net": float(net or 0), "gross": float(gross or 0), "cancelled": bool(canc),
                                 "name": nm or "", "codes": set(), "done": set()}
    if not out:
        return out
    for src, ref, code in c.execute("SELECT t.source, t.refno, t.code FROM bill_tests t JOIN bills b ON b.source=t.source AND b.refno=t.refno"
                                    " WHERE b.bill_date>=?", (lo,)):
        b = out.get(J.bkey(src, ref))
        if b is not None and code:
            b["codes"].add(code)
    if J.has(c, "lm_results") and "value" in J.cols(c, "lm_results"):
        for src, ref, code in c.execute("SELECT r.source, r.refno, r.code FROM lm_results r JOIN bills b ON b.source=r.source AND"
                                        " b.refno=r.refno WHERE b.bill_date>=? AND TRIM(COALESCE(r.value,''))<>''", (lo,)):
            b = out.get(J.bkey(src, ref))
            if b is not None and code:
                b["done"].add(code)
    return out


def ur_booked(b, nm):
    return sorted(x for x in b["codes"] if is_ur(x, nm))


def ur_done(b, nm):
    return any(is_ur(d, nm) for d in b["done"])


def bill_one(c, bk):
    src, _, ref = (bk or "").partition("|")
    if not J.has(c, "bills"):
        return None
    r = c.execute("SELECT bill_date, srlno, name, COALESCE(cancelled,0) FROM bills WHERE source=? AND refno=?", (src, ref)).fetchone()
    return {"at": r[0], "lab": "%s" % (r[1] or ""), "name": r[2] or "", "cancelled": bool(r[3])} if r else None


# ------------------------------------------------------------------------------------------------------------ money
_CH = {"sig": None, "ch": {}, "mem": {}}


def charges(c):
    """Labmate's own charge of each code (its TEST, subgroup and group rows) and each package's members, from lm_master."""
    if not J.has(c, "lm_master"):
        return {}, {}
    sig = c.execute("SELECT COUNT(*), MAX(i) FROM lm_master").fetchone()
    if _CH["sig"] == sig:
        return _CH["ch"], _CH["mem"]
    ch, mem = {}, {}
    for tbl, row in c.execute("SELECT tbl, row FROM lm_master"):
        try:
            r = dict((str(k).lower(), v) for k, v in json.loads(row or "{}").items())
        except (ValueError, AttributeError):
            continue
        t = str(tbl).lower()
        code = None
        if t == "test":
            code = "%s%s%s" % (r.get("group", ""), r.get("subgroup", ""), r.get("tgrpcod", ""))
        elif t == "subgroup":
            code = "%s%s" % (r.get("group", ""), r.get("tgrpcod", ""))
        elif t == "group":
            code = "%s" % r.get("gcode", "")
        elif t == "profile":
            mem[r.get("sub_code", "")] = [r.get("test%d" % i) for i in range(1, 31) if r.get("test%d" % i)]
        if code:
            try:
                ch.setdefault(code, float(r.get("charge") or 0))
            except (TypeError, ValueError):
                pass
    _CH.update(sig=sig, ch=ch, mem=mem)
    return ch, mem


def money(c, b1, nm):
    """('ok' | 'twice' | 'check', words) -- whether the later bill charges the urine again."""
    if b1["net"] <= 0:
        return "ok", "Lab No. %s billed Rs 0" % b1["lab"]
    ch, mem = charges(c)
    codes = set(b1["codes"])
    heads = [x for x in codes if not any(y != x and x.startswith(y) for y in codes)]
    inpk = set()
    for h in heads:
        inpk |= set(mem.get(h, ()))
    heads = [h for h in heads if h not in inpk]
    if not heads or any(h not in ch for h in heads):
        return "check", "Lab No. %s billed Rs %d; a test's charge is not known" % (b1["lab"], b1["net"])
    s_all = sum(ch[h] for h in heads)
    s_ur = sum(ch[h] for h in heads if is_ur(h, nm))
    gross = b1["gross"] or b1["net"]
    if s_ur <= 0:
        return "ok", "the urine carries no charge on Lab No. %s" % b1["lab"]
    if abs(gross - s_all) <= 1:
        return "twice", "Lab No. %s charged Rs %d: its tests with the urine (Rs %d) again" % (b1["lab"], gross, s_ur)
    if abs(gross - (s_all - s_ur)) <= 1:
        return "ok", "Lab No. %s charged Rs %d: the urine not charged again" % (b1["lab"], gross)
    return "check", "Lab No. %s charged Rs %d; its tests come to Rs %d with the urine, Rs %d without" % (b1["lab"], gross, s_all, s_all - s_ur)


# ------------------------------------------------------------------------------------------------------------- scan
def _no(r):
    return set(x for x in (r.get("no_bk") or "").split(",") if x)


def candidates(r, B, used, nm, honour_no=True):
    """The later bills that may be this pending's urine, earliest first."""
    out = []
    for b in B.values():
        if b["ipd"] != r["ipd"] or b["bk"] == r["bk0"] or b["bk"] in used or b["bk"] in _no(r) or b["cancelled"]:
            continue
        if not (r["day0"] <= b["day"] <= add(r["day0"], WINDOW)) or (b["at"], b["ref"]) <= (r["at0"] or r["day0"], r["bk0"].partition("|")[2]):
            continue
        if not (ur_booked(b, nm) or ur_done(b, nm)):
            continue
        if honour_no and r.get("rec_ans") == "no" and b["day"] == r.get("rec_day"):
            continue
        out.append(b)
    out.sort(key=lambda b: (b["at"], b["ref"]))
    return out


def _link(c, r, b1, by, nm, now):
    m, words = money(c, b1, nm)
    c.execute("UPDATE lab_urine_wait SET state='linked', bk1=?, lab1=?, day1=?, kind1=?, link_by=?, link_at=?, money=?, money_note=? WHERE id=?"
              " AND state='open'", (b1["bk"], b1["lab"], b1["day"], b1["kind"], by, now, m, words, r["id"]))
    c.execute("UPDATE lab_urine_wait SET state='merged', closed_at=?, closed_by='auto', note=? WHERE bk0=? AND state='open'",
              (now, "the later urine of Lab No. %s (%s)" % (r["lab0"], r["day0"]), b1["bk"]))


def scan(c):
    """The pendings made, linked, closed. One short write at the end; returns the counts."""
    out = dict(new=0, linked=0, same=0, not_done=0, off=0)
    if not (J.has(c, "bills") and J.has(c, "bill_tests")):
        return out
    t, now = J.today(), J.stamp()
    first = since()
    lo_book = max(first, add(t, -(WINDOW + 2)))
    opened = rows(c, "state='open'")
    lo = min([lo_book] + [r["day0"] for r in opened])
    B = bills(c, lo)
    nm = names(c)
    c.commit()
    have = set(r[0] for r in c.execute("SELECT bk0 FROM lab_urine_wait"))
    used = set(r[0] for r in c.execute("SELECT bk1 FROM lab_urine_wait WHERE bk1 IS NOT NULL AND state='linked'"))
    new = []
    for b in sorted(B.values(), key=lambda b: (b["at"], b["ref"])):
        if b["day"] < lo_book or b["cancelled"] or b["bk"] in have or b["bk"] in used:
            continue
        if any(r["ipd"] == b["ipd"] and r["day0"] <= b["day"] <= add(r["day0"], WINDOW) and (b["at"], b["ref"]) > (r["at0"] or r["day0"], "")
               for r in opened):                                 # an earlier urine of this IPD is waiting: this is its later Lab No.
            continue
        ub = ur_booked(b, nm)
        if not ub or ur_done(b, nm):
            continue
        if b["day"] >= t and not b["done"]:                      # booked today and nothing entered yet: not pending yet
            continue
        new.append((b["bk"], b["ipd"], b["kind"], b["lab"], b["day"], b["at"], ",".join(ub), now))
    c.executemany("INSERT OR IGNORE INTO lab_urine_wait (bk0, ipd, kind, lab0, day0, at0, codes, state, at) VALUES (?,?,?,?,?,?,?,'open',?)", new)
    out["new"] = len(new)
    for r0 in rows(c, "state='open'"):
        r = one(c, r0["id"])                                     # a link above may have merged this one
        if r is None or r["state"] != "open":
            continue
        b0 = B.get(r["bk0"])
        if b0 is None:
            x = bill_one(c, r["bk0"])
            if x is None or x["cancelled"]:
                c.execute("UPDATE lab_urine_wait SET state='off', closed_at=?, closed_by='auto' WHERE id=?", (now, r["id"]))
                out["off"] += 1
            continue
        if b0["cancelled"]:
            c.execute("UPDATE lab_urine_wait SET state='off', closed_at=?, closed_by='auto' WHERE id=?", (now, r["id"]))
            out["off"] += 1
            continue
        if ur_done(b0, nm):
            c.execute("UPDATE lab_urine_wait SET state='same', closed_at=?, closed_by='auto' WHERE id=?", (now, r["id"]))
            out["same"] += 1
            continue
        cand = candidates(r, B, used, nm)
        if cand:
            b1 = cand[0]
            by = "reception" if (r["rec_ans"] == "yes" and r["rec_day"] == b1["day"]) else ("dth" if r["collect_id"] else "auto")
            _link(c, r, b1, by, nm, now)
            used.add(b1["bk"])
            out["linked"] += 1
        elif age(r["day0"], t) > WINDOW:
            c.execute("UPDATE lab_urine_wait SET state='not_done', closed_at=?, closed_by='auto' WHERE id=? AND state='open'", (now, r["id"]))
            out["not_done"] += 1
    c.commit()
    return out


def to_check(c, r, B=None, nm=None):
    """A pending whose day reception said 'not this urine' while that day's bill of the IPD holds urine: Dr Bhawna decides."""
    if r["state"] != "open" or r.get("rec_ans") != "no":
        return []
    nm = names(c) if nm is None else nm
    B = bills(c, r["day0"]) if B is None else B
    used = set(x[0] for x in c.execute("SELECT bk1 FROM lab_urine_wait WHERE bk1 IS NOT NULL AND state='linked'"))
    return [b for b in candidates(r, B, used, nm, honour_no=False) if b["day"] == r.get("rec_day")]


# ----------------------------------------------------------------------------------------------------------- the tick
def push_due(c):
    """The DTH staff's one reminder, 3 days after the booking day, 07:00-21:59."""
    n = 0
    if not LC.on() or os.path.exists(os.path.join(J.LAB_HOME, "_off", "PUSH_OFF")):
        return n
    h = J.now().hour
    if not 7 <= h <= 21:
        return n
    import lab_alerts as LA                                                # noqa: PLC0415 -- its _push: ring_common, read only
    who = LC.dth_logins()
    if not who:
        return n
    for r in rows(c, "state='open' AND pushed_at IS NULL"):
        k = age(r["day0"])
        if k < REMIND:
            continue
        body = "IPD %s · Lab No. %s (%s) — %d दिन से यूरिन नहीं आया" % (r["ipd"], r["lab0"], J.dm(r["day0"]), k)
        url = "%s?t=%s" % (LC.DTH, LC.T_OF.get(KIND_T.get(r["kind"], "dth_ipd"), "ipd"))
        for u in who:
            try:
                LA._push(u, LA._payload("यूरिन बाकी", body, url, "urine-%d" % r["id"]))
            except Exception as ex:                                        # noqa: BLE001
                print("PUSH %s failed: %s" % (u, type(ex).__name__))
        c.execute("UPDATE lab_urine_wait SET pushed_at=? WHERE id=? AND pushed_at IS NULL", (J.stamp(), r["id"]))
        n += 1
    c.commit()
    return n


def tick():
    if LS._fin_db is None and os.path.isfile(J.FIN_DB):                    # the cron's door to the finance settings, read only
        LS._fin_db = lambda: sqlite3.connect("file:%s?mode=ro" % J.FIN_DB, uri=True, timeout=10)
    if os.path.exists(os.path.join(J.LAB_HOME, "_off", "URINE_OFF")):
        print("TICK off (URINE_OFF)")
        return 0
    if not on():
        print("TICK off (lab.urine.on)")
        return 0
    try:
        c = con()
    except FileNotFoundError:
        print("TICK no lab.db")
        return 0
    try:
        c.execute("PRAGMA busy_timeout=4000")
        n = scan(c)
        n["pushed"] = push_due(c)
        print("TICK %s %s" % (J.stamp(), " ".join("%s %d" % kv for kv in sorted(n.items()))))
        return 0
    except sqlite3.OperationalError as ex:
        if "locked" in str(ex) or "busy" in str(ex):
            print("TICK busy (lab.db locked) -- the next run takes it")
            return 0
        raise
    finally:
        c.close()


# -------------------------------------------------------------------------------------------------------- the pages
JS = r"""<script>function upost(b,el){if(el){el.disabled=true}fetch('%API%',{method:'POST',credentials:'same-origin',
headers:{'Content-Type':'application/json'},body:JSON.stringify(b)}).then(function(r){return r.json()}).then(function(j){
if(j.ok){location.reload();return}alert(j.error||'नहीं हुआ');if(el){el.disabled=false}}).catch(function(){
alert('नेट नहीं है — फिर से कीजिए');if(el){el.disabled=false}})}</script>""".replace("%API%", API).replace("\n", "")
CSS = ("<style>.ul .cd{border-left:4px solid #b7791f}.ul .cd.red{border-left-color:#d64545;background:#fdeeee;color:#101C19}.ul .ok{color:#1f6b45;"
       "font-weight:700}.ul .bt{display:inline-block}.uq{background:#fff4dc;border:1px solid #e7c98a;color:#5c3d00;border-radius:8px;padding:8px;"
       "margin:6px 0;font-size:15px}.uq button{margin:6px 8px 0 0;min-width:90px;padding:8px 12px;font-size:15px;border-radius:8px;border:1px"
       " solid #0B5F5F;background:#fff;color:#0B5F5F;font-weight:700}.uq button.y{background:#0B5F5F;color:#fff}</style>")


def esc(x):
    return LS.esc(x)


def _taken(c, r):
    """The DTH entry carrying this urine, if it stands: its state, else None."""
    if not r.get("collect_id") or not J.has(c, "lab_collect"):
        return None
    x = c.execute("SELECT state FROM lab_collect WHERE id=?", (r["collect_id"],)).fetchone()
    return x[0] if x and x[0] != "cancelled" else None


def _name(c, r):
    b = bill_one(c, r["bk0"])
    return (b or {}).get("name") or ""


def _card_hi(c, r, tap):
    k = age(r["day0"])
    st = _taken(c, r)
    if st in ("here",):
        right = "<span class='ok'>✓ लिया · भेजना है</span>"
    elif st:
        right = "<span class='ok'>✓ NK को भेजा</span>"
    elif tap:
        right = "<button class='bt' onclick=\"upost({a:'taken',id:%d},this)\">यूरिन सैंपल लिया</button>" % r["id"]
    elif r.get("rec_ans") == "yes":
        right = "<span class='ok'>✓ रिसेप्शन: आ गया</span>"
    else:
        right = ""
    nm = _name(c, r)
    return ("<div class='cd%s'><div class='row'><div class='f1'><div class='ln'><b>IPD %s · %s</b>%s</div><div class='sm2'>Lab No. %s (%s) · "
            "यूरिन बाकी%s</div></div><div class='right'>%s</div></div></div>" % (
                " red" if k >= REMIND else "", esc(r["ipd"]), esc(r["kind"] or ""), (" · " + esc(nm)) if nm else "", esc(r["lab0"]),
                esc(J.dm(r["day0"])), (" · <b>%d दिन से</b>" % k) if k >= 1 else "", right))


def _section_hi(c, rs, tap):
    return "<section class='ul'><h2>यूरिन बाकी · %d</h2>%s</section>" % (len(rs), "".join(_card_hi(c, r, tap) for r in rs))


def _html(r):
    if getattr(r, "status_code", 200) != 200 or not hasattr(r, "get_data") or "html" not in (getattr(r, "mimetype", "") or "html"):
        return None
    return r.get_data(as_text=True)


def _w_dth(fn):
    def w(*a, **k):
        r = fn(*a, **k)
        try:
            u = LS.user()
            if not on() or not LC.may_dth(u) or request.args.get("v") == "r":
                return r
            h = _html(r)
            if h is None:
                return r
            c = con()
            try:
                rs = rows(c, "state='open'")
                if not rs:
                    return r
                sub = request.args.get("t") if request.args.get("t") in LC.DTH_T else "opd"
                if sub == "opd":
                    sec = ("<section class='ul'><div class='cd red'><b>यूरिन बाकी · %d</b> — IPD वाले टैब (IPD paid / Ayushman / TPA) में देखें"
                           "</div></section>" % len(rs))
                else:
                    sec = _section_hi(c, rs, True)
            finally:
                c.close()
            i = h.find("<section><h2>आज")
            if i < 0:
                i = h.find("</section>")
                i = i + len("</section>") if i >= 0 else -1
            if i < 0:
                return r
            h = h[:i] + sec + h[i:]
            h = h.replace("</body>", CSS + JS + "</body>", 1) if "</body>" in h else h + CSS + JS
            r.set_data(h)
        except Exception:                                                  # noqa: BLE001 -- any fault: the page as it was
            pass
        return r
    w.__name__ = getattr(fn, "__name__", "w")
    return w


def _carry(c):
    """{lab_collect id: (Lab No., day)} -- the DTH entries carrying a pending urine."""
    out = {}
    for r in rows(c, "collect_id IS NOT NULL AND state IN ('open','linked')"):
        out[r["collect_id"]] = (r["lab0"], r["day0"])
    return out


def _w_pre(fn):
    """The 'रास्ते में' card of a DTH entry that carries a pending urine reads '+ Lab No. X (date) का यूरिन'."""
    def w(r, *a, **k):
        h = fn(r, *a, **k)
        try:
            if not on() or r.get("kind") not in INDOOR:
                return h
            m = getattr(g, "s1643_carry", None)
            if m is None:
                c = con()
                try:
                    m = _carry(c)
                finally:
                    c.close()
            x = m.get(r.get("id"))
            if x:
                line = "<div class='sm2'><b>+ Lab No. %s (%s) का यूरिन</b></div>" % (esc(x[0]), esc(J.dm(x[1])))
                anchor = "<div class='row' style='margin-top:6px'>"
                h = h.replace(anchor, line + anchor, 1) if anchor in h else h.replace("</div></div>", "</div>" + line + "</div>", 1)
        except Exception:                                                  # noqa: BLE001
            pass
        return h
    w.__name__ = getattr(fn, "__name__", "w")
    return w


def _w_dthrow(fn):
    """The DTH screen's own list: the entry that carries a pending urine says so."""
    def w(c, its, r, *a, **k):
        h = fn(c, its, r, *a, **k)
        try:
            if not on() or r.get("kind") not in INDOOR or not J.has(c, "lab_urine_wait"):
                return h
            x = c.execute("SELECT lab0, day0 FROM lab_urine_wait WHERE collect_id=? AND state IN ('open','linked')", (r.get("id"),)).fetchone()
            if x:
                h = h.replace("</b>", " · + यूरिन (Lab No. %s, %s)</b>" % (esc(x[0]), esc(J.dm(x[1]))), 1)
        except Exception:                                                  # noqa: BLE001
            pass
        return h
    w.__name__ = getattr(fn, "__name__", "w")
    return w


QJS = r"""<script>var UQ=%DATA%;function uqk(v){return(v||'').replace(/\D/g,'').replace(/^0+/,'')}
function uqf(){var e=document.getElementById('ipd'),b=document.getElementById('uq');if(!e||!b)return;var v=uqk(e.value),h=null;
for(var i=0;i<UQ.length;i++){if(UQ[i].ipd===v){h=UQ[i];break}}if(!h){b.style.display='none';return}b.style.display='block';
b.innerHTML='';var t=document.createElement('div');if(h.done){t.textContent=h.done;b.appendChild(t);return}
t.textContent='Lab No. '+h.lab+' ('+h.d+') का यूरिन बाकी है। क्या यह वही यूरिन है?';b.appendChild(t);
[['हाँ','yes','y'],['नहीं','no','']].forEach(function(x){var k=document.createElement('button');k.type='button';k.textContent=x[0];
if(x[2]){k.className=x[2]}k.onclick=function(){uans(h,x[1],k)};b.appendChild(k)})}
function uans(h,a,el){el.disabled=true;fetch('%API%',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},
body:JSON.stringify({a:'rec',id:h.id,ans:a})}).then(function(r){return r.json()}).then(function(j){if(j.ok){h.done=a==='yes'?
'✓ ठीक है — Lab No. '+h.lab+' का यूरिन इसी में जुड़ेगा। Save करें।':'✓ ठीक है — ये अलग सैंपल माना। Save करें।';uqf();return}
alert(j.error||'नहीं हुआ');el.disabled=false}).catch(function(){alert('नेट नहीं है — फिर से कीजिए');el.disabled=false})}
(function(){var e=document.getElementById('ipd');if(e){e.addEventListener('input',uqf);uqf()}})();</script>"""


def _w_samples(fn):
    def w(*a, **k):
        live = False
        try:
            u = LS.user()
            live = on() and W.may_rec(u) and request.args.get("k") == "dth"
            if live:
                c0 = con()
                try:
                    g.s1643_carry = _carry(c0)
                finally:
                    c0.close()
        except Exception:                                                  # noqa: BLE001
            live = False
        try:
            r = fn(*a, **k)
        finally:
            try:
                g.s1643_carry = None
            except Exception:                                              # noqa: BLE001
                pass
        if not live:
            return r
        try:
            h = _html(r)
            if h is None:
                return r
            c = con()
            try:
                rs = rows(c, "state='open'")
                if not rs:
                    return r
                sec = _section_hi(c, rs, False)
                pe = J.as_int(request.args.get("pe")) if request.args.get("pe") else None
                ask = [{"id": x["id"], "ipd": x["ipd"], "lab": x["lab0"], "d": J.dm(x["day0"])} for x in rs
                       if not x["rec_ans"] and not _taken(c, x) and not (pe and x["collect_id"] == pe)]
            finally:
                c.close()
            i = h.find("<section><h2>रास्ते में")
            if i < 0:
                i = h.find("<section><h2>")
            if i >= 0:
                h = h[:i] + sec + h[i:]
            m = re.search(r"<input class='in' id='ipd'[^>]*>", h)
            if m and ask:
                h = h[:m.end()] + "<div class='uq' id='uq' style='display:none'></div>" + h[m.end():]
                q = QJS.replace("%DATA%", json.dumps(ask, ensure_ascii=False).replace("</", "<\\/")).replace("%API%", API)
                h = h.replace("</body>", q + "</body>", 1) if "</body>" in h else h + q
            h = h.replace("</body>", CSS + "</body>", 1) if "</body>" in h else h + CSS
            r.set_data(h)
        except Exception:                                                  # noqa: BLE001 -- any fault: the page as it was
            pass
        return r
    w.__name__ = getattr(fn, "__name__", "w")
    return w


def needs(c):
    """What Dr Bhawna's line counts: waiting 3+ days, not done (14 days), charged twice (14 days), to check."""
    t = J.today()
    op = rows(c, "state='open'")
    return {"late": sum(1 for r in op if age(r["day0"], t) >= REMIND),
            "not_done": len(rows(c, "state='not_done' AND day0>=?", (add(t, -(WINDOW + 14)),))),
            "twice": len(rows(c, "state='linked' AND money='twice' AND day1>=?", (add(t, -14),))),
            "check": sum(1 for r in op if r["rec_ans"] == "no")}


def _w_desk(fn):
    def w(*a, **k):
        r = fn(*a, **k)
        try:
            u = LS.user()
            if not on() or not may_desk(u):
                return r
            h = _html(r)
            if h is None or "<div class='bd'>" not in h:
                return r
            c = con()
            try:
                n = needs(c)
            finally:
                c.close()
            bits = [x for x in (("%d waiting 3+ days" % n["late"]) if n["late"] else "", ("%d not done" % n["not_done"]) if n["not_done"] else "",
                                ("%d may be charged twice" % n["twice"]) if n["twice"] else "", ("%d to check" % n["check"]) if n["check"] else "") if x]
            if not bits:
                return r
            line = ("<div class='cd' style='border-left:4px solid #d64545'><b>Urine (DTH indoor, done on a later Lab No.)</b> — %s · "
                    "<a href='%s'>open ›</a></div>" % (" · ".join(bits), PAGE))
            r.set_data(h.replace("<div class='bd'>", "<div class='bd'>" + line, 1))
        except Exception:                                                  # noqa: BLE001
            pass
        return r
    w.__name__ = getattr(fn, "__name__", "w")
    return w


def _btn(label, body):
    return "<button class='bt2' onclick=\"upost(%s,this)\">%s</button>" % (body, esc(label))


def page():
    u = LS.user()
    if not may_desk(u):
        return W.closed("Urine done later")
    try:
        c = con()
    except Exception as ex:                                                # noqa: BLE001
        return W.broken("Urine done later", ex)
    try:
        try:
            c.execute("PRAGMA busy_timeout=4000")
            scan(c)
        except sqlite3.OperationalError:
            pass
        t = J.today()
        nm = names(c)
        lo = add(t, -(WINDOW + 21))
        B = bills(c, lo)
        op = rows(c, "state='open'")

        def tr(cells):
            return "<tr>%s</tr>" % "".join("<td>%s</td>" % x for x in cells)

        def tab(hd, body, none):
            if not body:
                return "<div class='cd mu'>%s</div>" % none
            return "<table class='t'><thead><tr>%s</tr></thead><tbody>%s</tbody></table>" % ("".join("<th>%s</th>" % esc(x) for x in hd),
                                                                                             "".join(body))

        wait = []
        check = []
        for r in op:
            st = _taken(c, r)
            how = ("DTH tapped 'taken' (%s)" % esc(LC.name_of(r["taken_by"]))) if st else (
                "reception: %s" % ("this is the urine" if r["rec_ans"] == "yes" else "not this urine") if r["rec_ans"] else "")
            wait.append(tr([esc(r["ipd"]), esc(r["kind"] or ""), esc(_name(c, r)), "Lab No. %s · %s" % (esc(r["lab0"]), esc(J.dm(r["day0"]))),
                            "<b>%d</b>" % age(r["day0"], t), how, _btn("Close (not needed)", "{a:'close',id:%d}" % r["id"])]))
            for b in to_check(c, r, B, nm):
                check.append(tr([esc(r["ipd"]), "Lab No. %s · %s" % (esc(r["lab0"]), esc(J.dm(r["day0"]))),
                                 "Lab No. %s · %s (%s)" % (esc(b["lab"]), esc(J.dm(b["day"])), esc(b["kind"])),
                                 _btn("Link", "{a:'link',id:%d,bk:'%s'}" % (r["id"], esc(b["bk"]))) + " " +
                                 _btn("Not this", "{a:'notthis',id:%d,bk:'%s'}" % (r["id"], esc(b["bk"])))]))
        done = []
        for r in reversed(rows(c, "state='linked' AND day1>=?", (add(t, -14),))):
            flag = {"twice": "<b style='color:#a12626'>charged twice — correct in Labmate</b>", "check": "<b style='color:#8a5a00'>check</b>"}.get(
                r["money"], "ok")
            done.append(tr([esc(r["ipd"]), "Lab No. %s · %s (%s)" % (esc(r["lab0"]), esc(J.dm(r["day0"])), esc(r["kind"] or "")),
                            "Lab No. %s · %s (%s)" % (esc(r["lab1"]), esc(J.dm(r["day1"])), esc(r["kind1"] or "")), esc(r["link_by"] or ""),
                            "%s<div class='sm2 mu'>%s</div>" % (flag, esc(r["money_note"] or "")),
                            _btn("Not this", "{a:'unlink',id:%d}" % r["id"])]))
        nd = []
        for r in reversed(rows(c, "state='not_done' AND day0>=?", (add(t, -(WINDOW + 14)),))):
            nd.append(tr([esc(r["ipd"]), esc(r["kind"] or ""), esc(_name(c, r)), "Lab No. %s · %s" % (esc(r["lab0"]), esc(J.dm(r["day0"]))),
                          _btn("Close (not needed)", "{a:'close',id:%d}" % r["id"])]))
        body = ("<section><div class='cd sm2 mu'>A DTH indoor patient's urine booked with the day's tests and done on a later Lab No.: the urine of "
                "the later Lab No. is counted on the booking-day bill. Waiting 3+ days: the DTH staff were reminded once. After %d days: not "
                "done. Labmate is never changed here.</div></section>" % WINDOW +
                "<section><h2>Waiting · %d</h2>%s</section>" % (len(wait), tab(("IPD", "Kind", "Patient", "Booked", "Days", "Since", ""), wait,
                                                                                "Nothing waiting.")) +
                ("<section><h2>To check · %d</h2><div class='sm2'>Reception said the day's sample was not this urine, but that day's Lab No. "
                 "of the IPD has urine.</div>%s</section>" % (len(check), tab(("IPD", "Booked", "Later", ""), check, "")) if check else "") +
                "<section><h2>Done on a later Lab No. (14 days) · %d</h2>%s</section>" % (len(done), tab(
                    ("IPD", "Booked", "Done on", "Linked by", "Money", ""), done, "None in the last 14 days.")) +
                "<section><h2>Urine booked, not done · %d</h2>%s</section>" % (len(nd), tab(("IPD", "Kind", "Patient", "Booked", ""), nd,
                                                                                            "None.")))
        if not on():
            body = "<div class='warn'>Switched off (finance setting lab.urine.on = 0): staff screens are as before.</div>" + body
        r = W.shell("Urine done later", LS.header("Urine done later", "DTH indoor · %s" % J.dm(t), back="/finance/lab/desk") +
                    "<div class='bd'>%s</div>" % body, 200, "en")
        h = r.get_data(as_text=True)
        r.set_data(h.replace("</body>", JS + "</body>", 1) if "</body>" in h else h + JS)
        return r
    finally:
        c.close()


def _bad(msg, code=400):
    return jsonify({"ok": False, "error": msg}), code


def api():
    u = LS.user()
    j = request.get_json(silent=True)
    if not isinstance(j, dict):
        return _bad("JSON only", 415)
    a = str(j.get("a") or "")
    try:
        c = con()
    except Exception:                                                      # noqa: BLE001
        return _bad("लैब का डेटा अभी नहीं मिला", 503)
    try:
        r = one(c, J.as_int(j.get("id")))
        if a == "taken":
            if not LC.may_dth(u):
                return _bad("ये आपके लिए नहीं", 403)
            if r is None or r["state"] != "open":
                return _bad("ये यूरिन अब बाकी नहीं")
            if _taken(c, r):
                return jsonify({"ok": True})
            t = J.today()
            x = c.execute("SELECT id FROM lab_collect WHERE ipd_no=? AND day=? AND kind IN ('dth_ipd','dth_ayushman','dth_tpa') AND state IN"
                          " ('here','sent') ORDER BY id DESC LIMIT 1", (r["ipd"], t)).fetchone()
            if x:
                cid = x[0]
            else:
                kind = KIND_T.get(_kind_now(c, r), "dth_ipd")
                cur = c.execute("INSERT INTO lab_collect (kind, staff, place, day, slip_no, ipd_no, receipt_no, urgent, state, who, at) VALUES"
                                " (?,?,'DTH',?,NULL,?,NULL,0,'here',?,?)", (kind, u, t, r["ipd"], u, J.stamp()))
                cid = cur.lastrowid
            c.execute("UPDATE lab_urine_wait SET taken_by=?, taken_at=?, collect_id=? WHERE id=? AND state='open'", (u, J.stamp(), cid, r["id"]))
            c.commit()
            return jsonify({"ok": True})
        if a == "rec":
            if not W.may_rec(u):
                return _bad("ये आपके लिए नहीं", 403)
            ans = str(j.get("ans") or "")
            if r is None or r["state"] != "open":
                return _bad("ये यूरिन अब बाकी नहीं")
            if ans not in ("yes", "no"):
                return _bad("हाँ या नहीं चुनें")
            c.execute("UPDATE lab_urine_wait SET rec_ans=?, rec_by=?, rec_at=?, rec_day=? WHERE id=? AND state='open'",
                      (ans, u, J.stamp(), J.today(), r["id"]))
            c.commit()
            return jsonify({"ok": True})
        if a in ("link", "notthis", "unlink", "close"):
            if not may_desk(u):
                return _bad("Not yours to change", 403)
            if r is None:
                return _bad("Not found", 404)
            now = J.stamp()
            if a == "close":
                if r["state"] not in ("open", "not_done"):
                    return _bad("It is no longer waiting")
                c.execute("UPDATE lab_urine_wait SET state='closed', closed_at=?, closed_by=? WHERE id=?", (now, u, r["id"]))
            elif a == "unlink":
                if r["state"] != "linked":
                    return _bad("It is not linked")
                nb = ",".join(sorted(_no(r) | {r["bk1"]}))
                c.execute("UPDATE lab_urine_wait SET state='open', no_bk=?, note=?, bk1=NULL, lab1=NULL, day1=NULL, kind1=NULL, link_by=NULL,"
                          " link_at=NULL, money=NULL, money_note=NULL WHERE id=?", (nb, "not Lab No. %s (%s, %s)" % (r["lab1"], u, now), r["id"]))
            else:
                bk = str(j.get("bk") or "")
                if r["state"] != "open":
                    return _bad("It is no longer waiting")
                ok = [b for b in to_check(c, r) if b["bk"] == bk]
                if not ok:
                    return _bad("That Lab No. is not a later urine of this IPD")
                if a == "link":
                    _link(c, r, ok[0], u, names(c), now)
                else:
                    c.execute("UPDATE lab_urine_wait SET no_bk=? WHERE id=?", (",".join(sorted(_no(r) | {bk})), r["id"]))
            c.commit()
            return jsonify({"ok": True})
        return _bad("?")
    finally:
        c.close()


def _kind_now(c, r):
    """The IPD's kind on its newest bill (Ayushman / TPA / IPD paid can change during a stay)."""
    best = None
    for b in bills(c, r["day0"]).values():
        if b["ipd"] == r["ipd"] and not b["cancelled"] and (best is None or (b["at"], b["ref"]) > (best["at"], best["ref"])):
            best = b
    return best["kind"] if best else r["kind"]


# ---------------------------------------------------------------------------------------------------------- mounting
WRAPS = {}


def _wrap(state):
    vf = state.app.view_functions
    for ep, fn in list(vf.items()):
        tail = ep.rsplit(".", 1)[-1]
        w = {"s1306_dth": _w_dth, "s1282_samples": _w_samples, "s1284_desk": _w_desk}.get(tail)
        if w is not None and not getattr(fn, "_s1643", False):
            vf[ep] = w(fn)
            vf[ep]._s1643 = True
            WRAPS[tail] = True


def attach(bp, fin_db_getter=None):
    """Called by lab_door.py after lab_collect (S1304) is mounted."""
    if LS._fin_db is None and fin_db_getter is not None:
        LS._fin_db = fin_db_getter
    if not getattr(LC._pre_card, "_s1643", False):
        LC._pre_card = _w_pre(LC._pre_card)
        LC._pre_card._s1643 = True
    if not getattr(LC._dth_row, "_s1643", False):
        LC._dth_row = _w_dthrow(LC._dth_row)
        LC._dth_row._s1643 = True
    bp.add_url_rule(PAGE, "s1643_urine", page)
    bp.add_url_rule(API, "s1643_api", api, methods=["POST"])
    bp.record(_wrap)
    return bp


def main(argv):
    if len(argv) > 1 and argv[1] == "tick":
        return tick()
    print("usage: lab_urine_later.py tick")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))

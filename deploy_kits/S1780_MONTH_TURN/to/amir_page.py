#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""amir_page.py -- S1758_AMIR_ONE_JOB (Sanjeevni session 830, 31-Dec-2026; D1776, D1777): AMIR'S PAGE, WRITTEN FOR A SIMPLE WORKER.

One job on the screen, one instruction, a small table with only what he types into Marg, one main button.  No reasons, no waiting items, no
steps.  The next job appears when he taps; after the last one: "आज का काम पूरा".  The order (his D737 rule kept: every entry before the export):
    punch . the register (a desk day after AnyDesk days) . purchase bills . the bills and corrections one by one . STOCK RECEIVE . STOCK ISSUE
    . the month's payments . the reports . the system's own check
WHERE THE FACTS COME FROM: amir_day.state() (read once, light: no stage, no watch), amir_vouchers.model().  This file decides only what is
shown and when.  A job he has done is hidden until Marg can answer (the export after his tap); if Marg does not show it, the same job is back
with today's figure.  "अभी नहीं हुआ" hides it for the day: the owner sees it.
WRITES: amir_step_log (punch, bills, export, close -- the same rows as before, so every duty, gate and report keeps its meaning), amir_job_tap
(done / later, one row a tap), and the existing doors of each kind (bill marks, payments, register, vouchers, questions).
Off: /root/finance/_off/AMIR_ONE_OFF or ALL_OFF -- the seven-step pages exactly as before.  Words: Hindi in Devanagari; medicines, dealers,
batches, numbers and Marg's own words in English.
"""
import html
import json
import re
import sqlite3
import sys
from datetime import datetime, timedelta

from flask import redirect, request

import amir_day as AD
import amir_vouchers as AV

KIT = "S1780_MONTH_TURN"
VERSION = "1.0"
GRACE_MIN = 12                                                  # a report saved in Marg reaches the server within this
DDL = ("CREATE TABLE IF NOT EXISTS amir_job_tap (id INTEGER PRIMARY KEY, at TEXT NOT NULL, day TEXT NOT NULL, by_user TEXT, key TEXT NOT NULL, "
       "said TEXT NOT NULL, detail TEXT)")
esc = lambda v: html.escape(str(v if v is not None else ""), quote=True)      # noqa: E731
MONTHS = AD.S446_MONTHS
PAIR = {"ITEMWISE": "Item-detail purchase", "BILLWISE": "Bill-wise purchase"}
# the few phrases other modules hand over in Roman Hindi, as he reads them here
DEV = (("NAYA PACK: ", "नया pack: "), ("RATE BADLA: ", "नया rate: "), (" ki strip", " की strip"), ("pehle ", "पहले "), (" ki thi", " की थी"),
       ("Marg mein ", "Marg में "), (" wala item chuniye", " वाला item चुनिए"), ("; purane item ka pack mat badliye", ""),
       ("Nayi MRP strip se dekh kar daaliye", "नई MRP strip से देखकर डालिए"), (" daaliye", " डालिए"), (" lagaiye", " लगाइए"),
       (": pichhli baar Marg mein is item par GST 0% tha", ""), ("bill par ", "bill पर "), (" kijiye", " कीजिए"), (" banaiye", " बनाइए"),
       ("hataiye", "हटाइए"), ("jodiye", "जोड़िए"))


def on():
    return not AV.is_off()


def dev(s):
    s = re.sub(r"<[^>]+>|&#8377;", lambda m: "₹" if m.group(0) == "&#8377;" else "", html.unescape(str(s or "")))
    for a, b in DEV:
        s = s.replace(a, b)
    return s.strip()


def rs(p):
    return "₹" + AD._s1733_rs(p)


def dm(iso):
    return AD._ddmmyyyy(str(iso)[:10]) if iso else ""


def nb(s):
    return "<span class=n>%s</span>" % s


def ensure(cx):
    cx.execute(DDL)
    AV.ensure(cx)


class Job(object):
    """key . title (hi) . rows [(left html, right html)] . buttons [(value, label)] (the first is the main one) . en (the owner's words)"""
    def __init__(self, key, title, rows=(), buttons=(("done", "ठीक कर दिया"),), en="", proof="", post="", later=True):
        self.key, self.title, self.rows, self.buttons, self.en, self.proof = key, title, list(rows), list(buttons), en, proof
        self.post, self.later = post, later


# ------------------------------------------------------------------------------------------------ the taps and the exports
def _taps(cx, day):
    out = {}
    for r in cx.execute("SELECT key, said, at, day, detail FROM amir_job_tap ORDER BY id"):
        out[r[0]] = dict(said=r[1], at=str(r[2]), day=r[3], detail=r[4])
    return out


def _month_export(cx, kind, first, last):
    """The server's newest receipt of this purchase report covering first..last ('' when none)."""
    r = cx.execute("SELECT MAX(substr(replace(received_at,'T',' '),1,19)) FROM purchase_export WHERE type=? AND substr(COALESCE(period_from,''),1,10)<=? "
                   "AND substr(COALESCE(period_to,''),1,10)>=?", (kind, first, last)).fetchone()
    return str(r[0] or "") if r else ""


def _batch_read(cx):
    "When the Batch Stock that the expiry watch last read reached the server: only that one can answer an expired batch's voucher (F-2564)."
    try:
        r = cx.execute("SELECT MAX(substr(replace(f.received_at,'T',' '),1,19)) FROM mi_file f WHERE f.type='BATCH_STOCK' AND f.verdict='VERIFIED' AND "
                       "f.md5=(SELECT export_md5 FROM stock_expiry_run ORDER BY id DESC LIMIT 1)").fetchone()
    except sqlite3.Error:
        return ""
    return str(r[0] or "") if r else ""


def _before(day):
    "The month before the day's: (its 1st, its last day)."
    last = (datetime.strptime(day[:8] + "01", "%Y-%m-%d") - timedelta(days=1)).strftime("%Y-%m-%d")
    return last[:8] + "01", last


def _month_fact(cx, date, day):
    "When the pair that must carry a bill of this date last came ('' when never): the month before, or this month up to the day."
    f, l = _before(day)
    if not f <= str(date or "")[:10] <= l:
        f, l = day[:8] + "01", day
    return min(_month_export(cx, k, f, l) for k in PAIR)


def _month_open(cx, S, day):
    "F-2562: is the month before still to be exported -- no pair covering the whole of it has come since it ended, or a scanned bill of it is not in Marg?"
    f, l = _before(day)
    return _month_fact(cx, l, day)[:10] <= l or any(f <= str(b.get("bill_date") or "")[:10] <= l for b in S.scans or [])


def _month_begun(cx, S, day):
    "Can Marg hold a purchase of this month yet?  In its first three days only when a bill of it is known: an empty report cannot be saved."
    f, l = day[:8] + "01", _before(day)[1]
    return (day[8:10] > "03" or any(not str(b.get("bill_date") or "")[:10] <= l or not b.get("bill_date") for b in S.scans or [])
            or cx.execute("SELECT 1 FROM purchase_bill WHERE bill_date>=? LIMIT 1", (f,)).fetchone() is not None)


def _bill_ref(cx, bill_id):
    r = cx.execute("SELECT asset_bill_id FROM purchase_scan_link WHERE bill_id=? ORDER BY rowid DESC LIMIT 1", (int(bill_id),)).fetchone() if bill_id else None
    return int(r[0]) if r else None


def _open_scan(sid):
    return ("<a class=s target=_blank rel=noopener href='/finance/purchase/api/scan-file/%d'>Bill खोलिए</a>" % int(sid)) if sid else ""


def _scanned(b):
    "When reception scanned it, in IST: the Scan App keeps created_at in UTC; his taps and Marg's reports are in IST (F-2561)."
    try:
        return str(datetime.strptime(str(b.get("created_at") or "")[:19].replace("T", " "), "%Y-%m-%d %H:%M:%S") + timedelta(minutes=330))
    except ValueError:
        return ""


def _who_bill(sup, no="", date=""):
    return "<b>%s</b><br><span class=m>%s</span>" % (esc(str(sup or "").upper().strip()), esc(" · ".join(x for x in (("Bill " + str(no)) if no else "", dm(date)) if x)))


def _parts(text):
    """[(what, 'X कीजिए')] from the comparison's own words 'ITEM: Free: bill par 5, Marg mein 4'; an unclear scan is never his."""
    out = []
    for p in str(text or "").split("; "):
        p = p.strip().rstrip(".")
        if not p or "Scan saaf nahi" in p:
            continue
        m = re.match(r"^(.*?): (Quantity|Free|Rate|Pack): bill par (.+?), Marg mein (.+?)$", p)
        if m:
            out.append((m.group(1), "Free में %s डालिए" % m.group(3) if m.group(2) == "Free" else "%s %s कीजिए" % (m.group(2), m.group(3))))
            continue
        m = re.match(r"^(.*?) bill par hai, Marg mein nahi chadha$", p)
        if m:
            out.append((m.group(1), "जोड़िए"))
            continue
        m = re.match(r"^(.*?) Marg mein hai, bill par nahi hai$", p)
        if m:
            out.append((m.group(1), "हटाइए"))
            continue
        m = re.match(r"^bill par tareekh (.+?) hai, Marg mein", p)
        if m:
            out.append(("तारीख", "%s कीजिए" % m.group(1)))
            continue
        m = re.match(r"^bill par (.+?) hai, Marg mein", p)
        if m:
            out.append(("कुल", "%s कीजिए" % m.group(1)))
            continue
        out.append((dev(p), ""))
    return out


# ------------------------------------------------------------------------------------------------ the jobs, in order
def jobs(cx, S, day, sp=None):
    """(open jobs in order, jobs put off today, reports state).  Reads only."""
    T = _taps(cx, day)
    out, late = [], []
    now_ts = AD._stamp()[:19].replace("T", " ")
    newest = max(_month_fact(cx, day, day), _month_fact(cx, _before(day)[1], day))      # both reports of a pair, after his tap, answer it
    t2 = (S.ticks.get(2) or {}).get("done_at") or ""
    t2 = AD._norm_ts(t2) if t2 else ""

    def proof_of(j):
        if j.proof == "batch":
            return _batch_read(cx)
        if j.proof and re.match(r"^\d{4}-\d{2}$", j.proof) and j.proof != day[:7]:
            f0 = j.proof + "-01"
            nx = (datetime.strptime(f0, "%Y-%m-%d") + timedelta(days=32)).replace(day=1) - timedelta(days=1)
            return _month_export(cx, "BILLWISE", f0, nx.strftime("%Y-%m-%d"))
        return newest

    def add(j):
        if j is None:
            return
        t = T.get(j.key)
        if t and t["said"] == "later" and t["day"] == day:
            late.append(j)
            return
        if t and t["said"] == "done" and not proof_of(j) > t["at"]:
            return                                              # done; Marg has not answered yet
        out.append(j)

    # 1 . the punch
    if 1 not in S.ticks:
        return [Job("punch", "Biometric punch कीजिए", buttons=(("yes", "Punch हो गया"), ("remote", "AnyDesk से काम कर रहा हूँ")), en="Punch", later=False)], [], {}
    # 2 . the register, on a desk day
    reg = getattr(S, "s1256_register", None) or []
    if reg and not AD._s1256_remote_today(S):
        add(Job("reg:" + ",".join(str(int(r["id"])) for r in reg), "Register में ये Marg number लिखिए",
                [(_who_bill(r["supplier"], "", r["bill_date"]), esc(r["bill_no"])) for r in reg], (("done", "लिख दिए"),),
                "Write the Marg numbers of %d bill%s in the register" % (len(reg), "" if len(reg) == 1 else "s")))
    # 3 . the purchase bills
    asked, enter = _scan_asks(cx)
    bills = [dict(id=b["id"], sup=b.get("supplier"), date=b.get("bill_date"), no=b.get("bill_no"), new=b.get("s1436") or []) for b in (S.scans or [])]
    bills += [dict(id=c["scan"], sup=c["supplier"], date=c["paper_date"] or c["base"], no=c.get("bill_no"), new=[]) for c in enter]
    at = {b["id"]: _scanned(b) for b in S.scans or []}          # a bill is looked for in its own month's report, and only in one taken after its scan
    gone = [x for x in bills if t2 and _month_fact(cx, x["date"], day) > max(t2, at.get(x["id"], ""))]
    back = bool(gone)                                           # the report after his tap is in and these are still not in it
    k2 = T.get("bills") or {}
    late_scan = [x for x in bills if t2 and at.get(x["id"], "") > t2]      # scanned after his tap: asked as new, once the missing ones are answered
    if gone or late_scan:
        bills = gone or late_scan
    if bills and (not t2 or back or late_scan):
        n = len(bills)
        rows = []
        for b in bills:
            new = "".join("<div class=nw>%s<br>%s</div>" % (esc(f.get("item")), esc(dev(f.get("hi")))) for f in b["new"])
            right = _open_scan(b["id"])
            if back:
                right += "<button class=s name=v value='in:%d'>पहले से है</button>" % int(b["id"])
            rows.append((_who_bill(b["sup"], b["no"] if back else "", b["date"]) + new, right))
        j = Job("bills", (("यह bill Marg में नहीं मिला, डालिए" if n == 1 else "ये %d bill Marg में नहीं मिले, डालिए" % n) if back else
                          "यह bill Marg में डालिए" if n == 1 else "ये %d bill Marg में डालिए" % n), rows,
                (("done", "Bill डाल दिया" if n == 1 else "सब bill डाल दिए"),), "Purchase bills to enter in Marg: %d (%s)"
                % (n, ", ".join(str(b["sup"] or "") for b in bills[:3]) + (", …" if n > 3 else "")))
        (late if (k2.get("said") == "later" and k2.get("day") == day and not late_scan) else out).append(j)
    # 4 . bills gone from Marg's report, bills he is asked about
    for g in getattr(S, "s1253_gayab", None) or []:
        add(Job("gone:%d" % int(g["id"]), "यह bill Marg में देखिए", [(_who_bill(g["supplier_norm"], g["bill_no"], g["bill_date"]), rs(g["amount_p"]))],
                (("in_marg", "Marg में है"), ("reentered", "नहीं था, दोबारा डाल दिया"), ("removed", "मैंने हटाया था")),
                "Bill gone from Marg's report: %s %s" % (g["supplier_norm"], g["bill_no"])))
    for c in asked:
        add(_try(_ask_job, c))
    # 5 . the corrections, one bill at a time
    for f in getattr(S, "s738", None) or []:
        add(_try(_fix_job, cx, S, f))
    bws_ask = []
    for f in getattr(S, "s1007", None) or []:
        if f.get("kind") == "export_ask":
            bws_ask.append(f)
        elif f.get("amir_said") != "marg_right":
            add(_try(_mark_job, cx, f))
    for i in getattr(S, "s750", None) or []:
        add(Job("sum:%s|%s" % (i["dealer"], i["no"]), "यह bill Marg में डालिए", [(_who_bill(i["name"], i["no"], i.get("date")), rs(i["amount_p"]))],
                (("done", "डाल दिया"),), "Bill on the dealer's summary, not in Marg: %s %s" % (i["name"], i["no"])))
    for r in getattr(S, "s740", None) or []:
        if r.get("stage") in AD.S740_DO:
            add(_try(_return_job, r))
    for j in (S.jobs or {}).get("jobs") or []:
        add(_try(_one_time, cx, j))
    if S.rates:
        add(Job("rates", "इनका rate Marg में डालिए", [(esc(x.get("item")), esc(x.get("rate_t") or x.get("rate") or "")) for x in S.rates[:20]],
                (("done", "डाल दिए"),), "Selling rates to put in Marg: %d" % len(S.rates)))
    for r in S.expiry or []:
        if r[0] == "expired":
            li = [re.sub(r"<[^>]+>", "", x).replace("&middot;", "·") for x in re.findall(r"<li>(.*?)</li>", r[1])]
            li = [[html.unescape(y).strip() for y in x.split("·")] for x in li]
            add(Job("expired", "ये expiry batch STOCK ISSUE में डालिए", [("%s<br><span class=mono>%s</span>" % (esc(x[0]), esc(x[1])), esc(x[-1])) for x in li],
                    (("done", "बना दिया"),), "Expired batches to write off: %d" % len(li), proof="batch"))
    # 6 . the stock vouchers
    M = None
    try:
        own = sp is None
        sp = sp or AV.spine()
        M = AV.model(cx, sp, day)
        v = AV.next_voucher(M)
        if own:
            sp.close()
        if v:
            kind, lines = v
            k = "vch:" + kind
            t = T.get(k)
            j = Job(k, "STOCK %s voucher बनाइए" % kind, [("%s<br><span class=mono>%s</span>" % (esc(l["item"]), esc(("Batch " + l["batch"]) if l["batch"] else "बिना batch")),
                                                          esc(AV.qty(l["units"], l["pack"]))) for l in lines],
                    (("done", "Voucher बना दिया"),), "STOCK %s voucher: %s" % (kind, ", ".join("%s %s" % (l["item"], AV.qty(l["units"], l["pack"])) for l in lines)))
            j.lines = lines
            (late if (t and t["said"] == "later" and t["day"] == day) else out).append(j)
    except Exception as e:                                      # noqa: BLE001 -- the page stands; no voucher is shown on a figure that cannot be read
        print("amir_page: the vouchers could not be worked out: %s" % str(e)[:200], file=sys.stderr)
    # 7 . the month's payments
    for m, a, d in getattr(S, "s1733", None) or []:
        lk = "".join("<a class=s target=_blank rel=noopener href='/finance/amir/pack/%s/%s'>%s</a>" % (m, w, n)
                     for w, n in (("neft", "NEFT sheet"), ("yes", "Bank statement")) if w != "neft" or (S.neft_ok or {}).get(m))
        add(Job("pay:" + m, "%s के payment Marg में डालिए" % MONTHS[int(m[5:7]) - 1], [("हर dealer का payment अलग डालिए", ""), ("तारीख", nb(esc(dm(d)))), ("सब मिलाकर", nb(rs(a))), (lk, "")],
                (("done", "डाल दिए"),), "Enter %s's supplier payments in Marg (%s)" % (MONTHS[int(m[5:7]) - 1], rs(a))))
    # 8 . the reports, once every entry is done
    R = _reports(cx, S, day, T, t2, bws_ask, now_ts)
    if not out and R["need"]:
        out.append(R["job"])
    return out, late, dict(R, M=M)


def _scan_asks(cx):
    """scan_ask's two lists, read once: the scans he is asked about, and those he said he will enter."""
    try:
        import scan_ask                                        # noqa: PLC0415
        v = scan_ask.view(cx, for_amir=True)
        return v["asked"], v["enter"]
    except Exception as e:                                      # noqa: BLE001
        print("amir_page: the scan questions could not be read: %s" % str(e)[:160], file=sys.stderr)
        return [], []


def _try(f, *a):
    """One card that cannot be drawn never takes the page down: it is said in the log and left out."""
    try:
        return f(*a)
    except Exception as e:                                      # noqa: BLE001
        print("amir_page %s: %s" % (getattr(f, "__name__", "?"), str(e)[:200]), file=sys.stderr)
        return None


def _ask_job(c):
    """scan_ask's question: is this scan the Marg bill it looks like?"""
    best = next((x for x in c["cands"] if x["best"]), None)
    rows = [(_who_bill(c["supplier"], c.get("bill_no"), c["paper_date"] or c["base"]), _open_scan(c["scan"]))]
    en = "A scanned bill not found in Marg: %s" % c["supplier"]
    if best is None:
        return Job("ask:%d" % c["scan"], "यह bill Marg में डालिए", rows, (("enter:0", "डाल दिया"), ("notbill:0", "यह purchase bill नहीं है")), en)
    b = best["bill"]
    rows.append(("Marg में<br><b>Bill %s · %s</b>" % (esc(b["bill_no"]), esc(dm(b["bill_date"]))), rs(b["amount_p"])))
    return Job("ask:%d" % c["scan"], "क्या यह वही bill है?", rows, (("same:%d" % int(b["id"]), "हाँ, वही है"), ("enter:0", "नहीं, अलग है")), en)


def _return_job(r):
    """A purchase return that is his to key (scan_register S740 / S1017)."""
    sl = r.get("slip") or {}
    if r["stage"] in ("do_revised", "do_full", "do_amount"):
        rows = [(_who_bill(r["supplier"], r.get("bill_no"), r.get("date")), _open_scan(r.get("scan"))), (esc(dev(r.get("hi"))), "")]
    else:
        rows = [(_who_bill(r["supplier"], sl.get("rno") or r.get("bill_no") or "", sl.get("picked") or r.get("date")), rs(r["amount_p"]))]
        rows += [(esc(l["item"]), "%d %s" % (int(l["qty"]), esc(l["unit"]))) for l in (sl.get("lines") or [])[:20]] or [(esc(r.get("item") or ""), "")]
    title = {"do_revised": "Marg में bill की रकम बदलिए", "do_full": "Marg में bill पूरा कीजिए",
             "do_amount": "Purchase return ठीक कीजिए"}.get(r["stage"], "Purchase return बनाइए")
    return Job("ret:%s:%s" % (r["key"], r["stage"]), title, rows, (("done", "कर दिया"),), "%s: %s" % (r["supplier"], r.get("en") or "return"))


def _fix_job(cx, S, f):
    """A bill of Marg against its paper (scan_register.s738_fixes)."""
    kind, bid = f["kind"], int(f["bill_id"])
    if kind == "more" and bid not in (getattr(S, "s740_no", None) or set()):
        return None                                             # reception is asked whether goods went back on the bill: not his yet
    rows = [(_who_bill(f["supplier"], (f.get("numbers") or [f["bill_no"]])[0], f["date"]), _open_scan(f.get("scan")))]
    if kind == "number":
        rows.append(("Bill number", "%s कीजिए" % esc(f.get("paper_no"))))
    elif kind == "double":
        rows += [("दो बार है: %s" % esc(", ".join(f.get("numbers") or [])), "एक हटाइए")]
    else:
        lines = [(esc(a), esc(b)) for x in str(f.get("s1436_why") or "").split(". ") for a, b in _parts(x)]
        lines = lines or [(esc(i.get("name")), "%s जोड़िए" % esc(i.get("qty") if i.get("qty") not in (None, "") else "")) for i in f.get("items") or []]
        rows += lines or [("Bill की रकम", "%s कीजिए" % rs(f["paper_p"]))]
    return Job("fix:%d:%s" % (bid, kind), "Marg में bill ठीक कीजिए", rows, en="Correct in Marg: %s bill %s" % (f["supplier"], f["bill_no"]),
               proof=str(f.get("date") or "")[:7])


def _mark_job(cx, f):
    """Reception's mark on the month's bill-wise list (purchase_statement)."""
    k, m = f["kind"], str(f.get("month") or "")
    head = "%s का bill ठीक कीजिए" % MONTHS[int(m[5:7]) - 1] if m else "Marg में bill ठीक कीजिए"
    if k == "extra":
        head = "%s का यह bill Marg में डालिए" % MONTHS[int(m[5:7]) - 1] if m else "यह bill Marg में डालिए"
    r = cx.execute("SELECT bill_id FROM bws_mark WHERE id=?", (int(f["id"]),)).fetchone()
    rows = [("<b>%s</b><br><span class=m>%s</span>" % (esc(str(f["supplier"]).upper()), esc(" · ".join(x for x in ("Bill %s" % f["bill_no"], f.get("date") or "") if x))),
             _open_scan(_bill_ref(cx, r[0] if r else None)))]
    what = {"amount": "Bill की रकम", "bill_no": "Bill number", "date": "तारीख", "dealer": "Dealer"}.get(k)
    if what:
        rows.append((what, ("₹" if k == "amount" else "") + "%s कीजिए" % esc(f["paper"])))
    elif f.get("amount"):
        rows.append(("रकम", "₹" + esc(f["amount"])))
    return Job("mark:%d" % int(f["id"]), head, rows, (("done", "डाल दिया" if k == "extra" else "ठीक कर दिया"), ("right", "Marg सही है")),
               "%s bill %s: %s" % (f["supplier"], f["bill_no"], f.get("kind_en") or k), proof=m)


def _one_time(cx, j):
    """The one-time jobs (amir_job).  The owner's write-offs are amir_vouchers' alone."""
    key, kind = str(j.get("key") or ""), j["kind"]
    if key.startswith(AV.WO):
        return None
    jk = "job:%d" % int(j["id"])
    if kind == "ask":
        codes = [c for c in str(j.get("sub_hi") or "").split(",") if c in AD.S814_ANS]
        return Job(jk, "जवाब दीजिए", [(esc(x), "") for x in str(j.get("text_hi") or j["subject"]).split("\n")],
                   [("ans:" + c, dev(AD.S814_ANS[c])) for c in (codes or ["printed"])], "A question on his page: %s" % j["subject"])
    if kind == "vendor_bill":
        b = j.get("bill")
        return Job(jk, "यह bill reception से scan कराइए", [(_who_bill(j["subject"], b[0] if b else "", b[1] if b else ""), "")],
                   (("scan", "Scan हो गया"), ("nf", "Bill नहीं मिला")), "Have a bill of %s scanned" % j["subject"])
    if kind == "category":
        return Job("cat", "Category Marg में %s कीजिए" % esc(j.get("label") or "ठीक"), [(esc(j["subject"]), "")], (("done", "कर दिया"),),
                   "Category in Marg: %s" % j["subject"])
    m = re.match(r"^(.*?) bill (\S+) — (.*?)\. Marg ki entry theek kijiye\.$", str(j.get("text_hi") or ""), re.S)
    if m:
        b = re.match(r"^S781:\w+:b(\d+):", key)
        rows = [(_who_bill(re.sub(r"\s{2,}.*", "", m.group(1)), m.group(2)), _open_scan(_bill_ref(cx, b.group(1) if b else None)))]
        parts = _parts(m.group(3))
        if not parts:
            return None                                         # nothing but an unclear scan: the owner's, not his
        return Job(jk, "Marg में bill ठीक कीजिए", rows + [(esc(a), esc(c)) for a, c in parts], en="Correct in Marg: %s bill %s" % (m.group(1).strip(), m.group(2)))
    txt = str(j.get("text_hi") or j["subject"])
    m = re.match(r"^(.*?) — Marg mein STOCK (ISSUE|RECEIVE) kijiye: (.*)$", txt)
    if m:
        return Job(jk, "STOCK %s voucher बनाइए" % m.group(2), [(esc(m.group(1)), esc(dev(m.group(3))))], (("done", "Voucher बना दिया"),), txt)
    return Job(jk, "Marg में यह काम कीजिए", [(esc(dev(txt)), "")], (("done", "कर दिया"),), txt)


def _reports(cx, S, day, T, t2, bws_ask, now_ts):
    """What must be exported now: dict(need, job, rows=[(label, state)], waiting).  A report counts when it reached the server after the entry it
    has to answer for: ok . wait . bad . todo."""
    first = day[:8] + "01"
    did = [t["at"] for k, t in T.items() if t["said"] == "done" and t["day"] == day and k.split(":")[0] in ("fix", "mark", "sum", "ret", "job", "ask", "gone")]
    base = max([t2 or ""] + did)
    t3 = AD._norm_ts((S.ticks.get(3) or {}).get("done_at") or "") if S.ticks.get(3) else ""
    said = bool(t3)
    mins = (datetime.strptime(now_ts, "%Y-%m-%d %H:%M:%S") - datetime.strptime(t3, "%Y-%m-%d %H:%M:%S")).total_seconds() / 60 if t3 else 999
    rows = []

    def state(got, since, bad=False):
        if got and got > (since or ""):
            return "ok"
        if bad and said:
            return "bad"
        return ("wait" if mins < GRACE_MIN else "bad") if (said and t3 > (since or "")) else "todo"
    # last month's pair: a reason the month's own check names, or a correction of that month
    months = {}
    for p in getattr(S, "s864", None) or []:
        months[p["month"]] = (p["first"], p["last"], [k for k, _l in p["kinds"]])
    for f in bws_ask:
        m = f["month"]
        months.setdefault(m, (m + "-01", _last(m), ["BILLWISE"]))
    for k, t in T.items():
        if k.startswith("mark:") and t["said"] == "done":
            r = cx.execute("SELECT month, state FROM bws_mark WHERE id=?", (int(k[5:]),)).fetchone()
            if r and r[1] == "open" and r[0] < day[:7] and not _month_export(cx, "BILLWISE", r[0] + "-01", _last(r[0])) > t["at"]:
                months.setdefault(r[0], (r[0] + "-01", _last(r[0]), ["ITEMWISE", "BILLWISE"]))
    pf, pl = _before(day)
    was_open = _month_open(cx, S, day)
    if was_open:                                                # last month's pair first: its last bills, entered in this one
        months[pf[:7]] = (pf, pl, list(PAIR))
    for m in sorted(months):
        f, l, kinds = months[m]
        if m == pf[:7] and was_open:
            rows += [dict(kind=k, label=PAIR[k], first=f, last=l, st=state(_month_export(cx, k, f, l), base or (day + " 00:00:00"))) for k in kinds]
            continue
        since = max([t["at"] for k, t in T.items() if k.startswith("mark:") and t["said"] == "done"] or [""])
        for k in kinds:
            rows.append(dict(kind=k, label=PAIR[k], first=f, last=l, st=state(_month_export(cx, k, f, l), since or (t3 and "") or day)))
    # this month's pair, every visit
    for e in (S.exports or []) if _month_begun(cx, S, day) else []:
        k = e["kind"]
        got = _month_export(cx, k, first, day)
        rows.append(dict(kind=k, label=PAIR[k], first=first, last=day, st=state(got, base or (day + " 00:00:00"), e.get("state") == "bad" and not e.get("have"))))
    ex = T.get("expired") or {}
    vt = max(AV.tapped_today(cx, day) or "", ex["at"] if ex.get("said") == "done" and ex.get("day") == day else "")      # any voucher keyed today
    if vt:
        r = cx.execute("SELECT MAX(substr(replace(received_at,'T',' '),1,19)) FROM mi_file WHERE type='BATCH_STOCK' AND verdict='VERIFIED'").fetchone()
        bad = (S.batchstock or {}).get("state") == "bad"
        rows.append(dict(kind="BATCH", label="Batch Stock", first="", last="", st=("bad" if bad and said else state(str(r[0] or ""), vt))))
    need = [r for r in rows if r["st"] != "ok"]
    waiting = bool(need) and all(r["st"] == "wait" for r in need)
    again = any(r["st"] == "bad" for r in need)
    ask = [r for r in need if r["st"] in ("todo", "bad")] or need

    def period(r):
        return "WHOLE" if r["kind"] == "BATCH" else nb("FROM " + esc(dm(r["first"]))) + "<br>" + nb("TO " + esc(dm(r["last"])))
    title = ("यह report" if len(ask) == 1 else "ये %d report" % len(ask)) + (" फिर निकालिए" if again else " निकालिए")
    job = Job("reports", title, [("%d. %s" % (i + 1, esc(r["label"])), period(r)) for i, r in enumerate(ask)], (("done", "निकाल दीं" if len(ask) > 1 else "निकाल दी"),),
              "Reports to export: %s" % ", ".join("%s %s" % (r["label"], ("%s to %s" % (dm(r["first"]), dm(r["last"]))) if r["first"] else "whole store") for r in ask))
    return dict(need=bool(need), rows=rows, waiting=waiting, job=job)


def _last(m):
    return ((datetime.strptime(m + "-01", "%Y-%m-%d") + timedelta(days=32)).replace(day=1) - timedelta(days=1)).strftime("%Y-%m-%d")


# ------------------------------------------------------------------------------------------------ the screen
CSS = """
*{box-sizing:border-box}body{margin:0;background:#f3f5f7;color:#14181c;font:18px/1.5 system-ui,'Noto Sans Devanagari',sans-serif}
main{max-width:560px;margin:0 auto;padding:14px 12px 40px}.top{display:flex;justify-content:space-between;color:#5b646d;font-size:15px;margin:0 2px 8px}
.top a{color:#5b646d;text-decoration:none;padding:10px 0 10px 16px;margin:-6px 0}.c{background:#fff;border:1px solid #dde2e7;border-radius:14px;padding:16px}
h1{font-size:23px;line-height:1.35;margin:0 0 10px}table{width:100%;border-collapse:collapse}td{padding:12px 0;border-top:1px solid #e8ecef;vertical-align:top}
tr:first-child td{border-top:0}td.r{text-align:right;font-weight:700;padding-left:12px}.m{color:#5b646d;font-size:15px}.mono{font-family:ui-monospace,Menlo,Consolas,monospace;font-size:17px}
.nw{background:#fff4d6;border-left:4px solid #b7791f;padding:6px 10px;margin:8px 0 0;font-size:16px;font-weight:600}
button,.s{font:inherit;border-radius:12px;border:1px solid #b9c2ca;background:#fff;color:#14181c;cursor:pointer;text-decoration:none}
button.b{display:block;width:100%;min-height:54px;margin-top:10px;font-size:19px}button.p{background:#0b5cad;border-color:#0b5cad;color:#fff;font-weight:700;margin-top:16px}
button.q{border:0;background:none;color:#5b646d;font-size:16px;min-height:44px;margin-top:4px}.s{display:inline-block;padding:10px 12px;min-height:44px;font-size:15px;font-weight:500;margin:0 0 6px 6px;white-space:nowrap}
.n{white-space:nowrap}.ok{color:#157347}a:focus-visible,button:focus-visible{outline:3px solid #7fb2e5;outline-offset:2px}
"""


def _shell(n, body, day, refresh=0):
    return ("<!doctype html><html lang=hi><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>%s<title>Amir का काम</title>"
            "<style>%s</style><main><div class=top><span>%s</span><span>%s</span><a href='/portal'>Home</a></div>%s</main>"
            "<script>addEventListener('submit',function(e){setTimeout(function(){e.target.querySelectorAll('button').forEach(function(b){b.disabled=true})},0)})</script></html>"
            % (("<meta http-equiv=refresh content='%d'>" % refresh) if refresh else "", CSS, esc(n), esc(dm(day)), body))


def screen(J, late, R, day, done_n):
    if J and J[0].key == "reports" and R.get("waiting"):
        mark = {"ok": "<span class=ok>✓</span>", "wait": "…"}
        rows = "".join("<tr><td>%s</td><td class=r>%s</td></tr>" % (esc(r["label"]), mark.get(r["st"], "…")) for r in R["rows"])
        return _shell("काम %d / %d" % (done_n + 1, done_n + 1), "<div class=c><h1>Report आ रही हैं, रुकिए</h1><table>%s</table></div>" % rows, day, 20)
    if not J:
        more = ("<form method=post action='/finance/amir/job'><button class='b q' name=v value=again>बचे हुए काम देखिए (%d)</button></form>" % len(late)) if late else ""
        return _shell("", "<div class=c><h1 class=ok>आज का काम पूरा ✓</h1></div>%s" % more, day)
    j = J[0]
    total = done_n + len(J) + (1 if (j.key != "reports" and R.get("need")) else 0)
    M = R.get("M") or {}
    if any(x.key == "vch:RECEIVE" for x in J) and (M.get("issue") or any(l["ref"] not in ("", "[]") for l in M.get("receive") or [])):
        total += 1                                              # the ISSUE that follows the RECEIVE
    rows = "".join("<tr><td>%s</td><td class=r>%s</td></tr>" % (a, b) for a, b in j.rows)
    btn = "".join("<button class='b%s' name=v value='%s'>%s</button>" % ("" if i else " p", esc(v), esc(l)) for i, (v, l) in enumerate(j.buttons))
    if j.later:
        btn += "<button class='b q' name=v value=later>अभी नहीं हुआ</button>"
    return _shell("काम %d / %d" % (done_n + 1, total) if j.key != "punch" else "",
                  "<form method=post action='/finance/amir/job'><input type=hidden name=key value='%s'><div class=c><h1>%s</h1>%s%s</div></form>"
                  % (esc(j.key), j.title, ("<table>%s</table>" % rows) if rows else "", btn), day)


# ------------------------------------------------------------------------------------------------ the tap
def apply(cx, S, day, who, key, v, sp=None):
    """One tap on the job on his screen.  A job no longer first, or a value it does not offer, changes nothing."""
    ensure(cx)
    J, _late, R = jobs(cx, S, day, sp)
    j = next((x for x in J if x.key == key), None)
    if j is None:
        return False
    if v == "later":
        return j.later and _said(cx, day, who, key, "later")
    if key == "bills" and v.startswith("in:") and v[3:].isdigit():
        SG = AD._s1254_sg()
        return bool(SG and SG.said(cx, int(v[3:]), who))
    if v not in [b[0] for b in j.buttons]:
        return False
    kind, _, ref = key.partition(":")
    if kind == "punch":
        AD.tick(cx, S, 1, who, {"yes": "punched", "remote": "remote"}[v])
    elif kind == "bills":
        AD.tick(cx, S, 2, who, None)
        _said(cx, day, who, key, "done")
    elif kind == "reports":
        if not S.ticks.get(2):
            AD.tick(cx, S, 2, who, "bills_later" if any(x.key == "bills" for x in _late) else "no_bills")   # the day's own gate reads this row
        AD.tick(cx, S, 3, who, "export")
    elif kind == "vch":
        AV.tap(cx, who, ref, j.lines, (R.get("M") or {}).get("printed", ""))
        _said(cx, day, who, key + ":" + AD._stamp(), "done")
    elif kind == "gone":
        AD._s1254_sg().answer(cx, int(ref), v, who)
    elif kind == "ask":
        import scan_ask                                        # noqa: PLC0415
        cx.commit()
        scan_ask.amir_tap(cx, who, "sna:%s:%s" % (ref, v))
    elif kind == "mark" and v == "right":
        import purchase_statement as PS                        # noqa: PLC0415
        m = cx.execute("SELECT month FROM bws_mark WHERE id=?", (int(ref),)).fetchone()
        cx.commit()
        PS.act(cx, "amir", who, dict(month=m[0], mark_id=ref, action="marg_right"))
    elif kind == "reg":
        AD._s494_tap(cx, who, "s1256reg:" + ref)
    elif kind == "pay":
        cx.execute(AD.S1733_DDL)
        cx.execute("INSERT OR IGNORE INTO amir_marg_pay (month, done_at, done_by) VALUES (?,?,?)", (ref, datetime.now(AD.IST).replace(tzinfo=None, microsecond=0).isoformat(), who))
    elif kind == "cat":
        AD._s494_tap(cx, who, "cat")
    elif kind == "job":
        AD._s494_tap(cx, who, ("ask:%s:%s" % (ref, v[4:])) if v.startswith("ans:") else ("%s:%s" % (v if v in ("scan", "nf") else "tap", ref)))
        _said(cx, day, who, key, "done")
    else:                                                       # fix . mark . sum . ret . rates . expired: Marg's next export answers
        _said(cx, day, who, key, "done")
    AD._audit(cx, who, "amir_one_job", key, {"v": v, "kit": KIT})
    return True


def _said(cx, day, who, key, said):
    cx.execute("INSERT INTO amir_job_tap (at, day, by_user, key, said) VALUES (?,?,?,?,?)", (AD._stamp()[:19].replace("T", " "), day, who, key, said))
    return True


def finish(cx, S, day, who, late):
    """Nothing left: the day's rows are written once, as his old steps wrote them (6: his Marg work; 7: the close; the bills Marg and the paper
    agree on answered by the system)."""
    if S.closed is not None or not S.done.get(3):
        return False
    wrong = {int(f["bill_id"]) for f in getattr(S, "s738", None) or []}
    if getattr(S, "s738_ok", False):
        for b in list(S.bills["today"]) + list(S.bills["carry"]):
            if int(b["id"]) not in wrong and _bill_ref(cx, b["id"]):
                cx.execute("INSERT INTO amir_bill_answer (bill_id, supplier_norm, bill_no, bill_date, day, reason, by_user, at, note, replaces) "
                           "VALUES (?,?,?,?,?,'ok','system',?,'the paper and Marg agree',NULL)", (b["id"], b["supplier_norm"], b["bill_no"], b["bill_date"], day, AD._stamp()))
    if not late and 6 not in S.ticks:
        AD.tick(cx, S, 6, who, "one_job")
    now = AD._stamp()
    cur = cx.execute("INSERT INTO amir_step_log (day, step, done_at, by_user, note, replaces) VALUES (?,7,?,?,'close',NULL)", (day, now, who))
    AD._audit(cx, who, "amir_day_close", day, {"row": cur.lastrowid, "kit": KIT, "left": [j.en for j in late]})
    return True


# ------------------------------------------------------------------------------------------------ the routes (called by amir_day)
def home(cx, day, user):
    ensure(cx)
    S = AD.state(cx, day, user, light=True)
    AD.settle(cx, S)
    his = str(user or "").lower() == "amir"
    if not his:
        return preview(cx, S, day)
    J, late, R = jobs(cx, S, day)
    if not J and his and finish(cx, S, day, user, late):
        cx.commit()
    n = cx.execute("SELECT COUNT(DISTINCT key) FROM amir_job_tap WHERE day=? AND said='done'", (day,)).fetchone()[0] + (1 if 1 in S.ticks else 0)
    n += cx.execute("SELECT COUNT(*) FROM amir_marg_pay WHERE substr(done_at,1,10)=?", (day,)).fetchone()[0] if AD._table_exists(cx, "amir_marg_pay") else 0
    return screen(J, late, R, day, int(n))


def preview(cx, S, day):
    """The owner's look at today's page: every job in turn, nothing written."""
    punch = [] if 1 in S.ticks else jobs(cx, S, day)[0]
    S.ticks.setdefault(1, dict(done_at=AD._stamp(), note="punched"))
    J, late, R = jobs(cx, S, day)
    L = punch + J + ([R["job"]] if R.get("need") and not any(j.key == "reports" for j in J) else [])
    try:
        n = max(0, int(request.args.get("n") or 0))
    except ValueError:
        n = 0
    if n >= len(L):
        h = screen([], [], {}, day, 0)
    else:
        h = re.sub(r"काम \d+ / \d+", "काम %d / %d" % (n + 1, len(L)), screen([L[n]], [], dict(R, waiting=False), day, n), count=1)
    h = re.sub(r"<form method=post action='/finance/amir/job'>", "<form method=get action='/finance/amir'><input type=hidden name=n value=%d>" % (n + 1), h)
    h = re.sub(r"<input type=hidden name=key value='[^']*'>", "", h)
    return h.replace("<main>", "<main><p style='background:#fff4d6;border-radius:10px;padding:8px 12px;margin:0 0 10px;font-size:15px'>"
                     "Your look at Amir's page. Nothing you tap here is saved. <a href='/finance/amir/day'>His day</a></p>", 1)


def tap(cx, day, user):
    ensure(cx)
    f = request.form
    if f.get("v") == "again":
        cx.execute("DELETE FROM amir_job_tap WHERE day=? AND said='later'", (day,))
    else:
        apply(cx, AD.state(cx, day, user, light=True), day, user, f.get("key") or "", f.get("v") or "")
    cx.commit()
    return redirect("/finance/amir", code=303)


def visit_items(cx, day, S):
    """For the owner's visit report: [(key, text)] of what is still open for Amir."""
    J, late, _R = jobs(cx, S, day)
    return [(j.key, j.en) for j in J + late]


def owner_card(cx):
    """The owner's day page: the door to the AnyDesk log (S1761), and what is NOT shown to Amir, and why."""
    return "<div class=card id=s1761><a href='/finance/anydesk'>AnyDesk log of the medical PC</a></div>" + _held_card(cx)


def _held_card(cx):
    try:
        sp = AV.spine()
        M = AV.model(cx, sp)
        sp.close()
    except Exception:                                           # noqa: BLE001
        return ""
    if not M["held"]:
        return ""
    who = {"count": "Darpan counts it", "bill": "waits for Amir's bill entry", "owner": "waits for you: Stock check", "nostock": "settles with its next bill",
           "marg": "waits for Marg's figures", "settled": "closes by itself"}
    rows = "".join("<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>" % (esc(h["item"]), esc(AV.qty(h["units"], h["pack"])), esc(h["en"]), esc(who.get(h["code"], "")))
                   for h in M["held"])
    return ("<div class=card id=s1758held><h2>Stock vouchers not shown to Amir &middot; %d</h2><div class=tscroll><table><tr><th>medicine</th><th>strips:tabs</th>"
            "<th>why</th><th>next</th></tr>%s</table></div></div>" % (len(M["held"]), rows))

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""amir_page.py -- S1758_AMIR_ONE_JOB (Sanjeevni session 830, 31-Dec-2026; D1776, D1777): AMIR'S PAGE, WRITTEN FOR A SIMPLE WORKER.

A bar of seven steps stands on top of every screen -- Punch . Bill . सुधार . Voucher . Payment . Report . बंद -- and he may tap any of them at any time
(his word 1-Jan 05:31, D1789).  Below it ONE job, one instruction, a small table with only what he types into Marg, one main button; "अभी नहीं हुआ" puts it
off: it stays in its step, marked yellow.  Left alone, the page leads him through the steps in the order of his D737 rule: every entry before the export.
बंद lists what is left and what is done, and closes the day with or without the rest; the owner's visit report names what was left.
WHERE THE FACTS COME FROM: amir_day.state() (read once, light: no stage, no watch), amir_vouchers.model().  This file decides only what is
shown and when.  A job he has done is gone until Marg can answer (the export after his tap); if Marg does not show it, the same job is back with
today's figure.
WRITES: amir_step_log (punch, bills, export, close -- the same rows as before, so every duty, gate and report keeps its meaning), amir_job_tap
(done / later, one row a tap), and the existing doors of each kind (bill marks, payments, register, vouchers, questions).
Off: /root/finance/_off/AMIR_ONE_OFF or ALL_OFF -- the seven-step pages exactly as before.  Words: Hindi in Devanagari; medicines, dealers,
batches, numbers and Marg's own words in English.
"""
import html
import json
import os
import re
import sqlite3
import sys
import urllib.parse
from datetime import datetime, timedelta

from flask import Response, jsonify, redirect, request

import amir_day as AD
import amir_how as AH
import amir_punch as AP
import amir_vouchers as AV

KIT = "S1785_AMIR_PUNCH_BANNER"
VERSION = "2.0"
GRACE_MIN = 12                                                  # a report saved in Marg reaches the server within this
DDL = ("CREATE TABLE IF NOT EXISTS amir_job_tap (id INTEGER PRIMARY KEY, at TEXT NOT NULL, day TEXT NOT NULL, by_user TEXT, key TEXT NOT NULL, "
       "said TEXT NOT NULL, detail TEXT)")
DDL_NO = "CREATE TABLE IF NOT EXISTS amir_marg_no (ref TEXT PRIMARY KEY, no TEXT NOT NULL, at TEXT NOT NULL, by_user TEXT)"   # his typing: n<scan> . b<bill> (D1790)
REPS = (("BATCH", "BATCH_STOCK", "Batch Stock"), ("SALT", "SALT_WISE_ITEM_LIST", "Salt-wise list"), ("CATEGORY", "CATEGORY_WISE_ITEM_LIST", "Category-wise list"))   # D772, D1791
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
    cx.execute(DDL_NO)


STEPS = ("Punch", "Bill", "सुधार", "Voucher", "Payment", "Report", "बंद")
STEP_OF = {"punch": 0, "bills": 1, "reg": 1, "ask": 1, "sum": 1, "gone": 1, "expired": 3, "vch": 3, "pay": 4, "reports": 5, "rep": 5}      # every other job: सुधार
NAMES = {"punch": "Punch", "bills": "%d bill Marg में डालना", "reg": "%d bill के number register में", "rates": "%d item के rate", "expired": "Expiry batch का voucher",
         "reports": "%d report", "cat": "Category ठीक करना"}


class Job(object):
    """key . title (hi) . rows [(left html, right html)] . buttons [(value, label)] (the first is the main one) . en (the owner's words)"""
    def __init__(self, key, title, rows=(), buttons=(("done", "ठीक कर दिया"),), en="", proof="", later=True, note=""):
        self.key, self.title, self.rows, self.buttons, self.en, self.proof = key, title, list(rows), list(buttons), en, proof
        self.later, self.note, self.count = later, note, 0
        self.more, self.wait, self.bills = "", False, []
        self.step = STEP_OF.get(key.split(":")[0], 2)

    @property
    def name(self):
        """The job in the list of बंद, a few words."""
        k, n = self.key.split(":")[0], self.count or len(self.rows)
        if k in NAMES:
            return NAMES[k] % n if "%d" in NAMES[k] else NAMES[k]
        if k == "rep":
            return "%s report" % {a: c for a, _b, c in REPS}[self.key[4:]]
        if k == "vch":
            return "STOCK %s voucher" % self.key[4:]
        if k == "pay":
            return "%s के payment" % MONTHS[int(self.key[9:11]) - 1]
        t = self.rows[0][0] if self.rows else ""
        who, no = re.search(r"<b>(.*?)</b>", t), re.search(r"Bill ([^<· ]+)", t)
        what = {"ret": "Purchase return", "ask": "Bill का सवाल", "gone": "Bill देखना", "sum": "Bill डालना"}.get(k, "Bill ठीक करना")
        if who is None:
            return html.unescape(re.sub(r"<[^>]+>", " ", t))[:60] or html.unescape(self.title)
        return "%s: %s%s" % (what, html.unescape(who.group(1)).title(), (" " + html.unescape(no.group(1))) if no and k != "ret" else "")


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
        out.append(_punch_job())
    # 2 . the purchase bills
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
        n, remote = len(bills), AD._s1256_remote_today(S)          # from home he cannot write Marg's number in the paper register: he keeps it here
        rows = []
        for b in bills:
            new = "".join("<div class=nw>%s<br>%s</div>" % (esc(f.get("item")), esc(dev(f.get("hi")))) for f in b["new"])
            right = _open_scan(b["id"])
            if back:
                right += "<button class=s name=v value='in:%d'>पहले से है</button>" % int(b["id"])
            if remote:
                right += "<input class=num name='mn:%d' value='%s' maxlength=12 inputmode=numeric autocomplete=off placeholder='Marg number' aria-label='Marg number' onkeydown='if(event.keyCode==13){event.preventDefault();this.blur()}'>" % (
                    int(b["id"]), esc(_marg_no(cx, "n%d" % int(b["id"]))))
            rows.append((_who_bill(b["sup"], b["no"] if back else "", b["date"]) + new, right))
        j = Job("bills", (("यह bill Marg में नहीं मिला, डालिए" if n == 1 else "ये %d bill Marg में नहीं मिले, डालिए" % n) if back else
                          "यह bill Marg में डालिए" if n == 1 else "ये %d bill Marg में डालिए" % n), rows,
                (("done", "Bill डाल दिया" if n == 1 else "सब bill डाल दिए"),), "Purchase bills to enter in Marg: %d (%s)"
                % (n, ", ".join(str(b["sup"] or "") for b in bills[:3]) + (", …" if n > 3 else "")),
                note="Bill save होने पर Marg जो number दे, वह यहाँ लिखिए।" if remote else "")
        if n > 1:
            j.more = "<a class=s href='/finance/amir?zip=1'>सब bill एक साथ लीजिए (zip)</a>"
        (late if (k2.get("said") == "later" and k2.get("day") == day and not late_scan) else out).append(j)
    # 3 . the register, on a desk day: the bills he entered by AnyDesk, one screen for each of those days, whether or not he had said so
    if 1 in S.ticks and not AD._s1256_remote_today(S):
        for d, B, been in _anydesk_bills(cx, day):
            add(_register_job(cx, d, B, been))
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
            j = _voucher(*v)
            t = T.get(j.key)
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
    ex = T.get("expired") or {}
    vt = max(AV.tapped_today(cx, day) or "", ex["at"] if ex.get("said") == "done" and ex.get("day") == day else "")      # any voucher keyed today
    for j in _reps(cx, day, T, now_ts, vt) if 1 in S.ticks else []:
        (late if j.off else out).append(j)
    return out, late, dict(R, M=M)


def _voucher(kind, lines):
    j = Job("vch:" + kind, "STOCK %s voucher बनाइए" % kind, [("%s<br><span class=mono>%s</span>" % (esc(l["item"]), esc(("Batch " + l["batch"]) if l["batch"] else "बिना batch")),
                                                              esc(AV.qty(l["units"], l["pack"]))) for l in lines],
            (("done", "Voucher बना दिया"),), "STOCK %s voucher: %s" % (kind, ", ".join("%s %s" % (l["item"], AV.qty(l["units"], l["pack"])) for l in lines)))
    j.lines = lines
    return j


def _anydesk_bills(cx, day):
    """[(AnyDesk day, [bill], been)], the newest day first: the bills of Marg that came in through a visit of Amir's computer by AnyDesk and are not
    yet answered in the paper register.  A bill belongs to the visit that began between the last purchase report without it and the last one of the
    day that first carried it; the log of the medical PC says so, not what he tapped (D1791: he often says nothing).  A day he marked AnyDesk
    himself counts also without the log.  been: he has stood at the counter since, so he may have written them already."""
    if AD._s1256_off():
        return []
    cx.execute(AD.S1256_DDL)
    try:
        import anydesk_book as K                                # noqa: PLC0415
        A = [(str(v["from"])[:19].replace("T", " "), str(v["to"] or v["from"])[:19].replace("T", " ")) for v in K.visits(cx)
             if v["in"] and v["name"].strip().lower() == "amir"]
    except Exception as e:                                      # noqa: BLE001 -- without the log: the days he marked himself
        print("amir_page: the AnyDesk log could not be read: %s" % str(e)[:160], file=sys.stderr)
        A = []
    said = set(AD.s1256_remote_days(cx))
    got = sorted({str(r[0])[:19].replace("T", " ") for r in cx.execute("SELECT received_at FROM purchase_export WHERE type='BILLWISE'") if r[0]})
    desk = [str(r[0])[:19].replace("T", " ") for r in cx.execute("SELECT done_at FROM amir_step_log WHERE step=1 AND note='punched' AND day<?", (day,))]
    desk = [t for t in desk if not any(_shift(a, -60) <= t <= _shift(b, 60) for a, b in A)]      # a punch said while he was on AnyDesk is none
    out = {}
    for r in cx.execute("SELECT b.id, b.supplier_norm, b.bill_no, b.bill_date, b.amount_p, b.first_seen_day FROM purchase_bill b WHERE b.first_seen_day>=? "
                        "AND b.id NOT IN (SELECT bill_id FROM s1256_register) AND EXISTS (SELECT 1 FROM purchase_export e WHERE e.superseded_by IS NULL AND "
                        "(e.md5=b.bw_md5 OR e.md5=b.sw_md5)) ORDER BY b.bill_date, b.id", (AD.S1256_FROM,)).fetchall():
        D = str(r[5])[:10]
        lo, hi = max([t for t in got if t[:10] < D] or [""]), max([t for t in got if t[:10] == D] or [D + " 23:59:59"])
        v = [a for a, _b in A if a[:10] >= AD.S1256_FROM and lo < a <= hi]
        d = max(v)[:10] if v else D if D in said else ""
        if d:
            out.setdefault(d, []).append(dict(id=int(r[0]), supplier=r[1] or "", bill_no=r[2] or "", bill_date=r[3] or "", amount_p=r[4] or 0))
    return [(d, out[d], any(t[:10] > d for t in desk)) for d in sorted(out, reverse=True)]


def _shift(t, minutes):
    return str(datetime.strptime(t, "%Y-%m-%d %H:%M:%S") + timedelta(minutes=minutes))


def _register_job(cx, d, B, been):
    """One AnyDesk day's bills, each with a box for Marg's number: he copies it into the paper register and types it here."""
    rows = [("<b>%s</b><br><span class=m>%s</span>" % (esc(str(b["supplier"]).upper()), esc(" · ".join(("Bill " + str(b["bill_no"]), dm(b["bill_date"]), rs(b["amount_p"]))))),
             "<input class=num required name='mb:%d' value='%s' %s>" % (b["id"], esc(_bill_no(cx, b["id"])), BOX)) for b in B]
    n = len(B)
    j = Job("reg:" + d, "%s को आपने AnyDesk से %s bill Marg में %s" % (nb(dm(d)), "यह" if n == 1 else "ये %d" % n, "डाला था" if n == 1 else "डाले थे"), rows,
            (("done", "Register में लिख दिया"),) + ((("old", "Register में पहले ही लिख चुका हूँ"),) if been else ()),
            "Marg numbers of %d bill%s entered by AnyDesk on %s, for the register" % (n, "" if n == 1 else "s", dm(d)),
            note="हर bill का Marg number यहाँ लिखिए और अपने register में भी लिखिए।")
    j.bills = [b["id"] for b in B]
    return j


BOX = "maxlength=12 inputmode=numeric autocomplete=off placeholder='Marg number' aria-label='Marg number' onkeydown='if(event.keyCode==13){event.preventDefault();this.blur()}'"


def _marg_no(cx, ref):
    r = cx.execute("SELECT no FROM amir_marg_no WHERE ref=?", (ref,)).fetchone()
    return str(r[0]) if r else ""


def _bill_no(cx, bill_id):
    "Marg's number of a bill of Marg: typed beside the bill itself, else beside its scan on the day he entered it."
    scan = _bill_ref(cx, bill_id)
    return _marg_no(cx, "b%d" % int(bill_id)) or (_marg_no(cx, "n%d" % scan) if scan else "")


def _keep_numbers(cx, who, form):
    """The Marg numbers he typed, 'mn:<scan>' or 'mb:<bill>': kept with whichever button he taps; an empty box changes nothing."""
    for k, v in form.items():
        m, v = re.match(r"^m([nb]):(\d{1,9})$", k), str(v or "").strip()
        if m and re.match(r"^[A-Za-z0-9/-]{1,12}$", v):
            cx.execute("INSERT INTO amir_marg_no (ref, no, at, by_user) VALUES (?,?,?,?) ON CONFLICT(ref) DO UPDATE SET no=excluded.no, at=excluded.at, by_user=excluded.by_user",
                       (m.group(1) + m.group(2), v, AD._stamp(), who))


def _reps(cx, day, T, now_ts, vt):
    """The reports beside the purchase pair, each on a screen of its own with its steps in Marg, only when one is needed: the Batch Stock after
    any voucher of today; the Batch Stock, the salt-wise and the category-wise list once a month (D772)."""
    out = []
    for kind, typ, name in REPS:
        since = vt if kind == "BATCH" and vt else day[:8] + "01 00:00:00"
        r = cx.execute("SELECT MAX(substr(replace(received_at,'T',' '),1,19)) FROM mi_file WHERE type=? AND verdict='VERIFIED' AND "
                       "(?='' OR COALESCE(NULLIF(date_to,''), date_from, '')>=?)", (typ, "" if since != vt else "x", day)).fetchone()
        if str(r[0] or "") > since:
            continue
        t = T.get("rep:" + kind) or {}
        said = t.get("at") if t.get("said") == "done" and t.get("at", "") > since else ""
        age = (datetime.strptime(now_ts, "%Y-%m-%d %H:%M:%S") - datetime.strptime(said, "%Y-%m-%d %H:%M:%S")).total_seconds() / 60 if said else 0
        j = Job("rep:" + kind, "%s report %sनिकालिए" % (name, "फिर " if said and age >= GRACE_MIN else ""), (), (("done", "निकाल दी"),), "Report to export: " + name,
                note="Marg में ये steps कीजिए:")
        j.more, j.wait, j.off = AH.steps(kind, "", dm(day)), bool(said) and age < GRACE_MIN, t.get("said") == "later" and t.get("day") == day
        out.append(j)
    return out


def _punch_job(said=False):
    return Job("punch", "Biometric punch कीजिए", buttons=(("yes", "Punch हो गया"), ("remote", "AnyDesk से काम कर रहा हूँ")),
               en="No punch on the biometric machine" if said else "Punch", later=False)


def _no_punch(S):
    """D1792: the machine is working and has no punch of his today, and he is not on AnyDesk -- whatever he tapped."""
    if AD._s1256_remote_today(S):
        return False
    now = datetime.strptime(AD._stamp()[:19].replace("T", " "), "%Y-%m-%d %H:%M:%S")
    return AP.judge(now.date(), now)[0] == "missing"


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
    elif kind == "dealer":
        rows.append(("Dealer", "%s कीजिए" % esc(str(f["paper"]).upper())))
    elif kind == "date":
        rows.append(("Bill की तारीख", "%s कीजिए" % esc(dm(f["paper"]))))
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
    need = [r for r in rows if r["st"] != "ok"]
    waiting = bool(need) and all(r["st"] == "wait" for r in need)
    again = any(r["st"] == "bad" for r in need)
    ask = [r for r in need if r["st"] in ("todo", "bad")] or need

    def period(r):
        return nb("FROM " + esc(dm(r["first"]))) + "<br>" + nb("TO " + esc(dm(r["last"])))
    title = ("यह report" if len(ask) == 1 else "ये %d report" % len(ask)) + (" फिर निकालिए" if again else " निकालिए")
    job = Job("reports", title, [("%d. %s<br><a class='s hw' href='%s'>कैसे निकालें</a>" % (i + 1, esc(r["label"]), esc(_url(5) + "&how=%s&f=%s&t=%s" % (r["kind"], r["first"], r["last"]))), period(r)) for i, r in enumerate(ask)], (("done", "निकाल दीं" if len(ask) > 1 else "निकाल दी"),),
              "Reports to export: %s" % ", ".join("%s %s to %s" % (r["label"], dm(r["first"]), dm(r["last"])) for r in ask))
    job.wait = waiting
    return dict(need=bool(need), rows=rows, waiting=waiting, job=job)


def _last(m):
    return ((datetime.strptime(m + "-01", "%Y-%m-%d") + timedelta(days=32)).replace(day=1) - timedelta(days=1)).strftime("%Y-%m-%d")


# ------------------------------------------------------------------------------------------------ the screen
CSS = """
*{box-sizing:border-box}body{margin:0;background:#f3f5f7;color:#14181c;font:18px/1.5 system-ui,'Noto Sans Devanagari',sans-serif}
main{max-width:560px;margin:0 auto;padding:14px 12px 40px}.top{display:flex;justify-content:space-between;color:#5b646d;font-size:15px;margin:0 2px 8px}
.bar{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));margin:0 -8px 12px;position:sticky;top:0;background:#f3f5f7;padding:8px 0 4px;z-index:2}
.bar a{padding:2px 0;font-size:12px;letter-spacing:-.2px;line-height:1.3;color:#5b646d;text-align:center;text-decoration:none}
.bar i{display:grid;place-items:center;width:38px;height:38px;margin:0 auto 4px;border-radius:50%;border:2px solid #b9c2ca;background:#fff;font:700 17px/1 system-ui;color:#14181c}
.bar .d i{background:#157347;border-color:#157347;color:#fff}.bar .l i{border-color:#b7791f;color:#8a5a10;background:#fff4d6}
.bar .c{background:none;border:0;border-radius:0;color:#0b5cad;font-weight:700}.bar .c i{outline:3px solid #0b5cad;outline-offset:2px}
h2{font-size:18px;margin:18px 0 2px}p.m{margin:0 0 8px}.li{display:flex;justify-content:space-between;gap:12px;border-top:1px solid #e8ecef;padding:11px 0;font-size:17px;min-height:44px;color:#14181c;text-decoration:none}
.li span:last-child{white-space:nowrap}.go{color:#0b5cad}
.top a{color:#5b646d;text-decoration:none;padding:10px 0 10px 16px;margin:-6px 0}div.c{background:#fff;border:1px solid #dde2e7;border-radius:14px;padding:16px}
h1{font-size:23px;line-height:1.35;margin:0 0 10px}table{width:100%;border-collapse:collapse}td{padding:12px 0;border-top:1px solid #e8ecef;vertical-align:top}
tr:first-child td{border-top:0}td.r{text-align:right;font-weight:700;padding-left:12px}.m{color:#5b646d;font-size:15px}.mono{font-family:ui-monospace,Menlo,Consolas,monospace;font-size:17px}
.nw{background:#fff4d6;border-left:4px solid #b7791f;padding:6px 10px;margin:8px 0 0;font-size:16px;font-weight:600}
button,.s{font:inherit;border-radius:12px;border:1px solid #b9c2ca;background:#fff;color:#14181c;cursor:pointer;text-decoration:none}
.b{display:block;width:100%;min-height:54px;margin-top:10px;font-size:19px}a.b{text-align:center;border-radius:12px;border:1px solid #b9c2ca;padding:12px;color:#14181c;text-decoration:none}a.p,button.p{background:#0b5cad;border-color:#0b5cad;color:#fff;font-weight:700;margin-top:16px}
button.q{border:0;background:none;color:#5b646d;font-size:16px;min-height:44px;margin-top:4px}.s{display:inline-block;padding:10px 12px;min-height:44px;font-size:15px;font-weight:500;margin:0 0 6px 6px;white-space:nowrap}
.num{display:block;font:inherit;width:132px;min-height:44px;margin:6px 0 0 auto;padding:6px 10px;border:1px solid #b9c2ca;border-radius:10px;text-align:right}
.num::placeholder{font-weight:400;font-size:15px}
.how{padding-left:26px;margin:10px 0}.how li{margin:0 0 18px}.how li::marker{font-weight:700}.how p{margin:0 0 6px}.how img{display:block;max-width:100%;border:1px solid #cfd6dc;border-radius:8px;margin:0 0 6px}
.hw{margin:6px 0 0}.n{white-space:nowrap}.ok{color:#157347}a:focus-visible,button:focus-visible{outline:3px solid #7fb2e5;outline-offset:2px}
"""


def _url(step, key="", go=""):
    q = [("s", str(step + 1))] + ([("j", key)] if key else [])
    return "/finance/amir?" + urllib.parse.urlencode(q if not go else [("go", go)])


def _shell(bar, body, day, refresh=0):
    return ("<!doctype html><html lang=hi><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>%s<title>Amir का काम</title>"
            "<style>%s</style><main><div class=top><span>Amir का काम</span><span>%s</span><a href='/portal'>Home</a></div>%s%s</main>"
            "<script>addEventListener('submit',function(e){setTimeout(function(){e.target.querySelectorAll('button').forEach(function(b){b.disabled=true})},0)})</script></html>"
            % (("<meta http-equiv=refresh content='%d'>" % refresh) if refresh else "", CSS, esc(dm(day)), bar, body))


def _bar(cur, left, late, shut):
    """The seven steps.  green: nothing left in it . yellow: put off . blue ring: here."""
    put, h = {j.key for j in late}, []
    for i, n in enumerate(STEPS):
        here = [j for j in left if j.step == i]
        done = shut if i == 6 else not here
        c = ("d" if done else "l" if here and all(j.key in put for j in here) else "") + (" c" if i == cur else "")
        h.append("<a class='%s' href='%s'%s><i>%s</i>%s</a>" % (c, esc(_url(i)), " aria-current=step" if i == cur else "", "✓" if done else i + 1, n))
    return "<nav class=bar>%s</nav>" % "".join(h)


def _form(body, key=""):
    return "<form method=post action='/finance/amir/job'><input type=hidden name=key value='%s'>%s</form>" % (esc(key), body)


def _btn(v, label, c=""):
    return "<button class='b %s' name=v value='%s'%s>%s</button>" % (c, esc(v), "" if v == "done" else " formnovalidate", esc(label))


def _how(kind, f, t, day):
    """The steps of one purchase report, opened from its line; the way back leads to the list of reports."""
    f, t = [x if re.match(r"^\d{4}-\d\d-\d\d$", x) else "" for x in (f, t)]
    back = "<a class='b p' href='%s'>वापस</a>" % esc(_url(5))
    return _shell("", "<div class=c><h1>%s</h1><p class=m>FROM %s &nbsp; TO %s</p>%s%s</div>" % (esc(PAIR[kind]), esc(dm(f)), esc(dm(t)), AH.steps(kind, dm(f), dm(t)), back), day)


def _zip(S):
    """Every scanned bill waiting for him, in one file."""
    import io                                                   # noqa: PLC0415
    import zipfile                                              # noqa: PLC0415
    import purchase_app as PA                                   # noqa: PLC0415
    buf, seen = io.BytesIO(), set()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for b in S.scans or []:
            got = PA._s446_file_bytes(int(b["id"]))
            if got:
                n = b.get("name") or "BILL_%d.pdf" % int(b["id"])
                n = n if n not in seen else n[:-4] + "_%d.pdf" % int(b["id"])
                seen.add(n)
                z.writestr(n, got[1])
    return Response(buf.getvalue(), mimetype="application/zip", headers={"Content-Disposition": "attachment; filename=BILLS.zip", "Cache-Control": "no-store"})


def _li(a, b, c="ok"):
    return "<div class=li><span>%s</span><span class=%s>%s</span></div>" % (esc(a), c, esc(b))


def screen(J, late, R, day, did=(), cur=None, key="", shut=False, lead=False, np=False):
    """J . late: the jobs open and put off; did: [(step, name, hh:mm)] of today; cur: the step he tapped, None = the page leads; key: one job tapped
    in the list; lead: the put-off ones too; np: no punch of his on the machine -- the red banner stands over every step, and the punch stays open."""
    if np and not any(j.key == "punch" for j in J):             # he said he punched: step 1 stays, yellow
        late = list(late) + [_punch_job(True)]
        did = [d for d in did if d[0] != 0]
    left = sorted(J + [j for j in late if j.key not in {x.key for x in J}], key=lambda j: j.step)
    if R.get("need") and not any(j.key == "reports" for j in left):
        left.append(R["job"])
    left.sort(key=lambda j: (j.step, j.key.startswith("rep:")))                 # the purchase pair, then the other reports
    put = {j.key for j in late}
    if cur is None:
        ahead = [j for j in left if lead or j.key not in put]
        ahead = [j for j in ahead if not j.wait] or ahead
        cur = 6 if shut or not ahead else ahead[0].step
    bar = (AP.banner(esc(_url(0))) if np else "") + _bar(cur, left, late, shut)
    here = [j for j in left if j.step == cur]
    mine = [d for d in did if d[0] == cur]
    if cur == 6:
        if shut:
            msg = "बाकी %d काम अगली बार यहीं मिलेंगे।" % len(left) if left else "सब काम पूरा।"
            return _shell(bar, "<div class=c><h1 class=ok>आज का काम बंद ✓</h1><p class=m>%s</p>%s</div>" % (msg, _form(_btn("open", "फिर से खोलिए"))), day)
        h = "<h1%s>%s</h1>" % ("" if left else " class=ok", "%d काम बाकी %s" % (len(left), "है" if len(left) == 1 else "हैं") if left else "सब काम पूरा ✓")
        h += "".join("<a class=li href='%s'><span>%s</span><span class=go>कीजिए</span></a>" % (esc(_url(j.step, j.key)), esc(j.name)) for j in left)
        if did:
            h += "<h2 class=ok>हो गया</h2>" + "".join(_li(n, "✓ " + t) for _s, n, t in did)
        h += ("<a class='b p' href='%s'>बाकी काम कीजिए</a>" % esc(_url(0, go="1")) + _form(_btn("shut", "बाकी छोड़कर बंद कीजिए"))) if left else _form(_btn("shut", "आज का काम बंद कीजिए", "p"))
        return _shell(bar, "<div class=c>%s</div>" % h, day)
    if not here:
        return _shell(bar, "<div class=c><h1 class=ok>%s: %s ✓</h1>%s<a class='b p' href='/finance/amir'>अगला काम</a></div>"
                      % (STEPS[cur], "हो गया" if mine else "कोई काम नहीं", "".join(_li(n, "✓ " + t) for _s, n, t in mine)), day)
    j = (next((x for x in here if x.key == key), None) or next((x for x in here if x.key not in put and not x.wait), None)
         or next((x for x in here if x.key not in put), here[0]))
    if j.key.startswith("rep:") and j.wait and not R.get("mock"):
        return _shell(bar, "<div class=c><h1>Report आ रही है, रुकिए</h1><table><tr><td>%s</td><td class=r>…</td></tr></table></div>" % esc(j.name), day, 20)
    if j.key == "reports" and R.get("waiting"):
        mark = {"ok": "<span class=ok>✓</span>", "wait": "…"}
        rows = "".join("<tr><td>%s</td><td class=r>%s</td></tr>" % (esc(r["label"]), mark.get(r["st"], "…")) for r in R["rows"])
        return _shell(bar, "<div class=c><h1>Report आ रही हैं, रुकिए</h1><table>%s</table></div>" % rows, day, 20)
    rows = "".join("<tr><td>%s</td><td class=r>%s</td></tr>" % (a, b) for a, b in j.rows)
    btn = "".join(_btn(v, l, "" if i else "p") for i, (v, l) in enumerate(j.buttons)) + (_btn("later", "अभी नहीं हुआ", "q") if j.later else "")
    return _shell(bar, _form("<div class=c>%s<h1>%s</h1>%s%s%s</div>" % ("<div class=m>इस step में %d काम बाकी</div>" % len(here) if len(here) > 1 else "", j.title,
                                                                       ("<p class=m>%s</p>" % j.note) if j.note else "", (("<table>%s</table>" % rows) if rows else "") + j.more, btn), j.key), day)


# ------------------------------------------------------------------------------------------------ the tap
def apply(cx, S, day, who, key, v, sp=None):
    """One tap on a job of his: an open one, a put-off one, or the reports.  A job no longer there, or a value it does not offer, changes nothing."""
    ensure(cx)
    J, late, R = jobs(cx, S, day, sp)
    left = J + late + ([R["job"]] if R.get("need") else [])
    if key == "punch" and 1 in S.ticks and not AD._s1256_remote_today(S):      # the banner, or step 1 again: only 'by AnyDesk' changes the day
        if v == "remote":
            AD.tick(cx, S, 1, who, "remote")
            AD._audit(cx, who, "amir_one_job", key, {"v": v, "kit": KIT, "banner": 1})
        return v == "remote"
    j = next((x for x in left if x.key == key), None)
    if j is None:
        return False
    if v == "later":
        return j.later and _said(cx, day, who, key, "later", j.name)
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
        _said(cx, day, who, key, "done", j.name)
    elif kind == "reports":
        if not S.ticks.get(2):
            AD.tick(cx, S, 2, who, "bills_later" if any(x.key == "bills" for x in left) else "no_bills")   # the day's own gate reads this row
        AD.tick(cx, S, 3, who, "export")
    elif kind == "vch":
        AV.tap(cx, who, ref, j.lines, (R.get("M") or {}).get("printed", ""))
        _said(cx, day, who, key + ":" + AD._stamp(), "done", j.name)
    elif kind == "gone":
        AD._s1254_sg().answer(cx, int(ref), v, who)
        _said(cx, day, who, key + ":" + AD._stamp(), "done", j.name)
    elif kind == "ask":
        import scan_ask                                        # noqa: PLC0415
        cx.commit()
        scan_ask.amir_tap(cx, who, "sna:%s:%s" % (ref, v))
        _said(cx, day, who, key + ":" + AD._stamp(), "done", j.name)
    elif kind == "mark" and v == "right":
        import purchase_statement as PS                        # noqa: PLC0415
        m = cx.execute("SELECT month FROM bws_mark WHERE id=?", (int(ref),)).fetchone()
        cx.commit()
        PS.act(cx, "amir", who, dict(month=m[0], mark_id=ref, action="marg_right"))
    elif kind == "reg":
        ids = [i for i in j.bills if v == "old" or _bill_no(cx, i)]           # a bill without its number stays asked
        if not ids:
            return False
        AD._s494_tap(cx, who, "s1256reg:" + ",".join(map(str, ids)))
        _said(cx, day, who, key + ":" + AD._stamp(), "done", j.name)
    elif kind == "pay":
        cx.execute(AD.S1733_DDL)
        cx.execute("INSERT OR IGNORE INTO amir_marg_pay (month, done_at, done_by) VALUES (?,?,?)", (ref, datetime.now(AD.IST).replace(tzinfo=None, microsecond=0).isoformat(), who))
    elif kind == "cat":
        AD._s494_tap(cx, who, "cat")
    elif kind == "job":
        AD._s494_tap(cx, who, ("ask:%s:%s" % (ref, v[4:])) if v.startswith("ans:") else ("%s:%s" % (v if v in ("scan", "nf") else "tap", ref)))
        _said(cx, day, who, key, "done", j.name)
    else:                                                       # fix . mark . sum . ret . rates . expired: Marg's next export answers
        _said(cx, day, who, key, "done", j.name)
    AD._audit(cx, who, "amir_one_job", key, {"v": v, "kit": KIT})
    return True


def _said(cx, day, who, key, said, name=""):
    cx.execute("INSERT INTO amir_job_tap (at, day, by_user, key, said, detail) VALUES (?,?,?,?,?,?)", (AD._stamp()[:19].replace("T", " "), day, who, key, said, name))
    return True


def _did(cx, S, day):
    """[(step, name, hh:mm)] -- what he has done today, in order."""
    out = []
    for n, name in ((1, "Punch"), (3, "Report")):
        t = S.ticks.get(n)
        if t:
            w = "AnyDesk से" if t.get("note") == "remote" else name
            out.append((AD._norm_ts(t["done_at"]) or "", 0 if n == 1 else 5, w if n == 1 else name))
    for key, at, name in cx.execute("SELECT key, MAX(at), detail FROM amir_job_tap WHERE day=? AND said='done' GROUP BY key", (day,)).fetchall():
        k = key.split(":")[0]
        out.append((str(at), STEP_OF.get(k, 2), name or k))
    if AD._table_exists(cx, "amir_marg_pay"):
        out += [(str(a).replace("T", " "), 4, "%s के payment" % MONTHS[int(m[5:7]) - 1]) for m, a in
                cx.execute("SELECT month, done_at FROM amir_marg_pay WHERE substr(done_at,1,10)=?", (day,)).fetchall()]
    return [(s, n, t[11:16]) for t, s, n in sorted(out)]


def shut(cx, S, day, who, left):
    """The day closed -- by itself when nothing is left, by his tap with the rest still open.  The rows are the old steps' own (6: his Marg work;
    7: the close; once the reports are in, the bills Marg and the paper agree on are answered by the system)."""
    if S.closed is not None:
        return False
    wrong = {int(f["bill_id"]) for f in getattr(S, "s738", None) or []}
    if S.done.get(3) and getattr(S, "s738_ok", False):
        for b in list(S.bills["today"]) + list(S.bills["carry"]):
            if int(b["id"]) not in wrong and _bill_ref(cx, b["id"]):
                cx.execute("INSERT INTO amir_bill_answer (bill_id, supplier_norm, bill_no, bill_date, day, reason, by_user, at, note, replaces) "
                           "VALUES (?,?,?,?,?,'ok','system',?,'the paper and Marg agree',NULL)", (b["id"], b["supplier_norm"], b["bill_no"], b["bill_date"], day, AD._stamp()))
    if not left and 6 not in S.ticks:
        AD.tick(cx, S, 6, who, "one_job")
    now = AD._stamp()
    cur = cx.execute("INSERT INTO amir_step_log (day, step, done_at, by_user, note, replaces) VALUES (?,7,?,?,'close',NULL)", (day, now, who))
    AD._audit(cx, who, "amir_day_close", day, {"row": cur.lastrowid, "kit": KIT, "left": [j.en for j in left]})
    S.closed = dict(at=now, by=who, id=cur.lastrowid)
    return True


# ------------------------------------------------------------------------------------------------ the routes (called by amir_day)
def _asked():
    """(the step he tapped or None, the job he tapped, 'the rest too')"""
    s = str(request.args.get("s") or "")
    return (int(s) - 1 if s in tuple("1234567") else None), str(request.args.get("j") or ""), request.args.get("go") == "1"


def home(cx, day, user):
    ensure(cx)
    S = AD.state(cx, day, user, light=True)
    if request.args.get("how") in PAIR:
        h = _how(request.args["how"], request.args.get("f") or "", request.args.get("t") or "", day)
        return h if str(user or "").lower() == "amir" else _walked(h, [(k, request.args.get(k) or "") for k in "dwc"])
    if request.args.get("punch") == "1":
        return jsonify(missing=_no_punch(S))
    if request.args.get("zip") == "1":
        return _zip(S)
    AD.settle(cx, S)
    if str(user or "").lower() != "amir":
        return preview(cx, S, day)
    J, late, R = jobs(cx, S, day)
    if not J and not late and not R.get("need") and S.done.get(3) and shut(cx, S, day, user, []):
        cx.commit()
    cur, key, lead = _asked()
    return screen(J, late, R, day, _did(cx, S, day), cur, key, S.closed is not None, lead, _no_punch(S))


def _after(M):
    """The owner's look: the STOCK ISSUE that follows the RECEIVE he has just tapped through (amir_vouchers makes it from the real tap)."""
    L = [dict(l, batch=b, units=u) for l in M.get("receive") or [] for b, u in json.loads(l["ref"] or "[]")] + list(M.get("issue") or [])
    return _voucher("ISSUE", L[:AV.LINES]) if L else None


def _machine_note():
    "For the owner's look: what the punch banner goes by today."
    now = datetime.strptime(AD._stamp()[:19].replace("T", " "), "%Y-%m-%d %H:%M:%S")
    w, t = AP.judge(now.date(), now)
    return "<br>Biometric machine: %s%s" % ({"punched": "Amir has punched today", "missing": "no punch of Amir today", "unknown": "not heard, so no banner"}[w],
                                            (", last heard " + t.strftime("%d-%m %H:%M")) if t else "")


def _walked(h, keep):
    "The owner's look carries what he has tapped in every link and button of the page."
    h = h.replace("<form method=post action='/finance/amir/job'>", "<form method=get action='/finance/amir'>" + "".join("<input type=hidden name=%s value='%s'>" % (n, esc(x)) for n, x in keep))
    q = esc(urllib.parse.urlencode(keep))
    h = h.replace("href='/finance/amir'", "href='/finance/amir?%s'" % q).replace("href='/finance/amir?s=", "href='/finance/amir?%s&amp;s=" % q).replace("href='/finance/amir?go=", "href='/finance/amir?%s&amp;go=" % q)
    return h


def preview(cx, S, day):
    """The owner's look at today's page: the same screens, and every tap works -- kept in the address, never saved."""
    a = request.args
    done, put = [x for x in (a.get("d") or "").split("|") if x], [x for x in (a.get("w") or "").split("|") if x]
    k, v = a.get("key") or "", a.get("v") or ""
    closed = a.get("c") == "1"
    if v == "shut":
        closed = True
    elif v == "open":
        closed = False
    elif k and v:
        (put if v == "later" else done).append(k)
        if k == "punch" and v == "remote":
            done.append("remote")
    if "punch" in done:
        S.ticks.setdefault(1, dict(done_at=AD._stamp(), note="punched"))
        if "remote" in done:
            S.ticks[1] = dict(S.ticks[1], note="remote")
    J, late, R = jobs(cx, S, day)
    M = R.get("M") or {}
    if "vch:RECEIVE" in done and _after(M):
        J.append(_after(M))
    if "reports" in done:
        R = dict(R, need=False)
    L = [j for j in J + late if j.key not in done and j.key != "reports"]
    cur, key, lead = _asked()
    did = _did(cx, S, day) + [(j.step, j.name, "") for j in J + late + ([R["job"]] if R.get("job") else []) if j.key in done]
    h = screen([j for j in L if j.key not in put], [j for j in L if j.key in put], dict(R, waiting=False, mock=True), day, did, cur, key, closed, lead, _no_punch(S))
    keep = [("d", "|".join(done)), ("w", "|".join(put)), ("c", "1" if closed else "")]
    h = _walked(h, keep)
    return h.replace("<main>", "<main><p style='background:#fff4d6;border-radius:10px;padding:8px 12px;margin:0 0 10px;font-size:15px'>"
                     "Your look at Amir's page. Tap anything: nothing is saved. <a href='/finance/amir?'>Start again</a> · <a href='/finance/amir/day'>His day</a>%s</p>"
                     % _machine_note(), 1)


def tap(cx, day, user):
    ensure(cx)
    _keep_numbers(cx, user, request.form)
    v, S = request.form.get("v") or "", AD.state(cx, day, user, light=True)
    if v == "shut":
        J, late, R = jobs(cx, S, day)
        shut(cx, S, day, user, J + late + ([R["job"]] if R.get("need") and not any(j.key == "reports" for j in J) else []))
    elif v == "open":
        if S.closed is not None:
            AD.tick(cx, S, 7, user, "reopen")
    else:
        apply(cx, S, day, user, request.form.get("key") or "", v)
    cx.commit()
    return redirect("/finance/amir", code=303)


def fresh(cx, day, upto):
    """Once, by the installer: the owner's own trial of this page on Amir's login this morning is taken out before Amir comes -- its taps, its punch,
    its opening -- and kept whole in the audit.  Nothing after `upto`; nothing when a report or a voucher was said done."""
    T = [list(r) for r in cx.execute("SELECT at, by_user, key, said FROM amir_job_tap WHERE day=? AND at<?", (day, upto))]
    L = [list(r) for r in cx.execute("SELECT id, step, done_at, by_user, note FROM amir_step_log WHERE day=? AND done_at<?", (day, upto))]
    if any(r[3] != "later" for r in T) or any(r[1] != 1 for r in L) or not (T or L):
        return 0
    cx.execute("DELETE FROM amir_job_tap WHERE day=? AND at<?", (day, upto))
    cx.execute("DELETE FROM amir_step_log WHERE day=? AND done_at<?", (day, upto))
    if not cx.execute("SELECT 1 FROM amir_step_log WHERE day=?", (day,)).fetchone():
        cx.execute("DELETE FROM amir_day WHERE day=? AND opened_at<?", (day, upto))
        if AD._table_exists(cx, "amir_visit"):
            cx.execute("DELETE FROM amir_visit WHERE day=? AND sent_at IS NULL", (day,))
    AD._audit(cx, "manoj", "amir_trial_cleared", day, {"kit": KIT, "taps": T, "steps": L})
    cx.commit()
    return len(T) + len(L)


def visit_items(cx, day, S):
    """For the owner's visit report: [(key, text)] of what is still open for Amir."""
    J, late, R = jobs(cx, S, day)
    return [(j.key, j.en) for j in J + late + ([R["job"]] if R.get("need") and not any(j.key == "reports" for j in J) else [])
            + ([_punch_job(True)] if 1 in S.ticks and day == AD._today() and _no_punch(S) else [])]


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


if __name__ == "__main__" and sys.argv[1:2] == ["fresh"]:
    c = sqlite3.connect(os.environ.get("FINANCE_DB") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "finance.db"), timeout=60)
    d = AD._today()
    print("fresh: %d rows of this morning's trial taken out" % fresh(c, d, min(AD._stamp()[:19].replace("T", " "), d + " 08:00:00")))

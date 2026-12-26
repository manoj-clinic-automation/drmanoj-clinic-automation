#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_missed_tap.py -- S1666_LAB_MISSED_ENTRY_TAP (NK Pathology, session 790, 26-Dec-2026, his 14:24). NK PATHOLOGY'S FILE.

HIS WORD: "Reception is not finding a flow to do the entries which they did not do yesterday. It is showing on the reception
Shavez card 3 entries not done. They click it and then they see that day's list, but there is no flow that they can do it."

Read live 14:2x from his login: yesterday (25-Dec) Lab Nos. 1, 2, 3 were DTH samples (DTH OPD slip 7786, IPD 4372, IPD 6252)
taken by Sandeep, never entered at reception. Every link ('Enter now', 'कल की एंट्री में डालें', the phone message) opened
/finance/lab/r?din=kal on the Lab / Centre tab with the NEXT Lab No. filled; the three cards there read only 'रिसेप्शन पर नहीं
लिखा' with no button. To enter one, reception had to know to press DTH, then IPD paid, then type the Lab No. and the IPD by
hand -- nothing said so.

THE REPAIR: every missed entry gets its OWN button, which opens reception's form on the right tab for that day (Lab / DTH OPD /
IPD paid / Ayushman / TPA), with the Lab No., the IPD or the slip and the receipt filled from Labmate's bill and the collector's
entry. Reception looks, and presses Save -- the same Save as ever (J.save_sample: a Lab No. already entered is refused there).
The collector's entry joined to the bill (lab_collect) gives the tab and who took the sample; the Save links as ever.

  /finance/lab/r (today)          reception's box 'कल की छूटी एंट्री · N': one row a patient, each with 'एंट्री करें'
  /finance/lab/r?din=kal          the same box at the top of yesterday's page (it was not shown there before)
  /finance/lab/r?...&pl=N&pk=..   the form filled for that Lab No.; once entered, '✓ Lab No. N की एंट्री हो चुकी है' instead
  /finance/lab/check/report       under 'Not entered at reception', one 'Enter' button a patient (yesterday's report only)

+ S1679_LAB_NO_FROM_LABMATE (session 790, his 18:40 'reception enters DTH samples every day -- YES'): TODAY'S not-entered patients
  get the same box on today's page ('आज की छूटी एंट्री', a bill counted once it is 30 minutes old, as the day check counts it); a
  collector's Lab / centre entry fills its own cash, UPI and balance (the bill's received amount only when there is no entry).

Switch: /root/labdata/_off/MISSED_TAP_OFF (the pages exactly as before). Reads lab.db only; writes nothing. lab_day_report.py,
lab_journey_web.py, lab_collect.py, lab_journey.py and Labmate are NOT changed (rec_box is re-bound at mount). Mounted by
lab_door.py (one MOUNTS line, after S1605 and S1643). No check or watcher of the clinic doctor is built here (D1659).
"""
import os
import re
import sys
from urllib.parse import quote

import lab_journey as J
import lab_staff as LS

KIT = "S1666_LAB_MISSED_ENTRY_TAP"          # + S1679_LAB_NO_FROM_LABMATE
OFF = os.path.join(J.LAB_HOME, "_off", "MISSED_TAP_OFF")
KIND_HI = {"lab": "लैब / सेंटर", "dth_opd": "DTH OPD", "dth_ipd": "IPD paid", "dth_ayushman": "Ayushman", "dth_tpa": "TPA"}
KIND_EN = {"lab": "Lab / Centre", "dth_opd": "DTH OPD", "dth_ipd": "IPD paid", "dth_ayushman": "Ayushman", "dth_tpa": "TPA"}
T_OF = {"dth_opd": "opd", "dth_ipd": "ipd", "dth_ayushman": "ayushman", "dth_tpa": "tpa"}
CARD = "<section><div class='cd'>"


def off():
    return os.path.exists(OFF)


def esc(s):
    return ("%s" % ("" if s is None else s)).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace(
        "'", "&#39;").replace('"', "&quot;")


def _DR():
    import lab_day_report as DR                                            # noqa: PLC0415
    return DR


def _LC():
    import lab_collect as LC                                               # noqa: PLC0415
    return LC


def _W():
    import lab_journey_web as W                                            # noqa: PLC0415
    return W


def _yesterday():
    return _DR().yesterday()


def _open_collect(c, bk):
    """The collector's entry joined to this bill and not yet a sample (lab_collect), or None."""
    if not bk or not J.has(c, "lab_collect"):
        return None
    r = c.execute("SELECT id FROM lab_collect WHERE bkey=? AND sample_id IS NULL AND cancelled_at IS NULL AND kind<>'home'"
                  " ORDER BY id LIMIT 1", (bk,)).fetchone()          # 'arrived' by its bill (lab_collect.bill_links) or still open
    if r:
        return _LC().one(c, r[0])
    try:                                                                   # S1679: a centre's entry not joined to its bill -- Labmate
        import lab_labno as N                                              # noqa: PLC0415 -- carried no Req. No; its centre and amount
        for x in _LC().rows(c, "kind='centre' AND bkey IS NULL AND cancelled_at IS NULL AND day>=date(?, '-3 day') AND (sample_id IS NULL"
                              " OR sample_id IN (SELECT id FROM lab_sample WHERE cancelled_at IS NOT NULL))", (J.today(),)):
            if N._row_bills(c, x) == {bk}:
                return x
    except Exception as ex:                                                # noqa: BLE001 -- as S1666 had it
        print("lab_missed_tap: the centre's entry %s" % repr(ex)[:160], file=sys.stderr)
    return None


def _kind(words, company, ipd, pe):
    """Which tab of reception's form: the collector's own kind first, else Labmate's words for the bill."""
    if pe is not None:
        if pe["kind"] in T_OF:
            return pe["kind"], True
        if pe["kind"] == "centre":
            return "lab", True
    w = ("%s" % (words or "")).upper()
    co = ("%s" % (company or "")).upper()
    if w == "DTH OPD":
        return "dth_opd", True
    if "AYUSH" in w or "AYUSH" in co:
        return "dth_ayushman", True
    if w == "TPA" or "TPA" in co or "CASHLESS" in co:
        return "dth_tpa", True
    if "DTH" in w or "DTH" in co:
        return ("dth_ipd", False) if ipd else ("dth_opd", False)            # False: the kind is a guess -- said on the form
    return "lab", True


def _taken(words):
    """'Not entered at reception · taken by Sandeep · 11:24 (IPD paid)' -> ('Sandeep', '11:24')."""
    w = "%s" % (words or "")
    if "taken by " not in w:
        return "", ""
    p = w.split("taken by ", 1)[1].split(" (")[0].split(" · ")
    return p[0].strip(), (p[1].strip() if len(p) > 1 else "")


def items(c, day):
    """Labmate's bills of `day` that no reception entry claims, each with the form's address filled for it:
    [{lab_no, kind, sure, ipd, slip, receipt, cash, bkey, who, at, url}] (url '' for a day the form cannot take)."""
    DR = _DR()
    ms = DR.missed_list(c, day)
    if not ms:
        return []
    bills = dict((b["key"], b) for bl in J.day_bills(c, day).values() for b in bl)
    t, y = J.today(), _yesterday()
    out = []
    for m in ms:
        b = bills.get(m["bkey"]) or {}
        ipd = J.norm_num(b.get("ipd_no")) or J.ipd_of(b.get("oth_refno")) or ""
        pe = _open_collect(c, m["bkey"])
        kind, sure = _kind(m.get("kind"), b.get("company"), ipd, pe)
        slip = (pe["slip_no"] if pe is not None and pe["slip_no"] else m.get("slip")) or ""
        if pe is not None and pe["ipd_no"]:
            ipd = pe["ipd_no"]
        receipt = (pe["receipt_no"] if pe is not None else "") or ""
        cash = m.get("cash") or 0
        own = pe is not None and kind == "lab" and any(pe[x] for x in ("cash", "upi", "balance"))      # S1679: the collector's own money
        who, at = _taken(m.get("words"))
        url = ""
        if day in (t, y):
            q = ["din=kal"] if day == y else []
            if kind != "lab":
                q += ["k=dth", "t=" + T_OF[kind]]
            q += ["pl=" + quote(str(m["lab_no"])), "pk=" + quote(m["bkey"], safe="")]
            if kind != "lab" and kind != "dth_opd" and ipd:
                q.append("pi=" + quote(str(ipd)))
            if kind in ("lab", "dth_opd") and slip:
                q.append("ps=" + quote(str(slip)))
            if kind == "dth_opd" and receipt:
                q.append("pr=" + quote(str(receipt)))
            if kind == "lab" and own:
                for k_, f_ in (("pc", "cash"), ("pu", "upi"), ("pb", "balance")):
                    if pe[f_]:
                        q.append("%s=%d" % (k_, int(round(float(pe[f_])))))
            elif kind == "lab" and cash:
                q.append("pc=%d" % int(round(float(cash))))
            if not sure:
                q.append("pg=1")
            url = _W().R + "?" + "&".join(q)
        out.append({"lab_no": m["lab_no"], "kind": kind, "sure": sure, "ipd": ipd, "slip": slip, "receipt": receipt,
                    "cash": cash, "bkey": m["bkey"], "who": who, "at": at, "url": url})
    return out


def _line_hi(x):
    num = ("IPD %s" % x["ipd"]) if (x["kind"] not in ("lab", "dth_opd") and x["ipd"]) else (
        ("स्लिप %s" % x["slip"]) if x["slip"] else "")
    return " · ".join(p for p in (num, KIND_HI[x["kind"]]) if p)


def box(c, day=None):
    """Reception's box (Hindi): yesterday's missed entries, one button each. '' when there are none."""
    day = day or _yesterday()
    xs = items(c, day)
    if not xs:
        return ""
    import lab_look as LK                                                  # noqa: PLC0415
    rows = []
    for x in xs:
        third = ("%s ने सैंपल लिया %s" % (x["who"], x["at"])).strip() if x["who"] else ""
        btn = ("<a class='kbt go' href='%s'>एंट्री करें</a>" % esc(x["url"])) if x["url"] else ""
        rows.append(LK.row("Lab No. %s" % x["lab_no"], _line_hi(x), third=third, right=btn))
    word = "कल" if day == _yesterday() else ("आज" if day == J.today() else J.dm(day))
    return LK.sec("%s की छूटी एंट्री · %d" % (word, len(xs)), LK.box(rows, "a") + "<div class='sm2 mu' style='padding:6px 0'>"
                  "हर मरीज़ के आगे 'एंट्री करें' दबाएँ — फ़ॉर्म भरा हुआ खुलेगा, देखकर Save करें।</div>", "am")


# ---------------------------------------------------------------------------------------------------- the form filled
def _fill(h, fid, val):
    """Put a value in one of the form's boxes, only when nothing is in it yet."""
    if val in (None, ""):
        return h
    return re.sub(r"id='%s' inputmode='numeric'(?! value=)" % re.escape(fid),
                  "id='%s' inputmode='numeric' value='%s'" % (fid, esc(val)), h, count=1)


def _keep(h, extra):
    """The tabs and the Lab / DTH switch inside the form keep the fill when reception changes the kind."""
    i = h.find(CARD)
    if i < 0:
        return h
    j = h.find("</section>", i)
    if j < 0:
        return h
    R = re.escape(_W().R)
    part = re.sub(r"href='(%s\?[^'#]*)'" % R, lambda m: "href='%s&amp;%s'" % (m.group(1), extra), h[i:j])
    return h[:i] + part + h[j:]


def form_fill(h, c, args):
    """?pl=<Lab No.>&pk=<bill key>: the form filled for that bill -- or '✓ already entered' when it no longer is missed."""
    pl, pk = J.norm_num(args.get("pl")), args.get("pk") or ""
    if not pl or not re.fullmatch(r"\d{1,4}", pl) or CARD not in h:
        return h
    day = _yesterday() if args.get("din") == "kal" else J.today()
    still = [x for x in items(c, day) if x["bkey"] == pk]
    word = "कल" if args.get("din") == "kal" else "आज"
    if not still:
        note = ("<div class='pre' style='border-color:#1B5E38'><div class='lbl'>✓ %s का Lab No. %s</div><div class='sm2'>इसकी एंट्री "
                "हो चुकी है। बाकी छूटी एंट्री ऊपर की लिस्ट में।</div></div>" % (word, esc(pl)))
        return h.replace(CARD, CARD + note, 1)
    x = dict(still[0])
    tab = "lab" if args.get("k") != "dth" else "dth_" + (args.get("t") if args.get("t") in ("opd", "ipd", "ayushman", "tpa") else "opd")
    if tab != x["kind"]:                                                    # reception changed the tab: the words follow the tab
        x["kind"], x["ipd"] = tab, (args.get("pi") or x["ipd"])
    h = re.sub(r"id='lab' inputmode='numeric' value='\d*'", "id='lab' inputmode='numeric' value='%s'" % esc(pl), h, count=1)
    h = _fill(h, "ipd", args.get("pi"))
    h = _fill(h, "slip", args.get("ps"))
    h = _fill(h, "rc", args.get("pr"))
    h = _fill(h, "cash", args.get("pc"))
    h = _fill(h, "upi", args.get("pu"))
    h = _fill(h, "bal", args.get("pb"))
    guess = ("<div class='sm2' style='color:#8A5A00'>Ayushman या TPA हो तो ऊपर वो बटन दबाएँ — भरा हुआ रहेगा।</div>"
             if args.get("pg") == "1" else "")
    note = ("<div class='pre' id='s1666'><div class='lbl'>%s का Lab No. %s · %s</div><div class='sm2'>%s</div>%s<div class='sm2 mu'>"
            "Labmate से भरा है — देखकर Save करें।</div></div>" % (
                word, esc(pl), esc(KIND_HI[x["kind"]]), esc(_line_hi(x)), guess))
    h = h.replace(CARD, CARD + note, 1)
    keep = "&amp;".join("%s=%s" % (k, esc(quote(str(args.get(k)), safe=""))) for k in ("pl", "pk", "pi", "ps", "pr", "pc", "pu", "pb")
                        if args.get(k))
    h = _keep(h, keep)
    js = ("<script>(function(){var e=document.getElementById('s1666');if(e&&e.scrollIntoView){e.scrollIntoView({block:'center'})}"
          "})()</script>")
    return h.replace("</body>", js + "</body>", 1) if "</body>" in h else h + js


# ---------------------------------------------------------------------------------------------------- the report's buttons
def report_buttons(h, c, day):
    """Under 'Not entered at reception' on yesterday's report: one 'Enter' button a patient, from the live list."""
    i = h.find("<span>Not entered at reception · ")
    if i < 0:
        return h
    j = h.find("</table></section>", i)
    if j < 0:
        return h
    xs = items(c, day)
    if xs:
        btn = "".join(
            "<a href='%s' style='display:inline-block;margin:4px 6px 0 0;padding:9px 12px;border-radius:8px;background:#0B5F5F;color:#fff;"
            "text-decoration:none;font-size:13px;font-weight:600'>Enter Lab %s · %s ›</a>" % (
                esc(x["url"]), esc(x["lab_no"]), esc(("IPD %s" % x["ipd"]) if (x["kind"] not in ("lab", "dth_opd") and x["ipd"]) else (
                    ("Slip %s" % x["slip"]) if x["slip"] else KIND_EN[x["kind"]]))) for x in xs if x["url"])
        add = "<div style='padding:6px 0 2px'>%s</div>" % btn if btn else ""
    else:
        add = "<div style='padding:6px 0 2px;color:#1B5E38;font-size:13px'>✓ All entered now.</div>"
    k = j + len("</table>")
    return h[:k] + add + h[k:]


# ---------------------------------------------------------------------------------------------------- mounting
WRAPS = {}


def _html(r):
    try:
        if getattr(r, "mimetype", "") == "text/html" and getattr(r, "status_code", 200) == 200:
            return r.get_data(as_text=True)
    except Exception:                                                      # noqa: BLE001
        pass
    return None


def _w_samples(fn):
    def w(*a, **k):
        from flask import request                                          # noqa: PLC0415
        r = fn(*a, **k)
        try:
            if off() or not _W().may_rec(LS.user()):
                return r
            h = _html(r)
            if h is None or "<div class='bd'>" not in h:
                return r
            c = J.con()
            try:
                bx = box(c) if request.args.get("din") == "kal" else box(c, J.today())      # S1679: today's own on today's page
                if bx:
                    h = h.replace("<div class='bd'>", "<div class='bd'>" + bx, 1)
                if request.args.get("pl"):
                    h = form_fill(h, c, request.args)
            finally:
                c.close()
            r.set_data(h)
        except Exception as ex:                                            # noqa: BLE001 -- the page as it was, and said
            print("lab_missed_tap: reception's page %s" % repr(ex)[:200], file=sys.stderr)
        return r
    w.__name__ = getattr(fn, "__name__", "w")
    return w


def _w_report(fn):
    def w(*a, **k):
        from flask import request                                          # noqa: PLC0415
        r = fn(*a, **k)
        try:
            if off() or not _W().may_rec(LS.user()):
                return r
            d = request.args.get("d") or ""
            y = _yesterday()
            if d and d != y:
                return r
            h = _html(r)
            if h is None:
                return r
            c = J.con()
            try:
                r.set_data(report_buttons(h, c, y))
            finally:
                c.close()
        except Exception as ex:                                            # noqa: BLE001
            print("lab_missed_tap: the report %s" % repr(ex)[:200], file=sys.stderr)
        return r
    w.__name__ = getattr(fn, "__name__", "w")
    return w


def _wrap(state):
    vf = state.app.view_functions
    for ep, fn in list(vf.items()):
        tail = ep.rsplit(".", 1)[-1]
        w = {"s1282_samples": _w_samples, "s1605_report": _w_report}.get(tail)
        if w is not None and not getattr(fn, "_s1666", False):
            vf[ep] = w(fn)
            vf[ep]._s1666 = True
            WRAPS[tail] = True


def _rec_box(old):
    def rb(c):
        if off():
            return old(c)
        return box(c)
    rb._s1666 = True
    return rb


def attach(bp, fin_db_getter=None):
    """Called by lab_door.py after lab_day_report (S1605) and lab_urine_later (S1643) are mounted."""
    if LS._fin_db is None and fin_db_getter is not None:
        LS._fin_db = fin_db_getter
    DR = _DR()
    if not getattr(DR.rec_box, "_s1666", False):
        DR.rec_box = _rec_box(DR.rec_box)
    bp.record(_wrap)
    return bp

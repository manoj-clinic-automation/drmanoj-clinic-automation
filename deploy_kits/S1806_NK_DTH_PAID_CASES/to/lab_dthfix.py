#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_dthfix.py -- what the DTH staff entered against Labmate (NK Pathology, session 829, 02-Jan-2027; Dr Manoj that morning: "the DTH lab staff entry into the app seems to be the best
check to me", "for any queries, we should have a system intraday for the lab staff ... who is there with the labmate at lab to resolve it").

Two lines on the lab's own list, 'Correct in Labmate' (lab_correct.py, which calls this file and keeps, shows and closes them like its others):
  co      the bill is under another company than the DTH entry says (Ayushman, TPA, IPD cash, OPD cash); without a DTH entry, than reception's entry says
  nobill  a DTH entry of three hours ago or more, and no bill with that IPD or slip. Where Labmate has a bill nobody entered whose IPD differs by one digit, one tap says 'it is that one'.
S1806, a DTH cash patient's money (his "balance and discount", "payment ... with the discharge payment in hospital bill", "converted from paid to Ayushman or TPA"):
  amt     amount + balance is not the bill's amount in Labmate, or the discount differs; one receipt over two samples of an IPD is taken together
  rno     an OPD receipt number that differs, where reception wrote none
For these two 'Labmate is right' goes to the DTH staff's own page, who wrote them. An IPD patient's receipt number, which Labmate has no place for, answers the morning list by itself.
Nothing here imports a page module: the matcher's cron reads it too. Labmate is never written."""
import datetime as dt
import json

import lab_journey as J

HOURS = 3                                                                  # from the DTH entry to its bill: 2 h 10 min was the longest in the first ten days
NAME = {"dth_ayushman": "Ayushman", "dth_tpa": "TPA", "dth_ipd": "IPD cash", "dth_opd": "OPD cash"}
INDOOR = ("dth_ayushman", "dth_tpa", "dth_ipd")


def family(company):
    t = ("%s" % (company or "")).upper()
    if "AYUSH" in t:
        return "dth_ayushman"
    if "CASHLESS" in t or "TPA" in t:
        return "dth_tpa"
    if "DTH" not in t:
        return None
    return "dth_ipd" if "IPD" in t else "dth_opd" if "OPD" in t else "dth"


def differs(kind, company):
    f = family(company)
    return f != kind and not (f == "dth" and kind in ("dth_ipd", "dth_opd"))      # Labmate's plain 'DTH' is the cash one


def entries(c, since):
    """The DTH entries not taken back: [{id, kind, day, at, slip, ipd, state, bk}], bk = its bill, by itself or through reception's entry."""
    if not J.has(c, "lab_collect"):
        return []
    k = ("id", "kind", "day", "at", "slip", "ipd", "state", "sid", "bk")
    return [dict(zip(k, r)) for r in c.execute(
        "SELECT e.id, e.kind, e.day, e.at, e.slip_no, e.ipd_no, e.state, e.sample_id, COALESCE(e.bkey, m.bkey) FROM lab_collect e LEFT JOIN lab_match m ON m.sample_id=e.sample_id"
        " WHERE e.kind IN ('dth_opd','dth_ipd','dth_ayushman','dth_tpa') AND e.state<>'cancelled' AND e.day>=? ORDER BY e.id", (since,))]


def bills(c, a, z):
    """{bkey: the live bills of these days}."""
    k = ("src", "ref", "day", "company", "net", "ipd", "req", "name", "lab", "disc", "oth")
    return dict((J.bkey(r[0], r[1]), dict(zip(k, r))) for r in c.execute(
        "SELECT source, refno, substr(bill_date,1,10), company, net, ipd_no, req_no, name, srlno, disc, oth_refno FROM bills WHERE cancelled=0 AND source=? AND bill_date>=? AND bill_date<?", (J.MACHINE, a, z)))


PAID = ("dth_ipd", "dth_opd")
DK = ("amt", "rno")                                                        # the lines the DTH staff answer


def money(c):
    """{entry id: {amt, bal, disc, rc, got, off, left, rcs}} of the paid entries with any money or receipt written. got / off: of the balance, received / let off later."""
    if not {"amt", "dbal", "ddisc"} <= set(J.cols(c, "lab_collect")) or not J.has(c, "lab_dth_rcv"):
        return {}
    out = {}
    for i, a, b, d, rc in c.execute("SELECT id, amt, dbal, ddisc, receipt_no FROM lab_collect WHERE kind IN ('dth_ipd','dth_opd') AND state<>'cancelled' AND (amt IS NOT NULL OR dbal IS NOT NULL"
                                    " OR ddisc IS NOT NULL OR receipt_no IS NOT NULL)"):
        out[i] = {"amt": a or 0, "bal": b or 0, "disc": d or 0, "rc": rc, "got": 0, "off": 0, "rcs": [rc] if rc else [], "any": bool(a or b or d)}
    for i, rc, a, d in c.execute("SELECT cid, receipt_no, amt, disc FROM lab_dth_rcv WHERE gone_at IS NULL ORDER BY id"):
        if i in out:
            o = out[i]
            o["got"], o["off"] = o["got"] + (a or 0), o["off"] + (d or 0)
            o["rcs"] += [rc] if rc else []
    for o in out.values():
        o["left"] = max(0, o["bal"] - o["got"] - o["off"])
        o["due"] = o["amt"] + o["bal"] - o["off"]                          # what the patient pays in all: Labmate's amount
        o["less"] = o["disc"] + o["off"]
    return out


def same_money(o, b):
    return abs(o["due"] - (b["net"] or 0)) < 1 and (abs(o["less"] - (b["disc"] or 0)) < 1)


def paid_lines(E, B, M, seen):
    """The lines amt and rno. seen: the bills for which reception wrote a receipt number (lab_correct compares that one)."""
    out = {}
    for e in E:
        b, o = B.get(e["bk"]), M.get(e["id"])
        if not b or not o or e["kind"] not in PAID or family(b["company"]) in ("dth_ayushman", "dth_tpa"):
            continue
        if o["any"] and not same_money(o, b):
            L = [x for x in E if e["ipd"] and o["rc"] and x["ipd"] == e["ipd"] and x["kind"] == e["kind"] and B.get(x["bk"]) and (M.get(x["id"]) or {}).get("rc") == o["rc"]]
            net, due = sum(B[x["bk"]]["net"] or 0 for x in L), [M[x["id"]]["due"] for x in L]
            if not (len(L) > 1 and (abs(net - sum(due)) < 1 or abs(net - max(due)) < 1)):
                ours = " + ".join([J.inr(o["amt"] + o["got"])] * bool(o["amt"] + o["got"]) + ["Balance %s" % J.inr(o["left"])] * bool(o["left"])) or "No amount"
                out["%s|amt" % e["bk"]] = {"bkey": e["bk"], "kind": "amt", "day": b["day"], "ours": ours + (" · Discount %s" % J.inr(o["less"]) if o["less"] else ""),
                                           "lab": J.inr(b["net"] or 0) + (" · Discount %s" % J.inr(b["disc"]) if b["disc"] else "")}
        if e["kind"] == "dth_opd" and o["rc"] and e["bk"] not in seen:
            r = J.receipt_of(b["oth"])
            if r != o["rc"]:
                out["%s|rno" % e["bk"]] = {"bkey": e["bk"], "kind": "rno", "day": b["day"], "ours": "R-%s" % o["rc"], "lab": "R-%s" % r if r else "Not entered"}
    return out


def receipts(c, since):
    """The morning list's question 'DTH PAID: receipt number' answered from the DTH entry: the number, or that there is none yet (a balance, a discount, the hospital's bill)."""
    if not J.has(c, "lab_answer"):
        return 0
    E, B = look(c, since)
    M, n = money(c), 0
    for e in E:
        b, o = B.get(e["bk"]), M.get(e["id"])
        if not b or not o or e["kind"] not in PAID or family(b["company"]) not in ("dth_ipd", "dth_opd") or J.receipt_of(b["oth"]):
            continue
        v = o["rcs"][0] if o["rcs"] else None
        if not v and (o["amt"] or not o["any"]):
            continue                                                       # paid, and the number not written: the list asks
        last = c.execute("SELECT value, via FROM lab_answer WHERE kind='bill' AND key=? AND field='receipt' ORDER BY id DESC LIMIT 1", (e["bk"],)).fetchone()
        if last and (last[1] != "dth" or last[0] == v):
            continue
        c.execute("INSERT INTO lab_answer (kind, key, field, value, old, who, at, via, note) VALUES ('bill',?,'receipt',?,?,'dth',?,'dth',?)",
                  (e["bk"], v, last[0] if last else None, J.stamp(), None if v else "no receipt yet: the DTH entry"))
        n += 1
    return n


def asked(c):
    """For the DTH page: [(the line, the entry's id)] of which the lab says that Labmate is right."""
    if not J.has(c, "lab_fix"):
        return []
    L = c.execute("SELECT key, bkey, kind, day, ours, lab FROM lab_fix WHERE gone_at IS NULL AND right_at IS NOT NULL AND kind IN ('amt','rno') ORDER BY day, key").fetchall()
    if not L:
        return []
    by, out = {}, []
    for e in look(c, str(J.setting_fin("lab.journey.since", "") or J.today())[:10])[0]:      # with the bills not linked yet, as differ() sees them
        if e["bk"] and e["kind"] in PAID:
            by.setdefault(e["bk"], e["id"])
    for k, bk, kind, day, ours, lab in L:
        if bk in by:
            out.append(({"key": k, "bkey": bk, "kind": kind, "day": day, "ours": ours, "lab": lab}, by[bk]))
    return out


def stands(c, who, key):
    """The DTH staff: our entry is right. The line goes back to the lab, with who said so."""
    c.execute("UPDATE lab_fix SET right_at=NULL, right_by=NULL, kept_at=?, kept_by=? WHERE key=? AND kind IN ('amt','rno') AND right_at IS NOT NULL", (J.stamp(), who, key))


def set_kind(c, who, i, k):
    """One DTH entry, and reception's with it, becomes of another kind."""
    was, sid, bk = c.execute("SELECT e.kind, e.sample_id, COALESCE(e.bkey, m.bkey) FROM lab_collect e LEFT JOIN lab_match m ON m.sample_id=e.sample_id WHERE e.id=?", (i,)).fetchone()
    c.execute("UPDATE lab_collect SET kind=? WHERE id=?", (k, i))
    J.add_event(c, "dth_kind", who, sid, bk, value=k, detail=json.dumps({"entry": i, "was": was}))
    if sid:
        c.execute("UPDATE lab_sample SET kind=? WHERE id=? AND kind IN ('dth_ayushman','dth_tpa','dth_ipd')", (k, sid))


def near(a, b):
    """One digit wrong, missing or too many, or two neighbours exchanged."""
    a, b = a or "", b or ""
    if a == b or min(len(a), len(b)) < 3:
        return False
    if len(a) == len(b):
        x = [i for i in range(len(a)) if a[i] != b[i]]
        return len(x) == 1 or (len(x) == 2 and x[1] == x[0] + 1 and a[x[0]] == b[x[1]] and a[x[1]] == b[x[0]])
    if abs(len(a) - len(b)) != 1:
        return False
    s, t = sorted((a, b), key=len)
    return any(t[:i] + t[i + 1:] == s for i in range(len(t)))


def own_bill(e, B, used):
    """(its bill, the one that may be it): by the same IPD or slip on the entry's day or the two after it; else the one unclaimed bill whose IPD is nearly the same."""
    hi = (dt.date.fromisoformat(e["day"]) + dt.timedelta(days=2)).isoformat()
    here = [(k, b) for k, b in B.items() if e["day"] <= b["day"] <= hi and k not in used]
    for k, b in here:
        if (e["ipd"] and J.norm_num(b["ipd"]) == e["ipd"]) or (e["slip"] and J.norm_num(b["req"]) == e["slip"]):
            return k, None
    x = [k for k, b in here if e["ipd"] and family(b["company"]) and near(e["ipd"], J.norm_num(b["ipd"]))]
    y = [k for k in x if family(B[k]["company"]) == e["kind"]]
    x = y or x
    return None, x[0] if len(x) == 1 else None


def look(c, since):
    """(entries with .bk and .hint filled, the bills)."""
    E = entries(c, since)
    B = bills(c, since, (dt.date.fromisoformat(J.today()) + dt.timedelta(days=1)).isoformat())
    used = set(e["bk"] for e in E if e["bk"])
    for e in E:
        e["hint"] = None
        if not e["bk"] and not e["sid"]:
            e["bk"], e["hint"] = own_bill(e, B, used)
            if e["bk"]:
                used.add(e["bk"])
    return E, B


def number(e):
    return "IPD %s" % e["ipd"] if e["ipd"] else "Slip %s" % (e["slip"] or "")


def differ(c, since):
    """What lab_correct.differ adds: {key: {"bkey", "kind", "day", "ours", "lab"}}."""
    E, B = look(c, since)
    out, said = {}, set()
    seen = set(r[0] for r in c.execute("SELECT m.bkey FROM lab_match m JOIN lab_sample s ON s.id=m.sample_id WHERE m.bkey IS NOT NULL AND s.cancelled_at IS NULL AND s.receipt_no IS NOT NULL"))
    out.update(paid_lines(E, B, money(c), seen))
    for e in E:
        b = B.get(e["bk"])
        if b:
            said.add(e["bk"])
            if (b["net"] or 0) >= 0.5 and differs(e["kind"], b["company"]):
                out["%s|co" % e["bk"]] = {"bkey": e["bk"], "kind": "co", "day": b["day"], "ours": "%s · %s" % (NAME[e["kind"]], number(e)), "lab": NAME.get(family(b["company"])) or (b["company"] or "No company")}
        elif not e["bk"] and not e["sid"]:
            at = J.parse_t(e["at"])
            if at and J.now() - at >= dt.timedelta(hours=HOURS):
                h = B.get(e["hint"])
                out["entry|%d|nobill" % e["id"]] = {"bkey": "entry|%d" % e["id"], "kind": "nobill", "day": e["day"], "ours": "%s · %s" % (NAME[e["kind"]], number(e)),
                                                    "lab": "IPD %s?" % J.norm_num(h["ipd"]) if h else "No bill"}
    for bk, kind, ipd, slip in c.execute("SELECT m.bkey, s.kind, s.ipd_no, s.slip_no FROM lab_match m JOIN lab_sample s ON s.id=m.sample_id WHERE m.bkey IS NOT NULL AND s.cancelled_at IS NULL"
                                         " AND s.kind IN ('dth_opd','dth_ipd','dth_ayushman','dth_tpa') AND s.day>=?", (since,)).fetchall():
        b = B.get(bk)
        if b and bk not in said and (b["net"] or 0) >= 0.5 and differs(kind, b["company"]):
            out["%s|co" % bk] = {"bkey": bk, "kind": "co", "day": b["day"], "ours": "%s · %s" % (NAME[kind], number({"ipd": ipd, "slip": slip})), "lab": NAME.get(family(b["company"])) or (b["company"] or "No company")}
    return out


def entry_of(c, x, since):
    i = J.as_int(x["bkey"].split("|")[1]) if x["bkey"].startswith("entry|") else None
    E, B = look(c, since)
    e = next((y for y in E if y["id"] == i), None) if i else None
    return e, B.get(e["hint"]) if e else None


def card(c, x, since):
    """(the title, the note, the hint's IPD) of a line without a bill."""
    _e, h = entry_of(c, x, since)
    if not h:
        return "DTH sample without a bill", "Enter it in Labmate, or correct the IPD number there.", None
    return "DTH sample without a bill", "Labmate has IPD %s, %s, Lab No. %s, which DTH did not enter. Is it this patient?" % (J.norm_num(h["ipd"]), h["name"] or "", J.norm_num(h["lab"]) or "—"), J.norm_num(h["ipd"])


def indoor_swap(x):
    """May 'Labmate is right' be said of the company? Only between the three indoor ones: a patient whose kind was changed."""
    n = [NAME[k] for k in INDOOR]
    return x["kind"] == "co" and x["lab"] in n and (x["ours"] or "").split(" · ")[0] in n


def act(c, who, x, a, since):
    """same: the entry is the bill of the hint (its IPD number corrected). drop: no such sample came. ours: the kind is the one Labmate has."""
    if a == "ours":
        if not indoor_swap(x):
            raise ValueError("This one is corrected in Labmate.")
        k = next(y for y in INDOOR if NAME[y] == x["lab"])
        sid = c.execute("SELECT sample_id FROM lab_match WHERE bkey=?", (x["bkey"],)).fetchone()
        sid = sid[0] if sid else None
        for i, was in c.execute("SELECT id, kind FROM lab_collect WHERE state<>'cancelled' AND (bkey=? OR (sample_id IS NOT NULL AND sample_id=?))", (x["bkey"], sid)).fetchall():
            c.execute("UPDATE lab_collect SET kind=? WHERE id=?", (k, i))
            J.add_event(c, "dth_kind", who, sid, x["bkey"], value=k, detail=json.dumps({"entry": i, "was": was}))
        if sid:
            c.execute("UPDATE lab_sample SET kind=? WHERE id=? AND kind IN ('dth_ayushman','dth_tpa','dth_ipd')", (k, sid))
        c.commit()
        return
    if x["kind"] != "nobill":
        raise ValueError("Unknown.")
    e, h = entry_of(c, x, since)
    if not e:
        raise ValueError("This is already corrected. Please open the page again.")
    if a == "drop":
        c.execute("UPDATE lab_collect SET state='cancelled', cancelled_at=?, cancelled_by=? WHERE id=?", (J.stamp(), who, e["id"]))
        J.add_event(c, "dth_no_sample", who, None, x["bkey"], value=number(e))
    else:
        if not h:
            raise ValueError("Labmate has changed. Please open the page again.")
        bk = J.bkey(h["src"], h["ref"])
        s = c.execute("SELECT sample_id FROM lab_match WHERE bkey=?", (bk,)).fetchone()
        c.execute("UPDATE lab_collect SET ipd_no=?, state='arrived', sample_id=?, bkey=?, bill_day=?, arrived_by=?, arrived_at=? WHERE id=?",
                  (J.norm_num(h["ipd"]), s[0] if s else None, bk, h["day"], who, J.stamp(), e["id"]))
        J.add_event(c, "dth_same", who, s[0] if s else None, bk, value=J.norm_num(h["ipd"]), detail=json.dumps({"entry": e["id"], "was": e["ipd"]}))
    c.commit()


def changed_kind(c, kind, ipd):
    """Asked at the DTH entry itself: this IPD stood as another kind till now (its last DTH entry, else its last bill)."""
    if kind not in INDOOR or not ipd:
        return None
    d = (dt.date.fromisoformat(J.today()) - dt.timedelta(days=60)).isoformat()
    r = c.execute("SELECT kind FROM lab_collect WHERE ipd_no=? AND state<>'cancelled' AND day>=? AND kind IN ('dth_ipd','dth_ayushman','dth_tpa') ORDER BY id DESC LIMIT 1", (ipd, d)).fetchone()
    was = r[0] if r else None
    if not was:
        b = c.execute("SELECT company FROM bills WHERE cancelled=0 AND ipd_no=? AND bill_date>=? ORDER BY bill_date DESC, refno DESC LIMIT 1", (ipd, d)).fetchone()
        was = family(b[0]) if b else None
    if was not in INDOOR or was == kind:
        return None
    return "IPD %s अब तक %s में था, अभी %s चुना है। मरीज़ सच में बदल गया है तो Save दोबारा।" % (ipd, J.KIND_EN[was], J.KIND_EN[kind])

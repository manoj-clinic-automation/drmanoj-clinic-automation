#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""bill_lines.py -- S1436_BILL_LINES (17-Dec-2026, Sanjeevni session 718).

THE OWNER, 17-Dec-2026 13:14 IST, on the Purchase bills page: "marg lines required like yuvika bills"; "ess kay like issues can be mrp or pack
change reasons, scan can flag these before amir enters, so he is alert ... whatever the data says, till only scan - its provisional, after marg
its matched or flagged, as per the entry".

ONE reader of a bill's lines, in two moments:
  BEFORE Marg (before):  a scanned line against the LAST bill of the same medicine in Marg -- a new pack, a changed rate, a changed MRP when the
                         reading carries one.  Provisional: a warning for Amir (Hinglish) and for the owner, never a difference.
  AFTER  Marg (compare): each scanned line beside Marg's line -- pack, paid quantity, free goods, rate, GST -- and what is wrong, or 'agrees'.
A free-goods line printed apart on the paper (quantity 0, amount 0, or the same medicine again at no price) belongs to the paid line.
What could not be read is never called a difference.  READS ONLY: no table, no setting, nothing written, nothing into stock.
"""
import datetime as dt
import re

KIT = "S1436_BILL_LINES"                                      # S1528 (21-Dec-2026, F-2339): quantity differs, money agrees -> scan unclear, never Agrees
RATE_PCT = 3.0                                                # two rates this near are one rate
RATE_UP_PCT = 5.0                                             # before Marg: a rise this big is said (a fall is a dealer's scheme, not a new MRP)
FORMS = {"TAB", "TABS", "TABLET", "TABLETS", "CAP", "CAPS", "CAPSULE", "CAPSULES", "INJ", "INJECTION", "SYP", "SYRUP", "SACHET", "LOT"}
VOL = r"(?:ML|GM|GMS|G|MG|LTR|L)\b"


def _f(v):
    try:
        return None if v is None or str(v).strip() == "" else float(str(v).replace(",", "").replace("\u20b9", ""))
    except ValueError:
        return None


def rs(v):
    v = float(v)
    s = "%d" % round(v) if abs(v - round(v)) < 0.005 else "%.2f" % v
    neg, s = s.startswith("-"), s.lstrip("-")
    a, _, b = s.partition(".")
    if len(a) > 3:
        h, t = a[:-3], a[-3:]
        p = []
        while h:
            p.insert(0, h[-2:])
            h = h[:-2]
        a = ",".join(p + [t])
    return ("-" if neg else "") + "\u20b9" + a + ("." + b if b else "")


def g(v):
    return "%g" % v if v is not None else "\u2014"


def _pack_in(text, loose):
    u = str(text or "").upper()
    m = re.search(r"(\d+)\s*[X*]\s*(\d+)\s*(%s)?" % VOL, u)
    if m:
        return None if m.group(3) else int(m.group(2))
    m = re.search(r"\b(\d+)\s*['\u2019;]\s*S?(?![0-9A-Z])", u) or (re.fullmatch(r"\s*(\d+)\s*(?:S|T|TAB|TABS|CAP|CAPS)\.?\s*", u) if loose else None)
    return int(m.group(1)) if m else None


def pack_n(pack, name=""):
    """Tablets in the unit that is counted: '1*15' 15 . '10X15' 15 . "15'" 15 . '10S' 10 . in a name "30'S" 30; None when not said (30GM, 2ML, EACH)."""
    n = _pack_in(pack, True)
    n = n if n is not None else _pack_in(name, False)
    return n if n and 0 < n <= 200 else None


def words(name):
    """The medicine's own words, joined: pack words and TAB / CAP put aside -- 'ONKET DT 15'' and 'ONKET DT TAB' are one; PRETOL-4 stays 4."""
    u = str(name or "").upper()
    u = re.sub(r"<[^>]*>", " ", u)
    u = re.sub(r"^\s*\d+\s*\|\s*", " ", u)                     # a row number read with the name: '196 | MEETRAX'
    u = re.sub(r"\d+\s*[X*]\s*\d+\s*[A-Z]*\.?", " ", u)
    u = re.sub(r"\b\d+\s*['\u2019;]\s*S?(?![0-9A-Z])", " ", u)
    u = re.sub(r"\s\d{1,2}[ST]\s*$", " ", u)                   # Marg's own '... 15T', '... 6T'
    u = re.sub(r"\b(\d+)\s*MG\b", r"\1", u)
    u = re.sub(r"([A-Z])\.(?=[A-Z])", r"\1", u)                # D.F.O -> DFO
    return "".join(w for w in re.findall(r"[A-Z0-9]+", u) if w not in FORMS)


def ddmon(d):
    try:
        x = dt.date.fromisoformat(str(d)[:10])
        return "%d-%s" % (x.day, x.strftime("%b"))
    except ValueError:
        return str(d or "")


class Past(object):
    """The last Marg bills of the last 400 days, read once per page: one row per medicine line in force (cur = 1)."""

    def __init__(self, con):
        self.con, self.by_dealer, self.memo = con, {}, {}
        day = (dt.date.today() - dt.timedelta(days=400)).isoformat()
        for r in con.execute("SELECT supplier_norm, bill_no, bill_date, item, packing, qty, free, rate_p, tax, discount_pct FROM purchase_line "
                             "WHERE cur=1 AND direction='PURCHASE' AND bill_date >= ? ORDER BY bill_date, id", (day,)):
            d = dict(dealer=r[0], bill_no=r[1], date=str(r[2])[:10], item=r[3], packing=r[4], pack=pack_n(r[4]), qty=_f(r[5]), free=_f(r[6]),
                     rate=(_f(r[7]) or 0) / 100.0, tax=_f(r[8]) or 0.0, disc=_f(r[9]) or 0.0, w=words(r[3]))
            self.by_dealer.setdefault(r[0], []).append(d)

    def _same(self, dealer, printed, item):
        k = (dealer, printed, item)
        if k not in self.memo:
            v = False
            try:
                import bill_name as BN                        # noqa: PLC0415 -- the one reader of a dealer's spelling
                v = BN.verdict(self.con, dealer, printed, item) == "yes"
            except Exception:                                 # noqa: BLE001
                v = False
            self.memo[k] = v
        return self.memo[k]

    def last(self, dealer, printed, before, not_bill=None):
        """The newest earlier line of this medicine from this dealer; None when the dealer never sent it (another dealer's price is no yardstick)."""
        rows = [r for r in self.by_dealer.get(dealer, []) if r["date"] < str(before)[:10] and r["bill_no"] != not_bill]
        w = words(printed)
        hit = [r for r in rows if r["w"] == w]
        if not hit:
            names = {r["item"] for r in rows}
            ok = {n for n in names if self._same(dealer, printed, n)}
            hit = [r for r in rows if r["item"] in ok]
        return hit[-1] if hit else None

    def usual_tax(self, dealer, before, not_bill=None):
        """The GST most of this dealer's lines of the last 60 bills carry (Kedar's carry none), or 0."""
        t = [r["tax"] for r in self.by_dealer.get(dealer, []) if r["date"] <= str(before)[:10] and r["bill_no"] != not_bill][-60:]
        if len(t) < 3:
            return 0.0
        top = max(set(t), key=t.count)
        return top if t.count(top) >= 0.6 * len(t) else 0.0


def merge_free(lines):
    """The paper's lines with a free-goods line folded into its paid line -> new dicts with paid, free_read (None = not read)."""
    out = []
    for l in lines or []:
        q, a = _f(l.get("qty")), _f(l.get("amount"))
        fr = _f(l.get("free"))
        d = dict(l, paid=q, free_read=fr, free_line=False)
        if (a is not None and abs(a) < 0.005) or (a is None and q is not None and abs(q) < 0.005):   # S1439: a zero line with its amount left blank too
            host = next((o for o in reversed(out) if words(o["name"]) == words(l.get("name")) and (_f(o.get("amount")) or 0) > 0), None)
            if host is not None:
                host["free_line"] = True
                add = fr if fr else (q if q else None)         # S1439: nothing read on it -> free goods there are, their number is not read
                host["free_unread"] = host.get("free_unread") or not add
                if add:
                    host["free_read"] = (host["free_read"] or 0) + add
                continue
        out.append(d)
    return out


def fold(paper, marg):
    """One medicine on a different number of lines on the two sides (two batches in Marg, one line on the paper, or the other way round) is one
    line on each: quantities, free goods and amounts added.  -> (paper, marg), in their order."""
    def count(ls):
        c = {}
        for l in ls:
            c.setdefault(words(l["name"]), []).append(l)
        return c
    cp, cm = count(paper), count(marg)
    odd = {w for w in cp if w in cm and len(cp[w]) != len(cm[w])}
    if not odd:
        return paper, marg

    def one(ls, keys):
        out, done = [], {}
        for l in ls:
            w = words(l["name"])
            if w in odd and w in done:
                h = done[w]
                for k in keys:
                    a, b = _f(h.get(k)), _f(l.get(k))
                    h[k] = None if a is None and b is None else (a or 0) + (b or 0)
                for k in ("free_line", "free_unread", "free_doubt", "qty_doubt"):      # S1439
                    h[k] = h.get(k) if h.get(k) is not None else l.get(k)
                continue
            d = dict(l)
            if w in odd:
                done[w] = d
            out.append(d)
        return out
    return one(paper, ("qty", "paid", "free_read", "amount")), one(marg, ("qty", "paid", "free", "amount"))


# ------------------------------------------------------------------ before Marg
def before(past, dealer, line, day, not_bill=None):
    """Provisional: what is new on this scanned line against the last bill -> [dict(kind, en, hi)] ([] = nothing new, or never bought before)."""
    p = past.last(dealer, line.get("name"), day, not_bill)
    if p is None:
        return []
    out = []
    mrp = _f(line.get("mrp"))                                  # the scanner does not read it today; said by itself the day it does
    new_mrp = ("MRP %s" % rs(mrp)) if mrp else "Nayi MRP strip se dekh kar"
    sp, lp, rate, was = pack_n(line.get("pack"), line.get("name")), p["pack"], _f(line.get("rate")), p["rate"]
    if sp and lp and sp != lp and not (rate and was and abs(rate / was - 1) * 100 < RATE_PCT):   # one price at two "packs" is a label (POWERGESIC 1'S / 2)
        en = "New pack: %d in a strip, last time %d (%s)" % (sp, lp, ddmon(p["date"]))
        hi = "NAYA PACK: %d ki strip (pehle %d ki thi). Marg mein %d wala item chuniye; purane item ka pack mat badliye" % (sp, lp, sp)
        if rate and was:
            a, b = rate / sp, was / lp
            c = (a / b - 1) * 100 if b else 0
            en += "; rate per tablet %s, was %s (%s%.0f%%)" % (rs(round(a, 2)), rs(round(b, 2)), "+" if c >= 0 else "-", abs(c))
        out.append(dict(kind="pack", en=en, hi=hi + ". %s daaliye" % new_mrp))
    elif rate and was and (not sp or not lp or sp == lp) and (rate / was - 1) * 100 >= RATE_UP_PCT:
        c = (rate / was - 1) * 100
        out.append(dict(kind="rate", en="Rate up %.0f%%: %s, last time %s (%s); the MRP may have changed" % (c, rs(rate), rs(was), ddmon(p["date"])),
                        hi="RATE BADLA: %s (pehle %s). %s daaliye" % (rs(rate), rs(was), new_mrp)))
    if not p["tax"] and (not sp or not lp or sp == lp):        # the Marg item itself carried no GST last time: the next bill would come out short again
        t = past.usual_tax(dealer, day, p["bill_no"])
        if t:
            out.append(dict(kind="gst", en="GST was 0%% on this item in Marg last time (bill %s); this dealer's bills carry %g%%" % (p["bill_no"], t),
                            hi="GST %g%% lagaiye: pichhli baar Marg mein is item par GST 0%% tha" % t))
    return out


# ------------------------------------------------------------------ after Marg
def paper_qty(a):
    """The paper's quantity as the page says it: '25 + 5 free'; what was not read is said. S1439."""
    q = "not read" if a.get("paid") is None and a.get("qty") is None else g(a.get("paid") if a.get("paid") is not None else a["qty"])
    fr = a.get("free_read")
    if fr:
        return "%s + %s free" % (q, g(fr))
    return q + " + free goods, number not read" if a.get("free_unread") else q


UNSURE_HI = "Scan saaf nahi padha, bill dekh kar milaiye"


def _unsure(en):
    """The scan and not Marg is the one in doubt: for a look at the paper, never a fault of Marg's. S1439."""
    return dict(state="unsure", kind="doubt", en="Scan unclear: " + en + " Look at the paper.", hi=UNSURE_HI)


def check(past, bill, a, m, gap=None, agree=False):
    """One paired line (a: the paper's, m: Marg's; either may be None) -> dict(state 'bad' | 'unsure' | 'ok', en, hi, kind).
    agree (S1439): the bill's total is the same on both sides -- then a line whose MONEY differs was misread by the scan."""
    if agree and (a is None or m is None):
        return _unsure("the bill's total agrees with Marg, so this line's name was probably misread.")
    if m is None:
        return dict(state="bad", kind="missing_marg", en="Not in Marg", hi="")
    if a is None:
        return dict(state="bad", kind="missing_paper", en="Not on the paper", hi="")
    bad, note = [], []
    qdoubt = None                                             # S1528 (F-2339): the quantities differ while the money agrees
    sp, mp = pack_n(a.get("pack"), a.get("name")), pack_n(m.get("packing"))
    ar, mr = _f(a.get("rate")), _f(m.get("rate"))
    if sp and mp and sp != mp:
        p = past.last(bill.get("supplier_norm"), m.get("name"), bill.get("bill_date"), bill.get("bill_no"))
        label = p is not None and p["pack"] == mp and p["rate"] and ar and abs(ar / p["rate"] - 1) * 100 < RATE_PCT   # Marg's usual pack at its usual price
    else:
        label = True
    if not label:
        bad.append(("pack", "Pack: the bill says %d, Marg has %d" % (sp, mp), "Pack: bill par %d, Marg mein %d" % (sp, mp)))
    sq, paid, free = a.get("paid"), m.get("paid"), m.get("free") or 0
    am, mm = _f(a.get("amount")), _f(m.get("amount"))
    if sq and paid is not None and abs(sq - paid) > 0.01 and abs(sq - paid - free) > 0.01 and (am is None or mm is None or abs(am - mm) > 2):
        if gap is None and paid > sq and (am is None or mm is None or abs(am - mm) <= 0.02 * max(abs(am), abs(mm))):      # the bill's total agrees: the extra
            # ones cost nothing -- S1439: only when this line's money agrees too
            qdoubt = (sq, paid)                               # S1528 (F-2339): never 'Agrees' -- the paper is looked at (CROCAL 20 / 25)
        else:
            bad.append(("qty", "Quantity: the bill says %s, Marg has %s" % (g(sq), g(paid)), "Quantity: bill par %s, Marg mein %s" % (g(sq), g(paid))))
    elif sq and paid is not None and abs(sq - paid) > 0.01 and abs(sq - paid - free) > 0.01:    # S1528 (F-2339): the line's money is Marg's to the
        qdoubt = (sq, paid)                                   # rupee, the quantity is not -- never 'Agrees' (CROCAL 20 / 25)
    if ar and mr and not bad and abs(ar / mr - 1) * 100 >= RATE_PCT and (am is None or mm is None or abs(am - mm) > 2):
        bad.append(("rate", "Rate: the bill says %s, Marg has %s" % (rs(ar), rs(mr)), "Rate: bill par %s, Marg mein %s" % (rs(ar), rs(mr))))
    if gap is not None and gap > 2 and m.get("tax") is not None and not m["tax"] and mm:
        t = past.usual_tax(bill.get("supplier_norm"), bill.get("bill_date"), bill.get("bill_no"))
        if t and abs(mm * t / 100.0 - gap) <= max(3.0, gap * 0.02):
            bad.append(("gst", "GST is 0%% in Marg; this dealer's bills carry %g%%. That is the whole %s" % (t, rs(round(gap))),
                        "GST %g%% lagaiye: Marg mein is item par GST 0%% hai" % t))
    if agree and bad and am is not None and mm is not None and abs(am - mm) > max(2.0, 0.02 * max(abs(am), abs(mm))):
        return _unsure("it reads %s%s on this line and Marg has %s, yet the bill's total agrees." % (
            rs(am), "" if not bad[0][0] == "pack" else ", pack %d," % sp, rs(mm)))
    if a.get("qty_doubt") is not None and bad and bad[0][0] == "qty":
        return _unsure("two readings give quantity %s and %s; Marg has %s." % (g(sq), g(_f(a["qty_doubt"])), g(paid)))
    fp = _f(a.get("free_read"))
    if fp and not bad and sq and paid is not None and abs(fp - free) > 0.01 and abs(paid + free - sq - fp) <= 0.01:      # S1439 (Deepam 772): the same
        note.append("%s free on the bill, entered in Marg as bought; the number of strips and the money agree" % g(fp))   # strips in all, only the column differs
    elif a.get("free_doubt") is not None and abs((_f(a.get("free_read")) or 0) - free) > 0.01:
        if abs(_f(a["free_doubt"]) - free) > 0.01 or bad:
            return _unsure("two readings give %s and %s free; Marg has %s." % (g(_f(a.get("free_read")) or 0), g(_f(a["free_doubt"])), g(free)))
        note.append("%s free, also on the bill" % g(free))
    elif free:
        if a.get("free_line") or a.get("free_read"):
            fr = a.get("free_read")
            if fr and abs(fr - free) > 0.01:
                bad.append(("free", "Free: the bill says %s, Marg has %s" % (g(fr), g(free)), "Free: bill par %s, Marg mein %s" % (g(fr), g(free))))
            elif fr:
                note.append("%s free, also on the bill" % g(free))
            else:
                note.append("free goods are on the bill too, their number not read")
        elif sq and paid is not None and abs(sq - paid - free) <= 0.01:
            note.append("%s free in Marg, counted in the bill's quantity" % g(free))
        elif a.get("free_read") is None:
            note.append("Marg has %s free; not read on the scan" % g(free))
        else:
            return _unsure("it reads no free goods on this line; Marg has %s free." % g(free)) if not bad else \
                dict(state="bad", kind=bad[0][0], en="; ".join(x[1] for x in bad) + ". Marg has %s free; the scan reads none" % g(free), hi=". ".join(x[2] for x in bad))
    elif a.get("free_line") or a.get("free_read"):
        bad.append(("free", "Free: the bill has %s free, Marg has none" % (g(a["free_read"]) if a.get("free_read") else "goods"),
                    "Bill par %sfree hai, Marg mein free nahi chadha" % ((g(a["free_read"]) + " ") if a.get("free_read") else "maal ")))
    if bad:
        free_word = next((" " + n[0].upper() + n[1:] + "." for n in note if "free" in n), "")      # S1439: the free goods are said beside a fault too
        return dict(state="bad", kind=bad[0][0], en="; ".join(b[1] for b in bad) + ("." + free_word if free_word else ""), hi=". ".join(b[2] for b in bad))
    if qdoubt:                                                # S1528 (F-2339): a different quantity is never 'Agrees'
        return _unsure("it reads quantity %s, Marg has %s; the line's money agrees with Marg, so Marg is probably right."
                       % (g(qdoubt[0]), g(qdoubt[1])))
    for n in before(past, bill.get("supplier_norm"), a, bill.get("bill_date"), bill.get("bill_no")):
        if n["kind"] == "gst":
            continue
        note.insert(0, ("New pack, entered right" if n["kind"] == "pack" else n["en"]))
    return dict(state="ok", kind="", en="Agrees" + ("" if not note else " \u00b7 " + " \u00b7 ".join(note)), hi="")


def marg_detail(con, bill, lines):
    """Marg's own pack, paid, free, rate, discount and GST laid on the lines the page already reads (dict name, qty = paid + free, amount)."""
    rows = [dict(zip(("item", "packing", "qty", "free", "rate_p", "disc", "tax", "net"), r)) for r in con.execute(
        "SELECT item, packing, qty, free, rate_p, discount_pct, tax, net_amount_p FROM purchase_line WHERE supplier_norm=? AND bill_no=? AND bill_date=? "
        "AND direction='PURCHASE' ORDER BY id DESC", (bill["supplier_norm"], bill["bill_no"], bill["bill_date"]))]
    for l in lines:
        r = next((r for r in rows if r["item"] == l["name"] and abs((_f(r["qty"]) or 0) + (_f(r["free"]) or 0) - (l.get("qty") or 0)) < 0.01
                  and abs((_f(r["net"]) or 0) / 100.0 - (l.get("amount") or 0)) < 0.02), None)
        if r:
            l.update(packing=r["packing"], paid=_f(r["qty"]) or 0.0, free=_f(r["free"]) or 0.0, rate=(_f(r["rate_p"]) or 0) / 100.0, disc=_f(r["disc"]) or 0.0,
                     tax=_f(r["tax"]) or 0.0)
    return lines

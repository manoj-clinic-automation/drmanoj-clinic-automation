#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""strength_check.py -- S1188_STRENGTH_CHECK (08-Dec-2026, Sanjeevni session 655; S653_PACK_STRENGTH_PLAN kit E4; the owner's words of 08-Dec
06:10 / 06:14 / 06:17, 'All ok' 06:42 on mock-up v1.1 https://claude.ai/artifact/PzM685iq93kSFB5g6ks6Zg, 'Go' 09:19).

A MEDICINE SOLD IN TWO STRENGTHS OR SIZES (Marg names alike but for one number: POWERGESIC 100 / 200 PATCH, JARDIANCE 10 / 25, PRETOL-4 / 8 /
-16, LEUKOCREPE 6 / 8 CM ...; or, the orthotics -- his 09:31 -- alike but for one size word: KNEE SUPPORT M / L / XL HINGED, ANKLE BINDER
M / L / XL TYNOR, SHOULDER IMMOB L / XL / XXL UNISON ...). Two checks, each raised once on the alert road (pharm_alert.py, S1185):

  A. THE BILL SCAN vs THE DEALER'S OPEN ORDERS (S1413, his word 16-Dec 14:23: one bill may bring two orders -- PRETOL 8 of 07-12 and
     PRETOL-4 of 12-12 on B-0443) -- a scan tied to an order (order_scan_tie) reads a strength of that medicine that NONE of the dealer's
     orders still open at the scan asked for (open_orders). An open alert is judged again at every pass: one that no longer stands is
     withdrawn, its reason kept.
     Reception: '<medicine>: box Darpan ko dikhaiye' + 'Dikha diya'. Darpan: 'box check kijiye' + 'Box sahi hai' / 'Dealer ko wapsi'. Him: the red box, Noted,
     'Put in the return box'. A 'Dealer ko wapsi' tap or his button puts the line in the return box (purchase_return, reason 'wrong')
     as soon as Marg holds the bill's line of that strength -- until then the wish waits and this file's scan puts it in when the line
     comes. NEVER an automatic return: kept unless someone taps.
  B. AMIR'S MARG ENTRY vs THE BILL SCAN -- a Marg bill linked to its scan (purchase_scan_link) where the scan reads a strength or size
     that Marg's lines of the bill do not carry (a line the scan missed is not Amir's). By itself -- no look or tap of his needed (his
     09:46-09:59: his 'Where Marg differs' card stays as it is). Amir: 'Bill dekh kar Marg sahi kijiye' (no button). Darpan (his 09:46):
     '<medicine>: shelf par M hai, Marg mein L — dekh kar bechiye' + 'Dekh liya'. Him: the red box. Amir's step closes
     only when Marg's current lines of the bill read the scan's strength or size and no longer the wrong one.

A scan line's strength counts only when exactly one strength of the family is written in it as a word of its own (a pack word such as
"10'S" is not a strength); a size only when every other word of the family is in the line, in any order, with exactly one size word. Switch: setting strength.on ('1' on). strength.since: older scans and bills are not judged. Off-switch files
/root/finance/_off/ALL_OFF and STRENGTH_OFF stop the scan. Writes its own table strength_case, its settings, the alert road's rows through
pharm_alert, and return-box lines only through purchase_return.act on a person's tap.
"""
import datetime as dt
import json
import os
import re
import sqlite3
import sys

KIT = "S1188_STRENGTH_CHECK"
KIND_A, KIND_B = "strength", "strength_marg"
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import pharm_alert as PA                                           # noqa: E402 -- the road (S1185), beside this file

LIVE_DB = os.environ.get("FINANCE_DB", os.path.join(HERE, "finance.db"))
OFF_DIR = os.environ.get("STRENGTH_OFF_DIR", os.path.join(HERE, "_off"))
WHO = "system:S1188"
SCAN_READER = None                                                 # the walk: sid -> [names]
CLOCK = None
NUM = re.compile(r"^\d+(\.\d+)?$")
SCHEMA = (
    "CREATE TABLE IF NOT EXISTS strength_case (id INTEGER PRIMARY KEY, kind TEXT NOT NULL, key TEXT UNIQUE NOT NULL, fam TEXT NOT NULL, "
    "sid INTEGER, bill_id INTEGER, order_id INTEGER, dealer TEXT, ordered TEXT, scanned TEXT, marg TEXT, alert_id INTEGER, "
    "want_return_by TEXT, want_return_at TEXT, returned_at TEXT, return_ref TEXT, found_at TEXT NOT NULL)",
)
SETTINGS = (("strength.on", "1", "S1188: a medicine of two strengths -- the scan vs the order and Marg vs the scan on the alert road; '0' off"),
            ("strength.since", "2026-12-01", "S1188: scans tied and Marg bills dated before this day are not judged"))


def now():
    return (CLOCK or dt.datetime.now()).replace(microsecond=0)


def stamp(t=None):
    return (t or now()).isoformat(timespec="seconds")


def dmy(s):
    s = str(s or "")[:10]
    return "%s-%s" % (s[8:10], s[5:7]) if re.match(r"^\d{4}-\d{2}-\d{2}$", s) else ""


def ensure(con):
    for s in SCHEMA:
        con.execute(s)
    for k, v, n in SETTINGS:
        con.execute("INSERT OR IGNORE INTO setting (key, value, note) VALUES (?,?,?)", (k, v, n))
    con.commit()


def on(con):
    return PA._table(con, "strength_case") and PA.setting(con, "strength.on", "0").strip() == "1" and PA.on(con)


def _off():
    for name in ("ALL_OFF", "STRENGTH_OFF"):
        if os.path.exists(os.path.join(OFF_DIR, name)):
            return name
    return ""


def dealer_word(s):
    w = str(s or "").strip().split()
    return w[0].title() if w else ""


def toks(name):
    return re.sub(r"[-/,()]", " ", str(name or "").upper()).split()


def fam_name(fk):
    return LABEL.get(fk) or " ".join(t for t in fk.split() if t != "#")


def _ord(x):
    return (0, float(x)) if NUM.match(str(x)) else (1, SIZES.index(x) if x in SIZES else 99)


def fmt(s):
    return " / ".join(sorted(s, key=_ord))


# ====================================================================== the families
SIZES = ("XS", "S", "M", "L", "XL", "XXL", "XXXL")
SIZE_WORDS = {"XS": "XS", "S": "S", "M": "M", "L": "L", "XL": "XL", "XXL": "XXL", "XXXL": "XXXL", "SMALL": "S", "MEDIUM": "M", "LARGE": "L"}
LABEL = {}                                                         # family key -> the words shown ('KNEE SUPPORT HINGED')
MEMBER = {}                                                        # every Marg name -> (family key, strength or size), two spellings of one size both


def size_toks(name):
    """A name's words for the size families: 'L S' (a lumbo-sacral belt) one word; a pack count ("10'S", "1'S") dropped."""
    t = re.sub(r"[^A-Z0-9.']+", " ", str(name or "").upper()).split()
    out, i = [], 0
    while i < len(t):
        if t[i] == "L" and i + 1 < len(t) and t[i + 1] == "S":
            out.append("LS")
            i += 2
            continue
        if not re.match(r"^\d+(\.\d+)?'?S$", t[i]):
            out.append(t[i].replace("'", ""))
        i += 1
    return out


SIDE_WORDS = {"RT": "~R", "RIGHT": "~R", "LT": "~L", "LF": "~L", "LEFT": "~L"}


def _pfx(words):
    """The words that make a family: three letters of each (a number never), and the side (right / left) when the name has one."""
    return frozenset([w[:3] for w in words if len(w) >= 3 and w not in SIDE_WORDS and not re.match(r"^\d", w)]
                     + [SIDE_WORDS[w] for w in words if w in SIDE_WORDS])


def families(con):
    """{family key: {strength or size: Marg name}} -- names alike but for one number ('POWERGESIC # PATCH': 100 / 200) or, for the
    orthotics, alike but for one size word ('SIZE:HIN KNE SUP': M / L / XL -- the key is the other words, in any order, so the dealer's
    and Marg's word orders meet). Two members or more."""
    names = {r[0] for r in con.execute("SELECT DISTINCT item FROM purchase_line")}
    if PA._table(con, "stock_snapshot"):
        names |= {r[0] for r in con.execute("SELECT DISTINCT item FROM stock_snapshot")}
    fam = {}
    for n in names:
        t = toks(n)
        idx = [i for i, x in enumerate(t) if NUM.match(x)]
        if len(idx) == 1 and idx[0] > 0:
            k = " ".join(t[:idx[0]] + ["#"] + t[idx[0] + 1:])
            fam.setdefault(k, {})[t[idx[0]]] = n
            MEMBER[n] = (k, t[idx[0]])
            LABEL.setdefault(k, " ".join(x for x in k.split() if x != "#"))
            continue
        w = size_toks(n)
        sz = [i for i, x in enumerate(w) if x in SIZE_WORDS]
        if len(sz) == 1 and sz[0] > 0:
            rest = w[:sz[0]] + w[sz[0] + 1:]
            px = _pfx(rest)
            if len(px) >= 2:
                k = "SIZE:" + " ".join(sorted(px))
                fam.setdefault(k, {})[SIZE_WORDS[w[sz[0]]]] = n
                MEMBER[n] = (k, SIZE_WORDS[w[sz[0]]])
                LABEL.setdefault(k, " ".join(rest))
    return {k: v for k, v in fam.items() if len(v) > 1}


def of_marg(fams, item):
    """A Marg name -> (family key, strength or size) or None."""
    m = MEMBER.get(item)
    if m and m[0] in fams:
        return m
    for k, v in fams.items():
        for s, n in v.items():
            if n == item:
                return k, s
    return None


def of_scan(fams, name):
    """A scan line's name -> (family key, strength or size).
    Strengths: the family's first word is the line's first word and exactly one of its strengths stands as a word of its own (a number
    glued to a unit, '200MG', counts; a pack word, "10'S", never). Sizes: every word of the family (three letters each, any order) is in
    the line and exactly one size word is. More than one family fits -> the one with the most words; a tie -> None."""
    t = toks(name)
    if not t:
        return None
    nums = set()
    for x in t:
        if re.match(r"^\d+(\.\d+)?'?S$", x):
            continue
        m = re.match(r"^(\d+(?:\.\d+)?)(MG|ML|MCG|G|CM|IU)?$", x)
        if m:
            nums.add(m.group(1))
    w = size_toks(name)
    szs = {SIZE_WORDS[x] for x in w if x in SIZE_WORDS}
    px = _pfx(w)
    hits = []
    for k, v in fams.items():
        if k.startswith("SIZE:"):
            need = set(k[5:].split())
            if need <= px and len(szs) == 1:
                s = next(iter(szs))
                if s in v:
                    hits.append((len(need), k, s))
            continue
        if k.split()[0] != t[0]:
            continue
        got = [s for s in v if s in nums]
        if len(got) == 1:
            hits.append((100, k, got[0]))
    if not hits:
        return None
    hits.sort(reverse=True)
    if len(hits) > 1 and hits[0][0] == hits[1][0] and hits[0][1:] != hits[1][1:]:
        return None
    return hits[0][1], hits[0][2]


def scan_names(sid):
    if SCAN_READER is not None:
        return SCAN_READER(sid)
    import provisional_s781 as P7                                  # noqa: PLC0415 -- the scan's read lines, assets.db read only
    return [str(x.get("name") or "") for x in P7.scan_lines(int(sid))]


def marg_lines(con, bill_id):
    """Marg's CURRENT lines of a bill (purchase_line_now) -> [dict(item, qty, batch, supplier_norm)]."""
    b = con.execute("SELECT supplier_norm, bill_no, bill_date FROM purchase_bill WHERE id=?", (int(bill_id),)).fetchone()
    if not b:
        return []
    t = "purchase_line_now" if PA._table(con, "purchase_line_now") or con.execute(
        "SELECT 1 FROM sqlite_master WHERE type='view' AND name='purchase_line_now'").fetchone() else "purchase_line"
    return PA._rows(con, "SELECT item, qty, batch, supplier_norm FROM %s WHERE supplier_norm=? AND bill_no=? AND bill_date=? "
                         "AND COALESCE(direction,'PURCHASE')='PURCHASE'" % t, (b[0], b[1], b[2]))


def _sets(fams, pairs):
    out = {}
    for p in pairs:
        if p:
            out.setdefault(p[0], set()).add(p[1])
    return out


# ====================================================================== the dealer's open orders (S1413)
LOOK_DAYS = 30                                                     # the order book's own look-back
LATE_DAYS = 7                                                      # a line dropped as not supplied still explains goods this many days later


def _paper_of(con, sn, bill_no):
    """The scan a dealer's Marg bill is paired with, or None."""
    r = con.execute("SELECT k.asset_bill_id FROM purchase_scan_link k JOIN purchase_bill b ON b.id=k.bill_id WHERE b.supplier_norm=? AND b.bill_no=? "
                    "ORDER BY k.linked_at DESC LIMIT 1", (sn, str(bill_no or ""))).fetchone()
    return int(r[0]) if r else None


def open_orders(con, sn, oid, sid, scan_day):
    """The order-book lines of this dealer that were still open when the scan came -- placed on or before its day, within LOOK_DAYS: the
    tied order's own lines; every line not yet come, or that came on this very paper (or on a Marg bill with no scan yet); a line the window dropped as 'not supplied' /
    'not needed now' up to LATE_DAYS before. Never a line that had already come, was ordered again, cancelled, or said never to come."""
    try:
        d1 = dt.date.fromisoformat(scan_day)
    except ValueError:
        return PA._rows(con, "SELECT item, vendor, day, order_id, state FROM order_book_line WHERE order_id=?", (oid,))
    out, late = [], (d1 - dt.timedelta(days=LATE_DAYS)).isoformat()
    for l in PA._rows(con, "SELECT item, vendor, day, order_id, state, reason, drop_day, arrived_day, scan_id, bill_no FROM order_book_line "
                           "WHERE order_id=? OR (sn=? AND day<=? AND day>=?) ORDER BY day, order_id",
                      (oid, sn, scan_day, (d1 - dt.timedelta(days=LOOK_DAYS)).isoformat())):
        st, why = str(l["state"] or ""), str(l["reason"] or "")
        if l["order_id"] == oid or l["scan_id"] == sid:
            out.append(l)
        elif st == "came":
            if not l["scan_id"] and str(l["arrived_day"] or "")[:10] >= late and _paper_of(con, sn, l["bill_no"]) in (None, sid):
                out.append(l)                                      # came on a Marg bill that is this scan's own, or has no scan yet
        elif st == "dropped":
            if why.startswith(("not supplied", "not needed now")) and str(l["drop_day"] or "")[:10] >= late:
                out.append(l)
        else:                                                      # on the way . still to come . the dealer said none, then sent it
            out.append(l)
    return out


def judge_a(con, fams, oid, sid, scan_day):
    """(the tied order's lines, {family: the strengths the open orders asked}, {family: the strengths the scan reads}, the open lines).
    Raises when the scan's lines cannot be read."""
    own = PA._rows(con, "SELECT item, vendor, day, sn FROM order_book_line WHERE order_id=?", (oid,))
    if not own:
        return own, {}, {}, []
    ol = open_orders(con, own[0]["sn"], oid, sid, scan_day)
    return own, _sets(fams, [of_marg(fams, l["item"]) for l in ol]), _sets(fams, [of_scan(fams, n) for n in scan_names(sid)]), ol


def recheck_a(con, fams):
    """Every open alert of kind A judged again; one whose every strength is now explained by the dealer's open orders is withdrawn. Never when
    the scan's lines are not read, or when a person asked for the return. -> how many were withdrawn."""
    n = 0
    for c in PA._rows(con, "SELECT c.* FROM strength_case c JOIN pharm_alert a ON a.id=c.alert_id WHERE c.kind=? AND a.settled_at IS NULL "
                           "AND c.want_return_at IS NULL AND c.returned_at IS NULL", (KIND_A,)):
        t = con.execute("SELECT scan_at, tied_at FROM order_scan_tie WHERE order_id=? AND asset_bill_id=?", (c["order_id"], c["sid"])).fetchone()
        if not t:
            continue
        try:
            _own, ordered, scanned, ol = judge_a(con, fams, c["order_id"], c["sid"], str(t[0] or t[1] or "")[:10])
        except Exception as e:                                     # noqa: BLE001 -- unread: it stays open
            PA.log("recheck %s" % c["sid"], e)
            continue
        fk = c["fam"]
        if not scanned.get(fk) or (scanned[fk] - ordered.get(fk, set())):
            continue
        by = sorted({"order %s of %s" % (l["order_id"], dmy(l["day"])) for l in ol if (of_marg(fams, l["item"]) or ("", ""))[0] == fk})
        if PA.withdraw(con, c["alert_id"], "the bill covers the dealer's open orders (%s)" % ", ".join(by), WHO):
            n += 1
    return n


# ====================================================================== the scan
def scan(con, dry=False):
    out = dict(a=0, b=0, raised=0, held=0, boxed=0, withdrawn=0, cases=[])
    if not on(con):
        return out
    fams = families(con)
    since = PA.setting(con, "strength.since", "2026-12-01")[:10]
    done = {r[0] for r in con.execute("SELECT key FROM strength_case")}
    # A: the scan vs the order
    for oid, sid, tied, sat in con.execute("SELECT order_id, asset_bill_id, tied_at, scan_at FROM order_scan_tie WHERE substr(tied_at,1,10)>=? "
                                           "ORDER BY tied_at", (since,)).fetchall():
        try:
            ol, ordered, scanned, _open = judge_a(con, fams, oid, sid, str(sat or tied or "")[:10])
        except Exception as e:                                     # noqa: BLE001 -- unread: never judged
            PA.log("scan %s" % sid, e)
            continue
        own_f = _sets(fams, [of_marg(fams, l["item"]) for l in ol])
        for fk in sorted(set(own_f) & set(scanned)):
            extra = scanned[fk] - ordered[fk]                      # S1413: asked by none of the dealer's orders still open
            if not extra or own_f[fk] <= scanned[fk]:              # S1790 (F-2570): every size this order asked is on the bill -- nothing was swapped;
                continue                                           # the size that came besides is asked by name, "came without an order" (order_d1053_msg)
            key = "strength:%s:%s:%s" % (sid, oid, fk)
            out["a"] += 1
            out["cases"].append("A sid %s order %s %s: ordered %s, scan %s" % (sid, oid, fk, fmt(ordered[fk]), fmt(scanned[fk])))
            if dry or key in done:
                continue
            v, nm = ol[0]["vendor"], fam_name(fk)
            o, s = fmt(ordered[fk]), fmt(scanned[fk])
            head = "%s · %s · order of %s — ordered %s, bill scan reads %s" % (nm, dealer_word(v), dmy(ol[0]["day"]), o, s)
            body = "Darpan checks the box. Kept unless someone returns it."
            steps = [dict(person="reception", need="tap", title_hi="%s: box Darpan ko dikhaiye" % nm,            # S1413: the line is the job
                          body_hi="%s · %s\nOrder: %s · Bill par: %s" % (nm, dealer_word(v), o, s),
                          buttons=[["seen", "Dikha diya", "main"]]),
                     dict(person="darpan", need="tap", title_hi="%s: box check kijiye" % nm,
                          body_hi="%s · %s\nOrder: %s · Bill par: %s" % (nm, dealer_word(v), o, s),
                          buttons=[["box_ok", "Box sahi hai", "main"], ["return", "Dealer ko wapsi", "red"]])]
            aid, new = PA.raise_alert(con, KIND_A, key, head, body, item=nm, dealer=v, steps=steps,
                                      owner_buttons=[["return_box", "Put in the return box", "red"]],
                                      data=dict(kit=KIT, fam=fk, sid=sid, order_id=oid, ordered=sorted(ordered[fk]), scanned=sorted(scanned[fk])))
            if aid is None:
                out["held"] += 1
                continue
            con.execute("INSERT OR IGNORE INTO strength_case (kind, key, fam, sid, order_id, dealer, ordered, scanned, alert_id, found_at) "
                        "VALUES (?,?,?,?,?,?,?,?,?,?)", (KIND_A, key, fk, sid, oid, v, o, s, aid, stamp()))
            con.commit()
            out["raised"] += 1 if new else 0
    # B: Amir's Marg entry vs the scan
    for bid, sid in con.execute("SELECT l.bill_id, l.asset_bill_id FROM purchase_scan_link l JOIN purchase_bill b ON b.id=l.bill_id "
                                "WHERE b.bill_date>=? ORDER BY l.bill_id", (since,)).fetchall():
        ml = marg_lines(con, bid)
        marg = _sets(fams, [of_marg(fams, l["item"]) for l in ml])
        if not marg:
            continue
        try:
            scanned = _sets(fams, [of_scan(fams, n) for n in scan_names(sid)])
        except Exception as e:                                     # noqa: BLE001
            PA.log("scan %s" % sid, e)
            continue
        for fk in sorted(set(marg) & set(scanned)):
            if not (scanned[fk] - marg[fk]):
                continue                                           # the scan reads no strength Marg lacks (a line the scan missed is not Amir's)
            key = "strength_marg:%s:%s" % (bid, fk)
            out["b"] += 1
            out["cases"].append("B bill %s %s: Marg %s, scan %s" % (bid, fk, fmt(marg[fk]), fmt(scanned[fk])))
            if dry or key in done:
                continue
            b = con.execute("SELECT supplier_norm, bill_no FROM purchase_bill WHERE id=?", (bid,)).fetchone()
            nm = fam_name(fk)
            s, m = fmt(scanned[fk] - marg[fk]), fmt((marg[fk] - scanned[fk]) or marg[fk])
            dw = dealer_word(b[0])
            head = "%s · %s · bill %s — bill scan reads %s, Marg entry %s" % (nm, dw, b[1], s, m)
            body = "Amir: correct Marg from the bill. Darpan told: the shelf has %s, Marg says %s." % (s, m)
            steps = [dict(person="amir", need="marg", title_hi="Marg mein theek kijiye: %s" % nm,
                          body_hi="%s · %s\nBill scan: %s\nMarg entry: %s\nBill dekh kar Marg sahi kijiye." % (nm, dw, s, m), buttons=[]),
                     dict(person="darpan", need="tap", title_hi="%s: shelf par %s hai, Marg mein %s — dekh kar bechiye" % (nm, s, m),
                          body_hi="%s · %s\nShelf par %s hai, Marg mein %s." % (nm, dw, s, m),
                          buttons=[["seen", "Dekh liya", "main"]])]
            aid, new = PA.raise_alert(con, KIND_B, key, head, body, item=nm, dealer=b[0], steps=steps,
                                      data=dict(kit=KIT, fam=fk, sid=sid, bill_id=bid, marg=sorted(marg[fk]), scanned=sorted(scanned[fk])))
            if aid is None:
                out["held"] += 1
                continue
            con.execute("INSERT OR IGNORE INTO strength_case (kind, key, fam, sid, bill_id, dealer, marg, scanned, alert_id, found_at) "
                        "VALUES (?,?,?,?,?,?,?,?,?,?)", (KIND_B, key, fk, sid, bid, b[0], m, s, aid, stamp()))
            con.commit()
            out["raised"] += 1 if new else 0
    if not dry:
        out["withdrawn"] = recheck_a(con, fams)
        for r in PA._rows(con, "SELECT id FROM strength_case WHERE want_return_at IS NOT NULL AND returned_at IS NULL"):
            ok, _msg = put_in_box(con, r["id"], None)
            out["boxed"] += 1 if ok else 0
    return out


# ====================================================================== the return box (on a person's tap only)
def put_in_box(con, case_id, who):
    """The scanned strength's line of the bill into the return box (reason 'wrong') when Marg holds it; else the wish waits.
    who None = the wish already recorded, tried again by the scan. -> (done, message)."""
    c = PA._row(con, "SELECT * FROM strength_case WHERE id=?", (case_id,))
    if not c:
        return False, "No such case."
    if c["returned_at"]:
        return True, "Already in the return box (%s)." % (c["return_ref"] or "")
    if who is not None and not c["want_return_at"]:
        con.execute("UPDATE strength_case SET want_return_by=?, want_return_at=? WHERE id=?", (who, stamp(), case_id))
        con.commit()
    fams = families(con)
    want = set(str(c["scanned"] or "").split(" / "))
    bid = c["bill_id"]
    if not bid and c["sid"]:
        r = con.execute("SELECT bill_id FROM purchase_scan_link WHERE asset_bill_id=? ORDER BY linked_at DESC LIMIT 1", (c["sid"],)).fetchone()
        bid = r[0] if r else None
    lines = [l for l in (marg_lines(con, bid) if bid else []) if (of_marg(fams, l["item"]) or ("", ""))[0] == c["fam"]
             and (of_marg(fams, l["item"]) or ("", ""))[1] in want]
    if not lines:
        return False, "Marg does not hold this bill's line yet -- it goes in the return box as soon as Amir enters the bill."
    import purchase_return as PR                                   # noqa: PLC0415 -- the returns road (S1014 / S1053)
    refs = []
    for l in lines:
        body, code = PR.act(con, "owner", c["want_return_by"] or who or WHO,
                            dict(do="add", item=l["item"], batch=l["batch"], sup=l["supplier_norm"], qty=max(1, int(round(float(l["qty"] or 1)))),
                                 reason="wrong"))
        if code != 200 or not (body or {}).get("ok"):
            return False, "Not put in the return box: %s" % ((body or {}).get("message") or code)
        refs.append(str(body.get("rno") or ""))
    con.execute("UPDATE strength_case SET returned_at=?, return_ref=? WHERE id=?", (stamp(), ",".join(refs), case_id))
    PA._log(con, WHO, c["alert_id"], None, "return_box", ",".join(refs))
    con.commit()
    return True, "Put in the return box (%s)." % ",".join(refs)


# ====================================================================== the road's hooks
def _case(con, alert):
    return PA._row(con, "SELECT id FROM strength_case WHERE alert_id=?", (alert["id"],))


def on_tap(con, alert, step, how, who):
    if alert["kind"] == KIND_A and how == "return":
        c = _case(con, alert)
        if c:
            put_in_box(con, c["id"], who)


def on_owner(con, alert, code, who):
    if code != "return_box":
        return "No such button."
    c = _case(con, alert)
    if not c:
        return "No such case."
    return put_in_box(con, c["id"], who)[1]


def check(con, alert, step):
    """Amir's step (B) is right when Marg's current lines of the bill carry the scan's strength and no longer the wrong one."""
    d = PA._jl(alert.get("data"), {})
    fams = families(con)
    got = _sets(fams, [of_marg(fams, l["item"]) for l in marg_lines(con, d.get("bill_id") or 0)])
    want, now_ = set(d.get("scanned") or []), got.get(d.get("fam"), set())
    wrong = set(d.get("marg") or []) - want                        # the strength Marg carried that the bill does not
    return bool(want) and want <= now_ and not (wrong & now_)


PA.register(KIND_A, on_tap=on_tap, on_owner=on_owner)
PA.register(KIND_B, check=check)


def main(argv=None):
    import argparse                                                # noqa: PLC0415
    ap = argparse.ArgumentParser(description="a medicine of two strengths (S1188)")
    ap.add_argument("--db", default=LIVE_DB)
    ap.add_argument("--scan", action="store_true")
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--ensure", action="store_true")
    ap.add_argument("--say", action="store_true", help="print the pass's counts even when nothing was raised (the installer)")
    a = ap.parse_args(argv)
    con = sqlite3.connect(a.db, timeout=30)
    if a.ensure:
        ensure(con)
        print("%s: table and settings there; strength.on=%s since=%s" % (KIT, PA.setting(con, "strength.on"), PA.setting(con, "strength.since")))
        return 0
    if a.scan or a.dry:
        off = _off()
        if off and not a.dry:
            print("%s %s: off (%s)" % (stamp(), KIT, off))
            return 0
        if not PA._table(con, "strength_case"):
            print("%s %s: no table yet" % (stamp(), KIT))
            return 0
        r = scan(con, dry=a.dry)
        if a.dry or a.say or r["raised"] or r["held"] or r["boxed"] or r["withdrawn"]:
            print("%s %s scan: %s" % (stamp(), KIT, json.dumps(r, ensure_ascii=False)))
        return 0
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main())

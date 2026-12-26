#!/usr/bin/env python3
"""stk_history.py -- S1633_STATIONERY_HISTORY, S1634_NK_RECEIPT_ISSUE (the Scan App, session 778, 25-Dec-2026).

S1634: every login reads the panel in simple English (his rule of 15-Dec-2026: scan-app pages in simple English only,
Shavez's too); the NK receipt book's books given out one by one (stk_give, table stk_book_issue) are lines of its history.

His 20:54-20:55 (S768) and 'Mockup ok' 21:52 on the mock-up v2 (https://claude.ai/artifact/LD8NphGgkXp6KxqeV9ywJW):
tap any item's name on his Stationery page (and on Stationery diya for who may sort -- Shavez, rates shown) and ONE panel
opens with the item's whole movement in date order, newest first, grouped by month:

    challan lines received (with the paper, its rate) . received without a paper . new prints (ranges, books) .
    issues (to which place, by whom; a monthly set marked) . counts (found, the book's figure, the difference) .
    the staff sheet's old lines . voided lines (kept, struck, not counted) . for the Booking slip: each book opened
    and the numbers used each day, read from NK's lab.db READ ONLY (mode=ro; numbers and days only, no patient field).

Each line carries the stock after it, worked out in the same order and by the same rules as stationery.stock_book
(the last count, then what came after it less what went out after it; stk_recv after the last count), so the panel's
last line equals the page's stock.

    GET /stationery/history/<item id>    JSON, the owner (English) and who may sort (stationery.may_sort; Roman Hinglish)
                                         -- anyone else 403. READ ONLY: nothing is written anywhere.

The panel's script and style are put into the owner's Stationery page and Stationery diya (endpoints s568_stock,
s568_issue) only for those two logins and only where the one page (#s1371) is served; with no #s1371 it does nothing.
Mounted from stk_numbers.mount (S1633's one guarded line); stationery.py is not touched. Off: remove this file
(stk_numbers then prints one line and carries on) or the kit's undo.

S1646 (S780's review, kit 2): B3 a print marked 'used' (a finished book entered for the record) is shown, adds no book . B4 the
books counted as used before giving began are stk_give's own (the tie) . B14 a Booking slip book whose only use is a cancelled slip
is dated by its print, never 1970 . the NK receipt book's facts follow the switch, as its row does . B15 a line closed with
'No numbers on these' is shown (the owner's Undo is on the numbers card).
"""
import datetime
import json
import math
import os
import sqlite3
import sys

VERSION = "S1646"
ST = None
AR = None
SN = None
MOUNTED = False
PAGES = ("s568_stock", "s568_issue")
MAX_ROWS = 600
USE_DAYS = 60
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))

EN = {"regular": "Regular stock", "counted": "Printed · counted monthly", "numbered": "Numbered · books of %d",
      "where": {"clinic": "Clinic", "xray": "X-ray room", "lab": "NK Pathology"},
      "came": "Came on challan %s", "came_np": "Came on a paper", "paper": "Open paper %s ›", "paper_day": "paper dated %s",
      "each": "Rs %s each", "sorted_by": "sorted by %s", "recv": "Came without a paper", "by": "by %s",
      "issued": "Issued to %s", "set": "Monthly set issued to %s", "sheet": "from the staff sheet",
      "count": "Counted: %s found", "count_open": "Opening count: %s", "book_said": "the book said %s · difference %s",
      "print": "Print entered: %s – %s", "print_paper": "New print came: %s – %s", "books": "%s book%s",
      "opened": "Book %s – %s opened", "opened_s": "first number %s used at the NK lab", "reg_s": "given out (the lab's book list)",
      "used": "Numbers %s used", "used_s": "NK lab · %d slip%s", "hist": "From the staff sheet: %s", "voided": "voided %s",
      "gave": "Given to %s: %s", "oldbooks": "Books before %s counted as used", "oldbooks_s": "%d book%s, %s · when giving book by book began", "f_with": "With NK now", "f_given30": "Books given, last 30 days", "old": "old book still in use",
      "f_now": "In stock now", "f_out": "Went out, last 30 days", "f_came": "Last came", "f_count": "Last counted",
      "f_month": "Used a month", "f_left": "Books left (unused)", "f_inuse": "Book in use now", "f_used30": "Numbers used, last 30 days",
      "f_up": "Printed up to", "f_lastprint": "Last print", "nothing": "nothing yet", "none": "—", "lab": "read from the lab",
      "last_no": "No. %s last used", "between": "between the last two counts", "diff": "found %s, the book said %s (%s)",
      "deny": "Only the owner and who sorts the papers see the history.", "gone": "No such item."}
HI = {"regular": "Roz ka saman", "counted": "Chhapa hua · mahine mein ginti", "numbered": "Number wali · %d ki book",
      "where": {"clinic": "Clinic", "xray": "X-ray room", "lab": "NK Pathology"},
      "came": "Challan %s par aaya", "came_np": "Kagaz par aaya", "paper": "Kagaz %s kholo ›", "paper_day": "kagaz ki tareekh %s",
      "each": "Rs %s ek ka", "sorted_by": "%s ne chhanta", "recv": "Bina kagaz aaya", "by": "%s ne",
      "issued": "%s ko diya", "set": "%s ko mahine ka set diya", "sheet": "purani sheet se",
      "count": "Ginti: %s mile", "count_open": "Shuru ki ginti: %s", "book_said": "hisaab %s · farq %s",
      "print": "Chhapai likhi: %s – %s", "print_paper": "Nayi chhapai aayi: %s – %s", "books": "%s book%.0s",
      "opened": "Book %s – %s shuru", "opened_s": "pehla number %s NK lab mein laga", "reg_s": "lab ki list mein di gayi",
      "used": "Number %s lage", "used_s": "NK lab · %d slip%.0s", "hist": "Purani sheet se: %s", "voided": "radd %s",
      "gave": "%s ko di: %s", "oldbooks": "%s se pehle ki book lag chuki", "oldbooks_s": "%d book%.0s, %s", "f_with": "NK ke paas abhi", "f_given30": "30 din mein di", "old": "purani book chal rahi hai",
      "f_now": "Abhi stock", "f_out": "30 din mein gaya", "f_came": "Aakhri baar aaya", "f_count": "Aakhri ginti",
      "f_month": "Mahine mein laga", "f_left": "Bachi book", "f_inuse": "Abhi chal rahi book", "f_used30": "30 din mein number lage",
      "f_up": "Kahan tak chhapi", "f_lastprint": "Aakhri chhapai", "nothing": "abhi kuch nahi", "none": "—", "lab": "lab se padha",
      "last_no": "aakhri No. %s", "between": "pichhli do ginti ke beech", "diff": "%s mile, hisaab %s (%s)",
      "deny": "Hisaab sirf Doctor sahab aur kagaz chhantne wale dekhte hain.", "gone": "Aisa item nahi hai."}
# the panel's own words (the script)
JS_EN = {"close": "Close history", "all": "Everything", "in": "Came in", "out": "Went out", "count": "Counts", "print": "Prints",
         "use": "Numbers used", "c1": "Date", "c2": "What happened", "c3": "In", "c4": "Out", "c5": "Stock after",
         "load": "Loading…", "fail": "Could not load the history. Try again.", "empty": "Nothing here yet.", "older": "Show older",
         "void": "Struck-through lines were voided: kept, but not counted in the stock.", "hint": "Tap an item's name for its history",
         "inw": "in", "outw": "out"}
JS_HI = {"close": "Band karo", "all": "Sab", "in": "Aaya", "out": "Gaya", "count": "Ginti", "print": "Chhapai", "use": "Number lage",
         "c1": "Tareekh", "c2": "Kya hua", "c3": "Aaya", "c4": "Gaya", "c5": "Baad mein", "load": "Aa raha hai…",
         "fail": "Hisaab nahi aaya. Phir se dabao.", "empty": "Abhi kuch nahi.", "older": "Purana dikhao",
         "void": "Kati hui line radd hai: dikhti hai, stock mein nahi ginti.", "hint": "Item ke naam par dabao, uska hisaab dikhega",
         "inw": "aaye", "outw": "gaye"}


def _lang():
    """S1634: simple English for every login (his rule of 15-Dec-2026, Shavez's screens included)."""
    return "en"


def _w():
    return EN if _lang() == "en" else HI


def may(db):
    try:
        return ST._role() == "owner" or bool(ST.may_sort(db))
    except Exception:                                                # noqa: BLE001
        return False


def _rows(db, sql, args=()):
    try:
        cur = db.execute(sql, args)
        names = [d[0] for d in cur.description]
        return [dict(zip(names, r)) for r in cur.fetchall()]
    except sqlite3.Error:
        return []


def _n(v):
    if v is None:
        return ""
    try:
        f = float(v)
    except (TypeError, ValueError):
        return str(v)
    if abs(f - round(f)) < 1e-9:
        return format(int(round(f)), ",")
    return ("%.2f" % f).rstrip("0").rstrip(".")


def _sn(v):
    """A signed difference: +2, −1, 0."""
    try:
        f = float(v or 0)
    except (TypeError, ValueError):
        return ""
    if abs(f) < 1e-9:
        return "0"
    return ("+" if f > 0 else "−") + _n(abs(f))


def _day_of_ts(ts):
    try:
        return datetime.datetime.fromtimestamp(float(ts), IST).date().isoformat()
    except (TypeError, ValueError, OverflowError, OSError):
        return ""


def _ts_of_day(day, end=False):
    try:
        d = datetime.date.fromisoformat((day or "")[:10])
    except ValueError:
        return 0.0
    t = datetime.datetime(d.year, d.month, d.day, 23 if end else 0, 59 if end else 0, 59 if end else 0, tzinfo=IST)
    return t.timestamp()


def _dmy(day):
    try:
        return ST._dmy((day or "")[:10])
    except Exception:                                                # noqa: BLE001
        return (day or "")[:10]


def _who_word(s):
    s = (s or "").strip()
    if not s:
        return ""
    return s[:1].upper() + s[1:]


def _paper_url(bid):
    try:
        from flask import url_for
        return url_for("bill_view", bid=bid)
    except Exception:                                                # noqa: BLE001
        return ""


def _set_moves(db):
    """{stationery_move id: place} for every live monthly-set issue."""
    out = {}
    for s in _rows(db, "SELECT place, moves FROM stk_set_issue WHERE COALESCE(voided_at,'')=''"):
        try:
            for i in json.loads(s["moves"] or "[]"):
                out[int(i)] = s["place"]
        except (TypeError, ValueError):
            continue
    return out


def _print_papers(db, iid):
    """{print id: (paper stamp, bill id)} -- the challan a print was entered from (stk_numbers S1625/S1628)."""
    out = {}
    for t in ("stk_numfor", "stk_numfor_part"):
        for r in _rows(db, "SELECT x.print_id AS pid, b.id AS bid, b.stamp_no AS stamp FROM %s x JOIN stationery_line l ON l.id=x.line_id "
                           "JOIN bills b ON b.id=l.bill_id AND COALESCE(b.created_at,'')=l.bill_created_at WHERE l.item_id=?" % t, (iid,)):
            if r["pid"] is not None:
                out[r["pid"]] = (r["stamp"] or "", r["bid"])
    return out


def _lab_used(iid):
    """NK's lab.db, read only: ({number: first day}, [(first, last, day)] of the lab's own book list). None when unreadable."""
    try:
        path = SN._lab_db() if SN is not None else os.environ.get("LAB_DB_FOR_STK", "/root/labdata/lab.db")
    except Exception:                                                # noqa: BLE001
        return None
    if not os.path.exists(path):
        return None
    first, books = {}, []
    try:
        con = sqlite3.connect("file:%s?mode=ro" % path, uri=True, timeout=5)
        try:
            names = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            q = []
            if "lab_sample" in names:
                q.append("SELECT slip_no, day FROM lab_sample WHERE cancelled_at IS NULL AND slip_no IS NOT NULL")
            if "lab_collect" in names:
                q.append("SELECT slip_no, day FROM lab_collect WHERE cancelled_at IS NULL AND COALESCE(state,'')<>'cancelled' AND slip_no IS NOT NULL")
            if "lab_slip_cancel" in names:
                q.append("SELECT slip_no, '' FROM lab_slip_cancel")
            for sql in q:
                for s, d in con.execute(sql):
                    n = SN._num(s) if SN is not None else None
                    if n is None:
                        continue
                    d = (d or "")[:10]
                    if n not in first or (d and (not first[n] or d < first[n])):
                        first[n] = d
            if "lab_book" in names:
                cols = [r[1] for r in con.execute("PRAGMA table_info(lab_book)")]
                dc = next((c for c in ("since", "day", "added_at", "created_at", "at") if c in cols), None)
                sql = "SELECT first_no, last_no, %s FROM lab_book" % (dc or "''")
                for a, b, d in con.execute(sql):
                    if a is not None and b is not None:
                        books.append((int(a), int(b), (d or "")[:10]))
        finally:
            con.close()
    except (sqlite3.Error, ValueError, TypeError):
        return None
    return first, books


def history(db, iid, lang="en"):
    """The item's whole movement, newest first. None when the item does not exist."""
    w = EN if lang == "en" else HI
    it = next((i for i in ST.item_rows(db) if i["id"] == iid), None)
    if it is None:
        return None
    meta = ST.s1214_meta(db)
    kind, where, src, _seq = ST._s1214_kind(meta, iid)
    size = ST._s1357_book(src, it["name"]) if kind == "numbered" else 0
    unit = it["unit"] or ""
    ev = []
    # 1 -- challan lines (counted into the stock by stationery's own rule), then the voided ones
    base = ("SELECT l.*, b.id AS bid, b.stamp_no AS stamp, b.vendor AS vendor, b.bill_no AS bill_no, b.bill_date AS bill_date " + ST._JOIN)
    counted = _rows(db, base + " WHERE l.item_id=? AND " + ST._counted_sql(db) + " ORDER BY l.ts, l.id", (iid,))
    seen = {r["id"] for r in counted}
    voided_l = [r for r in _rows(db, base + " WHERE l.item_id=? AND COALESCE(l.voided_at,'')<>'' ORDER BY l.ts, l.id", (iid,)) if r["id"] not in seen]
    for r, vd in [(x, False) for x in counted] + [(x, True) for x in voided_l]:
        if kind == "numbered":
            continue                                                 # a numbered book's challan line is its print (below)
        bits = [b for b in (r.get("vendor") or "",
                            (w["each"] % _n(r["rate"])) if r.get("rate") else "",
                            (w["sorted_by"] % _who_word(r.get("by_whom"))) if r.get("by_whom") else "") if b]
        pd = (r.get("bill_date") or r.get("day") or "")[:10]
        if pd and pd != _day_of_ts(r["ts"]):
            bits.append(w["paper_day"] % _dmy(pd)[:5])
        if vd:
            bits.insert(0, w["voided"] % _dmy(r["voided_at"])[:5])
        ev.append({"ts": float(r["ts"] or 0), "t": "in", "q": float(r["qty"] or 0), "voided": vd,
                   "what": (w["came"] % r["bill_no"]) if r.get("bill_no") else w["came_np"], "sub": " · ".join(bits),
                   "link": {"url": _paper_url(r["bid"]), "text": w["paper"] % (r.get("stamp") or "")} if r.get("bid") else None})
    # 2 -- received without a paper
    for r in _rows(db, "SELECT * FROM stk_recv WHERE item_id=? ORDER BY ts, id", (iid,)):
        vd = bool(r.get("voided_at"))
        bits = [b for b in ((w["voided"] % _dmy(r["voided_at"])[:5]) if vd else "", '"%s"' % r["note"] if r.get("note") else "",
                            (w["by"] % _who_word(r.get("by_whom"))) if r.get("by_whom") else "") if b]
        ev.append({"ts": float(r["ts"] or 0), "t": "in", "q": float(r["qty"] or 0), "voided": vd, "what": w["recv"], "sub": " · ".join(bits)})
    # 3 -- issues (a monthly set marked; the staff sheet's old lines marked)
    sets = _set_moves(db)
    for r in _rows(db, "SELECT * FROM stationery_move WHERE item_id=? ORDER BY ts, id", (iid,)):
        vd = bool(r.get("voided_at"))
        pw = ST.PLACE_WORD.get(r["place"], r["place"])
        sheet = (r.get("by_whom") or "") == ST.HISTORY_BY
        what = (w["set"] % pw) if r["id"] in sets else (w["issued"] % pw)
        bits = [b for b in ((w["voided"] % _dmy(r["voided_at"])[:5]) if vd else "", w["sheet"] if sheet else
                            ((w["by"] % _who_word(r.get("by_whom"))) if r.get("by_whom") else "")) if b]
        ev.append({"ts": float(r["ts"] or 0), "t": "out", "q": float(r["qty"] or 0), "voided": vd, "what": what, "sub": " · ".join(bits)})
    # 4 -- counts
    for r in _rows(db, "SELECT * FROM stationery_count WHERE item_id=? ORDER BY ts, id", (iid,)):
        op = bool(r.get("opening"))
        sub = "" if op else (w["book_said"] % (_n(r.get("stock_before")), _sn(r.get("diff"))))
        if (r.get("by_whom") or "") == ST.HISTORY_BY:
            sub = w["sheet"]
        ev.append({"ts": float(r["ts"] or 0), "t": "count", "q": float(r["counted"] or 0), "voided": False,
                   "what": (w["count_open"] if op else w["count"]) % _n(r["counted"]), "sub": sub})
    # 5 -- prints (numbered and printed items)
    pp = _print_papers(db, iid)
    for r in _rows(db, "SELECT * FROM stk_print WHERE item_id=? ORDER BY day, from_no, id", (iid,)):
        vd = bool(r.get("voided_at"))
        nb = int(math.ceil((r["to_no"] - r["from_no"] + 1) / float(size))) if size else 0
        p = pp.get(r["id"])
        used = (r.get("state") or "") == "used"                     # B3: entered for the record, no book left in it
        bits = [b for b in ((w["voided"] % _dmy(r["voided_at"])[:5]) if vd else "", (w["books"] % (nb, "" if nb == 1 else "s")) if nb else "",
                            "a finished book, entered for the record" if used else "",
                            r.get("note") or "", (w["by"] % _who_word(r.get("by_whom"))) if (r.get("by_whom") and not p) else "") if b]
        if used:
            nb = 0
        ev.append({"ts": _ts_of_day(r["day"]), "t": "print", "q": float(nb), "voided": vd,
                   "what": (w["print_paper"] if p else w["print"]) % (_n(r["from_no"]).replace(",", ""), _n(r["to_no"]).replace(",", "")),
                   "sub": " · ".join(bits), "link": {"url": _paper_url(p[1]), "text": w["paper"] % p[0]} if p and p[1] else None})
    # 5a -- S1646 (B15): a line closed with 'No numbers on these'
    for r in _rows(db, "SELECT f.at AS at, l.qty AS qty, b.stamp_no AS stamp, b.bill_no AS no FROM stk_numfor f JOIN stationery_line l ON l.id=f.line_id "
                       "JOIN bills b ON b.id=l.bill_id WHERE f.how='none' AND l.item_id=? AND l.voided_at=''", (iid,)):
        ev.append({"ts": _ts_of_day((r["at"] or "")[:10]), "t": "print", "q": None, "voided": False, "info": True,
                   "what": "No numbers entered for %s" % (("challan %s" % r["no"]) if r["no"] else (r["stamp"] or "a paper")),
                   "sub": "%s came; 'No numbers on these' was chosen" % _n(r["qty"])})
    # 5b -- books given out one by one (S1634: stk_give, table stk_book_issue)
    for r in _rows(db, "SELECT * FROM stk_book_issue WHERE item_id=? ORDER BY ts, id", (iid,)):
        vd = bool(r.get("voided_at"))
        bits = [b for b in ((w["voided"] % _dmy(r["voided_at"])[:5]) if vd else "", (w["by"] % _who_word(r.get("by_whom"))) if r.get("by_whom") else "") if b]
        pw = "NK Pathology" if r.get("place") == "lab" else ST.PLACE_WORD.get(r.get("place"), r.get("place") or "")
        ev.append({"ts": float(r["ts"] or 0), "t": "out", "q": 1.0, "voided": vd, "book": True, "gave": True,
                   "what": w["gave"] % (pw, "%d – %d" % (r["from_no"], r["to_no"])), "sub": " · ".join(bits)})
    # 5c -- S1635: the books printed before giving began, counted as used (stk_give.give_from)
    sgv = sys.modules.get("stk_give")
    if kind == "numbered" and sgv is not None and getattr(sgv, "ST", None) is not None and hasattr(sgv, "give_from") and src in getattr(sgv, "SRCS", (src,)):
        gf = sgv.give_from(db, iid)
        bks = sgv.books(db, iid, size)
        ob = sgv.old_books(db, iid, bks) if hasattr(sgv, "old_books") else ([b for b in bks if gf and b[0] < gf[0]])
        if ob:
            first = min((b[0] for b in bks if b not in ob), default=ob[-1][1] + 1)
            ev.append({"ts": (_ts_of_day(gf[1]) + 2) if (gf and gf[1]) else 2.0, "t": "out", "q": float(len(ob)), "voided": False, "book": True, "gave": True,
                       "what": w["oldbooks"] % first, "sub": w["oldbooks_s"] % (len(ob), "" if len(ob) == 1 else "s", "%d – %d" % (ob[0][0], ob[-1][1]))})
    # 6 -- the staff sheet's day notes
    for r in _rows(db, "SELECT * FROM stk_hist WHERE item_id=? ORDER BY day, id", (iid,)):
        ev.append({"ts": _ts_of_day(r["day"]), "t": "count", "q": None, "voided": False, "what": w["hist"] % (r["text"] or ""), "sub": r.get("why") or "", "info": True})
    # 7 -- the Booking slip: each book opened, the numbers used each day (NK's lab.db, read only)
    lab = None
    if kind == "numbered" and src == "lab_booking" and size:
        lab = _lab_used(iid)
        if lab is not None:
            first, regb = lab
            prints = [r for r in _rows(db, "SELECT from_no, to_no, day FROM stk_print WHERE item_id=? AND COALESCE(voided_at,'')='' ORDER BY from_no", (iid,))]
            mine = {n: d for n, d in first.items() if any(p["from_no"] <= n <= p["to_no"] for p in prints)}
            for p in prints:
                k = p["from_no"]
                while k <= p["to_no"]:
                    e = min(k + size - 1, p["to_no"])
                    inb = sorted(n for n in mine if k <= n <= e)
                    rb = [x for x in regb if not (x[1] < k or x[0] > e)]
                    if inb or rb:
                        dd = [mine[n] for n in inb if mine[n]] + [x[2] for x in rb if x[2]]
                        day = min(dd) if dd else ((p.get("day") or "")[:10])          # B14: a cancelled slip alone -- the print's day
                        ev.append({"ts": _ts_of_day(day) + 1 if day else 1.0, "t": "out", "q": 1.0, "voided": False, "book": True,
                                   "what": w["opened"] % (k, e), "sub": (w["opened_s"] % inb[0]) if inb else w["reg_s"]})
                    k = e + 1
            since = (ST._today() - datetime.timedelta(days=USE_DAYS)).isoformat()
            byday = {}
            for n, d in mine.items():
                if d and d >= since:
                    byday.setdefault(d, []).append(n)
            for d, ns in byday.items():
                ns.sort()
                rng = ("%d" % ns[0]) if len(ns) == 1 else ("%d – %d" % (ns[0], ns[-1]))
                ev.append({"ts": _ts_of_day(d, end=True), "t": "use", "q": None, "voided": False, "info": True,
                           "what": w["used"] % rng, "sub": w["used_s"] % (len(ns), "" if len(ns) == 1 else "s")})
    # the stock after each line: stationery.stock_book's own order (each record's moment) and rules
    ev.sort(key=lambda e: (e["ts"], {"count": 0, "in": 1, "print": 1, "out": 2, "use": 3}.get(e["t"], 4)))
    stock = 0.0
    books = 0
    track = kind != "numbered"
    track_books = kind == "numbered" and ((src == "lab_booking" and lab is not None) or src == "nk_receipt")
    for e in ev:
        e["after"] = ""
        if e.get("info"):
            e["after"] = (_n(books) if track_books else "") if kind == "numbered" else ""
            continue
        if e["voided"]:
            e["after"] = w["none"]
            continue
        if kind == "numbered":
            if e["t"] == "print":
                books += int(e["q"] or 0)
            elif e.get("book"):
                books -= int(e.get("q") or 1)
            e["after"] = _n(books) if track_books else ""
            continue
        if not track:
            continue
        if e["t"] == "count":
            stock = e["q"]
        elif e["t"] == "in":
            stock += e["q"]
        elif e["t"] == "out":
            stock -= e["q"]
        e["after"] = (("≈ " if (kind == "counted" and e["t"] != "count") else "") + _n(stock))
    rows = []
    for e in reversed(ev):
        day = _day_of_ts(e["ts"]) if e["ts"] else ""
        q = e.get("q")
        rows.append({"day": day, "d": _dmy(day)[:5] if day else "", "t": e["t"], "what": e["what"], "sub": e.get("sub") or "",
                     "inn": ("+" + _n(q)) if (e["t"] in ("in", "print") and q) else "",
                     "out": ("−" + _n(q)) if (e["t"] == "out" and q) else "",
                     "after": e["after"], "voided": bool(e["voided"]), "link": e.get("link")})
    return {"ok": True, "lang": lang, "id": iid, "name": it["name"], "unit": unit,
            "kind": (w["numbered"] % size) if kind == "numbered" else w.get(kind, kind), "kind_key": kind,
            "where": w["where"].get(where, where), "facts": _facts(db, it, kind, src, size, ev, lab, w),
            "rows": rows[:MAX_ROWS], "more": max(0, len(rows) - MAX_ROWS), "final": _final(ev, kind)}


def _final(ev, kind):
    """The stock after the last counted line (the walk holds it equal to stationery.stock_book)."""
    if kind == "numbered":
        return None
    live = [e for e in ev if not e.get("info") and not e["voided"]]
    if not live:
        return 0.0
    stock = 0.0
    for e in live:
        stock = e["q"] if e["t"] == "count" else (stock + e["q"] if e["t"] == "in" else (stock - e["q"] if e["t"] == "out" else stock))
    return stock


def _facts(db, it, kind, src, size, ev, lab, w):
    today = ST._today()
    since = (today - datetime.timedelta(days=30)).isoformat()
    live = [e for e in ev if not e.get("info") and not e["voided"]]
    came = [e for e in live if e["t"] in ("in", "print")]
    lc = came[-1] if came else None
    lc_f = {"k": w["f_came"], "v": ("%s · %s" % (_n(lc["q"]), _dmy(_day_of_ts(lc["ts"]))[:5])) if lc else w["nothing"],
            "s": (lc.get("link") or {}).get("text", "").replace(" ›", "") if lc else ""}
    if kind == "numbered":
        prints = _rows(db, "SELECT from_no, to_no, day FROM stk_print WHERE item_id=? AND COALESCE(voided_at,'')='' ORDER BY to_no", (it["id"],))
        up = prints[-1]["to_no"] if prints else None
        lastp = max((p["day"] for p in prints), default="")
        out = [{"k": w["f_up"], "v": _n(up) if up else w["none"], "s": (w["f_lastprint"] + " " + _dmy(lastp)[:5]) if lastp else ""}]
        sg = sys.modules.get("stk_give")
        if src == "nk_receipt" and sg is not None and getattr(sg, "ST", None) is not None and (not hasattr(sg, "on") or sg.on(db)):
            s2 = sg.state(db, it["id"], size)
            lg = s2["last"]
            out = [{"k": w["f_left"], "v": w["books"] % (s2["left"], "" if s2["left"] == 1 else "s"), "s": ""},
                   {"k": w["f_with"], "v": ("%d – %d" % (lg["from_no"], lg["to_no"])) if lg else w["old"], "s": (_dmy(lg["day"])[:5]) if lg else ""},
                   {"k": w["f_given30"], "v": str(s2["n30"]), "s": ""}] + out
        if src == "lab_booking" and SN is not None:
            bs = SN.booking_state(db, it["id"], size)
            if bs is not None:
                out = [{"k": w["f_left"], "v": w["books"] % (bs["left"], "" if bs["left"] == 1 else "s"), "s": ""},
                       {"k": w["f_inuse"], "v": _open_book(ev) or w["none"], "s": (w["last_no"] % bs["last"]) if bs.get("last") else ""},
                       {"k": w["f_used30"], "v": str(bs["month"]), "s": w["lab"]}] + out
        return out
    book = ST.stock_book(db).get(it["id"], {"stock": 0.0})
    outs = sum(e["q"] for e in live if e["t"] == "out" and _day_of_ts(e["ts"]) >= since)
    cs = [e for e in live if e["t"] == "count"]
    f = [{"k": w["f_now"], "v": "%s %s" % (_n(book["stock"]), it["unit"] or ""), "s": ""},
         {"k": w["f_out"], "v": "%s %s" % (_n(outs), it["unit"] or ""), "s": ""}, lc_f]
    if cs:
        c = cs[-1]
        f.append({"k": w["f_count"], "v": _dmy(_day_of_ts(c["ts"]))[:5], "s": c["sub"] or c["what"]})
    else:
        f.append({"k": w["f_count"], "v": w["nothing"], "s": ""})
    if kind == "counted" and len(cs) >= 2:
        a, b = cs[-2], cs[-1]
        got = sum(e["q"] for e in live if e["t"] == "in" and a["ts"] < e["ts"] <= b["ts"])
        used = a["q"] + got - b["q"]
        if used >= 0:
            f[1] = {"k": w["f_month"], "v": _n(used), "s": w["between"]}
    return f


def _open_book(ev):
    ob = [e for e in ev if e.get("book") and not e.get("gave") and not e.get("voided")]
    if not ob:
        return ""
    t = ob[-1]["what"]
    return t.split(" ", 1)[1].rsplit(" ", 1)[0] if " " in t else t


# ---------------------------------------------------------------------------------------------------------------- the door
def history_view(iid):
    from flask import jsonify
    db = AR.get_db()
    if not may(db):
        return jsonify({"ok": False, "error": _w()["deny"]}), 403
    try:
        h = history(db, int(iid), _lang())
    except Exception as ex:                                          # noqa: BLE001
        print("stk_history S1633: history %s failed (%r)" % (iid, ex), file=sys.stderr)
        raise
    if h is None:
        return jsonify({"ok": False, "error": _w()["gone"]}), 404
    return jsonify(h)


CSS = ("<style id=s1633css>#s1371 tr[data-item] .nm{color:#0F5F5F;text-decoration:underline;text-underline-offset:3px;cursor:pointer}"
       "#s1371 tr[data-item] .nm:focus-visible{outline:3px solid #0F5F5F;outline-offset:2px;border-radius:4px}"
       "#s1633{position:fixed;inset:0;z-index:60;display:none}#s1633.on{display:block}"
       "#s1633 .bk{position:absolute;inset:0;background:rgba(28,28,26,.35)}"
       "#s1633 .pn{position:absolute;top:0;right:0;bottom:0;width:min(640px,100%);background:#FFFFFF;box-shadow:-8px 0 28px rgba(28,28,26,.18);"
       "display:flex;flex-direction:column;font-family:system-ui,-apple-system,'Segoe UI',Roboto,sans-serif;color:#1C1C1A}"
       "#s1633 .hd{display:flex;gap:10px;align-items:flex-start;padding:16px 18px 12px;border-bottom:1px solid #ECECE6}"
       "#s1633 .hd h2{margin:0;font-size:21px}#s1633 .tg{display:flex;flex-wrap:wrap;gap:6px;margin-top:6px}"
       "#s1633 .tg span{font-size:12px;font-weight:600;border-radius:6px;padding:3px 8px;background:#EFEFEA;color:#3A3A36}#s1633 .tg span.k{background:#E4F0EF;color:#0F5F5F}"
       "#s1633 .x{margin-left:auto;min-width:44px;min-height:44px;border:1px solid #CFCFC8;background:#FFFFFF;border-radius:10px;font-size:20px;cursor:pointer}"
       "#s1633 .bd{overflow-y:auto;flex:1 1 auto}"
       "#s1633 .fx{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:1px;background:#ECECE6;border-bottom:1px solid #ECECE6}"
       "#s1633 .fx div{background:#FAFAF7;padding:10px 18px}#s1633 .fx i{display:block;font-style:normal;font-size:12px;color:#5C5C57}"
       "#s1633 .fx b{display:block;font-size:17px;margin-top:2px}#s1633 .fx small{display:block;font-size:12px;color:#5C5C57;margin-top:1px}"
       "#s1633 .ch{display:flex;flex-wrap:wrap;gap:6px;padding:12px 18px 6px}"
       "#s1633 .ch button{min-height:44px;padding:0 14px;border-radius:22px;font-size:14px;cursor:pointer;border:1px solid #CFCFC8;background:#FFFFFF;color:#1C1C1A}"
       "#s1633 .ch button[aria-pressed=true]{border-color:#0F5F5F;background:#0F5F5F;color:#FFFFFF;font-weight:600}"
       "#s1633 .ls{padding:0 18px 8px;font-size:14px}#s1633 .rw,#s1633 .th{display:grid;grid-template-columns:52px minmax(0,1fr) 58px 58px 76px;gap:0 8px;align-items:start}"
       "#s1633 .th{padding:8px 0 6px;color:#5C5C57;font-size:12px;font-weight:600}#s1633 .th span:nth-child(n+3),#s1633 .rw span:nth-child(n+3){text-align:right}"
       "#s1633 .rw{padding:9px 0;border-bottom:1px solid #F0F0EB}#s1633 .rw .w{font-weight:600}#s1633 .rw small{display:block;font-size:12px;color:#5C5C57;margin-top:2px}"
       "#s1633 .rw a{display:inline-block;margin-top:2px;font-size:12px;font-weight:600;color:#0F5F5F}"
       "#s1633 .rw .i{font-weight:600;color:#1F6B3A}#s1633 .rw .o{font-weight:600;color:#A04A12}#s1633 .rw .a{font-weight:700}"
       "#s1633 .rw.v{color:#8A8A84;background:#FAFAF7}#s1633 .rw.v .w{text-decoration:line-through;color:#8A8A84}"
       "#s1633 .mo{padding:12px 0 4px;font-size:13px;font-weight:700;color:#3A3A36;border-bottom:1px solid #ECECE6}#s1633 .mo span{font-weight:400;color:#5C5C57}"
       "#s1633 .ft{padding:12px 18px 18px;font-size:12px;color:#5C5C57}#s1633 .ms{padding:18px;color:#5C5C57}"
       "@media(max-width:600px){#s1633 .rw,#s1633 .th{grid-template-columns:44px minmax(0,1fr) 48px 48px 58px;gap:0 6px}#s1633 .fx div{padding:9px 12px}}</style>")

JS = r"""<script id=s1633js>(function(){var R=document.getElementById('s1371');if(!R||document.getElementById('s1633'))return;
var U=%(url)s,W=%(w)s,MO=%(mo)s;
var el=function(t,c,x){var e=document.createElement(t);if(c)e.className=c;if(x!==undefined&&x!==null)e.textContent=x;return e;};
var P=el('div'),bk=el('div','bk'),pn=el('div','pn'),last=null,cur=null,show='all';P.id='s1633';
pn.setAttribute('role','dialog');pn.setAttribute('aria-modal','true');pn.setAttribute('aria-label',W.c2);
P.appendChild(bk);P.appendChild(pn);document.body.appendChild(P);
function shut(){P.classList.remove('on');cur=null;if(last&&last.focus)last.focus();}
bk.addEventListener('click',shut);
P.addEventListener('keydown',function(e){if(e.key==='Escape'){e.preventDefault();shut();}});
function mark(){var ns=R.querySelectorAll('tr[data-item] .nm');for(var i=0;i<ns.length;i++){var n=ns[i];if(n.getAttribute('data-s1633'))continue;
n.setAttribute('data-s1633','1');n.setAttribute('role','button');n.setAttribute('tabindex','0');n.setAttribute('title',W.hint);}}
mark();try{new MutationObserver(mark).observe(R,{childList:true,subtree:true});}catch(e){}
function pick(n){var tr=n.closest('tr[data-item]');if(!tr)return;last=n;open(Number(tr.getAttribute('data-item')));}
R.addEventListener('click',function(e){var n=e.target.closest&&e.target.closest('tr[data-item] .nm');if(n)pick(n);});
R.addEventListener('keydown',function(e){if(e.key!=='Enter'&&e.key!==' ')return;var n=e.target.closest&&e.target.closest('tr[data-item] .nm');if(n){e.preventDefault();pick(n);}});
function msg(t){pn.textContent='';var h=el('div','hd'),x=el('button','x','\u00d7');x.type='button';x.setAttribute('aria-label',W.close);x.addEventListener('click',shut);
h.appendChild(x);pn.appendChild(h);pn.appendChild(el('p','ms',t));x.focus();}
function open(id){P.classList.add('on');msg(W.load);
fetch(U+id,{credentials:'same-origin',headers:{'Accept':'application/json'}}).then(function(r){return r.json().then(function(j){return [r.ok,j];});})
.then(function(a){if(!a[0]||!a[1].ok){msg((a[1]&&a[1].error)||W.fail);return;}cur=a[1];show='all';draw();}).catch(function(){msg(W.fail);});}
function kinds(){var k=[['all',W.all],['in',W['in']],['out',W.out]];if(cur.kind_key==='numbered'){k.push(['print',W.print]);}else{k.push(['count',W.count]);}
if(cur.rows.some(function(r){return r.t==='use';}))k.push(['use',W.use]);return k;}
function fit(r){return show==='all'||r.t===show||(show==='in'&&r.t==='print');}
function draw(){var d=cur;pn.textContent='';var h=el('div','hd'),t=el('div');t.style.minWidth='0';t.appendChild(el('h2','',d.name));var g=el('div','tg');
g.appendChild(el('span','k',d.kind));g.appendChild(el('span','',d.where));t.appendChild(g);h.appendChild(t);
var x=el('button','x','\u00d7');x.type='button';x.setAttribute('aria-label',W.close);x.addEventListener('click',shut);h.appendChild(x);pn.appendChild(h);
var bd=el('div','bd'),fx=el('div','fx');d.facts.forEach(function(f){var c=el('div');c.appendChild(el('i','',f.k));c.appendChild(el('b','',f.v));if(f.s)c.appendChild(el('small','',f.s));fx.appendChild(c);});
bd.appendChild(fx);var ch=el('div','ch');ch.setAttribute('role','group');kinds().forEach(function(k){var b=el('button','',k[1]);b.type='button';b.setAttribute('aria-pressed',String(k[0]===show));
b.addEventListener('click',function(){show=k[0];draw();var q=pn.querySelector('.ch button[aria-pressed=true]');if(q)q.focus();});ch.appendChild(b);});bd.appendChild(ch);
var ls=el('div','ls'),th=el('div','th');[W.c1,W.c2,W.c3,W.c4,W.c5].forEach(function(s){th.appendChild(el('span','',s));});ls.appendChild(th);
var rows=d.rows.filter(fit),mon='',n=0;
var tot={};d.rows.forEach(function(r){if(r.voided||!r.day)return;var m=r.day.slice(0,7),z=tot[m]||(tot[m]=[0,0]);
var a=parseFloat((r.inn||'').replace(/[^0-9.]/g,''))||0,b=parseFloat((r.out||'').replace(/[^0-9.]/g,''))||0;z[0]+=a;z[1]+=b;});
rows.forEach(function(r){var m=(r.day||'').slice(0,7);if(m&&m!==mon){mon=m;var mh=el('div','mo',MO[Number(m.slice(5,7))-1]+' '+m.slice(0,4)+' ');
if(show==='all'&&tot[m]&&(tot[m][0]||tot[m][1]))mh.appendChild(el('span','','\u00b7 '+tot[m][0]+' '+W.inw+' \u00b7 '+tot[m][1]+' '+W.outw));ls.appendChild(mh);}
var w=el('div','rw'+(r.voided?' v':''));w.appendChild(el('span','',r.d));var c=el('span');c.style.minWidth='0';c.appendChild(el('span','w',r.what));
if(r.sub)c.appendChild(el('small','',r.sub));if(r.link&&r.link.url){var a=el('a','',r.link.text);a.href=r.link.url;c.appendChild(a);}w.appendChild(c);
w.appendChild(el('span','i',r.inn));w.appendChild(el('span','o',r.out));w.appendChild(el('span','a',r.after));ls.appendChild(w);n++;});
if(!n)ls.appendChild(el('p','ms',W.empty));bd.appendChild(ls);bd.appendChild(el('p','ft',W.void));pn.appendChild(bd);x.focus();}
})();</script>"""

MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]


def panel(db):
    """The style and script for this login, or '' (not the owner and may not sort)."""
    if not may(db):
        return ""
    from flask import url_for
    u = url_for("s1633_history", iid=0)
    u = u[:-1] if u.endswith("0") else u
    js = JS % {"url": json.dumps(u), "w": json.dumps(JS_EN if _lang() == "en" else JS_HI), "mo": json.dumps(MONTHS)}
    return CSS + js


def _inject(orig):
    def w(*a, **kw):
        rv = orig(*a, **kw)
        try:
            if isinstance(rv, str):
                t = rv
            elif hasattr(rv, "get_data") and (getattr(rv, "mimetype", "") or "") == "text/html" and getattr(rv, "status_code", 200) == 200:
                t = rv.get_data(as_text=True)
            else:
                return rv
            if "id=s1371" not in t:
                return rv
            p = panel(AR.get_db())
            if not p:
                return rv
            i = t.rfind("</body>")
            t = (t[:i] + p + t[i:]) if i >= 0 else (t + p)
            if isinstance(rv, str):
                return t
            rv.set_data(t)
            return rv
        except Exception as ex:                                      # noqa: BLE001
            print("stk_history S1633: panel left out (%r)" % ex, file=sys.stderr)
            return rv
    w.__name__ = getattr(orig, "__name__", "s1633_wrapped")
    w._s1633 = True
    return w


def mount(st, ar, sn=None):
    global ST, AR, SN, MOUNTED
    if MOUNTED:
        return VERSION
    ST, AR, SN = st, ar, sn
    ar.app.add_url_rule("/stationery/history/<int:iid>", "s1633_history", ar.checker_required(history_view), methods=["GET"])
    vf = ar.app.view_functions
    for ep in PAGES:
        if ep in vf and not getattr(vf[ep], "_s1633", False):
            vf[ep] = _inject(vf[ep])
    MOUNTED = True
    return VERSION


def look(db_path, iid=None):
    """Read only, for the installer: each item's line count and last stock (no Flask needed)."""
    global ST
    if ST is None:
        import stationery as _st
        ST = _st
    con = sqlite3.connect("file:%s?mode=ro" % db_path, uri=True)
    con.row_factory = sqlite3.Row
    try:
        out = []
        for it in ST.item_rows(con, active_only=True):
            if iid is not None and it["id"] != iid:
                continue
            h = history(con, it["id"], "en")
            out.append((it["name"], len(h["rows"]), h["final"]))
        return out
    finally:
        con.close()

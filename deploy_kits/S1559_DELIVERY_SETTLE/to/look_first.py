#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# =============================================================================
#  look_first.py  ·  v1.0  ·  kit S1505_DARPAN_LOOK_FIRST  ·  Sanjeevni session 742  ·  20-Dec-2026
#  The owner's word 18-Dec 18:48 IST (S718_DARPAN_LOOK_FIRST) and his "1b, build" 06:41 IST 20-Dec on the mock-up
#  https://claude.ai/artifact/8rF2LtmsXTpRJVwA33gK9N (screen 1b: Rakho / Hatao / Kitna mangana hai − +; screen 2: dealer by dealer).
#
#  DARPAN LOOKS FIRST, THEN OK.
#   (1) THE LOOK LIST. When a new Marg sheet is in and not yet OK'd, its own lines (order_sheet_line.first_sheet = the sheet) that are on
#       the cards are judged ONCE (order_look_sheet marks it) for four reasons, and the lines with a reason are kept in order_look:
#         way  -- the order book has the medicine on its way (a line not come and not dropped, ordered before the sheet was taken);
#         45d  -- the stock of record lasts more than s1033.cover_days at the item's own pace (or there is stock and no sale);
#         3x   -- the sheet asks look.times (3) times the last Marg purchase or more (units);
#         none -- the same dealer said "out of stock" for it and that is still open (order_s778_na).
#       One medicine with two reasons is one line. The list never changes after it is made (a new sheet makes a new one).
#   (2) THE ANSWERS. Rakho (keep, recorded) · Hatao (the line leaves the order through darpan_book's own removal door) · − / + (the quantity
#       through darpan_book's own quantity door). Each is recorded with name and time (order_look.answer and the log order_look_act). A line
#       that left the cards by another way (✕ in the list below, reception's raise answered) needs no answer. Badlo opens a line again;
#       for Hatao only while the removal is still this kit's own row.
#   (3) THE GATE. order_d1053.make_final (Darpan's OK, every page that calls it) answers 409 'look' with the count left while a look line
#       is unanswered. The owner's own OK is not held. With nothing to look at, the OK is open at once. Any fault: never held.
#   (4) AFTER THE OK (screen 2): the sheet's orders dealer by dealer from the order book -- Bhejna baaki / Raste mein / Late / Aa gaya /
#       Kuch aaya / Nahi aaya / Dealer ke paas nahi; the medicines are named only where a dealer sent part, or another quantity.
#  Reads the order book only; writes no order state (V2 rule). Its own tables: order_look_sheet · order_look · order_look_act.
#  Switch: setting look.on (1). 0 = no list, no gate, every page as before this kit.
#  No phone number, no patient detail is read or printed here.
# =============================================================================
import datetime as dt
import json
import os
import sqlite3
import sys

KIT = "S1505_DARPAN_LOOK_FIRST"
VERSION = "1.0"

DDL = (
    "CREATE TABLE IF NOT EXISTS order_look_sheet (sheet_key TEXT PRIMARY KEY, sheet_id INTEGER, at TEXT NOT NULL, n_lines INTEGER, n_look INTEGER)",
    "CREATE TABLE IF NOT EXISTS order_look (sheet_key TEXT NOT NULL, line_id INTEGER NOT NULL, sn TEXT, vendor TEXT, item TEXT NOT NULL,"
    " reasons TEXT NOT NULL, why TEXT, stock TEXT, qty0 INTEGER, answer TEXT, qty INTEGER, by TEXT, at TEXT,"
    " PRIMARY KEY (sheet_key, line_id))",
    "CREATE TABLE IF NOT EXISTS order_look_act (id INTEGER PRIMARY KEY, sheet_key TEXT, line_id INTEGER, item TEXT, act TEXT NOT NULL,"
    " qty INTEGER, by TEXT, at TEXT NOT NULL)",
)
DEFAULTS = (
    ("look.on", "1", "S1505: Darpan's look list on a new Marg sheet; his OK waits until each line is answered (1); 0 = as before S1505"),
    ("look.times", "3", "S1505: a sheet line asking this many times the last Marg purchase or more is put to Darpan to look at"),
)
ANSWERS = ("keep", "remove", "qty")


def log(where, e):
    print("S1505 %s: %r" % (where, e), file=sys.stderr)


def _OS():
    import order_sheet                                         # noqa: PLC0415 -- beside this file
    return order_sheet


def _D():
    import order_d1053                                         # noqa: PLC0415
    return order_d1053


def _DB():
    import darpan_book                                         # noqa: PLC0415
    return darpan_book


def _OB():
    import order_book                                          # noqa: PLC0415
    return order_book


def _has(con, t):
    return bool(con.execute("SELECT 1 FROM sqlite_master WHERE type IN ('table','view') AND name=?", (t,)).fetchone())


def setting(con, key):
    d = dict((k, v) for k, v, _n in DEFAULTS).get(key, "")
    try:
        r = con.execute("SELECT value FROM setting WHERE key=?", (key,)).fetchone()
    except sqlite3.Error:
        r = None
    return str(r[0]).strip() if r and r[0] not in (None, "") else d


def _int(con, key, d):
    try:
        return int(float(setting(con, key) or d))
    except (TypeError, ValueError):
        return d


def ensure(con):
    for x in DDL:
        con.execute(x)
    con.execute("CREATE TABLE IF NOT EXISTS setting (key TEXT PRIMARY KEY, value TEXT, note TEXT)")
    have = {r[0] for r in con.execute("SELECT key FROM setting WHERE key IN (%s)" % ",".join("?" * len(DEFAULTS)), [k for k, _v, _n in DEFAULTS])}
    if any(k not in have for k, _v, _n in DEFAULTS):
        for k, v, n in DEFAULTS:
            con.execute("INSERT OR IGNORE INTO setting (key, value, note) VALUES (?,?,?)", (k, v, n))
        con.commit()


def on(con):
    return setting(con, "look.on") == "1"


def ddmm(iso):
    s = str(iso or "")
    return "%s-%s" % (s[8:10], s[5:7]) if len(s) >= 10 else ""


def _cover_days(con):
    try:
        r = con.execute("SELECT value FROM setting WHERE key='s1033.cover_days'").fetchone()
        return int(float(r[0])) if r and r[0] not in (None, "") else 45
    except (sqlite3.Error, TypeError, ValueError):
        return 45


# ------------------------------------------------------------------ the sheet of now
def sheet(con):
    """(key, sheet row or None, final row or None) -- the newest Marg sheet, as Darpan's OK goes by it."""
    D = _D()
    key, ns = D.sheet_now(con)
    return key, ns, (D.final_row(con, key) if ns else None)


def _card_lines(con, cards=None):
    """{line_id: (card, line)} -- the sheet lines on today's cards."""
    out = {}
    for e in (cards if cards is not None else _OS().entries(con)):
        for l in e["lines"]:
            if str(l.get("src")) == "sheet" and str(l.get("ref") or "").isdigit():
                out[int(l["ref"])] = (e, l)
    return out


# ------------------------------------------------------------------ (1) the judging, once per sheet
def _reasons(con, sid, taken_at, rows, cards):
    """[(line_id, reasons, why_text, stock_text)] for the sheet's own lines on the cards."""
    OS, DB, OB = _OS(), _DB(), _OB()
    today = OS.today()
    cov = _cover_days(con)
    times = max(2, _int(con, "look.times", 3))
    F = DB.Facts(con, today, wait=True)
    try:
        K = OB.Keys(con)
    except Exception as e:                                     # noqa: BLE001
        log("keys", e)
        K = None
    sp = None
    try:
        p = OB.SPINE_DEFAULT
        if os.path.exists(p):
            sp = sqlite3.connect("file:%s?mode=ro" % p, uri=True)
    except sqlite3.Error as e:
        log("spine", e)
        sp = None
    try:
        open_lines = []
        try:
            open_lines = [b for b in OB.lines(con, OB.OPEN) if str(b.get("at") or b.get("day") or "") < str(taken_at or "9")]
        except Exception as e:                                 # noqa: BLE001
            log("book", e)
        out = []
        for r in rows:
            lid, item, sn = int(r["id"]), r["item"], r["supplier_norm"]
            if lid not in cards:
                continue
            ps = max(1, int(r["pack_size"] or 1))
            why, words = [], []
            f = {}
            try:
                f = F.of(item, ps)
            except Exception as e:                             # noqa: BLE001
                log("facts", e)
            # way -- already on its way (the order book: not come, not dropped, ordered before this sheet)
            try:
                ks = K.keyset(item) if K is not None else {OB.inorm(item)}
                way = [b for b in open_lines if (K.keyset(b["item"]) if K is not None else {OB.inorm(b["item"])}) & ks]
            except Exception as e:                             # noqa: BLE001
                log("way", e)
                way = []
            if way:
                left = sum(max(0.0, float(b["packs"] or 0) - float(b["came_packs"] or 0)) * int(b["pack_size"] or 1) for b in way)
                bps = int(way[0]["pack_size"] or ps)
                why.append("way")
                words.append("Pehle se raste mein: %s (order %s)" % (DB.packs_text(left, bps), ddmm(way[-1].get("day"))))
            # 45d -- the stock of record lasts more than cover days (or stock and no sale)
            u = f.get("units")
            if u is not None and float(u) >= ps:
                if f.get("no_sale"):
                    why.append("45d")
                    words.append("Stock %s, bikri nahi" % f.get("stock"))
                elif f.get("days") is not None and float(f["days"]) > cov:
                    why.append("45d")
                    words.append("Stock %d din ka (%d se zyada)" % (int(f["days"]), cov))
            # 3x -- the sheet asks times x the last Marg purchase or more
            try:
                if sp is not None and K is not None and int(r["units"] or 0) > 0:
                    lp = sp.execute("SELECT units, date FROM sp_purchase_line WHERE k20=? AND date<? AND COALESCE(direction,'PURCHASE')='PURCHASE' "
                                    "ORDER BY date DESC, bill DESC LIMIT 1", (K.key(item), str(taken_at)[:10])).fetchone()
                    if lp and lp[0] and float(lp[0]) > 0 and int(r["units"]) >= times * float(lp[0]):
                        why.append("3x")
                        words.append("%d guna: pichhli baar %s liye (%s)" % (int(r["units"] // float(lp[0])), DB.packs_text(lp[0], ps), ddmm(lp[1])))
            except sqlite3.Error as e:
                log("3x", e)
            # none -- the same dealer said out of stock, still open
            try:
                if _has(con, "order_s778_na"):
                    na = con.execute("SELECT at FROM order_s778_na WHERE supplier_norm=? AND item_norm=? AND at<? AND cleared_at IS NULL "
                                     "AND status IN ('stop','keep','asked') ORDER BY at DESC LIMIT 1",
                                     (sn, OB.inorm(item), str(taken_at))).fetchone()
                    if na:
                        why.append("none")
                        words.append("Dealer ne kaha nahi hai (%s)" % ddmm(na[0]))
            except sqlite3.Error as e:
                log("none", e)
            if why:
                out.append((lid, why, " · ".join(words), f.get("stock") or ""))
        return out
    finally:
        F.close()
        if sp is not None:
            sp.close()


def judge(con, cards=None):
    """Make the sheet's look list once (only before its OK). Returns the sheet key or None."""
    if not on(con):
        return None
    ensure(con)
    key, ns, fr = sheet(con)
    if not ns:
        return None
    if con.execute("SELECT 1 FROM order_look_sheet WHERE sheet_key=?", (key,)).fetchone() or fr:
        return key
    sid = int(ns["id"])
    con.row_factory, rf = sqlite3.Row, con.row_factory
    try:
        rows = [dict(r) for r in con.execute("SELECT * FROM order_sheet_line WHERE first_sheet=? ORDER BY id", (sid,))]
    finally:
        con.row_factory = rf
    cl = _card_lines(con, cards)
    found = _reasons(con, sid, ns.get("taken_at"), rows, cl)
    OS = _OS()
    at = OS.now_iso()
    if con.in_transaction:
        con.commit()
    try:
        cur = con.execute("INSERT OR IGNORE INTO order_look_sheet (sheet_key, sheet_id, at, n_lines, n_look) VALUES (?,?,?,?,?)",
                          (key, sid, at, sum(1 for r in rows if int(r["id"]) in cl), len(found)))
        if cur.rowcount == 1:
            for lid, why, words, stock in found:
                e, l = cl[lid]
                con.execute("INSERT OR IGNORE INTO order_look (sheet_key, line_id, sn, vendor, item, reasons, why, stock, qty0) VALUES (?,?,?,?,?,?,?,?,?)",
                            (key, lid, e["sn"], e["vendor"], l["item"], json.dumps(why), words, stock, int(l.get("qty") or 0)))
            OS.audit(con, "system", "s1505_judged", key, dict(n_look=len(found), kit=KIT))
        con.commit()
    except sqlite3.Error:
        con.rollback()
        raise
    return key


# ------------------------------------------------------------------ what the screens draw
def view(con, me="staff", cards=None):
    """dict(on, key, sheet_at, final, lines=[...], n, left, can) -- the look list with each line's answer and its card line now."""
    if not on(con):
        return dict(on=False)
    ensure(con)
    OS, D = _OS(), _D()
    if cards is None:
        cards = OS.entries(con)
    key = judge(con, cards)
    k2, ns, fr = sheet(con)
    if not key or not ns:
        return dict(on=True, key=k2, final=bool(fr), lines=[], n=0, left=0, can=False, sheet_at="")
    cl = _card_lines(con, cards)
    con.row_factory, rf = sqlite3.Row, con.row_factory
    try:
        rows = [dict(r) for r in con.execute("SELECT * FROM order_look WHERE sheet_key=? ORDER BY vendor, item", (key,))]
    finally:
        con.row_factory = rf
    lines, left = [], 0
    for r in rows:
        c = cl.get(int(r["line_id"]))
        on_card = c is not None
        ans = r["answer"] if r["answer"] in ANSWERS else None
        if not ans and not on_card:
            ans = "gone"                                       # left the order another way: nothing to answer
        x = dict(line_id=int(r["line_id"]), sn=r["sn"], vendor=D.short(r["vendor"] or ""), item=r["item"], why=r["why"] or "",
                 reasons=json.loads(r["reasons"] or "[]"), stock=r["stock"] or "", answer=ans, by=r["by"] or "", at=D.hm(r["at"]),
                 on_card=on_card, qty=None, qty_text="")
        if on_card:
            e, l = c
            x.update(qty=int(l.get("qty") or 0), qty_text=D.dev(OS.qty_of(l, False, con=con)),
                     open=(not e.get("draft") and (e.get("state") or "pending") == "pending"))
        if not ans:
            left += 1
        lines.append(x)
    return dict(on=True, kit=KIT, key=key, sheet_at=D.hm(ns.get("taken_at")), final=bool(fr), lines=lines, n=len(lines), left=left,
                can=bool(me == "staff" and not fr))


def left_n(con):
    """How many look lines still wait for an answer (0 when off / nothing). Raises on a fault -- the gate catches it."""
    if not on(con):
        return 0
    return int(view(con, "staff").get("left") or 0)


# ------------------------------------------------------------------ (2) the answers
def _rec(con, key, lid, item, act, qty, who, at):
    con.execute("INSERT INTO order_look_act (sheet_key, line_id, item, act, qty, by, at) VALUES (?,?,?,?,?,?,?)", (key, lid, item, act, qty, who, at))


def record(con, who, line_id, answer, qty=None):
    """Write the answer of a look line of the sheet of now (no commit). True when it was a look line."""
    if answer not in ANSWERS:
        return False
    key, ns, fr = sheet(con)
    if not ns or fr:
        return False
    r = con.execute("SELECT item FROM order_look WHERE sheet_key=? AND line_id=?", (key, int(line_id))).fetchone()
    if not r:
        return False
    at = _OS().now_iso()
    con.execute("UPDATE order_look SET answer=?, qty=?, by=?, at=? WHERE sheet_key=? AND line_id=?", (answer, qty, who, at, key, int(line_id)))
    _rec(con, key, int(line_id), r[0], answer, qty, who, at)
    return True


def _err(code, msg, st=409):
    return dict(ok=False, error=code, message=msg), st


def act(con, who, b):
    """POST {do: keep | remove | qty (delta) | undo, line_id} -- Darpan's taps on the look list. -> (body, status)."""
    if not isinstance(b, dict):
        return _err("bad_request", "?", 400)
    if not on(con):
        return _err("off", "यह अभी बंद है")
    ensure(con)
    do = str(b.get("do") or "")
    try:
        lid = int(b.get("line_id"))
    except (TypeError, ValueError):
        return _err("bad_request", "?", 400)
    key, ns, fr = sheet(con)
    if not ns:
        return _err("no_sheet", "आज की Marg सूची अभी नहीं आई")
    if fr:
        return _err("locked", "OK हो चुका है — सूची अब नहीं बदलती")
    judge(con)
    con.row_factory, rf = sqlite3.Row, con.row_factory
    try:
        r = con.execute("SELECT * FROM order_look WHERE sheet_key=? AND line_id=?", (key, lid)).fetchone()
        r = dict(r) if r else None
    finally:
        con.row_factory = rf
    if not r:
        return _err("not_look", "यह दवा देखने वाली सूची में नहीं है")
    OS, DB = _OS(), _DB()
    cl = _card_lines(con)
    c = cl.get(lid)
    if do == "undo":
        if not r["answer"]:
            return dict(ok=True, line_id=lid, already=True), 200
        at = OS.now_iso()
        if r["answer"] == "remove":
            ed = con.execute("SELECT removed, by, at FROM s454_line_edit WHERE src='sheet' AND ref=? AND item=?", (str(lid), r["item"])).fetchone()
            if not ed or not ed[0] or str(ed[1] or "") != str(r["by"] or ""):
                return _err("cannot_undo", "यह दवा अब वापस नहीं आ सकती — ऊपर + दवा जोड़ो से जोड़िए")
            con.execute("DELETE FROM s454_line_edit WHERE src='sheet' AND ref=? AND item=? AND removed=1", (str(lid), r["item"]))
        con.execute("UPDATE order_look SET answer=NULL, qty=NULL, by=NULL, at=NULL WHERE sheet_key=? AND line_id=?", (key, lid))
        _rec(con, key, lid, r["item"], "undo", None, who, at)
        OS.audit(con, who, "s1505_undo", str(lid), dict(item=r["item"], was=r["answer"], kit=KIT))
        con.commit()
        _D().clear_cache()
        return dict(ok=True, line_id=lid, undone=True), 200
    if c is None:
        return _err("gone", "यह लाइन अब ऑर्डर में नहीं है")
    e, l = c
    k = dict(sn=e["sn"], src="sheet", ref=str(lid), item=l["item"])
    if do == "keep":
        record(con, who, lid, "keep", int(l.get("qty") or 0))
        OS.audit(con, who, "s1505_keep", str(lid), dict(item=l["item"], kit=KIT))
        con.commit()
        return dict(ok=True, line_id=lid, answer="keep"), 200
    if do in ("remove", "qty"):
        body = dict(k, do=do)
        if do == "qty":
            body["delta"] = b.get("delta")
        res, code = DB.act(con, who, body)                     # darpan_book's own door; its S1505 wrap records the answer
        return res, code
    return _err("bad_do", "?", 400)


# ------------------------------------------------------------------ (3) the gate
def gate(con, who):
    """None, or (body, 409) when Darpan's OK must wait for the look list. The owner is not held; any fault: not held."""
    try:
        if not on(con):
            return None
        _k, ns, fr = sheet(con)
        if not ns or fr:
            return None
        try:
            import order_today as OT                           # noqa: PLC0415
            if OT.who_kind(con, who) == "owner":
                return None
        except Exception as e:                                 # noqa: BLE001
            log("who", e)
        n = left_n(con)
        if n > 0:
            return dict(ok=False, error="look", look_left=n,
                        message="OK band hai — abhi %d dawa check karni %s" % (n, "hai" if n == 1 else "hain")), 409
    except Exception as e:                                     # noqa: BLE001 -- never hold the OK on a fault
        log("gate", e)
        try:
            con.rollback()
        except Exception:                                      # noqa: BLE001
            pass
    return None


# ------------------------------------------------------------------ (4) after the OK: dealer by dealer, from the order book
WORD = {"wait": "Bhejna baaki", "way": "Raste mein", "late": "Late", "came": "Aa gaya", "part": "Kuch aaya", "none": "Nahi aaya",
        "oos": "Dealer ke paas nahi"}


def after(con, cards=None):
    """dict(key, ok_at, ok_day, dealers=[dict(sn, vendor, n, state, word, sent, lines=[detail])]) for the sheet of now once OK'd; else None."""
    if not on(con):
        return None
    key, ns, fr = sheet(con)
    if not ns or not fr:
        return None
    OS, D, DB, OB = _OS(), _D(), _DB(), _OB()
    sid = int(ns["id"])
    oids = sorted({int(r[0]) for r in con.execute("SELECT DISTINCT l.order_id FROM order_sheet_line l JOIN purchase_order o ON o.id=l.order_id "
                                                  "WHERE (l.first_sheet=? OR l.last_sheet=?) AND o.created_at>=?",   # an older order re-listed is not this one
                                                  (sid, sid, str(ns.get("taken_at") or "")))})
    by = {}
    if oids and _has(con, "order_book_line"):
        con.row_factory, rf = sqlite3.Row, con.row_factory
        try:
            bl = [dict(r) for r in con.execute("SELECT * FROM order_book_line WHERE order_id IN (%s) ORDER BY vendor, line_id"
                                               % ",".join("?" * len(oids)), oids)]
        finally:
            con.row_factory = rf
        for l in bl:
            by.setdefault(str(l["sn"] or ""), dict(sn=str(l["sn"] or ""), vendor=l["vendor"] or "", sent=l["day"], ls=[]))["ls"].append(l)
    billed = {}                                                # the book's answer of a bill above the order (S1501 writes it), packs
    try:
        ids = [int(l["line_id"]) for g in by.values() for l in g["ls"]]
        if ids and _has(con, "purchase_order_line"):
            for i, q in con.execute("SELECT id, billed_qty FROM purchase_order_line WHERE id IN (%s)" % ",".join("?" * len(ids)), ids):
                if q is not None:
                    billed[int(i)] = float(q)
    except sqlite3.Error as e:
        log("billed", e)
    out = []
    for sn, g in by.items():
        ls = g["ls"]
        st = [str(l["state"]) for l in ls]
        came = [l for l in ls if float(l["came_packs"] or 0) > 0]
        short = [l for l in came if float(l["came_packs"] or 0) < float(l["packs"] or 0)]
        more = [l for l in came if billed.get(int(l["line_id"]), 0) > float(l["packs"] or 0)]
        notc = [l for l in ls if float(l["came_packs"] or 0) <= 0]
        if not came:
            if all(s == "out_of_stock" for s in st):
                state = "oos"
            elif any(s == "on_the_way" for s in st) and not any(s == "still_to_come" for s in st):
                state = "way"
            elif any(s in OB.OPEN for s in st):
                state = "late"
            else:
                state = "none"
        elif not notc and not short:
            state = "came"
        else:
            state = "part"
        det = []
        if state in ("came", "part"):
            for l in ls:
                ps = int(l["pack_size"] or 1)
                q, c = float(l["packs"] or 0), float(l["came_packs"] or 0)
                qt, ct = DB.packs_text(q * ps, ps), DB.packs_text(c * ps, ps)
                if c <= 0 and state == "part":
                    det.append(dict(kind=("baaki" if str(l["state"]) in OB.OPEN else "nahi"),
                                    text=("Abhi baaki: %s (%s)" if str(l["state"]) in OB.OPEN else "Nahi aayi: %s (%s)") % (l["item"], qt)))
                elif 0 < c < q:
                    det.append(dict(kind="kam", text="Kam aayi: %s — %s mangayi, %s aayi" % (l["item"], qt, ct)))
                elif c > 0 and billed.get(int(l["line_id"]), 0) > q:
                    det.append(dict(kind="zyada", text="Zyada aayi: %s — %s mangayi, %s aayi"
                                    % (l["item"], qt, DB.packs_text(billed[int(l["line_id"])] * ps, ps))))
        out.append(dict(sn=sn, vendor=D.short(g["vendor"]), n=len(ls), n_came=len(came), state=state, word=WORD[state],
                        sent=ddmm(g["sent"]), lines=det))
    try:
        for e in (cards if cards is not None else OS.entries(con)):
            if e["sn"] not in by and e.get("lines"):
                out.append(dict(sn=e["sn"], vendor=D.short(e["vendor"]), n=len(e["lines"]), n_came=0, state="wait", word=WORD["wait"],
                                sent="", lines=[]))
    except Exception as e:                                     # noqa: BLE001
        log("after cards", e)
    rank = {"wait": 0, "none": 1, "oos": 2, "late": 3, "part": 4, "way": 5, "came": 6}
    out.sort(key=lambda x: (rank.get(x["state"], 9), 0 if x["lines"] else 1, x["vendor"]))
    return dict(kit=KIT, key=key, ok_at=D.hm(fr.get("at")), ok_day=ddmm(fr.get("at")), dealers=out)


def card(con, me="staff"):
    """The read-only door's answer: the sheet, the OK with its own day, the look list, the OK'd orders dealer by dealer."""
    if not on(con):
        return dict(ok=True, on=False)
    cards = _OS().entries(con)
    v = view(con, me, cards)
    return dict(ok=True, on=True, kit=KIT, look=v, after=after(con, cards))



# ---- S1559_DELIVERY_SETTLE (23-Dec-2026, Sanjeevni S751; plan V2 kit 9; his "Yes, build" 07:01 IST, and his rule the same minute: Hinglish
#      on staff cards is written in Devanagari only) -------------------------------------------------------------------------------------
#  order_short.py's S1559 block beside this file. (a) The after-OK card (screen 2 of S1505) in Devanagari: the dealer words and the
#  medicine lines (कम आई / नहीं आई / अभी बाकी / ज़्यादा आई), and under a short or missing line what the system did with it ("→ फिर मंगाई:
#  20 strip · Mon 21-Dec", "→ इतना ही चाहिए था · बंद", ...). (b) card() carries `short_ask` (inside `look`): the medicines a dealer has
#  missed twice running, with Darpan's two buttons. (c) act() takes {do: s1559_again | s1559_no, ref} -- his answer through this door.
#  Off (settle.on 0) or any fault: S1505's card exactly as before.
WORD_S1505 = dict(WORD)
WORD_HI = {"wait": "भेजना बाकी", "way": "रास्ते में", "late": "Late", "came": "आ गया", "part": "कुछ आया", "none": "नहीं आया",
           "oos": "Dealer के पास नहीं"}
_after_before_s1559 = after


def _s1559_hi_line(x):
    t = str(x.get("text") or "")
    for a, b in (("Abhi baaki: ", "अभी बाकी: "), ("Nahi aayi: ", "नहीं आई: "), ("Kam aayi: ", "कम आई: "), ("Zyada aayi: ", "ज़्यादा आई: ")):
        if t.startswith(a):
            t = b + t[len(a):]
    t = t.replace(" mangayi, ", " मंगाई, ")
    if t.endswith(" aayi"):
        t = t[:-5] + " आई"
    return dict(x, text=t)


def after(con, cards=None):                                       # noqa: F811 -- S1559
    A = _after_before_s1559(con, cards)
    if not A:
        return A
    try:
        import order_short as SH                                  # noqa: PLC0415 -- beside this file
        if not SH.s1559_on(con):
            return A
        key, ns, fr = sheet(con)
        sid = int(ns["id"]) if ns else 0
        oids = sorted({int(r[0]) for r in con.execute("SELECT DISTINCT l.order_id FROM order_sheet_line l JOIN purchase_order o ON o.id=l.order_id "
                                                      "WHERE (l.first_sheet=? OR l.last_sheet=?) AND o.created_at>=?",
                                                      (sid, sid, str((ns or {}).get("taken_at") or "")))}) if ns else []
        items = {}
        if oids:
            for lid, sn, item in con.execute("SELECT line_id, sn, item FROM order_book_line WHERE order_id IN (%s)" % ",".join("?" * len(oids)), oids):
                items.setdefault(str(sn or ""), []).append((str(item or ""), int(lid)))
        W = SH.words_hi(con, [lid for v in items.values() for _i, lid in v])
        for d in A.get("dealers") or []:
            d["word"] = WORD_HI.get(d.get("state"), d.get("word"))
            ls = []
            for x in d.get("lines") or []:
                y = _s1559_hi_line(x)
                ls.append(y)
                if x.get("kind") in ("kam", "nahi"):
                    t, lid = str(x.get("text") or ""), None
                    for it, li in items.get(str(d.get("sn") or ""), []):
                        if t.startswith("Kam aayi: %s — " % it) or t.startswith("Nahi aayi: %s (" % it):
                            lid = li
                            break
                    if lid is not None and W.get(lid):
                        ls.append(dict(kind="s1559o", text=W[lid]))
            d["lines"] = ls
        A["hi"] = True
    except Exception as e:                                         # noqa: BLE001 -- S1505's card as before
        log("S1559 after", e)
    return A


_card_before_s1559 = card


def card(con, me="staff"):                                        # noqa: F811 -- S1559
    c = _card_before_s1559(con, me)
    try:
        import order_short as SH                                  # noqa: PLC0415
        if c.get("on") and SH.s1559_on(con):
            q = SH.asks(con)
            lk = c.get("look")
            if not isinstance(lk, dict):
                lk = dict(on=False)
            c["look"] = dict(lk, short_ask=q)
    except Exception as e:                                         # noqa: BLE001
        log("S1559 card", e)
    return c


_act_before_s1559 = act


def act(con, who, b):                                             # noqa: F811 -- S1559
    if isinstance(b, dict) and str(b.get("do") or "") in ("s1559_again", "s1559_no"):
        import order_short as SH                                  # noqa: PLC0415
        return SH.answer(con, who, str(b.get("ref") or ""), str(b["do"])[6:])
    return _act_before_s1559(con, who, b)
# ---- S1559 end ----------------------------------------------------------------------------------------------------------------------------

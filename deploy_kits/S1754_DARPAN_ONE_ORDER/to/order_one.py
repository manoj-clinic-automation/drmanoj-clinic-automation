#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# =============================================================================
#  order_one.py  ·  v1.0  ·  kit S1754_DARPAN_ONE_ORDER  ·  Sanjeevni session 830  ·  30-Dec-2026
#  D1770 (his words 30-Dec 19:04, 19:12), his FINAL 20:40 on the mock-up https://claude.ai/artifact/QP6r78tH3yixV3hvTTBhpa and his word
#  20:41 ("today we did not want to order anything ... the order stays added to the next day"). Plan: S825_DARPAN_ONE_ORDER_PLAN.
#
#  DARPAN'S ORDER TAB HAS ONE LIST AND ONE OK. This file is the tab's one reader (view) and one door (post). It computes no order of its own:
#    * no Marg sheet of today -> the system's list (order_today / order_road, S1027); his OK or the owner's sends it to reception;
#    * a Marg sheet of today  -> his sheet's lines at his quantity (darpan_book), the look list (look_first), and the medicines only the
#      system has (order_sheetcheck's extras): out or one.low_days of stock -> in unless he takes it out; the rest out unless he adds;
#    * a sheet after the OK   -> only its new medicines wait for one more OK (order_sheetcheck's extra order).
#  A HUMAN'S CALL (order_one_ask). A medicine sold on one.few_days days or fewer in one.window_days, or in bursts (two or more gaps of
#    one.gap_days), or whose pace rests on one big day / a handful of days while it sold on one.sign_days days or fewer, is never ordered by
#    itself: it is asked, with its real sales. Darpan's OK waits for the answers; the owner's does not, and an unanswered one stays out.
#    "Not now" rests it until it sells again (or one.rest_days: a medicine out of stock cannot sell). Braces, "keep N on the shelf" lines, a
#    new medicine's first lot and anything a person added are not asked.
#  NO ORDER TODAY (order_one_skip). Darpan or the owner says so: the day's list closes (order_s1033_closed), nobody is reminded, and what stood
#    on it waits for the next ordering day (order_one_line): there it joins the list unless the system asks for it afresh -- the system's own
#    fresh figure then stands, but a quantity or a medicine a PERSON put in is kept. A medicine ordered meanwhile is dropped.
#  order_one_line is an overlay: the engine's rows (order_proposal) are not touched before the OK, so the morning's re-make still runs. The
#    OK (order_road.ok) writes the overlay into the rows it sends (apply) inside its own transaction.
#  Switch: setting one.on (1). 0 = nothing asked, nothing carried, no "no order today"; the tab still draws its one list.
#  Run: python3 order_one.py skip-day YYYY-MM-DD <login>   (the kit's data step; idempotent) | state
#  No phone number, no patient detail is read or printed here.
# =============================================================================
import datetime as dt
import json
import os
import sqlite3
import sys

KIT = "S1754_DARPAN_ONE_ORDER"
VERSION = "1.0"
HERE = os.path.dirname(os.path.abspath(__file__))
WHY_SKIP = "S1754: no order today"
DDL = (
    "CREATE TABLE IF NOT EXISTS order_one_ask (day TEXT NOT NULL, k TEXT NOT NULL, item TEXT NOT NULL, sn TEXT, vendor TEXT, facts TEXT,"
    " answer TEXT, qty INTEGER, by TEXT, at TEXT, made_at TEXT NOT NULL, PRIMARY KEY (day, k))",
    "CREATE TABLE IF NOT EXISTS order_one_line (id INTEGER PRIMARY KEY, day TEXT NOT NULL, k TEXT NOT NULL, item TEXT NOT NULL, sn TEXT NOT NULL,"
    " vendor TEXT, qty INTEGER NOT NULL, unit TEXT, pack_size INTEGER, packing TEXT, rate_p INTEGER, src TEXT NOT NULL, from_day TEXT,"
    " ask INTEGER NOT NULL DEFAULT 0, removed INTEGER NOT NULL DEFAULT 0, by TEXT, at TEXT NOT NULL, done_at TEXT, UNIQUE (day, k))",
    "CREATE TABLE IF NOT EXISTS order_one_skip (day TEXT PRIMARY KEY, by TEXT NOT NULL, at TEXT NOT NULL, snap TEXT NOT NULL, undone_at TEXT,"
    " undone_by TEXT, carried_to TEXT, carried_at TEXT)",
    "CREATE TABLE IF NOT EXISTS order_one_act (id INTEGER PRIMARY KEY, day TEXT NOT NULL, item TEXT, act TEXT NOT NULL, qty INTEGER, by TEXT, at TEXT NOT NULL)",
)
DEFAULTS = (
    ("one.on", "1", "S1754: Darpan's one order list -- the human's-call questions, 'no order today' and its carry (1); 0 = off"),
    ("one.low_days", "3", "S1754: on a Marg-sheet day a system-only medicine with this many days of stock or less is in unless Darpan takes it out"),
    ("one.window_days", "182", "S1754: the sales looked at for a human's-call question"),
    ("one.few_days", "3", "S1754: sold on this many days or fewer in the window -> asked, never ordered by itself"),
    ("one.gap_days", "21", "S1754: two or more gaps of this many days between sale days -> asked"),
    ("one.sign_days", "12", "S1754: one big day / a handful of days makes the pace AND sold on this many days or fewer -> asked"),
    ("one.rest_days", "30", "S1754: 'not now' rests a medicine until it sells again, at the longest this many days"),
)
_CLEAR = {}                                                    # {(day, k)}: judged, not a question -- not judged again by this process


def log(where, e):
    print("S1754 %s: %r" % (where, e), file=sys.stderr)


def _m(name):
    return __import__(name)                                    # beside this file, on use


def _OS():
    return _m("order_sheet")


def _OR():
    return _m("order_rules")


def _OT():
    return _m("order_today")


def _R():
    return _m("order_road")


def _SC():
    return _m("order_sheetcheck")


def _D():
    return _m("order_d1053")


def _DB():
    return _m("darpan_book")


def _LF():
    return _m("look_first")


def now_iso():
    return dt.datetime.now().replace(microsecond=0).isoformat()


def today():
    return _OS().today()


def norm(s):
    return _SC().norm(s)


def _has(con, t):
    return bool(con.execute("SELECT 1 FROM sqlite_master WHERE type IN ('table','view') AND name=?", (t,)).fetchone())


def setting(con, key):
    d = dict((k, v) for k, v, _n in DEFAULTS).get(key, "")
    try:
        r = con.execute("SELECT value FROM setting WHERE key=?", (key,)).fetchone()
    except sqlite3.Error:
        r = None
    return str(r[0]).strip() if r and r[0] not in (None, "") else d


def _int(con, key):
    try:
        return int(float(setting(con, key)))
    except (TypeError, ValueError):
        return int(dict((k, v) for k, v, _n in DEFAULTS)[key])


def ensure(con):
    if _has(con, "order_one_act") and con.execute("SELECT COUNT(*) FROM setting WHERE key LIKE 'one.%'").fetchone()[0] >= len(DEFAULTS):
        return
    for d in DDL:
        con.execute(d)
    for k, v, n in DEFAULTS:
        con.execute("INSERT OR IGNORE INTO setting (key, value, note) VALUES (?,?,?)", (k, v, n))
    con.commit()


def on(con):
    """The questions, the carry and 'no order today' -- only while the system order itself is on."""
    try:
        return setting(con, "one.on") == "1" and bool(_OT().on(con)) and _R()._global_source(con) == "marg_sheet"
    except Exception as e:                                     # noqa: BLE001
        log("on", e)
        return False


def _js(s, d=None):
    try:
        v = json.loads(s) if isinstance(s, str) else s
    except (TypeError, ValueError):
        return d
    return v if v is not None else d


def _hm(iso):
    s = str(iso or "")
    return s[11:16] if len(s) >= 16 else ""


def _ddmm(iso):
    s = str(iso or "")[:10]
    return "%s-%s" % (s[8:10], s[5:7]) if len(s) == 10 else ""


def _strip(l):
    return str(l.get("unit") or "").startswith("strip") or (not l.get("unit") and int(l.get("pack_size") or 1) > 1)


def _step(q, strip, up):
    """− / + as the tab steps: strips 10 at 20 or more, 5 at 10 or more, else 1; pieces 10 at 50 or more, else 1. Never below 1."""
    q = int(q or 1)
    ref = q if up else q - 1                                   # coming down, the step of the figure below
    s = (10 if ref >= 20 else 5 if ref >= 10 else 1) if strip else (10 if ref >= 50 else 1)
    return max(1, q + (s if up else -s))


def _act_log(con, day, item, act, qty, who):
    con.execute("INSERT INTO order_one_act (day, item, act, qty, by, at) VALUES (?,?,?,?,?,?)", (day, item, act, qty, who, now_iso()))


def _err(code, msg, st=409, **k):
    return dict(ok=False, error=code, message=msg, **k), st


# ------------------------------------------------------------------ the real sales of a medicine
class Sales:
    """The shop's own bill lines (sale_line_item, returns left out) of the window before `day`, under every name the record knows for an item."""

    def __init__(self, con, day):
        self.con, self.day = con, day
        d = dt.date.fromisoformat(day)
        self.since = (d - dt.timedelta(days=_int(con, "one.window_days"))).isoformat()
        self.near = (d - dt.timedelta(days=28)).isoformat()
        self.names = {}
        try:
            for item, forms in con.execute("SELECT item, forms_json FROM stock_of_record"):
                ns = {str(item)} | {str(f) for f in (_js(forms, []) or [])}
                for n in list(ns):
                    self.names.setdefault(norm(n), set()).update(ns)
        except sqlite3.Error as e:
            log("record", e)

    def of(self, item, pack):
        p = max(1, int(pack or 1))
        ns = sorted(self.names.get(norm(item), set()) | {str(item)})
        by = {}
        for i in range(0, len(ns), 400):
            q = ns[i:i + 400]
            for bd, raw in self.con.execute("SELECT business_date, qty_raw FROM sale_line_item WHERE unit='medical' AND is_return=0 AND business_date>=? "
                                            "AND business_date<? AND item_name IN (%s)" % ",".join("?" * len(q)), [self.since, self.day] + q):
                by[bd] = by.get(bd, 0.0) + _units(raw, p)
        ds = sorted(by)
        dd = [dt.date.fromisoformat(x) for x in ds]
        gd = _int(self.con, "one.gap_days")
        near = [by[x] for x in ds if x >= self.near]
        tot = sum(near)
        return dict(n=len(ds), units=sum(by.values()), last=ds[-1] if ds else "", last_units=by[ds[-1]] if ds else 0, pack=p,
                    gaps=sum(1 for a, b in zip(dd, dd[1:]) if (b - a).days >= gd), near=len(near),
                    peak=(max(near) / tot if tot > 0 else 0.0))


def _units(raw, pack):
    s = str(raw or "").strip()
    try:
        if ":" in s:
            a, b = s.split(":", 1)
            return float(int(a or 0) * pack + int(b or 0))
        return float(s or 0) * pack
    except ValueError:
        return 0.0


def _why(con, f):
    """'few' | 'burst' | 'peak' | None -- the human's-call test on a medicine's real sales."""
    if f["n"] <= _int(con, "one.few_days"):
        return "few"
    if f["gaps"] >= 2:
        return "burst"
    if f["n"] <= _int(con, "one.sign_days") and (f["near"] < 5 or f["peak"] >= 0.40):   # purchase_app: THIN_SELL_DAYS, PEAK_SHARE_SPIKE
        return "peak"
    return None


def _qty_words(units, pack, en):
    u = int(round(units or 0))
    if pack <= 1:
        return "%d" % u
    a, b = divmod(u, pack)
    t = "tab" if en else "गोली"
    return "%d strip" % a if not b else ("%d %s" % (b, t) if not a else "%d strip %d %s" % (a, b, t))


def words(f, en=False):
    if not f or not f.get("n"):
        return "no sale in 6 months" if en else "6 महीने में नहीं बिकी"
    last = _qty_words(f["last_units"], f["pack"], en)
    if en:
        return "sold on %d day%s in 6 months%s · last %s: %s" % (f["n"], "" if f["n"] == 1 else "s",
                                                                 "" if f["n"] == 1 else ", %s in all" % _qty_words(f["units"], f["pack"], True), _ddmm(f["last"]), last)
    if f["n"] == 1:
        return "6 महीने में 1 दिन बिकी · %s को %s" % (_ddmm(f["last"]), last)
    return "6 महीने में %d दिन बिकी, कुल %s · पिछली बार %s को %s" % (f["n"], _qty_words(f["units"], f["pack"], False), _ddmm(f["last"]), last)


# ------------------------------------------------------------------ the engine's lines and the overlay
def _plines(con, day, statuses=("open",)):
    """The engine's lines of a day that go out: fixed / interim rows of a dealer not paused, not held, not optional."""
    OR = _OR()
    out, paused = [], {}
    for r in con.execute("SELECT id, supplier_norm, vendor, kind, lines FROM order_proposal WHERE day=? AND kind IN ('fixed','interim') AND status IN (%s) "
                         "ORDER BY vendor, id" % ",".join("?" * len(statuses)), [day] + list(statuses)).fetchall():
        if r[1] not in paused:
            try:
                paused[r[1]] = bool(int(OR.rule_for(con, r[1]).get("paused") or 0))
            except Exception:                                  # noqa: BLE001
                paused[r[1]] = False
        if paused[r[1]]:
            continue
        for l in _js(r[4], []) or []:
            if isinstance(l, dict) and not l.get("held") and int(l.get("qty") or 0) > 0:
                out.append(dict(l, pid=r[0], sn=r[1], vendor=r[2], kind=r[3], k=norm(l.get("item"))))
    return out


def lines(con, day):
    """{k: row} of the overlay's live lines of a day (moved from a no-order day, or added by a person)."""
    if not _has(con, "order_one_line"):
        return {}
    cur = con.execute("SELECT * FROM order_one_line WHERE day=? AND removed=0 AND done_at IS NULL ORDER BY vendor, item", (day,))
    cols = [c[0] for c in cur.description]
    return {r["k"]: r for r in (dict(zip(cols, x)) for x in cur.fetchall())}


def has_lines(con, day):
    """Used by order_road.mode: the day has a list even if only moved / added lines stand on it."""
    try:
        return on(con) and bool(lines(con, day))
    except Exception as e:                                     # noqa: BLE001
        log("has_lines", e)
        return False


# ------------------------------------------------------------------ the questions
def _ask_rows(con, day):
    if not _has(con, "order_one_ask"):
        return {}
    cur = con.execute("SELECT * FROM order_one_ask WHERE day=?", (day,))
    cols = [c[0] for c in cur.description]
    return {r["k"]: r for r in (dict(zip(cols, x)) for x in cur.fetchall())}


def _never_ask(con, l):
    if l.get("added") or l.get("optional") or l.get("sn") == _OS()._ortho_norm(con):
        return True
    w = " ".join(str(x) for x in l["why"]) if isinstance(l.get("why"), list) else str(l.get("why") or "")
    return ("keep " in w and "on the shelf" in w) or "new medicine (first bought" in w


def judge(con, day, cand):
    """Write a question for each candidate line that is a human's call and has none yet. cand: dicts with k, item, sn, vendor, pack_size."""
    have = _ask_rows(con, day)
    over = lines(con, day)
    todo = []
    for l in cand:
        if l["k"] in have or (day, l["k"]) in _CLEAR:
            continue
        o = over.get(l["k"])
        if o and o["src"] in ("add", "hand"):                  # a person already said how much
            continue
        if _never_ask(con, l):
            continue
        todo.append(l)
    if not todo:
        return 0
    S = Sales(con, day)
    n = 0
    rest_from = (dt.date.fromisoformat(day) - dt.timedelta(days=_int(con, "one.rest_days"))).isoformat()
    for l in todo:
        f = S.of(l["item"], l.get("pack_size"))
        why = _why(con, f)
        if not why:
            _CLEAR[(day, l["k"])] = 1
            continue
        ans = by = at = None
        r = con.execute("SELECT day, answer, by, at FROM order_one_ask WHERE k=? AND day<? AND answer IN ('no','yes') ORDER BY day DESC LIMIT 1", (l["k"], day)).fetchone()
        if r and r[1] == "no" and r[0] >= rest_from and not (f["last"] and f["last"] > r[0]):
            ans, by, at = "rest", r[2], r[3]
        con.execute("INSERT OR IGNORE INTO order_one_ask (day, k, item, sn, vendor, facts, answer, by, at, made_at) VALUES (?,?,?,?,?,?,?,?,?,?)",
                    (day, l["k"], l["item"], l.get("sn"), l.get("vendor"), json.dumps(dict(f, why=why)), ans, by, at, now_iso()))
        n += 1
    con.commit()
    return n


def _first_sheet(con, day):
    """(sheet, final row) of today's newest FIRST Marg sheet on the Marg-sheet road; (None, None) otherwise."""
    SC = _SC()
    if not SC.on(con) or _R().road_of(con, day) == "darpan":
        return None, None
    ns = _OS().newest_sheet(con)
    if not ns or str(ns.get("newest_date") or "")[:10] != day or SC.role_of(con, ns, day) != "first":
        return None, None
    return ns, SC._final_of(con, ns["id"])


def _extras(con, sid):
    cur = con.execute("SELECT * FROM order_s1033_extra WHERE sheet_id=? ORDER BY vendor, item", (int(sid),))
    cols = [c[0] for c in cur.description]
    return [dict(d, k=norm(d["item"]), sn=d["supplier_norm"]) for d in (dict(zip(cols, x)) for x in cur.fetchall())]


def candidates(con, day):
    """(road, lines) the questions are made from: 'sheet' -> the system-only extras; 'sys' -> the engine's lines and the moved ones."""
    ns, _f = _first_sheet(con, day)
    if ns:
        return "sheet", _extras(con, ns["id"])
    E = _plines(con, day)
    seen = {l["k"] for l in E}
    return "sys", E + [dict(o, added=False) for o in lines(con, day).values() if o["k"] not in seen and o["ask"]]


def asks(con, day=None, cand=None):
    """The day's questions still on a list, each with its line: [dict(k, item, vendor, answer, qty, unit, stock, ...)] -- 'rest' left out."""
    day = day or today().isoformat()
    if not on(con):
        return []
    C = {l["k"]: l for l in (cand if cand is not None else candidates(con, day)[1])}
    out = []
    for k, a in _ask_rows(con, day).items():
        l = C.get(k)
        if not l or a["answer"] == "rest":
            continue
        f = _js(a["facts"], {}) or {}
        out.append(dict(k=k, item=a["item"], sn=l["sn"], vendor=l.get("vendor") or a["vendor"], answer=a["answer"], by=a["by"], at=a["at"],
                        qty=int(a["qty"] or l["qty"]), strip=_strip(l), pack=int(l.get("pack_size") or 1), xid=l.get("id") if "sheet_id" in l else None, facts=f))
    out.sort(key=lambda x: (x["vendor"] or "", x["item"]))
    return out


def out_set(con, day):
    """{k} of the medicines that do not go by themselves: asked and not answered 'yes', or resting."""
    if not on(con):
        return set()
    return {k for k, a in _ask_rows(con, day).items() if a["answer"] != "yes"}


def _hand(con, day):
    """{k: qty} a person's own quantity over the engine's: a yes with a quantity, a line moved with a person's figure."""
    h = {k: int(o["qty"]) for k, o in lines(con, day).items() if o["src"] in ("hand", "add")}
    h.update({k: int(a["qty"]) for k, a in _ask_rows(con, day).items() if a["answer"] == "yes" and a["qty"]})
    return h


def gate(con, who):
    """None, or (body, 409): Darpan's OK waits while a question is open. The owner's does not; a fault never holds it."""
    try:
        if not on(con) or _OT().who_kind(con, who) == "owner":
            return None
        settle(con)
        n = sum(1 for a in asks(con) if not a["answer"])
        if n:
            return _err("ask", "OK बंद है — %d दवा का जवाब बाकी" % n, 409, ask_left=n)
    except Exception as e:                                     # noqa: BLE001
        log("gate", e)
    return None


def answer(con, who, item, act, up=None):
    """act: yes | no | undo | qty (up: True / False). Darpan or the owner. -> (body, status)."""
    day = today().isoformat()
    settle(con)
    road, C = candidates(con, day)
    a = next((x for x in asks(con, day, C) if x["k"] == norm(item)), None)
    if not a:
        return _err("gone", "यह दवा अब सवाल में नहीं है")
    if _closed_for(con, day):
        return _err("final", "Order OK हो चुका है")
    q = a["qty"]
    if act == "qty":
        q = _step(q, a["strip"], bool(up))
        con.execute("UPDATE order_one_ask SET qty=? WHERE day=? AND k=?", (q, day, a["k"]))
    elif act in ("yes", "no", "undo"):
        con.execute("UPDATE order_one_ask SET answer=?, qty=?, by=?, at=? WHERE day=? AND k=?",
                    (None if act == "undo" else act, q, None if act == "undo" else who, None if act == "undo" else now_iso(), day, a["k"]))
    else:
        return _err("bad_do", "?", 400)
    if a["xid"]:                                               # a Marg-sheet day: the extra goes with the answer
        t = 1 if act == "yes" or (act == "qty" and a["answer"] == "yes") else 0
        con.execute("UPDATE order_s1033_extra SET qty=?, ticked=?, tick_by=?, tick_at=? WHERE id=? AND again_id IS NULL", (q, t, who, now_iso(), int(a["xid"])))
    _act_log(con, day, a["item"], "ask_" + act, q, who)
    con.commit()
    return dict(ok=True, item=a["item"], act=act, qty=q), 200


def _closed_for(con, day):
    """The day's list has gone: the system list OK'd, or today's first sheet made final."""
    try:
        if _R().road_of(con, day) == "darpan" or _OT()._final(con, day):
            return True
        return _first_sheet(con, day)[1] is not None
    except Exception as e:                                     # noqa: BLE001
        log("closed_for", e)
        return False


# ------------------------------------------------------------------ a person's change on the system's list
EN = dict(gone="This medicine is no longer asked about.", final="The order is already OK'd.", not_permitted="This login cannot do that.", bad_do="Not understood.",
          sheet_today="Darpan's Marg sheet of today is in.", closed="Today's list is closed.", unknown_item="That name is not in Marg's list.", bad="A quantity is needed.",
          already="It is on today's order already.", need_dealer="No dealer known for this medicine.", paused="This dealer's orders are paused.")


def door(con, viewer, who, b):
    """The doors' work (_door); the owner reads his answer in English."""
    r = _door(con, viewer, who, b)
    if r is not None and viewer == "owner" and r[1] != 200:
        r = (dict(r[0], message=EN.get(r[0].get("error"), "Not done")), r[1])
    return r


def _door(con, viewer, who, b):
    """order_today's door asks here first. None = not ours, its own work. ours: ask · skip · unskip · add on the system list · − / + / ✕ of an
    overlay line. viewer: 'darpan' | 'owner'."""
    if not isinstance(b, dict) or not on(con):
        return None
    do = str(b.get("do") or "")
    if do not in ("ask", "skip", "unskip", "add", "qty", "remove"):
        return None
    ensure(con)
    who = str(who or "").strip().lower()
    OT, OR = _OT(), _OR()
    if OR._frozen(con):
        return None                                            # its own answer
    if who not in _SC()._ok_logins(con):
        return _err("not_permitted", "इस login से नहीं", 403)
    if do == "ask":
        return answer(con, who, str(b.get("item") or ""), str(b.get("act") or ""), int(b.get("dir") or 0) > 0)
    if do == "skip":
        return skip(con, who)
    if do == "unskip":
        return unskip(con, who)
    day = today().isoformat()
    if _R().mode(con) != "system" and do == "add":
        if not (sheet_today(con) is None and not _closed_for(con, day) and not _SC().is_closed(con, day)):
            return None
    if _closed_for(con, day):
        return None
    k = norm(b.get("item"))
    if do == "add":
        return add(con, who, str(b.get("item") or "").strip(), str(b.get("supplier_norm") or b.get("sn") or "").strip())
    o = lines(con, day).get(k)
    if not o:
        return None
    if do == "qty":
        try:
            q = max(1, int(b["qty"])) if b.get("qty") is not None else _step(o["qty"], _strip(o), int(b.get("dir") or 0) > 0)
        except (TypeError, ValueError):
            return _err("bad", "?", 400)
        con.execute("UPDATE order_one_line SET qty=?, src=CASE src WHEN 'add' THEN 'add' ELSE 'hand' END, by=?, at=? WHERE id=?", (q, who, now_iso(), o["id"]))
        _act_log(con, day, o["item"], "qty", q, who)
        con.commit()
        return dict(ok=True, item=o["item"], qty=q), 200
    con.execute("UPDATE order_one_line SET removed=1, by=?, at=? WHERE id=?", (who, now_iso(), o["id"]))
    _act_log(con, day, o["item"], "remove", None, who)
    con.commit()
    if any(l["k"] == k for l in _plines(con, day)):
        return None                                            # the engine has it too: its own ✕ as well
    return dict(ok=True, item=o["item"], removed=True), 200


def sheet_today(con):
    return _R().sheet_today(con)


def add(con, who, item, sn_in):
    """A medicine put on the system's list by a person: its stock's pack, the dealer that last supplied it, the usual lot (darpan_book)."""
    day = today().isoformat()
    OR, DB = _OR(), _DB()
    hit = next((h for h in OR.item_names(con, item) if h["item"] == item), None)
    if not hit:
        return _err("unknown_item", "यह नाम Marg की सूची में नहीं मिला", 404)
    k = norm(item)
    a = next((x for x in asks(con, day) if x["k"] == k), None)
    if a:                                                      # he searched for one of the questions: that is his yes
        return answer(con, who, item, "yes")
    r = _ask_rows(con, day).get(k)
    if r and r["answer"] == "rest":
        con.execute("UPDATE order_one_ask SET answer='yes', by=?, at=? WHERE day=? AND k=?", (who, now_iso(), day, k))
        _act_log(con, day, item, "ask_yes", None, who)
        con.commit()
        return dict(ok=True, item=item), 200
    if k in lines(con, day) or any(l["k"] == k for l in _plines(con, day)):
        return _err("already", "यह दवा आज के Order में पहले से है")
    F = DB.Facts(con, today(), wait=True)
    try:
        sn, disp = F.dealer(item)
        if not sn:
            c = next((c for c in DB._chips(con) if c["sn"] == sn_in), None)
            if not c:
                return _err("need_dealer", "Dealer चुनिए")
            x = con.execute("SELECT supplier FROM order_supplier_rule WHERE supplier_norm=?", (sn_in,)).fetchone()
            sn, disp = sn_in, (x[0] if x and x[0] else sn_in)
        ps = max(1, OR._s470_pack(hit.get("packing")) or 1)
        p = F.of(item, ps)["pack"]
        q = F.lot(item, p)
        rate = int((F.purch.get(OR._pa().norm(item)) or {}).get("rate_p") or 0)
    finally:
        F.close()
    if int(OR.rule_for(con, sn).get("paused") or 0):
        return _err("paused", "इस Dealer का Order अभी रुका हुआ है")
    _put(con, day, dict(k=k, item=item, sn=sn, vendor=disp, qty=q, unit="strip" if p > 1 else "", pack_size=p, packing=hit.get("packing") or "", rate_p=rate),
         "add", day, 0, who)
    _act_log(con, day, item, "add", q, who)
    con.commit()
    return dict(ok=True, item=item, qty=q, dealer=_D().short(disp)), 200


def _put(con, day, l, src, from_day, ask, who):
    con.execute("INSERT INTO order_one_line (day, k, item, sn, vendor, qty, unit, pack_size, packing, rate_p, src, from_day, ask, by, at) VALUES "
                "(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(day, k) DO UPDATE SET qty=excluded.qty, src=excluded.src, from_day=excluded.from_day, "
                "ask=excluded.ask, removed=0, by=excluded.by, at=excluded.at, done_at=NULL",
                (day, l["k"], l["item"], l["sn"], l["vendor"], max(1, int(l["qty"])), l.get("unit") or "", int(l.get("pack_size") or 1), l.get("packing") or "",
                 int(l.get("rate_p") or 0), src, from_day, int(ask), who, now_iso()))


# ------------------------------------------------------------------ no order today, and the next ordering day
def skip_row(con, day=None):
    day = day or today().isoformat()
    try:
        r = con.execute("SELECT day, by, at, snap, carried_to FROM order_one_skip WHERE day=? AND undone_at IS NULL", (day,)).fetchone()
    except sqlite3.Error:
        return None
    return dict(day=r[0], by=r[1], at=r[2], n=len(_js(r[3], []) or []), carried_to=r[4]) if r else None


def effective(con, day, statuses=("open",)):
    """The day's list as it stands, questions included (ask 1), 'not now' and resting ones left out -- what a no-order day hands on."""
    A, O, H = _ask_rows(con, day), lines(con, day), _hand(con, day)
    hand = set()
    try:
        hand = {norm(r[0]) for r in con.execute("SELECT item FROM order_proposal_edit WHERE day=? AND action IN ('qty','add','tick_on')", (day,))}
    except sqlite3.Error:
        pass
    out, seen = [], set()
    for l in _plines(con, day, statuses) + [dict(o) for o in O.values()]:
        k = l["k"]
        if k in seen:
            continue
        seen.add(k)
        a = A.get(k)
        if a and a["answer"] in ("no", "rest"):
            continue
        q_open = bool(a and not a["answer"]) or bool(not a and l.get("ask"))
        src = "carry" if q_open else ("hand" if (k in hand or k in H or (a and a["answer"] == "yes") or l.get("src") in ("add", "hand")) else "carry")
        out.append(dict(k=k, item=l["item"], sn=l["sn"], vendor=l["vendor"], qty=int(H.get(k) or l["qty"]), unit="strip" if _strip(l) else "",
                        pack_size=int(l.get("pack_size") or 1), packing=l.get("packing") or "", rate_p=int(l.get("rate_p") or 0), src=src, ask=int(q_open)))
    return out


def _skip_write(con, day, who, snap):
    con.execute("INSERT INTO order_one_skip (day, by, at, snap) VALUES (?,?,?,?) ON CONFLICT(day) DO UPDATE SET by=excluded.by, at=excluded.at, "
                "snap=excluded.snap, undone_at=NULL, undone_by=NULL, carried_to=NULL, carried_at=NULL", (day, who, now_iso(), json.dumps(snap, ensure_ascii=False)))
    _SC().ensure(con)
    con.execute("INSERT OR IGNORE INTO order_s1033_closed (day, by, at, why) VALUES (?,?,?,?)", (day, who, now_iso(), WHY_SKIP))
    _act_log(con, day, None, "skip", len(snap), who)
    con.commit()


def skip(con, who):
    day = today().isoformat()
    if skip_row(con, day):
        return dict(ok=True, already=True), 200
    if _closed_for(con, day):
        return _err("final", "Order OK हो चुका है")
    if sheet_today(con):
        return _err("sheet_today", "आज की Marg sheet आ चुकी है")
    if _SC().is_closed(con, day):
        return _err("closed", "आज की सूची बंद है")
    settle(con)
    snap = effective(con, day)
    _skip_write(con, day, who, snap)
    return dict(ok=True, skipped=True, n=len(snap)), 200


def unskip(con, who, why=""):
    day = today().isoformat()
    if not skip_row(con, day):
        return dict(ok=True, already=True), 200
    con.execute("UPDATE order_one_skip SET undone_at=?, undone_by=? WHERE day=?", (now_iso(), who, day))
    con.execute("DELETE FROM order_s1033_closed WHERE day=? AND why=?", (day, WHY_SKIP))
    _act_log(con, day, None, "unskip" + why, None, who)
    con.commit()
    return dict(ok=True, unskipped=True), 200


def _blocked(con, d):
    """No dealer is ordered from on this day: Sunday, the shop's blocked weekdays, an order holiday."""
    wd = ("MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN")[d.weekday()]
    try:
        r = con.execute("SELECT value FROM setting WHERE key='order.blocked_days'").fetchone()
        bl = {x.strip().upper() for x in str(r[0] if r and r[0] else "SUN,THU").split(",") if x.strip()}
    except sqlite3.Error:
        bl = {"SUN", "THU"}
    if wd in bl or wd == "SUN":
        return True
    return _has(con, "order_holiday") and bool(con.execute("SELECT 1 FROM order_holiday WHERE day=?", (d.isoformat(),)).fetchone())


def carry(con, d=None):
    """The newest no-order day not yet handed on joins this day's list (an earlier one is inside it: its lines stood on that day's list)."""
    d = d or today()
    day = d.isoformat()
    if _blocked(con, d):
        return 0
    rows = con.execute("SELECT day, at, snap, by FROM order_one_skip WHERE undone_at IS NULL AND carried_to IS NULL AND day<? ORDER BY day", (day,)).fetchall()
    if not rows:
        return 0
    n = 0
    hid = set()
    try:
        hid = {norm(x) for x in _m("order_s778").hidden(con)}
    except Exception as e:                                     # noqa: BLE001
        log("hidden", e)
    for sday, at, snap, by in rows:
        gone = {norm(r[0]) for r in con.execute("SELECT l.item FROM purchase_order o JOIN purchase_order_line l ON l.order_id=o.id WHERE o.created_at>=? "
                                                "AND o.status IN ('draft','sent','received')", (str(at),))} if _has(con, "purchase_order_line") else set()
        for l in _js(snap, []) or []:
            if l["k"] in gone or l["k"] in hid:
                continue
            old = con.execute("SELECT src FROM order_one_line WHERE day=? AND k=?", (day, l["k"])).fetchone()
            if old and old[0] == "add":
                continue
            _put(con, day, l, l["src"], sday, l.get("ask") or 0, by)
            n += 1
        con.execute("UPDATE order_one_skip SET carried_to=?, carried_at=? WHERE day=?", (day, now_iso(), sday))
    _act_log(con, day, None, "carry", n, "auto")
    con.commit()
    return n


def settle(con):
    """What must be true before anybody looks: a Marg sheet ends a 'no order today'; a no-order day's list has joined today's; the questions
    are written; on a Marg-sheet day the system-only medicines nearly out are in."""
    if not on(con):
        return
    ensure(con)
    day = today().isoformat()
    if skip_row(con, day):
        s = sheet_today(con)
        if not s and con.execute("SELECT 1 FROM order_s1033_closed WHERE day=?", (day,)).fetchone():
            return
        unskip(con, "auto", "_sheet" if s else "_reopened")    # the owner's own "Open it again" (S1033) took the closing away
    carry(con)
    SC = _SC()
    if sheet_today(con) and SC.on(con):
        SC.judge_today(con)
    ns, fin = _first_sheet(con, day)
    if ns and not fin:
        _settle_sheet(con, int(ns["id"]), day)
    elif not ns and not _closed_for(con, day) and not SC.is_closed(con, day):
        judge(con, day, candidates(con, day)[1])


def _settle_sheet(con, sid, day):
    SC = _SC()
    X = {x["k"]: x for x in _extras(con, sid)}
    off = {norm(r[0]) for r in con.execute("SELECT item FROM order_s1033_answer WHERE kind='extra' AND answer='untick' AND substr(at,1,10)=? AND item IS NOT NULL", (day,))}
    O = lines(con, day)
    if any(k not in X for k in O):                             # moved here from a no-order day, not on his sheet, not ordered meanwhile
        have = set(SC._ordered_today(con, day)) | SC._open_again(con) | {norm(l["item"]) for e in _OS().entries(con) for l in e["lines"]}
        for k, o in O.items():
            if k in X or k in have:
                continue
            t = 0 if (o["ask"] or k in off) else 1
            con.execute("INSERT OR IGNORE INTO order_s1033_extra (day, sheet_id, supplier_norm, vendor, item, qty, unit, pack_size, packing, rate_p, ticked, tick_by, tick_at) "
                        "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)", (day, sid, o["sn"], o["vendor"], o["item"], int(o["qty"]), "strip" if _strip(o) else "",
                                                             int(o["pack_size"] or 1), o["packing"] or "", int(o["rate_p"] or 0), t, "moved" if t else None, now_iso() if t else None))
        con.commit()
        X = {x["k"]: x for x in _extras(con, sid)}
    judge(con, day, list(X.values()))
    A, H, low = _ask_rows(con, day), _hand(con, day), _int(con, "one.low_days")
    n = 0
    for k, x in X.items():
        if x["again_id"]:
            continue
        a = A.get(k)
        if a:
            want = 1 if a["answer"] == "yes" else 0
            if int(x["ticked"]) != want or (want and a["qty"] and int(x["qty"]) != int(a["qty"])):
                con.execute("UPDATE order_s1033_extra SET ticked=?, qty=COALESCE(?, qty), tick_by=? WHERE id=?", (want, a["qty"] if want else None, a["by"] or "ask", x["id"]))
                n += 1
        elif not x["ticked"] and not x["tick_by"] and k not in off:
            u, pd = x.get("on_hand"), x.get("per_day")
            out = u is not None and float(u) <= 0
            if out or (u is not None and pd and float(pd) > 0 and float(u) / float(pd) <= low):
                con.execute("UPDATE order_s1033_extra SET ticked=1, tick_by='low', tick_at=? WHERE id=?", (now_iso(), x["id"]))
                n += 1
        if k in H and not a and x["tick_by"] != "darpan" and int(x["qty"]) != H[k]:
            con.execute("UPDATE order_s1033_extra SET qty=? WHERE id=?", (H[k], x["id"]))
            n += 1
    if n:
        con.commit()


# ------------------------------------------------------------------ the system list's payload with the overlay on it (order_today._payload)
def overlay(con, out, viewer="owner"):
    """The day's system list as it will go: a question's line stands out of the count, a person's quantity over the engine's, the moved and
    added lines on their dealer. Not after the OK, not on a closed day, not on a Marg-sheet day. Any fault: the caller keeps its own."""
    day = out.get("day")
    if not out.get("on") or not on(con) or out.get("final") or out.get("closed") or not day:
        return out
    if skip_row(con, day) or sheet_today(con) or _closed_for(con, day):
        return out
    settle(con)
    A, O, H = _ask_rows(con, day), lines(con, day), _hand(con, day)
    outs = out_set(con, day)
    D, OR = _D(), _OR()
    B = {b["supplier_norm"]: b for b in out["suppliers"]}
    seen = set()

    def mark(l, k):
        if k in outs:
            l["held"] = l["ro"] = True
            l["ask"] = (A.get(k) or {}).get("answer") or "open"
            l["tags"] = list(l["tags"]) + [dict(t="stale", text="a person's call — not ordered by itself" if viewer == "owner" else "पूछी गई")]
        elif k in H and int(l["qty"]) != H[k]:
            l["tags"] = list(l["tags"]) + [dict(t="qty", text="%s → %s" % (l["qty"], H[k]))]
            l["qty"] = H[k]
    for b in out["suppliers"]:
        for l in b["lines"]:
            if l["held"]:
                continue
            k = norm(l["item"])
            seen.add(k)
            mark(l, k)
    rest = [o for k, o in O.items() if k not in seen]
    if rest:
        F = _DB().Facts(con, today())
        try:
            for o in rest:
                f = F.of(o["item"], o["pack_size"])
                b = B.get(o["sn"])
                if b is None:
                    b = B[o["sn"]] = dict(supplier_norm=o["sn"], vendor=o["vendor"], display=OR._short(o["vendor"]), lines=[], optional=[], kinds=["interim"],
                                          held=False, reason="", stale=False, n=0, n_opt=0, n_ticked=0)
                    out["suppliers"].append(b)
                b["held"] = False
                b["optional"] = [x for x in b["optional"] if norm(x["item"]) != o["k"]]
                en = viewer == "owner"
                tag = (dict(t="added", text="added by %s" % D.who_name(o["by"]) if en else "जोड़ी") if o["src"] == "add"
                       else dict(t="old", text="moved from %s" % _ddmm(o["from_day"]) if en else "%s की" % _ddmm(o["from_day"])))
                l = dict(item=o["item"], kind="interim", packing=o["packing"] or "", unit="strip" if _strip(o) else "unit", qty=int(o["qty"]), shelf=f["stock"],
                         days_left=(int(f["days"]) if f["days"] is not None else None), tags=[tag], optional=False, held=False, ro=False)
                if en:
                    l["why"] = "added by hand" if o["src"] == "add" else "no order was placed on %s — moved here" % _ddmm(o["from_day"])
                mark(l, o["k"])
                b["lines"].append(l)
        finally:
            F.close()
    for b in out["suppliers"]:
        b["n"] = sum(1 for l in b["lines"] if not l["held"])
        b["n_opt"] = len(b["optional"])
    out["suppliers"].sort(key=lambda b: (not b["lines"], b["display"]))
    out["n_lines"] = sum(b["n"] for b in out["suppliers"])
    out["n_suppliers"] = sum(1 for b in out["suppliers"] if b["n"])
    if not out["list_exists"] and out["suppliers"]:
        out["list_exists"] = True
        out["can_edit"] = bool(not out["frozen"] and out["opened"])
    if viewer == "owner":
        out["asks"] = [dict(item=a["item"], vendor=OR._short(a["vendor"] or ""), answer=a["answer"], qty=a["qty"], unit="strips" if a["strip"] else "pcs",
                            text=words(a["facts"], True), by=D.who_name(a["by"]) if a["by"] else "", at=_hm(a["at"])) for a in asks(con, day)]
    out["one"] = True
    return out


# ------------------------------------------------------------------ the OK writes the overlay into the rows it sends (order_road.ok)
def apply(con, day, who):
    """Inside the OK's transaction: a question not answered 'yes' held in its row, a person's quantity put in, the moved / added lines on
    their dealer's open row (or a row of their own). No commit."""
    if not on(con):
        return 0
    outs, H, O = out_set(con, day), _hand(con, day), lines(con, day)
    seen, n = set(), 0
    for pid, sn, ls in con.execute("SELECT id, supplier_norm, lines FROM order_proposal WHERE day=? AND status='open' AND kind IN ('fixed','interim')", (day,)).fetchall():
        L, ch = _js(ls, []) or [], 0
        for l in L:
            if not isinstance(l, dict) or l.get("held"):
                continue
            k = norm(l.get("item"))
            seen.add(k)
            if k in outs:
                l["held"], l["ask_out"], ch = True, 1, 1
            elif k in H and int(l.get("qty") or 0) != H[k]:
                l.setdefault("qty_engine", l.get("qty"))
                l["qty"], l["qty_by"], ch = H[k], who, 1
                l["value_p"] = H[k] * int(l.get("rate_p") or 0)
        if ch:
            _save(con, pid, L)
            n += 1
    by = {}
    for k, o in O.items():
        if k not in seen and k not in outs:
            by.setdefault(o["sn"], []).append(o)
    for sn, os_ in by.items():
        new = [dict(item=o["item"], qty=int(o["qty"]), pack_size=int(o["pack_size"] or 1), packing=o["packing"] or "", rate_p=int(o["rate_p"] or 0),
                    unit="strip" if _strip(o) else "", on_hand=None, per_day=None, cover_after=None, value_p=int(o["qty"]) * int(o["rate_p"] or 0), added=True,
                    added_by=o["by"] or "", why=["added by %s" % (o["by"] or "staff") if o["src"] == "add" else "moved from %s, a day with no order" % _ddmm(o["from_day"])]) for o in os_]
        rows = {r[1]: r for r in con.execute("SELECT id, kind, status, lines FROM order_proposal WHERE day=? AND supplier_norm=? AND kind IN ('fixed','interim')", (day, sn)).fetchall()}
        op = next((rows[x] for x in ("fixed", "interim") if x in rows and rows[x][2] == "open"), None)
        if op:
            _save(con, op[0], (_js(op[3], []) or []) + new)
        else:
            kind = next((x for x in ("interim", "fixed") if x not in rows), None)
            if kind:
                con.execute("INSERT INTO order_proposal (day, supplier_norm, vendor, kind, status, lines, total_p, reason, prepared_at) VALUES (?,?,?,?,?,?,?,?,?)",
                            (day, sn, os_[0]["vendor"] or sn, kind, "open", json.dumps(new, ensure_ascii=False), sum(x["value_p"] for x in new), WHY_SKIP[:5] + ": moved / added", now_iso()))
            else:                                              # both rows of the dealer are held: one opens again with only these lines live
                r = rows["interim"]
                _save(con, r[0], [dict(x, held=True) for x in (_js(r[3], []) or []) if isinstance(x, dict)] + new)
                con.execute("UPDATE order_proposal SET status='open' WHERE id=?", (r[0],))
        n += len(new)
    con.execute("UPDATE order_one_line SET done_at=? WHERE day=? AND removed=0 AND done_at IS NULL", (now_iso(), day))
    return n


def unapply(con, day):
    """The owner took the OK back: the questions' lines stand in their rows again (no commit)."""
    for pid, ls in con.execute("SELECT id, lines FROM order_proposal WHERE day=? AND status='open'", (day,)).fetchall():
        L = _js(ls, []) or []
        if any(isinstance(l, dict) and l.get("ask_out") for l in L):
            for l in L:
                if isinstance(l, dict) and l.pop("ask_out", None):
                    l.pop("held", None)
            _save(con, pid, L)


def _save(con, pid, L):
    con.execute("UPDATE order_proposal SET lines=?, total_p=? WHERE id=?",
                (json.dumps(L, ensure_ascii=False), sum(int(l.get("value_p") or 0) for l in L if isinstance(l, dict) and not l.get("held")), pid))


# ------------------------------------------------------------------ the tab: one reader
def _facts_out(f):
    return dict(stock=_z(f.get("stock")), days=f.get("days"))


def _z(s):
    s = str(s or "")
    return s[:-2] if s.endswith(":0") else s


def view(con, me, who):
    """Everything Darpan's order tab draws. me: 'staff' | 'owner' (reads only)."""
    OS, OT, R, SC, D, DB, OR = _OS(), _OT(), _R(), _SC(), _D(), _DB(), _OR()
    d = today()
    day = d.isoformat()
    who = str(who or "").strip().lower()
    out = dict(ok=True, kit=KIT, version=VERSION, me=me, can=False, date=day, day_text=DB.day_text(d), state="none", road="", sheet_at="", list_time=str(OR.darpan_list_time(con) or "").lstrip("0"),
               asks=[], look=[], dealers=[], only=[], fresh=None, after=[], pending=[], sent=[], short_ask=[], wrong=[], sell_first=[], ok_at="", ok_by="", ok_day="",
               can_skip=False, can_add=False, skip=None, n=0, nd=0, left=0)
    if OR._frozen(con):
        out["state"] = "frozen"
        return out
    if not D.on(con):
        out["state"] = "off"
        return out
    out["can"] = bool(me == "staff" and who in SC._ok_logins(con))
    try:
        settle(con)
    except Exception as e:                                     # noqa: BLE001 -- the list is drawn all the same
        log("settle", e)
        con.rollback()
    m = R.mode(con)
    key, ns = D.sheet_now(con)
    fr = D.final_row(con, key) if ns or m == "ok" else None
    sheet_is_today = bool(ns and str(ns.get("newest_date") or "")[:10] == day)
    sk = skip_row(con, day) if on(con) else None
    lk = {}
    try:
        lk = _LF().card(con, me) or {}
    except Exception as e:                                     # noqa: BLE001
        log("look", e)
    look = lk.get("look") or {}
    if sk:
        out.update(state="skip", skip=dict(at=_hm(sk["at"]), by=D.who_name(sk["by"]), n=sk["n"]))
    elif m == "ok":
        rr = R.road_row(con, day) or {}
        out.update(state="done", road="sys", ok_at=_hm(rr.get("at")), ok_by=D.who_name(rr.get("by") or ""), ok_day=out["day_text"], after=_after_sys(con, day))
    elif m == "system":
        if OR.darpan_list_open(con):
            _sys(con, out, who)
        else:
            out["state"] = "wait"
    elif ns and not fr:
        _sheet(con, out, ns, look, me, sheet_is_today)
    elif ns and fr:
        out.update(state="done" if str(fr["at"] or "")[:10] == day else "none", road="sheet", ok_at=D.hm(fr["at"]), ok_by=D.who_name(fr["by"]), ok_day=DB._ok_day(fr))
        A = lk.get("after") or {}
        out["after"] = [dict(vendor=x["vendor"], n=x["n"], state=x["state"], word=x["word"], lines=x.get("lines") or []) for x in A.get("dealers") or []]
    if out["state"] in ("done", "none"):
        try:
            xs = (SC.tab(con) or {}).get("extra") or []
            if xs:
                out["fresh"] = dict(at=xs[0]["at"], road=xs[0]["road"], lines=[_fresh(con, l) for x in xs for l in x["lines"]])
        except Exception as e:                                 # noqa: BLE001
            log("fresh", e)
    if m == "system" and out["state"] == "order" and out["can"] and on(con):
        out["can_skip"] = True
    out["can_add"] = bool(out["can"] and (out["state"] == "order" or (out["state"] == "none" and _may_start(con, day))))
    for name, fn in (("pending", lambda: _pend(con, d, False)), ("sent", lambda: _pend(con, d, True)), ("wrong", lambda: D._s950_wrong(con) or []),
                     ("sell_first", lambda: _m("expiry_watch").darpan_groups(con)), ("short_ask", lambda: look.get("short_ask") or [])):
        try:
            out[name] = fn()
        except Exception as e:                                 # noqa: BLE001 -- a fold missing, the list stands
            log(name, e)
    return out


def _may_start(con, day):
    """A day with no list yet: a medicine a person adds makes one (the OK then sends it)."""
    return bool(on(con) and _R().road_on(con) and _OR()._rules_ok(con) and _OR().darpan_list_open(con) and sheet_today(con) is None
                and not _closed_for(con, day) and not _SC().is_closed(con, day))


def _pend(con, d, sent):
    D = _D()
    P = _DB()._pending(con, d, sent)
    return [dict(vendor=D.short(ls[0]["vendor"]), lines=ls) for _sn, ls in sorted(P.items(), key=lambda x: x[1][0]["vendor"])]


def _ask_out(con, day, F):
    D, DB = _D(), _DB()
    r = []
    for a in asks(con, day):
        f = F.of(a["item"], a["pack"])
        r.append(dict(item=a["item"], vendor=D.short(a["vendor"] or ""), text=words(a["facts"]), answer=a["answer"], by=D.who_name(a["by"]) if a["by"] else "",
                      qty=a["qty"], qty_text=_q(a["qty"], a["strip"]), **_facts_out(f)))
    return r


def _q(q, strip):
    return "%d strip" % int(q) if strip else "%d" % int(q)


def _sys(con, out, who):
    p = _OT().payload(con, "darpan", who)
    D = _D()
    F = _DB().Facts(con, today())
    try:
        out["asks"] = _ask_out(con, out["date"], F)
        qs = {norm(a["item"]) for a in out["asks"]}
        for b in p["suppliers"]:
            ls = []
            for l in b["lines"]:
                if l["held"] or norm(l["item"]) in qs:         # an answered question stays on its own card
                    continue
                ls.append(dict(src="sys", sn=b["supplier_norm"], kind=l["kind"], item=l["item"], qty=l["qty"], qty_text=_q(l["qty"], l["unit"] == "strip"),
                               stock=_z(l["shelf"]), days=l["days_left"], tags=[t["text"] for t in l["tags"] if t["t"] in ("added",) or (t["t"] == "old" and out["date"] and "की" in t["text"])]))
            if ls:
                out["dealers"].append(dict(vendor=D.short(b["vendor"]), open=True, lines=ls))
    finally:
        F.close()
    yes = [a for a in out["asks"] if a["answer"] == "yes"]
    out.update(state="order", road="sys", can=bool(out["can"] and p["can_edit"]), n=sum(len(b["lines"]) for b in out["dealers"]) + len(yes),
               nd=len({b["vendor"] for b in out["dealers"]} | {a["vendor"] for a in yes}), left=sum(1 for a in out["asks"] if not a["answer"]))


def _sheet(con, out, ns, look, me, is_today):
    D, DB, SC = _D(), _DB(), _SC()
    t = DB.tab(con, me)
    sid = int(ns["id"])
    insys = {}
    try:
        insys = {int(r[0]): r[1] for r in con.execute("SELECT line_id, in_system FROM order_s1033_judge WHERE sheet_id=? AND COALESCE(in_system,'')<>''", (sid,))}
    except sqlite3.Error as e:
        log("in_system", e)
    LL = [l for l in look.get("lines") or [] if l.get("answer") != "gone"]
    lids = {str(l["line_id"]) for l in LL}
    out["look"] = [dict(line_id=l["line_id"], item=l["item"], vendor=l["vendor"], why=_hi(l["why"]), stock=_z(l["stock"]), answer=l["answer"], qty_text=_z2(l["qty_text"]),
                        on_card=l["on_card"], open=l.get("open", True)) for l in LL]
    vs, n = set(), 0
    for x in t["dealers"]:
        ls = []
        for l in x["lines"]:
            n += 1
            vs.add(x["short"])
            if l["src"] == "sheet" and l["ref"] in lids:
                continue
            s = insys.get(int(l["ref"])) if l["src"] == "sheet" and l["ref"].isdigit() else None
            ls.append(dict(src="book", sn=x["sn"], bsrc=l["src"], ref=l["ref"], item=l["item"], qty_text=_z2(l["qty_text"]), stock=_z(l["stock"]), days=l["days"],
                           sysq=(_z(s) if s and _z(s) != str(l["qty"]) else ""), tags=(["जोड़ी"] if l["added"] else []) + (["पिछला"] if l["carried"] else []) +
                           (["रिसेप्शन: Dealer के पास नहीं"] if l["qid"] else [])))
        if ls:
            out["dealers"].append(dict(vendor=x["short"], open=x["open"], lines=ls))
    if is_today and on(con):
        F = DB.Facts(con, today())
        try:
            out["asks"] = _ask_out(con, out["date"], F)
            A = _ask_rows(con, out["date"])
            for x in _extras(con, sid):
                if x["k"] in A:
                    continue
                f = F.of(x["item"], x["pack_size"])
                st = _strip(x)
                out["only"].append(dict(id=x["id"], item=x["item"], vendor=D.short(x["vendor"] or ""), inn=bool(x["ticked"]), qty=int(x["qty"]), qty_text=_q(x["qty"], st), **_facts_out(f)))
        finally:
            F.close()
    out["only"].sort(key=lambda x: (not x["inn"], x["vendor"], x["item"]))
    add_ = [x for x in out["only"] if x["inn"]] + [a for a in out["asks"] if a["answer"] == "yes"]
    out.update(state="order", road="sheet", sheet_at=("" if is_today else D.ddmm(ns.get("taken_at")) + " ") + D.hm(ns.get("taken_at")), n=n + len(add_), nd=len(vs | {x["vendor"] for x in add_}),
               left=sum(1 for a in out["asks"] if not a["answer"]) + sum(1 for l in out["look"] if not l["answer"]))


def _z2(t):
    """'30:0 पत्ते' / '30 strip' as it is, without the ':0'."""
    s = str(t or "")
    for a, b in ((":0 ", " "), ("पत्ते", "strip"), ("पत्ता", "strip"), (" नग", "")):          # the mock-up's words: strip, or the number alone
        s = s.replace(a, b)
    return _z(s)


_HI = (("Pehle se raste mein: ", "पहले से रास्ते में: "), ("(order ", "(Order "), (", bikri nahi", ", बिक्री नहीं"), (" din ka (", " दिन का ("), (" se zyada)", " से ज़्यादा)"),
       (" guna: pichhli baar ", " गुना: पिछली बार "), (" liye (", " लिए ("), ("Dealer ne kaha nahi hai", "Dealer ने कहा नहीं है"))


def _hi(t):
    t = str(t or "")
    for a, b in _HI:
        t = t.replace(a, b)
    return t


def _fresh(con, l):
    r = con.execute("SELECT strip, pack_size FROM order_sheet_line WHERE id=?", (int(l["line_id"]),)).fetchone()
    return dict(line_id=l["line_id"], item=l["item"], vendor=l["vendor"], qty_text=_z2(_D().dev(l["qty"])), on=bool(l["on"]))


def _after_sys(con, day):
    """After the OK on the system's list: dealer by dealer -- still to send, in the WhatsApp line, sent."""
    D, OS, DB = _D(), _OS(), _DB()
    sent = DB._pending(con, today(), True)
    cards = {e["sn"]: e for e in OS.entries(con)}
    out, seen = [], set()
    for sn, e in cards.items():
        seen.add(sn)
        w = "भेजना बाकी" if (e.get("state") or "pending") == "pending" else "WhatsApp लाइन में"
        out.append(dict(vendor=D.short(e["vendor"]), n=len(e["lines"]), state="wait", word=w,
                        lines=[dict(kind="", text="%s · %s" % (l["item"], _z2(D.dev(OS.qty_of(l, False, con=con))))) for l in e["lines"]]))
    for sn, ls in sent.items():
        if sn not in seen:
            out.append(dict(vendor=D.short(ls[0]["vendor"]), n=len(ls), state="way", word="रास्ते में", lines=[dict(kind="", text="%s · %s" % (x["item"], x["qty"])) for x in ls]))
    out.sort(key=lambda x: (x["state"] != "wait", x["vendor"]))
    return out


# ------------------------------------------------------------------ the tab: one door
def post(con, who, b):
    """POST {do, ...} -- Darpan's taps. Every write goes through the door that already owns it. -> (body, status)."""
    if not isinstance(b, dict):
        return _err("bad_request", "?", 400)
    OT, SC, D, DB = _OT(), _SC(), _D(), _DB()
    who = str(who or "").strip().lower()
    do = str(b.get("do") or "")
    if _OR()._frozen(con):
        return _err("frozen", "दवा का Order अभी बंद है", 423)
    if who not in SC._ok_logins(con):
        return _err("not_permitted", "इस login से नहीं", 403)
    ensure(con)
    day = today().isoformat()
    up = int(b.get("dir") or 0) > 0
    if do == "ask":
        return answer(con, who, str(b.get("item") or ""), str(b.get("act") or ""), up) if on(con) else _err("off", "यह अभी बंद है")
    if do in ("skip", "unskip"):
        return (skip if do == "skip" else unskip)(con, who) if on(con) else _err("off", "यह अभी बंद है")
    if do == "sys":
        return OT.act(con, "darpan", who, dict(do=str(b.get("act") or ""), dir=b.get("dir"), item=b.get("item"), supplier_norm=b.get("sn"), kind=b.get("kind")))
    if do in ("book", "oos"):
        return DB.act(con, who, dict(do="oos", oid=b.get("oid"), lid=b.get("lid")) if do == "oos" else
                      dict(do=str(b.get("act") or ""), sn=b.get("sn"), src=b.get("bsrc"), ref=b.get("ref"), item=b.get("item"), delta=1 if up else -1))
    if do == "look":
        return _LF().act(con, who, dict(do=str(b.get("act") or ""), line_id=b.get("line_id"), delta=1 if up else -1))
    if do == "short":
        return _LF().act(con, who, dict(do=str(b.get("act") or ""), ref=b.get("ref")))
    if do == "add":
        m = _R().mode(con)
        if m == "system" or (m is None and _may_start(con, day)):
            r = OT.act(con, "darpan", who, dict(do="add", item=b.get("item"), supplier_norm=b.get("sn")))
            return r
        ns, fin = _first_sheet(con, day)
        if ns and not fin:                                     # on the system-only group already: the tap puts it in
            k = norm(b.get("item"))
            if any(a["k"] == k for a in asks(con, day)):
                return answer(con, who, str(b.get("item") or ""), "yes")
            x = next((x for x in _extras(con, ns["id"]) if x["k"] == k), None)
            if x:
                return SC.act(con, "darpan", who, dict(do="tick", id=x["id"], on=True))
        return DB.act(con, who, dict(do="add", item=b.get("item"), sn=b.get("sn")))
    if do == "only":
        ns, fin = _first_sheet(con, day)
        x = next((x for x in _extras(con, ns["id"]) if x["k"] == norm(b.get("item"))), None) if ns else None   # by its name: a re-check of the sheet gives the row a new id
        if not x or fin:
            return _err("gone", "यह दवा अब सूची में नहीं है")
        if b.get("act") == "qty":
            q = _step(x["qty"], _strip(x), up)
            con.execute("UPDATE order_s1033_extra SET qty=?, tick_by=? WHERE id=? AND again_id IS NULL", (q, who, x["id"]))
            _act_log(con, day, x["item"], "only_qty", q, who)
            con.commit()
            return dict(ok=True, qty=q), 200
        return SC.act(con, "darpan", who, dict(do="tick", id=x["id"], on=b.get("act") == "in"))
    if do == "fresh":
        return SC.act(con, "darpan", who, dict(do="xline", line_id=b.get("line_id"), on=b.get("act") == "in"))
    if do == "ok":
        if _R().mode(con) == "system":
            return OT.act(con, "darpan", who, dict(do="final"))
        return D.make_final(con, who)
    if do == "ok2":
        if _R().road_of(con, day) == "darpan":
            return SC.act(con, "darpan", who, dict(do="xok"))
        return D.make_final(con, who)
    return _err("bad_do", "?", 400)


def _rowed(fn):
    def w(con, *a, **k):
        rf = con.row_factory
        con.row_factory = sqlite3.Row
        try:
            return fn(con, *a, **k)
        finally:
            con.row_factory = rf
    w.__name__, w.__doc__ = fn.__name__, fn.__doc__
    return w


for _n in ("view", "post", "door", "gate", "overlay", "settle", "answer", "skip", "unskip"):
    globals()[_n] = _rowed(globals()[_n])
del _n


# ------------------------------------------------------------------ the tab's two routes (darpan_kal mounts them)
def mount(bp, auth):
    from flask import jsonify, request                         # noqa: PLC0415

    def _fail(con, where, e):
        log(where, e)
        try:
            con.rollback()
        except Exception:                                      # noqa: BLE001
            pass
        return jsonify(ok=False, error="unavailable", message="अभी नहीं हुआ — थोड़ी देर में फिर"), 503

    @bp.route("/finance/darpan/kal/api/order/one")
    def api_s1754_view():
        u, con, who, err = auth()
        if err:
            return err
        if who[0] not in ("staff", "owner"):
            return jsonify(ok=False, error="not_permitted"), 403
        try:
            return jsonify(**view(con, who[0], u.get("user")))
        except Exception as e:                                 # noqa: BLE001
            return _fail(con, "view", e)

    @bp.route("/finance/darpan/kal/api/order/one", methods=["POST"])
    def api_s1754_post():
        u, con, who, err = auth()
        if err:
            return err
        if who[0] != "staff":
            return jsonify(ok=False, error="not_permitted", message="The owner works on his Purchase orders page."), 403
        try:
            body, code = post(con, u.get("user"), request.get_json(silent=True) or {})
            if code != 200:
                return jsonify(**body), code
            try:
                _D().clear_cache()
            except Exception:                                  # noqa: BLE001
                pass
            return jsonify(**dict(view(con, who[0], u.get("user")), done=body))
        except Exception as e:                                 # noqa: BLE001
            return _fail(con, "post", e)


def main(argv):
    db = os.environ.get("FINANCE_DB") or os.path.join(HERE, "finance.db")
    con = sqlite3.connect(db, timeout=60)
    con.row_factory = sqlite3.Row
    try:
        cmd = argv[1] if len(argv) > 1 else "state"
        ensure(con)
        if cmd == "skip-day":
            day, who = dt.date.fromisoformat(argv[2]).isoformat(), argv[3]
            if con.execute("SELECT 1 FROM order_one_skip WHERE day=?", (day,)).fetchone():
                print("skip-day %s: already recorded" % day)
                return 0
            if _R().road_of(con, day) == "darpan" or con.execute("SELECT 1 FROM order_sheet WHERE substr(newest_date,1,10)=?", (day,)).fetchone():
                print("skip-day %s: an order was made that day -- nothing recorded" % day)
                return 0
            st = ("open", "merged")
            judge(con, day, _plines(con, day, st))
            snap = effective(con, day, st)
            _skip_write(con, day, who, snap)
            print("skip-day %s: %d medicines wait for the next ordering day (%d of them asked first)" % (day, len(snap), sum(x["ask"] for x in snap)))
            return 0
        s = skip_row(con)
        print(json.dumps(dict(kit=KIT, on=on(con), skip=s, lines=len(lines(con, today().isoformat())), asks=len(asks(con)))))
        return 0
    finally:
        con.close()


if __name__ == "__main__":
    sys.exit(main(sys.argv))

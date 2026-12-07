#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
item_ledger.py -- S845_ITEM_LEDGER (16-Nov-2026, Sanjeevni session 470; D992).

THE OWNER, 16-Nov-2026 07:54-09:46 IST: "I also need to know latest stock of items, so a search box somewhere, and it opens the item ledger ...
it flags any unwarranted stock discrepancies, so I don't need to open marg item ledger everytime"; "each sale purchase etc to be listed in
ledger against the bill or voucher with their numbers, can purchase listing open the scanned purchase bill inline, also any new purchase that's
scanned but not entered in marg be shown there, along with its scanned bills and its read lines and expected stock"; "should be able to view
full ledger also, and run a date range query"; "ok" (09:46) on mock-up v2 (https://claude.ai/artifact/Sp2SJZtrNrX6P5RzNHZXLi).

THE PAGE: /finance/sanjeevni/ledger -- the doctor only (checker), as the Marg watch. READ ONLY: it writes no table, no setting, no file.
  * a search box (any 2 letters of a name, the stock record's items) -> the item's page;
  * Marg stock (the latest closing) · expected stock (Marg + what arrived and is not in Marg yet) · the days that need a look;
  * "Arrived -- not yet in Marg": the Purchase bills page's own list of scans waiting for their Marg bill (provisional_s781.provisional --
    one list, never a second), each scan inline with its read lines; a line counts into the expected stock only when it is this item by the
    order tracker's own matcher (order_track.match_lines) AND its units are proven (marg_hand_change's own factor) -- else shown, not added;
  * the ledger, newest day first: each sale, sale return, purchase, purchase return against its bill number; Amir's stock vouchers against
    their Marg voucher number (the spine's own rule for a filed voucher); each day's opening, expected closing and Marg's closing;
  * a red day is the Marg watch's own counted move (marg_hand_change, the ONE rule) -- with the Marg watch's own "Ask Marg's Stock
    Register" (its existing door; this page posts to it and nothing else); a move explained (a record, or Marg's own register) is green;
  * Last 30 days · Full ledger (from the stock record's opening) · a date range; one totals line for the period; "only days that need a look".
S883 (18-Nov-2026, the owner 19:22-19:45 IST, "ok" on mock-up v3 https://claude.ai/artifact/37R4Qw5Bv2Y76emRyMTggz): a Batches box (each batch in
stock with its expiry, status, where it came in -- the Expiry watch's own batch rows, stock_batch_now); each sale and purchase line carries its
batch and expiry as Marg billed it; the ledger folded by month (the newest open, a month needing a look open), a run of quiet days one line;
the period's totals in words, its purchase bills opening from them; slimmer figures. Still read only.
Quantities are the stock record's own units: a strip item as strips:tabs, any other in its own word (qty_words).
S967 (27-Nov-2026, kit A1 of the one-page Stock check, D1090): F-1707 -- every count of the item (Darpan's, the spot mornings', the full
count; stock_point, read only) is a row of the ledger on its day: what was counted and what the judgment said (a replaced or recount-held
count says so); it moves no balance. /api/fold: the newest lines as data for the Stock check's inline fold; ?embed=1 the page without its
head and search, for the fold's 'Full ledger / a date range'. F-1708 assessed: the batch text is Marg's own print (the foot says so); a
closing short by one of several equal purchase lines now names each of them ('bill A or bill B'), never one as the certain one.
S975 (28-Nov-2026): a whole-unit item's count told in its own word (CCM = bottle) -- folded into counts() / _count_entry() at S1089.
S1089 (04-Dec-2026, Sanjeevni session 610, plan v2 step 3; his OK 06:21 IST on mock-up https://claude.ai/artifact/3QE8Q99knqzNDymdWmK7se, the
wording 'N purchased (Marg entry pending)' his 06:34): THE ITEM LIST. The search box lists one row per item of the evidence spine's item list
(item_name, THE name reader, A-D212) by Marg's current name; an old spelling finds the item it became; a size split off a shared name on 10-Oct
is found by the shared name of its size; the shared old key itself is never an item. The figure is the stock of record's (every row of the
key, summed) with 'N purchased (Marg entry pending)'; a name Marg no longer prints sits greyed at the end, 'not in Marg since dd-mm', with no
stale figure. The item page: Marg's current name, its old names one grey line, never an item of their own. An older spine with no item list:
the page as at v1.6.
OFF: /root/finance/_off/ALL_OFF or /root/finance/spine/OFF -- the page then says so.
"""
import datetime as dt
import html
import json
import os
import re
import sqlite3
import sys

KIT = "S845_ITEM_LEDGER"
KIT2 = "S847_LEDGER_ARRIVED"   # 16-Nov-2026: a stale scan or a misread quantity is shown, never added to the expected stock
KIT3 = "S883_LEDGER_BATCHES"   # 18-Nov-2026: the Batches box, batch + expiry on each line, the ledger folded by month, totals in words
KIT4 = "S967_STOCKCHECK_ONE_PAGE"   # 27-Nov-2026: count rows (F-1707), the fold API and the embed view, the 'one of' bill words (F-1708)
KIT5 = "S975_STOCKCHECK_V10"   # 28-Nov-2026: a whole-unit item's count in its own word (folded in at S1089)
KIT6 = "S1089_STOCK_RECORD_CLEAN"   # 04-Dec-2026: plan v2 step 3 -- the item list, current names, the record's figure, old names as history
VERSION = "S1089-ITEM-LEDGER-2.0"
SIZE_WORDS = {"S", "M", "L", "XL", "XXL", "XXXL"}
FOLD_ROWS = 14
HERE = os.path.dirname(os.path.abspath(__file__))
SPINE_DIR = os.path.join(HERE, "spine")
SPINE_DB = os.environ.get("SPINE_DB") or os.path.join(SPINE_DIR, "spine.db")
OFF_FLAGS = (os.path.join(HERE, "_off", "ALL_OFF"), os.path.join(SPINE_DIR, "OFF"))
PAGE = "/finance/sanjeevni/ledger"
WATCH = "/finance/sanjeevni/marg-watch"
PURCHASE_PREFIX = "/finance/purchase"
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
TOL = 0.5
FIND_MAX = 15
LAST_DAYS = 30

_db = None
_require = None


# ====================================================================== small helpers
def esc(s):
    return html.escape("" if s is None else str(s), quote=True)


def now_ist():
    return dt.datetime.now(IST)


def today():
    return now_ist().date()


def K(n):
    return re.sub(r"\s+", " ", (n or "").strip())[:20].strip()


def dmon(iso):
    s = str(iso or "")[:10]
    return "%s-%s" % (s[8:10], s[5:7]) if len(s) == 10 else s


def dday(iso):
    try:
        d = dt.date.fromisoformat(str(iso)[:10])
        return "%s %s" % (d.strftime("%a"), d.strftime("%d-%m"))
    except ValueError:
        return str(iso or "")


def _iso(s):
    try:
        return dt.date.fromisoformat(str(s or "")[:10]).isoformat()
    except ValueError:
        return None


def is_off():
    return next((f for f in OFF_FLAGS if os.path.exists(f)), None)


def _table(con, name):
    try:
        return con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)).fetchone() is not None
    except sqlite3.Error:
        return False


def _H():
    import marg_hand_change                                   # noqa: PLC0415 -- the Marg watch's engine; read only here
    return marg_hand_change


def _BW():
    import marg_billwatch                                     # noqa: PLC0415 -- the Marg watch; its readers only
    return marg_billwatch


def _PV():
    import provisional_s781                                   # noqa: PLC0415 -- the Purchase bills page's own list and panel parts
    return provisional_s781


def _SB():
    if SPINE_DIR not in sys.path:
        sys.path.insert(0, SPINE_DIR)
    import spine_build                                        # noqa: PLC0415 -- its voucher-day rule only
    return spine_build


def spine_con(path=None):
    """The stock record, read only. None when it is not there."""
    p = path or SPINE_DB
    if not os.path.exists(p):
        return None
    try:
        c = sqlite3.connect("file:%s?mode=ro" % p, uri=True, timeout=10)
        c.execute("SELECT 1 FROM sp_item LIMIT 1")
        return c
    except sqlite3.Error:
        return None


# ====================================================================== quantities
class Unit(object):
    """The item's own unit: strip items in strips:tabs (the owner's count convention, 29-Sep); others in their own word."""

    def __init__(self, packing, unit_kind, name=""):
        self.packing, self.unit_kind, self.name = packing or "", unit_kind or "", name or ""
        m = re.match(r"^(\d+)\*(\d+)$", self.packing.rstrip("."))
        self.n = int(m.group(1)) * int(m.group(2)) if m else 1
        self.strip = self.unit_kind != "WHOLE" and self.n > 1 and not self._whole_word()

    def _whole_word(self):
        try:
            import qty_words                                  # noqa: PLC0415
            return bool(qty_words.whole_unit_of(self.name))
        except Exception:                                     # noqa: BLE001
            return False

    def fmt(self, u, sign=False):
        if u is None:
            return "—"
        v = float(u)
        neg = v < -1e-9
        a = abs(v)
        if self.strip:
            s, t = int(a // self.n), a - (a // self.n) * self.n
            t = int(round(t)) if abs(t - round(t)) < 1e-6 else round(t, 1)
            body = "%d:%s" % (s, t)
        else:
            try:
                import qty_words                              # noqa: PLC0415
                body = qty_words.words(a, self.packing, self.unit_kind, name=self.name)
            except Exception:                                 # noqa: BLE001
                body = ("%g" % round(a, 2))
        return ("−" if neg else ("+" if sign and v > 1e-9 else "")) + body

    def word(self):
        return "strips:tabs" if self.strip else "its own unit"

    def words(self, u, sign=False):
        """S883: the same figure in words -- '95 strips', '101 strips 5 tabs', '9 tabs' (the owner, 19:43: '95:0' did not read as a unit)."""
        if u is None:
            return "—"
        if not self.strip:
            return self.fmt(u, sign)
        v = float(u)
        neg = v < -1e-9
        a = abs(v)
        s = int(a // self.n)
        t = a - s * self.n
        t = int(round(t)) if abs(t - round(t)) < 1e-6 else round(t, 1)
        parts = []
        if s:
            parts.append("%d strip%s" % (s, "" if s == 1 else "s"))
        if t:
            parts.append("%s tab%s" % (t, "" if t == 1 else "s"))
        body = " ".join(parts) or "0"
        return ("−" if neg else ("+" if sign and v > 1e-9 else "")) + body


class Plain(Unit):
    """The stock record's own count, plain -- for a key whose members differ in pack size (no one strip size is right for all)."""

    def __init__(self):
        Unit.__init__(self, "", "PLAIN", "")
        self.strip = False

    def fmt(self, u, sign=False):
        if u is None:
            return "—"
        v = float(u)
        body = ("%g" % round(abs(v), 2))
        return ("−" if v < -1e-9 else ("+" if sign and v > 1e-9 else "")) + body

    def word(self):
        return "the stock record's count (its sizes differ in pack)"

    def words(self, u, sign=False):
        return self.fmt(u, sign)


# ====================================================================== the stock record's items (S1089: the item list)
_IL_CACHE = {}


def _item_list():
    """{k20: dict(name, gone, since, n_names)} -- the evidence spine's item list through item_name, THE name reader (A-D212). None on an older
    spine (no sp_item_current): the page then reads as at v1.6."""
    try:
        import item_name as IN                                # noqa: PLC0415 -- beside this file
        isp = IN.Spine(SPINE_DB)
        try:
            if not isp.ok or not getattr(isp, "has_current", False):
                return None
            return IN._table(isp)[0]
        finally:
            isp.close()
    except Exception:                                         # noqa: BLE001
        return None


def _splits():
    """{old_k: [new_k, ...]}, {new_k: dict(old_k, day)} -- the sizes split off a shared key (stock_figure._split_rows, THE place the split is
    known). Empty on any fault."""
    try:
        tag = (SPINE_DB, os.stat(SPINE_DB).st_mtime_ns)
    except OSError:
        tag = (SPINE_DB, None)
    if tag in _IL_CACHE:
        return _IL_CACHE[tag]
    par, ch = {}, {}
    try:
        import stock_figure as SF                            # noqa: PLC0415 -- beside this file
        import stock_watch as SW                             # noqa: PLC0415
        swsp = SW.Spine(SPINE_DB)
        if swsp.ok:
            for nk, r in SF._split_rows(swsp, SF.Ctx(None, swsp)).items():
                par.setdefault(r["old_k"], []).append(nk)
                ch[nk] = dict(old_k=r["old_k"], day=r["day"])
    except Exception:                                         # noqa: BLE001
        par, ch = {}, {}
    _IL_CACHE.clear()
    _IL_CACHE[tag] = (par, ch)
    return par, ch


def _size(name):
    w = set(re.sub(r"[^A-Z0-9 ]", " ", str(name or "").upper()).split()) & SIZE_WORDS
    return next(iter(w)) if len(w) == 1 else None


def _now_names(c):
    return [x for x in str((c or {}).get("name") or "").split(" / ") if x]


def _rec(con, key):
    """The stock of record's figure for a key -- every row of the key summed: dict(marg, wait, n). None when the record does not hold it."""
    if con is None:
        return None
    try:
        r = con.execute("SELECT SUM(marg_units), SUM(waiting_units), COUNT(*) FROM stock_of_record WHERE k20=?", (key,)).fetchone()
    except sqlite3.Error:
        return None
    if not r or not r[2] or r[0] is None:
        return None
    return dict(marg=float(r[0]), wait=float(r[1] or 0), n=int(r[2]))


def figure(con, sp, key, gone=False, since=""):
    """What the search shows for a key: dict(fig, pending, marg_units, waiting_units, src). The stock of record's figure with 'N purchased
    (Marg entry pending)'; a key Marg no longer prints and the record does not hold: no figure, 'not in Marg since dd-mm'."""
    it = item(sp, key)
    U = it["unit"] if it else Plain()
    R = _rec(con, key)
    if R is not None:
        pend = ("%s purchased (Marg entry pending)" % U.fmt(R["wait"])) if abs(R["wait"]) >= TOL else ""
        if gone:
            pend = ("not in Marg since %s" % dmon(since)) + ((" · " + pend) if pend else "")
        return dict(fig=U.fmt(R["marg"]), pending=pend, marg_units=R["marg"], waiting_units=R["wait"], src="record")
    if gone:
        return dict(fig="—", pending="not in Marg since %s" % dmon(since), marg_units=None, waiting_units=None, src="gone")
    c = sp.execute("SELECT as_on, units FROM sp_close WHERE k20=? ORDER BY as_on DESC LIMIT 1", (key,)).fetchone()
    return dict(fig=(U.fmt(c[1]) if c else "not in Marg's closing"), pending=(("Marg's closing of " + dmon(c[0])) if c else ""),
                marg_units=(float(c[1]) if c else None), waiting_units=None, src="closing")


def _find_v16(sp, q, limit):
    """The search as at v1.6 -- for an older spine with no item list only."""
    rows = sp.execute("SELECT k20, name FROM sp_item WHERE UPPER(name) LIKE ? ORDER BY name", ("%" + q + "%",)).fetchall()
    by = {}
    for k, nm in rows:
        by.setdefault(k, nm)
    top = sorted(by.items(), key=lambda kv: (0 if kv[1].upper().startswith(q) else 1, kv[1].upper().find(q), kv[1]))[:limit]
    out = []
    for k, nm in top:
        it = item(sp, k)
        c = sp.execute("SELECT as_on, units FROM sp_close WHERE k20=? ORDER BY as_on DESC LIMIT 1", (k,)).fetchone()
        f = (it["unit"].fmt(c[1]) if (c and it) else "not in Marg's closing")
        out.append(dict(key=k, name=nm, gone=False, since="", fig=f, pending=(("Marg's closing of " + dmon(c[0])) if c else ""),
                        marg_units=(float(c[1]) if c else None), waiting_units=None, src="closing"))
    return out


def find(sp, q, limit=FIND_MAX, con=None):
    """[dict(key, name, gone, since, fig, pending, ...)] -- one row per item of the item list whose name (current or old) holds q (2 letters or
    more): Marg's current name; the items Marg prints first, those starting with q first; a name Marg no longer prints last. The figure from
    the stock of record (con) -- else Marg's newest closing."""
    q = re.sub(r"\s+", " ", str(q or "").upper()).strip()[:60]
    if len(q) < 2 or sp is None:
        return []
    IL = _item_list()
    if IL is None:
        return _find_v16(sp, q, limit)
    par, _ch = _splits()
    hits = {}
    for k, nm in sp.execute("SELECT k20, name FROM sp_item WHERE REPLACE(UPPER(name), '  ', ' ') LIKE ?", ("%" + q + "%",)).fetchall():
        if k in par:                                          # the shared old key of the 10-Oct sizes: its size -- the key itself only while Marg
            sz = _size(nm)                                    # still prints a size under it (KNEE IMMOBILISER M UNISON); a gone one never an item
            kids = [c for c in par[k] if sz and _size(" ".join(_now_names(IL.get(c)))) == sz]
            live = bool(IL.get(k)) and not IL[k].get("gone")
            for c in (kids or ([k] if live else par[k])):
                hits.setdefault(c, set()).add(nm)
        else:
            hits.setdefault(k, set()).add(nm)
    out = []
    for k in hits:
        c = IL.get(k)
        if c is None:
            continue                                          # a key the item list does not hold: never a row
        now = _now_names(c)
        shown = next((x for x in now if q in x.upper()), now[0] if len(now) == 1 else (c.get("name") or k))
        out.append(dict(key=k, name=shown, gone=bool(c.get("gone")), since=str(c.get("since") or "")[:10]))
    out.sort(key=lambda r: (1 if r["gone"] else 0, 0 if r["name"].upper().startswith(q) else 1,
                            r["name"].upper().find(q) if q in r["name"].upper() else 99, r["name"]))
    out = out[:limit]
    for r in out:                                             # the unit and figure only for the rows shown (review: 2-letter keystrokes)
        r.update(figure(con, sp, r["key"], r["gone"], r["since"]))
        r["marg"] = r["fig"]                                  # the v1.6 field, kept for any reader of /api/find
    return out


def history(sp, key, IL=None, par=None, ch=None):
    """The item's old names, one plain line, never an item of their own: dict(day, names, split_into). Its own spellings Marg no longer prints
    (day = the first day of its current name); a size split off a shared key: the shared key's names of the same size (day = the split day);
    the shared old key itself: the sizes it became. None when there is nothing to say."""
    IL = _item_list() if IL is None else IL
    if not IL:
        return None
    if par is None or ch is None:
        par, ch = _splits()
    c = IL.get(key)
    now = _now_names(c)
    live_par = key in par and bool(c) and not c.get("gone")   # a shared old key Marg still prints one size under: an item, its own size's history
    if key in par and not live_par:
        kids = sorted(par[key], key=lambda x: " ".join(_now_names(IL.get(x))) or x)
        day = ch.get(kids[0], {}).get("day", "") if kids else ""
        return dict(day=day, names=[], split_into=[(x, " ".join(_now_names(IL.get(x))) or x) for x in kids])
    rows = sp.execute("SELECT name, first_seen FROM sp_item WHERE k20=?", (key,)).fetchall()
    old = sorted({r[0] for r in rows if r[0] not in now and (not live_par or _size(r[0]) == _size(" ".join(now)))})
    firsts = [r[1] for r in rows if r[0] in now and r[1]]
    day = min(firsts) if firsts else ""
    if key in ch:
        sz = _size(" ".join(now))
        po = sorted({r[0] for r in sp.execute("SELECT name FROM sp_item WHERE k20=?", (ch[key]["old_k"],)).fetchall()
                     if sz and _size(r[0]) == sz})
        old = sorted(set(old) | set(po))
        day = ch[key]["day"] or day
    if not old:
        return None
    return dict(day=day, names=old, split_into=[])


def _history_html(H):
    if not H:
        return ""
    if H["split_into"]:
        return '<div class="grey">On %s Marg split this name into its sizes: %s. Open a size for its stock.</div>' % (
            esc(dmon(H["day"])), ", ".join('<a href="%s?k=%s">%s</a>' % (PAGE, esc(_u(k)), esc(n)) for k, n in H["split_into"]))
    return '<div class="grey">%s Marg called it %s.</div>' % (("Before %s" % esc(dmon(H["day"]))) if H["day"] else "Earlier",
                                                             " / ".join(esc(n) for n in H["names"]))


def item(sp, key):
    """dict(key, name, names, packing, unit_kind, unit, family, gone, since) for a stock-record key; None when unknown. The name is Marg's
    current name (the item list); names: the names Marg prints for the key today (several only for a 20-letter family)."""
    rows = sp.execute("SELECT name, packing, unit_kind, last_seen FROM sp_item WHERE k20=? ORDER BY last_seen DESC, name", (key,)).fetchall()
    if not rows:
        return None
    IL = _item_list()
    c = IL.get(key) if IL else None
    now = _now_names(c)
    cur_rows = [r for r in rows if r[0] in now] or rows
    nm, pk, uk, _ls = cur_rows[0]
    if len(now) == 1:
        nm = now[0]
    sizes = {Unit(r[1], r[2], r[0]).n if Unit(r[1], r[2], r[0]).strip else 0 for r in cur_rows}
    unit = Unit(pk, uk, nm) if len(sizes) == 1 else Plain()   # members of one key in different strip sizes: plain units, never a wrong strip
    names = sorted(set(now)) if now else sorted({r[0] for r in rows})
    return dict(key=key, names=names, name=nm, packing=pk, unit_kind=uk, unit=unit, family=len(names) > 1,
                gone=bool(c.get("gone")) if c else False, since=str((c or {}).get("since") or "")[:10])


def first_day(sp):
    r = sp.execute("SELECT MIN(date) FROM sp_move WHERE kind='OPENING'").fetchone()
    return (r[0] if r and r[0] else "2026-04-01")


# ====================================================================== Amir's filed vouchers (the spine's own rule, with the number)
def vouchers(con, sp, key):
    """[dict(day, units, no, kind)] of this key -- every line of a voucher batch that is in Marg (the newest stock_voucher_entered row of the
    batch carries a voucher number; no stock_voucher_void row voids it), read only."""
    if con is None or not (_table(con, "stock_voucher_entered") and _table(con, "stock_voucher_line")):
        return []
    SB = _SB()
    alias = {r[0]: r[1] for r in sp.execute("SELECT alias, k20 FROM sp_alias")}
    state = {}
    for cid, rno, kind, bno, vno, eon, at in con.execute("SELECT count_id, round_no, kind, batch_no, marg_voucher_no, entered_on, at "
                                                         "FROM stock_voucher_entered ORDER BY id"):
        state[(cid, rno, kind, bno)] = (vno, eon, at, kind)
    void = set()
    if _table(con, "stock_voucher_void"):
        void = {tuple(r) for r in con.execute("SELECT count_id, round_no, kind, batch_no FROM stock_voucher_void")}
    out = []
    for cid, rno, kind, bno, it, ch in con.execute("SELECT count_id, round_no, kind, batch_no, item, change FROM stock_voucher_line"):
        st = state.get((cid, rno, kind, bno))
        if not st or not str(st[0] or "").strip() or (cid, rno, kind, bno) in void or not it:
            continue
        k = K(it)
        if alias.get(k, k) != key:
            continue
        d = SB._voucher_day(st[1], st[2])
        if d:
            out.append(dict(day=d, units=float(ch or 0), no=str(st[0]).strip(), kind=str(st[3] or "")))
    return out


# ====================================================================== S967: the counts (F-1707; stock_point, read only)
COUNT_LABEL = {"darpan": "Darpan's count", "spot": "Spot count (morning list)", "full_count": "Full count"}
COUNT_STATUS = {"superseded": "replaced by a later count", "recount": "held for a recount", "recounted": "recounted -- see the next count",
                "awaits_sales": "waits for the day's sales", "provisional": "provisional -- a delivery waits for Marg"}


def _counts_base(con, sp, key, d2):
    """[dict(day, at, qty, expected, gap, source, status, words, by)] -- every count of this key on or before d2 (each point once, its
    name read through the stock record's aliases). [] when the table is not there."""
    if con is None or not _table(con, "stock_point"):
        return []
    try:
        cols = {r[1] for r in con.execute("PRAGMA table_info(stock_point)")}
        jw = "judge_words" if "judge_words" in cols else "NULL"
        alias = _alias(sp)
        out = []
        for pid, it, at, q, e, g, src, stt, w, by in con.execute(
                "SELECT id, item, at, qty_units, expected_units, gap_units, source, status, %s, by FROM stock_point WHERE substr(at,1,10)<=? "
                "ORDER BY at, id" % jw, (d2,)):
            k = K(it)
            if alias.get(k, k) != key:
                continue
            out.append(dict(id=pid, day=str(at)[:10], at=str(at).replace(" ", "T")[:16], qty=q, expected=e, gap=g, source=str(src or ""),
                            status=str(stt or ""), words=str(w or ""), by=str(by or "")))
        return out
    except sqlite3.Error:
        return []


def _count_entry_base(c, U):
    """A count as a ledger entry: it moves no balance (u 0); its words say what was counted and what the judgment found."""
    g = c["gap"]
    if c["status"] in COUNT_STATUS:
        mark = COUNT_STATUS[c["status"]]
    elif g is None:
        mark = "counted, not judged"
    elif abs(float(g)) < TOL:
        mark = "agrees"
    else:
        mark = "%s %s" % (U.fmt(abs(float(g))), "short" if float(g) < 0 else "more")
    lab = COUNT_LABEL.get(c["source"], "Count")
    if c["by"] and c["source"] == "darpan" and c["by"].lower() != "darpan":
        lab += " · by " + c["by"].title()
    return dict(order=8, kind="count", label=lab, ref=c["at"][11:16] if len(c["at"]) >= 16 else "", u=0.0, counted=c["qty"], mark=mark,
                words=c["words"][:160], status=c["status"], expected=c["expected"])


# ---- S975 (28-Nov-2026, kit S975_STOCKCHECK_V10; F-1739): CCM = bottle -- folded in at S1089
def _s975_pack(con, key):
    try:
        r = con.execute("SELECT pack FROM stock_of_record WHERE k20=? ORDER BY pack DESC LIMIT 1", (key,)).fetchone()
        return int(r[0] or 1) if r else 1
    except sqlite3.Error:
        return 1


def counts(con, sp, key, d2):
    """S975: every count of the key (_counts_base), each carrying the record's pack."""
    out = _counts_base(con, sp, key, d2)
    if out and con is not None:
        pk = _s975_pack(con, key)
        for c in out:
            c["pack"] = pk
    return out


def _count_entry(c, U):
    """S975: the count as a ledger entry (_count_entry_base) -- a whole-unit item's count in its own word."""
    e = _count_entry_base(c, U)
    pack = int(c.get("pack") or 1)
    if pack <= 1 or c.get("qty") is None or getattr(U, "strip", True):
        return e
    try:
        import qty_words as QW                                # noqa: PLC0415
        w = QW.whole_unit_of(getattr(U, "name", "") or "")
    except Exception:                                         # noqa: BLE001
        w = None
    q = float(c["qty"])
    if not w or abs(q - round(q / pack) * pack) >= 0.5:
        return e
    n = int(round(q / pack))
    e["counted_t"] = "%d %s%s" % (n, w, "" if n == 1 else "s")
    if c.get("status") not in COUNT_STATUS and c.get("expected") is not None:
        g = n - float(c["expected"])
        e["mark"] = "agrees" if abs(g) < TOL else "%d %s%s %s" % (abs(int(round(g))), w, "" if abs(int(round(g))) == 1 else "s", "short" if g < 0 else "more")
    e["words"] = ("%s · the count screen stored %d:0 (a pack of %d per %s)" % (e.get("words") or "", n, pack, w)).lstrip(" ·")[:200]
    return e


# ====================================================================== S965: Marg's own voucher lines (voucher_judge, read only)
_S965 = dict(at=0.0, con=None, J=None)


def _s965_J(con):
    """The judge's result, at most once a minute for one connection (a ledger page reads it once). None when the judge is not there."""
    import time as _t                                         # noqa: PLC0415
    if _S965["J"] is not None and _S965["con"] is con and _t.monotonic() - _S965["at"] < 60:
        return _S965["J"]
    try:
        import voucher_judge as VJ                            # noqa: PLC0415 -- beside this file
        J = VJ.judge(con, today().isoformat())
    except Exception:                                         # noqa: BLE001
        return None
    _S965.update(at=_t.monotonic(), con=con, J=J)
    return J


def _s965_vouchers(con, sp, key, old):
    """S965 (D1083, D1086): inside the days Marg's own Stock Issue / Stock Receive reports cover, the item's vouchers are Marg's own lines --
    its voucher number, day and batch, the judgment, the voucher's every line; Amir's typed numbers (the old rule) only outside those days.
    A line whose cut name still fits several items is on no ledger (the Stock check lists it). Never raises: on any fault, the old list."""
    try:
        J = _s965_J(con) if con is not None else None
        if not J or not J.get("ok"):
            return old
        import voucher_judge as VJ                            # noqa: PLC0415
        SPN = J.get("spans") or {}
        alias = {r[0]: r[1] for r in sp.execute("SELECT alias, k20 FROM sp_alias")}
        fam = {}                                              # S605's rule (spine_build.Zd): a size of a shared old key stays under it up to the split day
        for a, src in sp.execute("SELECT alias, source FROM sp_alias WHERE kind='rename_family'"):
            m = re.search(r"split (\d{4}-\d{2}-\d{2}|not yet) from (.+?)\)?$", str(src or ""))
            if m:
                fam[a] = (None if m.group(1) == "not yet" else m.group(1), m.group(2).strip())
        keep = [v for v in old if not VJ.covered(SPN, v.get("kind"), v["day"])]
        by_v = {(v["kind"], v["no"]): v for v in J["vouchers"]}
        for ln in J["lines"]:
            if ln.get("ambiguous"):
                continue
            k = K(ln["item"])
            if k in fam and (fam[k][0] is None or ln["day"] <= fam[k][0]):
                k = fam[k][1]
            if alias.get(k, k) != key:
                continue
            keep.append(dict(day=ln["day"], units=float(ln["units"]) * (1 if ln["kind"] == "RECEIVE" else -1), no=ln["no"], kind=ln["kind"],
                             batch=ln.get("batch") or "", s965=dict(state=ln["state"], word=ln["word"],
                                                                     ref=(ln.get("twin") or ln.get("pair") or ln.get("evened") or ""),
                                                                     lines=[VJ._vline(x) for x in by_v[(ln["kind"], ln["no"])]["lines"]])))
        return keep
    except Exception:                                         # noqa: BLE001
        return old


_S965_COL = dict(asked="grn", sum="grn", evened="grn", cancel="gry", twice="red", more="red", less="red", unasked="red", wrong_batch="red")


def _s965_tag(e):
    j = e.get("s965") if e.get("kind") == "voucher" else None
    if not j:
        return ""
    return '<span class="vt %s">%s</span>%s' % (_S965_COL.get(j["state"], "gry"), esc(j["word"]),
                                               (' <span class="grey">%s</span>' % esc(j["ref"])) if j.get("ref") else "")


def _s965_fold(e):
    j = e.get("s965") or {}
    rows = "".join('<tr><td>%s</td><td class="n">%s</td><td>%s</td><td><span class="vt %s">%s</span></td></tr>' % (
        esc(x["item"]), esc(x["q"]), esc(x["batch"] or "—"), _S965_COL.get(x["state"], "gry"), esc(x["word"])) for x in j.get("lines") or [])
    return ('<div class="grey">Every line of %s, as Marg\'s report holds it:</div><table class="vfold"><tr><th>Item</th><th class="n">Qty</th>'
            '<th>Batch</th><th>Judged</th></tr>%s</table>') % (esc(e.get("ref") or ""), rows)


def _s965_asks(con, sp, key, it):
    """The corrections still asked of Amir for this item (waiting, or said done and not in Marg). Never raises."""
    try:
        J = _s965_J(con) if con is not None else None
        if not J or not J.get("ok"):
            return []
        import voucher_judge as VJ                            # noqa: PLC0415
        names = list((it or {}).get("names") or []) + [str((it or {}).get("name") or "")]
        return VJ.item_lines(con, [n for n in names if n], J)[1]
    except Exception:                                         # noqa: BLE001
        return []


def _s965_asks_html(L):
    A = L.get("s965_asks") or []
    if not A:
        return ""
    return '<div class="vasks">' + "".join('<div><span class="vt %s">%s</span> %s — %s, asked %s%s</div>' % (
        "red" if a["state"] == "not_in_marg" else "amb", esc(a["word"]), esc(a["ask"]), esc(a["src"]), esc(a["asked"]),
        (", Amir said done " + esc(a["done"])) if a.get("done") else "") for a in A) + "</div>"


# ====================================================================== the Marg watch's own moves (read only)
def hand_rows(con, key):
    """[dict] of marg_hand_change for this key, each with `state`: bad (counted -- red) · expl (a record or Marg's register explains it) ·
    closed (he closed it on the Marg watch) · rename · cleared; and `why` in the Marg watch's own words."""
    if con is None or not _table(con, "marg_hand_change"):
        return []
    H = _H()
    rows = [r for r in H.rows_for_page(con, all_rows=True) if r.get("k20") == key]
    if not rows:
        return []
    try:
        BW = _BW()
        acts = BW.hand_acts(con)
        regs = BW._reg_all(con) if _table(con, "mi_register") else []
    except Exception:                                         # noqa: BLE001
        BW, acts, regs = None, {}, []
    for r in rows:
        r["why"] = H.why_of(r)
        reg = None
        if BW is not None and regs:
            try:
                reg = BW.reg_verdict(con, r, regs)
            except Exception:                                 # noqa: BLE001
                reg = None
        r["reg"] = reg
        act = (acts or {}).get(r["id"]) or {}
        if r.get("rec_kind"):
            r["state"] = "expl"
        elif reg and reg.get("kind") == "marg_only":
            r["state"], r["why"] = "expl", reg.get("note") or r["why"]
        elif r["kind"] == "rename":
            r["state"] = "rename"
        elif r["status"] != "open":
            r["state"] = "cleared"
        elif act.get("action") == "close":
            r["state"] = "closed"
        else:
            r["state"] = "bad"
            if reg and reg.get("note"):
                r["why"] = r["why"] + " " + reg["note"]
        r["asked"] = False
    try:                                                      # an open Stock Register ask on the row (S837): the button says so
        if BW is not None:
            for a in BW._reg_rows(con, "AND closed_at IS NULL"):
                for kk in str(a.get("row_keys") or "").split(","):
                    for r in rows:
                        if kk == "hand:%d" % int(r["id"]):
                            r["asked"] = True
    except Exception:                                         # noqa: BLE001
        pass
    return rows


# ====================================================================== the ledger
def _sup_names(sp):
    return {(s, b, d): n for s, b, d, n in sp.execute("SELECT supkey, bill, date, supplier FROM sp_purchase_bill")}


def ledger(con, sp, key, d1, d2, hands=None):
    """The item's ledger d1..d2: dict(days=[...] newest first, totals, opening, closing). Every figure from the stock record (sales, bills,
    Marg's closings), Amir's filed vouchers and the Marg watch's rows; nothing written."""
    it = item(sp, key)
    U = it["unit"]
    closes = {d: u for d, u in sp.execute("SELECT as_on, units FROM sp_close WHERE k20=? ORDER BY as_on", (key,))}
    moves = sp.execute("SELECT date, kind, units, ref FROM sp_move WHERE k20=? AND date<=? ORDER BY date", (key, d2)).fetchall()
    vs = [v for v in _s965_vouchers(con, sp, key, vouchers(con, sp, key)) if v["day"] <= d2]   # S965: Marg's own voucher lines
    hands = hand_rows(con, key) if hands is None else hands
    cnts = counts(con, sp, key, d2)                             # S967 (F-1707): the counts, rows of their day
    sup = _sup_names(sp)
    # the opening: Marg's own closing before d1; else the record's own balance before d1
    before = [d for d in closes if d < d1]
    if before:
        o_day = max(before)                                   # Marg's closing holds everything up to its own day; what came after it, before d1, is added
        bal = float(closes[o_day]) + sum(float(m[2]) for m in moves if o_day < m[0] < d1) + sum(v["units"] for v in vs if o_day < v["day"] < d1)
        o_src = "Marg's closing of %s" % dmon(o_day) + (" + the days after it" if any(o_day < m[0] < d1 for m in moves) else "")
    else:
        bal = sum(float(m[2]) for m in moves if m[0] < d1) + sum(v["units"] for v in vs if v["day"] < d1)
        o_src = "the stock record's own balance"
    opening = bal
    by = {}
    for d, kind, u, ref in moves:
        if d < d1:
            continue
        by.setdefault(d, []).append(_entry(kind, u, ref, d, sup))
    for v in vs:
        if v["day"] >= d1:
            by.setdefault(v["day"], []).append(dict(order=4, kind="voucher", label="Stock %s · Amir's voucher" % ("receive" if v["units"] > 0 else "issue"),
                                                    ref="Marg voucher %s" % v["no"], u=v["units"], batch_txt=v.get("batch") or "", s965=v.get("s965")))
    for c in cnts:
        if c["day"] >= d1:
            by.setdefault(c["day"], []).append(_count_entry(c, it["unit"]))
    hand_by = {}
    for h in hands:
        if d1 <= str(h["day_to"])[:10] <= d2:
            hand_by.setdefault(str(h["day_to"])[:10], []).append(h)
    try:
        from_day = _H().setting(con, "hand.from_day") or "2026-10-16"
    except Exception:                                         # noqa: BLE001
        from_day = "2026-10-16"
    days = sorted(set(by) | {d for d in closes if d1 <= d <= d2} | set(hand_by))
    out = []
    pend, owed = [], []                                         # purchases of the last week; bills Marg's closing had not taken in yet
    T = dict(pur=0.0, pur_bills=set(), sale=0.0, sale_bills=set(), sret=0.0, pret=0.0, vin=0.0, vout=0.0, other=0.0, nonrec=0.0, n_bad=0)
    for d in days:
        if d < d1 or d > d2:
            continue
        ents = sorted(by.get(d, []), key=lambda e: (e["order"], e.get("ref") or ""))
        op = bal
        run = op
        for e in ents:
            run += e["u"]
            e["bal"] = run
            k = e["kind"]
            if k == "PURCHASE":
                T["pur"] += e["u"]; T["pur_bills"].add(e["ref"])
                pend.append(dict(u=e["u"], ref=e["ref"], label=e["label"], day=d))
            elif k == "SALE":
                T["sale"] += e["u"]; T["sale_bills"].add(e["ref"])
            elif k == "SALE_RETURN":
                T["sret"] += e["u"]
            elif k == "PURCHASE_RETURN":
                T["pret"] += e["u"]
            elif k == "voucher":
                T["vin" if e["u"] > 0 else "vout"] += e["u"]
            else:
                T["other"] += e["u"]
        day = dict(day=d, opening=op, expected=run, entries=ents, marg=closes.get(d), diff=None, state="", hands=hand_by.get(d, []))
        hs = day["hands"]
        if any(h["state"] == "bad" for h in hs):               # the Marg watch's counted move: red, whatever this key's closings hold (review M1)
            day["state"] = "bad"
            T["n_bad"] += 1
            T["nonrec"] += sum(float(h["shift"] or 0) for h in hs if h["state"] == "bad")
        if d in closes:
            m = float(closes[d])
            diff = m - run
            day["diff"] = diff
            if day["state"] == "bad":
                pass
            elif hs:
                day["state"] = "expl" if any(h["state"] == "expl" for h in hs) else hs[0]["state"]
            elif abs(diff) < TOL:
                day["state"] = "ok"
            else:
                got = _late(diff, d, pend, owed)
                if got:
                    day["state"], day["late"] = got
                else:
                    day["state"] = "old" if d < from_day else "differs"
            bal = m
            cut = (dt.date.fromisoformat(d) - dt.timedelta(days=7)).isoformat()
            pend[:] = [p for p in pend if p["day"] > cut]
            owed[:] = [p for p in owed if p["day"] > (dt.date.fromisoformat(d) - dt.timedelta(days=21)).isoformat()]
        else:
            bal = run
        out.append(day)
    closing_day = max([d for d in closes if d <= d2] or [""]) or None
    totals = dict(opening=opening, opening_src=o_src, purchased=T["pur"], pur_bills=len(T["pur_bills"]), sold=T["sale"],
                  sale_bills=len(T["sale_bills"]), sret=T["sret"], pret=T["pret"], vin=T["vin"], vout=T["vout"], other=T["other"],
                  nonrec=T["nonrec"], n_bad=T["n_bad"], closing=closes.get(closing_day) if closing_day else None, closing_day=closing_day,
                  end=bal)
    out.reverse()
    return dict(item=it, days=out, totals=totals, d1=d1, d2=d2, s965_asks=_s965_asks(con, sp, key, it))


def _late(diff, d, pend, owed):
    """A bill Marg's closing had not taken in yet, or took in late -- the Marg watch's own OWED reading, shown in words (never counted red):
    Marg below by exactly one, two or three purchase lines of the last week -> ('late', words); Marg above by exactly bills owed -> ('late_in',
    words). None otherwise."""
    import itertools                                          # noqa: PLC0415
    if diff < 0:
        taken = {id(p) for p in owed}                         # by identity: two equal lines of one bill (two batches) stay two
        cand = [p for p in pend if id(p) not in taken]
        for n in (1, 2, 3):
            fits = [c for c in itertools.combinations(cand, n) if abs(sum(p["u"] for p in c) + diff) < TOL]
            if fits:
                c = fits[0]
                owed.extend(c)
                words = ["; ".join(dict.fromkeys("bill %s (%s, %s)" % (p["ref"], p["label"].split(" · ", 1)[-1], dmon(p["day"])) for p in f)) for f in fits]
                words = list(dict.fromkeys(words))
                if len(words) > 1:                            # S967 (F-1708): equal lines -- which one Marg had not taken in is not known
                    return "late", "Marg's closing had not taken in one of these yet (the same quantity): %s." % " or ".join(words[:3])
                return "late", "Marg's closing had not taken in %s yet." % words[0]
    elif owed:
        for n in (1, 2, 3):
            for c in itertools.combinations(list(owed), n):
                if abs(sum(p["u"] for p in c) - diff) < TOL:
                    gone = {id(p) for p in c}
                    owed[:] = [p for p in owed if id(p) not in gone]
                    return "late_in", "Marg took in %s at this closing — keyed late, nothing missing." % "; ".join(dict.fromkeys("bill %s of %s" % (p["ref"], dmon(p["day"])) for p in c))
    return None


def _entry(kind, u, ref, d, sup):
    u = float(u or 0)
    if kind == "SALE":
        return dict(order=3, kind=kind, label="Sale", ref=str(ref or ""), u=u)
    if kind == "SALE_RETURN":
        return dict(order=2, kind=kind, label="Sale return", ref=str(ref or ""), u=u)
    if kind in ("PURCHASE", "PURCHASE_RETURN"):
        sk, _, bill = str(ref or "").partition("/")
        name = sup.get((sk, bill, d)) or sk
        return dict(order=1 if kind == "PURCHASE" else 5, kind=kind, label=("Purchase · " if kind == "PURCHASE" else "Purchase return · ") + name,
                    ref=bill, supkey=sk, u=u)
    if kind == "OPENING":
        return dict(order=0, kind=kind, label="Opening of the stock record", ref="", u=u)
    if kind == "RENAME_SPLIT":
        return dict(order=6, kind=kind, label="Name split in Marg (sizes)", ref=str(ref or ""), u=u)
    return dict(order=7, kind=kind, label="Reconciliation in the stock record", ref=str(ref or ""), u=u)


# ====================================================================== arrived -- not yet in Marg
def arrived(con, sp, key, months=None):
    """The Purchase bills page's own list of scans waiting for their Marg bill (this month and last), with the lines that are this item.
    [dict(scan, lines=[dict(name, qty, units|None, why)], units_ok, units)] -- only scans with at least one line of this item."""
    if con is None:
        return []
    try:
        PV = _PV()
    except Exception:                                         # noqa: BLE001
        return []
    it = item(sp, key)
    if months is None:
        t = today()
        prev = (t.replace(day=1) - dt.timedelta(days=1))
        months = [prev.strftime("%Y-%m"), t.strftime("%Y-%m")]
    try:
        import order_track as OT                              # noqa: PLC0415 -- the tracker's own matcher (S825's)
        octx = OT.Ctx(con)
        sf = octx.sf if getattr(octx, "ok", False) else None
    except Exception:                                         # noqa: BLE001
        OT, sf = None, None
    factor = _factor(sp, key)
    reach, grace = _reach(sp), _grace(con)
    big = _plausible_max(sp, key)
    out = []
    rf = con.row_factory
    for ym in months:
        try:
            con.row_factory = sqlite3.Row
            rows = PV.provisional(con, ym)
        except Exception:                                     # noqa: BLE001
            rows = []
        finally:
            con.row_factory = rf
        for x in rows:
            mine = []
            sday = str(x.get("day") or x.get("date") or "")[:10]
            stale = _stale(sday, reach, grace)
            for ln in x.get("lines") or []:
                if not _is_item(con, OT, sf, x, ln, it):
                    continue
                q = ln.get("qty")
                units = (float(q) * factor) if (q is not None and factor) else None
                why = "" if units is not None else ("the quantity was not read" if q is None else
                                                    "its units cannot be proven from Marg's own bills, so it is not added")
                if units is not None and stale:               # S847: Marg's purchases have moved past this scan -- not arriving any more
                    units, why = None, stale
                elif units is not None and big is not None and units > big:   # S847: a quantity far beyond the item's own -- a misread
                    units, why = None, ("the quantity read (%g) is far beyond this item's own purchases, so it looks misread and is not added "
                                        "— the paper decides" % float(q))
                mine.append(dict(name=ln.get("name"), batch=ln.get("batch"), expiry=ln.get("expiry"), qty=q, units=units, why=why))
            if mine:
                twin = next((w for w in (x.get("why") or []) if str(w).startswith("probably already in Marg")), "")
                ok = [m["units"] for m in mine if m["units"] is not None]
                out.append(dict(scan=x, lines=mine, units=(sum(ok) if not twin else 0.0), twin=twin, all_lines=x.get("lines") or []))
    return out


def _reach(sp):
    """The newest purchase-bill day Marg's purchases hold (never past today) -- the stock record's own (spine_read.purchases_upto's rule)."""
    try:
        r = sp.execute("SELECT MAX(date) FROM sp_purchase_bill WHERE direction='PURCHASE' AND date<=?", (today().isoformat(),)).fetchone()
        return r[0] if r and r[0] else None
    except sqlite3.Error:
        return None


def _grace(con):
    """arrival.bill_grace_days -- the arrivals' own grace (stock_watch.settings, the one settings reader), 3 when unread."""
    try:
        import stock_watch                                    # noqa: PLC0415
        return max(1, int(stock_watch.settings(con).get("bill_grace_days") or 3))
    except Exception:                                         # noqa: BLE001
        return 3


def _stale(sday, reach, grace):
    """S847: a scan whose day is more than the grace before Marg's newest purchase bill is not 'arriving' any more: Marg's purchases have moved
    past it, so it is either in Marg under another number or was never entered -- shown, never added. '' when it still counts."""
    try:
        d = dt.date.fromisoformat(str(sday)[:10])
        r = dt.date.fromisoformat(str(reach)[:10])
    except (TypeError, ValueError):
        return ""
    if (r - d).days > grace:
        return ("scanned %s, and Marg's purchases already run to %s — not added: it is in Marg under another number or was never entered "
                "(the Purchase bills page settles it)" % (dmon(d.isoformat()), dmon(r.isoformat())))
    return ""


def _plausible_max(sp, key):
    """S847: the most one waiting line may add -- five times the item's largest purchase line or its highest Marg closing, whichever is
    larger. None when the item has neither (then nothing is judged a misread)."""
    try:
        a = sp.execute("SELECT MAX(units) FROM sp_purchase_line WHERE k20=? AND direction='PURCHASE'", (key,)).fetchone()[0] or 0
        b = sp.execute("SELECT MAX(units) FROM sp_close WHERE k20=?", (key,)).fetchone()[0] or 0
    except sqlite3.Error:
        return None
    m = max(float(a), float(b))
    return 5.0 * m if m > 0 else None


def _is_item(con, OT, sf, x, ln, it):
    nm = str(ln.get("name") or "")
    if not nm:
        return False
    if OT is not None and sf is not None:
        try:
            pa = OT._pa()
            sn = pa.supplier_key(x.get("dealer") or "")
            for name in it["names"]:
                if name in OT.match_lines(con, sn, [name], [(nm, x.get("stamp") or "")], sf):
                    return True
            return False
        except Exception:                                     # noqa: BLE001
            pass
    a = re.sub(r"[^A-Z0-9]", "", nm.upper())
    return any(re.sub(r"[^A-Z0-9]", "", n.upper()) == a for n in it["names"])


def _factor(sp, key):
    """Units per Marg quantity for this key: the stock record's own purchase lines (units / (qty + free)), when they all agree; else None.
    The Marg watch's M1 rule: an unproven factor is never taken as 1."""
    fs = set()
    for q, f, u in sp.execute("SELECT qty, free, units FROM sp_purchase_line WHERE k20=? AND direction='PURCHASE'", (key,)):
        n = (q or 0) + (f or 0)
        if n and u:
            fs.add(round(float(u) / float(n), 3))
    return fs.pop() if len(fs) == 1 else None


# ====================================================================== S883: the batches (read only)
def _EW():
    import expiry_watch                                       # noqa: PLC0415 -- the Expiry watch: its batch rows, its date rules, its settings
    return expiry_watch


def _mmyy(e):
    """An expiry as mm/yy: '2027-12' -> '12/27'; '12/27' and '12/2027' -> '12/27'; else as it is."""
    s = str(e or "").strip()
    m = re.match(r"^(\d{4})-(\d{2})$", s)
    if m:
        return "%s/%s" % (m.group(2), m.group(1)[2:])
    m = re.match(r"^(\d{1,2})/(\d{2}|\d{4})$", s)
    if m:
        return "%02d/%s" % (int(m.group(1)), m.group(2)[-2:])
    return s


def _alias(sp):
    try:
        return {r[0]: r[1] for r in sp.execute("SELECT alias, k20 FROM sp_alias")}
    except sqlite3.Error:
        return {}


def _bkey(b):
    """A batch as letters and digits (an all-digit batch read as a number, '260117.0', is '260117') -- the Expiry watch's nbatch rule."""
    s = str(b if b is not None else "").strip().upper()
    if re.match(r"^\d+\.0$", s):
        s = s[:-2]
    return re.sub(r"[^A-Z0-9]", "", s)


def _came_for(came, b):
    """The purchase lines of one batch: the same letters and digits, or one the clip of the other (the purchase item report prints the last
    8 characters of a batch -- the Expiry watch's S693 rule), 4 characters at least."""
    a = _bkey(b)
    if len(a) < 4:
        return list(came.get(a, []))
    out = []
    for x, ls in came.items():
        if len(x) >= 4 and (x == a or x.endswith(a) or a.endswith(x)):
            out.extend(ls)
    return sorted(out, key=lambda r: (r["day"], r["bill"]))


def _came_in(con, sp, key, U_n=None):
    """{batch letters-and-digits: [dict(day, supplier, bill, units)]} -- the purchase item report's own lines of this item (purchase_line,
    the effective exports only, each bill line once), read only."""
    out = {}
    if con is None or not _table(con, "purchase_line"):
        return out
    alias = _alias(sp)
    eff = ""
    if _table(con, "purchase_export"):
        eff = " AND EXISTS (SELECT 1 FROM purchase_export e WHERE e.superseded_by IS NULL AND e.md5=l.source_md5)"
    try:
        rows = con.execute("SELECT l.item, l.batch, l.qty, l.free, l.loose_qty, l.supplier_norm, l.bill_no, l.bill_date FROM purchase_line l "
                           "WHERE l.direction='PURCHASE' AND COALESCE(l.line_type,'ITEMWISE')='ITEMWISE'" + eff +
                           " ORDER BY l.bill_date, l.id").fetchall()
    except sqlite3.Error:
        return out
    seen = set()
    for it, b, q, f, loose, sup, bill, day in rows:
        k = K(it)
        if alias.get(k, k) != key:
            continue
        lk = (sup, bill, day, it, _bkey(b), q, f, loose)
        if lk in seen:
            continue
        seen.add(lk)
        out.setdefault(_bkey(b), []).append(dict(day=str(day or "")[:10], supplier=re.sub(r"\s+", " ", str(sup or "")).strip(), bill=str(bill or ""),
                                                 loose=(loose if loose is not None else (((q or 0) + (f or 0)) * U_n if U_n else None)), qty=q, free=f))
    return out


def batches(con, sp, key, U):
    """The Batches box: dict(ok, rows=[dict(batch, expiry, units, state, words, came)], as_on, sales_to, total, marg, marg_day, note) from the
    Expiry watch's newest batch rows (stock_batch_now) -- Marg's whole-shop Batch Stock less the sales since on their own batch, plus the
    purchases placed on their batch. Rows with no stock are left out; a batch below zero is kept. None when the rows are not there yet."""
    if con is None or not _table(con, "stock_batch_now"):
        return None
    try:
        rs = con.execute("SELECT batch, expiry, units, printed, sold, bought, new, pack, as_on, sales_to, at FROM stock_batch_now "
                         "WHERE k20=? ORDER BY expiry, batch", (key,)).fetchall()
        meta = con.execute("SELECT as_on, sales_to, at FROM stock_batch_now ORDER BY id DESC LIMIT 1").fetchone()
    except sqlite3.Error:
        return None
    if not meta:
        return None
    t = today()
    this_m = t.strftime("%Y-%m")
    try:
        EW = _EW()
        near_days = int(EW.setting(con, "expiry.near_days"))
    except Exception as _ex:                                  # noqa: BLE001
        print("S883 near_days not read, 90 used: %r" % (_ex,), file=sys.stderr)
        EW, near_days = None, 90
    came = _came_in(con, sp, key, U.n if getattr(U, "strip", False) else None)
    rows, total = [], 0
    for b, e, u, pr, so, bo, nw, pk, _ao, _st, _at in rs:
        u = int(u or 0)
        total += u
        if u == 0:
            continue
        e = str(e or "")
        r = dict(batch=b or "", expiry=e, units=u, came=_came_for(came, b), new=bool(nw), sold=int(so or 0), printed=int(pr or 0))
        if u < 0:
            r["state"], r["chip"] = "neg", "below zero"
        elif not re.match(r"^\d{4}-\d{2}$", e):
            r["state"], r["chip"] = "noexp", "expiry not printed"
        elif e <= this_m:
            r["state"], r["chip"] = "expired", "expired — Marg will not sell it"
        else:
            last = dt.date(int(e[:4]), int(e[5:7]), 1) - dt.timedelta(days=1)
            r["last"] = last.isoformat()
            if (last - t).days <= near_days:
                r["state"], r["chip"] = "near", "near expiry — sell first, last day %s" % last.strftime("%d-%m-%y")
            else:
                r["state"], r["chip"] = "ok", "sell till %s" % last.strftime("%d-%m-%y")
        rows.append(r)
    rows.sort(key=lambda r: (1 if r["units"] < 0 else 0, r["expiry"] or "9999", r["batch"]))
    as_on, sales_to = meta[0], meta[1]
    c = None
    try:
        c = sp.execute("SELECT as_on, units FROM sp_close WHERE k20=? AND as_on<=? ORDER BY as_on DESC LIMIT 1", (key, sales_to or "9999")).fetchone()
    except sqlite3.Error:
        c = None
    pos = [r for r in rows if r["units"] > 0 and re.match(r"^\d{4}-\d{2}$", r["expiry"])]
    first = min(pos, key=lambda r: r["expiry"]) if pos else None
    return dict(ok=True, rows=rows, as_on=as_on, sales_to=sales_to, at=meta[2], total=total, marg=(float(c[1]) if c else None),
                marg_day=(c[0] if c else None), first=first, rs=len(rs))


def annotate_batches(con, sp, key, L):
    """S883: each sale, sale return, purchase and purchase return of the ledger gets e['batch_txt'] -- its batch and expiry as Marg billed
    it (the sale lines of the stock record; the purchase item report's lines). Read only; never raises past here. -> lines annotated."""
    n = 0
    try:
        alias = _alias(sp)
        days = [d["day"] for d in L.get("days") or []]
        if not days:
            return 0
        lo, hi = min(days), max(days)
        sale = {}
        for d, bill, k, b, e in sp.execute("SELECT date, bill, k20, batch, expiry FROM sp_sale_line WHERE date BETWEEN ? AND ? ORDER BY seq", (lo, hi)):
            if alias.get(k, k) != key:
                continue
            sale.setdefault((d, str(bill)), []).append((str(b or "").strip(), _mmyy(e)))
        pur = {}
        if con is not None and _table(con, "purchase_line"):
            eff = ""
            if _table(con, "purchase_export"):
                eff = " AND EXISTS (SELECT 1 FROM purchase_export e WHERE e.superseded_by IS NULL AND e.md5=l.source_md5)"
            for it, b, e, bill, d, dirn, sup in con.execute(
                    "SELECT l.item, l.batch, l.expiry, l.bill_no, l.bill_date, l.direction, l.supplier_norm FROM purchase_line l WHERE substr(l.bill_date,1,10) BETWEEN ? AND ? "
                    "AND COALESCE(l.line_type,'ITEMWISE')='ITEMWISE'" + eff, (lo, hi)):
                k = K(it)
                if alias.get(k, k) != key:
                    continue
                pur.setdefault((str(d)[:10], str(bill), "PURCHASE_RETURN" if str(dirn or "").upper() in ("RETURN", "PURCHASE_RETURN") else "PURCHASE"), []).append((str(b or "").strip(), _mmyy(e), re.sub(r"[^A-Z]", "", str(sup or "").upper())[:8]))
        for day in L.get("days") or []:
            for e in day.get("entries") or []:
                got = []
                if e["kind"] in ("SALE", "SALE_RETURN"):
                    got = sale.get((day["day"], str(e.get("ref") or ""))) or []
                elif e["kind"] in ("PURCHASE", "PURCHASE_RETURN"):
                    cand = pur.get((day["day"], str(e.get("ref") or ""), e["kind"])) or []
                    sk = str(e.get("supkey") or "")
                    mine = [x for x in cand if sk and x[2] == sk]
                    got = [(x[0], x[1]) for x in (mine or cand)]
                txt = " + ".join(dict.fromkeys(("%s · %s" % (b, ex)) if ex else b for b, ex in got if b))
                if txt:
                    e["batch_txt"] = txt
                    n += 1
    except Exception as ex:                                   # noqa: BLE001 -- the ledger as before, without batches
        print("S883 ledger batches failed: %r" % (ex,), file=sys.stderr)
    return n


# ====================================================================== a purchase row's paper (lazy)
def bill_panel(con, supkey, bill_no, day):
    """The Marg purchase bill's scan inline, and its lines beside Marg's -- made by the Purchase bills page's own parts (as the Marg watch's
    _agree_panel). (html, code). The connection's row factory is put back as it was."""
    rf = con.row_factory
    try:
        con.row_factory = sqlite3.Row
        return _bill_panel(con, supkey, bill_no, day)
    finally:
        con.row_factory = rf


def _s1118_same(PV, con, b):
    """S1118 (kit S1118_LAST_READERS): the one reader's word on a (paper line, Marg line) pair of bill b -- provisional_s781's own
    _s1112_same (bill_name.verdict, switch order.reader_pair); None (the old name rule) when it is not there or cannot run."""
    try:
        f = getattr(PV, "_s1112_same", None)
        return f(con, b) if f is not None else None
    except Exception:                                         # noqa: BLE001
        return None


def _bill_panel(con, supkey, bill_no, day):
    if not _table(con, "purchase_bill"):
        return "<p class='note'>This bill is not in the purchase register yet.</p>", 200
    PV, S = _PV(), _BW().SR()
    pa = PV.PA()
    rows = [dict(r) for r in con.execute("SELECT b.id, b.supplier, b.supplier_norm, b.bill_no, b.bill_date, b.amount_p FROM purchase_bill b "
                                         "WHERE b.bill_no=? AND b.bill_date=?", (str(bill_no), str(day)[:10]))]
    rows = [r for r in rows if re.sub(r"[^A-Z]", "", str(r["supplier"] or "").upper())[:8] == supkey] or rows
    if not rows:
        return "<p class='note'>This bill is not in the purchase register yet.</p>", 200
    link, b = None, rows[0]
    if _table(con, "purchase_scan_link"):
        for r in rows:                                        # the row that has its scan paired, when two rows share the number
            got = con.execute("SELECT asset_bill_id FROM purchase_scan_link WHERE bill_id=?", (r["id"],)).fetchone()
            if got:
                link, b = got, r
                break
    if not link:
        return "<p class='note'>No scan is paired with bill %s of %s yet.</p>" % (esc(b["bill_no"]), esc(b["supplier"])), 200
    sid = int(link[0])
    try:
        mlines = PV.marg_lines(con, b)
    except Exception:                                         # noqa: BLE001
        mlines = []
    slines = PV.Assets([sid]).lines.get(sid, [])
    return _paper(sid, slines, mlines, PV, S, _s1118_same(PV, con, b)), 200   # S1118: the one reader's word on each pair


def _paper(sid, slines, mlines, PV, S, word=None):
    src = "%s/api/s738/scan/%d" % (PURCHASE_PREFIX, sid)
    viewer = ('<details class="s738v" ontoggle="window.s845open&&s845open(this)"><summary>The scanned paper ▾</summary><div class="s738vb"><div class="s738f" data-src="%s">'
              '</div></div></details><a class="lnk" href="%s" target="_blank" rel="noopener">Open the scan in a new tab</a>' % (esc(src), esc(src)))
    if not slines:                                            # the scan's lines not read (or the scan store not reachable): Marg's lines alone, no verdict
        rows = "".join('<tr><td>%s</td><td class="n">—</td><td class="n">%s</td><td></td></tr>' % (
            esc(m["name"]), esc("%g" % m["qty"]) if m.get("qty") is not None else "—") for m in mlines)
        table = ('<table class="items"><tr><th>Item</th><th class="n">Paper qty</th><th class="n">Marg qty</th><th></th></tr>%s</table>' % rows) if rows else ""
        return ('<div class="paper2"><div class="pv">%s</div><div class="pw">%s<p class="sub">The scan\'s item lines are not read, so Marg\'s lines are shown '
                'alone — compare them with the paper beside them.</p></div></div>') % (viewer, table)
    rows, same = [], bool(mlines)
    pairs = PV.pair_lines(slines, mlines, None, word)          # S1118
    for a, m in pairs:
        miss = a is None or m is None
        qa = a.get("qty") if a else None
        qm = m.get("qty") if m else None
        if miss or (qa is not None and qm is not None and abs(float(qa) - float(qm)) > 1e-6):
            same = False
        rows.append('<tr class="%s"><td>%s</td><td class="n">%s</td><td class="n">%s</td><td>%s</td></tr>' % (
            "miss" if miss else "", esc((a or m)["name"]) + ((' <span class="sub">(Marg: %s)</span>' % esc(m["name"])) if a and m and PV._norm(a["name"]) != PV._norm(m["name"]) else ""),
            esc("%g" % qa) if qa is not None else "—", esc("%g" % qm) if qm is not None else "—",
            "<b>not in Marg</b>" if m is None else ("<b>not on the paper</b>" if a is None else "both")))
    table = ('<table class="items"><tr><th>Item</th><th class="n">Paper qty</th><th class="n">Marg qty</th><th></th></tr>%s</table>' % "".join(rows)
             if rows else '<p class="sub">No item lines were read on this scan.</p>')
    verdict = ('<p class="okw">Paper matches Marg.</p>' if same else
               ('<p class="sub">Where the paper and Marg differ, the Purchase bills page settles it: <a href="%s/page/scans">open it</a>.</p>' % PURCHASE_PREFIX))
    return '<div class="paper2"><div class="pv">%s</div><div class="pw">%s%s</div></div>' % (viewer, table, verdict)


# ====================================================================== S967: the newest lines, as data, for the Stock check's inline fold
def _mark_txt(st, day, U):
    if day["marg"] is None:
        return "moved with no record" if st == "bad" else ""
    return {"ok": "✓ Marg", "expl": "✓ explained", "bad": "✗ Marg %s · %s" % (U.fmt(day["marg"]), U.fmt(day["diff"], sign=True))}.get(
        st, (day.get("late") or "Marg %s · %s" % (U.fmt(day["marg"]), U.fmt(day["diff"], sign=True))) if st in ("late", "late_in", "differs", "old") else "")


def fold(con, sp, key, n=FOLD_ROWS):
    """The item's newest ledger lines for the Stock check's fold: dict(ok, item, unit, rows=[dict(day, entry, ref, inn, out, bal, mark, cls)],
    more, asks). Last 30 days, newest first; a run of quiet days is one line; counts are rows (F-1707). Read only. None when the key is unknown."""
    it = item(sp, key)
    if it is None:
        return None
    U = it["unit"]
    d2 = today().isoformat()
    d1 = (today() - dt.timedelta(days=LAST_DAYS - 1)).isoformat()
    L = ledger(con, sp, key, d1, d2)
    rows, quiet = [], []

    def flush():
        if quiet:
            a, b = quiet[-1]["day"], quiet[0]["day"]
            rows.append(dict(day=_span(a, b), entry="no movement", ref="", inn="", out="", cls="qt",
                             bal=U.fmt(quiet[0]["marg"] if quiet[0]["marg"] is not None else quiet[0]["expected"]),
                             mark=("✓ Marg" if any(q["marg"] is not None for q in quiet) else "")))
            del quiet[:]
    for day in L["days"]:
        stt = day["state"]
        if _quiet(day):
            quiet.append(day)
            continue
        flush()
        ents = list(reversed(day["entries"]))                 # newest first inside the day as well
        mk_at = next((i for i, e in enumerate(ents) if e["kind"] != "count"), None)   # the day's Marg mark: on its first entry that is not a count
        if not ents:
            rows.append(dict(day=dmon(day["day"]), entry="Marg's closing", ref="", inn="", out="", cls=("rbad" if stt == "bad" else ""),
                             bal=U.fmt(day["marg"] if day["marg"] is not None else day["expected"]), mark=_mark_txt(stt, day, U)))
        for j, e in enumerate(ents):
            first = j == mk_at
            if e["kind"] == "count":
                dm_ = _mark_txt(stt, day, U) if (mk_at is None and j == 0) else ""
                rows.append(dict(day=dmon(day["day"]), entry=e["label"], ref=e.get("ref") or "", inn="", out="", cls="cnt",
                                 bal=("%s counted" % (e.get("counted_t") or U.fmt(e["counted"]))) if e.get("counted") is not None else "—",   # S975 (F-1739)
                                 mark=e["mark"] + ((" · " + dm_) if dm_ else ""), words=e.get("words") or ""))
                continue
            rows.append(dict(day=dmon(day["day"]), entry=e["label"], ref=e.get("ref") or "", cls=("vch" if e["kind"] == "voucher" else ("rbad" if stt == "bad" else "")),
                             inn=(U.fmt(e["u"], sign=True) if e["u"] > 0 else ""), out=(U.fmt(-e["u"]) if e["u"] < 0 else ""), bal=U.fmt(e["bal"]),
                             mark=(_mark_txt(stt, day, U) if first else "") + ((" · " + e["s965"]["word"]) if e.get("s965") else "")))
        if len(rows) > n:
            break
    flush()
    return dict(ok=True, item=it["name"], key=key, unit=U.word(), rows=rows[:n], more=len(rows) > n,
                asks=L.get("s965_asks") or [], page="%s?k=%s" % (PAGE, _u(key)))


# ====================================================================== the page
CSS = """
:root{--ink:#1d2430;--mute:#6b7380;--line:#e3e6ea;--bg:#f6f7f9;--green:#1d7a46;--greenbg:#e9f6ee;--red:#b42318;--redbg:#fdecea;--amber:#9a5b00;--amberbg:#fff4e0;--bluebg:#eaf1fc}
*{box-sizing:border-box}body{margin:0;font:14px/1.45 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;color:var(--ink);background:var(--bg)}
.wrap{max-width:1180px;margin:0 auto;padding:14px 20px 60px}.crumb{color:var(--mute);font-size:13px;margin-bottom:6px}.crumb a{color:inherit}
h1{font-size:22px;margin:0 0 12px}.search{position:relative;max-width:560px;margin-bottom:14px}
.search input{width:100%;padding:11px 14px;font-size:15px;border:1px solid #c9ced6;border-radius:8px;background:#fff}
.sugg{position:absolute;left:0;right:0;top:46px;background:#fff;border:1px solid var(--line);border-radius:8px;box-shadow:0 6px 18px rgba(0,0,0,.08);z-index:5}
.sugg a{padding:8px 14px;display:flex;justify-content:space-between;gap:12px;color:var(--ink);text-decoration:none}.sugg a:hover,.sugg a.on{background:var(--bluebg)}
.sugg small{color:var(--mute)}.sugg a.gone,tr.gone td,tr.gone a{color:var(--mute)}.card{background:#fff;border:1px solid var(--line);border-radius:10px;padding:16px 18px;margin-bottom:14px}
.head{display:flex;gap:18px;flex-wrap:wrap}.head .name{flex:1 1 260px}.head .name b{font-size:19px}.head .name div{color:var(--mute);font-size:13px;margin-top:4px}
.fig{border:1px solid var(--line);border-radius:8px;padding:10px 16px;min-width:190px}.fig .lab{font-size:12px;color:var(--mute);text-transform:uppercase;letter-spacing:.03em}
.fig .val{font-size:26px;font-weight:650;margin:2px 0}.fig .sub{font-size:12.5px;color:var(--mute)}.fig.exp{background:var(--bluebg);border-color:#c9daf5}
.fig.flag{background:var(--redbg);border-color:#f3c3bd}.fig.flag .val{color:var(--red)}.fig.calm .val{color:var(--green)}
h2{font-size:15px;margin:0 0 10px}.pill{font-size:11.5px;padding:2px 8px;border-radius:20px;font-weight:600}.p-amber{background:var(--amberbg);color:var(--amber)}
table{width:100%;border-collapse:collapse}th{font-size:12px;color:var(--mute);text-align:left;font-weight:600;padding:6px 8px;border-bottom:1px solid var(--line)}
td{padding:6px 8px;border-bottom:1px solid #f0f1f3;vertical-align:top}td.n,th.n{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
.in{color:var(--green);font-weight:600}.btn{border:1px solid #c9ced6;background:#fff;border-radius:6px;padding:4px 10px;font-size:12.5px;cursor:pointer}
.btn.red{border-color:#e6a49c;color:var(--red)}.btn[disabled]{color:var(--mute);cursor:default;background:#f6f7f9}
.amberbox{border-left:4px solid #e3a33b}.day td{background:#fafbfc;font-weight:600;border-top:1px solid var(--line)}.day.bad td{background:var(--redbg)}
.day.differs td{background:var(--amberbg)}.why{background:var(--redbg);color:var(--red);font-size:13px}.expl{background:var(--greenbg);color:var(--green);font-size:13px}
.amb{background:var(--amberbg);color:var(--amber);font-size:13px}.grey{color:var(--mute);font-size:13px}.ok{color:var(--green);font-weight:700}.bad{color:var(--red);font-weight:700}
.drop td{background:#fbfcfd;padding:12px 10px}.num{font-family:ui-monospace,Consolas,monospace;font-size:12.5px}
.tools{display:flex;gap:10px;align-items:center;margin-bottom:10px;flex-wrap:wrap}.seg a{border:1px solid #c9ced6;background:#fff;padding:5px 12px;font-size:13px;color:var(--ink);text-decoration:none;display:inline-block}
.seg a:first-child{border-radius:6px 0 0 6px}.seg a:last-child{border-radius:0 6px 6px 0}.seg a+a{border-left:0}.seg a.on{background:var(--ink);color:#fff;border-color:var(--ink)}
.sum{display:flex;gap:18px;flex-wrap:wrap;background:#f6f7f9;border:1px solid var(--line);border-radius:8px;padding:8px 14px;margin-bottom:10px;font-size:13px}
.foot,.note,.sub{color:var(--mute);font-size:12.5px}.okw{color:var(--green);font-weight:600}.paper2{display:flex;gap:16px;flex-wrap:wrap}.paper2 .pv{flex:1 1 420px}
.paper2 .pw{flex:1 1 360px}.s738f iframe{width:100%;height:560px;border:1px solid var(--line)}.s738f img{max-width:100%}.items td,.items th{font-size:12.5px}tr.miss td{background:var(--amberbg)}
label.tg{font-size:13px;display:flex;gap:6px;align-items:center;cursor:pointer}form.rng{display:inline-flex;gap:6px;align-items:center;font-size:13px}
.card.head{padding:10px 14px;gap:10px;align-items:center}.head .fig{display:flex;gap:8px;align-items:baseline;padding:5px 12px;min-width:0}
.head .fig .val{font-size:18px;margin:0}.head .fig .sub{font-size:12px}.head .name b{font-size:17px}
details.card{padding:0}details.card>summary,details.sumd>summary,details.mon>summary{cursor:pointer;list-style:none;padding:9px 14px;display:flex;gap:10px;flex-wrap:wrap;align-items:baseline}
details>summary::-webkit-details-marker{display:none}details.card>summary:before,details.sumd>summary:before,details.mon>summary:before{content:"▸";color:var(--mute);width:10px}
details[open].card>summary:before,details[open].sumd>summary:before,details[open].mon>summary:before{content:"▾"}
.bxb{padding:0 14px 10px}.meta{color:var(--mute);font-size:12.5px}details.bx[open]{border:2px solid #9dbbe8}
.bt td,.led td{padding:3px 8px}.bt td.neg{color:var(--red)}.chip{display:inline-block;font-size:11.5px;border-radius:10px;padding:0 8px}
.ch-ok{background:var(--greenbg);color:var(--green)}.ch-amb{background:var(--amberbg);color:var(--amber)}.ch-red{background:var(--redbg);color:var(--red)}.ch-grey{background:#eef0f3;color:var(--mute)}
.lnkb{border:0;background:none;color:#2f6fdb;cursor:pointer;font-size:12.5px;padding:0}.amb2{color:var(--amber)}
details.sumd{background:#f6f7f9;border:1px solid var(--line);border-radius:8px;margin-bottom:8px}details.mon{border:1px solid var(--line);border-radius:8px;margin-bottom:6px;background:#fff}
details.mon>table{margin:0 0 6px}td.bb{color:#2f6fdb;font-size:12.5px;white-space:nowrap}tr.qt td{color:var(--mute);font-size:12.5px}
tr.rbad td{background:var(--redbg)}tr.dif td{background:var(--amberbg)}
tr.cnt td{background:#fff8e6}
.vt{display:inline-block;border-radius:6px;padding:1px 7px;font-size:11px;margin-left:6px;white-space:nowrap}.vt.red{background:#fdecea;color:#b42318}.vt.amb{background:#fff4e0;color:#7a4700}.vt.grn{background:#e9f6ee;color:#1d7a46}.vt.gry{background:#eef0f2;color:#5f6672}.vfold td{font-size:13px;padding:3px 6px}.vasks{font-size:13px;margin:0 0 8px}
"""

JS = """
<script>
(function(){
var q=document.getElementById('q'),s=document.getElementById('sugg'),t=null,pick=-1,seq=0;
function so(d){ if(typeof s738open==='function'){ s738open(d); } }
window.s845open=so;
function draw(rows){ if(!rows.length){s.hidden=true;s.innerHTML='';return;}
 s.innerHTML=rows.map(function(r){return '<a href="'+PAGE+'?k='+encodeURIComponent(r.key)+'"'+(r.gone?' class="gone"':'')+'><span>'+esc(r.name)+'</span><small>'+esc(r.fig)+(r.pending?' · '+esc(r.pending):'')+'</small></a>';}).join('');
 s.hidden=false;pick=-1;}
function esc(x){return String(x==null?'':x).replace(/[&<>"]/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c];});}
if(q){q.addEventListener('input',function(){clearTimeout(t);var v=q.value.trim();if(v.length<2){seq++;draw([]);return;}
 t=setTimeout(function(){var my=++seq;fetch(PAGE+'/api/find?q='+encodeURIComponent(v),{credentials:'same-origin'}).then(function(r){return r.json();}).then(function(j){if(my===seq)draw((j&&j.items)||[]);}).catch(function(){});},180);});
 q.addEventListener('keydown',function(e){var a=s.querySelectorAll('a');if(!a.length)return;
  if(e.key==='Enter'&&(s.hidden||pick<0))return;               // nothing picked: the form searches what he typed
  if(e.key==='ArrowDown'){pick=Math.min(pick+1,a.length-1);}else if(e.key==='ArrowUp'){pick=Math.max(pick-1,0);}else if(e.key==='Enter'){e.preventDefault();location.href=a[pick].href;return;}else return;
  e.preventDefault();a.forEach(function(x,i){x.className=i===pick?'on':'';});});
 document.addEventListener('click',function(e){if(!e.target.closest('.search'))s.hidden=true;});}
document.querySelectorAll('[data-open]').forEach(function(b){b.addEventListener('click',function(){
 var r=document.getElementById(b.getAttribute('data-open'));if(!r)return;var on=r.style.display==='table-row';r.style.display=on?'none':'table-row';
 b.textContent=on?b.getAttribute('data-l1'):b.getAttribute('data-l2');
 var c=r.querySelector('[data-src2]');if(!on&&c&&!c.getAttribute('data-done')){c.setAttribute('data-done','1');
  fetch(c.getAttribute('data-src2'),{credentials:'same-origin'}).then(function(x){return x.text();}).then(function(h){c.innerHTML=h;var d=c.querySelector('details.s738v');if(d){d.open=true;so(d);}}).catch(function(){c.textContent='The paper could not be shown just now. Tap again.';c.removeAttribute('data-done');});}
 var d2=r.querySelector('details.s738v');if(!on&&d2){d2.open=true;so(d2);}});});
var ob=document.getElementById('onlybad');if(ob){ob.addEventListener('change',function(){document.querySelectorAll('#led tr.okd').forEach(function(x){x.style.display=ob.checked?'none':'';});
 document.querySelectorAll('#led details.mok').forEach(function(x){x.style.display=ob.checked?'none':'';});
 document.querySelectorAll('#led tr.drop').forEach(function(x){x.style.display='none';});
 document.querySelectorAll('#led button[data-open]').forEach(function(b){b.textContent=b.getAttribute('data-l1');});});}
document.querySelectorAll('button[data-ask]').forEach(function(b){b.addEventListener('click',function(){b.disabled=true;b.textContent='Asking…';
 fetch(WATCH+'/api/register/ask',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify({row:parseInt(b.getAttribute('data-ask'),10)})})
 .then(function(r){return r.json().then(function(j){return [r.ok,j];});}).then(function(a){b.textContent=(a[1]&&a[1].message)||(a[0]?'Asked':'Could not ask');if(!a[0])b.disabled=false;})
 .catch(function(){b.textContent='Could not ask — try again';b.disabled=false;});});});
})();
</script>
"""


def page_html(con, args):
    """The whole page for the request's arguments (k, q, r, from, to). Read only."""
    head = ('<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
            '<title>Item ledger</title><style>%s</style></head><body><div class="wrap">'
            '<div class="crumb"><a href="/finance/approvals">Sanjeevni Hub</a> › Go to › <b>Item ledger</b></div><h1>Item ledger</h1>') % CSS
    tail = ('<script>var PAGE=%s,WATCH=%s;</script>' % (json.dumps(PAGE), json.dumps(WATCH))) + _s738_js() + JS + "</div></body></html>"
    key, q = str(args.get("k") or "").strip(), str(args.get("q") or "").strip()
    if str(args.get("embed") or "") == "1":                   # S967: inside the Stock check's fold -- the page without its head and search
        head = ('<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
                '<title>Item ledger</title><style>%s .wrap{padding:6px 8px 20px}</style></head><body><div class="wrap">') % CSS
    off = is_off()
    sp = None if off else spine_con()
    q = q[:60]
    srch = ('<form class="search" method="get" action="%s"><input id="q" name="q" value="%s" placeholder="Type 2 or more letters of a medicine or orthotic…" autocomplete="off" %s>'
            '<div class="sugg" id="sugg" hidden></div></form>') % (PAGE, esc(q if not key else ""), "" if key else "autofocus")
    if str(args.get("embed") or "") == "1" and key:
        srch = ""
    if off:
        return head + srch + '<div class="card"><p>The stock record is switched off (%s), so the ledger cannot be shown.</p></div>' % esc(os.path.basename(off)) + tail
    if sp is None:
        return head + srch + '<div class="card"><p>The stock record could not be opened just now. Reload in a minute.</p></div>' + tail
    try:
        if not key and len(q) >= 2:
            one = find(sp, q, 2, con=con)
            if len(one) == 1:                                 # one item holds what he typed (the Hub's Go to box): straight to it
                key = one[0]["key"]
        if not key:
            body = _search_body(sp, q, con)
            return head + srch + body + tail
        it = item(sp, key)
        if it is None:
            return head + srch + '<div class="card"><p>No item "%s" in the stock record. Search again above.</p></div>' % esc(key) + tail
        return head + srch + _item_body(con, sp, it, args) + tail
    finally:
        sp.close()


def _s738_js():
    try:
        return _BW().SR().S738_JS.split("<button", 1)[0]
    except Exception:                                         # noqa: BLE001
        return ""


def _search_body(sp, q, con=None):
    if len(q) < 2:
        return '<p class="note">Search any medicine or orthotic by 2 or more letters of its name — its stock, its ledger by bill and voucher, and what arrived but is not in Marg yet.</p>'
    rows = find(sp, q, 50, con=con)
    if not rows:
        return '<div class="card"><p>Nothing in the stock record holds "%s".</p></div>' % esc(q)
    li = "".join('<tr%s><td><a href="%s?k=%s">%s</a></td><td class="n">%s</td><td class="grey">%s</td></tr>' % (
        ' class="gone"' if r.get("gone") else "", PAGE, esc(_u(r["key"])), esc(r["name"]), esc(r["fig"]), esc(r["pending"])) for r in rows)
    return '<div class="card"><h2>%d item%s holding "%s"</h2><table><tr><th>Item</th><th class="n">Stock</th><th></th></tr>%s</table></div>' % (
        len(rows), "" if len(rows) == 1 else "s", esc(q), li)


def _u(s):
    from urllib.parse import quote                            # noqa: PLC0415
    return quote(str(s), safe="")


def _range(sp, args):
    r = str(args.get("r") or "30")
    t = today().isoformat()
    if r == "full":
        return "full", first_day(sp), t
    if r == "range":
        a, b = _iso(args.get("from")), _iso(args.get("to"))
        if a and b and a <= b:
            return "range", a, min(b, t)
        return "range", (today() - dt.timedelta(days=LAST_DAYS - 1)).isoformat(), t
    return "30", (today() - dt.timedelta(days=LAST_DAYS - 1)).isoformat(), t


def _item_body(con, sp, it, args):
    U = it["unit"]
    key = it["key"]
    rk, d1, d2 = _range(sp, args)
    HR = hand_rows(con, key)
    L = ledger(con, sp, key, d1, d2, HR)
    try:                                                      # S850 (D993 d): each purchase line carries its scan line's verdict
        import marg_right as _s850                           # noqa: PLC0415 -- beside this file
        _s850.annotate_ledger(con, it, L)
    except Exception as _e850:                                # noqa: BLE001 -- the ledger as before
        print("S850 ledger verdicts failed: %r" % (_e850,), file=sys.stderr)
    annotate_batches(con, sp, key, L)                         # S883: each line's batch and expiry, as Marg billed it (fail-soft inside)
    try:
        B = batches(con, sp, key, U)                          # S883: the Batches box from the Expiry watch's newest batch rows
        if B and it.get("gone"):
            B["marg"] = None                                  # S1089: a name Marg no longer prints -- no stale closing beside its batches
    except Exception as _e883:                                # noqa: BLE001 -- the page without the box's figures
        print("S883 batches failed: %r" % (_e883,), file=sys.stderr)
        B = None
    last = sp.execute("SELECT as_on, units FROM sp_close WHERE k20=? ORDER BY as_on DESC LIMIT 1", (key,)).fetchone()
    A = arrived(con, sp, key)
    add = sum(a["units"] for a in A)
    hands_all = [h for h in HR if h["state"] == "bad"]
    bad_days = sorted({str(h["day_to"])[:10] for h in hands_all}, reverse=True)
    marg_txt = U.fmt(last[1]) if last else "—"
    exp_txt = U.fmt((float(last[1]) if last else 0.0) + add) if last else "—"
    rec, rec_sub, rec_exp = None, "", ""                     # S933 / S1089: the head figures from THE STOCK OF RECORD -- every row of the key, summed
    try:
        import stock_record as _SR                           # noqa: PLC0415 -- beside this file
        R = _rec(con, key)
        if R is not None:
            one = _SR.row(con, key, sp=None, refresh="never") if R["n"] == 1 else None
            rec = R
            MM = _SR.meta(con)
            marg_txt = U.fmt(R["marg"])
            bits = ["Marg's report of %s, the end of %s" % (dmon(MM.get("cap_as_on") or ""), dmon(MM.get("cap_end_day") or ""))]
            if one is not None and one.get("late"):
                bits.append("+ bill%s %s keyed after the print" % ("s" if len(one["late"]) > 1 else "", ", ".join(str(c.get("bill")) for c in one["late"])))
            if one is not None and abs(float(one.get("marg_after") or 0)) >= 0.5:
                bits.append("%s since" % U.fmt(float(one["marg_after"]), sign=True))
            if R["n"] > 1:
                bits.append("%d names under one figure" % R["n"])
            if it.get("gone"):
                bits.insert(0, "not in Marg since %s" % dmon(it.get("since") or ""))
            rec_sub = " · ".join(bits)
            wu = R["wait"]
            exp_txt = U.fmt(R["marg"] + wu)
            rec_exp = ("Marg %s + %s purchased (Marg entry pending)" % (marg_txt, U.fmt(wu))) if abs(wu) >= TOL else "nothing purchased waits for Marg entry"
    except Exception as _e933:                               # noqa: BLE001 -- the head as before
        print("S933 record head failed: %r" % (_e933,), file=sys.stderr)
        rec = None
    if rec is None and it.get("gone"):                        # S1089: a name Marg no longer prints -- no stale figure
        marg_txt, exp_txt, rec = "—", "—", {}
        rec_sub, rec_exp = "not in Marg since %s" % dmon(it.get("since") or ""), "Marg no longer prints it"
    built = ""
    try:
        m = dict(sp.execute("SELECT key, value FROM sp_meta").fetchall())
        built = m.get("built", "")[:16].replace("T", " ")
    except sqlite3.Error:
        pass
    fam = (" · one figure for: %s" % ", ".join(it["names"])) if (it["family"] and not it.get("gone")) else ""
    try:
        hist = _history_html(history(sp, key))               # S1089: the old names, one grey line
    except Exception as _e1089:                               # noqa: BLE001 -- the head without it
        print("S1089 history failed: %r" % (_e1089,), file=sys.stderr)
        hist = ""
    h = ['<div class="card head"><div class="name"><b>%s</b><div>Pack %s · quantities in %s%s</div>%s</div>' % (esc(it["name"]), esc(it["packing"] or "—"), esc(U.word()), esc(fam), hist),
         '<div class="fig"><div class="lab">Marg stock</div><div class="val">%s</div><div class="sub">%s</div></div>' % (
             esc(marg_txt), esc(rec_sub if rec is not None else (("Marg's closing of %s" % dmon(last[0])) if last else "not in Marg's closings"))),
         '<div class="fig exp"><div class="lab">Expected stock</div><div class="val">%s</div><div class="sub">%s</div></div>' % (
             esc(exp_txt), esc(rec_exp if rec is not None else (("Marg %s + %s purchased (Marg entry pending)" % (marg_txt, U.fmt(add))) if add else
                 ("a waiting scan carries it but adds nothing — see below" if A else "nothing arrived waits for Marg")))),
         '<div class="fig %s"><div class="lab">Needs a look</div><div class="val">%d day%s</div><div class="sub">%s</div></div></div>' % (
             "flag" if bad_days else "calm", len(bad_days), "" if len(bad_days) == 1 else "s",
             esc(", ".join(dmon(x) for x in bad_days[:4]) + " · stock moved with no record") if bad_days else "nothing moved without a record")]
    h.append(_batches_html(B, U))
    h.append(_arrived_html(A, U))
    h.append(_ledger_html(L, U, key, rk, d1, d2, embed=(str(args.get("embed") or "") == "1")))
    h.append('<p class="foot">From the stock record built %s (Marg\'s reports), Amir\'s filed vouchers and the Marg watch\'s own moves. '
             'Today\'s sales show after tomorrow morning\'s closing report. Batches: Marg\'s Batch Stock, as the Expiry watch works it out.</p>' % esc(built or "—"))
    return "".join(h)


def _arrived_html(A, U):
    if not A:
        return ('<details class="card bx"><summary><b>Arrived — not yet in Marg</b> <span class="meta">none</span></summary><div class="bxb"><p class="note">'
                'No scanned bill waiting for Marg carries this item (this month and last, as the Purchase bills page lists them).</p></div></details>')
    rows = []
    for i, a in enumerate(A):
        x = a["scan"]
        q = " + ".join(("%g" % m["qty"]) if m["qty"] is not None else "?" for m in a["lines"])
        tot = U.fmt(sum(m["units"] for m in a["lines"] if m["units"] is not None), sign=True) if any(m["units"] is not None for m in a["lines"]) else "—"
        note = a["twin"] or "; ".join(m["why"] for m in a["lines"] if m["why"]) or ""
        rows.append('<tr><td>%s</td><td>%s</td><td class="num">%s</td><td class="num">%s</td><td class="n in">%s</td><td class="grey">%s</td>'
                    '<td><button class="btn" data-open="ar%d" data-l1="Show scan ▾" data-l2="Hide scan ▴">Show scan ▾</button></td></tr>' % (
                        esc(dday(x.get("day") or x.get("date"))), esc(x.get("dealer") or "dealer not read"), esc(x.get("bill_no") or "—"),
                        esc(x.get("stamp")), esc(tot) + ('<div class="grey">paper qty %s</div>' % esc(q)), esc(note), i))
        PV = _PV()
        lines = "".join('<tr%s><td>%s</td><td class="num">%s</td><td>%s</td><td class="n">%s</td></tr>' % (
            ' style="background:#fffbe6"' if any(ln is m0 or (ln.get("name") == m0["name"]) for m0 in a["lines"]) else "",
            esc(ln.get("name")), esc(ln.get("batch") or ""), esc(ln.get("expiry") or ""), esc("%g" % ln["qty"] if ln.get("qty") is not None else "—"))
            for ln in a["all_lines"])
        src = "%s/api/s738/scan/%d" % (PURCHASE_PREFIX, int(x["id"]))
        rows.append('<tr class="drop" id="ar%d" style="display:none"><td colspan="7"><div class="paper2"><div class="pv"><details class="s738v" ontoggle="window.s845open&&s845open(this)">'
                    '<summary>The scanned paper ▾</summary><div class="s738vb"><div class="s738f" data-src="%s"></div></div></details>'
                    '<a class="lnk" href="%s" target="_blank" rel="noopener">Open the scan in a new tab</a></div><div class="pw"><b>Lines read from the scan</b>'
                    '<table class="items"><tr><th>Item (as printed)</th><th>Batch</th><th>Exp</th><th class="n">Qty</th></tr>%s</table>'
                    '<p class="sub">This item\'s line%s marked. When Amir enters this bill in Marg it leaves this list and its lines enter the ledger below by themselves.</p>'
                    '</div></div></td></tr>' % (i, esc(src), esc(src), lines, "" if len(a["lines"]) == 1 else "s"))
    return ('<details class="card bx amberbox" open><summary><b>Arrived — not yet in Marg</b> <span class="pill p-amber">%d bill%s</span></summary><div class="bxb">'
            '<table><tr><th>Scanned</th><th>Dealer</th><th>Bill no.</th><th>Scan</th><th class="n">This item</th><th></th><th></th></tr>%s</table></div></details>') % (
        len(A), "" if len(A) == 1 else "s", "".join(rows))


def _batches_html(B, U):
    """S883: the Batches box -- open, one line per batch with stock; where it came in and why a batch is below zero open with a tap."""
    if B is None:
        return ('<details class="card bx"><summary><b>Batches</b> <span class="grey">· the batch figures come with the Expiry watch\'s next run '
                '(it reads Marg\'s Batch Stock)</span></summary></details>')
    rows = B["rows"]
    src = ("From Marg's Batch Stock of %s (the whole shop), less the sales to %s on their own batch, plus purchases placed on their batch · "
           "made again with each Expiry watch run." % (dmon(B["as_on"]), dmon(B["sales_to"])))
    chk = ""
    if B["marg"] is not None:
        if abs(B["total"] - B["marg"]) < TOL:
            chk = ' · adds up to %s = Marg <span class="ok">✓</span>' % esc(U.fmt(B["total"]))
        else:
            chk = (' · <span class="amb2">batches add up to %s, Marg %s</span>' % (esc(U.fmt(B["total"])), esc(U.fmt(B["marg"]))))
    n_in = len([r for r in rows if r["units"] > 0])
    if not rows:
        head = '<b>Batches</b> <span class="grey">· none in stock on Marg\'s Batch Stock of %s</span>%s' % (esc(dmon(B["as_on"])), chk)
        return '<details class="card bx"><summary>%s</summary><div class="bxb"><p class="sub">%s</p></div></details>' % (head, esc(src))
    first = B["first"]
    head = ('<b>Batches</b> <span class="meta">%s%d batch%s in stock%s</span>' % (
        ("earliest expiry <b>%s</b> · " % esc(_mmyy(first["expiry"]))) if first else "", n_in, "" if n_in == 1 else "es", chk))
    has_pos = n_in > 0
    trs = []
    for i, r in enumerate(rows):
        bid = "bt%d" % i
        cls = {"ok": "ch-ok", "near": "ch-amb", "expired": "ch-red", "neg": "ch-red", "noexp": "ch-grey"}[r["state"]]
        if r["came"]:
            came = "; ".join("%s %s · %s · %s" % (esc(c["supplier"].split(" ")[0].title() if c["supplier"] else "—"), esc(c["bill"]), esc(dmon(c["day"])),
                                                  esc(U.words(c["loose"], sign=True)) if c["loose"] is not None else esc("%g as Marg's quantity" % float(c["qty"] or 0)))
                             for c in r["came"])
        else:
            came = "on Marg's Batch Stock; no purchase bill of it in the purchase reports the system holds"
        why = ""
        if r["state"] == "neg":
            if r["printed"] < 0:
                why = ("Marg's own Batch Stock of %s prints this batch below zero (%s): a sale was billed on it after its stock had run out, so "
                       "those units most likely came from another batch of this item." % (esc(dmon(B["as_on"])), esc(U.fmt(r["printed"]))))
            elif B["marg"] is not None and B["marg"] - B["total"] >= TOL:
                why = ("The sales billed on this batch since Marg's Batch Stock of %s (%s) are more than it held then (%s): the rest most likely came "
                       "in on a purchase Marg holds that is not on its batch here yet (see the line below)." % (
                           esc(dmon(B["as_on"])), esc(U.fmt(r["sold"])), esc(U.fmt(r["printed"]))))
            else:
                why = ("The sales billed on this batch since Marg's Batch Stock of %s (%s) are more than it held (%s), so those units most likely "
                       "came from another batch of this item." % (esc(dmon(B["as_on"])), esc(U.fmt(r["sold"])), esc(U.fmt(r["printed"]))))
            if has_pos:
                why += " The Expiry watch judges such batches under Wrong batch."
        elif r["state"] == "expired":
            why = "Marg will not sell this batch — the Expiry watch judges it under Expired, for Amir to write off or return."
        lab = "why ▸" if why else "came in ▸"
        trs.append('<tr><td><b>%s</b></td><td>%s</td><td class="n%s">%s</td><td><span class="chip %s">%s</span></td>'
                   '<td><button class="lnkb" data-open="%s" data-l1="%s" data-l2="%s">%s</button></td></tr>' % (
                       esc(r["batch"] or "—"), esc(_mmyy(r["expiry"]) or "—"), " neg" if r["units"] < 0 else "", esc(U.fmt(r["units"])), cls, esc(r["chip"]),
                       bid, esc(lab), esc(lab.replace("▸", "▾")), esc(lab)))
        trs.append('<tr class="drop" id="%s" style="display:none"><td colspan="5">%s%s</td></tr>' % (
            bid, ('<div>%s</div>' % why) if why else "", '<div class="grey">Came in: %s</div>' % came))
    stale = ""
    try:
        if (today() - dt.date.fromisoformat(str(B["as_on"])[:10])).days > 40:
            stale = '<p class="amb2">Marg\'s Batch Stock is from %s — the next monthly export renews these batches.</p>' % esc(dmon(B["as_on"]))
    except (TypeError, ValueError):
        pass
    diff = ""
    if B["marg"] is not None and B["marg"] - B["total"] >= TOL:
        diff = ('<p class="amb2">%s of Marg\'s stock (closing of %s) is not on a batch here — most likely a purchase Marg holds that is not on its '
                'batch yet (keyed in Marg after its Batch Stock of %s, or its batch not matched). Marg\'s next Batch Stock settles it.</p>' % (
                    esc(U.fmt(B["marg"] - B["total"])), esc(dmon(B["marg_day"])), esc(dmon(B["as_on"]))))
    elif B["marg"] is not None and B["total"] - B["marg"] >= TOL:
        diff = ('<p class="amb2">Marg (closing of %s) holds %s less than these batches — a sale, return or write-off since Marg\'s Batch Stock of %s '
                'that names no batch. Marg\'s next Batch Stock settles it.</p>' % (esc(dmon(B["marg_day"])), esc(U.fmt(B["total"] - B["marg"])), esc(dmon(B["as_on"]))))
    return ('<details class="card bx" open><summary>%s</summary><div class="bxb"><table class="bt"><tr><th>Batch</th><th>Exp</th><th class="n">Stock</th>'
            '<th>Status</th><th></th></tr>%s</table>%s%s<p class="sub">%s</p></div></details>') % (head, "".join(trs), diff, stale, esc(src))


def _mk(st, day, U):
    """The Marg cell of a day: ✓ when Marg's closing agrees; else what Marg says and by how much."""
    if day["marg"] is None:
        return ('<span class="bad">✗</span> no Marg closing of this item this day — the Marg watch counted a move' if st == "bad"
                else '<span class="grey">—</span>')
    if st == "ok":
        return '<span class="ok">✓</span>'
    if st == "bad":
        return '<span class="bad">✗</span> Marg %s · <b>%s</b>' % (esc(U.fmt(day["marg"])), esc(U.fmt(day["diff"], sign=True)))
    if st == "expl":
        return '<span class="ok">✓</span> explained'
    return 'Marg %s · %s' % (esc(U.fmt(day["marg"])), esc(U.fmt(day["diff"], sign=True)))


def _quiet(day):
    """A day with nothing on it: no entry, no move of the Marg watch's, and Marg's closing agreeing (or none)."""
    return not day["entries"] and not day["hands"] and day["state"] in ("ok", "")


def _span(a, b):
    """'13–17 Nov' for a run of days (newest first in, oldest-newest out)."""
    da, db = dt.date.fromisoformat(a), dt.date.fromisoformat(b)
    if da == db:
        return dday(a)
    if da.month == db.month:
        return "%d–%d %s" % (da.day, db.day, db.strftime("%b"))
    return "%s – %s" % (da.strftime("%d %b"), db.strftime("%d %b"))


def _month_sum(days, U):
    """One line for a month (its days newest first): opening, what came in and went out, closing, and whether every closing agreed."""
    old, new = days[-1], days[0]
    t = dict(pur=0.0, pb=set(), sale=0.0, sb=set(), ret=0.0, vin=0.0, vout=0.0, other=0.0)
    for d in days:
        for e in d["entries"]:
            k = e["kind"]
            if k == "PURCHASE":
                t["pur"] += e["u"]; t["pb"].add(e["ref"])
            elif k == "SALE":
                t["sale"] += e["u"]; t["sb"].add(e["ref"])
            elif k in ("SALE_RETURN", "PURCHASE_RETURN"):
                t["ret"] += e["u"]
            elif k == "voucher":
                t["vin" if e["u"] > 0 else "vout"] += e["u"]
            else:
                t["other"] += e["u"]
    close = new["marg"] if new["marg"] is not None else new["expected"]
    p = ["opening %s" % U.words(old["opening"])]
    if t["pb"]:
        p.append("bought %s in %d bill%s" % (U.words(t["pur"]), len(t["pb"]), "" if len(t["pb"]) == 1 else "s"))
    if t["sb"]:
        p.append("sold %s in %d bill%s" % (U.words(-t["sale"]), len(t["sb"]), "" if len(t["sb"]) == 1 else "s"))
    if abs(t["ret"]) > 1e-9:
        p.append("returns %s" % U.words(t["ret"], sign=True))
    if abs(t["vin"]) > 1e-9 or abs(t["vout"]) > 1e-9:
        p.append("Amir's vouchers: issued %s, received %s" % (U.words(-t["vout"]), U.words(t["vin"])))
    if abs(t["other"]) > 1e-9:
        p.append("stock record %s" % U.words(t["other"], sign=True))
    p.append("closing %s" % U.words(close))
    n_bad = len([d for d in days if d["state"] == "bad"])
    n_dif = len([d for d in days if d["state"] == "differs"])
    n_cl = len([d for d in days if d["marg"] is not None])
    if n_bad:
        tail = '<span class="bad">%d day%s need%s a look</span>' % (n_bad, "" if n_bad == 1 else "s", "s" if n_bad == 1 else "")
    elif n_dif:
        tail = '<span class="amb2">Marg differs on %d day%s</span>' % (n_dif, "" if n_dif == 1 else "s")
    elif n_cl:
        tail = 'every closing <span class="ok">✓ Marg</span>'
    else:
        tail = '<span class="grey">no Marg closing this month</span>'
    return " · ".join(esc(x) for x in p) + " · " + tail, n_bad


def _ledger_html(L, U, key, rk, d1, d2, embed=False):
    T = L["totals"]
    base = "%s?k=%s" % (PAGE, _u(key)) + ("&embed=1" if embed else "")
    seg = ('<div class="seg"><a class="%s" href="%s&r=30">Last 30 days</a><a class="%s" href="%s&r=full">Full ledger</a><a class="%s" href="%s&r=range&from=%s&to=%s">Date range</a></div>'
           % ("on" if rk == "30" else "", base, "on" if rk == "full" else "", base, "on" if rk == "range" else "", base, d1, d2))
    rng = ('<form class="rng" method="get" action="%s"><input type="hidden" name="k" value="%s"><input type="hidden" name="r" value="range">From '
           '<input type="date" name="from" value="%s"> to <input type="date" name="to" value="%s">%s <button class="btn">Show</button></form>' % (
               PAGE, esc(key), d1, d2, '<input type="hidden" name="embed" value="1">' if embed else "")) if rk == "range" else ""
    lab = {"30": "Last 30 days", "full": "Full ledger", "range": "Date range"}[rk]
    # the period in words (the owner, 19:43: '+95:0' did not read as 95 strips); its purchase bills open from it
    sm = ["opening %s (%s)" % (U.words(T["opening"]), T["opening_src"])]
    sm.append("bought %s in %d bill%s" % (U.words(T["purchased"]), T["pur_bills"], "" if T["pur_bills"] == 1 else "s"))
    sm.append("sold %s in %d bill%s" % (U.words(-T["sold"]), T["sale_bills"], "" if T["sale_bills"] == 1 else "s"))
    if abs(T["sret"]) > 1e-9 or abs(T["pret"]) > 1e-9:
        sm.append("returns %s" % U.words(T["sret"] + T["pret"], sign=True))
    if abs(T["vin"]) > 1e-9 or abs(T["vout"]) > 1e-9:
        sm.append("Amir's vouchers: issued %s, received %s" % (U.words(-T["vout"]), U.words(T["vin"])))
    if abs(T["other"]) > 1e-9:
        sm.append("in Marg's stock record %s" % U.words(T["other"], sign=True))
    if T["n_bad"]:
        sm.append("moved with no record %s (%d day%s)" % (U.words(T["nonrec"], sign=True), T["n_bad"], "" if T["n_bad"] == 1 else "s"))
    if T["closing"] is not None:
        sm.append("now %s (Marg, %s)" % (U.words(T["closing"]), dmon(T["closing_day"])))
    bills = []
    for day in reversed(L["days"]):
        for e in day["entries"]:
            if e["kind"] in ("PURCHASE", "PURCHASE_RETURN"):
                bills.append('<tr><td>%s</td><td>%s</td><td class="num">%s</td><td class="bb">%s</td><td class="n">%s</td></tr>' % (
                    esc(dmon(day["day"])), esc(e["label"].split(" · ", 1)[-1] + (" (return)" if e["kind"] == "PURCHASE_RETURN" else "")),
                    esc(e.get("ref") or ""), esc(e.get("batch_txt") or ""), esc(U.words(e["u"], sign=True))))
    btab = ('<table class="items"><tr><th>Day</th><th>Supplier</th><th>Bill</th><th>Batch · exp</th><th class="n">Quantity</th></tr>%s</table>' % "".join(bills)
            if bills else '<p class="sub">No purchase bill of this item in these days.</p>')
    summ = ('<details class="sumd"><summary><b>%s · %s to %s</b> <span class="meta">%s</span></summary><div class="bxb">%s</div></details>'
            % (lab, dmon(d1), dmon(d2), " · ".join(esc(x) for x in sm), btab))
    # the days by month, newest first; a run of quiet days is one line
    months = []
    for day in L["days"]:
        m = day["day"][:7]
        if not months or months[-1][0] != m:
            months.append((m, []))
        months[-1][1].append(day)
    out = []
    pid_n = [0]
    for mi, (m, days) in enumerate(months):
        line, n_bad = _month_sum(days, U)
        rows = []
        quiet = []

        def flush():
            if not quiet:
                return
            a, b = quiet[-1]["day"], quiet[0]["day"]
            n = len(quiet)
            ok = all(q["marg"] is None or q["state"] == "ok" for q in quiet)
            anyc = any(q["marg"] is not None for q in quiet)
            rows.append('<tr class="qt okd"><td>%s</td><td colspan="5">no movement%s</td><td class="n">%s</td><td>%s</td><td></td></tr>' % (
                esc(_span(a, b)), esc(" · %d days" % n if n > 1 else ""), esc(U.fmt(quiet[0]["expected"] if quiet[0]["marg"] is None else quiet[0]["marg"])),
                ('<span class="ok">✓</span>' if ok and anyc else '<span class="grey">—</span>')))
            del quiet[:]

        for day in days:
            st = day["state"]
            if _quiet(day):
                quiet.append(day)
                continue
            flush()
            okd = "" if st == "bad" else " okd"
            cls = {"bad": "rbad", "differs": "dif"}.get(st, "")
            ents = day["entries"]
            if not ents:
                rows.append('<tr class="%s%s"><td>%s</td><td colspan="5" class="grey">no sale or bill</td><td class="n">%s</td><td>%s</td><td></td></tr>' % (
                    cls, okd, esc(dday(day["day"])), esc(U.fmt(day["marg"] if day["marg"] is not None else day["expected"])), _mk(st, day, U)))
            for j, e in enumerate(ents):
                pid_n[0] += 1
                pid = "p%d" % pid_n[0]
                btn = ""
                if e["kind"] in ("PURCHASE", "PURCHASE_RETURN") and e.get("ref"):
                    btn = '<button class="btn" data-open="%s" data-l1="Scan ▾" data-l2="Scan ▴">Scan ▾</button>' % pid
                elif e["kind"] == "voucher" and e.get("s965"):            # S965: the voucher's every line, inline, folded (D1086)
                    btn = '<button class="btn" data-open="%s" data-l1="Voucher ▾" data-l2="Voucher ▴">Voucher ▾</button>' % pid
                last = j == len(ents) - 1
                if e["kind"] == "count":                                  # S967 (F-1707): a count -- what was counted, what it was judged
                    rows.append('<tr class="cnt%s"><td>%s</td><td>%s</td><td class="num">%s</td><td class="bb"></td><td class="n"></td><td class="n"></td>'
                                '<td class="n">%s counted</td><td>%s</td><td><span class="vt amb">%s</span>%s</td></tr>' % (
                                    okd, esc(dday(day["day"])) if j == 0 else "", esc(e["label"]), esc(e.get("ref") or ""),
                                    esc(e.get("counted_t") or U.fmt(e["counted"])) if e.get("counted") is not None else "—", _mk(st, day, U) if last else "", esc(e["mark"]),
                                    (' <span class="grey">%s</span>' % esc(e["words"])) if e.get("words") else ""))
                    continue
                rows.append('<tr class="%s%s"><td>%s</td><td>%s</td><td class="num">%s</td><td class="bb">%s</td><td class="n in">%s</td><td class="n">%s</td>'
                            '<td class="n">%s</td><td>%s</td><td>%s</td></tr>' % (
                                cls, okd, esc(dday(day["day"])) if j == 0 else "", esc(e["label"]), esc(e.get("ref") or ""), esc(e.get("batch_txt") or ""),
                                esc(U.fmt(e["u"], sign=True)) if e["u"] > 0 else "", esc(U.fmt(-e["u"])) if e["u"] < 0 else "",
                                esc(U.fmt(e["bal"])), _mk(st, day, U) if last else "", btn + (e.get("s850_html") or "") + _s965_tag(e)))
                if btn and e["kind"] == "voucher":
                    rows.append('<tr class="drop" id="%s" style="display:none"><td colspan="9">%s</td></tr>' % (pid, _s965_fold(e)))
                elif btn:
                    src = "%s/api/bill?s=%s&b=%s&d=%s" % (PAGE, _u(e.get("supkey") or ""), _u(e["ref"]), day["day"])
                    rows.append('<tr class="drop" id="%s" style="display:none"><td colspan="9"><div data-src2="%s">Opening the paper…</div></td></tr>' % (pid, esc(src)))
            for hrow in day["hands"]:
                if hrow["state"] == "bad":
                    b = ('<button class="btn" disabled>Register asked — waiting</button>' if hrow["asked"] else
                         '<button class="btn red" data-ask="%d">Ask Marg\'s Stock Register</button>' % int(hrow["id"]))
                    rows.append('<tr><td></td><td colspan="7" class="why">%s</td><td class="why">%s</td></tr>' % (esc(hrow["why"]), b))
                elif hrow["state"] == "expl":
                    rows.append('<tr class="okd"><td></td><td colspan="8" class="expl">Explained: %s</td></tr>' % esc(hrow["why"]))
                elif hrow["state"] == "closed":
                    rows.append('<tr class="okd"><td></td><td colspan="8" class="grey">You closed this on the Marg watch: %s</td></tr>' % esc(hrow["why"]))
                else:
                    rows.append('<tr class="okd"><td></td><td colspan="8" class="grey">%s</td></tr>' % esc(hrow["why"]))
            if st == "differs":
                rows.append('<tr class="okd"><td></td><td colspan="8" class="amb">Marg differs by %s — not counted by the Marg watch (a bill Marg took in at another '
                            'closing, or a step put right within three closings).</td></tr>' % esc(U.fmt(day["diff"], sign=True)))
            elif st in ("late", "late_in"):
                rows.append('<tr class="okd"><td></td><td colspan="8" class="grey">%s</td></tr>' % esc(day.get("late") or ""))
            elif st == "old":
                rows.append('<tr class="okd"><td></td><td colspan="8" class="grey">Marg differs by %s — before the Marg watch began judging (%s).</td></tr>' % (
                    esc(U.fmt(day["diff"], sign=True)), "16-10"))
        flush()
        mname = dt.date.fromisoformat(m + "-01").strftime("%B %Y")
        op = " open" if (mi == 0 or n_bad) else ""
        out.append('<details class="mon%s"%s><summary><b>%s</b> <span class="meta">%s</span></summary><table class="led"><tr><th style="width:96px">Date</th>'
                   '<th>Entry</th><th>Bill / voucher no.</th><th>Batch · exp</th><th class="n">In</th><th class="n">Out</th><th class="n">Balance</th><th>Marg</th>'
                   '<th></th></tr>%s</table></details>' % ("" if n_bad else " mok", op, esc(mname), line, "".join(rows)))
    summ = _s965_asks_html(L) + summ                                   # S965: what is still asked of Amir for this item
    body = "".join(out) if out else '<p class="note">No sale, bill, voucher or closing in these days.</p>'
    return ('<div class="card"><div class="tools"><h2 style="margin:0">Ledger</h2>%s%s<label class="tg"><input type="checkbox" id="onlybad"> Only days that need a look</label></div>'
            '%s<div id="led">%s</div><p class="foot">Folded by month, the newest open; a month with a day that needs a look opens by itself. Days with no movement are one '
            'grey line. Each line\'s batch is as Marg billed it. The balance runs from Marg\'s closing of the day before through the day\'s bills and vouchers, '
            'beside Marg\'s own closing. A count (amber) is a row of its day: what was counted, what it was judged; it moves no balance.</p></div>') % (seg, rng, summ, body)


# ====================================================================== the routes (the doctor only)
def _mount():
    from flask import Blueprint, jsonify, request            # noqa: PLC0415

    bp = Blueprint("item_ledger", __name__)

    def _doc():
        return _require("checker")

    @bp.route(PAGE)
    def page():
        u, err = _doc()
        if err:
            return err
        return page_html(_db(), request.args), 200, {"Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store"}

    @bp.route(PAGE + "/api/find")
    def api_find():
        u, err = _doc()
        if err:
            return err
        if is_off():
            return jsonify(ok=False, items=[])
        sp = spine_con()
        if sp is None:
            return jsonify(ok=False, items=[])
        try:
            return jsonify(ok=True, items=find(sp, str(request.args.get("q") or "")[:60], con=_db()))
        finally:
            sp.close()

    @bp.route(PAGE + "/api/fold")
    def api_fold():
        """S967: the item's newest lines for the Stock check's fold (read only)."""
        u, err = _doc()
        if err:
            return err
        if is_off():
            return jsonify(ok=False, reason="The stock record is switched off.")
        sp = spine_con()
        if sp is None:
            return jsonify(ok=False, reason="The stock record could not be opened just now.")
        try:
            F = fold(_db(), sp, str(request.args.get("k") or "").strip()[:40])
            return jsonify(F or dict(ok=False, reason="No such item in the stock record."))
        except Exception as e:                                # noqa: BLE001
            return jsonify(ok=False, reason="The ledger could not be read just now (%s)." % e.__class__.__name__)
        finally:
            sp.close()

    @bp.route(PAGE + "/api/bill")
    def api_bill():
        u, err = _doc()
        if err:
            return err
        try:
            body, code = bill_panel(_db(), str(request.args.get("s") or "")[:8], str(request.args.get("b") or "")[:40], _iso(request.args.get("d")) or "")
        except Exception as e:                                # noqa: BLE001
            body, code = "<p class='note'>The paper could not be shown just now (%s).</p>" % esc(e.__class__.__name__), 200
        return body, code, {"Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store"}

    @bp.route(PAGE + "/api/healthz")
    def api_healthz():
        u, err = _doc()
        if err:
            return err
        sp = spine_con()
        ok = sp is not None
        if sp is not None:
            sp.close()
        return jsonify(ok=ok, kit=KIT, kit4=KIT4, version=VERSION, off=bool(is_off()))

    return bp


def init(app, db_getter, require_fn):
    """Mount only (called by sanjeevni_approvals.init, fail-soft). Opens no connection."""
    global _db, _require
    _db, _require = db_getter, require_fn
    bp = _mount()
    app.register_blueprint(bp)
    return bp




# ---- S1154 (kit S1154_ITEM_ON_ORDER · Sanjeevni S636 · 07-Dec-2026 · S617_BUILD_SEQUENCE row 8, K4b-1 'the item page's "on the way"';
#  his 'ok' 06:11 IST on the mock-up https://claude.ai/artifact/5wCDoYjPCJ5qzYYxkrzizz) --------------------------------------------------
#  When setting book.pages names 'item', the item page's head row gains ONE box beside Marg stock / Expected stock / Needs a look:
#  "On order" -- read from the order book only (order_book.lines, states on_the_way + still_to_come, the item's key = the page's key).
#  The figure is what is still to come (packs ordered less packs come, in the page's own units); one line per order under it: the
#  dealer, the day ordered, what came and on which bill, the day it is due by. Nothing on order: a dash, "nothing on order". Expected
#  stock is NOT changed (goods on order have not arrived). Dropped, out-of-stock and arrived lines are not shown here. No door, no write.
#  Off ('item' not in book.pages), no book table, or any fault: the page exactly as before.
KIT_S1154 = "S1154_ITEM_ON_ORDER"
S1154_PAGE = "item"
_item_body_before_s1154 = _item_body
_S1154_NEEDS = re.compile(r'<div class="fig (?:flag|calm)"><div class="lab">Needs a look</div>')


def s1154_on(con):
    try:
        r = con.execute("SELECT value FROM setting WHERE key='book.pages'").fetchone()
        return bool(r) and S1154_PAGE in [p.strip().lower() for p in str(r[0] or "").split(",")]
    except sqlite3.Error:
        return False


def _s1154_day(iso):
    s = str(iso or "")[:10]
    return "%s-%s-%s" % (s[8:10], s[5:7], s[0:4]) if len(s) == 10 else ""


def s1154_lines(con, key):
    """The book's open lines for this item: [dict(units, dealer, text)], oldest order first. Raises when there is no book."""
    import order_book as OB                                   # noqa: PLC0415 -- beside this file
    if not OB._has(con, "order_book_line"):
        raise RuntimeError("no order_book_line table")
    out = []
    for x in OB.lines(con, states=("on_the_way", "still_to_come")):
        if str(x.get("item_key") or "") != str(key):
            continue
        size = max(1, int(x.get("pack_size") or 1))
        left = max(0.0, float(x.get("packs") or 0) - float(x.get("came_packs") or 0))
        dealer = (str(x.get("vendor") or "").split() or ["—"])[0]
        bits = [dealer, "ordered " + _s1154_day(x.get("day"))]
        if x.get("state") == "still_to_come" and float(x.get("came_packs") or 0) > 0:
            came = "%s of %s came" % (("%g" % float(x["came_packs"])), int(x.get("packs") or 0))
            bits.append(came + ((" on bill %s" % x["bill_no"]) if x.get("bill_no") else ""))
            due = "rest due by "
        else:
            due = "due by "
        if x.get("drop_day"):
            bits.append(due + _s1154_day(x.get("drop_day")))
        out.append(dict(units=left * size, dealer=dealer, text=" · ".join(b for b in bits if b)))
    return out


def s1154_box(con, it):
    U = it["unit"]
    L = s1154_lines(con, it["key"])
    if not L:
        return ('<div class="fig s1154"><div class="lab">On order</div><div class="val">—</div><div class="sub">nothing on order</div></div>')
    val = U.fmt(sum(l["units"] for l in L))
    sub = "<br>".join(esc(l["text"]) for l in L)
    return ('<div class="fig s1154"><div class="lab">On order</div><div class="val">%s</div><div class="sub">%s</div></div>' % (esc(val), sub))


def _item_body(con, sp, it, args):                            # noqa: F811 -- S1154: the On order box when 'item' is on
    html = _item_body_before_s1154(con, sp, it, args)
    try:
        if not s1154_on(con) or it.get("gone"):
            return html
        m = _S1154_NEEDS.search(html)
        if not m:
            return html
        return html[:m.start()] + s1154_box(con, it) + html[m.start():]
    except Exception as e:                                    # noqa: BLE001
        print("S1154 item page On order failed, the page as before: %r" % (e,), file=sys.stderr)
        return html
# ---- S1154 end ---------------------------------------------------------------------------------------------------------------------------


if __name__ == "__main__":
    # python3 item_ledger.py <finance.db> NAME [r]  -- the page's figures as text (read only), for the walk and the box
    con = sqlite3.connect("file:%s?mode=ro" % sys.argv[1], uri=True)
    sp = spine_con()
    rows = find(sp, sys.argv[2])
    print(json.dumps(rows[:5], ensure_ascii=False))
    if rows:
        k = rows[0]["key"]
        L = ledger(con, sp, k, (today() - dt.timedelta(days=LAST_DAYS - 1)).isoformat(), today().isoformat())
        print(json.dumps(dict(totals=L["totals"], days=len(L["days"])), default=str))

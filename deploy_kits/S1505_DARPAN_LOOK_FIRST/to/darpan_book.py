"""darpan_book.py -- S1127_DARPAN_TAB_BOOK (06-Dec-2026, Sanjeevni session 630; plan v2 step 4 K4b-1, page 'darpan'; S611_STEP4_PLAN_v2
rules 3, 8, 12; the owner's board v2.1 screen 1, his 12:05 changes).

Darpan's order tab ("आज का ऑर्डर") read from ONE place, when setting book.pages names 'darpan':
  * the day's cards exactly as reception will order them (order_sheet.entries -- the Marg sheet's lines, the add-ins, the carried lines);
  * on every line: the stock of record's figure (stock_of_record: Marg + purchased, Marg entry pending), the days it lasts at the
    item's own pace (order_rules.days_left -- THE one figure), what is on the way from the order book (order_book.open_units) and when
    it was last bought (the spine's purchase lines);
  * under each dealer the order book's lines still open from an earlier day -- "Ordered on dd-mm-yyyy -- not yet received" -- a reminder
    only, never added to a quantity; the one tap is "Out of stock" (order_flow.act do=oos, the door his own page uses);
  * "+ दवा जोड़ो": three letters -> the hits with stock and days -> one tap adds it under the dealer that last supplied it (S778's
    add-in door, order_s778_again kind 'darpan', as S1033 does); a medicine already on a card keeps its one line.
Writes only through doors that exist: the card line's quantity / removal (s454_line_edit, as porders_s454's door), the add-in row,
order_flow's out-of-stock. Darpan's OK stays order_d1053's own final. Nothing here computes an order line's state: the book does.
Off ('darpan' not in book.pages) or any fault: the tab exactly as before this kit.
"""
import datetime as dt
import json
import math
import os
import re
import sqlite3
import sys
import threading
import time

KIT = "S1127_DARPAN_TAB_BOOK"
VERSION = "1.2"   # S1129_DARPAN_ONE_READER: today's sent lines from the book (tab()['sent']); S1475: the OK's own day
PAGE = "darpan"
WD = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
_CACHE = {"day": None, "val": None, "at": 0.0, "mark": None, "bad": False}   # S1494: the last reading of the pace and the purchases
_LOCK = threading.Lock()
_BUSY = {"on": False}
KEEP_S = 120                                                   # a reading this old is made again (as before)
ASK_S = 3600                                                   # older than this it is shown at once only if nothing it was made from has changed
BEHIND_AFTER_S = 1.5                                           # the visitor's own page goes out first


def log(where, e):
    print("S1127 %s: %r" % (where, e), file=sys.stderr)


def _os():
    import order_sheet                                         # noqa: PLC0415 -- beside this file
    return order_sheet


def _or():
    import order_rules                                         # noqa: PLC0415
    return order_rules


def _d53():
    import order_d1053                                         # noqa: PLC0415
    return order_d1053


def _ob():
    import order_book                                          # noqa: PLC0415
    return order_book


def _has(con, t):
    return bool(con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (t,)).fetchone())


def on(con):
    try:
        r = con.execute("SELECT value FROM setting WHERE key='book.pages'").fetchone()
        return bool(r) and PAGE in [p.strip().lower() for p in str(r[0] or "").split(",")]
    except sqlite3.Error:
        return False


def norm(s):
    return re.sub(r"[^A-Z0-9]", "", str(s or "").upper())


def dmy(iso):
    s = str(iso or "")[:10]
    return "%s-%s-%s" % (s[8:10], s[5:7], s[0:4]) if re.fullmatch(r"\d{4}-\d{2}-\d{2}", s) else s


def day_text(d):
    """'Sun 06-12-2026' -- the weekday in English everywhere (his 01-Dec rule)."""
    return "%s %s" % (WD[d.weekday()], d.strftime("%d-%m-%Y"))


def packs_text(units, pack):
    """Units as the shop says them: '30 strip' for a strip item (whole strips; '3:4' when not whole), '6 pc' otherwise."""
    try:
        u = float(units)
    except (TypeError, ValueError):
        return ""
    p = max(1, int(pack or 1))
    if p > 1:
        whole, rest = divmod(int(round(u)), p)
        return ("%d strip" % whole) if rest == 0 else ("%d:%d strip" % (whole, rest))
    return "%d pc" % int(round(u))


def shelf_text(units, pack):
    try:
        v = int(round(float(units)))
    except (TypeError, ValueError):
        return ""
    p = max(1, int(pack or 1))
    if v < 0:
        return "%d" % v
    return ("%d:%d" % (v // p, v % p)) if p > 1 else "%d" % v


# ------------------------------------------------------------------ S1374 (15-Dec-2026): the pace and the purchases alone
def s1374_inputs(con, today):
    """(as_on, snap, pace, purch, None, None) -- the order engine's own pace and purchase reads (order_rules, the same functions on the same
    rows), without the shelf figure of every medicine: this page reads only the pace and the purchases, and neither looks at a stock figure
    (the shelf step replaces qty alone). That step was four fifths of the first opening of the order tab. Not on levels, or any fault: the
    engine's whole read, as before."""
    OR = _or()
    try:
        off = any(os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), "_off", f)) for f in ("ALL_OFF", "S1374_OFF"))
        opts = None if off else OR._s644_opts(con)
        if opts:
            sp = OR._s470_spine()
            sw = OR._s593_sw().Spine()
            try:
                ctx = OR._s593_sf()._ctx(con, sw, None)
                as_on, snap, _missing = OR._s470_snap(con, OR._pa(), sw, ctx, today)
                pace = OR._s470_pace(sp, snap, today, OR._s470_days(con, "order.pace_days"), opts)
                purch = OR._s470_purch(OR._pa(), sp, snap, today, OR._s470_days(con, "order.lot_history_days"))
                return as_on, snap, pace, purch, None, None
            finally:
                for h in (sp, sw):
                    try:
                        h.con.close()
                    except Exception:                          # noqa: BLE001
                        pass
    except Exception as e:                                     # noqa: BLE001
        log("S1374 inputs", e)
    return OR._s470_inputs(con, today)


# ------------------------------------------------------------------ S1494: the last reading at once, made again behind
_READS = ("order_scan_tie", "preturn", "preturn_line", "purchase_bill", "purchase_export", "purchase_order", "purchase_order_line", "purchase_line",
          "s923_scan_word", "marg_item_rename", "setting", "stock_snapshot")


def _s1494_mark(con):
    """What the reading is made from, as one short mark (work_seen); None when it cannot be taken."""
    try:
        import work_seen as _W                                 # noqa: PLC0415 -- beside this file
        return _W.finance(con, _READS) + _W.spine(os.environ.get("SPINE_DB") or os.path.join(_or().SPINE_DIR, "spine.db"))
    except Exception as e:                                     # noqa: BLE001
        log("S1494 mark", e)
        return None


def _s1494_make(con, today):
    """The reading made now and kept -- never over a newer one."""
    t0, mark = time.monotonic(), _s1494_mark(con)              # the mark first: a change while it is being made is seen next time
    val = s1374_inputs(con, today)
    with _LOCK:
        if _CACHE["val"] is None or _CACHE["day"] != today.isoformat() or t0 >= _CACHE["at"]:
            _CACHE.update(day=today.isoformat(), val=val, at=t0, mark=mark, bad=False)
    return val


def _s1494_behind(con, today):
    """One thread at a time, on its own connection, after the visitor's page has gone. If it fails, the next visitor waits, as before."""
    with _LOCK:
        if _BUSY["on"]:
            return
        _BUSY["on"] = True
    try:
        db = con.execute("PRAGMA database_list").fetchone()[2]
        rf = con.row_factory
        if not db:
            raise RuntimeError("no database file")

        def work():
            try:
                time.sleep(BEHIND_AFTER_S)
                c = sqlite3.connect(db, timeout=30)
                try:
                    c.row_factory = rf
                    _s1494_make(c, today)
                finally:
                    c.close()
            except Exception as e:                             # noqa: BLE001
                log("S1494 behind", e)
                _CACHE["bad"] = True
            finally:
                _BUSY["on"] = False
        threading.Thread(target=work, name="s1494_reading", daemon=True).start()
    except Exception as e:                                     # noqa: BLE001
        log("S1494 thread", e)
        _CACHE["bad"] = True
        _BUSY["on"] = False


def inputs(con, today, wait=False):
    """The pace and the purchases for the tab: today's last reading at once, made again behind when it is over two minutes old. The visitor
    waits only when there is none of today, when the last try behind failed, when it is over an hour old and something in it has changed --
    and always (wait=True) at the search and the add, whose quantity and dealer are written."""
    with _LOCK:
        c = dict(_CACHE)
    age = time.monotonic() - c["at"]
    if c["val"] is None or c["day"] != today.isoformat():
        return _s1494_make(con, today)
    if age < KEEP_S:
        return c["val"]
    if wait or c["bad"]:
        return _s1494_make(con, today)
    if age > ASK_S and (c["mark"] is None or _s1494_mark(con) != c["mark"]):
        return _s1494_make(con, today)
    _s1494_behind(con, today)
    return c["val"]


# ------------------------------------------------------------------ the facts on a line, read once per answer
class Facts:
    """The stock of record, the pace, the order book's open lines and the spine's last purchase -- each read once, each fail-soft."""

    def __init__(self, con, today, wait=False):
        self.con, self.today = con, today
        self.rec, self.rec_form = {}, {}
        self.sp = None
        self.pace, self.purch = {}, {}
        self.coming = {}
        try:
            for item, k20, pack, mu, wu, forms in con.execute("SELECT item, k20, pack, marg_units, waiting_units, forms_json FROM stock_of_record"):
                e = self.rec.setdefault(k20, dict(units=0.0, pack=int(pack or 1), item=item))
                e["units"] += float(mu or 0) + float(wu or 0)
                self.rec_form[norm(item)] = k20
                try:
                    for f in json.loads(forms or "[]"):
                        self.rec_form.setdefault(norm(f), k20)
                except (TypeError, ValueError):
                    pass
        except sqlite3.Error as e:
            log("record", e)
        try:
            self.sp = _or()._s470_spine()
        except Exception as e:                                 # noqa: BLE001 -- no spine: no last purchase, the rest stands
            log("spine", e)
            self.sp = None
        try:
            _as_on, _snap, pace, purch, _t, _o = inputs(con, today, wait)
            self.pace, self.purch = pace or {}, purch or {}
        except Exception as e:                                 # noqa: BLE001 -- no pace: no days
            log("pace", e)
        try:
            self.coming = _ob().open_units(con)
        except Exception as e:                                 # noqa: BLE001
            log("book", e)

    def close(self):
        try:
            if self.sp is not None:
                self.sp.con.close()
        except Exception:                                      # noqa: BLE001
            pass

    def key(self, item):
        k = self.rec_form.get(norm(item))
        if k:
            return k
        if self.sp is not None:
            try:
                return self.sp.key(item)
            except Exception:                                  # noqa: BLE001
                return None
        return None

    def of(self, item, pack=None):
        """dict(stock, days, coming, coming_day, last, last_day, no_sale, pack) for one item -- missing parts left empty."""
        k = self.key(item)
        r = self.rec.get(k) if k else None
        p = int((r or {}).get("pack") or pack or 1)
        out = dict(stock="", days=None, no_sale=False, coming="", coming_day="", last="", last_day="", pack=p, units=None)
        if r is not None:
            out["units"] = r["units"]
            out["stock"] = shelf_text(r["units"], p)
        pk = _or()._pa().norm(item)
        pc = self.pace.get(pk)
        if pc is not None and r is not None:
            pd = pc.get("rate_per_day")
            if pd is not None and float(pd) <= 0:
                out["no_sale"] = True
            else:
                out["days"] = _or().days_left(r["units"], pd)
        c = self.coming.get(_ob().inorm(item))
        if c and c.get("units"):
            out["coming"] = packs_text(c["units"], p)
            out["coming_day"] = dmy(c.get("sent"))
        if self.sp is not None:
            try:
                last = [l for l in self.sp.purchase_lines(item) if l["direction"] == "PURCHASE" and float(l["qty"] or 0) > 0]
                if last:
                    l = last[-1]
                    out["last"] = ("%d strip" % int(float(l["qty"]))) if p > 1 else ("%d pc" % int(float(l["qty"])))
                    out["last_day"] = dmy(l["date"])
            except Exception as e:                             # noqa: BLE001
                log("last", e)
        return out

    def dealer(self, item):
        """(supplier_norm, printed name) of the dealer that last supplied the item -- ('', '') when none."""
        e = self.purch.get(_or()._pa().norm(item)) or {}
        return (e.get("vendor") or "", e.get("vendor_disp") or e.get("vendor") or "")

    def lot(self, item, pack):
        """The quantity an added line starts with, in packs: the usual lot rounded up to a pack, else 10 strips / 1 piece."""
        e = self.purch.get(_or()._pa().norm(item)) or {}
        p = max(1, int(pack or 1))
        if e.get("lot"):
            return max(1, int(math.ceil(float(e["lot"]) / p)))
        return 10 if p > 1 else 1


# ------------------------------------------------------------------ the tab
def _locked(con):
    """(True, words) once Darpan's OK is made for the sheet of now -- the list does not change after the OK."""
    D = _d53()
    try:
        key, _ns = D.sheet_now(con)
        fr = D.final_row(con, key)
        if fr:
            return True, fr
    except Exception as e:                                     # noqa: BLE001
        log("locked", e)
    return False, None


def _ok_day(fr):
    """S1475 (18-Dec-2026, S718): the day the OK was made, in words. The lock goes by the newest sheet, so an OK can be days old."""
    try:
        return day_text(dt.date.fromisoformat(str(fr["at"])[:10])) if fr else ""
    except (TypeError, ValueError, KeyError):
        return ""


def _raised(con):
    """{(sn, src, ref, item): qid} -- reception's 'dealer ke paas nahi' on a card line, not yet answered."""
    D = _d53()
    try:
        key, _ns = D.sheet_now(con)
        return {(r["sn"], r["src"], str(r["ref"]), r["item"]): int(r["id"]) for r in D._raises(con, key) if r["kind"] == "card"}
    except Exception as e:                                     # noqa: BLE001
        log("raised", e)
        return {}


def _again_kinds(con):
    if not _has(con, "order_s778_again"):
        return {}
    return {str(r[0]): str(r[1]) for r in con.execute("SELECT id, kind FROM order_s778_again WHERE cleared_at IS NULL")}


def _pending(con, today, sent_today=False):
    """{sn: [line]} of the book's open lines ordered before today (rule 3's section); sent_today=True: those ordered today (S1129)."""
    out = {}
    try:
        OB = _ob()
        for l in OB.lines(con, OB.OPEN):
            if (str(l["day"] or "")[:10] == today.isoformat()) != bool(sent_today):
                continue
            ps = int(l["pack_size"] or 1)
            left = max(0.0, float(l["packs"] or 0) - float(l["came_packs"] or 0))
            d0 = dt.date.fromisoformat(str(l["day"])[:10])
            out.setdefault(str(l["sn"] or ""), []).append(dict(
                oid=int(l["order_id"]), lid=int(l["line_id"]), item=l["item"], vendor=l["vendor"], day=dmy(l["day"]),
                qty=packs_text(left * ps, ps), age=(today - d0).days, state=l["state"]))
    except Exception as e:                                     # noqa: BLE001
        log("pending", e)
    return out


def tab(con, me="staff"):
    """What the tab draws when 'darpan' is on: the day, the cards with every line's facts, the pending per dealer, the lock."""
    OS = _os()
    today = OS.today()
    F = Facts(con, today)
    try:
        cards = OS.entries(con)
        locked, fr = _locked(con)
        raised = _raised(con)
        kinds = _again_kinds(con)
        pend = _pending(con, today)
        dealers, seen = [], set()
        for e in cards:
            sn = e["sn"]
            seen.add(sn)
            lines = []
            for l in e["lines"]:
                ps = int(l.get("pack_size") or 1)
                f = F.of(l["item"], ps)
                src = str(l.get("src") or "")
                lines.append(dict(src=src, ref=str(l.get("ref") or ""), item=l["item"], packing=l.get("packing") or "",
                                  qty=int(l.get("qty") or 0), qty_text=_d53().dev(OS.qty_of(l, False, con=con)),
                                  sheet=(src == "sheet"), added=(src == "s778" and kinds.get(str(l.get("ref"))) == "darpan"),
                                  carried=(src in ("carry",) or (src == "s778" and kinds.get(str(l.get("ref"))) in ("late", "carry", "old"))),
                                  qid=raised.get((sn, src, str(l.get("ref") or ""), l["item"])),
                                  stock=f["stock"], days=f["days"], no_sale=f["no_sale"], coming=f["coming"], coming_day=f["coming_day"],
                                  last=f["last"], last_day=f["last_day"]))
            dealers.append(dict(sn=sn, vendor=e["vendor"], short=_d53().short(e["vendor"]), state=e.get("state") or "pending",
                                open=(not e.get("draft") and (e.get("state") or "pending") == "pending"), lines=lines,
                                pending=pend.get(sn, [])))
        others = [dict(sn=sn, vendor=ls[0]["vendor"], short=_d53().short(ls[0]["vendor"]), state="", open=False, lines=[], pending=ls)
                  for sn, ls in sorted(pend.items(), key=lambda x: x[1][0]["vendor"]) if sn not in seen]
        sent = [dict(sn=sn, short=_d53().short(ls[0]["vendor"]), lines=ls) for sn, ls in sorted(_pending(con, today, True).items(), key=lambda x: x[1][0]["vendor"])]
        return dict(on=True, kit=KIT, day=today.isoformat(), sent=sent, day_text=day_text(today), locked=locked,
                    ok_day=_ok_day(fr), ok_today=bool(fr and str(fr["at"] or "")[:10] == today.isoformat()),   # S1475
                    ok_at=(_d53().hm(fr["at"]) if fr else ""), ok_by=(_d53().who_name(fr["by"]) if fr else ""),
                    can=bool(me == "staff" and not locked), dealers=dealers, others=others,
                    n_lines=sum(len(d["lines"]) for d in dealers), n_pending=sum(len(d["pending"]) for d in dealers + others))
    finally:
        F.close()


def find(con, q):
    """'+ दवा जोड़ो': hits for three letters -- each with its stock, days, what is on the way, the dealer picked by itself, the start qty."""
    q = str(q or "").strip()
    if len(q) < 3:
        return dict(ok=True, q=q, hits=[], chips=[])
    OS = _os()
    today = OS.today()
    F = Facts(con, today, wait=True)
    try:
        hits = []
        for h in _or().item_names(con, q):
            ps = max(1, _or()._s470_pack(h.get("packing")) or 1)
            f = F.of(h["item"], ps)
            sn, disp = F.dealer(h["item"])
            n = F.lot(h["item"], f["pack"])
            hits.append(dict(item=h["item"], packing=h.get("packing") or "", stock=f["stock"], days=f["days"], no_sale=f["no_sale"],
                             coming=f["coming"], coming_day=f["coming_day"], last=f["last"], last_day=f["last_day"],
                             sn=sn, dealer=_d53().short(disp) if disp else "", qty=n, qty_text=packs_text(n * f["pack"], f["pack"])))
        return dict(ok=True, q=q, hits=hits, chips=_chips(con))
    finally:
        F.close()


def _chips(con):
    """The dealers Darpan may tap when a medicine has no last supplier: today's cards first, then the dealers with a rule."""
    out, seen = [], set()
    try:
        for e in _os().entries(con):
            if e["sn"] not in seen:
                seen.add(e["sn"])
                out.append(dict(sn=e["sn"], short=_d53().short(e["vendor"])))
        for sn, sup in con.execute("SELECT supplier_norm, supplier FROM order_supplier_rule WHERE COALESCE(paused,0)=0 ORDER BY supplier_norm").fetchall():
            if sn not in seen and sn != _or()._ortho_norm(con):
                seen.add(sn)
                out.append(dict(sn=sn, short=_d53().short(sup or sn)))
    except Exception as e:                                     # noqa: BLE001
        log("chips", e)
    return out


# ------------------------------------------------------------------ the doors (each returns (dict, status))
def _err(code, msg, st=409):
    return dict(ok=False, error=code, message=msg), st


def _card_line(con, b):
    sn, src, ref, item = (str(b.get(k) or "") for k in ("sn", "src", "ref", "item"))
    for e in _os().entries(con):
        if e["sn"] != sn:
            continue
        for l in e["lines"]:
            if str(l.get("src")) == src and str(l.get("ref")) == ref and l["item"] == item:
                return e, l
    return None, None


def _step(l):
    q = int(l.get("qty") or 0)
    if int(l.get("pack_size") or 1) > 1 and l.get("strip", 1):
        return 10 if q >= 20 else (5 if q >= 10 else 1)
    return 1


def act(con, who, b):
    """POST {do: qty (delta) | remove | add | oos, ...} -- Darpan's taps. Staff only; never after his OK."""
    if not isinstance(b, dict):
        return _err("bad_request", "?", 400)
    do = str(b.get("do") or "")
    OS, OR = _os(), _or()
    if OR._frozen(con):
        return _err("frozen", "दवा का ऑर्डर अभी बंद है", 423)
    if do == "oos":
        try:
            oid, lid = int(b.get("oid")), int(b.get("lid"))
        except (TypeError, ValueError):
            return _err("bad_request", "?", 400)
        import order_flow                                      # noqa: PLC0415 -- the door his own page uses
        body, code = order_flow.act(con, who, dict(do="oos", oid=oid, lid=lid))
        if code == 200:
            OS.audit(con, who, "s1127_oos", "%d:%d" % (oid, lid), dict(kit=KIT))
            con.commit()
            _d53().clear_cache()
        return body, code
    locked, _fr = _locked(con)
    if locked:
        return _err("locked", "OK हो चुका है — सूची अब नहीं बदलती")
    if do in ("qty", "remove"):
        e, l = _card_line(con, b)
        if not l:
            return _err("gone", "यह लाइन अब ऑर्डर में नहीं है")
        if e.get("draft") or (e.get("state") or "pending") != "pending":
            return _err("has_draft", "इस डीलर का ऑर्डर जा चुका है")
        src, ref, item, t = str(l["src"]), str(l["ref"]), l["item"], OS.now_iso()
        if do == "qty":
            try:
                d = int(b.get("delta") or 0)
            except (TypeError, ValueError):
                d = 0
            st = _step(l)
            q = max(1, int(l["qty"]) + (st if d > 0 else -st if d < 0 else 0))
            con.execute("INSERT INTO s454_line_edit (src, ref, item, qty, removed, by, at) VALUES (?,?,?,?,0,?,?) ON CONFLICT(src, ref, item) DO UPDATE SET "
                        "qty=excluded.qty, by=excluded.by, at=excluded.at", (src, ref, item, q, who, t))
            OS.audit(con, who, "s1127_qty", ref, dict(src=src, item=item, before=int(l["qty"]), after=q, kit=KIT))
            con.commit()
            _d53().clear_cache()
            return dict(ok=True, item=item, qty=q), 200
        qid = _raised(con).get((e["sn"], src, ref, item))
        if qid:                                                # reception raised it: D1053's own answer removes it
            return _d53().decide(con, who, dict(qid=qid, act="remove"))
        if src == "sheet":
            r = con.execute("SELECT reorder_day FROM order_sheet_line WHERE id=?", (int(ref),)).fetchone()
            if r and r[0]:                                     # an old line put back: back among the old, as porders_s454's door
                con.execute("UPDATE order_sheet_line SET state='old', reorder_day=NULL, updated_at=? WHERE id=?", (t, int(ref)))
                OS.audit(con, who, "s454_reorder_undone", ref, dict(item=item, kit=KIT))
                con.commit()
                _d53().clear_cache()
                return dict(ok=True, item=item, removed=True), 200
        con.execute("INSERT INTO s454_line_edit (src, ref, item, qty, removed, by, at, reason) VALUES (?,?,?,?,1,?,?,?) ON CONFLICT(src, ref, item) DO UPDATE SET "
                    "removed=1, by=excluded.by, at=excluded.at, reason=excluded.reason", (src, ref, item, None, who, t, "not_now"))
        if src == "carry":
            con.execute("UPDATE order_carry SET dropped_at=?, dropped_by=? WHERE id=? AND done_at IS NULL AND dropped_at IS NULL", (t, who, int(ref)))
        OS.audit(con, who, "s1127_removed", ref, dict(src=src, item=item, kit=KIT))
        con.commit()
        _d53().clear_cache()
        return dict(ok=True, item=item, removed=True), 200
    if do == "add":
        item = str(b.get("item") or "").strip()
        hit = next((h for h in OR.item_names(con, item) if h["item"] == item), None)
        if not hit:
            return _err("unknown_item", "यह नाम मार्ग की सूची में नहीं मिला", 404)
        cards = OS.entries(con)
        if any(norm(l["item"]) == norm(item) for e in cards for l in e["lines"]):
            return _err("already", "यह दवा आज के ऑर्डर में पहले से है")
        today = OS.today()
        F = Facts(con, today, wait=True)
        try:
            sn, disp = F.dealer(item)
            if not sn:
                sn = str(b.get("sn") or "").strip()
                chip = next((c for c in _chips(con) if c["sn"] == sn), None)
                if not chip:
                    return _err("need_dealer", "डीलर चुनिए")
                r = con.execute("SELECT supplier FROM order_supplier_rule WHERE supplier_norm=?", (sn,)).fetchone()
                disp = next((e["vendor"] for e in cards if e["sn"] == sn), None) or (r[0] if r and r[0] else sn)
            if int(OR.rule_for(con, sn).get("paused") or 0):
                return _err("paused", "इस डीलर का ऑर्डर अभी रुका हुआ है")
            e = next((x for x in cards if x["sn"] == sn), None)
            if e is not None and (e.get("draft") or (e.get("state") or "pending") != "pending"):
                return _err("has_draft", "इस डीलर का ऑर्डर जा चुका है")
            ps = max(1, OR._s470_pack(hit.get("packing")) or 1)
            f = F.of(item, ps)
            n = F.lot(item, f["pack"])
            rate = int((F.purch.get(OR._pa().norm(item)) or {}).get("rate_p") or 0)
        finally:
            F.close()
        _d53()._s7().ensure(con)
        ref = "%s:%s" % (today.isoformat(), norm(item))
        if con.execute("SELECT 1 FROM order_s778_again WHERE kind='darpan' AND ref=? AND cleared_at IS NULL AND done_at IS NULL", (ref,)).fetchone():
            return _err("already", "यह दवा आज के ऑर्डर में पहले से है")
        cur = con.execute("INSERT INTO order_s778_again (supplier_norm, vendor, item, qty, pack_size, packing, rate_p, kind, ref, src_day, from_sn, at, by) "
                          "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                          (sn, disp, item, n, f["pack"], hit.get("packing") or "", rate, "darpan", ref, today.isoformat(), sn, OS.now_iso(), who))
        OS.audit(con, who, "s1127_add", cur.lastrowid, dict(item=item, sn=sn, qty=n, kit=KIT))
        con.commit()
        _d53().clear_cache()
        return dict(ok=True, item=item, sn=sn, dealer=_d53().short(disp), qty=n), 200
    return _err("bad_do", "?", 400)


# ---- S1505_DARPAN_LOOK_FIRST (20-Dec-2026, Sanjeevni S742): a quantity change or a removal of a sheet line through this door is also the
#  answer of that line on the look list (look_first.record), whichever box Darpan tapped it in. Any fault: the door's answer as before.
_s1505_act_before = act


def act(con, who, b):                                          # noqa: F811 -- S1505
    body, code = _s1505_act_before(con, who, b)
    try:
        if code == 200 and isinstance(b, dict) and str(b.get("src") or "") == "sheet" and str(b.get("do") or "") in ("qty", "remove") \
                and str(b.get("ref") or "").isdigit():
            import look_first as _LF                           # noqa: PLC0415
            if _LF.on(con):
                q = (body or {}).get("qty") if b.get("do") == "qty" else None
                if _LF.record(con, who, int(b["ref"]), "qty" if b.get("do") == "qty" else "remove", q):
                    con.commit()
    except Exception as e:                                     # noqa: BLE001
        log("S1505 record", e)
        try:
            con.rollback()
        except Exception:                                      # noqa: BLE001
            pass
    return body, code
# ---- S1505 end ----------------------------------------------------------------------------------------------------------------------------

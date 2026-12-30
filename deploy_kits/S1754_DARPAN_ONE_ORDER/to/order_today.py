#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# =============================================================================
#  order_today.py  ·  v2.0  ·  kit S1705_OWNER_ORDER_CLEAN  ·  Sanjeevni session 811  ·  29-Dec-2026  (plan v2.1 step 5, file 2; D1735)
#  WRITTEN ONCE from c50b2390 (S1005 · S1010 · S1027 · S1033 · S1081 · S1084): every layer folded into one definition, no patch chain.
#
#  THE SYSTEM'S MEDICINE ORDER OF THE DAY -- the one reader and the one set of edits behind two screens:
#    * Darpan: a section of his "आज का ऑर्डर" tab (darpan_kal: payload(con, "darpan"), act(con, "darpan", ...), sheet_html(con, "darpan")).
#    * the owner: his section on the Purchase orders page -- its page and doors are order_owner.py (S1705); init() and OWNER_HTML here
#      hand over to it, so order_flow and purchase_return keep calling this file as before.
#  Every edit goes through S997's audited doors in order_rules (s997_set_qty / s997_remove / s997_tick / s997_add), never a direct write of
#  order_proposal.lines. On a day with the system's list and no Marg sheet (order_road.mode 'system') "final" IS the OK (order_road.ok);
#  after it the list shows the rows it sent; the owner may take it back while nothing is ordered (S1027). A closed day has no list (S1033).
#  Darpan's ✕ on a dealer's last medicine takes that dealer off today (S1081). The owner's final on a Marg-sheet day is Darpan's OK (S1084).
#  Pushes: the cron's tick (python3 order_today.py tick, # S1005_ORDER_PUSH) -- each person in their own words, to their own page (S1027),
#  after judging today's Marg sheets and opening old holds (S1033).
#  Switch: sysorder.on (1). 0 = nothing drawn and every door answers 409 off (his section shows a read-only preview: order_owner).
#  Fail-soft: any fault here leaves his page and Darpan's tab as they were (the callers wrap every call).
#  No phone number, no patient detail is read or printed here.
# =============================================================================
import datetime as dt
import json
import os
import sqlite3
import sys

KIT = "S1010_SYSORDER_FIRST"
VERSION = "1.1"
HERE = os.path.dirname(os.path.abspath(__file__))
DB_DEFAULT = os.environ.get("FINANCE_DB", os.path.join(HERE, "finance.db"))
OWNER_URL = "/finance/porders#today"

DDL = (
    "CREATE TABLE IF NOT EXISTS order_sysfinal (day TEXT PRIMARY KEY, by TEXT NOT NULL, at TEXT NOT NULL, source TEXT, n_lines INTEGER,"
    " n_suppliers INTEGER, snapshot TEXT NOT NULL)",
    "CREATE TABLE IF NOT EXISTS order_sysorder_push (day TEXT NOT NULL, kind TEXT NOT NULL, at TEXT NOT NULL, sent INTEGER, failed INTEGER,"
    " body TEXT, PRIMARY KEY (day, kind))",
    "CREATE TABLE IF NOT EXISTS order_sysorder_act (id INTEGER PRIMARY KEY, day TEXT NOT NULL, supplier_norm TEXT NOT NULL, action TEXT NOT NULL,"
    " who TEXT, at TEXT NOT NULL, note TEXT)",
)
DEFAULTS = (
    ("sysorder.on", "1", "S1005: the system's medicine order on his Purchase orders page and Darpan's tab (1) -- 0 = not drawn, doors closed"),
    ("sysorder.push", "1", "S1005: the pushes (ready / not final at the remind time / final by Darpan) on = 1"),
    ("sysorder.push_to", "manoj", "S1005: who gets the system-order pushes (logins, comma separated)"),
    ("sysorder.owner_logins", "manoj", "S1005: the logins shown as 'you' on his screen and 'डॉक्टर साहब' on Darpan's"),
    ("sysorder.ready_at", "09:00", "S1005: the 'list is ready' push, not before this time"),
    ("sysorder.remind_at", "11:00", "S1005: the 'not final yet' push at this time"),
    ("sysorder.stale_gap_sec", "60", "S1005 (F-1804): a row prepared this many seconds or more before the day's re-make is 'not on the newest list'"),
    ("sysorder.darpan_logins", "darpan", "S1005: the logins that work the list on Darpan's tab (comma separated)"),
)
MSG_HI = {"last_line": "इस सप्लायर की आख़िरी दवा नहीं हट सकती।", "final": "सूची पक्की हो चुकी है।",
          "busy": "अभी सूची लिखी जा रही है — थोड़ी देर में फिर दबाइए।", "no_change": "कुछ नहीं बदला।",
          "changed": "सूची अभी बदली — फिर से देखिए।", "no_row": "आज इस सप्लायर की सूची नहीं है।", "off": "यह अभी बंद है।",
          "frozen": "दवा का ऑर्डर अभी बंद है।", "not_open": "आज की सूची अभी नहीं खुली।", "unknown_item": "यह नाम मार्ग की सूची में नहीं मिला।",
          "need_supplier": "इस दवा का सप्लायर पता नहीं — डॉक्टर साहब से कहिए।", "nothing": "आज कोई सूची नहीं।", "bad": "समझ नहीं आया।",
          "unavailable": "अभी नहीं हुआ — थोड़ी देर में फिर।", "held": "यह सूची रुकी हुई है — इसमें बदलाव नहीं।",
          "not_permitted": "यह सूची आपके नाम पर नहीं है।"}
MSG_HI.update({"pending": "पहले ऊपर के फ़ैसले।", "sheet_today": "आज Marg की सूची आ गई — उसी से पक्का कीजिए।",
               "rules_pending": "डॉक्टर साहब के नियम अभी बाकी हैं।", "already": "ऑर्डर OK हो चुका है।"})
S1027_PUSH_DARPAN_URL = "/finance/darpan/kal#order"
KIT_FILE = "S1705_OWNER_ORDER_CLEAN"                              # this file's own kit; KIT / VERSION above are the payload's


# ------------------------------------------------------------------ small helpers
def _or():
    import order_rules                                           # noqa: PLC0415 -- beside this file
    return order_rules


def now_iso():
    return dt.datetime.now().replace(microsecond=0).isoformat()


def _js(s, d=None):
    try:
        v = json.loads(s) if isinstance(s, str) else s
    except (TypeError, ValueError):
        return d if d is not None else []
    return v if v is not None else (d if d is not None else [])


def _hm(iso):
    s = str(iso or "")
    return s[11:16] if len(s) >= 16 else ""


def _ddmm(iso):
    s = str(iso or "")[:10]
    return "%s-%s" % (s[8:10], s[5:7]) if len(s) == 10 else s


def _has(con, t):
    return bool(con.execute("SELECT 1 FROM sqlite_master WHERE type IN ('table','view') AND name=?", (t,)).fetchone())


def setting(con, key):
    d = dict((k, v) for k, v, _n in DEFAULTS).get(key, "")
    try:
        r = con.execute("SELECT value FROM setting WHERE key=?", (key,)).fetchone()
    except sqlite3.Error:
        r = None
    return str(r[0]).strip() if r and r[0] not in (None, "") else d


def ensure(con):
    """The three tables and the settings. DDL needs no transaction; the settings are written (and committed) only when missing."""
    for d in DDL:
        con.execute(d)
    con.execute("CREATE TABLE IF NOT EXISTS setting (key TEXT PRIMARY KEY, value TEXT, note TEXT)")
    have = {r[0] for r in con.execute("SELECT key FROM setting WHERE key LIKE 'sysorder.%'")}
    if any(k not in have for k, _v, _n in DEFAULTS):
        for k, v, n in DEFAULTS:
            con.execute("INSERT OR IGNORE INTO setting (key, value, note) VALUES (?,?,?)", (k, v, n))
        con.commit()


def on(con):
    try:
        OR = _or()
        return setting(con, "sysorder.on") == "1" and bool(OR._s997_on(con)) and bool(OR._s997_ready(con))
    except Exception:                                            # noqa: BLE001
        return False


def _owners(con):
    return {x.strip().lower() for x in setting(con, "sysorder.owner_logins").split(",") if x.strip()}


def who_kind(con, who):
    w = str(who or "").strip().lower()
    if w in _owners(con):
        return "owner"
    if w and w in {x.strip().lower() for x in setting(con, "sysorder.darpan_logins").split(",") if x.strip()}:
        return "darpan"
    return w or "staff"


def who_label(con, who, viewer):
    k = who_kind(con, who)
    if viewer == "darpan":
        return {"owner": "डॉक्टर साहब", "darpan": "आप"}.get(k, str(who or "").capitalize())
    return {"owner": "you", "darpan": "Darpan"}.get(k, str(who or "").capitalize())


def _unit(l):
    return "strip" if str(l.get("unit") or "").startswith("strip") else "unit"


def _shelf(l):
    """Marg's way: strips:tabs for a strip item (236 of 1*10 -> '23:6'), the plain count otherwise; '' when not known (as darpan_kal)."""
    try:
        oh = int(round(float(l.get("on_hand"))))
    except (TypeError, ValueError):
        return ""
    ps = int(l.get("pack_size") or 1)
    if _unit(l) == "strip" and ps > 1:
        return "%d:%d" % (oh // ps, oh % ps) if oh >= 0 else str(oh)
    return str(oh)


def _step(l, up):
    """− / + as Darpan's tab has always stepped: 10 strips at 20 or more, else 5; 1 for a unit item; never below one step."""
    q = int(l.get("qty") or 0)
    if _unit(l) != "strip":
        return max(1, q + (1 if up else -1))
    step = 10 if q >= 20 else 5
    return max(5, q + (step if up else -step))


def _final(con, day):
    r = con.execute("SELECT day, by, at, source, n_lines, n_suppliers, snapshot FROM order_sysfinal WHERE day=?", (day,)).fetchone()
    if not r:
        return None
    return dict(day=r[0], by=r[1], at=r[2], source=r[3], n_lines=r[4], n_suppliers=r[5], snapshot=_js(r[6]))


def _notice(con, day, slot):
    try:
        r = con.execute("SELECT text, at FROM order_notice WHERE day=? AND slot=?", (day, slot)).fetchone()
    except sqlite3.Error:
        r = None
    return (r[0], r[1]) if r else (None, None)

def _road():
    import order_road                                            # noqa: PLC0415 -- beside this file
    return order_road


def _sheetcheck():
    import order_sheetcheck                                      # noqa: PLC0415 -- beside this file
    return order_sheetcheck

# ------------------------------------------------------------------ the shelf line: Marg up to + scanned bills not yet in Marg
def shelf_line(con, OR, day):
    upto = None
    try:
        sp = OR._s470_spine()
        try:
            upto = sp.purchases_upto()
        finally:
            sp.con.close()
    except Exception:                                            # noqa: BLE001 -- no spine: the line says less, never a stand-in
        upto = None
    txt, _at = _notice(con, day, "made_through")
    sales = (_js(txt, {}) if txt else {}).get("sales_through") if txt else None
    bills = []
    if upto and _has(con, "order_scan_tie") and _has(con, "purchase_order_line"):
        try:
            seen = set()
            for vendor, scan_at in con.execute(
                    "SELECT o.vendor, MAX(t.scan_at) FROM purchase_order o JOIN order_scan_tie t ON t.order_id=o.id "
                    "JOIN purchase_order_line l ON l.order_id=o.id WHERE t.arrived=1 AND l.supplied IS NULL AND l.billed_qty IS NULL "
                    "AND COALESCE(l.missing,0)=0 GROUP BY o.id HAVING MAX(t.scan_at)>? ORDER BY MAX(t.scan_at)", (str(upto)[:10] + "T23:59:59",)):
                k = (OR._short(vendor), _ddmm(scan_at))
                if k not in seen:
                    seen.add(k)
                    bills.append(dict(vendor=k[0], date=k[1]))
        except sqlite3.Error:
            bills = []
    return dict(upto=_ddmm(upto) if upto else "", sales_through=_ddmm(sales) if sales else "", bills=bills)

# ------------------------------------------------------------------ the one reader
def _rows_made(con, day):
    out = []
    for r in con.execute("SELECT id, supplier_norm, vendor, kind, status, lines, reason, prepared_at FROM order_proposal WHERE day=? "
                         "AND status IN ('open','held') AND kind IN ('fixed','interim') ORDER BY vendor, CASE kind WHEN 'fixed' THEN 0 ELSE 1 END, id",
                         (day,)):
        out.append(dict(id=r[0], supplier_norm=r[1], vendor=r[2], kind=r[3], status=r[4], lines=_js(r[5]), reason=r[6] or "", prepared_at=r[7] or ""))
    return out

def _rows(con, day):
    """The rows the screens show: today's open and held fixed / interim proposals; after the system road's OK also the rows it sent
    (darpan_ok, S1027); none at all on a closed day (S1033)."""
    try:
        if _sheetcheck().is_closed(con, day):
            return []
    except Exception as e:                                       # noqa: BLE001
        print("S1033 closed check failed: %r" % (e,), file=sys.stderr)
    out = _rows_made(con, day)
    try:
        R = _road()
        if R._global_source(con) != "marg_sheet" or R.road_of(con, day) != "darpan":
            return out
        for r in con.execute("SELECT id, supplier_norm, vendor, kind, status, lines, reason, prepared_at FROM order_proposal WHERE day=? "
                             "AND status='darpan_ok' AND kind IN ('fixed','interim') ORDER BY vendor, id", (day,)):
            out.append(dict(id=r[0], supplier_norm=r[1], vendor=r[2], kind=r[3], status=r[4], lines=_js(r[5]), reason=r[6] or "",
                            prepared_at=r[7] or ""))
        out.sort(key=lambda x: (x["vendor"] or "", 0 if x["kind"] == "fixed" else 1, x["id"]))
    except Exception as e:                                       # noqa: BLE001
        print("S1027 rows failed: %r" % (e,), file=sys.stderr)
    return out


def _stale_before(con, day):
    """F-1804: the re-make's time less the gap -- a row prepared before it was not made again. None when there was no re-make."""
    _t, at = _notice(con, day, "relist")
    if not at:
        return None, ""
    try:
        gap = int(setting(con, "sysorder.stale_gap_sec") or 60)
        t = dt.datetime.fromisoformat(str(at)[:19]) - dt.timedelta(seconds=gap)
        return t.isoformat(), at
    except ValueError:
        return None, at


def _line_out(con, OR, l, kind, viewer, row_held=False):
    oa = l.get("old_also") if isinstance(l.get("old_also"), dict) else None
    dl = l.get("days_left") if "days_left" in l else OR.days_left(l.get("on_hand"), l.get("per_day"))
    tags = []
    if oa:
        tags.append(dict(t="old", text=("पुरानी भी" if viewer == "darpan" else "old %s · goes once" % _ddmm(oa.get("date") or oa.get("day")))))
    if l.get("added"):
        tags.append(dict(t="added", text=("%s जोड़ी" % who_label(con, l.get("added_by"), viewer)) if viewer == "darpan"
                         else "%s added" % who_label(con, l.get("added_by"), viewer).capitalize()))
    if l.get("optional"):
        tg = l.get("ticked")
        if not tg:                                               # S1010 (F-1825): an optional line nobody ticked says so
            tags.append(dict(t="opt", text=("ज़रूरी नहीं" if viewer == "darpan" else "optional · not ticked")))
        elif isinstance(tg, str):
            tags.append(dict(t="opt", text=("ज़रूरी नहीं — %s ने टिक किया" % who_label(con, tg, viewer)) if viewer == "darpan"
                             else "optional · ticked by %s" % who_label(con, tg, viewer)))
        else:
            tags.append(dict(t="opt", text=("ज़रूरी नहीं — टिक किया" if viewer == "darpan" else "optional · ticked")))
    if l.get("qty_by") and "qty_engine" in l and str(l.get("qty_engine")) != str(l.get("qty")):
        tags.append(dict(t="qty", text="%s %s → %s" % (who_label(con, l.get("qty_by"), viewer), l.get("qty_engine"), l.get("qty"))))
    o = dict(item=l.get("item") or "", kind=kind, packing=l.get("packing") or "", unit=_unit(l), qty=int(l.get("qty") or 0),
             shelf=_shelf(l), days_left=dl, tags=tags, optional=bool(l.get("optional")), held=bool(l.get("held")) or bool(row_held),
             ro=bool(row_held or l.get("held")))
    if viewer == "owner":
        w = l.get("why")
        o["why"] = " · ".join(str(x) for x in w[:2]) if isinstance(w, list) else str(w or "")
        if oa:
            o["old"] = dict(date=_ddmm(oa.get("date") or oa.get("day")), qty=oa.get("qty"), supplier=OR._short(oa.get("supplier") or ""))
    return o


def _payload_made(con, viewer="owner", who="", light=False):
    """The day's system list as the two screens draw it. viewer 'owner' | 'darpan' (Darpan's carries no 'why', no side column)."""
    OR = _or()
    ensure(con)
    today = OR._today()
    d = today.isoformat()
    out = dict(ok=True, kit=KIT, version=VERSION, on=on(con), day=d, ddmmyyyy=today.strftime("%d-%m-%Y"), weekday=today.strftime("%a"),
               viewer=viewer, suppliers=[], n_lines=0, n_suppliers=0, list_exists=False, final=None, can_edit=False)
    if not out["on"]:
        return out
    try:
        src = OR._s454_source(con)
    except Exception:                                            # noqa: BLE001
        src = "marg_sheet"
    out["source"] = src
    out["switched"] = src == "system"
    out["frozen"] = bool(OR._frozen(con))
    out["opened"] = bool(OR.darpan_list_open(con)) if viewer == "darpan" else True
    out["list_time"] = str(OR.darpan_list_time(con) or "").lstrip("0")
    rows = _rows(con, d)
    opt = OR.s997_optional(con, d)
    stale_t, relist_at = _stale_before(con, d)
    out["made_at"] = _hm(min((r["prepared_at"] for r in rows), default="")) if rows else ""
    out["relist_at"] = _hm(relist_at)
    by = {}
    for r in rows:
        try:
            if int(OR.rule_for(con, r["supplier_norm"]).get("paused") or 0):
                continue
        except Exception:                                        # noqa: BLE001
            pass
        b = by.setdefault(r["supplier_norm"], dict(supplier_norm=r["supplier_norm"], vendor=r["vendor"], display=OR._short(r["vendor"]),
                                                   lines=[], optional=[], kinds=[], held=False, reason="", stale=False))
        b["kinds"].append(r["kind"])
        b.setdefault("statuses", []).append(r["status"])
        if r["status"] == "held":
            b["reason"] = r["reason"]
        if r["kind"] == "interim" and not b["reason"]:
            b["reason"] = r["reason"]
        if stale_t and r["status"] == "open" and r["prepared_at"] and r["prepared_at"][:19] < stale_t[:19]:
            b["stale"] = True
        b["lines"].extend(_line_out(con, OR, l, r["kind"], viewer, r["status"] == "held") for l in r["lines"] if isinstance(l, dict))
    for sn, ov in (opt or {}).items():
        try:
            if int(OR.rule_for(con, sn).get("paused") or 0):
                continue
        except Exception:                                        # noqa: BLE001
            pass
        b = by.setdefault(sn, dict(supplier_norm=sn, vendor=ov.get("vendor") or sn, display=OR._short(ov.get("vendor") or sn), lines=[],
                                   optional=[], kinds=[], held=False, reason="", stale=False))
        b["optional"] = [_line_out(con, OR, l, "fixed", viewer) for l in (ov.get("lines") or []) if isinstance(l, dict)]
    # who changed what (S997's own log), per person
    ch = {}
    try:
        for who_, sn, item in con.execute("SELECT DISTINCT who, supplier_norm, item FROM order_proposal_edit WHERE day=?", (d,)):
            k = who_kind(con, who_)
            ch[k] = ch.get(k, 0) + 1
            if sn in by:
                bk = by[sn].setdefault("changed", {})
                bk[k] = bk.get(k, 0) + 1
    except sqlite3.Error:
        pass
    out["changed"] = dict(darpan=ch.pop("darpan", 0), owner=ch.pop("owner", 0), other=sum(ch.values()))
    blocks = sorted(by.values(), key=lambda b: (not b["lines"], b["display"]))
    for b in blocks:
        b["n"] = sum(1 for l in b["lines"] if not l["held"])     # a held row's lines are held (ro) -- never counted
        b["n_opt"] = len(b["optional"])
        b["n_ticked"] = sum(1 for l in b["lines"] if l["optional"])
        b["kinds"] = sorted(set(b["kinds"]))
        st = b.pop("statuses", [])
        b["held"] = bool(st) and all(x == "held" for x in st)       # every row of the dealer held: drawn read only, counted nowhere
    out["suppliers"] = blocks
    out["n_lines"] = sum(b["n"] for b in blocks)
    out["n_suppliers"] = sum(1 for b in blocks if b["n"])
    out["optional_n"] = sum(b["n_opt"] + b["n_ticked"] for b in blocks)
    out["ticked_n"] = sum(b["n_ticked"] for b in blocks)
    out["list_exists"] = bool(blocks)
    out["shelf"] = shelf_line(con, OR, d)
    f = _final(con, d)
    if f:
        f["hm"] = _hm(f["at"])
        f["by_label"] = who_label(con, f["by"], viewer)
        f["by_kind"] = who_kind(con, f["by"])
    out["final"] = f
    out["can_edit"] = bool(out["list_exists"] and not f and not out["frozen"] and out["opened"]
                           and (viewer != "darpan" or not who or who_kind(con, who) == "darpan"))
    try:
        out["covered"] = [dict(item=c.get("line_item") or "", vendor=OR._short(c.get("today_vendor") or ""), qty=c.get("line_qty"), old_qty=c.get("qty"))
                          for c in OR.s997_covered_old(con, d)]
    except Exception:                                            # noqa: BLE001
        out["covered"] = []
    if viewer == "owner" and not light:                         # the cron's tick reads light: no D1053 housekeeping, no comparison
        out["old"] = _old_for_owner(con)
        out["cmp"] = _cmp(con, d)
    return out

def _one():
    import order_one                                             # noqa: PLC0415 -- S1754 (D1770): the questions, the moved lines, "no order today"
    return order_one


def _payload(con, viewer="owner", who="", light=False):
    """The day's system list as the screens draw it (see _payload_made), with the day's road (S1027), a closed day emptied (S1033) and,
    on the owner's screen, a Marg sheet waiting for its OK (S1084)."""
    out = _payload_made(con, viewer, who, light)
    if not light and out.get("on"):                              # S1027: the road for the two screens
        try:
            st = _road().tab_state(con, viewer, who)
            if st:
                out["road"] = st
        except Exception as e:                                   # noqa: BLE001
            print("S1027 road state failed: %r" % (e,), file=sys.stderr)
    try:                                                         # S1033: a closed day has no list
        if out.get("on"):
            SC = _sheetcheck()
            cr = SC.closed_row(con, out.get("day")) if SC.setting(con, "s1033.on") == "1" else None
            if cr:
                out.update(suppliers=[], n_lines=0, n_suppliers=0, list_exists=False, optional_n=0, ticked_n=0, can_edit=False,
                           closed=dict(at=_hm(cr["at"]), by=cr["by"], auto=(cr["by"] == "auto")))
                out.pop("road", None)
    except Exception as e:                                       # noqa: BLE001
        print("S1033 payload failed: %r" % (e,), file=sys.stderr)
    try:                                                         # S1754: the questions, the moved and added lines; a no-order day says so
        if out.get("on"):
            out = _one().overlay(con, out, viewer)
            sk = _one().skip_row(con, out.get("day"))
            if sk:
                out["skip"] = dict(at=_hm(sk["at"]), by=who_label(con, sk["by"], viewer), n=sk["n"])
    except Exception as e:                                       # noqa: BLE001 -- the engine's list as it stands
        print("S1754 payload failed: %r" % (e,), file=sys.stderr)
        try:
            con.rollback()
        except sqlite3.Error:
            pass
    try:                                                         # S1084: the owner's screen on a Marg-sheet day
        if light or viewer != "owner" or not out.get("on"):
            return out
        st = _s1084_sheet(con)
        if st:
            out["s1084"] = dict(sheet_at=st["at"])
            f = out.get("final")
            if isinstance(f, dict) and f.get("source") != "darpan":
                out["s1084_copy"] = dict(hm=f.get("hm"), by_label=f.get("by_label"))
                out["final"] = None
    except Exception as e:                                       # noqa: BLE001
        print("S1084 payload failed: %r" % (e,), file=sys.stderr)
    return out


def _old_for_owner(con):
    """Darpan's old-line questions of the D1053 one list -- read only, for his side column."""
    try:
        import order_d1053                                       # noqa: PLC0415
        if not order_d1053.live(con):
            return dict(n=0, rows=[], sheet_final=None)
        dp = order_d1053.darpan_payload(con)
        rows = [dict(item=o.get("item") or "", qty=o.get("qty") or "", vendor=o.get("vendor") or "", day=o.get("day") or "", age=o.get("age"),
                     note=o.get("note") or "", short=bool(o.get("kind") == "short" or "short" in str(o.get("note") or "").lower()))
                for o in (dp.get("old") or [])]
        rows += [dict(item=r.get("item") or "", qty=r.get("qty") or "", vendor=r.get("vendor") or "", day="", age=None,
                      note="reception: dealer has none", short=False) for r in (dp.get("raised") or [])]
        fin = dp.get("final")
        return dict(n=len(rows), rows=rows, sheet_final=(dict(at=fin.get("at"), by=fin.get("by")) if isinstance(fin, dict) else None),
                    sheet=bool((dp.get("sheet") or {}).get("present")))
    except Exception as e:                                       # noqa: BLE001
        print("S1005 old lines unreadable: %r" % (e,), file=sys.stderr)
        return dict(n=0, rows=[], sheet_final=None)


def _cmp(con, day):
    """Darpan's Marg sheet of today against the system's own list, as order_sheet compared them (read only)."""
    try:
        import order_sheet                                       # noqa: PLC0415
        ns = order_sheet.newest_sheet(con)
        if not ns or str(ns.get("newest_date") or "")[:10] != day or not ns.get("cmp"):
            return None
        c = _js(ns["cmp"], {})
        if not isinstance(c, dict) or "both" not in c:
            return None
        return dict(both=c.get("both") or [], only_sheet=c.get("only_sheet") or [], only_system=c.get("only_system") or [], at=_hm(c.get("at")))
    except Exception:                                            # noqa: BLE001
        return None


def _count_made(con):
    """The portal's box: a light read."""
    OR = _or()
    ensure(con)
    if not on(con):
        return dict(ok=True, show=False)
    d = OR._today().isoformat()
    n = 0
    for (sn, ls) in con.execute("SELECT supplier_norm, lines FROM order_proposal WHERE day=? AND status='open' AND kind IN ('fixed','interim')", (d,)):
        try:
            if int(OR.rule_for(con, sn).get("paused") or 0):    # the same skip as the page
                continue
        except Exception:                                        # noqa: BLE001
            pass
        n += sum(1 for l in _js(ls) if isinstance(l, dict) and not l.get("held"))
    nopt = 0
    for sn, v in (OR.s997_optional(con, d) or {}).items():
        try:
            if int(OR.rule_for(con, sn).get("paused") or 0):
                continue
        except Exception:                                        # noqa: BLE001
            pass
        nopt += len(v.get("lines") or [])
    f = _final(con, d)
    if not n and not nopt:
        return dict(ok=True, show=False)
    late = dt.datetime.now().strftime("%H:%M") >= setting(con, "sysorder.remind_at")
    return dict(ok=True, show=True, n=n, final=bool(f), by=(who_label(con, f["by"], "owner") if f else ""), at=(_hm(f["at"]) if f else ""),
                due=bool(not f and late), url=OWNER_URL)

def _count(con):
    """The portal's box: a light read; none on a closed day (S1033)."""
    try:
        if _sheetcheck().is_closed(con):
            return dict(ok=True, show=False)
    except Exception as e:                                       # noqa: BLE001
        print("S1033 count check failed: %r" % (e,), file=sys.stderr)
    return _count_made(con)


def needs_you_lines(con):
    """The Hub's Needs you: the day's system list not final after the remind time (the owner's page only)."""
    try:
        c = count(con)
    except Exception:                                            # noqa: BLE001
        return []
    if not c.get("show") or c.get("final") or not c.get("due"):
        return []
    return [dict(cls="info", href=OWNER_URL, text="System medicine order of today: %d medicines, not final yet — Darpan or you" % c["n"])]


def _rowed(fn):
    """Every reader and door runs on sqlite3.Row rows (order_rules.rules / order_d1053 need them) and gives the caller's
    connection back with its own row_factory."""
    def w(con, *a, **k):
        rf = con.row_factory
        con.row_factory = sqlite3.Row
        try:
            return fn(con, *a, **k)
        finally:
            con.row_factory = rf
    w.__name__ = fn.__name__.lstrip("_")
    w.__doc__ = fn.__doc__
    return w

# ------------------------------------------------------------------ the doors' work
def _err(code, viewer, status, message=""):
    return dict(ok=False, error=code, message=(MSG_HI.get(code) if viewer == "darpan" else message) or MSG_HI.get(code, code)), status


def _items_hits(con, q):
    OR = _or()
    import darpan_kal as DK                                      # noqa: PLC0415 -- the tab's own search (S485), read only
    today = OR._today()
    hits = []
    if len(q) >= 3:
        for h in OR.item_names(con, q):
            s, e, _p = DK._s485_known(con, OR, today, h["item"])
            strip, qty = DK._s485_usual(s or dict(pack_size=OR._s470_pack(h.get("packing"))), e)
            sn = (e or {}).get("vendor") or ""
            hits.append(dict(item=h["item"], packing=h.get("packing") or "", supplier_norm=sn,
                             supplier=OR._short((e or {}).get("vendor_disp") or sn) if sn else "", unit="strip" if strip else "unit", qty=qty))
    return hits


def _items(con, q):
    try:
        return dict(ok=True, q=q, hits=_items_hits(con, str(q or "").strip()))
    except Exception as e:                                       # noqa: BLE001
        print("S1005 items failed: %r" % (e,), file=sys.stderr)
        return dict(ok=False, error="unavailable", hits=[])


def _held_only(con, day, sn, kind=None):
    """The dealer's row the edit would land on is held (tick: its fixed row; add: it has rows and none is open)."""
    rs = [r for r in _rows(con, day) if r["supplier_norm"] == sn and (kind is None or r["kind"] == kind)]
    return bool(rs) and not any(r["status"] == "open" for r in rs)


def _find_line(con, day, sn, item, kind):
    """(row, line) of an OPEN row only -- a held row is read only on both screens."""
    for r in _rows(con, day):
        if r["supplier_norm"] != sn or (kind and r["kind"] != kind) or r["status"] != "open":
            continue
        for l in r["lines"]:
            if isinstance(l, dict) and l.get("item") == item:
                return r, l
    return None, None


def _act_base(con, viewer, who, b):
    """One tap -> (body, http status). b: {do: qty|remove|tick|add|final|drop, supplier_norm, item, kind, dir|qty, on}."""
    OR = _or()
    ensure(con)
    if not on(con):
        return _err("off", viewer, 409, "The system's order is switched off (sysorder.on).")
    if OR._frozen(con):
        return _err("frozen", viewer, 423, "Medicine ordering is frozen.")
    if viewer == "darpan" and not OR.darpan_list_open(con):
        return _err("not_open", viewer, 409, "The list opens at %s." % OR.darpan_list_time(con))
    who = str(who or "").strip()
    if not who:
        return _err("bad", viewer, 400, "who is needed")
    if viewer == "darpan" and who.lower() not in {x.strip().lower() for x in setting(con, "sysorder.darpan_logins").split(",") if x.strip()}:
        return _err("not_permitted", viewer, 403, "This login does not work the list.")
    d = OR._today().isoformat()
    do = str(b.get("do") or "")
    if _final(con, d):
        return _err("final", viewer, 409, "The list is already final.")
    if con.in_transaction:                                       # the request's own pending writes (its door's bookkeeping) first:
        con.commit()                                             # S997's edit refuses a connection that holds an open transaction
    sn = str(b.get("supplier_norm") or "").strip()
    item = str(b.get("item") or "").strip()
    kind = b.get("kind") if b.get("kind") in ("fixed", "interim") else None
    if do == "qty":
        r, l = _find_line(con, d, sn, item, kind)
        if not l:
            return _err("no_row", viewer, 404, "That medicine is not on the list.")
        if b.get("qty") is not None:
            try:
                q = int(b.get("qty"))
            except (TypeError, ValueError):
                return _err("bad", viewer, 400, "a quantity is needed")
        else:
            q = _step(l, int(b.get("dir") or 0) > 0)
        res, code = OR.s997_set_qty(con, d, sn, item, q, who, kind=r["kind"])
    elif do == "remove":
        r, l = _find_line(con, d, sn, item, kind)
        if not l:
            return _err("no_row", viewer, 404, "That medicine is not on the list.")
        res, code = OR.s997_remove(con, d, sn, item, who, kind=r["kind"])
    elif do in ("tick", "add") and _held_only(con, d, sn, "fixed" if do == "tick" else None):
        return _err("held", viewer, 409, "This dealer's list is held -- it takes no change.")
    elif do == "tick":
        res, code = OR.s997_tick(con, d, sn, item, bool(b.get("on")), who)
    elif do == "add":
        res, code = _add(con, OR, d, sn, item, who, viewer)
    elif do == "final":
        res, code = _make_final(con, OR, d, who, viewer)
    elif do == "drop":
        res, code = _drop(con, OR, d, sn, who, viewer)
    else:
        return _err("bad", viewer, 400, "unknown action")
    if code != 200 and isinstance(res, dict) and viewer == "darpan" and res.get("error") in MSG_HI:
        res = dict(res, message=MSG_HI[res["error"]])
    return res, code


def _act_road(con, viewer, who, b):
    do = str((b or {}).get("do") or "")
    if do not in ("final", "ok", "undo"):
        return _act_base(con, viewer, who, b)
    try:
        R = _road()
        R.ensure(con)
        m = R.mode(con)
    except Exception as e:                                       # noqa: BLE001
        print("S1027 mode failed: %r" % (e,), file=sys.stderr)
        return _act_base(con, viewer, who, b) if do == "final" else _err("unavailable", viewer, 503, "Not done just now.")
    if do == "undo":
        if viewer != "owner" or who_kind(con, who) != "owner":
            return _err("bad", viewer, 403, "Only the owner takes the OK back.")
        return R.undo(con, str(who or "").strip())
    if do == "final" and m != "system":
        return _act_base(con, viewer, who, b)
    OR = _or()
    ensure(con)
    if not on(con):
        return _err("off", viewer, 409, "The system's order is switched off (sysorder.on).")
    if OR._frozen(con):
        return _err("frozen", viewer, 423, "Medicine ordering is frozen.")
    if viewer == "darpan" and not OR.darpan_list_open(con):
        return _err("not_open", viewer, 409, "The list opens at %s." % OR.darpan_list_time(con))
    who = str(who or "").strip()
    if not who:
        return _err("bad", viewer, 400, "who is needed")
    if viewer == "darpan" and who.lower() not in {x.strip().lower() for x in setting(con, "sysorder.darpan_logins").split(",") if x.strip()}:
        return _err("not_permitted", viewer, 403, "This login does not work the list.")
    res, code = R.ok(con, who)
    if code != 200 and isinstance(res, dict) and viewer == "darpan":
        if res.get("error") == "pending":
            res = dict(res, message="पहले ऊपर के %d फ़ैसले।" % int(res.get("pending") or 0))
        elif res.get("error") in MSG_HI:
            res = dict(res, message=MSG_HI[res["error"]])
    return res, code

def _act(con, viewer, who, b):
    """One tap -> (body, http status). The owner's final on a Marg-sheet day is Darpan's OK (S1084); otherwise the road's OK / undo / the
    base edits (_act_road); Darpan's ✕ on a dealer's last medicine takes that dealer off today (S1081). order_one's own taps first (S1754)."""
    r = _one().door(con, viewer, who, b)
    if r is not None:
        return r
    try:
        if viewer == "owner" and str((b or {}).get("do") or "") == "final" and who_kind(con, who) == "owner":
            st = _s1084_sheet(con)
            if st:
                import order_d1053 as D                           # noqa: PLC0415
                if con.in_transaction:
                    con.commit()
                res, code = D.make_final(con, str(who or "").strip())
                if code == 200:
                    return dict(ok=True, final=True, d1053=True, sheet_at=st["at"], already=bool((res or {}).get("already"))), 200
                return res, code
    except Exception as e:                                       # noqa: BLE001 -- the old answer
        print("S1084 act failed: %r" % (e,), file=sys.stderr)
        try:
            con.rollback()
        except sqlite3.Error:
            pass
    res, code = _act_road(con, viewer, who, b)
    try:
        if (viewer == "darpan" and code == 409 and isinstance(res, dict) and res.get("error") == "last_line"
                and str((b or {}).get("do") or "") == "remove" and _s1081_on(con)):
            return _s1081_take_off(con, who, b or {})
    except Exception as e:                                       # noqa: BLE001 -- the old answer stands
        print("S1081 drop failed: %r" % (e,), file=sys.stderr)
        try:
            con.rollback()
        except sqlite3.Error:
            pass
    return res, code


def _add(con, OR, d, sn_in, item, who, viewer):
    try:
        import darpan_kal as DK                                  # noqa: PLC0415
        s, e, _pace = DK._s485_known(con, OR, OR._today(), item)
    except Exception as ex:                                      # noqa: BLE001
        print("S1005 add lookup failed: %r" % (ex,), file=sys.stderr)
        return _err("unavailable", viewer, 503, "The medicine search is not available just now.")
    if not s:
        return _err("unknown_item", viewer, 404, "That name is not in Marg's list.")
    sn = (e or {}).get("vendor") or sn_in
    if not sn:
        return _err("need_supplier", viewer, 409, "No dealer known for this medicine.")
    strip, qty = DK._s485_usual(s, e)
    ps = max(1, int(s.get("pack_size") or 1))
    rate_p = int((e or {}).get("rate_p") or 0)
    rows = [r for r in _rows(con, d) if r["supplier_norm"] == sn]
    if rows and not any(r["status"] == "open" for r in rows):
        return _err("held", viewer, 409, "This dealer's list is held -- it takes no change.")
    kind = next((r["kind"] for r in rows if r["status"] == "open" and r["kind"] == "fixed"), None) or \
        next((r["kind"] for r in rows if r["status"] == "open"), None)     # the dealer's OPEN row, never a held (dropped) one
    return OR.s997_add(con, d, sn, item, qty, who, pack_size=ps, packing=s.get("packing") or "", rate_p=rate_p, unit=("strip" if strip else ""), kind=kind)


def _make_final(con, OR, d, who, viewer):
    p = payload(con, "owner", who)
    if not p.get("list_exists"):
        return _err("nothing", viewer, 409, "There is no list today.")
    snap = [dict(supplier_norm=b["supplier_norm"], vendor=b["vendor"],
                 lines=[dict(item=l["item"], qty=l["qty"], unit=l["unit"], kind=l["kind"]) for l in b["lines"] if not l["held"] and not l["ro"]])
            for b in p["suppliers"] if b["n"]]
    cur = con.execute("INSERT OR IGNORE INTO order_sysfinal (day, by, at, source, n_lines, n_suppliers, snapshot) VALUES (?,?,?,?,?,?,?)",
                      (d, who, now_iso(), p.get("source") or "", p["n_lines"], p["n_suppliers"], json.dumps(snap, ensure_ascii=False)))
    con.commit()
    if cur.rowcount != 1:
        return _err("final", viewer, 409, "The list is already final.")
    # no push from the web service (it has no push library, F-767): the cron's next tick (within 5 minutes) tells him
    return dict(ok=True, final=True, n_lines=p["n_lines"], n_suppliers=p["n_suppliers"]), 200


def _drop(con, OR, d, sn, who, viewer):
    """F-1804: a dealer's row(s) not on the newest list -> held WITH their lines (never emptied, never deleted). The owner only."""
    if viewer != "owner" or who_kind(con, who) != "owner":
        return _err("bad", viewer, 403, "Only the owner drops a dealer.")
    stale_t, _at = _stale_before(con, d)
    if not stale_t:
        return _err("no_change", viewer, 409, "There was no re-make today -- nothing is stale.")
    n = 0
    for r in _rows(con, d):
        if r["supplier_norm"] == sn and r["status"] == "open" and r["prepared_at"] and r["prepared_at"][:19] < stale_t[:19] and r["lines"]:
            n += con.execute("UPDATE order_proposal SET status='held', reason=? WHERE id=? AND status='open' AND prepared_at=?",
                             ("S1005: not on the newest list -- dropped today by %s" % who, r["id"], r["prepared_at"])).rowcount
    if not n:
        con.rollback()
        return _err("no_change", viewer, 409, "Nothing to drop for this dealer.")
    con.execute("INSERT INTO order_sysorder_act (day, supplier_norm, action, who, at, note) VALUES (?,?,?,?,?,?)",
                (d, sn, "drop", who, now_iso(), "%d row(s) held with their lines (F-1804)" % n))
    con.commit()
    return dict(ok=True, dropped=n), 200

# ------------------------------------------------------------------ S1081: Darpan's ✕ on a dealer's last medicine
KIT_S1081 = "S1081_DARPAN_DROP_RETURNS"
MSG_HI_S1081 = "✓ इस डीलर का आज का ऑर्डर हटा दिया"


def _s1081_on(con):
    return str(setting(con, "sysorder.darpan_drop") or "1").strip() != "0"


def _s1081_take_off(con, who, b):
    OR = _or()
    d = OR._today().isoformat()
    sn = str(b.get("supplier_norm") or "").strip()
    item = str(b.get("item") or "").strip()
    kind = b.get("kind") if b.get("kind") in ("fixed", "interim") else None
    r, l = _find_line(con, d, sn, item, kind)
    if not r:
        return _err("no_row", "darpan", 404)
    if con.in_transaction:
        con.commit()
    n = con.execute("UPDATE order_proposal SET status='held', reason=? WHERE id=? AND status='open' AND day=?",
                    ("S1081: Darpan took this dealer off today's order (his ✕ on its last medicine, %s)" % item, r["id"], d)).rowcount
    if n != 1:
        con.rollback()
        return _err("changed", "darpan", 409)
    con.execute("INSERT INTO order_sysorder_act (day, supplier_norm, action, who, at, note) VALUES (?,?,?,?,?,?)",
                (d, sn, "drop", str(who or "darpan"), now_iso(), "S1081: Darpan's ✕ on the last medicine %s -- the dealer off today's order" % item))
    con.commit()
    return dict(ok=True, dropped=1, item=item, message=MSG_HI_S1081), 200

# ------------------------------------------------------------------ S1084: the owner's final on a Marg-sheet day
KIT_S1084 = "S1084_OK_NOT_HELD"


def _s1084_on(con):
    return str(setting(con, "s1084.on") or "1").strip() != "0"


def _s1084_sheet(con):
    """dict(at, key) when today's Marg sheet waits for its OK (the Marg-sheet road), else None."""
    if not _s1084_on(con):
        return None
    import order_d1053 as D                                       # noqa: PLC0415
    if not D.live(con):
        return None
    d = _or()._today().isoformat()
    try:
        if _road().road_of(con, d) == "darpan":
            return None                                           # the system road's OK was made: a later sheet is an extra (S1033)
    except Exception:                                             # noqa: BLE001
        return None
    key, ns = D.sheet_now(con)
    if not ns or str(ns.get("newest_date") or "")[:10] != d or D.final_row(con, key) is not None:
        return None
    return dict(at=_hm(ns.get("taken_at")), key=key)

# ------------------------------------------------------------------ the pushes (S1027: each person in their words, to their own page)
def _sent(con, day, kind):
    return bool(con.execute("SELECT 1 FROM order_sysorder_push WHERE day=? AND kind=?", (day, kind)).fetchone())


def _s1027_logins(con, key):
    return [x.strip().lower() for x in setting(con, key).split(",") if x.strip()] if key.startswith("sysorder.") else \
        [x.strip().lower() for x in str(_or()._setting(con, key) or "").split(",") if x.strip()]


def _s1027_push(con, day, kind, users, title, body, url, tag):
    """One push to each of `users` in their words, marked sent per person (day, 'kind:user') once that person's phone took it; a person
    whose phone did not take it is tried again at the next tick. `kind` itself is marked once every person has it."""
    if setting(con, "sysorder.push") != "1" or not users or _sent(con, day, kind):
        return 0, 0
    OR = _or()
    pl = dict(kind="order", title=title, body=body, url=url, tag=tag, ttl=10800, renotify=True, ts=int(dt.datetime.now().timestamp() * 1000))
    sent = failed = 0
    for u in users:
        k = "%s:%s" % (kind, u)
        if _sent(con, day, k):
            continue
        try:
            s, f = OR._push(u, pl)
        except Exception:                                        # noqa: BLE001
            s, f = 0, 1
        sent += int(s or 0)
        failed += int(f or 0)
        if int(s or 0) > 0:
            con.execute("INSERT OR IGNORE INTO order_sysorder_push (day, kind, at, sent, failed, body) VALUES (?,?,?,?,?,?)",
                        (day, k, now_iso(), int(s or 0), int(f or 0), body))
            con.commit()
        else:
            print("%s S1027 push %s not delivered (failed %d) -- tried again next tick" % (now_iso(), k, int(f or 0)))
    if all(_sent(con, day, "%s:%s" % (kind, u)) for u in users):
        con.execute("INSERT OR IGNORE INTO order_sysorder_push (day, kind, at, sent, failed, body) VALUES (?,?,?,?,?,?)",
                    (day, kind, now_iso(), sent, failed, body))
        con.commit()
    return sent, failed


def push_final(con, day):
    f = _final(con, day)
    if not f or who_kind(con, f["by"]) == "owner":
        return 0, 0
    own = [u for u in _s1027_logins(con, "sysorder.push_to") if who_kind(con, u) != "darpan"]
    if f.get("source") == "darpan":
        return _s1027_push(con, day, "final", own, "Today's order — OK'd by %s" % who_label(con, f["by"], "owner"),
                           "OK %s · %d medicines · %d dealers — sent to reception" % (_hm(f["at"]), int(f["n_lines"] or 0), int(f["n_suppliers"] or 0)),
                           OWNER_URL, "s1005_final")
    return _s1027_push(con, day, "final", own, "System medicine order — final",
                       "Made final %s by %s · %d medicines · %d dealers%s" % (_hm(f["at"]), who_label(con, f["by"], "owner"), int(f["n_lines"] or 0),
                                                                             int(f["n_suppliers"] or 0),
                                                                             "" if f.get("source") == "system" else " (comparison only until the switch)"),
                       OWNER_URL, "s1005_final")


def _tick_road(con, now=None):
    """The cron's pass (every 5 minutes, 09:00-20:55 IST, Mon-Sat). Once each a day, per person."""
    ensure(con)
    if not on(con) or setting(con, "sysorder.push") != "1":
        return "off"
    now = now or dt.datetime.now()
    hm = now.strftime("%H:%M")
    p = payload(con, "owner", "", light=True)
    d = p["day"]
    if not p["list_exists"]:
        return "no list"
    R = _road()
    R.ensure(con)
    m = R.mode(con)
    to = _s1027_logins(con, "sysorder.push_to")
    own = [u for u in to if who_kind(con, u) != "darpan"]
    dar = [u for u in to if who_kind(con, u) == "darpan"]
    done = []

    def mark(word, r):
        done.append(word if r[0] > 0 else word + "-undelivered")
    if hm >= setting(con, "sysorder.ready_at"):
        if own and not _sent(con, d, "ready"):
            mark("ready", _s1027_push(con, d, "ready", own, "System medicine order — %s" % p["ddmmyyyy"],
                                      "%d medicines · %d dealers — %s" % (p["n_lines"], p["n_suppliers"],
                                                                         "look, change; the OK sends it to reception" if m == "system"
                                                                         else "look, change, make final"), OWNER_URL, "s1005_ready"))
        if dar and m == "system" and not _sent(con, d, "ready_d"):
            mark("ready_d", _s1027_push(con, d, "ready_d", dar, "आज का ऑर्डर",
                                             "Aaj ka system order taiyaar — %d dealer, %d dawa. Dekhein." % (p["n_suppliers"], p["n_lines"]),
                                             S1027_PUSH_DARPAN_URL, "s1027_ready"))
    if hm >= setting(con, "sysorder.remind_at") and m == "system" and not p["final"]:
        if own and not _sent(con, d, "remind"):
            mark("remind", _s1027_push(con, d, "remind", own, "Today's order — not OK'd yet",
                                       "%d medicines · %d dealers — no Marg sheet today; nothing has gone to any dealer" % (p["n_lines"], p["n_suppliers"]),
                                       OWNER_URL, "s1005_remind"))
        if dar and not _sent(con, d, "remind_d"):
            mark("remind_d", _s1027_push(con, d, "remind_d", dar, "आज का ऑर्डर",
                                              "Aaj ka order abhi OK nahi hua — %d dealer, %d dawa. Dekhein." % (p["n_suppliers"], p["n_lines"]),
                                              S1027_PUSH_DARPAN_URL, "s1027_remind"))
    if p["final"] and p["final"]["by_kind"] != "owner" and not _sent(con, d, "final"):
        mark("final", push_final(con, d))
    if m == "ok" and not _sent(con, d, "recv"):
        rec = [u for u in _s1027_logins(con, "order.notice_to") if who_kind(con, u) not in ("owner", "darpan")]
        f = p["final"] or {}
        if rec:
            mark("recv", _s1027_push(con, d, "recv", rec, "Purchase orders",
                                     "Darpan ki pakki list aa gayi: %d supplier, %d dawa." % (int(f.get("n_suppliers") or p["n_suppliers"]),
                                                                                              int(f.get("n_lines") or p["n_lines"])),
                                     "/finance/porders", "porders"))
    return "sent " + ",".join(done) if done else "nothing due"

def tick(con, now=None):
    """The cron's pass: judge today's Marg sheets and open old holds (S1033), then the pushes (_tick_road)."""
    extra = []
    try:                                                         # S1754: a no-order day's list joins today's, the questions are written
        rf = con.row_factory
        con.row_factory = sqlite3.Row
        try:
            _one().settle(con)
        finally:
            con.row_factory = rf
    except Exception as e:                                       # noqa: BLE001
        print("S1754 tick failed: %r" % (e,), file=sys.stderr)
        try:
            con.rollback()
        except Exception:                                        # noqa: BLE001
            pass
    try:
        SC = _sheetcheck()
        if SC.on(con):
            rf = con.row_factory
            con.row_factory = sqlite3.Row
            try:
                n = SC.judge_today(con)
                h = SC.expire_holds(con)
            finally:
                con.row_factory = rf
            if n:
                extra.append("s1033 judged %d" % n)
            if h:
                extra.append("s1033 holds opened %d" % h)
    except Exception as e:                                       # noqa: BLE001
        print("S1033 tick failed: %r" % (e,), file=sys.stderr)
        try:
            con.rollback()
        except Exception:                                        # noqa: BLE001
            pass
    r = _tick_road(con, now)
    return (r + " · " + " · ".join(extra)) if extra else r

# ------------------------------------------------------------------ the printed order sheet (S1010)
SHEET_CSS = (
    "@page{size:A4;margin:12mm}"
    "body{margin:0;font-family:'Noto Sans Devanagari',Inter,Arial,sans-serif;color:#1F2328;font-size:11.5pt;background:#fff}"
    ".pg{max-width:760px;margin:0 auto;padding:14px}"
    ".hd{display:flex;justify-content:space-between;align-items:flex-end;border-bottom:2.5px solid #1F2328;padding-bottom:6px}"
    ".t1{font-size:17pt;font-weight:700}.mu{color:#4A5057;font-size:10pt}"
    ".dl{break-inside:avoid;page-break-inside:avoid;margin-top:12px}"
    ".dn{font-weight:700;font-size:13pt;display:flex;justify-content:space-between;margin:0 0 3px}"
    "table{width:100%;border-collapse:collapse}th{text-align:left;font-size:10pt;border-bottom:1.5px solid #1F2328;padding:4px 5px}"
    "td{border-bottom:1px solid #9AA0A6;padding:5px;height:20px;vertical-align:middle}"
    ".bx{width:16px;height:16px;border:1.5px solid #1F2328;border-radius:3px;display:inline-block}"
    ".wr{border-bottom:1px solid #1F2328;display:inline-block;width:64px;height:16px}"
    ".op td{color:#4A5057}.fin{border:2px solid #2E6B3A;color:#2E6B3A;font-weight:700;padding:6px 10px;border-radius:6px;margin-top:8px}"
    ".np{margin:10px 0;display:flex;gap:10px;align-items:center}"
    ".np button{min-height:44px;padding:0 18px;border:0;border-radius:22px;background:#0F5F5F;color:#fff;font:inherit;font-weight:700;cursor:pointer}"
    "@media print{.np{display:none}.pg{padding:0}}"
)


def _sheet_made(con, viewer="darpan", who=""):
    """The day's system order as an A4 sheet: one block per dealer, a tick and a write-in column, the optional lines to tick, rows to
    write a new medicine in, and who checked it. Hindi for Darpan's tab, English for the owner's page. Read only."""
    import html as _h
    e = _h.escape
    hi = viewer != "owner"

    def T(h_, en):
        return h_ if hi else en

    def q(l):
        u = (T("पत्ता", "strips") if l.get("unit") == "strip" else T("नग", "pcs"))
        return "%s %s" % (l.get("qty"), u)

    def dl(l):
        v = l.get("days_left")
        return "" if v is None else (T("खत्म", "out") if v == 0 else "~%s" % v)

    p = payload(con, viewer, who)
    f = p.get("final")
    if f:                                                         # a final list prints its snapshot -- the list as it was made final
        p = dict(p, n_lines=f.get("n_lines") or 0, n_suppliers=f.get("n_suppliers") or 0)
    now = dt.datetime.now().strftime("%d-%m-%Y %H:%M")
    title = T("ऑर्डर शीट", "Order sheet")
    out = ["<!doctype html><html lang='%s'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
           "<title>%s %s</title><style>%s</style></head><body><div class='pg'>" % ("hi" if hi else "en", title, e(p.get("ddmmyyyy") or ""), SHEET_CSS)]
    out.append("<div class='np'><button onclick='window.print()'>%s</button><span class='mu'>%s</span></div>"
               % (T("प्रिंट करें", "Print"), T("A4 पर छापें · फिर फ़ोन/PC पर बदलें", "A4 · changes go in on the screen afterwards")))
    out.append("<div class='hd'><div><div class='t1'>Sanjeevni Medicos — %s</div><div class='mu'>%s · %s %s%s · %s %s</div></div>"
               "<div class='mu' style='text-align:right'>%s %s · %s %s</div></div>"
               % (title, T("सिस्टम मेडिसिन ऑर्डर", "System medicine order"), e(p.get("weekday") or ""), e(p.get("ddmmyyyy") or ""),
                  (" · " + T("बनी", "made") + " " + e(p.get("made_at"))) if p.get("made_at") else "", T("छपी", "printed"), now,
                  p.get("n_suppliers", 0), T("सप्लायर", "dealers"), p.get("n_lines", 0), T("दवा", "medicines")))
    if not p.get("on"):
        out.append("<p>%s</p>" % T("सिस्टम सूची अभी बंद है।", "The system's order is switched off."))
        return "".join(out) + "</div></body></html>"
    if hi and not p.get("opened"):
        out.append("<p>%s</p>" % (T("सिस्टम की सूची %s बजे आएगी।", "") % e(p.get("list_time") or "")))
        return "".join(out) + "</div></body></html>"
    if not p.get("list_exists"):
        out.append("<p>%s</p>" % T("आज सिस्टम की सूची नहीं बनी।", "No system list today."))
        return "".join(out) + "</div></body></html>"
    sh = p.get("shelf") or {}
    st = T("स्टॉक = Marg %s तक", "Stock = Marg to %s") % e(str(sh.get("sales_through") or sh.get("upto") or "?"))
    if sh.get("bills"):
        st += T(" + %d स्कैन बिल (%s)", " + %d scanned bills (%s)") % (len(sh["bills"]), " · ".join("%s %s" % (e(str(b.get("vendor") or "")), e(str(b.get("date") or ""))) for b in sh["bills"]))
    out.append("<div class='mu' style='margin-top:5px'>%s. %s</div>" % (st, T("✓ = ठीक है · बदलना हो तो 'बदलें' में नई संख्या · हटाना हो तो 0",
                                                                         "✓ = right · write a new figure under 'Change to' · 0 to remove")))
    if f:
        out.append("<div class='fin'>✓ %s %s (%s) — %s</div>" % (T("पक्की", "Final"), e(f.get("hm") or ""), e(f.get("by_label") or ""),
                                                               T("यह पक्की सूची है", "this is the final list")))
    hdr = "<tr><th style='width:22px'>✓</th><th>%s</th><th>%s</th><th>%s</th><th>%s</th><th>%s</th><th>%s</th></tr>" % (
        T("दवा", "Medicine"), T("पैकिंग", "Packing"), T("शेल्फ", "Shelf"), T("दिन", "Days"), T("ऑर्डर", "Order"), T("बदलें", "Change to"))
    if f:
        for b in f.get("snapshot") or []:
            ls = [l for l in (b.get("lines") or []) if isinstance(l, dict)]
            if not ls:
                continue
            out.append("<div class='dl'><div class='dn'><span>%s</span><span class='mu'>%d %s</span></div><table>%s" % (
                e(str(b.get("vendor") or "")), len(ls), T("दवा", "medicines"), hdr))
            for l in ls:
                out.append("<tr><td><span class='bx'></span></td><td><b>%s</b></td><td></td><td></td><td></td><td><b>%s</b></td><td><span class='wr'></span></td></tr>" % (
                    e(str(l.get("item") or "")), e(q(l))))
            out.append("</table></div>")
    for b in ([] if f else (p.get("suppliers") or [])):
        if b.get("held"):
            continue
        lines = [l for l in b.get("lines") or [] if not l.get("held")]
        opt = b.get("optional") or []
        if not lines and not opt:
            continue
        stl = (" <span class='mu'>(%s)</span>" % T("नई सूची में नहीं", "not on the newest list")) if b.get("stale") else ""
        out.append("<div class='dl'><div class='dn'><span>%s%s</span><span class='mu'>%d %s</span></div><table>%s" % (
            e(b.get("vendor") or b.get("display") or ""), stl, len(lines), T("दवा", "medicines"), hdr))
        for l in lines:
            tg = " ".join(e(str(t.get("text") or "")) for t in (l.get("tags") or []) if t.get("t") in ("old", "added", "opt"))
            out.append("<tr><td><span class='bx'></span></td><td><b>%s</b>%s</td><td>%s</td><td>%s</td><td>%s</td><td><b>%s</b></td><td><span class='wr'></span></td></tr>" % (
                e(l.get("item") or ""), (" <span class='mu'>(%s)</span>" % tg) if tg else "", e(l.get("packing") or ""), e(str(l.get("shelf") or "")),
                dl(l), e(q(l)), ))
        for l in opt:
            out.append("<tr class='op'><td><span class='bx'></span></td><td>%s <span class='mu'>(%s)</span></td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td><span class='wr'></span></td></tr>" % (
                e(l.get("item") or ""), T("ज़रूरी नहीं — भेजनी हो तो ✓", "optional — tick to send"), e(l.get("packing") or ""),
                e(str(l.get("shelf") or "")), dl(l), e(q(l))))
        out.append("</table></div>")
    out.append("<div class='dl'><div class='dn'><span>%s</span><span></span></div><table><tr><th>%s</th><th>%s</th><th>%s</th></tr>%s</table></div>" % (
        T("नई दवा (हाथ से लिखें)", "A new medicine (write in)"), T("सप्लायर", "Dealer"), T("दवा", "Medicine"), T("संख्या", "Quantity"),
        "<tr><td></td><td></td><td></td></tr>" * 4))
    out.append("<div style='margin-top:16px;border-top:1.5px solid #1F2328;padding-top:8px;display:flex;justify-content:space-between'>"
               "<span>%s ____________ %s ________</span><span>%s ☐ %s ________</span></div>" % (
                   T("जाँचा:", "Checked by:"), T("समय:", "time:"), T("फ़ोन/PC पर डाला:", "Entered on the screen:"), T("समय:", "time:")))
    out.append("<div class='mu' style='margin-top:6px'>%s</div>" % T(
        "जाँच के बाद: आज का ऑर्डर → सिस्टम मेडिसिन ऑर्डर में बदलाव करें, फिर 'सिस्टम सूची पक्की करो'। यह शीट रिसेप्शन को नहीं जाती।",
        "After the check: make the changes on the screen, then Make final. This sheet does not go to reception."))
    return "".join(out) + "</div></body></html>"

def sheet_html(con, viewer="darpan", who=""):
    """The printed order sheet (_sheet_made); on a system-road day its last line names the OK (S1027)."""
    h = _sheet_made(con, viewer, who)
    try:
        if _road().mode(con) == "system":
            h = h.replace("फिर 'सिस्टम सूची पक्की करो'", "फिर 'OK karo'").replace("then Make final.", "then OK — it goes to reception.")
    except Exception:                                            # noqa: BLE001
        pass
    return h

payload = _rowed(_payload)
count = _rowed(_count)
items = _rowed(_items)
act = _rowed(_act)


# ------------------------------------------------------------------ his section: order_owner.py (S1705)
def init(app, auth):
    """His section's page and doors are order_owner.py; order_flow calls this, so it hands over."""
    import order_owner                                           # noqa: PLC0415 -- beside this file
    return order_owner.init(app, auth)


def __getattr__(name):
    """order_today.OWNER_HTML (order_flow puts it on his page; purchase_return finds it there) is order_owner's."""
    if name == "OWNER_HTML":
        import order_owner                                       # noqa: PLC0415
        return order_owner.OWNER_HTML
    raise AttributeError(name)

def main(argv):
    if len(argv) >= 2 and argv[1] == "tick":
        con = sqlite3.connect(DB_DEFAULT, timeout=60)
        try:
            print("%s S1005 tick: %s" % (now_iso(), tick(con)))
        finally:
            con.close()
        return 0
    print("usage: order_today.py tick")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))

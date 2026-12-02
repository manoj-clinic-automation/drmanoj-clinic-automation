#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# =============================================================================
#  order_today.py  ·  v1.0  ·  kit S1005_SYSTEM_ORDER_SCREENS  ·  Sanjeevni session 564  ·  29-Nov-2026
#  K-B2 of S558_KB_DESIGN (D1150, the owner's mock-up https://claude.ai/artifact/4uZBGtGtmWGSokxCptE2kk, "Ok, proceed" 17:24 29-Nov).
#
#  THE SYSTEM'S MEDICINE ORDER OF THE DAY, ON TWO SCREENS -- one reader and one set of doors for both:
#    * the owner: the TOP section of his Purchase orders page (/finance/porders -> /finance/porders/flow), "System medicine order --
#      dated dd-mm-yyyy", compact; the rest of that page is unchanged (order_flow.owner_body, below this section).
#    * Darpan: a section of his "आज का ऑर्डर" tab, drawn by darpan_kal.html under the D1053 one list (order.source = marg_sheet).
#  What they can do (every edit goes through S997's audited doors in order_rules -- s997_set_qty / s997_remove / s997_tick / s997_add --
#  never a direct write of order_proposal.lines): − / + · ✕ · tick an optional line in or out · add a medicine · make the list final.
#  EITHER of them makes it final (D1137). BEFORE the switch (K-C: order.source = system) a final is a SHADOW final: kept in
#  order_sysfinal (a snapshot of the list as it stood), compared, and nothing else -- reception's WhatsApp still follows Darpan's
#  Marg sheet (order_d1053). After a final the list takes no more edits here.
#  F-1804 (his ruling: no empty or held zero-line rows; mirror S644): a dealer's row the 12:50 re-make did not make again (S644 keeps a
#  row whose dealer left the plan, S997 the row of a dealer now all-optional) is marked "not on the newest list" on both screens; the
#  owner may "Drop this dealer today" -- the row is set held WITH its lines (never emptied, never deleted), audited in order_sysorder_act.
#  Pushes (to the owner only, setting sysorder.push_to): the list is ready (from 09:00) · not final at 11:00 · made final by Darpan --
#  each opens /finance/porders#today. Run by cron # S1005_ORDER_PUSH (python3 order_today.py tick).
#  Read only on everything else: order_d1053 (the old-line questions, for his side column), order_sheet (Darpan's Marg sheet compared),
#  the spine (Marg's purchases up to), order_scan_tie (scanned bills not yet in Marg -- the shelf line).
#  Fail-soft: any fault here leaves his page and Darpan's tab exactly as before (the callers wrap every call).
#  Switch: sysorder.on (1). 0 = the section is not drawn and every door answers 409 off.
#  No phone number, no patient detail is read or printed here.
#  S1010_SYSORDER_FIRST (30-Nov-2026, session 567; D1155 b, F-1824, F-1825): his section shows EVERY line in one table (a dealer row
#  above its lines; filters All / Changed / Low shelf / Old / Optional; a find box) -- no dealer to open; the order sheet to print
#  (sheet_html: GET /finance/porders/today/sheet for him, /finance/darpan/kal/order/sheet on Darpan's tab); an optional line
#  nobody ticked now says so (it read 'optional · ticked').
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
def _rows(con, day):
    out = []
    for r in con.execute("SELECT id, supplier_norm, vendor, kind, status, lines, reason, prepared_at FROM order_proposal WHERE day=? "
                         "AND status IN ('open','held') AND kind IN ('fixed','interim') ORDER BY vendor, CASE kind WHEN 'fixed' THEN 0 ELSE 1 END, id",
                         (day,)):
        out.append(dict(id=r[0], supplier_norm=r[1], vendor=r[2], kind=r[3], status=r[4], lines=_js(r[5]), reason=r[6] or "", prepared_at=r[7] or ""))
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


def _payload(con, viewer="owner", who="", light=False):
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


def _count(con):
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


payload = _rowed(_payload)
count = _rowed(_count)


# ------------------------------------------------------------------ the doors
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


items = _rowed(_items)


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


def _act(con, viewer, who, b):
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


act = _rowed(_act)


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


# ------------------------------------------------------------------ the pushes (owner only)
def _sent(con, day, kind):
    return bool(con.execute("SELECT 1 FROM order_sysorder_push WHERE day=? AND kind=?", (day, kind)).fetchone())


def _push(con, day, kind, title, body):
    if setting(con, "sysorder.push") != "1" or _sent(con, day, kind):
        return 0, 0
    OR = _or()
    to = [x.strip().lower() for x in setting(con, "sysorder.push_to").split(",") if x.strip()]
    payload_ = dict(kind="order", title=title, body=body, url=OWNER_URL, tag="s1005_" + kind, ttl=10800, renotify=True,
                    ts=int(dt.datetime.now().timestamp() * 1000))
    sent = failed = 0
    for u in to:
        try:
            s, f = OR._push(u, payload_)
            sent += int(s or 0)
            failed += int(f or 0)
        except Exception:                                        # noqa: BLE001
            failed += 1
    if sent <= 0:                                                # nobody's phone took it: not marked sent, the next tick tries again
        print("%s S1005 push %s not delivered (failed %d) -- tried again next tick" % (now_iso(), kind, failed))
        return sent, failed
    con.execute("INSERT OR IGNORE INTO order_sysorder_push (day, kind, at, sent, failed, body) VALUES (?,?,?,?,?,?)",
                (day, kind, now_iso(), sent, failed, body))
    con.commit()
    return sent, failed


def push_final(con, day):
    f = _final(con, day)
    if not f or who_kind(con, f["by"]) == "owner":
        return 0, 0
    return _push(con, day, "final", "System medicine order — final",
                 "Made final %s by %s · %d medicines · %d dealers%s" % (_hm(f["at"]), who_label(con, f["by"], "owner"), int(f["n_lines"] or 0),
                                                                          int(f["n_suppliers"] or 0),
                                                                          "" if f.get("source") == "system" else " (comparison only until the switch)"))


def tick(con, now=None):
    """The cron's pass (every 5 minutes in the morning): ready · not final at the remind time · final by Darpan. Once each a day."""
    ensure(con)
    if not on(con) or setting(con, "sysorder.push") != "1":
        return "off"
    now = now or dt.datetime.now()
    hm = now.strftime("%H:%M")
    p = payload(con, "owner", "", light=True)
    d = p["day"]
    if not p["list_exists"]:
        return "no list"
    done = []
    if hm >= setting(con, "sysorder.ready_at") and not _sent(con, d, "ready"):
        _r = _push(con, d, "ready", "System medicine order — %s" % p["ddmmyyyy"],
              "%d medicines · %d dealers — look, change, make final" % (p["n_lines"], p["n_suppliers"]))
        done.append("ready" if _r[0] > 0 else "ready-undelivered")
    if hm >= setting(con, "sysorder.remind_at") and not p["final"] and not _sent(con, d, "remind"):
        _r = _push(con, d, "remind", "System medicine order — not final yet",
              "%d medicines · %d dealers — Darpan or you" % (p["n_lines"], p["n_suppliers"]))
        done.append("remind" if _r[0] > 0 else "remind-undelivered")
    if p["final"] and p["final"]["by_kind"] != "owner" and not _sent(con, d, "final"):
        _r = push_final(con, d)
        done.append("final" if _r[0] > 0 else "final-undelivered")
    return "sent " + ",".join(done) if done else "nothing due"


# ------------------------------------------------------------------ his section on the Purchase orders page
def owner_section_html(con):
    """The placeholder and the script; the script fetches the reader. Off -> ''."""
    ensure(con)
    if not on(con):
        return ""
    return OWNER_HTML


# ------------------------------------------------------------------ S1010 (D1155 b): the printed order sheet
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


def sheet_html(con, viewer="darpan", who=""):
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


def init(app, auth):
    """Mount the owner's doors on the porders unit. auth = porders._auth -> (u, con, kind, err); the owner only."""
    from flask import Blueprint, jsonify, request                 # noqa: PLC0415
    bp = Blueprint("order_today_s1005", __name__)
    P = "/finance/porders/api/today"

    def _gate():
        u, con, kind, err = auth()
        if err:
            return None, None, err
        if kind != "owner":
            return None, None, (jsonify(ok=False, error="owner_only"), 403)
        return u, con, None

    def _who(u):
        return str(u.get("user") or u.get("login") or "").lower()

    @bp.route(P)
    def s1005_today():
        u, con, err = _gate()
        if err:
            return err
        try:
            return jsonify(**payload(con, "owner", _who(u)))
        except Exception as e:                                    # noqa: BLE001
            print("S1005 payload failed: %r" % (e,), file=sys.stderr)
            return jsonify(ok=False, error="unavailable"), 503

    @bp.route(P + "/count")
    def s1005_count():
        u, con, err = _gate()
        if err:
            return err
        try:
            return jsonify(**count(con))
        except Exception as e:                                    # noqa: BLE001
            print("S1005 count failed: %r" % (e,), file=sys.stderr)
            return jsonify(ok=False, show=False), 503

    @bp.route(P + "/items")
    def s1005_items():
        u, con, err = _gate()
        if err:
            return err
        return jsonify(**items(con, request.args.get("q") or ""))

    @bp.route(P + "/act", methods=["POST"])
    def s1005_act():
        u, con, err = _gate()
        if err:
            return err
        b = request.get_json(silent=True) or {}
        try:
            res, code = act(con, "owner", _who(u), b)
        except Exception as e:                                    # noqa: BLE001
            print("S1005 act failed: %r" % (e,), file=sys.stderr)
            try:
                con.rollback()
            except sqlite3.Error:
                pass
            return jsonify(ok=False, error="unavailable", message="Not done just now -- try again in a moment."), 503
        if code != 200:
            return jsonify(**res), code
        return jsonify(**dict(payload(con, "owner", _who(u)), done=res))

    @bp.route(P + "/healthz")
    def s1005_healthz():
        return jsonify(ok=True, module="order_today", kit=KIT, version=VERSION, s1010=True)

    @bp.route("/finance/porders/today/sheet")
    def s1010_sheet():
        u, con, err = _gate()
        if err:
            return err
        from flask import Response                                # noqa: PLC0415
        try:
            return Response(sheet_html(con, "owner", _who(u)), mimetype="text/html")
        except Exception as e:                                    # noqa: BLE001
            print("S1010 sheet failed: %r" % (e,), file=sys.stderr)
            return Response("<p>The order sheet is not available just now.</p>", status=503, mimetype="text/html")

    app.register_blueprint(bp)


OWNER_HTML = r'''<div id="today"></div><div id="s1005" style="margin:10px 0 14px;font-size:13.5px;line-height:1.4"><div style="color:#5B6168;padding:8px 0">System medicine order — loading…</div></div>
<style>
#s1005{color:#1F2328}
#s1005 .sh{display:flex;flex-wrap:wrap;align-items:center;gap:8px;border-bottom:2px solid #0F5F5F;padding-bottom:4px}
#s1005 .nb{display:inline-flex;width:24px;height:24px;border-radius:12px;background:#0F5F5F;color:#fff;font-weight:700;font-size:13px;align-items:center;justify-content:center}
#s1005 .st{font-size:17px;font-weight:700}
#s1005 .mu{color:#5B6168;font-size:12.5px}
#s1005 .chip{display:inline-flex;align-items:center;gap:5px;font-size:12.5px;border-radius:14px;padding:4px 10px}
#s1005 .cw{background:#fff;border:1px solid #D7DBDF}
#s1005 .cb{background:#E6EEF8;color:#1F4F86}
#s1005 .cg{background:#F1F4F8;color:#1F4F86}
#s1005 .co{background:#FBF1E4;color:#6E4318;font-weight:600;text-decoration:none}
#s1005 .cam{font-weight:600;color:#8A4B0A;background:#FCE3C4;border-radius:16px;padding:6px 10px}
#s1005 .cok{font-weight:600;color:#2E6B3A;background:#E5F2E8;border-radius:16px;padding:6px 10px}
#s1005 .bp{display:inline-flex;align-items:center;gap:6px;min-height:38px;padding:0 14px;border:0;border-radius:19px;background:#0F5F5F;color:#fff;font:inherit;font-weight:700;cursor:pointer}
#s1005 .bp.arm{background:#B06A12}
#s1005 .row{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:8px 0}
#s1005 .grid{display:grid;grid-template-columns:1fr 320px;gap:10px;align-items:start}
@media(max-width:900px){#s1005 .grid{grid-template-columns:1fr}}
#s1005 details.dl{background:#fff;border:1px solid #D7DBDF;border-radius:10px;overflow:hidden;margin-bottom:8px}
#s1005 details.dl>summary{padding:8px 12px;display:flex;flex-wrap:wrap;align-items:center;gap:8px;background:#EEF4F4;cursor:pointer;list-style:none}
#s1005 details.dl>summary::-webkit-details-marker{display:none}
#s1005 table{width:100%;border-collapse:collapse}
#s1005 th{font-weight:600;text-align:left;font-size:11.5px;color:#5B6168;padding:5px 8px;border-bottom:1px solid #D7DBDF;text-transform:uppercase;letter-spacing:.03em}
#s1005 td{padding:5px 8px;border-bottom:1px solid #EEF0F2;vertical-align:middle}
#s1005 .sb{width:30px;height:30px;border:1px solid #C9CDD1;border-radius:7px;background:#fff;font:inherit;padding:0;cursor:pointer}
#s1005 .xb{width:30px;height:30px;border:0;border-radius:7px;background:transparent;padding:0;display:inline-flex;align-items:center;justify-content:center;cursor:pointer}
#s1005 .xb:hover{background:#FBEAE8}
#s1005 .xb.arm{background:#F6C7C1}
#s1005 .tag{font-size:11px;font-weight:700;border-radius:5px;padding:1px 6px;margin-left:6px;white-space:nowrap}
#s1005 .t-old{color:#6E4318;background:#FBF1E4}#s1005 .t-qty{color:#1F4F86;background:#E6EEF8}#s1005 .t-added{color:#2E6B3A;background:#E5F2E8}
#s1005 .t-opt{color:#1F4F86;background:#E6EEF8}#s1005 .t-stale{color:#8A4B0A;background:#FCE3C4}
#s1005 tr.opt{background:#F7F9FC}
#s1005 .side{display:flex;flex-direction:column;gap:10px}
#s1005 .box{background:#fff;border:1px solid #D7DBDF;border-radius:10px;padding:10px 12px;display:flex;flex-direction:column;gap:6px}
#s1005 .box.am{border:2px solid #D98A2B}
#s1005 .add{display:inline-flex;align-items:center;gap:5px;min-height:30px;padding:0 10px;border:1px dashed #0F5F5F;border-radius:15px;background:#fff;color:#0F5F5F;font:inherit;font-size:12.5px;font-weight:600;cursor:pointer}
#s1005 .hit{padding:6px 8px;border-bottom:1px solid #EEF0F2;cursor:pointer}#s1005 .hit:hover{background:#EEF4F4}
#s1005 .msg{color:#9A2A1E;font-size:12.5px;font-weight:600}
#s1005 tr.gr td{background:#F6F5F1;border-bottom:1px solid #D7DBDF;padding:7px 8px}
#s1005 .flt{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin:0 0 8px}
#s1005 .fc{min-height:32px;padding:0 12px;border:1px solid #C9CDD1;border-radius:16px;background:#fff;font:inherit;font-size:12.5px;cursor:pointer}
#s1005 .fc.on{background:#0F5F5F;border-color:#0F5F5F;color:#fff}
#s1005 .fq{margin-left:auto;min-height:32px;padding:0 10px;border:1px solid #C9CDD1;border-radius:8px;font:inherit;width:230px;max-width:100%}
#s1005 .tw{background:#fff;border:1px solid #D7DBDF;border-radius:10px;overflow:auto;margin-bottom:8px}
#s1005 .bw{display:inline-flex;align-items:center;gap:6px;min-height:38px;padding:0 14px;border:1px solid #C9CDD1;border-radius:19px;background:#fff;color:#1F2328;font:inherit;font-weight:600;text-decoration:none}
</style>
<script>
(function(){
var U="/finance/porders/api/today", J=null, OPEN={}, ARM=null, ADD=null, QT=null, MSG="";
var root=document.getElementById("s1005");
function E(s){return String(s==null?"":s).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;").replace(/'/g,"&#39;");}
function A(o){return E(JSON.stringify(o));}
var IC={truck:'<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#0F5F5F" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 7h11v9H3z"></path><path d="M14 10h4l3 3v3h-7"></path><circle cx="7" cy="18" r="1.6"></circle><circle cx="17" cy="18" r="1.6"></circle></svg>',
 cart:'<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#0F5F5F" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="9" cy="20" r="1.5"></circle><circle cx="18" cy="20" r="1.5"></circle><path d="M2 3h3l2.7 12h11l2.3-8H6"></path></svg>',
 clock:'<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#8A4B0A" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><path d="M12 7v5l3 2"></path></svg>',
 tick:'<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12l5 5 9-10"></path></svg>',
 x:'<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="#9A2A1E" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"></path></svg>',
 warn:'<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#B06A12" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l10 18H2z"></path><path d="M12 10v4M12 17v.5"></path></svg>',
 print:'<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#1F2328" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 9V3h12v6"></path><rect x="4" y="9" width="16" height="8" rx="2"></rect><path d="M7 14h10v7H7z"></path></svg>',
 plus:'<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="#0F5F5F" stroke-width="2.6" stroke-linecap="round" aria-hidden="true"><path d="M12 5v14M5 12h14"></path></svg>'};
function load(){fetch(U+"?_="+Date.now(),{credentials:"same-origin",cache:"no-store"}).then(function(r){return r.json().then(function(j){return [r,j];});})
 .then(function(x){if(x[0].status===403){J=null;root.innerHTML="";return;} if(!x[0].ok||!x[1].ok)throw 0; J=x[1]; R();}).catch(function(){J=null; root.innerHTML='<div class="mu" style="padding:8px 0">System medicine order — not readable just now.</div>';});}
function post(b){MSG=""; return fetch(U+"/act",{method:"POST",credentials:"same-origin",headers:{"Content-Type":"application/json"},body:JSON.stringify(b)})
 .then(function(r){return r.json().then(function(j){return [r,j];});})
 .then(function(x){if(x[0].ok&&x[1].ok){J=x[1];}else{MSG=(x[1]&&x[1].message)||"Not done";} R(); if(!x[0].ok)load();})
 .catch(function(){MSG="Not done just now"; load();});}
window.s1005two=function(b,body){
 if(b.dataset.busy)return;
 if(ARM!==b){if(ARM&&ARM.isConnected){ARM.innerHTML=ARM.dataset.t;ARM.classList.remove("arm");}
  b.dataset.t=b.dataset.t||b.innerHTML; b.innerHTML=b.dataset.lab||"Tap again"; b.classList.add("arm"); ARM=b;
  setTimeout(function(){if(ARM===b){b.innerHTML=b.dataset.t;b.classList.remove("arm");ARM=null;}},4000); return;}
 ARM=null; b.dataset.busy="1"; post(JSON.parse(body));};
window.s1005do=function(body){post(JSON.parse(body));};
window.s1005tog=function(sn,el){if(el&&el.isConnected)OPEN[sn]=el.open;};
window.s1005add=function(){ADD=ADD===null?"":null; R(); if(ADD!==null){var i=document.getElementById("s1005q"); if(i)i.focus();}};
window.s1005type=function(v){ADD=v; clearTimeout(QT); QT=setTimeout(find,250);};
function find(){var q=(ADD||"").trim(), h=document.getElementById("s1005hits"); if(!h)return; if(q.length<3){h.innerHTML="";return;}
 fetch(U+"/items?q="+encodeURIComponent(q)+"&_="+Date.now(),{credentials:"same-origin",cache:"no-store"}).then(function(r){return r.json();}).then(function(j){
  if(!j.ok)throw 0; h.innerHTML=j.hits.length?j.hits.map(function(x){return '<div class="hit" onclick=\'s1005do('+A(JSON.stringify({do:"add",item:x.item,supplier_norm:x.supplier_norm}))+')\'><b>'+E(x.item)+'</b> <span class="mu">'+E(x.packing)+' · '+(x.supplier?E(x.supplier)+' · '+x.qty:'dealer not known')+'</span></div>';}).join(""):'<div class="mu">No medicine of that name</div>';})
 .catch(function(){h.innerHTML='<div class="mu">The search is not available just now</div>';});}
function tags(l){return (l.tags||[]).map(function(t){return '<span class="tag t-'+E(t.t)+'">'+E(t.text)+'</span>';}).join("");}
function lasts(l){if(l.days_left==null)return "";return l.days_left===0?'<b style="color:#9A2A1E">0 d</b>':(l.days_left>=14?'<b style="color:#8A4B0A">'+l.days_left+' d</b>':l.days_left+' d');}
function lineRow(b,l,can){can=can&&!l.ro; var k={supplier_norm:b.supplier_norm,item:l.item,kind:l.kind};
 var nm=l.optional?'<label style="display:inline-flex;align-items:center;gap:6px"><input type="checkbox" checked '+(can?'':'disabled ')+'style="width:16px;height:16px" onchange=\'s1005do('+A(JSON.stringify({do:"tick",on:false,supplier_norm:b.supplier_norm,item:l.item}))+')\'><b>'+E(l.item)+'</b></label>':'<b>'+E(l.item)+'</b>';
 var q=can?'<button class="sb" aria-label="Less" onclick=\'s1005do('+A(JSON.stringify(Object.assign({do:"qty",dir:-1},k)))+')\'>−</button> <b style="display:inline-block;min-width:26px;text-align:center">'+l.qty+'</b> <button class="sb" aria-label="More" onclick=\'s1005do('+A(JSON.stringify(Object.assign({do:"qty",dir:1},k)))+')\'>+</button>':'<b>'+l.qty+'</b>';
 var x=can?'<button class="xb" aria-label="Remove" data-lab="Remove?" onclick=\'s1005two(this,'+A(JSON.stringify(Object.assign({do:"remove"},k)))+')\'>'+IC.x+'</button>':'';
 return '<tr'+(l.optional?' class="opt"':'')+(l.ro?' style="opacity:.55"':'')+'><td>'+nm+tags(l)+(l.kind==="interim"?'<span class="tag t-qty">in-between order</span>':'')+'</td><td>'+E(l.shelf)+'</td><td>'+lasts(l)+'</td><td>'+q+'</td><td class="mu">'+E(l.why||"")+'</td><td>'+x+'</td></tr>';}
function optRow(b,l,can){can=can&&!b.held; return '<tr class="opt" style="color:#5B6168"><td><label style="display:inline-flex;align-items:center;gap:6px"><input type="checkbox" '+(can?'':'disabled ')+'style="width:16px;height:16px" onchange=\'s1005do('+A(JSON.stringify({do:"tick",on:true,supplier_norm:b.supplier_norm,item:l.item}))+')\'>'+E(l.item)+'</label><span class="tag t-opt">optional</span></td><td>'+E(l.shelf)+'</td><td>'+lasts(l)+'</td><td>'+l.qty+'</td><td class="mu">'+E(l.why||"")+'</td><td></td></tr>';}
function changed(c){if(!c)return "";var p=[];if(c.darpan)p.push("Darpan changed "+c.darpan);if(c.owner)p.push("you "+c.owner);return p.join(" · ");}
/* S1010 (D1155 b): every line in ONE table, a filter row and a find box -- no dealer to open */
var F="all", FQ="";
window.s1005f=function(f){F=f; R();};
window.s1005find=function(v){FQ=v; var t=document.getElementById("s1005tb"); if(t&&J) t.innerHTML=tbody(J,J.can_edit);};
function isChg(l){return (l.tags||[]).some(function(t){return t.t==="qty"||t.t==="added";});}
function isOld(l){return (l.tags||[]).some(function(t){return t.t==="old";});}
function isLow(l){return l.days_left!=null&&l.days_left<=3;}
function match(b,l,opt){var q=(FQ||"").trim().toLowerCase();
 if(q&&String(l.item||"").toLowerCase().indexOf(q)<0&&String(b.vendor||"").toLowerCase().indexOf(q)<0&&String(b.display||"").toLowerCase().indexOf(q)<0)return false;
 if(F==="changed")return !opt&&!l.ro&&isChg(l);
 if(F==="low")return !opt&&!l.ro&&isLow(l);
 if(F==="old")return !opt&&!l.ro&&isOld(l);
 if(F==="opt")return opt||!!l.optional;
 return true;}
function counts(j){var c={changed:0,low:0,old:0,rows:0,opt:0};
 j.suppliers.forEach(function(b){c.rows+=b.lines.length+b.optional.length; c.opt+=b.optional.length; b.lines.forEach(function(l){if(l.optional)c.opt++; if(l.ro)return; if(isChg(l))c.changed++; if(isLow(l))c.low++; if(isOld(l))c.old++;});});
 return c;}
function fchip(f,lab,n){return '<button class="fc'+(F===f?' on':'')+'" onclick="s1005f(\''+f+'\')">'+lab+' <b>'+n+'</b></button>';}
function grp(b,can){var sn=b.supplier_norm;
 var sub=b.n+" medicine"+(b.n===1?"":"s")+(b.n_ticked?" · "+b.n_ticked+" optional ticked":"")+(b.n_opt?" · "+b.n_opt+" optional":"")+(changed(b.changed)?" · "+changed(b.changed):"");
 return '<tr class="gr"><td colspan="6"><span style="display:inline-flex;align-items:center;gap:6px;flex-wrap:wrap">'+IC.truck+'<b>'+E(b.vendor)+'</b><span class="mu">'+E(sub)+'</span>'+
  (b.held?'<span class="tag t-stale">held — not counted'+(b.reason?' · '+E(b.reason):'')+'</span>':'')+
  (b.stale?'<span class="tag t-stale">not on the newest list ('+E(J.relist_at)+')</span>'+(can?' <button class="bp" style="min-height:28px;font-size:12px;padding:0 10px" data-lab="Tap again to drop" onclick=\'s1005two(this,'+A(JSON.stringify({do:"drop",supplier_norm:sn}))+')\'>Drop its old lines today</button>':''):'')+
  '</span></td></tr>';}
function tbody(j,can){var h="",any=false,all=(F==="all"&&!(FQ||"").trim());
 j.suppliers.forEach(function(b){var rows="";
  b.lines.forEach(function(l){if(match(b,l,false))rows+=lineRow(b,l,can);});
  b.optional.forEach(function(l){if(match(b,l,true))rows+=optRow(b,l,can);});
  if(rows||all){h+=grp(b,can)+rows; any=true;}});
 return any?h:'<tr><td colspan="6" class="mu" style="padding:12px">No line matches.</td></tr>';}
function allTable(j,can){var c=counts(j);
 return '<div class="flt">'+fchip("all","All lines",c.rows)+fchip("changed","Changed",c.changed)+fchip("low","Low shelf · 3 days or less",c.low)+fchip("old","Old · goes once",c.old)+fchip("opt","Optional",c.opt)+
  '<input class="fq" aria-label="Find a medicine or dealer" placeholder="Find a medicine or dealer" value="'+E(FQ)+'" oninput="s1005find(this.value)"></div>'+
  '<div class="tw"><table><thead><tr><th>Medicine</th><th>Shelf</th><th>Lasts</th><th>Order</th><th>Why</th><th></th></tr></thead><tbody id="s1005tb">'+tbody(j,can)+'</tbody></table></div>';}
function block(b,can){var sn=b.supplier_norm; if(!(sn in OPEN))OPEN[sn]=false;
 var sub=b.n+" medicine"+(b.n===1?"":"s")+(b.n_ticked?" · "+b.n_ticked+" optional ticked":"")+(b.n_opt?" · "+b.n_opt+" optional":"")+(changed(b.changed)?" · "+changed(b.changed):"");
 var h='<details class="dl" data-sn="'+E(sn)+'"'+(OPEN[sn]?' open':'')+' ontoggle="s1005tog(this.dataset.sn,this)"><summary>'+IC.truck+'<b>'+E(b.vendor)+'</b><span class="mu">'+E(sub)+'</span>'+
  (b.held?'<span class="tag t-stale">held — not counted'+(b.reason?' · '+E(b.reason):'')+'</span>':'')+
  (b.stale?'<span class="tag t-stale">not on the newest list ('+E(J.relist_at)+')</span>'+(can?' <button class="bp" style="min-height:28px;font-size:12px;padding:0 10px" data-lab="Tap again to drop" onclick=\'event.preventDefault();s1005two(this,'+A(JSON.stringify({do:"drop",supplier_norm:sn}))+')\'>Drop its old lines today</button>':''):'')+
  '<span style="margin-left:auto;font-size:12px;color:#0F5F5F">'+(OPEN[sn]?'▾':'▸')+'</span></summary>';
 h+='<table><thead><tr><th>Medicine</th><th>Shelf</th><th>Lasts</th><th>Order</th><th>Why</th><th></th></tr></thead><tbody>';
 b.lines.forEach(function(l){h+=lineRow(b,l,can);}); b.optional.forEach(function(l){h+=optRow(b,l,can);});
 return h+'</tbody></table></details>';}
function snapBlock(s){return '<details class="dl"><summary>'+IC.truck+'<b>'+E(s.vendor)+'</b><span class="mu">'+s.lines.length+' medicines</span></summary><table><tbody>'+
 s.lines.map(function(l){return '<tr><td><b>'+E(l.item)+'</b></td><td>'+l.qty+'</td></tr>';}).join("")+'</tbody></table></details>';}
function cmpFold(c){if(!c)return "";var L=function(a,f){return a.map(function(r){return '<div>'+E(r.item)+' <span class="mu">'+E(r.supplier||"")+' · '+E(f(r))+'</span></div>';}).join("")||'<div class="mu">none</div>';};
 return '<details class="dl"><summary><b>Side by side with Darpan\'s Marg sheet</b><span class="mu">until the switch · both '+c.both.length+' · only his sheet '+c.only_sheet.length+' · only the system '+c.only_system.length+(c.at?' · compared '+E(c.at):'')+'</span></summary><div style="padding:8px 12px;display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:10px">'+
 '<div><b>Both</b>'+L(c.both,function(r){return "sheet "+r.sheet+" · system "+r.system;})+'</div><div><b>Only his sheet</b>'+L(c.only_sheet,function(r){return r.sheet;})+'</div><div><b>Only the system</b>'+L(c.only_system,function(r){return r.system;})+'</div></div></details>';}
function side(j){var h='',o=j.old||{n:0,rows:[]};
 h+='<div id="s1005old" class="box'+(o.n?' am':'')+'"><div style="display:flex;align-items:center;gap:6px;font-weight:700">'+IC.warn+'Old medicines — Darpan decides ('+o.n+')</div>';
 h+=o.rows.length?o.rows.map(function(r){return '<div style="font-size:12.5px"><b>'+E(r.item)+' · '+E(r.qty)+'</b>'+(r.short?'<span class="tag t-stale">short</span>':'')+'<br><span class="mu">'+E(r.vendor)+(r.day?' · '+E(r.day):'')+(r.age!=null?' · '+r.age+' d':'')+(r.note?' · '+E(r.note):'')+'</span></div>';}).join(""):'<div class="mu">None waiting.</div>';
 h+='<div class="mu" style="font-size:11.5px">He decides these on his tab (Add to the order · Out of stock · Not needed).</div></div>';
 var c=j.covered||[];
 h+='<div class="box"><div style="display:flex;align-items:center;gap:6px;font-weight:700;color:#2E6B3A">'+IC.tick+'Goes once — old line already on today\'s list</div>'+(c.length?c.map(function(x){return '<div style="font-size:12.5px"><b>'+E(x.item)+'</b> · '+E(x.vendor)+' · '+E(x.qty)+(x.old_qty!=null&&String(x.old_qty)!==String(x.qty)?' (old line was '+E(x.old_qty)+')':'')+'</div>';}).join(""):'<div class="mu">None today.</div>')+'</div>';
 h+='<div class="box"><b>After final</b><div class="mu">'+(j.switched?'Reception\'s WhatsApp opens · this section folds to one line.':'Until the switch this is a comparison: reception still orders from Darpan\'s Marg sheet. This section folds to one line.')+'</div></div>';
 return h;}
function shelfTxt(s){if(!s)return "";var t="Shelf = Marg to "+(s.sales_through||s.upto||"?");if(s.bills&&s.bills.length)t+=" + "+s.bills.length+" scanned bill"+(s.bills.length===1?"":"s")+" ("+s.bills.map(function(b){return b.vendor+" "+b.date;}).join(" · ")+")";return t;}
function R(){var j=J; if(!j||!j.on){root.innerHTML="";return;}
 var head='<div class="sh"><span class="nb">1</span>'+IC.cart+'<span class="st">System medicine order — dated '+E(j.ddmmyyyy)+'</span><span class="mu">'+E(j.weekday)+(j.made_at?' · made '+E(j.made_at):'')+(j.relist_at?' · made again '+E(j.relist_at):'')+' · folds to one line once final</span>';
 if(!j.list_exists){root.innerHTML=head+'</div><div class="mu" style="padding:8px 0">No system list today'+(j.made_at?'':' yet')+'.</div>';return;}
 if(j.final){var f=j.final;
  root.innerHTML=head+'</div><details class="dl" style="margin-top:8px"><summary><span class="cok">'+IC.tick+' Final '+E(f.hm)+' by '+E(f.by_label)+'</span><span class="mu">'+f.n_lines+' medicines · '+f.n_suppliers+' dealers'+(f.source==="system"?'':' · comparison only until the switch — reception follows Darpan\'s Marg sheet')+'</span></summary><div style="padding:8px 12px">'+
   (f.snapshot||[]).map(snapBlock).join("")+cmpFold(j.cmp)+'</div></details><div style="margin:6px 0">'+'<a class="bw" href="/finance/porders/today/sheet" target="_blank" rel="noopener">'+IC.print+'Print order sheet</a>'+'</div>'; return;}
 var can=j.can_edit;
 head+='<span style="margin-left:auto;display:flex;align-items:center;gap:8px"><span class="cam">'+IC.clock+' Not final — Darpan or you</span>'+'<a class="bw" href="/finance/porders/today/sheet" target="_blank" rel="noopener">'+IC.print+'Print order sheet</a>'+
  (can?'<button class="bp" data-lab="Tap again to make final" onclick=\'s1005two(this,'+A(JSON.stringify({do:"final"}))+')\'>'+IC.tick+'Make final</button>':'')+'</span></div>';
 var ch=[], c=j.changed||{};
 var chips='<div class="row"><span class="chip cw"><b>'+j.n_lines+'</b> medicines · <b>'+j.n_suppliers+'</b> dealers</span>';
 if(c.darpan||c.owner||c.other)chips+='<span class="chip cb">Changed: Darpan <b>'+(c.darpan||0)+'</b> · you <b>'+(c.owner||0)+'</b>'+(c.other?' · others <b>'+c.other+'</b>':'')+'</span>';
 if(j.optional_n)chips+='<span class="chip cg">Optional <b>'+j.optional_n+'</b> · ticked <b>'+j.ticked_n+'</b></span>';
 if(j.old&&j.old.n)chips+='<a class="chip co" href="#s1005old">'+j.old.n+' old medicine'+(j.old.n===1?'':'s')+' wait Darpan\'s decision ›</a>';
 chips+='<span class="mu" style="margin-left:auto">'+E(shelfTxt(j.shelf))+'</span></div>';
 var note=j.switched?'':'<div class="mu" style="margin:-2px 0 8px">Until the switch, Darpan\'s Marg sheet decides what reception orders; this list runs beside it and is compared. Darpan or you can change it and make it final.</div>';
 var left=allTable(j,can);   /* S1010: every line in one table */
 left+='<div style="margin:0 0 8px">'+(can?'<button class="add" onclick="s1005add()">'+IC.plus+'Add a medicine</button>':'')+
  (ADD!==null?'<div style="margin-top:6px;background:#fff;border:1px solid #D7DBDF;border-radius:10px;padding:8px"><input id="s1005q" value="'+E(ADD)+'" oninput="s1005type(this.value)" placeholder="Three letters of the medicine…" style="width:100%;box-sizing:border-box;padding:7px 9px;border:1px solid #C9CDD1;border-radius:8px;font:inherit"><div id="s1005hits"></div></div>':'')+'</div>';
 left+=cmpFold(j.cmp);
 root.innerHTML=head+(MSG?'<div class="msg">'+E(MSG)+'</div>':'')+chips+note+'<div class="grid"><div>'+left+'</div><div class="side">'+side(j)+'</div></div>';
 if(ADD!==null&&ADD.length>=3)find();}
load();
if(location.hash==="#today"){setTimeout(function(){var t=document.getElementById("today");if(t)t.scrollIntoView();},300);}
})();
</script>
'''


# ---- S1027_ORDER_CROSSCHECK (01-Dec-2026, Sanjeevni session 583; D1193, D1194 -- K-B1, mock-up v7 "ok" 06:16 IST) -------------------------
#  order_road.py beside this file holds the day's road. On an order day with the system's list and NO Marg sheet of today
#  (order_road.mode 'system'), "make final" IS the OK: Darpan (his tab) or the doctor (his page) sends the list to reception through
#  order_road.ok -- every decision answered first. After the OK the list shows the rows it sent (darpan_ok) as the final; the doctor may
#  take the OK back while nothing has been ordered from it (do: undo). The pushes go to each person in their own words and to their own
#  page: the list is ready (sysorder.ready_at) -- the doctor and Darpan; no OK and no Marg sheet by sysorder.remind_at -- both; Darpan's
#  OK -- the doctor; the list reached reception -- reception (order.notice_to less Darpan and the doctor). A day with a Marg sheet of
#  today: every screen, door and push as before (the shadow final), except that the 'not final' reminder is no longer sent on it.
#  Any fault in this block: the S1005/S1010 behaviour.
MSG_HI.update({"pending": "पहले ऊपर के फ़ैसले।", "sheet_today": "आज Marg की सूची आ गई — उसी से पक्का कीजिए।",
               "rules_pending": "डॉक्टर साहब के नियम अभी बाकी हैं।", "already": "ऑर्डर OK हो चुका है।"})
S1027_PUSH_DARPAN_URL = "/finance/darpan/kal#order"


def _s1027_ro():
    import order_road                                            # noqa: PLC0415 -- beside this file
    return order_road


_s1027_rows_before = _rows


def _rows(con, day):                                             # noqa: F811 -- S1027: after the OK, the rows it sent
    out = _s1027_rows_before(con, day)
    try:
        R = _s1027_ro()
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


_s1027_payload_before = _payload


def _payload(con, viewer="owner", who="", light=False):          # noqa: F811 -- S1027: the road for the two screens
    out = _s1027_payload_before(con, viewer, who, light)
    if light or not out.get("on"):
        return out
    try:
        st = _s1027_ro().tab_state(con, viewer, who)
        if st:
            out["road"] = st
    except Exception as e:                                       # noqa: BLE001
        print("S1027 road state failed: %r" % (e,), file=sys.stderr)
    return out


payload = _rowed(_payload)
_s1027_act_before = _act


def _act(con, viewer, who, b):                                   # noqa: F811 -- S1027: final on a system day = the OK; undo (the owner)
    do = str((b or {}).get("do") or "")
    if do not in ("final", "ok", "undo"):
        return _s1027_act_before(con, viewer, who, b)
    try:
        R = _s1027_ro()
        R.ensure(con)
        m = R.mode(con)
    except Exception as e:                                       # noqa: BLE001
        print("S1027 mode failed: %r" % (e,), file=sys.stderr)
        return _s1027_act_before(con, viewer, who, b) if do == "final" else _err("unavailable", viewer, 503, "Not done just now.")
    if do == "undo":
        if viewer != "owner" or who_kind(con, who) != "owner":
            return _err("bad", viewer, 403, "Only the owner takes the OK back.")
        return R.undo(con, str(who or "").strip())
    if do == "final" and m != "system":
        return _s1027_act_before(con, viewer, who, b)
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


act = _rowed(_act)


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


def push_final(con, day):                                        # noqa: F811 -- S1027: the OK in its own words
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


def tick(con, now=None):                                         # noqa: F811 -- S1027: each person in their words, to their own page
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
    R = _s1027_ro()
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


_s1027_sheet_before = sheet_html


def sheet_html(con, viewer="darpan", who=""):                    # noqa: F811 -- S1027: the sheet's last line names the OK
    h = _s1027_sheet_before(con, viewer, who)
    try:
        if _s1027_ro().mode(con) == "system":
            h = h.replace("फिर 'सिस्टम सूची पक्की करो'", "फिर 'OK karo'").replace("then Make final.", "then OK — it goes to reception.")
    except Exception:                                            # noqa: BLE001
        pass
    return h


S1027_OWNER_PATCH = (
    (r'''function R(){var j=J;''',
     r'''function s27fin(j){var r=j.road; if(!(r&&r.mode==="system"))return '<button class="bp" data-lab="Tap again to make final" onclick=\'s1005two(this,'+A(JSON.stringify({do:"final"}))+')\'>'+IC.tick+'Make final</button>';
 if(r.pending)return '<button class="bp" disabled style="opacity:.55;cursor:default">'+IC.tick+'OK — '+(r.pending>0?r.pending+' decision'+(r.pending===1?'':'s')+' first':'decisions not readable')+'</button>';
 return '<button class="bp" data-lab="Tap again to send to reception" onclick=\'s1005two(this,'+A(JSON.stringify({do:"final"}))+')\'>'+IC.tick+'OK — send to reception</button>';}
function s27note(j){var n=j.road.pending; return '<div class="mu" style="margin:-2px 0 8px">No Marg sheet today: the OK (Darpan\'s or yours) sends this list to reception — until then nothing goes to any dealer'+(n>0?' · first '+n+' decision'+(n===1?'':'s')+' on Darpan\'s tab':'')+'.</div>';}
function s27after(j){var r=j.road; if(!r||r.mode!=="ok")return ""; var h="";
 if(r.sheet_after)h+='<div class="msg" style="margin:6px 0">A Marg sheet came at '+E(r.sheet_after)+', after the OK — it is not ordered. To order from the sheet instead, take the OK back while nothing is ordered.</div>';
 if(r.can_undo)h+='<div style="margin:6px 0"><button class="bw" data-lab="Tap again to take the OK back" onclick=\'s1005two(this,'+A(JSON.stringify({do:"undo"}))+')\'>Take the OK back</button></div>';
 return h;}
function R(){var j=J;'''),
    (r"""IC.clock+' Not final — Darpan or you</span>'""",
     r"""IC.clock+(j.road&&j.road.mode==="system"?' Not OK yet — nothing has gone to any dealer':' Not final — Darpan or you')+'</span>'"""),
    (r'''(can?'<button class="bp" data-lab="Tap again to make final" onclick=\'s1005two(this,'+A(JSON.stringify({do:"final"}))+')\'>'+IC.tick+'Make final</button>':'')''',
     r'''(can?s27fin(j):'')'''),
    (r'''var note=j.switched?'':''', r'''var note=(j.road&&j.road.mode==="system")?s27note(j):j.switched?'':'''),
    (r'''(f.source==="system"?'':''', r'''(f.source==="darpan"?' · OK — sent to reception':f.source==="system"?'':'''),
    (r''''</div></details><div style="margin:6px 0">'+'<a class="bw" href="/finance/porders/today/sheet"''',
     r''''</div></details>'+s27after(j)+'<div style="margin:6px 0">'+'<a class="bw" href="/finance/porders/today/sheet"'''),
    (r'''(j.switched?'Reception''', r'''(j.switched||(j.road&&j.road.mode==="system")?'Reception'''),
)


def _s1027_owner_html(src):
    """Every anchor must be there exactly once, else his page is left exactly as it was (and the walk says so)."""
    out = src
    for a, b in S1027_OWNER_PATCH:
        if out.count(a) != 1:
            print("S1027 owner page anchor missing: %r" % a[:50], file=sys.stderr)
            return src
        out = out.replace(a, b)
    return out


S1027_OWNER_PATCHED = False
_s1027_owner = _s1027_owner_html(OWNER_HTML)
if _s1027_owner != OWNER_HTML:
    OWNER_HTML = _s1027_owner
    S1027_OWNER_PATCHED = True
# ---- S1027 end ----------------------------------------------------------------------------------------------------------------------------


# ---- S1033_ORDER_SHEET_CHECK (01-Dec-2026, Sanjeevni session 585; K-B2 of S581_KB_BUILD_PLAN, D1193, D1197) --------------------------------
#  order_sheetcheck.py beside this file. (1) A day whose system list is CLOSED (the owner's "Close today's system list", or Darpan's final of
#  his Marg sheet) shows no list on either screen, no portal box, no push. (2) The cron's tick also judges today's Marg sheets (so Darpan's
#  check is ready when he opens his tab) and opens an asked "Out of stock" hold older than s1033.hold_days. (3) His Purchase orders page
#  gains, below the system order (appended to OWNER_HTML), "Today's order — how it came together": the came-by table, the match bar, the held items with Release,
#  and "Close today's system list" (GET/POST /finance/porders/api/today/s1033, the owner only). Off (s1033.on = 0) or any fault: as before.
#  This block stands BEFORE main(): the cron runs this file as a script (F-1886).
def _s1033_sc():
    import order_sheetcheck                                      # noqa: PLC0415 -- beside this file
    return order_sheetcheck


_s1033_rows_before = _rows


def _rows(con, day):                                             # noqa: F811 -- S1033: a closed day has no list
    try:
        if _s1033_sc().is_closed(con, day):
            return []
    except Exception as e:                                       # noqa: BLE001
        print("S1033 closed check failed: %r" % (e,), file=sys.stderr)
    return _s1033_rows_before(con, day)


_s1033_payload_before = _payload


def _payload(con, viewer="owner", who="", light=False):          # noqa: F811 -- S1033
    out = _s1033_payload_before(con, viewer, who, light)
    try:
        if not out.get("on"):
            return out
        SC = _s1033_sc()
        cr = SC.closed_row(con, out.get("day")) if SC.setting(con, "s1033.on") == "1" else None
        if cr:
            out.update(suppliers=[], n_lines=0, n_suppliers=0, list_exists=False, optional_n=0, ticked_n=0, can_edit=False,
                       closed=dict(at=_hm(cr["at"]), by=cr["by"], auto=(cr["by"] == "auto")))
            out.pop("road", None)
    except Exception as e:                                       # noqa: BLE001
        print("S1033 payload failed: %r" % (e,), file=sys.stderr)
    return out


payload = _rowed(_payload)
_s1033_count_before = _count


def _count(con):                                                 # noqa: F811 -- S1033: no portal box on a closed day
    try:
        if _s1033_sc().is_closed(con):
            return dict(ok=True, show=False)
    except Exception as e:                                       # noqa: BLE001
        print("S1033 count check failed: %r" % (e,), file=sys.stderr)
    return _s1033_count_before(con)


count = _rowed(_count)
_s1033_tick_before = tick


def tick(con, now=None):                                         # noqa: F811 -- S1033: judge today's sheets, open old holds, then as before
    extra = []
    try:
        SC = _s1033_sc()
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
    r = _s1033_tick_before(con, now)
    return (r + " · " + " · ".join(extra)) if extra else r


S1033_OWNER_HTML = r'''<div id="s1033" style="margin:4px 0 16px;font-size:13.5px;line-height:1.4"></div>
<style>
#s1033{color:#1F2328}
#s1033 .sh{display:flex;flex-wrap:wrap;align-items:center;gap:8px;border-bottom:2px solid #0F5F5F;padding-bottom:4px;margin-top:6px}
#s1033 .st{font-size:17px;font-weight:700}#s1033 .mu{color:#5B6168;font-size:12.5px}
#s1033 .tiles{display:flex;flex-wrap:wrap;gap:8px;margin:8px 0}
#s1033 .tile{background:#fff;border:1px solid #D7DBDF;border-radius:10px;padding:6px 12px;min-width:110px}
#s1033 .tile b{display:block;font-size:20px}
#s1033 .bar{height:12px;background:#EEF0F2;border-radius:6px;overflow:hidden;margin:4px 0}#s1033 .bar i{display:block;height:100%;background:#5DA9E9}
#s1033 .days{display:flex;flex-wrap:wrap;gap:6px;margin:4px 0 8px}
#s1033 .day{font-size:12px;border:1px solid #D7DBDF;border-radius:8px;padding:3px 8px;background:#fff}#s1033 .day.edge{opacity:.55}
#s1033 table{width:100%;border-collapse:collapse;background:#fff;border:1px solid #D7DBDF;border-radius:10px;overflow:hidden;margin:6px 0 10px}
#s1033 th{font-weight:600;text-align:left;font-size:11.5px;color:#5B6168;padding:5px 8px;border-bottom:1px solid #D7DBDF;text-transform:uppercase;letter-spacing:.03em}
#s1033 td{padding:5px 8px;border-bottom:1px solid #EEF0F2;vertical-align:middle}
#s1033 .tg{font-size:11.5px;font-weight:600;border-radius:5px;padding:1px 6px;margin-right:4px;white-space:nowrap;display:inline-block}
#s1033 .amber{color:#6E4318;background:#FBF1E4}#s1033 .sky{color:#1F4F86;background:#E6EEF8}#s1033 .grey{color:#555;background:#EEEEEE}#s1033 .green{color:#2E6B3A;background:#E5F2E8}
#s1033 .bw{display:inline-flex;align-items:center;gap:6px;min-height:34px;padding:0 12px;border:1px solid #C9CDD1;border-radius:17px;background:#fff;color:#1F2328;font:inherit;font-weight:600;cursor:pointer}
#s1033 .bw.arm{background:#F6E2C1;border-color:#B06A12}
#s1033 .msg{color:#9A2A1E;font-size:12.5px;font-weight:600}
</style>
<script>
(function(){
var U="/finance/porders/api/today/s1033", J=null, ARM=null, MSG="";
var root=document.getElementById("s1033");
function E(s){return String(s==null?"":s).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;").replace(/'/g,"&#39;");}
function A(o){return E(JSON.stringify(o));}
function load(){fetch(U+"?_="+Date.now(),{credentials:"same-origin",cache:"no-store"}).then(function(r){return r.json().then(function(j){return [r,j];});})
 .then(function(x){if(!x[0].ok||!x[1].ok){J=null;root.innerHTML="";return;} J=x[1]; R();}).catch(function(){J=null;root.innerHTML="";});}
function post(b){MSG=""; return fetch(U+"/act",{method:"POST",credentials:"same-origin",headers:{"Content-Type":"application/json"},body:JSON.stringify(b)})
 .then(function(r){return r.json().then(function(j){return [r,j];});})
 .then(function(x){if(x[0].ok&&x[1].ok){J=x[1];}else{MSG=(x[1]&&x[1].message)||"Not done";} R(); if(b.do==="close"||b.do==="reopen"){try{location.reload();}catch(e){}}})
 .catch(function(){MSG="Not done just now"; load();});}
window.s1033two=function(b,body){
 if(b.dataset.busy)return;
 if(ARM!==b){if(ARM&&ARM.isConnected){ARM.innerHTML=ARM.dataset.t;ARM.classList.remove("arm");}
  b.dataset.t=b.dataset.t||b.innerHTML; b.innerHTML=b.dataset.lab||"Tap again"; b.classList.add("arm"); ARM=b;
  setTimeout(function(){if(ARM===b){b.innerHTML=b.dataset.t;b.classList.remove("arm");ARM=null;}},4000); return;}
 ARM=null; b.dataset.busy="1"; post(JSON.parse(body));};
window.s1033do=function(body){post(JSON.parse(body));};
function R(){var j=J; if(!j||!j.on){root.innerHTML="";return;}
 var h='<div class="sh"><span class="st">Today\'s order — how it came together ('+E(j.ddmm)+')</span></div>';
 if(j.note)h+='<div class="mu" style="margin:4px 0">'+E(j.note)+'</div>';
 if(MSG)h+='<div class="msg">'+E(MSG)+'</div>';
 var c=j.counts||{};
 if(j.rows.length)h+='<div class="tiles"><div class="tile"><b>'+(c.ordered||0)+'</b>Ordered today</div><div class="tile"><b>'+(c.both||0)+'</b>In both lists</div><div class="tile"><b>'+(c.darpan_only||0)+'</b>Darpan only</div><div class="tile"><b>'+(c.ticked||0)+'</b>System, ticked</div><div class="tile"><b>'+(c.left||0)+'</b>System, left out</div></div>';
 var m=j.match||[], sc=j.score||{};
 if(m.length){var t=m[0], p=t.pct||0;
  h+='<div style="margin:6px 0 2px"><b>How far the system\'s list matches Darpan\'s order — '+E(t.ddmm)+': '+t.x+' of '+t.y+(t.pct!=null?' · '+t.pct+'%':'')+'</b>'+(t.edge?' <span class="mu">(month edge — not scored)</span>':'')+'</div><div class="bar"><i style="width:'+p+'%"></i></div>';
  h+='<div class="days">'+m.map(function(d){return '<span class="day'+(d.edge?' edge':'')+'" title="'+(d.edge?'month edge — not scored':'')+'">'+E(d.ddmm)+' · '+d.x+'/'+d.y+(d.pct!=null?' · '+d.pct+'%':'')+(d.edge?' · edge':'')+'</span>';}).join("")+'</div>';
  if(sc.y)h+='<div class="mu">Scored over '+sc.days+' sheet days (month edges and braces left out): '+sc.x+' of '+sc.y+' · '+Math.round(100*sc.x/sc.y)+'%.</div>';}
 if(j.rows.length){h+='<table><tr><th>Medicine</th><th>Dealer</th><th>Qty</th><th>Came by</th><th>Status</th></tr>';
  j.rows.forEach(function(r){var tick=r.xid?'<label style="display:inline-flex;align-items:center;gap:5px;margin-right:6px"><input type="checkbox" '+(r.ticked?'checked ':'')+(r.status.indexOf("Sent")===0||r.status.indexOf("WhatsApp")===0?'disabled ':'')+'onchange=\'s1033do('+A(JSON.stringify({do:"tick",id:r.xid,on:!r.ticked}))+')\'></label>':'';
   h+='<tr><td>'+tick+E(r.item)+'</td><td>'+E(r.vendor)+'</td><td>'+E(r.qty)+'</td><td>'+r.came.map(function(x){return '<span class="tg '+E(x[0])+'">'+E(x[1])+'</span>';}).join("")+'</td><td>'+E(r.status)+'</td></tr>';});
  h+='</table>';}
 var hd=j.held||[];
 if(hd.length){h+='<div style="margin:8px 0 2px"><b>Held items (Out of stock) — yours only</b></div><table><tr><th>Medicine</th><th>Held since</th><th>Darpan ordered it since</th><th></th></tr>';
  hd.forEach(function(x){h+='<tr><td>'+E(x.item)+(x.vendor?' <span class="mu">'+E(x.vendor)+'</span>':'')+'</td><td>'+E(x.since)+(x.status==="stop"?' <span class="mu">(you stopped it)</span>':'')+'</td><td>'+(x.n_since?x.n_since+' time'+(x.n_since===1?'':'s'):'—')+'</td><td><button class="bw" data-lab="Tap again to release" onclick=\'s1033two(this,'+A(JSON.stringify({do:"release",id:x.id}))+')\'>Release</button>'+(x.opens?' <span class="mu">opens by itself '+E(x.opens)+'</span>':'')+'</td></tr>';});
  h+='</table>';}
 if(j.closed)h+='<div class="mu" style="margin:6px 0">Today\'s system list is closed ('+(j.closed.by==="auto"?'Darpan\'s Marg sheet made final':'by you')+' '+E(j.closed.at)+') — the record is kept.</div>'+(j.can_reopen?'<button class="bw" data-lab="Tap again to open it" onclick=\'s1033two(this,'+A(JSON.stringify({do:"reopen"}))+')\'>Open it again</button>':'');
 else if(j.can_close)h+='<div style="margin:6px 0"><button class="bw" data-lab="Tap again to close today\'s list" onclick=\'s1033two(this,'+A(JSON.stringify({do:"close"}))+')\'>✕ Close today\'s system list</button> <span class="mu">For a day nobody uses it. It leaves every screen at once; the record is kept.</span></div>';
 root.innerHTML=h;}
load();
})();
</script>'''
OWNER_HTML = OWNER_HTML + S1033_OWNER_HTML                       # S1033: his came-by section rides the system order's own section (order_flow
S1033_OWNER_PATCHED = True                                       # inserts OWNER_HTML; purchase_return finds it and adds its own after it)


_s1033_init_before = init


def init(app, auth):                                             # noqa: F811 -- S1033: + the owner's two doors
    _s1033_init_before(app, auth)
    from flask import Blueprint, jsonify, request                 # noqa: PLC0415
    bp = Blueprint("order_today_s1033", __name__)
    P = "/finance/porders/api/today/s1033"

    def _gate():
        u, con, kind, err = auth()
        if err:
            return None, None, err
        if kind != "owner":
            return None, None, (jsonify(ok=False, error="owner_only"), 403)
        return u, con, None

    def _view(con):
        rf = con.row_factory
        con.row_factory = sqlite3.Row
        try:
            return _s1033_sc().owner_view(con)
        finally:
            con.row_factory = rf

    @bp.route(P)
    def s1033_view():
        u, con, err = _gate()
        if err:
            return err
        try:
            return jsonify(**_view(con))
        except Exception as e:                                    # noqa: BLE001
            print("S1033 owner view failed: %r" % (e,), file=sys.stderr)
            try:
                con.rollback()                                    # nothing half-written left on the request's connection (second look S4)
            except sqlite3.Error:
                pass
            return jsonify(ok=False, error="unavailable"), 503

    @bp.route(P + "/act", methods=["POST"])
    def s1033_act():
        u, con, err = _gate()
        if err:
            return err
        b = request.get_json(silent=True) or {}
        who = str(u.get("user") or u.get("login") or "").lower()
        rf = con.row_factory
        try:
            con.row_factory = sqlite3.Row
            res, code = _s1033_sc().act(con, "owner", who, b)
        except Exception as e:                                    # noqa: BLE001
            print("S1033 owner act failed: %r" % (e,), file=sys.stderr)
            try:
                con.rollback()
            except sqlite3.Error:
                pass
            return jsonify(ok=False, error="unavailable", message="Not done just now -- try again in a moment."), 503
        finally:
            con.row_factory = rf
        if code != 200:
            return jsonify(**res), code
        try:
            return jsonify(**dict(_view(con), done=res))
        except Exception:                                         # noqa: BLE001
            return jsonify(ok=True, done=res)

    app.register_blueprint(bp)
# ---- S1033 end ----------------------------------------------------------------------------------------------------------------------------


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



# ---- S1081_DARPAN_DROP (02-Dec-2026, Sanjeevni session 602; the owner's word 14:29 IST: "Yes ... removing a dealer's last medicine does
#  not come to me for approval. It stays with Darpan only.") ---------------------------------------------------------------------------
#  Darpan's ✕ on a dealer's LAST medicine of today's system order (S644 refuses it: 'last_line', "इस सप्लायर की आख़िरी दवा नहीं हट
#  सकती") now takes that dealer off today's order: the row is set held WITH its lines (never emptied, never deleted -- F-1804's Drop),
#  audited in order_sysorder_act as 'drop' by Darpan. No approval asked of anyone. Reception's cards and the OK read open rows only, so
#  nothing of that dealer goes today. Every other answer of the door is as before. Switch: setting sysorder.darpan_drop (0 = as before).
#  Any fault: the old answer ('last_line') stands.
KIT_S1081 = "S1081_DARPAN_DROP_RETURNS"
MSG_HI_S1081 = "✓ इस डीलर का आज का ऑर्डर हटा दिया"
_s1081_act_before = _act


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


def _act(con, viewer, who, b):                                   # noqa: F811 -- S1081: Darpan's last medicine takes the dealer off today
    res, code = _s1081_act_before(con, viewer, who, b)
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


act = _rowed(_act)
# ---- S1081 end ------------------------------------------------------------------------------------------------------------------------


# ---- S1084_OK_NOT_HELD (02-Dec-2026, Sanjeevni session 603; the owner 16:29 IST) ---------------------------------------------------------
#  His Purchase orders page on a day Darpan's Marg sheet is in (the Marg-sheet road, D1053 live, the sheet not yet OK'd): the system
#  list's own "Make final" only made a comparison copy of the system list (02-Dec 15:57: 3 system lines; Darpan's 3 Yuvika braces never
#  in it). Now that button reads "OK — Darpan's order (<sheet time>) to reception" and does exactly Darpan's OK (order_d1053.make_final --
#  the sheet's cards + his ticked system lines go, the system list closes itself, S1033). A comparison copy made earlier that day is set
#  aside on his page (kept in order_sysfinal, not shown) so the button is there. On the system road, after Darpan's OK, or with no sheet
#  of today: as before. Switch: setting s1084.on (absent = 1; 0 = as before). Any fault: as before.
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
        if _s1027_ro().road_of(con, d) == "darpan":
            return None                                           # the system road's OK was made: a later sheet is an extra (S1033)
    except Exception:                                             # noqa: BLE001
        return None
    key, ns = D.sheet_now(con)
    if not ns or str(ns.get("newest_date") or "")[:10] != d or D.final_row(con, key) is not None:
        return None
    return dict(at=_hm(ns.get("taken_at")), key=key)


_s1084_payload_before = _payload


def _payload(con, viewer="owner", who="", light=False):          # noqa: F811 -- S1084
    out = _s1084_payload_before(con, viewer, who, light)
    try:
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


payload = _rowed(_payload)
_s1084_act_before = _act


def _act(con, viewer, who, b):                                   # noqa: F811 -- S1084: his final on a Marg-sheet day = Darpan's OK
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
    return _s1084_act_before(con, viewer, who, b)


act = _rowed(_act)

S1084_OWNER_PATCH = (
    (r"""' Not final — Darpan or you'""",
     r"""(j.s1084?' Darpan\'s Marg sheet '+E(j.s1084.sheet_at)+' — not OK yet':' Not final — Darpan or you')"""),
    (r"""(can?s27fin(j):'')""", r"""((can||j.s1084)?s27fin(j):'')"""),
    (r"""'.</div>';return;}""", r"""'.</div>'+(j.s1084?'<div style="margin:6px 0">'+s27fin(j)+'</div>':'');return;}"""),
    (r'''function s27fin(j){var r=j.road; if(!(r&&r.mode==="system"))return ''',
     r'''function s27fin(j){var r=j.road; if(j.s1084)return '<button class="bp" data-lab="Tap again to send to reception" onclick=\'s1005two(this,'+A(JSON.stringify({do:"final"}))+')\'>'+IC.tick+'OK — Darpan\'s order ('+E(j.s1084.sheet_at)+') to reception</button>'; if(!(r&&r.mode==="system"))return '''),
)


def _s1084_owner_html(src):
    out = src
    for a, b in S1084_OWNER_PATCH:
        if out.count(a) != 1:
            print("S1084 owner page anchor missing: %r" % a[:50], file=sys.stderr)
            return src
        out = out.replace(a, b)
    return out


S1084_OWNER_PATCHED = False
_s1084_owner = _s1084_owner_html(OWNER_HTML)
if _s1084_owner != OWNER_HTML:
    OWNER_HTML = _s1084_owner
    S1084_OWNER_PATCHED = True
# ---- S1084 end ------------------------------------------------------------------------------------------------------------------------


if __name__ == "__main__":
    sys.exit(main(sys.argv))

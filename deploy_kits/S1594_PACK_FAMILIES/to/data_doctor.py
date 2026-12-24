#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# =============================================================================
#  data_doctor.py  ·  v1.3  ·  kit S1085_DATA_DOCTOR (v1.0, S603) + S1087_ONE_ITEM_LIST_V2 (v1.1, S608) + S1089_STOCK_RECORD_CLEAN (v1.2, S610)
#                             + S1090_ORDER_BOOK_SHADOW (v1.3, S612, 04-Dec-2026: plan v2 step 4 K4a -- the order book's three counts)
#                             + S1594_PACK_FAMILIES (v1.4, S762, 24-Dec-2026: plan v2.1 step 2g -- one medicine under several Marg packs)
#  The owner 19:21-19:46 IST: "analyse that despite a single spine why the data is still so bad ... any other errors still there" -> "go"
#  (the first of four consolidation steps: the nightly check, read only).
#
#  THE NIGHTLY CHECK. Every night (cron 00:20 IST, after the spine and the stock of record are built) it asks whether the estate agrees
#  with itself, through the ONE readers only, and writes what disagrees to its own two tables -- nothing else in the database, no setting,
#  no page, no push. Its report reaches Claude with the nightly database copy; the owner is never shown it.
#    G1 GHOST_ROW   a Stock check row (stock_of_record) whose name Marg's newest full closing does not print            red
#                   (v1.2: a row the record marks 'gone' -- Marg no longer prints it, it still holds a figure -- is GONE_HOLDS, amber)
#    G2 UNROWED     a name Marg's newest full closing prints that has no Stock check row                               red
#    G3 DOUBLE_ROW  two Stock check rows that are one product (the same words in another order)                        red
#    G4 CLIPPED     two or more names of Marg's newest closing that share one 20-letter key (one figure for both)       amber
#    G5 LEDGER_GHOST v1.2, through the item ledger's OWN search: a name Marg no longer prints shown with a figure the record does
#                   not hold, or a shared old key (the 10-Oct sizes) listed as an item of its own                       amber
#    P1 PAGE_FIGURE  v1.2 (plan v2 step 3): an item whose figure on the item ledger's search differs from the stock of record, or that
#                   its own current name does not find                                                                red
#    O1 FALSE_CARRY an open carried-forward line (order_carry) whose order line the purchase flow does not read as short red
#                   (v1.3: read through the order book -- its line neither on the way nor still to come -- when the book is built)
#    S1090 (plan v2 step 4), the order book (order_book.py, built every 10 minutes and at 00:12) against every page that reads an order:
#    ORDER_AGREE    a line the purchase flow (his Purchase orders . reception's strip . Darpan's tab . the duties . the console -- one
#                   reading, order_flow.groups) reads open and the book closed, or the other way; an item the order list counts on the
#                   way (order_rules._on_order_units) that the book does not, or the other way; a line the stock record waits on as
#                   arrived that the book does not read as come; I-8: one order line both waited on by the record and on the way   red
#    NO_REASON      a line of the book with no reason in words                                                         red
#    BOOK_STALE     the book's newest build older than 2 hours (or none)                                              amber
#    S1087 (plan v2 step 2), the item list's own counts, from item_name.doctor_checks():
#    UNSURE_RENAME  a name gone from Marg since 10-Oct that the self-join cannot settle and he has not answered           amber
#    FLAG_OPEN      Amir's one-tap Marg name job (a 20/27-letter clash) still open after its morning                     amber
#    SALE_NO_ITEM   a sale line since 10-Oct under a key the item list does not hold                                     red
#    S1594 (plan v2.1 step 2g), from med_names.doctor_checks():
#    FAMILY_ORDER   a line of the system's newest order list on a retired pack (an older Marg pack of a medicine now bought in
#                   another): red once the system order is on (sysorder.on 1); amber while it is held -- the list goes to nobody red/amber
#    FAMILY_ASK     a pack family asked on his Names to confirm and not answered after its morning                       amber
#  usage:  python data_doctor.py run [--db PATH] [--spine PATH]     python data_doctor.py show [--db PATH]
#  Fail-soft per check: a check that cannot run is itself a finding (CHECK_FAILED, amber); the others still run.
#  Tables (its own): doctor_run · doctor_finding (runs older than 60 days are trimmed from its own tables only).
#  No phone number, no patient detail is read or printed here.
# =============================================================================
import collections
import datetime as dt
import json
import os
import re
import sqlite3
import sys
import time

KIT = "S1085_DATA_DOCTOR"
VERSION = "1.4"
HERE = os.path.dirname(os.path.abspath(__file__))
DB_DEFAULT = os.environ.get("FINANCE_DB") or os.path.join(HERE, "finance.db")
KEEP_DAYS = 60
DDL = (
    "CREATE TABLE IF NOT EXISTS doctor_run (id INTEGER PRIMARY KEY, at TEXT NOT NULL, version TEXT, took_s REAL, n_red INTEGER, n_amber INTEGER,"
    " cap_as_on TEXT, summary TEXT)",
    "CREATE TABLE IF NOT EXISTS doctor_finding (run_id INTEGER NOT NULL, code TEXT NOT NULL, sev TEXT NOT NULL, item TEXT, detail TEXT)",
    "CREATE INDEX IF NOT EXISTS ix_doctor_finding ON doctor_finding (run_id, code)",
)
WORD_FOLD = (("IMMOBILISER", "IMMOBILIZER"), ("IMMOBILISE", "IMMOBILIZER"), ("IMMOB", "IMMOBILIZER"), ("SPLINT", "SPL"))


def now_ist():
    return dt.datetime.utcnow() + dt.timedelta(hours=5, minutes=30)


def norm(s):
    return re.sub(r"\s+", " ", str(s or "").upper()).strip()


def k20(s):
    return norm(s)[:20].strip()


def words(s):
    t = norm(s)
    out = []
    for w in re.split(r"[^A-Z0-9]+", t):
        if not w:
            continue
        for a, b in WORD_FOLD:
            if w == a:
                w = b
                break
        out.append(w)
    return tuple(sorted(out))


def _has(con, t):
    return bool(con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (t,)).fetchone())


def ensure(con):
    for s in DDL:
        con.execute(s)
    con.commit()


# ------------------------------------------------------------------ the spine (read only), through stock_watch's own reader
def spine(path=None):
    import stock_watch as SW                                     # noqa: PLC0415 -- beside this file: the one spine reader
    sp = SW.Spine(path) if path else SW.Spine()
    return sp if sp.ok else None


def newest_closing(sp):
    """(as_on, {norm name: (name, k20, units)}) of the newest accepted FULL closing, by stock_record.capture -- the record's own pick."""
    import stock_record as SR                                    # noqa: PLC0415
    cap = SR.capture(sp)
    if not cap:
        return None, {}
    names = {}
    for r in sp.q("SELECT name, k20, units FROM sp_close_name WHERE md5=?", cap["md5"]):
        names[norm(r["name"])] = (str(r["name"]), str(r["k20"] or ""), float(r["units"] or 0))
    return cap["as_on"], names


# ------------------------------------------------------------------ the checks: each returns [(code, sev, item, detail)]
def g_rows(con, names):
    """G1 + G2 + G3 from the stock of record against the newest closing."""
    out = []
    rec = [dict(r) for r in con.execute("SELECT item, k20, marg_units, shelf_units, waiting_units, state, marg_flag FROM stock_of_record")]
    have = {norm(r["item"]) for r in rec}
    for r in rec:
        if norm(r["item"]) not in names and r["state"] != "consumable":
            if "gone" in str(r.get("marg_flag") or "").split(","):
                out.append(("GONE_HOLDS", "amber", r["item"], "Marg no longer prints it; it still holds shelf %s . waiting %s (state %s)"
                            % (r["shelf_units"], r["waiting_units"], r["state"])))
                continue
            out.append(("GHOST_ROW", "red", r["item"], "on Stock check (state %s, Marg %s, shelf %s) but not in Marg's newest closing"
                        % (r["state"], r["marg_units"], r["shelf_units"])))
    for n, (name, _k, units) in sorted(names.items()):
        if n not in have:
            out.append(("UNROWED", "red", name, "in Marg's newest closing (%g) but no Stock check row" % units))
    g = collections.defaultdict(list)
    for r in rec:
        g[words(r["item"])].append(r)
    for _w, v in g.items():
        if len(v) > 1:
            out.append(("DOUBLE_ROW", "red", " / ".join(x["item"] for x in v), "; ".join(
                "%s: Marg %s shelf %s %s" % (x["item"], x["marg_units"], x["shelf_units"], x["state"]) for x in v)))
    return out


def g_clipped(names):
    """G4: names of the newest closing that share a 20-letter key."""
    by = collections.defaultdict(list)
    for name, k, _u in names.values():
        by[k or k20(name)].append(name)
    return [("CLIPPED", "amber", " / ".join(sorted(v)), "one 20-letter key '%s' for %d names" % (k, len(v))) for k, v in sorted(by.items()) if len(v) > 1]


def g_ledger_ghosts(sp, as_on, names):
    """G5: sp_item keys whose newest closing is older than the newest one -- the item ledger lists them with that old figure."""
    live = {k for (_n, k, _u) in names.values()}
    alias = {r["alias"] for r in sp.q("SELECT alias FROM sp_alias")}
    out = []
    for r in sp.q("SELECT c.k20 AS k20, MAX(c.as_on) AS last FROM sp_close c GROUP BY c.k20"):
        if r["k20"] in live or r["k20"] in alias or not r["last"] or r["last"] >= as_on:
            continue
        u = sp.q("SELECT units FROM sp_close WHERE k20=? AND as_on=?", r["k20"], r["last"])
        units = float(u[0]["units"] or 0) if u else 0.0
        if abs(units) < 1e-9:
            continue                                              # a gone name with nothing left is quiet
        nm = sp.q("SELECT name FROM sp_item WHERE k20=? ORDER BY last_seen DESC LIMIT 1", r["k20"])
        out.append(("LEDGER_GHOST", "amber", nm[0]["name"] if nm else r["k20"], "last in Marg's closing of %s with %g -- the ledger still shows it"
                    % (r["last"], units)))
    return out


def o_false_carry(con):
    """O1: open carries whose order line the purchase flow (order_flow.groups -- the one reading) does not read as short.
    v1.3 (S1090): through the order book when it is built -- the carry's line neither on the way nor still to come."""
    if not _has(con, "order_carry"):
        return []
    bk = _book(con)
    if bk:
        out = []
        for c in con.execute("SELECT id, item, from_line_id, qty FROM order_carry WHERE done_at IS NULL AND dropped_at IS NULL").fetchall():
            l = bk.get(int(c[2] or 0))
            if l and l["state"] not in ("on_the_way", "still_to_come", "out_of_stock"):
                out.append(("FALSE_CARRY", "red", c[1], "carry %s: the book reads its line '%s' -- %s" % (c[0], l["state"], l["reason"])))
        return out
    import order_flow as OF                                      # noqa: PLC0415
    import order_sheet as OS                                     # noqa: PLC0415
    rf = con.row_factory
    try:
        gr = OF.groups(con, OS.now(), with_bills=False)
    finally:
        con.row_factory = rf
    st = {}
    for g in OF.GROUPS:
        for r in gr.get(g) or []:
            for l in r.get("lines") or []:
                st[int(l["id"])] = (g, str(l.get("state") or ""), r.get("vendor") or "")
    out = []
    for c in con.execute("SELECT id, item, from_line_id, qty FROM order_carry WHERE done_at IS NULL AND dropped_at IS NULL").fetchall():
        s = st.get(int(c[2] or 0))
        if s and s[1] not in ("short", "part", "oos", "sub") and not (s[1] in ("open", "awaiting") and s[0] in ("late", "gap")):
            out.append(("FALSE_CARRY", "red", c[1], "carry %s: the flow reads its line '%s' (%s, %s)" % (c[0], s[1], s[0], s[2])))
    return out


# ------------------------------------------------------------------ S1090 (v1.3): the order book against every reader of an order
def _book(con):
    """{line_id: dict(state, reason, item, order_id, came_packs)} -- the book's own table, read only; {} when it is not built."""
    if not _has(con, "order_book_line"):
        return {}
    return {int(r[0]): dict(state=str(r[1]), reason=str(r[2] or ""), item=str(r[3] or ""), order_id=int(r[4]), came_packs=float(r[5] or 0))
            for r in con.execute("SELECT line_id, state, reason, item, order_id, came_packs FROM order_book_line")}


def b_book(con):
    """ORDER_AGREE . NO_REASON . BOOK_STALE (S1090, plan v2 step 4 K4a)."""
    bk = _book(con)
    out = []
    r = con.execute("SELECT MAX(at) FROM order_book_run").fetchone() if _has(con, "order_book_run") else None
    last = str(r[0] or "") if r else ""
    if not bk or not last:
        return [("BOOK_STALE", "amber", "order book", "not built yet")]
    try:
        age = (now_ist() - dt.datetime.fromisoformat(last[:19])).total_seconds() / 3600.0
        if age > 2:
            out.append(("BOOK_STALE", "amber", "order book", "built %s IST, %.1f hours ago" % (last[:16].replace("T", " "), age)))
    except ValueError:
        out.append(("BOOK_STALE", "amber", "order book", "built at an unreadable time %r" % last))
    for lid, l in sorted(bk.items()):
        if not l["reason"].strip():
            out.append(("NO_REASON", "red", l["item"], "line %d reads '%s' with no reason" % (lid, l["state"])))
    import order_flow as OF                                      # noqa: PLC0415
    import order_sheet as OS                                     # noqa: PLC0415
    rf = con.row_factory
    con.row_factory = sqlite3.Row
    try:
        now = OS.now()
        gr = OF.groups(con, now, with_bills=False)
        for g in OF.GROUPS:
            for row in gr.get(g) or []:
                for x in row.get("lines") or []:
                    l = bk.get(int(x["id"]))
                    if l is None:
                        continue
                    fo = str(x.get("state") or "") in ("open", "part", "short")
                    bo = l["state"] in ("on_the_way", "still_to_come")
                    if fo != bo:
                        out.append(("ORDER_AGREE", "red", l["item"], "flow: line %s order %s reads '%s' (%s); the book: '%s' -- %s"
                                    % (x["id"], row.get("id"), x.get("state"), g, l["state"], l["reason"])))
        try:
            import order_rules as OR                             # noqa: PLC0415
            import order_book as OB                              # noqa: PLC0415
            way = OR._on_order_units(con, now.date(), "count")
            bopen = {}
            for lid, l in bk.items():
                if l["state"] in ("on_the_way", "still_to_come"):
                    bopen.setdefault(OB.inorm(l["item"]), []).append(l)
            for k, e in sorted(way.items()):
                if k not in bopen:
                    mine = [l for l in bk.values() if OB.inorm(l["item"]) == k and l["order_id"] == int(e.get("order_id") or 0)]
                    out.append(("ORDER_AGREE", "red", k, "the order list counts %s units on the way (order %s); the book: %s"
                                % (e.get("units"), e.get("order_id"), ("'%s' -- %s" % (mine[0]["state"], mine[0]["reason"])) if mine else "no open line")))
            for k, ls in sorted(bopen.items()):
                if k not in way:
                    out.append(("ORDER_AGREE", "red", ls[0]["item"], "the book reads it '%s' (order %s -- %s); the order list does not count it"
                                % (ls[0]["state"], ls[0]["order_id"], ls[0]["reason"])))
            rec_ord = {}
            if _has(con, "stock_of_record"):
                for item, wj in con.execute("SELECT item, waiting_json FROM stock_of_record WHERE waiting_units>0"):
                    try:
                        ws = json.loads(wj or "[]")
                    except ValueError:
                        ws = []
                    for w in ws:
                        lid = int(w.get("line_id") or 0)
                        if lid <= 0:
                            continue
                        l = bk.get(lid)
                        if l is not None:
                            rec_ord.setdefault(OB.inorm(item), set()).add(l["order_id"])
                        if l is not None and l["state"] != "came" and l["came_packs"] <= 0:
                            out.append(("ORDER_AGREE", "red", item, "the stock record waits on line %d as arrived (%s); the book: '%s' -- %s"
                                        % (lid, w.get("stamp") or w.get("kind") or "-", l["state"], l["reason"])))
            for k, e in sorted(way.items()):
                if int(e.get("order_id") or 0) in rec_ord.get(k, set()):
                    out.append(("ORDER_AGREE", "red", k, "I-8: order %s is both waited on by the stock record (arrived) and on the way on the order list"
                                % e.get("order_id")))
        except Exception as e:                                    # noqa: BLE001
            out.append(("CHECK_FAILED", "amber", "ORDER_AGREE list/record", repr(e)[:200]))
    finally:
        con.row_factory = rf
    return out


def _ledger(spine_path=None):
    import item_ledger as IL                                     # noqa: PLC0415 -- beside this file: the page's own search, read only
    if spine_path:
        IL.SPINE_DB = spine_path
    return IL


def g_ledger_ghosts_v12(con, spine_path=None):
    """G5 (v1.2) through the item ledger's own search: a gone name shown with a figure the record does not hold; a shared old key listed."""
    IL = _ledger(spine_path)
    IlL = IL._item_list()
    if IlL is None:
        return None                                              # an older spine: the v1.1 rule (g_ledger_ghosts)
    par, _ch = IL._splits()
    spc = IL.spine_con(spine_path or IL.SPINE_DB)
    if spc is None:
        return [("CHECK_FAILED", "amber", "G5", "the item ledger could not open the spine")]
    out = []
    try:
        for k, c in sorted(IlL.items()):
            if not c.get("gone") and k not in par:
                continue
            for nm in IL._now_names(c) or [k]:
                for r in IL.find(spc, nm, 50, con=con):
                    if r["key"] in par and (IlL.get(r["key"]) or {}).get("gone", True):
                        out.append(("LEDGER_GHOST", "amber", r["name"], "the shared old key %s is listed as an item of its own" % r["key"]))
                    elif r["key"] == k and r.get("src") not in ("record", "gone"):
                        out.append(("LEDGER_GHOST", "amber", r["name"], "not in Marg since %s, shown with %s from %s" % (c.get("since"), r.get("fig"), r.get("src"))))
    finally:
        spc.close()
    return sorted(set(out))


def p_page_figure(con, spine_path=None):
    """P1 (v1.2): every item Marg prints -- its own current name finds it on the item ledger's search, with the stock of record's figure."""
    IL = _ledger(spine_path)
    IlL = IL._item_list()
    if IlL is None:
        return [("CHECK_FAILED", "amber", "P1", "the spine has no item list (sp_item_current)")]
    rec = {str(k): (float(m or 0), float(w or 0)) for k, m, w in con.execute("SELECT k20, SUM(marg_units), SUM(waiting_units) FROM stock_of_record GROUP BY k20")}
    spc = IL.spine_con(spine_path or IL.SPINE_DB)
    if spc is None:
        return [("CHECK_FAILED", "amber", "P1", "the item ledger could not open the spine")]
    out = []
    try:
        for k, c in sorted(IlL.items()):
            if c.get("gone") or k not in rec:
                continue
            for nm in IL._now_names(c):
                if len(nm.strip()) < 2:
                    continue
                hit = [r for r in IL.find(spc, nm, 50, con=con) if r["key"] == k]
                if not hit:
                    out.append(("PAGE_FIGURE", "red", nm, "its own name does not find it on the item ledger"))
                    continue
                r = hit[0]
                m, w = rec[k]
                if r.get("marg_units") is None or abs(float(r["marg_units"]) - m) >= 0.5 or abs(float(r.get("waiting_units") or 0) - w) >= 0.5:
                    out.append(("PAGE_FIGURE", "red", nm, "item ledger %s (%s) . record Marg %g + waiting %g" % (r.get("fig"), r.get("pending") or "-", m, w)))
    finally:
        spc.close()
    return out


def s2_item_list(con, spine_path=None):
    """S1087: plan v2 step 2's counts, computed by the item list's own module (one reader)."""
    import item_name as IN                                       # noqa: PLC0415 -- beside this file
    return IN.doctor_checks(con, spine_path)


def s2g_families(con):
    """S1594: plan v2.1 step 2g's counts, computed by the one name list's own module (one reader)."""
    import med_names as MN                                       # noqa: PLC0415 -- beside this file
    return MN.doctor_checks(con)


# ------------------------------------------------------------------ the run
def run(con, spine_path=None):
    t0 = time.monotonic()
    ensure(con)
    found, cap_as_on = [], ""

    def guard(code, fn, *a):
        try:
            found.extend(fn(*a))
        except Exception as e:                                    # noqa: BLE001 -- a check that cannot run is itself a finding
            found.append(("CHECK_FAILED", "amber", code, repr(e)[:200]))

    sp = None
    try:
        sp = spine(spine_path)
    except Exception as e:                                        # noqa: BLE001
        found.append(("CHECK_FAILED", "amber", "spine", repr(e)[:200]))
    if sp is not None:
        try:
            cap_as_on, names = newest_closing(sp)
        except Exception as e:                                    # noqa: BLE001
            cap_as_on, names = None, {}
            found.append(("CHECK_FAILED", "amber", "closing", repr(e)[:200]))
        if cap_as_on:
            guard("G1-G3", g_rows, con, names)
            guard("G4", g_clipped, names)
            try:
                g5 = g_ledger_ghosts_v12(con, spine_path)
            except Exception as e:                                # noqa: BLE001
                g5 = [("CHECK_FAILED", "amber", "G5", repr(e)[:200])]
            if g5 is None:
                guard("G5", g_ledger_ghosts, sp, cap_as_on, names)
            else:
                found.extend(g5)
            guard("P1", p_page_figure, con, spine_path)
        else:
            found.append(("CHECK_FAILED", "amber", "closing", "no accepted full closing in the spine"))
    else:
        found.append(("CHECK_FAILED", "amber", "spine", "the spine is not readable"))
    guard("O1", o_false_carry, con)
    guard("B1", b_book, con)
    guard("S2", s2_item_list, con, spine_path)
    guard("S2g", s2g_families, con)
    n_red = sum(1 for f in found if f[1] == "red")
    n_amb = len(found) - n_red
    summ = dict(collections.Counter(f[0] for f in found))
    at = now_ist().replace(microsecond=0).isoformat()
    cur = con.execute("INSERT INTO doctor_run (at, version, took_s, n_red, n_amber, cap_as_on, summary) VALUES (?,?,?,?,?,?,?)",
                      (at, VERSION, round(time.monotonic() - t0, 2), n_red, n_amb, cap_as_on or "", json.dumps(summ, sort_keys=True)))
    rid = cur.lastrowid
    con.executemany("INSERT INTO doctor_finding (run_id, code, sev, item, detail) VALUES (?,?,?,?,?)", [(rid,) + tuple(f) for f in found])
    cut = (now_ist() - dt.timedelta(days=KEEP_DAYS)).isoformat()
    old = [r[0] for r in con.execute("SELECT id FROM doctor_run WHERE at<?", (cut,))]
    for i in old:
        con.execute("DELETE FROM doctor_finding WHERE run_id=?", (i,))
        con.execute("DELETE FROM doctor_run WHERE id=?", (i,))
    con.commit()
    return dict(run_id=rid, n_red=n_red, n_amber=n_amb, summary=summ, cap_as_on=cap_as_on)


def show(con, run_id=None):
    ensure(con)
    r = con.execute("SELECT * FROM doctor_run WHERE id=?" if run_id else "SELECT * FROM doctor_run ORDER BY id DESC LIMIT 1",
                    (run_id,) if run_id else ()).fetchone()
    if not r:
        return "no run yet"
    cols = [c[0] for c in con.execute("SELECT * FROM doctor_run LIMIT 0").description]
    d = dict(zip(cols, r))
    lines = ["DATA DOCTOR run %s at %s IST (v%s, %.1fs) -- closing %s -- red %s . amber %s . %s"
             % (d["id"], d["at"], d["version"], d["took_s"] or 0, d["cap_as_on"], d["n_red"], d["n_amber"], d["summary"])]
    for f in con.execute("SELECT code, sev, item, detail FROM doctor_finding WHERE run_id=? ORDER BY sev DESC, code, item", (d["id"],)):
        lines.append("  %-5s %-13s %s -- %s" % (f[1], f[0], f[2], f[3]))
    return "\n".join(lines)


def main(argv):
    a = argv[1:]
    db = DB_DEFAULT
    sp = None
    if "--db" in a:
        db = a[a.index("--db") + 1]
    if "--spine" in a:
        sp = a[a.index("--spine") + 1]
    if not a or a[0] not in ("run", "show"):
        print("usage: data_doctor.py run|show [--db PATH] [--spine PATH]")
        return 2
    con = sqlite3.connect(db, timeout=60)
    con.row_factory = sqlite3.Row
    try:
        if a[0] == "run":
            r = run(con, sp)
            print("%s S1085 doctor: run %s . red %s . amber %s . %s" % (now_ist().strftime("%Y-%m-%d %H:%M"), r["run_id"], r["n_red"], r["n_amber"],
                                                                       json.dumps(r["summary"], sort_keys=True)))
            try:
                os.makedirs(os.path.join(HERE, "logs"), exist_ok=True)
                with open(os.path.join(HERE, "logs", "data_doctor_latest.txt"), "w", encoding="utf-8") as fh:
                    fh.write(show(con, r["run_id"]) + "\n")
            except OSError:
                pass
        else:
            print(show(con))
    finally:
        con.close()
    return 0


# ---- S1182 (kit S1182_NIGHT_CHECKS_AGREE · Sanjeevni S653 · 08-Dec-2026 · night 1 toward SJ-7 kit 6) --------------------------
#  I-8 named every order whose item was both waited on by the stock record (arrived, waiting for Marg) and counted on the way by the order
#  list. Since S1157 the order list counts only the REST of a line still to come (packs - came), so a part delivery -- the scanned part
#  waiting for Marg, the rest due -- is both by design (08-Dec night 1: MOTIF FORTE 120 + 80 = 200 ordered; POWERGESIC 200 PATCH 3 + 2 = 5;
#  VOLITRA APS SPRAY 5 + 5 = 10). I-8 now names an order only when, for that item on that order, the units the record waits on plus the
#  units on the way pass the units ordered -- a real double count. Every other check, word and table unchanged. Any fault: the finding
#  stands and one CHECK_FAILED (amber) says why.
KIT_S1182 = "S1182_NIGHT_CHECKS_AGREE"
_b_book_before_s1182 = b_book
_S1182_I8 = re.compile(r"I-8: order (\d+) ")


def s1182_units(con, k, oid):
    """(record units, on-the-way units, ordered units) of item key k on order oid -- the book's lines of that order whose item folds to k
    (order_book.inorm or the order list's own fold), the stock record's waiting entries on those lines."""
    import order_book as OB                                      # noqa: PLC0415 -- beside this file
    import order_rules as OR                                     # noqa: PLC0415
    pa = OR._pa()
    ls = [l for l in OB.lines(con) if int(l["order_id"] or 0) == int(oid) and k in (OB.inorm(l["item"]), pa.norm(l["item"] or ""))]
    ids = {int(l["line_id"]) for l in ls}
    ordered = sum(float(l["packs"] or 0) * max(1, int(l["pack_size"] or 1)) for l in ls)
    way = sum(max(0.0, float(l["packs"] or 0) - float(l["came_packs"] or 0)) * max(1, int(l["pack_size"] or 1))
              for l in ls if l["state"] in ("on_the_way", "still_to_come"))
    rec = 0.0
    if ids and _has(con, "stock_of_record"):
        for _item, wj in con.execute("SELECT item, waiting_json FROM stock_of_record WHERE waiting_units>0").fetchall():
            try:
                ws = json.loads(wj or "[]")
            except ValueError:
                ws = []
            for w in ws:
                if int(w.get("line_id") or 0) in ids:
                    rec += float(w.get("units") or 0)
    return rec, way, ordered


def b_book(con):                                                  # noqa: F811 -- S1182: I-8 by units on the line
    out = _b_book_before_s1182(con)
    keep = []
    for f in out:
        m = _S1182_I8.match(str(f[3] or "")) if f[0] == "ORDER_AGREE" else None
        if m:
            try:
                rec, way, ordered = s1182_units(con, f[2], int(m.group(1)))
                if ordered > 0 and rec + way <= ordered + 1e-6:
                    continue                                      # a part delivery: the part waits for Marg, the rest is due
                f = (f[0], f[1], f[2], "%s (record %g + on the way %g > ordered %g units)" % (f[3], rec, way, ordered))
            except Exception as e:                                # noqa: BLE001
                keep.append(("CHECK_FAILED", "amber", "I-8 units", repr(e)[:200]))
        keep.append(f)
    return keep
# ---- S1182 end ------------------------------------------------------------------------------------------------------------------------


# ---- S1500 (kit S1500_BOOK_BILL_BEFORE · Sanjeevni S742 · 20-Dec-2026 · S742_KIT6_PLAN_v2 kit 6a) -------------------------------------
#  MATCH_AGREE -- Marg's own match on each order line (purchase_order_line.billed_bill_no, written by porders.detect_supplies and the scan
#  repair) against the order book's. ORDER_AGREE compares the pages with the book; nothing compared the old match itself, so three
#  December lines read "dropped" while their Marg bills were in (F at the S742 close). Lines since order.track_since:
#    red    the old match puts bill N on a line, and the book gives bill N of that dealer to NO line of that medicine (the book lost a bill)
#    amber  the book gives a line a Marg bill of its own dealer that the old match put on no line of that medicine (the old match missed it)
#  A bill moved to the sibling line of the same dealer and medicine (an older or newer order) is not a difference. Bills compare without
#  leading zeros. Lines ordered from setting book.match_from (the install day of S1500; absent = order.track_since) -- the older ones are
#  history (plan v2 rule 5), listed once in S742_KIT6_FINDING. The gate of kit 6b: MATCH_AGREE red 0 every night. Read only.
KIT_S1500 = "S1500_BOOK_BILL_BEFORE"
_b_book_before_s1500 = b_book


def _s1500_bill(b):
    return str(b or "").strip().upper().lstrip("0")


def s1500_match_agree(con):
    out = []
    if not _has(con, "order_book_line") or not _has(con, "purchase_order_line"):
        return out
    import order_book as OB                                      # noqa: PLC0415
    since = max(OB.setting(con, "order.track_since", "2026-10-12") or "2026-10-12", OB.setting(con, "book.match_from", "") or "")
    rows = con.execute("SELECT l.id, l.item, l.billed_bill_no, b.sn, b.state, b.reason, b.bill_no, b.other_dealer FROM purchase_order_line l "
                       "JOIN purchase_order o ON o.id=l.order_id JOIN order_book_line b ON b.line_id=l.id "
                       "WHERE substr(o.created_at,1,10)>=? ORDER BY l.id", (since,)).fetchall()
    K = OB.Keys(con)
    try:
        book_by = collections.defaultdict(list)                  # (sn, bill) -> [keysets of the lines the book gives that bill]
        raw_by = collections.defaultdict(list)
        for lid, item, raw, sn, st, why, bk, od in rows:
            ks = K.keyset(item)
            if _s1500_bill(bk) and not od:
                book_by[(sn, _s1500_bill(bk))].append(ks)
            if _s1500_bill(raw):
                raw_by[(sn, _s1500_bill(raw))].append(ks)
        for lid, item, raw, sn, st, why, bk, od in rows:
            ks = K.keyset(item)
            r, b = _s1500_bill(raw), _s1500_bill(bk)
            if r and r != b and not any(ks & o for o in book_by.get((sn, r), [])):
                out.append(("MATCH_AGREE", "red", item, "line %d: Marg's match puts bill %s on it; the book gives that bill to no line of this "
                            "medicine -- the book: '%s' -- %s" % (lid, raw, st, why)))
            elif b and not od and b != r and not any(ks & o for o in raw_by.get((sn, b), [])):
                out.append(("MATCH_AGREE", "amber", item, "line %d: the book reads bill %s (%s); Marg's match put it on no line of this medicine"
                            % (lid, bk, why)))
    finally:
        K.close()
    return out


def b_book(con):                                                  # noqa: F811 -- S1500: the old match against the book, beside ORDER_AGREE
    out = _b_book_before_s1500(con)
    try:
        out.extend(s1500_match_agree(con))
    except Exception as e:                                        # noqa: BLE001
        out.append(("CHECK_FAILED", "amber", "MATCH_AGREE", repr(e)[:200]))
    return out
# ---- S1500 end ------------------------------------------------------------------------------------------------------------------------


if __name__ == "__main__":
    sys.exit(main(sys.argv))

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# =============================================================================
#  data_doctor.py  ·  v1.0  ·  kit S1085_DATA_DOCTOR  ·  Sanjeevni session 603  ·  02-Dec-2026
#  The owner 19:21-19:46 IST: "analyse that despite a single spine why the data is still so bad ... any other errors still there" -> "go"
#  (the first of four consolidation steps: the nightly check, read only).
#
#  THE NIGHTLY CHECK. Every night (cron 00:20 IST, after the spine and the stock of record are built) it asks whether the estate agrees
#  with itself, through the ONE readers only, and writes what disagrees to its own two tables -- nothing else in the database, no setting,
#  no page, no push. Its report reaches Claude with the nightly database copy; the owner is never shown it.
#    G1 GHOST_ROW   a Stock check row (stock_of_record) whose name Marg's newest full closing does not print            red
#    G2 UNROWED     a name Marg's newest full closing prints that has no Stock check row                               red
#    G3 DOUBLE_ROW  two Stock check rows that are one product (the same words in another order)                        red
#    G4 CLIPPED     two or more names of Marg's newest closing that share one 20-letter key (one figure for both)       amber
#    G5 LEDGER_GHOST a name the item ledger lists whose last closing is older than the newest one (renamed / gone)     amber
#    O1 FALSE_CARRY an open carried-forward line (order_carry) whose order line the purchase flow does not read as short red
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
VERSION = "1.0"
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
    rec = [dict(r) for r in con.execute("SELECT item, k20, marg_units, shelf_units, state FROM stock_of_record")]
    have = {norm(r["item"]) for r in rec}
    for r in rec:
        if norm(r["item"]) not in names and r["state"] != "consumable":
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
    """O1: open carries whose order line the purchase flow (order_flow.groups -- the one reading) does not read as short."""
    if not _has(con, "order_carry"):
        return []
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
            guard("G5", g_ledger_ghosts, sp, cap_as_on, names)
        else:
            found.append(("CHECK_FAILED", "amber", "closing", "no accepted full closing in the spine"))
    else:
        found.append(("CHECK_FAILED", "amber", "spine", "the spine is not readable"))
    guard("O1", o_false_carry, con)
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



# ---- S1086 (03-Dec-2026, Sanjeevni session 604, kit S1086_ONE_ITEM_LIST; D1232 step 2) -------------------------------------------------------
#  G5 asks THE ITEM LEDGER ITSELF: a key whose last closing is older than the newest one is a LEDGER_GHOST only when the ledger's own search
#  list (item_ledger.find) still shows it with a figure -- read through the one reader, never a second judgment. A gone key the ledger reads
#  "not in Marg since ..." with no figure is quiet. When the ledger cannot be read, the check is the old one (fail-soft, never quieter).
KIT_S1086 = "S1086_ONE_ITEM_LIST"
_s1086_g5_0 = g_ledger_ghosts


def g_ledger_ghosts(sp, as_on, names):                         # noqa: F811
    out = _s1086_g5_0(sp, as_on, names)
    if not out:
        return out
    try:
        import item_ledger as IL                                 # noqa: PLC0415 -- beside this file: the ledger's own list
    except Exception:                                            # noqa: BLE001
        return out
    keep = []
    for f in out:
        nm = str(f[2])
        try:
            k = sp.q("SELECT k20 FROM sp_item WHERE name=? ORDER BY last_seen DESC LIMIT 1", nm)
            key = str(k[0]["k20"]) if k else nm
            hits = [r for r in IL.find(sp.con, nm, 50) if r.get("key") == key]
        except Exception:                                        # noqa: BLE001 -- the ledger not readable: the finding stands
            keep.append(f)
            continue
        if hits and not hits[0].get("gone"):
            keep.append((f[0], f[1], f[2], f[3] + " (the ledger's search list shows '%s')" % hits[0].get("marg")))
    return keep


if __name__ == "__main__":
    sys.exit(main(sys.argv))

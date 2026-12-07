"""veh_papers.py -- S1156_VEHICLE_PAPERS_ONE (the parent, S641, 07-Dec-2026; his 'final' 06:30 on mock-up PNCwouyFAvxCNPejNUpBmE; F-2045).

THE RENEWALS ROWS ARE THE ONE RECORD OF A VEHICLE PAPER'S DATE (A-D243, the Scan App's S639). Darpan's Kaagaz ki yaad, his Monthly jobs
page, his month view and Darpan's Aaj-ka-kaam line all read them HERE, through the Scan App's own functions -- never a second table:
    renewals_one.vehicle_rows(db, vehicle, kind)    the open rows that name this vehicle's paper of this kind (as the vehicle page reads)
    renewals_one.fix_expiry(db, item_id, date, who)  his "Use the old date" at the one-time join (kept by the Scan App as a correction)
    renewals_one.add_vehicle_row(db, vkey, kind, date, None, who)   "Add to Renewals" at the join (group Vehicle, reminder by rule)
/root/assetapp/renewals_one.py is imported by PATH, read only (the file is the Scan App's and is never changed here); assets.db is opened
mode=ro, and written only through those two functions, only at his taps on the join. The dates he typed on 01-Nov (mj_paper) are kept
as history and never read again for a reminder. A Renewals row's own "remind me before" (PUC 7 . insurance 30 . RC 45 days by rule)
decides when Darpan is told.
ONE TABLE OF ITS OWN in finance.db (F-303): mj_paper_join (vkey, kind, decision, old, renewal, by_whom, at) -- his join's answers.
"""
import datetime as dt
import importlib.util
import os
import sqlite3
import sys

VERSION = "S1156 1.1"
RENEWALS_PY = os.environ.get("S1156_RENEWALS_PY", "/root/assetapp/renewals_one.py")
ASSETS_DB = os.environ.get("ASSETS_DB", "/root/assetapp/assets.db")
KIND = {"pollution": "puc", "insurance": "ins", "rc": "rc"}            # month_jobs' paper key -> the Renewals kind
KIND_EN = {"puc": "PUC", "ins": "Insurance", "rc": "RC"}
VKEY = {"scooty": "scooty", "bike": "bike", "kia": "carnival", "kia carnival": "carnival", "carnival": "carnival",
        "wagon r": "wagonr", "wagonr": "wagonr", "vento": "vento", "vw vento": "vento"}
JOIN_SQL = ("CREATE TABLE IF NOT EXISTS mj_paper_join (id INTEGER PRIMARY KEY, vkey TEXT NOT NULL, kind TEXT NOT NULL, decision TEXT NOT NULL, "
            "old TEXT NOT NULL DEFAULT '', renewal TEXT NOT NULL DEFAULT '', by_whom TEXT NOT NULL, at TEXT NOT NULL)")
_RO = {}


def renewals():
    """The Scan App's renewals_one, loaded once by path under a private name (its own module, if the asset app runs in this process)."""
    if "m" not in _RO:
        spec = importlib.util.spec_from_file_location("_s1156_renewals_one", RENEWALS_PY)
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        for need in ("vehicle_rows", "fix_expiry", "add_vehicle_row", "VPAPER"):
            if not hasattr(m, need):
                raise RuntimeError("renewals_one has no %s" % need)
        _RO["m"] = m
    return _RO["m"]


def adb(write=False, path=None):
    path = path or ASSETS_DB
    if not os.path.exists(path):
        raise RuntimeError("assets.db not there")
    c = sqlite3.connect(path, timeout=10) if write else sqlite3.connect("file:%s?mode=ro" % path, uri=True, timeout=10)
    c.row_factory = sqlite3.Row
    return c


def vkey_of(name):
    return VKEY.get(" ".join(str(name or "").lower().split()))


def rm_vehicle(a, vkey):
    try:
        return a.execute("SELECT * FROM rm_vehicle WHERE vkey=? AND active=1", (vkey,)).fetchone()
    except sqlite3.Error:
        return None


def renewal_of(a, vkey, kind):
    """The open Renewals row for this vehicle's paper (the earliest-expiring when more than one), or None."""
    v = rm_vehicle(a, vkey)
    if v is None:
        return None
    rows = renewals().vehicle_rows(a, v, kind)
    return rows[0] if rows else None


def remind_of(r):
    try:
        return (dt.date.fromisoformat(str(r["expires_on"])[:10]) - dt.timedelta(days=int(r["remind_days"] or 45))).isoformat()
    except (TypeError, ValueError):
        return None


def paper_rows(con, today, vehicles, papers, assets=None, strict=False):
    """month_jobs.paper_rows' answer, read from the Renewals rows: for each active vehicle and paper -- the date, its reminder day,
    due / expired. Same shape as before (vehicle, paper, hi, en, cur, expiry, remind, due, gone) plus renewal_id and vkey."""
    out = []
    try:
        renewals()
        a = adb(path=assets)
    except Exception as ex:                                            # noqa: BLE001 -- no Renewals: every paper shows no date, said once
        if strict:
            raise
        print("veh_papers S1156: the Renewals rows not read: %s" % ex, file=sys.stderr)
        a = None
    try:
        for v in vehicles(con):
            vk = vkey_of(v["name"])
            for k, hi, en in papers:
                row = dict(vehicle=v, paper=k, hi=hi, en=en, cur=None, expiry=None, remind=None, due=False, gone=False, renewal_id=None, vkey=vk)
                r = renewal_of(a, vk, KIND[k]) if (a is not None and vk and k in KIND) else None
                if r is not None:
                    ex = str(r["expires_on"])[:10]
                    rem = remind_of(r)
                    row.update(cur=dict(expiry=ex, renewal_id=r["id"]), expiry=ex, remind=rem, renewal_id=r["id"],
                               due=bool(rem and rem <= today.isoformat()), gone=ex < today.isoformat())
                out.append(row)
    finally:
        if a is not None:
            a.close()
    return out


def blank_rows(con, vehicles, papers):
    """paper_rows' shape with no date at all -- what the pages show when the Renewals rows cannot be read (never the typed dates)."""
    return [dict(vehicle=v, paper=k, hi=hi, en=en, cur=None, expiry=None, remind=None, due=False, gone=False, renewal_id=None, vkey=vkey_of(v["name"]))
            for v in vehicles(con) for k, hi, en in papers]


# ============================================================================================ his one-time join
def latest_typed(con, vid, paper):
    try:
        r = con.execute("SELECT expiry FROM mj_paper WHERE vehicle_id=? AND paper=? ORDER BY id DESC LIMIT 1", (vid, paper)).fetchone()
    except sqlite3.Error:
        return None
    return r[0] if r and r[0] else None


def answers(con):
    try:
        con.execute(JOIN_SQL)
        return {(r[0], r[1]): r[2] for r in con.execute("SELECT vkey, kind, decision FROM mj_paper_join ORDER BY id")}
    except sqlite3.Error:
        return {}


def join_model(con, vehicles, papers):
    """A (dates that differ), B (typed, not on Renewals), C (the same), N (no date anywhere); each with its answer, if any."""
    out = dict(A=[], B=[], C=[], N=[], done=False)
    ans = answers(con)
    out["done"] = ("_all", "_all") in ans
    a = adb()
    try:
        for v in vehicles(con):
            vk = vkey_of(v["name"])
            if not vk:
                for k, _hi, _en in papers:                             # a vehicle the Renewals list does not know: listed, never hidden
                    out["N"].append(dict(vkey="", kind=KIND.get(k), name=v["name"], paper=KIND_EN[KIND.get(k)], old=latest_typed(con, v["id"], k),
                                         new=None, renewal_id=None, answer=None, unknown=True))
                continue
            known = rm_vehicle(a, vk) is not None
            for k, _hi, en in papers:
                kind = KIND.get(k)
                old = latest_typed(con, v["id"], k)
                r = renewal_of(a, vk, kind)
                new = str(r["expires_on"])[:10] if r is not None else None
                it = dict(vkey=vk, kind=kind, name=v["name"], paper=KIND_EN[kind], old=old, new=new, renewal_id=(r["id"] if r is not None else None),
                          answer=ans.get((vk, kind)))
                if not known:                                          # mapped, but not an active vehicle on the Renewals side
                    it.update(unknown=True)
                    out["N"].append(it)
                elif it["answer"] in ("keep", "use"):
                    out["A"].append(it)                                # answered rows stay where he answered them
                elif it["answer"] in ("add", "leave"):
                    out["B"].append(it)
                elif old and new:
                    out["C" if old == new else "A"].append(it)
                elif old:
                    out["B"].append(it)
                elif new:
                    out["C"].append(it)
                else:
                    out["N"].append(it)
    finally:
        a.close()
    return out


def record(con, vkey, kind, decision, old, new, who, at):
    con.execute(JOIN_SQL)
    con.execute("INSERT INTO mj_paper_join (vkey, kind, decision, old, renewal, by_whom, at) VALUES (?,?,?,?,?,?,?)",
                (vkey, kind, decision, old or "", new or "", who, at))
    con.commit()


def apply(con, vehicles, papers, vkey, kind, decision, who, at):
    """One answer of his: keep (Renewals' date stands) . use (the typed date onto the Renewals row, as a correction) . add (a new
    Renewals row from the typed date) . done (the join closed). Returns a short word for the page."""
    m = join_model(con, vehicles, papers)
    if decision == "done":
        if any(it["answer"] is None for it in m["A"] + m["B"]):
            raise ValueError("answer every row first")
        record(con, "_all", "_all", "done", "", "", who, at)
        return "done"
    it = next((x for x in m["A"] + m["B"] if x["vkey"] == vkey and x["kind"] == kind), None)
    if it is None:
        raise ValueError("no such row")
    if it["answer"] is not None:
        raise ValueError("already answered")
    if decision == "keep" and it in m["A"]:
        record(con, vkey, kind, "keep", it["old"], it["new"], who, at)
        return "kept"
    if decision == "leave" and it in m["B"]:                           # not put on the list now (he adds it on the vehicle's page later)
        record(con, vkey, kind, "leave", it["old"], it["new"], who, at)
        return "left"
    ro = renewals()
    w = adb(write=True)
    try:
        w.execute("BEGIN IMMEDIATE")                                   # a double tap waits here; the second then finds the row and is refused
        if decision == "use" and it in m["A"]:
            ro.fix_expiry(w, it["renewal_id"], it["old"], who=who)
        elif decision == "add" and it in m["B"]:
            ro.add_vehicle_row(w, vkey, kind, it["old"], None, who=who)
        else:
            raise ValueError("not a choice for this row")
        w.commit()
    except Exception:
        w.rollback()
        raise
    finally:
        w.close()
    record(con, vkey, kind, decision, it["old"], it["new"], who, at)
    return "saved"


def month_lines(con, today, vehicles, papers, assets=None):
    """His month view's paper lines, from the Renewals rows: [(dot, text, who, href)] -- the summary, then one amber line per paper
    with no date anywhere on the list (href: that vehicle's page; None = the caller's own)."""
    rows = paper_rows(con, today, vehicles, papers, assets=assets, strict=True)   # unreadable: raise (the caller keeps its old line)
    dated = [r for r in rows if r["expiry"]]
    due = sorted((r for r in dated if r["due"]), key=lambda r: r["remind"])
    nodate = [r for r in rows if not r["expiry"]]
    out = []
    if due:
        f = due[0]
        out.append(("w", "%d vehicle paper%s to renew (Renewals list)" % (len(due), "" if len(due) == 1 else "s"),
                    "first: %s %s %s" % (f["vehicle"]["name"], KIND_EN.get(KIND.get(f["paper"]), f["en"]), _dmy(f["expiry"])), None))
    else:
        nx = min(dated, key=lambda r: r["expiry"]) if dated else None
        out.append(("g", "Vehicle papers · none due · %d dates on the Renewals list" % len(dated),
                    ("next: %s %s %s" % (nx["vehicle"]["name"], KIND_EN.get(KIND.get(nx["paper"]), nx["en"]), _dmy(nx["expiry"]))) if nx else "", None))
    for r in nodate:
        out.append(("w", "%s %s · no paper on the Renewals list" % (r["vehicle"]["name"], KIND_EN.get(KIND.get(r["paper"]), r["en"])),
                    "add it on the vehicle's page", ("/scanapp/rm/vehicles/%s" % r["vkey"]) if r["vkey"] else None))
    return out


def _dmy(iso):
    try:
        d = dt.date.fromisoformat(str(iso)[:10])
        return d.strftime("%d-%m-%Y")
    except (TypeError, ValueError):
        return str(iso or "")

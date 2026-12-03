#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# =============================================================================
#  rename_auto.py  ·  v1.0  ·  kit S1086_ONE_ITEM_LIST  ·  Sanjeevni session 604  ·  03-Dec-2026
#  The owner 02-Dec 19:46 IST, "go" on the consolidation plan (D1232) -- STEP 2, ONE ITEM LIST: a rename done in Marg is read from Marg's
#  own daily closings and joined by itself -- no hand tick, audited, undoable.
#
#  THE RULE (read only from the spine's closings and the stock of record; one-to-one only):
#    an OLD name that Marg's newest full closing no longer prints, whose stock of record has a count (a shelf figure), and
#    a NEW name that the newest closing prints, first printed AFTER the old name's last closing,
#    with exactly the same words in another order (data_doctor.words -- the nightly check's own fold), and no other gone or new name
#    with those words, neither name already in the rename memory (marg_item_rename, any state)
#  -> ONE item: a row in marg_item_rename (planned_by 'marg closing (S1086)', done_by 'auto', verified -- Marg printed it), an event
#     'auto' and one audit_log line. The rename memory's own readers then do the rest: the spine aliases the new name to the old key (a size
#     of a shared family keeps its own key, S605), the stock of record reads one row with the old name's count, the item ledger one item.
#  usage:  python rename_auto.py run   [--db PATH] [--spine PATH] [--dry]     (cron every 10 minutes 08-23 IST, before the spine's build)
#          python rename_auto.py show  [--db PATH]
#          python rename_auto.py undo  ID|all [--db PATH]                      (marks undone_at; the next spine build drops the alias)
#  The switch /root/finance/_off/ALL_OFF stops 'run'. No phone number, no patient detail is read or printed here.
# =============================================================================
import collections
import datetime as dt
import json
import os
import re
import sqlite3
import sys

KIT = "S1086_ONE_ITEM_LIST"
VERSION = "1.0"
HERE = os.path.dirname(os.path.abspath(__file__))
DB_DEFAULT = os.environ.get("FINANCE_DB") or os.path.join(HERE, "finance.db")
OFF = os.path.join(HERE, "_off", "ALL_OFF")
BY = "marg closing (S1086)"
WHO = "auto"


def now_ist():
    return (dt.datetime.utcnow() + dt.timedelta(hours=5, minutes=30)).replace(microsecond=0)


def norm(s):
    return re.sub(r"\s+", " ", str(s or "").upper()).strip()


def dmy(iso):
    try:
        return dt.date.fromisoformat(str(iso)[:10]).strftime("%d-%m")
    except ValueError:
        return str(iso or "")


def _words(s):
    import data_doctor as DD                                     # noqa: PLC0415 -- beside this file: the nightly check's own fold, one rule
    return DD.words(s)


def _spine(path=None):
    import stock_watch as SW                                     # noqa: PLC0415 -- the one spine reader
    sp = SW.Spine(path) if path else SW.Spine()
    return sp if sp.ok else None


def closings(sp):
    """(newest as_on, newest md5, {norm name: [name, first as_on, last as_on]}) over every full closing the spine keeps (sp_close)."""
    import stock_record as SR                                    # noqa: PLC0415 -- the record's own pick of the newest full closing
    cap = SR.capture(sp)
    if not cap:
        return None, None, {}
    day = {}
    for r in sp.q("SELECT DISTINCT source_md5 AS m, as_on FROM sp_close"):
        day[str(r["m"])] = str(r["as_on"])
    day[str(cap["md5"])] = str(cap["as_on"])
    seen = {}
    for r in sp.q("SELECT md5, name FROM sp_close_name"):
        d = day.get(str(r["md5"]))
        if not d or not r["name"]:
            continue
        n = norm(r["name"])
        s = seen.get(n)
        if s is None:
            seen[n] = [str(r["name"]).strip(), d, d]
        else:
            s[1], s[2] = min(s[1], d), max(s[2], d)
    now = {norm(r["name"]) for r in sp.q("SELECT name FROM sp_close_name WHERE md5=?", cap["md5"]) if r["name"]}
    return cap["as_on"], cap["md5"], {n: v + [n in now] for n, v in seen.items()}


def known(con):
    """Every name the rename memory holds (old, new, in any state) -- a pair is never made twice, a taken-back pair never re-made."""
    out = set()
    if con.execute("SELECT 1 FROM sqlite_master WHERE name='marg_item_rename'").fetchone():
        for o, n in con.execute("SELECT old_name, new_name FROM marg_item_rename"):
            out.add(norm(o))
            out.add(norm(n))
    if con.execute("SELECT 1 FROM sqlite_master WHERE name='marg_item_rename_event'").fetchone():
        for (s,) in con.execute("SELECT seen_name FROM marg_item_rename_event WHERE event='accepted' AND seen_name IS NOT NULL"):
            out.add(norm(s))
    return out


def counted(con):
    """The names the stock of record holds with a shelf figure (its own row, or a printed form of it)."""
    out = set()
    if not con.execute("SELECT 1 FROM sqlite_master WHERE name='stock_of_record'").fetchone():
        return out
    for item, forms in con.execute("SELECT item, forms_json FROM stock_of_record WHERE shelf_units IS NOT NULL"):
        out.add(norm(item))
        try:
            out.update(norm(f) for f in json.loads(forms or "[]"))
        except (TypeError, ValueError):
            pass
    return out


def pairs(con, sp):
    """[dict(old, new, old_last, new_first, as_on, md5)] -- the renames Marg's closings show and the memory does not hold yet."""
    as_on, md5, seen = closings(sp)
    if not as_on:
        return []
    have, cnt = known(con), counted(con)
    by = collections.defaultdict(lambda: ([], []))
    for n, (name, first, last, live) in seen.items():
        if live:
            by[_words(name)][1].append((n, name, first, last))
        elif last < as_on:
            by[_words(name)][0].append((n, name, first, last))
    out = []
    for w, (gone, new) in sorted(by.items()):
        if len(w) < 2 or len(gone) != 1 or len(new) != 1:
            continue                                             # one-to-one only: a family or a doubt is never joined by itself
        (gn, gname, _gf, glast), (nn, nname, nfirst, _nl) = gone[0], new[0]
        if gn in have or nn in have or gn not in cnt or nfirst <= glast:
            continue
        out.append(dict(old=gname, new=nname, old_last=glast, new_first=nfirst, as_on=as_on, md5=md5))
    return out


def write(con, P, ts=None):
    """One row + one event + one audit line per pair, in one transaction. Returns the new ids."""
    import item_alias as IA                                      # noqa: PLC0415 -- the rename memory's own table, clips and event log
    ts = ts or now_ist().isoformat()
    IA.ensure(con)
    ids = []
    con.execute("BEGIN IMMEDIATE")
    try:
        for p in P:
            note = ("S1086: renamed in Marg -- %s last in its closing of %s, %s first printed %s, the same words; joined by itself (D1232)"
                    % (p["old"], dmy(p["old_last"]), p["new"], dmy(p["new_first"])))
            cur = con.execute(
                "INSERT INTO marg_item_rename (old_name, new_name, old20, old27, new20, new27, family, planned_by, planned_at, done_by, done_at,"
                " verified_at, verified_md5, verified_as_on, seen_n, note, verified_k20) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,0,?,?)",
                (p["old"], p["new"], IA.clip(p["old"], 20), IA.clip(p["old"], 27), IA.clip(p["new"], 20), IA.clip(p["new"], 27), "", BY, ts,
                 WHO, ts, ts, p["md5"], p["new_first"], note, IA.clip(p["new"], 20)))
            rid = int(cur.lastrowid)
            IA._event(con, rid, "auto", WHO, ts, seen_name=p["new"], as_on=p["as_on"], md5=p["md5"], note=note)
            IA._audit(con, WHO, "auto_rename", dict(kit=KIT, id=rid, old=p["old"], new=p["new"], old_last=p["old_last"], new_first=p["new_first"]))
            ids.append(rid)
        con.commit()
    except Exception:
        con.rollback()
        raise
    return ids


def undo(con, which, ts=None):
    """Take back this kit's joins (one id, or 'all'): undone_at is set, an event and an audit line written; the row is never deleted."""
    import item_alias as IA                                      # noqa: PLC0415
    ts = ts or now_ist().isoformat()
    q = "SELECT id, old_name, new_name FROM marg_item_rename WHERE planned_by=? AND done_by=? AND undone_at IS NULL"
    a = [BY, WHO]
    if str(which) != "all":
        q += " AND id=?"
        a.append(int(which))
    rows = con.execute(q, a).fetchall()
    con.execute("BEGIN IMMEDIATE")
    try:
        for rid, o, n in rows:
            con.execute("UPDATE marg_item_rename SET undone_at=? WHERE id=?", (ts, rid))
            IA._event(con, rid, "undo", WHO, ts, note="S1086 undo")
            IA._audit(con, WHO, "auto_rename_undo", dict(kit=KIT, id=rid, old=o, new=n))
        con.commit()
    except Exception:
        con.rollback()
        raise
    return [r[0] for r in rows]


def main(argv):
    a = list(argv[1:])
    cmd = a.pop(0) if a and not a[0].startswith("--") else "run"
    db, spine_path, dry, arg = DB_DEFAULT, None, False, None
    while a:
        x = a.pop(0)
        if x == "--db" and a:
            db = a.pop(0)
        elif x == "--spine" and a:
            spine_path = a.pop(0)
        elif x == "--dry":
            dry = True
        else:
            arg = x
    stamp = now_ist().strftime("%d-%b %H:%M IST")
    if cmd == "run":
        if os.path.exists(OFF):
            print("S1086 rename_auto %s: switched off (%s) -- nothing read" % (stamp, OFF))
            return 0
        sp = _spine(spine_path)
        if sp is None:
            print("S1086 rename_auto %s: the spine could not be opened -- nothing written" % stamp)
            return 0
        con = sqlite3.connect(db, timeout=30, isolation_level=None)
        try:
            P = pairs(con, sp)
            ids = [] if dry or not P else write(con, P)
        finally:
            con.close()
        for p in P:
            print("  %s -> %s (last %s, first %s)" % (p["old"], p["new"], p["old_last"], p["new_first"]))
        print("S1086 rename_auto %s: run · joined %d%s" % (stamp, len(P), " (dry, nothing written)" if dry else (" ids %s" % ids if ids else "")))
        return 0
    if cmd == "show":
        con = sqlite3.connect(db)
        n = 0
        for r in con.execute("SELECT id, old_name, new_name, done_at, undone_at FROM marg_item_rename WHERE planned_by=? ORDER BY id", (BY,)):
            n += 1
            print("  %s  %s -> %s  joined %s%s" % (r[0], r[1], r[2], str(r[3])[:16], ("  TAKEN BACK " + str(r[4])[:16]) if r[4] else ""))
        print("S1086 rename_auto: %d join(s) made by the closings" % n)
        return 0
    if cmd == "undo" and arg:
        con = sqlite3.connect(db, timeout=30, isolation_level=None)
        try:
            ids = undo(con, arg)
        finally:
            con.close()
        print("S1086 rename_auto %s: undo · taken back %d %s" % (stamp, len(ids), ids))
        return 0
    print(__doc__ or "usage: rename_auto.py run|show|undo ID|all [--db PATH] [--spine PATH] [--dry]")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))

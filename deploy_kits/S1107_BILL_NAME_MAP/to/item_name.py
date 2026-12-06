#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# =============================================================================
#  item_name.py  ·  v1.0  ·  kit S1087_ONE_ITEM_LIST_V2  ·  Sanjeevni session 608  ·  03-Dec-2026
#  Plan v2 STEP 2 (S607_CONSOLIDATION_PLAN_v2, his OK 09:24 IST 03-Dec, D1239): ONE item list, ONE name reader.
#
#  1. THE NAME (2a). current_name(key) -- the name Marg printed for that key in the newest full closing that prints it, read from the
#     evidence spine's sp_item_current (spine_build S1087.1). name_of(text) -- any spelling (an old name, a 20-letter sale clip, a counter's
#     spelling) to Marg's current name through the spine's own key and aliases. A key the newest closing does not print answers its last
#     printed name with gone=True and the day (gone_since) -- never shown as a live item.
#  2. THE SELF-JOIN (2b). Run inside the spine's own 10-minute run (# S331_SPINE: evidence -> join -> build). A gone name + exactly one live
#     name with the same words (data_doctor.words, the nightly check's own fold), the live one first printed in a LATER closing than the gone
#     one's last (on or after by day; never in one closing together), the gone one counted on the shelf (the stock of record), neither in
#     the rename memory in any state (the memory wins; a taken-back join is never re-made) -> one row in the rename memory
#     (marg_item_rename, planned_by 'marg closing (S1087)', done_by 'auto', verified), one event, one audit line. The spine's existing
#     reader of the memory (rename_aliases) does the rest at the build that follows.
#  3. HIS ANSWERS (2c). item_name_answer: his word on a name the system could not settle (03-Dec 19:5x IST: THIO Q AP TAB merged into
#     THIO Q AP; I-FER 500 TAB a slip, ignored; PREDNOSIS 8 -- he renames METHYL PREDNOSIS 8 back to PREDNOSIS 8 in Marg himself).
#  4. THE MORNING FLAG (2d). A new 20- or 27-letter clash between two current names, or a 29-letter name that clashes at 20/27 -> one
#     one-tap Marg job on Amir's card (amir_job kind 'tap', Hinglish, actionable only) with the suggested name; it closes by itself when
#     the next closing prints no clash. A new unsure rename -> the nightly check (UNSURE_RENAME), for Claude to bring to him.
#  5. THE NIGHTLY COUNTS. doctor_checks() is called by data_doctor.run: UNSURE_RENAME . FLAG_OPEN (an Amir name job older than its
#     morning) . SALE_NO_ITEM (a sale line whose key the spine does not hold).
#  usage:  python item_name.py join   [--db PATH] [--spine PATH] [--dry]   (the # S331_SPINE line, before the build)
#          python item_name.py flags  [--db PATH] [--spine PATH] [--dry]   (the same line, after the build)
#          python item_name.py show   [--db PATH] [--spine PATH]
#          python item_name.py name   TEXT [--spine PATH]
#          python item_name.py undo   ID|all [--db PATH]
#  Switches: /root/finance/_off/ALL_OFF stops join and flags; setting item_name.join_on / item_name.flags_on (1) -- 0 = nothing written.
#  No phone number, no patient detail is read or printed here.
# =============================================================================
import collections
import datetime as dt
import json
import os
import re
import sqlite3
import sys

KIT = "S1087_ONE_ITEM_LIST_V2"
VERSION = "1.0"
HERE = os.path.dirname(os.path.abspath(__file__))
DB_DEFAULT = os.environ.get("FINANCE_DB") or os.path.join(HERE, "finance.db")
SPINE_DEFAULT = os.environ.get("SPINE_DB") or os.path.join(HERE, "spine", "spine.db")
OFF = os.path.join(HERE, "_off", "ALL_OFF")
BY = "marg closing (S1087)"
WHO = "auto"
JOB_PREFIX = "S1087:clash:"
RENAMES_FROM = "2026-10-10"                   # rule 5 of the plan: no repair before 10-Oct; an older gone name is not a rename question
SETTINGS = (("item_name.join_on", "1", "S1087: a Marg rename seen in the closings joins by itself (1) / nothing written (0)"),
            ("item_name.flags_on", "1", "S1087: a new 20/27-letter name clash becomes a one-tap Marg job on Amir's card (1) / nothing (0)"))
DDL = ("CREATE TABLE IF NOT EXISTS item_name_answer (name TEXT PRIMARY KEY, answer TEXT NOT NULL, target TEXT, by_user TEXT NOT NULL, "
       "at TEXT NOT NULL, note TEXT)",)
ANSWERS = (("merged", "merged in Marg into another item -- gone, never a live item"),
           ("ignore", "a slip in Marg, corrected -- nothing to do"),
           ("owner_renames", "he renames it in Marg himself -- the next closing settles it"),
           ("join", "the same item renamed -- joined in the rename memory"))
SEED = (("THIO Q AP TAB", "merged", "THIO Q AP", "manoj", "2026-12-03T19:52:00",
         "his word 03-Dec 19:5x IST (S608): merged into THIO Q AP in Marg"),
        ("I-FER 500 TAB", "ignore", "", "manoj", "2026-12-03T19:52:00",
         "his word 03-Dec 19:5x IST (S608): one closing only (28-Oct), the day VFER -> V FER -- a slip, ignore"),
        ("PREDNOSIS 8", "owner_renames", "METHYL PREDNOSIS 8", "manoj", "2026-12-03T19:52:00",
         "his word 03-Dec 19:5x IST (S608): PREDNOSIS 8 -> METHYL PREDNOSIS 8 is NOT a rename to join; he renames it to PREDNOSIS 8 in Marg"))


def now_ist():
    return (dt.datetime.utcnow() + dt.timedelta(hours=5, minutes=30)).replace(microsecond=0)


def norm(s):
    return re.sub(r"\s+", " ", str(s or "").upper()).strip()


def dmy(iso):
    try:
        return dt.date.fromisoformat(str(iso)[:10]).strftime("%d-%m")
    except ValueError:
        return str(iso or "")


def words(s):
    import data_doctor as DD                                     # noqa: PLC0415 -- the nightly check's own fold: one rule
    return DD.words(s)


def _has(con, t):
    return con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (t,)).fetchone() is not None


def setting(con, key):
    d = dict((k, v) for k, v, _n in SETTINGS).get(key, "")
    try:
        r = con.execute("SELECT value FROM setting WHERE key=?", (key,)).fetchone()
    except sqlite3.Error:
        r = None
    return str(r[0]).strip() if r and r[0] not in (None, "") else d


def ensure(con):
    for ddl in DDL:
        con.execute(ddl)
    if _has(con, "setting"):
        for k, v, n in SETTINGS:
            con.execute("INSERT OR IGNORE INTO setting (key, value, note) VALUES (?,?,?)", (k, v, n))
    for s in SEED:
        con.execute("INSERT OR IGNORE INTO item_name_answer (name, answer, target, by_user, at, note) VALUES (?,?,?,?,?,?)", s)


# ------------------------------------------------------------------ the spine, read only
class Spine(object):
    """The evidence spine, read only. ok is False when the file or its S1087 table is missing (an older spine): every reader then falls
    back to what the spine has always kept (sp_item's newest spelling) and says so in .why."""

    def __init__(self, path=None):
        self.path = path or SPINE_DEFAULT
        self.ok, self.why, self.con = False, "", None
        try:
            if not os.path.exists(self.path):
                self.why = "no spine file"
                return
            self.con = sqlite3.connect("file:%s?mode=ro" % self.path, uri=True)
            self.has_current = _has(self.con, "sp_item_current")
            self.ok = True
        except sqlite3.Error as e:
            self.why = repr(e)[:120]

    def q(self, s, *a):
        return self.con.execute(s, a).fetchall()

    def close(self):
        if self.con:
            self.con.close()


_CACHE = {}


def _table(sp):
    """{k20: dict(name, gone, since, n_names)} and {alias: k20} -- read once per spine file and its modification time."""
    try:
        st = os.stat(sp.path)
        tag = (sp.path, st.st_mtime_ns)
    except OSError:
        tag = (sp.path, None)
    if tag in _CACHE:
        return _CACHE[tag]
    cur = {}
    if sp.has_current:
        for k, n, a, newest, nn in sp.q("SELECT k20, name, as_on, in_newest, n_names FROM sp_item_current"):
            cur[k] = dict(name=n, gone=not newest, since=a, n_names=nn)
    else:                                                        # an older spine: the newest spelling the spine saw (no gone flag)
        for k, n, last in sp.q("SELECT k20, name, MAX(last_seen) FROM sp_item GROUP BY k20"):
            cur[k] = dict(name=n, gone=False, since=last, n_names=1)
    alias = {a: k for a, k in sp.q("SELECT alias, k20 FROM sp_alias")}
    _CACHE.clear()
    _CACHE[tag] = (cur, alias)
    return cur, alias


def key_of(text, sp):
    """Any spelling -> the spine's key: the 20-letter key over the pad fold (item_alias._Kf, the spine's own), then its alias."""
    import item_alias as IA                                      # noqa: PLC0415
    k = IA._Kf(text)
    _cur, alias = _table(sp)
    return alias.get(k, k)


def current(key, sp=None):
    """dict(name, gone, since, n_names) for a key, or None. gone: the newest closing does not print it (since = the last day it did)."""
    own = sp is None
    sp = sp or Spine()
    try:
        if not sp.ok:
            return None
        cur, _alias = _table(sp)
        return cur.get(key)
    finally:
        if own:
            sp.close()


def current_name(key, sp=None):
    """THE reader of a displayed name (A-D212): Marg's current name for the key; '' when the spine has no such key."""
    c = current(key, sp)
    return c["name"] if c else ""


def name_of(text, sp=None):
    """Any spelling -> Marg's current name ('' when the spine does not know it)."""
    own = sp is None
    sp = sp or Spine()
    try:
        if not sp.ok:
            return ""
        return current_name(key_of(text, sp), sp)
    finally:
        if own:
            sp.close()


# ------------------------------------------------------------------ 2b: the self-join
def of_bill_line(con, dealer, printed, sp=None):
    """S1107 (A-D218, S613 Part B v2 B1): THE reader of a paper's line -> (item key, 'known' | 'likely' | 'unsure'), through the learnt
    map s454_item_name (bill_name.py holds the rule). Every page and job that reads a paper's line asks this, nothing else (SJ-3)."""
    import bill_name as BN                                       # noqa: PLC0415 -- beside this file
    return BN.of_bill_line(con, dealer, printed, sp)


def closings(sp):
    """(captures newest last, {norm name: dict(name, first, last, caps:set, live)}) over every capture the spine keeps by printed name."""
    caps = [r[0] for r in sp.q("SELECT e.md5 FROM sp_export e WHERE e.md5 IN (SELECT DISTINCT md5 FROM sp_close_name) "
                               "ORDER BY e.as_on, e.stamp, e.md5")]
    rank = {m: i for i, m in enumerate(caps)}
    ason = {m: a for m, a in sp.q("SELECT md5, as_on FROM sp_export")}
    seen = {}
    for m, n, k in sp.q("SELECT DISTINCT md5, name, k20 FROM sp_close_name"):
        if m not in rank or not n:
            continue
        s = seen.setdefault(norm(n), dict(name=str(n).strip(), caps=set(), k20=k))
        s["caps"].add(rank[m])
    top = len(caps) - 1
    for s in seen.values():
        s["first"], s["last"] = min(s["caps"]), max(s["caps"])
        s["first_day"], s["last_day"] = ason.get(caps[s["first"]], ""), ason.get(caps[s["last"]], "")
        s["live"] = top in s["caps"]
    return caps, seen


def known(con):
    """Every name the rename memory holds (old or new, any state) and every name he answered -- never re-judged."""
    out = set()
    if _has(con, "marg_item_rename"):
        for o, n in con.execute("SELECT old_name, new_name FROM marg_item_rename"):
            out.add(norm(o))
            out.add(norm(n))
    if _has(con, "item_name_answer"):
        for (n,) in con.execute("SELECT name FROM item_name_answer"):
            out.add(norm(n))
    return out


def memory_keys(con, sp):
    """The spine keys of every OLD name the rename memory holds (done, not taken back): a gone spelling under such a key -- the same day's
    in-between spelling of a two-step rename (SHOULDER IMMOBILISE L UNISON, printed once on 10-Oct) -- is already settled by the memory."""
    out = set()
    if _has(con, "marg_item_rename"):
        for (o,) in con.execute("SELECT old_name FROM marg_item_rename WHERE done_at IS NOT NULL AND undone_at IS NULL"):
            out.add(key_of(o, sp))
    return out


def counted(con):
    """The names the stock of record holds with a shelf figure (its own row, or a printed form of it)."""
    out = set()
    if not _has(con, "stock_of_record"):
        return out
    for item, forms in con.execute("SELECT item, forms_json FROM stock_of_record WHERE shelf_units IS NOT NULL"):
        out.add(norm(item))
        try:
            out.update(norm(f) for f in json.loads(forms or "[]"))
        except (TypeError, ValueError):
            pass
    return out


def pairs(con, sp):
    """(joins, unsure) -- joins: one-to-one renames Marg's closings show and the memory does not hold; unsure: gone names since 10-Oct
    the rule cannot settle (no partner, several, or not counted), not in the memory and not answered."""
    caps, seen = closings(sp)
    if not caps:
        return [], []
    have, cnt, memk = known(con), counted(con), memory_keys(con, sp)
    by = collections.defaultdict(lambda: ([], []))
    for n, s in seen.items():
        by[words(s["name"])][1 if s["live"] else 0].append((n, s))
    joins, unsure = [], []
    for w, (gone, live) in sorted(by.items()):
        gone = [(n, s) for n, s in gone if n not in have and s.get("k20") not in memk]
        live = [(n, s) for n, s in live if n not in have]
        for gn, gs in gone:
            if gs["last_day"] < RENAMES_FROM:
                continue
            ok = [(ln, ls) for ln, ls in live if ls["first"] > gs["last"] and ls["first_day"] >= gs["last_day"] and not (ls["caps"] & gs["caps"])]
            if len(w) >= 2 and len(gone) == 1 and len(ok) == 1 and len(live) == 1 and gn in cnt:
                ln, ls = ok[0]
                joins.append(dict(old=gs["name"], new=ls["name"], old_last=gs["last_day"], new_first=ls["first_day"], md5=caps[-1]))
            else:
                unsure.append(dict(name=gs["name"], last=gs["last_day"], partners=[ls["name"] for _ln, ls in ok], counted=gn in cnt))
    return joins, unsure


def write(con, P, ts=None):
    """One memory row + one event + one audit line per pair, in one transaction. Returns the new ids."""
    import item_alias as IA                                      # noqa: PLC0415 -- the rename memory's own table, clips and event log
    ts = ts or now_ist().isoformat()
    IA.ensure(con)
    ids = []
    con.execute("BEGIN IMMEDIATE")
    try:
        for p in P:
            note = ("S1087: renamed in Marg -- %s last printed %s, %s first printed %s (a later closing), the same words; joined by itself (D1239)"
                    % (p["old"], dmy(p["old_last"]), p["new"], dmy(p["new_first"])))
            cur = con.execute(
                "INSERT INTO marg_item_rename (old_name, new_name, old20, old27, new20, new27, family, planned_by, planned_at, done_by, done_at,"
                " verified_at, verified_md5, verified_as_on, seen_n, note, verified_k20) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,0,?,?)",
                (p["old"], p["new"], IA.clip(p["old"], 20), IA.clip(p["old"], 27), IA.clip(p["new"], 20), IA.clip(p["new"], 27), "", BY, ts,
                 WHO, ts, ts, p["md5"], p["new_first"], note, IA.clip(p["new"], 20)))
            rid = int(cur.lastrowid)
            IA._event(con, rid, "auto", WHO, ts, seen_name=p["new"], as_on=p["new_first"], md5=p["md5"], note=note)
            IA._audit(con, WHO, "auto_rename", dict(kit=KIT, id=rid, old=p["old"], new=p["new"], old_last=p["old_last"], new_first=p["new_first"]))
            ids.append(rid)
        con.commit()
    except Exception:
        con.rollback()
        raise
    return ids


def undo(con, which, ts=None):
    """Take back this kit's joins (one id, or 'all'): undone_at set, an event and an audit line; the row is never deleted, never re-made."""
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
            IA._event(con, rid, "undo", WHO, ts, note="S1087 undo")
            IA._audit(con, WHO, "auto_rename_undo", dict(kit=KIT, id=rid, old=o, new=n))
        con.commit()
    except Exception:
        con.rollback()
        raise
    return [r[0] for r in rows]


# ------------------------------------------------------------------ 2d: the morning flag (Amir's one-tap Marg job)
def clashes(names):
    """[(a, b, width)] -- two current names whose first 20 or 27 letters are the same (Marg's sale and purchase clips)."""
    out = []
    for width in (20, 27):
        by = collections.defaultdict(list)
        for n in names:
            by[norm(n)[:width].strip()].append(n)
        for k, ns in sorted(by.items()):
            if len(ns) > 1:
                ns = sorted(ns)
                for b in ns[1:]:
                    out.append((ns[0], b, width))
    seen, uniq = set(), []
    for a, b, w in out:
        if (a, b) not in seen:
            seen.add((a, b))
            uniq.append((a, b, w))
    return uniq


def suggest(name, other, names):
    """A suggested Marg name for `name` (<= 29 letters) whose first 20 and 27 letters clash with no other current name: the words it does
    not share with `other` moved to just after its first two words (the 10-Oct shape: ANKLE BINDER M BAMBOO). '' when none fits."""
    w, o = norm(name).split(), set(norm(other).split())
    diff = [x for x in w if x not in o]
    if not diff or len(w) < 3:
        return ""
    rest = [x for x in w if x not in diff]
    cand = " ".join(rest[:2] + diff + rest[2:])
    if len(cand) > 29 or cand == norm(name):
        return ""
    others = [norm(n) for n in names if norm(n) != norm(name)]
    for width in (20, 27):
        if any(cand[:width].strip() == x[:width].strip() for x in others):
            return ""
    return cand


def flag_jobs(con, sp, ts=None):
    """One amir_job 'tap' per clash not yet carded; a carded clash the newest closing no longer shows is closed by itself."""
    ts = ts or now_ist().isoformat()
    cur, _alias = _table(sp)
    names = [v["name"] for v in cur.values() if not v["gone"] and v["n_names"] == 1]
    want = {}
    for a, b, width in clashes(names):
        key = JOB_PREFIX + norm(a)[:width].strip()
        s = suggest(b, a, names) or suggest(a, b, names)
        tgt = b if suggest(b, a, names) else a
        txt = ("Marg mein naam badlo: %s -> %s" % (tgt, s)) if s else ("Marg mein naam badlo: %s / %s -- pehle %d akshar ek jaise" % (a, b, width))
        want[key] = (txt, "%s . %s" % (a, b))
    made, closed = 0, 0
    if not _has(con, "amir_job"):
        return made, closed
    con.execute("BEGIN IMMEDIATE")
    try:
        for key, (txt, sub) in want.items():
            made += con.execute("INSERT OR IGNORE INTO amir_job (key, kind, subject, text_hi, sub_hi, created_at, created_by, show_from) "
                                "VALUES (?,?,?,?,?,?,?,?)", (key, "tap", "Marg item name clash", txt, sub, ts, BY, ts[:10])).rowcount
        for jid, key in con.execute("SELECT id, key FROM amir_job WHERE key LIKE ? AND done_at IS NULL", (JOB_PREFIX + "%",)).fetchall():
            if key not in want:
                con.execute("UPDATE amir_job SET done_at=?, done_how=? WHERE id=?", (ts, "marg closing (S1087): no clash any more", jid))
                closed += 1
        con.commit()
    except Exception:
        con.rollback()
        raise
    return made, closed


# ------------------------------------------------------------------ the nightly counts (data_doctor.run calls this)
def doctor_checks(con, sp_path=None):
    """[(code, sev, item, detail)] for the nightly check: UNSURE_RENAME (amber) . FLAG_OPEN (amber) . SALE_NO_ITEM (red) . S1107: MAP_CONFLICT
    (red) . BILL_NAME_UNSURE (amber), from bill_name.py."""
    out = []
    sp = Spine(sp_path)
    try:
        if not sp.ok:
            return [("CHECK_FAILED", "amber", "item_name", "the spine is not readable: %s" % sp.why)]
        ensure(con)
        _j, unsure = pairs(con, sp)
        for u in unsure:
            out.append(("UNSURE_RENAME", "amber", u["name"], "last printed %s; partners %s; counted %s" % (u["last"], u["partners"] or "none", u["counted"])))
        if _has(con, "amir_job"):
            day = now_ist().date().isoformat()
            for key, sub, made in con.execute("SELECT key, sub_hi, created_at FROM amir_job WHERE key LIKE ? AND done_at IS NULL",
                                              (JOB_PREFIX + "%",)):
                if str(made)[:10] < day:
                    out.append(("FLAG_OPEN", "amber", sub or key, "Amir's Marg name job open since %s" % str(made)[:10]))
        keys = {r[0] for r in sp.q("SELECT DISTINCT k20 FROM sp_item")}
        for k, d in sp.q("SELECT k20, MAX(date) FROM sp_sale_line WHERE date >= ? GROUP BY k20", RENAMES_FROM):
            if k not in keys:
                out.append(("SALE_NO_ITEM", "red", k, "sold up to %s under a key the spine does not hold" % d))
        try:                                                     # S1107: MAP_CONFLICT (red) . BILL_NAME_UNSURE (amber), fail-soft
            import bill_name as BN                               # noqa: PLC0415 -- beside this file
            out.extend(BN.doctor_checks(con, sp))
        except Exception as e:                                   # noqa: BLE001 -- a check that cannot run is itself a finding
            out.append(("CHECK_FAILED", "amber", "bill_name", repr(e)[:200]))
    finally:
        sp.close()
    return out


# ------------------------------------------------------------------ the command line
def main(argv):
    a = list(argv[1:])
    cmd = a.pop(0) if a and not a[0].startswith("--") else "show"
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
    if cmd in ("join", "flags"):
        if os.path.exists(OFF):
            print("S1087 item_name %s %s: switched off (%s) -- nothing read" % (cmd, stamp, OFF))
            return 0
        sp = Spine(spine_path)
        if not sp.ok:
            print("S1087 item_name %s %s: the spine could not be opened (%s) -- nothing written" % (cmd, stamp, sp.why))
            return 0
        con = sqlite3.connect(db, timeout=30, isolation_level=None)
        try:
            ensure(con)
            if cmd == "join":
                if setting(con, "item_name.join_on") != "1":
                    print("S1087 item_name join %s: item_name.join_on is 0 -- nothing written" % stamp)
                    return 0
                P, U = pairs(con, sp)
                ids = [] if dry or not P else write(con, P)
                for p in P:
                    print("  join %s -> %s (last %s, first %s)" % (p["old"], p["new"], p["old_last"], p["new_first"]))
                print("S1087 item_name join %s: joined %d . unsure %d%s" % (stamp, len(P), len(U), " (dry)" if dry else (" ids %s" % ids if ids else "")))
            else:
                if setting(con, "item_name.flags_on") != "1" or not sp.has_current:
                    print("S1087 item_name flags %s: off or an older spine -- nothing written" % stamp)
                    return 0
                if dry:
                    cur, _al = _table(sp)
                    print("S1087 item_name flags %s: clashes %s (dry)" % (stamp, clashes([v["name"] for v in cur.values() if not v["gone"] and v["n_names"] == 1])))
                else:
                    m, c = flag_jobs(con, sp)
                    print("S1087 item_name flags %s: carded %d . closed %d" % (stamp, m, c))
        finally:
            con.close()
            sp.close()
        return 0
    if cmd == "show":
        sp = Spine(spine_path)
        con = sqlite3.connect(db)
        try:
            ensure(con)
            if not sp.ok:
                print("S1087 item_name: keys - . the spine is not readable (%s)" % sp.why)
            else:
                cur, _al = _table(sp)
                live = sum(1 for v in cur.values() if not v["gone"])
                P, U = pairs(con, sp)
                print("S1087 item_name: keys %d . live %d . gone %d . to join %d . unsure %d%s" % (len(cur), live, len(cur) - live, len(P), len(U),
                                                                                                    "" if sp.has_current else " (spine before S1087.1)"))
                for u in U:
                    print("  unsure  %s (last %s) partners %s counted %s" % (u["name"], u["last"], u["partners"], u["counted"]))
            for r in con.execute("SELECT id, old_name, new_name, done_at, undone_at FROM marg_item_rename WHERE planned_by=? ORDER BY id", (BY,)) \
                    if _has(con, "marg_item_rename") else []:
                print("  joined  %s  %s -> %s  %s%s" % (r[0], r[1], r[2], str(r[3])[:16], ("  TAKEN BACK " + str(r[4])[:16]) if r[4] else ""))
            for r in con.execute("SELECT name, answer, target FROM item_name_answer ORDER BY name"):
                print("  answer  %s: %s %s" % r)
        finally:
            con.close()
            sp.close()
        return 0
    if cmd == "name" and arg:
        sp = Spine(spine_path)
        try:
            k = key_of(arg, sp) if sp.ok else ""
            print("%s -> key %r -> %r %s" % (arg, k, current_name(k, sp), current(k, sp) or ""))
        finally:
            sp.close()
        return 0
    if cmd == "undo" and arg:
        con = sqlite3.connect(db, timeout=30, isolation_level=None)
        try:
            ids = undo(con, arg)
        finally:
            con.close()
        print("S1087 item_name undo %s: taken back %d %s" % (stamp, len(ids), ids))
        return 0
    print("usage: item_name.py join|flags|show|name TEXT|undo ID|all [--db PATH] [--spine PATH] [--dry]")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))

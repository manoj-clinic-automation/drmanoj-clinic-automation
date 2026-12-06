#!/usr/bin/env python3
# =============================================================================================================================
#  bill_name.py  ·  v1.2  ·  kit S1112_TRACK_ON_READER (06-Dec-2026, Sanjeevni session 621)  ·  S617_BUILD_SEQUENCE item SJ-3 (second half)
#  v1.2: verdict(con, dealer, printed, item) -> yes | no | maybe -- the reader's word on ONE pair (a paper line, an item), for the two
#  live pairers (order_track.match_lines, provisional_s781.pair_lines): yes = the reader KNOWS the line is that item; no = it KNOWS the
#  line is another item; maybe = the reader is not sure (likely / unsure / a shared old key) -- the pairer's old rule decides.
#  The spine is read through one cached handle (re-opened when the file changes).
#  v1.0 S1107_BILL_NAME_MAP (S618).  v1.1 (F-2005): an item he answered MERGED in Marg (item_name_answer, e.g. THIO Q AP TAB -> THIO Q AP)
#  is read as the item it was merged into -- by the reader and by MAP_CONFLICT; a pair he struck (s454_item_name_struck) is never a conflict; nor is a name whose gone key two old
#  names share (A-D215: the pre-10-Oct TYNOR WRIST SPLINT R covered RT L and RT M).
#  S613_BILL_NAME_MAP_PLAN Part B v2 (S617_PLAN_REVIEW): B1 one map + one reader . B2 learnt from Marg (item_check.learn) . B8 the watch.
#
#  THE MAP is the learnt table s454_item_name (since 03-Oct, item_check.py) -- widened IN PLACE, no new store (A-D221):
#     item_key    the evidence spine's key of the learnt Marg item (item_name.key_of: a later Marg rename follows by the spine's alias)
#     certainty   known (learnt from a paper paired one-to-one with its Marg bill) . likely . unsure -- a learnt row is 'known'
#     source      marg-pair (item_check.learn) . amir-tap (B4, a later kit)
#     times_seen, first_seen, last_seen   from s454_item_name_seen: how many papers carried that spelling for that item, and when
#
#  THE ONE READER (A-D218):  of_bill_line(con, dealer, printed, sp=None) -> (item key, certainty)
#     1. the map (the dealer's own spelling, struck pairs never there)                                   -> its key, 'known'
#     2. the printed name IS a Marg name the spine holds (same key)                                       -> that key, 'known'
#     3. folded -- pack words (1'S, 10X10, 1*10, STRIP), forms (TAB, CAP, GEL ...) and units (5MG -> 5) put aside -- it equals
#        exactly ONE item the newest Marg closing prints (B3: proposes, never decides); then the same with the spaces taken out
#        (XQ-10 = XQ10), then the same words in any order (TYNOR CAST SHOE M = CAST SHOE M TYNOR); the first step that finds
#        anything decides -- two items there and the line stays unsure                                      -> that key, 'likely'
#     4. otherwise                                                                                        -> ('', 'unsure')
#     Sizes and strengths are never folded away: each size is its own Marg item (D1237).
#  Item_name.of_bill_line is the name every page and job calls (SJ-3 moves the readers; nothing reads this yet).
#
#  THE WATCH (item_name.doctor_checks -> data_doctor 00:20):
#     MAP_CONFLICT       red    one dealer's spelling learnt as one item and paired by a paper with ANOTHER item (by spine key, so a
#                               Marg rename is not a conflict)
#     BILL_NAME_UNSURE   amber  a pharmacy paper of the last 14 days not yet tied to its Marg bill, with lines whose item is unsure
#                               (the lines Amir's one-tap list will carry -- B4, a later kit)
#  Writes: only the six columns above (fill). Reads the asset app's database READ ONLY. No phone number, no patient detail.
#  Run:  python3 bill_name.py fill | show DEALER PRINTED | check      [--db PATH] [--spine PATH]   (ASSETS_DB for the paper read)
# =============================================================================================================================
import datetime as dt
import os
import re
import sqlite3
import sys

KIT = "S1114_READER_UNSURE_RENAME"
VERSION = "1.2"
HERE = os.path.dirname(os.path.abspath(__file__))
DB_DEFAULT = os.environ.get("FINANCE_DB") or os.path.join(HERE, "finance.db")
ASSETS_DEFAULT = "/root/assetapp/assets.db"
MAP = "s454_item_name"
SEEN = "s454_item_name_seen"
COLS = (("item_key", "TEXT"), ("certainty", "TEXT"), ("source", "TEXT"), ("times_seen", "INTEGER"), ("first_seen", "TEXT"),
        ("last_seen", "TEXT"))
SOURCE_LEARNT = "marg-pair"
UNSURE_DAYS = 14
UNIT_WORDS = frozenset(("MG", "ML", "GM", "GMS", "G", "MCG", "IU", "KG", "LTR"))
PACK_WORDS = frozenset(("STRIP", "STRIPS", "PCS", "PC", "NOS", "PACK", "BOX", "BOTTLE", "BTL"))


def now_ist():
    return (dt.datetime.utcnow() + dt.timedelta(hours=5, minutes=30)).replace(microsecond=0)


def _ic():
    if HERE not in sys.path:
        sys.path.insert(0, HERE)
    import item_check as IC                                   # noqa: PLC0415 -- beside this file
    return IC


def _in():
    if HERE not in sys.path:
        sys.path.insert(0, HERE)
    import item_name as IN                                    # noqa: PLC0415 -- beside this file
    return IN


def dealer_norm(s):
    """purchase_app.norm()'s fold (case, inner spacing, trailing dots) -- the form purchase_bill.supplier_norm is stored in."""
    t = re.sub(r"\s+", " ", str(s or "").upper()).strip()
    return re.sub(r"[.\s]+$", "", t)


def _has(con, t):
    return con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (t,)).fetchone() is not None


def _cols(con, t):
    return {r[1] for r in con.execute("PRAGMA table_info(%s)" % t)}


def ensure(con):
    """The map, the struck list and the seen table (item_check.ensure), then the six columns -- added in place, never a new table."""
    _ic().ensure(con)
    have = _cols(con, MAP)
    for c, t in COLS:
        if c not in have:
            con.execute("ALTER TABLE %s ADD COLUMN %s %s" % (MAP, c, t))


def fold(s):
    """B3: a printed name with pack words, forms and units put aside (5MG -> 5). Proposes only; sizes and strengths stay."""
    IC = _ic()
    u = str(s or "").upper()
    u = re.sub(r"\d+\s*[X\*]\s*\d+", " ", u)                   # 10X10 . 1*10 . 10 X 15 -- pack
    u = re.sub(r"\b\d+\s*'\s*S\b", " ", u)                    # 1'S . 10 'S -- pack
    out = []
    for t in IC.name_norm(u).split():
        if t in IC.FORM_WORDS or t in PACK_WORDS or t in UNIT_WORDS:
            continue
        if re.fullmatch(r"\d+[ST]", t):                       # 10S . 15T -- pack
            continue
        m = re.fullmatch(r"(\d+(?:\.\d+)?)(MG|ML|GM|G|MCG|IU)", t)
        if m:
            t = m.group(1)
        out.append(t)
    return " ".join(out)


_FOLD = {}
LIKELY_STEPS = (("fold", lambda f: f), ("no spaces", lambda f: f.replace(" ", "")), ("any order", lambda f: " ".join(sorted(f.split()))))


def _fold_index(sp):
    """[{form: {key}} per LIKELY_STEPS] over the items the newest Marg closing prints (gone names left out), once per spine reading."""
    IN = _in()
    cur, _alias = IN._table(sp)
    tag = id(cur)
    if tag not in _FOLD:
        idx = [{} for _s in LIKELY_STEPS]
        for k, d in cur.items():
            if d.get("gone"):
                continue
            f = fold(d.get("name"))
            if f:
                for i, (_n, fn) in enumerate(LIKELY_STEPS):
                    idx[i].setdefault(fn(f), set()).add(k)
        _FOLD.clear()
        _FOLD[tag] = idx
    return _FOLD[tag]


def likely(printed, sp):
    """B3: the one current Marg item a folded spelling proposes, or '' -- the first step that finds anything decides."""
    f = fold(printed)
    if not f:
        return ""
    for i, (_n, fn) in enumerate(LIKELY_STEPS):
        ks = _fold_index(sp)[i].get(fn(f))
        if ks:
            return next(iter(ks)) if len(ks) == 1 else ""
    return ""


def _merged(con, sp):
    """{key of a name he answered 'merged': key of the item it was merged into} -- his word (item_name_answer), read every call."""
    IN = _in()
    out = {}
    try:
        if _has(con, "item_name_answer") and sp is not None and sp.ok:
            for n, t in con.execute("SELECT name, target FROM item_name_answer WHERE answer='merged' AND COALESCE(target,'')<>''"):
                a, b = IN.key_of(n, sp), IN.key_of(t, sp)
                if a and b and a != b:
                    out[a] = b
    except sqlite3.Error:
        return {}
    return out


def _follow(key, merged):
    seen = set()
    while key in merged and key not in seen:
        seen.add(key)
        key = merged[key]
    return key


def _map_row(con, dealer, sn):
    try:
        if "item_key" in _cols(con, MAP):
            r = con.execute("SELECT item_key, marg_item, certainty FROM %s WHERE supplier_norm=? AND scan_norm=?" % MAP, (dealer, sn)).fetchone()
            return (r[0], r[1], r[2]) if r else None
        r = con.execute("SELECT marg_item FROM %s WHERE supplier_norm=? AND scan_norm=?" % MAP, (dealer, sn)).fetchone()
        return (None, r[0], None) if r else None
    except sqlite3.Error:
        return None


def of_bill_line(con, dealer, printed, sp=None):
    """THE reader of a bill line's item (A-D218): (item key, 'known' | 'likely' | 'unsure'); ('', 'unsure') when nothing decides."""
    IC, IN = _ic(), _in()
    sn = IC.name_norm(printed)
    if not sn:
        return "", "unsure"
    own = sp is None
    sp = sp or IN.Spine()
    try:
        mg = _merged(con, sp)
        r = _map_row(con, dealer_norm(dealer), sn)
        if r:
            key = r[0] or (IN.key_of(r[1], sp) if sp.ok else "")
            if key:
                return _follow(key, mg), (r[2] or "known")
        if not sp.ok:
            return "", "unsure"
        cur, _alias = IN._table(sp)
        k = IN.key_of(printed, sp)
        if k in cur:
            return _follow(k, mg), "known"
        lk = likely(printed, sp)
        return (lk, "likely") if lk else ("", "unsure")
    finally:
        if own:
            sp.close()


def fill(con, sp):
    """The six columns of every learnt row, from the row and the seen table. Returns counts. Commits."""
    IN = _in()
    ensure(con)
    seen = {}
    if _has(con, SEEN):
        for s, n, c, lo, hi in con.execute("SELECT supplier_norm, scan_norm, COUNT(DISTINCT bill_id), MIN(bill_date), MAX(bill_date) FROM %s "
                                           "GROUP BY supplier_norm, scan_norm" % SEEN):
            seen[(s, n)] = (int(c or 0), lo, hi)
    rows = con.execute("SELECT rowid, supplier_norm, scan_norm, marg_item, learnt_at, item_key, certainty, source, times_seen, first_seen, "
                       "last_seen FROM %s" % MAP).fetchall()
    out = dict(rows=len(rows), changed=0, keyed=0, no_key=0)
    for r in rows:
        rid, s, n, mi, at = r[0], r[1], r[2], r[3], str(r[4] or "")[:10]
        key = IN.key_of(mi, sp) if sp.ok else (r[5] or "")
        c, lo, hi = seen.get((s, n), (0, None, None))
        want = (key or None, r[6] or "known", r[7] or SOURCE_LEARNT, c, lo or at or None, hi or at or None)
        if key:
            out["keyed"] += 1
        else:
            out["no_key"] += 1
        if tuple(r[5:11]) != want:
            con.execute("UPDATE %s SET item_key=?, certainty=?, source=?, times_seen=?, first_seen=?, last_seen=? WHERE rowid=?" % MAP, want + (rid,))
            out["changed"] += 1
    con.commit()
    return out


def conflicts(con, sp):
    """[(dealer, spelling, learnt item, [other items])] -- a spelling paired by papers with more than one item (by spine key)."""
    IN = _in()
    if not (_has(con, SEEN) and sp.ok):
        return []
    learnt = {(r[0], r[1]): r[2] for r in con.execute("SELECT supplier_norm, scan_norm, marg_item FROM %s" % MAP)}
    struck = set()
    if _has(con, "s454_item_name_struck"):                       # S1108: a pair he struck is never a conflict
        struck = {(r[0], r[1], r[2]) for r in con.execute("SELECT supplier_norm, scan_norm, marg_item FROM s454_item_name_struck")}
    mg = _merged(con, sp)
    kf = lambda mi: _follow(IN.key_of(mi, sp), mg)                 # noqa: E731 -- S1108: a merged item is the item it went into
    cur, _alias = IN._table(sp)
    def shared_old(mi):                                            # A-D215 (S1108): a gone key two or more old names share is never an item
        d = cur.get(kf(mi)) or {}
        return bool(d.get("gone")) and int(d.get("n_names") or 1) > 1
    by = {}
    for s, n, mi in con.execute("SELECT DISTINCT supplier_norm, scan_norm, marg_item FROM %s" % SEEN):
        if (s, n, mi) not in struck and not shared_old(mi):
            by.setdefault((s, n), set()).add(mi)
    out = []
    for (s, n), items in sorted(by.items()):
        names = set(items) | ({learnt[(s, n)]} if (s, n) in learnt and not shared_old(learnt[(s, n)]) else set())
        keys = {}
        for mi in names:
            keys.setdefault(kf(mi), []).append(mi)
        if len(keys) > 1:
            first = learnt.get((s, n)) or sorted(names)[0]
            out.append((s, n, first, sorted(x for x in names if kf(x) != kf(first))))
    return out


_SPH = {}


def _spine():
    """One read-only spine handle for the live pairers, re-opened when the file is swapped (its inode or time changes)."""
    IN = _in()
    path = os.environ.get("SPINE_DB") or IN.SPINE_DEFAULT
    try:
        st = os.stat(path)
        tag = (path, st.st_ino, st.st_mtime_ns)
    except OSError:
        return None
    sp = _SPH.get("sp")
    if sp is None or _SPH.get("tag") != tag:
        if sp is not None:
            try:
                sp.close()
            except Exception:                                     # noqa: BLE001
                pass
        sp = IN.Spine(path)
        _SPH.update(sp=sp, tag=tag)
    return sp if sp.ok else None


def verdict(con, dealer, printed, item, sp=None):
    """S1112: 'yes' -- the reader KNOWS this paper line is `item`; 'no' -- it KNOWS the line is another item; 'maybe' -- not sure (a
    'likely' or unsure line, no spine, or an item whose key two old names share). Never raises."""
    try:
        IN = _in()
        sp = sp or _spine()
        if sp is None or not printed or not item:
            return "maybe"
        k, c = of_bill_line(con, dealer, printed, sp)
        if c != "known" or not k:
            return "maybe"
        ik = _follow(IN.key_of(item, sp), _merged(con, sp))
        cur, _alias = IN._table(sp)
        for kk in (k, ik):
            d = cur.get(kk) or {}
            if not d:
                return "maybe"                                    # S1114: a key the item list does not hold (a rename not yet joined)
            if d.get("gone") and int(d.get("n_names") or 1) > 1:
                return "maybe"                                    # A-D215: a key two old names share names no item
        if k == ik:
            return "yes"
        return "maybe" if kin(cur, k, ik) else "no"               # S1114: one name the other's opening words -- two Marg names of one tablet
    except Exception:                                             # noqa: BLE001 -- the pairer's old rule then
        return "maybe"


def _kin_words(name):
    """S1114: a name's words with pack words, units and pack counts (6T, 15S, 10X10) put aside; (words, form words)."""
    IC = _ic()
    u = re.sub(r"\d+\s*[X\*]\s*\d+", " ", str(name or "").upper())
    w, f = [], set()
    for t in IC.name_norm(u).split():
        if t in PACK_WORDS or t in UNIT_WORDS or re.fullmatch(r"\d+[ST]", t):
            continue
        m = re.fullmatch(r"(\d+(?:\.\d+)?)(MG|ML|GM|G|MCG|IU)", t)
        t = m.group(1) if m else t
        if t in IC.FORM_WORDS:
            f.add(t)
            continue
        w.append(t)
    return w, f


def kin(cur, a, b):
    """S1114: True when two items' current names differ only by a pack count, a unit, or a form word one of them does not print
    (LINVIZ 600 / LINVIZ 600 6T . FOLITRAX 15 / FOLITRAX 15 MG TAB) -- two Marg names of one tablet, never called different. Two
    different forms (GEL / SOLUTION) or any other word (DS, EXTRA, D3) keeps them apart. Never raises."""
    try:
        x, fx = _kin_words((cur.get(a) or {}).get("name") or a)
        y, fy = _kin_words((cur.get(b) or {}).get("name") or b)
        if not x or not y or (fx and fy and fx != fy):
            return False
        return x == y
    except Exception:                                             # noqa: BLE001
        return False


def looks_like_item(s):
    """B6 (the paper side): a line is read as an item only when it carries 3 letters or more and some word starts with a letter or
    holds 4 letters (a misread '100URAT1 25' stays a line) -- '1.00', '33BRC-06' are not items."""
    t = str(s or "")
    if len(re.findall(r"[A-Za-z]", t)) < 3:
        return False
    return any(w[0].isalpha() or len(re.findall(r"[A-Za-z]", w)) >= 4 for w in re.findall(r"[A-Za-z0-9]+", t))


def _assets_ro():
    p = os.environ.get("ASSETS_DB") or ASSETS_DEFAULT
    if not os.path.exists(p):
        return None
    try:
        return sqlite3.connect("file:%s?mode=ro" % p, uri=True, timeout=30)
    except sqlite3.Error:
        return None


def _dealer_of(con, vendor):
    v = dealer_norm(vendor)
    if not v:
        return ""
    try:
        r = con.execute("SELECT supplier_norm FROM purchase_scan_alias WHERE ocr_norm=?", (v,)).fetchone()
        if r and r[0]:
            return r[0]
        r = con.execute("SELECT supplier_norm FROM purchase_bill WHERE supplier_norm=? OR supplier_norm LIKE ? ORDER BY bill_date DESC LIMIT 1",
                        (v, v + " %")).fetchone()
        return r[0] if r else v
    except sqlite3.Error:
        return v


def unsure_papers(con, sp, days=UNSURE_DAYS, today=None):
    """[(paper, dealer, unsure names, all lines)] -- pharmacy papers of the last `days` days not tied to a Marg bill whose lines the
    reader cannot place; None when the asset app's database is not readable."""
    acon = _assets_ro()
    if acon is None:
        return None
    try:
        cols = _cols(acon, "bills")
        day = "date(%s)" % ("COALESCE(submitted_at, created_at)" if {"submitted_at", "created_at"} <= cols else "created_at")
        since = ((today or now_ist().date()) - dt.timedelta(days=days)).isoformat()
        papers = acon.execute("SELECT id, %s, vendor FROM bills WHERE kind='Pharmacy' AND status='captured' AND %s >= ? ORDER BY id"
                              % ("stamp_no" if "stamp_no" in cols else "id", day), (since,)).fetchall()
        linked = {int(r[0]) for r in con.execute("SELECT asset_bill_id FROM purchase_scan_link")} if _has(con, "purchase_scan_link") else set()
        out = []
        for pid, stamp, vendor in papers:
            if int(pid) in linked:
                continue
            names = [r[0] for r in acon.execute("SELECT item_name FROM bill_items WHERE bill_id=? ORDER BY id", (pid,))]
            names = [x for x in names if looks_like_item(x)]   # a number or a code is no item (B6; counted at paper level in SJ-3)
            if not names:
                continue
            dealer = _dealer_of(con, vendor)
            bad = [x for x in names if of_bill_line(con, dealer, x, sp)[1] == "unsure"]
            if bad:
                out.append((str(stamp or pid), dealer, bad, len(names)))
        return out
    finally:
        acon.close()


def doctor_checks(con, sp):
    """[(code, sev, item, detail)] for the nightly check (called from item_name.doctor_checks with its spine)."""
    out = []
    ensure(con)
    for s, n, first, others in conflicts(con, sp):
        out.append(("MAP_CONFLICT", "red", "%s | %s" % (s, n), "learnt as %s; a paper also pairs it with %s" % (first, ", ".join(others))))
    up = unsure_papers(con, sp)
    if up is None:
        out.append(("CHECK_FAILED", "amber", "bill_name", "the asset app's database is not readable (BILL_NAME_UNSURE not counted)"))
    else:
        for stamp, dealer, bad, n in up:
            out.append(("BILL_NAME_UNSURE", "amber", stamp, "%s: %d of %d lines, item unsure -- %s" % (dealer or "dealer not read", len(bad), n,
                                                                                                    "; ".join(bad[:5]))))
    return out


# ------------------------------------------------------------------ the command line
def main(argv):
    a = list(argv[1:])
    cmd = a.pop(0) if a and not a[0].startswith("--") else "check"
    db, spine_path, rest = DB_DEFAULT, None, []
    while a:
        x = a.pop(0)
        if x == "--db" and a:
            db = a.pop(0)
        elif x == "--spine" and a:
            spine_path = a.pop(0)
        else:
            rest.append(x)
    IN = _in()
    con = sqlite3.connect(db, timeout=60)
    sp = IN.Spine(spine_path)
    try:
        if cmd == "fill":
            print("S1107 fill: %s" % fill(con, sp))
        elif cmd == "show" and len(rest) >= 2:
            print("S1107 %s | %s -> %s" % (rest[0], rest[1], of_bill_line(con, rest[0], rest[1], sp)))
        elif cmd == "check":
            con.execute("BEGIN")
            f = doctor_checks(con, sp)
            con.rollback()
            for c in f:
                print(" | ".join(str(x) for x in c))
            print("S1107 check: %d finding(s)" % len(f))
        else:
            print(__doc__ or "usage: bill_name.py fill | show DEALER PRINTED | check")
            return 2
    finally:
        sp.close()
        con.close()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""slip_lookup.py -- kit S372_SLIP_COLUMN (session 279, 23-Sep-2026); S379_PARCHI_TIDY the same day: the day statement
runs in slip-number order and names every skipped number (slip_order, book_check).

THE OWNER, 23-Sep-2026: "assign that slip number to the daily report which you prepare so that the first column is
the physical slip number. Wherever ... physical slip number is not available, leave it blank for the time being till
the staff get used to this workflow."

One read-only question the day pages ask: which physical slip number goes with this Docterz line? The Chamber Slip
Log (slip_log.py, D557) holds one row per slip: series ('opd' = the reception book, 'xp' = the X-ray & procedure book
in his chamber), the day, the clinic ID. A Docterz line's section decides which book applies: consultations,
revisits and concession cases are OPD slips; X-rays and procedures are X-ray/Proc slips. No match -> blank, never a
guess. Reads the `slip` table only; writes nothing; a missing table (a box without the slip log) means blanks.

S1430_TWO_SLIP_BOOKS (16-Dec-2026, F-2270; the owner 21:21: "Today's statement gives lot of slips in the upper part which it
never gave"). On 15-Dec the OPD book ended at 20400 and the same day a new one began at 18401. The day was read as ONE book from
18401 to 20400, so some 2,000 numbers were named as skipped, and the new book's slips stood above the morning's. Now numbers further
apart than CARRY_MAX are two books: each has its own line, a number is called skipped only inside its own book, and the book
written first comes first.

S1638_CAUSES_AND_BOOKS (26-Dec-2026, AF-50 / F-2365, the parent's S781). The new OPD book began at 18401 -- numbers the old book
had already written (19378 -> 20400, Sep - 15-Dec). book_check read every row of a number, whatever its book, so when this book
reaches a number the old one wrote, that number would read "written" and a slip missing from the new book would never be named.
Now a row counts for a book only if the series did not leave the book's range after it and before the day being read: a row
followed, on a later day, by numbers far above the book (the old run's 20400) or far below it (a new pad started lower) is
another book's. The same rule bounds the day-before lookback. Nothing written today changes; the full book key (slip.book_id,
the D3b plan) is still to come before February 2027.

S1644_SLIP_BOOK_KEY (26-Dec-2026, the same session): the full key came. A slip row now names its book (slip.book_id, slip_log.py's
slip_book_log), so the day's books are read from book_id, never guessed from a jump, and a number is checked only against rows of its
own book. S1430's jump rule and S1638's rule stay only for a copy whose rows carry no book yet (book_id 0 or no column).
"""

SECTION_SERIES = {"consult": "opd", "revisit": "opd", "concession": "opd", "xray": "xp", "proc": "xp"}
_SKIP_STATES = ("void", "cancelled")


class _DaySlips(dict):
    """The day's {(series, clinic_id): slip_no}; .runs = {series: the day's books, in the order they were written} (S1430)."""
    runs = {}


def _runs(pairs):
    """S1430: [(slip_no, row id)] -> the books of the day, [[numbers, sorted], ...], the one written first first. A jump larger than
    CARRY_MAX is another book. S1644: [(slip_no, row id, book_id)] with every book_id set -> one list per book, by book_id."""
    if pairs and all(len(p) > 2 and p[2] for p in pairs):
        by = {}
        for no, rid, bid in pairs:
            g = by.setdefault(bid, [[], rid])
            g[0].append(no)
            g[1] = min(g[1], rid)
        return [sorted(nos) for nos, _rid in sorted(by.values(), key=lambda g: g[1])]
    pairs = [p[:2] for p in pairs]
    got = []
    for no, rid in sorted(pairs):
        if got and no - got[-1][0][-1] <= CARRY_MAX:
            got[-1][0].append(no)
            got[-1][1] = min(got[-1][1], rid)
        else:
            got.append([[no], rid])
    return [nos for nos, _rid in sorted(got, key=lambda g: g[1])]


def _has_book(con):
    """S1644: the slip table carries book_id."""
    try:
        return "book_id" in {r[1] for r in con.execute("PRAGMA table_info(slip)")}
    except Exception:                       # noqa: BLE001
        return False


def slips_for_day(con, date):
    """{(series, clinic_id): slip_no} for one clinic day, live slips only. Never raises."""
    out = _DaySlips()
    try:
        rows = con.execute(
            "SELECT series, clinic_id, slip_no, state, id%s FROM slip WHERE day=? AND clinic_id IS NOT NULL AND clinic_id<>'' "
            "ORDER BY slip_no" % (", book_id" if _has_book(con) else ""), (date,)).fetchall()
    except Exception:                       # noqa: BLE001 -- no slip table on this box: every cell blank
        return out
    pairs = {}
    for r in rows:
        series, cid, no, state = r[0], str(r[1] or "").strip(), r[2], str(r[3] or "").strip().lower()
        if state in _SKIP_STATES or not cid:
            continue
        out.setdefault((str(series or "").strip().lower(), cid), no)    # the lowest live number for that person that day
        pairs.setdefault(str(series or "").strip().lower(), []).append((int(no), int(r[4])) + ((int(r[5] or 0),) if len(r) > 5 else ()))
    out.runs = {s: _runs(p) for s, p in pairs.items()}
    return out


def slip_no(slips, section, clinic_id):
    """The physical slip number for one Docterz line, or '' -- the owner's 'leave it blank'."""
    series = SECTION_SERIES.get(str(section or "").strip().lower())
    cid = str(clinic_id or "").strip()
    if not series or not cid:
        return ""
    no = slips.get((series, cid))
    return str(no) if no is not None else ""


# ---------------------------------------------------------------- S379: the register's order, and what was skipped
# THE OWNER, 23-Sep-2026: "the slips numbering in the ... day statement should come in an incremental order and not
# randomly. That is how the physical register is designed. If any number is skipped, mention it there."
BOOK_LABEL = {"opd": "OPD", "xp": "X-ray & Proc"}
_REASON = {"cancelled": "cancelled", "spoilt": "spoilt", "missing": "no reason given yet"}
CARRY_MAX = 50              # a jump from the day before larger than this is a new book, not a gap


def slip_order(rows, slips, section):
    """Rows with a physical slip first, in slip-number order (S1430: the book written first, then the new one); rows with none
    after them, in the order given."""
    have, none = [], []
    books = getattr(slips, "runs", {}).get(SECTION_SERIES.get(str(section or "").strip().lower())) or []
    rank = {no: k for k, nos in enumerate(books) for no in nos}
    for i, l in enumerate(rows):
        s = slip_no(slips, section, l["clinic_id"])
        (have if s else none).append((int(s) if s else 0, i, l))
    have.sort(key=lambda x: (rank.get(x[0], 0), x[0], x[1]))
    return [l for _, _, l in have] + [l for _, _, l in none]


def _other_book(con, series, date):
    """S1638: -> other(no, day, start, last): True when a row (no, day) of the series, written before `date`, belongs to another book
    than the one `start`..`last` read on `date` -- after its day and before `date` the series wrote a number further than CARRY_MAX
    above `last` or below `start`. Built from one read of the series' earlier rows."""
    rows = con.execute("SELECT day, MIN(slip_no), MAX(slip_no) FROM slip WHERE series=? AND day<? AND state<>'void' GROUP BY day "
                       "ORDER BY day", (series, date)).fetchall()
    lo_after, hi_after = {}, {}
    lo, hi = None, None
    for d, mn, mx in reversed([(str(r[0]), int(r[1]), int(r[2])) for r in rows]):
        lo_after[d], hi_after[d] = lo, hi          # the lowest / highest number written on a day AFTER d (and before `date`)
        lo = mn if lo is None else min(lo, mn)
        hi = mx if hi is None else max(hi, mx)

    def other(no, day, start, last):
        day = str(day)
        if day >= date or day not in lo_after:
            return False                           # today's rows are today's books (_runs)
        a, b = lo_after[day], hi_after[day]
        return (b is not None and b > last + CARRY_MAX) or (a is not None and a < start - CARRY_MAX)
    return other


def book_check(con, date):
    """One entry per book used that day (S1430: two when a new book was begun): its first and last number, how many were written, and every number in
    between -- and back to the day before's last number -- that is not a written slip, with its reason.
    Reads the slip table only. Never raises; no table, no entries."""
    out = []
    try:
        for series in ("opd", "xp"):
            keyed = _has_book(con)
            day = con.execute("SELECT slip_no, state, id%s FROM slip WHERE series=? AND day=? AND state<>'void'"
                              % (", book_id" if keyed else ""), (series, date)).fetchall()
            if not day:
                continue
            ok = {int(r[0]) for r in day if str(r[1]) == "ok"}
            keyed = keyed and all(int(r[3] or 0) for r in day)            # S1644: every row of the day has its book
            other = _other_book(con, series, date)
            if keyed:
                books = []
                for r in sorted(day, key=lambda r: int(r[2])):
                    if int(r[3]) not in [b for b, _n in books]:
                        books.append((int(r[3]), None))
                runs = [(bid, sorted(int(r[0]) for r in day if int(r[3]) == bid)) for bid, _n in books]
            else:
                runs = [(None, nos) for nos in _runs([(int(r[0]), int(r[2])) for r in day])]
            for k, (bid, nos) in enumerate(runs):
                first, last = nos[0], nos[-1]
                start = first
                if bid is not None:                                           # S1644: the book's own rows, nothing else
                    p = con.execute("SELECT MAX(slip_no) FROM slip WHERE series=? AND day<? AND state<>'void' AND slip_no<? AND book_id=?",
                                    (series, date, first, bid)).fetchone()
                    if p and p[0] is not None and 0 < first - int(p[0]) - 1 <= CARRY_MAX:
                        start = int(p[0]) + 1
                    seen = {}
                    for no, st in con.execute("SELECT slip_no, state FROM slip WHERE series=? AND state<>'void' AND book_id=? "
                                              "AND slip_no BETWEEN ? AND ?", (series, bid, start, last)):
                        if seen.get(int(no)) != "ok":
                            seen[int(no)] = str(st)
                    skipped = [(n, _REASON.get(seen.get(n), "not written")) for n in range(start, last + 1) if seen.get(n) != "ok"]
                    out.append({"series": series, "label": BOOK_LABEL[series] + ("" if k == 0 else " new"), "first": first, "last": last,
                                "written": sum(1 for r in day if int(r[0]) in ok and first <= int(r[0]) <= last and str(r[1]) == "ok"
                                               and int(r[3]) == bid),
                                "skipped": skipped})
                    continue
                p = [int(r[0]) for r in con.execute(
                    "SELECT slip_no, day FROM slip WHERE series=? AND day<? AND state<>'void' AND slip_no<? AND slip_no>=?",
                    (series, date, first, first - CARRY_MAX - 1)) if not other(int(r[0]), r[1], first, last)]
                if p and 0 < first - max(p) - 1 <= CARRY_MAX:
                    start = max(p) + 1
                seen = {}
                for no, st, d in con.execute("SELECT slip_no, state, day FROM slip WHERE series=? AND state<>'void' "
                                             "AND slip_no BETWEEN ? AND ?", (series, start, last)):
                    if other(int(no), d, start, last):
                        continue                   # S1638: another book's row of the same number
                    if seen.get(int(no)) != "ok":
                        seen[int(no)] = str(st)
                skipped = []
                for n in range(start, last + 1):
                    st = seen.get(n)
                    if st == "ok":
                        continue
                    skipped.append((n, _REASON.get(st, "not written")))
                out.append({"series": series, "label": BOOK_LABEL[series] + ("" if k == 0 else " new"), "first": first, "last": last,
                            "written": sum(1 for r in day if int(r[0]) in ok and first <= int(r[0]) <= last and str(r[1]) == "ok"),
                            "skipped": skipped})
    except Exception:                       # noqa: BLE001 -- a box without the slip log: nothing to say
        return []
    return out

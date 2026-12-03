#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
sale_attribution.py -- S240, Sanjeevni RUNG 2: each bill's discount, attributed to its lines.
v2.0 -- kit S1088_SALE_ON_SPINE (Sanjeevni S609, 03-Dec-2026): plan v2 step 2f (S607_CONSOLIDATION_PLAN_v2, his OK 09:24 IST
  03-Dec, D1239; A-D212). A sale line's item now comes from THE item list -- the evidence spine (spine/spine.db): the spine's
  own reading of that very line (sp_sale_line.k20, matched by day, bill and line number), else the line's name through
  item_name.key_of. The S229 spine (marg_spine.Spine.resolve) is no longer asked. His 93 discount rulings stay keyed by
  their marg item (marg_item_discount); each ruled item is found under the spine key(s) of its own spellings (marg_item /
  marg_item_name, read only -- the rulings' address book), so a key that holds several marg items (a family the 20-letter
  clip cannot tell apart, or a size renamed in Marg and joined by the rename memory) carries a ruling only when every
  item under it carries the same one -- the old rule 2, now on the spine's key. The S229 spine's own twin items for the
  sizes renamed on 10-Oct (386-396 at build) count as the ruled item they are (twins(): the rename memory, or the same
  words). sale_line_discount gains k20.
  The spine missing or older than S1087 -> the run REFUSES and the last good tables stay (never a guess).

WHY
  Marg prints a sale bill's item lines at GROSS and the discount ONCE, for the whole bill (F-385).
  Rung 1 (sale_bill, S237/S240) now keeps that bill discount. T1 (marg_item_discount, S236) holds
  the owner's own ruling for 93 products. This puts the two together: which line the discount
  belongs to, so an orthotic's revenue can be read NET instead of GROSS.

THE RULES (each one a sentence, each one selftested)
  1. A line's gross is the spine's own money model (marg_spine.mrp_value_p): amount_p is the RATE
     PER PACK, the line is (strips + loose/pack) x rate. A bill whose lines do not add up to its
     printed GROSS (within Rs 1) is NOT attributed -- verdict 'lines_disagree' -- never guessed.
  2. The product comes from the evidence spine (v2.0): the spine's key for the line. A key that
     holds several marg items is used ONLY when every one of them carries the same ruling (e.g. four
     KNEE SUPPORT HINGED sizes, all 30%) -- basis 'ruled_family'. Otherwise the line is 'undecided',
     and says so. A key the spine does not hold is 'undecided' (the nightly check's SALE_NO_ITEM).
  3. Expected discount of a line = gross x the ruled percent. The bill's ACTUAL discount is spread
     over the ruled-discount lines in proportion to that expectation, to the paisa (largest
     remainder) -- so a single ruled product on a bill takes the whole discount, exactly.
     Allowed when the actual is within Rs 20 or 50% of the expectation (Marg rounds the net to a
     round figure; measured round-offs are under Rs 20). Beyond that, each ruled line takes only its
     expectation and the rest stays on the bill as 'residual' -- never pushed onto an unruled line.
  4. A bill with a discount and NO ruled-discount line keeps the discount at bill level:
     'round_off' when it is under Rs 10, 'unattributed' otherwise (an undecided product was
     discounted). Coverage is data, not a silence.
  5. A credit note is attributed the same way with its sign.

WRITES (derived only -- rebuilt in full every run, same inputs same answer; nothing reads them yet)
  sale_line_discount   one row per sale line on an attributed day
  sale_bill_attrib     one row per bill: expected, attributed, residual, verdict, coverage
  sale_attrib_run      one row per run

    python3 sale_attribution.py --db /root/finance/finance.db --build [--if-changed]
    python3 sale_attribution.py --db ... --report
    python3 sale_attribution.py --selftest
"""
import argparse
import datetime as dt
import json
import os
import sqlite3
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

TOL_ABS_P = 2000            # Rs 20
TOL_REL = 0.50
ROUND_OFF_P = 1000          # Rs 10
LINES_TOL_P = 100           # Rs 1: lines vs printed gross

SCHEMA = """
CREATE TABLE IF NOT EXISTS sale_line_discount (
    line_id        INTEGER PRIMARY KEY,         -- sale_line_item.id
    unit           TEXT NOT NULL,
    business_date  TEXT NOT NULL,
    bill_no        TEXT NOT NULL,
    item_id        INTEGER,                     -- the one ruled marg item under the key, when there is exactly one
    resolved_how   TEXT NOT NULL,               -- v2.0: spine_line | spine_name | no_key
    gross_p        INTEGER NOT NULL,
    disc_p         INTEGER NOT NULL,
    net_p          INTEGER NOT NULL,
    ruling_pct     REAL,
    basis          TEXT NOT NULL,               -- ruled | ruled_family | mrp | undecided | internal | not_attributed
    run_id         INTEGER NOT NULL,
    k20            TEXT                         -- v2.0: the evidence spine's key for the line
);
CREATE INDEX IF NOT EXISTS ix_sld_bill ON sale_line_discount(unit, business_date, bill_no);
CREATE INDEX IF NOT EXISTS ix_sld_item ON sale_line_discount(item_id);
CREATE TABLE IF NOT EXISTS sale_bill_attrib (
    unit           TEXT NOT NULL,
    business_date  TEXT NOT NULL,
    bill_no        TEXT NOT NULL,
    gross_p        INTEGER NOT NULL,
    disc_p         INTEGER NOT NULL,
    lines          INTEGER NOT NULL,
    lines_gross_p  INTEGER,
    expected_p     INTEGER NOT NULL,
    attributed_p   INTEGER NOT NULL,
    residual_p     INTEGER NOT NULL,
    ruled_lines    INTEGER NOT NULL,
    undecided_lines INTEGER NOT NULL,
    verdict        TEXT NOT NULL,   -- no_discount | exact | scaled | partial | round_off | unattributed | lines_disagree | no_lines
    run_id         INTEGER NOT NULL,
    PRIMARY KEY (unit, business_date, bill_no)
);
CREATE TABLE IF NOT EXISTS sale_attrib_run (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    started_at   TEXT NOT NULL,
    finished_at  TEXT,
    fingerprint  TEXT,
    bills        INTEGER, lines INTEGER,
    disc_p       INTEGER, attributed_p INTEGER, residual_p INTEGER,
    notes        TEXT
);
"""


def now_ist():
    return (dt.datetime.utcnow() + dt.timedelta(hours=5, minutes=30)).strftime("%Y-%m-%dT%H:%M:%S")


def _exists(con, t):
    return con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (t,)).fetchone() is not None


# ------------------------------------------------------------------ pure half
def spread(total, weights):
    """Split `total` paise over `weights` in proportion, summing EXACTLY to total (largest remainder).
    Sign follows total. Weights must be >= 0 with a positive sum."""
    s = sum(weights)
    if s <= 0:
        raise ValueError("no weight to spread over")
    sign = -1 if total < 0 else 1
    t = abs(total)
    raw = [t * w / float(s) for w in weights]
    base = [int(x) for x in raw]
    left = t - sum(base)
    order = sorted(range(len(raw)), key=lambda i: (-(raw[i] - base[i]), i))
    for i in order[:left]:
        base[i] += 1
    return [sign * b for b in base]


def ruling_for(rulings, item_id, how, candidates):
    """(pct, basis). pct None = no usable ruling. Pure."""
    def one(i):
        r = rulings.get(i)
        if r is None:
            return None
        state, pct = r
        if state == "internal":
            return ("internal", None)
        if state == "mrp":
            return ("mrp", 0.0)
        return ("ruled", float(pct or 0.0))
    if item_id is not None:
        x = one(item_id)
        if x is None:
            return None, "undecided"
        return x[1], x[0] if x[0] != "ruled" or x[1] > 0 else "mrp"
    if how == "ambiguous" and candidates:
        xs = [one(i) for i in candidates]
        if all(x is not None for x in xs) and len(set(xs)) == 1:
            kind, pct = xs[0]
            if kind == "internal":
                return None, "internal"
            return pct, "ruled_family" if pct else "mrp"
    return None, "undecided"


def ruling_for_key(rulings, members):
    """v2.0. (pct, basis, item_id) for the marg items found under one spine key. Pure.
    No member -> undecided. One member -> its own ruling (as ruling_for on an exact item).
    Several -> used only when every member carries the same ruling (basis ruled_family / mrp), else
    undecided; all internal -> internal. item_id is set only when exactly one member is ruled."""
    ms = sorted(set(members or ()))
    if not ms:
        return None, "undecided", None
    if len(ms) == 1:
        pct, basis = ruling_for(rulings, ms[0], "exact", None)
        return pct, basis, (ms[0] if ms[0] in rulings else None)
    pct, basis = ruling_for(rulings, None, "ambiguous", ms)
    return pct, basis, None


def attribute_bill(bill, lines):
    """bill: dict gross_p, disc_p. lines: list of dict line_id, gross_p (None if unreadable), pct, basis.
    Returns (verdict, expected_p, per_line_disc list, residual_p). Pure."""
    gross, disc = bill["gross_p"], bill["disc_p"]
    sign = -1 if gross < 0 else 1
    if not lines:
        return "no_lines", 0, [], disc
    if any(l["gross_p"] is None for l in lines):
        return "lines_disagree", 0, [0] * len(lines), disc
    lg = sum(l["gross_p"] for l in lines)
    if abs(lg - abs(gross)) > LINES_TOL_P:
        return "lines_disagree", 0, [0] * len(lines), disc
    exp = [int(round(l["gross_p"] * l["pct"])) if (l["pct"] or 0) > 0 else 0 for l in lines]
    E = sum(exp)
    D = abs(disc)
    if D == 0:
        return "no_discount", sign * E, [0] * len(lines), 0
    if E == 0:
        return ("round_off" if D < ROUND_OFF_P else "unattributed"), 0, [0] * len(lines), disc
    if abs(D - E) <= max(TOL_ABS_P, TOL_REL * E):
        per = spread(D, exp)
        verdict = "exact" if abs(D - E) <= 100 else "scaled"
        return verdict, sign * E, [sign * p for p in per], 0
    if D > E:
        return "partial", sign * E, [sign * p for p in exp], sign * (D - E)
    # D far below E: the counter gave less than ruled -- spread what was given, flag it
    per = spread(D, exp)
    return "scaled", sign * E, [sign * p for p in per], 0


# ------------------------------------------------------------------ the build
def fingerprint(con, sp=None):
    fp = {}
    for t in ("sale_bill", "sale_line_item", "marg_item_discount", "marg_item_name"):
        if _exists(con, t):
            fp[t] = list(con.execute("SELECT COUNT(*), MAX(rowid) FROM %s" % t).fetchone())
    if _exists(con, "sale_bill"):
        fp["sale_bill_w"] = con.execute("SELECT MAX(written_at) FROM sale_bill").fetchone()[0]
    if sp is not None and sp.ok:                                 # v2.0: the spine moves the answer too
        fp["spine"] = [list(r) for r in sp.q("SELECT COUNT(*), MAX(date) FROM sp_sale_line")] + \
                      [list(r) for r in sp.q("SELECT COUNT(*), MAX(as_on) FROM sp_item_current")] + \
                      [list(r) for r in sp.q("SELECT COUNT(*) FROM sp_alias")]
    return json.dumps(fp, sort_keys=True)


# ------------------------------------------------------------------ v2.0: the item through the evidence spine
def _name_key(raw, sp, cur):
    """A spelling -> the spine key that holds it, or None. The spine's own item table first (a name Marg printed in a
    closing), then item_name.key_of (the 20-letter fold and the spine's aliases, the rename memory included); the
    quantity prefix / pack tail Marg adds to a sale line taken off first (marg_spine.clean_raw, a pure reader)."""
    import item_name as IN                                       # noqa: PLC0415
    import marg_spine                                            # noqa: PLC0415 -- clean_raw only (S229 retired to a reader)
    s = marg_spine.clean_raw(raw)[0]
    n = IN.norm(s)
    k = sp._name_k.get(n)
    if k in cur:
        return k
    k = IN.key_of(s, sp)
    return k if k in cur else None


def key_book(con, sp):
    """{spine key: set(marg item ids)} -- every marg item (the rulings' address book) under the key(s) of its own spellings."""
    import item_name as IN                                       # noqa: PLC0415
    cur, _alias = IN._table(sp)
    if not hasattr(sp, "_name_k"):
        sp._name_k = {}
        for k, n in sp.q("SELECT k20, name FROM sp_item"):
            sp._name_k.setdefault(IN.norm(n), k)
    spell = {}
    for iid, raw in con.execute("SELECT item_id, canonical_raw FROM marg_item WHERE status != 'merged'"):
        spell.setdefault(iid, set()).add(raw)
    for iid, raw in con.execute("SELECT n.item_id, n.name_raw FROM marg_item_name n JOIN marg_item i ON i.item_id = n.item_id "
                                "WHERE i.status != 'merged'"):
        spell.setdefault(iid, set()).add(raw)
    tw = twins(con, spell)
    book = {}
    for iid, raws in spell.items():
        for raw in raws:
            k = _name_key(raw, sp, cur)
            if k:
                book.setdefault(k, set()).add(tw.get(iid, iid))
    return book, cur


def _same_name(a, b):
    """Marg prints a name cut at 26 / 27 / 29 letters in different reports: equal, or one the start of the other (20+ letters)."""
    import item_name as IN                                       # noqa: PLC0415
    a, b = IN.norm(a), IN.norm(b)
    return a == b or (min(len(a), len(b)) >= 20 and (a.startswith(b) or b.startswith(a)))


def twins(con, spell):
    """{unruled marg item: the ruled marg item it is}. The S229 spine made a NEW marg item for each size Marg renamed on
    10-Oct (KNEE IMMOBILISER M UNISON beside KNEE IMMOBILISER UNISON M); his ruling sits on the old one. An unruled item is
    the same item as exactly one ruled item when the rename memory says so (its spelling is a done rename's new name whose old
    name is the ruled item's), or when its words are the ruled item's words (the self-join's own fold -- the in-between
    spelling SHOULDER IMMOBILISE L UNISON of 10-Oct). Two candidates -> no twin (never guessed)."""
    import item_name as IN                                       # noqa: PLC0415
    rul = {r[0] for r in con.execute("SELECT item_id FROM marg_item_discount")}
    ren = []
    if _exists(con, "marg_item_rename"):
        ren = con.execute("SELECT old_name, new_name FROM marg_item_rename WHERE done_at IS NOT NULL AND undone_at IS NULL").fetchall()
    W = {i: {IN.words(s) for s in ss} for i, ss in spell.items()}
    out = {}
    for x, ss in spell.items():
        if x in rul:
            continue
        hits = set()
        for r in rul:
            if r not in spell:
                continue
            if W[x] & W[r]:
                hits.add(r)
                continue
            for o, n in ren:
                if any(_same_name(s, n) for s in ss) and any(_same_name(t, o) for t in spell[r]):
                    hits.add(r)
                    break
        if len(hits) == 1:
            out[x] = hits.pop()
    return out


def spine_lines(sp):
    """{(date, bill, seq): k20} -- the spine's own reading of every sale line."""
    return {(d, b, q): k for d, b, q, k in sp.q("SELECT date, bill, seq, k20 FROM sp_sale_line")}


def build(con, out=print, if_changed=False, spine_path=None):
    import item_name as IN                                       # noqa: PLC0415
    for t in ("sale_bill", "marg_item_discount", "sale_line_item", "marg_item", "marg_item_name"):
        if not _exists(con, t):
            raise SystemExit("REFUSING: table %s is missing (Rung 1 and T1 must be installed first)" % t)
    sp = IN.Spine(spine_path)
    try:
        if not sp.ok or not sp.has_current:
            raise SystemExit("REFUSING: the evidence spine is not readable or older than S1087 (%s) -- the last tables stay"
                             % (sp.why or "no sp_item_current"))
        con.executescript(SCHEMA)
        if "k20" not in [r[1] for r in con.execute("PRAGMA table_info(sale_line_discount)")]:
            con.execute("ALTER TABLE sale_line_discount ADD COLUMN k20 TEXT")
        fp = fingerprint(con, sp)
        if if_changed:
            r = con.execute("SELECT fingerprint FROM sale_attrib_run WHERE finished_at IS NOT NULL "
                            "ORDER BY id DESC LIMIT 1").fetchone()
            if r and r[0] == fp:
                out("attribution: nothing changed since the last run -- skipped")
                return None
        cur = con.execute("INSERT INTO sale_attrib_run (started_at, fingerprint) VALUES (?,?)", (now_ist(), fp))
        run_id = cur.lastrowid
        import marg_spine                                        # noqa: PLC0415 -- the money model (pure functions)
        rulings = {r[0]: (r[1], r[2]) for r in con.execute("SELECT item_id, state, discount_pct FROM marg_item_discount")}
        book, spcur = key_book(con, sp)
        by_line = spine_lines(sp)
        cache = {}
        line_rows, bill_rows = [], []
        tot = {"bills": 0, "lines": 0, "disc": 0, "attr": 0, "resid": 0}
        for b in con.execute("SELECT unit, business_date, bill_no, gross_p, disc_p FROM sale_bill "
                             "ORDER BY business_date, bill_no").fetchall():
            unit, day, bno, gross, disc = b
            ls = con.execute("SELECT id, item_name, amount_p, qty_raw, pack, seq FROM sale_line_item "
                             "WHERE unit=? AND business_date=? AND bill_no=? ORDER BY seq, id", (unit, day, bno)).fetchall()
            lines = []
            for lid, name, amt, qty, pack, seq in ls:
                k = by_line.get((day, bno, seq))
                how = "spine_line"
                if k not in spcur:
                    if name not in cache:
                        cache[name] = _name_key(name, sp, spcur)
                    k, how = cache[name], "spine_name"
                    if k is None:
                        how = "no_key"
                pct, basis, iid = ruling_for_key(rulings, book.get(k) if k else None)
                g = marg_spine.mrp_value_p(amt, qty, pack) if marg_spine.packs_sold(qty, pack) is not None else None
                lines.append({"line_id": lid, "item_id": iid, "how": how, "k20": k, "gross_p": g, "pct": pct, "basis": basis})
            verdict, E, per, resid = attribute_bill({"gross_p": gross, "disc_p": disc}, lines)
            attributed = sum(per)
            for l, dp in zip(lines, per):
                g = l["gross_p"] or 0
                basis = l["basis"] if verdict not in ("lines_disagree", "no_lines") else "not_attributed"
                line_rows.append((l["line_id"], unit, day, bno, l["item_id"], l["how"], g, dp,
                                  (g if gross >= 0 else -g) - dp,
                                  l["pct"], basis, run_id, l["k20"]))
            bill_rows.append((unit, day, bno, gross, disc, len(lines),
                              sum(l["gross_p"] or 0 for l in lines) if lines else None, E, attributed, resid,
                              sum(1 for l in lines if (l["pct"] or 0) > 0),
                              sum(1 for l in lines if l["basis"] == "undecided"), verdict, run_id))
            tot["bills"] += 1; tot["lines"] += len(lines); tot["disc"] += disc
            tot["attr"] += attributed; tot["resid"] += resid
        con.execute("DELETE FROM sale_line_discount")
        con.execute("DELETE FROM sale_bill_attrib")
        con.executemany("INSERT INTO sale_line_discount (line_id, unit, business_date, bill_no, item_id, resolved_how, gross_p, "
                        "disc_p, net_p, ruling_pct, basis, run_id, k20) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)", line_rows)
        con.executemany("INSERT INTO sale_bill_attrib VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)", bill_rows)
        con.execute("UPDATE sale_attrib_run SET finished_at=?, bills=?, lines=?, disc_p=?, attributed_p=?, "
                    "residual_p=?, notes=? WHERE id=?", (now_ist(), tot["bills"], tot["lines"], tot["disc"], tot["attr"],
                                                         tot["resid"], "v2.0 S1088: items from the evidence spine", run_id))
        con.commit()
    finally:
        sp.close()
    report(con, out)
    return tot


def rs(p):
    return "Rs %s%s" % ("-" if p < 0 else "", "{:,.2f}".format(abs(p) / 100.0))


def report(con, out=print):
    r = con.execute("SELECT id, finished_at, bills, lines, disc_p, attributed_p, residual_p FROM sale_attrib_run "
                    "WHERE finished_at IS NOT NULL ORDER BY id DESC LIMIT 1").fetchone()
    if not r:
        out("no attribution run yet"); return
    out("RUNG 2 -- the bill discount attributed to its lines   (run %d, %s IST)" % (r[0], r[1].replace("T", " ")[:16]))
    out("  bills %d · lines %d · bill discount %s · on a ruled line %s · left on the bill %s"
        % (r[2], r[3], rs(r[4]), rs(r[5]), rs(r[4] - r[5])))
    for v, n, d in con.execute("SELECT verdict, COUNT(*), SUM(disc_p) FROM sale_bill_attrib GROUP BY verdict "
                               "ORDER BY COUNT(*) DESC"):
        out("    %-15s %4d bills   discount %s" % (v, n, rs(d or 0)))
    cov = con.execute("SELECT SUM(basis IN ('ruled','ruled_family','mrp')), SUM(basis='undecided'), COUNT(*) "
                      "FROM sale_line_discount").fetchone()
    out("  lines with a ruling %d · undecided %d · of %d" % (cov[0] or 0, cov[1] or 0, cov[2] or 0))


# ------------------------------------------------------------------ selftest
def selftest():
    fails = []

    def ck(n, c):
        print(("  ok   " if c else "  FAIL ") + n)
        if not c:
            fails.append(n)
    ck("spread sums exactly", sum(spread(87000, [23000, 34500, 27800])) == 87000)
    ck("spread with a negative total", sum(spread(-17000, [1, 1, 1])) == -17000)
    L = lambda g, pct, basis="ruled": {"line_id": 1, "gross_p": g, "pct": pct, "basis": basis}
    v, E, per, res = attribute_bill({"gross_p": 234900, "disc_p": 74900}, [L(234900, 0.30)])
    ck("A003160 shape: one brace, the whole 749.00 on it", v == "scaled" and per == [74900] and res == 0)
    v, E, per, res = attribute_bill({"gross_p": 47000, "disc_p": 12000}, [L(47000, 0.25)])
    ck("A003278 shape: arm sling 120.00 on the line", per == [12000])
    v, E, per, res = attribute_bill({"gross_p": 106000, "disc_p": 0}, [L(106000, 0.0, "mrp")])
    ck("A003136 shape: at M.R.P., nothing", v == "no_discount" and per == [0])
    lines = [L(19351 // 8, None, "undecided"), L(61500, 0.25), L(7000, None, "undecided")]
    v, E, per, res = attribute_bill({"gross_p": sum(l["gross_p"] for l in lines), "disc_p": 15375}, lines)
    ck("A003333 shape: 153.75 all on the Leukocrepe, none on medicines", per == [0, 15375, 0] and v == "exact")
    four = [L(18000, None, "undecided"), L(45000, 0.20), L(115000, 0.20), L(139000, 0.30)]
    v, E, per, res = attribute_bill({"gross_p": 317000, "disc_p": 87000}, four)
    ck("A003495 shape: 870.00 spread over the three ruled lines, sum exact", sum(per) == 87000 and per[0] == 0 and res == 0)
    v, E, per, res = attribute_bill({"gross_p": 100000, "disc_p": 111}, [L(100000, None, "undecided")])
    ck("a Rs 1.11 round-off with nothing ruled stays on the bill", v == "round_off" and per == [0] and res == 111)
    v, E, per, res = attribute_bill({"gross_p": 100000, "disc_p": 30000}, [L(50000, 0.10), L(50000, None, "undecided")])
    ck("discount far above the ruling: ruled line takes its 50.00, rest stays on the bill", v == "partial" and per == [5000, 0] and res == 25000)
    v, E, per, res = attribute_bill({"gross_p": 55666, "disc_p": 0}, [L(52300, 0.0, "mrp")])
    ck("lines that do not add up to the printed gross are not attributed", v == "lines_disagree")
    v, E, per, res = attribute_bill({"gross_p": -115000, "disc_p": -17000}, [L(115000, 0.15)])
    ck("a credit note keeps its sign", per == [-17000])
    rul = {1: ("discount", 0.2), 2: ("discount", 0.2), 3: ("discount", 0.3), 4: ("mrp", 0.0), 5: ("internal", None)}
    ck("ambiguous clip, same ruling -> family", ruling_for(rul, None, "ambiguous", [1, 2]) == (0.2, "ruled_family"))
    ck("ambiguous clip, different rulings -> undecided", ruling_for(rul, None, "ambiguous", [1, 3]) == (None, "undecided"))
    ck("no ruling row -> undecided, never zero", ruling_for(rul, 9, "exact", None) == (None, "undecided"))
    ck("internal -> no selling price", ruling_for(rul, 5, "exact", None) == (None, "internal"))
    # v2.0 -- a spine key's members
    ck("v2: one member -> its own ruling, item kept", ruling_for_key(rul, {3}) == (0.3, "ruled", 3))
    ck("v2: same ruling over a family -> ruled_family, no single item", ruling_for_key(rul, {1, 2}) == (0.2, "ruled_family", None))
    ck("v2: a family with one unruled size -> undecided", ruling_for_key(rul, {1, 9}) == (None, "undecided", None))
    ck("v2: different rulings in one key -> undecided", ruling_for_key(rul, {1, 3}) == (None, "undecided", None))
    ck("v2: no member (a key no marg item names) -> undecided", ruling_for_key(rul, None) == (None, "undecided", None))
    ck("v2: an unruled single item -> undecided, no item", ruling_for_key(rul, {9}) == (None, "undecided", None))
    ck("v2: an M.R.P. item -> mrp", ruling_for_key(rul, {4}) == (0.0, "mrp", 4))
    n = 22
    print("sale_attribution selftest: %d checks, %d failures" % (n, len(fails)))
    return 1 if fails else 0


# --- S274 (Club 3h) -- the OFF switch ----------------------------------------
# A file whose presence stops this job and whose absence starts it again. The
# same shape as the PC side (S259) and as /root/marg_ingest/OFF (S240): no cron
# line is touched and nothing is unregistered, so the job simply reads the
# folder when it next comes round. A trailing ".txt" is honoured so a marker
# made on Windows still reads.
_OFF_DIR = "/root/finance/_off"
_OFF_NAMES = ("ALL_OFF", "ATTRIBUTION_OFF")


def _off_marker():
    for _n in _OFF_NAMES:
        for _p in (os.path.join(_OFF_DIR, _n), os.path.join(_OFF_DIR, _n + ".txt")):
            if os.path.exists(_p):
                return _p
    return None


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--db")
    ap.add_argument("--build", action="store_true")
    ap.add_argument("--if-changed", action="store_true")
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--spine", help="the evidence spine (default: spine/spine.db beside this file)")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    if not a.db:
        ap.error("--db is required")
    con = sqlite3.connect(a.db, timeout=30)
    _off = _off_marker()
    if _off:
        print("sale_attribution: switched off (%s exists)" % _off)
        return 0
    con.execute("PRAGMA busy_timeout=30000")
    if a.build:
        build(con, if_changed=a.if_changed, spine_path=a.spine)
    elif a.report:
        report(con)
    return 0


if __name__ == "__main__":
    sys.exit(main())

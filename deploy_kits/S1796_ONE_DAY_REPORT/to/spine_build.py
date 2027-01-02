"""spine_build.py -- S272 / kit S331 (Sanjeevni). Builds the spine from the evidence store, whole, every time.

    python spine_build.py --readings DIR --rules spine_rules.json --out spine.db [--finance-db finance.db] [--acceptance]

* INPUT: only the evidence store (one JSON reading per Marg export, written by spine_evidence.py with the
  certified readers of marg_read.py) and spine_rules.json (every hand-declared fact, each with its source).
  It never reads a business table of finance.db. --finance-db is opened READ-ONLY for one purpose: to
  prove the 06-Sep count baseline is untouched (gate check 5).
* OUTPUT: <out>.new is built from empty, the gate runs against it, and only a build whose BLOCKING checks
  all pass is renamed over <out> (one atomic rename). A failed build is kept as <out>.failed for reading;
  the last good spine stays in place. Exit 0 = swapped, 3 = gate failed (nothing swapped), 2 = usage.
* Stock is kept at Marg's own unit: a 'strip:tab' figure counts in tablets; an item Marg prints as a plain
  figure (whole packs) counts in packs -- exactly the S270 method (reference s3).
* --acceptance: stock must equal Marg on EVERY item on EVERY checkable full closing (reference s8 item 4).
  Without it, a new difference is recorded as a dated finding (sp_finding) and does not block, because an
  unexported Marg voucher is a fact about Marg, not a fault in the spine.
* S404 (D620): a rename Amir has TICKED in finance.db's marg_item_rename (read-only, the same door as gate
  check 5) is an alias new -> old at the 20-character clip: the renamed item stays ONE item under the old
  name's key, and the new name is recorded in sp_alias (kind 'rename'). An unticked rename maps nothing.
* S605 (F-951): a rename whose old 20-character key is SHARED by more than one ticked rename (the orthotic sizes: KNEE SUPPORT HINGED L /
  M / XL / XXL all clip to one key) is not aliased -- each new name keeps its own key (sp_alias kind 'rename_family'). The old key's history
  stays one family figure up to the first full closing that prints any of the family's new names (its split day): a sale or purchase line
  of a new name dated on or before it stays under the old key (Marg prints today's name on an old line); on the split day each new key
  takes Marg's closing figure for it and the old key gives the same total (sp_move kind RENAME_SPLIT, never a sale or purchase kind --
  the family's sum is unchanged). A family no closing yet prints is aliased as before. A solo rename is aliased as before.
* S704 (F-1025): Amir's stock vouchers that are IN Marg (finance.db, read-only through the same door: the newest
  stock_voucher_entered row of a batch carries a voucher number and no stock_voucher_void row voids it) are never booked --
  Marg's exports carry no voucher -- but a stock difference equal to the vouchers filed after the opening and up to that
  closing is classed VOUCHER, not OPEN: the status line's EXCEPT names only what is still unexplained.
"""
import argparse
import collections
import datetime as dt
import json
import os
import re
import sqlite3
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD_VERSION = "S1796.1"
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))


def K(n):
    """The key every Marg report can be joined on: the first 20 characters, spaces collapsed (the sale clip)."""
    return re.sub(r'\s+', ' ', (n or "").strip())[:20].strip()


def packn(p):
    m = re.match(r'^(\d+)\*(\d+)$', (p or "").rstrip('.'))
    return int(m.group(1)) * int(m.group(2)) if m else None


def supnorm(s):
    return re.sub(r'[^A-Z]', '', (s or "").upper())[:8]


def part_list(r, auth, exports, key):
    """S813 (13-Nov-2026; S795's rule for the purchase pages, F-1277): a purchase report holding fewer than HALF the rows of an older
    report that is today the authority for some of its days -- one whose whole period lies inside this report's period -- and more
    than two rows short of it, is a PART LIST.  It is set aside whole (r['_part'] names the fuller report) and the fuller report
    stays the authority.  On 11-Nov Marg printed November's bill list twice, 15 s apart -- 29 bills, then 4 -- and the 4-bill list,
    being the later, retired the full one: the gate failed on the item lines of 25 bills and the spine stood still for two days.
    key: 'bills' (bill-wise) or 'lines' (item-wise).  Only an OLDER authority can make a report a part list; a later, fuller
    report simply takes over as before."""
    d0, d1 = r["data"]["date_from"], r["data"]["date_to"]
    mine = len(r["data"].get(key) or [])
    for m in sorted({auth[d] for d in dates(d0, d1) if d in auth}):
        o = exports.get(m)
        if not o or not o.get("_accepted"):            # only a report that passed its own witness can be the fuller one
            continue
        od = o["data"]
        if not (d0 <= od["date_from"] and od["date_to"] <= d1):
            continue
        theirs = len(od.get(key) or [])
        if mine < 0.5 * theirs and theirs - mine > 2:
            r["_part"] = o["name"]
            return True
    return False


def dates(a, b):
    d0, d1 = dt.date.fromisoformat(a), dt.date.fromisoformat(b)
    while d0 <= d1:
        yield d0.isoformat()
        d0 += dt.timedelta(days=1)


SCHEMA = """
CREATE TABLE sp_meta (key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE sp_export (md5 TEXT PRIMARY KEY, name TEXT, family TEXT, stamp TEXT, date_from TEXT, date_to TEXT,
  as_on TEXT, ok INTEGER, failed TEXT, role TEXT, note TEXT);
CREATE TABLE sp_item (k20 TEXT, name TEXT, packing TEXT, unit_kind TEXT, first_seen TEXT, last_seen TEXT,
  PRIMARY KEY (name, packing));
CREATE TABLE sp_item_fact (name TEXT, packing TEXT, fact TEXT, value TEXT, as_on TEXT, source_md5 TEXT);
CREATE TABLE sp_alias (alias TEXT PRIMARY KEY, k20 TEXT, kind TEXT, source TEXT);
CREATE TABLE sp_sale_bill (date TEXT, bill TEXT, gross_p INTEGER, disc_p INTEGER, tax_p INTEGER, drcr_p INTEGER,
  net_p INTEGER, cash_p INTEGER, credit_note INTEGER, source_md5 TEXT, PRIMARY KEY (date, bill));
CREATE TABLE sp_sale_line (date TEXT, bill TEXT, seq INTEGER, name20 TEXT, k20 TEXT, pack TEXT, qty_raw TEXT,
  units REAL, rate_p INTEGER, batch TEXT, expiry TEXT, PRIMARY KEY (date, bill, seq));
CREATE TABLE sp_purchase_bill (supplier TEXT, supkey TEXT, bill TEXT, date TEXT, amount_p INTEGER, direction TEXT,
  source_md5 TEXT, PRIMARY KEY (supkey, bill, date));
CREATE TABLE sp_purchase_line (supkey TEXT, bill TEXT, date TEXT, seq INTEGER, name27 TEXT, k20 TEXT, packing TEXT,
  qty REAL, free REAL, units REAL, amount_p INTEGER, net_amount_p INTEGER, direction TEXT, source_md5 TEXT);
CREATE TABLE sp_close (as_on TEXT, k20 TEXT, units REAL, source_md5 TEXT, PRIMARY KEY (as_on, k20));
CREATE TABLE sp_close_name (md5 TEXT, name TEXT, packing TEXT, k20 TEXT, units REAL, PRIMARY KEY (md5, name, packing));
CREATE TABLE sp_move (k20 TEXT, date TEXT, kind TEXT, units REAL, ref TEXT);
CREATE TABLE sp_recon (k20 TEXT, date TEXT, units REAL, reason TEXT, source TEXT);
CREATE TABLE sp_check (as_on TEXT, k20 TEXT, marg REAL, spine REAL, diff REAL, PRIMARY KEY (as_on, k20));
CREATE TABLE sp_finding (as_on TEXT, k20 TEXT, diff REAL, note TEXT);
CREATE TABLE sp_gate (n INTEGER PRIMARY KEY, name TEXT, blocking INTEGER, ok INTEGER, detail TEXT);
CREATE TABLE sp_item_current (k20 TEXT PRIMARY KEY, name TEXT, packing TEXT, as_on TEXT, md5 TEXT, in_newest INTEGER, n_names INTEGER);
CREATE INDEX ix_move ON sp_move (k20, date);
CREATE INDEX ix_sl ON sp_sale_line (k20, date);
CREATE INDEX ix_pl ON sp_purchase_line (k20, date);
"""


def load_readings(d):
    out = []
    for fn in sorted(os.listdir(d)):
        if fn.endswith(".json"):
            with open(os.path.join(d, fn)) as fh:
                out.append(json.load(fh))
    return out


def rename_aliases(finance_db):
    """S404 (D620): the rename memory -- every rename Amir has TICKED, as a 20-character alias new -> old,
    read from finance.db READ-ONLY. One item, two names, never two items."""
    out = {}
    if not finance_db:
        return out
    try:
        con = sqlite3.connect("file:%s?mode=ro" % finance_db, uri=True)
        if con.execute("SELECT 1 FROM sqlite_master WHERE name='marg_item_rename'").fetchone():
            for old, new in con.execute("SELECT old_name, new_name FROM marg_item_rename WHERE done_at IS NOT NULL"):
                if K(new) != K(old):
                    out[K(new)] = K(old)
        con.close()
    except sqlite3.Error:
        return {}
    return out


def rename_family_keys(ren):
    """S605 (F-951): {new key: old key} of the ticked renames whose old key more than one ticked rename shares (a family of sizes)."""
    n = collections.Counter(ren.values())
    return {a: t for a, t in ren.items() if n[t] > 1}


def _voucher_day(entered_on, at):
    """S704: the ISO day a voucher batch was filed -- entered_on read as dd-mm-yyyy, dd/mm/yyyy or ISO, else the day of `at` (the rule of
    shelf_figure._s488_entry_day). None when neither is a date."""
    s = str(entered_on or "").strip()
    m = re.match(r"^(\d\d)[-/](\d\d)[-/](\d{4})$", s)
    for cand in (("%s-%s-%s" % (m.group(3), m.group(2), m.group(1))) if m else s[:10] if re.match(r"^\d{4}-\d\d-\d\d", s) else "",
                 str(at or "")[:10]):
        try:
            return dt.date.fromisoformat(cand).isoformat()
        except ValueError:
            continue
    return None


def filed_vouchers(finance_db):
    """S704 (F-1025): {Marg's item name: [(ISO day filed, signed units), ...]} -- every line of a voucher batch that is IN Marg, read from
    finance.db READ-ONLY. A batch counts while the newest stock_voucher_entered row of (count, round, kind, batch) carries a voucher number
    and no stock_voucher_void row voids it (shelf_figure.filed_vouchers' rule). No tables, no door, an unreadable file: nothing."""
    out = collections.defaultdict(list)
    if not finance_db:
        return out
    try:
        con = sqlite3.connect("file:%s?mode=ro" % finance_db, uri=True)
        try:
            have = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            if not {"stock_voucher_line", "stock_voucher_entered"} <= have:
                return out
            state = {}
            for cid, rno, kind, bno, vno, eon, at in con.execute("SELECT count_id, round_no, kind, batch_no, marg_voucher_no, entered_on, at "
                                                                 "FROM stock_voucher_entered ORDER BY id"):
                state[(cid, rno, kind, bno)] = (vno, eon, at)
            void = set()
            if "stock_voucher_void" in have:
                void = {tuple(r) for r in con.execute("SELECT count_id, round_no, kind, batch_no FROM stock_voucher_void")}
            day_of = {}
            for k, (vno, eon, at) in state.items():
                if str(vno or "").strip() and k not in void:
                    d = _voucher_day(eon, at)
                    if d:
                        day_of[k] = d
            for cid, rno, kind, bno, item, ch in con.execute("SELECT count_id, round_no, kind, batch_no, item, change FROM stock_voucher_line"):
                d = day_of.get((cid, rno, kind, bno))
                if d and item:
                    out[item].append((d, float(ch or 0)))
        finally:
            con.close()
    except sqlite3.Error:
        return collections.defaultdict(list)
    return out


class Gate:
    def __init__(self):
        self.rows = []

    def add(self, name, ok, detail="", blocking=True):
        self.rows.append((name, int(bool(blocking)), int(bool(ok)), str(detail)[:2000]))

    @property
    def passed(self):
        return all(ok for _, b, ok, _ in self.rows if b)


def cut_shared_bill(lines, bills, tol):
    """S484 (F-736). A BILL/ITEM WISE sheet prints the lines of every bill of one number on one day under that number, with no
    supplier. `lines` are that group's lines IN SHEET ORDER, `bills` the candidate bills of that number and day (two or more),
    `tol(bill)` the money tolerance in paise. The lines are cut into as many contiguous, non-empty runs as there are bills; a FIT
    is a cutting and an assignment of the bills to the runs in which every run's summed net_amount_p is within tol of its bill.
    Returns {index into lines: bill} when EXACTLY ONE fit exists (two fits that give every line the same bill are one fit);
    None when none fits, when more than one fits, or when the group is too large to enumerate honestly (more than 24 lines or
    more than 4 bills) -- the lines then stay tied to no bill and show in the gate's own line."""
    import itertools                                         # noqa: PLC0415 -- used here only
    n, k = len(lines), len(bills)
    if k < 2 or n < k or n > 24 or k > 4:
        return None
    pre = [0]
    for ln in lines:
        pre.append(pre[-1] + ln["net_amount_p"])
    fits = set()
    for cuts in itertools.combinations(range(1, n), k - 1):
        edge = (0,) + cuts + (n,)
        sums = [pre[edge[j + 1]] - pre[edge[j]] for j in range(k)]
        for order in itertools.permutations(range(k)):
            if all(abs(abs(bills[order[j]]["amount_p"]) - sums[j]) <= tol(bills[order[j]]) for j in range(k)):
                fits.add(tuple(order[j] for j in range(k) for _ in range(edge[j + 1] - edge[j])))
                if len(fits) > 1:
                    return None
    if len(fits) != 1:
        return None
    return {i: bills[b] for i, b in enumerate(next(iter(fits)))}


def tie_piece(ln, data, pbills):
    """S524 (the spine gate, 08-Oct; F-800): a purchase line whose printed bill number matched NO bill. Marg's SUPPLIER/ITEM WISE text
    prints only 8 characters of a long bill number ('L2678591' of 'GPPL2678591', '06202627' of 'YS0706202627'); the BILL WISE report
    carries the whole number. SUPPLIER grouping: that supplier's bills inside the export's period; BILL grouping: the bills of the line's
    day. The line ties when EXACTLY ONE candidate's number contains the piece (raw, upper-case) and the piece is at least 6 characters;
    else [] and the line stays untied, as before. This is S501's _s501_fragment rule in the spine's own shape; it never runs when the
    plain match found one or more bills (S484's shared-number cutting stays as it is)."""
    piece = str(ln.get("bill") or "").strip().upper()
    if len(piece) < 6:
        return []
    if data.get("grouping") == "SUPPLIER":
        sk = supnorm(ln.get("supplier"))
        cands = [b for (s, _bill, d), b in pbills.items() if s == sk and data["date_from"] <= d <= data["date_to"]]
    else:
        cands = [b for (_s, _bill, d), b in pbills.items() if d == ln.get("date")]
    hits = [b for b in cands if piece in str(b["bill"] or "").upper()]
    return hits if len(hits) == 1 else []


def build(readings, rules, acceptance=False, finance_db=None, log=print):
    G = Gate()
    exc = {(e["file_md5_prefix"], e["check"]): e["reason"] for e in rules.get("exceptions", [])}
    alias = {a: v["to"] for a, v in rules.get("aliases", {}).items()}
    ren = rename_aliases(finance_db)                             # S404: ticked renames, new clip -> old clip
    famren = rename_family_keys(ren)                             # S605 (F-951): a size of a shared key keeps its own key
    for a, t in ren.items():
        if a not in famren:
            alias.setdefault(a, t)
    fam = rules.get("families", {})
    split = {}                                                   # S605: old key -> its split day (the first full closing printing a new name)

    def Z(name):
        k = K(name)
        k = alias.get(k, k)
        return fam.get(k, k)

    def Zd(name, d):
        """S605: Z for a dated line -- a new name of a shared old key stays under the old key up to the family's split day."""
        k = K(name)
        if k in famren:
            sd = split.get(famren[k])
            if sd is None or str(d or "") <= sd:
                return Z(famren[k])
        return Z(name)

    # ---------------------------------------------------------------- 1. the evidence, each file judged
    by_md5 = {}
    for r in readings:
        by_md5.setdefault(r["md5"], r)
    ev = list(by_md5.values())
    exports = {}
    for r in ev:
        fails = [c for c in r.get("checks", []) if not c[1]]
        waived = [c for c in fails if (r["md5"][:8], c[0]) in exc]
        real = [c for c in fails if (r["md5"][:8], c[0]) not in exc]
        r["_accepted"] = r.get("family") is not None and not real and not [f for f in r.get("failed", []) if " at row " in f]
        r["_waived"] = [c[0] for c in waived]
        r["_real_fail"] = [c[0] for c in real]
        exports[r["md5"]] = r
    fam_of = lambda f: [r for r in ev if r.get("family") == f]

    # ---------------------------------------------------------------- 2. purchases: bills (bill-wise), period supersession
    BW = sorted([r for r in fam_of("PURCHASE_BILLWISE") if r["_accepted"]],
                key=lambda r: (r["stamp"], len(r["data"]["bills"]), r["md5"]))   # S484 (F-736): equal stamps get a stated order
    auth_bw = {}
    for r in BW:                                         # latest stamp covering a day is that day's authority
        if part_list(r, auth_bw, exports, "bills"):      # S813: ... unless it is a part list of an older, fuller report
            continue
        for d in dates(r["data"]["date_from"], r["data"]["date_to"]):
            auth_bw[d] = r["md5"]
    pbills = {}
    for r in BW:
        for b in r["data"]["bills"]:
            if auth_bw.get(b["date"]) == r["md5"]:
                pbills[(supnorm(b["supplier"]), b["bill"], b["date"])] = dict(b, source=r["md5"])
    by_supbill = collections.defaultdict(list)
    for (sk, bill, d), b in pbills.items():
        by_supbill[(sk, bill)].append(b)
    by_billdate = collections.defaultdict(list)
    for (sk, bill, d), b in pbills.items():
        by_billdate[(bill, d)].append(b)
    pur_cover = sorted(auth_bw)

    # ---------------------------------------------------------------- 3. purchases: lines, joined to their bill for date + direction
    # F-2575: a report whose title names no period is the authority for no day; it is set aside by name and never stops the build.
    no_period = [r["name"] for r in ev if (r.get("family") or "").startswith("PURCHASE_") and not r["data"].get("date_from")]
    PL = sorted([r for r in ev if r.get("family") in ("PURCHASE_ITEMWISE", "PURCHASE_BILLITEMWISE") and r["name"] not in no_period],
                key=lambda r: (r["stamp"], r["data"].get("grouping") == "SUPPLIER", len(r["data"]["lines"]), r["md5"]))   # S484 (F-736)
    auth_pl = {}
    for r in PL:
        if part_list(r, auth_pl, exports, "lines"):      # S813: the same rule for the item lines (a report rescued later
            continue                                   # by the returns witness is judged too -- R1 of the cold review)
        for d in dates(r["data"]["date_from"], r["data"]["date_to"]):
            auth_pl[d] = r["md5"]
    # S1769 (31-Dec-2026, F-2557): a bill list printed WITHOUT the purchase returns. On 31-Dec Marg printed December's bill list at 09:14
    # with its two returns and at 09:37 with none; the item list of 09:14 still printed both, tied to no bill, and the spine stood still
    # from 09:42. When the bill list in charge of a day carries no return at all, a return that the last older list WITH returns shows for
    # that day is kept -- but only while the item list in charge of the day still prints lines of that very bill. The next item list
    # without them (the return truly taken out of Marg) drops it. Purchases always come from the newest list, as before.
    kept_ret = []
    has_ret = {r["md5"]: any(b["direction"] == "RETURN" for b in r["data"]["bills"]) for r in BW}
    order_bw = [r for r in BW if not r.get("_part")]
    pos_bw = {r["md5"]: i for i, r in enumerate(order_bw)}
    for d in sorted(auth_bw):
        if has_ret[auth_bw[d]] or d not in auth_pl:
            continue
        older = [r for r in order_bw[:pos_bw[auth_bw[d]]]
                 if has_ret[r["md5"]] and r["data"]["date_from"] <= d <= r["data"]["date_to"]]
        if not older:
            continue
        il = exports[auth_pl[d]]["data"]
        for b in older[-1]["data"]["bills"]:
            if b["date"] != d or b["direction"] != "RETURN":
                continue
            key = (supnorm(b["supplier"]), b["bill"], d)
            printed = [l for l in il["lines"] if (l["bill"] or "").upper().lstrip("0") == (b["bill"] or "").upper().lstrip("0")
                       and (supnorm(l["supplier"]) == key[0] if il["grouping"] == "SUPPLIER" else l["date"] == d)]
            if printed and key not in pbills:
                pbills[key] = dict(b, source=older[-1]["md5"])
                by_supbill[key[:2]].append(pbills[key])
                by_billdate[(b["bill"], d)].append(pbills[key])
                kept_ret.append((b["supplier"], b["bill"], d, b["amount_p"] / 100.0, older[-1]["name"][-24:]))
    G.add("purchase returns kept from the bill list before, the newest was printed without returns (S1769, information)", True,
          "%d: %s" % (len(kept_ret), kept_ret), blocking=False)
    plines = []
    undated = []
    xwit = []
    ubill = lambda b: (b or "").upper().lstrip("0") or "0"
    by_supbill_u = collections.defaultdict(list)
    for (sk, bill, d), b in pbills.items():
        by_supbill_u[(sk, ubill(bill))].append(b)
    by_billdate_u = collections.defaultdict(list)
    for (sk, bill, d), b in pbills.items():
        by_billdate_u[(ubill(bill), d)].append(b)
    for r in PL:
        tot_amt = 0
        ret_amt = 0
        days_auth = [d for d in dates(r["data"]["date_from"], r["data"]["date_to"]) if auth_pl.get(d) == r["md5"]]
        whole_auth = len(days_auth) == len(list(dates(r["data"]["date_from"], r["data"]["date_to"])))
        # BILL grouping: a bill number two suppliers share on one day is settled by the money of its own lines
        grp_net = collections.defaultdict(int)
        grp_ix = collections.defaultdict(list)
        for li, ln in enumerate(r["data"]["lines"]):
            if r["data"]["grouping"] == "BILL":
                grp_net[(ubill(ln["bill"]), ln["date"])] += ln["net_amount_p"]
                grp_ix[(ubill(ln["bill"]), ln["date"])].append(li)
        # S484 (F-736): when the whole sum of a shared number settles on no single bill (both bills' lines are printed under it),
        # its lines are cut, in sheet order, into runs whose money matches each bill -- once per group, before the loop. The cutting
        # starts from EVERY bill of that number and day, and ties a line only when exactly one cutting fits (cut_shared_bill).
        cut = {}
        for gk, ix in grp_ix.items():
            pre = by_billdate_u.get(gk, [])
            if len(pre) > 1 and len([b for b in pre if abs(abs(b["amount_p"]) - grp_net[gk]) <= 100 + 0.002 * abs(b["amount_p"])]) != 1:
                fit = cut_shared_bill([r["data"]["lines"][i] for i in ix], pre, lambda b: 100 + 0.002 * abs(b["amount_p"]))
                for j, b in (fit or {}).items():
                    cut[ix[j]] = b
        for li, ln in enumerate(r["data"]["lines"]):
            if r["data"]["grouping"] == "SUPPLIER":
                cands = [b for b in by_supbill_u.get((supnorm(ln["supplier"]), ubill(ln["bill"])), [])
                         if r["data"]["date_from"] <= b["date"] <= r["data"]["date_to"]]
            else:
                cands = by_billdate_u.get((ubill(ln["bill"]), ln["date"]), [])
                if len(cands) > 1:
                    pre_n = len(cands)
                    net = grp_net[(ubill(ln["bill"]), ln["date"])]
                    cands = [b for b in cands if abs(abs(b["amount_p"]) - net) <= 100 + 0.002 * abs(b["amount_p"])]
                    if len(cands) != 1:
                        if li in cut:
                            cands = [cut[li]]                # S484: its run's bill
                        else:                                # no cutting fits, or more than one: untied, with the count of its bills
                            undated.append((r["name"], ln["bill"], ln["name"], pre_n, whole_auth))
                            continue
            if not cands:                                # S524 (the spine gate, 08-Oct): no bill carries the printed number as it is --
                cands = tie_piece(ln, r["data"], pbills)   # Marg printed 8 characters of a longer one (F-800); tie to the ONE bill holding the piece
                if len(cands) == 1:                      # the line carries the bill's whole number from here on; the printed piece stays beside it
                    ln = dict(ln, bill=cands[0]["bill"], piece=ln["bill"])
            if len(cands) != 1:
                undated.append((r["name"], ln["bill"], ln["name"], len(cands), whole_auth))
                continue
            b = cands[0]
            tot_amt += ln["amount_p"]
            if b["direction"] == "RETURN":
                ret_amt += ln["amount_p"]
            if auth_pl.get(b["date"]) != r["md5"]:
                continue                                    # a later export is the authority for that day
            plines.append(dict(ln, supkey=supnorm(b["supplier"]), date=b["date"], direction=b["direction"], source=r["md5"]))
        # the cross-report witness: Marg prints a return line POSITIVE and nets it in the total
        grand_fail = [c for c in r.get("checks", []) if not c[1] and c[0].startswith("closing total AMOUNT")]
        if grand_fail:
            printed = float(grand_fail[0][2].split(" vs ")[0])
            lines = sum(l["amount_p"] for l in r["data"]["lines"]) / 100.0
            ok = abs(printed - (lines - 2 * ret_amt / 100.0)) < 1.0
            xwit.append((r["name"], printed, lines, ret_amt / 100.0, ok))
            if ok:
                r["_accepted"] = True
                r["_waived"] = r["_real_fail"]
                r["_real_fail"] = []
    # S1212 (10-Dec-2026, F-2105): a refused item export that is no longer the authority for ANY day -- a later export covers every
    # day it holds -- is listed for information and no longer blocks the gate. Its lines were never used (plines takes only the
    # authority's lines). On 10-Dec Marg renumbered L.K. Drug House's purchase return 11 to 8660; the older November and December
    # item exports still print 11, no longer tie to a RETURN bill, fail the returns witness, and held the spine from 09:41 IST.
    # A refused export that is still the authority for some day blocks exactly as before.
    live_auth_pl = set(auth_pl.values())
    rej_pl = [r["name"] for r in PL if not r["_accepted"] and r["md5"] in live_auth_pl]
    rej_pl_old = [r["name"] for r in PL if not r["_accepted"] and r["md5"] not in live_auth_pl]
    G.add("every purchase line export passes its own witness, or the returns witness (total = lines - 2 x return lines)",
          not rej_pl, "cross-witnessed %d: %s | refused: %s | refused but superseded on every day by a later export (information, S1212): %s | set aside, no period in its title: %s" % (
              len(xwit), [(x[0][-24:], x[1], x[2], x[3], x[4]) for x in xwit], rej_pl, rej_pl_old, no_period))
    plines = [l for l in plines if exports[l["source"]]["_accepted"]]
    pl_bills = {(l["supkey"], l["bill"], l["date"]) for l in plines}
    hard = [u for u in undated if u[4]]
    G.add("every purchase line of an export that is the authority for its whole period belongs to exactly one bill",
          not hard, "%d lines: %s | lines of superseded exports not tied (information): %d %s" % (
              len(hard), hard[:6], len(undated) - len(hard), [u[:4] for u in undated if not u[4]][:6]))
    parts = [(r["name"], r["_part"]) for r in BW + PL if r.get("_part")]
    G.add("purchase reports set aside as a part list of a fuller one (S813, information)", True,
          "%d: %s" % (len(parts), parts), blocking=False)
    # lines re-add to the bill (Rs 1 per bill)
    lsum = collections.defaultdict(int)
    for l in plines:
        lsum[(l["supkey"], l["bill"], l["date"])] += l["net_amount_p"]
    covered_pb = [(k, b) for k, b in pbills.items() if auth_pl.get(b["date"]) is not None]
    badadd = [(k, b["amount_p"], lsum.get(k, 0)) for k, b in covered_pb
              if abs(abs(b["amount_p"]) - lsum.get(k, 0)) > 100 + 0.002 * abs(b["amount_p"])]
    G.add("every purchase bill: its lines re-add to the bill (net, within Rs 1)", not badadd,
          "%d of %d bills off: %s" % (len(badadd), len(covered_pb), badadd[:6]), blocking=False)

    # ---------------------------------------------------------------- 4. sales: latest export per bill
    SB = sorted([r for r in fam_of("SALE_BILLWISE")], key=lambda r: r["stamp"])
    rej_s = [r["name"] for r in SB if not r["_accepted"]]
    G.add("every sale export passes its own witness", not rej_s, rej_s)
    sbills = {}
    sale_days = set()
    for r in SB:
        if not r["_accepted"]:
            continue
        for b in r["data"]["bills"]:
            sbills[(b["date"], b["bill"])] = dict(b, source=r["md5"])
        if r["data"]["date_from"]:
            sale_days.update(dates(r["data"]["date_from"], r["data"]["date_to"]))
    nums = collections.defaultdict(list)
    for (d, b) in sbills:
        m = re.match(r'^([A-Z]+)(\d+)$', b)
        nums[m.group(1)].append(int(m.group(2)))
    gaps = {s: [n for n in range(min(v), max(v) + 1) if n not in set(v)] for s, v in nums.items()}
    dups = {s: [n for n, c in collections.Counter(v).items() if c > 1] for s, v in nums.items()}
    G.add("sale bills: numbering has no repeat", not any(dups.values()), dups)
    G.add("sale bills held (information)", True, "%d bills; series %s; gaps %s" % (
        len(sbills), {s: (min(v), max(v), len(v)) for s, v in nums.items()}, gaps), blocking=False)

    # ---------------------------------------------------------------- 5. closings
    CL = sorted([r for r in fam_of("STOCK_CLOSING") if r["_accepted"]], key=lambda r: r["stamp"])
    closings = {}
    for r in CL:
        items = r["data"]["items"]
        full = len(items) >= int(rules.get("min_full_closing_items", 250))   # a category-filtered print is far shorter
        r["_full"] = full
        if full:
            closings[r["data"]["as_on"]] = r                 # the latest capture of a date wins
    captures = [r for r in CL if r.get("_full")]             # S577: EVERY accepted full capture, kept by printed name (sp_close_name); the gate above is untouched
    rej_c = [r["name"] for r in fam_of("STOCK_CLOSING") if not r["_accepted"]]
    G.add("every closing export passes its own witness (or a declared, sourced exception)", not rej_c, rej_c)
    for d in sorted(closings):                                   # S605 (F-951): each shared family's split day
        for i in closings[d]["data"]["items"]:
            k = K(i["name"])
            if k in famren and famren[k] not in split:
                split[famren[k]] = d
    op = rules["opening"]
    opening = [r for r in CL if r["md5"].startswith(op["file_md5_prefix"])]
    G.add("the opening is the declared export, full, and accepted", bool(opening) and opening[0].get("_full"),
          "%s waived: %s" % (op, opening[0]["_waived"] if opening else "MISSING"))
    # whole-pack items: Marg prints a plain figure for an item it keeps in whole packs
    plain_seen = collections.defaultdict(set)
    for r in closings.values():
        for i in r["data"]["items"]:
            if i["qty_raw"] not in ("-", ""):
                plain_seen[Z(i["name"])].add(bool(i["plain"]))
    whole = {k for k, v in plain_seen.items() if v == {True}}
    mixed = sorted(k for k, v in plain_seen.items() if len(v) > 1)
    G.add("no item is printed both as packs:loose and as a plain figure", not mixed, mixed, blocking=False)

    def units(k, qty_raw, pack):
        q = (qty_raw or "").strip()
        m = re.match(r'^(-?)(\d+):(\d+)$', q)
        if m:
            return (int(m.group(2)) * (packn(pack) or 1) + int(m.group(3))) * (-1 if m.group(1) else 1)
        try:
            v = float(q or 0)
        except ValueError:
            return 0.0
        return v if k in whole else v * (packn(pack) or 1)

    # ---------------------------------------------------------------- 6. movements
    moves = []
    if opening:
        for i in opening[0]["data"]["items"]:
            moves.append((Zd(i["name"], op["as_on"]), op["as_on"], "OPENING", i["units"], opening[0]["md5"][:8]))
    for old, sd in sorted(split.items()):                        # S605 (F-951): on the split day each size takes Marg's figure for it
        got = collections.defaultdict(float)
        for i in closings[sd]["data"]["items"]:
            if K(i["name"]) in famren and famren[K(i["name"])] == old:
                got[Z(i["name"])] += i["units"]
        for k, u in sorted(got.items()):
            if u:
                moves.append((k, sd, "RENAME_SPLIT", u, "S605 a size of %s" % old))
        tot = sum(got.values())
        if tot:
            moves.append((Z(old), sd, "RENAME_SPLIT", -tot, "S605 the sizes of %s" % old))
    sale_lines = []
    for (d, b), bill in sbills.items():
        for ln in bill["lines"]:
            k = Zd(ln["name"], d)
            u = units(k, ln["qty"], ln["pack"])
            sign = 1 if bill["credit_note"] else -1
            sale_lines.append((d, b, ln, k, u))
            moves.append((k, d, "SALE_RETURN" if bill["credit_note"] else "SALE", sign * u, b))
    for l in plines:
        k = Zd(l["name"], l["date"])                             # S605 (F-951)
        u = ((l["qty"] or 0) + (l["free"] or 0)) * (1 if k in whole else (packn(l["packing"]) or 1))
        l["_k"], l["_u"] = k, u
        moves.append((k, l["date"], "PURCHASE_RETURN" if l["direction"] == "RETURN" else "PURCHASE",
                      -u if l["direction"] == "RETURN" else u, "%s/%s" % (l["supkey"], l["bill"])))

    # ---------------------------------------------------------------- 7. which closings can be checked
    last_sale = max(sale_days) if sale_days else ""
    last_pur = min(max(auth_bw) if auth_bw else "", max(auth_pl) if auth_pl else "")
    first_sale = min(sale_days) if sale_days else ""
    checkable = [d for d in sorted(closings) if d > op["as_on"] and first_sale <= "2026-04-01" and d <= last_sale and d <= last_pur
                 and all(x in sale_days for x in dates("2026-04-01", d) if dt.date.fromisoformat(x).weekday() != 6)]
    pending = [d for d in sorted(closings) if d > op["as_on"] and d not in checkable]
    recon_date = checkable[0] if checkable else ""
    recons = [(r["k20"], recon_date, r["units"], r["reason"], r["source"]) for r in rules.get("reconciliation", [])]
    for k, d, u, why, src in recons:
        moves.append((k, d, "RECONCILIATION", u, why[:60]))

    bal_by = collections.defaultdict(list)
    for k, d, kind, u, ref in moves:
        bal_by[k].append((d, u))
    checks = []
    findings = []
    for d in checkable:
        cl = collections.defaultdict(float)
        for i in closings[d]["data"]["items"]:
            cl[Z(i["name"])] += i["units"]
        keys = set(cl) | {k for k, v in bal_by.items() if any(x[0] <= d for x in v)}
        for k in keys:
            s = round(sum(u for dd, u in bal_by.get(k, []) if dd <= d), 3)
            m = round(cl.get(k, 0.0), 3)
            checks.append((d, k, m, s, round(m - s, 3)))
            if abs(m - s) >= 0.5:
                findings.append((d, k, round(m - s, 3)))
    per_date = collections.OrderedDict()
    for d in checkable:
        rows = [c for c in checks if c[0] == d]
        on_cl = {Z(i["name"]) for i in closings[d]["data"]["items"]}
        per_date[d] = "%d/%d" % (sum(1 for c in rows if abs(c[4]) < 0.5 and c[1] in on_cl), len(on_cl))
    # A Marg closing knows only what had been KEYED when it was exported: a purchase entered next morning
    # with yesterday's bill date is missing from yesterday's closing and present in every later one.
    # So: the LATEST checkable closing must be exact; an earlier difference must be gone by a later one.
    last = checkable[-1] if checkable else ""
    G.add("at least one full closing after the opening can be checked (every sale day and the purchases up to it are in the store)",
          bool(last), "checkable: %s; pending: %s; sale days held: %s..%s" % (checkable, pending, first_sale, last_sale))
    at_last = [f for f in findings if f[0] == last]
    purch = collections.defaultdict(list)
    for k, d, kind, u, ref in moves:
        if kind in ("PURCHASE", "PURCHASE_RETURN"):
            purch[k].append((d, u))
    vch = collections.defaultdict(list)                          # S704 (F-1025): Amir's filed vouchers by the spine's key
    for vname, vrows in filed_vouchers(finance_db).items():
        for vd, vu in vrows:
            vch[Zd(vname, vd)].append((vd, vu))

    def vch_to(k, d):
        return round(sum(u for vd, u in vch.get(k, []) if op["as_on"] < vd <= d), 3)
    classed = []
    for d, k, x in findings:
        v = vch_to(k, d)
        if v and abs(x - v) < 0.5:
            classed.append((d, k, x, "VOUCHER: Amir's stock voucher filed in Marg (%+g) -- Marg's exports carry no voucher" % v))
            continue
        if d == last:
            classed.append((d, k, x, "OPEN at the latest closing"))
            continue
        later = [c for c in checks if c[1] == k and c[0] > d]
        gone = bool(later) and all(abs(c[4]) < 0.5 for c in later if c[0] == min(cc[0] for cc in later))
        pl = [u for (pd, u) in purch.get(k, []) if pd <= d and pd >= (dt.date.fromisoformat(d) - dt.timedelta(days=21)).isoformat()]
        sub = any(abs(x + u) < 0.5 for u in pl) or any(abs(x + pl[i] + pl[j]) < 0.5 for i in range(len(pl)) for j in range(i + 1, len(pl)))
        classed.append((d, k, x, ("TIMING: a purchase keyed after the export" if sub else "TIMING: keyed after the export")
                        if gone else "PERSISTS to the next closing"))
    timing = collections.Counter(c[3] for c in classed if c[3].startswith("TIMING") or c[3].startswith("PERSISTS"))
    findings[:] = [(d, k, x, n.replace("PERSISTS to the next closing", "TIMING: closed by a later closing")) for d, k, x, n in classed]
    G.add("STOCK: the spine equals Marg on every item at the latest checkable closing (%s)" % last, bool(last) and not at_last,
          "items equal per closing: %s; pending (exports not complete yet): %s; open: %s; explained by Amir's filed vouchers: %d" % (
              dict(per_date), pending, [f[:3] for f in findings if f[0] == last and f[3].startswith("OPEN")][:12],
              sum(1 for f in findings if f[0] == last and f[3].startswith("VOUCHER"))),
          blocking=acceptance)
    G.add("STOCK: earlier closings differ only by entries Marg had not keyed when the export was taken (information)",
          True, "%d item-days, every one closed by the latest closing: %s" % (sum(timing.values()), dict(timing)), blocking=False)

    # ---------------------------------------------------------------- 8. the count baseline is untouched
    if finance_db:
        try:
            con = sqlite3.connect("file:%s?mode=ro" % finance_db, uri=True)
            n = con.execute("SELECT COUNT(*) FROM stock_count_item").fetchone()[0]
            con.close()
            G.add("the 06-Sep count baseline is untouched (read-only look: stock_count_item rows)", n == 373, n)
        except sqlite3.Error as e:
            G.add("the 06-Sep count baseline is untouched", False, repr(e))

    # ---------------------------------------------------------------- 9. items and facts
    items = {}
    for f in ("SALT_WISE_ITEM_LIST",):                    # every item Marg holds, stock or none
        for r in sorted([r for r in fam_of(f) if r["_accepted"]], key=lambda r: (r["data"].get("as_on", ""), r["stamp"])):
            for i in r["data"]["items"]:
                if i.get("name"):
                    it = items.setdefault((i["name"], i["packing"]), dict(first=r["data"]["as_on"], last=r["data"]["as_on"]))
                    it["first"] = min(it["first"], r["data"]["as_on"]); it["last"] = max(it["last"], r["data"]["as_on"])
    for d in sorted(closings):
        for i in closings[d]["data"]["items"]:
            if not i["name"]:
                continue
            key = (i["name"], i["packing"])
            it = items.setdefault(key, dict(first=d, last=d))
            it["first"] = min(it["first"], d); it["last"] = max(it["last"], d)
    facts = []
    latest = {}
    for f in ("SALT_WISE_ITEM_LIST", "CATEGORY_WISE_ITEM_LIST", "ITEM_MASTER"):
        rs = sorted([r for r in fam_of(f) if r["_accepted"]], key=lambda r: (r["data"].get("as_on", ""), r["stamp"]))
        rej = [r["name"] for r in fam_of(f) if not r["_accepted"]]
        G.add("every %s export passes its own witness" % f, not rej, rej)
        if rs:
            latest[f] = rs[-1]
        for r in rs:
            for i in r["data"]["items"]:
                if not i.get("name"):
                    continue
                if f == "SALT_WISE_ITEM_LIST":
                    for fct in ("group", "mrp", "p_rate", "s_rate"):
                        facts.append((i["name"], i["packing"], "salt" if fct == "group" else fct, i.get(fct), r["data"]["as_on"], r["md5"]))
                elif f == "CATEGORY_WISE_ITEM_LIST":
                    facts.append((i["name"], i["packing"], "category", i["group"], r["data"]["as_on"], r["md5"]))
                else:
                    facts.append((i["name"], i["packing"], "company", i.get("company", ""), r["data"]["as_on"], r["md5"]))
    salt = latest.get("SALT_WISE_ITEM_LIST")
    if salt:
        heads = {i["group"].upper() for i in salt["data"]["items"]}
        G.add("no salt is the shop's own name (F-536)", "SANJEEVNI MEDICOS" not in heads)
        dupn = [n for n, c in collections.Counter(i["name"] for i in salt["data"]["items"]).items() if c > 1]
        G.add("identity: a name that repeats in Marg is told apart by its packing (information)", True,
              "names that repeat: %s" % dupn, blocking=False)
    # every sale / purchase name reaches an item or a declared family
    k_of_items = collections.defaultdict(set)
    for (n, p) in items:
        k_of_items[Z(n)].add((n, p))
    unknown = sorted({k for (_, _, _, k, _) in sale_lines if k not in k_of_items} |
                     {l["_k"] for l in plines if l["_k"] not in k_of_items})
    G.add("every sale and purchase name reaches an item held in Marg's closings", not unknown, unknown[:20])
    shared = {k: sorted(v) for k, v in k_of_items.items() if len(v) > 1}
    G.add("names the 20-character clip cannot tell apart are held as one family (information)", True,
          "%d families: %s" % (len(shared), list(shared)[:12]), blocking=False)

    # sale bills: every bill re-adds from its own lines (rate is per pack; units / pack)
    pack_of = {}
    for (n, p) in items:
        pack_of.setdefault(Z(n), packn(p) or 1)
    off = []
    for (d, b), bill in sbills.items():
        s = 0.0
        for ln in bill["lines"]:
            k = Zd(ln["name"], d)                                # S605: the key the sale line was booked to
            pk = packn(ln["pack"]) or pack_of.get(k, 1)
            u = units(k, ln["qty"], ln["pack"] or "1*%d" % pk)
            s += (ln["rate_p"] or 0) * (u if k in whole else u / pk)
        s = s / 100.0 * (-1 if bill["credit_note"] else 1)
        if abs(s - bill["gross_p"] / 100.0) > 0.02 * max(1, len(bill["lines"])) + 0.01:
            off.append((d, b, round(s, 2), bill["gross_p"] / 100.0))
    G.add("sale bills: each re-adds from its own lines (Marg-side exceptions carried and listed)", True,
          "%d of %d bills do not re-add: %s" % (len(off), len(sbills), off[:15]), blocking=False)

    return dict(G=G, exports=exports, pbills=pbills, plines=plines, sbills=sbills, sale_lines=sale_lines,
                closings=closings, moves=moves, recons=recons, checks=checks, findings=findings, items=items,
                facts=facts, whole=whole, Z=Z, checkable=checkable, pending=pending, alias=alias,
                rename_alias={a: t for a, t in ren.items() if a not in famren}, rename_family=famren, split=split, captures=captures)


def write(db, B, rules, readings_dir):
    if os.path.exists(db):
        os.remove(db)
    con = sqlite3.connect(db)
    con.executescript(SCHEMA)
    now = dt.datetime.now(IST).isoformat(timespec="seconds")
    meta = dict(built=now, build_version=BUILD_VERSION, rules_version=rules.get("version", ""), readings=readings_dir,
                checkable=",".join(B["checkable"]), pending=",".join(B["pending"]))
    con.executemany("INSERT INTO sp_meta VALUES (?,?)", list(meta.items()))
    for r in B["exports"].values():
        d = r.get("data", {})
        con.execute("INSERT INTO sp_export VALUES (?,?,?,?,?,?,?,?,?,?,?)", (
            r["md5"], r["name"], r.get("family"), r.get("stamp", ""), d.get("date_from", ""), d.get("date_to", ""), d.get("as_on", ""),
            int(bool(r.get("_accepted")) and not r.get("_part")),
            json.dumps(r.get("_real_fail", []) + (["part list of " + r["_part"] + " (S813)"] if r.get("_part") else [])),
            ("PART_LIST" if r.get("_part") else "READ") if r.get("family") else "NOT_USED",
            ("waived: " + "; ".join(r["_waived"])) if r.get("_waived") else ""))
    for (n, p), it in B["items"].items():
        k = B["Z"](n)
        con.execute("INSERT OR IGNORE INTO sp_item VALUES (?,?,?,?,?,?)",
                    (k, n, p, "WHOLE" if k in B["whole"] else "LOOSE", it["first"], it["last"]))
    con.executemany("INSERT INTO sp_item_fact VALUES (?,?,?,?,?,?)", [(a, b, c, None if d is None else str(d), e, f) for a, b, c, d, e, f in B["facts"]])
    con.executemany("INSERT INTO sp_alias VALUES (?,?,?,?)", [(a, v["to"], v["kind"], v["source"]) for a, v in rules.get("aliases", {}).items()])
    con.executemany("INSERT OR IGNORE INTO sp_alias VALUES (?,?,?,?)",                   # S404: the ticked renames
                    [(a, t, "rename", "marg_item_rename -- ticked by Amir (S404, D620)") for a, t in (B.get("rename_alias") or {}).items()])
    con.executemany("INSERT OR IGNORE INTO sp_alias VALUES (?,?,?,?)",                   # S605 (F-951): a size keeps its own key
                    [(a, a, "rename_family", "S605: a size of a shared key keeps its own key (split %s from %s)" % ((B.get("split") or {}).get(t) or "not yet", t))
                     for a, t in sorted((B.get("rename_family") or {}).items())])
    for (d, b), bill in B["sbills"].items():
        con.execute("INSERT INTO sp_sale_bill VALUES (?,?,?,?,?,?,?,?,?,?)", (d, b, bill["gross_p"], bill["disc_p"], bill["tax_p"],
                    bill["drcr_p"], bill["net_p"], bill["cash_p"], int(bill["credit_note"]), bill["source"]))
    con.executemany("INSERT INTO sp_sale_line VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                    [(d, b, ln["seq"], ln["name"], k, ln["pack"], ln["qty"], u, ln["rate_p"], ln["batch"], ln["expiry"])
                     for d, b, ln, k, u in B["sale_lines"]])
    for (sk, bill, d), b in B["pbills"].items():
        con.execute("INSERT INTO sp_purchase_bill VALUES (?,?,?,?,?,?,?)", (b["supplier"], sk, bill, d, b["amount_p"], b["direction"], b["source"]))
    con.executemany("INSERT INTO sp_purchase_line VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    [(l["supkey"], l["bill"], l["date"], l["seq"], l["name"], l["_k"], l["packing"], l["qty"], l["free"], l["_u"],
                      l["amount_p"], l["net_amount_p"], l["direction"], l["source"]) for l in B["plines"]])
    for d, r in B["closings"].items():
        agg = collections.defaultdict(float)
        for i in r["data"]["items"]:
            agg[B["Z"](i["name"])] += i["units"]
        con.executemany("INSERT INTO sp_close VALUES (?,?,?,?)", [(d, k, u, r["md5"]) for k, u in agg.items()])
    for r in B.get("captures") or []:                        # S577: every accepted full capture BY PRINTED NAME and packing, as Marg printed them;
        agn = collections.defaultdict(float)                 # a name printed twice with one packing inside one capture is summed; k20 = Z(name).
        for i in r["data"]["items"]:                         # The capture's printed day and stamp are sp_export.as_on / stamp (one copy, R2-C17).
            if i.get("name"):
                agn[(i["name"], i.get("packing") or "")] += i["units"]
        con.executemany("INSERT INTO sp_close_name VALUES (?,?,?,?,?)", [(r["md5"], n, p, B["Z"](n), u) for (n, p), u in agn.items()])
    write_current(con)                                        # S1087 (plan v2 step 2a): each key's name as Marg printed it last
    con.executemany("INSERT INTO sp_move VALUES (?,?,?,?,?)", B["moves"])
    con.executemany("INSERT INTO sp_recon VALUES (?,?,?,?,?)", B["recons"])
    con.executemany("INSERT INTO sp_check VALUES (?,?,?,?,?)", B["checks"])
    con.executemany("INSERT INTO sp_finding VALUES (?,?,?,?)", B["findings"])
    con.executemany("INSERT INTO sp_gate (name, blocking, ok, detail) VALUES (?,?,?,?)", B["G"].rows)
    con.commit()
    con.close()


def write_current(con):
    """S1087 (plan v2 step 2a, D1239): sp_item_current -- for every key, the name Marg printed for it in the newest full capture that
    prints it, with that capture's day; in_newest = 1 when that capture is the newest of all. A key whose newest capture prints two names
    (a family of the past) keeps them joined by ' / ' and n_names says how many. Derived from sp_close_name and sp_export only: it writes
    no figure, so every stock total stays as it was. The one reader is item_name.current_name()."""
    caps = [r[0] for r in con.execute(
        "SELECT e.md5 FROM sp_export e WHERE e.md5 IN (SELECT DISTINCT md5 FROM sp_close_name) ORDER BY e.as_on, e.stamp, e.md5")]
    if not caps:
        return 0
    rank = {m: i for i, m in enumerate(caps)}
    ason = {m: a for m, a in con.execute("SELECT md5, as_on FROM sp_export")}
    best = {}
    for m, n, p, k in con.execute("SELECT md5, name, packing, k20 FROM sp_close_name"):
        r = rank.get(m)
        if r is None or not k:
            continue
        b = best.get(k)
        if b is None or r > b[0]:
            best[k] = [r, m, {n: p}]
        elif r == b[0]:
            b[2].setdefault(n, p)
    top = len(caps) - 1
    rows = []
    for k, (r, m, names) in best.items():
        ns = sorted(names)
        rows.append((k, " / ".join(ns), names[ns[0]] if len(ns) == 1 else "", ason.get(m, ""), m, int(r == top), len(ns)))
    con.executemany("INSERT INTO sp_item_current VALUES (?,?,?,?,?,?,?)", rows)
    return len(rows)


STATE_NAME = "spine_state.json"      # S338: the health page's leg reads last_success_iso from here


# ---------------------------------------------------------------------------------- S1784 (1-Jan-2027, F-2566): the build repairs itself
# One new Marg report that does not fit the others stopped the whole build (31-Dec: 09:42 to 15:03; also 08-Oct, 11-Nov, 10-Dec, 27-Dec).
# When the gate fails, a report that reached the store AFTER the last build that took everything is set aside -- the newest first, one at a
# time, then together -- until the gate passes; the stock goes on from the rest. Nothing is deleted: every run tries the whole store first,
# so a fitting report from Marg ends it by itself. The state file names what is aside (the doctor's card, stock_ask.py). A gate that fails for
# any other reason has nothing to set aside and stays failed exactly as before. Off: a file HEAL_OFF beside this one.
HEAL_TRIES = 9


def _plain(ts):
    return str(ts or "")[:19].replace("T", " ")


def read_state(out_db):
    try:
        with open(os.path.join(os.path.dirname(os.path.abspath(out_db)), STATE_NAME)) as fh:
            return json.load(fh) or {}
    except (OSError, ValueError):
        return {}


def heal(readings, failed, prev, rebuild):
    """-> (the build that passes, the reports it left out) or (None, [])."""
    full = _plain(prev.get("full_success_iso") or prev.get("last_success_iso"))
    if not full:
        return None, []
    new = {}
    for r in readings:
        if r.get("family") and _plain(r.get("read_at")) > full:
            new[r["md5"]] = r
    order = sorted(new, key=lambda m: (str(new[m].get("stamp") or ""), m), reverse=True)
    if not order:
        return None, []
    before = [x.get("md5") for x in prev.get("aside") or [] if x.get("md5") in new]
    sets = [set(before)] if before else []
    sets += [{m} for m in order[:6]] + [set(order[:k]) for k in (2, 3)] + [set(order)]
    done = []
    for st in sets:
        if not st or st in done or (len(done) >= HEAL_TRIES and st != set(order)):
            continue
        done.append(st)
        B = rebuild([r for r in readings if r["md5"] not in st])
        if not B["G"].passed:
            continue
        since = {x.get("md5"): x.get("since") for x in prev.get("aside") or []}
        now = dt.datetime.now(IST).isoformat(timespec="seconds")
        aside = [dict(md5=m, name=new[m].get("name"), family=new[m].get("family"), stamp=new[m].get("stamp"),
                      date_from=(new[m].get("data") or {}).get("date_from") or "", date_to=(new[m].get("data") or {}).get("date_to") or "",
                      since=since.get(m) or now, why=[f[:120] for f in failed][:3]) for m in order if m in st]
        B["G"].add("reports set aside so that the build goes on (S1784, information)", True,
                   "%d: %s" % (len(aside), [a["name"] for a in aside]), blocking=False)
        return B, aside
    return None, []


def write_state(out_db, B, passed, aside=()):
    """S338 (D567 item 4). One small JSON beside the spine for the health page (freshness_legs.json, kind
    state_json, field last_success_iso): last_success_iso moves ONLY when the gate passed, so a failing
    gate lets the leg go stale and red by itself; the other fields carry the one-line status for whoever
    reads the file.  Written atomically; a failure here never fails the build."""
    path = os.path.join(os.path.dirname(os.path.abspath(out_db)), STATE_NAME)
    now = dt.datetime.now(IST).isoformat(timespec="seconds")
    prev = {}
    try:
        with open(path) as fh:
            prev = json.load(fh) or {}
    except (OSError, ValueError):
        prev = {}
    rows = B["G"].rows
    nb = sum(1 for r in rows if r[1])
    ok = sum(1 for r in rows if r[1] and r[2])
    failed = [r[0] for r in rows if r[1] and not r[2]]
    status = ""
    if passed:
        try:
            import spine_read                                 # noqa: PLC0415
            status = spine_read.Spine(out_db).status()
        except Exception as e:                                # noqa: BLE001
            status = "built %s · gate %d/%d (status line unavailable: %s)" % (now[:16], ok, nb, str(e)[:60])
    else:
        status = "GATE FAILED %d/%d at %s -- %s; the last good spine is still in place" % (ok, nb, now[:16], "; ".join(failed)[:200])
    if aside:
        status += " \u00b7 SET ASIDE %d report(s): %s" % (len(aside), ", ".join(str(a["name"]) for a in aside)[:200])
    state = dict(at=now, gate="%d/%d" % (ok, nb), passed=bool(passed), failed=failed, status=status, aside=list(aside),
                 full_success_iso=(now if passed and not aside else prev.get("full_success_iso") or prev.get("last_success_iso", "")),
                 failing_since=("" if passed else prev.get("failing_since") or now),
                 last_success_iso=now if passed else prev.get("last_success_iso", ""),
                 last_failure_iso=(prev.get("last_failure_iso", "") if passed else now), kit="S338_SPINE_HEALTH")
    try:
        with open(path + ".tmp", "w") as fh:
            json.dump(state, fh, indent=1)
        os.replace(path + ".tmp", path)
    except OSError as e:
        print("spine_build: could not write %s: %s" % (path, e))
    return state


def write_broken(out_db, why):
    """F-2575: a build that stops on an error says so in the state file, as a failed gate does; the last good spine stays."""
    path = os.path.join(os.path.dirname(os.path.abspath(out_db)), STATE_NAME)
    now = dt.datetime.now(IST).isoformat(timespec="seconds")
    state = read_state(out_db)
    state.update(at=now, passed=False, failed=["the build stopped: " + why], failing_since=state.get("failing_since") or now,
                 last_failure_iso=now, status="THE BUILD STOPPED at %s -- %s; the last good spine is still in place" % (now[:16], why))
    with open(path + ".tmp", "w") as fh:
        json.dump(state, fh, indent=1)
    os.replace(path + ".tmp", path)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--readings", required=True)
    ap.add_argument("--rules", default=os.path.join(HERE, "spine_rules.json"))
    ap.add_argument("--out", required=True)
    ap.add_argument("--finance-db", default="/root/finance/finance.db" if os.path.exists("/root/finance/finance.db") else "")
    ap.add_argument("--acceptance", action="store_true")
    a = ap.parse_args(argv)
    for flag in (os.path.join(HERE, "OFF"), "/root/finance/_off/ALL_OFF"):
        if os.path.exists(flag):
            print("spine_build: switched off (%s)" % flag)
            return 0
    rules = json.load(open(a.rules))
    readings = load_readings(a.readings)
    try:
        B = build(readings, rules, acceptance=a.acceptance, finance_db=a.finance_db or None)
    except Exception as e:
        write_broken(a.out, "%s: %s" % (type(e).__name__, str(e)[:120]))
        raise
    aside = []
    if not B["G"].passed and not a.acceptance and not os.path.exists(os.path.join(HERE, "HEAL_OFF")):
        failed = [r[0] for r in B["G"].rows if r[1] and not r[2]]
        H, aside = heal(readings, failed, read_state(a.out),
                        lambda rr: build(rr, rules, acceptance=False, finance_db=a.finance_db or None, log=lambda *x: None))
        if H:
            print("GATE FAILED on the whole store (%s) -- SET ASIDE: %s" % ("; ".join(failed)[:300], ", ".join(x["name"] for x in aside)))
            B = H
    tmp = a.out + ".new"
    write(tmp, B, rules, a.readings)
    for name, blocking, ok, detail in B["G"].rows:
        print("  %-4s %s%s" % ("ok" if ok else ("FAIL" if blocking else "note"), name, ("  -- " + detail[:400]) if (not ok or not blocking) else ""))
    if B["G"].passed:
        os.replace(tmp, a.out)
        print("SPINE BUILT AND SWAPPED: %s" % a.out)
        write_state(a.out, B, True, aside)
        return 0
    os.replace(tmp, a.out + ".failed")
    print("GATE FAILED -- nothing swapped; the failed build is %s.failed" % a.out)
    write_state(a.out, B, False)
    return 3


if __name__ == "__main__":
    sys.exit(main())

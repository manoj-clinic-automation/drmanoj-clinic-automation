#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""expense_doors.py -- S1742_EXPENSE_DOORS (the Scan App, S826, 30-Dec-2026).

THE OWNER'S WORD: one source for all expense data (D1768, 11:06 30-Dec-2026); "Build", 16:17, on the parent's ask
(board/_numbers, messages/parent_S824_to_scanapp_expense_doors): three READ-ONLY doors for the parent's nightly expense feed.

    GET /procroom/api/fy?ym=YYYY-MM          the procedure room's 'Bought', month by month, of the financial year that holds ym
    GET /papers/api/lanes?ym=YYYY-MM         a month's scanned papers and R&M jobs by lane and unit, paid and unpaid apart
    GET /stationery/api/month?ym=YYYY-MM     the stationery statements PAID in the month, by supplier and unit

(The /scanapp prefix is the app's middleware's.) The owner only: the /xray/api/fy gate. Every _p figure is in PAISE (whole numbers).

THE RULES
  * No new sum: each figure is made of the rows the owning page itself counts -- procroom.counted_rows, sorting_desk's section rows and
    paid state, rm.jobs, stationery.stmt_rows / account_rows, xray_costs.month_view (only to leave out what that page counts).
  * Each rupee once: what another door counts, and what is no month's expense, stands under 'apart' with its reason -- never in 'lanes'.
  * It cannot write: assets.db is opened mode=ro with query_only on. No table, no audit, no setting.
  * Never a quiet zero: a page's module missing, a bad month, or any error answers ok:false (503 / 400 / 500), so a reader waits.
"""
import datetime
import os
import re
import sqlite3
import sys

VERSION = "S1742"
AR = None
MOUNTED = False
UNIT = {"clinic": "clinic", "nk": "lab", "sanj": "sanjeevni", "mk": "mk"}
NOT_BOUGHT = ("receipt", "statement", "credit_note")
WHY = {
    "procedure_room": "counted by /procroom/api/fy (its lines, not its papers)",
    "xray": "counted by /xray/api/fy",
    "stationery_statement": "a listed supplier's paper: counted by /stationery/api/month when its statement is paid",
    "implant_stock": "stock, not a month's expense",
    "construction": "not a month's expense",
    "equipment_new": "equipment bought new, not a month's expense",
    "diesel": "genset diesel: inside his electricity and generator figure",
    "pharmacy_expense": "a Sanjeevni expense paid by his card: Sanjeevni's Expenses page is its source",
    "personal": "personal",
    "to_sort": "not sorted yet: it joins a lane when it is sorted",
}


class NotReady(Exception):
    pass


def _mod(name):
    m = sys.modules.get(name)
    if m is None:
        raise NotReady("%s is not mounted" % name)
    return m


def _this():
    return AR._now_ist()[:7]


def ym_ok(ym):
    return bool(re.fullmatch(r"20[0-9]{2}-(0[1-9]|1[0-2])", ym or ""))


def p(x):
    """rupees -> whole paise"""
    return int(round(float(x or 0) * 100))


def _col(r, k):
    try:
        return r[k]
    except (IndexError, KeyError):
        return None


def open_ro():
    db = sqlite3.connect("file:%s?mode=ro" % os.path.abspath(AR.DB_PATH).replace("?", "%3f").replace("#", "%23"), uri=True, timeout=10)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA query_only=ON")
    return db


# ---------------------------------------------------------------------------------------------- 1. the procedure room, by month
def proc_fy(db, ym, this):
    """'Bought' as the Procedure room page shows it (its s1410 year: counted lines of place 'proc' that have a rate)."""
    pr = _mod("procroom")
    months = pr.fy_months(pr.fy_of(datetime.date(int(ym[:4]), int(ym[5:7]), 1)), this)
    allrows = pr.counted_rows(db)
    rows = []
    for mo in months:
        here = [d for d in allrows if d["mo"] == mo and d["place"] == "proc"]
        rows.append({"ym": mo, "bought_p": p(sum(d["amt"] for d in here if d["amt"] is not None)),
                     "slips": len({pr._slip_key(d) for d in here}), "no_rate": len({pr._slip_key(d) for d in here if d["amt"] is None})})
    return rows


# ---------------------------------------------------------------------------------------------- 2. the paper lanes of a month
class Sums(object):
    def __init__(self):
        self.d = {}

    def add(self, lane, unit, total, paid, known=True):
        x = self.d.setdefault((lane, unit), {"lane": lane, "unit": unit, "paid_p": 0, "unpaid_p": 0, "n": 0, "no_amount": 0})
        t = p(total)
        a = t if t < 0 else max(0, min(p(paid), t))
        x["paid_p"] += a
        x["unpaid_p"] += t - a
        x["n"] += 1
        x["no_amount"] += 0 if known else 1

    def rows(self, why=False):
        out = [self.d[k] for k in sorted(self.d)]
        return [dict(x, why=WHY[x["lane"]]) for x in out] if why else out


def lane_rows(db, lane, ym):
    """The papers bought on the lab lane / the personal-expense lane in a month: live, no duplicate, no joined page; a challan only when
    it was paid on (challan_state 'final'), as The month counts one; and the credit notes against that lane's bills, by their own month."""
    cp = _mod("clinic_papers")
    rows = db.execute("SELECT b.* FROM bills b WHERE b.lane=? AND b.status<>'rejected' AND b.dup_of IS NULL AND b.page_of IS NULL "
                      "AND COALESCE(b.doc_kind,'bill') NOT IN ('receipt','statement','credit_note') "
                      "AND (COALESCE(b.doc_kind,'bill')<>'challan' OR COALESCE(b.challan_state,'')='final') AND " + cp.MONTH_OF + "=? ORDER BY b.id", (lane, ym)).fetchall()
    cns = db.execute("SELECT b.*, h.id AS s835_against FROM credit_note c JOIN bills b ON b.id=c.cn_bill_id AND COALESCE(b.created_at,'')=c.cn_created_at "
                     "JOIN bills h ON h.id=c.against_bill_id AND COALESCE(h.created_at,'')=c.against_created_at "
                     "WHERE c.voided_at='' AND b.doc_kind='credit_note' AND b.status<>'rejected' AND b.dup_of IS NULL AND b.page_of IS NULL "
                     "AND h.status<>'rejected' AND h.dup_of IS NULL AND h.lane=? AND " + cp.MONTH_OF + "=? ORDER BY b.id", (lane, ym)).fetchall()
    return rows, cns


def xray_ids(db, ym):
    """The papers /xray/api/fy already counts: the marked papers counted this month, a paper whose money stands under a marked machine or
    battery place (any month), the film bills kept on the Machines list."""
    xc = _mod("xray_costs")
    cache = {}
    v = xc.month_view(db, ym, cache)
    ids = {r["b"]["id"] for r in v.papers if r["counted"]}
    ids |= {bid for bid, rows in cache["claims"][1].items() if any(r["cost"] for r in rows)}
    for r in xc.film_assets(db, cache):
        b = db.execute("SELECT bill_id FROM assets WHERE id=?", (r["aid"],)).fetchone()
        if b and b[0] and r["lines"]:
            ids.add(b[0])
    return ids


def lanes(db, ym):
    sd, rm, st, cp = _mod("sorting_desk"), _mod("rm"), _mod("stationery"), _mod("clinic_papers")
    L, A = Sums(), Sums()
    pm = sd.paid_map(db)
    xids = xray_ids(db, ym)
    listed = set(st.suppliers(db))
    on_stmt = {x for s in st.stmt_rows(db) for x in (s["bill_id"], s.get("nk_bill_id")) if x}
    equip = {r[0] for r in db.execute("SELECT bill_id FROM assets WHERE bill_id IS NOT NULL AND COALESCE(kind,'Asset')<>'Consumable' "
                                      "AND COALESCE(category,'')<>'Document / Licence'")}

    def paid_of(b):
        got = pm.get((b["id"], sd._s560_fp(b)), 0) + ((_col(b, "paid_amount") or 0) if _col(b, "paid_on") else 0)
        t = b["total_amount"]
        return t if (got and t is not None and sd._s560_state(t, got) == "paid") else got

    def put(rows, cns, lane, unit, apart=None):
        """the rows onto their lane, or apart when apart(b) names a reason; a credit note goes, negative, where its bill goes"""
        for b in rows:
            why = apart(b) if apart else None
            (A if why else L).add(why or lane, unit(b) if callable(unit) else unit, b["total_amount"], paid_of(b), b["total_amount"] is not None)
        for c in cns:
            h = db.execute("SELECT * FROM bills WHERE id=?", (c["s835_against"],)).fetchone()
            why = apart(h) if apart else None
            t = -abs(float(c["total_amount"] or 0))
            (A if why else L).add(why or lane, unit(h) if callable(unit) else unit, t, t, c["total_amount"] is not None)

    # R&M: the jobs, as his R&M view counts them; then the R&M papers that have no job
    held = set()
    for v in rm.jobs(db, True):
        ids = [b["id"] for _l, b in v["papers"]]
        held.update(ids)
        if v["month"] != ym:
            continue
        known = v["j"]["final_amount"] is not None or v["printed"] is not None
        why = "xray" if (ids and all(i in xids for i in ids)) else None
        (A if why else L).add(why or "repair_maintenance", UNIT.get(v["j"]["for_whom"], "clinic"), v["spend"], v["spend"] if v["paid"] else 0, known)

    # the clinic lane, section by section, by The month's own selection
    for key, _name, subs in sd.MONTH_SECTIONS:
        money, finals = sd._s566_paid_rows(db, key, subs, ym)
        rows, cns = list(money) + list(finals), list(sd._s835_cn_rows(db, key, subs, ym))
        if key == "others":
            put(rows, cns, "consumables", "clinic", lambda b: "xray" if b["id"] in xids else ("equipment_new" if b["id"] in equip else None))
        elif key == "stationery":
            put(rows, cns, "stationery", "clinic",
                lambda b: "xray" if b["id"] in xids else ("stationery_statement" if (b["id"] in on_stmt or st._skey(b["vendor"]) in listed) else None))
        elif key == "rm":
            put([b for b in rows if b["id"] not in held], [c for c in cns if c["s835_against"] not in held], "repair_maintenance", "clinic",
                lambda b: "xray" if b["id"] in xids else None)
        else:
            w = {"procedure": "procedure_room", "xray": "xray", "clinic_equipment": "equipment_new"}.get(key, key)
            put(rows, cns, w, "clinic", (lambda w_: lambda b: "xray" if b["id"] in xids else w_)(w))

    # the clinic lane's papers in no section: still to sort, or his own
    seen = [s for _k, _n, subs in sd.MONTH_SECTIONS for s in subs]
    for b in db.execute("SELECT b.* FROM bills b WHERE " + cp._live(db) + sd._S566_NOT_HELD + " AND COALESCE(b.subgroup,'') NOT IN (" + ",".join("?" * len(seen)) +
                        ") AND COALESCE(b.subgroup,'')<>'patient_paper' AND " + cp.MONTH_OF + "=? ORDER BY b.id", tuple(seen) + (ym,)).fetchall():
        A.add("personal" if (b["subgroup"] or "") == "personal" else "to_sort", "clinic", b["total_amount"], paid_of(b), b["total_amount"] is not None)

    # NK Pathology's lane, then the personal expenses; a paper of an R&M job is counted with its job
    rows, cns = lane_rows(db, "lab_purchase", ym)
    put([b for b in rows if b["id"] not in held], [c for c in cns if c["s835_against"] not in held], "pathology", "lab",
        lambda b: "stationery_statement" if (b["id"] in on_stmt or st._skey(b["vendor"]) in listed) else
        ("xray" if b["id"] in xids else ("equipment_new" if b["id"] in equip else None)))
    rows, cns = lane_rows(db, "owner_expense", ym)
    skip = ("construction", "patient_paper")                         # construction is a section above, on this lane too
    who = lambda b: "bhawna" if (_col(b, "pe_who") or "") == "bhawna" else "mk"                       # noqa: E731
    sub = lambda i: (db.execute("SELECT COALESCE(subgroup,'') FROM bills WHERE id=?", (i,)).fetchone() or [""])[0]   # noqa: E731
    put([b for b in rows if b["id"] not in held and (b["subgroup"] or "") not in skip],
        [c for c in cns if c["s835_against"] not in held and sub(c["s835_against"]) not in skip], "mk_expense", who,
        lambda b: "xray" if b["id"] in xids else ("equipment_new" if b["id"] in equip else None))

    # apart: the pharmacy expenses paid by his card; the genset's diesel
    for b in db.execute("SELECT b.* FROM bills b WHERE b.kind=? AND b.status<>'rejected' AND b.dup_of IS NULL AND b.page_of IS NULL AND " + cp.MONTH_OF + "=?",
                        (sd.PEXP, ym)).fetchall():
        t = b["total_amount"] if b["total_amount"] is not None else b["paid_amount"]
        A.add("pharmacy_expense", "sanjeevni", t, paid_of(b), t is not None)
    y, m = int(ym[:4]), int(ym[5:7])
    d = rm.fuel_total(db, ym + "-01", "%04d-%02d-01" % ((y + 1, 1) if m == 12 else (y, m + 1)))
    if d[2]:
        A.add("diesel", "clinic", d[0], d[0])
    return L.rows(), A.rows(True)


# ---------------------------------------------------------------------------------------------- 3. the stationery statements paid in a month
def stationery_month(db, ym):
    """A statement's side (clinic / NK) counts in the month its payment was recorded on the Stationery page; the rupees are the joined
    bill's total, or -- its total not read -- that side's lines at their rates. Joined but not paid yet: under 'waiting'."""
    st = _mod("stationery")
    lines = {}
    for l in st.account_rows(db):
        if l.get("stmt_id"):
            lines.setdefault((l["stmt_id"], l["side"]), []).append(l)
    paid, waiting = [], []
    for s in st.stmt_rows(db):
        for side, pre, unit in (("clinic", "", "clinic"), ("nk", "nk_", "lab")):
            if not s[pre + "bill_id"]:
                continue
            day = s[pre + "paid_at"] or ""
            if day and day[:7] != ym:
                continue
            b = db.execute("SELECT * FROM bills WHERE id=?", (s[pre + "bill_id"],)).fetchone()
            ls = lines.get((s["id"], side), [])
            basis, rs = "bill", (b["total_amount"] if b is not None else None)
            if rs is None:
                known = [l["amount"] for l in ls if l["amount"] is not None]
                basis, rs = ("lines" if (ls and len(known) == len(ls)) else "part"), sum(known)
            row = {"supplier": ((b["vendor"] if b is not None else "") or s["supplier"]), "unit": unit, "statement": s["ym"], "statement_id": s["id"],
                   "bill": s[pre + "bill_stamp"], "basis": basis}
            if day:
                paid.append(dict(row, paid_p=p(rs), paid_on=day[:10]))
            else:
                waiting.append(dict(row, due_p=p(rs)))
    return paid, waiting


# ---------------------------------------------------------------------------------------------- the doors
def _answer(make):
    from flask import jsonify, request                                # noqa: PLC0415
    this = _this()
    ym = (request.args.get("ym") or "").strip() or this
    code, body = 200, None
    if not ym_ok(ym) or ym > this:
        code, body = 400, {"ok": False, "why": "ym is a month up to %s, as YYYY-MM" % this}
    else:
        db = None
        try:
            db = open_ro()
            db.execute("BEGIN")                                       # one moment for every figure of the answer
            body = dict({"ok": True, "kit": VERSION, "ym": ym, "this": this}, **make(db, ym, this))
        except NotReady as ex:
            code, body = 503, {"ok": False, "why": str(ex)}
        except Exception as ex:                                       # noqa: BLE001
            print("expense_doors: %s: %s" % (type(ex).__name__, ex), file=sys.stderr)
            code, body = 500, {"ok": False, "why": "could not be read just now (%s)" % type(ex).__name__}
        finally:
            if db is not None:
                db.close()
    out = jsonify(body)
    out.status_code = code
    out.headers["Cache-Control"] = "no-store"
    return out


def api_proc():
    return _answer(lambda db, ym, this: {"unit": "clinic", "rows": proc_fy(db, ym, this)})


def _lanes_body(db, ym, this):
    a, b = lanes(db, ym)
    return {"lanes": a, "apart": b}


def api_lanes():
    return _answer(_lanes_body)


def _stat_body(db, ym, this):
    a, b = stationery_month(db, ym)
    return {"rows": a, "waiting": b}


def api_stationery():
    return _answer(_stat_body)


def init(ar):
    """Called once, from the end of asset_register.py (guarded there): three GET addresses behind the X-ray door's own gate."""
    global AR, MOUNTED
    gate = _mod("xray_costs")._owner_gate
    AR = ar
    app, cr = ar.app, ar.checker_required
    app.add_url_rule("/procroom/api/fy", "s1742_proc", cr(gate(api_proc)), methods=["GET"])
    app.add_url_rule("/papers/api/lanes", "s1742_lanes", cr(gate(api_lanes)), methods=["GET"])
    app.add_url_rule("/stationery/api/month", "s1742_stat", cr(gate(api_stationery)), methods=["GET"])
    MOUNTED = True
    return VERSION

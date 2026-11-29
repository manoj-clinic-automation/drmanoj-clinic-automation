#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""returns_kinds.py -- S406 (26-Sep-2026, D622). The Returns section of the owner's approvals page read TWO ways:
COUNTER returns (cash back over the counter) and the owner's own NON-CASH returns (goods back against a home /
procedure bill, no cash). A read layer over finance_returns_audit (the S212/S213 engine) and darpan_app's cn-detail:
it changes no money figure, no day figure, no cash or Marg reconciliation. It owns ONE table (cn_kind) and three settings.

  kind      counter | noncash. noncash when the credit note's own text names a home / procedure bill (the word lists
            noncash.home_words / noncash.proc_words, read the way day_resync and sale_check read them, from the review
            queue's kept JSON and the two identity tables -- S399's method), or the S357 cash adjustment names the
            credit note, or the patient's own bill in the window is a home / procedure bill (day_noncash_bill) or a
            ruled one (cash_bill_ruling). Stored once per credit note in cn_kind; recomputed on read while the month
            is open; the owner's flip (source 'owner', by, when) is kept.
  status    ONE word per line: ok · never bought · over-refund · discounted · unchecked · large · your OK · rejected.
            The brief named five; 'discounted' (the refund was SHORT, not over -- a different fact) and 'unchecked'
            (the audit could not run: no patient, identity needed / disputed, no lines) are the two the data forced.
  noise     a DISCOUNTED RETURN / REFUNDED MORE THAN PAID whose difference is below returns.noise_p (default Rs 20)
            or below returns.noise_pct (default 2 %) of the return reads ok -- rounding is not a finding.
  needs OK  amount >= returns.big_p (default Rs 1,000) or NEVER BOUGHT or RETURNED MORE THAN SOLD -- COUNTER returns
            only (the owner's own non-cash returns are his), from returns.act_from (S219, the past is accepted),
            undecided. cn-approve (darpan_app) is untouched: an approved item stays approved.
  the %     counter returns of the month / (the month's sale - home - procedure bills), the figures sanjeevni_cash's
            month_rows already gives the Month table.
"""
import datetime as dt
import json
import re

DDL = ("CREATE TABLE IF NOT EXISTS cn_kind ("
       " unit TEXT NOT NULL, bill_no TEXT NOT NULL,"
       " kind TEXT NOT NULL CHECK (kind IN ('counter','noncash')),"
       " why TEXT, source TEXT NOT NULL DEFAULT 'auto', decided_at TEXT NOT NULL, by TEXT,"
       " PRIMARY KEY (unit, bill_no))")
HOME_DEFAULT = "HOME MEDI"
PROC_DEFAULT = "PROSIJ,PROSEJ,PROCIJ,PROCED,PROSED,PRUSIJ"
SETTINGS = {
    "returns.noise_p": ("2000", "S406 D622 -- paise below which a refund difference is rounding, not a finding"),
    "returns.noise_pct": ("2", "S406 D622 -- per cent of the return below which a refund difference is rounding"),
    "returns.big_p": ("100000", "S406 D622 -- paise from which a counter return needs the owner's OK"),
}
CANT = ("not examinable", "identity needed", "identity disputed", "no patient attributed")
REAL = ("NEVER BOUGHT", "RETURNED MORE THAN SOLD")
_SOLD_RE = re.compile(r"sold for (\d+) paise on \S+, refunded (\d+)")


def _now():
    return dt.datetime.now().replace(microsecond=0).isoformat()


def ensure(con):
    con.execute(DDL)


def _has(con, name):
    return con.execute("SELECT 1 FROM sqlite_master WHERE name=?", (name,)).fetchone() is not None


def _setting(con, key, default):
    try:
        r = con.execute("SELECT value FROM setting WHERE key=?", (key,)).fetchone()
        return (r[0] if r else default) or default
    except Exception:                                    # noqa: BLE001
        return default


def _int(con, key, default):
    try:
        return int(str(_setting(con, key, str(default))).strip())
    except (TypeError, ValueError):
        return default


def _float(con, key, default):
    try:
        return float(str(_setting(con, key, str(default))).strip())
    except (TypeError, ValueError):
        return default


def settings(con):
    return dict(noise_p=_int(con, "returns.noise_p", 2000), noise_pct=_float(con, "returns.noise_pct", 2.0),
                big_p=_int(con, "returns.big_p", 100000), act_from=(_setting(con, "returns.act_from", "") or "2026-09-02"),
                window_days=_int(con, "returns.window_days", 30))


def words(con):
    home = [w.strip().upper() for w in _setting(con, "noncash.home_words", HOME_DEFAULT).split(",") if w.strip()]
    proc = [w.strip().upper() for w in _setting(con, "noncash.proc_words", PROC_DEFAULT).split(",") if w.strip()]
    return home, proc


def head_for(text, home, proc):
    t = " ".join(str(text or "").upper().split())
    if any(w in t for w in home):
        return "home"
    if any(w in t for w in proc):
        return "procedure"
    return None


# ---------------------------------------------------------------- the credit note's own text (S399's method)
def cn_text(con, unit, date, bill):
    """The credit note's customer text where the ingest kept it: the review queue's raw JSON (by bill number), then
    identity_resolution / identity_dispute (bill_name). '' when nowhere."""
    b = str(bill or "").strip().upper()
    out = []
    if b and _has(con, "sale_item_review"):
        for raw, guess in con.execute("SELECT r.raw_text, r.guess_name FROM sale_item_review r JOIN day_entry e ON e.id=r.day_entry_id "
                                      "WHERE e.unit=? AND e.business_date=?", (unit, date)):
            try:
                j = json.loads(raw or "{}")
            except ValueError:
                j = {}
            if str(j.get("bill_no") or "").strip().upper() == b:
                out.extend([guess or "", j.get("patient_name") or "", j.get("description") or ""])
    for tbl in ("identity_resolution", "identity_dispute"):
        if b and _has(con, tbl):
            for (nm,) in con.execute("SELECT bill_name FROM %s WHERE unit=? AND UPPER(bill_no)=?" % tbl, (unit, b)):
                out.append(nm or "")
    return " | ".join(x for x in out if x)


def _patient_id(con, unit, bill):
    r = con.execute("SELECT s.patient_ref_id FROM sale_item s JOIN day_entry e ON e.id=s.day_entry_id "
                    "WHERE e.unit=? AND UPPER(s.source_ref)=? AND s.service LIKE '%!_return' ESCAPE '!' LIMIT 1", (unit, bill)).fetchone()
    return r[0] if r else None


def _stub(con, pid):
    try:
        from finance_returns_audit import _stub_identity          # noqa: PLC0415
        return bool(_stub_identity(con, pid))
    except Exception:                                            # noqa: BLE001
        return False

# S982_STOCK_SECTION (28-Nov-2026, Sanjeevni session 547; D1113 s2.5): a bill whose WHOLE customer name is STOCK -- Darpan's
# batch swap -- is its own section, never home / procedure, never 'other without cash', never a counter return (stock_adj.py).
try:
    import stock_adj as _s982
except Exception:                                        # noqa: BLE001 -- fail-soft: the page as before
    _s982 = None
KIT_S982 = "S982_STOCK_SECTION"
S982_WHY = "a STOCK bill -- the batch swap, not a customer's return"


KIT_S1000 = "S1000_STOCK_RETURN_NAME"


def _s982_is_stock(con, text, unit=None, date=None, bill=None):
    """S1000: with stock.name_field on (the default) the bill is judged by stock_adj's own rule (the NAME field; a value in the
    mobile field never stops it; a clinic ID always does); 0 = S982 exactly (the whole text of any part)."""
    if _s982 is not None and bill and hasattr(_s982, "field_on") and _s982.field_on(con):
        return _s982.bill_is_stock(con, unit or _s982.UNIT, date, bill, True)
    if _s982 is None or not text:
        return False
    nm = _s982.names(con)
    return any(_s982.is_stock_name(p, nm) for p in str(text).split(" | "))


def classify(con, unit, date, bill):
    """(kind, why) from the data alone."""
    home, proc = words(con)
    b = str(bill or "").strip().upper()
    _t982 = cn_text(con, unit, date, b)
    if _s982_is_stock(con, _t982, unit, date, b):
        return "noncash", S982_WHY
    h = head_for(_t982, home, proc)
    if h:
        return "noncash", "the credit note's own text names a %s-medicine bill" % h
    if _has(con, "cash_adjustment") and b:
        for (reason,) in con.execute("SELECT reason FROM cash_adjustment WHERE UPPER(reason) LIKE ?", ("%" + b + "%",)):
            if head_for(reason, home, proc):
                return "noncash", "the cash adjustment that names it: %s" % str(reason or "")[:60]
    pid = _patient_id(con, unit, b)
    if pid and not _stub(con, pid):
        try:
            since = (dt.date.fromisoformat(str(date)[:10]) - dt.timedelta(days=settings(con)["window_days"])).isoformat()
        except ValueError:
            since = str(date)[:10]
        for (ref,) in con.execute("SELECT s.source_ref FROM sale_item s JOIN day_entry e ON e.id=s.day_entry_id "
                                  "WHERE e.unit=? AND s.patient_ref_id=? AND s.service NOT LIKE '%!_return' ESCAPE '!' "
                                  "AND e.business_date BETWEEN ? AND ?", (unit, pid, since, str(date)[:10])):
            ref = str(ref or "").strip()
            if not ref:
                continue
            r = con.execute("SELECT head FROM day_noncash_bill WHERE unit=? AND bill_no=?", (unit, ref)).fetchone()
            if r:
                return "noncash", "the patient's bill %s is a %s bill" % (ref, str(r[0] or "").replace("_", " "))
            if _has(con, "cash_bill_ruling") and con.execute("SELECT 1 FROM cash_bill_ruling WHERE unit=? AND bill_no=?", (unit, ref)).fetchone():
                return "noncash", "the patient's bill %s was paid elsewhere (ruling)" % ref
    return "counter", "cash back over the counter (no home / procedure sign)"


def month_open(con, unit, month):
    if month >= dt.date.today().isoformat()[:7]:
        return True
    return con.execute("SELECT 1 FROM day_entry WHERE unit=? AND substr(business_date,1,7)=? AND status IN ('submitted','draft') LIMIT 1",
                       (unit, month)).fetchone() is not None


def kind_of(con, unit, date, bill, recompute, save=True):
    """The stored kind (the owner's word always; the auto word when the month is closed), else classified and stored.
    S760: save=False gives the same answer and writes nothing (the hub's GETs)."""
    b = str(bill or "").strip().upper()
    if save:
        ensure(con)
    elif not _has(con, "cn_kind"):
        kind, why = classify(con, unit, date, b)
        return dict(kind=kind, why=why, source="auto", by=None, at=_now())
    r = con.execute("SELECT kind, why, source, by, decided_at FROM cn_kind WHERE unit=? AND bill_no=?", (unit, b)).fetchone()
    if r and (r[2] == "owner" or not recompute):
        return dict(kind=r[0], why=r[1], source=r[2], by=r[3], at=r[4])
    kind, why = classify(con, unit, date, b)
    if save and (not r or r[0] != kind or r[1] != why):                          # S760: never on the hub's GETs
        con.execute("INSERT INTO cn_kind (unit, bill_no, kind, why, source, decided_at, by) VALUES (?,?,?,?,'auto',?,NULL) "
                    "ON CONFLICT(unit, bill_no) DO UPDATE SET kind=excluded.kind, why=excluded.why, source='auto', "
                    "decided_at=excluded.decided_at, by=NULL", (unit, b, kind, why, _now()))
        con.commit()
    return dict(kind=kind, why=why, source="auto", by=None, at=_now())


def flip(con, unit, bill, kind, who):
    """The owner's one tap. Kept over every recompute."""
    if kind not in ("counter", "noncash"):
        raise ValueError("kind is counter or noncash")
    ensure(con)
    b = str(bill or "").strip().upper()
    con.execute("INSERT INTO cn_kind (unit, bill_no, kind, why, source, decided_at, by) VALUES (?,?,?,?,'owner',?,?) "
                "ON CONFLICT(unit, bill_no) DO UPDATE SET kind=excluded.kind, why=excluded.why, source='owner', "
                "decided_at=excluded.decided_at, by=excluded.by", (unit, b, kind, "the owner's word", _now(), who))
    con.commit()
    return dict(bill=b, kind=kind, source="owner", by=who)


# ---------------------------------------------------------------- the lines
def _diff_p(n):
    """The money difference behind a DISCOUNTED RETURN (gross - net) or a REFUNDED MORE THAN PAID (the per-pack excess
    the audit names on its lines); None for every other verdict."""
    v = n.get("verdict")
    if v == "DISCOUNTED RETURN":
        return int(n.get("refund_shortfall_p") or 0)
    if v == "REFUNDED MORE THAN PAID":
        d = 0
        for ln in (n.get("audit_lines") or n.get("lines") or []):
            if ln.get("verdict") == "REFUNDED MORE THAN PAID":
                m = _SOLD_RE.search(ln.get("detail") or "")
                if m:
                    d += max(0, int(m.group(2)) - int(m.group(1)))
        return d
    return None


def enrich(con, unit, month, notes, with_prev=True, save=True):
    """Adds to every cn-detail note: kind, kind_why, kind_source, kind_by, status, diff_p, noise, needs_ok, pending_ok,
    patient_text. Returns the section's summary. S760: save=False reads the kinds without storing them (the hub)."""
    if save:
        ensure(con)
    st = settings(con)
    recompute = month_open(con, unit, month)
    counter, noncash = dict(n=0, p=0), dict(n=0, p=0)
    stock = dict(n=0, p=0)                              # S982: the STOCK returns -- neither kind
    pending, pending_p = 0, 0
    for n in notes:
        k = kind_of(con, unit, n["date"], n["bill"], recompute, save=save)
        n["kind"], n["kind_why"], n["kind_source"], n["kind_by"] = k["kind"], k["why"], k["source"], k["by"]
        d = _diff_p(n)
        n["diff_p"] = d
        amt = int(n.get("amount_p") or 0)
        noise = (d is not None) and (d < st["noise_p"] or (amt and d < st["noise_pct"] / 100.0 * amt))
        n["noise"] = bool(noise)
        n["short_noise"] = bool(n.get("refund_shortfall_p")) and is_noise(st, int(n.get("refund_shortfall_p") or 0), amt)   # S760 F-1200
        hist = bool(n.get("historical")) or str(n["date"]) < st["act_from"]
        big = amt >= st["big_p"]
        needs = (not hist) and k["kind"] == "counter" and (big or n.get("verdict") in REAL)
        appr = n.get("approval") or {}
        status = appr.get("status") if isinstance(appr, dict) else None
        pend = needs and (not status or status == "pending")
        n["needs_ok"], n["pending_ok"] = bool(needs), bool(pend)
        v = n.get("verdict")
        if pend:
            word = "your OK"
        elif status == "approved":
            word = "ok"
        elif status == "rejected":
            word = "rejected"
        elif v == "NEVER BOUGHT":
            word = "never bought"
        elif v in ("REFUNDED MORE THAN PAID", "RETURNED MORE THAN SOLD") and not noise:
            word = "over-refund"
        elif v == "DISCOUNTED RETURN" and not noise:
            word = "discounted"
        elif v in CANT:
            word = "unchecked"
        elif big:
            word = "large"
        else:
            word = "ok"
        n["status"] = word
        n["patient_text"] = ""
        if not n.get("name"):
            t = cn_text(con, unit, n["date"], n["bill"])
            n["patient_text"] = t.split(" | ")[0][:60] if t else ""
        n["stock"] = (k["why"] == S982_WHY) or _s982_is_stock(con, cn_text(con, unit, n["date"], n["bill"]), unit, n["date"], n["bill"])
        if n["stock"]:
            n["needs_ok"] = n["pending_ok"] = pend = False
        tgt = stock if n["stock"] else (noncash if k["kind"] == "noncash" else counter)
        tgt["n"] += 1
        tgt["p"] += amt
        if pend:
            pending += 1
            pending_p += amt
    cs = counter_sales_p(con, unit, month)
    counter["sales_p"] = cs
    counter["pct"] = round(100.0 * counter["p"] / cs, 1) if cs else None
    out = dict(counter=counter, noncash=noncash, stock=stock, pending_ok=pending, pending_ok_p=pending_p, month_open=recompute,
               settings=dict(noise_p=st["noise_p"], noise_pct=st["noise_pct"], big_p=st["big_p"]))
    if with_prev:
        prev = prev_month(month)
        try:
            out["prev"] = dict(ym=prev, **month_fields(con, unit, prev))
        except Exception:                                # noqa: BLE001
            out["prev"] = dict(ym=prev)
    return out


def prev_month(month):
    try:
        y, m = int(month[:4]), int(month[5:7])
        return "%04d-%02d" % ((y - 1, 12) if m == 1 else (y, m - 1))
    except (TypeError, ValueError):
        return None


def counter_sales_p(con, unit, month):
    """The month's sale less the home / procedure bills -- sanjeevni_cash's own month row. None when it cannot answer."""
    try:
        import sanjeevni_cash as sc                      # noqa: PLC0415
        for m in sc.month_rows(con, unit):
            if m["ym"] == month:
                return int(m["sale_p"]) - int(m["home_p"]) - int(m["proc_p"]) \
                    - (int(m.get("stock_p") or 0) - int(m.get("stock_back_p") or 0))     # S982: never a STOCK rupee in the % base
    except Exception:                                    # noqa: BLE001
        return None
    return None


def month_notes(con, unit, month):
    """The month's returns as cn-detail sees them (the same day discovery, the same engine), reduced to what enrich needs."""
    from finance_returns_audit import returns_for_day, return_days    # noqa: PLC0415
    lo, hi = month + "-01", month + "-31"
    act_from = settings(con)["act_from"]
    days = return_days(con, unit, lo, hi, newest_first=True)         # S677: the spine's credit-note days, one place
    notes = []
    for d in days:
        rows, _s = returns_for_day(con, d, unit)
        for r in rows:
            appr = con.execute("SELECT status, decided_by, decided_at, note FROM darpan_return_approval WHERE unit=? AND cn_bill=?",
                               (unit, r["bill"])).fetchone()
            notes.append(dict(date=d, bill=r["bill"], amount_p=r["amount_p"], verdict=r["verdict"],
                              refund_shortfall_p=r["refund_shortfall_p"], audit_lines=r["lines"], name=r["name"],
                              historical=(d < act_from),
                              approval=(dict(zip(("status", "decided_by", "decided_at", "note"), tuple(appr))) if appr else None)))
    return notes


def pending_count(con, unit, month):
    """(n, paise) of the month's counter returns that wait for the owner's OK -- the Needs-you line."""
    s = enrich(con, unit, month, month_notes(con, unit, month), with_prev=False)
    return s["pending_ok"], s["pending_ok_p"]


def month_fields(con, unit, month):
    """counter_returns_n / _p / _pct for the Month table."""
    s = enrich(con, unit, month, month_notes(con, unit, month), with_prev=False)
    return dict(counter_returns_n=s["counter"]["n"], counter_returns_p=s["counter"]["p"], counter_returns_pct=s["counter"]["pct"],
                counter_sales_p=s["counter"]["sales_p"], noncash_returns_n=s["noncash"]["n"], noncash_returns_p=s["noncash"]["p"])


# ======================================================================================================================================
# KIT_S760 (Sanjeevni session 414, 09-Nov-2026, D873 / F-1200): THE HUB'S RETURNS CARD -- every month on one card.
#   hub(con, unit) is ONE read for the owner's hub (/finance/approvals, darpan_app's /finance/darpan/api/cn-hub): every month that
#   holds a return, newest first; the returns waiting for his OK from EVERY month together, newest first; each naming only the
#   medicine(s) in question and the money in question (Reject recovers that, never more than was refunded); "can't be checked yet";
#   June - August (before returns.act_from) as history, counted only; petty refund differences (returns.noise_p / noise_pct, the S406
#   rule) never shown (F-1200: the shortfall badge now obeys the same line -- short_noise below and in enrich).
#   THE BATCH CHECK: a returned medicine the patient never bought is looked up by its batch in the spine's SALES of the last
#   WINDOW_DAYS days -- a COUNT only ("sold by us N times, not under this patient's ID"; 0 = "we never sold this batch"). No other
#   patient's name, ID, phone or bill is read out of the spine or returned. Read only, like cn-detail: the same engine
#   (finance_returns_audit), the same enrich (cn_kind kept exactly as cn-detail keeps it); no money figure changes anywhere.
# ======================================================================================================================================
S760_BAD = ("NEVER BOUGHT", "RETURNED MORE THAN SOLD", "REFUNDED MORE THAN PAID")
S760_WHY = {"NEVER BOUGHT": "not bought by this patient", "RETURNED MORE THAN SOLD": "more than was bought",
            "REFUNDED MORE THAN PAID": "refunded more than paid"}
S760_CANT = {"no patient attributed": "no patient on the bill", "identity disputed": "the name on the bill differs from the ID",
             "identity needed": "the bill carries the shared walk-in ID, not a patient",
             "not examinable": "the bill's lines are not read yet"}
S760_MON = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
_S760_ON = re.compile(r" on (\d{4}-\d{2}-\d{2})")


def is_noise(st, d, amt):
    """The S406 rounding line as one function: a difference below returns.noise_p, or below returns.noise_pct of the return."""
    if d is None:
        return False
    return d < st["noise_p"] or bool(amt and d < st["noise_pct"] / 100.0 * amt)


def _s760_month_label(ym):
    try:
        return "%s %s" % (("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
                           "November", "December")[int(ym[5:7]) - 1], ym[:4])
    except (TypeError, ValueError, IndexError):
        return str(ym)


def _s760_day(d):
    try:
        return "%s-%s" % (str(d)[8:10], S760_MON[int(str(d)[5:7]) - 1])
    except (TypeError, ValueError, IndexError):
        return str(d or "")


def _s760_notes(con, unit, month, act_from):
    """The month's returns exactly as month_notes builds them (the same engine), with the fields the card's detail shows."""
    from finance_returns_audit import returns_for_day, return_days    # noqa: PLC0415
    notes = []
    for d in return_days(con, unit, month + "-01", month + "-31", newest_first=True):
        rows, _s = returns_for_day(con, d, unit)
        for r in rows:
            appr = con.execute("SELECT status, decided_by, decided_at, note FROM darpan_return_approval WHERE unit=? AND cn_bill=?",
                               (unit, r["bill"])).fetchone()
            notes.append(dict(date=d, bill=r["bill"], amount_p=r["amount_p"], verdict=r["verdict"],
                              refund_shortfall_p=r["refund_shortfall_p"], audit_lines=r["lines"], name=r["name"],
                              clinic_id=r.get("clinic_id") or "", population=r["population"], money_from=r["money_from"],
                              sys_note=r.get("note") or "", n_lines=r.get("n_lines"), historical=(d < act_from),
                              approval=(dict(zip(("status", "decided_by", "decided_at", "note"), tuple(appr))) if appr else None)))
    return notes


def _s760_history_count(con, unit, month):
    """How many returns a month before the rules holds -- the same union returns_for_day walks (bill rows + the spine's
    credit-note lines), without auditing any of them."""
    from finance_returns_audit import return_days, _return_bills, _return_lines_by_bill, _spine    # noqa: PLC0415
    sp = _spine() if unit == "medical" else None
    n = 0
    for d in return_days(con, unit, month + "-01", month + "-31"):
        bills = set(_return_bills(con, unit, d).keys())
        try:
            bills |= set((_return_lines_by_bill(con, unit, d, sp=sp) or {}).keys())
        except Exception:                                # noqa: BLE001 -- a count, never a failure of the card
            pass
        n += len(bills)
    return n


def batch_norm(batch):
    """The batch as compared: upper case, trimmed, every run of spaces one space -- exactly what _S760_BATCH_SQL does to the
    spine's column."""
    return " ".join(str(batch or "").upper().split())


# the spine's batch column normalised as batch_norm does: runs of up to 16 spaces collapse to one (four passes of '  ' -> ' ')
_S760_BATCH_SQL = "TRIM(REPLACE(REPLACE(REPLACE(REPLACE(UPPER(COALESCE(l.batch,'')),'  ',' '),'  ',' '),'  ',' '),'  ',' '))"


def batch_sold(sp, item, batch, date, window_days):
    """How many SALE bills of this medicine carried this batch in the window ending on the return's day. A count, nothing else.
    None when it cannot be asked (no batch on the line, or no spine)."""
    b = batch_norm(batch)
    if sp is None or not b:
        return None
    try:
        since = (dt.date.fromisoformat(str(date)[:10]) - dt.timedelta(days=window_days)).isoformat()
    except ValueError:
        return None
    r = sp.q("SELECT COUNT(*) AS n FROM (SELECT DISTINCT l.date, l.bill FROM sp_sale_line l LEFT JOIN sp_sale_bill b "
             "ON b.date=l.date AND b.bill=l.bill WHERE l.k20=? AND " + _S760_BATCH_SQL + "=? AND COALESCE(b.credit_note,0)=0 "
             "AND l.date BETWEEN ? AND ?)", sp.key(item), b, since, str(date)[:10])
    return int(r[0]["n"]) if r else 0


def _s760_line(l):
    return dict(item=l.get("item") or "", qty_raw=l.get("qty_raw") or "", pack=l.get("pack") or "",
                amount_p=l.get("amount_line_p"), batch=(l.get("batch") or "").strip(), verdict=l.get("verdict") or "",
                detail=l.get("detail") or "")


def _s760_shape(con, st, n, sp, window_days, batch_ok):
    """One note in the card's shape: what is in question, the money in question, the words, the batch check."""
    amt = int(n.get("amount_p") or 0)
    lines = n.get("audit_lines") or []
    bad = [_s760_line(l) for l in lines if l.get("verdict") in S760_BAD]
    good = [_s760_line(l) for l in lines if l.get("verdict") not in S760_BAD]
    for g in good:
        m = _S760_ON.search(g["detail"])
        g["bought_on"] = m.group(1) if m else ""
    hist = bool(n.get("historical"))
    for x in bad:
        x["why"] = S760_WHY.get(x["verdict"], x["verdict"].lower())
        x["batch_sold"] = None
        x["batch_asked"] = False
        if x["verdict"] == "NEVER BOUGHT" and not hist and batch_ok:
            x["batch_asked"] = bool(x["batch"])
            if x["batch"]:
                try:
                    x["batch_sold"] = batch_sold(sp, x["item"], x["batch"], n["date"], window_days)
                except Exception:                        # noqa: BLE001 -- the check is a help, never a failure of the card
                    x["batch_sold"] = None
    unknown = any(x["amount_p"] is None for x in bad)              # a line whose money the engine could not compute
    q_p = (None if unknown else sum(x["amount_p"] for x in bad)) if bad else amt
    recover_p = None if q_p is None else min(q_p, amt)
    if recover_p is not None and recover_p <= 0:
        recover_p = None                                             # never "recover ₹0"
    whys = []
    for v in S760_BAD:
        k = sum(1 for x in bad if x["verdict"] == v)
        if k:
            whys.append(("%d %s" % (k, S760_WHY[v])) if len(bad) > 1 else S760_WHY[v])
    if n.get("verdict") in S760_CANT:
        whys.append(S760_CANT[n["verdict"]])
    big = amt >= st["big_p"] and n.get("kind") == "counter"
    sf = n.get("refund_shortfall_p")
    short_shown = bool(sf) and not is_noise(st, sf, amt)
    appr = n.get("approval") or {}
    a_st = appr.get("status") if isinstance(appr, dict) else None
    w = n.get("status") or "ok"
    nc = n.get("kind") == "noncash"
    if n.get("stock"):                                   # S982: Darpan's batch-swap bill -- its own group, never checked, never your OK
        return dict(key="%s|%s" % (n["date"], n["bill"]), bill=n["bill"], date=n["date"], day=_s760_day(n["date"]), amount_p=amt,
                    kind="stock", kind_why=S982_WHY, kind_source="name", status="ok", pending_ok=False, historical=hist,
                    verdict=n.get("verdict"), approval=None, word="STOCK bill — the batch swap", tone="ok", in_question=[], bought=good,
                    n_items=len(lines), q_p=None, recover_p=None, amount_unread=False, whole=True, whys=[], big=False, short_p=None, cant="",
                    name="", clinic_id="", patient_text="STOCK", population="", money_from="", sys_note="")
    if n.get("pending_ok"):
        word, tone = "needs your OK — above", "warn"
    elif a_st == "approved":
        word, tone = "✓ approved by you", "ok"
    elif a_st == "rejected":
        word, tone = "✕ rejected by you", "bad"
    elif w == "unchecked":
        word, tone = ("not checked — before your rules began" if hist else "can't be checked — above"), ("mut" if hist else "warn")
    elif w == "never bought":
        word, tone = ("your non-cash return · not in the patient's purchases" if nc else "not in the patient's purchases"), "warn"
    elif w == "over-refund":
        word, tone = "more than was bought", "warn"
    elif w == "discounted":
        word, tone = "refund %s short" % _s760_rs(sf), "warn"
    elif w == "large":
        word, tone = "₹%s+" % format(st["big_p"] // 100, ","), "warn"
    else:
        word, tone = ("✓ your non-cash return" if nc else "✓ bought by the patient"), "ok"
    return dict(key="%s|%s" % (n["date"], n["bill"]), bill=n["bill"], date=n["date"], day=_s760_day(n["date"]), amount_p=amt,
                kind=n.get("kind"), kind_why=n.get("kind_why") or "", kind_source=n.get("kind_source") or "",
                status=w, pending_ok=bool(n.get("pending_ok")), historical=hist, verdict=n.get("verdict"),
                approval=(appr if a_st else None), word=word, tone=tone, in_question=bad, bought=good, n_items=len(lines),
                q_p=q_p, recover_p=recover_p, amount_unread=(bool(bad) and q_p is None), whole=not bad, whys=whys, big=big,
                short_p=(sf if short_shown else None), cant=S760_CANT.get(n.get("verdict") or "", ""),
                name=n.get("name") or "", clinic_id=n.get("clinic_id") or "", patient_text=n.get("patient_text") or "",
                population=n.get("population") or "", money_from=n.get("money_from") or "", sys_note=n.get("sys_note") or "")


def _s760_rs(p):
    if p is None:
        return "—"
    s = "%.2f" % (p / 100.0)
    if s.endswith(".00"):
        s = s[:-3]
    whole, _, frac = s.partition(".")
    neg = whole.startswith("-")
    whole = whole.lstrip("-")
    if len(whole) > 3:                                   # the Indian grouping, as the page writes money
        head, tail = whole[:-3], whole[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        whole = ",".join(parts + [tail])
    return "₹" + ("-" if neg else "") + whole + ("." + frac if frac else "")


def hub(con, unit, today=None, light=False):
    """THE HUB'S RETURNS CARD in one read (see the KIT_S760 header). Returns a dict (no ok flag -- darpan_app adds it).
    light=True: the same read and the same counts without the batch look-ups and the history counts -- what the Needs-you line
    (sanjeevni_approvals._s760_returns_line) reads, so the line and the card can never show two different numbers."""
    st = settings(con)                                   # S760: read only -- no ensure(), no cn_kind row saved (enrich save=False)
    today = today or dt.date.today().isoformat()
    from finance_returns_audit import return_days, WINDOW_DAYS, _spine    # noqa: PLC0415
    days = return_days(con, unit, "2000-01-01", today)
    months = sorted({str(d)[:7] for d in days}, reverse=True)
    cur = today[:7]
    if cur not in months:
        months.insert(0, cur)
    act_m = st["act_from"][:7]
    sp = None
    batch_ok = False
    try:
        sp = _spine() if (unit == "medical" and not light) else None
        batch_ok = sp is not None
    except Exception:                                    # noqa: BLE001
        sp, batch_ok = None, False
    out_months, history, allnotes = [], [], []
    for ym in months:
        if ym < act_m:
            if not light:
                history.append(dict(ym=ym, label=_s760_month_label(ym), n=_s760_history_count(con, unit, ym)))
            continue
        raw = _s760_notes(con, unit, ym, st["act_from"])
        s = enrich(con, unit, ym, raw, with_prev=False, save=False)
        rows = [_s760_shape(con, st, n, sp, WINDOW_DAYS, batch_ok) for n in raw]
        rows.sort(key=lambda r: (r["date"], r["bill"]), reverse=True)
        allnotes.extend(rows)
        cnt = lambda f: sum(1 for r in rows if f(r))          # noqa: E731
        out_months.append(dict(
            ym=ym, label=_s760_month_label(ym), current=(ym == cur),
            to=(_s760_day(max(r["date"] for r in rows)) if rows and ym == cur else ""),
            n=len(rows), p=sum(r["amount_p"] for r in rows),
            counter_n=s["counter"]["n"], counter_p=s["counter"]["p"], counter_pct=s["counter"]["pct"],
            noncash_n=s["noncash"]["n"], noncash_p=s["noncash"]["p"],
            fine=cnt(lambda r: r["status"] == "ok"), need=cnt(lambda r: r["pending_ok"]),
            cant=cnt(lambda r: r["status"] == "unchecked" and not r["historical"] and not r["pending_ok"]),
            discounted=cnt(lambda r: r["status"] == "discounted"), large=cnt(lambda r: r["status"] == "large"),
            rejected=cnt(lambda r: (r["approval"] or {}).get("status") == "rejected"),
            noncash_bad=cnt(lambda r: r["kind"] == "noncash" and r["status"] in ("never bought", "over-refund")),
            rows=rows))
    needs = sorted((r for r in allnotes if r["pending_ok"]), key=lambda r: (r["date"], r["bill"]), reverse=True)
    cant = sorted((r for r in allnotes if r["status"] == "unchecked" and not r["historical"] and not r["pending_ok"]),
                  key=lambda r: (r["date"], r["bill"]), reverse=True)
    # repeats: one batch of one medicine coming back in two or more of the waiting returns -- named once
    seen = {}
    for r in needs:
        for x in r["in_question"]:
            if not batch_norm(x["batch"]):                       # S760: the same normalisation as the batch match
                continue
            k = (" ".join(x["item"].upper().split()), batch_norm(x["batch"]))
            seen.setdefault(k, [])
            if r["key"] not in [y[0] for y in seen[k]]:
                seen[k].append((r["key"], r["date"]))
    repeats = []
    for (item, batch), refs in seen.items():
        if len(refs) >= 2:
            ds = sorted(d for _k, d in refs)
            repeats.append(dict(item=item, batch=batch, n=len(refs), days=[_s760_day(d) for d in ds], keys=[k for k, _d in refs]))
    repeats.sort(key=lambda x: (-x["n"], x["item"]))
    rkeys = {(x["item"], x["batch"]) for x in repeats}
    for r in needs:
        for x in r["in_question"]:
            x["repeat"] = (" ".join(x["item"].upper().split()), batch_norm(x["batch"])) in rkeys
    cm = next((m for m in out_months if m["ym"] == cur), None)
    prev = [dict(ym=m["ym"], label=_s760_month_label(m["ym"]).split(" ")[0], pct=m["counter_pct"])
            for m in out_months if m["ym"] != cur][:2]
    return dict(month=cur, today=today, act_from=st["act_from"], window_days=WINDOW_DAYS, batch_check=batch_ok,
                settings=dict(noise_p=st["noise_p"], noise_pct=st["noise_pct"], big_p=st["big_p"]),
                headline=dict(ym=cur, label=_s760_month_label(cur), counter_n=(cm or {}).get("counter_n", 0),
                              counter_p=(cm or {}).get("counter_p", 0), counter_pct=(cm or {}).get("counter_pct"), prev=prev),
                pending_ok=len(needs), pending_ok_p=sum(r["amount_p"] for r in needs),
                pending_oldest=(min(r["date"] for r in needs) if needs else None),
                pending_ok_rupees=int(round(sum(r["amount_p"] for r in needs) / 100.0)),   # whole rupees, rounded as the Needs-you line rounds
                needs=[r["key"] for r in needs], cant=[r["key"] for r in cant], repeats=repeats,
                months=out_months, history=history)
# ==== end KIT_S760 ====================================================================================================================

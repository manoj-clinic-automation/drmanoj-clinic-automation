# ---------------------------------------------------------------------------------------------- S1219 (S675): the paper's payment, the places, the ledger
def _get(r, k):
    try:
        return r[k]
    except (IndexError, KeyError, TypeError):
        return None


def _sd():
    return sys.modules.get("sorting_desk")


def auto_will(db, a):
    """F-2110: True when batteries.auto_places makes (or made) this machine's battery place from its name (UPS / inverter, a machine
    added after batteries.since) -- then no second place is made here."""
    bt = _bt()
    if bt is None or a is None:
        return False
    try:
        if db.execute("SELECT 1 FROM battery_place WHERE asset_id=? AND asset_created_at=?", (a["id"], a["created_at"])).fetchone():
            return True
        if bt.machine_kind(a["name"], a["category"]) is None:
            return False
        since = bt._setting(db, bt.SINCE, "")
        return bool(since) and (a["created_at"] or "") > since
    except (sqlite3.Error, AttributeError):
        return False


def ensure_entity(db, ent):
    """The register's entity row for a place (Sanjeevni is new: his 20:52 word -- a separate entity). No commit."""
    if db.execute("SELECT 1 FROM entities WHERE name=?", (ent,)).fetchone():
        return False
    srt = db.execute("SELECT COALESCE(MAX(sort),0)+1 FROM entities").fetchone()[0]
    db.execute("INSERT INTO entities(name, visibility, sort) VALUES(?,?,?)", (ent, "general", srt))
    _audit(db, "s1219_entity_added", {"name": ent})
    return True


def _ent_word(db, eid):
    r = db.execute("SELECT name FROM entities WHERE id=?", (eid,)).fetchone() if eid else None
    return ENT_WORD.get(r[0], r[0]) if r is not None else "place to confirm"


def place_of(db, x):
    """D1363: a line's place is its machine's place (the register's entity); a UPS battery's, its UPS's."""
    try:
        if x["target"] == "asset":
            a = db.execute("SELECT entity_id FROM assets WHERE id=?", (x["target_id"],)).fetchone()
            return _ent_word(db, a[0]) if a is not None else "place to confirm"
        p = db.execute("SELECT * FROM battery_place WHERE id=?", (x["target_id"],)).fetchone()
        if p is None:
            return "place to confirm"
        if _get(p, "asset_id"):
            a = db.execute("SELECT entity_id FROM assets WHERE id=?", (p["asset_id"],)).fetchone()
            if a is not None:
                return _ent_word(db, a[0])
        return {"clinic": "Clinic", "nk": "NK Pathology", "mk": "Home"}.get(p["payer"] or "", "place to confirm")
    except sqlite3.Error:
        return "place to confirm"


SHORT_PLACE = {"Clinic": "Clinic", "NK Pathology": "NK", "Sanjeevni": "Sanjeevni", "Home": "Home"}


def place_totals(db, s):
    """His view only (D1363): per place, Replaced = R&M, Added = new equipment -- the line amounts of the live taps."""
    tot = {}
    for l in db.execute("SELECT * FROM stmt_line WHERE stmt_id=? AND kind='bill' ORDER BY n", (s["id"],)).fetchall():
        x = live_allot(db, l["id"])
        if x is None:
            continue
        pw = place_of(db, x)
        key = (pw, "R&M" if x["mode"] == "replaced" else "new")
        tot[key] = tot.get(key, 0.0) + float(l["amount"] or 0)
    order = [w for _k, w, _e in PLACES]
    keys = sorted(tot, key=lambda k: (order.index(k[0]) if k[0] in order else 99, k[0], 0 if k[1] == "R&M" else 1))
    return [{"word": "%s %s" % (SHORT_PLACE.get(k[0], k[0]), k[1]), "amount": inr(tot[k]), "rs": tot[k]} for k in keys]


def _pp_id(p):
    return _get(p, "paper_payment_id")


def _pp(db, ppid):
    if not ppid:
        return None
    try:
        return db.execute("SELECT * FROM paper_payment WHERE id=? AND voided_at=''", (ppid,)).fetchone()
    except sqlite3.Error:
        return None


def paper_pay(db, b, mode, d, amt, chq, acct, by):
    """F-2109 (D1363): the statement's payment becomes the PAPER's single payment (S560 paper_payment), written by the desk's own
    code. Paid by Dr MK -> the desk's Save: My expense -- Dr MK, a bill, its 'Paid?' (filed once). Paid by the Clinic -> a bill, and
    the desk's record_payment; the filing stays the desk's. A paper already paid on the desk is pointed at, never paid twice.
    No commit (the caller holds the write lock). Returns the paper_payment id."""
    sd = _sd()
    if sd is None or b is None:
        raise Refused("The sorting desk is not running just now -- nothing saved.")
    live = sd._s560_live_allocs(db, b)
    if live:
        return live[0]["id"]
    ref = " · ".join(x for x in (chq, acct) if x)[:60]
    if by == "Dr MK":
        p = {"dest": "pe", "who": "mk", "kind": "bill",
             "pay": {"paid_on": d.strftime("%d-%m-%Y"), "amount": "%.2f" % amt, "mode": mode, "ref": ref}}
        try:
            sd.save(db, b["id"], p, _today())
        except sd.DeskError as ex:
            raise Refused("The desk did not take it: %s" % ex)
    else:
        sd._doc_kind(db, b, "bill", "")
        sd.record_payment(db, None, [(sd._row(db, b["id"]), amt)], (d.isoformat(), amt, mode, ref), "statement payment (S1219)")
    live = sd._s560_live_allocs(db, sd._row(db, b["id"]))
    if not live:
        raise Refused("The paper's payment was not recorded -- nothing saved.")
    return live[-1]["id"]


def pay_view(db, s, b):
    """The payment shown on the statement: the paper's own (paper_payment); a payment removed on the desk shows as not recorded."""
    p = db.execute("SELECT * FROM stmt_pay WHERE stmt_id=? AND voided_at=''", (s["id"],)).fetchone()
    if p is None:
        return None
    pp = _pp(db, _pp_id(p))
    if _pp_id(p) and pp is None:
        return None
    day, amt, mode = (pp["paid_on"], pp["amount"], pp["mode"]) if pp is not None else (p["day"], p["amount"], p["mode"])
    return {"day": dmy(day), "mode": mode, "cheque_no": p["cheque_no"], "account": p["account"], "amount": inr(amt),
            "paid_by": p["paid_by"], "paper": pp is not None}


def closing_word(db, b, pv):
    sd = _sd()
    if sd is None or pv is None or not pv.get("paper"):
        return ""
    try:
        st = sd.paid_state(db, b)
    except Exception:                                                # noqa: BLE001
        return ""
    return ("Paid %s — nothing due" % pv["day"]) if st.get("state") == "paid" else ""


def filed_word(b):
    lane = _get(b, "lane") or ""
    if lane == "owner_expense":
        return "Filed once: My expense — %s" % ("Dr Bhawna" if (_get(b, "pe_who") or "") == "bhawna" else "Dr MK")
    if lane == "clinic" and (_get(b, "doc_kind") or "bill") == "bill":
        return "A bill on the clinic's papers"
    return ""


def _ledger_href(s):
    try:
        return url_for("s1219_ledger", sid=s["id"])
    except Exception:                                                # noqa: BLE001
        return ""


KIND_WORD = {"bill": "Bill", "": "Bill", "challan": "Challan", "statement": "Statement", "receipt": "Receipt", "estimate": "Estimate",
             "credit_note": "Credit note"}


def ledger_view(db, s):
    """Every paper of the supplier (bills, challans, statements, receipts), each one's payments from the desk, and the balance:
    a bill (or a final challan) counts once -- not when it is one of a statement's own bills joined to its line."""
    sd = _sd()
    joined = set()
    for s2, _b2 in statements(db):
        if (s2["vendor_like"] or "") == (s["vendor_like"] or ""):
            for jb, st in joins(db, s2).values():
                if st == "joined":
                    joined.add(jb["id"])
    try:
        papers = db.execute("SELECT * FROM bills WHERE upper(COALESCE(vendor,'')) LIKE ? AND COALESCE(status,'')<>'rejected' "
                            "AND page_of IS NULL ORDER BY COALESCE(bill_date, substr(created_at,1,10)), id", (s["vendor_like"] or "%",)).fetchall()
    except sqlite3.Error:
        papers = []
    rows, billed, paid_all, due_all = [], 0.0, 0.0, 0.0
    for b in papers:
        dk = _get(b, "doc_kind") or ""
        cs = _get(b, "challan_state") or ""
        st = {}
        if sd is not None:
            try:
                st = sd.paid_state(db, b)
            except Exception:                                        # noqa: BLE001
                st = {}
        counted = (dk in ("", "bill") or (dk == "challan" and cs == "final")) and b["id"] not in joined and b["total_amount"] is not None
        is_stmt = stmt_of_paper(db, b["id"]) is not None
        word = "Statement (stands for its bills)" if is_stmt else KIND_WORD.get(dk, dk.title())
        if dk == "challan" and cs:
            word += " — " + {"awaiting": "bill awaited", "final": "final", "joined": "joined to its bill", "closed": "closed"}.get(cs, cs)
        due = 0.0
        if counted:
            tot = float(b["total_amount"] or 0)
            pd = float(st.get("paid") or 0) + float(st.get("credit") or 0)
            due = max(0.0, tot - pd)
            billed += tot
            paid_all += min(tot, float(st.get("paid") or 0))
            due_all += due
        rows.append({"day": dmy(_get(b, "bill_date")) or "—", "stamp": b["stamp_no"] or ("#%d" % b["id"]), "href": _href(b["id"]),
                     "word": word, "bill_no": _get(b, "bill_no") or "", "amount": inr(b["total_amount"]) if b["total_amount"] is not None else "—",
                     "counted": counted, "due": inr(due) if counted else "", "joined": b["id"] in joined,
                     "pays": [x["text"] for x in (st.get("lines") or [])], "of": st.get("of") or "",
                     "state": st.get("state") or ""})
    return {"s": s, "rows": rows, "billed": inr(billed), "paid": inr(paid_all), "due": inr(due_all), "due_rs": due_all, "n": len(rows)}


LEDGER_TPL = STYLE + """<div class=s1218 id=s1219ledger>
<p class=m style="margin:0 0 4px"><a href="{{url_for('s1218_statements')}}">‹ Supplier statements</a> · <a href="{{url_for('s1218_stmt', sid=v.s['id'])}}">the statement</a></p>
<h2 style="margin:0 0 10px">{{v.s['vendor']}} — every paper and payment</h2>
<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:12px;margin:0 0 14px">
<div class=box style="margin:0"><div class=m>Papers</div><div style="font-size:22px;font-weight:700">{{v.n}}</div></div>
<div class=box style="margin:0"><div class=m>Billed</div><div style="font-size:22px;font-weight:700">Rs {{v.billed}}</div></div>
<div class=box style="margin:0"><div class=m>Paid</div><div style="font-size:22px;font-weight:700">Rs {{v.paid}}</div></div>
{% if v.due_rs > 0.5 %}<div class=box style="margin:0;background:#FFF4E5;border-color:#E8C48A"><div class=m style="color:#6B4A12">Balance due</div><div style="font-size:22px;font-weight:700;color:#6B4A12">Rs {{v.due}}</div></div>
{% else %}<div class=box style="margin:0;background:#E6F2EE;border-color:#B9DCCF"><div class=m style="color:#1E5A45">Balance</div><div style="font-size:22px;font-weight:700;color:#1E5A45">Nothing due</div></div>{% endif %}
</div>
<div class=box><div style="overflow-x:auto"><table style="width:100%;border-collapse:collapse;font-size:14px">
<tr><th>Date</th><th>Paper</th><th>What it is</th><th>Bill no.</th><th style="text-align:right">Amount</th><th>Payment</th><th style="text-align:right">Due</th></tr>
{% for r in v.rows %}<tr><td>{{r.day}}</td><td><a href="{{r.href}}">{{r.stamp}}</a></td><td>{{r.word}}{% if r.joined %}<div class=m>one of the statement's own bills — counted in the statement</div>{% endif %}</td><td>{{r.bill_no}}</td><td class=n>{{r.amount}}</td>
<td>{% for t in r.pays %}<div style="color:#1E5A45">{{t}}</div>{% else %}{% if r.of %}<span class=m>{{r.of}}</span>{% elif r.counted %}<span style="color:#8a4b00">not paid yet</span>{% else %}<span class=m>—</span>{% endif %}{% endfor %}</td>
<td class=n>{{r.due if r.counted else ''}}</td></tr>{% endfor %}
{% if not v.rows %}<tr><td colspan=7 class=m>No paper of this supplier yet.</td></tr>{% endif %}
</table></div>
<p class=m style="margin:10px 0 0">Every payment here is the paper's own, recorded once on the sorting desk or the statement. A statement counts for the bills on it; a bill of theirs scanned later and joined to its line is shown but not counted again.</p></div>
</div>"""


def page_ledger(sid):
    db = _gate()
    s = db.execute("SELECT * FROM stmt_paper WHERE id=?", (sid,)).fetchone()
    if s is None or _paper(db, s["bill_id"], s["bill_created_at"]) is None:
        abort(404)
    return AR.page(LEDGER_TPL, v=ledger_view(db, s), flow=AR._flow("%s — ledger" % s["vendor"], url_for("s1218_statements")))


LINK_TPL = '<p id=s1219vendor style="margin:0 0 10px"><a class="btn small" href="%s">Every paper and payment — %s ›</a></p>'


def vendor_view(vid):
    rv = OLD["vendor_view"](vid)
    try:
        if isinstance(rv, str) and request.method == "GET":
            db = AR.get_db()
            v = db.execute("SELECT name FROM vendors WHERE id=?", (vid,)).fetchone()
            if v is not None and may_use(db):
                for s, _b in statements(db):
                    if db.execute("SELECT upper(?) LIKE ?", (v["name"] or "", s["vendor_like"] or "")).fetchone()[0]:
                        rv = rv.replace("</h2>", "</h2>" + LINK_TPL % (escape(url_for("s1219_ledger", sid=s["id"])), escape(s["vendor"])), 1)
                        break
    except Exception as ex:                                          # noqa: BLE001
        print("S1219 vendor link: %s" % ex, file=sys.stderr)
    return rv


# the data step's moves (his 20:52 word, F-2111): (how matched, value, the place)
MOVES = (("seed", "med_pc", SANJEEVNI), ("short", "LAB UPS SMALL 2026", NK))


def heal_s1219(db, who="S1219 data step"):
    """The data step (installer, once; the caller holds BEGIN IMMEDIATE and an owner's g.user). Idempotent: a second run changes
    nothing. Returns plain lines for the installer's report."""
    out = []
    # (1) the two machines' places (F-2111)
    for how, val, ent in MOVES:
        if how == "seed":
            ms = db.execute("SELECT * FROM it_machine WHERE seed_key=?", (val,)).fetchall()
        else:
            ms = db.execute("SELECT * FROM it_machine WHERE upper(short)=upper(?)", (val,)).fetchall()
        if len(ms) != 1:
            out.append("%s: NOT moved -- %d machines match (expected 1)" % (val, len(ms)))
            continue
        a = db.execute("SELECT * FROM assets WHERE id=? AND COALESCE(created_at,'')=?", (ms[0]["asset_id"], ms[0]["asset_created_at"])).fetchone()
        if a is None:
            out.append("%s: NOT moved -- its record has changed" % val)
            continue
        ensure_entity(db, ent)
        eid = db.execute("SELECT id FROM entities WHERE name=?", (ent,)).fetchone()[0]
        if a["entity_id"] == eid:
            out.append("%s: already %s" % (ms[0]["short"], ENT_WORD.get(ent, ent)))
        else:
            db.execute("UPDATE assets SET entity_id=? WHERE id=?", (eid, a["id"]))
            _audit(db, "s1219_place_moved", {"asset": a["id"], "from": a["entity_id"], "to": eid, "name": ms[0]["short"]})
            out.append("%s: moved to %s" % (ms[0]["short"], ENT_WORD.get(ent, ent)))
        if ent == NK:
            n = db.execute("UPDATE battery_place SET payer='nk' WHERE asset_id=? AND asset_created_at=? AND payer<>'nk'",
                           (a["id"], a["created_at"])).rowcount
            if n:
                out.append("%s: its battery place now NK Pathology's" % ms[0]["short"])
    # (2) F-2110: the extra battery place of a new UPS whose own place auto_places makes
    for x in db.execute("SELECT * FROM stmt_allot WHERE undone_at='' AND target='asset' AND place_made IS NOT NULL").fetchall():
        a = db.execute("SELECT * FROM assets WHERE id=? AND COALESCE(created_at,'')=?", (x["target_id"], x["target_created_at"])).fetchone()
        extra = db.execute("SELECT * FROM battery_place WHERE id=?", (x["place_made"],)).fetchone()
        if a is None or extra is None or not extra["active"] or not auto_will(db, a):
            continue
        own = db.execute("SELECT * FROM battery_place WHERE asset_id=? AND asset_created_at=? AND active=1", (a["id"], a["created_at"])).fetchone()
        bt = _bt()
        fit = bt.current_fit(db, extra["id"]) if bt is not None else None
        if fit is not None:
            if own is None or (bt.current_fit(db, own["id"]) is not None):
                out.append("battery place '%s': KEPT -- a battery set is on it and its machine's own place %s" %
                           (extra["name"], "is not made yet (open the Batteries page once)" if own is None else "has a set too"))
                continue
            db.execute("UPDATE battery_fit SET place_id=? WHERE id=?", (own["id"], fit["id"]))
            db.execute("UPDATE stmt_allot SET target_id=? WHERE target='battery' AND target_id=? AND undone_at=''", (own["id"], extra["id"]))
            out.append("battery place '%s': its battery set moved to '%s'" % (extra["name"], own["name"]))
        db.execute("UPDATE battery_place SET active=0 WHERE id=?", (extra["id"],))
        _audit(db, "s1219_place_retired", {"place": extra["id"], "name": extra["name"], "asset": a["id"]})
        out.append("battery place '%s': retired (kept) -- the machine's own place stays" % extra["name"])
    # (3) F-2109: each statement payment becomes the paper's own (once)
    for p in db.execute("SELECT * FROM stmt_pay WHERE voided_at='' ORDER BY id").fetchall():
        if _pp_id(p) and _pp(db, _pp_id(p)) is not None:
            out.append("statement %d: its payment is already the paper's" % p["stmt_id"])
            continue
        s = db.execute("SELECT * FROM stmt_paper WHERE id=?", (p["stmt_id"],)).fetchone()
        b = _paper(db, s["bill_id"], s["bill_created_at"]) if s is not None else None
        if b is None:
            out.append("statement %d: NOT carried -- its paper has changed" % p["stmt_id"])
            continue
        d = _iso(p["day"])
        try:
            ppid = paper_pay(db, b, p["mode"], d, float(p["amount"]), p["cheque_no"] or "", p["account"] or "", p["paid_by"] or "Clinic")
        except Refused as ex:
            out.append("%s: NOT carried -- %s" % (b["stamp_no"] or ("#%d" % b["id"]), ex))
            continue
        db.execute("UPDATE stmt_pay SET paper_payment_id=? WHERE id=?", (ppid, p["id"]))
        _audit(db, "s1219_pay_carried", {"stmt": p["stmt_id"], "stmt_pay": p["id"], "paper_payment": ppid})
        b2 = _paper(db, s["bill_id"], s["bill_created_at"])
        out.append("%s: paid %s Rs %s is now the paper's own payment%s" % (b["stamp_no"] or ("#%d" % b["id"]), dmy(d), inr(p["amount"]),
                                                                           (" -- " + filed_word(b2)) if filed_word(b2) else ""))
    if not out:
        out.append("nothing to do")
    return out

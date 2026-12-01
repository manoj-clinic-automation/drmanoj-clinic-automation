

# ---------------------------------------------------------------------------------------------- S1055_RETURN_ANY_STOCK (purchase returns)
# 01-Dec-2026, Sanjeevni session 589; his "YES" 20:55 IST after his live check of S1053_RETURN_BOX: of the Expiry watch's rows, 4 of 11
# Near expiry and 28 of 50 Dump items have no purchase bill since the system's history began (1-Apr) -- the add was a dead end -- and 4 of
# the 7 near batches are on no bill, so the slip would have printed the bill's batch, not the one going back. Two more kinds of add, on
# the same door (do=add) and into the same open-return-per-dealer:
#   * shelf_batch (+ shelf_expiry, bill_batch, sup): the line carries the SHELF's batch and expiry; the dealer and rate come from that
#     dealer's bill of this item (bill_batch), as before -- the bill stays the slip's reference.
#   * nobill (+ sup from ALL dealers, packing, shelf_batch/shelf_expiry when known): the dealer he picks; no rate, no value (NULL): the slip
#     and every list print a dash, and Amir's Marg purchase return sets the money (S740 claims it by the item and quantity).
# Every other action, and the plain add, exactly as before.
KIT_S1055 = "S1055_RETURN_ANY_STOCK"
MSG.setdefault("no_dealer", ("Pick the dealer from the list.", "सूची से डीलर चुनिए।"))
_act_before_s1055 = act
_ret_out_before_s1055 = _ret_out
_slip_html_before_s1055 = slip_html


def dealers(con):
    """[dict(sup, supplier)] -- every dealer on a purchase bill, by name; [] when there are no bills."""
    try:
        sups = [r[0] for r in con.execute("SELECT DISTINCT supplier_norm FROM purchase_bill WHERE COALESCE(supplier_norm,'')<>''")]
    except sqlite3.Error:
        return []
    out = [dict(sup=s, supplier=_supplier_name(con, s)) for s in sups]
    return sorted(out, key=lambda d: d["supplier"].upper())


def _s1055_txt(v, n):
    return re.sub(r"\s+", " ", str(v or "")).strip()[:n]


@_rowed
def _s1055_add(con, kind, who, b, lang):
    ensure(con)
    if not on(con):
        return _msg("off", lang, 409)
    if kind not in ("owner", "sender"):
        return _msg("view_only", lang, 403)
    item = _s1055_txt(b.get("item"), 80)
    try:
        qty = int(b.get("qty"))
    except (TypeError, ValueError):
        qty = 0
    reason = str(b.get("reason") or "")
    sup = str(b.get("sup") or "").strip()
    if not item:
        return _msg("no_item", lang, 400)
    if not (1 <= qty <= MAX_QTY):
        return _msg("bad_qty", lang, 400)
    if reason not in R_EN:
        return _msg("bad_reason", lang, 400)
    shelf_b = _s1055_txt(b.get("shelf_batch"), 30).upper()
    shelf_e = _s1055_txt(b.get("shelf_expiry"), 10)
    if b.get("nobill"):
        dl = {d["sup"]: d for d in dealers(con)}
        if sup not in dl:
            return _msg("no_dealer", lang, 400)
        supplier, packing, rate, val, sbill, sdate = dl[sup]["supplier"], _s1055_txt(b.get("packing"), 20), None, None, "", ""
        batch, expiry, kind_ = shelf_b, shelf_e, "nobill"
    else:
        bb = _s1055_txt(b.get("bill_batch"), 30).upper()
        bt = next((x for x in batches(con, item) if x["sup"] == sup and x["batch"].upper() == bb), None)
        if bt is None:
            return _msg("no_batch", lang, 400)
        supplier, packing, rate = bt["supplier"], bt["packing"], int(bt["rate_p"])
        val, sbill, sdate = rate * qty, bt["bill_no"], bt["bill_date"]
        batch, expiry, kind_ = (shelf_b or bt["batch"]), (shelf_e or bt["expiry"]), "shelf"
    for attempt in (0, 1):                                       # as part 1's add (F-1843 a): a print in the same moment never takes this line
        t = now_iso()
        rid = _open_for(con, sup)
        if rid is None:
            try:
                cur = con.execute("INSERT INTO preturn (sup, supplier, status, created_by, created_at) VALUES (?,?,?,?,?)",
                                  (sup, supplier, "open", who, t))
                rid = cur.lastrowid
                con.execute("UPDATE preturn SET rno=? WHERE id=?", (_rno(con, rid), rid))
            except sqlite3.IntegrityError:
                con.rollback()
                rid = _open_for(con, sup)
                if rid is None:
                    raise
        cur = con.execute("INSERT INTO preturn_line (rid, item, packing, batch, expiry, qty, unit, rate_p, value_p, reason, src_bill, src_date, by, at) "
                          "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                          (rid, item, packing, batch, expiry, qty, unit_word(packing, "en"), rate, val, reason, sbill, sdate, who, t))
        st = con.execute("SELECT status, slip_at FROM preturn WHERE id=?", (rid,)).fetchone()
        if st is not None and st[0] == "open" and not st[1]:
            break
        con.rollback()
        if attempt:
            return _msg("printed", lang, 409)
    audit(con, who, "add", _rno(con, rid), dict(line=cur.lastrowid, item=item, batch=batch, qty=qty, reason=reason, value_p=val, kind=kind_,
                                                bill_batch=(None if kind_ == "nobill" else b.get("bill_batch")), kit=KIT_S1055))
    con.commit()
    return dict(ok=True, rno=_rno(con, rid), line=cur.lastrowid, supplier=supplier), 200


def act(con, kind, who, b, lang="en"):                                # noqa: F811 -- S1055: the shelf's batch, or no bill at all
    if str((b or {}).get("do") or "") == "add" and ((b or {}).get("nobill") or (b or {}).get("shelf_batch") is not None):
        return _s1055_add(con, kind, who, b, lang)
    return _act_before_s1055(con, kind, who, b, lang)


def _ret_out(con, r, lang):                                           # noqa: F811 -- S1055: a line with no rate shows a dash
    o = _ret_out_before_s1055(con, r, lang)
    try:
        nr = {int(x[0]) for x in con.execute("SELECT id FROM preturn_line WHERE rid=? AND removed_at IS NULL AND rate_p IS NULL", (r["id"],))}
    except sqlite3.Error:
        nr = set()
    if nr:
        for ln in o.get("lines") or []:
            if int(ln["id"]) in nr:
                ln.update(rate="—", value="—", unpriced=True)
        o["unpriced"] = len(nr)
        o["value"] = (o["value"] + " + —") if o.get("value_p") else "—"
    return o


def slip_html(con, rno, who="", auto_print=False):                    # noqa: F811 -- S1055: the slip's dash for a line with no rate
    h = _slip_html_before_s1055(con, rno, who, auto_print)
    if not h:
        return h
    try:
        r = con.execute("SELECT id FROM preturn WHERE rno=?", (rno,)).fetchone()
        rows = con.execute("SELECT rate_p, value_p FROM preturn_line WHERE rid=? AND removed_at IS NULL", (r[0],)).fetchall() if r else []
        if any(x[0] is None for x in rows):
            vp = sum(int(x[1] or 0) for x in rows)
            h = h.replace("<td class=n>—</td><td class=n>0.00</td>", "<td class=n>—</td><td class=n>—</td>")
            old = "Total at purchase rate</td><td class=n style='font-weight:bold'>%s</td>" % rs2(vp)
            new = ("Total at purchase rate (lines with a rate)</td><td class=n style='font-weight:bold'>%s + —</td>" % rs2(vp)) if vp else \
                  "Total at purchase rate</td><td class=n style='font-weight:bold'>—</td>"
            h = h.replace(old, new, 1)
    except Exception:                                                # noqa: BLE001 -- the slip as part 1 drew it
        pass
    return h
# ---- S1055 end --------------------------------------------------------------------------------------------------------------------------

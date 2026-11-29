# make_s999 part 2: day_check.py + evening_check.py
R = []

R.append(("day_check.py", '''            it["adjust"] = a
            it["expect_p"] = max(0, int(it.get("price_p") or 0) - disc)
''', '''            it["adjust"] = a
            it["expect_p"] = max(0, int(it.get("price_p") or 0) - disc)
            it["refund_p"] = (min(disc, int(a.get("amount_p") or 0))       # S999 (F-1813): the part given back in cash (in disc)
                              if (a and a.get("kind") == "discount" and a.get("state") in ("pending", "approved")
                                  and (a.get("refund_t") or "").strip().lower() == "cash") else 0)
'''))

R.append(("day_check.py", '''def check_day(con, d):
''', '''# ---------------------------------------------------------------- S999 (D1109 screen 2, F-1813): the register's refund line
# A day whose register was saved with its own refund line (clinic_register.refund_line = 1) is GROSS: its cells are what was
# taken, its line the cash given back. On such a day the money is matched gross against gross -- a radd's bill Docterz still
# carries stays in (only money NEVER taken comes out), a radd Docterz cancelled too is counted back -- and the line itself is
# matched against the desk's refunds of the day (one card for Shavez when they differ). A day saved net is read as before.
# S998's rows are named on every day (F-1813): an OPD consultation's discount / part refund (slip_adjust, item_id NULL) and a
# part refund on an X-ray / procedure line (a discount row marked refund_t 'cash') -- Docterz keeping the full bill, or lowered.
def _s999_reg(con, d):
    """(gross, the register's 'Cash wapas diye' in paise) -- (False, 0) for a day saved net or not saved."""
    try:
        r = con.execute("SELECT refund_line, refund_cash_p FROM clinic_register_day WHERE business_date=?", (d,)).fetchone()
    except Exception:                                    # noqa: BLE001 -- the columns are not there yet: every day is net
        return False, 0
    if r is None or int(r[0] or 0) != 1:
        return False, 0
    return True, int(r[1] or 0)


def _s999_desk(con, d):
    """The desk's cash given back on day d (clinic_register.desk_refunds); [] when it cannot be read."""
    try:
        return _CR().desk_refunds(con, d)
    except Exception:                                    # noqa: BLE001
        return []


def _s999_opd(con, slips):
    """[{cid, slip, D, R}] -- each live OPD slip's consultation discount (D) and part given back in cash (R), from S998's rows."""
    ids = [s["id"] for s in slips if s["series"] == "opd" and not s.get("cancel") and s.get("clinic_id") and not s.get("no_id_name")]
    if not ids or not _has(con, "slip_adjust"):
        return []
    by = {}
    try:
        for a in con.execute("SELECT * FROM slip_adjust WHERE item_id IS NULL AND kind='discount' AND state IN ('pending','approved') "
                             "AND slip_id IN (%s) ORDER BY id" % ",".join("?" * len(ids)), ids):
            a = dict(a)
            b = by.setdefault(a["slip_id"], [0, 0])
            b[1 if (a.get("refund_t") or "").strip().lower() == "cash" else 0] += int(a.get("amount_p") or 0)
    except Exception:                                    # noqa: BLE001
        return []
    return [dict(cid=str(s["clinic_id"]), slip=s, D=by[s["id"]][0], R=by[s["id"]][1]) for s in slips if s["id"] in by]


def _s999_card(d, w, r, rows):
    """One card for Shavez: the register's refund line and the desk's refunds of the day differ."""
    nos = ", ".join("%s %s" % (x.get("slip_no"), rs(x["amount_p"])) for x in rows[:4])
    nos = (" (parchi %s)" % nos) if nos else ""
    if w > r:
        g = w - r
        en = ("The register has %s cash given back, the desk %s%s — %s given back has no desk entry: write it at the desk "
              "(Refund), or correct the register" % (rs(w), rs(r), nos, rs(g)))
        hi = ("Register mein %s cash wapas likha, desk par %s%s — %s ka refund desk par nahi likha: desk par "
              "Paise wapas mein likhiye, ya register theek karein" % (rs(w), rs(r), nos, rs(g)))
    else:
        g = r - w
        en = ("The desk has %s given back in cash%s, the register %s — %s is not in the register's 'Cash given back' line: "
              "correct the register, or tell Dr Manoj if the desk entry is wrong" % (rs(r), nos, rs(w), rs(g)))
        hi = ("Desk par %s cash wapas likha%s, register mein %s — %s register ki 'Cash wapas diye' line mein nahi: register "
              "theek karein, ya desk ki entry galat ho to Dr sahab ko batayein" % (rs(r), nos, rs(w), rs(g)))
    return _card("parchi", "rwap:%d:%d" % (w, r), g, d, who="parchi", en=en, hi=hi, pkind="refund_reg", slip=None, items=None,
                 cid="", to_cid=None, section="")


def check_day(con, d):
'''))

R.append(("day_check.py", '''    cancels = _cancels(con, d)                           # S962 (F-1678): every radd of the day
''', '''    cancels = _cancels(con, d)                           # S962 (F-1678): every radd of the day
    s999, s999_w = _s999_reg(con, d)                     # S999: a day saved with the register's own refund line is gross
'''))

R.append(("day_check.py", '''    nt_billed = sum(ln["amount_p"] for ln in paid_lines if (ln["section"], ln["sn"]) in held)
    paid_lines = [ln for ln in paid_lines if (ln["section"], ln["sn"]) not in held]   # the book is net of a radd
    if held:                                             # a bill paid two ways: the radd's part comes off its legs
        legs = _s962_legs(legs, [(ln, held[(ln["section"], ln["sn"])]) for ln in lines if (ln["section"], ln["sn"]) in held], paid_lines)
''', '''    gone = held if not s999 else {k: c for k, c in held.items() if c.get("how") != "returned"}   # S999: a gross day keeps the
    nt_billed = sum(ln["amount_p"] for ln in paid_lines if (ln["section"], ln["sn"]) in gone)   # refunded bill; money never taken goes
    paid_lines = [ln for ln in paid_lines if (ln["section"], ln["sn"]) not in gone]   # the book is net of a radd
    if gone:                                             # a bill paid two ways: the radd's part comes off its legs
        legs = _s962_legs(legs, [(ln, gone[(ln["section"], ln["sn"])]) for ln in lines if (ln["section"], ln["sn"]) in gone], paid_lines)
'''))

R.append(("day_check.py", '''    sdelta = {k: reg.get(k, 0) - doc_st.get(k, 0) for k in set(reg) | set(doc_st)}
''', '''    sdelta = {k: reg.get(k, 0) - doc_st.get(k, 0) for k in set(reg) | set(doc_st)}

    def _s999_move(sec, t, amt, en, hi):                 # S999: paise put on Docterz's side (taken off when negative), named
        t = t if t in TENDERS else "cash"
        if amt:
            doc_t[t] += amt
            doc_st[(sec, t)] = doc_st.get((sec, t), 0) + amt
            delta[t] -= amt
            sdelta[(sec, t)] = sdelta.get((sec, t), 0) - amt
        out["notes"].append((en, hi))
    if s999:                                             # a radd Docterz cancelled too: the gross register still holds the money taken
        for c in refunds:
            if c.get("word") != "cancelled_ret":
                continue
            tt = c.get("paid") if c.get("paid") in TENDERS else "cash"
            try:                                         # review 4: what the slip was paid (a live chhoot off), as the desk reads it
                _hd = _CR()._s999_whole(con, dict(con.execute("SELECT * FROM slip WHERE id=?", (c["slip_id"],)).fetchone()))
                _its = [({"cons": "consult"}.get(k, k), p, "") for k, p in _hd.items()] if _hd else (c.get("items") or [])
            except Exception:                            # noqa: BLE001
                _its = c.get("items") or []
            for kind, amt, _w in _its:
                if int(amt or 0) > 0:
                    _s999_move(kind if kind in ("consult", "xray", "proc") else "proc", tt, int(amt),
                               "Parchi %s: refunded, and cancelled in Docterz too — %s taken that day is counted back on Docterz's side"
                               % (c.get("slip_no"), rs(amt)),
                               "Parchi %s: paise lautaye, Docterz mein bhi radd — us din liye %s Docterz ki taraf wapas gine"
                               % (c.get("slip_no"), rs(amt)))
    _s999_less = {}                                      # S999 (F-1813): {ID: the consultation money the desk lowered}
    try:
        _fee999 = int(_SL().usual_fee(con, d) or 0) if _SL() is not None else 0
    except Exception:                                    # noqa: BLE001
        _fee999 = 0
    for _o in _s999_opd(con, slips):
        cid, D, R_ = _o["cid"], _o["D"], _o["R"]
        _s999_less[cid] = _s999_less.get(cid, 0) + D + (0 if s999 else R_)
        cons = [ln for ln in lines if ln["cid"] == cid and ln["section"] == "consult" and ln["amount_p"] > 0
                and (ln["section"], ln["sn"]) not in held]
        if not cons:
            continue                                     # nothing billed: the OPD parchi's own line below wants the lowered fee
        C = sum(ln["amount_p"] for ln in cons)
        F = _fee999
        what_en = " and ".join(x for x in ("discount %s" % rs(D) if D else "", "%s given back in cash" % rs(R_) if R_ else "") if x)
        what_hi = " aur ".join(x for x in ("chhoot %s" % rs(D) if D else "", "%s cash wapas" % rs(R_) if R_ else "") if x)
        nm = _who_en(_o["slip"].get("name_seen") or (cons[0]["patient"] if cons else ""), cid)
        if F <= 0 or C not in (F, F - D, F - R_, F - D - R_):
            out["notes"].append(("OPD parchi %s · %s: %s at the desk; Docterz bills %s — not read, check by hand" % (
                _o["slip"]["slip_no"], nm, what_en, rs(C)), "OPD parchi %s · %s: desk par %s; Docterz mein %s — haath se dekhein" % (
                _o["slip"]["slip_no"], nm, what_hi, rs(C))))
            continue
        mv = (F - D - (0 if s999 else R_)) - C
        if mv < 0:
            _s999_move("consult", cons[0]["tender"], mv,
                       "OPD parchi %s · %s: %s at the desk; Docterz bills %s — %s counted off Docterz's side" % (
                           _o["slip"]["slip_no"], nm, what_en, rs(C), rs(-mv)),
                       "OPD parchi %s · %s: desk par %s; Docterz mein %s — %s Docterz ki taraf se ghataye" % (
                           _o["slip"]["slip_no"], nm, what_hi, rs(C), rs(-mv)))
        elif mv > 0:
            _s999_move("consult", cons[0]["tender"], mv,
                       "OPD parchi %s · %s: %s at the desk; Docterz was lowered to %s — %s counted back on Docterz's side" % (
                           _o["slip"]["slip_no"], nm, what_en, rs(C), rs(mv)),
                       "OPD parchi %s · %s: desk par %s; Docterz mein %s kiya gaya — %s Docterz ki taraf wapas gine" % (
                           _o["slip"]["slip_no"], nm, what_hi, rs(C), rs(mv)))
        else:
            out["notes"].append(("OPD parchi %s · %s: %s at the desk — matched (Docterz %s)" % (_o["slip"]["slip_no"], nm, what_en, rs(C)),
                                 "OPD parchi %s · %s: desk par %s — mil gaya (Docterz %s)" % (_o["slip"]["slip_no"], nm, what_hi, rs(C))))
'''))

R.append(("day_check.py", '''            p_sum = sum(it["expect_p"] for _s, it in its)
            d_sum = sum(ln["amount_p"] for ln in dl)
            if p_sum == d_sum:
                continue
''', '''            p_sum = sum(it["expect_p"] for _s, it in its)
            d_sum = sum(ln["amount_p"] for ln in dl)
            _pr = sum(int(it.get("refund_p") or 0) for _s, it in its)      # S999 (F-1813): part of a line given back in cash
            if _pr and dl:
                _w_en = "%s · %s: %s given back in cash at the desk" % (_who_en(name, cid), SEC_EN[kind], rs(_pr))
                _w_hi = "%s · %s: desk par %s cash wapas" % (_who_en(name, cid), SEC_HI[kind], rs(_pr))
                if d_sum == p_sum + _pr:                 # Docterz keeps the full bill (the desk's way from S999)
                    if s999:
                        out["notes"].append((_w_en + " — Docterz keeps the full bill; the register's refund line holds it",
                                             _w_hi + " — Docterz mein pura bill; register ki wapas line mein hai"))
                    else:                                # a register written net does not hold the part given back
                        _s999_move(kind, dl[0]["tender"], -_pr, _w_en + " — counted off Docterz's side (the register is net)",
                                   _w_hi + " — Docterz ki taraf se ghataya (register net hai)")
                    p_sum = d_sum
                elif d_sum == p_sum:                     # Docterz was lowered for it (the S998 interim instruction)
                    if s999:
                        _s999_move(kind, dl[0]["tender"], _pr, _w_en + " — Docterz was lowered; counted back (the register holds it)",
                                   _w_hi + " — Docterz mein ghataya gaya; wapas gina (register mein hai)")
                    else:
                        out["notes"].append((_w_en + " — Docterz lowered for it, matched", _w_hi + " — Docterz mein ghataya, mil gaya"))
                elif s999:
                    p_sum += _pr                         # a gross day: the money taken is the line before the refund
            if p_sum == d_sum:
                continue
'''))

R.append(("day_check.py", '''            s = ss[0]
            want.append(dict(amount=fee or 0, tick="", section="consult", cid=cid, name=_name(con, cid, lines, s), slip=s,
                             item=None, key="addopd:%d" % s["id"], opd=True,
                             what_en="consultation (OPD parchi %d)" % s["slip_no"]''', '''            s = ss[0]
            if fee and _s999_less.get(cid, 0) >= fee:   # S999 (review 2): free at the desk -- nothing taken, nothing to bill
                out["notes"].append(("OPD parchi %s: consultation free at the desk — nothing to bill" % s["slip_no"],
                                     "OPD parchi %s: desk par consultation muft — bill nahi banta" % s["slip_no"]))
                continue
            want.append(dict(amount=max(0, (fee or 0) - _s999_less.get(cid, 0)), tick="", section="consult", cid=cid,   # S999
                             name=_name(con, cid, lines, s), slip=s,
                             item=None, key="addopd:%d" % s["id"], opd=True,
                             what_en="consultation (OPD parchi %d)" % s["slip_no"]'''))

R.append(("day_check.py", '''    ticks = _ticks(con, d)
    exported = _export_at(con, d)''', '''    if s999:                                             # review 1: on a gross day a refund is written in the line, not tapped
        for _c in cards:
            if _c.get("kind") == "less":
                _c["s999"] = True
    if s999:                                             # S999 (D1109 screen 2): the register's refund line against the desk
        _dr = _s999_desk(con, d)
        _R999 = sum(int(r["amount_p"] or 0) for r in _dr)
        out["s999"] = dict(wapas=s999_w, desk=_R999, rows=len(_dr))
        if _R999 != s999_w:
            cards.append(_s999_card(d, s999_w, _R999, _dr))
    ticks = _ticks(con, d)
    exported = _export_at(con, d)'''))

R.append(("day_check.py", '''    top["left"] = top["reg"] - (top["doc"] + top["nid"] - top["back"] + top["missing"])
''', '''    top["left"] = top["reg"] - (top["doc"] + top["nid"] - top["back"] + top["missing"])
    if s999:                                             # S999: the line's own figures, for the day's sum in words
        top.update(gross=True, wapas=s999_w, desk=(out.get("s999") or {}).get("desk", 0))
'''))

R.append(("day_check.py", '''    tp = chk.get("top") or {}
    if english:
        return "Register %s = Docterz %s''', '''    tp = chk.get("top") or {}
    if tp.get("gross"):                                  # S999: 'Register 31,000 - wapas 600 = 30,400 . Docterz 31,000 - wapas 600 = 30,400'
        g, w, dz, n, b, r = (int(tp.get(k) or 0) for k in ("reg", "wapas", "doc", "nid", "back", "desk"))
        ex_en = "".join(x for x in (" + slips kept outside %s" % rs(n) if n else "", " − never taken %s" % rs(b) if b else ""))
        ex_hi = "".join(x for x in (" + parchi bahar %s" % rs(n) if n else "", " − paise liye hi nahi %s" % rs(b) if b else ""))
        if english:
            return "Register %s − given back %s = %s · Docterz %s%s − refunded %s = %s · %d patients matched" % (
                rs(g), rs(w), rs(g - w), rs(dz), ex_en, rs(r), rs(dz + n - b - r), int(chk.get("matched_n") or 0))
        return "Register %s − wapas %s = %s · Docterz %s%s − wapas %s = %s · %d mareez mile" % (
            rs(g), rs(w), rs(g - w), rs(dz), ex_hi, rs(r), rs(dz + n - b - r), int(chk.get("matched_n") or 0))
    if english:
        return "Register %s = Docterz %s'''))

R.append(("day_check.py", '''        elif c.get("pkind") in ("parchi_short", "parchi_over") and s is not None and late_ok:''', '''        elif c.get("pkind") == "refund_reg":                                 # S999: the register's refund line, or the desk
            btns.append("<a class='tb' href='/finance/slips/desk'>%s</a>" % ("Desk: Refund" if english else "Desk: Paise wapas"))
            btns.append("<a class='tb x' href='/finance/clinic/register/%s'>%s</a>" % (d, "The register" if english else "Register theek karein"))
        elif c.get("pkind") in ("parchi_short", "parchi_over") and s is not None and late_ok:'''))

# ---- evening_check.py
R.append(("evening_check.py", '''            ("proc", (("Procedure Amount", "Procedure Discount"),)))
''', '''            ("proc", (("Procedure Amount", "Procedure Discount"),)),
            ("consult", (("Consultation Amount", "Consultation Discount"),)))   # S999 (F-1813): the desk's consultation discount
'''))

R.append(("evening_check.py", '''    by = {}
    for s in slips:
        c = str(s["clinic_id"]).strip()
''', '''    opd = {}                                              # S999 (F-1813): {clinic ID: the live OPD discount -- not a cash refund}
    oids = [s["id"] for s in slips if s["series"] == "opd"]
    if oids and _has(con, "slip_adjust"):
        try:
            for a in con.execute("SELECT * FROM slip_adjust WHERE item_id IS NULL AND kind='discount' AND state IN ('pending','approved') "
                                 "AND slip_id IN (%s) ORDER BY id" % ",".join("?" * len(oids)), oids):
                a = dict(a)
                if (a.get("refund_t") or "").strip().lower() == "cash":
                    continue                              # given back in cash: Docterz keeps the bill, the register's line holds it
                s0 = next((x for x in slips if x["id"] == a["slip_id"]), None)
                if s0 is None:
                    continue
                o = opd.setdefault(str(s0["clinic_id"]).strip(), dict(disc=0, slip_id=s0["id"], slip_no=s0["slip_no"]))
                o["disc"] += int(a.get("amount_p") or 0)
        except Exception:                                 # noqa: BLE001 -- the evening stands without it
            opd = {}
    by = {}
    for s in slips:
        c = str(s["clinic_id"]).strip()
'''))

R.append(("evening_check.py", '''        have = carried.get(c, set())
        money = amounts.get(c, {})
''', '''        have = carried.get(c, set())
        money = amounts.get(c, {})
        _o = opd.get(c)                                   # S999 (F-1813): an OPD discount at the desk -- Docterz should carry it
        if _o and "opd" in have and _o["disc"] > 0:
            dn, gr, dd = money.get("consult", [0, 0, 0])
            _fee = _usual_fee(con, day)                   # review: Docterz's net already at fee - discount is right too
            if gr > 0 and dd != _o["disc"] and not (_fee and dn == _fee - _o["disc"]):
                ln = dict(cid=c, name=b["name"], kind="consult", p=max(0, gr - _o["disc"]), d=dn, gross=gr, disc=dd,
                          slip_id=_o["slip_id"], slip_no=_o["slip_no"], series="opd", items=[], what="", can=False)
                if dd < _o["disc"]:
                    ln.update(shape="chhoot", extra=_o["disc"] - dd)
                else:
                    ln.update(shape="kam", extra=dd - _o["disc"])
                ln["key"] = "ev:%s:%s:consult" % (ln["shape"], c)
                out.append(ln)
'''))

R.append(("evening_check.py", '''                    disc = 0 if (a and a.get("state") == "rejected") else int(it.get("discount_p") or 0)
                    it = dict(it, expect_p=max(0, int(it.get("price_p") or 0) - disc), adjusted=a is not None)
''', '''                    disc = 0 if (a and a.get("state") == "rejected") else int(it.get("discount_p") or 0)
                    rf = (min(disc, int(a.get("amount_p") or 0)) if (a and a.get("kind") == "discount" and a.get("state") in
                          ("pending", "approved") and (a.get("refund_t") or "").strip().lower() == "cash") else 0)   # S999 (F-1813)
                    it = dict(it, expect_p=max(0, int(it.get("price_p") or 0) - disc + rf), adjusted=a is not None, refund_p=rf)
'''))

R.append(("evening_check.py", '''            if p == d or (not mine and d <= 0):
                continue
''', '''            _rf = sum(int(it.get("refund_p") or 0) for _s, it in mine)   # S999: given back in cash -- Docterz keeps the full bill,
            if p == d or (not mine and d <= 0) or (_rf and d == p - _rf):   # or was lowered for it (the S998 interim): both right
                continue
'''))

R.append(("evening_check.py", '''    return {"xray": "X-ray", "proc": "Procedure", "both": "X-ray/Procedure"}.get(kind, kind)''',
          '''    return {"xray": "X-ray", "proc": "Procedure", "both": "X-ray/Procedure", "consult": "Consultation"}.get(kind, kind)   # S999'''))

R.append(("day_check.py", '''                if taps_on():                            # S978 (F-1733): a refund, always paid back in cash
                    btns.append(_btn(d, c["key"], "lessref", "It was a refund (cash)" if english else "Refund tha (cash)", "x",
                                     "<select name='pick' class='rs'>%s</select>" % sel))''', '''                if taps_on() and not c.get("s999"):      # S978 (F-1733): a refund, always paid back in cash
                    btns.append(_btn(d, c["key"], "lessref", "It was a refund (cash)" if english else "Refund tha (cash)", "x",
                                     "<select name='pick' class='rs'>%s</select>" % sel))
                elif taps_on():                          # S999 (review 1): the register's own line holds a refund now
                    btns.append("<a class='tb' href='/finance/clinic/register/%s'>%s</a>" % (
                        d, "A refund: write it in 'Cash given back'" if english else "Refund tha: 'Cash wapas diye' mein likhiye"))'''))

R.append(("day_check.py", '''        if a == "lessref" and card.get("kind") == "less" and can_docterz(u) and taps_on():   # S978 (F-1733)''',
          '''        if a == "lessref" and card.get("kind") == "less" and can_docterz(u) and taps_on() and not card.get("s999"):   # S978 (F-1733); S999'''))

R.append(("day_check.py", '''                want.append(dict(amount=fee or 0, tick="", section="consult", cid=cid, name=_name(con, cid, lines, s), slip=s,
                                 item=None, key="addopd:%d" % s["id"], opd=True,
                                 what_en="consultation (OPD parchi %d, made late)" % s["slip_no"],''', '''                want.append(dict(amount=max(0, (fee or 0) - _s999_less.get(cid, 0)), tick="", section="consult", cid=cid,   # S999
                                 name=_name(con, cid, lines, s), slip=s,
                                 item=None, key="addopd:%d" % s["id"], opd=True,
                                 what_en="consultation (OPD parchi %d, made late)" % s["slip_no"],'''))

R.append(("day_check.py", '''                s = ls[0]
                want.append(dict(amount=max(0, (fee or 0) - _s999_less.get(cid, 0)), tick="", section="consult", cid=cid,   # S999''',
          '''                s = ls[0]
                if fee and _s999_less.get(cid, 0) >= fee:   # S999 (second look): free at the desk -- nothing to collect
                    continue
                want.append(dict(amount=max(0, (fee or 0) - _s999_less.get(cid, 0)), tick="", section="consult", cid=cid,   # S999'''))

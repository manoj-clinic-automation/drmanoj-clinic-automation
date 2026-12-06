# ============================================================================================== S1133_PROC_SLIP_INPLACE
# S1133 (the owner's "final", 14:15 IST 06-Dec-2026, on mock-up v2 https://claude.ai/artifact/NJhiayKGWox6Q3VQiD1f6i; built in the Scan App
# chat, session 633). HIS PAGE ONLY -- no staff screen, no desk screen changes:
#   * a dealer slip waiting (on the desk in Procedure room, no lines saved) opens IN PLACE under its month: the lines as the desk reads them
#     (panel(), the owner's), the product from his list, brand, quantity, unit, place -- and a RATE box on every line; two spare lines for
#     what the reader missed. "Save this slip" = the desk's own save_lines() (owner) + his typed rates (set_rates); a blank rate is left
#     for the month bill.
#   * every counted line of a month carries its rate in a box ("type rate"); "Save the rates" = set_rates (a blank goes back to the rate
#     read from the paper). The old rates form (folded, by month) stays as it was.
#   * the data step (--s1133-data, once, guarded by proc.s1133_rolls): Stockinette is bought in 10 m ROLLS -- the product says so, its unit
#     becomes "roll", its lines kept in metres become rolls (a per-metre rate under Rs 100 is x10, its quantity /10; a roll's rate keeps
#     its quantity), its shelf counts and used quantities /10, its reorder level /10 (10 or more); the reader's spellings "glostar" /
#     "glaster" are added to each Fibrecast size. Everything it changes is printed; nothing is deleted.
K_S1133 = "S1133"
S1133_DONE_KEY = "proc.s1133_rolls"
S1133_METRE = ("metre", "metres", "meter", "meters", "m", "mt", "mtr", "mtrs", "")


def _s1133_panels(db, wp):
    """S1133: each waiting dealer slip with its lines as the desk reads them (the owner's panel) and the rate the reader saw on each."""
    out = []
    for p in wp:
        p = dict(p)
        p["panel"] = None
        try:
            b = db.execute("SELECT * FROM bills WHERE id=?", (p["id"],)).fetchone()
            if b is not None:
                rd = _reading_of(db, b)
                pn = panel(db, b, rd, owner=True)
                rl = read_lines(db, b, rd)
                for l in pn["lines"]:
                    k = l["no"]
                    r = rl[k - 1] if (not l.get("hand") and 0 < k <= len(rl)) else None
                    l["rate"] = _plain(r["rate"]) if (r and r.get("rate") is not None) else ""
                top = max([l["no"] for l in pn["lines"]] + [0])
                pn["extra"] = [top + 1, top + 2]
                pn["nread"] = len([l for l in pn["lines"] if l["name"] and not l.get("hand")])
                p["panel"] = pn
        except Exception as ex:                                      # noqa: BLE001
            print("procroom S1133 panel %s: %s" % (p.get("id"), ex), file=sys.stderr)
        out.append(p)
    return out


def _s1133_anchor(back):
    return ("#m" + back[3:]) if back.startswith("ym=") else "#s831fy"


def _s1133_paper_post():
    """His Save of one waiting dealer slip, on his page: the desk's save_lines (owner) and his typed rates, one transaction."""
    db = AR.get_db()
    back = _back()
    at = _s1133_anchor(back)
    f = request.form
    bid = str(f.get("bid") or "").strip()
    b = db.execute("SELECT * FROM bills WHERE id=?", (int(bid) if bid.isdigit() else 0,)).fetchone()
    if b is None:
        flash("That dealer slip is not on the desk. Nothing was saved.")
        return _go(back, at)
    ok, why = paper_counts(db, b)
    if not ok:
        flash("%s: nothing was saved — %s." % (_stamp(b), why))
        return _go(back, at)
    lines, rates = [], {}
    for no in range(1, 201):
        pre = "l%d_" % no
        if pre + "item" not in f:
            continue
        sel = str(f.get(pre + "item") or "").strip()
        rt = str(f.get(pre + "rate") or "").strip()
        if rt:
            rn = _num(rt)
            if rn is None or rn < 0:
                flash("%s line %d: the rate “%s” is not a number. Nothing was saved." % (_stamp(b), no, rt[:20]))
                return _go(back, "#w%d" % b["id"])
            if sel:
                rates[no] = rn
        lines.append({"no": no, "item": sel, "name": f.get(pre + "name") or "", "brand": f.get(pre + "brand") or "",
                      "qty": f.get(pre + "qty"), "unit": f.get(pre + "unit") or "", "place": f.get(pre + "place") or "proc"})
    if not any(l["item"] for l in lines):
        flash("%s: choose a product on at least one line. Nothing was saved." % _stamp(b))
        return _go(back, "#w%d" % b["id"])
    try:
        words = save_lines(db, b, lines, owner=True)
        got = {l["id"]: rates[l["line_no"]] for l in saved_lines(db, b) if l["line_no"] in rates}
        n = set_rates(db, got) if got else 0
        _audit(db, "proc_s1133_paper", {"bill": b["id"], "lines": len([l for l in lines if l["item"]]), "rates": n})
        db.commit()
    except ValueError as e:
        db.rollback()
        flash("%s: %s Nothing was saved." % (_stamp(b), e))
        return _go(back, "#w%d" % b["id"])
    msg = " ".join(words) or ("%s: unchanged." % _stamp(b))
    if n:
        msg += " Your rate%s saved on %d line%s." % ("" if n == 1 else "s", n, "" if n == 1 else "s")
    flash(msg)
    return _go(back, at)


def _s1133_rates_post():
    """His rates on a month's counted lines. A box left as the paper's own rate changes nothing; a blank goes back to the paper's rate."""
    db = AR.get_db()
    back = _back()
    at = _s1133_anchor(back)
    got, bad = {}, []
    for k, v in request.form.items():
        if not (k.startswith("r") and k[1:].isdigit()):
            continue
        s = str(v).strip()
        x = _num(s) if s else None
        if s and (x is None or x < 0):
            bad.append(s)
            continue
        r = db.execute("SELECT rate, rate_read FROM proc_line WHERE id=? AND voided_at=''", (int(k[1:]),)).fetchone()
        if r is None:
            continue
        if r["rate"] is None and x is not None and r["rate_read"] is not None and round(x, 4) == round(r["rate_read"], 4):
            continue                                                 # the paper's own rate shown in the box, untouched
        got[int(k[1:])] = x
    if bad:
        flash("The rate “%s” is not a number. Nothing was saved." % bad[0][:20])
        return _go(back, at)
    n = set_rates(db, got)
    db.commit()
    flash(("Rates saved (%d line%s)." % (n, "" if n == 1 else "s")) if n else "No rate changed.")
    return _go(back, at)


def s1133_rolls(db_path, out=print):
    """The installer's data step, ONCE (proc.s1133_rolls): Stockinette in 10 m rolls; the reader's Gloster spellings. One transaction."""
    con = sqlite3.connect(db_path, timeout=30)
    con.row_factory = sqlite3.Row
    con.isolation_level = None
    try:
        ensure(con)
        con.execute("BEGIN IMMEDIATE")
        if _setting(con, S1133_DONE_KEY, None) is not None:
            out("S1133 data: already done (%s is set) -- nothing written" % S1133_DONE_KEY)
            con.execute("ROLLBACK")
            return 0
        n = {"spellings": 0, "products": 0, "lines": 0, "counts": 0, "used": 0}
        for it in con.execute("SELECT * FROM proc_item WHERE lower(name) LIKE 'fibrecast%' ORDER BY id").fetchall():
            m = re.search(r'(\d+)\s*"', it["name"])
            if not m:
                continue
            al = _split(it["aliases"])
            have = {norm(a) for a in al}
            add = [a for a in ("glostar %s" % m.group(1), "glaster %s" % m.group(1)) if norm(a) not in have]
            if add:
                con.execute("UPDATE proc_item SET aliases=? WHERE id=?", (", ".join(al + add), it["id"]))
                n["spellings"] += len(add)
                out("S1133 data: %s -- other spellings + %s" % (it["name"], ", ".join(add)))
        for it in con.execute("SELECT * FROM proc_item WHERE lower(name) LIKE 'stockinet%' ORDER BY id").fetchall():
            if (it["unit"] or "").strip().lower() not in S1133_METRE:
                out("S1133 data: %s is already counted in %s -- left as it is" % (it["name"], it["unit"]))
                continue
            name = it["name"] if "10 m" in it["name"].lower() else (it["name"] + " (10 m roll)")
            reo = it["reorder"]
            reo2 = (reo / 10.0) if (reo is not None and reo >= 10) else reo
            con.execute("UPDATE proc_item SET name=?, unit='roll', reorder=? WHERE id=?", (name, reo2, it["id"]))
            n["products"] += 1
            out("S1133 data: product %s -> %s, unit %s -> roll%s" % (it["name"], name, it["unit"] or "-",
                                                                     (", reorder %s -> %s" % (_plain(reo), _plain(reo2))) if reo != reo2 else ""))
            for l in con.execute("SELECT * FROM proc_line WHERE item_id=? AND voided_at='' ORDER BY id", (it["id"],)).fetchall():
                if (l["unit"] or "").strip().lower() not in S1133_METRE:
                    continue
                eff = l["rate"] if l["rate"] is not None else l["rate_read"]
                q, r, rr = l["qty"], l["rate"], l["rate_read"]
                if eff is not None and eff < 100 and q:                          # a rate per metre: the line was in metres
                    q, r, rr = q / 10.0, (r * 10 if r is not None else None), (rr * 10 if rr is not None else None)
                elif eff is None and q and q >= 10 and q % 10 == 0:              # no rate, a whole number of 10 m: metres
                    q = q / 10.0
                con.execute("UPDATE proc_line SET qty=?, rate=?, rate_read=?, unit='roll' WHERE id=?", (q, r, rr, l["id"]))
                n["lines"] += 1
                out("S1133 data: line %d (paper %s, slip %s): %s %s at %s -> %s roll at %s" % (
                    l["id"], l["bill_id"] or "-", l["slip_id"] or "-", _plain(l["qty"]), l["unit"] or "-", _plain(eff) or "no rate",
                    _plain(q), _plain(r if r is not None else rr) or "no rate"))
            for c in con.execute("SELECT * FROM proc_count WHERE item_id=? AND voided_at='' ORDER BY id", (it["id"],)).fetchall():
                con.execute("UPDATE proc_count SET qty=? WHERE id=?", (c["qty"] / 10.0, c["id"]))
                n["counts"] += 1
                out("S1133 data: shelf count %s of %s: %s metre -> %s roll" % (c["day"], name, _plain(c["qty"]), _plain(c["qty"] / 10.0)))
            for u in con.execute("SELECT * FROM proc_use WHERE item_id=? AND voided_at='' ORDER BY id", (it["id"],)).fetchall():
                if (u["unit"] or "").strip().lower() not in S1133_METRE or u["qty"] is None:
                    continue
                con.execute("UPDATE proc_use SET qty=?, unit='roll' WHERE id=?", (u["qty"] / 10.0, u["id"]))
                n["used"] += 1
        con.execute("INSERT OR REPLACE INTO settings(key, value) VALUES(?,?)", (S1133_DONE_KEY, json.dumps(n) + " " + _now()))
        try:
            con.execute("INSERT INTO desk_audit(at, who, action, detail) VALUES(?,?,?,?)",
                        (_now(), "installer S1133", "procroom_s1133_rolls", json.dumps(n)))
        except sqlite3.Error:
            pass
        con.execute("COMMIT")
        out("S1133 data: done -- spellings +%(spellings)d . products %(products)d . lines %(lines)d . shelf counts %(counts)d . used %(used)d" % n)
        return 0
    except Exception:
        if con.in_transaction:
            con.execute("ROLLBACK")
        raise
    finally:
        con.close()


def _s1133_mount(app, ar):
    app.add_url_rule("/procroom/s1133/paper", "s1133_paper", ar.owner_required(_s1133_paper_post), methods=["POST"])
    app.add_url_rule("/procroom/s1133/rates", "s1133_rates", ar.owner_required(_s1133_rates_post), methods=["POST"])



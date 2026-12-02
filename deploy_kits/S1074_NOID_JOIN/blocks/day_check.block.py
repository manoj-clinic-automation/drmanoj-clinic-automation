

# ================================================================ S1074_NOID_JOIN (the parent's S598, 02-Dec-2026). THE OWNER, 10:45 IST: "when the
# unexplained amount is the same day, same head and same amount as a parchi with no ID, the day check joins them by itself".
# 01-Dec: parchi 1637 (X-ray, no clinic ID, Rs 400) was shown twice -- 'Parchi 1637 has no clinic ID -- match it by hand' and
# 'Rs 400 X-ray -- in the register, not in Docterz ... whose was it?' with seven Docterz patients who were not it. Now, when the
# day's one 'whose was it?' card and EXACTLY ONE no-ID parchi of the day agree -- the same head, the parchi's whole money = the
# card's amount, the parchi not cancelled -- both cards go and one note stays: 'Rs 400 X-ray -- parchi 1637 (no clinic ID:
# <name>), kept outside Docterz'; the day's sum counts it as a slip not in Docterz (top.nid), so the day reads matched. Two
# parchis that could be it, or none: the cards stay exactly as before. Read-only; nothing written. Any fault: as before.
S1074 = "S1074.1"
_s1074_check_before = check_day


def _s1074_live_cancel(con, slip_id):
    try:
        return con.execute("SELECT 1 FROM slip_adjust WHERE slip_id=? AND kind='cancel' AND state NOT IN ('rejected','replaced') LIMIT 1",
                           (slip_id,)).fetchone() is not None
    except Exception:                                    # noqa: BLE001
        return True                                      # unknown: never joined


def s1074_money(con, s, sec, d):
    """The no-ID parchi's whole money when ALL of it is in the head sec, else None."""
    if s["series"] == "opd":
        if sec != "consult":
            return None
        try:
            if con.execute("SELECT 1 FROM slip_adjust WHERE slip_id=? AND state NOT IN ('rejected','replaced') LIMIT 1",
                           (s["id"],)).fetchone() is not None:
                return None                              # a chhoot / refund on it: not read here
            return int(_SL().usual_fee(con, d) or 0) or None
        except Exception:                                # noqa: BLE001
            return None
    its = [dict(r) for r in con.execute("SELECT kind FROM slip_item WHERE slip_id=?", (s["id"],))]
    if not its or any((it["kind"] if it["kind"] in ("xray", "proc") else "?") != sec for it in its):
        return None
    lines = _s962_items(con, s["id"])
    if len(lines) != len(its):
        return None
    return sum(p for _k, p, _w in lines) or None


def check_day(con, d):                                   # noqa: F811 -- S1074
    out = _s1074_check_before(con, d)
    try:
        if out.get("state") != "checked":
            return out
        cards = out.get("cards") or []
        nf = [c for c in cards if c.get("kind") == "notfound" and str(c.get("key") or "").startswith("nf:")]
        if len(nf) != 1:
            return out
        c = nf[0]
        sec, amt = c.get("section"), int(c.get("amount") or 0)
        if sec not in SEC_EN or amt <= 0:
            return out
        hits = []
        for h in cards:
            k = str(h.get("key") or "")
            if h.get("kind") != "hand" or not k.startswith("noid:"):
                continue
            try:
                sid = int(k.split(":", 1)[1])
            except ValueError:
                continue
            r = con.execute("SELECT * FROM slip WHERE id=?", (sid,)).fetchone()
            if r is None:
                continue
            s = dict(r)
            if s.get("day") != d or s.get("state") != "ok" or str(s.get("clinic_id") or "").strip() or _s1074_live_cancel(con, sid):
                continue
            pm = str(s.get("paid_mode") or "").strip().lower()
            if pm and c.get("tender") and pm != c.get("tender"):
                continue                                 # a parchi paid by UPI never answers a cash gap (cold review)
            if s1074_money(con, s, sec, d) == amt:
                hits.append((s, h))
        if len(hits) != 1:
            return out
        s, h = hits[0]
        nm = (s.get("no_id_name") or s.get("name_seen") or "").strip() or "—"
        out["cards"] = [x for x in cards if x is not c and x is not h]
        tp = out.get("top") or {}
        tp["nid"] = int(tp.get("nid") or 0) + amt
        tp["left"] = int(tp.get("left") or 0) - amt
        back_n, back_p = out["counts"].get("back_n", 0), out["counts"].get("back_p", 0)
        out["counts"] = _counts(out["cards"])
        out["counts"]["back_n"], out["counts"]["back_p"] = back_n, back_p
        dcs = [x for x in out["cards"] if x["who"] == "docterz"]   # the re-export / not-fixed words from the cards left (cold review MUST)
        _rx = ("added", "changed") if out.get("rev") else ("added", "changed", "found")
        out["reexport"] = bool(dcs) and all(x["tick"] for x in dcs) and any(x["tick"]["act"] in _rx for x in dcs)
        out["notright"] = sum(1 for x in dcs if x["tick"] and x["tick"]["act"] == "notright")
        out["not_fixed"] = sum(1 for x in out["cards"] if x.get("not_fixed"))
        out["notes"].insert(0, ("%s %s — parchi %s (no clinic ID: %s), kept outside Docterz. The register's money is this parchi's."
                                % (rs(amt), SEC_EN[sec], s["slip_no"], nm),
                                "%s %s — parchi %s (clinic ID nahi: %s), Docterz ke bahar. Register ka paisa isi parchi ka hai."
                                % (rs(amt), SEC_HI[sec], s["slip_no"], nm)))
        out["s1074"] = dict(slip=s["slip_no"], slip_id=s["id"], amount=amt, section=sec)
        return out
    except Exception:                                    # noqa: BLE001 -- S1074: any fault, the day as before
        return _s1074_check_before(con, d)

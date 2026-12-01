

# ---- S1053_RETURN_BOX (01-Dec-2026, Sanjeevni session 589; purchase returns part 3, his "ok" 20:08 IST on board 6) ----------------------
#  A shortfall the return box explains is never a loss. On the desk's own rows (box 1 · short in a fresh count; the allowance group),
#  before S975 draws its bands from them: the units of every return line set aside BEFORE the count the row stands on (its moment, pat) are
#  in the box. All of the short in the box -> no Write off, no Pursue, a green "in the return box -- not a loss" and the path says why;
#  part of it -> the row's short is the rest only (the Write off writes that), the box named. The write door builds the desk afresh through
#  this same function, so it acts only on what the screen shows. Switch: preturn.box = 0 (exactly as before).
KIT_S1053 = "S1053_RETURN_BOX"
_desk_inner_s1053 = _desk_before_s975


def _s1053_apply(con, v):
    import purchase_return as _PR1053                                # noqa: PLC0415 -- beside this file
    B = _PR1053.box_by(con, norm)
    if not B:
        return 0
    full = 0
    for name in ("box1", "allow"):
        for r in v.get(name) or []:
            ls = B.get(norm(r.get("item") or ""))
            short = int(r.get("short") or 0)
            if not ls or short <= 0:
                continue
            pack = int(r.get("pack") or 1) or 1
            cnt = str(r.get("pat") or "").replace(" ", "T")[:19]
            before = [ln for ln in ls if cnt and ln["at"] <= cnt]
            u = sum(_PR1053.box_units(ln, pack) for ln in before)
            if u <= 0:
                continue
            words = _PR1053.box_words(before)
            r["s1053"] = dict(box=u, short_was=short, words=words)
            if u >= short:
                full += 1 if name == "box1" else 0
                r["acts"] = []
                if name == "allow":
                    r["wo_ok"] = False
                r["tags"] = [["grn", "in the return box — not a loss"]] + [t for t in (r.get("tags") or []) if t and t[0] != "red"]
                r["path"] = list(r.get("path") or []) + [["ok", "All %s are in the return box: %s. Not a loss — nothing to write off. This row "
                                                               "leaves by itself when Amir enters the purchase return in Marg." % (st(short, pack), words)]]
            else:
                rest = short - u
                r["short"], r["short_t"] = rest, st(rest, pack)
                r["tags"] = [["grn", "%s in the return box" % st(u, pack)]] + list(r.get("tags") or [])
                r["path"] = list(r.get("path") or []) + [["now", "%s of the %s are in the return box (%s); %s still short — a Write off acts on that "
                                                                "%s only." % (st(u, pack), st(short, pack), words, st(rest, pack), st(rest, pack))]]
    if full and isinstance(v.get("totals"), dict) and isinstance(v["totals"].get("short"), int):
        v["totals"]["short"] = max(0, v["totals"]["short"] - full)
    return full


def _desk_before_s975(con, day=None):                                # noqa: F811 -- S1053: the inner desk, the return box applied
    v = _desk_inner_s1053(con, day)
    if not v.get("ok"):
        return v
    try:
        _s1053_apply(con, v)
    except Exception as e:                                           # noqa: BLE001 -- the desk as before
        print("stock_check: S1053 return box skipped: %s" % str(e)[:200], file=sys.stderr)
    return v
# ---- S1053 end --------------------------------------------------------------------------------------------------------------------------

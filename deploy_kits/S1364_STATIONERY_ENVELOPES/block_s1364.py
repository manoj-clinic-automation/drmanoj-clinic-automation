

# ============================================================================================== S1364_STATIONERY_ENVELOPES
# S1364 (Scan App S711, 15-Dec-2026). The owner's words 11:50-12:00 IST and his 'Build' 12:07 on the X-ray mock-up v5
# (canvas GdvJuByneS8KAXPteykjVG): "small x-rays are done more"; "one envelope per patient, all films go in one envelope, if both
# size films used for a patient then 1 large is used"; "envelopes get printed 250 at a time". Re-bound here as every block above:
#  1 THE X-RAY RECORDS' USE: one envelope per X-ray slip (one patient's visit) -- LARGE when any of its studies takes an 11x14
#    film, else SMALL when every study is 8x10, else '' (a study whose size is not set). (Was: one per study.)
#  2 THE TWO X-RAY ENVELOPES are used by the X-ray records, not by the drop between two shelf counts: 'Used a month' = the last
#    30 days of X-ray slips; the stock now = the last count + prints - the X-rays since it; under a month left = low.
#  3 THE ORDER: a low X-ray envelope is ticked on the demand order with 250 (printed 250 at a time).
#  4 READ-ONLY DOOR /stationery/api/envelopes (owner, manager): each size's left, used in 30 days, days left, low -- for the X-ray
#    page's film cards (the finance app reads it in his browser). His console door adds a line when a size is low.
#  5 THE SWITCH of S1365 (automatic X-ray film orders, made in the finance app) on his Switches card: xray.auto_order, OFF.
S1364 = "S1364"
VERSION = "S1364"                                                     # noqa: F811
ENV_PRINT_S1364 = 250                                                 # printed 250 at a time (his word 12:00)
ENV_DAYS_S1364 = 30                                                   # under a month left = low


def s1214_xrays(after, upto=None):                                    # noqa: F811  (S1364: re-bound -- one envelope per patient)
    """{'11x14': n, '8x10': n, '': n} -- X-ray SLIPS in use (state ok) after the day `after` (up to `upto`, inclusive): one envelope
    per slip -- large when any of its studies takes an 11x14 film, else small when every study is 8x10, else '' (size not set)."""
    out = {"11x14": 0, "8x10": 0, "": 0}
    c = _s1214_fin()
    if c is None:
        return None
    try:
        sizes = {}
        for sid, sz in c.execute("SELECT service_id, size FROM xf_study"):
            sizes.setdefault(sid, set()).add((sz or "").strip())
        q = ("SELECT i.slip_id, i.service_id FROM slip_item i JOIN slip s ON s.id=i.slip_id WHERE i.kind='xray' AND s.state='ok' AND s.day>?" +
             (" AND s.day<=?" if upto else ""))
        per = {}
        for slip_id, sid in c.execute(q, (after, upto) if upto else (after,)):
            per.setdefault(slip_id, []).append(sizes.get(sid, set()))
        for zs in per.values():
            if any("11x14" in z for z in zs):
                out["11x14"] += 1
            elif zs and all("8x10" in z for z in zs):
                out["8x10"] += 1
            else:
                out[""] += 1
    except sqlite3.Error:
        return None
    finally:
        c.close()
    return out


def _s1364_src(db):
    return {r["item_id"]: r["src"] for r in _s1214_rows(db, "SELECT item_id, src FROM stk_meta") if r["src"] in ENV_SRC_S1214}


_s1364_model_old = s1214_model


def s1214_model(db):                                                  # noqa: F811  (S1364: re-bound -- the X-ray envelopes by the X-ray records)
    m = _s1364_model_old(db)
    try:
        src = _s1364_src(db)
        if not src:
            return m
        since = (_today() - datetime.timedelta(days=ENV_DAYS_S1364)).isoformat()
        x30 = s1214_xrays(since)
        for r in m.get("cnt") or []:
            s = src.get(r["id"])
            if not s:
                continue
            size, word = ENV_SRC_S1214[s]
            left = r["exp"]["val"] if (r.get("exp") and r["exp"].get("val") is not None) else r.get("now")
            per30 = x30[size] if x30 is not None else None
            r["s1364"] = {"size": size, "word": word, "left": left, "per30": per30,
                          "days": (left / (per30 / float(ENV_DAYS_S1364))) if (left is not None and per30) else None}
            if per30 is not None:
                r["used"] = per30                                    # 'used a month' = the X-ray records' last 30 days
            if left is not None:
                r["now"] = left
                r["is_low"] = bool((r["s1364"]["days"] is not None and r["s1364"]["days"] < ENV_DAYS_S1364) or left <= 0
                                   or (r.get("low") is not None and left <= r["low"]))
    except Exception as ex:                                          # noqa: BLE001 -- the page as before
        print("stationery S1364 envelopes: %s" % ex, file=sys.stderr)
    return m


_s1364_order_rows_old = s1215_order_rows


def s1215_order_rows(db):                                             # noqa: F811  (S1364: re-bound -- envelopes 250 at a time)
    rows = _s1364_order_rows_old(db)
    try:
        src = _s1364_src(db)
        for r in rows:
            if r["id"] in src:
                r["sug"] = str(ENV_PRINT_S1364) if r["is_low"] else ""
    except Exception as ex:                                          # noqa: BLE001
        print("stationery S1364 order: %s" % ex, file=sys.stderr)
    return rows


def s1364_envelopes(db):
    """{'small': {...}, 'large': {...}} -- each X-ray envelope's left, used in 30 days, days left, low, name."""
    out = {}
    m = s1214_model(db)
    for r in m.get("cnt") or []:
        e = r.get("s1364")
        if not e:
            continue
        out[e["word"]] = {"name": r["name"], "left": e["left"], "per30": e["per30"], "days": (int(e["days"]) if e["days"] is not None else None),
                          "low": bool(r.get("is_low")), "print": ENV_PRINT_S1364}
    return out


def s1364_envelopes_door():
    from flask import jsonify as _j
    db = AR.get_db()
    if _role() not in ("owner", "manager"):
        abort(403)
    try:
        return _j(ok=True, envelopes=s1364_envelopes(db), url=url_for("s568_stock"))
    except Exception as ex:                                          # noqa: BLE001
        return _j(ok=False, error=repr(ex)[:160])


_s1364_console_old = s1357_console_lines


def s1357_console_lines(db):                                          # noqa: F811  (S1364: re-bound -- a low X-ray envelope)
    out = _s1364_console_old(db)
    try:
        for word, e in sorted(s1364_envelopes(db).items()):
            if e["low"]:
                out.append({"level": "flag", "url": url_for("stationery_order") if "stationery_order" in AR.app.view_functions else url_for("s568_stock"),
                            "text": "X-ray envelopes %s: %s left%s — %d to print on the stationery order" % (
                                word, _s1214_n(e["left"]) if e["left"] is not None else "?",
                                (", about %d days" % e["days"]) if e["days"] is not None else "", ENV_PRINT_S1364)})
    except Exception as ex:                                          # noqa: BLE001
        print("stationery S1364 console: %s" % ex, file=sys.stderr)
    return out


def _s1364_reg():
    """S1365's switch lives here, on his one Switches card (the X-ray film orders are made in the finance app, which reads it)."""
    try:
        sw = sys.modules.get("switches")
        if sw is not None and hasattr(sw, "register"):
            sw.register("xray.auto_order", "Automatic X-ray film orders", "Stock & procedure room",
                        "Film orders made and sent by themselves (1 box per size, when under 10 days are left), Awdhesh told, reminders to you and Shavez.", "off")
    except Exception:                                                # noqa: BLE001
        pass


_s1364_init_old = init


def init(ar):                                                         # noqa: F811  (S1364: re-bound -- the whole mount, then the envelopes door)
    v = _s1364_init_old(ar)
    try:
        ar.app.add_url_rule("/stationery/api/envelopes", "s1364_envelopes", ar.checker_required(s1364_envelopes_door))
    except Exception as ex:                                          # noqa: BLE001
        print("stationery S1364: the envelopes door is not mounted -- %s" % ex, file=sys.stderr)
    _s1364_reg()
    return v

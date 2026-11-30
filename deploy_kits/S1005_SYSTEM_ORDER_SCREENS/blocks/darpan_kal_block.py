


# ---- S1005_SYSTEM_ORDER_SCREENS (29-Nov-2026, Sanjeevni session 564; K-B2 of S558_KB_DESIGN, D1150) ---------------------------------------
#  On the D1053 one list (order.source = marg_sheet, order.d1053 = 1) the tab's payload also carries `sysorder` -- the system's own medicine
#  order of the day, from order_today.payload (Darpan's view: no 'why', Hindi words). Below the Marg sheet's list Darpan sees it, changes it
#  (− / + · ✕ · tick a "ज़रूरी नहीं" line in · add a medicine) and makes it final -- a SHADOW final until the switch (order_today).
#  POST /finance/darpan/kal/api/order/sys {do: qty | remove | tick | add | final, ...}: staff only (the owner works on his own page);
#  answers with the tab's payload. Any fault: the tab exactly as before this kit (no `sysorder`).
_s1005_payload_before = _s485_payload


def _s485_payload(con, who):                                 # noqa: F811 -- S1005
    out = _s1005_payload_before(con, who)
    try:
        if out.get("d1053"):
            import order_today                                # noqa: PLC0415 -- beside this file
            if order_today.on(con):
                out = dict(out, sysorder=order_today.payload(con, "darpan", ""))
    except Exception as e:                                   # noqa: BLE001 -- the tab as before
        print("S1005 sysorder payload failed: %r" % (e,), file=sys.stderr)
    return out


@bp.route("/finance/darpan/kal/api/order/sys", methods=["POST"])
def api_s1005_sys():
    u, con, who, err = _auth()
    if err:
        return err
    if who[0] != "staff":
        return jsonify(ok=False, error="not_permitted", message="The owner works the list on his Purchase orders page."), 403
    b = request.get_json(silent=True) or {}
    try:
        import order_today                                    # noqa: PLC0415
        body, code = order_today.act(con, "darpan", str(u.get("user") or "").strip().lower(), b)
    except Exception as e:                                   # noqa: BLE001
        print("S1005 sys door failed: %r" % (e,), file=sys.stderr)
        try:
            con.rollback()
        except Exception:                                    # noqa: BLE001
            pass
        return jsonify(ok=False, error="unavailable", message="अभी नहीं हुआ — थोड़ी देर में फिर"), 503
    if code != 200:
        return jsonify(**body), code
    return jsonify(**dict(_s485_payload(con, who), sys_done=body))
# ---- S1005 end --------------------------------------------------------------------------------------------------------------------------

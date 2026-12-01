# ================================================================ S1036 (S584, 01-Dec-2026; S582's review note): the evening message counts TODAY's due
# X-rays; Report baaki lists every X-ray still waiting since the cut-off (S1035). When the two differ, the staff message names
# Report baaki's total too, so the figures never look wrong to each other. A fault: the message as before.
_s1036_build_before = build


def build(mode):                                         # noqa: F811 -- S1036
    texts, cnt = _s1036_build_before(mode)
    try:
        if mode != "evening" or "staff" not in texts:
            return texts, cnt
        import slip_log as _sl                           # noqa: PLC0415
        for _f in ("_schema_done", "_emr_done", "_blood_done", "_pend_done", "_noid_done"):
            if hasattr(_sl, _f):
                setattr(_sl, _f, True)                   # cold review: the app made the tables; this connection is read-only
        con = _con()
        try:
            total = len(_sl.xray_pending(con))
        finally:
            con.close()
        left = int(cnt.get("x_due", 0)) - int(cnt.get("x_in", 0))
        cnt["report_baaki"] = total
        if total != left:
            title, body = texts["staff"]
            texts["staff"] = (title, body + " Report baaki mein kul %d X-ray." % total)
    except Exception:                                    # noqa: BLE001
        pass
    return texts, cnt



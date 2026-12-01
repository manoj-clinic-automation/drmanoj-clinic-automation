

# ================================================================ S1036 (S584, 01-Dec-2026; S582's review note): Report baaki's X-ray tab worked the X-ray
# match out twice per page (xray_pending, then the S1029 safety net). Within ONE request, and while this connection has written
# nothing since, the split is worked out once. Outside a request (cron), or any fault: worked out each time, as before.
_s1036_split_before = _s1029_split


def _s1029_split(con):                                   # noqa: F811 -- S1036
    try:
        from flask import g, has_request_context         # noqa: PLC0415
        if not has_request_context():
            return _s1036_split_before(con)
        memo = getattr(g, "_s1036_split", None)
        if memo and memo[0] is con and memo[1] == con.total_changes:
            return memo[2]
        out = _s1036_split_before(con)
        g._s1036_split = (con, con.total_changes, out)
        return out
    except Exception:                                    # noqa: BLE001
        return _s1036_split_before(con)

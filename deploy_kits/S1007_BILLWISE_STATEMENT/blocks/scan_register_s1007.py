

# ---- S1007_BILLWISE_STATEMENT (30-Nov-2026, Sanjeevni session 564) -------------------------------------------------------------------------
#  The owner's step view opens with STEP 1 -- our entries vs the paper bills (the staff paper check, purchase_statement.owner_card), above
#  the rows. Fail-soft: any error, the page as before.
_check_body_before_s1007 = check_body


def check_body(con, month, prefix, months, r=None):          # noqa: F811 -- S1007
    h = _check_body_before_s1007(con, month, prefix, months, r)
    try:
        import purchase_statement as _bws1007                  # noqa: PLC0415
        card = _bws1007.owner_card(con, month)
        if card:
            i = h.find('<details class="row')
            if i < 0:
                i = h.find('<details id="s857r1"')
            h = (h[:i] + card + h[i:]) if i >= 0 else (card + h)
    except Exception as e:                                    # noqa: BLE001 -- the page as before
        import sys as _sys                                    # noqa: PLC0415
        print("scan_register S1007: %r" % (e,), file=_sys.stderr)
    return h
# ---- S1007 end ---------------------------------------------------------------------------------------------------------------------------

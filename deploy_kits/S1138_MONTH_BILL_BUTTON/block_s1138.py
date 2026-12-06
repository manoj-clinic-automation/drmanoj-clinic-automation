# ============================================================================================== S1138_MONTH_BILL_BUTTON
# S1138 (his 15:40-15:42 IST 06-Dec-2026, after S1137: "can't find where to see ... your month bill, and save it"; "fix with the kit";
# built in the Scan App chat, session 635). HIS MONTH END ONLY: at the top of the month page, for each photo of the month a clear
# "Check and save this month's bill" button while it is not saved (read slip by slip and not saved for this reading; or, read the old
# way, not checked), and "Open the month bill · saved ✓" once saved. On the photo's own screen the totals line follows his Save
# ("Saved total ... ✓"); before it, "Read from the photo ... · slips total ...". Nothing else changes.
K_S1138 = "S1138"
_s1138_month_view_before = month_view


def _s1138_month_view(db, ym):
    """month_view, with v['tocheck']: each read photo of the month -- its id, name, and whether he has saved it."""
    v = _s1138_month_view_before(db, ym)
    out = []
    for p in photo_rows(db, ym):
        if p["read_state"] not in ("read", "failed"):
            continue
        saved = _s1137_saved(db, p) if _s1137_slips(p) else bool(p["checked_at"])
        out.append({"id": p["id"], "name": p["orig_name"], "saved": saved})
    return dict(v, tocheck=out)


month_view = _s1138_month_view





# ====================================================================================================== S1143_RENEWALS_VEHICLES_LINK
# His word 18:45 IST 06-Dec-2026: from his portal he goes Scan app -> Renewals -> the vehicles. The Renewals list now opens with one
# "Vehicles ›" link (the owner only: the vehicles' papers are his) to the Vehicles page (rm.py, S1120). Nothing else of the page moves;
# with R&M absent the link is simply not drawn.
K_VLINK = "S1143"
_s1143_top_was = section_top


def section_top(show_all=False):                                       # noqa: F811 -- S1143: the Vehicles link above the list
    h = _s1143_top_was(show_all)
    try:
        if _role() != "owner":
            return h
        href = AR.url_for("s1120_vehicles")
    except Exception:                                                # noqa: BLE001
        return h
    return ('<p id=s1143v style="margin:0 0 12px"><a class="btn small" href="%s" style="font-weight:600">Vehicles ›</a> '
            '<span class=muted>each car and two-wheeler: its papers, battery, fuel</span></p>' % esc(href)) + h

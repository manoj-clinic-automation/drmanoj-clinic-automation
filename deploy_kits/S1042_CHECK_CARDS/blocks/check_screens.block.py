

# ================================================================ S1042 (S588, 01-Dec-2026; his 13:10 + 13:22 IST, his OK 13:29): "AUR SAWAAL" NEWEST FIRST, ONE
# COUNT, AND EVERY CARD SAYS WHO AND WHAT.
#  * The questions under "Aur sawaal" are listed newest first (his rule: every one of these pages newest first) -- a red item (a stuck
#    filing, a list fault) stays on top. The bar's "Kholo" (go=first) therefore opens at the newest question.
#  * The badge at the top counts what the page holds: the photos and reports above AND the questions below, so it agrees with the red
#    bar ("18 kaam baaki", not "0 baaki").
#  * Each X-ray-missing and lab-ID card is filled by records.s1042_detail (mobile, parchi, studies, the photos found, the likely
#    patients). Any fault here: the page exactly as before.
S1042_BADGE_FROM = "$('left').textContent=(B.lab?IT.length:nX())+' baaki';"
S1042_BADGE_TO = "$('left').textContent=((B.lab?IT.length:nX())+(B.others||0))+' baaki';"
if STAFF_PAGE.count(S1042_BADGE_FROM) == 1:
    STAFF_PAGE = STAFF_PAGE.replace(S1042_BADGE_FROM, S1042_BADGE_TO)

S1042_TOP_KINDS = ("check_error", "xray_stuck")


def _s1042_order(others):
    """Red first (as they came), then newest first: day, then key, both descending -- one stable order."""
    top = [i for i in others if i.get("kind") in S1042_TOP_KINDS]
    rest = [i for i in others if i.get("kind") not in S1042_TOP_KINDS]
    return top + sorted(rest, key=lambda i: (str(i.get("day") or ""), str(i.get("key") or "")), reverse=True)


_s1042_staff_page_before = staff_page


def staff_page(con, u, others, ok=""):                   # noqa: F811 -- S1042
    try:
        ordered = _s1042_order(list(others))
        cache, filled, first = {}, [], True
        for i in ordered:
            j = i
            if i.get("kind") in ("xray_missing", "lab_id") and R is not None and hasattr(R, "s1042_detail"):
                try:
                    d = R.s1042_detail(con, i, u, cache)
                except Exception:                        # noqa: BLE001 -- this card as before
                    d = None
                if d:
                    j = dict(i, s1042=d, s1042_first=first)
                    first = False
            filled.append(j)
        return _s1042_staff_page_before(con, u, filled, ok)
    except Exception:                                    # noqa: BLE001 -- the page as before
        return _s1042_staff_page_before(con, u, others, ok)

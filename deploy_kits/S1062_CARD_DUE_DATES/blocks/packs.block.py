

# =====================================================================================================================
# S1062_CARD_DUE_DATES (02-Dec-2026, the parent's session 598; the owner at 09:22 IST: "what's the expected date for each
# credit card statement, it should be there on the packs page to avoid confusion"). Every card row on /finance/packs says
# when its statement is dated and by when it usually reaches the page; a month whose statement has not come says the
# expected dates and, once past them, how many days late. LEARNED from the card's own statements on the shelf, never typed:
#   the day   -- the day of the month most of its statements are dated (a tie: the newest statement's day);
#   the lag   -- the middle of the days from a statement's date to the day the shelf first held it, counting only files
#                that came within S1062_LAG_MAX days (the first back-fill of old statements is not a delivery);
#                none such: S1062_DEFAULT_LAG.
# Fewer than S1062_MIN_STATEMENTS statements -> no words (nothing guessed). The status of every row stays exactly as
# S866 decides it; only the words grow. Any fault -> S866's words unchanged. Nothing stored; no table, no setting.
S1062_MIN_STATEMENTS = 3
S1062_LAG_MAX = 10
S1062_DEFAULT_LAG = 2


def _s1062_nth(n):
    n = int(n)
    return "%d%s" % (n, "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th"))


def s1062_schedule(con, slot_id):
    """(day, lag, n) learned from one card slot's statements on the shelf, or None (too few). Read only."""
    rows = con.execute("SELECT period_to, MIN(COALESCE(fetched_at,'')) FROM stmt_file WHERE slot_id=? AND folder IN ('cards','decrypted') "
                       "AND period_to IS NOT NULL AND period_to<>'' GROUP BY period_to ORDER BY period_to", (slot_id,)).fetchall()
    days, lags = [], []
    for pt, fa in rows:
        try:
            d = dt.date.fromisoformat(str(pt)[:10])
        except ValueError:
            continue
        days.append(d.day)
        try:
            lag = (dt.date.fromisoformat(str(fa)[:10]) - d).days if fa else None
        except ValueError:
            lag = None
        if lag is not None and 0 <= lag <= S1062_LAG_MAX:
            lags.append(lag)
    if len(days) < S1062_MIN_STATEMENTS:
        return None
    counts = {}
    for x in days:
        counts[x] = counts.get(x, 0) + 1
    top = max(counts.values())
    day = [x for x in reversed(days) if counts[x] == top][0]
    lags.sort()
    if lags:
        k = len(lags) // 2
        lag = lags[k] if len(lags) % 2 else int(round((lags[k - 1] + lags[k]) / 2.0 + 0.001))
    else:
        lag = S1062_DEFAULT_LAG
    return day, lag, len(days)


def s1062_expected(month, day, lag):
    """(the statement date, the usual arrival date) for a card month (= the month its statement is dated in)."""
    y, m = int(month[:4]), int(month[5:7])
    exp = dt.date(y, m, min(int(day), dt.date.fromisoformat(_month_end(month)).day))
    return exp, exp + dt.timedelta(days=int(lag))


_s1062_s866_card_why = _s866_card_why


def _s866_card_why(con, c, month):           # noqa: F811 -- S1062 wraps S866's words; pack_rows / cells / the electricity line read this name
    st, why = _s1062_s866_card_why(con, c, month)
    try:
        sch = s1062_schedule(con, c.get("slot_id"))
        if not sch:
            return st, why
        day, lag, _n = sch
        exp, by = s1062_expected(month, day, lag)
        every = "dated the %s of each month, usually here %s" % (_s1062_nth(day), ("by the %s" % _s1062_nth(by.day)) if by.month == exp.month
                                                                       else ("%d day%s later" % (lag, "" if lag == 1 else "s")))
        if st == "ready":
            return st, ("%s · this card's statements are %s" % (why, every)) if why else ("this card's statements are " + every)
        if why == "the statement dated %s has not come yet" % _month_name(month):
            late = (_today() - by).days
            if late > 0:
                return st, ("the statement dated %s has not come -- it usually reaches this page by %s; %d day%s late. Look for the "
                            "bank's statement mail, or download it from the bank's website into Drive > Credit Card Statements "
                            "(this card's statements are %s)" % (_dmy(exp), _dmy(by), late, "" if late == 1 else "s", every))
            return st, ("not due yet -- the statement will be dated %s and usually reaches this page by %s (this card's statements are %s)"
                        % (_dmy(exp), _dmy(by), every))
        return st, ("%s · expected: dated %s, here by %s" % (why, _dmy(exp), _dmy(by))) if why else why
    except Exception:                                    # noqa: BLE001
        return st, why

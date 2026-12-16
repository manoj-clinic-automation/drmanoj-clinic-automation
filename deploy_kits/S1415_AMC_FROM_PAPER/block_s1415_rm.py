# ====================================================================================================== S1415_AMC_FROM_PAPER (rm.py)
# S1415 (Scan App S713, 16-Dec-2026; his "Fix both" 15:00). S1372's 'next renewal' on his console read the Renewals list only; a
# machine's AMC, CMC or insurance lives on the machine's own Cover history and was never in it. Now the nearer of the two is named
# ('Mini VIDAS AMC'). Of one machine only the cover that runs longest counts (the new year replaces the old); a warranty is not a
# renewal; a cover that ended more than 60 days ago is a decision taken, not a reminder. Read only; any fault: the line as it was.
K21 = "S1415"
_next_renewal_pre1415 = s1372_next_renewal
COVER_GONE_DAYS = 60


def s1415_cover_name(name):
    """'Lab (NK) — Mini VIDAS' -> 'Mini VIDAS'; 'X-ray — FDR detector panel (Fujifilm ...)' -> 'FDR detector panel'."""
    n = str(name or "").split(" — ")[-1].split(" (")[0].strip()
    return n[:34] or "a machine"


def s1415_next_cover(db):
    import datetime as _d
    ms = dict(machines(db, True))
    best = {}
    for r in db.execute("SELECT c.asset_id, c.kind, c.till_day FROM asset_cover c JOIN assets a ON a.id=c.asset_id AND a.created_at=c.asset_created_at "
                        "WHERE c.voided_at='' AND c.kind IN ('amc','cmc','insurance') AND COALESCE(c.till_day,'')<>''"):
        if r[0] in ms:
            k = (r[0], "insurance" if r[1] == "insurance" else "service")
            if k not in best or r[2] > best[k][0]:
                best[k] = (r[2], r[1])
    lo = (_today() - _d.timedelta(days=COVER_GONE_DAYS)).isoformat()
    c = [(t, "%s %s" % (s1415_cover_name(ms[k[0]]), "insurance" if kd == "insurance" else kd.upper())) for k, (t, kd) in best.items() if t >= lo]
    return min(c) if c else ("", "")


def s1372_next_renewal(db):                                          # noqa: F811 -- S1415: the machines' covers too
    a = _next_renewal_pre1415(db)
    try:
        b = s1415_next_cover(db)
    except Exception:                                                # noqa: BLE001 -- no cover table, or a fault: the list alone
        b = ("", "")
    c = [x for x in (a, b) if x[0]]
    return min(c) if c else ("", "")
# ==================================================================================================== S1415 end

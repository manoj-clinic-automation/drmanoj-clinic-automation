

# ================================================================ S1028 (S582, 01-Dec-2026; D1187 / the S574 plan's K6 "clean the list", passed
# 29-Nov 20:15 IST): THE STAFF CHECK LIST CLEANED. (1) WhatsApp items leave every STAFF login's Check karein (his ruling of 13-Nov: the
# WhatsApp reports are not pursued) -- they stay in his WhatsApp inbox, and the doctors' Check karein and his console line keep them.
# (2) An X-ray with no photo (kind xray_missing -- truly missing by the one rule, xray_match, since S1025) leaves reception's Check karein and
# stands on Shavez's (the lab logins') for 30 days and the doctors' always, with its two answers "File baad mein daalenge" / "X-ray nahi
# hua"; reception keeps
# Report baaki's X-ray list and the 15:00 / 18:00 push for the uploads. The re-judge of every open X-ray and blood item is the live rules
# themselves (S1023, S1025): every list is worked out afresh on each read -- nothing was stored to re-judge. Nothing is deleted or
# answered; the red bar counts what the page shows. A fault here leaves the list as it was.
S1028_STAFF_OFF = ("wa",)                                  # off every staff login (doctors keep them)
S1028_LAB_ONLY = ("xray_missing",)                         # Shavez's and the doctors', not reception's
S1028_LAB_DAYS = 30                                        # older than this: the doctors' only (S1023's staff age) -- Shavez is never
                                                           # left a standing bar of old items he cannot settle (second look)
_s1028_floor_before = _floor_items


def _floor_items(con, u, items):                         # noqa: F811 -- S1028: the staff list cleaned
    items = _s1028_floor_before(con, u, items)
    if _s757 is None:                                    # no check_screens: no way to tell a doctor -- the list as it was
        return items
    try:
        lab = bool(_s757 is not None and _s757._lab_ok(con, u))
        doc = bool(lab and _s757._doctor(u))
    except Exception:                                    # noqa: BLE001 -- the list as it was
        return items
    if doc:
        return items
    out = [i for i in items if i.get("kind") not in S1028_STAFF_OFF]
    if not lab:
        out = [i for i in out if i.get("kind") not in S1028_LAB_ONLY]
    else:
        out = [i for i in out if not (i.get("kind") in S1028_LAB_ONLY and _age(str(i.get("day") or "")) > S1028_LAB_DAYS)]
    return out

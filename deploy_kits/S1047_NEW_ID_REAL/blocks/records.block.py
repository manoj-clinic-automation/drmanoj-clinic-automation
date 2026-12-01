

# ================================================================ S1047 (S588, 01-Dec-2026; found on the live read after S1042): A NEW PATIENT'S ID IS A REAL ID
# S1042 counted an ID as a patient's only when the patient list or a Docterz line held it. A patient registered TODAY is on neither
# until the Docterz export and the nightly list arrive, so today's X-ray cards said "Parchi par ID ... yeh kisi marij ki ID nahi" and
# offered the ID box. Now an ID of digits (not all zeros) is also real when a parchi carries it on a day Docterz has not yet reported
# (no Docterz line at all that day). A word, "0000", or a number Docterz's own day does not know stay as before. Any fault: as before.
_s1047_real_before = _s1042_real


def _s1042_real(con, cid):                               # noqa: F811 -- S1047
    if _s1047_real_before(con, cid):
        return True
    try:
        c = str(cid or "")
        if not re.fullmatch(r"\d{3,8}", c) or not c.strip("0"):
            return False
        for r in _rows(con, "SELECT DISTINCT day FROM slip WHERE clinic_id=? AND state='ok'", (c,)):
            if r["day"] and not _rows(con, "SELECT 1 FROM clinic_day_line WHERE business_date=? LIMIT 1", (r["day"],)):
                return True
    except Exception:                                    # noqa: BLE001
        return False
    return False

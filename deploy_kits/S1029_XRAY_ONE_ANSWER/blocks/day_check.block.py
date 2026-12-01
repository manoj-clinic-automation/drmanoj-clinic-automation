

# ================================================================ S1029 (S582, 01-Dec-2026; F-1879): the day check's "ID theek karein" puts Docterz's ID on a parchi only
# when it is digits, or the ID of a patient the clinic already knows (slip_log._s1025_id_ok -- the same test as the parchi forms); else it says
# to correct the ID in Docterz. A fault in the test: as before.
_s1029_fix_id_before = _fix_id


def _fix_id(con, card, slip_id, to, who, english):      # noqa: F811 -- S1029
    msg = ""
    try:
        SL = _SL()
        t = "".join(ch for ch in str(to) if ch.isalnum())[:12]
        if SL is not None and t and not SL._s1025_id_ok(con, t):
            msg = ("Docterz's ID here has letters; a parchi takes a clinic ID of digits only. Correct it in Docterz, then check again."
                   if english else "Docterz ki is ID mein akshar hain — parchi par sirf number wali ID lagti hai. Docterz mein theek karke dobara dekhein.")
    except Exception:                                    # noqa: BLE001
        msg = ""
    if msg:
        return "", msg
    return _s1029_fix_id_before(con, card, slip_id, to, who, english)

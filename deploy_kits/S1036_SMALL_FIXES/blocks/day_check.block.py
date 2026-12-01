

# ================================================================ S1036 (S584, 01-Dec-2026; S582's review note): slip_adjust's refusals (Hindi) read in
# English on his English day check page. Only the words change; a refusal it does not know is shown as it came. A fault: as before.
import re as _s1036_re

S1036_EN = [
    (r"Clinic ID mein sirf number likhein — Docterz mein jis ID par bill bana tha\.", "A clinic ID is digits only — the ID Docterz billed under."),
    (r"Clinic ID likhein — Docterz mein jis ID par bill bana tha\.", "Write the clinic ID — the ID Docterz billed under."),
    (r"Yeh parchi (\d+) din se purani hai\.", r"This parchi is older than \1 days."),
    (r"Is parchi ka radd pehle se likha hai\.", "This parchi's cancellation is already written."),
    (r"Is parchi par cash wapas likha hai — Sir badlenge\.", "Cash given back is written on this parchi — Sir will change it."),
    (r"Is (?:line|parchi) par cash wapas \(refund\) likha hai — Sir badlenge\.", "Cash given back (a refund) is written here — Sir will change it."),
    (r"OPD parchi nahi mili\.", "The OPD parchi was not found."),
    (r"(?<![A-Za-z] )Parchi nahi mili\.", "The parchi was not found."),
    (r"Chhoot mein rupaye likhein \(jaise 100\)\.", "Write the discount in rupees (e.g. 100)."),
    (r"Rupaye likhein \(jaise 100\)\.", "Write the rupees (e.g. 100)."),
    (r"Yeh line nahi mili\.", "The line was not found."),
    (r"Sirf likhi hui ya radd parchi\.", "Only a written or cancelled parchi."),
    (r"Chhoot sirf X-ray / procedure par\.", "A discount is for an X-ray or procedure line only."),
    (r"Chhoot ki wajah chunein\.", "Choose the reason for the discount."),
    (r"Is line ka rate nahi hai — Free likhne ke liye rate chahiye\.", "This line has no rate — a rate is needed to write it Free."),
    (r"Chunein: paise lauta diye / paise liye hi nahi\.", "Choose: money given back, or money never taken."),
    (r"Chunein: Cash mein lautaye / UPI se lautaye\.", "Choose: given back in cash, or by UPI."),
]


def s1036_en(text):
    """slip_adjust's Hindi refusal in English ('' stays '')."""
    out = str(text or "")
    for hi, en in S1036_EN:
        out = _s1036_re.sub(hi, en, out)
    return out


_s1036_cards_html_before = cards_html


def cards_html(con, chk, u, english, msg=""):            # noqa: F811 -- S1036: a refusal in English on his English page
    try:
        if english and msg:
            msg = s1036_en(msg)
    except Exception:                                    # noqa: BLE001
        pass
    return _s1036_cards_html_before(con, chk, u, english, msg)

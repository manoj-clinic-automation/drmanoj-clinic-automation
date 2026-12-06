

# ====================================================================================================== S1147_SAVE_THE_DATE
# His 19:30 IST 06-Dec-2026: papers added to the Vento's RC and insurance, but their new dates were not taken -- in the Add the paper
# panel a file saves as soon as it is picked, and the date box above it (filled with the row's old date) went unnoticed on the phone;
# with the paper kept there was no way to change the date without adding a paper again. Now: the date box comes first, highlighted,
# with "Save the date" beside it -- the row's date corrected alone, no paper needed (S1142's fix_expiry: kept in renewal_fix, the
# reminder cadence afresh, the row still open). Nothing else of the panel or the doors changes.
K_DATE = "S1147"
KEEP_HOW = KEEP_HOW + ("date",)
CSS1142 = CSS1142 + """<style>
.s1147d input[type=date]{border:2px solid #b7791f!important;background:#fff8e6}
.s1147row{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin:2px 0 6px}
</style>"""
_s1147_form_was = _keep_form
_S1147_AFTER = '<span class=muted>Filled from the row. Change it only if the paper says another date.</span></label>'


def _keep_form(r, back):                                               # noqa: F811 -- S1147: Save the date beside the date box
    h = _s1147_form_was(r, back)
    try:
        if h.count(_S1147_AFTER) != 1 or h.count("<label class=s1142d>") != 1:
            return h
        h = h.replace("<label class=s1142d>", "<label class=\"s1142d s1147d\">", 1)
        return h.replace(_S1147_AFTER, _S1147_AFTER +
                         '<div class=s1147row><button type=button class="btn s1147b" onclick="s1142go(this,\'date\')">Save the date</button>'
                         '<span class=muted>First check this date against the paper. Changed it? Save the date — no paper needed.</span></div>', 1)
    except Exception as ex:                                          # noqa: BLE001
        print("renewals_one S1147 form: %s" % ex, file=sys.stderr)
        return h

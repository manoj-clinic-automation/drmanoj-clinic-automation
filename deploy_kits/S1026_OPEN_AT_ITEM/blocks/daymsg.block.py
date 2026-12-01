# S1026 (S582, 01-Dec-2026; D1187 -- K5's other half): the staff message opens AT the item, brought into view and outlined by
# /finance/checks/go.js -- the 09:30 one on Check karein's "Kal ki X-ray" card (else the first item to attend), the 19:00 one on Report
# baaki's X-ray list (its names: the first late row, else the first row). No patient ID in the link. The owner's message opens his X-ray
# check page as before.
S1026_URL_MORNING = "/finance/checks?go=kal"
S1026_URL_EVENING = "/finance/slips/pending?t=xray&go=first"
_s1026_run_before = run


def run(mode, dry=False, pusher=None):                   # noqa: F811 -- S1026: the staff link by the message's hour
    global URL_STAFF
    URL_STAFF = S1026_URL_EVENING if mode == "evening" else S1026_URL_MORNING
    return _s1026_run_before(mode, dry=dry, pusher=pusher)



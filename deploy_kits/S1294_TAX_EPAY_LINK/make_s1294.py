#!/usr/bin/env python3
"""make_s1294.py -- kit S1294_TAX_EPAY_LINK (the parent, S695, 13-Dec-2026; his word 23:19 IST).
usage: make_s1294.py <live income_tax.py> <out income_tax.py>
Remakes the TO from the live bytes: the FROM must be S1280's TO (a6b69145...); five exact pieces, each found exactly once:
the EPAY_URL constant (his link, the e-Pay Tax pre-login page) after PAY_URL; the header gains a second button
'e-Pay Tax (without login)'; each person's card gains an 'e-Pay Tax' button beside 'Pay'; the state door carries epay_url;
VERSION S1280 -> S1294. Nothing else changes. Exit 0 and the TO's md5, or exit 1 and why."""
import hashlib, sys
FROM = "a6b69145a150d7f3e78c83e97f9e1ff2"
EPAY = "https://eportal.incometax.gov.in/iec/foservices/#/tin/pre-login/e-pay-tax-prelogin/user-details"
EDITS = [
 ('VERSION = "S1280"\n', 'VERSION = "S1294"  # S1280 + S1294 (the e-Pay Tax pre-login link)\n'),
 ('PAY_URL = "https://www.incometax.gov.in/iec/foportal/"\n',
  'PAY_URL = "https://www.incometax.gov.in/iec/foportal/"\n'
  'EPAY_URL = "%s"  # S1294: his 23:19 13-Dec -- e-Pay Tax without logging in\n' % EPAY),
 ("""'<a class="btn blue" href="%s" target="_blank" rel="noopener">Pay on the Income Tax site ↗</a></div></header>'\n"""
  """             % (PORTAL, _esc(v["fy"]), "red" if (v["red"] or v["next"]["days"] <= 7) else "amb", _esc(v["next"]["words"]), PAY_URL))""",
  """'<a class="btn blue" href="%s" target="_blank" rel="noopener">Pay on the Income Tax site ↗</a>'\n"""
  """             '<a class="btn" href="%s" target="_blank" rel="noopener">e-Pay Tax (without login) ↗</a></div></header>'\n"""
  """             % (PORTAL, _esc(v["fy"]), "red" if (v["red"] or v["next"]["days"] <= 7) else "amb", _esc(v["next"]["words"]), PAY_URL, EPAY_URL))"""),
 ("""        o.append('<a class="btn blue" href="%s" target="_blank" rel="noopener">Pay ↗</a>' % PAY_URL)\n""",
  """        o.append('<a class="btn blue" href="%s" target="_blank" rel="noopener">Pay ↗</a>' % PAY_URL)\n"""
  """        o.append('<a class="btn" href="%s" target="_blank" rel="noopener">e-Pay Tax ↗</a>' % EPAY_URL)\n"""),
 ("pay_url=PAY_URL, hour=HOUR,", "pay_url=PAY_URL, epay_url=EPAY_URL, hour=HOUR,"),
]
def main(src, out):
    b = open(src, "rb").read()
    if hashlib.md5(b).hexdigest() != FROM:
        print("REFUSED: the live income_tax.py is %s, not S1280's TO %s" % (hashlib.md5(b).hexdigest()[:8], FROM[:8])); return 1
    s = b.decode("utf-8")
    for old, new in EDITS:
        n = s.count(old)
        if n != 1:
            print("REFUSED: a piece found %d times: %r" % (n, old[:70])); return 1
        s = s.replace(old, new)
    open(out, "w", encoding="utf-8", newline="\n").write(s)
    print("TO", hashlib.md5(open(out, "rb").read()).hexdigest()); return 0
if __name__ == "__main__":
    if len(sys.argv) != 3: sys.exit(__doc__)
    sys.exit(main(sys.argv[1], sys.argv[2]))

# S1421_ALISHA_HOME (the parent, S726, 16-Dec-2026) -- Alisha's portal (clean-up step p5), on his 17:37 "build Alicia's portal" (mock-up v3 with his two changes)
**Her home** = the reception page (`reception_home.py`) with her own row in WHO; Shivani's page is pixel for pixel as it was.
- Call Console line: her own follow-ups (grace not reached + overdue), connected / called / total.
- **Shaam ka kaam from 5 pm** (Sunday 12): the two call groups, the morning's X-rays (and any earlier one still open), blood reports the lab has not emailed, reception's tubes
  and syringes, the mobiles on charge, the Sanjeevni order card.
- **Jaane se pehle from 8 pm** (Sunday 1:30): print the lab statement, the two Docterz reports (not on a Sunday). No handing in of the phones.
- Subah ki entries only while something is open. Her bars on the finance, portal and register pages.
- Three lines have no other record: table `home_tick` (day, login, key, at), made by the first tap, written only by `reception_home.tick` through POST /finance/mine/api.

**Who calls whom** (`calls_staff.py`, the Call Console's own divisions): Shivani and the reception mobile today + grace; Alisha grace not reached, then Overdue (4-14 days);
Shavez yesterday's procedures, then Lapsed (15+). The others' groups: one folded line with the caller's name. Newest first in every group. Settings
PORTAL_STAFF_CALLS_OVERDUE (alisha), PORTAL_STAFF_CALLS_LAPSED (shavez); PORTAL_STAFF_CALLS_LOWER is no longer read.
**'Call again due'** (`callback_clock.py`, F-2233) rings the one who calls that group; today's and missed callers everyone on duty, as before.

**Not changed:** everybody else's answers on the portal, the register and the finance app (over 7,000, byte for byte). **Not in it:** the Sunday extra jobs (later, on his word).
**Proof:** walk_s1421.py 18/18; drawn at 360 and 1280 px in five states without overflow or error; installer rehearsed. **Needs S1420 first** (callback_clock.py's pin).

**The one line (VPS), both kits:**

    cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1420_TELECALLERS_OUT/install_S1420_TELECALLERS_OUT.sh && bash /root/deploy/repo/deploy_kits/S1421_ALISHA_HOME/install_S1421_ALISHA_HOME.sh

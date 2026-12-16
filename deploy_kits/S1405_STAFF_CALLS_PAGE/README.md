# S1405_STAFF_CALLS_PAGE (the parent, S722, 16-Dec-2026) -- clean-up step 4b: the staff's Call Console page
**What.** The page opens on one list, 'Calls', in the order of calling (his FINAL 12:07 on mock-up v1): missed calls of today (red), of earlier days (amber, with the
date), then the follow-ups by group -- 'Not called yet' before 'Called, not connected' with the time to call again. WhatsApp and Handled today stay beside it. A tap on
a name shows the number, the ID and the full line. The page's own renewal keeps the open folds and the place; a fresh opening starts on Calls.
**Who calls what** (his 12:07). Shivani and the reception mobile: today's follow-ups open, the grace period folded, the older ones folded. Alisha and Shavez: the
groups below the grace period by name (Missed follow-ups open, the rest folded), today's and the grace period as one folded line. Setting
PORTAL_STAFF_CALLS_LOWER (default "alisha,shavez"). The missed calls are everybody's.
**Unchanged:** which calls are on the lists and when (2 hours, evening, three tries), /api/lists (fields added only), the calling, the WhatsApp reply, 'Wrong?'.
**File:** /root/portal/calls_staff.py 385b16a1 (S1403) -> this. **Proof:** walk_s1405.py 14/14; drawn at 360, 390 and 1280 px.

**The one line (VPS):**

    cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1405_STAFF_CALLS_PAGE/install_S1405_STAFF_CALLS_PAGE.sh

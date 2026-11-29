# S995_ADVANCE_REPAY — how an advance is recovered, chosen and changed by him (the parent, S557, 29-Nov-2026)

**His words:** 14:57 "i added 9000 advance for surendra today, i need to deduct from nov salary, but its showing to deduct from december salary"; 15:06 "only narration is suffiencient … i shd get to fill instalments, how many, same amount or different amounts … there is no way for correction entry"; 15:08 "i want 3000 from nov and 2000 each frm dec onwards".

**Cause (read live, 15:0x):** the 29-Nov advance was saved with a monthly instalment, so it joined the ledger's shared instalment ("oldest first, one monthly amount"); his 17-Aug instalment advance takes all of November, so the new one was planned Dec–Feb. The statement's "Every advance" line wrongly said "to be cut in Nov".

| file | owner | FROM | TO |
|---|---|---|---|
| /root/staff_ledger.py | the parent | 0086a952 (29-Nov bundle) | see TO_PINS.md5 |

**What changes (the Staff Ledger, /ledger):**
- **New entry → "How is it recovered?"** All from one month's salary · or **In instalments**: how many, from which month's salary, the same each month or his own amount for each (must add up; the save is stopped otherwise). Instalments are stored as the advance's schedule, cut in their own lane at each close — never waiting behind an older advance. An interest-bearing loan keeps its monthly instalment box.
- **Change repayment** and **Cancel — wrong entry** on every advance from which nothing has been cut, deferred or held (Statement card and Advances page; doctors only). The change keeps amount, person and date; it is kept on the advance with who/when/why. Cancel is the existing reversal (contra) with its confirm page, no row id to type.
- **SPECIAL advance:** the narration is its record — no "application owed" (Advances, Loans and Pending pages).
- An advance left PENDING across a close cannot be approved until its repayment is set again (second look).
- A first instalment can never be set before the advance's own month or in a closed month (cold review MUST). "All from its own month" on the change page is the ordinary in-full advance.
- **Every advance:** an advance waiting behind an older one says "nothing in Nov — waits for the older advance" (the close's own dry run).
- No data is changed by the installer. Surendra's 29-Nov advance is set to **Nov 3,000 · Dec 2,000 · Jan 2,000 · Feb 2,000** afterwards on the new page (his word 15:08).

**Proof (device VM):** walk_s995 37/37 on the TO, control RED 2/37 on the FROM (C0 reproduces the December push); the app's own selftest 342/342 on the TO; js_s995 11/11 (the chooser driven in jsdom on the real rendered pages, his 3,000/2,000×3 case); rehearse_s995 10/10 (dry with the real walks · red@4 · red@5 · kill@4 · install · again · undo · undo again · reinstall · wrong FROM). On the server the installer also runs live_s995 on a COPY of the real ledger: the next close's dry run identical on FROM and TO, every statement + Advances + Loans + New entry + Full ledger 200, buttons only on changeable advances.

**Install (any hour):** `cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s995kit && \cp -rp /root/deploy/repo/deploy_kits/S995_ADVANCE_REPAY /tmp/s995kit && bash /tmp/s995kit/install_S995_ADVANCE_REPAY.sh`
**Undo:** `bash /tmp/s995kit/install_S995_ADVANCE_REPAY.sh --undo`

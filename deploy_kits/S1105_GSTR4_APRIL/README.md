# S1105_GSTR4_APRIL — GSTR-4 reminders from 7 April (the parent, S606, 06-Dec-2026)

**His word (06-Dec 07:27 IST):** "GSTR 4 annual — reminders to start from 7th April".

**What changes:** GSTR-4's daily WhatsApp to Hemant Maurya and the owner's own reminder now start on **07-Apr** after the financial year, instead of 07-Jun. The due date (30-Jun) does not change, and CMP-08 does not change. For FY 2026-27 the first message is on 07-Apr-2027 and reads "... is due on 30-Jun-2027 (84 days left) ...".

| file | owner | FROM | TO |
|---|---|---|---|
| /root/finance/packs.py | the parent | f74b4e6f (S1103) | TO_PINS.md5 — one exact edit to the GSTR-4 start line |
| /root/finance/packs.html | the parent | 7701c4e3 (S1103) | unchanged (carried) |

The crontab is not touched.

**Proof (device VM, the 05-Dec copy, days set by hand):** walk_s1105 = S1103's 18 steps plus G19 (nothing on 06-Apr; one message on 07-Apr, "84 days left"). It passed 19/19. The control on the FROM goes red (18/19, at G19). The mutant that starts on 06-Apr was killed. The rehearsal ran install, again, undo, a red at [5/6], a kill at [4/6], and drift.

**Install:** `cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1105kit && \cp -rp /root/deploy/repo/deploy_kits/S1105_GSTR4_APRIL /tmp/s1105kit && bash /tmp/s1105kit/install_S1105_GSTR4_APRIL.sh` · **Undo:** `bash /tmp/s1105kit/install_S1105_GSTR4_APRIL.sh --undo`

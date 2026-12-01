# S1048_AMIR_VISIT_REPORT — the owner's report of each Amir visit (01-Dec-2026, Sanjeevni session 585)

**The owner (14:55–15:19 IST):** Amir left work unfinished today; he wants, for himself only, when Amir came and what was done and left.
Mockups v4 approved ("Ok" 15:19): a WhatsApp to his own number **15 minutes after Amir taps Band**, or **3 hours after his punch** if he
never taps it (headed "Band not tapped"): *Done* · *Left*, numbered, every item named in full (report and period, dealer and bill,
quantities, the date it first appeared) · his *last 7 visits*. No console card. The same report also as a **notification from our own
server** (owner_notice's road — the clinic app, else ntfy), whose tap opens the report page:

    https://followup.dr-manoj.in/finance/amir/visit

**How:** `amir_visit.py` (NEW) reads Amir's own card through `amir_day.state()` and puts each open row into English. A snapshot of the
list is taken at the first five-minute tick after his first tap; an item on it that is gone at report time is said as *Cleared*. One
`amir_visit` row per day; one `supplier_msg` row of kind `amir_visit` (the reception phone's WhatsApp road) to setting `amir_visit.wa_to`,
else the owner's own test number (`supplier_msg.test_to`); one `owner_notice` key `amir_visit:<day>`.
`owner_notice.py`: `collect` also asks `amir_visit.tick` (fail-soft); the notification's link is the visit page.
`amir_day.py`: GET `/finance/amir/visit?d=` — the owner only (`amir_visit.owners`, default `manoj`).
`supplier_msg.py`: the report never on the staff's stuck-message list.

Settings: `amir_visit.on` (on/off) · `amir_visit.wa_to` · `amir_visit.after_band_min` 15 · `amir_visit.no_band_min` 180 · `amir_visit.owners`.

Files: owner_notice.py 2e52ec12 → 117b04fc · amir_day.py 878bf801 (S1046's) → 222477f6 · supplier_msg.py 2d53398e → 3740f4a8 ·
amir_visit.py NEW 37c591e2. Database: nothing written by the install. Restart: clinic-finance (the cron pass picks the module up itself).
Walk 15/15 on a copy (4 s) (the five-minute pass driven by hand, the page through the real route); control red on the live files (1/15). Rehearsal 10/10.
Undo: `undo_s1048.sh`.

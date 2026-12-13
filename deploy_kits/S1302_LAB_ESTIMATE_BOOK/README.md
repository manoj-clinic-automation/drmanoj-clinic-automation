# S1302_LAB_ESTIMATE_BOOK — "बुक करें" on the Estimate (NK Pathology, session 699, 14-Dec-2026; kit 6 part b)

**Why.** The S691 plan, kit 6 (his mock-up V6_Estimate): "बुक करें" → the Samples card pre-filled; a future booking shows
as "आने वाले". His order 01:49: proceed after the packages.

**What changes.** `lab_journey_web.py` 8f58f8a0 → TO (one appended block; nothing above edited):
- **Estimate:** "बुक करें →" is live, with Name · Mobile (needed for a later day, not for "अभी"). The server prices the
  basket again from the same rate table (a changed rate refuses: "Estimate फिर से खोलें"); the discount only on tests and
  MKA sets, never on an NK package — as the page. Kept in lab.db's new table `lab_booking`.
- **अभी** → Samples with the card pre-filled: the tests and the amount shown, the amount in Cash ₹ (UPI can be changed),
  the next Lab No. as always; reception writes the slip and Saves → the booking is "arrived" with its sample.
- **कल सुबह · a date (today to 60 days) · Home collection (date + address)** → kept for that day.
- **Samples:** "आने वाले" — today's open bookings (and any left open in the last 7 days), each with tests, amount, fasting,
  when; one tap **"आ गए → Lab No."** opens the card pre-filled; **रद्द** (two taps). Later days fold under "आगे की बुकिंग".

Writes only `lab_booking` rows (and the sample at Save, exactly as before). Labmate is never written.

**Proof.** `walk_s1302.py` 11/11 (the old file 2/11); the S1291 22/22 · S1293 16/16 · S1295 8/8 · S1297 18/18 (S1302
copy: E11's "(जल्द)" clause retargeted to the live button, by design) · S1301 22/22 walks on the new file;
`control_s1302.py` 9/9 red. **Undo:** `bash undo_s1302.sh`.

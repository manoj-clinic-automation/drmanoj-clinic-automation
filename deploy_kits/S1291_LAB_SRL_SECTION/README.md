# S1291_LAB_SRL_SECTION — the lab's SRL section by the masters' flag or the tap only (NK Pathology, session 694, 13-Dec-2026)

**Why (F-2150).** The lab's list put any test of 24 hours or more under "बाहर भेजे (SRL)", so a 48-hour in-house
culture (and a 72-hour Vitamin D) showed there as if sent out.

**What changes.** `lab_journey.py` e3876b98 → TO: a test counts as sent out only when the masters list marks it SRL.
`lab_journey_web.py` 8500bd70 → TO: the SRL section holds a test the masters mark SRL, or one tapped "SRL को भेजा";
the tap is still offered on a test of 24 hours or more. Everything else stays on the lab's list by due time.
The switch stays as it is (OFF).

**Proof.** `walk_s1291.py` 22/22 (20/22 on the old files), `control_s1291.py` 6/6 red. **Undo:** `bash undo_s1291.sh`.

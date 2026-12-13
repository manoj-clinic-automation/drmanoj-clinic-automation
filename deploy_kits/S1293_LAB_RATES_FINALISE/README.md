# S1293_LAB_RATES_FINALISE — Rates, finalised on the in-use list (NK Pathology, session 694, 13-Dec-2026)

**Why.** Kit 5 of `S691_NK_JOURNEY_BUILD_PLAN_v1`, the frame "Rates — finalise" of mock-up v6: his rates page shows only
the tests the lab actually bills, so he decides row by row what matters; each decision feeds the Estimate screen (kit 6),
the website vendor's list and the engineer's list for Labmate by itself.

**What changes.** `lab_masters_page.py` e4776927 → TO, one appended block (everything above it stands):
- **Rates:** only tests billed in 24 months (sub-lines with no rate never a row), each with its Labmate code and bills in
  the last year; Labmate · walk-in card · website; Pick or type; tabs Left to decide · Differs · Decided · Profiles ·
  Duplicates; two bulk rules (Card = Labmate on equal rows · the card on every row left), two taps each, undone as a batch.
- **Packages:** the MKA sets (RAM · A 1 · PP3 · A1 plus · VBHP) — tests and one rate — and the NK packages as before.
- **Outputs:** the Estimate rate table, the website vendor's list, the engineer's list (rate changes, duplicates to
  merge, the "in use" switch) — each printable as a PDF. `estimate_rates()` for kit 6.
Writes only `lab_answer` rows (kinds m_rate, m_dup, m_mka …); Labmate is never written.

**Proof.** `walk_s1293.py` 16/16 (the old file cannot run it), `control_s1293.py` 11/11 red. **Undo:** `bash undo_s1293.sh`.

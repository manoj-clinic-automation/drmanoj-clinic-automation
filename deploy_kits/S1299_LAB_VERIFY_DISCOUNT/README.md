# S1299_LAB_VERIFY_DISCOUNT — rates to verify, and any discount (NK Pathology, session 698, 14-Dec-2026)

**Why.** His 00:39: "rate list 113 individual tests? verification needed … discounts 10, 20 and 30 help but other percent
may be needed, and a cash amount may also be needed."

**What changes.**
- `lab_masters_page.py` e9b35159 → TO (one block): a rate only one source carries is LEFT TO DECIDE (it still prices the
  Estimate meanwhile, labelled by its source) — tap it if right or type the right one; "Print the list to verify"
  (`?print=verify`, a blank column for the right rate); one tap once checked: "Labmate's rate is right on every row to
  verify" (rule b3, one batch, Undo).
- `lab_journey_web.py` 5c4537e3 → TO (S1297's block): the Estimate's Discount takes any typed % or a rupee amount off —
  only on tests and MKA sets, never more than they carry, never on an NK package; "often together" no longer drops tests
  under Labmate's unpriced group header (S1298 was too strict).

**Proof.** `walk_s1297.py` 18/18 (S1298's files: E15, E17, E18 red); the S1291 22/22 · S1293 16/16 (this kit's copy: P5's
"one-source profile not left" clause retired by design) · S1295 8/8 walks on the new files; `control_s1299.py` 13/13
red. No data written. **Undo:** `bash undo_s1299.sh`.

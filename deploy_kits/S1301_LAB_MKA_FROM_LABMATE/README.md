# S1301_LAB_MKA_FROM_LABMATE — the MKA sets as Labmate carries them (NK Pathology, session 699, 14-Dec-2026)

**Why.** His 01:49 on the packages screen: "a1+ is 3200 now, bhp and vbhp are different packages, there are pp3 etc packages".

**What changes.** `lab_masters_page.py` 43cd643a → TO (one appended block; nothing above edited):
- Labmate's **A-1 +** (G00S06T01) stands beside his **A1 plus**.
- Every other Labmate MKA PROFILE with a charge of its own is an MKA set **"from Labmate — verify"** (BHP apart from
  VBHP; PP1 / PP2 beside PP3; A; VD +; VDP; the pre-operative and bone-health panels …): its members and Labmate's charge
  price the Estimate meanwhile (labelled "only Labmate has a rate") until his ✓ Correct or Change. Not the duplicate
  LFT / KFT (tests on the Rates tab), not one not in use, not one with no charge.
- A set he verified at a rate unlike Labmate's goes on the engineer's list (Labmate's charge → his rate).

**Data (step 5).** His word: A1 plus at ₹3,200 with its tests as they stand — written only while its answer is still the
camp-sheet seed (who "S1297 from …"); a second run writes nothing.

**Proof.** `walk_s1301.py` 22/22 (S1300's packages walk — P2, P9, P11 retargeted by design, each marked — + Q1–Q7; the old
file 14/22); the S1291 22/22 · S1293 16/16 · S1295 8/8 · S1297 18/18 walks green on the new file; `control_s1301.py` 8/8
red. **Undo:** `bash undo_s1301.sh` (the A1 plus row stays — its own Undo on the page).

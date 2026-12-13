# S1288_LAB_JOURNEY_TEST_LINES — one line per billed test (NK Pathology, session 692, 13-Dec-2026)

**Why.** After S1286 his preview showed the names, but still listed the DLC parts (Neutrophil, Lymphocytes …),
Labmate's COMMENT lines and a urine test's parts (Quantity, Colour …) beside the test.

**What changes.** `lab_journey.py` 203a5270 → TO: a package member that is a subgroup (DLC inside the CBC) takes its
parts with it; a subgroup billed whole (urine routine) is one line; Labmate's comment lines (G99) are left off; a group
header with parts is left off. `lab_journey_web.py` unchanged. The switch stays as it is.

**Proof.** `walk_s1288.py` 21/21 (20/21 on the old file), `control_s1288.py` 5/5 red. **Undo:** `bash undo_s1288.sh`.

# S1295_LAB_TAT_CODES — the outsource list met to Labmate's tests (NK Pathology, session 694, 13-Dec-2026)

**Why.** The outsource list writes short names ("URINE C/S", "VIT D", "PSA") that never met Labmate's test names, so
its SRL marks and the report times agreed on the masters page reached almost no test (found at S1291's check).

**What changes.**
- `lab_journey.py` 03738b34 → TO: `tat_rules` re-bound — a list row's Labmate code(s) carry its SRL mark and its agreed time.
- `lab_masters_page.py` df5d370c → TO: the Report times tab gains a "Labmate test" column (type the code(s), Save);
  `seed_tat_codes()` writes the first map at [5/6] — 17 rows read from the in-use list, only codes Labmate carries,
  only where a row has no map — as `lab_answer` rows (via 'S1295'). Rows not met are marked on the tab.

**Proof.** `walk_s1295.py` 8/8 (the old files cannot run it); the S1291 walk 22/22 and the S1293 walk 16/16 on the new
files; `control_s1295.py` 11/11 red. **Undo:** `bash undo_s1295.sh` (both files back; the first map's rows undone).

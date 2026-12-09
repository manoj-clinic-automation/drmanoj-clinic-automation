# S1211_LAB_CLINIC_ID_FORMS — the clinic ID read in every form staff type it (NK Pathology, session 666, 09-Dec-2026)

**Why.** The owner, 14:15 09-Dec: "clinic id is along with name, brackets might not be there sometimes". Measured on the
lab PC (`j_cidshape_S666`, 7,546 names, counts only): `( )` 446 · `[ ]`, `{ }`, `< >` and mixed ~13 · an opening bracket
never closed 5 · a bare number at the end · digits glued to letters (ages) 2.

**File (NK's own).** `/root/labdata/lab_reader.py` ea840a01 (S1210) → TO: `clinic_id_of` takes the last number after any
opening bracket `( [ { <`, closed by any bracket or left open at the end, else a bare 3–7 digit number at the very end;
never digits glued to letters or followed by words ("(2 YRS)", "5M"). The rule is versioned (`settings.cid_rule` = S1211):
`bills.clinic_id` is re-filled once from the names held, logging no change. The name is never changed.

**Proof.** `walk_reader_s1211.py` 7/7 · 3 of 3 mutants red (nobare · closedonly · norefill) · on the new reader the S1210
walk 8/8, the S1207 walk 11/11, the S1204 walk 17/17 · rehearsal DRY / red@4 / red@5 / install / ALREADY. [5/6]
`live_s1211.py`: the rule recorded, clinic IDs ≥ 446, all plain numbers, today's block.

**Install:** his publish, then the one line in the installer's header. **Undo:** `bash undo_s1211.sh` (also clears
`cid_rule`, so a later install re-fills).

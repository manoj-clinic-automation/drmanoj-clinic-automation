# S1303_LAB_TAT_SOURCES — F-2158: the outsource list's SRL marks read (NK Pathology, session 699, 14-Dec-2026)

**Why.** F-2158 (open since S698): `lab_journey`'s original `tat_rules` reads `src.get("tat")`, but
`masters_sources.json` keeps every list under `"sources"` — so the outsource list's SRL rows were never read (only the
masters page's code rows of S1295 marked SRL). His 02:15: "do it here".

**What changes.** `lab_journey.py` b5fc85e3 → TO: one block before the `__main__` guard re-binds `_tat_rules_s1281` (the
name S1295's `tat_rules` calls) so the list's SRL rows are added — read from `"sources"` (or the top level, the old shape),
cached by the file's time. The agreed report times are unchanged. Nothing written.

**Proof.** `walk_s1303.py` 5/5 (the old file 1/5); the S1291 · S1293 · S1295 · S1297 (S1302 copy) · S1301 · S1302 walks
green on the new file; `control_s1303.py` 5/5 red. **Undo:** `bash undo_s1303.sh`.

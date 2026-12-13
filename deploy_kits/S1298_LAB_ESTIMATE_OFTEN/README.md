# S1298_LAB_ESTIMATE_OFTEN — the Estimate's "often together" row corrected (NK Pathology, session 698, 14-Dec-2026)

**Why.** Read from his login after S1297 went live: the "often together" row offered a report's own sub-lines as items
beside the report (the urine report with its parts, TLC with the DLC cells), and "ESR (WGN)" was shortened to "WGN".

**What changes.** `lab_journey_web.py` 5a19e9c0 → TO (S1297's block, two lines): a code that sits under another code on
the same bill (a report's sub-line) is never counted as an item of its own; a bracketed abbreviation is used only after a
long name, so "ESR (WGN)" stays whole. Nothing else; no data written.

**Proof.** `walk_s1297.py` 16/16 (S1297's file: E15, E16 red); the S1291 / S1293 / S1295 walks on the new file;
`control_s1298.py` 10/10 red. **Undo:** `bash undo_s1298.sh`.

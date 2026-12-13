# S1286_LAB_JOURNEY_TEST_NAMES — the tests by name on the journey's pages (NK Pathology, session 692, 13-Dec-2026)

**Why.** Install 1 (S1281) went in at 22:03 with the switch OFF. His preview, read from his login, showed Labmate's
codes (G00S01T09, G01, G01S01T02 …) where the tests should be named: Labmate writes a package, its members and their
group codes on one bill, and the names were looked up in the wrong table. Report times fell to the 3-hour default.

**What changes.** `lab_journey.py` ccff7761 → TO: the bill's tests as billed — a package is one line (its members and
the group / subgroup codes that only head a longer code are left off); names and report days from `lm_master` (the
masters page's own reading of Labmate); "T.S.H." / "S.G.O.T." read without dots for the report time.
`lab_journey_web.py` b16c8137 → TO: yesterday's rows marked "कल" on the lab's list and the desk. Nothing else; the
switch stays as it is.

**Proof.** `walk_s1286.py` 20/20 (the S1281 walk + W20: a package bill one line "COMPLETE HAEMOGRAM" at 2 h, a thyroid
bill "T.S.H." at 4 h, yesterday marked) — 19/20 on the old files; `control_s1286.py` 5/5 mutants red.
**Install:** his publish + the one line in the installer's header. **Undo:** `bash undo_s1286.sh`.

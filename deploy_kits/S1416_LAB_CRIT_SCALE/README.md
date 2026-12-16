# S1416_LAB_CRIT_SCALE — NK Pathology, session 721, 16-Dec-2026 (URGENT, the parent's `parent_S723_nk_false_critical`)

At 15:00:13 the critical list opened 12 false values: platelets 1.52–2.11 (range 1.50–4.00) and leucocyte counts 3,660–24,290 (range 4,000–11,000), each with an EMPTY unit.

**Why the units were empty.** The lab PC's small updates (S1312 / S1313) carry the bills touched in the last two days with all their results, but not Labmate's test list, where the units are. `lab_reader.load_part3` took the units from the file alone, so every result a small update touched lost its unit until the next full copy. 15:00 was the first small update of the day to get through (the builder had been stopping at 240 s since the morning); it carried bills of 13-Dec touched since.
**Why that made them critical.** With no unit, S1330's rules fall to their last platelet / TLC line, which is in thousands. The same line would have MISSED a low platelet count per cu mm.

| file | what changed |
|---|---|
| `/root/finance/lab_critical.py` | the scale of a platelet, leucocyte or calcium value is read from the normal range printed on its own report; the unit only when there is no range ("cu.mm", "Lacs", "10^3/uL" read too); when nothing tells the scale, a value critical in any scale that can hold it is SHOWN. A value inside its own normal range is never critical. A value that was never critical is withdrawn by itself (`close_value` "not critical (judged again)") |
| `/root/finance/lab_bhawna.py` | the report page's CRITICAL mark by the same rule |
| `/root/labdata/lab_reader.py` | f62a924a → the unit list of every full copy is kept (`lm_units`); a file without one is read with the kept list; the blanked units put back once (`lab_reader.py reunit`) |

Proof: `walk_s1416` 6/6 (the old files 0/6; C1 re-enacts 15:00: the old rules open the false ones, the new file withdraws exactly those, keeps all five true ones and rings nobody for them); the 28 earlier lab walks green; `live_look.py` on a copy of the live data prints what is withdrawn and what is left, by test name, before anything is placed.
Undo: `undo_s1416.sh`.

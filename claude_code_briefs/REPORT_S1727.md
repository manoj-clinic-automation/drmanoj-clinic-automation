# REPORT S1727_LAB_NOTES_MARKS_SLIPS (NK Pathology, session 818, 29-Dec-2026)

**For the owner**
- The high and low marks are back on the patient cards for CRP, Vitamin D and HbA1c, also on results stored since 24-Dec. No other test had lost them.
- Slip 7789's photo now shows on its card (Lab No. 2 of 28-Dec). From now on such photos join by themselves when the slip number is certain.
- The 17 report notes are in the system: `https://followup.dr-manoj.in/finance/lab/tools/notes`, each as a Notepad file, with a sheet to print for Dr Bhawna.
- All 17 are drafts. Ranjit and Sukhveer can download a note only after Dr Bhawna (or you) presses "OK this wording" on it.
- Live since 22:06 IST.

**For the chat**

| file in /root/finance | FROM | TO, read back |
|---|---|---|
| lab_typed.py | df1fd61f | e34ef44d |
| lab_collect.py | 6db1d5b8 | 2f8dff00 |
| lab_report_check.py | 64eaf6a6 | 929474eb |
| lab_door.py | 10eebf96 | e5ca4205 |
| lab_notes.py | new | 56ae4474 |

- Walk 74/74; control (the live files) red; 9 of 9 mutants red. Rehearsed on scratch copies: a forced red after the data step put everything back, a full pass, again, the undo.
- Data: `lab_note_fix` 17 rows of 24-Dec 'replaced', 17 new 'proposed' (by_whom S1727). Collection 28 joined to its sample.
- Read on the live letters since 24-Dec: CRP 6 high, 2 in; HbA1c 3 high; Vitamin D 6 low, 1 in; none without a mark.
- Backups: `/root/finance/<file>.bak_S1727_<from8>`, `/root/labdata/lab.db.bak_S1727_20261229_220528`. Restarted: clinic-finance, once; healthz 200. The lock is released.
- Undo: `bash undo_s1727.sh` in the kit folder. Joined slips stay joined.
- The first try at the rehearsal was refused by the permission check. Its script answered the "pages closed to outsiders" check with a fixed 302; that stand-in was taken out and every check ran for real.

**Left alone, for a person to say** (photo there, no slip number, no entry and no bill found): collection 26 (Ayushman, 27-Dec 14:35, IPD ending 4372, Ranjit); collections 29 and 30
(DTH IPD, 28-Dec 12:27 and 12:37, IPD ending 6326, Sandeep). IPD ending 6327 has an entry of 28-Dec without a photo: perhaps a slip in one digit, not known.

**Noticed:** one B12 report since 24-Dec is not read because "VV 459" was typed; it stays on paper.

# S1727_LAB_NOTES_MARKS_SLIPS -- the marks back on the cards, slip photos joined, the report notes as Notepad files (NK Pathology, session 818, 29-Dec-2026)

His words: 29-Dec 21:51 "2 ok 3 yes" (the marks, the waiting slip photos); 21:52 "Put these at a place where they can be easily retrieved from the system" (the 17 notes).

1. `lab_typed.py` -- since the notes got new words on 24-Dec the cards had lost the high/low mark of CRP, Vitamin D and HbA1c: the range was looked for in the old words only. Both are
   read now. "Below 5.7" and "below 10": the figure itself is high. "PATIENT'S VALUE % HbAIC =" is read too. The card works the mark out when it is shown, so stored results have it back.
2. `lab_collect.py` -- an open centre or DTH OPD entry is joined to reception's sample of the very same slip number, in the same slip book and within two days, even when that was entered as
   a walk-in; the photo then shows on its card. Two candidates, a cancelled one, another book, a sample another entry holds: left alone.
3. NEW `lab_notes.py` -- `/finance/lab/tools/notes`: the notes, each to download as a Notepad file (Windows line ends); "to paste" apart from "already in Labmate"; all in one zip; a sheet to
   print for Dr Bhawna. ONE source: the wording saved on Report fixes (`lab_note_fix`). A draft can be downloaded by him and Dr Bhawna only; the staff get it after the OK.
   A staff tool on "Who has what": it starts with ranjit and sukhveer.
4. `lab_report_check.py` -- the For Labmate page has a button to those notes in place of the wordings to copy (a note pasted from a web page loses its layout: Labmate's support).
5. `lab_door.py` -- one MOUNTS line.
6. `apply_s1727.py` -- the 17 wordings saved on 24-Dec had lost the line where the staff type the result: replaced by `notes_s1727.json` as proposals. The old rows stay ('replaced').

Pins FROM: lab_typed.py:df1fd61f lab_collect.py:6db1d5b8 lab_report_check.py:64eaf6a6 lab_door.py:10eebf96. TO: TO_PINS.md5. Labmate is never written.

Duty map: a tool given by login, never due or late: no DUTY_MAP line. The walk asks for the button on each login's home and opens the page as each.

Proof: `walk_s1727.py` 74/74, control (the live files) red, 9 mutants red. Undo: `bash undo_s1727.sh`. lab.db is backed up before the wordings are changed. No crontab change.

check: crawl -- the page's doors are signed-in pages.

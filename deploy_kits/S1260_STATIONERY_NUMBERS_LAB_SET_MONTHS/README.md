# S1260_STATIONERY_NUMBERS_LAB_SET_MONTHS — numbered stock by its books; the Lab (NK) set; sets for several months (Scan App S684, 13-Dec-2026)

His word 12:35 IST on https://followup.dr-manoj.in/scanapp/stationery and /stationery/sets.

`/root/assetapp/stationery.py` 3b04e767 → 53aaeb25: ONE block appended before `__main__` (rebuilt on the box from its own bytes by
`make_s1260.py` and compared before anything is placed). Re-bound as every earlier block: `ensure` (adds `stk_print.state`),
`s1214_model` (books line + true Remaining), `s1215_sets` (months ahead), `s1214_print_post` (a print below the number in use = spare),
`init` (re-points the sets Issue and the print Save). Two templates cut by exact counted replaces.
- **Numbered:** Remaining = the unused numbers of the books entered — the book in use from today's number, the books above it, and a
  spare book numbered below it (its used numbers read from the slip book). A book marked finished never counts.
- **The Lab (NK)** has a monthly set like the others; the old 'no fixed set' box is gone (its shelf is still counted monthly).
- **Several months:** 'for 1/2/3/4/6 months' beside Issue; each month its own issue lines and row, voided one at a time. The button
  carries the month it shows: a second tap from the same page is refused (no month issued ahead by accident); a tap with no month
  (an older page) is this month only, as before.

Data step `step_s1260.py`: his 12 ranges — OPD 20001–20400 (the book in use; 20383 per the slip book, 400 a book) · 18402–18800 spare ·
20401–24384; X-ray 1401–1800 (in use) · 1801–3800; Physio slip (a NEW numbered item, Clinic, no reader) 4201–4600 · 4601–4972; Lab
booking slip 8401–8600; NK receipt book 9201–10100 and 10101–10200 (finished, for the record) · 10201–10300 (in use since 18-11) ·
10301–10500. Refuses whole on any overlap.

Walk on the real app (made-up rows): 16 green; the old file (the control) 11 red. The S1259 walk stays 12/12 on the new file. The
S1215 walk's Q2 and Q7 go red BY DESIGN (the 'Lab (NK, main)' box is replaced by the Lab's set). Rehearsal 7/7.
Undo: `bash /root/deploy/repo/deploy_kits/S1260_STATIONERY_NUMBERS_LAB_SET_MONTHS/undo_s1260.sh`

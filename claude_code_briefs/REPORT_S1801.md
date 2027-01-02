# REPORT S1801_NK_DTH_DISCHARGE (NK Pathology, session 829, 02-Jan-2027)

The DTH staff (Sandeep, Surendra, Ranjit, Vikky) now enter each Ayushman / TPA discharge in the DTH module: IPD number, date, booking slip number and one
photo of the slip with the file's back cover. The lab (Sukhveer, Ranjit) gets the list of slips and taps once when a slip has come, or corrects it.
The photos stay until DTH has paid, and until Dr Manoj accepts any short payment. Live 08:57 IST on Dr Manoj's yes.

**For the chat**
- finance/lab_dthdis.py: new, ea099f40. finance/lab_door.py 3aac6f19 -> 02ccd067. finance/lab_slip.py 4a87e7a5 -> db6104e3. Read back on the box.
- Setting lab.dthdis.on = 1. One filed discharge whose amount held the patient's cash bills was corrected; 45 filed before and after.
- walk_s1801 16/16 on made-up data, as every login; the old files 16 red (the control); walk_s1643 30/30 old and new. Also opened as 8 logins on a copy of the
  live data, and the install and the undo rehearsed on a copy.
- Backups: finance.db and lab.db .bak_S1801_20270102_085650; the two files .bak_S1801_<old pin>. Restarted clinic-finance only; healthz 200; no error in the log.
- Undo: undo_s1801.sh (switch off, files back; entries and photos stay).
- Not done: DUTY_MAP. NK's lab duties live in lab.db, which its finance.db SELECT cannot read; none of them is in the map.
- Open: five December admissions without a discharge, to be entered by the DTH staff from their slips. The real camera on a staff phone is not tested.

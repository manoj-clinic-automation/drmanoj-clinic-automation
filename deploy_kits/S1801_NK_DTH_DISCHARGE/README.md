# S1801_NK_DTH_DISCHARGE (NK Pathology, session 829, 02-Jan-2027)

Dr Manoj, 2-Jan: a discharge entry for the DTH staff in the DTH module (IPD number, booking slip, one photo of the slip with the file's back cover), the lab
only verifies it; the photos stay until the payment is settled; the flow as simple as it can be.

| file | from | to |
|---|---|---|
| finance/lab_dthdis.py | absent | see TO_PINS.md5 |
| finance/lab_door.py | 3aac6f19 | one line: the mount |
| finance/lab_slip.py | 4a87e7a5 | its nightly deletion asks lab_dthdis what DTH has settled |

- `/finance/lab/dth/discharge`: the third tab, for lab.dth.logins. `/finance/lab/subah/discharge`: the lab's slips to check, one tap; date, slip and IPD can be corrected.
- The discharge is filed in lab_discharge as before. New table lab_dis_slip (slip number, photo name, the check); in the nightly state copy by its name.
- The DTH-only logins (lab.watch.logins) no longer have the old entry screen. Setting `lab.dthdis.on`: the installer sets 1, the undo 0 (the old screens return).
- The installer settles once the filed discharges whose amount still held the patient's own cash bills.
- Duty: NK's lab duties live in lab.db, which DUTY_MAP's finance.db SELECT cannot read, and none of them is in the map; the door is the DTH tile, the page lists what is due.

Proof: walk_s1801 (made-up data, every login; 16), the live files red; walk_s1643 30 as before. Restarts clinic-finance once. Undo: `undo_s1801.sh`.

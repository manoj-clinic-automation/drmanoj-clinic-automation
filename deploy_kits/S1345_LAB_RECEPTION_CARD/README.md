# S1345_LAB_RECEPTION_CARD — NK Pathology, session 708, 15-Dec-2026

The Clinic chat's S706 list for the new staff homes (Shivani, Alisha; then Sandeep, Surendra, Vikky); his word 04:46 (off-time stays Sukhveer only). Needs S1343 installed first.

| what | from | to |
|---|---|---|
| `/root/finance/lab_journey_web.py` | bf5fcb6e (S1343) | `GET /finance/lab/api/reception_card` — the reception card's counts (reception logins + the owner): `samples_today` (the reception list's rows) · `reports_waiting` (the Reports page's "to give" list, 7 days at most) · `part_waiting` (staff part payments waiting for Dr Bhawna). Counts only, kept 60 s per worker. Module list v4: `lab.reception_card` · `lab.centre_entry` (/finance/lab/c) · `lab.dth_entry` (/finance/lab/dth) · `lab.subah` (/finance/lab/subah) · `lab.home_bookings` (/finance/lab/r/home). |
| finance setting `lab.balance.readers` | not set (code default `shavez`) | `shavez,shivani,alisha` |
| finance setting `lab.staff.logins` | `ranjit,sukhveer` | unchanged — `STAFF_ADD.txt` empty: his word 05:06, Sandeep, Surendra and Vikky stay on their own apps |

Walk `walk_s1345` 18/18 (the old file 10/18): S1343's T1–T9 (T8 version ≥ 3) + R1–R9. Earlier walks green on the new file (walk_s1343 is carried inside walk_s1345; walk_s1329 / walk_s1330 are S1345 editions: W2 right at any hour, a NEXT_MORNING = 4 mutant red). Read only: the door writes nothing. Labmate is never written. Undo: `undo_s1345.sh` (the file and both settings back).

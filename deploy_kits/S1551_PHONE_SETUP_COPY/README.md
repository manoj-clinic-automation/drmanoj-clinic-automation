# S1551_PHONE_SETUP_COPY -- the reception mobile's own set-up, copied to the server every night (the parent, S757, 22-Dec-2026; D1611, F-2386)

His 17:31 ("all the setups in all phones stay updated automatically"), 17:37 ("nothing is left out and nothing is stale"), and his Start 18:55.

| file | was | what |
|---|---|---|
| `/root/portal/phone_copy.py` | new | the macro 'Clinic setup copy', its doors, the last ten set-ups (keys are placeholders, stored values blank), the checked lines; its header says each rule |
| `/root/portal/phone_desk.py` | 1e2dec16 | one guarded mount |
| `/root/finance/pc_kits.py` | 226381a2 | the card: checked lines, 'Checked today', 'Copy the macros now'; the button gives the phone's own last copy; the four missing lines (lock, WhatsApp Business, MyOperator, Hindi voice) |
| `/root/state_backup/clinic_state_backup.py` | 96e1b412 | carries phone_copy.db |

- NOT the "Export macros" action (its shape is in no export we hold): MacroDroid's own automatic backup, read by a shell line that MacroDroid itself runs. The phone alone proves it; the phone's list of files comes with the first run, so a miss says why.
- Every part of the macro has the shape of 'Clinic phone' (S1541), which that phone took in on 22-Dec.
- Due once a day from 02:30, at most six tries; a change is told once, 08:00 to 21:00.
- Off: a file /root/finance/_off/S1551. Its key ends when the phone is let go.
- Proof: walk_s1551.py 54 green, control red, 20 of 20 mutants red; also under busybox; walk_s1543 189 green on the new files; installer rehearsed.

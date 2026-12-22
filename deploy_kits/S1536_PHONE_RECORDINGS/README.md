# S1536_PHONE_RECORDINGS -- the calls made on the reception phone outside MyOperator (the parent, S754, 22-Dec-2026; step 2)

Samsung's recorder keeps them in Recordings/Call; the clinic app on that phone brings the new ones in (S1535 proved it: 2418 files read in 4 s, one arrived whole).

| file | was | what |
|---|---|---|
| `/root/portal/phone_rec.py` | -- | NEW: the phone's script, the door, the work (cron, every 3 minutes 07 to 22), his notices, his page's parts |
| `/root/portal/phone_desk.py` | 9db1e1ee | mounts it; the two parts on 'Reception phone'; S1535's test page taken out |
| `/root/state_backup/clinic_state_backup.py` | 0b1d98e0 | carries phone_rec.db |

- From 22-Dec-2026 on; the older recordings stay on the phone. Audio kept 90 days here, the text stays.
- Never checked: decided on the phone by the file's name, before anything is sent. A name that looks like his or Dr Bhawna's is left alone until he says 'check these'.
- Written out by Sarvam and read by the model of the MyOperator calls, through their own two modules; nothing of theirs is changed. No Drive, no sheet.
- Chrome asks for the folder again after the app was closed: a brown line on top asks for one tap.
- Not here: calls that were NOT recorded, the battery and the internet (Chrome cannot see them; MacroDroid's part, with step 3). The file's name does not say who rang whom.
- Switch: `touch /root/finance/_off/S1536`. Undo: the installer with `--undo` (the store and the audio stay).
- Proof: walk_s1536.py green, its control red, mutants red; the phone's script and his page driven in a browser with made-up calls; the installer rehearsed.

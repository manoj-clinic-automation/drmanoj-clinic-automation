# S1552_PHONE_COPY_LIVE -- the reception mobile's macros, read from MacroDroid's own live files (the parent, S757, 22-Dec-2026; D1611)

The first run on the phone (19:38, S1551): MacroDroid's private folder can be read by its own shell line; no backup file is there; each macro is a live file, `files/macros/<its number>`.

| file | was | what |
|---|---|---|
| `/root/portal/phone_copy.py` | 626a99eb | the macro sends the live files, each under a marker line; one unreadable file refuses the whole copy; the file of 'Set up this phone again' = these macros inside the phone's packed export; WhatsApp read from the messengers' folders (Android 16 does not list apps) |

- After it, on the phone: the old 'Clinic setup copy' deleted, the new one brought in from /portal/phone/copy.
- Proof: walk_s1552.py 64 green (also under busybox), control red, 5 of 6 mutants red (the sixth is a second guard no case reaches); installer rehearsed.

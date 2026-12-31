# S1767_ANYDESK_TELL — a message whenever someone is on the medical PC by AnyDesk, and a tile (Sanjeevni S830, 31-Dec-2026; D1783)

His word 12:53: "a notification and a tile … whenever anyone logs in to the medical PC through AnyDesk".

**The message** (`anydesk_book.tell`): one Web Push to the owner's phone for each visit someone is let in on, within a minute or two — "AnyDesk: Amir is on the medical PC · Since 12:53." — opening the log. A computer not named yet is said so, with the name it gives itself and its last four digits. The same computer back within 20 minutes is the same visit: not said again. Asked and not let in: on the log only. A message that could not go is tried at the medical PC's next five-minute beat; a visit first heard of more than six hours late is not announced. Off: `/root/finance/_off/ANYDESK_TELL_OFF`.
**The tile**: "AnyDesk log", last in his Sanjeevni Medicos folder, his login alone (`/root/portal/portal.py`, the parent's, one appended block in S1750's shape; `tile_grants.json` untouched).
**The names**: "Marg" on the buttons is "Ram Singh (Marg)" now. Data step: the computer that calls itself *rsc* (Rohilkhand Software Consultancy, Ram Singh's firm) is named so; what has been is not announced.

**Proof** `walk_s1767.py` 26/26 (control on S1761's files 20/26) with made-up numbers and the push stub; `walk_s1767p.py` 8/8 (control 6/8): the real portal on copies, eight made-up logins, every other login's home byte for byte as today.
**Install** `publish S1767`. **Undo** `bash /root/deploy/repo/deploy_kits/S1767_ANYDESK_TELL/undo_s1767.sh`.

check: crawl — `/finance/anydesk` (his login).

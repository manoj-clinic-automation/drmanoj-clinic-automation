# S1761_ANYDESK_LOG — every AnyDesk session on the medical PC, logged by itself (Sanjeevni S830, 31-Dec-2026; D1782)

His word 09:55: a log of the AnyDesk sessions at the medical PC from now on — Amir often forgets his AnyDesk tap, and the Marg person and the BL Computers engineer also come in.

**The medical PC** (delivered by Drive `ToMedical\_kit`, running since 10:04): NEW `D:\SendToClinic\anydesk_log.py`, started by `marg_watch.py` (afcc3fd9 → 7e26a366, its selftest unchanged). Once a minute it reads what is new in AnyDesk's own record (ProgramData and each account's AppData: connection_trace.txt, ad.trace, ad_svc.trace), keeps the session lines in `D:\SendToClinic\_anydesk\` and posts them by the pusher's own address and key — only after the server says it takes them. It only reads: it cannot start, stop or refuse a session; no screen, keys, clipboard or file name. Off: `D:\SendToClinic\_off\ANYDESK_LOG_OFF.txt`.
**The server**: `marg_door.py` one more note kind (X-Marg-Note: anydesk); NEW `anydesk_book.py` (tables anydesk_line, anydesk_name, anydesk_seen) works the sessions out from the lines — AnyDesk writes UTC, everything is said in IST; the same computer back within 20 minutes is one visit.
**The owner's page** `/finance/anydesk` (his login only; the door also on Amir's day page): each visit with who, from, to, minutes connected, each connection; asked and not let in; the month's total by name; a computer is named once (Amir, Marg, BL Computers, Dr Manoj, or typed). AnyDesk's own list goes back to March 2026, so past visits are there too (before 5-Dec only their beginning).
**Amir's day**: a visit from a computer named Amir makes it an AnyDesk day by itself (step 1 `remote`, by the system) when he has not tapped, or tapped "punched" within an hour of the session. Off: `/root/finance/_off/ANYDESK_AMIR_OFF`.

**Proof** `walk_s1761.py` 20/20 on a copy with made-up numbers, control 3/20; `walk_pc.py` 12/12, control 0/12; the medical PC's real record read: 9 visits in December, each beginning and end as in AnyDesk's own file.
**Install** `publish S1761`. **Undo** `bash /root/deploy/repo/deploy_kits/S1761_ANYDESK_LOG/undo_s1761.sh`; the PC: put `marg_watch_S763.py.superseded` back as marg_watch.py in Drive `ToMedical\_kit`.

check: `/finance/anydesk` (the owner's login) answers 200; a silent PC is said on the page.

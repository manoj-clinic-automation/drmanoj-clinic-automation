# S1653_LAB_READER_LOCK_SHORT — the parent, S787, 26-Dec-2026

**What it does (D9_NK_REVIEW kit 1, F-2432; PLANNED `planned_S787_lab_reader`; NK agreed in `messages/nk_S783_to_parent_d9_answer`).** NK's `/root/labdata/lab_reader.py` 02f0d369 → TO_PINS.

Before: every full Labmate copy from the lab PC was unzipped and parsed *inside* `BEGIN IMMEDIATE`. lab.db's write lock was held for 43 s on average and 95 s at worst, about 27 times a day (S1650's measurement), so staff taps (which wait 20 s), the lab mobile (4 s) and the ticks waited behind it. That is the lab's "busy, press again".

Now `parse_copy()` reads the copy into memory first, holding no lock. The transaction then holds only the upserts, files_read, the shrink check and derive (`load_parsed()`). `copies.seconds` is now the lock's own time, and the note says how long the parse took, so the Doctor card's `lab-lock` check measures the fix directly. `read_copy()`, the deltas, the one-time rules and everything else are unchanged. No service restarts: the reader is a cron line every 2 minutes, and its next run uses the new file.

**The installer** runs `walk_s1653.py` (10 checks: a second connection tries the lock every 0.05 s through a pass whose stand-in parse takes 2 s; the new file holds the lock under 1.5 s, while the live file holds it the whole parse). It then does **one real pass of the new reader on a copy of the live lab.db**, re-reading the newest full copy and printing the parse time and the lock time, and removes the copy afterwards. Then it places the file with backup `.bak_S1653_02f0d369`.

**check: lab-lock** (S1650's, unchanged). Not in this kit: `lab_k2.py` (small statement files), `lab_msg.py`'s poll writes, and the lab PC's 15-minute full-copy cadence, which will be judged on the card's numbers after this kit. Undo: `bash /root/deploy/repo/deploy_kits/S1653_LAB_READER_LOCK_SHORT/install_S1653_LAB_READER_LOCK_SHORT.sh --undo`.

# S1636_NIGHTLY_PUSH — your PC's nightly on the Doctor card (the parent, S779, 25-Dec-2026; doctor plan D8 (h))

**What he gets.** One more line on the Doctor card, **"Your PC's nightly"**. Every night at 03:10 (or at the morning catch-up) his PC runs the nightly; its five reports (the manifest rebuild, the maintenance run, the canon gate, the unread lists, his PC's state backup) now reach the server, so a night that went wrong is on the card that morning instead of waiting for the next session's open.

| what the doctor sees (from 09:00) | finding |
|---|---|
| no nightly report since 03:00, while his PC is on (its 10-minute pull is posting) | **S2** — the night did not run |
| no report, and the PC not posting either | **S3** — "your PC was asleep or off: the nightly waits for it" (a catch-up run counts; never red) |
| a core report (rebuild, maintenance, canon gate) missing or red, or not renewed that night | **S2** |
| the unread lists or the PC state backup missing | **S3** |
| WARN | nothing (the daily normal) |

It closes by itself when a good night arrives.

**How (the road already there).** manojz already posts to `/finance/api/pipeline-status` after every pull (`pipeline_status.py`, the scoped token). The nightly now posts there too, as **source `manojz-nightly`**: no new door, no new key, `finance_app.py` untouched, the pull's own heartbeat (source `manojz`) and its readers untouched. The token is read from the local file only (`marg_gate.read_token`, read-only; Sanjeevni's files are not changed).

**Files.**
- manojz `D:\Downloads\_kbtools\nightly_push.py` — NEW (placed by Claude through the file tools; nothing for him to run).
- manojz `D:\Downloads\_kbtools\NIGHTLY.bat` 0a0fe04a → 9fbd91bb — one guarded line before the end (`--rc %WORST% --phase "%~1"`); it never changes the nightly's exit code. Backup `NIGHTLY.bat.bak_S1636_0a0fe04a`.
- server `/root/finance/doctor_core.py` 1ffb1bb8 (S1632) → TO_PINS (+ check `nightly`).

**Off.** PC: any file `D:\Downloads\_kbtools\_off\S1636_PUSH_OFF`. Server: `--undo` below.

**Proof.** `walk_s1636.py` **25/25** (the PC half through the REAL `pipeline_status.py` and `marg_gate.py` to a loopback server with a made-up token; the server half on a made-up database; the round trip); the control on the live `doctor_core.py` goes red (9/25; 0/16 server half). S1632's walk 20/20, S1627's, S1623's and S1622's the same on the new file as on the live one. `rehearse_s1636.sh` covers the installer.

**Install:** after his publish, on the server: `bash /root/deploy/repo_pull_s822.sh && bash /root/deploy/repo/deploy_kits/S1636_NIGHTLY_PUSH/install_S1636_NIGHTLY_PUSH.sh`
**Undo:** `bash /root/deploy/repo/deploy_kits/S1636_NIGHTLY_PUSH/install_S1636_NIGHTLY_PUSH.sh --undo`
**check:** nightly (new) — its `DOCTOR_CHECKS` row at the close (v4).

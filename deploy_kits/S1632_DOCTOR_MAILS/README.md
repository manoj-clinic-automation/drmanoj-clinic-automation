# S1632_DOCTOR_MAILS — the daily report mails on the Doctor card (the parent, S777, 25-Dec-2026; doctor plan D8 (d); his "Next" 21:49)

**What he gets.** One more line on the Doctor card, **"The daily report mails"**. Three mails come every day, Sundays included, from the Apps Scripts. Each is now checked by a set time, and one that has not come is an **S2** finding: "A report mail did not come — <name>". It closes by itself when the mail comes.

| mail | usually comes | checked by |
|---|---|---|
| Daily Clinic Report | ~11:39 | 13:00 |
| Clinic Accounts — Daily | ~11:53 | 13:15 |
| UPI reconciliation | ~12:04 | 13:30 |

The usual times are calibrated on 16–25 Dec 2026, read from Gmail.

**How.**
- `doctor_probe.py --mails` runs hourly at :47. It asks Gmail **read-only** through google_mail_read.py's own token (S863, drmka.ortho@gmail.com).
- It searches by subject, from the account itself only, with the lab's sender excluded besides, and Trash included (he deletes these after reading — D698).
- For each message it fetches only the date (`format=minimal`, `fields=internalDate`): never a body, a snippet or another sender.
- If Gmail is not connected or refuses, the card says the check cannot read, never "all clear".
- `doctor_core.py` gains the check `mails`.

**Files.**
- `/root/finance/doctor_core.py` d01a1bb1 (S1627) → TO_PINS.
- `/root/finance/doctor_probe.py` b48e21a2 (S1627) → TO_PINS.
- crontab +1 line `# S1632_DOCTOR_MAILS`, with the run mark `doctor_probe.py.3`.

**Proof.**
- `walk_s1632.py` **20/20**. It covers: before the time not judged; today's ok and yesterday's only not ok; ids and dates only; Trash included; the lab excluded; not connected and refusing; the S2 finding; Blind on an error, on a missing part and on a stale part; through `run_all`; closes when the mail comes; the card's name.
- The control on the live files goes red: 0/20.
- S1627's walk (43/43), S1623's (22/22), S1622's (31/31) and S1624's (58/59 = live) are unchanged on the new files.
- `rehearse_s1632.sh` covers the installer.

**Install:** after his publish, on the server: `bash /root/deploy/repo_pull_s822.sh && bash /root/deploy/repo/deploy_kits/S1632_DOCTOR_MAILS/install_S1632_DOCTOR_MAILS.sh`
**Undo:** `bash /root/deploy/repo/deploy_kits/S1632_DOCTOR_MAILS/install_S1632_DOCTOR_MAILS.sh --undo`
**check:** mails (new) — its `DOCTOR_CHECKS` row at the next close (v3).

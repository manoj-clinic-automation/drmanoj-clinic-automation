# S1624_JOB_PULSE — the honest job pulse, and the doctor re-running what missed (the parent, S776, 25-Dec-2026; doctor plan D8a + D7b items 2 and 4; his "build max clubbed together" 19:36)

**What he gets.** The Doctor card says, for every scheduled job on the server, whether it **ran at its time and finished cleanly**. Until now
only a job's log could be watched, so a quiet job and a dead job looked the same. On 25-Dec, 27 of the 135 jobs looked "not alive" and
nobody could say which were really down. Now:
- a job that **missed its time** shows as S2 (S1 for a backup or the money road: Docterz bills, Marg, bank match, payments). A job that runs every few minutes is S1 only after 3 missed times;
- a job that **ended with an error** shows as S2 (S1 likewise). Exit 1 from a job that only skipped because its last run was still busy (`flock -n`, `set -C`) is not an error;
- a cron line **without a mark** (one a later kit added without the piece) shows as S3;
- a clinic **systemd timer** whose last run failed shows as S2.

**The doctor treats two of these by itself** (CLINIC_DOCTOR_PROTOCOL_v1 §5, allow-list 2 and 4). Each runs **once per missed time, and at most once an hour for a job**, and the finding shows "treated" with what was done:
- **item 2:** a **backup** or a **nightly reader** (freshness, the error watch, the crawl, the punch summary) that missed its time, or a **backup** whose last run **failed**, is run again, exactly as its cron line says. This applies only to jobs that run once a day or less often;
- **item 4:** a **day report** that missed its time is run once. The day reports are the attendance mails, the call digest, the X-ray day messages, the Docterz-missing alert, the evening revenue report and the clean-up plan's morning. This happens only between 07:00 and 21:45 and within 3 hours of its time. A report that **failed** is never re-run, so a sender that stopped half-way is never sent twice.

Neither starts until the marks have **one clean night**: 20 hours since they began, and 4 in 5 of the lines whose time has come carrying a mark.
For the first 48 hours a failed run shows as S3 while the parent learns which jobs end non-zero by design (their exits go into
`/root/finance/pulse/rules.json`). For the first 24 hours a missed time is at most S2.

**How.** Every clinic cron line gets ONE appended piece at its end: ` ; /root/finance/pulse_mark.sh <key> $?`. It runs after the job, writes
`/root/finance/pulse/<key>` (end time, exit code, last good end, failures in a row), always exits 0 and prints nothing. **The jobs
themselves are not changed.** Taking the piece away gives every line back byte for byte, which is how `--undo` and any red put the crontab back. It
keeps any line another kit added since. The host's own lines (CyberPanel, acme.sh) are left alone. The doctor's 15-minute run reads the
marks against each line's own schedule (IST, as cron).

**Files.** NEW `/root/finance/job_marks.py` · NEW `/root/finance/pulse_mark.sh` (0755) · `/root/finance/doctor_core.py` 65a6d0a1 (S1623) → TO_PINS
(check `jobs`: one adapter, one row in CHECKS, the card's name "Scheduled jobs") · the crontab (backup `/root/finance/pulse/crontab.bak_S1624_<time>`).
New table `clinic_job_rerun` in finance.db (made at the first run). `job_pulse.py` is not touched.

**Off.** `/root/finance/_off/S1624_PULSE_OFF` stops the marks being written; the jobs run as ever. `/root/finance/_off/S1624_RERUN_OFF` stops the re-runs.

**Proof (build VM).**
- `walk_s1624.py` **59/59** on today's crontab shape (03:28 bundle + the four lines since). It covers the marks (158 lines, unique keys, exact undo, idempotent, every line parses in sh), `pulse_mark.sh` (counts, bad key, off, silent, `$?` through sh), the check (waiting, missed, S1 rules, busy, calibration, ok_exit, unmarked, running, timers), the treatment (held before a clean night, once per slot, 'treated' then 'still no good run', failed-backup after two days, failed report never, report window, frequent never, off, once an hour, a real detached re-run stamping its mark) and doctor_core's 'jobs' (Blind before the marks, rows, close).
- The control (the live files) goes red 0/1, and 13 mutants go red.
- S1622's walk passes 31/31 and S1623's 22/22 on the new doctor_core.
- `rehearse_s1624.sh` ran 21 cases on a made-up root.

**Install.** `publish S1624_JOB_PULSE`. Undo: `bash /root/deploy/repo/deploy_kits/S1624_JOB_PULSE/install_S1624_JOB_PULSE.sh --undo`.
**check:** jobs (new). **A kit from now on that adds a cron line ends it with ` ; /root/finance/pulse_mark.sh <key> $?`**, or the doctor shows it as S3 "leaves no run mark".

# S1621_DOCTOR_CARD — the findings table and the Doctor card (the parent, S775, 25-Dec-2026; doctor plan D5; CLINIC_DOCTOR_PROTOCOL_v1 §3 · §7 · §8)

**What he sees.** A **Doctor** card on his Command console (the System box, above the Clean-up plan): *Needs you* on top, then the open
findings, most urgent first (S1 · S2 · S3), each with its page or part, when it was seen and how often; *Treated by itself*, *It stays*,
*Fixed, last 7 days* and *The checks* folded. One button on a finding: **It stays** (with a reason in a few words); on one that stays:
**Watch it again**. English. The 08:00 health mail's first line is the doctor's line. No mock-up and no FINAL (his word 14:47, 25-Dec).

**What it is.** `/root/finance/doctor_core.py` (NEW): one findings table over the watchers that already exist — no new watcher.
* **The table is `clinic_finding`**, the protocol's §3 shape column for column (+ what · need · note · closed_at). The protocol named it
  `doctor_finding`; finance.db already holds a table of that name — the pharmacy data doctor's (`data_doctor.py`, S1085) — so the name
  moved and `data_doctor.py` is untouched. Also `clinic_fix` (what a kit fixed, from when), `clinic_check` (each check's last run), and
  `clinic_finding_log` (every change).
* **Eight checks + the doctor on itself:** errors (logs/error_watch.json, by the §7 table) · freshness (STALE/NEVER/ERROR legs; S1 for
  a backup or a device road) · services (the 5-minute self-repair's log: a restart = *treated*; still bad = S1) · watchman (DOWN = S1) ·
  certs (due = treated S3; failed = S2) · attendance (silent: S2, S1 after 14:00) · phone (the daily check FAILED: S1, *needs you*) ·
  pharmacy-data (one finding per RED rule of the data doctor's newest run, S2) · doctor (a source not there or too old — S2, naming it).
* **Life of a finding:** check + key unique among rows not closed; seen again = the same row touched; no longer seen = closed (*cleared by
  itself*, or the kit recorded in `clinic_fix`); back again = the same row re-opened. *It stays* by him is never re-opened by a check;
  *by rule* (designed refusals, refusals before the log) is judged again each run. A check whose source is missing or old changes none of
  its rows.
* Seeded fixes: the petrol 405 (S1613, 11:45 25-Dec) and the two lab 500s (S1620, 17:22 25-Dec).

**Files.** NEW `doctor_core.py` · `owner_console.py` 216b7e2d → ac953c02 (one guarded mount block after the Clean-up plan's) ·
`owner_console.html` 58f22fe8 → 206d129a (the card's place above the plan; `doctor.js`) · `/root/wa/clinic_health_report.py`
4500a538 → 7af21432 (the doctor's line first, read-only, guarded) · ONE crontab line `# S1621_DOCTOR_CARD` (7, 22, 37, 52 past each hour:
`doctor_core.py --run`). Off: `/root/finance/_off/S1621_DOCTOR_OFF`.

**Proof (build VM, S775).** `walk_s1621.py` **58/58** on the TO with the nightly database copy of 25-Dec (D656: in the VM only) and on a
made-up database; the control (the live files) **red** 0/1; seven mutants red (the fix time compare, the close, the 405's severity, the
number scrub, the mount, his *It stays*, the source age). `rehearse_s1621.sh`: 17 cases on a made-up root (dry · install · again · undo ·
undo again · install · undo · red at 4 · red at 5 · kill at 4 · a traceback · no mounted line · a door 404 · walk red · no control ·
the tag already there · a drifted FROM) — each ends with the files and crontab as they should be. The installer's own DRY with the real
walk: 58/58, control red.

**Install:** `publish S1621_DOCTOR_CARD`. Undo: `bash /root/deploy/repo/deploy_kits/S1621_DOCTOR_CARD/install_S1621_DOCTOR_CARD.sh --undo`
(the files back, the line out; its tables stay in finance.db, unread).

**check:** `errors` (and the eight others above) — registry `deploy_kits/KB_canon_all/DOCTOR_CHECKS.md`.

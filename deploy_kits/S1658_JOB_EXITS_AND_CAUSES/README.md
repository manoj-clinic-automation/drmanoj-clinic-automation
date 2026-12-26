# S1658_JOB_EXITS_AND_CAUSES — two doctor corrections

*The parent · S788 · 26-Dec-2026 · Opus 5.5.* No restart.

1. **`/root/finance/pulse/rules.json`** (`job_marks.rules()` reads it): `ok_exit` for `bank_match.py` and `bank_match.py.2` gains **3** — "waiting for the bank statement / the sale report", the 09:45 and 10:00–11:45 tries by design (`bank_match.py` lines 234, 248); the noon `--final` never exits 3 and keeps its exit 1 (FEEDS INCOMPLETE) as a finding. Without it, from 28-Dec (the 48 h calibration over) that daily wait reads **S1** — `bank_match.py` is a money-road job — and would ring his phone every morning. The file's other keys are kept (`rules_s1658.py`).
2. **`/root/finance/job_marks.py`** 448c7758 → TO_PINS: `push_patient_mirror.py`'s failure is quoted from its own `STOP:` line only (and a path on the next line) — never any other line of a job that handles patients (`STOP_ONLY`). Its S3 on the card says why after its next 08:00 run.

**Proof.** `walk_s1658.py` 7/7 on the new file + the rules; the live file with no rule 3/7 (CONTROL — it shows the S1 the 28-Dec morning would ring); S1639's jobs walk 9/9 on the new file. `rehearse_s1658.sh` 12/12.

**check: jobs** (unchanged).

Install: `publish S1658` (Termius), or after the double-click: `cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/S1658_JOB_EXITS_AND_CAUSES/install_S1658_JOB_EXITS_AND_CAUSES.sh`

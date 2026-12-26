# S1678_LAB_PC_HOURLY_COPY — the parent, S792, 26-Dec-2026 — NK'S LAB PC (board `planned_S792_labpc_config`; D9_NK_REVIEW fix 2)

The lab PC's **full** Labmate copy now goes every **60 minutes** inside its working hours (07:30–21:30) instead of every 15; the
small updates every ~2 minutes are unchanged. The server's lab reader takes lab.db's lock a quarter as often.

**How:** one signed agent job, `j_cfg_S1678.py` (here unsigned; `lab_sign.py` signed it on manojz), posted through the server's job
door `/finance/api/lab/jobs/submit` at 18:08 IST. **Result (read back by `/finance/api/lab/jobs/read`):** RESULT, EXIT 0, 5 s, agent
S655.5 — "snapshot_work_minutes now: 15" → "set to 60 (backup config.json.bak_S1678)". The agent re-reads config.json every round: no restart.

**Proof before sending:** the job walked on made-up folders 8/8 (15→60 with every other setting kept; the backup; ALREADY on a
second run; a value that is not 15 and a broken file each STOP with nothing changed; the unset default; prints the setting only).
**Undo:** sign `j_undo_S1678.py` and post it the same way (puts config.json.bak_S1678 back).
**check: lab-lock** (the full copies' lock seconds a day fall to about a quarter from 27-Dec).

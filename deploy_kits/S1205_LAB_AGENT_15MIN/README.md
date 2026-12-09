# S1205_LAB_AGENT_15MIN — a fresh Labmate copy every 15 minutes, Google Drive kept running, Captdata dropped (NK Pathology, session 665, 09-Dec-2026)

**Why (F-2084).** The owner, 09:28 09-Dec: "Do lab pc agent setup now". The server read Labmate only every 3 hours.

**The lab PC half — INSTALLED 09:33 IST by signed job `j_agent_S1205`** (the agent's own update road: `lab_agent.py.new`
compiled, the old kept as `.prev`, the guard puts it back if the new one dies). `C:\ClinicLabAgent\lab_agent.py`
S655.1 (3f0d43e9) → **S655.2** (`labpc/lab_agent.py`): a copy every `snapshot_work_minutes` (15) inside
`snapshot_work_hours` (07:30–21:30) and every 3 h outside; a copy whose lab.mdb is unchanged in size and time since the
last copy the server kept is not sent (also across a restart); `labmate_files` = lab.mdb only (Captdata.mdb empty since
Oct-2023); the reception-only Docterz/Chrome warning off (`watch_docterz`). Google Drive is restarted when found not
running (`repair_drive`, already in S655.1 — kept on). `config.json` kept as `config.json.bak_S1205`.

**The server half — this installer.** `/root/finance/lab_door.py` fcd4d5e6 → TO: a day's live copies thinned to its
LAST copy after 48 h (the one-time 2024/2025 archive sends, whose name dates are older than the day they arrived, are
never thinned); the 30-day rule unchanged. Without it, 15-minute copies would hold ~18 GB for 30 days.

**Proof.** `walk_agent_s1205.py` 10/10 (timing inside/outside hours, settings held in range, unchanged not sent, after a
restart too, the interval holds) + 4 mutants red · `walk_door_s1205.py` 6/6 + 3 mutants red · the lab PC job tested on a
made-up agent folder (install / ALREADY / a drifted agent → nothing changed) · rehearsal of this installer on a made-up
root. **Install:** his publish, then the one line in the installer's header. **Undo:** `bash undo_s1205.sh`.

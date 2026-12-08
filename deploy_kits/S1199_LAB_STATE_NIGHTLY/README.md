# S1199_LAB_STATE_NIGHTLY — the lab's server record into the encrypted nightly + one restore drill (NK Pathology, S661, 08-Dec-2026)

Plan s5: before K3 (S1198, live 20:38 with the staff switched off) goes live, lab.db's own record must be in the nightly
bundle and proven restorable once.

- NK's: NEW `/root/labdata/lab_state_export.py` + crontab `# S1199_LAB_STATE` 01:40 IST -> `/root/labdata/state/lab_state.db`:
  an online-backup copy of lab.db keeping only the server-record tables (lab_answer, lab_discharge, admissions,
  dth_payments, stmt_lines, admission_bill, k2_state, k2_loads, settings, copies), integrity-checked, its own row record
  inside, swapped in atomically; a bad copy is never swapped in. Labmate's bulk tables are left out (rebuilt from Labmate's
  copies; the nightly's size guard is 64 MB).
- THE PARENT'S (PLANNED `planned_S661_k3`): `/root/state_backup/clinic_state_backup.py` 2edb6793 -> TO, ONE `SRC_FILES` line
  at the end (S861's pattern, its walk reused unchanged but for the path). Proven by the backup's own preflight.
- THE DRILL: `/root/labdata/drill_s1199.sh`, a one-shot crontab `# S1199_DRILL` 03:20 IST 09-Dec (removes itself):
  `verify_restore_state.py --keep` on the 01:50 bundle; lab_state.db inside checked against its own record; plaintext
  deleted; verdict to `/root/labdata/state/drill_S1199.txt` (counts only). The go-live kit reads it.
- Walks: the backup line 17/17 (control red); the export 11/11 (control 3/3). Undo: `undo_s1199.sh` (after 02:30 IST).

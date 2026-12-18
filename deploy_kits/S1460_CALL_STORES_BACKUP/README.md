# S1460_CALL_STORES_BACKUP: the call list's two stores join the encrypted nightly backup (the parent, S735, 18-Dec-2026), F-2298

**The gap.** `/root/portal/call_rules.db` (the callers' answers, the owner's Keep / Close / Put back, the hand-overs) and
`/root/wa/call_facts.db` (what each recorded call said), both live since this morning (S1447, S1448), are in no backup.

**The change.** Two source lines at the end of `SRC_FILES` in `/root/state_backup/clinic_state_backup.py` (41234252 -> 813b4f22).
S861's kit, two stores. No service restarted, no page changes; the nightly runs at 01:50 as before.

**The installer** proves both stores present and sound first (a missing source would refuse the whole night, FATAL 41), walks the
file on made-up stores (17/17; the control red), places it, then runs the backup's own `preflight` (nothing shipped). If that
fails, or does not show both stores taken and sound, the old file goes back.

**Install:** `publish S1460`. **Undo:** `bash /root/deploy/repo/deploy_kits/S1460_CALL_STORES_BACKUP/install_S1460_CALL_STORES_BACKUP.sh --undo`
**Read next:** the 19-Dec bundle for the pin.

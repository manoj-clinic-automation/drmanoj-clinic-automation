# S1557_UNUSED_TO_ARCHIVE -- clean-up step p11: unused files to the archive (the parent, S758, 23-Dec-2026)

35 `.py` files that nothing on the server names (no import, no cron line, no service, no script, no running process)
are MOVED -- never deleted -- to `/root/_archive/S1557/`, each under its own folder name. Nothing is restarted;
nothing he sees changes.

- What moves: three old portal copies (S139, S158, S159) . ten one-time portal patchers (S222-S225) . one-time jobs
  (swap_key_s701, replay2_s897, seed_take, backfill_wa_media, insert_call_proxy) . probes (waba_*, peek_*, trace_s698,
  check_link) . finished reports and tools of S179-S238 (finance_identity, finance_import_medical, anomaly_baseline,
  clinic_upi_report, ledger_statement, ledger_reconcile, prune_backups, plan_followups_from_xlsx) .
  `/root/wa/staff_ledger.py` -- the stray v3.1 copy of S156; the live ledger is `/root/staff_ledger.py` (v4.5), and no
  module can reach the stray copy (no script in /root/wa imports the ledger; every reader puts /root first).
  The full list with md5: MOVE_LIST.md5.
- What stays (hand and restore tools): RUN_AT_TIME.py, NEGATIVE_CONTROL.py, portal/portal_setup.py, portal/ring_setup.py,
  portal/ring_agents_build.py. Not touched: /root/assetapp (the Scan App's), /root/finance/spine (Sanjeevni's).
- The box is re-checked at [3/5] before anything moves; one name found in live code = nothing moves. Not counted as users (v2, after the 06:52 stop): /root/_retired, /root/_to_delete*, old one-time patchers (patch_*_sNNN.py) and dated backup copies (*BACKUP*).
- A second copy of the 35 files: the 23-Dec code bundle, and
  D:\Downloads\ClaudeCowork\03_WORKING_PAPERS\S758\S1557_archived_files.tar.gz (on his PC, not in the repository).
- Proof: walk_s1557.sh (23 green) on the 23-Dec bundle's whole tree (live shape): install, again, undo, re-install; controls red:
  a cron line naming one, a script importing one, a changed file, a half run, forced red at [4/5] and [5/5].

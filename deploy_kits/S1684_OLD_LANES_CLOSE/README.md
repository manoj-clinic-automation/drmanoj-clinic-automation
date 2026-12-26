# S1684_OLD_LANES_CLOSE — the parent, S799, 26-Dec-2026 (his YES 21:03 IST)

A data step on finance.db (D12 §3 C), no code placed, no restart. Closed WITH A REASON, never deleted:
19 `recon_exception` 'return_flagged' (superseded by the Returns desk and the approvals queue), 10 'clinic_holiday' (no counter sheet
on an off day), 2 Sunday `clinic_money_flag` 'not_filled' (27-Sep, 18-Oct; reconciled, so `sync_flags` never re-opens them).
Left alone: the September–October money flags (his word not given) and `docterz_vs_upi` (his parking, D996).
finance.db backed up first (sqlite backup, integrity read back); the undo file is written before the change.
Rehearsed on a copy: dry 10 / 19 / 2 · applied, 0 left · a second apply refused · undo 31 of 31 · back to 73 open.
Install: `publish S1684`. Undo: `bash /root/deploy/repo/deploy_kits/S1684_OLD_LANES_CLOSE/install_S1684_OLD_LANES_CLOSE.sh --undo`
**check: money-flags.**

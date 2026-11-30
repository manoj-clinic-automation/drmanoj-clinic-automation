# S565 — the bill-wise statement from the 1st, independent of Amir's month-end export (D1156) — DESIGN, no build

Owner's word 30-Nov 10:37 (D1156). Mock-up: https://claude.ai/artifact/C6ynKK3e7wojVxjNcUuG63 artboards 5 + 5a (v 1796016283-4b25).

## Facts (30-Nov 03:19 db copy, VM only, counts only)
- Amir sends month-to-date BILLWISE + ITEMWISE reports every 3–4 days (Nov: 04, 08, 11, 14, 19, 22, 25). The newest covering Nov is 25-Nov (01–25 Nov; bills to 23-Nov, 68 of them).
- A bill reaches the system a median 2 days after its date (Oct max 10, Nov max 6).
- October: all 82 bills held by 29-Oct (first_seen); no bill added afterwards. The whole-month report (taken after month end) reached the server 11-Nov; the month was finalised 20-Nov. A 1-Nov start would have had the same 82 bills, 10 days earlier.
- After the month ends no routine export covers it again; only the month-end report does. The bills of the last days (Nov: 24–30) exist only as scans until then.

## Decision (technical, stated, not put to him)
1. Version 1 is made on the 1st from (a) the month's live bills held now (purchase_app.EFF_BILL) and (b) the month's pharmacy scans with no Marg bill (unentered_scans, the second scan out), as rows marked 'from the scan'. The version signature includes (b). Readiness no longer needs month_export: stage 'not_ready' only while the month has not ended.
2. When a bill-wise export for the month arrives (the month-end one), a new version; the server compares, not reception: a row equal to the version reception finished on → nothing; a 'from the scan' row now a Marg bill with the same dealer, bill no and amount (NOISE_P) → counted as matched (carried tick); a Marg bill that differs from the scan reception ticked → an automatic mark on Amir's card (kind amount/bill_no/date/dealer, paper = the scan's figure); a Marg bill never seen (no scan, not in v1) → back to reception for that bill alone (_recheck as today).
3. 'Proved' = month_export(month) present (taken after the last day) and the newest version made after it. step1_done needs proved + rec_done + darpan_ok + no open mark. The lock / NEFT gate waits for 'proved' only; gate line: "Marg's month-end bill-wise report has not proved the list yet (Amir)".
4. Amir reminded on his card from the 3rd if the month-end report is not in.
5. Files: purchase_statement.py (settle, current_rows + scan rows, _recheck carried ticks, gate_reason, payload/print 'from the scan' group), amir_day.py (the reminder line). Sanjeevni's own; no other project's file.

Waits his ok on the mock-up.

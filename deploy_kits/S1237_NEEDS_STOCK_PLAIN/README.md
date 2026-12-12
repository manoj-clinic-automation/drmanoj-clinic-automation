# S1237_NEEDS_STOCK_PLAIN — the stock lines of Needs you, made plain (Sanjeevni session 670, 12-Dec-2026)

His issue m_1eud_sanj (07-Dec); his OK 18:18 12-Dec on mock-up https://claude.ai/artifact/Y7LdbbBnQVNLppBfqns8ua.

- Below-zero items → one line: "Below zero: 3 items — not ordered until counted: KNEE IMMOBILIZER M TYNOR · L S BELT CONT GRAY UNISON L, XXX".
- Darpan's counts → one line, only the differences: "Darpan's counts: 2 differ — FLEXURA D 1 strip short (12-Dec) · SOLOPOSE 0.25 1 tab extra (09-Dec)".
- A voucher Marg disagrees with → "Marg entry differs: KT ROS DT — Marg took 1 strip more than voucher 9" (its "open here" panel kept); the Stage summary folded away while voucher lines stand.
- "Self-check: look at …", "Report needed: Marg Stock Issue + Stock Receive — to confirm Amir's 2 fixes (…)", "Full count due since 06-Nov — Amir to pick a Sunday", "36 items differ Marg vs shelf — already on Darpan's count list, nothing for you".
- Every other line untouched. A merged line marked Seen stays seen.

File: `finance/sanjeevni_approvals.py` cb654722 → 4943215d — one block appended. On the 12-Dec copy: 35 lines → 31.
Walk 13 cases; old file red (control); mutants m1 (Stage line not folded), m2 (voucher words reversed), m3 (Seen ignored) each red.
Undo: `bash /root/deploy/repo/deploy_kits/S1237_NEEDS_STOCK_PLAIN/undo_s1237.sh`

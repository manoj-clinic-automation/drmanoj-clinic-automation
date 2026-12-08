# S1184_OTHER_DEALER_FIX — Sanjeevni S653, 08-Dec-2026 — F-2063

`order_flow._other_dealer` read `purchase_line.supplier`, a column that table does not have. Every call failed quietly and answered "no other dealer", so on his Purchase orders page the **Order from X** button on an out-of-stock / short medicine was never drawn, and its door always said "No other dealer has billed this medicine".

`finance/order_flow.py` 2f02c7bb → TO: one block at the end — the same rule (the dealer who billed the medicine most recently, other than the one it was ordered from), read from `supplier_norm`. Nothing else changes; no setting.

On the 08-Dec copy: 8 of 112 medicines ordered since 1-Nov have another dealer in Marg (e.g. DFO MR, BRUTAFLAM GEL → L.K. DRUG HOUSE); today's team lists hold one row, with no other dealer — so no button appears today.

Walk 4/4 (oracle by SQL), control 1/4. Undo: `bash /root/deploy/repo/deploy_kits/S1184_OTHER_DEALER_FIX/undo_s1184.sh`.

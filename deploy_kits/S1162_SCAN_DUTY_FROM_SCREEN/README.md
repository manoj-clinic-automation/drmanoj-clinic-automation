# S1162_SCAN_DUTY_FROM_SCREEN — "Bill scan karna hai": the duty counts what her screen shows

**Sanjeevni session 644 · 07-Dec-2026 · his 09:54 IST: "do it now if possible" (the duty said 5, her screen showed 4).**

The duty's Marg-bill half was the duty map's own SQL. Her screen leaves out the bills of the suppliers whose bills he confirms himself (S749, `purchase.owner_confirm_suppliers` — RAVI MEDICAL AGENCY), unless he asked for the scan; the SQL could not apply that rule (it matches supplier names in Python), so RAVI's bill of 05-10 (Rs 4,710) was counted for reception though her screen never lists it. Her screen and the SQL differed on other bills too (on the 07-Dec copy: bill 722 on her screen, not in the count).

With this kit the Marg-bill half and `since` are her screen's own list (`porders_s454.scan_lines`, kind `marg`, the counted months), written every 5 minutes as the row `reception.bill_scan_bills` of `order_flow_due`. The list is read on a copy of the database in memory (its code writes setting defaults when it opens), so the database file is never written by it. Any fault: the row is taken out and the map's old SQL counts.

| file | from | to | what |
|---|---|---|---|
| `/root/finance/order_flow_due.py` | f0bcdf69 (S1161) | `TO_PINS` | + `s1162_bills` and the row `reception.bill_scan_bills` |
| `claude_code_briefs/DUTY_MAP.json` (the parent's, PLANNED) | v30 50d0bbe8 | v31 `TO_PINS` | bill_scan's Marg-bill half and since = `COALESCE(the row, the old SQL)` — by the git pull; safe before the install; `aaj_seed.py` untouched (its piece is in the order half) |

**Proof:** walk 9/9 twice on the 07-Dec copy (the duty = every line her screen shows; since = her oldest bill; no row = v30 exactly; the database file unchanged by the read); control on the live files 6/9 red; two mutants killed; rehearsal on a made-up root.
Undo: `bash /root/deploy/repo/deploy_kits/S1162_SCAN_DUTY_FROM_SCREEN/undo_s1162.sh` (the row out, the file back; map v31 without the row is v30's count).

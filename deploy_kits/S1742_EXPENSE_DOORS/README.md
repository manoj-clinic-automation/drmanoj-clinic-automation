# S1742_EXPENSE_DOORS — the Scan App, session 826, 30-Dec-2026

**Why.** His single-source ruling (D1768): one table holds every expense, read nightly from each owner. The parent asked the Scan App for
three read-only doors (`messages/parent_S824_to_scanapp_expense_doors`); his "Build", 16:17.

**The doors** (the owner's sign-in, the `/xray/api/fy` gate; every `_p` figure in paise; a wrong month 400, a missing part 503, any error
500, always `ok:false` — never a quiet zero):

`https://followup.dr-manoj.in/scanapp/procroom/api/fy?ym=YYYY-MM`
→ `{ok, ym, this, unit, rows:[{ym, bought_p, slips, no_rate}]}` — the financial year of ym, to this month; the Procedure room's own "Bought".

`https://followup.dr-manoj.in/scanapp/papers/api/lanes?ym=YYYY-MM`
→ `{ok, ym, this, lanes:[{lane, unit, paid_p, unpaid_p, n, no_amount}], apart:[{the same, why}]}`
lanes: consumables · stationery (a supplier not on the statement list) · repair_maintenance · pathology · mk_expense; units: clinic · lab ·
sanjeevni · mk · bhawna. There is no lane of contractors: their work is a repair & maintenance job, for the unit it was done for.
`apart` is never to be added: procedure_room, xray, stationery_statement (another door counts them); construction, equipment_new,
implant_stock (no month's expense); diesel (inside his electricity figure); pharmacy_expense; personal; to_sort. `n` counts the papers and jobs, credit notes
included (negative); `no_amount` those whose amount is not read yet.

`https://followup.dr-manoj.in/scanapp/stationery/api/month?ym=YYYY-MM`
→ `{ok, ym, this, rows:[{supplier, unit, paid_p, statement, statement_id, bill, basis, paid_on}], waiting:[{…, due_p}]}` — a statement's side
counts in the month its payment was recorded; `basis` bill · lines · part (some rates missing).

**Files.** NEW `/root/assetapp/expense_doors.py` · `/root/assetapp/asset_register.py` 7e8d8589 → TO (one guarded block at the end). assets.db is
opened read-only by the doors. No page, switch, table or audit line.

**Proof.** `walk_s1742.py`: a made-up month to the paisa; the lanes and what stands apart add up to The month's own grand total; R&M equals
his R&M view; the database unchanged; the owner only; twelve pages byte for byte; the control red; five broken copies each caught.

## Install (the owner, in Termius)
`publish S1742`

## Undo
`bash /root/deploy/repo/deploy_kits/S1742_EXPENSE_DOORS/undo_s1742.sh`

check: crawl -- three new read-only addresses (JSON): /scanapp/procroom/api/fy, /scanapp/papers/api/lanes, /scanapp/stationery/api/month.

# S1107_BILL_NAME_MAP — the bill-name map widened + one reader (SJ-2)

Sanjeevni S618, 06-Dec-2026. S617_BUILD_SEQUENCE item 4 (SJ-2); S613_BILL_NAME_MAP_PLAN Part B v2 B1–B2, B8 (S617_PLAN_REVIEW).

| file | from | to | what |
|---|---|---|---|
| /root/finance/item_check.py | d3527b1f | 2d1b98e3 | the learner (11.2): from 10-Oct a paper need not have as many lines as Marg's entry — still one-to-one on quantity + rate, names akin; every kept pair noted once per bill in `s454_item_name_seen` |
| /root/finance/item_name.py | 8cf1987d | b4a486cf | `of_bill_line(con, dealer, printed)` — THE reader of a paper's line; `doctor_checks` gains MAP_CONFLICT / BILL_NAME_UNSURE |
| /root/finance/names_learn.py | a66bac35 | 228775ac | after the learn, the map's six new columns filled |
| NEW /root/finance/bill_name.py | — | d8472c8f | the reader's rule (map → Marg's own name → folded 'likely' → unsure), the fill, the two checks |

- `s454_item_name` widened IN PLACE: item_key · certainty · source · times_seen · first_seen · last_seen (A-D221: no new store).
- Readers NOT moved (SJ-3). purchase_app.py / scan_register.py NOT touched (A-D211). No crontab change; no service restart.
- [5/6] = the backfill: one names_learn.py pass on the live data, then the two checks read once (counts).

Install (one line, VPS): see the installer's header. `DRY=1` first runs every gate + the walk + the control on copies.
Undo: `bash /root/deploy/repo/deploy_kits/S1107_BILL_NAME_MAP/undo_s1107.sh` (the columns, the seen table and learnt names stay).

Proof (VM, 06-Dec copy + a made-up assets.db carrying the bill check's real readings + a spine rebuilt from MargArchive):
walk 12/12 · control 7/12 red · 3 mutants killed (date gate, ambiguous fold, conflict by name) · rehearsal 9/9.

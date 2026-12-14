# S1316_SALE_ATTRIBUTION_SETTLE — unnamed pharmacy bill lines settled by his rules (Sanjeevni S687, 14-Dec-2026)

AF-42 of the 14-Dec weekly audit; HIS decisions 07:26–07:31 14-Dec (relayed by the parent's S697) and his 'go' 07:38. A Marg bill line
with no clinic ID that the D355 ladder could not name waited in `sale_item_review` for a person: 214 lines on 81 days kept 76 days'
`line_sum_vs_day_total` open. Now each is SETTLED where it is parked, in this order:

1. no phone last-4 on the bill → **counter sale** (WALK-IN)
2. the last-4 and the given name fit ONE patient → **that patient** (`last-4 + first name`)
3. the last-4 belongs to ONE family (`mobile_fp`) → **that family**, the buyer as a member (booked to its most recently visited member)
4. several families share the last-4, ONE visited within 7 days of the bill → **that family**
5. else → **counter sale (unsure)** — for the weekly review (`finance_ingest.s1316_unsure(con, since)`), not on Darpan's list

Settling = a person's 'assign' (finance_app `api_resolve_line`): one `sale_item` booked, the review row kept and resolved
(`resolved_by 'S1316: <rule>'`, the buyer's name stays on it), the booking recorded in `s1316_booked` for the undo. Confidence 0.40–0.85,
below records.SURE_CONF 0.95, so none shows on a patient's own record unless a person verifies it. Pharmacy only, structured exports only,
lines with NO clinic ID only (a wrong clinic ID stays S1232's question).

- `finance/finance_ingest.py` 79ba701f → TO (TO_PINS.md5). The module's own selftest: 54/56 as before (the same two S1232 rows).
- The data step at [5/6] (14-Dec copy): 214 lines — counter sale 165 · first name 7 · family 22 · family by visit 3 · unsure 17;
  line_sum open 76 → 0. finance.db is backed up first (`finance.db.bak_S1316_<time>`).
- Walk 17 (S1 data step: rules, nothing the money reads moved, all line_sum closed, idempotent, the undo exact · S2 a made-up day through
  ingest_day, each rule, a return, a wrong clinic ID untouched, identical money/labels/non-cash/questions to the old file · S3 the switch ·
  S4 OCR / lab / clinic-ID guards and a fault leaving the line open); old file 14 red; mutants m1–m5 each red.
- Switch: setting `ingest.s1316_settle` = 0, or `/root/finance/_off/S1316_OFF`.
- Undo (data first, then the file): `bash /root/deploy/repo/deploy_kits/S1316_SALE_ATTRIBUTION_SETTLE/undo_s1316.sh`

# S1380_RETURN_SLIP_ONLY · Sanjeevni S714 · 15-Dec-2026

His 18:25 "ok" to B. The Vaapsi Desk (`/finance/returns/desk`) keeps only the return slip.

- **Off the page:** the questions list ("jaankari": shelf counts, name / ID mismatches, returns with no patient). 7 answers ever, the last on 08-Oct; an answer changed nothing.
- **On top:** his rule -- no money back without a printed slip.
- **Kept:** every row (`identity_dispute`, `stock_spot_check`, `jaankari_answer`) and the two api doors. A mismatch still marks its bill and clears when Marg is corrected.
- **Duties:** `darpan.desk_shelf_counts`, `darpan.desk_identity` retired in `DUTY_MAP.json` v36 (never due, no owner line). Both were already off in `aaj_seed.py`.

`finance/returns_desk.html` 4d6f2161 -> 6058a46f. No Python, no table, no restart.

Proof: `walk_s1380.py` 12/12 (a whole slip on a copy: made, one medicine refused, settled, another cancelled), old page 2 red; `walk_s1380.js` 8/8 in jsdom, old page 3 red.

Known, not changed: 0 slips had ever been made up to 14-Dec, and nothing yet pairs a slip with Marg's credit note (S214's "kit 2").

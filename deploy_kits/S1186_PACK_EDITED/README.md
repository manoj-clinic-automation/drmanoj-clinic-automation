# S1186_PACK_EDITED — Sanjeevni S655, 08-Dec-2026 — S653_PACK_STRENGTH_PLAN kit E3, by his rulings of 08-Dec 06:42–06:48 (S654_PACK_EDIT_RULINGS)

**What it does:** when a medicine's pack is changed in Marg under the same name (Marg's daily stock export shows a different pack count from one day to the next — a label-only change is ignored), the case is judged once and raised once on the S1185 alert road:

1. **A new medicine's first entry corrected** (first Marg purchase bill at most 30 days before the edit) — accepted: one information line in his three places (no push, no staff step); a Marg stock jump of the same item on the same days is closed on the Marg watch as this correction, not a loss. **Live today: POWERGESIC 200 PATCH 1 → 2 (first bill 18-09, edit 06-10); stock jump 05–07 Oct, Rs 355.68, closed.**
2. **An established medicine edited in place** — him + Amir, the LINVIZ way: Amir's Marg step (no button) closes only when Marg shows the old item back at its old pack and a new item at the new pack. Putting the old pack back is recorded, never a new alert.
3. **Never bought in Marg** — him only: Accept, or Ask Amir to check (Amir's tap step only on that tap).

The scanned dealer bills carry no pack column (B-0118 JP21965 read 08-Dec: Pack "—"), so "on a dealer's bill" is read from Marg's own purchase bills. Edits before 01-Oct are not raised (LINTIDE 145 MCG, 03-Sep, stock 0, left out).

**Files:** NEW `finance/pack_edit.py` only — no existing file changed. Settings `pack_edit.on` / `pack_edit.since` / `pack_edit.new_days`; `pack_edit` added to `alert.kinds`. One crontab line `# S1186_PACK_EDIT` (every 30 minutes). Reads: `pharm_alert.py` fc18b7fe, `marg_hand_change.py` 8f3c268a, `owner_notice.py` 117b04fc, `owner_book.py` 7671f75b.

**Proof:** walk 26/26 on the 08-Dec copy (POWERGESIC case 1 with move 5; made-up case 2 through Amir's Marg step and the put-back; made-up case 3 through Ask Amir and Accept; the switches; label-only and before-since edits); control 3 of 3 mutants red; rehearsal on a made-up root: forced reds at [4/6] and [5/6] put back, install → undo → install again green.

Undo: `bash /root/deploy/repo/deploy_kits/S1186_PACK_EDITED/undo_s1186.sh`

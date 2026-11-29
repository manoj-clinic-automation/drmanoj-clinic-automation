# S991_GHOST_LINE — kit S991 · 29-Nov-2026 · Sanjeevni session 554 · F-1789

**What it fixes.** The purchase store re-dated a line by following its bill's (supplier, bill number) wherever that went. DEEPAM PHARMA's
August bill 502 (18-08, Rs 10,641, ROSIKA FORTE 50) was first keyed under MANNAT PHARMA in Marg and corrected to DEEPAM by 04-Sep (F-1243).
One bill-item-wise copy of its ROSIKA FORTE line stayed under MANNAT; when MANNAT's own, unrelated bill 502 (20-11, Rs 3,326, TRAMATEE)
arrived, the re-date carried that line onto 20-Nov — 81 days outside the August report it came from. The owner (12:00 IST 29-Nov):
MANNAT never supplied ROSIKA.

**Measured first (29-Nov copy + every bill-wise / supplier-wise export since April, 63 files):** no true reuse of a bill number by one
supplier; 29 bills whose date Marg itself changed by a few days between exports (the same bill, rightly followed); exactly ONE line in
5,715 dated outside its own report's period — this ghost. Its export (the Aug bill-item-wise of 04-Sep) is superseded, so the line was already out of every figure of record; no month's
figures move, the record itself is put right. Readers that list lines with no export filter (hub_panels 238, order_flow, order_s778,
stock_app 6304, scan_register 2332) are a separate backlog item.

**The change** (`/root/finance/purchase_app.py` 12d7516b → 9a5d5cd7, one block at the end):
- the re-date (and the supplier link of a line with no supplier) never puts a line more than 7 days outside its own report's period;
- a NEW line is never given a bill date outside its report (`_date_for_line`): the row's own date, or undated;
- `s991_repair()` puts each such line back on the ONE live bill of its number inside its period (its own supplier first), recorded in
  the new table `s991_fix`, audited, the S989 marks re-set; `s991_check()` counts.

**Install:** the one server line in the installer's header (`DRY=1` first runs every gate and the walk on copies, nothing written).
**Walk** (`walk_s991.py`, 12 checks): the real rows (the repair, every other month unchanged, only the moved line changed, no double, the
undo record, a later push moves nothing) and made-up 2027 rows (a January line whose number reappears in April stays in January; a re-date
inside its report still happens; the CONTROL: the old re-date makes the jump). The control on the FROM file goes red (G0, G8 and G11: its re-date makes the jump and gives a new line the April date; 2/5). The repair is pinned: any plan other than line 1019 to DEEPAM 502 18-08 writes nothing.
**Undo:** `bash undo_s991.sh` — the file back, the line back where it was.

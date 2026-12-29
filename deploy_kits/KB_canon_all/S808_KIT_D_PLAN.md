# S808 · KIT D — HIS ORDER SECTION WRITTEN CLEAN — THE BUILD PLAN (Sanjeevni, Fable 5.1, 29-Dec-2026, 12:1x IST) — FINAL on his "ok" 12:13 IST

**Plan v2.1 step 5, file 2 (S760_RESTART_PLAN B5). Mock-up FINAL: https://claude.ai/artifact/DhD6ViNUeWZ1c22kX187Kd (his "ok" 12:13).** The build is OPUS's, in a fresh Sanjeevni chat; the kit number is taken from the board at the take. Darpan's tab, reception's cards and the pushes are NOT changed by this kit.

## 1 · What he OK'd (the four artboards)

1. **His section on an ordinary day, before the OK** — the day's list by dealer, each dealer a heading + a table: Medicine · **Marg stock** · Lasts · Order (− qty +) · Why · ×. Header: "1 · System medicine order — dated dd-mm-yyyy · weekday · made hh:mm (· made again hh:mm) · folds to one line after the OK"; right: the state chip ("Not OK yet — nothing has gone to any dealer"), Print order sheet, **OK — send to reception** (two taps: first tap arms "Tap again to send to reception" for 4 s, no dialog). Under the header **the day's road in ONE line** (blue): "no Marg sheet from Darpan today — his OK or yours sends this list to reception; until then nothing goes to any dealer." Chips: n medicines · n dealers · Changed: Darpan n · you n · Optional n · ticked n · the Marg-stock legend. Filter chips: All lines · Changed · Out or low (3 days or less) · Old, goes once · Optional · find box. "+ Add a medicine" (search by three letters, hits show Marg stock + days of cover, the dealer picked by itself — as S1010). Right column: Old medicines — Darpan decides · Goes once · **Names to confirm** (the family ask of kit A, his Yes/No, as on his morning card) · After the OK. Below the list, folded: **"Today's order — how it came together"** (S1033's section: the came-by tiles, the last Marg-sheet match, the held items with Release, "✕ Close today's system list").
2. **The same section while the order is still on hold** (`sysorder.on` = 0): the yellow chip "Preview only — the system order is on hold", the road line in yellow ("reception orders from Darpan's Marg sheet, as now…"), the list read-only (no − / +, no ×, no OK). `/finance/porders/system-preview` opens this section (redirect); `sys_preview.py` retires with it.
3. **After the OK** — the section folds to one line: "✓ OK hh:mm by you/Darpan · n medicines · n dealers · changes", the road line green ("OK given hh:mm by … — the list is with reception; her 'WhatsApp sab ko bhejo' sends every dealer's message. Sent so far: x of n dealers."), the list opens on tap, Print, **Take the OK back** (two taps, only while nothing has been ordered from it — `order_road.undo`).
4. **A Marg-sheet day** — chip "Darpan's Marg sheet decides today", road line "Darpan's Marg sheet came hh:mm (n lines) — the cross-check is on his tab; reception orders from his sheet. This list runs beside it and is compared; no OK is needed here.", the "Side by side with Darpan's Marg sheet" fold (both / only his sheet / only the system) above the list; the list itself as artboard 1.

## 2 · The cells, and where each figure comes from

| cell | source (read only; nothing new computed in the page) |
|---|---|
| **Marg stock** — the bold figure, "16:5 strips" (strips:tablets, the pack's unit) | `stock_figure.figures(con, sp, names)` → `marg` (Marg's closing + the spine's movements after it) and `shelf` (where a count exists); the figure shown is the stock of record's own (the Stock check page's rule, D-series of the stock record): shelf where counted, else Marg |
| second line "Marg dd-mm" | `marg.as_on` (the capture's end day) |
| "+ N bought dd-mm, Marg entry pending" (orange) | `stock_figure.arrivals_open` / the book's 'arr' lines (S1148's words `Marg entry pending`) — the scanned bill not yet in Marg; counted in the bold figure as the record already does |
| "shelf counted dd-mm: n ✓" | the shelf's base count day and figure |
| "incl. old pack <retired member> n (packing) — sells out by itself, never ordered" | `med_names.family(con, item)`: `retired`, `shelf_by_member` / `units_by_member`; shown on the CURRENT member's line only; the retired pack never has a line of its own |
| strength pair: the other strength's greyed row under the ordered one | `med_names` pack_pair: two names equal but for a strength number — shown side by side, read only, "not on today's list — its own figures"; never joined (kit A rule) |
| Lasts | `days_left` as now (`order_rules.days_left`) |
| Order − / + | `order_today._act` do:"qty" (writes `s997_set_qty`, audited in `order_proposal_edit`), as now |
| Why | the engine's `why` list, first two, as now |
| tags: in-between · pack family · strength · optional · old, goes once · added · qty change | as now (S1010 tags) + two new: `family` (current member of a family), `strength` |
| the road line | `order_road.tab_state(con, "owner", who)`: mode `system` (no sheet) · `ok` (OK given; `can_undo`, `sheet_after`) · a sheet day (`_global_source`/`road_of` = darpan + `sheet_today`) · held (`sysorder.on` 0) |
| "Sent so far: x of n dealers" after the OK | `supplier_msg` rows for the day's sent orders (read only) |
| Names to confirm | kit A's ask (`med_names` learn_families / the morning card's door), his Yes/No through the same door |
| how it came together · held items · Close | `order_sheetcheck` (S1033) doors `/finance/porders/api/today/s1033` GET/POST, as now |

## 3 · Files

- **NEW `order_owner.py`** (one clean file; the name is the builder's call) — mounts the owner section (`OWNER_HTML` + its script) and the doors `/finance/porders/api/today`, `/count`, `/items`, `/act`, `/today/s1033`, and `/finance/porders/system-preview` → redirect to `/finance/porders/flow#today`. Reads `order_rules`, `order_road`, `order_sheetcheck`, `stock_figure`, `med_names`, `supplier_msg` by import, writes only through their existing functions. The script: the S1005/S1010 pattern (fetch the reader, draw, two-tap `s1005two`), one table per dealer, no dialog anywhere.
- **`order_today.py`** c50b2390 (1,751 lines, S1005 + S1010 + S1027 + S1033 blocks): the owner half (OWNER_HTML, the S1027 patch table, the S1033 appended html, `owner_section_html`, `init`'s owner doors) moves into the new file; Darpan's reader (`_payload` viewer darpan, `sheet_html`, the pushes, `tick`, `needs_you_lines`) stays — written once, no patch chain (rule 0.2 of plan v2). `order_flow.py`'s `_s1005_insert` points at the new file's HTML.
- **`sys_preview.py`** 6862195c retired (its route served by the redirect); `owner_book.py`'s S1565 mount block removed.
- **`order_road.py`** 1f0d4b96 and **`order_sheetcheck.py`** 5256541d: NOT changed (read as they are).
- `porders_s454.py` 3d06baef: NOT changed by this kit (step 5 file 3+, parked).
- Read every file WHOLE from the newest bundle before writing (F-472); pins at the take.

## 4 · Proof before it reaches him

- Walk on a copy: the four states (held · system day before the OK · after the OK · a sheet day) drawn from the copy's own days (23-Dec held, 28-Dec and 29-Dec lists); every line's Marg-stock figure equal to `stock_figure.figures` for that item on that day; the family line's "incl." figure equal to `family()`'s retired member; the strength pair present for POWERGESIC 100/200 and absent for every non-pair; − / + writes one `order_proposal_edit` row; the OK calls `order_road.ok` exactly as `order_today._act` did (byte-equal outcome on the copy); undo likewise; the S1033 doors byte-equal old vs new; Darpan's `/finance/darpan/kal#order` payload byte-equal old vs new (the kit does not touch his tab); control red (a wrong figure, a missing dealer, a dialog in the script → red).
- Chrome walk of his page at 1366 and at phone width (390: the tables scroll in their box, the right column stacks under).
- Rehearsal: dry / install / again / undo / drift; `check: crawl` + the S1033 doors.
- Installed by his `publish S####` (Termius) + the PC fallback line. Undo = the files back + the S1565 mount back.

## 5 · What stays for kit E (the restart, B6)

`sysorder.on` 0 → 1 and `sysorder.push` 0 → 1 by his one server line, after kit D is live and one day's list has been read beside Darpan's sheet. Nothing in kit D flips a switch.

*S808_KIT_D_PLAN · Sanjeevni · Fable 5.1 · 29-Dec-2026 · FINAL on his ok 12:13 IST · the build on Opus in a fresh session.*

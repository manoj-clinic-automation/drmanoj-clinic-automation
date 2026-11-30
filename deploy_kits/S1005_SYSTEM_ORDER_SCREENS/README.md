# S1005_SYSTEM_ORDER_SCREENS — kit S1005 · 29-Nov-2026 · Sanjeevni session 564 · K-B2 of S558_KB_DESIGN (D1150) · F-1804

**What it does.** The system's own medicine order of the day reaches the two people who decide it, as the owner set it on mock-up v1
(`https://claude.ai/artifact/4uZBGtGtmWGSokxCptE2kk`, his "Ok, proceed to build now" 17:24 29-Nov):

- **His Purchase orders page** (`/finance/porders` → `/finance/porders/flow`): the TOP section *"System medicine order — dated dd-mm-yyyy"*
  — status chip and **Make final** (two taps, no dialog), chips (medicines · dealers · changed by Darpan / you · optional ticked · old
  medicines waiting Darpan's decision), the shelf line (*Marg to dd-mm + N scanned bills (dealer dd-mm …)*), one fold per dealer with
  Medicine · Shelf · Lasts · Order (− / +) · Why · ✕, optional rows with a tick, **Add a medicine**; a side column (old medicines Darpan
  decides — read from the D1053 one list; goes once; after final); *Side by side with Darpan's Marg sheet*. Once final it folds to one line.
  Everything his page drew before stays below it, byte for byte (the walk proves it).
- **Darpan's "आज का ऑर्डर"**: under the D1053 one list (which still decides), *"सिस्टम मेडिसिन ऑर्डर — दिनांक …"* — − / +, ✕, the folded
  "ज़रूरी नहीं" ticks, "+ दवा जोड़ो", "सिस्टम सूची पक्की करो" (two taps). No *Why* reaches his screen (S593).
- **Either makes final** (D1137). **Until the switch (K-C) the final is a shadow final**: kept in `order_sysfinal` (a snapshot), compared,
  nothing else — reception's WhatsApp still follows Darpan's Marg sheet. After a final the list takes no edit.
- **His portal home**: one box in the top strip — *System order · not final / final hh:mm* with the count (the parent's `portal.py`, the box
  only; PLANNED on the board, D646). **The Hub**: *System medicine order — today* first under Go to › Orders; a Needs-you line when the list
  is not final after 11:00. **Pushes, to him only**: the list is ready (from 09:00) · not final at 11:00 · made final by Darpan — each opens
  `https://followup.dr-manoj.in/finance/porders#today`.
- **F-1804 settled** (his ruling: no empty or held zero-line rows; mirror S644): a dealer's row that the day's re-make did not make again is
  marked *not on the newest list* on both screens; he may **Drop its old lines today** — the stale row(s) is set *held WITH its lines* (never emptied,
  never deleted), audited in `order_sysorder_act`. Darpan cannot drop.

Every edit goes through S997's audited doors (`order_rules.s997_set_qty / s997_remove / s997_tick / s997_add`, logged in
`order_proposal_edit`); the last line of a dealer stays (S644). The engine's cadence is not touched. Switch: **sysorder.on** (1); 0 = not
drawn, every door 409. Settings `sysorder.push`, `sysorder.push_to` (manoj), `sysorder.ready_at` (09:00), `sysorder.remind_at` (11:00),
`sysorder.owner_logins` (manoj), `sysorder.darpan_logins` (darpan — only these work the list on Darpan's tab), `sysorder.stale_gap_sec` (60). A held row (the engine's or his drop) is drawn read only and counted nowhere.

**Files** (FROM → TO in `TO_PINS.md5`): NEW `/root/finance/order_today.py` · `order_flow.py` 0ee59a55 (an appended block: the page's
view wrapped after init, the doors mounted) · `darpan_kal.py` 52b55b93 (an appended block: the payload's `sysorder`, POST
`/finance/darpan/kal/api/order/sys`, staff only) · `darpan_kal.html` be840dbf (the section, the hook in `d1053Render`, the add sheet
reused) · `finance_ui/finance_approvals.html` a1a855bb (Go to) · `sanjeevni_approvals.py` e194c0bb (Needs you) · the parent's
`/root/portal/portal.py` 4bb0b96a (the box, its relayout, a five-column strip at desktop width). Read only, pinned: `order_rules.py`
280c79d9 · `order_d1053.py` 9d65cf0a · `order_sheet.py` c2d599d3 · `porders.py` daf6f92b · `porders_s454.py` 25d9767d.
The crontab: one line `# S1005_ORDER_PUSH` (every 5 minutes 09:00–20:55, Monday–Saturday; a push no phone took is tried again at the next tick; the final push goes from the cron, never the web service — F-767). New tables: `order_sysfinal`,
`order_sysorder_push`, `order_sysorder_act`. Built by `make_s1005.py` + `make_portal.py` from `blocks/` on the FROM bytes (exact, counted anchors).

**The proof.** See the close for the figures: `walk_s1005.py` on a copy of the 29-Nov database (25-Nov spine), the 30-Nov list made by
`prepare_day` as S997's live check, twice; the control on the FROM files red; without node the drawn-page checks are skipped and the walk
still decides; `rehearse_s1005.sh` on a made-up root.

**Install:** the one server line (`DRY=1` first runs every gate, the walk and the control on copies):
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1005kit && \cp -rp /root/deploy/repo/deploy_kits/S1005_SYSTEM_ORDER_SCREENS /tmp/s1005kit && bash /tmp/s1005kit/install_S1005_SYSTEM_ORDER_SCREENS.sh`
**Undo:** `bash undo_s1005.sh` (the six files back, order_today.py aside, the line out) or `sysorder.on = 0`.

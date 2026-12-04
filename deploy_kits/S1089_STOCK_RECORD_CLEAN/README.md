# S1089_STOCK_RECORD_CLEAN — plan v2 step 3: one clean stock record on the one item list (Sanjeevni S610, 04-Dec-2026)

**His words:** "proceed with step 3" (06:39 IST 04-Dec) · mock-up https://claude.ai/artifact/3QE8Q99knqzNDymdWmK7se "seems ok" (06:21) · "3 waiting change to 3 purchased (marg entry pending)" (06:34).

| file | from → to | what |
|---|---|---|
| `/root/finance/stock_record.py` | eecd6dbb → TO | v2.0: a row only for a key the item list (`sp_item_current`, through `item_name`) holds; a counted spelling of a key Marg prints today is that row; a gone item at nothing leaves Stock check; a gone item still holding a figure stays, flag `gone`, words "not in Marg since dd-mm-yyyy"; S1040's waiting rule folded into `waiting_lines` (no wrapper). An older spine (no item list): the v1.3 rows. |
| `/root/finance/item_ledger.py` | 4a485ccd → TO | v2.0: the search lists one row per item by Marg's current name; an old spelling finds the item it became; the 10-Oct shared old keys never an item (a size Marg still prints under one stays); the figure = the stock record's (the key's rows summed) with "N purchased (Marg entry pending)"; gone names greyed last, "not in Marg since dd-mm", no stale figure; the item page: current name, old names one grey line, a gone shared key opens as the sizes it became; S975 folded into `counts` / `_count_entry` (no wrapper). |
| `/root/finance/data_doctor.py` | a493747c → TO | v1.2: GHOST_ROW spares a row marked `gone` (GONE_HOLDS, amber); LEDGER_GHOST through the ledger's own search; PAGE_FIGURE (red): an item Marg prints whose own name does not find it on the ledger with the record's figure. |

**Proof (VM, the 04-Dec 03:20 copy + a spine built from the PC's MargArchive, 476 readings):** walk 12/12 — record 394 → 392 rows, only KNEE IMMOBILIZER 14 M TYNOR and PREDNOSIS 8 (gone, at nothing) leave; the 392 others identical in every field; the shop's totals identical (Marg 20,172 · shelf 17,814 · waiting 3,826); a made-up count of THIO Q AP TAB kept and marked; the nightly check on the copy GHOST_ROW 2 → 0, LEDGER_GHOST 8 → 0, PAGE_FIGURE 0; 392 item pages render, outside the head card identical but one (LINVIZ 600: strips by its current 1*10 pack, two old spellings had forced plain units); history line on the renamed sizes; "30:0 purchased (Marg entry pending)" on TYRO BR. Control on the live files red 9/12; two mutants killed (gone rows kept → W02/W04; shared old keys listed → W08/W11).

**Moved to step 4 (rule 2 of plan v2):** the Hub arrival panel (`order_flow._marg_stock`) and the order list's stock (`order_rules` / `stock_figure`) read stock inside the order files step 4 rewrites; their switch to the record is made in that clean rewrite, not patched here. PAGE_FIGURE gains those pages then.

**Install:** his publish (`D:\dr-manoj-git\drmanoj-clinic-automation\PUBLISH_ALL.bat`) + one server line:
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1089kit && \cp -rp /root/deploy/repo/deploy_kits/S1089_STOCK_RECORD_CLEAN /tmp/s1089kit && bash /tmp/s1089kit/install_S1089_STOCK_RECORD_CLEAN.sh`
**Undo:** `bash /root/deploy/repo/deploy_kits/S1089_STOCK_RECORD_CLEAN/undo_s1089.sh`

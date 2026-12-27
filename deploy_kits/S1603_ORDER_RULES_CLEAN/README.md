# S1603_ORDER_RULES_CLEAN — the ordering engine written once (Sanjeevni S769, 25-Dec-2026)

Plan v2.1 step 5, file 1 = `S760_RESTART_PLAN` kit C. `/root/finance/order_rules.py` 1371589b → see `TO_PINS.md5`.

* **Written once.** The 37 kits' layers (S410 · S454 · S470/S593 · S644 · S704 · S940 · S994 · S997 · S1024 · S1027 · S1040 · S1053 · S1157)
  each defined one time: 41 redefinitions and every `_before_s###` chain gone (`plan()` was written four times). Built by
  `mk_clean_s1603.py` from the live file's own bytes — every unchanged function copied verbatim by name, the merged ones written out.
  The K-C shadow (`order_kc.swapped`, 09:12) keeps its one hook name, `_s644_shape_before_s994`.
* **One medicine under several Marg packs** (F-2397, F-2402, F-2132 engine half, F-2118): from `med_names.families()` only, each family
  is ONE line on the pack bought now — stock, on the way and sales summed in tablets, the lot the current pack's (else the old pack's),
  the first buy the family's earliest; a retired pack is never on the list. A new pack Marg lists before any closing holds it joins at 0.
  The line carries `pack_family` and one 'why'. Setting `order.families` ('0' = each pack on its own, exactly as before).
* **Windows retired (D1651):** "on the way" is the order book's alone (`order.on_order_days`, and with the tables engine
  `order.in_transit_days`, `order.engine_source`, gone; off his settings card). A spine that cannot be read gives an EMPTY plan that says why,
  never a list from the old tables. `order.old_show_days` is NOT retired: it is the red box's display rule (D669), which the goes-once
  guard mirrors from `order_s778.red_lines` — order_s778.py is not touched.

**Refuses until step 4 is closed** (three clean nights in a row from 25-Dec: ORDER_AGREE, FALSE_CARRY, MATCH_AGREE red 0).
The system order stays held (D1240): no staff screen changes.

Install (phone): `publish S1603` — or after PUBLISH_ALL.bat on the PC:
`cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/S1603_ORDER_RULES_CLEAN/install_S1603_ORDER_RULES_CLEAN.sh`
About five minutes (the walk runs old beside new on copies of the day's data and the spine).

Undo: `bash /root/deploy/repo/deploy_kits/S1603_ORDER_RULES_CLEAN/undo_s1603.sh`.

Proof (offline, Python 3.9.25, the 22–25 Dec copies with a spine snapshot): old beside new on 14 days, families off — every answer equal
(plan, interim, the due list, rules and words, Needs you, his state, prepare, the re-make, the four edits, the merge, the K-C shadow, the
night check's ORDER_AGREE) but the three retired settings; families on — only the family lines and their totals; FAMILY_ORDER 0 on the
new list (the old 2: ONKET DT, LINVIZ 600 6T). Walk 32/32 (control: the old file 8 of 12 red). 17 mutants, 16 killed (1 equivalent: the retired
pack's pace, removed by the collapse anyway). Installer rehearsed: the step-4 refusal, dry, install, again, undo, red at
[4/6] and [5/6] put back, drift STOP.

**27-Dec, after the first install run refused at [3/6] (P2 red, 6 OTHER — nothing installed):** the walk's own probe was at fault, not the engine. Its four edits went on the first open order row with two lines; on the server's data that row held a pack-family line, which the old engine lists as two lines and the new as one, so "the second line" was a different item in each and the edit answers differed (reproduced on the 27-Dec copy by forcing such a row: exactly those six). `probe.py` now edits the first such row with **no** family line (the same items in both); `cmp.py` counts the K-C shadow's `interim_n` with the totals that follow the family lines (one line instead of two). The engine (`to/order_rules.py` 477f4193) is unchanged. Re-proven on the 27-Dec and 25-Dec copies: families on 0 OTHER (28-Dec, 29-Dec, 26-Dec), families off 0 / 0; walk 26/26 static and units.

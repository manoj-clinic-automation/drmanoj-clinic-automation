# S1087_ONE_ITEM_LIST_V2 — plan v2 step 2: one item list, one name reader (Sanjeevni S608, 03-Dec-2026)

**His words:** OK on `S607_CONSOLIDATION_PLAN_v2` (09:24 IST 03-Dec) · "start the consolidation build here" (19:04) · his answers on the three
unsure names (19:5x): PREDNOSIS 8 → METHYL PREDNOSIS 8 is **not** a rename (he renames it back to PREDNOSIS 8 in Marg himself); THIO Q AP TAB
merged into THIO Q AP; I-FER 500 TAB a slip, ignored.

| file | from → to | what |
|---|---|---|
| `/root/finance/item_name.py` | NEW | `current_name(key)` / `name_of(text)` — Marg's current name; the self-join (one-to-one, same words, a later closing, never printed together, counted, the memory wins, a taken-back join never re-made); his answers (`item_name_answer`); the morning flag (a new 20/27-letter clash → a one-tap Marg job on Amir's card); the nightly step-2 counts |
| `/root/finance/spine/spine_build.py` | e981723d → TO | S1087.1: one derived table `sp_item_current` (each key's last printed name, its day, in_newest); no figure written |
| `/root/finance/data_doctor.py` | 7a1caae8 → TO | v1.1: UNSURE_RENAME · FLAG_OPEN · SALE_NO_ITEM through item_name |
| crontab `# S331_SPINE` (10-minute line) | replaced | evidence → **item_name join** → build → **item_name flags** |

**Proof (VM, the 03-Dec copy + the PC's MargArchive):** walk 23/23 — both spines identical table for table but the new name table; one
current row per key (973 keys, 392 live); the three 10-Oct renames joined (ANKLE BINDER FLAMINGO M → M FLAMINGO · TYNOR XL → XL TYNOR · KNEE
IMMOBILISER UNISON M → M UNISON), again → 0; the shop's newest total identical (393 keys, 20,172 units) and every move the same; the stock of
record 397 → 394 rows; the nightly check DOUBLE_ROW 3 → 0, GHOST_ROW 5 → 2, LEDGER_GHOST 10 → 8 (the rest is step 3's); undo takes every join
back and a taken-back join is never re-made; a made-up spine: same words printed together never join. Control on the live files red; two
mutants killed. Rehearsal on a made-up root (see `rehearse_s1087.sh`).

**Not in this kit (step 2, part B, next):** 2f — `sale_attribution.py` reading the evidence spine instead of `marg_spine.py` (his 93 discount
rulings mapped by key: 90 map, 3 sit on pre-rename orthotic names), then the S229 nightly build off after a week. The remaining ghost rows
and ledger ghosts (PREDNOSIS 8, KNEE IMMOBILIZER 14 M TYNOR, the 8 pre-rename ledger names) are step 3's (one stock record, the ledger on
`current_name`).

**Install:** his publish (`D:\dr-manoj-git\drmanoj-clinic-automation\PUBLISH_ALL.bat`) + one server line:
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1087kit && \cp -rp /root/deploy/repo/deploy_kits/S1087_ONE_ITEM_LIST_V2 /tmp/s1087kit && bash /tmp/s1087kit/install_S1087_ONE_ITEM_LIST_V2.sh`
**Undo:** `bash /root/deploy/repo/deploy_kits/S1087_ONE_ITEM_LIST_V2/undo_s1087.sh`

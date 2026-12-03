# SHELVED — NEVER INSTALL (S604 close, 03-Dec-2026, D1238): built as add-ons on files the consolidation plan rewrites; its findings carried into step 2 of S604_CONSOLIDATION_PLAN.md.

# S1086_ONE_ITEM_LIST — Sanjeevni, S604, 03-Dec-2026 (the owner's "go" 02-Dec 19:46 IST, D1232 step 2)

**What it does — one item list:**
- **NEW `/root/finance/rename_auto.py`** (cron `# S1086_RENAME_AUTO`, every 10 minutes 08–23 IST at :05, before the spine's build): a rename done in Marg is read from Marg's own closings — an old name the newest full closing no longer prints, counted on the shelf, and one new name first printed after it with the same words in another order — and joined by itself in the rename memory (`marg_item_rename`, planned_by `marg closing (S1086)`, done_by `auto`, verified), with an event and an audit line. One to one only; never twice; a taken-back join is never re-made. `rename_auto.py show` / `undo ID|all`.
- **`spine/spine_build.py`**: a size family is counted after the rules' own families — KNEE IMMOBILISER UNISON M (spelled with S) splits with its family L / XL on 10-Oct.
- **`stock_record.py`**: a gone name at nothing (counted 0, Marg 0, no partner, nothing waiting) is no longer a Stock check row (PREDNOSIS 8, KNEE IMMOBILIZER 14 M TYNOR).
- **`item_ledger.py`**: a gone name reads "not in Marg since dd-mm — renamed into …" (or "split into …") with the new names' links and no figure; a split size carries one line about its family's history before the split; the search list's figure is the stock of record's.
- **`data_doctor.py`**: G5 asks the ledger's own search list.

**On the 03-Dec copy:** joins ANKLE BINDER FLAMINGO M → M FLAMINGO · ANKLE BINDER TYNOR XL → XL TYNOR · KNEE IMMOBILISER UNISON M → M UNISON (F-1951). The nightly check on the copy: ghost rows 5 → 0, double rows 3 → 0, ledger ghosts 10 → 0 (the control on the live files stays red).

**Proven:** `walk_s1086.py` on the server at [3/6] on a copy (joins, the spine rebuilt from the live readings, stock totals equal on both spines, the record, the nightly check at 0, the ledger, undo, no other table changed); the control on the live files red. In the device VM (25-Nov spine snapshot, no readings, no flask): 12/14, the two reds environmental; the ledger mutant (no find wrap) killed — ledger ghosts 10. Rehearsal on a made-up root.

**Install:** `cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1086kit && \cp -rp /root/deploy/repo/deploy_kits/S1086_ONE_ITEM_LIST /tmp/s1086kit && bash /tmp/s1086kit/install_S1086_ONE_ITEM_LIST.sh`
**Undo:** `bash /root/deploy/repo/deploy_kits/S1086_ONE_ITEM_LIST/undo_s1086.sh`

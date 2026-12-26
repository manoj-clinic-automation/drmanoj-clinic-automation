# S1662_RM_WRITTEN_ONCE — the Scan App, session 789, 26-Dec-2026

**Plan card `c2b` — tidy-up 2 of 8** (`S724_CLEANUP_BUILD_PLANS.md` §A recipe, §B kit 2). One file: `/root/assetapp/rm.py`
b609989a → **8dad6c31**. **Nothing the owner, Shavez or reception see changes** — every R&M page, every form, the six reception
doors, the route table, the schema and the module's names are proven equal before it is placed.

## What was folded
- `init` (11 layers, S1059 … S1227) and `ensure` (5 layers) — each is ONE function doing the layers' parts in the order they ran,
  each part under `# was the layer over _init_…: <its note>`. The first layer's "tables not made → not mounted" return stays; the
  later layers' `if not MOUNTED: return v` lines are gone (MOUNTED is set once by the first layer and never reset). The S1150 loop
  that re-points the six reception doors runs where it ran. A check proves no layer reads as global a name another layer makes local.
- The other 22 re-bound functions (`_vctx`, `_ctx`, `menu_items`, `qgroup`, `quick_items`, `quick_save`, `page_main`, `sync_safe`, …):
  each name bound once; each earlier step keeps the name the step after it already called. The first `tile_line` (replaced by
  S1228's, never called) is removed.
- `TABLES` (three settings) — the final tuple once.
- The eight patched templates (`MAIN_TPL`, `JOB_TPL`, `QUICK_TPL`, `S1221_TPL`, `VEH_TPL`, `VONE_TPL`, `FOLDS_TPL`, `S1151_TPL`):
  their final text written once; their patch blocks gone; the ten `*_PLACED` flags kept, as `True` (what they were live); the
  anchors and edit lists that only those blocks read are gone (nothing outside the file read them).
- Names bound more than once: 36 → 2 (scratch names inside the `__main__` block's separate branches); lines 6,155 → 6,038.
- **Not in this kit:** F-1956 (an R&M job's "Paid?" and the desk's payment) — its own kit.

## The proof (`walk_s1662.py`)
The real app on one made-up root and one frozen clock: the live rm.py twice (noise) and the folded one once, with R&M off, R&M on,
and R&M with the vehicles, the quick log and the diesel on — about 2,100 probes each: every R&M page and every machine page for the
owner, Shavez, reception and no login (five query forms), the pages' own forms filled and posted, every POST door with the same
forms, the chain-end functions (six quick saves, the folds of each machine, the job form's defaults, the Sanjeevni refusals, the
model, the console line, the reception name), the database after each, the route table, the view names, the schema, the templates,
the flags and the mount marks. **GREEN: equal byte for byte in all three.** Control: `control_s1662.py` (the S1150 doors' part of
`init` dropped) goes red. Mutants (in the session): 52 — every `init` and `ensure` part, every chain step, TABLES, every template,
a flag — **all 52 red** with R&M on. S1613's walk (S1486's inside) 29/29 green on it; `rm.py --ensure` prints the same and makes the
same schema.

## Install (the owner)
After the publish, on the phone: `publish S1662`. Or the PC fallback:
`cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1662_RM_WRITTEN_ONCE/install_S1662_RM_WRITTEN_ONCE.sh`

## Undo
`bash /root/deploy/repo/deploy_kits/S1662_RM_WRITTEN_ONCE/undo_s1662.sh` — puts back `rm.py.bak_S1662_b609989a` and restarts the scan app.

check: none -- no new door, no new job; the doctor's existing checks (errors, crawl, sites) see /rm as before.

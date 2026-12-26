# S1656_STATIONERY_WRITTEN_ONCE — the Scan App, session 789, 26-Dec-2026

**Plan card `c2` — tidy-up 1 of 8** (`S724_CLEANUP_BUILD_PLANS.md` §A recipe, §B kit 1). One file: `/root/assetapp/stationery.py`
66bd2598 → **70960f84**. **Nothing the owner or the staff see changes** — every page, every save, the route table, the schema and the
module's names are proven equal before it is placed.

## What was folded
- `init` (12 layers, S568 … S1649) and `ensure` (5 layers) — each is now ONE function doing the layers' parts in the order they ran,
  each part under a mark `# was S1214: …`. The `view_functions` re-pointings keep their order; the `stk_numbers` / `stk_counts`
  mounts and the S1649 join guard stay last.
- The other 17 re-bound functions (`stock_page`, `many_page`, `s1214_model`, `stock_book`, `issue`, …): each name is bound once. Each
  earlier step keeps the name the step after it already called (`_s1214_stock_page_old` …), so the order of the work is unchanged and
  every name other modules read (`stk_books`, `stk_counts`, `stk_sets`, `stk_env`, `stk_give`, `stk_history`, `stk_numbers`, the app)
  is still there. The first `s1214_xrays` (replaced by S1364's, never called) is removed.
- `VERSION` (five settings → the last, "S1371"), `PLACES`/`PLACE_WORD`, `SETS_S1215`/`SET_WORD_S1215`, `ENV_PRINT_S1364` (500),
  `S1214_ON`: the final value once.
- The four cut templates (`S1214_STOCK_TPL`, `S1214_TOP_TPL`, `SETS_TPL_S1215`, `S1371_CHECK_TPL`): their final text written once;
  the cutters (`_s1214_stock_tpl`, `_s1260_cut`, `_s1260_top_tpl`, `_s1260_sets_tpl`, `S1371_CHECK_ADD`, …) are gone — nothing
  outside the file read them. Three try/except fall-backs (`PARTS_S1356`, `PARTS_S1371`, `S1357_DEMAND_TPL`) are guards, not layers,
  and stay.
- Names bound more than once: 35 → 3 (the guards); extra bindings 58 → 3; lines 6,057 → 5,925.

## The proof (`walk_s1656.py`)
The real app on one made-up root and one frozen clock, the live file twice (what moves between two equal runs is noise: three
tables other modules stamp with the real time) and the folded file once — with the switches off, all on, and all on but the one
page. 522 probes each: every stationery GET page for the owner, Shavez and no login (four query forms), every POST door with the
same two forms and the database after each, the functions each chain ends in (with a forced failure of the S1357 screen for its
fall-back), the route table, the view names, the schema, the constants and templates, the mount marks. **GREEN: equal byte for byte
in all three.** Control: `control_s1656.py` (the S1371 part of `init` dropped) goes red. Mutants (in the session, not the installer):
47 — every `init` and `ensure` part, every chain step, the constants and templates — **all 47 red** in at least one of the three
switch settings. The earlier walks S1651 (20), S1649 (15), S1648 (15), S1646 (39), S1642 (42) green on the folded file;
`stationery.py --ensure` prints the same and makes the same schema.

## Install (the owner)
After the publish, on the phone or the PC: `publish S1656`. Or the PC fallback:
`cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1656_STATIONERY_WRITTEN_ONCE/install_S1656_STATIONERY_WRITTEN_ONCE.sh`

## Undo
`bash /root/deploy/repo/deploy_kits/S1656_STATIONERY_WRITTEN_ONCE/undo_s1656.sh` — puts back `stationery.py.bak_S1656_66bd2598` and restarts the scan app.

check: none -- no new door, no new job; the doctor's existing checks (errors, crawl, sites) see /stationery as before.

# S1677_PROCROOM_WRITTEN_ONCE — the Scan App, session 794, 26-Dec-2026

**Plan card `c2c` — tidy-up 3 of 8** (`S724_CLEANUP_BUILD_PLANS.md` §A recipe, §B kit 3). One file: `/root/assetapp/procroom.py`
5e33f6c1 → **b2489024**. **Nothing the owner, Shavez or reception see changes** — every Procedure room page, every form, the
route table, the page wrappers, the Jinja globals, the schema and the module's names are proven equal before it is placed.

## What was folded
- `init` (6 layers: S634/S831 … S1236, S1238, S1362, S1406, S1410) — ONE function doing the layers' parts in the order they ran,
  each part under `# was the layer over the init before it: <its note>`. The `view_functions` re-pointings (S1362's and S1410's
  page wrappers, S1362's desk script), the Jinja globals and S1406's wrap of the reading step stay where they ran. Two checks in the
  fold: no layer reads as global a name another layer makes local; and a name two layers bind that a nested function reads is
  given its layer's own name — S1410's `was` became `was_l6`, so S1406's reading-step wrapper keeps its own `was` (one shared cell
  would have made it call the page).
- The other 16 re-bound functions (`morning_page` ×3, `morning_save` ×3, `save_morning`, `morning_view`, `fin_day`, `_in_unit`,
  `waiting_papers`, `menu_items`, `_day_arg`, and S1137/S1138's `taken_scans`, `month_view` ×2, `remove_photo`, `month_page`):
  each bound once; each earlier step keeps the name the step after it already called (`_s1236_page_was`, `_s1362_morning_view_was`, …).
- The first `read_photos` (replaced by S1137's, held by nothing) is removed with a one-line note.
- `VERSION`, `PAGE_TPL`, `MORNING_TPL`, `S1362_CHECK_TPL`, `S1362_STOCK_TPL`: their final text written once; the edit lines and the
  two `if` blocks gone; the anchors and pieces only those edits read (`_S1406_A/B`, `_S1410_A/B`, `S1410_TOP`, `S1410_YEAR`,
  `S1362_MORNING_EN`) gone — nothing outside the file names them.
- Names bound more than once: 20 → 0; lines 6,433 → 6,269. The `__main__` block is unchanged.

## The proof (`walk_s1677.py`)
The real app on one made-up root and one frozen clock: the live procroom.py twice (noise) and the folded one once, with the new
procedure room off, on (with Yuvika's challans home and the morning screen for the staff), and on alone — about 2,450 probes each:
every /procroom page for the owner, Shavez, reception and no login (ten query forms), the pages' own forms filled and posted (the
morning save, the count, the defaults, the challan check, orders, items, rates), every POST door, the chain-end functions, the database
after each, the route table, the view names, what each page wrapper and the reading step hold, a second mount of `init` on a made-up
app (its routes, globals, flags, and S1406's reading step calling the step it wrapped), the schema and the templates. **GREEN: equal byte
for byte in all three.** Control: `control_s1677.py` (S1406's part of `init` dropped) goes red. Mutants (in the session): 29 — every
`init` part, every chain step, every template edit, VERSION — **all 29 red**. Every module-level function of the two files has the same
code (names and line numbers aside); S1410's walk 16/16 and S1406's walk 19/19 green on it.

## Install (the owner)
After the publish, on the phone: `publish S1677`. Or the PC fallback:
`cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1677_PROCROOM_WRITTEN_ONCE/install_S1677_PROCROOM_WRITTEN_ONCE.sh`

## Undo
`bash /root/deploy/repo/deploy_kits/S1677_PROCROOM_WRITTEN_ONCE/undo_s1677.sh` — puts back `procroom.py.bak_S1677_5e33f6c1` and restarts the scan app.

check: none -- no new door, no new job; the doctor's existing checks (errors, crawl, sites) see /procroom as before.

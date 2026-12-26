# S1642_STATIONERY_COUNTS_RIGHT — kit 1 of S780's stationery review: the stock counts right

**Scan App session 782, 26-Dec-2026.** The Scan App's own files. Install: `publish S1642` (phone), or after the double-click of
`D:\dr-manoj-git\drmanoj-clinic-automation\PUBLISH_ALL.bat` one server line:
`cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1642_STATIONERY_COUNTS_RIGHT/install_S1642_STATIONERY_COUNTS_RIGHT.sh`

| file | from | to |
|---|---|---|
| `/root/assetapp/stk_counts.py` | — (new) | `55180949` |
| `/root/assetapp/stationery.py` | `7cc31178` | `daae6711` (one guarded block before `__main__`: mounts stk_counts last) |
| `/root/assetapp/assets.db` | — | the data step, once: triggers `s1642_line_day_ins/_upd`, index `s1642_set_once`, table `stk_s1642_undo` |

`stk_numbers.py 197bdc0a` and `staff_jobs.py 62747d09` stay; `staff_jobs.save_count` is re-bound at the mount (file untouched).
`sorting_desk.py` is not touched: the listed-bill guard sits in `save_lines`, which the desk calls.

**What changes on his pages** (S780_STATIONERY_REVIEW part 2): A1/F-2446 the NK lab challans' lines of lab items counted (the Lab's
pads, envelopes) · A3/F-2448 a challan line's stock clock is its paper's day (sorted late after a count, it is no longer added on
top) · C2+B10/F-2450 a counted or numbered item is never issued (set lines shown "counted monthly, not issued"; the set editor
regular only) · A2 a listed supplier's bill sorted into Stationery gets no stock lines; a statement's bill never in stock or
account · A4 an item kept in packets pre-filled with the unit read from the paper, the packet check shown to Shavez too ·
C7+A9 an order counts what was sorted after it was made; the numbered suggestion = the last challan's books × book size ·
C6 one live set issue per place and month · C8 Delete hidden for an item with prints / receipts / set lines / books given ·
C13 a second count the same day replaces the first (the 12-12 A4 pair merged) · his word 07:07: the Ayushman pad's 26-Oct
line (B-0235, 2,000) back as an NK line; the 07-Dec hand entry stays.

**Proof:** walk_s1642 42/42 on the real app (made-up database, the live shapes); control (live files) 30 red; 6/6 mutants red;
S1633/S1634/S1635/S1625/S1630 walks give the same result as on the live files; installer rehearsed (see the close report).
The installer prints, read only on a copy of the live database, which items' stock changes and what the data step will do,
before anything is written.

**Undo:** `bash /root/deploy/repo/deploy_kits/S1642_STATIONERY_COUNTS_RIGHT/undo_s1642.sh` (data step put back from
`stk_s1642_undo`, the file back, stk_counts set aside, restart).

check: none — every change is a rule of an existing figure, proven by the walk; the doctor's errors check sees the pages.
NOT in this kit (C-c2 of S724, the fold of stationery.py's 55 re-bindings): stays in its 28-31 Dec slot after the parent's clean-up.

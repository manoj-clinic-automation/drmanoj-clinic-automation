# S1371_STATIONERY_ONE_PAGE — kit S1371 · Scan App session 713 · 15-Dec-2026

**What it is.** The owner's words 15:58, 16:34, 16:42 and his **'build' 16:53** on mock-up v10 (canvas `WqiLTYFAqp3btu5QHHM8Xg`): Issue on top, every section folded, the Issue / Order side panel kept, the issues clubbed (one place, one day = one issue) with a second view by item, and a mapping of each place's own names. His two answers 16:53: the Lab reception register is the 104-page one; 'Expense copy' merges into the Anmol copy.

**The change.** `/root/assetapp/stationery.py` 826eb68b (S1364) → TO: ONE appended block (`block_s1371.py`), rebuilt on the box from its own bytes (`make_s1371.py`).

1. **One page** `/stationery` (and 'Stationery issue' for him): nine folded sections, the side panel, a search that finds either name. `?view=old` the old page always.
2. **Issues:** By issue · By item; Void on a second tap (no dialog); voided lines in their own fold; a double tap on Save is never issued twice.
3. **Who uses what** (`stk_use`; `/stationery/uses`): place · their name · our item. The issue keeps the name (`stationery_move.use_word`). A place's name typed on a challan is our item, never a second one.
4. **The order page's words; the check page** with the paper's photo and 'Against the order'.
5. **Switches:** `stationery.one_page` (his; the data step turns it ON) · `stationery.one_page_staff` (Shavez's; OFF).
6. **Data step** (`step_s1371.py`, once, undoable from its own record): six names; 'Expense copy' merged (its challan lines, issues, received lines, set line, Lab shelf, open orders); every other item's stock proven unchanged or it rolls back.

**Proof.** `walk_s1371_app.py` on the real app with made-up rows: kit 35/35, control (826eb68b) red; five mutants each red; 27 clicks in a real browser (desktop, phone, Shavez's); S1356 / S1357 / S1364's walks on the new file as on the old. On the box also `live_s1371.py`: the step, the pages and the undo on a COPY of the live database before anything is placed.

**Install (one line on the server; it runs S1371, then S1372):**
```
cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1371kit /tmp/s1372kit && \cp -rp /root/deploy/repo/deploy_kits/S1371_STATIONERY_ONE_PAGE /tmp/s1371kit && \cp -rp /root/deploy/repo/deploy_kits/S1372_RM_CONSOLE_UPKEEP /tmp/s1372kit && : > /root/deploy/S1371_install.log && (setsid nohup bash -c 'bash /tmp/s1371kit/install_S1371_STATIONERY_ONE_PAGE.sh; bash /tmp/s1372kit/install_S1372_RM_CONSOLE_UPKEEP.sh' > /root/deploy/S1371_install.log 2>&1 < /dev/null & tail -n +1 -f --pid=$! /root/deploy/S1371_install.log)
```
**Undo:** `bash /tmp/s1371kit/undo_s1371.sh` (or only his page: the switch 'Stationery on one page (yours)' off).

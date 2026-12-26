# S1648_STATIONERY_SETS_RIGHT — kit 3 (first half) of S780's stationery review: the sets and the stock words right

**Scan App session 784, 26-Dec-2026.** The Scan App's own files. Install: `publish S1648` (phone), or after the double-click of
`D:\dr-manoj-git\drmanoj-clinic-automation\PUBLISH_ALL.bat` one server line:
`cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1648_STATIONERY_SETS_RIGHT/install_S1648_STATIONERY_SETS_RIGHT.sh`

| file | from | to |
|---|---|---|
| `/root/assetapp/stk_sets.py` | — (new) | see SUMS.md5 |
| `/root/assetapp/stk_books.py` | `8c29e785` (S1646) | one guarded line at the end of `mount()`: mounts stk_sets last |
| `/root/assetapp/assets.db` | — | the data step, once: the set issues already made for a month ahead get that month's day; table `stk_s1648_undo` |

stationery.py `daae6711`, stk_counts `c76bb571`, stk_numbers `d4ac9c1c`, stk_give `777b0e90`, stk_history `2405bf7d` stay.

**What changes on his pages** (S780_STATIONERY_REVIEW part 2.3): C1 / F-2449 a set issued for months ahead is that month's use,
not today's — its issue lines carry the month's first day (they left the shelf now, so the stock is as before); "this month's
issues", "used in 30 days", the demand order's suggestion and the issue screen's 30-day use count it in its own month · C15
voiding a month's set says line by line whether the stock goes back or a later count stands · C10 an item never counted, received
or issued says "not counted yet" on the one page, and the console's "Stationery stock nil" line no longer names it · C17 checked:
the installer's look counts any place holding two live set lines for one item (expected none).

**Proof:** walk_s1648 15/15 on the real app (made-up database: three months issued at once, a count after it, a never-touched
item, an item counted to nil, an earlier set issue made ahead); control (live files) 11 red; 6/6 mutants red; walk_s1646 39/39
and walk_s1642 42/42 on the new files; walk_s1630 / s1633 / s1634 / s1635 = live. Installer rehearsed on a made-up root.

**Undo:** `bash /root/deploy/repo/deploy_kits/S1648_STATIONERY_SETS_RIGHT/undo_s1648.sh`

check: none — every change is a rule of an existing figure, proven by the walk; the doctor's errors check sees the pages.
NOT in this kit (the words half, next): F-2453 English on every staff stationery surface (C4, A12), A7 an unmatched name an
explicit choice, A8 the papers-page join of a listed challan; C9 envelope use, C11 one 30-day window, C12 the envelope history.

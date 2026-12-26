# S1649_STATIONERY_WORDS — kit 3 (second half) of S780's stationery review: the words

**Scan App session 784, 26-Dec-2026.** The Scan App's own files. Install: `publish S1649` (phone), or after the double-click of
`D:\dr-manoj-git\drmanoj-clinic-automation\PUBLISH_ALL.bat` one server line:
`cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1649_STATIONERY_WORDS/install_S1649_STATIONERY_WORDS.sh`

| file | from | to |
|---|---|---|
| `/root/assetapp/stationery.py` | `daae6711` | `4b37e1c0` — 58 counted word pairs (`patch` in the close's papers) + one guarded block before `__main__` (A8) |
| `/root/assetapp/stk_counts.py` | `c76bb571` | `06072f94` — the sort page's answer the same for every login |

No data step. stk_books `f1d01d35`, stk_sets `2cdd8ffc`, stk_numbers `d4ac9c1c`, stk_give `777b0e90`, stk_history `2405bf7d` stay.

**What changes on the screens** (his rule of 15-Dec: scan-app pages in simple English only, Shavez's too):
F-2453 / C4 every stationery surface serves its English words to every login — the one-item screen and its count card, the
many-items screen, the issue screen, the one page, the order and check pages, "Who uses what", the sort page for staff, the
refusals of an issue (now naming the DTH lab too) and the "page is off" line · A12 the sort page's answer after Save is the full
answer for Shavez too (lines matched, the packet check) · A7 a new product made from a name not on the list is named in that
answer ("1 new product on the list: “…” — check it") — no extra tap · A8 a listed supplier's challan with stationery lines on it
is never joined into another paper (the papers page's Join and the desk's leave it out): its goods are the stock's and the
statement's. The page name "Stationery diya" stays (his name for it).

**Proof:** walk_s1649 15/15 on the real app (made-up database: every staff stationery page fetched and searched for Hinglish,
his own five pages 200, the selectors, the refusals, a sort with a new name, the join guard); control (live files) 12 red; 6/6
mutants red; walk_s1648 15/15, walk_s1646 39/39, walk_s1642 42/42 on the new files; walk_s1625 / s1630 / s1633 / s1634 / s1635
= live. Installer rehearsed on a made-up root.

**Undo:** `bash /root/deploy/repo/deploy_kits/S1649_STATIONERY_WORDS/undo_s1649.sh`

check: none — words and one join rule, proven by the walk; the doctor's errors and crawl checks see the pages.
NOT in this kit: C9 (envelope use), C11 (one 30-day window), C12 (the envelope history) — small, for a later session; batteries.py
and rm.py still have Hinglish staff words (outside the stationery review).

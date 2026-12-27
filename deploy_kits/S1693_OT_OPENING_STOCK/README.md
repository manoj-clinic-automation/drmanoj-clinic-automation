# S1693_OT_OPENING_STOCK — the Scan App, session 805, 27-Dec-2026

**Why.** His word 12:37–12:41: the store count done today is the current stock — those numbers are the **opening stock**, the old
numbers disregarded. The lines not counted yet should carry no stock and stay "not counted", so the team reaches them first on the
phone without scrolling past what is already done, and the one-time count gets finished properly.

**What he sees.** On his OT store page (`https://followup.dr-manoj.in/scanapp/ot/store/admin`) a line counted in the one-time count
shows that count as **"opening stock: N"** (no plus or minus against the old figure); the rows before it are folded under "before the
opening count · N rows". The last 40 changes say "opening stock" for it. A line not counted yet shows no stock and stays in the
"not counted" filter — not "out", not on the to-order list, no staff alert.

**What the team sees.** The count page (`/ot/store/count`, step 1) lists each section's lines **still to count first**, the counted
ones after them; each section heading reads "d / n हो गए · (n−d) बाकी". A line keeps its place while it is being typed (the order is
set when the page opens). Nothing else on their pages changes.

**Files.** `/root/assetapp/ot_store.py` 7d0b57c0 → TO: the history rows carry a tag ('open' / 'old' / ''); the opening count is a
line's first count since the one-time count began (`ots.count1_since`), carried through the same person's re-types within a minute;
display only — nothing stored changes. `/root/assetapp/ot_count.py` 334becf9 → TO: step 1's order and its heading. Every door and
every POST as before. Restarts the scan app once.

**Data step** (his 12:40–12:41): every active line not counted since the one-time count began (implants left out — they are not in
the count) whose stock or expiry is filled → stock blank, expiry blank, its expiry split cleared, one move each ("set to blank for
the one-time count — his word 27-Dec"); its "counted" date untouched, so it stays "not counted". Blank, not 0: a 0 would mark the line
"out" and put it on the to-order list and the staff alerts. The database is backed up first (`assets.db.bak_S1693_<time>`); undo file
`/root/assetapp/.s1693_data_undo.json`. A second run says ALREADY DONE. When the team counts the line, that count is its opening stock
and the blank-setting row folds before it.

**Proof.** `walk_s1693.py` 50/50 on the real app, made-up root, frozen clock, the store in the live shape: 220 answers of every OT door
but his page and the count page, for his login, Shavez, a listed staff login and no login, count switch off and on, byte for byte as
before; S1689's checks of his page, the history door, the count fold and the edit form still green; O01–O04 (opening stock on his
page and in the last 40, none for a line not counted, the count page's order and "बाकी"); S01–S07 (the data step on a copy: found,
writes nothing dry, applied, ALREADY DONE, undo restores every row; on the made-up app: blank lines are "not counted" not "out", a
team count after blanking becomes the opening stock with the blank row folded). Control (S1689's live files) red; `mut_s1693.py`
mutants all red. Rehearsed on a made-up box-shaped root.

## Install (the owner)
After the publish, on the phone: `publish S1693`. Or the PC fallback:
`cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1693_OT_OPENING_STOCK/install_S1693_OT_OPENING_STOCK.sh`

## Undo
`bash /root/deploy/repo/deploy_kits/S1693_OT_OPENING_STOCK/undo_s1693.sh` (the data step undone first, then both files, then a restart)

check: crawl -- no new door, no new POST.

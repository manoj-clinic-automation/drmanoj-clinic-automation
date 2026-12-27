# S1689_OT_STORE_PAGE_V2 — the Scan App, session 805, 27-Dec-2026

**Why.** His OT store page (`https://followup.dr-manoj.in/scanapp/ot/store/admin`) was ~4 screens folded and ~22 open, its sections in
no useful order, and the store's contents existed only as 142 open edit forms at the bottom. His FINAL 09:35 on mock-up v2
(`https://claude.ai/artifact/9MNBBgE8Nf3XvyW12GNjzH`, plan `S803_OT_STORE_PAGE_V2_PLAN`) is the specification. Also F-2501: the count
page wrote a change row at every pause in typing (Chromic 4259: 4 → 402 → 40229 → 9, and many "+0" rows).

**What he sees.** The tax page's blue band (Portal · OT store · the day · "Store count: due · oldest … · N lines without a shelf" ·
the team's screen · the count page · Related pages). Six small status cells. **Store contents** as the page: By category | By place,
every group folded on open, filters all / to order / expiry due / not counted / no shelf with their counts, a search; a row opens its
whole history (newest first; the first 20, "all N rows →" reads the rest) beside its edit form (Remove asks a second tap). "To order"
shows the rows under their supplier. Drums, Kits, Taken from DTH pharmacy, OT master list, Settings, Who uses what and The last 40
changes are one line each (a re-type within a minute shows as one row). The OT almirah takes shelves 1–3 × left / middle / right.
Autoclave says "not entered" until a date exists — "overdue" only after one. **The staff's Hindi pages are unchanged.**

**Files.** `/root/assetapp/ot_store.py` 05bb4802 → TO: his page and its view rewritten; ONE new read-only door
`GET /ot/store/admin/item/<id>/history` (his login only); the OT almirah's 3 × 3 cells stored in the form the count page already writes
for the iron almirah (`L-T` … `R-L`), every stored form readable, the staff's finder and shelf walk showing such a line on its shelf;
his edit form keeps the suture box (before: saving a suture line wiped its place). Every other door and POST as before.
`/root/assetapp/ot_count.py` dfe1c309 → TO: the line still saves as typed; the change log keeps one row per settled value (the same
person's own "first count" of the line within a minute is brought up to date; a count that changes nothing writes no row).
The two cards other modules splice into his page (`ot_library_link`, `ot_cases`) find no mark now and pass it through; the page draws
both lines itself from those modules. Their files are not touched. Restarts the scan app once.

**Data step** (his 07:10 and 09:35): the 13 expired lines he took off the shelves — Themicaine ADR 30 ml, Vinbactum DS 1.5 g, Zole IV
(pantoprazole) 40 mg, Medzole (midazolam) 5 ml, Nickcin (amikacin) 500 mg, Mikarol (midazolam) 5 ml, Vomikind injection, Dynapar
injection, Tramazac injection, Butrum 2 mg injection, Tropin, Atropine (box), Ondem (box) — matched on the live names: count 0, no
expiry, counted now, one "out" move each ("expired stock removed — his word 27-Dec"), their expiry split cleared; the lines stay for
the fresh count. `Rubber sheet` and `Surgical sheet` added (drapes, no shelf, not counted). The database is backed up first
(`assets.db.bak_S1689_<time>`); undo file `/root/assetapp/.s1689_data_undo.json`. A second run says ALREADY DONE. (Mask is also dated
expired, Aug-25, but is not in his list: left as it is.)

**Proof.** `walk_s1689.py` 45/45 on the real app, made-up root, frozen clock, the store in the live shape: 245 answers of every OT door
but his page, for his login, Shavez, a listed staff login and no login, with the count switch off and on, byte for byte as before; his
page as the FINAL (N01–N21: no mark, no per-line form, the filter counts equal `summary()`, the to-order blocks equal `to_order()`,
history newest first with the paper linked only where kept and a case's clinic ID to its last 4, the groups in the FINAL's order);
the history door (D01–D04, refuses staff, writes nothing); the count fold (C01–C07: 4 → 402 → 40229 → 9 from 18 leaves ONE row −9 → 9,
no "+0", a typed-away-and-back leaves none, another person or five minutes later is its own row); the edit form (E01–E04); the data step
on a copy (S01–S06: 13 matched, 13 moves, ALREADY DONE, the undo restores every row). Control (the live files) 31 red; `mut_s1689.py`
12/12 mutants red. In the session: the page in real Chrome at 1366 and 390 px, 40/40 click-through checks (groups closed, one panel,
filters, search, tabs, two-tap removes, no script error, nothing wider than the screen), the screenshots read by a separate reviewer.
No node on the box: no JS step in the installer. Rehearsed on a made-up box-shaped root.

## Install (the owner)
After the publish, on the phone: `publish S1689`. Or the PC fallback:
`cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1689_OT_STORE_PAGE_V2/install_S1689_OT_STORE_PAGE_V2.sh`

## Undo
`bash /root/deploy/repo/deploy_kits/S1689_OT_STORE_PAGE_V2/undo_s1689.sh` (the data step undone first, then both files, then a restart)

check: crawl -- his page and the one new read-only door; no new POST.

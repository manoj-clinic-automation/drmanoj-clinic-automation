# S803 — OT STORE PAGE v2 — the build plan (the Scan App chat, Fable 5.1, 27-Dec-2026)

**His FINAL: 09:35 IST 27-Dec-2026 on mock-up v2** — `https://claude.ai/artifact/9MNBBgE8Nf3XvyW12GNjzH` (copy:
`D:\Downloads\ClaudeCowork\03_WORKING_PAPERS\S803\ot_store_mockup_v2_FINAL.html`). **The mock-up is the specification**; this
paper names what the mock-up cannot show (doors, data, the code map, the proof). The build is a fresh Scan App chat on **Opus**.

## 1 · What he asked (06:49, 07:10, 09:35)

`https://followup.dr-manoj.in/scanapp/ot/store/admin` is too long (~2,944 px collapsed, 16,849 px open), its sections are in no
useful order, and there is no view of what the store holds — the 142 lines exist only as 142 open edit forms folded at the bottom.
Wanted: the store's contents as the body of the page, by category / by place, every section collapsed on open, every item tappable
for its history to the granular level, the two long tables (to order, expiry) replaced by filters, drums / kits / DTH / master list /
settings / people / changes folded to one line each, the Income tax page's look (S1686), an OT almirah with three shelves × left /
middle / right, the expired stock taken off the counts, two lines added (Rubber sheet, Surgical sheet), and the count page's
one-move-per-keystroke noise fixed. Nothing on the staff's Hindi pages changes.

## 2 · The page as FINAL (owner only, `ots_admin`, English, laptop + phone)

**Header band** (the tax page's band, S1686's CSS): `⌂ Portal` · **OT store** · *Dhanwantari Tomar · the day* · a pill
`Store count: due · oldest <date> · N lines without a shelf` (from `count_status`) · buttons *The team's screen* (`ots_home`),
*Count page* (`ots_count`) · **Related pages ▾** grid: Drums (`otd_admin`), Kits — add and edit (`ots_kit_edit`), Taken from DTH
pharmacy (`s1581_admin`), OT master list (`s1577_library`), Item dhoondhein (`ots_find`), Switches (his Switches card), Users (the
portal's users page), Procedure room (`/scanapp/procroom`). Each link only where its endpoint is mounted (`has_drums`, the module in
`sys.modules`), else the cell is left out.

**A · the status strip** — one card, six cells, small type (.8rem labels, .98rem values): drums complete `d_ok / n` · autoclave
(`not entered` in amber italics while no drum has a date; otherwise `k overdue` red or `all in date` green) · items out · below
minimum · expired lots · kit to make. Colour and italics carry the state; no bigger font anywhere.

**B · Store contents** — the card that is the page.
- Header: *Store contents · N lines* · tabs **By category** | **By place** (a segmented control).
- Filter line: **Show** `all N` · `to order N` (red count) · `expiry due N` (amber) · `not counted N` · `no shelf N` · a search
  box (name; filters as typed). Label and count are always visible; the chosen filter is navy.
- **Groups — all collapsed on open**, state kept per tab in the page (localStorage is a convenience only). Heading: name ·
  count · chips `k out` (red: out or expired) · `k low / due` (amber) · `k not counted` (grey). By category, in this order and with
  these English names for the stored Hindi categories:
  Sutures (टाँके) · Antibiotic injections (एंटीबायोटिक इंजेक्शन) · Medicines & injections (दवा और इंजेक्शन) · IV fluids (IV फ़्लूइड) ·
  Dressing & cast (पट्टी और कास्ट) · Gloves, masks, caps (दस्ताने, मास्क, कैप) · Needles, syringes, catheters (सुई, सिरिंज, कैथ) ·
  Drapes, sheets, staplers, OT items (ड्रेप, स्टेपलर, OT सामान) · Cleaning & antiseptics (सफ़ाई) · Injection box (Injection बॉक्स) ·
  Implants & K-wire (इम्प्लांट और K-wire, with the note *not on the count page, by design*) · any other category last, under its own
  name (`नया (डॉ. साहब देखेंगे)` shows as *New — for you to file*).
  By place: Suture box (`sbox`) · Injection box (`box`) · Iron almirah · shelf 1 / 2 / 3 · OT almirah · shelf 1 / 2 / 3 · No shelf
  yet (*the staff place them on the count page, step 2*). An empty OT-almirah shelf still shows, with the hint
  *left · middle · right — put lines here from a row's shelf field or the count page*.
- **One row per item**: name · have · min · expiry (`Mon-YY`) · shelf (By place: category) · supplier · last counted · a status chip
  (`out` / `expired` red, `below min` / `expiry due` amber, `not counted` grey). On a phone the Min / Shelf / Supplier / Last-counted
  columns fold into a grey second line under the name. Status words from `all_items()`'s `st`, unchanged.
- **Tap a row → one panel under it** (one open at a time), two columns on a laptop, one on a phone:
  *History · <name>* — every `ots_move` row of the line, newest first: when · who · kind (count / in / out / kit / case) · change ·
  → after · the ref (paper N as a link to `ots_paper`, kit name, case/IPD masked to the last 4, "first count", the shelf). The first
  20 inline, *all N rows →* opens the same list whole (the new read-only door, §4).
  *Edit the line* — today's `ots_item_post` form with act=edit: name · category (select of the known categories + free text) ·
  supplier (datalist) · min · shelf (select: no shelf · Suture box · Injection box · Iron almirah shelf 1-3 × left / middle / right ·
  OT almirah shelf 1-3 × left / middle / right) · **Save** · Close · **Remove line** (the house two taps: the first arms the button
  and says *tap again to remove*, the second posts act=remove; no confirm()). Note under it: *have N · last counted … — the count
  itself is entered by the team on the count page*.
- Filter **to order** replaces the groups by supplier blocks (`to_order()`'s grouping: out, below minimum, expired; "No supplier
  set" last) — the order can still be read per supplier. **expiry due** = expired + within the warning days. **not counted** = no
  `counted_at` since `ots.count1_since` (the one-time count's start), implants left out. **no shelf** = no place.
- Footer: `+ Add a store line` (today's act=add form, opened on tap) · the one-line hint.

**C · folded cards, one line each, collapsed on open** (each a `<details>` card; the summary is the whole line):
- **Drums** — `k of n checked · autoclave dates not entered yet` (or `k overdue` / `all in date`) · `every P days` → today's drums
  table (Drum · Items · Last check · Short / broken · Last autoclave), **"overdue" only after a date exists**; link to `otd_admin`.
- **Kits** — `k of n ready · last made <when> by <who>` → the kit list with `ready` / `to make` chips · link to `ots_kit_edit`.
- **Taken from DTH pharmacy** — `N unsettled` (+ `· oldest d days`) → one line and the link to `s1581_admin`.
- **OT master list** — `115 linked · 26 not in the list (implants, K-wire) · 1 to check: Sceptre` → one line + link to `s1577_library`.
- **Settings** — the three values in the line → today's settings form (`ots_settings`).
- **Who uses what** — the names in the line → today's table and the two add forms (`ots_people_post`, `otd_people_post`), removes
  two-tap.
- **The last 40 changes** — `last: <when> <who> · <kind> · <name> → <after>` → the table, with a re-type of the same line within a
  minute shown as one row (*k re-types folded (4 → 402 → 40229 → 9)*) — the display fold, for the rows already written.

## 3 · Data decisions (his words, or decided here and said to him)

1. **Expired stock removed** (his 07:10: physically gone): the 13 lines whose expiry is before 2026-12 — Themicaine ADR 30 ml,
   Vinbactum DS 1.5 g, Zole IV 40 mg, Medzole 5 ml, Nickcin 500 mg, Mikarol 5 ml, Vomikind injection, Dynapar injection, Tramazac
   injection, Butrum 2 mg injection, Tropin, Atropine (box), Ondem (box) — **by name as the live table has them** (the mock-up's
   names are the July sheet's; match on the live `ots_item.name`, case-folded, and list what matched in the installer's output):
   `qty=0, expiry=NULL, counted_at=<install time>`, one `ots_move` each (kind `out`, delta = −old, ref `expired stock removed — his
   word 27-Dec`), `ots_lot` rows of the line deleted. The lines stay active (the fresh count has them). Done at install as a data
   step, with an undo file.
2. **Two new lines**: `Rubber sheet` and `Surgical sheet` (his 09:35: the real names) — category ड्रेप, स्टेपलर, OT सामान, no
   supplier, no shelf, uncounted — inserted only if no active line of that name exists.
3. **OT almirah cells**: `PLACES` gains the same 3 × 3 grid for `rack` as `main` has; the stored forms already in use (`main`
   `L-T…R-L`, `main` `S1/S2/S3` from the count page, `rack` `T/M/L`) all stay readable: `cell_name` / `where` read every form, and
   By place groups by shelf (S1 ⇐ T or S1 or *-T; S2 ⇐ M; S3 ⇐ L) with the side shown as a tag when known. The build reads
   `ot_count.py`'s grid save first and stores a new cell in the ONE form the count page already writes for the iron almirah (so
   `_shelf_ok` and the staff's finder keep working); `ot_count.SHELVES` gains the OT almirah's three shelves only if its page's
   drawing needs no change (else left for a count-page kit).
4. **Category names**: the stored Hindi stays (the staff pages and `ot_count.SECTIONS` read it); the English is a display map on
   his page only.
5. **Autoclave wording**: `ac_late` from `ot_drums` is shown as *overdue* only when `ac_day` exists; a drum with no date counts as
   *not entered*, in the strip, the Drums line and the table. `ot_drums.py` is not changed.

## 4 · The code map (read whole first — drift)

- `/root/assetapp/ot_store.py` — bundle 27-Dec 03:25 `05bb48020474dcde11266736deb4c963`, 1,376 lines, VERSION S1564 (one whole file;
  the later kits patch it at runtime from their own modules). Changes: `ADMIN_TPL` and `admin_view()` rewritten to the FINAL;
  `PLACES` (rack cells) + `cell_name` / `where` reading every stored form; **one new read-only door** `GET /ot/store/admin/item/<id>/history`
  (`ots_item_history`, owner only) answering the whole `ots_move` list of a line as JSON; `item_post` unchanged (its shelf check
  accepts the new rack cells through `CELLS`). Every other door, POST and the switches `ots.on` / `ots.count1` byte-for-byte as now.
- `/root/assetapp/ot_count.py` — `dfe1c30931148aaf20e452849ee4d2c3`, VERSION S1596. **The keystroke fix**: `save_one` /
  `_save_lots` write the `ots_item` fields as now (the count stays live as typed) but the `ots_move` row is written **once per
  settled value**: if the newest move of the same line by the same user is a `count` within the last 60 s, that row is updated
  (delta recomputed from its own `qty_after − delta`, `qty_after`, `at`) instead of a new row; a `+0` row is not written at all. The
  page's JS stays (700 ms debounce); nothing else changes.
- The two runtime cards that splice into `ADMIN_TPL` at the mark `<p style="margin-top:12px"><b>Kits — one of each kept ready</b>`
  — `ot_library_link._wrap_admin` (S1577, the master-list card) and `ot_cases._wrap_admin` (S1581, the DTH card): the new template
  **does not carry the mark**, so both wrappers find nothing and pass the page through unchanged (their code is not edited); the new
  `admin_view` renders the two lines itself from the modules when mounted (`sys.modules.get("ot_library_link")` → its counts;
  `ot_cases.open_rows(db)`), read-only, guarded (absent module → the card is left out). Their files are not touched.
- `asset_register.py` — not touched (the S1564 block already mounts the module).
- Walk list (the kit's `walk_s####.py`, on a made-up `assets.db` built by the real `asset_register` + a copy of his data shape):
  every door of §4 answers as before for owner / staff / no login (byte-equal where unchanged); the new history door refuses staff;
  the page carries no `<form>` per store line open on load (one `+ Add` form only); every group collapsed; the five filters' counts
  equal `summary()`'s; the to-order blocks equal `to_order()`; a keystroke series 4 → 402 → 40229 → 9 leaves ONE `count` row with
  delta −9 → 9 and no `+0` row; the data step on a copy: 13 matched, 13 moves, undo restores; the control (old file) goes red on the
  mark-free template and the one-row count; mutants; `node` absent on the box — the JS walk runs on the PC only, the installer
  skips it (S1679's lesson). Rendered 1366 / 390 px and read by a sub-agent (as S1686). Rehearsed on a box-shaped root (`/root/assetapp`
  with every ot_*.py and switches.py beside it). `check: crawl` (his page and the new door; no new POST).
- Undo: `.bak_S####_<md5>` beside both files, `systemctl restart assetapp`; the data step's undo file in the kit.

## 5 · Out of scope (named so nobody reaches for them)

The staff's Hindi pages (`ots_home`, `ots_find`, the count page's screens, kits, in / use), `ot_drums.py`, `ot_cases.py`,
`ot_library_link.py`, the kit-edit page, the master list's linking, the implants' counting, and the 3 unplaced sutures / 86 "no
shelf" lines (the staff's count page, step 2).

## 6 · The hand-over

One line for the next Scan App chat, on Opus:

```
start. Build S803's OT store page v2 — claude/S803_OT_STORE_PAGE_V2_PLAN.md (this project; mock-up FINAL https://claude.ai/artifact/9MNBBgE8Nf3XvyW12GNjzH). ot_store.py + ot_count.py read whole from the 27-Dec bundle; one kit, the data step inside it.
```

*S803_OT_STORE_PAGE_V2_PLAN · the Scan App chat · S803 · Fable 5.1 · 27-Dec-2026 · copy at
`D:\Downloads\ClaudeCowork\03_WORKING_PAPERS\S803\` · canon at the close.*

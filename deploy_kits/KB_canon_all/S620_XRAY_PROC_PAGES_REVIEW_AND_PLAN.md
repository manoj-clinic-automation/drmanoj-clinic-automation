# S620 — X-ray and procedure pages: analysis, review and FINAL PLAN v1.1 (no build)

*v1.1, 08:3x IST — his three rulings folded: no Hindi names on his portal; a machine count is the morning's opening whenever it is typed; the slip desk and the check are ONE tile.*

*The parent, S620, Fable 5.1, 06-Dec-2026 08:1x–09:xx IST. His word 08:10: "check the existing xray and procedures pages, come up with a thorough analysis, review and final plan in this session … don't build here; we build later, in a new session, with Opus." His board note 05-Dec 18:24 (uwwnggscno9cb00rhlu0): "My portal patients tile — many tiles for procedures and x-rays, need analysis and structural correction, old to retire or consolidate, new ones to be optimised if needed; xray film log shd show daily film consumption alongside, by sizes, and provisions for wastage entry by me shd be there also."*

*Evidence: the 06-Dec 03:20 code bundle (portal.py, tile_grants.json v50, xray_place.py S993, xray_film.py S981, clinic_lists.py S842, owner_sheets.py, check_screens.py, parchi_desk.py, slip_log.py, assetapp/xray_costs.py, assetapp/procroom.py) read in the device VM; the 06-Dec 03:20 database copy measured there, counts only; every page read live in the built-in browser by a sub-agent (his login, read only, 08:2x). No patient name, number or clinic ID in this paper.*

---

## 1 · What he has today — the Patients folder, tile by tile

11 tiles in the folder (12 in portal.py; "OPD & X-ray/Proc Slips" is masked for him) + "Patients — month by month" drawn flat.

| # | tile (as shown) | page | module | who holds it | what it is for him |
|---|---|---|---|---|---|
| 1 | **Procedures & prices** | `/finance/clinic/sheets` | owner_sheets | him only | the rate lists: 30 procedures + consumables, 33 X-rays + film size/films. **Both halves are already drawn inside other places** (X-rays › Prices tab; Procedures would get the other half). |
| 2 | **Parchi desk** | `/finance/slips/desk` | parchi_desk | him (staff reach it through the slips menu) | his door to Shavez's one-page slip entry; also the name-instead-of-ID fixes and the 7-day X-ray strip. Keep. |
| 3 | **X-rays** | `/finance/slips/xray` | xray_place (S985–S993) | him only | ONE place, five tabs: Today · Film & stock · X-ray list · Income & costs · Prices & films. The consolidation of 29-Nov. Keep; refine (§3). |
| 4 | **Procedures** | `/finance/slips/lists/proc` | clinic_lists | him only | the procedure list from 1-Oct: month/range, search, Excel, kinds (casts & slabs · ILI · dressings · other · Docterz only). A list only. |
| 5 | **Kal ke procedures** | `/scanapp/procroom/morning` | the Scan App's procroom | Shavez by name; him by role | Shavez's next-morning consumables screen (Hinglish). For him it is "see what Shavez sees". |
| 6 | **Patient records** | `/finance/records` | records | him only | one patient's whole history. Keep. |
| 7 | **X-ray photos** | `/finance/records/xray-check` | check_screens (his page, S757) | him only | live title: **"X-ray photos & lab reports"** — his own version of Check karein: the 7-day strip, filed / waiting / no slip / lab wrong-ID / not in Docterz. |
| 8 | **Check karein** | `/finance/checks` | check_screens (the staff page) | staff by name; him by role | the staff page (today 0 cards). For him a second door to the same work as #7. |
| 9 | **Online booking** | `/portal/booking` | portal | staff by name; him by role | "No online booking in the last 3 days." A one-line page. |
| 10 | **Report baaki** | `/finance/slips/pending` | slip_log | staff by name; him by role | staff's pending blood/X-ray reports (Blood 5 · X-ray 3 today). Linked from Check karein (?go=first), the slips menu and his X-ray photos page. |
| 11 | **Vitals & Plan** | `/portal/vitals` | static | him only | the rehab & nutrition print form (nothing saved). Keep. |

Outside the folder but about the same subjects: **Procedure room** (`/scanapp/procroom`, Assets & papers — the Scan App's owner page: spent, procedure revenue, stock, dealer challans) and the **Scan App X-ray costs** page (`/scanapp/xray`, already read inside X-rays › Income & costs).

### 1.1 The overlaps, named

1. **X-ray prices twice.** "Procedures & prices" and X-rays › "Prices & films per X-ray" are the same owner_sheets page (the tab opens with the X-ray half unfolded, the procedure half folded under it).
2. **Procedure revenue twice, procedure consumables twice.** "Procedures" (clinic_lists) and the Scan App's "Procedure room" both sum the same slip book; consumables live on his rate page (owner_sheets: what each procedure uses) and on the procedure room's stock/morning screens (what was actually used). Same source, two readers — they agree by construction today, but he has to visit two folders.
3. **Two doors to the photo/report check.** "X-ray photos" (his page) and "Check karein" (the staff page). His page already does everything the staff page does, in English, grouped by month, with the lab reports.
4. **"Report baaki" as a tile of his** while it is reachable from Check karein, the parchi desk and his photos page.
5. **"Kal ke procedures" as a tile of his** — a staff screen he looks at, not a page he works.
6. **No deliberate order** in the folder (Procedures & prices sits first; the two X-ray tiles are apart; the two staff-check tiles are apart).

### 1.2 What is already right (and is NOT rebuilt — nothing live is rebuilt without his OK)

- The X-rays page is the model: one header, one gate (his login), every tab drawn by the page that owns the data (xray_film, clinic_lists, owner_sheets, the Scan App's own feed). The old addresses redirect to it. No console error on any page read.
- The daily film table (S981) exists on Film & stock, one per size, open, with the right columns (opening · billed · expected · actual · used · difference).
- The Needs-you line, the month-so-far card, the costing (real cost per X-ray Rs 365 of an average fee Rs 524; break-even 76 a month) all work.

---

## 2 · The film log — what the data says (06-Dec copy)

| fact | figure |
|---|---|
| morning counts saved | 8 days in all: 06, 07, 09-Nov · 28, 30-Nov · 02, 03, 04-Dec (Nov 10–27 none: the S980 refusal, fixed 28-Nov) |
| counts saved after 11:00 ("late", joined to the next morning) | **3 of 8** — 28-Nov 19:21, 30-Nov 17:17, 03-Dec 11:11 |
| rows the daily film table can show for December | **2 per size** (02→03-Dec; 07-Nov→01-Dec as one 25-day row marked "check") + the waiting 04-Dec row |
| films on the X-ray slips, by day, 1–5 Dec (8×10 / 11×14) | 01: 4/4 · 02: 8/0 · 03: 1/3 · 04: 9/1 · 05: 18/0 — **the slips give every day**, the machine only count-to-count |
| X-ray slips logged the same day | 230 of 251 since 1-Nov (12 next day, 8 a week late); slips carry no time of day, so day is the finest grain |
| wastage / spoilt film | **no table, no field, no word** anywhere (xf_* tables: setting, save, count, purchase, bill_qty, bill_size, study, contact) |
| X-ray kinds with no film size | 0 of 33 (closed 01-Nov) |

### 2.1 Three faults found (named here; minted at the close)

- **F-a — the Today month card mixes months.** "DECEMBER · 01-DEC TO 03-DEC: X-rays 19 · films on the slips 20 · **used by the machine 186** · gap 8×10 +10". The 186 is the 07-Nov→02-Dec span (it *ends* 01-Dec, so `_month_card` counts it in December) against three days of December slips. The card's own note admits it ("machine from Sat 07-Nov"). Wrong figure on his first screen.
- **F-b — the daily table loses days to the late rule** (his ruling 08:33: the count is the opening, whenever typed — the rule itself was wrong). A count after 11:00 is folded into the next morning's span, so 03-Dec vanished into "02→03" and three weeks of November into one row. His ask ("daily consumption, by sizes") cannot be met by the count-to-count table alone.
- **F-c — "Morning counts saved" lists duplicates** (06-Nov ×2, 09-Nov ×3, 30-Nov ×2: one line per size row, not per save) and "Film size and films per study" still points at "the X-rays & procedures page" (renamed 29-Nov). Cosmetic.

---

## 3 · FINAL PLAN — what Opus builds, in order

All files the parent's own unless marked. Every screen change: mock-up first (board below), his OK, then the kit. One publish + one server line per kit, as always.

### K1 · The Patients folder, regrouped (portal.py `TILE_GROUP`/tiles + an English label map for his login; tile_grants.json v50→v51)

His folder goes from **11 tiles to 6**, in this order:

| order | tile (his label) | opens | change |
|---|---|---|---|
| 1 | **X-rays** | `/finance/slips/xray` | unchanged |
| 2 | **Procedures** | `/finance/slips/proc` (K2) | becomes one place |
| 3 | **Patient records** | `/finance/records` | unchanged |
| 4 | **Slip desk** | `/finance/slips/deskplace` (NEW, his login): tabs **Slips** (parchi_desk.page drawn inside, English) · **Check** (his photos & lab reports page, check_screens.owner_page, drawn inside) | one tile for both (his ruling 08:33); staff keep their own pages and tiles |
| 5 | **Online booking** | `/portal/booking` | unchanged |
| 6 | **Vitals & Plan** | `/portal/vitals` | unchanged |

**English on his portal (his ruling 08:33: "I don't like Hindi names in my portal").** A `LABEL_EN` map in portal.py, applied to the login manoj only (the tile's internal `name` is unchanged, so grants, masks and staff homes are untouched): Parchi desk → Slip desk · Check karein → Check · Report baaki → Reports pending · Kal ke procedures → Yesterday's procedures · Kal ka hisaab → Yesterday's cash · Mahine ka kaam → Month's jobs · Stock milaan → Stock match · Vaapsi Desk → Returns desk · Bhati aaj → Bhati today · Call ke baad → After the call · Meri attendance → My attendance. The GROUP_META subtitles likewise ("Records · slip desk · procedures · check"). Sanjeevni's tile names are display-mapped only, never edited — told at the close.

Retired **from his folder only** (every page stays live at its address; staff grants untouched):
- **Procedures & prices** — its X-ray half is X-rays › Prices; its procedure half becomes Procedures › Prices & consumables (K2). `/finance/clinic/sheets` keeps answering.
- **X-ray photos** and **Check karein** — both become the Check tab of Slip desk.
- **Parchi desk** (as a tile) — becomes the Slips tab of Slip desk.
- **Report baaki** — masked for manoj; reached from the Check tab, the desk, the slips menu.
- **Kal ke procedures** — masked for manoj; a link card inside Procedures (K2). Shavez's tile unchanged.

Mechanics: tile dicts stay in the list (A17: retired by a mask, never deleted); manoj `mask` gains the names; one NEW tile "Slip desk" (roles [] + granted by name to manoj, as Manage Users is); a small NEW `desk_place.py` on the xray_place pattern (g.xp_inner, the two pages' own code, one header, his login only).

### K2 · Procedures — one place (NEW `/root/finance/proc_place.py`, the xray_place pattern; `clinic_lists.py` redirect; `owner_sheets.py` untouched)

`/finance/slips/proc`, his login only, three tabs, each drawn by the page that owns it (never a copy):

| tab | content | source |
|---|---|---|
| **List** (opens) | the procedure list as today (month/range, search, Excel, kinds) + a **month strip** on top: procedures · fees · casts & slabs · ILI · dressings · Docterz only | clinic_lists.page('proc') inside (g.xp_inner) |
| **Prices & consumables** | the procedure half of his rate page, unfolded | owner_sheets.page with kind=proc |
| **Procedure room** | one card: the Scan App's figures for the month — bought (dealer challans), revenue less bought, Fibrecast in stock, waiting for you — read from `assets.db` **READ ONLY** (as xray_place reads film bills), each figure a link into `/scanapp/procroom`; below it a link card "Kal ke procedures — Shavez's morning screen (05-Dec: 2 slips)" | assets.db ro; no Scan App file changed; a PLANNED line names the read, the Scan App chat told |

`/finance/slips/lists/proc` redirects to the List tab for his login (as `/lists/xray` does today). The old Procedures tile url moves to `/finance/slips/proc`.

### K3 · The film log — daily consumption by size, and wastage (xray_film.py, xray_place.py, clinic_lists.py)

**K3a · The daily consumption table (his ask).** A NEW table at the top of Film & stock, **one row per day, both sizes side by side**, every day from the 1st to today (Sundays and empty days as 0), from the slips — so it never depends on a count:

`Day · 8×10 billed · 11×14 billed · wasted 8×10 · wasted 11×14 · machine reading (if counted that morning: films left per size) · gap (on the day a count closes a span: used − billed − wasted, per size)`

Month foot: billed per size · wasted per size · films bought this month (bills) · days with a gap. The S981 count-to-count table stays below it, folded, renamed **"Machine check — count to count"** (it is the proof, not the daily view). Excel follows the new table.

**K3b · The same figures alongside the X-ray list.** Each day header on X-rays › X-ray list gains "8×10 n · 11×14 m" (films on that day's lines, the list's own per-row figures summed) — the "alongside" he asked for, with no second rule.

**K3c · Wastage entry — him only.** On Film & stock (and a one-line form on Today's size cards): *Day (default today) · size · films wasted · why (repeat exposure / printer jam / blank or fogged / other, one word)* → NEW append-only table `xf_waste` (day, size, films, why, by, at, void), audited through `_audit_safe`, voidable from the same form; refused for any login but manoj (xray_film's own owner test). Where it is read:
- the daily table (K3a) and the S981 table: **difference = used − billed − wasted**; a day explained by wastage is not "a day with a gap";
- the Today month card and "December so far": "Wasted: n 8×10 · m 11×14" and the gap net of it;
- the staff log page: the gap net of wastage, with the words "kharab film n (Dr Manoj ne likha)" — staff see the explanation, are never asked for one (his 29-Oct rule stands);
- Income & costs: a line under Variable, "Films wasted — n films · Rs X at this year's cost per film" (information; the films' money is already in the bills — never a second cost).

**K3d · The month card (F-a).** Machine films and gap on the Today card come only from spans that **start** on or after the 1st; a span that straddles the month is shown as its own muted line ("07-Nov → 01-Dec: 148 used · +9 — counted with November"). Same rule in `_month_so_far`.

**K3e · A count is the morning's opening (his ruling 08:33, F-b).** The "late after 11:00 → joined to the next morning" rule goes: every count saved on day D is D's opening figure, whatever the clock; spans run count day to count day; the staff save loses nothing and gains nothing (no tick). The day log's "der se ginti — do din milake" words and `late`/`check` flags retire; "check" stays only for a span of more than 3 uncounted working days. The 28-Nov, 30-Nov and 03-Dec counts become ordinary mornings when the spans are worked out again from the figures (append-only data, nothing rewritten).

**K3f · Cosmetics (F-c):** "Morning counts saved" one line per save; the study-size pointer reads "Prices & films per X-ray".

### Order and size

K1 (portal.py, grants, NEW desk_place.py) → K3 (the film log, the ask that brought this) → K2 (new page). Each kit: walk on a copy with a control red, cold review + second look, live read by a sub-agent, his publish + one line. K2's `assets.db` read and K1's grants change get PLANNED lines; the Scan App chat is told at K2's close.

### What he will see after
- Six tiles in Patients, every name English, X-rays and Procedures first; one Slip desk with the check beside it; nothing he uses taken away (every old address still answers).
- Film & stock opens on a day-by-day table of both film sizes, every day, with his wastage beside it and the machine's check below; the X-ray list shows the films per size on every day; Today's month card no longer carries November's machine figure.

---

## 4 · Not done here, by his word
Nothing built, no kit number taken, no file placed. The mock-up for his look (three boards: the folder after · Film & stock with the daily table and the wastage form · the X-ray list day line): https://claude.ai/artifact/U4hf4wjTds7xUSCUojT94X — v1.1 (6 tiles, English names, the count rule), not yet passed by him. START_HERE_620's other items (the lab PC files, Shavez's month list, GST proofs) wait.

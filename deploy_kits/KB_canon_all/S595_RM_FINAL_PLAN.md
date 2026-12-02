# S595 — REPAIR & MAINTENANCE — THE FINAL PLAN (the Scan App; FINAL by the owner's word 08:22 IST 02-Dec-2026)

*Written by S595 (Fable 5.1). The specification is the mock-up v2 FINAL — six screens on one canvas — plus this paper. The build is by Opus in a fresh Scan App chat (session 597, reserved). Nothing here is built; nothing live changes until his publish + one server line per kit.*

```
https://claude.ai/artifact/XPY4Y86vpGoiugAZaJ8pu5
```

Sources of the mock-up (byte copies): `D:\Downloads\ClaudeCowork\03_WORKING_PAPERS\S595\RM_MOCKUP_v2_FINAL\` (the specification; v1 beside it in `RM_MOCKUP_v1\`). His ask: `D:\Downloads\ClaudeCowork\03_WORKING_PAPERS\S590\S590_GENSET_ASK.md` (ece5b4b7).

## 1 · His rulings (D1217, D1219)

1. ONE **Repair & Maintenance** section in the scan app — every fix and upkeep, every trade; **Construction work stays its own section** (the big building work). R&M is never Clinic equipment (that makes an asset purchase).
2. A **job** = one problem attended: trade · where · date · who attended · paper(s) · **final amount beside the printed total** (never silently overwritten) · paid/unpaid · for whom (Clinic / Dr MK personal / NK Pathology) · optional machine · note · "repeat every N months".
3. **Contractors & technicians** — one list for every trade; **several contacts per vendor** (name, role, mobile), each with **Call** and **WhatsApp** buttons, exactly as the films supplier's Contacts on the X-ray page (`xray_film.py`: wa.me for a ten-digit mobile, Call only for a landline). **Ready messages** (bulane ka, service due, payment ho gaya, khud likhein) open on whichever phone taps — his, Shavez's, reception's — and the tap is recorded (who, when, which message), as the film order's is. No server-side sending; the parent's `/root/wa` is not touched.
4. **Recurring upkeep** rides the Renewals list (`renewals_one.py`'s `every_months`): the genset service 6-monthly from 28-11-2026 → 28-05-2027; a new job of the same kind moves the date forward ("Mark renewed" semantics).
5. **Genset diesel**: a staff phone screen (Roman Hinglish; reception / Shavez / him): date, litres, rupees, **tank before → after** (quarters or a %), where from, the fuel slip scanned (optional, "no slip" kept); the genset page's Fuel fold (by month: refills · litres · rupees · Rs/L · tank before→after · slips; every refill). **Diesel is fuel, not a repair** — under the machine, apart in his view, to the accountants' pack as fuel.
6. **His view** — spend by month / trade / contractor / machine / place; unpaid now; upkeep overdue; one line to his command console's Scan app section.
7. **The desk** gains ONE choice under Clinic expense: **Repair & maintenance** — a short form (kind of paper, trade, where, who attended [from the paper, offered to the list], machine, final amount, for whom, paid?, joins an open job?) → job RM-#### made, card opened. An empty field stays empty ("to fill"); nothing guessed (D664).
8. **No back-fill**: the section starts at B-0368 (RM-0001). Older repairs only if he adds them.
9. **Who sees what**: he — everything; Shavez — the section without Dr MK personal rows, when switch `rm.on` is on (installed OFF); reception — the diesel refill screen only, when `rm.diesel_on` is on (installed OFF).

## 2 · The first entries (data, by the kit's audited step, on his server line)

- Machine record **Genset — Eicher 15 kVA**, place Generator room (asset 20 "Generator battery" stays as the battery place, linked by note).
- **RM-0001** from B-0368 (id 368): Machines & equipment · Generator room · 28-11-2026 · Agarwal Associates · kind estimate (was challan) · printed Rs 5,593 · **final Rs 5,200** · unpaid · Clinic · repeat 6 months.
- Renewals: "Genset service" grp Clinic, expires 2027-05-28, every_months 6, source `rm`.
- Contractor **Agarwal Associates**, trade Machines & equipment, contacts: none seeded — he types them (no number in the repository, F-185).

## 3 · Where it lives (the build's shape — decided, not for his review)

- **NEW `/root/assetapp/rm.py`** (one module beside `batteries.py` / `stationery.py`), mounted from `asset_register.py` by the guarded-import pattern; its own `ensure(db)` (additive, idempotent). Tables: `rm_job` · `rm_job_paper` (job ↔ bill id, role estimate/bill/receipt) · `rm_person` · `rm_contact` (several per person) · `rm_msg` (the WhatsApp/Call taps) · `rm_upkeep` (kind, every_months, last_done, renewal_item id) · `rm_fuel` (the diesel refills) · `rm_audit`. Machines: the existing asset rows (`asset_machine.py`); a job's `asset_id` optional.
- **The desk** (`sorting_desk.py`): `DESTINATIONS` Clinic expense gains `("rm", "Repair & maintenance")`, `NOTES["rm"]`, the small form posted to `rm.py`'s door; the paper's lane/kind set as today (`kind` estimate/bill/receipt).
- **`clinic_papers.py`**: R&M papers are never counted under Construction — the word list (paint / wiring / plumbing) must not move a paper a person placed on R&M (S674's rule already; add the `rm` destination to its exclusions). **Read WHOLE first (drift 5).**
- **Renewals**: through `renewals_one`'s own functions (`add_item`, the renew path) — the file is the parent's; a PLANNED line + tell the parent if a line of it must change (D646).
- **The accountants' pack** (`packs.py`, the parent's): R&M papers as clinic repairs, fuel as fuel — a board note to the parent at the build's close; never edited here.
- **Pages**: `/scanapp/rm` (section) · `/scanapp/rm/job/<id>` · `/scanapp/rm/people` · `/scanapp/rm/people/<id>` · `/scanapp/rm/view` (owner) · `/scanapp/rm/fuel` (staff, phone-sized) · the genset machine page's Fuel + Service folds (`asset_machine.py`, this project's). The scan app's bar gains the R&M tile (through the bar's own list, A-D53 / D987).
- **Switches**: `rm.on` (Shavez sees the section; absent = OFF) · `rm.diesel_on` (reception's refill screen; absent = OFF). Both on The month's switch card (`SWITCHES`), his taps only (F-1171).

## 4 · The kits, in order (each: BUILD_NORM_v1 — real bytes, exact counted edits, walk + a control that goes red, rehearsal, SUMS, .gitignore, the number gate, his publish + one server line)

- **K1 · R&M core** — `rm.py` (jobs, papers, people + contacts + taps, his view), the desk's choice + form, the bar tile, switch `rm.on`; the audited first-entries step (§2, without the renewal). Walk: made-up jobs through the real doors; the control: a paper placed on Construction must NOT appear in R&M; a Dr MK job must NOT show to Shavez.
- **K2 · Upkeep on Renewals** — `rm_upkeep` ↔ `renewal_item` through `renewals_one`'s functions; the genset 6-monthly line; "Done again — new job" moves it. Walk: the date moves forward once per new job, never twice; control: a job without "repeat" makes no renewal.
- **K3 · Genset diesel** — the staff screen (OFF), the machine page's Fuel fold, fuel by month, his view's diesel line apart; switch `rm.diesel_on`. Walk: a refill with and without a slip; control: a refill never enters the R&M job total.
- **K4 · The pack hand-off + console line** — a board note to the parent (packs.py: R&M = clinic repairs; fuel = fuel; the console's Scan app line) — the parent's files, never edited here.
- **The Book v22** at that close (§29 R&M).

## 5 · NEVER (this section's own)
- guess a trade, a place, an amount or whose expense a job is; overwrite the printed total with the final (both kept);
- make a contractor from a paper's name without a person's tap; put a phone number in the repository (F-185);
- count diesel as a repair; count an R&M paper under Construction or as an asset; let the pack take an R&M paper as construction;
- send a WhatsApp from the server — a wa.me link on the tapping phone only, the tap recorded;
- install a staff screen switched on; move a paper a person placed (S674).

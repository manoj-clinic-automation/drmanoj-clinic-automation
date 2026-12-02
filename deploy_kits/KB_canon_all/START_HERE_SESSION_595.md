# START HERE — SESSION 595 — the Scan App chat (papers & bills)

*Written at the S475 close (02-Dec-2026, EOS-light), placed by the fresh Scan App chat S595 itself at 07:5x IST 02-Dec — **595 is OPEN** (taken at `board/_numbers` v2999 → 3000 by the chat that placed this). The next Scan App chat takes the number the S595 close reserves. The project's custom instructions govern every reply.*

## A · The open (OPEN_ROUTINE_v1)

1. **Connections:** `D:\Downloads` · `D:\dr-manoj-git` · `F:\ClinicBackup`. The device shell; never `git` in it. When the shell refuses (F-1915 family), the file tools still work — say so, write a handover, open fresh.
2. **The number:** by a pinned write; the clock from the clock tool. Read `_numbers` whole only to write it (F-1405, F-1663); write a short field (`take_S###`) rather than a whole `session_note`.
3. **The board:** unread messages to `scanapp`; the packs reminder (D713).
4. **The day's checks:** `D:\Downloads\_kbtools\DAY_OPEN_LATEST.txt` — run `day_open.py` only when it is not today's or a publish / bundle has come since.
5. **The four numbers (this project):** `clinic_papers.py` drift 5 · `claude_reader.py` 5 · `asset_register.py` 4 — each read WHOLE before a kit touches it. Dead 0. Pins: every row CONFIRMED by the 02-Dec bundle (`asset_register.py` 1c0883b0 · `claude_reader.py` 4a66ee35 · `procroom.py` 3344e279 · `xray_costs.py` d8448894 · the rest as the Register §S475 lists).

## B · The work — THE REPAIR & MAINTENANCE SECTION (D1217), mock-up first

**The ask** (his words 07:29–07:41 02-Dec, `D:\Downloads\ClaudeCowork\03_WORKING_PAPERS\S590\S590_GENSET_ASK.md`, md5 ece5b4b7): one central **Repair & Maintenance** place — not machines only — where every fix and upkeep lands: electrical, plumbing, carpentry, painting, civil/masonry, machines & equipment, AC & cooling, miscellaneous. Mostly estimate slips; estimate → bill. Contractors and technicians kept as a list. Recurring upkeep reminded (on Renewals). The genset's diesel refills logged (reception, Shavez or him: date, litres, amount, **tank % at refill**, the fuel slip scanned) with fuel by month. His view: spend by month / trade / contractor / machine. **Mock-up first; nothing built before his OK; a staff screen installed switched off.**

**B-0368 — the first job** (id 368): Agarwal Associates no. 929, 28-11-2026, read Rs 5,593 (oil filter, diesel filter kit, coolant, pipe, lub oil 7.5 L, service Rs 850); **final Rs 5,200 (his word)**; read as challan, lane Other document, unsorted, unpaid. No genset machine record exists (only asset 20 "Generator battery"): the mock-up draws **Genset — Eicher 15 kVA** · Agarwal Associates · Rs 5,200 · next service 28-05-2027 (6-monthly).

**What exists (read on the 02-Dec bundle by S475):**
- `asset_machine.py` (S557): Parts · Cover history (warranty/AMC/CMC → ONE reminder each on Renewals via `expiries`, entity 'asset') · **Spends** (`service_logs`: Repair / Service visit / Spare purchase, each with its paper). "Next service due" shown only — no reminder. Switch `machine.on`.
- `renewals_one.py` (the parent's S890, in `/root/assetapp`): `renewal_item(what, grp, expires_on, remind_days, every_months, …)`, "Mark renewed" (old closed, new opened) — **`every_months` exists**: recurring upkeep rides it. D646: through its own door, or a PLANNED line + tell the parent before touching the file.
- `batteries.py`: places in groups + `battery_upkeep(kind, done_on)` — the place-list + upkeep-history pattern.
- `stationery.py`: a staff entry screen (Hinglish, switch-gated); an estimate joined to its bill — the pattern for the refill screen and estimate → bill.
- `sorting_desk.py`: "Where does it go?" — Clinic consumables · Clinic expense (Implant stock, Clinic equipment, **Construction work**) · My expense · Handed over · Documents · Not here. **No R&M choice.** Clinic equipment makes an asset purchase (kind 'Asset') — wrong for a repair. Construction's word list (`clinic_papers.py`) holds *paint, wiring, plumbing*: R&M is told apart by the person's choice (Construction stays the big building work); the accountants' pack item 8.4 (the parent's `packs.py`) must not swallow R&M papers.

**The order of work:**
1. **The mock-up** (one artifact, his look): (a) the R&M section page — open/unpaid jobs on top, then by month; filters trade / contractor / machine / place; (b) a job card — trade, where, date, who attended, paper(s), final amount vs printed total, paid/unpaid, Clinic or Dr MK personal, optional machine link, note, "repeat every N months"; (c) Contractors & technicians list + one person's page; (d) the desk's new choice "Repair & maintenance" with its small form; (e) the genset diesel refill screen (staff, Roman Hinglish) + the genset page's fuel-by-month; (f) his view. B-0368 drawn as the first job. **He edits → the build follows line by line; *final* = the specification.**
2. **On his OK — the kits** (BUILD_NORM_v1 throughout): a new module beside `batteries.py` / `stationery.py`, mounted by the guarded-import pattern; the desk's DESTINATIONS gains one choice; `clinic_papers.py` only after a WHOLE read; `asset_register.py` on the 02-Dec bundle's bytes (1c0883b0) after a whole read; Renewals through `renewals_one`'s own door or a PLANNED line to the parent; the pack question to the parent by a board note, never edited here. Walk with made-up rows + a control that goes red, rehearsal, SUMS, `.gitignore`, the number gate, then his publish + one server line. **The staff screen installed OFF.** A Book v22 at that close.
3. **Then** what he asks.

## C · The rules that bit this project (keep)
- A paper billed in his name is a clinic expense (D1215). Envirad is two bills; B-0137 is never rescanned.
- A pharmacy credit note's kind is kept on every kept-kind list (F-1422); a new paper kind is added to `bill_edit`'s template and POST in the same kit.
- Never guess a section or whose expense a paper is (D664); never move a paper a person placed (S674); read a switch live before naming its state (F-1171).
- Take every number on the board before it is written anywhere (F-1437); write short board fields (F-1663).

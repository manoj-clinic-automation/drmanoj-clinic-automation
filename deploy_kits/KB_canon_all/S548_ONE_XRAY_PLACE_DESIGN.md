# S548 — ONE X-RAY PLACE — design for the build (the parent; his "ok" 00:39 IST 29-Nov-2026)

**His words.** 28-Nov 20:02: plan ONE X-ray place. 29-Nov 00:34: "We don't type the film bills — staff scans them and they get auto populated mostly, sometimes they wait in sorting desk." 00:39: "Ok" on screen v1 (with the 00:34 change) and on what happens to the old pages.
**Screen (his look, approved):** https://claude.ai/artifact/L3cSz1BeUtyfjnXSprnTaW (Design canvas: Main = Today; Tabs = the other four).

## What is built

ONE owner page **X-rays** — `https://followup.dr-manoj.in/finance/xray` (owner gate as `owner_sheets` / clinic_lists: login manoj) — five tabs:

| tab | content | source today (code reused, never copied) |
|---|---|---|
| Today (opens) | per size: films left in the machine, days left, spare boxes, order line + WhatsApp; yesterday: X-rays, films on slips vs machine, gap, counted by; **Needs you**: scanned film bills waiting in the sorting desk (link to the desk), X-ray kinds with no film size (→ Prices tab), photos waiting > 7 days (→ X-ray photos); the month so far (X-rays, fees, films used per size, film bought ₹, days with a gap) | `xray_film.py` (cards, daily table, alerts), `clinic_lists.py` (counts, ₹), `check_screens.py` photo states, `assets.db` read-only for film bills / sorting-desk state |
| Film & stock | the daily table + new boxes, opening boxes, correct a morning count, contacts, settings | `xray_film.py` /log body (owner parts) |
| X-ray list | search, month / range, Excel, day-grouped rows, photo state | `clinic_lists.py` X-rays tab |
| Costs | FY by month (films · service/AMC · batteries · total), film bought by size (boxes, ₹, cost per box); a bill waiting in the sorting desk shown "waiting in the sorting desk" with its link; link to the Scan App's X-ray costs page | the Scan App's `xray_costs.py` figures, read from `assets.db` READ-ONLY (as `xray_film` already does) — **no Scan App file changed** |
| Prices & films per X-ray | the X-ray lines: price, film size, films per X-ray, both sides on one film; tap to edit | `owner_sheets.py` X-ray half (same POST routes) |

## What happens to the old pages (his ok, 00:39)

- **Scan App X-ray page** `/scanapp/xray`: unchanged, stays in the Scan App (the Scan App's own; NOT touched). Costs tab reads the same figures and links to it. Its menu entry is dropped only on his later word.
- **Film log** `/finance/slips/film/log` (owner view): redirects to the Film & stock tab. `/subah`, `/list` and the staff pages unchanged; Excel addresses kept.
- **X-ray & procedures** `/finance/slips/lists/xray`: redirects to the X-ray list tab; the tile is renamed **Procedures** and opens the procedures tab.
- **Procedures & prices**: keeps procedure prices; its X-ray half stays reachable until he is happy with the new tab.
- **Tiles**: NEW "X-rays" (Patients group, manoj); "X-ray & procedures" → "Procedures". "X-ray photos" unchanged (linked from Today). The film-log tile offer (C of START_HERE_548) is folded into "X-rays".
- **Staff**: Shavez's morning count (Hinglish), the staff X-ray list, Aaj ka kaam lines — unchanged (their links to /log for checkers now land on the tab).

## Build notes (Opus, a fresh parent chat)

- Files (the parent's own): NEW `/root/finance/xray_place.py` (blueprint `/finance/xray`, render-only, calls into `xray_film`, `clinic_lists`, `owner_sheets` functions), `xray_film.py` (owner /log → redirect), `clinic_lists.py` (/lists/xray → redirect for the owner), `/root/portal/portal.py` + `tile_grants.json` (tiles). Mount in `finance_app.py` — read it whole first (drift).
- FROM bytes from the newest bundle (F-472); DECLARED-PENDING: `xray_film.py` 8f2f9080 (S981), `tile_grants.json` 325a7655 v50 (S978).
- No Scan App file; a PLANNED line still names `/scanapp/xray` as read-only use of `assets.db`, the Scan App chat told at the close.
- Walk on a made-up db with a control red; live pages read by a sub-agent (counts only, F-1651); cold review + second look.

# S1661_OWNER_NO_POPUPS — the pop-ups on your pages, answered inside the page

*The parent · S788 · 26-Dec-2026 · Opus 5.5 · his 'start 1' 12:20.* After S1660 (the Call button), the same fix for every page he opens, at once.

**Why.** His Claude-app browser cannot answer the browser's own boxes — `confirm()` (yes/no), `prompt()` (type a word), `alert()` (a notice): a button that asked one did nothing and said nothing. S788 counted about 110 across finance, portal, the register, the ledger and the Scan App.

**What changes, for login manoj only** (staff screens untouched): one small script on each of his pages answers the boxes inside the page —
- **yes/no:** the button turns yellow; a bar at the foot asks the question with **Yes, go ahead** / **Cancel**; the same button tapped again (after 0.7 s, within 8 s) also goes ahead; 8 s untouched and it goes back — the house's two taps (S818);
- **type a word:** the bar with a text box (the old words in it), **OK** / **Cancel**; OK runs the button again with the words;
- **a notice:** its words in the bar, **OK**, gone by itself after 12 s;
- a box asked after a server answer (not from a tap) keeps the browser's own — rare.

**Files.** `/root/portal/home_frame.py` 7f777afd → TO (`dialogs()` in `after()`: finance — Sanjeevni's and NK's pages he opens included —, portal, register; read whole at S788). `/root/staff_ledger.py` 03f59f0d (S1657) → TO (one `after_request` through `home_frame.dialogs`). The Scan App (its own app, ~25 boxes) is told on the board. Restarts finance, portal, register and the ledger once (seconds each). **Switch:** `touch /root/finance/_off/S1661` — his pages as before, no restart.

**Proof.** `walk_s1661.py` 18/18: owner / staff / JSON / POST / the switch, and the page script in jsdom (a yes/no button, a yes/no form, type-a-word, a notice, a double tap, a box outside a tap, a question with page code in it shown as words); the live home_frame red. The ledger's S1657 walk 3/3 on the new ledger file. `rehearse_s1661.sh` 12/12.

**check: crawl** (no address changes).

Install: `publish S1661` (Termius), or after the double-click: `cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/S1661_OWNER_NO_POPUPS/install_S1661_OWNER_NO_POPUPS.sh`

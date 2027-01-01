# S1784_STOCK_SELF_REPAIR — the parent, session 831, 1-Jan-2027 — F-2566 (D1659; the owner's "Go", 06:00)

**What went wrong.** On 31-Dec one Marg report that did not fit the others stopped the pharmacy's stock build from 09:42 to 15:03. The doctor saw it within the hour, but an S2 goes to the card only, so nobody was told. The cause was mended by S1769; the next odd report would have stopped the build in the same way.

**What changes.**
1. `finance/spine/spine_build.py` dbc499c3 → TO. When the gate fails, a report that arrived after the last build that took everything is set aside, the newest first, one at a time and then together, until the gate passes. Nothing is deleted: each run, every 10 minutes, tries the whole store first, so a fitting report ends it by itself. A gate that fails for any other reason has nothing to set aside and stays failed as before. `spine_state.json` gains `aside`, `full_success_iso`, `failing_since`. Off: a file `HEAL_OFF` in `/root/finance/spine/`.
2. `finance/stock_ask.py` (new). A purchase report set aside: Amir is asked on WhatsApp for the purchase pair again, in the words of his own page, once a day, 08:00 to 21:00, on the road his messages already use. Sale and stock reports come again by themselves; nobody is asked. Off: setting `stock_ask.on` = off, or `/root/finance/_off/S1784`.
3. `finance/doctor_core.py` 33e13c91 → TO. The card names the report set aside (*treated*; *open* with what is needed after a day). A build that stands still for an hour becomes S1: the owner's phone rings once. With it, the Scan App's ask of 30-Dec: `scanner_full.js` has its own row in `WIDGET_SURFACES`.

`amir_page.py`, `amir_day.py`, `amir_visit.py` are not touched (Sanjeevni is building there).

**Proof** (device VM, the 1-Jan bundle and database copy, the store rebuilt from MargArchive). The real fault of 31-Dec, with S1769's repair taken out, now repairs itself: exactly the 09:37 list is set aside. Walk 9/9: A nothing wrong · B one bad list, the stock equals A's · C still aside on the next run, then a fitting list ends it · D two bad reports together · E another reason: nothing aside, nothing swapped · F a report that is not new is not set aside · G the card and the message, once a day · H half an hour no ring, an hour one ring, once · I after a day, what is needed. The old files fail 8 of 9; five mutants are each red; with nothing wrong the old and the new build give the same stock. The spine's own selftest: 71 checks OK.

Install, in Termius: `publish S1784` (about six minutes). Undo: `bash /root/deploy/repo/deploy_kits/S1784_STOCK_SELF_REPAIR/undo_s1784.sh`

check: `spine-compare` (extended: `aside`, and `gate` at S1 after an hour).

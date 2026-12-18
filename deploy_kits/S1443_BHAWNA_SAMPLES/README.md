# S1443_BHAWNA_SAMPLES
NK Pathology, session 732, 18-Dec-2026. Part 1 of Dr Bhawna's portal, from the FINAL drawing (screens 1-6).
- lab_bhawna_pages.py (new): /finance/lab/b (samples of a day), /b/patient (readings, critical value, PS, send back, what happened), /b/you, /b/pending, /b/reception (find any old report), /b/ps, and her home.
- Switch: /root/labdata/_on/BHAWNA_PAGES. Only the owner turns it on or off, on the page. Until then she keeps her old home and desk; the owner sees the new pages with one line saying so.
- lab_journey.py: the second tap of a hand-over uses no second PS; a reprint or a send-back does.
- lab_journey_web.py: PS / PSNK / PSDTH on the PS page; the statement's PS line is on her copy and the owner's, not on reception's (D1511, D1514).
- lab_door.py: one mount. bhawna_home.py (the parent's file): serves the new home; ?old=1 shows the owner the old one; any fault falls back to the old one.
- A critical value is always among the red ones, also when its report prints no range. What cannot be compared says so.
- walk_s1399, walk_s1345, walk_s1423: the count of mounts and the words of the PS line follow this kit.
- The home's frame check (walk_s1401, 4914 answers) was run with the switch off: no byte changed.
Pins: TO_PINS.md5. Undo: undo_s1443.sh.

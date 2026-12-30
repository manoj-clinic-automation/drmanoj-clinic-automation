# S1738_SCANNER_STAPLED — the Scan App, session 826, 30-Dec-2026

**Why.** His look at the new scanner on the phone (10:07): edges, speed and accuracy fine on a dark desk; but a stapled bill whose first page
is turned back over the staple leaves a triangle over the top-left corner, and the edges are not found properly (he had to take the pages
apart). And his 10:01: no way to the scan page from his own menus.

**What he sees.** 1 · On the new scanner, page 2 of a stapled bill gets its outline with the corner under the fold in its right place, and
captures itself like any page — page 1 folded behind, a triangle lying over the corner, or page 1 lying turned over beside it. A plain
sheet goes the old way, untouched. 2 · `Go to` on every scan-app page has **Scan a paper**, first in "Papers coming in" (Shavez's too, while
his Go to menu is on). Reception and today's scanner: nothing changes. The switches stay as he left them.

**How.** `/root/assetapp/scanner_full.js` 2e0965e4 → TO: `findPage` — the widget's finder first; when it finds nothing, or an outline with a
side on no real edge, the sheet's long sides are taken as lines and the corners are where they meet (two whole sides at least; no side less
than 40 % real). `/root/assetapp/scanapp_home.py` f72c94bd → TO: one row. Beside it: after a
blurred page is refused the hint reads "Photo saaf nahi — Retake dabao" (it said "Yeh page aa chuka").

**Proof.** 37 drawn stapled sheets (half sheet, A4, A4 with a table; the fold small, middle, large; four ways the first page lies) and 36 at
random angles, desks and folds: the worst corner was 60 to 590 px out of 1632 before, now under 10 on the folds that broke the outline;
where the old outline was right or a little generous (a triangle inside the sheet's own shape) it is kept. Not found: a white sheet
on a pale desk with a fold (as before). The twelve plain scenes: the same outline to the pixel. The whole browser walk of S1734 again: 84
green; the stapled walk green, S1734's file red on it. `walk_s1738_app.py`: the app's pages for four logins as before but for the one line.
Rehearsed on a box-shaped root (dry, red at 4, red at 5, install, again, undo, drift). The sheets are drawn, not real: his phone is the proof.

## Install (the owner)
`cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1738_SCANNER_STAPLED/install_S1738_SCANNER_STAPLED.sh`

## Undo
`bash /root/deploy/repo/deploy_kits/S1738_SCANNER_STAPLED/undo_s1738.sh`

check: crawl -- no new address; the intake linked from Go to.

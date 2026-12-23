# S1576_DESK_PHONE — the sorting desk on a phone and the Fold (the Scan App, session 763, 23-Dec-2026)

**His word:** 22:06 IST — on the phone a paper opens with no Back button, the phone's Back lands on the portal, the scan is a narrow
band, the Fold has no proper picture; the lines and places should be more intuitive. **FINAL 22:25 IST** on the mock-up
https://claude.ai/artifact/DYBByNJyTs8yHfQCoR2H4r (no edits of his on it) — the specification.

**The cause:** the desk is three fixed columns (list 220 px, scan, form 440 px+) with no small-screen layout; on a 375 px phone the scan
column was measured at 0 px wide, on the Fold about 220 px. Opening a paper made no history step, so Back left the page.

**What it places**
- NEW `/root/assetapp/desk_mobile.py` (pin in the installer): below 1100 px wide only —
  - the list as cards with a picture of each paper's first page (the existing thumbnail door);
  - a paper: a bar with ‹ Desk / Next ›; the phone's Back goes paper → list (and step 3 → step 1), never to the portal; the scan full
    width as pictures of its pages (NEW doors `/desk/m/pages/<id>`, `/desk/m/page/<id>/<n>?rot=` — pdftoppm, ImageMagick for a photo;
    the thumbnail's own rules: a scanning login its own papers, Personal the owner's alone), Turn, Full screen, page n of N;
  - phone: three steps Check · Kind · Where; 'Looks right — next ›'; places as two-column tiles, the suggestion on top with 'Use this'
    / '✓ chosen', the rarer groups behind 'More places ▾'; the lines as cards; Save sticky at the bottom; a small picture of the scan
    in the bar to look again;
  - Fold opened (701–1100 px): the scan on the left (390 px), the whole form on the right, the list from '☰ n waiting'.
  The desk's own code, saving and wording are untouched; the computer screen (wider than 1100 px) is exactly as before.
- `/root/assetapp/asset_register.py` c9e52f54 → one guarded block appended (rebuilt on the box from its own bytes).
- Switch **desk.mobile** (the Switches card, *Sorting desk on phone and Fold*): OFF at install — Shavez keeps today's desk until you turn
  it on; you have the new layout at once.

**Proved:** walk_s1576 24/24 on the real app with a made-up database and made-up scans (the old file, the control, 15 red); 4 mutants
each red; S1571, S1570 and S1564's walks unchanged on the new file; the page's script parses (node). **On the live desk from his
login, the script and style put in by hand (nothing saved):** at 375 px the list became cards with pictures; a real tap opened the
paper, 'Looks right' went to step 3, Back went to step 1 and then to the list; at 884 px the scan sat at 390 px beside the form
(479 px) with every section and Save; at 1400 px every added part was hidden and the three columns were as today. Installer rehearsed
on a made-up root: dry, red at 4 and 5 (put back), install, again (ALREADY), undo, drift (STOP).

**Install (after the publish):**
```
cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1576_DESK_PHONE/install_S1576_DESK_PHONE.sh
```
**Undo:**
```
bash /root/deploy/repo/deploy_kits/S1576_DESK_PHONE/undo_s1576.sh
```

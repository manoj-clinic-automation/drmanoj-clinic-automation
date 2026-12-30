# S1734_SCANNER_FULL — the Scan App, session 826, 30-Dec-2026

**Why.** His FINAL of 30-Dec 09:03 on the scanner mock-up v5.1 (`https://claude.ai/artifact/3pcMqhZqdyGWAhA677Qa6z`), D1766; the plan
`S820_SCANNER_V3_PLAN.md`. Half the clinic scans and a quarter of NK's are saved as the whole photo: an A4 held close runs off the picture
and its edges are never found, and today nobody sees that until after the photo.

**What he sees at install: nothing.** Everything is OFF; every page stays byte for byte as it is. On his Switches card, four new lines:
`New phone scanner, for you` (scan.v3_me, OFF) · `New phone scanner, for everyone` (scan.v3, OFF) · `New scanner takes the page itself`
(scan.v3_auto, ON) · `New scanner: Purana scanner link` (scan.v3_old_link, ON).

**When a switch is on**, on the bill intake only: the month line, then the lanes ("Sanjeevni" for the pharmacy lane; the lane's key is
unchanged); a lane tap opens the camera over the whole phone. The paper's border is followed live: yellow while it moves, red with "Thoda
peeche — poora kaagaz dikhao" when a corner is off the picture (nothing is captured then; the round button refuses twice, the third press
takes it — never a dead end), green when steady; then the ring fills and the page captures itself into the counted stack. The same sheet
left lying, or with its number just written on it, is not taken again by itself. Save from the camera, the stamp over it, the camera on
the next paper. Challan / Summary chips, Gallery, File, the optional review (Kinare, Ghumao, Phir se, Pehle, Hatao), Band and the phone's
own Back ask before pages are dropped.

**Files.** NEW `/root/assetapp/scanner_full.js` · `/root/assetapp/asset_register.py` 421aaeac → TO (8 counted edits: one address
`/scan/full.js`, the switch, the intake's second face) · `/root/assetapp/switches.py` 690fce30 → TO (four lines). `scanner_widget.js`
b936f0f3 and its seven surfaces: not touched. The upload door, the reader, the duplicate checks: not touched.

**Decisions beside the plan.** Two switches in place of one with a `for` field (the card has plain ON/OFF taps): his login, everyone. The
camera picture is shown whole (object-fit contain), not cropped to the tall screen: a crop hides about 40 % of what the camera takes and
would cost about a quarter of the sharpness. The full-size finder is used when it agrees with the outline the person saw; else the outline
is the page. A box that is not lighter than what lies round it (a table on the sheet) never captures itself.

**Proof.** `copied_s1734.py`: 59 functions (the finder, the straightening, the blur stop, the queue, the stamps, the PDF, the corner
handles) are `scanner_widget.js`'s own text, byte for byte. `walk_s1734_app.py`: the real app on a made-up root — switches off, 35 intake
pages (4 logins and nobody) byte for byte as the live file serves them; the right login gets the new face; the upload door as before; the
control (the live files) red. On the PC, not by the installer (the box has no browser): the new screen in a real Chromium with a made-up
camera (`03_WORKING_PAPERS\_EVIDENCE\S826\`) — 84 checks green: the desk, half sheets, two bills of one supplier, A4 too close / past
every side / with a big table / whole, a pale desk, blur, the net failing, no camera, no library, the Fold and a small phone, and the same
bill through today's scanner and the new one: the upload equal field for field, the PDF the same size and picture. Mutants red: without
the edge rule 10 of 13, without the same-page rule 9 of 20. Rehearsed on a box-shaped root with node and PIL hidden (dry, red at 4, red at 5, install, again, undo, drift).
**Not proven yet:** a real phone's camera — his look first; and the ten real photos of A4 bills from Shavez's S21 FE before staff use.

## Install (the owner)
After the publish, on the phone: `publish S1734`. Or the PC fallback:
`cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1734_SCANNER_FULL/install_S1734_SCANNER_FULL.sh`

## Undo
The two switches OFF is the way back at once. Whole: `bash /root/deploy/repo/deploy_kits/S1734_SCANNER_FULL/undo_s1734.sh`

check: crawl -- one new address (/scan/full.js), served like the widget; the intake as before while the switches are off. The parent: a second row for scanner_full.js in doctor_core.WIDGET_SURFACES once it is live.

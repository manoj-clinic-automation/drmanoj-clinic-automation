# S1740_SCANNER_SHAVEZ_FIRST — the Scan App, session 826, 30-Dec-2026

**Why.** His 13:11: the stapled bill works; the light desk does not (managed with a dark sheet under the paper); *"do not disturb the
Sanjeevani flow because it is already optimum"*. His 13:12: *"we should start with this"*. As S1734 stood, `for everyone` would have put the
new scanner on the Sanjeevni lane too, and there was no way to begin with Shavez alone.

**What changes, for a login with the new scanner on.** The scan page opens as today's page. **Sanjeevni: today's page, today's scanner,
nothing moved.** A tap on Clinic, NK Pathology, Other document or Personal expense (or Open camera with one of them chosen) opens the new
full-screen camera at once; the month, the challan mark and the note come along. A page taken but not saved, or a bill still going up, is
never left behind: that tap does what it does today. From the new page a Sanjeevni tap goes back to today's page once every paper has its
number. This holds for his login too.

**Switches card.** New: `New phone scanner, for Shavez` (scan.v3_shavez, OFF) · `New scanner on Sanjeevni bills too` (scan.v3_sanj, OFF).
Nothing changes for the staff at install.

**Files.** `/root/assetapp/asset_register.py` e70a68ac → TO · `/root/assetapp/switches.py` f8c7bf68 → TO. `scanner_full.js` and
`scanner_widget.js` not touched.

**Proof.** `walk_s1740_app.py`: switches off, 110 intake pages byte for byte as the live file; on, today's page byte for byte but for one
script; Shavez's switch moves nobody else; with scan.v3_sanj on, every face as S1734 made it; the control red. On the PC, a real Chromium
with a made-up camera (`03_WORKING_PAPERS\_EVIDENCE\S826\S1740\`): 21 checks of the two pages together green. Rehearsed on a box-shaped root.

## Install (the owner, in Termius)
`publish S1740`

## Undo
The switches OFF is the way back at once. Whole: `bash /root/deploy/repo/deploy_kits/S1740_SCANNER_SHAVEZ_FIRST/undo_s1740.sh`

check: crawl -- no new address.

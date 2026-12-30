# S1751_SCANNER_SLIM_NUMBERS — the Scan App, session 826, 30-Dec-2026

**Why.** His 20:22: in the new scanner the old stamp number keeps showing after a scan and takes a lot of space; Back shows large tiles of the
finished scans on the page behind.

**What changes, in the new scanner only.** A saved bill's number is one thin line (small picture, the number, *kaagaz par likho*, the pages) for
ten seconds, or until the next page is in; then it stays as a small chip beside *Challan hai?*. On the page behind: the same thin line, then one
small line, *Abhi ke number: …*. A paper scanned before keeps its red line thirty seconds; a failed upload keeps its line and *Dobara bhejo* until sent.
Today's scanner (Sanjeevni, reception) is not touched.

**File.** `/root/assetapp/scanner_full.js` 575af8d7 → TO. `renderStamps` is now this file's own; the other 58 copied functions are still
`scanner_widget.js`'s own text (`copied_s1751.py`).

**Proof.** A real Chromium with a made-up camera (`03_WORKING_PAPERS\_EVIDENCE\S826\S1751\`): flow, review, slow net, failed net, blur, and the
two pages together (Shavez's switch): green; the live file red. On the box: the app's walk and the copied-functions proof.

## Install (the owner, in Termius)
`publish S1751`

## Undo
`bash /root/deploy/repo/deploy_kits/S1751_SCANNER_SLIM_NUMBERS/undo_s1751.sh`

check: crawl -- no new address.

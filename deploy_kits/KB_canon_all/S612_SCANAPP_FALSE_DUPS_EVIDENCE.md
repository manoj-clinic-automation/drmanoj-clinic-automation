# S612 · evidence for the Scan App: November statements wrongly marked as duplicates (read 04-Dec-2026 11:5x IST, his login, /scanapp/bills, read only)

His ask 11:12 IST: "A summary without vendor name, sent by LK, is tied to Drug Deal's scan 397; false flags for 4 of this month's summaries that they
are duplicates of old scans -- analyse." His word 11:50: the faults stay as they are, so the Scan App sees them. NOTHING corrected.

## Set aside by the S441 double-scan rule ("supplier + bill-number tail + amount within 2%"), 03-Dec 18:12
| scan | paper | read as | set aside as copy of | that one is |
|---|---|---|---|---|
| B-0391 | Daanshi Nov statement, 30-11, Rs 5,377 | Summary | B-0305 | Daanshi bill A000243, 10-11, Rs 5,377 (the month's only bill) |
| B-0392 | Singhal Nov statement, 30-11, Rs 1,292 | Summary | B-0362 | Singhal bill T005681, 26-11, Rs 1,292 (the month's only bill) |
Cause: a one-bill month's statement prints that bill's number and the same total.

## Amber "second scan of ...?" -- the image near-miss (dHash, 4-6 coarse bits, any dealer, any kind, 90 days)
| scan | paper | flagged against | that one is |
|---|---|---|---|
| B-0388 | Deepam Nov statement Rs 30,213 | B-0299 | Deepam Oct statement Rs 32,114 |
| B-0389 | A.A. Nov statement Rs 9,876 | B-0208 | Kedar bill A000211 Rs 5,360 |
| B-0390 | Ess Kay Nov statement Rs 9,281 | B-0317 | Yogendra bill T021838 Rs 3,822 |
| B-0394 | Radha Nov statement Rs 3,163 | B-0290 | Radha earlier statement Rs 4,038 |
| B-0396 | Shivaaz Nov statement Rs 50,851 | B-0366 | Mannat bill A000516 Rs 2,495 |
| B-0397 | L.K.'s statement (no dealer printed) Rs 7,700, 15-11 | B-0340 | L.K. bill RT-112262 Rs 3,242 |
| B-0399 | Bass bill A019995 Rs 2,032 | B-0389 | A.A. Nov statement |
| B-0381 | return slip R-0003 | B-0299 | Deepam Oct statement |
| B-0376 | A.A. bill 0000549 Rs 6,234 | B-0303 | Daanshi Oct statement |
| B-0349 | Janta bill JP28001 Rs 2,814 | B-0303 | Daanshi Oct statement |
| B-0339 | L.K. bill RT-112490 Rs 1,915 | B-0303 | Daanshi Oct statement |
| B-0303 | Daanshi Oct statement Rs 8,603 | B-0151 | (vendor+amount, bill number unread) |
The amber is cleared by _dup_after_ocr only when BOTH sides carry a bill number -- a statement never has one, so it never clears.

## B-0397's dealer
Read as "DRUG DEAL BAREILLY". His word: it is L.K. DRUG HOUSE's statement, no dealer name printed on it.

## The rule fix asked of the Scan App (its files: /root/assetapp/asset_register.py _dup_by_fp/_dup_after_ocr; /root/shared/scan_checks_s441.py run_pass; the reader)
1. A Summary is never a double of a bill (kinds differ); a statement is a double only of another statement of the same dealer, same period and total.
2. The image near-miss only between two papers of the same read dealer and kind; cleared by itself when the totals differ.
3. A paper with no dealer printed reads "not read" -- never a guessed dealer.
4. The proof: these exact papers. The fix's own one-time pass restores B-0391/B-0392, clears every amber above, and B-0397's dealer comes from his word.

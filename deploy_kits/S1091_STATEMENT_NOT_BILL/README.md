# S1091_STATEMENT_NOT_BILL — kit S1091 · 04-Dec-2026 · the Scan App chat's session 605 · Sanjeevni S612's ask, his word 11:12 IST

**What it fixes.** On 03-Dec reception scanned 13 November statements (B-0388 to B-0400). Eight of them were marked wrongly:
- **B-0391 (Daanshi) and B-0392 (Singhal) were set aside as second scans of bills.** In a month with one bill, the statement shows
  that bill's dealer and total and has no bill number of its own. So the S441 check asked reception "same paper?" about the
  statement and the bill, and the answer "same" (18:12) set the statement aside. The question should never have been asked.
- **B-0303** (Daanshi's October statement) carried the same mistake as an amber, from the S409 vendor-and-amount near-miss against
  B-0151 (Daanshi's one October bill).
- **11 image ambers** ("second scan of …?") sat between statements and bills, a return slip and a statement, and two statements of
  different months. These are printed forms that look alike. The S409 amber clears itself only when both sides have a bill number,
  and a statement never has one, so these never cleared.
- **B-0397** (L.K. Drug House's statement, no dealer printed on it) was read as "DRUG DEAL BAREILLY".

**What it does.** A statement, a stock voucher (return slip) and a bill are three kinds of paper. Two papers of different kinds are
never one paper: never a sure double, never a "same paper?" question, never set aside, never amber. Two statements of different
months are two papers. After a paper is read, an image amber clears itself when the two papers are of different kinds or months, or
when both dealers are read and differ, or when both amounts are read and differ by more than 2%. A dealer name made only of trade
words, a "dealer" word and the city is no dealer's name, so it reads "not read" and the dealer comes from a person. When the scan app
starts, one pass settles what is already there:
- open questions about two kinds of paper are answered "different";
- ambers between two papers are cleared;
- a scan the server set aside as a double of another kind of paper is put back on the pharmacy lane (as S826 does), and the pair is
  recorded as two papers.

A checker's own "Duplicate" tap on a paper is never undone. Every change is in `bill_audit`, under `server (S1091 …)`.

**Files** (FROM → TO in `TO_PINS.md5`), one block each, nothing above it edited:
- `/root/shared/scan_checks_s441.py` 5c934bdb → d6f78a0f. The block goes before the main guard; the finance app's Purchase orders
  only reads this file.
- `/root/assetapp/asset_register.py` 725aa710 → 50f8efac. Appended.
- `/root/assetapp/claude_reader.py` 4a66ee35 → fea4045f. Appended.

No setting, no crontab line, no staff screen changed.

**Proof.**
- `walk_s1091_app.py` is green 23/23 on the REAL scan app (its own made-up database, made-up dealers). It covers the 03-Dec shapes
  W01–W18 and the negatives N1–N4: a true second scan of a bill is still set aside, a bill's look-alike is still left for a person,
  the same statement scanned twice is still asked about, and a real dealer keeps its name.
- The control on the live files: 17 checks went red, as they must, and the negatives stayed green.
- Three mutants were all killed: the kind test dropped, the checker guard dropped, and the dealer-name guard dropped.
- On the new files: S973's walk 26/26, S1052's walk 14/14, S826's walk green, and S754's walk with 0 failed.
- `rehearse_s1091.sh` was run on a made-up root.
- At [3/6] the installer runs the pass on a COPY of the live database and prints what it would put back and clear.

**Install** (his publish + one line):
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1091kit && \cp -rp /root/deploy/repo/deploy_kits/S1091_STATEMENT_NOT_BILL /tmp/s1091kit && bash /tmp/s1091kit/install_S1091_STATEMENT_NOT_BILL.sh`
[5/6] prints the papers the start's pass put back and those recorded as two papers (stamps only).

**Undo:** `bash undo_s1091.sh` puts the three files back. The papers it put back stay filed.

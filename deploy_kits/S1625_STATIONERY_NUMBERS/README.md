# S1625_STATIONERY_NUMBERS — a numbered item on a challan asks for its numbers

Scan App chat, session S768, 25-Dec-2026. His words at 19:56 IST: Variety's stationery challan of today was added, but it never asked for the numbers of the receipt books and booking slips that came, and the stationery does not show the addition.

**Why it happened**

- A numbered item (slips, receipt books, booking slips) is counted by its number ranges, the "new prints". A sorted challan line only adds a number of books, which a numbered item never reads.
- No step asked for the range.
- The challan's lines were sorted to NK, and NK lines never count into the clinic's stock anyway.

**What it does**

- NEW `/root/assetapp/stk_numbers.py`.
- `/root/assetapp/stationery.py` changes from ff8f3bdd to 7cc31178: one guarded block placed before the file's own `__main__` part. It mounts the new file last. If the new file cannot load, everything runs exactly as before.
- **"Numbers to enter"** stands at the top of three pages: his Stationery page, Stationery diya and Stationery sort. Staff see it in Devanagari, he sees it in English. It shows for the owner and for whoever may sort.
  - **What it lists:** every numbered line on a live stationery paper, Clinic or NK, sorted from 14-Dec-2026 (the day after his list of every print), that has no number range yet. The start day is the setting `stationery.numfor_since`.
  - **From / To filled in for you:** From is the printed-up-to number + 1. To is From + books × the book's size − 1. Both can be changed.
  - **Save** makes the print on the paper's day, with a note naming the challan. The numbered stock, "printed up to" and the order's settling then follow.
  - **"This is it"** takes a print already typed by hand on or after that day.
  - **"No numbers on these"** closes a line without a range.
  - **Refused:** a range that overlaps an existing print.
- **"Printed up to N"** is now shown on the one page's numbered rows whose number in use cannot be read: the lab's booking slip and receipt book, and the clinic's receipt book.
- **New table:** `stk_numfor`. It writes `stk_print` (new rows only) and `stk_numfor`, nothing else.

**After the install** the card shows Variety's challan B-0484: 2 booking-slip books (suggested 8601–8800) and 10 NK receipt books (suggested 10501–11500). The numbers are to be checked against the books themselves.

**Install** (after his publish):
```
cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1625_STATIONERY_NUMBERS/install_S1625_STATIONERY_NUMBERS.sh
```

**Undo:**
```
bash /root/deploy/repo/deploy_kits/S1625_STATIONERY_NUMBERS/undo_s1625.sh
```

**Proof**

- `walk_s1625.py`: 38 checks green. The live file (the control) has 29 red.
- 8 mutants all red.
- The card's buttons, driven in a headless browser: 6 of 6 green.
- The earlier walks give the same result on the new file as on the live file: S1396 10/10, S1371 34/35, S1357 17/18. The one red in each of the last two is already red on the live file.
- Rehearsed on a made-up root.

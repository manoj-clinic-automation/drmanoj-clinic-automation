# S1628_STATIONERY_NUMBERS_RANGES — more than one number range on a line

Scan App chat, session S768, 25-Dec-2026. His words at 20:22 IST: the NK receipt books on B-0484 run from 10301 to 11400, but one book is skipped in the numbering, 10801–10900. And 10301–10500 is already on his list of 13-Dec.

**What it does**

- `/root/assetapp/stk_numbers.py` changes from 9423002a to 040dabbc. `stationery.py` stays 7cc31178.
- **"+ another range (a book skipped in the numbering)"** on each line of "Numbers to enter", up to 6 ranges. A ✕ takes a range off again.
- **The total** "= N numbers / expected" turns red until the ranges add up to the books that came.
- **A print already on file:** a range that wholly covers a print typed earlier and not yet tied to any paper takes that print as part of these books. The answer says so, and only the new parts become prints.
- **Refused:** a range that cuts into such a print, or touches a print already tied to another challan, and two ranges that overlap each other.
- **New table:** `stk_numfor_part` holds every print a line's ranges hold.
- **For B-0484 he types** 10301–10800 and 10901–11400. Saved as: 10301–10500 (his 13-Dec entry, taken), plus new prints 10501–10800 and 10901–11400. That is 1,000 numbers, 10 books.

**Install:**
```
cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1628_STATIONERY_NUMBERS_RANGES/install_S1628_STATIONERY_NUMBERS_RANGES.sh
```

**Undo:**
```
bash /root/deploy/repo/deploy_kits/S1628_STATIONERY_NUMBERS_RANGES/undo_s1628.sh
```

**Proof**

- `walk_s1628.py`: 51 checks green. S1626's file (the control) has 10 red.
- 4 mutants all red.
- The page script in a headless browser: 9 of 9 green.
- Rehearsed on a made-up root.

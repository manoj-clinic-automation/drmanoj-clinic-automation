# S1626_STATIONERY_NUMBERS_NK — an all-NK challan asks for its numbers too

Scan App chat, session S768, 25-Dec-2026. S1625 went live at 20:11 IST, but its "Numbers to enter" box stayed empty for Variety's challan B-0484.

**Why:** when every line of a challan is sorted to NK, the stationery sort moves the paper to the NK Pathology lane (`lab_purchase`). S1625 looked only at papers on the clinic's stationery lane.

**What it does**

- `/root/assetapp/stk_numbers.py` changes from b01171f6 to 9423002a. Nothing else changes; `stationery.py` stays 7cc31178.
- A paper on the NK Pathology lane is now read by the same rule the NK statement uses: not a second scan, not set aside.

**Install:**
```
cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1626_STATIONERY_NUMBERS_NK/install_S1626_STATIONERY_NUMBERS_NK.sh
```

**Undo:**
```
bash /root/deploy/repo/deploy_kits/S1626_STATIONERY_NUMBERS_NK/undo_s1626.sh
```

**Proof**

- `walk_s1626.py`: 40 checks green (S1625's 38, plus the NK-lane paper and the set-aside one).
- S1625's file (the control) has 3 red.
- The mutant is red.
- Rehearsed on a made-up root.

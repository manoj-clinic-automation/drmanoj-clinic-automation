# S1630_STATIONERY_BOOKING_READ — the booking slip's books left, read from NK's own records

Scan App chat, session S768, 25-Dec-2026. His words at 20:47 IST: "In use, not read yet" is a flaw that needs fixing.

**What it does**

- `/root/assetapp/stk_numbers.py` changes from 46906072 to ab137b9e. `stationery.py` stays 7cc31178.
- **The Booking slip's count** is now its books LEFT. It is read from NK Pathology's `/root/labdata/lab.db`, read only, numbers only (board line `planned_S768_labdb_ro`).
- **When a book counts as out:** each printed book (100 numbers) is OUT once any of its numbers has been used, or once it is registered to a doctor or desk. A number is used if it is on a sample or a collection that was not cancelled, or on a cancelled slip (a cancelled slip is used up). A registration is a `lab_book` row.
- **Under the name:** the books out, the number last used, and the slips used in 30 days.
- **If lab.db cannot be read**, the row shows S1629's "books that last came".
- **The NK receipt book** is unchanged: its numbers are recorded nowhere yet. That waits for his word.

**Install:**
```
cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1630_STATIONERY_BOOKING_READ/install_S1630_STATIONERY_BOOKING_READ.sh
```

**Undo:**
```
bash /root/deploy/repo/deploy_kits/S1630_STATIONERY_BOOKING_READ/undo_s1630.sh
```

**Proof**

- `walk_s1630.py`: 60 checks green, on a made-up lab.db. S1629's file (the control) has 3 red.
- 4 mutants all red.
- The installer prints what it reads from the live lab.db (counts only).
- Rehearsed on a made-up root.

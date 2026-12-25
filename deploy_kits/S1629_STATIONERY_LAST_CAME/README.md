# S1629_STATIONERY_LAST_CAME — numbered rows show the books that last came

Scan App chat, session S768, 25-Dec-2026. His words at 20:31 IST: the NK booking slip and receipt book rows show "—" in the count, though their numbers are now saved.

**Why:** a numbered row's count is *books left*: printed up to, less the number in use. For the lab's booking slip and NK receipt book, the number in use lives in NK's data and is not read yet.

**What it does**

- `/root/assetapp/stk_numbers.py` changes from 040dabbc to 46906072. `stationery.py` stays 7cc31178.
- **The count:** such a row now shows the books that last came, e.g. "10 books (25-12)". That is the numbers of the newest challan line tied to it, including a print taken as part of it, or else its newest print.
- **Under the name:** the row says "number in use not read yet".
- **Books left** follow once NK's number in use can be read. This is asked on the board as `scanapp_S768_to_nk_inuse`.
- Rows whose number in use is read (OPD, X-ray, physio) are untouched.

**Install:**
```
cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1629_STATIONERY_LAST_CAME/install_S1629_STATIONERY_LAST_CAME.sh
```

**Undo:**
```
bash /root/deploy/repo/deploy_kits/S1629_STATIONERY_LAST_CAME/undo_s1629.sh
```

**Proof**

- `walk_s1629.py`: 55 checks green. S1628's file (the control) has 5 red.
- The mutant is red.
- Rehearsed on a made-up root.

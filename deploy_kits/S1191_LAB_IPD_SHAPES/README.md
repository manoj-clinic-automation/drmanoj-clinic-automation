# S1191_LAB_IPD_SHAPES — the lab reader takes three more ways the IPD is typed

NK Pathology, session 659, 08-Dec-2026, on S1190 part 1 (installed 16:05). `/root/labdata/lab_reader.py` 35f05c65 → TO
(TO_PINS.md5). S1190's first live read counted Oth_refno shapes on DTH bills: `IPD NO=9` 63, `IPD N0=9` 7 (a zero for
the O), `IPDNO=9` ~13 were not taken as IPD numbers. The pattern now takes them (still never `R-9` / `R NO=9`, a
receipt). Every bill's IPD is read again once from its Oth_refno (setting `ipd_rule` = S1191) and the admissions
rebuilt. `run --wait` waits for a running pass (the install's own). Walk 28/28 on made-up copies; control 6/6 red.
Install: his publish, then the one line at the head of the installer. Undo: `undo_s1191.sh` (the file back from
`lab_reader.py.bak_S1191_35f05c65`). Pin BLIND (`/root/labdata` is not in the nightly bundle).

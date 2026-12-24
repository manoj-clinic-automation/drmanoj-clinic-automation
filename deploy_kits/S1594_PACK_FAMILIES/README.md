# S1594_PACK_FAMILIES — one medicine under several Marg packs (Sanjeevni S762, 24-Dec-2026)

Plan v2.1 step 2g · `S760_RESTART_PLAN` kit A. `/root/finance/med_names.py` learns the pack families (ONKET DT / ONKET DT 15T,
LINVIZ 600 / 6T, TRAMATEE P TAB / 15T, CORCIUM K2 / 15T), knows which pack is bought now (the newest Marg purchase line) and asks a NEW
family on his *Names to confirm* box with the suggested answer. `data_doctor.py` counts FAMILY_ORDER (a retired pack on the system's newest
list: amber while the system order is held, red once it restarts) and FAMILY_ASK (an ask unanswered after its morning). `order_flow.py`:
one line, so `identity()` reads exactly what it read before. Readers for kits B and C: `med_names.family()` / `current_of()`.

Install (phone): `publish S1594` — or after PUBLISH_ALL.bat on the PC:
`cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/S1594_PACK_FAMILIES/install_S1594_PACK_FAMILIES.sh`

Undo: `bash /root/deploy/repo/deploy_kits/S1594_PACK_FAMILIES/undo_s1594.sh` (files back; every S1594 name-list row deleted).
Proof: walk 21/21 on the 24-Dec copy (control: the old files 9 red), 11/11 mutants red, Python 3.9.25, installer rehearsed.

# S1222_RM_GROUPS_BY_NAME — the quick log's groups by the machine's name

Scan App, session 676, 12-Dec-2026. The owner's report 02:11 IST on the live quick log (S1220, live 02:07):
*"Printer computer button opens other items also, similar issue with other buttons also."*

**The cause (read on his live screen, read only, 51 items):** the groups followed the register's category first — and the register files
phones, a door lock, smart switches and LED lights under 'IT / Electronics', the ACs and TVs under 'Other'. So Printer / computer showed
22 items, Building showed both ACs and both TVs, and the vehicle batteries sat under Genset.

**What changes:** the machine's NAME decides first, the category only when the name says nothing —
Vehicle (the vehicles and a vehicle's own battery) · Genset / UPS / inverter (genset, UPS, inverter, any other battery) · AC / appliance
(AC, TV, telephone, mobile, fridge, cooler, geyser …) · Printer / computer (printer, laser, Epson, laptop, PC, monitor, Dell …) ·
Building / wiring (LED lights, door lock, smart switch / wifi / node, lift, traction, CCTV …) · then Lab / Clinic by category. Printers
come first in their group; two machines of the same name read 'Mobile (1)', 'Mobile (2)'. Nothing is stored; a saved service keeps its
machine. His 51 items, by the new rule: printers & computers 10 · vehicles 8 · genset/UPS 5 · lab 3 · clinic 1 · AC & appliance 6 · building 7 + the four places.

**File:** `/root/assetapp/rm.py` 09163e1b (S1220) → TO in `TO_PINS.md5`. One counted edit (`make_s1222.py`): `block_s1222.py` before the
run section; qgroup and quick_items RE-BOUND at load (F-2038).

**Proof (cloud workspace, a code-only pack, made-up 2031 rows):** walk 8/8 twice; control 6 red on S1220's file; 3 mutants killed (the
appliance rule out; the same-name numbering out; the vehicle-battery rule out). The other kits' walks on the new file unchanged: S1220 14 ·
S1213 15 · S1059 55 · S1068 20 · S1126 12 · S1131 5 · S1142 19 · S1150 18 · S1151 11 · S1153 13 green; S1120 J2, S1077 P1, S1124 O2/M3/X1
red by design (as before). The live shape on a copy of the live database at [3/6]. Rehearsal on a made-up root.

**One server line:**
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1222kit && \cp -rp /root/deploy/repo/deploy_kits/S1222_RM_GROUPS_BY_NAME /tmp/s1222kit && bash /tmp/s1222kit/install_S1222_RM_GROUPS_BY_NAME.sh`

**Undo:** `bash /tmp/s1222kit/undo_s1222.sh` — rm.py back from `rm.py.bak_S1222_09163e1b`.
S1222_RM_GROUPS_BY_NAME · Scan App S676 · 12-Dec-2026

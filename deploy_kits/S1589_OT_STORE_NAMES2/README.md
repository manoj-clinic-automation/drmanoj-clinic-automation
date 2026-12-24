# S1589_OT_STORE_NAMES2 — the names S1588 left open, from his answers

Scan App chat, session S763, 24-Dec-2026, from his answers at 06:37 and 06:46 IST. This is a second one-time data fix of `/root/assetapp/assets.db`, table ots_item. No code changes and nothing restarts.

**What it does**

- **17 renamed, with the generic and the master-list item:**
  - Qmol IV (paracetamol) 1000 mg · Neurof (propofol) 20 ml · Primacort 100 mg · Zole IV (pantoprazole) 40 mg
  - Medzole and Mikarol (midazolam) 5 ml · Raninz (ranitidine) 2 ml · Tramarod (tramadol) injection
  - Betadine lotion 100 ml · Betadine scrub 50 ml (Betadine 7.5% surgical scrub is sold as 50 ml and 500 ml)
  - Distilled water 5 ml ampoule · Gloves ortho No.7 · IV cannula (Nipro) · Canofix (cannula fixator)
  - Nickcin and Mikka Bee (amikacin) 500 mg · Kitapill (ketamine) vial (the master list has no ketamine: not linked)
- **4 doubles switched off**, and any kit line on them re-pointed to the kept line:
  - Betadine → Betadine lotion 100 ml
  - Betadine scrub → Betadine scrub 50 ml
  - Distilled water → the 5 ml ampoule
  - Catgut Chromic SFN4259 (1) → Chromic 4259 (1)
- **2 added:** Patopan (pantoprazole) injection (Raninz and Patopan were one line); Gloves ortho No.7.5.
- Quantities are left as they were; the one-time count sets them.
- His own links are never moved. A line changed by hand since is skipped.

**Install (after S1588):**
```
cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1589_OT_STORE_NAMES2/install_S1589_OT_STORE_NAMES2.sh
```

**Undo:**
```
bash /root/deploy/repo/deploy_kits/S1589_OT_STORE_NAMES2/undo_s1589.sh
```

**Proof**

- `walk_s1589.py`: 19 checks green. S1588 is applied first on a made-up store seeded like the live one.
- 5 mutants all red.
- At install the fix is tried on a copy of the day's store first.

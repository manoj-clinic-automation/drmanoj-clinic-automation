# S1585_OT_COUNT_BOX — the injection box as its own section

Scan App chat, session S763, 24-Dec-2026. His words at 04:22 IST: "INJECTION Box should be a separate section like the sutures."

**What it does:** `/root/assetapp/ot_count.py` changes from ea6306b9 to 4e021da7, and nothing else changes. The count page's sections are now:
- टाँके (sutures)
- इंजेक्शन (antibiotics, medicines)
- Injection बॉक्स (its own section)
- OT का सामान

A new line added in the box section takes the box's category. `asset_register.py` stays at 9dbadafe.

**Install (after S1584):**
```
cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1585_OT_COUNT_BOX/install_S1585_OT_COUNT_BOX.sh
```

**Undo:**
```
bash /root/deploy/repo/deploy_kits/S1585_OT_COUNT_BOX/undo_s1585.sh
```

**Proof**

- `walk_s1585.py` (S1584's walk with the four sections): 31 checks green on the new file. The live file (the control) has 4 red.
- Rehearsed on a made-up root.
- S1584's own walk now reads the box section as moved, by design.

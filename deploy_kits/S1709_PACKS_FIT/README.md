# S1709_PACKS_FIT — the packs page fitted to one laptop screen (the parent, S809, 29-Dec-2026)

S1708 (installed 14:04) read live at 1366×768: the table ended at 812 px (rows wrapping to two lines). `/root/finance/packs.html` 7c6e0b30 → TO_PINS: every row on one line (the long words end in … and show whole on hover), the four scanned bundles folded into one row **Scanned bundles for the accountant (4)** that opens to the four (each its own tick), Sent so far shows the last two batches (the earlier ones one tap away), Needs you now at most four lines. Measured on the live page in the assistant's browser at 1366×768: the table ends ~570 px. Nothing on the server changes.

Install (phone): `publish S1709` — or after PUBLISH_ALL.bat on the PC:
`cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/S1709_PACKS_FIT/install_S1709_PACKS_FIT.sh`
Undo: `bash /root/deploy/repo/deploy_kits/S1709_PACKS_FIT/undo_s1709.sh`.

**Proof:** `walk_s1709.py` = S1708's walk + W13 (the fit's pieces on the page); control (the live S1708 page) red on W13. The page's script run in a test browser on the copy's real state: no error, 13 rows, the bundles row opens to its four. Rehearsal on a made-up root.

**check: none** — the page's doors are read by the 05:45 login walk as before.

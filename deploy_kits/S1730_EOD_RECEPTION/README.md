# S1730_EOD_RECEPTION — the reception mobile works and prints Darpan's evening sheet (Sanjeevni S819, 30-Dec-2026)

His 05:26: "How will he print the day statement? Reception mobile is one which I want as additional one for this system."

**What it does.** The reception mobile's shared login `reception` opens the evening sheet `https://followup.dr-manoj.in/finance/darpan/eod` (as Darpan does, in Devanagari), types the POS UPI total, prints: the A4 sheet's **Print** opens Android's print screen → the reception HP laser, as the order sheets do. A tile **दिन का हिसाब** joins the Sanjeevni tiles on the reception mobile's home and on Darpan's home.

**Files.** `/root/finance/darpan_eod.py` 899bc292 → TO (a login named in the setting `darpan_eod.extra_logins`, default `reception`, holding the porders maker row, is treated as staff on these pages only). `/root/portal/portal.py` 8d1e609f → TO — **the parent's file** (board `planned_S819_portal_eod_tile`): one appended block in S1715's shape; every other login's home byte for byte as today; `tile_grants.json` untouched.

**Proof.** `walk_s1730.py` 50/50 on the 30-Dec copy (S1726/S1728's 44 + reception reads, types, prints and opens the sheet; another porders maker not named is refused; the setting emptied shuts it), control 46/50 red. `walk_s1730p.py` 7/7 on the real portal with made-up logins (the tile once, right after the Sanjeevni tiles, for reception and darpan; every other home byte for byte), control red. Rehearsal dry/install/again/undo/drift/red4/red5.

**Install.** `publish S1730`. PC fallback after `PUBLISH_ALL.bat`: `cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/S1730_EOD_RECEPTION/install_S1730_EOD_RECEPTION.sh`. Undo: `bash …/undo_s1730.sh`.

check: crawl — the login walk opens `/finance/darpan/eod` as reception too.

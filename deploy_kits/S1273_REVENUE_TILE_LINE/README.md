# S1273_REVENUE_TILE_LINE — the Docterz Revenue tile's line (the parent, S690, 13-Dec-2026)

On his FINAL mock-up https://claude.ai/artifact/Gf3dwM8bLqctqmjaw7ZrU5 (board PortalTiles) and his "Go" (17:23 IST). Needs S1272.

**What changes (the parent's files)**
- `/root/portal/portal.py` 3cc83689 — one block before `__main__`: a small script on his portal home gives the **Docterz Revenue** tile its own line.
- `/root/finance/owner_console.py` 1cd41b85 — one block: the door `/finance/console/api/revenue-tile` (his login alone).

**What he sees on the tile**
- Report in: `Sat 12-Dec ₹25,400 · report in 20:58` (a pill in the tile's own colour).
- Report late (slips were logged that day): `Mon 14-Dec report not in — 21:45 alert sent` as a red pill. After 08:15 the next morning it reads `— 08:15 reminder sent`. On a Sunday it reads `report not in` and names no alert, because the alert does not run on Sundays.
- His not-sitting mark: `· you were not sitting`. No report and no slip: `· no clinic day` (grey).
- The day it speaks about: today from 21:45, before that yesterday — Sundays included (every day is a working day).
- Every other login keeps the tile's usual words.

**One line (the VPS):**
```
cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1273_REVENUE_TILE_LINE/install_S1273_REVENUE_TILE_LINE.sh
```
The portal and finance services restart, and each must answer 200 again. **Undo:** the same script with `--undo`.

**Proof:** walk 12/12 twice; control on today's files 0/12 (red, as it must be); the line read from the 13-Dec database copy ("Sat 12-Dec ₹25,400 · report in 20:58"); a cold review with a whole read of portal.py (SAFE; its Sunday finding and three suggestions applied); rehearsed on a made-up root.

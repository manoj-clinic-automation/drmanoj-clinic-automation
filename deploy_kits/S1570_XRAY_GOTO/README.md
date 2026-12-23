# S1570_XRAY_GOTO — the X-rays page in the scan app's Go to menu (the Scan App, session 763, 23-Dec-2026)

**His word:** 18:49 IST — "There was a X-ray page where all details were coming … tiles … X-rays done … expenses, fixed, variable …
Now when I go into the asset register and go to all pages, there is a link only for the X-ray films." — and "Proceed" 18:50.

**The cause:** the page is the parent's `/finance/slips/xray` (X-rays — everything in one place), live and whole (read from his login
18:5x: Today, Income & costs and the rest all filled). The scan app's Go to menu never linked it: its only X-ray line is the scan app's
own *X-ray films* (`/scanapp/xray`, the films' expenses).

**What it places:** `/root/assetapp/scanapp_home.py` 609b488f → f72c94bd — one line in his Go to menu, *Clinic stock*, after
*X-ray films*: **X-rays — everything ↗** → `/finance/slips/xray`. His menu alone (the page is his). Nothing of the parent's touched.

**Proved:** walk_s1570 10/10 on the real app with a made-up database; the old file (the control) 5 red; 3 mutants each red; installer
rehearsed on a made-up root: dry, red at 4 and 5 (put back), install, again (ALREADY), undo, drift (STOP).

**Install (after the publish):**
```
cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1570_XRAY_GOTO/install_S1570_XRAY_GOTO.sh
```
**Undo:**
```
bash /root/deploy/repo/deploy_kits/S1570_XRAY_GOTO/undo_s1570.sh
```

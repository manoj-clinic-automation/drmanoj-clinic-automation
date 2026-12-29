# S1715_REVENUE_TILES — the clinic and pathology revenue tiles in his Accounts & month-end folder (the parent, S812, 29-Dec-2026)

His words, 17:20: *"They should be in accounts and month section of portal"*; 17:37: *"put its tiles where I have asked you. Of the clinic revenue and for the pathology revenue both."* (Sanjeevni's revenue tile joins when the Sanjeevni chat builds its page — his ruling of 17:30 is on the board, `messages/parent_S812_to_sanjeevni_revenue_rule`.)

**The change** (`/root/portal/portal.py` 5eb6d834 → TO_PINS, one appended block in S1575's shape): two tiles at the end of his **Accounts & month-end** folder, his login alone — **Clinic revenue** → `https://followup.dr-manoj.in/finance/clinic/revenue` (S1712) and **NK revenue** → `https://followup.dr-manoj.in/finance/lab/month` (NK Pathology's My revenue). The folder's line reads "Packs · month checklist · renewals · income tax · revenue". Every other login's home unchanged; `tile_grants.json` untouched.

Install (phone): `publish S1715` — or after PUBLISH_ALL.bat on the PC:
`cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/S1715_REVENUE_TILES/install_S1715_REVENUE_TILES.sh`
About a minute; restarts clinic-portal once. Undo: `bash /root/deploy/repo/deploy_kits/S1715_REVENUE_TILES/undo_s1715.sh`.

**Proof (offline, the 29-Dec bundle's portal, made-up logins, in the device VM):** `walk_s1715p.py` (S1575's walk, its checks for these tiles) 8/8: manoj's folder ends with the two tiles in every switch state; the rest of his folder and home as today; the other seven logins' homes byte for byte as today's; nobody else sees them; nothing on stderr; tile_grants.json untouched. Control (the live portal.py): P01, P02 red. Rehearsal on a made-up root: forced red at [4/5] put back, install, ALREADY INSTALLED, undo, drift stopped at [2/5].

**check: none** — the portal's homes are read by the 05:45 login walk as before.

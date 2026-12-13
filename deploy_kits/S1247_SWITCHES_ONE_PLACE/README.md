# S1247_SWITCHES_ONE_PLACE — every switch in one place (Scan App S683, 13-Dec-2026)

His word 08:13 IST: the Switches section "lists only few switches, not the recent ones … it should be well made, proper, and gets updated whenever a new switch is created so that all the switch I know are at this place."

- NEW `/root/assetapp/switches.py`, mounted by ONE guarded block in `/root/assetapp/scanapp_home.py` (50b48cf9 → 5351b445).
- **Your Switches card** (The month page `#s551switches` and the scan-app home): every scan-app switch — 20 today — grouped by area (Scanning & papers · Sorting desk · Stock & procedure room · Machines, vehicles & repairs · Licences & staff jobs), each with one line on what it does, ON / OFF, one tap.
- **New switches join by themselves:** a later kit registers its switch in one line; if it forgets, the card still lists it under "Found, not yet described" (the app's own code and settings are read at start-up).
- **The finance app's two** made for the same work — Darpan's vehicles card and Sukhveer's morning-list line — shown with their state and a link to the page that switches them (read only).
- Switching **Sukhveer's jobs** ON here also sets its start line, exactly as its own page does.

**One line (the VPS):**
```
cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1247kit && \cp -rp /root/deploy/repo/deploy_kits/S1247_SWITCHES_ONE_PLACE /tmp/s1247kit && bash /tmp/s1247kit/install_S1247_SWITCHES_ONE_PLACE.sh
```
**Undo:** `bash /tmp/s1247kit/undo_s1247.sh` — the old eleven-switch card back.

**Proof:** walk 12/12 twice on the real app with made-up rows and a made-up forgotten switch; control on the live files 8 red; S1246 · S1244 · S1229 · S1216 walks the same with the new files; the live shape on a copy of the database; rehearsed on a made-up root.

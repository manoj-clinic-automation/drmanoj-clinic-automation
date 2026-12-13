# S1248_SWITCHES_NO_AAJ_ROW — one misleading row off the Switches card (Scan App S683, 13-Dec-2026)

His word 08:31 IST: the card's link for Sukhveer's list line "led to this page where I cannot find any switch".

- `/root/assetapp/switches.py` d861dbef → 037ef40d (one counted edit): the finance group's "Sukhveer's morning-list line" row is taken out. That line is already ON on his panel and stays quiet until **Sukhveer's jobs** (on the same card) is switched on — one switch, not two.
- Darpan's vehicles card stays in the finance group, with its own page.

**One line (the VPS):**
```
cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1248kit && \cp -rp /root/deploy/repo/deploy_kits/S1248_SWITCHES_NO_AAJ_ROW /tmp/s1248kit && bash /tmp/s1248kit/install_S1248_SWITCHES_NO_AAJ_ROW.sh
```
**Undo:** `bash /tmp/s1248kit/undo_s1248.sh`

**Proof:** walk 12/12 twice; control on the live files: only the fix's two checks red; S1247's walk changes by exactly its row check; S1246 · S1244 · S1216 the same; the live shape; rehearsed on a made-up root.

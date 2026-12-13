# S1268_NO_OLD_BACKLOG — the old backlog off Waiting on staff (the parent, S688, 13-Dec-2026)

His word 16:11 IST: "why keep old backlog?"

**What changes (needs S1267 installed)**
- `/root/finance/escalate.py` 7b723d6f → TO. The staff lines already late when Waiting on staff began are set aside ONCE, at this install, as "older backlog". They are not flagged and not pushed, and they sit folded in one grey line. A line comes back only if it grows (a higher count than it had). Work that becomes late from now on is flagged as before. The staff's own lists and pages are not touched.
- Data: one `baseline` row per such line in `esc_action` (by "S1268 baseline"). clinic-finance is restarted.

**One line (the VPS):**
```
cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1268_NO_OLD_BACKLOG/install_S1268_NO_OLD_BACKLOG.sh
```
**Undo:** the same script with `--undo` (the file back, the baseline rows removed).

**Proof:** walk 45/45 twice; control on the live file 37/45 (the eight backlog checks red, as they must be); rehearsed on a made-up root.
S1268_NO_OLD_BACKLOG · the parent S688 · 13-Dec-2026

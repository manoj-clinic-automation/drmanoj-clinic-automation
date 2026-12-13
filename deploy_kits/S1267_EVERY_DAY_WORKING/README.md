# S1267_EVERY_DAY_WORKING — every day counts for Waiting on staff (the parent, S688, 13-Dec-2026)

His word 16:02 IST: "Sundays are also working days, and practically all days are working except very occasional holidays."

**What changes (needs S1264 installed)**
- `/root/finance/escalate.py` 7dab1e87 → TO. Every day is a working day, Sundays and the days he is not sitting included. A day on which nobody has punched (a holiday) flags nothing and pushes nothing. "Tomorrow" now means the next day.
- The crontab line `# S1264_ESCALATE` runs every day (it was Mon–Sat). Exactly that one line changes; the line count is checked.
- clinic-finance is restarted.

**One line (the VPS):**
```
cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1267_EVERY_DAY_WORKING/install_S1267_EVERY_DAY_WORKING.sh
```
**Undo:** the same script with `--undo`.

**Proof:** walk 37/37 twice; control on the live file 33/37 (the four day-rule checks red, as they must be); rehearsed on a made-up root (dry, red, install, again, undo, drift).
S1267_EVERY_DAY_WORKING · the parent S688 · 13-Dec-2026

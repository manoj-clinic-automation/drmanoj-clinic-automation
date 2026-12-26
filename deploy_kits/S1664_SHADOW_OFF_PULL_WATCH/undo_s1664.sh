#!/bin/bash
# undo_s1664.sh -- S1664 back out on the server: the two marg_shadow cron lines (as they were on 26-Dec) appended to root's crontab again,
# if they are not there. Nothing else in the crontab is touched. (The manojz watchdog: copy pull_watchdog.py.bak_S1664_8d7fc79d back.)
KDIR="$(cd "$(dirname "$0")" && pwd)"; T="$(mktemp)"
cl() { if [ -n "${CRON_FILE:-}" ]; then cat "$CRON_FILE"; else crontab -l 2>/dev/null; fi; }
cw() { if [ -n "${CRON_FILE:-}" ]; then cat "$1" > "$CRON_FILE"; else crontab "$1"; fi; }
cl > "$T"
if grep -q "marg_ingest/marg_shadow.py" "$T"; then echo "the marg_shadow lines are already in root's crontab - nothing done"; rm -f "$T"; exit 0; fi
cat "$KDIR/shadow_lines.txt" >> "$T" && cw "$T" && echo "the two marg_shadow lines are back ($(cl | grep -c marg_ingest/marg_shadow.py) in root's crontab)"
rm -f "$T"

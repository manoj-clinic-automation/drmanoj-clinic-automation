#!/bin/bash
# undo_s1344.sh -- S1344_CARRY_CLOSE_NIGHT back out: the script and its cron line removed. Carries it closed stay closed (one way, as the
# daytime pass closes them); nothing else to put back.
ROOT="${ROOT:-/root}"; CRON="${CRONTAB_CMD:-crontab}"; TAG="# S1344_CARRY_CLOSE_NIGHT"
rm -f "$ROOT/finance/carry_close_night.py" && echo "carry_close_night.py removed"
if $CRON -l 2>/dev/null | grep -qF "$TAG"; then $CRON -l 2>/dev/null | grep -vF "$TAG" > /tmp/s1344_cron_undo.txt && $CRON /tmp/s1344_cron_undo.txt && echo "cron line removed"; rm -f /tmp/s1344_cron_undo.txt; fi

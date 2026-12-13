#!/bin/bash
# undo_s1266.sh -- S1266_AMIR_FAST_PAGES back out: stock_app.py from its backup, the warmer and the cron line removed, the side cache removed.
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; CRON="${CRONTAB_CMD:-crontab}"; TAG="# S1266_AMIR_FAST_PAGES"
B="$ROOT/finance/stock_app.py.bak_S1266_5d83a852"
[ -s "$B" ] && \cp -p "$B" "$ROOT/finance/stock_app.py" && echo "stock_app.py restored ($(md5sum "$ROOT/finance/stock_app.py" | cut -c1-8))"
rm -f "$ROOT/finance/report_warm_s1266.py" && echo "warmer removed"
if $CRON -l 2>/dev/null | grep -qF "$TAG"; then $CRON -l 2>/dev/null | grep -vF "$TAG" > /tmp/s1266_cron_undo.txt && $CRON /tmp/s1266_cron_undo.txt && echo "cron line removed"; rm -f /tmp/s1266_cron_undo.txt; fi
rm -f "$ROOT/finance/_cache/report_cache_s1266.db" "$ROOT/finance/_cache/report_cache_s1266.db-wal" "$ROOT/finance/_cache/report_cache_s1266.db-shm"
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-finance && echo "clinic-finance restarted"; }

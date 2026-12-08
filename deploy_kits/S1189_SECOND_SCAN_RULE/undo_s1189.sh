#!/bin/bash
# undo_s1189.sh -- S1189_SECOND_SCAN_RULE taken back: purchase_app.py back to 2e61d214 from its backup, s1189_rematch.py set aside, the
# 23:59 crontab line back to purchase_app.py rematch (from the line kept at the install, else rewritten), purchase.second_scan_rule 0,
# clinic-finance restarted. A paper the rule moved stays on its bill (a stored link stays): his Undo on the Purchase check page takes it back.
set -u
ROOT="${ROOT:-/root}"; VPY="${VPY:-/root/wa/venv/bin/python3}"; CRONTAB="${CRONTAB:-crontab}"; LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"; CRON_KEEP="${CRON_KEEP:-/root/deploy/S1189_cron_before.txt}"; ST="$(date +%Y%m%d_%H%M%S)"
B="$ROOT/finance/purchase_app.py.bak_S1189_2e61d214"
[ -f "$B" ] && \cp -p "$B" "$ROOT/finance/purchase_app.py" && echo "purchase_app.py back at $(md5sum "$ROOT/finance/purchase_app.py" | cut -c1-8)"
[ -f "$ROOT/finance/s1189_rematch.py" ] && mv -f "$ROOT/finance/s1189_rematch.py" "$ROOT/finance/s1189_rematch.py.removed_S1189_$ST" && echo "s1189_rematch.py set aside"
T=$(mktemp)
if "$CRONTAB" -l > "$T" 2>/dev/null && [ -s "$T" ]; then
  if grep -q -F "S1189_SECOND_SCAN_RULE" "$T"; then
    sed '/S1189_SECOND_SCAN_RULE/ { s#/finance/s1189_rematch.py rematch#/finance/purchase_app.py rematch#; s# S1189_SECOND_SCAN_RULE$##; }' "$T" > "$T.b"
    [ -s "$T.b" ] && [ "$(wc -l < "$T.b")" = "$(wc -l < "$T")" ] && "$CRONTAB" - < "$T.b" && echo "the 23:59 line back to purchase_app.py rematch"
  else echo "the crontab carries no S1189 line"; fi
else echo "!! crontab not read - line left; tell Claude (kept before: $CRON_KEEP)"; fi
rm -f "$T" "$T.b"
cd /tmp && "$VPY" -c "
import sqlite3, sys
c = sqlite3.connect(sys.argv[1], timeout=30)
c.execute(\"INSERT OR REPLACE INTO setting (key, value, note) VALUES ('purchase.second_scan_rule', '0', 'S1189 undone')\"); c.commit()
print('purchase.second_scan_rule 0')" "$LIVE_DB"
[ "${NORESTART:-0}" = 1 ] || { "$SYSTEMCTL" restart clinic-finance && echo "clinic-finance restarted"; }
echo "S1189 undone $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST')"

#!/bin/bash
# undo_s1086.sh -- kit S1086_ONE_ITEM_LIST (03-Dec-2026, Sanjeevni S604). Takes every join of rename_auto back (undone_at; the rows stay),
# puts the four files back from their .bak_S1086_* copies, removes rename_auto.py and its crontab line, restarts clinic-finance and
# rebuilds the spine and the stock record from the old files. Run:  bash /root/deploy/repo/deploy_kits/S1086_ONE_ITEM_LIST/undo_s1086.sh
set -u
ROOT="${ROOT:-/root}"; VPY="${VPY:-/root/wa/venv/bin/python3}"; CRONTAB="${CRONTAB:-crontab}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
FSVC="${FSVC:-clinic-finance}"; LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"; TAG="# S1086_RENAME_AUTO"
FILES=("finance/spine/spine_build.py e981723d" "finance/stock_record.py eecd6dbb" "finance/item_ledger.py 4a485ccd" "finance/data_doctor.py 7a1caae8")
for e in "${FILES[@]}"; do n="${e%% *}"; [ -f "$ROOT/$n.bak_S1086_${e#* }" ] || { echo "!! no backup $ROOT/$n.bak_S1086_${e#* } - nothing undone. Tell Claude."; exit 1; }; done
if [ -f "$ROOT/finance/rename_auto.py" ]; then (cd "$ROOT/finance" && TZ=Asia/Kolkata "$VPY" -B rename_auto.py undo all 2>&1 | tail -1); fi
"$CRONTAB" -l 2>/dev/null > /tmp/s1086_cron.now && [ -s /tmp/s1086_cron.now ] && grep -v -F -- "$TAG" /tmp/s1086_cron.now > /tmp/s1086_cron.want && "$CRONTAB" - < /tmp/s1086_cron.want
rm -f /tmp/s1086_cron.now /tmp/s1086_cron.want
for e in "${FILES[@]}"; do n="${e%% *}"; \cp -p "$ROOT/$n.bak_S1086_${e#* }" "$ROOT/$n"; done
rm -f "$ROOT/finance/rename_auto.py"
"$SYSTEMCTL" restart "$FSVC" || true
(cd "$ROOT/finance/spine" && TZ=Asia/Kolkata flock -w 900 /tmp/spine.lock "$VPY" -B spine_build.py --readings readings --out spine.db --finance-db "$LIVE_DB" >> "$ROOT/finance/spine/spine.log" 2>&1); rc=$?
(cd "$ROOT/finance" && FINANCE_DB="$LIVE_DB" SHARED_LIB_DIR="$ROOT/shared" TZ=Asia/Kolkata flock -w 600 /tmp/stock_record.lock "$VPY" -B stock_record.py --build --force >> "$ROOT/finance/stock_record.log" 2>&1)
for e in "${FILES[@]}"; do n="${e%% *}"; echo "   $n $(md5sum "$ROOT/$n" | cut -c1-8) (expected ${e#* })"; done
echo "S1086 UNDONE $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'): joins taken back, files back, rename_auto.py gone, crontab $TAG lines: $("$CRONTAB" -l 2>/dev/null | grep -c -F -- "$TAG"), spine rebuilt (rc $rc)"

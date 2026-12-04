#!/bin/bash
# undo_s1089.sh -- kit S1089_STOCK_RECORD_CLEAN: stock_record.py, item_ledger.py, data_doctor.py back to their FROM bytes from the .bak_S1089_*
# copies; finance restarted; the stock record rebuilt by the old file. Refused when a file is no longer the kit's own bytes (a later kit -- its
# undo first).
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; ROOT="${ROOT:-/root}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
FSVC="${FSVC:-clinic-finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"; LIVE_SPINE="${LIVE_SPINE:-$ROOT/finance/spine/spine.db}"
FILES=("finance/stock_record.py" "finance/item_ledger.py" "finance/data_doctor.py")
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
pin() { awk -v f="$2" '$2==f{print $1}' "$KDIR/$1"; }
n_from=0
for n in "${FILES[@]}"; do fr="$(pin FROM_PINS.md5 "$n")"; to="$(pin TO_PINS.md5 "$n")"; f="$ROOT/$n"; b="$f.bak_S1089_${fr:0:8}"
  if [ "$(m5 "$f")" = "$fr" ]; then n_from=$((n_from+1)); continue; fi
  [ "$(m5 "$f")" = "$to" ] || { echo "!! $n is $(m5 "$f" | cut -c1-8) - a later change; undo that first. Nothing done."; exit 1; }
  [ "$(m5 "$b")" = "$fr" ] || { echo "!! the backup $b is missing or not ${fr:0:8}. Nothing done. Tell Claude."; exit 1; }; done
[ "$n_from" = 3 ] && { echo "S1089: nothing to undo - the old files are there."; exit 0; }
for n in "${FILES[@]}"; do fr="$(pin FROM_PINS.md5 "$n")"; f="$ROOT/$n"; [ "$(m5 "$f")" = "$fr" ] && continue
  \cp -p "$f.bak_S1089_${fr:0:8}" "$f" && [ "$(m5 "$f")" = "$fr" ] || { echo "!! could not put $n back. Tell Claude."; exit 1; }; done
"$SYSTEMCTL" restart "$FSVC" || true
R=$(cd "$ROOT/finance" && FINANCE_DB="$LIVE_DB" SPINE_DB="$LIVE_SPINE" TZ=Asia/Kolkata "$VPY" -W ignore -B stock_record.py --build --force 2>/dev/null | tail -1 | cut -c1-120)
echo "S1089 UNDONE $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'): the three files back; $FSVC restarted; the record rebuilt by the old file: ${R:-at the next build}"

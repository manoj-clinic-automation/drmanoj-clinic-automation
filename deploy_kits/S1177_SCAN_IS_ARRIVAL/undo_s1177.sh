#!/bin/bash
# undo_s1177.sh · kit S1177_SCAN_IS_ARRIVAL -- order_flow.py, porders_s454.py and order_track_page.py back from their .bak_S1177_* copies,
# then clinic-finance restarted. Refused when a file has changed since.
set -u
KIT="S1177_SCAN_IS_ARRIVAL"; KDIR="$(cd "$(dirname "$0")" && pwd)"; ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
VPY="${VPY:-/root/wa/venv/bin/python3}"; LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"
FILES=("finance/order_flow.py 2e9720f0" "finance/porders_s454.py 0a1cc1ce" "finance/order_track_page.py 2cf6ad50")
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
for r in "${FILES[@]}"; do N="${r%% *}"; P="${r#* }"
  if [ "$(m5 "$ROOT/$N" | cut -c1-8)" != "$P" ]; then
    [ "$(m5 "$ROOT/$N")" = "$(to_of "$N")" ] || { echo "!! $ROOT/$N is not S1177's -- a later change. STOP, the file is not put back . Tell Claude."; exit 1; }
    [ -f "$ROOT/$N.bak_S1177_$P" ] || { echo "!! $ROOT/$N.bak_S1177_$P is missing - STOP, the file is not put back . Tell Claude."; exit 1; }
  fi
done
for r in "${FILES[@]}"; do N="${r%% *}"; P="${r#* }"
  [ "$(m5 "$ROOT/$N" | cut -c1-8)" = "$P" ] || \cp -p "$ROOT/$N.bak_S1177_$P" "$ROOT/$N"
  echo "   $N $( [ "$(m5 "$ROOT/$N" | cut -c1-8)" = "$P" ] && echo "back at $P" || echo 'NOT BACK')"
done
"$SYSTEMCTL" restart clinic-finance && echo "   clinic-finance restarted"
echo "$KIT: UNDONE"

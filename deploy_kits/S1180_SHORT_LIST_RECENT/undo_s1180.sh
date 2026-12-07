#!/bin/bash
# undo_s1180.sh · kit S1180_SHORT_LIST_RECENT -- order_track_page.py back from its .bak_S1180_* copy, then
# clinic-finance restarted. Refused when the file has changed since. No setting is touched.
set -u
KIT="S1180_SHORT_LIST_RECENT"; KDIR="$(cd "$(dirname "$0")" && pwd)"; ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
VPY="${VPY:-/root/wa/venv/bin/python3}"; LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"
FILES=("finance/order_track_page.py 1358ad32")
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
for r in "${FILES[@]}"; do N="${r%% *}"; P="${r#* }"
  if [ "$(m5 "$ROOT/$N" | cut -c1-8)" != "$P" ]; then
    [ "$(m5 "$ROOT/$N")" = "$(to_of "$N")" ] || { echo "!! $ROOT/$N is not S1180's -- a later change. STOP, the file is not put back . Tell Claude."; exit 1; }
    [ -f "$ROOT/$N.bak_S1180_$P" ] || { echo "!! $ROOT/$N.bak_S1180_$P is missing - STOP, the file is not put back . Tell Claude."; exit 1; }
  fi
done
for r in "${FILES[@]}"; do N="${r%% *}"; P="${r#* }"
  [ "$(m5 "$ROOT/$N" | cut -c1-8)" = "$P" ] || \cp -p "$ROOT/$N.bak_S1180_$P" "$ROOT/$N"
  echo "   $N $( [ "$(m5 "$ROOT/$N" | cut -c1-8)" = "$P" ] && echo "back at $P" || echo 'NOT BACK')"
done
"$SYSTEMCTL" restart clinic-finance && echo "   clinic-finance restarted"
echo "$KIT: UNDONE"

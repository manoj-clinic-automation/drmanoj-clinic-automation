#!/bin/bash
# undo_s1173.sh · kit S1173_SENT_RECORD_DROPPED -- order_d1053.py back from its .bak_S1173_* copy (S1172's), then clinic-finance restarted. Refused when
# the file has changed since. No setting changes.
set -u
KIT="S1173_SENT_RECORD_DROPPED"; KDIR="$(cd "$(dirname "$0")" && pwd)"; ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
FILES=("finance/order_d1053.py 28dd7ce9")
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
for r in "${FILES[@]}"; do N="${r%% *}"; P="${r#* }"
  if [ "$(m5 "$ROOT/$N" | cut -c1-8)" != "$P" ]; then
    [ "$(m5 "$ROOT/$N")" = "$(to_of "$N")" ] || { echo "!! $ROOT/$N is not S1173's -- a later change. STOP, nothing put back. Tell Claude."; exit 1; }
    [ -f "$ROOT/$N.bak_S1173_$P" ] || { echo "!! $ROOT/$N.bak_S1173_$P is missing - STOP, nothing put back. Tell Claude."; exit 1; }
  fi
done
for r in "${FILES[@]}"; do N="${r%% *}"; P="${r#* }"
  [ "$(m5 "$ROOT/$N" | cut -c1-8)" = "$P" ] || \cp -p "$ROOT/$N.bak_S1173_$P" "$ROOT/$N"
  echo "   $N $( [ "$(m5 "$ROOT/$N" | cut -c1-8)" = "$P" ] && echo "back at $P" || echo 'NOT BACK')"
done
"$SYSTEMCTL" restart clinic-finance && echo "   clinic-finance restarted"
echo "$KIT: UNDONE"

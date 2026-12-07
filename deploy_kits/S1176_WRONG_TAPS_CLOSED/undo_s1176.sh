#!/bin/bash
# undo_s1176.sh · kit S1176_WRONG_TAPS_CLOSED -- the seven order lines put back (s1176_close.py --undo, from the before-values it kept),
# hub_panels.py back from its .bak_S1176_* copy, then clinic-finance restarted. Refused when the file has changed since.
set -u
KIT="S1176_WRONG_TAPS_CLOSED"; KDIR="$(cd "$(dirname "$0")" && pwd)"; ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
VPY="${VPY:-/root/wa/venv/bin/python3}"; LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"
FILES=("finance/hub_panels.py 7277e141")
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
for r in "${FILES[@]}"; do N="${r%% *}"; P="${r#* }"
  if [ "$(m5 "$ROOT/$N" | cut -c1-8)" != "$P" ]; then
    [ "$(m5 "$ROOT/$N")" = "$(to_of "$N")" ] || { echo "!! $ROOT/$N is not S1176's -- a later change. STOP, nothing undone. Tell Claude."; exit 1; }
    [ -f "$ROOT/$N.bak_S1176_$P" ] || { echo "!! $ROOT/$N.bak_S1176_$P is missing - STOP, nothing undone. Tell Claude."; exit 1; }
  fi
done
(cd "$ROOT/finance" && "$VPY" -W ignore -B "$KDIR/s1176_close.py" "$LIVE_DB" --undo 2>&1 | tail -1 | sed 's/^/   /')
for r in "${FILES[@]}"; do N="${r%% *}"; P="${r#* }"
  [ "$(m5 "$ROOT/$N" | cut -c1-8)" = "$P" ] || \cp -p "$ROOT/$N.bak_S1176_$P" "$ROOT/$N"
  echo "   $N $( [ "$(m5 "$ROOT/$N" | cut -c1-8)" = "$P" ] && echo "back at $P" || echo 'NOT BACK')"
done
"$SYSTEMCTL" restart clinic-finance && echo "   clinic-finance restarted"
echo "$KIT: UNDONE"

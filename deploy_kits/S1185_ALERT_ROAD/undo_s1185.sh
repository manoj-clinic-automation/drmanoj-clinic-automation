#!/bin/bash
# undo_s1185.sh · kit S1185_ALERT_ROAD -- porders.py, sanjeevni_approvals.py, aaj_duties.json and aaj_seed.py back from their .bak_S1185_*
# copies; pharm_alert.py moved aside; the crontab line # S1185_PHARM_ALERT taken out; clinic-finance restarted. Refused when a file has
# changed since. Its three tables (pharm_alert, pharm_alert_step, pharm_alert_log) stay as the record; nothing reads them once undone.
set -u
KIT="S1185_ALERT_ROAD"; KDIR="$(cd "$(dirname "$0")" && pwd)"; ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; CRONTAB="${CRONTAB:-crontab}"
FILES=("finance/porders.py 0dd465c5" "finance/sanjeevni_approvals.py 4629f569" "finance/aaj_duties.json e25e91ef" "finance/aaj_seed.py 3fe6b45a")
NEWF=("finance/pharm_alert.py"); TAG="# S1185_PHARM_ALERT"
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
for r in "${FILES[@]}"; do N="${r%% *}"; P="${r#* }"
  if [ "$(m5 "$ROOT/$N" | cut -c1-8)" != "$P" ]; then
    [ "$(m5 "$ROOT/$N")" = "$(to_of "$N")" ] || { echo "!! $ROOT/$N is not S1185's -- a later change. STOP, nothing undone. Tell Claude."; exit 1; }
    [ -f "$ROOT/$N.bak_S1185_$P" ] || { echo "!! $ROOT/$N.bak_S1185_$P is missing - STOP, nothing undone. Tell Claude."; exit 1; }
  fi
done
T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT
if "$CRONTAB" -l 2>/dev/null | grep -q -F -- "$TAG"; then
  "$CRONTAB" -l > "$T/raw" 2>/dev/null && [ -s "$T/raw" ] || { echo "!! the crontab could not be read - STOP, nothing undone (never from a bad read). Tell Claude."; exit 1; }
  grep -v -F -- "$TAG" "$T/raw" > "$T/back"; [ -s "$T/back" ] || { echo "!! the crontab would be left empty - STOP, nothing undone. Tell Claude."; exit 1; }
  "$CRONTAB" - < "$T/back" && echo "   the crontab line is out"
fi
for r in "${FILES[@]}"; do N="${r%% *}"; P="${r#* }"
  [ "$(m5 "$ROOT/$N" | cut -c1-8)" = "$P" ] || \cp -p "$ROOT/$N.bak_S1185_$P" "$ROOT/$N"
  echo "   $N $( [ "$(m5 "$ROOT/$N" | cut -c1-8)" = "$P" ] && echo "back at $P" || echo 'NOT BACK')"
done
for N in "${NEWF[@]}"; do [ -f "$ROOT/$N" ] && mv -f "$ROOT/$N" "$ROOT/$N.removed_S1185_$(date +%Y%m%d_%H%M%S)" && echo "   $N moved aside"; done
"$SYSTEMCTL" restart clinic-finance && echo "   clinic-finance restarted"
echo "$KIT: UNDONE"

#!/bin/bash
# rehearse_s1661.sh -- the installer on a made-up root, a fake systemctl, health and log.   bash rehearse_s1661.sh <live home_frame.py> <live staff_ledger.py (S1657)>
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; HFL="$(readlink -f "$1")"; LDL="$(readlink -f "$2")"
R="$(mktemp -d /tmp/s1661_reh.XXXXXX)"; P=0; N=0
ok() { N=$((N+1)); if eval "$2"; then P=$((P+1)); echo "PASS $1"; else echo "FAIL $1"; fi; }
printf '#!/bin/sh\necho "$@" >> %s/sys.log\n' "$R" > "$R/sysctl"; chmod +x "$R/sysctl"
printf '#!/bin/sh\ncat %s/health 2>/dev/null || echo 200\n' "$R" > "$R/hz"; chmod +x "$R/hz"
printf '#!/bin/sh\ncat %s/log 2>/dev/null; true\n' "$R" > "$R/lg"; chmod +x "$R/lg"
fresh() { rm -rf "$R/root" "$R/lock" "$R/health" "$R/log" "$R/sys.log"; mkdir -p "$R/root/portal"; \cp "$HFL" "$R/root/portal/home_frame.py"; \cp "$LDL" "$R/root/staff_ledger.py"; }
inst() { (ROOT="$R/root" SPY="$(command -v python3)" LOCK="$R/lock" TMPROOT="$R" SYSTEMCTL="$R/sysctl" HEALTH_CMD="$R/hz" LOG_CMD="$R/lg" NAP=0 K57="$R/none" \
  bash "$KDIR/install_S1661_OWNER_NO_POPUPS.sh" "$@" 2>&1); }
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }; m5() { md5sum "$1" | awk '{print $1}'; }
live() { [ "$(m5 "$R/root/portal/home_frame.py")" = "$(m5 "$HFL")" ] && [ "$(m5 "$R/root/staff_ledger.py")" = "$(m5 "$LDL")" ]; }
fresh; O="$(DRY=1 inst)"; ok "R01 dry: green, nothing placed, no restart" '[[ "$O" == *"DRY ok"* ]] && live && [ ! -e "$R/sys.log" ]'
O="$(inst)"; ok "R02 install: both placed, four restarts" '[[ "$O" == *"INSTALLED"* ]] && [ "$(m5 "$R/root/portal/home_frame.py")" = "$(pin home_frame.py)" ] && [ "$(m5 "$R/root/staff_ledger.py")" = "$(pin staff_ledger.py)" ] && [ "$(grep -c restart "$R/sys.log")" = 4 ]'
O="$(inst)"; ok "R03 again: ALREADY" '[[ "$O" == *"ALREADY"* ]]'
O="$(inst --undo)"; ok "R04 undo: both back" '[[ "$O" == *"UNDONE"* ]] && live'
O="$(inst --undo)"; ok "R05 undo again: nothing to undo" '[[ "$O" == *"not installed"* ]]'
fresh; O="$(FORCE_RED_AT=4 inst)"; ok "R06 red at [4/5]: both back" '[[ "$O" == *"RED"* ]] && live'
fresh; O="$(FORCE_RED_AT=5 inst)"; ok "R07 red at [5/5]: both back, restarted again" '[[ "$O" == *"RED"* ]] && live && [ "$(grep -c restart "$R/sys.log")" = 8 ]'
fresh; O="$(FORCE_KILL_AT=4 inst)"; ok "R08 killed at [4/5]: both back, no lock" 'live && [ ! -d "$R/lock" ]'
fresh; echo 502 > "$R/health"; O="$(inst)"; ok "R09 a service not healthy after the restarts: both back" '[[ "$O" == *"after the restarts"* ]] && live'
fresh; echo "staff_ledger S1661: home_frame dialogs NOT loaded: x" > "$R/log"; O="$(inst)"; ok "R10 the ledger could not load the frame: both back" '[[ "$O" == *"service log"* ]] && live'
fresh; echo "# drift" >> "$R/root/staff_ledger.py"; O="$(inst)"; ok "R11 a drifted ledger: stop, untouched" '[[ "$O" == *"changed after this kit"* ]] && [ "$(m5 "$R/root/portal/home_frame.py")" = "$(m5 "$HFL")" ]'
fresh; mkdir "$R/lock"; O="$(inst)"; ok "R12 the lock held: stop" '[[ "$O" == *"another build holds"* ]] && live'; rmdir "$R/lock"
rm -rf "$R"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null
echo "RESULT rehearse_s1661 $P/$N"

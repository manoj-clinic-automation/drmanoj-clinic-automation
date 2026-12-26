#!/bin/bash
# rehearse_s1659.sh -- the installer on a made-up root, a fake systemctl, health and log.   bash rehearse_s1659.sh <live once_save.py 9a52d705> <doctor_core.py>
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; LIVE="$(readlink -f "$1")"; DOC="$(readlink -f "$2")"
R="$(mktemp -d /tmp/s1659_reh.XXXXXX)"; P=0; N=0
ok() { N=$((N+1)); if eval "$2"; then P=$((P+1)); echo "PASS $1"; else echo "FAIL $1"; fi; }
printf '#!/bin/sh\necho "$@" >> %s/sys.log\n' "$R" > "$R/sysctl"; chmod +x "$R/sysctl"
printf '#!/bin/sh\ncat %s/health 2>/dev/null || echo 200\n' "$R" > "$R/hz"; chmod +x "$R/hz"
printf '#!/bin/sh\necho "once_save mounted S1652_ONCE_ONLY_SAVE"\n' > "$R/lg"; chmod +x "$R/lg"
fresh() { rm -rf "$R/fin" "$R/lock" "$R/health" "$R/sys.log"; mkdir -p "$R/fin"; \cp "$LIVE" "$R/fin/once_save.py"; \cp "$DOC" "$R/fin/doctor_core.py"; }
inst() { (FD="$R/fin" SPY="$(command -v python3)" LOCK="$R/lock" TMPROOT="$R" SYSTEMCTL="$R/sysctl" HEALTH_CMD="$R/hz" LOG_CMD="$R/lg" WALK_CMD=1 NAP=0 \
  K52="$R/none" bash "$KDIR/install_S1659_ONCE_COVER.sh" "$@" 2>&1); }
TO="$(awk '$2=="once_save.py"{print $1}' "$KDIR/TO_PINS.md5")"; m5() { md5sum "$1" | awk '{print $1}'; }
fresh; O="$(DRY=1 inst)"; ok "R01 dry: green, nothing placed, no restart" '[[ "$O" == *"DRY ok"* ]] && [ "$(m5 "$R/fin/once_save.py")" = "$(m5 "$LIVE")" ] && [ ! -e "$R/sys.log" ]'
O="$(inst)"; ok "R02 install: placed, one restart" '[[ "$O" == *"INSTALLED"* ]] && [ "$(m5 "$R/fin/once_save.py")" = "$TO" ] && [ "$(grep -c restart "$R/sys.log")" = 1 ]'
O="$(inst)"; ok "R03 again: ALREADY" '[[ "$O" == *"ALREADY"* ]]'
O="$(inst --undo)"; ok "R04 undo: the live file back, restarted" '[[ "$O" == *"UNDONE"* ]] && [ "$(m5 "$R/fin/once_save.py")" = "$(m5 "$LIVE")" ]'
O="$(inst --undo)"; ok "R05 undo again: nothing to undo" '[[ "$O" == *"not installed"* ]]'
fresh; O="$(FORCE_RED_AT=4 inst)"; ok "R06 red at [4/6]: put back" '[[ "$O" == *"back: 9a52d705"* ]] && [ "$(m5 "$R/fin/once_save.py")" = "$(m5 "$LIVE")" ]'
fresh; O="$(FORCE_RED_AT=5 inst)"; ok "R07 red at [5/6]: put back, restarted again" '[[ "$O" == *"back: 9a52d705"* ]] && [ "$(m5 "$R/fin/once_save.py")" = "$(m5 "$LIVE")" ] && [ "$(grep -c restart "$R/sys.log")" = 2 ]'
fresh; O="$(FORCE_KILL_AT=4 inst)"; ok "R08 killed at [4/6]: put back, no lock" '[ "$(m5 "$R/fin/once_save.py")" = "$(m5 "$LIVE")" ] && [ ! -d "$R/lock" ]'
fresh; echo 502 > "$R/health"; O="$(inst)"; ok "R09 finance not healthy after the restart: put back" '[[ "$O" == *"after the restart"* ]] && [ "$(m5 "$R/fin/once_save.py")" = "$(m5 "$LIVE")" ]'
fresh; echo "# drift" >> "$R/fin/once_save.py"; O="$(inst)"; ok "R10 a drifted live file: stop, untouched" '[[ "$O" == *"changed after this kit"* ]]'
fresh; mkdir "$R/lock"; O="$(inst)"; ok "R11 the lock held: stop" '[[ "$O" == *"another build holds"* ]]'; rmdir "$R/lock"
rm -rf "$R"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null
echo "RESULT rehearse_s1659 $P/$N"

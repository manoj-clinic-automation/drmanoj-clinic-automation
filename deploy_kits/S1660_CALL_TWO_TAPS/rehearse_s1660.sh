#!/bin/bash
# rehearse_s1660.sh -- the installer on a made-up root, a fake systemctl, health and log.   bash rehearse_s1660.sh <live calls_console.py a6a1ce85>
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; LIVE="$(readlink -f "$1")"
R="$(mktemp -d /tmp/s1660_reh.XXXXXX)"; P=0; N=0
ok() { N=$((N+1)); if eval "$2"; then P=$((P+1)); echo "PASS $1"; else echo "FAIL $1"; fi; }
printf '#!/bin/sh\necho "$@" >> %s/sys.log\n' "$R" > "$R/sysctl"; chmod +x "$R/sysctl"
printf '#!/bin/sh\ncase "$2" in /portal/console) cat %s/console 2>/dev/null || echo 302;; *) cat %s/health 2>/dev/null || echo 200;; esac\n' "$R" "$R" > "$R/hz"; chmod +x "$R/hz"
printf '#!/bin/sh\ncat %s/log 2>/dev/null; true\n' "$R" > "$R/lg"; chmod +x "$R/lg"
fresh() { rm -rf "$R/pd" "$R/lock" "$R/health" "$R/console" "$R/log" "$R/sys.log"; mkdir -p "$R/pd"; \cp "$LIVE" "$R/pd/calls_console.py"; }
inst() { (PD="$R/pd" SPY="$(command -v python3)" LOCK="$R/lock" TMPROOT="$R" SYSTEMCTL="$R/sysctl" HEALTH_CMD="$R/hz" LOG_CMD="$R/lg" NAP=0 bash "$KDIR/install_S1660_CALL_TWO_TAPS.sh" "$@" 2>&1); }
TO="$(awk '$2=="calls_console.py"{print $1}' "$KDIR/TO_PINS.md5")"; m5() { md5sum "$1" | awk '{print $1}'; }
fresh; O="$(DRY=1 inst)"; ok "R01 dry: green, nothing placed, no restart" '[[ "$O" == *"DRY ok"* ]] && [ "$(m5 "$R/pd/calls_console.py")" = "$(m5 "$LIVE")" ] && [ ! -e "$R/sys.log" ]'
O="$(inst)"; ok "R02 install: placed, one restart" '[[ "$O" == *"INSTALLED"* ]] && [ "$(m5 "$R/pd/calls_console.py")" = "$TO" ] && [ "$(grep -c restart "$R/sys.log")" = 1 ]'
O="$(inst)"; ok "R03 again: ALREADY" '[[ "$O" == *"ALREADY"* ]]'
O="$(inst --undo)"; ok "R04 undo: the live file back, restarted" '[[ "$O" == *"UNDONE"* ]] && [ "$(m5 "$R/pd/calls_console.py")" = "$(m5 "$LIVE")" ]'
O="$(inst --undo)"; ok "R05 undo again: nothing to undo" '[[ "$O" == *"not installed"* ]]'
fresh; O="$(FORCE_RED_AT=4 inst)"; ok "R06 red at [4/5]: put back" '[[ "$O" == *"back: a6a1ce85"* ]] && [ "$(m5 "$R/pd/calls_console.py")" = "$(m5 "$LIVE")" ]'
fresh; O="$(FORCE_RED_AT=5 inst)"; ok "R07 red at [5/5]: put back, restarted again" '[[ "$O" == *"back: a6a1ce85"* ]] && [ "$(grep -c restart "$R/sys.log")" = 2 ]'
fresh; O="$(FORCE_KILL_AT=4 inst)"; ok "R08 killed at [4/5]: put back, no lock" '[ "$(m5 "$R/pd/calls_console.py")" = "$(m5 "$LIVE")" ] && [ ! -d "$R/lock" ]'
fresh; echo 502 > "$R/health"; O="$(inst)"; ok "R09 the portal not healthy: put back" '[[ "$O" == *"after the restart"* ]] && [ "$(m5 "$R/pd/calls_console.py")" = "$(m5 "$LIVE")" ]'
fresh; echo 500 > "$R/console"; O="$(inst)"; ok "R10 the console door 500: put back" '[[ "$O" == *"console"*"500"* ]] && [ "$(m5 "$R/pd/calls_console.py")" = "$(m5 "$LIVE")" ]'
fresh; echo "Traceback (most recent call last):" > "$R/log"; O="$(inst)"; ok "R11 a Traceback in the log: put back" '[[ "$O" == *"log after the restart"* ]] && [ "$(m5 "$R/pd/calls_console.py")" = "$(m5 "$LIVE")" ]'
fresh; echo "# drift" >> "$R/pd/calls_console.py"; O="$(inst)"; ok "R12 a drifted live file: stop, untouched" '[[ "$O" == *"changed after this kit"* ]]'
fresh; mkdir "$R/lock"; O="$(inst)"; ok "R13 the lock held: stop" '[[ "$O" == *"another build holds"* ]]'; rmdir "$R/lock"
rm -rf "$R"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null
echo "RESULT rehearse_s1660 $P/$N"

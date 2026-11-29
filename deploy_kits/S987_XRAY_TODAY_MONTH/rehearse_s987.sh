#!/bin/bash
# rehearse_s987.sh -- the installer on a made-up root (S985 in place): dry (real checks) . red@4 . red@5 . killed . install . again . undo . wrong FROM.
set -u; K="$(cd "$(dirname "$0")" && pwd)"; R="$(mktemp -d /tmp/s987reh.XXXXXX)"; LIVEF="$1"; DBC="$2"; AS="$3"
mkdir -p "$R/finance" "$R/wa/venv/bin" "$R/assetapp" "$R/deploy/_off"
\cp -p "$LIVEF"/*.py "$R/finance/"; \cp "$DBC" "$R/finance/finance.db"; \cp "$AS" "$R/assetapp/assets.db"; ln -s "$(command -v python3)" "$R/wa/venv/bin/python3"
printf '#!/bin/bash\ncase "$2" in /finance/healthz) echo 200;; *) echo 302;; esac\n' > "$R/hc.sh"; chmod +x "$R/hc.sh"
printf '#!/bin/bash\ncase "$1" in walk) echo "WALK S985: 36/36, 0 FAIL";; new) echo "CHECK S987: 3/3, 0 FAIL";; *) echo "CHECK S987: 1/3, 2 FAIL";; esac\n' > "$R/wk.sh"; chmod +x "$R/wk.sh"
export ROOT="$R" LOCK="$R/deploy/.lock" OFFSW="$R/deploy/_off/DOCTOR_AUTO_OFF" SYSTEMCTL=true HEALTH_CMD="$R/hc.sh" LOG_CMD=true NAP=0
I="$K/install_S987_XRAY_TODAY_MONTH.sh"; pass=0; tot=0
t() { tot=$((tot+1)); if eval "$2"; then pass=$((pass+1)); echo "PASS $1"; else echo "FAIL $1"; fi; }
S0="$(md5sum "$R/finance/xray_place.py")"
O=$(DRY=1 bash "$I" 2>&1); t "R1 dry (the real checks): ok, nothing changed" '[[ "$O" == *"DRY ok"* ]] && [ "$(md5sum "$R/finance/xray_place.py")" = "$S0" ]'
echo "$O" | grep "\[3/5\]" | cut -c1-170
export WALK_CMD="$R/wk.sh"
O=$(FORCE_RED_AT=4 bash "$I" 2>&1); t "R2 red at [4/5]: put back, lock + switch freed" '[[ "$O" == *"RED"* ]] && [ "$(md5sum "$R/finance/xray_place.py")" = "$S0" ] && [ ! -d "$R/deploy/.lock" ] && [ ! -e "$R/deploy/_off/DOCTOR_AUTO_OFF" ]'
O=$(FORCE_RED_AT=5 bash "$I" 2>&1); t "R3 red at [5/5]: put back" '[ "$(md5sum "$R/finance/xray_place.py")" = "$S0" ]'
O=$(FORCE_KILL_AT=4 bash "$I" 2>&1); t "R4 killed at [4/5]: put back" '[ "$(md5sum "$R/finance/xray_place.py")" = "$S0" ] && [ ! -d "$R/deploy/.lock" ]'
O=$(bash "$I" 2>&1); t "R5 install: INSTALLED, the TO in place, backup 600" '[[ "$O" == *"INSTALLED"* ]] && cmp -s "$R/finance/xray_place.py" "$K/to/xray_place.py" && [ "$(stat -c %a "$R/finance/xray_place.py.bak_S987_d299a540")" = 600 ]'
O=$(bash "$I" 2>&1); t "R6 again: ALREADY" '[[ "$O" == *"ALREADY"* ]]'
O=$(bash "$I" --undo 2>&1); t "R7 undo: UNDONE, S985's file back" '[[ "$O" == *"UNDONE"* ]] && [ "$(md5sum "$R/finance/xray_place.py")" = "$S0" ]'
echo "# x" >> "$R/finance/xray_place.py"
O=$(bash "$I" 2>&1); t "R8 a changed FROM: STOP, nothing placed" '[[ "$O" == *"STOP"* ]] && ! cmp -s "$R/finance/xray_place.py" "$K/to/xray_place.py"'
rm -rf "$R"; echo "REHEARSAL S987: $pass/$tot"

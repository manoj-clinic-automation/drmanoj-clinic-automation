#!/bin/bash
# rehearse_s988.sh -- the installer on a made-up root (S987 + the Scan App as live): dry (the real checks) . red@5 . red@6 . killed . install . again . undo . wrong FROM (each side).
# Usage: rehearse_s988.sh LIVE_FINANCE_DIR LIVE_ASSETAPP_DIR SHARED_DIR DB_COPY ASSETS_DB
set -u; K="$(cd "$(dirname "$0")" && pwd)"; R="$(mktemp -d /tmp/s988reh.XXXXXX)"; LF="$1"; LA="$2"; LS="$3"; DBC="$4"; AS="$5"
mkdir -p "$R/finance" "$R/assetapp" "$R/shared" "$R/wa/venv/bin" "$R/deploy/_off"
\cp -p "$LF"/*.py "$R/finance/"; \cp -p "$LA"/*.py "$LA"/*.js "$R/assetapp/" 2>/dev/null; \cp -rp "$LS"/. "$R/shared/"; \cp "$DBC" "$R/finance/finance.db"; \cp "$AS" "$R/assetapp/assets.db"
ln -s "$(command -v python3)" "$R/wa/venv/bin/python3"
printf '#!/bin/bash\ncase "$2" in /finance/healthz|/healthz) echo 200;; *) echo 302;; esac\n' > "$R/hc.sh"; chmod +x "$R/hc.sh"
printf '#!/bin/bash\ncase "$1" in walk) echo "WALK S985: 35/35, 0 FAIL";; k987) echo "CHECK S987: 6/6, 0 FAIL";; new) echo "CHECK S988: 14/14, 0 FAIL";; old) echo "CHECK S988: 2/14, 12 FAIL";; app|appfresh) echo "WALK S988 APP: 11/11, 0 FAIL";; appold) echo "WALK S988 APP: 3/11, 8 FAIL";; s633) echo "WALK S633 APP: 11 green, 0 red";; esac\n' > "$R/wk.sh"; chmod +x "$R/wk.sh"
export ROOT="$R" LOCK="$R/deploy/.lock" OFFSW="$R/deploy/_off/DOCTOR_AUTO_OFF" SYSTEMCTL=true HEALTH_CMD="$R/hc.sh" LOG_CMD=true NAP=0 APY="$(command -v python3)"
I="$K/install_S988_XRAY_INCOME_COSTS.sh"; pass=0; tot=0
t() { tot=$((tot+1)); if eval "$2"; then pass=$((pass+1)); echo "PASS $1"; else echo "FAIL $1"; fi; }
SP="$(md5sum < "$R/finance/xray_place.py")"; SC="$(md5sum < "$R/assetapp/xray_costs.py")"
same() { [ "$(md5sum < "$R/finance/xray_place.py")" = "$SP" ] && [ "$(md5sum < "$R/assetapp/xray_costs.py")" = "$SC" ]; }
if [ "${QUICK:-0}" != 1 ]; then O=$(DRY=1 bash "$I" 2>&1); t "R1 dry (the real checks): ok, nothing changed" '[[ "$O" == *"DRY ok"* ]] && same'; echo "$O" | grep -E "\[3/6\]|\[4/6\]|!!" | cut -c1-220; fi
export WALK_CMD="$R/wk.sh"
O=$(FORCE_RED_AT=5 bash "$I" 2>&1); t "R2 red at [5/6]: both put back, lock + switch freed" '[[ "$O" == *"RED"* ]] && same && [ ! -d "$R/deploy/.lock" ] && [ ! -e "$R/deploy/_off/DOCTOR_AUTO_OFF" ]'
O=$(FORCE_RED_AT=6 bash "$I" 2>&1); t "R3 red at [6/6]: both put back" 'same'
O=$(FORCE_KILL_AT=5 bash "$I" 2>&1); t "R4 killed at [5/6]: both put back" 'same && [ ! -d "$R/deploy/.lock" ]'
O=$(bash "$I" 2>&1); t "R5 install: INSTALLED, both TOs in place, backups 600" '[[ "$O" == *"INSTALLED"* ]] && cmp -s "$R/finance/xray_place.py" "$K/to/xray_place.py" && cmp -s "$R/assetapp/xray_costs.py" "$K/to/xray_costs.py" && [ "$(stat -c %a "$R/finance/xray_place.py.bak_S988_07dc6007")" = 600 ] && [ "$(stat -c %a "$R/assetapp/xray_costs.py.bak_S988_0a296116")" = 600 ]'
O=$(bash "$I" 2>&1); t "R6 again: ALREADY" '[[ "$O" == *"ALREADY"* ]]'
O=$(bash "$I" --undo 2>&1); t "R7 undo: UNDONE, both FROMs back" '[[ "$O" == *"UNDONE"* ]] && same'
echo "# x" >> "$R/finance/xray_place.py"
O=$(bash "$I" 2>&1); t "R8 a changed xray_place FROM: STOP, nothing placed" '[[ "$O" == *"STOP"* ]] && ! cmp -s "$R/assetapp/xray_costs.py" "$K/to/xray_costs.py"'
\cp -p "$LF/xray_place.py" "$R/finance/xray_place.py"; echo "# x" >> "$R/assetapp/xray_costs.py"
O=$(bash "$I" 2>&1); t "R9 a changed xray_costs FROM (the Scan App's): STOP, nothing placed" '[[ "$O" == *"STOP"* ]] && ! cmp -s "$R/finance/xray_place.py" "$K/to/xray_place.py"'
rm -rf "$R"; echo "REHEARSAL S988: $pass/$tot"

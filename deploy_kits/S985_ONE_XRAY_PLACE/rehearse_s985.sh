#!/bin/bash
# rehearse_s985.sh -- the installer on a made-up root in the build VM: dry (real walk) . red@4 . install . again . undo . wrong FROM.
set -u; K="$(cd "$(dirname "$0")" && pwd)"; R="$(mktemp -d /tmp/s985reh.XXXXXX)"; BF="$1"; DBC="$2"; AS="$3"; PD0="$4"
mkdir -p "$R/finance" "$R/portal" "$R/wa/venv/bin" "$R/assetapp" "$R/deploy/_off"
\cp -p "$BF"/*.py "$R/finance/"; \cp "$DBC" "$R/finance/finance.db"; \cp "$AS" "$R/assetapp/assets.db"
\cp -p "$PD0/portal.py" "$PD0/tile_grants.json" "$R/portal/"; ln -s "$(command -v python3)" "$R/wa/venv/bin/python3"
cat > "$R/hc.sh" <<'H'
#!/bin/bash
case "$2" in /finance/healthz|/portal/health) echo 200;; *) echo 302;; esac
H
chmod +x "$R/hc.sh"
cat > "$R/wk.sh" <<'H'
#!/bin/bash
[ "$1" = new ] && echo "WALK S985: 35/35, 0 FAIL" || echo "WALK S985: 10/34, 24 FAIL"
H
chmod +x "$R/wk.sh"
export ROOT="$R" LOCK="$R/deploy/.lock" OFFSW="$R/deploy/_off/DOCTOR_AUTO_OFF" SYSTEMCTL=true HEALTH_CMD="$R/hc.sh" LOG_CMD=true NAP=0
I="$K/install_S985_ONE_XRAY_PLACE.sh"; pass=0; tot=0
t() { tot=$((tot+1)); if eval "$2"; then pass=$((pass+1)); echo "PASS $1"; else echo "FAIL $1"; fi; }
snap() { md5sum "$R/finance/xray_film.py" "$R/finance/clinic_lists.py" "$R/portal/portal.py" | awk '{print $1}' | tr '\n' ' '; [ -f "$R/finance/xray_place.py" ] && echo P || echo A; }
S0="$(snap)"
O=$(DRY=1 bash "$I" 2>&1); t "R1 dry (the real walk): ok and nothing changed" '[[ "$O" == *"DRY ok"* ]] && [ "$(snap)" = "$S0" ]'
echo "$O" | grep "\[3/6\]" | cut -c1-160
export WALK_CMD="$R/wk.sh"
O=$(FORCE_RED_AT=4 bash "$I" 2>&1); t "R2 forced red at [4/6]: all put back" '[[ "$O" == *"RED"* ]] && [ "$(snap)" = "$S0" ] && [ ! -d "$R/deploy/.lock" ] && [ ! -e "$R/deploy/_off/DOCTOR_AUTO_OFF" ]'
O=$(FORCE_RED_AT=5 bash "$I" 2>&1); t "R3 forced red at [5/6]: all put back" '[[ "$O" == *"RED"* ]] && [ "$(snap)" = "$S0" ]'
O=$(FORCE_KILL_AT=4 bash "$I" 2>&1); t "R4 killed at [4/6]: all put back" '[ "$(snap)" = "$S0" ] && [ ! -d "$R/deploy/.lock" ]'
O=$(bash "$I" 2>&1); t "R5 install: INSTALLED, the four at TO" '[[ "$O" == *"INSTALLED"* ]] && [ -f "$R/finance/xray_place.py" ] && cmp -s "$R/portal/portal.py" "$K/to/portal.py" && cmp -s "$R/finance/xray_film.py" "$K/to/xray_film.py" && cmp -s "$R/finance/clinic_lists.py" "$K/to/clinic_lists.py"'
t "R6 backups kept, mode 600" '[ -f "$R/finance/xray_film.py.bak_S985_8f2f9080" ] && [ -f "$R/portal/portal.py.bak_S985_9061ac17" ] && [ "$(stat -c %a "$R/finance/clinic_lists.py.bak_S985_58d754fb")" = 600 ]'
O=$(bash "$I" 2>&1); t "R7 again: ALREADY" '[[ "$O" == *"ALREADY"* ]]'
O=$(bash "$I" --undo 2>&1); t "R8 undo: UNDONE, all back, xray_place gone" '[[ "$O" == *"UNDONE"* ]] && [ "$(snap)" = "$S0" ]'
O=$(bash "$I" --undo 2>&1); t "R9 undo again: nothing to undo" '[[ "$O" == *"not installed"* ]]'
echo "# changed" >> "$R/finance/clinic_lists.py"
O=$(bash "$I" 2>&1); t "R10 a changed FROM: STOP, nothing placed" '[[ "$O" == *"changed after this kit"* ]] && [ ! -f "$R/finance/xray_place.py" ] && cmp -s "$R/finance/xray_film.py" "$BF/xray_film.py"'
rm -rf "$R"; echo "REHEARSAL S985: $pass/$tot"

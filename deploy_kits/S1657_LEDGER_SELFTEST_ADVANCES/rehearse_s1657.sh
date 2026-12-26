#!/bin/bash
# rehearse_s1657.sh -- the installer on a made-up root.   bash rehearse_s1657.sh <live staff_ledger.py a2f0984b> <ledger_advances.py>
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; LIVE="$(readlink -f "$1")"; ADV="$(readlink -f "$2")"
R="$(mktemp -d /tmp/s1657_reh.XXXXXX)"; P=0; N=0
ok() { N=$((N+1)); if eval "$2"; then P=$((P+1)); echo "PASS $1"; else echo "FAIL $1"; fi; }
fresh() { rm -rf "$R/root" "$R/lock"; mkdir -p "$R/root"; \cp "$LIVE" "$R/root/staff_ledger.py"; \cp "$ADV" "$R/root/ledger_advances.py"; }
inst() { (ROOTD="$R/root" PY="$(command -v python3)" LOCK="$R/lock" TMPROOT="$R" bash "$KDIR/install_S1657_LEDGER_SELFTEST_ADVANCES.sh" "$@" 2>&1); }
TO="$(awk '$2=="staff_ledger.py"{print $1}' "$KDIR/TO_PINS.md5")"
m5() { md5sum "$1" | awk '{print $1}'; }
fresh; O="$(DRY=1 inst)"; ok "R01 dry: green, nothing placed" '[[ "$O" == *"DRY ok"* ]] && [ "$(m5 "$R/root/staff_ledger.py")" = "$(m5 "$LIVE")" ]'
O="$(inst)"; ok "R02 install: placed, backup kept" '[[ "$O" == *"INSTALLED"* ]] && [ "$(m5 "$R/root/staff_ledger.py")" = "$TO" ] && [ -f "$R/root/staff_ledger.py.bak_S1657_a2f0984b" ]'
O="$(inst)"; ok "R03 again: ALREADY" '[[ "$O" == *"ALREADY"* ]]'
O="$(inst --undo)"; ok "R04 undo: the live file back" '[[ "$O" == *"UNDONE"* ]] && [ "$(m5 "$R/root/staff_ledger.py")" = "$(m5 "$LIVE")" ]'
O="$(inst --undo)"; ok "R05 undo again: nothing to undo" '[[ "$O" == *"not installed"* ]]'
fresh; O="$(FORCE_RED_AT=4 inst)"; ok "R06 red at [4/5]: put back" '[[ "$O" == *"back: a2f0984b"* ]] && [ "$(m5 "$R/root/staff_ledger.py")" = "$(m5 "$LIVE")" ]'
fresh; O="$(FORCE_KILL_AT=4 inst)"; ok "R07 killed at [4/5]: put back, no lock left" '[ "$(m5 "$R/root/staff_ledger.py")" = "$(m5 "$LIVE")" ] && [ ! -d "$R/lock" ]'
fresh; echo "# drift" >> "$R/root/staff_ledger.py"; O="$(inst)"; ok "R08 a drifted live file: stop, untouched" '[[ "$O" == *"changed after this kit"* ]] && tail -1 "$R/root/staff_ledger.py" | grep -q drift'
fresh; rm "$R/root/ledger_advances.py"; O="$(inst)"; ok "R09 no ledger_advances.py: stop" '[[ "$O" == *"[2/5]"*"not there"* ]]'
fresh; mkdir "$R/lock"; O="$(inst)"; ok "R10 the lock held: stop" '[[ "$O" == *"another build holds"* ]] && [ "$(m5 "$R/root/staff_ledger.py")" = "$(m5 "$LIVE")" ]'; rmdir "$R/lock"
rm -rf "$R"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null
echo "RESULT rehearse_s1657 $P/$N"

#!/bin/bash
# rehearse_s989.sh -- the installer on a made-up root: dry (the real walks) . red@4 . red@5 . killed . a look that reads no site . install . again . undo . wrong FROM.
# Usage: rehearse_s989.sh CERT_LAND_PY
set -u; K="$(cd "$(dirname "$0")" && pwd)"; R="$(mktemp -d /tmp/s989reh.XXXXXX)"; CL="$1"
mkdir -p "$R/deploy" "$R/wa"; \cp "$K/from/cert_doctor.py" "$K/from/clinic_doctor.py" "$R/deploy/"; \cp "$CL" "$R/wa/cert_land.py"
printf '#!/bin/bash\ncase "$1" in new) echo "WALK S989: 19/19, 0 FAIL";; old) echo "WALK S989: 3/19, 16 FAIL";; s578) echo "walk_s578: 55 of 55 green";; s983) echo "WALK OK 41/41";; esac\n' > "$R/wk.sh"; chmod +x "$R/wk.sh"
printf '#!/bin/bash\nprintf "   OK     followup.dr-manoj.in       89 days\\n   OK     assets.dr-manoj.in         60 days\\n   --     Example x\\n   OK     health.dr-manoj.in         29 days\\n"\n' > "$R/look.sh"; chmod +x "$R/look.sh"
printf '#!/bin/bash\nprintf "   !!     no site could be read from the web server list\\n"\n' > "$R/look0.sh"; chmod +x "$R/look0.sh"
export ROOT="$R" LOCK="$R/deploy/.lock" PY="$(command -v python3)"
I="$K/install_S989_DOCTOR_AFTER_OUTAGE.sh"; pass=0; tot=0
t() { tot=$((tot+1)); if eval "$2"; then pass=$((pass+1)); echo "PASS $1"; else echo "FAIL $1"; fi; }
SA="$(md5sum < "$R/deploy/cert_doctor.py")"; SB="$(md5sum < "$R/deploy/clinic_doctor.py")"
same() { [ "$(md5sum < "$R/deploy/cert_doctor.py")" = "$SA" ] && [ "$(md5sum < "$R/deploy/clinic_doctor.py")" = "$SB" ]; }
O=$(DRY=1 bash "$I" 2>&1); t "R1 dry (the real walks): ok, nothing changed" '[[ "$O" == *"DRY ok"* ]] && same'; echo "$O" | grep -E "\[3/5\]|!!" | cut -c1-200
export WALK_CMD="$R/wk.sh" LOOK_CMD="$R/look.sh"
O=$(FORCE_RED_AT=4 bash "$I" 2>&1); t "R2 red at [4/5]: both put back, lock freed" '[[ "$O" == *"RED"* ]] && same && [ ! -d "$R/deploy/.lock" ]'
O=$(FORCE_RED_AT=5 bash "$I" 2>&1); t "R3 red at [5/5]: both put back" 'same'
O=$(FORCE_KILL_AT=4 bash "$I" 2>&1); t "R4 killed at [4/5]: both put back" 'same && [ ! -d "$R/deploy/.lock" ]'
O=$(LOOK_CMD="$R/look0.sh" bash "$I" 2>&1); t "R5 the look on the box reads no site: put back" '[[ "$O" == *"still reads no site"* ]] && same'
O=$(bash "$I" 2>&1); t "R6 install: INSTALLED, both TOs, backups 600, 3 sites told" '[[ "$O" == *"INSTALLED"* ]] && cmp -s "$R/deploy/cert_doctor.py" "$K/to/cert_doctor.py" && cmp -s "$R/deploy/clinic_doctor.py" "$K/to/clinic_doctor.py" && [ "$(stat -c %a "$R/deploy/cert_doctor.py.bak_S989_a381fd36")" = 600 ] && [[ "$O" == *"4 sites"* ]]'
O=$(bash "$I" 2>&1); t "R7 again: ALREADY" '[[ "$O" == *"ALREADY"* ]]'
O=$(bash "$I" --undo 2>&1); t "R8 undo: UNDONE, both FROMs back" '[[ "$O" == *"UNDONE"* ]] && same'
echo "# x" >> "$R/deploy/clinic_doctor.py"
O=$(bash "$I" 2>&1); t "R9 a changed FROM: STOP, nothing placed" '[[ "$O" == *"STOP"* ]] && ! cmp -s "$R/deploy/cert_doctor.py" "$K/to/cert_doctor.py"'
rm -rf "$R"; echo "REHEARSAL S989: $pass/$tot"

#!/bin/bash
# rehearse_s1687.sh -- S1687's installer on a MADE-UP root in the device VM (never the server): the walks and the probe stubbed:
# dry, install, again, undo, undo again, forced red at [4/6] [5/6] [6/6], a kill at [4/6], a drifted FROM, a control that does not go
# red, then one real DRY with the real walks on a box-shaped root.
# Usage: rehearse_s1687.sh <kit dir> <login_walk.py at the FROM 2c0d5555> <clinic_sso.py> <doctor_core.py> <S1674 kit dir> <scratch>
set -u
K="$1"; FROM="$2"; SSO="$3"; DC="$4"; K74="$5"; S="$6"; R="$S/rehearse_root"
mk() { rm -rf "$R"; mkdir -p "$R/portal" "$R/finance" "$R/deploy"; \cp -p "$FROM" "$R/portal/login_walk.py"; \cp -p "$SSO" "$R/portal/clinic_sso.py"; \cp -p "$DC" "$R/finance/doctor_core.py"
  printf '{"/finance/lab/statement": {"first": "x"}, "/finance/lab/pending": {"first": "x"}, "/other": {"first": "y"}}' > "$R/portal/login_walk_learned.json"; }
printf '#!/bin/bash\ncase $1 in new) echo "RESULT S1687 11/11";; reg) echo "RESULT walk_s1674 30/30";; *) echo "RESULT S1687 0/2";; esac\n' > "$S/wok.sh"; chmod +x "$S/wok.sh"
printf '#!/bin/bash\ncase $1 in new|old) echo "RESULT S1687 11/11";; reg) echo "RESULT walk_s1674 30/30";; *) echo "RESULT S1687 0/2";; esac\n' > "$S/wbad.sh"; chmod +x "$S/wbad.sh"
run() { env PD="$R/portal" FIN="$R/finance" PY="$(command -v python3)" LOCK="$R/deploy/.lock" TMPROOT="$S" K1674="$K74" WALK_CMD="${WCMD:-$S/wok.sh}" "$@" bash "$K/install_S1687_WALK_GUARD_TABLES.sh" ${ARG:-} 2>&1 | tail -1; }
st() { printf "walk %s learned=%s lock %s" "$(md5sum "$R/portal/login_walk.py" | cut -c1-8)" "$(python3 -c "import json,sys; print(','.join(sorted(json.load(open(sys.argv[1])))))" "$R/portal/login_walk_learned.json" 2>/dev/null)" "$( [ -d "$R/deploy/.lock" ] && echo HELD || echo free)"; }
mk; echo "0 ground   : $(st)"
echo "1 dry      : $(run DRY=1) -> $(st)"
echo "2 install  : $(run) -> $(st)"
echo "3 again    : $(run) -> $(st)"
echo "4 undo     : $(ARG=--undo run) -> $(st)"
echo "5 undo2    : $(ARG=--undo run) -> $(st)"
for at in 4 5 6; do mk; echo "6 red at $at : $(run FORCE_RED_AT=$at) -> $(st)"; done
mk; echo "7 kill at 4: $(run FORCE_KILL_AT=4) -> $(st)"
mk; echo "x" >> "$R/portal/login_walk.py"; echo "8 drifted  : $(run) -> $(st)"
mk; echo "9 ctrl green: $(WCMD=$S/wbad.sh run) -> $(st)"
mk; echo "10 real DRY: $(env PD="$R/portal" FIN="$R/finance" PY="$(command -v python3)" LOCK="$R/deploy/.lock" TMPROOT="$S" K1674="$K74" DRY=1 bash "$K/install_S1687_WALK_GUARD_TABLES.sh" 2>&1 | tail -2 | tr '\n' ' ') -> $(st)"
rm -rf "$R" "$S/wok.sh" "$S/wbad.sh"

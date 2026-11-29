#!/bin/bash
# rehearse_s993.sh -- kit S993. The installer on a made-up root (a copy of the live-shape finance folder and a COPY of the database):
# dry (the real walks) . red@4 . red@5 . kill@4 . install . again . undo . undo again . reinstall . a wrong FROM. Counts only.
# Usage: rehearse_s993.sh LIVE_SHAPE_FINANCE_DIR DB_COPY [quick]   (quick: the walks answered by a stub after the first dry run)
set -u
K="$(cd "$(dirname "$0")" && pwd)"; SRC="$1"; DBC="$2"; Q="${3:-}"
R="$(mktemp -d /tmp/s993_reh.XXXXXX)"; mkdir -p "$R/finance" "$R/deploy/_off" "$R/wa/venv/bin"
\cp -p "$SRC"/*.py "$R/finance/" && \cp "$DBC" "$R/finance/finance.db"
ln -s "$(command -v python3)" "$R/wa/venv/bin/python3"
# the store as S992 left it live: its ten settings seeded (S993 adds its three tax keys on top)
(cd "$R" && python3 -B -c 'import sys,sqlite3; sys.path.insert(0,sys.argv[1]); import xray_film,xray_place; xray_place.XF=xray_film; c=sqlite3.connect(sys.argv[2]); xray_place.ensure_cost(c); print("pre-seeded", c.execute("SELECT COUNT(*) FROM xray_cost_setting").fetchone()[0])' "$R/finance" "$R/finance/finance.db")
H="$R/h.sh"; printf '#!/bin/bash\necho 200\n' > "$H"; chmod +x "$H"
S="$R/w.sh"; printf '#!/bin/bash\ncase "$1" in old) echo "CHECK S993: 42/61, 19 FAIL";; walk) echo "WALK S985: 35/35, 0 FAIL";; *) echo "CHECK S993: 55/55, 0 FAIL";; esac\n' > "$S"; chmod +x "$S"
mkdir -p "$R/assetapp" && \cp "$K/../s988/to/xray_costs.py" "$R/assetapp/xray_costs.py" 2>/dev/null
export ROOT="$R" LOCK="$R/deploy/.lock" OFFSW="$R/deploy/_off/DOCTOR_AUTO_OFF" SYSTEMCTL=true HEALTH_CMD="$H" LOG_CMD=true NAP=0 ASSETS=/nonexistent
I="$K/install_S993_XRAY_INCOME_TAX.sh"; P="$R/finance/xray_place.py"; ok=0; n=0
t() { n=$((n+1)); if eval "$2"; then ok=$((ok+1)); echo "PASS $1"; else echo "FAIL $1"; echo "$o" | tail -3 | sed "s/^/    | /"; fi; }
m5() { md5sum "$1" | awk '{print $1}'; }
FROM=c7bce39bed5b9489e6ed6d23c0579ad9; TO="$(awk '$2=="to/xray_place.py"{print $1}' "$K/TO_PINS.md5")"
cnt() { python3 -c "import sqlite3,sys; c=sqlite3.connect(sys.argv[1]); print(c.execute(\"SELECT COUNT(*) FROM sqlite_master WHERE name LIKE 'xray_cost_%'\").fetchone()[0])" "$R/finance/finance.db"; }
if [ "$Q" = quick ]; then export WALK_CMD="$S"; fi
o="$(DRY=1 bash "$I" 2>&1)"; t "R1 dry: the walks green, control red, nothing changed" '[ "$(m5 "$P")" = $FROM ] && echo "$o" | grep -q "DRY ok" && [ "$(cnt)" = 2 ]'
export WALK_CMD="$S"
o="$(FORCE_RED_AT=4 bash "$I" 2>&1)"; t "R2 red at 4: put back, lock and switch released" '[ "$(m5 "$P")" = $FROM ] && echo "$o" | grep -q "back: c7bce39b" && [ ! -e "$LOCK" ] && [ ! -e "$OFFSW" ]'
o="$(FORCE_RED_AT=5 bash "$I" 2>&1)"; t "R3 red at 5 (after the restart): put back" '[ "$(m5 "$P")" = $FROM ] && echo "$o" | grep -q "RED" && [ ! -e "$LOCK" ]'
o="$(FORCE_KILL_AT=4 bash "$I" 2>&1)"; t "R4 killed mid-run: put back by the exit trap" '[ "$(m5 "$P")" = $FROM ] && [ ! -e "$LOCK" ]'
o="$(bash "$I" 2>&1)"; t "R5 install: TO in place, the three tax keys seeded on the S992 store (settings 13), INSTALLED" '[ "$(m5 "$P")" = "$TO" ] && echo "$o" | grep -q "settings 13 \. tax keys 3 (seeded 3) \. audit 13" && echo "$o" | grep -q "INSTALLED" && [ "$(cnt)" = 2 ] && [ ! -e "$LOCK" ] && [ ! -e "$OFFSW" ]'
o="$(bash "$I" 2>&1)"; t "R6 again: ALREADY, nothing done" 'echo "$o" | grep -q "ALREADY" && [ "$(m5 "$P")" = "$TO" ]'
rows() { python3 -c "import sqlite3,sys; c=sqlite3.connect(sys.argv[1]); print(c.execute('SELECT key, value_text FROM xray_cost_setting ORDER BY key').fetchall())" "$R/finance/finance.db"; }
r0="$(rows)"; o="$(bash "$I" --undo 2>&1)"; t "R7 undo: FROM back, his settings rows exactly as before" '[ "$(m5 "$P")" = $FROM ] && echo "$o" | grep -q "UNDONE" && [ "$(rows)" = "$r0" ] && [ -n "$r0" ]'
o="$(bash "$I" --undo 2>&1)"; t "R8 undo again: nothing to undo" 'echo "$o" | grep -q "nothing to undo"'
o="$(bash "$I" 2>&1)"; t "R9 reinstall: TO again, the seed not repeated (audit unchanged)" '[ "$(m5 "$P")" = "$TO" ] && echo "$o" | grep -q "settings 13 \. tax keys 3 (seeded 3) \. audit 13 \. his own saves 0"'
bash "$I" --undo >/dev/null 2>&1; echo "# changed" >> "$P"
o="$(bash "$I" 2>&1)"; t "R10 a wrong FROM: STOP, nothing installed" 'echo "$o" | grep -q "not c7bce39b" && [ "$(tail -1 "$P")" = "# changed" ]'
bash "$I" --undo >/dev/null 2>&1; sed -i '$ d' "$P"; echo "# other" >> "$R/assetapp/xray_costs.py"
o="$(bash "$I" 2>&1)"; t "R11 the Scan App's feed not S988's: STOP, nothing installed" 'echo "$o" | grep -q "the Scan App" && echo "$o" | grep -q "STOP" && [ "$(m5 "$P")" = $FROM ]'
rm -rf "$R"; echo "REHEARSE S993: $ok/$n"; [ "$ok" = "$n" ]

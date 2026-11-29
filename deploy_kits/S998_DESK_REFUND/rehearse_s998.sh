#!/bin/bash
# rehearse_s998.sh -- S998_DESK_REFUND's installer on a MADE-UP root, every path. Nothing on a real box is touched.
#   bash rehearse_s998.sh <finance_code_dir (the FROM set, *.py)>
set -u
KSRC="$(cd "$(dirname "$0")" && pwd)"; CODE="$1"
T="$(mktemp -d /tmp/r998.XXXXXX)"; PASSN=0; FAILN=0
chk() { if eval "$2"; then PASSN=$((PASSN+1)); echo "PASS  $1"; else FAILN=$((FAILN+1)); echo "FAIL  $1"; tail -6 "$T/out.txt" | sed 's/^/        /'; fi; }
m5() { [ -f "$1" ] && md5sum "$1" | awk '{print $1}' || echo ABSENT; }
pin() { awk -v f="$1" '$2==f{print $1}' "$KSRC/TO_PINS.md5"; }
setup() {
  rm -rf "$T/r"; mkdir -p "$T/r/finance" "$T/r/deploy" "$T/bin"
  cp "$CODE"/*.py "$T/r/finance/"; rm -f "$T/r/finance/desk_money.py"
  (cd "$T/r/finance" && python3 -B -c '
import sqlite3, slip_log, slip_adjust
c = sqlite3.connect("finance.db"); c.row_factory = sqlite3.Row
slip_log.ensure(c); slip_adjust.ensure(c)
c.execute("CREATE TABLE IF NOT EXISTS setting (key TEXT PRIMARY KEY, value TEXT, note TEXT)")
c.execute("CREATE TABLE IF NOT EXISTS clinic_day_line (business_date TEXT, section TEXT, sn INTEGER, patient TEXT, clinic_id TEXT, amount_p INTEGER, mode TEXT)")
c.commit()') || echo "setup db failed"
  echo 0 > "$T/hcount"
  cat > "$T/bin/health" <<EOF
#!/bin/bash
n=\$(cat "$T/hcount"); echo \$((n+1)) > "$T/hcount"
if [ -n "\${H_BAD_AFTER:-}" ] && [ "\$n" -ge "\$H_BAD_AFTER" ]; then echo 502; else echo 200; fi
EOF
  printf '#!/bin/bash\necho "${DOOR_CODE:-302}"\n' > "$T/bin/door"
  printf '#!/bin/bash\necho "${LOGLINE:-}"\n' > "$T/bin/log"
  printf '#!/bin/bash\necho "$@" >> %s/sysctl.log\n' "$T" > "$T/bin/systemctl"
  cat > "$T/bin/walk" <<'EOF'
#!/bin/bash
case "$1" in new) echo "WALK S998: 39 PASS, 0 FAIL";; old) echo "WALK S998: ${OLD_P:-20} PASS, ${OLD_F:-19} FAIL";;
  live) echo "LIVE998 days 7 ids 40 slips 52 lines 60 errors 0 negative 0"; echo "LIVE S998: ${LIVE_P:-3} PASS, ${LIVE_F:-0} FAIL";; esac
EOF
  rm -f "$T/sysctl.log"; chmod +x "$T/bin/"*
  rm -rf "$T/k"; cp -rp "$KSRC" "$T/k"
}
run() { (export ROOT="$T/r" LOCK="$T/r/deploy/lock" APY="$(command -v python3)" VPY="$(command -v python3)" \
  HEALTH_CMD="$T/bin/health" DOOR_CMD="$T/bin/door" LOG_CMD="$T/bin/log" SYSTEMCTL="$T/bin/systemctl" NAP=0; bash "$T/k/install_S998_DESK_REFUND.sh" "$@") > "$T/out.txt" 2>&1; echo $? > "$T/rc"; }
F="$T/r/finance"
state_from() { [ "$(m5 $F/slip_adjust.py | cut -c1-8)" = 7d44cf3e ] && [ "$(m5 $F/parchi_desk.py | cut -c1-8)" = 08680822 ] \
  && [ "$(m5 $F/slip_log.py | cut -c1-8)" = 3395e71c ] && [ ! -f $F/desk_money.py ] && [ ! -d "$T/r/deploy/lock" ]; }
state_to() { [ "$(m5 $F/slip_adjust.py)" = "$(pin to/slip_adjust.py)" ] && [ "$(m5 $F/parchi_desk.py)" = "$(pin to/parchi_desk.py)" ] \
  && [ "$(m5 $F/slip_log.py)" = "$(pin to/slip_log.py)" ] && [ "$(m5 $F/desk_money.py)" = "$(pin to/desk_money.py)" ] && [ ! -d "$T/r/deploy/lock" ]; }
setup; DRY=1 run; chk "R1 dry with the REAL walk, control and live check: green, control red, nothing changed" "grep -q 'DRY ok' $T/out.txt && grep -q 'control red' $T/out.txt && grep -q 'LIVE998' $T/out.txt && state_from"
export WALK_CMD="$T/bin/walk"
setup; run; chk "R2 install: INSTALLED; four files at TO, three backups 0600, one restart" "grep -q 'INSTALLED' $T/out.txt && state_to && [ \"\$(stat -c %a $F/slip_adjust.py.bak_S998_7d44cf3e)\" = 600 ] && [ \"\$(grep -c 'restart clinic-finance' $T/sysctl.log)\" = 1 ]"
run; chk "R3 again: ALREADY, nothing changed" "grep -q 'ALREADY' $T/out.txt && state_to"
run --undo; chk "R4 undo: the three back, desk_money taken out (kept aside)" "grep -q 'UNDONE' $T/out.txt && state_from && [ -f $F/desk_money.py.off_S998 ]"
run --undo; chk "R5 undo twice: not installed" "grep -q 'not installed' $T/out.txt && state_from"
rm -f $F/desk_money.py.off_S998; run; chk "R6 re-install after undo" "grep -q 'INSTALLED' $T/out.txt && state_to"
echo "# later" >> $F/parchi_desk.py; run --undo; chk "R7 undo over a later change: refused, the file left" "grep -q 'not S998' $T/out.txt && grep -q '# later' $F/parchi_desk.py"
setup; FORCE_RED_AT=4 run; chk "R8 red at [4/6]: everything put back" "grep -q 'RED' $T/out.txt && state_from"
setup; FORCE_RED_AT=5 run; chk "R9 red at [5/6]: put back" "grep -q 'RED' $T/out.txt && state_from"
setup; FORCE_KILL_AT=4 run; chk "R10 killed during [4/6]: put back on the way out" "grep -q 'putting back' $T/out.txt && state_from"
setup; H_BAD_AFTER=1 run; chk "R11 healthz 502 after the restart: put back" "grep -q 'healthz 502' $T/out.txt && state_from"
setup; DOOR_CODE=404 run; chk "R12 a door 404: put back" "grep -q 'answers 404' $T/out.txt && state_from"
setup; LOGLINE="desk_money NOT mounted: boom" run; chk "R13 'NOT mounted' in the service log: put back" "grep -q 'service log' $T/out.txt && state_from"
setup; echo "# later" >> $F/slip_log.py; run; chk "R14 drift: slip_log changed -> STOP, nothing changed" "grep -q 'changed after this kit was built' $T/out.txt && grep -q '# later' $F/slip_log.py && [ ! -f $F/desk_money.py ]"
setup; mkdir -p "$T/r/deploy/lock"; run; chk "R15 another build holds the lock -> nothing changed" "grep -q 'another build holds' $T/out.txt && [ ! -f $F/desk_money.py ]"
setup; echo "#" >> "$T/k/to/slip_adjust.py"; run; chk "R16 a corrupt kit -> STOP at [1/6]" "grep -q '\[1/6\]' $T/out.txt && state_from"
setup; OLD_F=0 run; chk "R17 the control does not go red -> STOP" "grep -q 'did not go red' $T/out.txt && state_from"
setup; LIVE_F=1 run; chk "R18 the live-copy check red -> STOP" "grep -q 'copy of the live data' $T/out.txt && state_from"
setup; touch $F/desk_money.py; run; chk "R19 desk_money.py already there -> STOP" "grep -q 'already exists' $T/out.txt"
setup; run; H_BAD_AFTER=1 run --undo; chk "R20 undo with healthz 502 after: said red, not UNDONE" "grep -q 'healthz 502' $T/out.txt && ! grep -q 'UNDONE' $T/out.txt"
rm -rf "$T"
echo "REHEARSAL $PASSN pass, $FAILN fail"
[ "$FAILN" = 0 ]

#!/bin/bash
# rehearse_s1004.sh -- S1004_REVENUE_REPORT's installer on a MADE-UP root, every path. Nothing on a real box is touched.
#   bash rehearse_s1004.sh <finance_code_dir (the FROM set, *.py)> [a database copy for R1's real live check]
set -u
KSRC="$(cd "$(dirname "$0")" && pwd)"; CODE="$1"; REALDB="${2:-}"
T="$(mktemp -d /tmp/r1004.XXXXXX)"; PASSN=0; FAILN=0
chk() { if eval "$2"; then PASSN=$((PASSN+1)); echo "PASS  $1"; else FAILN=$((FAILN+1)); echo "FAIL  $1"; tail -6 "$T/out.txt" | sed 's/^/        /'; fi; }
m5() { [ -f "$1" ] && md5sum "$1" | awk '{print $1}' || echo ABSENT; }
pin() { awk -v f="$1" '$2==f{print $1}' "$KSRC/TO_PINS.md5"; }
setup() {
  rm -rf "$T/r"; mkdir -p "$T/r/finance" "$T/r/deploy" "$T/bin"
  cp "$CODE"/*.py "$T/r/finance/"; rm -f "$T/r/finance/revenue_report.py"
  (cd "$T/r/finance" && python3 -B -c '
import sqlite3, slip_log, slip_adjust
c = sqlite3.connect("finance.db"); c.row_factory = sqlite3.Row
slip_log.ensure(c); slip_adjust.ensure(c); c.commit()') || echo "setup db failed"
  echo 0 > "$T/hcount"
  cat > "$T/bin/health" <<EOF
#!/bin/bash
n=\$(cat "$T/hcount"); echo \$((n+1)) > "$T/hcount"
if [ -n "\${H_BAD_AFTER:-}" ] && [ "\$n" -ge "\$H_BAD_AFTER" ]; then echo 502; else echo 200; fi
EOF
  printf '#!/bin/bash\necho "${DOOR_CODE:-302}"\n' > "$T/bin/door"
  printf '#!/bin/bash\necho "${LOGLINE:-}"\n' > "$T/bin/log"
  printf '#!/bin/bash\necho "$@" >> %s/sysctl.log\n' "$T" > "$T/bin/systemctl"
  printf '0 3 * * * echo nightly # OTHER_ONE\n*/5 8-21 * * * echo push # S968_REGISTER_PUSH\n' > "$T/crontab.txt"
  cat > "$T/bin/crontab" <<EOF
#!/bin/bash
if [ "\${CRON_BAD:-}" = read ]; then exit 1; fi
if [ "\$1" = "-l" ]; then cat "$T/crontab.txt"; else cp "\$1" "$T/crontab.txt"; fi
EOF
  cat > "$T/bin/walk" <<'EOF'
#!/bin/bash
case "$1" in new) echo "WALK S1004: 74 PASS, 0 FAIL";; old) echo "WALK S1004: ${OLD_P:-41} PASS, ${OLD_F:-33} FAIL";;
  live) echo "LIVE1004 35 days . 580 slips billed . 13 lines (13 discounts, 0 refunds) . 2 months . 0 pushed"; echo "LIVE S1004: ${LIVE_P:-6} PASS, ${LIVE_F:-0} FAIL";; esac
EOF
  rm -f "$T/sysctl.log"; chmod +x "$T/bin/"*
  rm -rf "$T/k"; cp -rp "$KSRC" "$T/k"
}
run() { (export ROOT="$T/r" LOCK="$T/r/deploy/lock" APY="$(command -v python3)" VPY="$(command -v python3)" CRONTAB="$T/bin/crontab" \
  HEALTH_CMD="$T/bin/health" DOOR_CMD="$T/bin/door" LOG_CMD="$T/bin/log" SYSTEMCTL="$T/bin/systemctl" NAP=0; bash "$T/k/install_S1004_REVENUE_REPORT.sh" "$@") > "$T/out.txt" 2>&1; echo $? > "$T/rc"; }
F="$T/r/finance"
cron_n() { grep -c "S1004_REVENUE_EVENING" "$T/crontab.txt"; }
state_from() { [ "$(m5 $F/slip_adjust.py | cut -c1-8)" = fe1d6c29 ] && [ "$(m5 $F/desk_money.py | cut -c1-8)" = 54ba2a00 ] \
  && [ ! -f $F/revenue_report.py ] && [ "$(cron_n)" = 0 ] && grep -q OTHER_ONE "$T/crontab.txt" && grep -q S968 "$T/crontab.txt" && [ ! -d "$T/r/deploy/lock" ]; }
state_to() { [ "$(m5 $F/slip_adjust.py)" = "$(pin to/slip_adjust.py)" ] && [ "$(m5 $F/desk_money.py)" = "$(pin to/desk_money.py)" ] \
  && [ "$(m5 $F/revenue_report.py)" = "$(pin to/revenue_report.py)" ] && [ "$(cron_n)" = 1 ] && [ "$(grep -c . "$T/crontab.txt")" = 3 ] && [ ! -d "$T/r/deploy/lock" ]; }
setup; if [ -n "$REALDB" ]; then cp "$REALDB" "$T/live.db"; chmod 600 "$T/live.db"; fi
LIVE_DB="${REALDB:+$T/live.db}" DRY=1 run
chk "R1 dry with the REAL walk, control and live check: green, control red, nothing changed" "grep -q 'DRY ok' $T/out.txt && grep -q 'control red' $T/out.txt && grep -q 'LIVE1004' $T/out.txt && state_from"
rm -f "$T/live.db"
export WALK_CMD="$T/bin/walk"
setup; run; chk "R2 install: INSTALLED; three files at TO, two backups 0600, the cron line (one), one restart" "grep -q 'INSTALLED' $T/out.txt && state_to && [ \"\$(stat -c %a $F/slip_adjust.py.bak_S1004_fe1d6c29)\" = 600 ] && [ \"\$(stat -c %a $F/crontab.bak_S1004)\" = 600 ] && [ \"\$(grep -c 'restart clinic-finance' $T/sysctl.log)\" = 1 ]"
chk "R3 the cron line runs the evening at 21:30 and 21:45, behind ALL_OFF, in IST" "grep -F 'S1004_REVENUE_EVENING' $T/crontab.txt | grep -q '^30,45 21 \* \* \* \[ -e /root/finance/_off/ALL_OFF \] || TZ=Asia/Kolkata /root/wa/venv/bin/python3 -B /root/finance/revenue_report.py --evening'"
run; chk "R4 again: ALREADY, nothing changed" "grep -q 'ALREADY' $T/out.txt && state_to"
run --undo; chk "R5 undo: the two back, revenue_report taken out (kept aside), the cron line out, the others kept" "grep -q 'UNDONE' $T/out.txt && state_from && [ -f $F/revenue_report.py.off_S1004 ]"
run --undo; chk "R6 undo twice: not installed" "grep -q 'not installed' $T/out.txt && state_from"
rm -f $F/revenue_report.py.off_S1004; run; chk "R7 re-install after undo" "grep -q 'INSTALLED' $T/out.txt && state_to"
echo "# later" >> $F/desk_money.py; run --undo; chk "R8 undo over a later change: refused, the file left" "grep -q 'not S1004' $T/out.txt && grep -q '# later' $F/desk_money.py"
setup; FORCE_RED_AT=4 run; chk "R9 red at [4/6]: everything put back, the crontab too" "grep -q 'RED' $T/out.txt && state_from"
setup; FORCE_RED_AT=5 run; chk "R10 red at [5/6]: put back" "grep -q 'RED' $T/out.txt && state_from"
setup; FORCE_KILL_AT=4 run; chk "R11 killed during [4/6]: put back on the way out" "grep -q 'putting back' $T/out.txt && state_from"
setup; H_BAD_AFTER=1 run; chk "R12 healthz 502 after the restart: put back" "grep -q 'healthz 502' $T/out.txt && state_from"
setup; DOOR_CODE=404 run; chk "R13 a door 404: put back" "grep -q 'answers 404' $T/out.txt && state_from"
setup; LOGLINE="revenue_report NOT mounted: boom" run; chk "R14 'NOT mounted' in the service log: put back" "grep -q 'service log' $T/out.txt && state_from"
setup; echo "# later" >> $F/slip_adjust.py; run; chk "R15 drift: slip_adjust changed -> STOP, nothing changed" "grep -q 'changed after this kit was built' $T/out.txt && grep -q '# later' $F/slip_adjust.py && [ ! -f $F/revenue_report.py ] && [ \"\$(cron_n)\" = 0 ]"
setup; mkdir -p "$T/r/deploy/lock"; run; chk "R16 another build holds the lock -> nothing changed" "grep -q 'another build holds' $T/out.txt && [ ! -f $F/revenue_report.py ] && [ \"\$(cron_n)\" = 0 ]"
setup; echo "#" >> "$T/k/to/slip_adjust.py"; run; chk "R17 a corrupt kit -> STOP at [1/6]" "grep -q '\[1/6\]' $T/out.txt && state_from"
setup; OLD_F=0 run; chk "R18 the control does not go red -> STOP" "grep -q 'did not go red' $T/out.txt && state_from"
setup; LIVE_F=1 run; chk "R19 the live-copy check red -> STOP" "grep -q 'copy of the live data' $T/out.txt && state_from"
setup; touch $F/revenue_report.py; run; chk "R20 revenue_report.py already there -> STOP" "grep -q 'already exists' $T/out.txt"
setup; echo '30 21 * * * x # S1004_REVENUE_EVENING' >> "$T/crontab.txt"; run; chk "R21 an S1004 cron line already there -> STOP" "grep -q 'already holds an S1004 line' $T/out.txt && [ ! -f $F/revenue_report.py ]"
setup; CRON_BAD=read run; chk "R22 the crontab cannot be read -> STOP, nothing placed" "grep -q 'could not be read' $T/out.txt && [ ! -f $F/revenue_report.py ]"
setup; run; H_BAD_AFTER=1 run --undo; chk "R23 undo with healthz 502 after: said red, not UNDONE" "grep -q 'healthz 502' $T/out.txt && ! grep -q 'UNDONE' $T/out.txt"
rm -rf "$T"
echo "REHEARSAL $PASSN pass, $FAILN fail"
[ "$FAILN" = 0 ]

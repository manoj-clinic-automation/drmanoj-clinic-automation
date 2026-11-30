#!/bin/bash
# rehearse_s1006.sh -- S1006_SMALL_FIXES_S563's installer on a MADE-UP root, every path. Nothing on a real box is touched.
#   bash rehearse_s1006.sh <the FROM set flat: /root/finance's *.py with cert_land.py and code_bundle.py beside them> [a database copy]
set -u
KSRC="$(cd "$(dirname "$0")" && pwd)"; CODE="$1"; REALDB="${2:-}"
T="$(mktemp -d /tmp/r1006.XXXXXX)"; PASSN=0; FAILN=0
chk() { if eval "$2"; then PASSN=$((PASSN+1)); echo "PASS  $1"; else FAILN=$((FAILN+1)); echo "FAIL  $1"; tail -6 "$T/out.txt" | sed 's/^/        /'; fi; }
m5() { [ -f "$1" ] && md5sum "$1" | awk '{print $1}' || echo ABSENT; }
pin() { awk -v f="$1" '$2==f{print $1}' "$KSRC/TO_PINS.md5"; }
setup() {
  rm -rf "$T/r"; mkdir -p "$T/r/finance" "$T/r/wa" "$T/r/state_backup" "$T/r/deploy" "$T/bin"
  cp "$CODE"/*.py "$T/r/finance/"; mv "$T/r/finance/cert_land.py" "$T/r/wa/"; mv "$T/r/finance/code_bundle.py" "$T/r/state_backup/"
  (cd "$T/r/finance" && python3 -B -c '
import sqlite3, slip_log, slip_adjust
c = sqlite3.connect("finance.db"); c.row_factory = sqlite3.Row
slip_log.ensure(c); slip_adjust.ensure(c)
c.execute("INSERT INTO slip (series, slip_no, day, state, logged_by, logged_at) VALUES (?,?,?,?,?,?)", ("xp", 1001, "2026-11-20", "void", "s", "2026-11-20 10:00:00"))
c.execute("INSERT INTO slip_adjust (slip_id, kind, amount_p, day, made_by, made_at, state) VALUES (?,?,?,?,?,?,?)", (1, "discount", 100, "2026-11-20", "s", "2026-11-20 10:00:00", "pending"))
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
case "$1" in new) echo "WALK S1006: 34 PASS, 0 FAIL";; old) echo "WALK S1006: ${OLD_P:-14} PASS, ${OLD_F:-20} FAIL";;
  live) echo "LIVE1006 pending 19 (void 7), approval list 12 . 3 months drawn"; echo "LIVE S1006: ${LIVE_P:-5} PASS, ${LIVE_F:-0} FAIL";; esac
EOF
  rm -f "$T/sysctl.log"; chmod +x "$T/bin/"*
  rm -rf "$T/k"; cp -rp "$KSRC" "$T/k"
}
run() { (export ROOT="$T/r" LOCK="$T/r/deploy/lock" APY="$(command -v python3)" VPY="$(command -v python3)" \
  HEALTH_CMD="$T/bin/health" DOOR_CMD="$T/bin/door" LOG_CMD="$T/bin/log" SYSTEMCTL="$T/bin/systemctl" NAP=0; bash "$T/k/install_S1006_SMALL_FIXES_S563.sh" "$@") > "$T/out.txt" 2>&1; echo $? > "$T/rc"; }
F="$T/r/finance"
where() { case "$1" in cert_land.py) echo "$T/r/wa/$1";; code_bundle.py) echo "$T/r/state_backup/$1";; *) echo "$F/$1";; esac; }
ALL="slip_log.py slip_adjust.py phone_check.py clinic_lists.py owner_sheets.py month_read.py cert_land.py code_bundle.py"
declare -A FR=( [slip_log.py]=2f8867bd [slip_adjust.py]=45bc8be5 [phone_check.py]=d881a873 [clinic_lists.py]=f24aea0c [owner_sheets.py]=5c6d94f1 [month_read.py]=d4e5cb02 [cert_land.py]=0d7c6942 [code_bundle.py]=2f474dba )
pend() { python3 -c "import sqlite3,sys; print(sqlite3.connect(sys.argv[1]).execute(\"SELECT state FROM slip_adjust WHERE id=1\").fetchone()[0])" "$F/finance.db"; }
all_from() { for f in $ALL; do [ "$(m5 "$(where $f)" | cut -c1-8)" = "${FR[$f]}" ] || return 1; done; }
state_from() { for f in $ALL; do [ "$(m5 "$(where $f)" | cut -c1-8)" = "${FR[$f]}" ] || return 1; done; [ "$(pend)" = pending ] && [ ! -f $F/s1006_void_ids.txt ] && [ ! -d "$T/r/deploy/lock" ]; }
state_to() { for f in $ALL; do [ "$(m5 "$(where $f)")" = "$(pin to/$f)" ] || return 1; done; [ "$(pend)" = replaced ] && [ -f $F/s1006_void_ids.txt ] && [ ! -d "$T/r/deploy/lock" ]; }
setup; if [ -n "$REALDB" ]; then cp "$REALDB" "$T/live.db"; chmod 600 "$T/live.db"; fi
LIVE_DB="${REALDB:+$T/live.db}" DRY=1 run
chk "R1 dry with the REAL walk, control and live check: green, control red, nothing changed" "grep -q 'DRY ok' $T/out.txt && grep -q 'control red' $T/out.txt && grep -q 'LIVE1006 ' $T/out.txt && state_from"
rm -f "$T/live.db"
export WALK_CMD="$T/bin/walk"
setup; run; chk "R2 install: INSTALLED; seven files at TO in three folders, backups 0600, one restart" "grep -q 'INSTALLED' $T/out.txt && state_to && [ \"\$(stat -c %a $T/r/wa/cert_land.py.bak_S1006_0d7c6942)\" = 600 ] && [ \"\$(grep -c 'restart clinic-finance' $T/sysctl.log)\" = 1 ]"
run; chk "R3 again: ALREADY, nothing changed" "grep -q 'ALREADY' $T/out.txt && state_to"
run --undo; chk "R4 undo: all eight back, the void slip's entry pending again" "grep -q 'UNDONE' $T/out.txt && all_from && [ \"\$(pend)\" = pending ] && [ -f $F/s1006_void_ids.txt.undone ]"
run --undo; chk "R5 undo twice: not installed" "grep -q 'not installed' $T/out.txt && state_from"
rm -f $F/s1006_void_ids.txt.undone; run; chk "R6 re-install after undo" "grep -q 'INSTALLED' $T/out.txt && state_to"
echo "# later" >> $T/r/state_backup/code_bundle.py; run --undo; chk "R7 undo over a later change: refused, the file left" "grep -q 'not S1006' $T/out.txt && grep -q '# later' $T/r/state_backup/code_bundle.py"
setup; FORCE_RED_AT=4 run; chk "R8 red at [4/6]: everything put back" "grep -q 'RED' $T/out.txt && state_from"
setup; FORCE_RED_AT=5 run; chk "R9 red at [5/6]: put back" "grep -q 'RED' $T/out.txt && state_from"
setup; FORCE_KILL_AT=4 run; chk "R10 killed during [4/6]: put back on the way out" "grep -q 'putting back' $T/out.txt && state_from"
setup; H_BAD_AFTER=1 run; chk "R11 healthz 502 after the restart: put back" "grep -q 'healthz 502' $T/out.txt && state_from"
setup; DOOR_CODE=404 run; chk "R12 a page 404: put back" "grep -q 'answers 404' $T/out.txt && state_from"
setup; LOGLINE="slip_adjust NOT mounted: boom" run; chk "R13 'NOT mounted' in the service log: put back" "grep -q 'service log' $T/out.txt && state_from"
setup; echo "# later" >> $T/r/wa/cert_land.py; run; chk "R14 drift: cert_land changed -> STOP, nothing changed" "grep -q 'changed after this kit was built' $T/out.txt && grep -q '# later' $T/r/wa/cert_land.py && [ \"\$(m5 $F/slip_adjust.py | cut -c1-8)\" = 45bc8be5 ]"
setup; mkdir -p "$T/r/deploy/lock"; run; chk "R15 another build holds the lock -> nothing changed" "grep -q 'another build holds' $T/out.txt && [ \"\$(m5 $F/slip_adjust.py | cut -c1-8)\" = 45bc8be5 ]"
setup; echo "#" >> "$T/k/to/month_read.py"; run; chk "R16 a corrupt kit -> STOP at [1/6]" "grep -q '\[1/6\]' $T/out.txt && state_from"
setup; OLD_F=0 run; chk "R17 the control does not go red -> STOP" "grep -q 'did not go red' $T/out.txt && state_from"
setup; LIVE_F=1 run; chk "R18 the live-copy check red -> STOP" "grep -q 'copy of the live data' $T/out.txt && state_from"
setup; run; H_BAD_AFTER=1 run --undo; chk "R19 undo with healthz 502 after: said red, not UNDONE" "grep -q 'healthz 502' $T/out.txt && ! grep -q 'UNDONE' $T/out.txt"
rm -rf "$T"
echo "REHEARSAL $PASSN pass, $FAILN fail"
[ "$FAILN" = 0 ]

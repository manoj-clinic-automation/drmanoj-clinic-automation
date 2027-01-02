#!/bin/bash
# =============================================================================
#  install_S1807_NO_PUNCH_CONFIRM.sh . kit S1807 (2-Jan-2027, the parent session 831, D1797) . the owner's 'Build' 10:50
#   staff_register/no_punch.py     3f1e2a26 -> TO : the line above the dates, the green button (twice), 'badalna hai'; table no_punch_confirm
#   staff_register/salary_month.py 3e7e0f46 -> TO : the staff's own answers in the attendance step; never holds the approval
#   One restart: staff-register (a few seconds). No day, minute or rupee is changed by any of it.
#   (DRY=1 before bash: everything on copies, NOTHING written.)
# =============================================================================
set -u
KIT="S1807_NO_PUNCH_CONFIRM"; KDIR="$(cd "$(dirname "$0")" && pwd)"
VPY="${VPY:-/root/wa/venv/bin/python3}"; ROOT="${ROOT:-/root}"; RD="$ROOT/staff_register"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"; PORT="${PORT:-8044}"; SVC="staff-register"
SCR="$(mktemp -d "${TMPW:-/tmp}/s1807.XXXXXX")"; chmod 700 "$SCR"; TOOK=0; PLACING=0
FILES="no_punch.py:3f1e2a26 salary_month.py:3e7e0f46"
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to() { awk -v f="staff_register/$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
unlock() { [ "$TOOK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK=0; }
trap 'unlock; rm -rf "${SCR:?}"; rm -f "$RD/.no_punch.py.s1807" "$RD/.salary_month.py.s1807"' EXIT
stop() { say "!! $1 - nothing installed. Send a photo of this screen to Claude."; exit 1; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$PORT$1"; fi; }
slog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$SVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
back() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"; ROOT="$ROOT" SYSTEMCTL="$SYSTEMCTL" bash "$KDIR/undo_s1807.sh" 2>&1 | sed 's/^/   /'; say "   Send a photo of this screen to Claude."; exit 1; }
sig() { [ "$PLACING" = 1 ] && back "the session was interrupted"; say "!! interrupted - nothing placed"; exit 1; }
trap sig HUP INT TERM
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout 900 "$VPY" -B -W ignore "$@" 2>&1); }
cd "$KDIR" || exit 1
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "[1/5] the kit is corrupt (SUMS.md5)"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "[1/5] KIT_ID.txt names another kit"
ALL=1; for x in $FILES; do f="${x%%:*}"; [ -n "$(to $f)" ] && [ "$(m5 "to/$f")" = "$(to $f)" ] || stop "[1/5] to/$f is not at its pin"; [ "$(m5 "$RD/$f")" = "$(to $f)" ] || ALL=0; done
[ "$ALL" = 1 ] && { say "$KIT: ALREADY INSTALLED."; exit 0; }
if [ "${DRY:-0}" = 1 ]; then say "[1/5] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK=1; echo "$KIT $(date '+%F %T')" > "$LOCK/owner"; say "[1/5] kit gates green; the build lock taken"
else say "!! [1/5] another build holds the lock ($(cat "$LOCK/owner" 2>/dev/null)) - nothing installed. Run it again in five minutes."; exit 3; fi
for x in $FILES; do f="${x%%:*}"; p="${x##*:}"; h="$(m5 "$RD/$f" | cut -c1-8)"; [ "$h" = "$p" ] || stop "[2/5] $RD/$f is ${h:-absent}, not $p: changed after this kit was built"; done
for f in to/*.py walk_s1807.py mutate_s1807.py liveread_s1807.py; do PYTHONPYCACHEPREFIX="$SCR/pyc" "$VPY" -W ignore -m py_compile "$KDIR/$f" || stop "[2/5] $f does not compile"; done
[ -s "${LR_DB:-$RD/staff_register.db}" ] || stop "[2/5] the register's database is not there"
say "[2/5] both files read at their pins; the kit compiles"
for v in old new; do mkdir -p "$SCR/$v/staff_register"; for f in att_month_report.py att_core.py att_scenario.py staff_ledger.py; do \cp "$ROOT/$f" "$SCR/$v/" 2>/dev/null || stop "[3/5] $ROOT/$f is not there"; done
  \cp "$ROOT"/ledger_advances.py "$SCR/$v/" 2>/dev/null; \cp "$RD"/*.py "$SCR/$v/staff_register/"; done
\cp to/*.py "$SCR/new/staff_register/"
W="$(py "$KDIR/walk_s1807.py" "$SCR/new")"; echo "$W" | grep -qxF "WALK S1807: 23 of 23 green" || { echo "$W" | grep -E "^RED|Error|^WALK" | head -6 | cut -c1-200; stop "[3/5] the walk is not green"; }
O="$(py "$KDIR/walk_s1807.py" "$SCR/old" | grep -c '^RED')"; [ "${O:-0}" -ge 12 ] || stop "[3/5] the control: today's files are red on only ${O:-0}"
MR=""; for m in m1 m2 m3 m4 m5 m6; do rm -rf "$SCR/m"; \cp -r "$SCR/new" "$SCR/m"; py "$KDIR/mutate_s1807.py" "$SCR/m" $m >/dev/null || stop "[3/5] mutant $m could not be made"; n="$(py "$KDIR/walk_s1807.py" "$SCR/m" | grep -c '^RED')"; [ "${n:-0}" -ge 1 ] || stop "[3/5] the control: mutant $m is not red"; MR="$MR $m:$n"; done
say "[3/5] the walk 23/23 on made-up staff; today's files $O red (the control); mutants$MR red"
L="$(py "$KDIR/liveread_s1807.py" "$SCR/new" "$RD" "$SCR")"; echo "$L" | grep '^   ' | cut -c1-200
echo "$L" | grep -qx "LIVEREAD S1807: OK" || { echo "$L" | tail -2 | cut -c1-400; stop "[3/5] the new files over this server's own month"; }
[ "${DRY:-0}" = 1 ] && { say "-- DRY RUN: nothing written"; exit 0; }
PLACING=1
for x in $FILES; do f="${x%%:*}"; p="${x##*:}"; b="$RD/$f.bak_S1807_$p"; \cp -p "$RD/$f" "$b" && [ "$(m5 "$b" | cut -c1-8)" = "$p" ] || back "the backup of $f"
  cat "to/$f" > "$RD/.$f.s1807" && chmod --reference="$RD/$f" "$RD/.$f.s1807"; chown --reference="$RD/$f" "$RD/.$f.s1807" 2>/dev/null; [ "$(m5 "$RD/.$f.s1807")" = "$(to $f)" ] || back "staging $f"; done
mv -f "$RD/.no_punch.py.s1807" "$RD/no_punch.py" && mv -f "$RD/.salary_month.py.s1807" "$RD/salary_month.py" || back "placing"
for x in $FILES; do f="${x%%:*}"; [ "$(m5 "$RD/$f")" = "$(to $f)" ] || back "the read back of $f"; done
[ "${RED:-}" = 4 ] && back "rehearsal at 4"
say "[4/5] two files placed and read back (backups .bak_S1807_*)"
T0="$(date +%s)"; "$SYSTEMCTL" restart "$SVC"; h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h="$(hz /register/login)"; [ "$h" = 200 ] && break; done
[ "$h" = 200 ] || back "the register after the restart: $h"
if [ -n "${JS_CMD:-}" ]; then J="$($JS_CMD)"; else J="$(curl -s -m 8 "http://127.0.0.1:$PORT/register/nopunch.js")"; fi
echo "$J" | grep -q "nopunch/api/confirm" || back "the new script does not answer"
B="$(slog | grep -iE "Traceback|not installed" | head -1 | cut -c1-140)"; [ -z "$B" ] || back "the service log: $B"
[ "${RED:-}" = 5 ] && back "rehearsal at 5"
PLACING=0
say "[5/5] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1807.sh"

#!/bin/bash
# drill_s1199.sh -- kit S1199_LAB_STATE_NIGHTLY (NK Pathology, S661): ONE restore drill of the lab's server record, run
# once by its own crontab line (# S1199_DRILL, 03:20 IST 09-Dec-2026, after the 01:50 encrypted nightly), which it then
# removes. The parent's verify_restore_state.py --keep downloads last night's bundle, decrypts it with today's key,
# untars it and integrity-checks every database; then lab_state.db inside it is checked against its own row record and
# against the copy on the box made the same night. The plaintext is deleted at the end, whatever happened. The verdict
# (PASS / FAIL, counts only -- no patient name or number) goes to /root/labdata/state/drill_S1199.txt, which the go-live
# kit reads before it switches the staff list on.
set -u
LAB="${LAB:-/root/labdata}"; SB="${SB:-/root/state_backup}"; VPY="${VPY:-/root/wa/venv/bin/python3}"; PY="${PY:-/usr/bin/python3}"
OUT="$LAB/state/drill_S1199.txt"; LOGF="$LAB/state/drill_S1199.log"; TAG="# S1199_DRILL"; CRONTAB="${CRONTAB:-crontab}"
M="$(mktemp /tmp/s1199drill.XXXX)"; touch "$M"
verdict() { echo "$(TZ=Asia/Kolkata date '+%Y-%m-%d %H:%M:%S') $1" > "$OUT"; chmod 600 "$OUT"; echo "$1"; }
cleanup() { [ -n "${TREE:-}" ] && [ -d "$TREE" ] && rm -rf "$TREE"
  W=$(sed -n 's/^WORK_DIR=//p' "$SB/clinic_state_backup.conf" 2>/dev/null); W="${W:-$SB/work}"
  find "$W" -maxdepth 2 -newer "$M" \( -name 'clinic_state_nightly.tar.gz*' -o -name 'restore_state_tree_*' \) -exec rm -rf {} + 2>/dev/null
  rm -f "$M"; "$CRONTAB" -l 2>/dev/null | grep -v -F -- "$TAG" | "$CRONTAB" - 2>/dev/null; }
trap cleanup EXIT
R=$(cd /tmp && "$VPY" "$SB/verify_restore_state.py" --keep 2>&1); rc=$?
echo "$R" | sed 's#-> /[^ ]*#-> (tree)#' > "$LOGF"; chmod 600 "$LOGF"
TREE=$(echo "$R" | sed -n 's/.*untarred cleanly: .* -> \([^ ]*\) (mode 0700.*/\1/p' | head -1)
[ "$rc" = 0 ] || { verdict "FAIL the restore verify exited $rc: $(echo "$R" | grep -E 'FAIL|FAILED' | tail -1 | cut -c1-160)"; exit 1; }
[ -n "$TREE" ] && [ -d "$TREE" ] || { verdict "FAIL the untarred tree was not found"; exit 1; }
DB=$(find "$TREE" -name lab_state.db -type f | head -1)
[ -n "$DB" ] || { verdict "FAIL lab_state.db is NOT inside last night's bundle"; exit 1; }
C1=$("$PY" -B "$LAB/lab_state_export.py" check "$DB" 2>&1); r1=$?
C2=$("$PY" -B "$LAB/lab_state_export.py" check "$LAB/state/lab_state.db" 2>&1)
[ "$r1" = 0 ] || { verdict "FAIL the restored lab_state.db: $C1"; exit 1; }
t1=$(echo "$C1" | sed -n 's/.*taken \([^;]*\);.*/\1/p'); t2=$(echo "$C2" | sed -n 's/.*taken \([^;]*\);.*/\1/p')
verdict "PASS restored from last night's encrypted bundle: $C1 | on the box: taken $t2$( [ "$t1" = "$t2" ] && echo ' (the same copy)' || echo ' (a later copy on the box -- normal after 01:40)')"

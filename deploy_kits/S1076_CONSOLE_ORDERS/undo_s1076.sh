#!/bin/bash
# undo_s1076.sh -- puts sanjeevni_approvals.py, amir_day.py and owner_console.py back from their .bak_S1076_*; restarts finance. Nothing to undo in the database.
set -u
ROOT="${ROOT:-/root}"; FSVC="${FSVC:-clinic-finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
for e in "sanjeevni_approvals.py dd967726" "amir_day.py 222477f6" "owner_console.py 7ab2fbe1"; do n="${e%% *}"; fr="${e#* }"; b="$ROOT/finance/$n.bak_S1076_$fr"
  [ -f "$b" ] && \cp -p "$b" "$ROOT/finance/$n" && echo "restored finance/$n ($fr)" || echo "!! no backup $b"; done
"$SYSTEMCTL" restart "$FSVC" && echo "S1076 UNDONE -- $FSVC restarted"

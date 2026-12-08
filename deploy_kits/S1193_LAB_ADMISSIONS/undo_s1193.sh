#!/bin/bash
# undo_s1193.sh -- the crontab line out; lab_reader.py back from its S1193 backup (b834d055); lab_k2.py moved aside.
# Its tables in lab.db (admissions, dth_payments, stmt_lines, admission_bill, k2_loads, k2_state) stay as a record.
LAB="${LAB:-/root/labdata}"; CRONTAB="${CRONTAB:-crontab}"; TAG="# S1193_LAB_K2"; T=$(date +%Y%m%d_%H%M%S)
if "$CRONTAB" -l 2>/dev/null | grep -q -F -- "$TAG"; then
  "$CRONTAB" -l > /tmp/s1193u.raw && grep -v -F -- "$TAG" /tmp/s1193u.raw > /tmp/s1193u.back
  if [ -s /tmp/s1193u.back ]; then "$CRONTAB" - < /tmp/s1193u.back && echo "crontab line out"; else echo "!! the crontab would be left empty - NOT written"; fi
  rm -f /tmp/s1193u.raw /tmp/s1193u.back
fi
B="$LAB/lab_reader.py.bak_S1193_b834d055"; [ -s "$B" ] && cp -p "$B" "$LAB/lab_reader.py" && echo "lab_reader.py put back"
[ -e "$LAB/lab_k2.py" ] && mv -f "$LAB/lab_k2.py" "$LAB/lab_k2.py.undone_$T" && echo "lab_k2.py moved aside"
echo "undo done"

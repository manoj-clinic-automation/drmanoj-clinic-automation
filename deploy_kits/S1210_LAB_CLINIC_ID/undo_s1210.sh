#!/bin/bash
# undo_s1210.sh -- lab_reader.py back from its S1210 backup (614e776c, S1207) inside the reader's own lock. The column
# bills.clinic_id and its index are LEFT in lab.db: the S1207 reader names its columns and never touches them (walk C8).
LAB="${LAB:-/root/labdata}"
B="$LAB/lab_reader.py.bak_S1210_614e776c"
if [ -s "$B" ]; then
  ( flock 9; \cp -p "$B" "$LAB/lab_reader.py" && echo "lab_reader.py put back (614e776c)" ) 9>>"$LAB/.reader.lock"
else echo "no backup $B - nothing put back"; fi
echo "undo done"

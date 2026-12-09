#!/bin/bash
# undo_s1207.sh -- lab_reader.py back from its S1207 backup (1e66b6c2) inside the reader's own lock. The column
# bills.req_no and its index are LEFT in lab.db: the S1204 reader names its columns and never touches them (walk W11).
LAB="${LAB:-/root/labdata}"
B="$LAB/lab_reader.py.bak_S1207_1e66b6c2"
if [ -s "$B" ]; then
  ( flock 9; \cp -p "$B" "$LAB/lab_reader.py" && echo "lab_reader.py put back (1e66b6c2)" ) 9>>"$LAB/.reader.lock"
else echo "no backup $B - nothing put back"; fi
echo "undo done"

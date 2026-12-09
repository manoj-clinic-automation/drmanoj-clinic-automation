#!/bin/bash
# undo_s1211.sh -- lab_reader.py back from its S1211 backup (ea840a01, S1210) inside the reader's own lock; the setting
# cid_rule cleared, so a later install re-fills. bills.clinic_id is LEFT: the S1210 reader keeps writing it by its rule.
LAB="${LAB:-/root/labdata}"
B="$LAB/lab_reader.py.bak_S1211_ea840a01"
if [ -s "$B" ]; then
  ( flock 9; \cp -p "$B" "$LAB/lab_reader.py" && echo "lab_reader.py put back (ea840a01)"
    python3 -c "import sqlite3,sys; c=sqlite3.connect(sys.argv[1], timeout=120); c.execute(\"DELETE FROM settings WHERE k='cid_rule'\"); c.commit()" "$LAB/lab.db" \
      && echo "cid_rule cleared (a later install re-fills)" ) 9>>"$LAB/.reader.lock"
else echo "no backup $B - nothing put back"; fi
echo "undo done"

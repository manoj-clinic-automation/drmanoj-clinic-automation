#!/bin/bash
# undo_s1204.sh -- lab_reader.py back from its S1204 backup (f95bb414) inside the reader's own lock; lab_state_export.py
# back (c3843fc6). The new tables (lm_results, lm_results_ref, lm_report, lm_activity, lm_receipt_user) are LEFT in
# lab.db: the S1202 reader never reads them (walk W17), and lm_activity keeps what it holds. The setting part3_rule is
# cleared, so a later install fills again.
LAB="${LAB:-/root/labdata}"
B="$LAB/lab_state_export.py.bak_S1204_c3843fc6"; [ -s "$B" ] && \cp -p "$B" "$LAB/lab_state_export.py" && echo "lab_state_export.py put back (c3843fc6)"
B="$LAB/lab_reader.py.bak_S1204_f95bb414"
if [ -s "$B" ]; then
  ( flock 9; \cp -p "$B" "$LAB/lab_reader.py" && echo "lab_reader.py put back (f95bb414)"
    python3 -c "import sqlite3,sys; c=sqlite3.connect(sys.argv[1], timeout=120); c.execute(\"DELETE FROM settings WHERE k='part3_rule'\"); c.commit()" "$LAB/lab.db" \
      && echo "part3_rule cleared (a later install fills again)" ) 9>>"$LAB/.reader.lock"
fi
echo "undo done"

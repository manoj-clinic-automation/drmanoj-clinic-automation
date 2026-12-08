#!/bin/bash
# undo_s1191.sh -- puts lab_reader.py back from its S1191 backup (35f05c65). The bills' re-read IPDs stay (the S1190
# reader keeps whatever ipd_no a bill holds); nothing else was changed.
LAB="${LAB:-/root/labdata}"; B="$LAB/lab_reader.py.bak_S1191_35f05c65"
if [ -s "$B" ]; then cp -p "$B" "$LAB/lab_reader.py" && echo "lab_reader.py put back ($(md5sum "$LAB/lab_reader.py" | cut -c1-8))"; else echo "!! no backup $B"; fi

#!/bin/bash
# undo_s1192.sh -- puts lab_reader.py back from its S1192 backup (65a53e67, the S1191 reader). The bills' re-read IPDs
# stay; nothing else was changed.
LAB="${LAB:-/root/labdata}"; B="$LAB/lab_reader.py.bak_S1192_65a53e67"
if [ -s "$B" ]; then cp -p "$B" "$LAB/lab_reader.py" && echo "lab_reader.py put back ($(md5sum "$LAB/lab_reader.py" | cut -c1-8))"; else echo "!! no backup $B"; fi

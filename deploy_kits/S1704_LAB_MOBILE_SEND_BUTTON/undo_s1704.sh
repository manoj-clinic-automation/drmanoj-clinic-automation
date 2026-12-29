#!/bin/bash
# undo_s1704.sh -- puts /root/finance/lab_msg_macro.json back from its S1704 backup. No restart needed.
set -u
FIN="${FIN:-/root/finance}"; F="lab_msg_macro.json"; b="$FIN/$F.bak_S1704_a02af6ac"
[ -f "$b" ] || { echo "!! no backup $b - nothing to undo"; exit 1; }
cp -p "$b" "$FIN/$F" && echo "undo: $F is back at $(md5sum "$FIN/$F" | cut -c1-8)"

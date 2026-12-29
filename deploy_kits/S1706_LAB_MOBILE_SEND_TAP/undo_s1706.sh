#!/bin/bash
# undo_s1706.sh -- puts /root/finance/lab_msg_macro.json back from its S1706 backup. No restart needed.
set -u
FIN="${FIN:-/root/finance}"; F="lab_msg_macro.json"; b="$FIN/$F.bak_S1706_a4efd5d5"
[ -f "$b" ] || { echo "!! no backup $b - nothing to undo"; exit 1; }
cp -p "$b" "$FIN/$F" && echo "undo: $F is back at $(md5sum "$FIN/$F" | cut -c1-8)"

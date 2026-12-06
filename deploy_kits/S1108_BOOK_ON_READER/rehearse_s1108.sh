#!/bin/bash
# rehearse_s1108.sh -- the installer on a made-up root: dry . install . again . undo . red at [4/6] . red at [5/6]. args: FAKE_ROOT
set -u; F="$1"; K="$(cd "$(dirname "$0")" && pwd)"; n=0; t=0
E="ROOT=$F/root LOCK=$F/root/deploy/.lock BOOK_LOCK=$F/tmp/ob.lock TMPW=$F/tmp APY=python3 VPY=python3"
chk() { t=$((t+1)); if echo "$2" | grep -q "$3"; then n=$((n+1)); echo "ok   R$t $1"; else echo "RED  R$t $1: $(echo "$2" | tail -3 | tr '\n' ' ' | cut -c1-300)"; fi; }
a=$(env $E DRY=1 bash "$K/install_S1108_BOOK_ON_READER.sh" 2>&1); chk "dry run" "$a" "DRY RUN: every gate"
b=$(env $E bash "$K/install_S1108_BOOK_ON_READER.sh" 2>&1); chk "install" "$b" "S1108_BOOK_ON_READER INSTALLED"
echo "$b" | grep -E "^\[|      " | cut -c1-200
c=$(env $E bash "$K/install_S1108_BOOK_ON_READER.sh" 2>&1); chk "again" "$c" "ALREADY INSTALLED"
d=$(env ROOT=$F/root bash "$K/undo_s1108.sh" 2>&1); chk "undo" "$d" "UNDONE"
e=$(env $E REHEARSE_RED_AT=4 bash "$K/install_S1108_BOOK_ON_READER.sh" 2>&1); chk "red at 4 put back" "$e" "back at f6b68487"
f=$(env $E REHEARSE_RED_AT=5 bash "$K/install_S1108_BOOK_ON_READER.sh" 2>&1); chk "red at 5 put back" "$f" "back at d8472c8f"
g=$(cd "$F/root/finance" && md5sum order_book.py bill_name.py | cut -c1-8 | tr '\n' ' '); chk "files at FROM after the reds" "$g" "f6b68487 d8472c8f"
echo "REHEARSAL $n/$t"

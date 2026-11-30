#!/bin/bash
# rehearse_s1011.sh -- the installer on a MADE-UP root (never the box): dry . red@4 . red@5 . install . again . undo . undo again . wrong FROM.
# usage: bash rehearse_s1011.sh <made-up root holding finance/*.py at the FROM and finance/finance.db>
set -u; RR="$1"; K="$(cd "$(dirname "$0")" && pwd)"; I="$K/install_S1011_MONTH_STOCK_LINE.sh"; P=0; N=0
E() { ROOT="$RR" LOCK="$RR/deploy/.lock" APY="$(command -v python3)" VPY="$RR/wa/venv/bin/python3" "$@"; }
m8() { md5sum "$RR/finance/month_read.py" | cut -c1-8; }
t() { N=$((N+1)); if eval "$2"; then P=$((P+1)); echo "PASS $1"; else echo "FAIL $1"; fi; }
o=$(DRY=1 E bash "$I");             t "dry: DRY ok, file unchanged"      '[[ "$o" == *"DRY ok"* ]] && [ "$(m8)" = 5fe72275 ]'
o=$(FORCE_RED_AT=4 E bash "$I");    t "red@4: put back"                 '[[ "$o" == *"forced red"* ]] && [ "$(m8)" = 5fe72275 ] && [ ! -d "$RR/deploy/.lock" ]'
o=$(FORCE_RED_AT=5 E bash "$I");    t "red@5: put back"                 '[[ "$o" == *"forced red"* ]] && [ "$(m8)" = 5fe72275 ] && [ ! -d "$RR/deploy/.lock" ]'
o=$(E bash "$I");                   t "install: INSTALLED, TO in place"  '[[ "$o" == *"INSTALLED"* ]] && [ "$(m8)" = cd7db9eb ]'
o=$(E bash "$I");                   t "again: ALREADY"                   '[[ "$o" == *"ALREADY"* ]]'
o=$(E bash "$I" --undo);            t "undo: FROM back"                  '[[ "$o" == *"UNDONE"* ]] && [ "$(m8)" = 5fe72275 ]'
o=$(E bash "$I" --undo);            t "undo again: nothing to undo"      '[[ "$o" == *"not installed"* ]]'
echo "# drift" >> "$RR/finance/month_read.py"
o=$(E bash "$I");                   t "wrong FROM: refused, untouched"   '[[ "$o" == *"changed after this kit"* ]] && [ "$(m8)" != cd7db9eb ]'
sed -i '$ d' "$RR/finance/month_read.py"
echo "REHEARSAL S1011 $P/$N"

#!/bin/bash
# rehearse_s1009.sh -- the installer on a made-up root: dry . red@4 . red@5 . install . again . undo . wrong FROM
set -u
F="$1"; K="$2"; H="$(cd "$(dirname "$0")" && pwd)"
export ROOT="$F" LOCK="$F/deploy/lock" SYSTEMCTL=true HEALTH_CMD="$H/hz.sh" LOG_CMD=true VPY=python3 APY=python3 NAP=0 TMPW="$F/tmp" LIVE_DB="$F/finance/finance.db"
mkdir -p "$F/tmp"; ok=0; n=0
t() { n=$((n+1)); if eval "$2"; then ok=$((ok+1)); echo "PASS $1"; else echo "FAIL $1"; fi; }
pin() { md5sum "$F/finance/purchase_statement.py" | cut -c1-8; }
FROM="$(pin)"
o=$(DRY=1 bash "$K/install_S1009_STATEMENT_FROM_FIRST.sh" 2>&1); t "dry: walk + control green, nothing written" "echo \"\$o\" | grep -q 'DRY RUN: every gate' && [ \"\$(pin)\" = \"$FROM\" ]"
echo "$o" | grep -E "^\[3/6\]|^!!" | head -3
o=$(REHEARSE_RED_AT=4 bash "$K/install_S1009_STATEMENT_FROM_FIRST.sh" 2>&1); t "red at [4/6]: put back" "echo \"\$o\" | grep -q 'RED after placing' && [ \"\$(pin)\" = \"$FROM\" ] && [ ! -d $F/deploy/lock ]"
o=$(REHEARSE_RED_AT=5 bash "$K/install_S1009_STATEMENT_FROM_FIRST.sh" 2>&1); t "red at [5/6]: put back" "echo \"\$o\" | grep -q 'RED after placing' && [ \"\$(pin)\" = \"$FROM\" ]"
o=$(bash "$K/install_S1009_STATEMENT_FROM_FIRST.sh" 2>&1); t "install: INSTALLED, the TO pin" "echo \"\$o\" | grep -q 'S1009_STATEMENT_FROM_FIRST INSTALLED' && md5sum -c <(sed 's#  finance/#  $F/finance/#' $K/TO_PINS.md5) >/dev/null"
echo "$o" | grep -E "^\[[3-5]/6\]|^!!" | head -4
o=$(bash "$K/install_S1009_STATEMENT_FROM_FIRST.sh" 2>&1); t "again: ALREADY INSTALLED" "echo \"\$o\" | grep -q 'ALREADY INSTALLED'"
o=$(bash "$K/undo_s1009.sh" 2>&1); t "undo: the FROM pin back" "echo \"\$o\" | grep -q 'UNDONE' && [ \"\$(pin)\" = \"$FROM\" ]"
cp $F/finance/purchase_statement.py $F/ps.keep; echo "# changed" >> $F/finance/purchase_statement.py
o=$(bash "$K/install_S1009_STATEMENT_FROM_FIRST.sh" 2>&1); t "wrong FROM: refused, nothing placed" "echo \"\$o\" | grep -q 'changed after this kit was built' && [ ! -d $F/deploy/lock ]"
cp $F/ps.keep $F/finance/purchase_statement.py
echo "rehearsal $ok/$n"

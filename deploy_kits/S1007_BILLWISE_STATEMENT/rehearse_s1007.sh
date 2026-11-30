#!/bin/bash
# rehearse_s1007.sh -- the installer on a made-up root: dry . red@4 . red@5 . install . again . undo . wrong FROM
set -u
F="$1"; K="$2"; H="$(cd "$(dirname "$0")" && pwd)"
export ROOT="$F" LOCK="$F/deploy/lock" SYSTEMCTL=true HEALTH_CMD="$H/hz.sh" LOG_CMD=true VPY=python3 APY=python3 NAP=0 TMPW="$F/tmp" LIVE_DB="$F/finance/finance.db"
mkdir -p "$F/tmp"; ok=0; n=0
t() { n=$((n+1)); if eval "$2"; then ok=$((ok+1)); echo "PASS $1"; else echo "FAIL $1"; fi; }
pins() { for f in porders purchase_app scan_register amir_day; do md5sum "$F/finance/$f.py" | cut -c1-8; done | tr '\n' ' '; }
FROM="$(pins)"
o=$(DRY=1 bash "$K/install_S1007_BILLWISE_STATEMENT.sh" 2>&1); t "dry: walk + control green, nothing written" "echo \"\$o\" | grep -q 'DRY RUN: every gate' && [ \"\$(pins)\" = \"$FROM\" ] && [ ! -e $F/finance/purchase_statement.py ]"
echo "$o" | grep -E "^\[3/6\]|^!!" | head -3
o=$(REHEARSE_RED_AT=4 bash "$K/install_S1007_BILLWISE_STATEMENT.sh" 2>&1); t "red at [4/6]: everything put back" "echo \"\$o\" | grep -q 'RED after placing' && [ \"\$(pins)\" = \"$FROM\" ] && [ ! -e $F/finance/purchase_statement.py ] && [ ! -d $F/deploy/lock ]"
o=$(REHEARSE_RED_AT=5 bash "$K/install_S1007_BILLWISE_STATEMENT.sh" 2>&1); t "red at [5/6]: everything put back" "echo \"\$o\" | grep -q 'RED after placing' && [ \"\$(pins)\" = \"$FROM\" ] && [ ! -e $F/finance/purchase_statement.py ]"
rm -f $F/finance/purchase_statement.py.removed_S1007_*
o=$(bash "$K/install_S1007_BILLWISE_STATEMENT.sh" 2>&1); t "install: INSTALLED, the TO pins" "echo \"\$o\" | grep -q 'S1007_BILLWISE_STATEMENT INSTALLED' && md5sum -c <(sed 's#  finance/#  $F/finance/#' $K/TO_PINS.md5) >/dev/null"
echo "$o" | grep -E "^\[[3-5]/6\]|^!!" | head -4
o=$(bash "$K/install_S1007_BILLWISE_STATEMENT.sh" 2>&1); t "again: ALREADY INSTALLED" "echo \"\$o\" | grep -q 'ALREADY INSTALLED'"
o=$(bash "$K/undo_s1007.sh" 2>&1); t "undo: the FROM pins back" "echo \"\$o\" | grep -q 'UNDONE' && [ \"\$(pins)\" = \"$FROM\" ] && [ ! -e $F/finance/purchase_statement.py ]"
cp $F/finance/porders.py $F/porders.keep; echo "# changed" >> $F/finance/porders.py
o=$(bash "$K/install_S1007_BILLWISE_STATEMENT.sh" 2>&1); t "wrong FROM: refused, nothing placed" "echo \"\$o\" | grep -q 'changed after this kit was built' && [ ! -e $F/finance/purchase_statement.py ] && [ ! -d $F/deploy/lock ]"
cp $F/porders.keep $F/finance/porders.py
echo "rehearsal $ok/$n"

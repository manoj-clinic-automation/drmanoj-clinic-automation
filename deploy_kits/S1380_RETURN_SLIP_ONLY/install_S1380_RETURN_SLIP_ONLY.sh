#!/bin/bash
# =============================================================================
#  install_S1380_RETURN_SLIP_ONLY.sh · kit S1380 (15-Dec-2026, Sanjeevni session 714) · his 18:25 "ok" to B.
#   The Vaapsi Desk is the return slip only: the questions list is off the page and his rule stands on top (no money back without a printed slip).
#   finance/returns_desk.html 4d6f2161 -> 6058a46f. One file, read at every opening: NO restart. Nothing deleted; the old questions are kept.
#   The two staff duties behind the list are retired in claude_code_briefs/DUTY_MAP.json v36, which comes with the git pull.
#  One line:
#    cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1380_RETURN_SLIP_ONLY/install_S1380_RETURN_SLIP_ONLY.sh
#  (DRY=1 before bash: the gates and the walk on a copy; nothing written.)
#  Undo: bash /root/deploy/repo/deploy_kits/S1380_RETURN_SLIP_ONLY/undo_s1380.sh
# =============================================================================
set -u
KIT="S1380_RETURN_SLIP_ONLY"; F="returns_desk.html"; FROM=4d6f2161; TO=6058a46f; FROM_PY=93fd7556
KDIR="$(cd "$(dirname "$0")" && pwd)"; ROOT="${ROOT:-/root}"; APY="${APY:-/usr/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
L="$ROOT/finance/$F"; SCR="$(mktemp -d /tmp/s1380_XXXXXX)"; chmod 700 "$SCR"; TOOK=0
m8() { md5sum "$1" 2>/dev/null | cut -c1-8; }
fin() { [ "$TOOK" = 1 ] && { rm -f "$LOCK/owner"; rmdir "$LOCK" 2>/dev/null; }; rm -f "$ROOT/finance/.$F.s1380"; rm -rf "${SCR:?}"; }
trap fin EXIT
stop() { echo "!! $1"; exit 1; }
copydb() { "$APY" -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$1" "$2" >/dev/null 2>&1; [ -s "$2" ]; }
walk() { (cd /tmp && PYTHONPATH="$ROOT/shared:$ROOT/marg_ingest" TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 400 "$APY" -W ignore -B "$KDIR/walk_s1380.py" "$1" "$SCR/w.db" "$SCR/spine.db" 2>&1); }
cd "$KDIR" && md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "[1/4] the kit is not whole - nothing installed"
[ "$(m8 to/$F)" = "$TO" ] || stop "[1/4] the kit's page is not at its pin - nothing installed"
[ "$(m8 "$L")" = "$TO" ] && { echo "$KIT: ALREADY INSTALLED"; exit 0; }
[ "$(m8 "$L")" = "$FROM" ] || stop "[1/4] $F is $(m8 "$L"), not $FROM - changed after this kit was built. Nothing installed. Tell Claude."
[ "$(m8 "$ROOT/finance/returns_desk.py")" = "$FROM_PY" ] || stop "[1/4] returns_desk.py is not the one this page was walked with. Nothing installed. Tell Claude."
if [ "${DRY:-0}" != 1 ]; then mkdir "$LOCK" 2>/dev/null || stop "[1/4] another build holds the lock ($(cat "$LOCK/owner" 2>/dev/null)) - nothing installed. Run it again in five minutes."; TOOK=1; echo "$KIT" > "$LOCK/owner"; fi
echo "[1/4] the kit is whole; the live page is the one it was built on"
copydb "$ROOT/finance/finance.db" "$SCR/w.db" && copydb "$ROOT/finance/spine/spine.db" "$SCR/spine.db" || stop "[2/4] no copy of the databases - nothing installed"
mkdir "$SCR/old"; \cp -p "$ROOT"/finance/*.py "$ROOT"/finance/*.json "$ROOT"/finance/*.html "$SCR/old/" 2>/dev/null; \cp -rp "$SCR/old" "$SCR/new"; \cp -p "to/$F" "$SCR/new/"
WN=$(walk "$SCR/new"); WO=$(walk "$SCR/old")
echo "$WN" | grep -q "^WALK 12/12" || { echo "$WN" | grep -E "^RED|Error" | head -5 | cut -c1-200; stop "[2/4] the walk on the new page is red - nothing installed. Send a photo of this screen to Claude."; }
[ "$(echo "$WO" | grep -c '^RED')" -ge 2 ] || stop "[2/4] the control: the old page should fail the walk and did not - nothing installed"
echo "[2/4] the walk on a copy: new 12/12 (a whole slip made, settled, cancelled); the old page $(echo "$WO" | grep -c '^RED') red (the control)"
[ "${DRY:-0}" = 1 ] && { echo "-- DRY RUN: NOTHING written"; exit 0; }
\cp -p "$L" "$L.bak_S1380_$FROM" && [ "$(m8 "$L.bak_S1380_$FROM")" = "$FROM" ] || stop "[3/4] no backup - nothing installed"
S="$ROOT/finance/.$F.s1380"; cat "to/$F" > "$S" && chmod --reference="$L" "$S" && chown --reference="$L" "$S" && [ "$(m8 "$S")" = "$TO" ] || stop "[3/4] could not stage the page - nothing installed"
mv -f "$S" "$L"
[ "${REHEARSE_RED_AT:-}" = 3 ] && echo x >> "$L"
[ "$(m8 "$L")" = "$TO" ] || { \cp -p "$L.bak_S1380_$FROM" "$L"; stop "[3/4] the page did not read back right - put back ($(m8 "$L")). Send a photo of this screen to Claude."; }
echo "[3/4] the page placed and read back (backup .bak_S1380_$FROM); no restart needed"
V=$("$APY" -c "import json;d=json.load(open('$KDIR/../../claude_code_briefs/DUTY_MAP.json'));print(d['version'],sum(1 for x in d['duties'] if x['id'] in('darpan.desk_shelf_counts','darpan.desk_identity') and x['due_sql'].startswith('SELECT 0')))" 2>/dev/null)
echo "[4/4] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST') . duty map v${V:-not read} . Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1380.sh"

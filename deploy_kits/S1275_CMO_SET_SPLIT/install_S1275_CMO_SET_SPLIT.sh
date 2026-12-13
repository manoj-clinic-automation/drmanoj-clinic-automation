#!/bin/bash
# =============================================================================
#  install_S1275_CMO_SET_SPLIT.sh · kit S1275 (13-Dec-2026, Scan App session 689) · his word 18:03 IST. DATA ONLY, no code, no restart:
#   the two CMO 'Papers submitted in 2025' sets one paper per line; the typed draft affidavits and NK's 2 KB HFR stub taken off their
#   lines (the signed copies / the real HFR go on through the page). The database is backed up first.
#  One line:
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1275kit && \cp -rp /root/deploy/repo/deploy_kits/S1275_CMO_SET_SPLIT /tmp/s1275kit && bash /tmp/s1275kit/install_S1275_CMO_SET_SPLIT.sh
#  (DRY=1 before bash: every gate, the walks, the control and the run on a copy; NOTHING written.)
# =============================================================================
set -u
KIT="S1275_CMO_SET_SPLIT"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
ADB="${ADB:-$ROOT/assetapp/assets.db}"
READS=("assetapp/licences.py 4616e064" "assetapp/renewals_one.py a5bc512f")
WALK_N="${WALK_N:-13}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1275_inst_$STAMP"; TOOK_LOCK=0
p8() { md5sum "$1" 2>/dev/null | awk '{print $1}' | cut -c1-8; }
say() { echo "$@"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
trap 'release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null' EXIT
trap 'say "!! interrupted - if [3/4] had begun, run the line again: it finishes or says ALREADY INSTALLED"; release_lock; exit 1' HUP INT TERM
stop() { say "$1"; release_lock; exit 1; }
apy() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 600 "$APY" -u -W ignore -B "$@" 2>&1); }
cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/4] SUMS.md5 gate failed - kit corrupt, nothing done"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/4] KIT_ID.txt names another kit - nothing done"; exit 1; }
[ -f "$ADB" ] || { say "!! [1/4] the asset database $ADB is not there - nothing done"; exit 1; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing done"; exit 1; }
C0=$(apy "$KDIR/data_s1275.py" --db "$ADB" --check | tail -1)
if [ "$C0" = "CHECK OK" ]; then say "$KIT: ALREADY INSTALLED - both sets are one paper per line."; exit 0; fi
if [ "${DRY:-0}" = 1 ]; then say "[1/4] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/4] kit gates green; the build lock taken by $KIT"
else say "!! [1/4] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing done. Run it again in five minutes."; exit 3; fi
for r in "${READS[@]}"; do n="${r% *}"; p="${r#* }"; [ "$(p8 "$ROOT/$n")" = "$p" ] || stop "!! [2/4] $ROOT/$n is $(p8 "$ROOT/$n"), not $p - STOP, nothing done. Tell Claude."; done
W1=$(apy "$KDIR/walk_s1275.py" --live "$ROOT/assetapp" --files "$KDIR" | tail -1)
[ "$W1" = "WALK: $WALK_N green, 0 red" ] || stop "!! [2/4] the walk: $W1 - nothing done"
W2=$(apy "$KDIR/walk_s1275.py" --live "$ROOT/assetapp" --files "$KDIR" | tail -1)
[ "$W2" = "$W1" ] || stop "!! [2/4] the walk a second time: $W2 - nothing done"
mkdir -p "$SCR/empty"
W0=$(apy "$KDIR/walk_s1275.py" --live "$ROOT/assetapp" --files "$SCR/empty" --expect-red | tail -1)
[ "$W0" = "CONTROL: $WALK_N went red as they must" ] || stop "!! [2/4] the control: $W0 - nothing done"
apy -c "
import sqlite3, sys
s = sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True, timeout=30); d = sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close(); print('ok')" "$ADB" "$SCR/copy.db" | grep -qx ok || stop "!! [2/4] could not copy the database for the trial - nothing done"
T1=$(apy "$KDIR/data_s1275.py" --db "$SCR/copy.db"); T1L=$(echo "$T1" | tail -1)
T2=$(apy "$KDIR/data_s1275.py" --db "$SCR/copy.db" | tail -1); T3=$(apy "$KDIR/data_s1275.py" --db "$SCR/copy.db" --check | tail -1)
case "$T1L" in DONE*) ;; *) echo "$T1" | sed 's/^/   /' | tail -8; stop "!! [2/4] on a copy of the live database: $T1L - nothing done";; esac
[ "$T2" = "DONE 0" ] && [ "$T3" = "CHECK OK" ] || stop "!! [2/4] on the copy a second run said '$T2', the check '$T3' - nothing done"
rm -f "$SCR/copy.db"
say "[2/4] the walk: $W1, twice; the control: $W0; on a copy of the live database: ${T1L}, again DONE 0, CHECK OK"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walks, the control and the copy green; NOTHING written"; exit 0; fi
DBB="$ADB.bak_S1275_$STAMP"
apy -c "
import sqlite3, sys
s = sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True, timeout=30); d = sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close(); print('ok')" "$ADB" "$DBB" | grep -qx ok || stop "!! [3/4] could not back up the database - nothing done"
[ "${REHEARSE_RED_AT:-}" = 3 ] && stop "!! [3/4] rehearsal: a forced stop after the backup - nothing changed"
D=$(apy "$KDIR/data_s1275.py" --db "$ADB"); DL=$(echo "$D" | tail -1)
[ "$DL" = "$T1L" ] || { echo "$D" | sed 's/^/   /' | tail -8; stop "!! [3/4] the live run said '$DL', the copy '$T1L' - the change IS written (the database before it: $DBB); send a photo of this screen to Claude"; }
say "[3/4] the database backed up (assets.db.bak_S1275_$STAMP); the change ($(echo "$DL" | sed 's/DONE //') lines):"
echo "$D" | sed '$d'
C1=$(apy "$KDIR/data_s1275.py" --db "$ADB" --check | tail -1)
[ "$C1" = "CHECK OK" ] || stop "!! [4/4] the check after: $C1 - send a photo of this screen to Claude"
say "[4/4] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'): both CMO sets now one paper per line; the drafts and the HFR stub are off."
say "      https://followup.dr-manoj.in/scanapp/licences"
say "      Undo: the database as it was is assets.db.bak_S1275_$STAMP (tell Claude; nothing else changed)."

#!/bin/bash
# =============================================================================
#  install_S1648_STATIONERY_SETS_RIGHT.sh · kit S1648 (26-Dec-2026, Scan App session 784) · S780's review, kit 3 first half: the
#   monthly sets and the stock words right. NEW /root/assetapp/stk_sets.py ; stk_books.py 8c29e785 -> one guarded line that mounts
#   it last. Then the data step on assets.db (once; old days kept in stk_s1648_undo). stationery.py, stk_numbers, stk_give,
#   stk_history, stk_counts stay (S1646's).   (DRY=1: NOTHING written.)
# =============================================================================
set -u
KIT="S1648_STATIONERY_SETS_RIGHT"
FROM_B="8c29e7853732a9770c31e2529b230671"
STAY="stationery.py:daae671171646bfc4585449a2596fcf1 stk_counts.py:c76bb571e82f69703105778d42ab7d7c stk_numbers.py:d4ac9c1c6cf6b0191c3a70e011ad95b9 stk_give.py:777b0e901afca6114edf449d65125989 stk_history.py:2405bf7dd7191802a531f2e6f3ea4ec1"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
ASVC="${ASVC:-assetapp}"; A_PORT="${A_PORT:-8030}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
AD="$ROOT/assetapp"; BF="$AD/stk_books.py"; SSF="$AD/stk_sets.py"; BAK="$BF.bak_S1648_${FROM_B:0:8}"
DBL="${ASSETS_DB_LIVE:-$AD/assets.db}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1648_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; DATA=0
say() { echo "$@"; }
m5() { md5sum "$1" 2>/dev/null | cut -d' ' -f1; }
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/SUMS.md5"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
alog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$ASVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { rm -f "$AD/.stk_books.py.s1648" "$AD/.stk_sets.py.s1648"; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
apy() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 900 "$APY" -u -W ignore -B "$@" 2>&1); }
inapp() { (cd "$AD" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 300 "$APY" -W ignore -B "$@" 2>&1); }
fails() { awk '/^FAILS /{n=$2} END{print (n==""?"x":n)}'; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  if [ "$DATA" = 1 ]; then say "   the data step: $(inapp "$SCR/app/stk_sets.py" --undo "$DBL" | tail -1)"; fi
  [ -f "$BAK" ] && \cp -p "$BAK" "$BF"; [ -f "$SSF" ] && mv -f "$SSF" "$SSF.off_S1648_$STAMP"; "$SYSTEMCTL" restart "$ASVC" || true
  say "   stk_books.py $(m5 "$BF" | cut -c1-8) (expected ${FROM_B:0:8}); stk_sets.py set aside; scan app $(wait200 "$A_PORT" /healthz). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
place() { local src="$1" dst="$2" p="$3" stg; stg="$AD/.$(basename "$dst").s1648"
  { cat "$src" > "$stg" && chmod --reference="$AD/stationery.py" "$stg" 2>/dev/null; chown --reference="$AD/stationery.py" "$stg" 2>/dev/null; [ "$(m5 "$stg")" = "$p" ]; } || restore "staging $(basename "$dst")"
  mv -f "$stg" "$dst" && [ "$(m5 "$dst")" = "$p" ] || restore "the read back of $(basename "$dst")"; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
TO_B=$(pin stk_books.py); TO_S=$(pin stk_sets.py)
[ -n "$TO_B" ] && [ -n "$TO_S" ] || { say "!! [1/6] SUMS.md5 has no pins for the files - nothing installed"; exit 1; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "$(m5 "$BF")" = "$TO_B" ] && [ "$(m5 "$SSF")" = "$TO_S" ]; then say "$KIT: ALREADY INSTALLED (stk_books.py ${TO_B:0:8}, stk_sets.py ${TO_S:0:8})"; exit 0; fi
[ "$(m5 "$BF")" = "$FROM_B" ] || stop "!! [1/6] stk_books.py $(m5 "$BF" | cut -c1-8), expected ${FROM_B:0:8} (S1646's) - changed since. STOP, nothing installed. Tell Claude."
for p in $STAY; do [ "$(m5 "$AD/${p%%:*}")" = "${p##*:}" ] || stop "!! [1/6] ${p%%:*} $(m5 "$AD/${p%%:*}" | cut -c1-8), expected ${p##*:} (first 8) - changed since. STOP, nothing installed. Tell Claude."; done
[ -e "$SSF" ] && stop "!! [1/6] $SSF is already there ($(m5 "$SSF" | cut -c1-8)) and is not this kit's. STOP, nothing installed. Tell Claude."
[ -f "$DBL" ] || stop "!! [1/6] the database $DBL is not there. STOP, nothing installed."
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
mkdir -p "$SCR/to" "$SCR/was" "$SCR/app"
\cp -p "$KDIR/stk_books.py" "$KDIR/stk_sets.py" "$SCR/to/"; \cp -p "$BF" "$SCR/was/"
\cp -p "$AD"/*.py "$SCR/app/" 2>/dev/null; \cp -p "$KDIR/stk_books.py" "$KDIR/stk_sets.py" "$SCR/app/"
for f in "$SCR"/to/*.py "$KDIR"/walk_s16*.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$f" || stop "!! [2/6] $(basename "$f") does not compile - nothing installed"; done
say "[2/6] everything compiles"
WK=$(apy "$KDIR/walk_s1648.py" --live "$AD" --files "$SCR/to"); FK=$(echo "$WK" | fails)
[ "$FK" = 0 ] || { echo "$WK" | grep -E "^FAIL|Traceback|Error" | head -8 | cut -c1-220; stop "!! [3/6] the walk with the new files: $FK red - nothing installed. Send a photo of this screen to Claude."; }
FO=$(apy "$KDIR/walk_s1648.py" --live "$AD" --files "$SCR/was" | fails)
[ "$FO" != x ] && [ "$FO" -ge 1 ] || stop "!! [3/6] the control (the live files) fails ${FO} (at least 1 expected) - nothing installed"
W1=$(apy "$KDIR/walk_s1646.py" --live "$SCR/app" --files "$SCR/app" | fails); W2=$(apy "$KDIR/walk_s1642.py" --live "$SCR/app" --files "$SCR/app" | fails)
[ "$W1" = 0 ] && [ "$W2" = 0 ] || stop "!! [3/6] the earlier walks on the new files: S1646 $W1 red, S1642 $W2 red - nothing installed. Send a photo of this screen to Claude."
say "[3/6] the walk on the real app: $(echo "$WK" | awk '/^FAILS /{print $4}' | tail -1) green with the new files; the live files (the control) ${FO} red; S1646's and S1642's walks green"
"$APY" -W ignore -B -c "import sqlite3, sys; s = sqlite3.connect('file:' + sys.argv[1] + '?mode=ro', uri=True, timeout=30); d = sqlite3.connect(sys.argv[2]); s.backup(d); d.close()" "$DBL" "$SCR/look.db"
LK=$(cd "$SCR/app" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 300 "$APY" -W ignore -B stk_sets.py --look "$SCR/look.db" 2>&1 | tail -1 | cut -c1-600)
DD=$(cd "$SCR/app" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 300 "$APY" -W ignore -B stk_sets.py --data "$SCR/look.db" --dry 2>&1 | tr '\n' ';' | cut -c1-600)
rm -f "$SCR/look.db"
say "[4/6] on a copy of the live database (the live one untouched): ${LK:-?}"
say "      the data step would: ${DD:-?}"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and the walks green; NOTHING written"; exit 0; fi
a0=$(hz "$A_PORT" /healthz); [ "$a0" = 200 ] || stop "!! [5/6] before the install scan app healthz $a0 - nothing installed"
{ \cp -p "$BF" "$BAK" && [ "$(m5 "$BAK")" = "$FROM_B" ]; } || stop "!! [5/6] could not write the backup - nothing placed"
PLACING=1
place "$KDIR/stk_sets.py" "$SSF" "$TO_S"; place "$KDIR/stk_books.py" "$BF" "$TO_B"
EN=$(inapp -c "import stationery, stk_sets as s; print('loads:', s.VERSION)" | tail -1)
[ "$EN" = "loads: S1648" ] || restore "the new files do not load: $EN"
DATA=1; DS=$(inapp "$SSF" --data "$DBL" | tr '\n' ';' | cut -c1-600)
case "$DS" in *Traceback*|*Error*|"") restore "the data step: ${DS:-no answer}";; esac
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red after the data step"
T0=$(date +%s); "$SYSTEMCTL" restart "$ASVC" || restore "the restart of $ASVC"
c2=$(wait200 "$A_PORT" /healthz); [ "$c2" = 200 ] || restore "scan app healthz $c2 after the restart"
o2=$(hz "$A_PORT" /stationery); case "$o2" in 302|401|403) ;; *) restore "/stationery answered $o2 after the restart";; esac
o3=$(hz "$A_PORT" /stationery/sets/void); case "$o3" in 302|401|403|405) ;; *) restore "/stationery/sets/void answered $o3 after the restart";; esac
sleep "${NAP:-3}"; bad=$(alog | awk '/Starting gunicorn/{buf=""} {buf=buf $0 "\n"} END{printf "%s", buf}' | grep -iE "NOT mounted|Traceback|S1648" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
PLACING=0
say "[5/6] stk_sets.py ${TO_S:0:8} (new), stk_books.py ${TO_B:0:8} placed (backup .bak_S1648_${FROM_B:0:8}); $ASVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), healthz $c2, /stationery $o2, the set void $o3, the log clean"
say "[6/6] the data step on the live database: $DS"
say "$KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash $KDIR/undo_s1648.sh"

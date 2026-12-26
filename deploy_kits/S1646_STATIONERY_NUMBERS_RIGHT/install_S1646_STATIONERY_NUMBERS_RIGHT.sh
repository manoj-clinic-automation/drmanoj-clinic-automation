#!/bin/bash
# =============================================================================
#  install_S1646_STATIONERY_NUMBERS_RIGHT.sh · kit S1646 (26-Dec-2026, Scan App session 784) · S780's review, kit 2: the stationery
#   numbers right. NEW /root/assetapp/stk_books.py ; stk_numbers.py 197bdc0a (written once) ; stk_give.py e600fe5b ; stk_history.py
#   946268e2 ; stk_counts.py 55180949 (one guarded line that mounts stk_books last). Then the data step on assets.db (once; its old
#   values kept in stk_s1646_undo). stationery.py daae6711 stays (its functions are re-bound at the mount, the file untouched).
#   Reads the parent's finance.db READ ONLY as stationery already does.   (DRY=1: NOTHING written.)
# =============================================================================
set -u
KIT="S1646_STATIONERY_NUMBERS_RIGHT"
FILES="stk_numbers.py stk_give.py stk_history.py stk_counts.py stk_books.py"
declare -A FROM=( [stk_numbers.py]=197bdc0a46069ce3d0b20b7d3b11ed00 [stk_give.py]=e600fe5b4cb9edc1f7621f7a2982f653 [stk_history.py]=946268e21d60bcf63e72fcf1c73dc8ae [stk_counts.py]=5518094916e6e42e70e6accac15c5b6d )
declare -A TO
SF_PIN="daae671171646bfc4585449a2596fcf1"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
ASVC="${ASVC:-assetapp}"; A_PORT="${A_PORT:-8030}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
AD="$ROOT/assetapp"; SF="$AD/stationery.py"; BF="$AD/stk_books.py"
DBL="${ASSETS_DB_LIVE:-$AD/assets.db}"; FDB="${FINANCE_DB_LIVE:-$ROOT/finance/finance.db}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1646_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; DATA=0
say() { echo "$@"; }
m5() { md5sum "$1" 2>/dev/null | cut -d' ' -f1; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
alog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$ASVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { for f in $FILES; do rm -f "$AD/.$f.s1646"; done; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
apy() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 900 "$APY" -u -W ignore -B "$@" 2>&1); }
inapp() { (cd "$AD" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 300 "$APY" -W ignore -B "$@" 2>&1); }
fails() { awk '/^FAILS /{n=$2} END{print (n==""?"x":n)}'; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  if [ "$DATA" = 1 ]; then say "   the data step: $(inapp "$SCR/to/stk_books.py" --undo "$DBL" | tail -1)"; fi
  for f in stk_numbers.py stk_give.py stk_history.py stk_counts.py; do [ -f "$AD/$f.bak_S1646_${FROM[$f]:0:8}" ] && \cp -p "$AD/$f.bak_S1646_${FROM[$f]:0:8}" "$AD/$f"; done
  [ -f "$BF" ] && mv -f "$BF" "$BF.off_S1646_$STAMP"; "$SYSTEMCTL" restart "$ASVC" || true
  say "   stk_numbers $(m5 "$AD/stk_numbers.py" | cut -c1-8) . stk_give $(m5 "$AD/stk_give.py" | cut -c1-8) . stk_history $(m5 "$AD/stk_history.py" | cut -c1-8) . stk_counts $(m5 "$AD/stk_counts.py" | cut -c1-8) (expected 197bdc0a . e600fe5b . 946268e2 . 55180949); stk_books.py set aside; scan app $(wait200 "$A_PORT" /healthz). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
place() { local src="$1" dst="$2" pin="$3" stg; stg="$AD/.$(basename "$dst").s1646"
  { cat "$src" > "$stg" && chmod --reference="$SF" "$stg" 2>/dev/null; chown --reference="$SF" "$stg" 2>/dev/null; [ "$(m5 "$stg")" = "$pin" ]; } || restore "staging $(basename "$dst")"
  mv -f "$stg" "$dst" && [ "$(m5 "$dst")" = "$pin" ] || restore "the read back of $(basename "$dst")"; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
while read -r h f; do TO[$f]="$h"; done < <(grep -E ' (stk_numbers|stk_give|stk_history|stk_counts|stk_books)\.py$' SUMS.md5)
for f in $FILES; do [ -n "${TO[$f]:-}" ] || { say "!! [1/6] SUMS.md5 has no pin for $f - nothing installed"; exit 1; }; done
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
same=1; for f in $FILES; do [ "$(m5 "$AD/$f")" = "${TO[$f]}" ] || same=0; done
if [ "$same" = 1 ]; then say "$KIT: ALREADY INSTALLED (stk_books.py ${TO[stk_books.py]:0:8}, stk_numbers.py ${TO[stk_numbers.py]:0:8})"; exit 0; fi
for f in stk_numbers.py stk_give.py stk_history.py stk_counts.py; do
  L=$(m5 "$AD/$f"); case "$L" in ${FROM[$f]}*) ;; *) stop "!! [1/6] $f ${L:0:8}, expected ${FROM[$f]:0:8} - changed since. STOP, nothing installed. Tell Claude.";; esac; done
[ "$(m5 "$SF")" = "$SF_PIN" ] || stop "!! [1/6] stationery.py $(m5 "$SF" | cut -c1-8), expected ${SF_PIN:0:8} (S1642's). STOP, nothing installed. Tell Claude."
[ -e "$BF" ] && stop "!! [1/6] $BF is already there ($(m5 "$BF" | cut -c1-8)) and is not this kit's. STOP, nothing installed. Tell Claude."
[ -f "$DBL" ] || stop "!! [1/6] the database $DBL is not there. STOP, nothing installed."
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
mkdir -p "$SCR/to" "$SCR/was" "$SCR/app"
for f in $FILES; do \cp -p "$KDIR/$f" "$SCR/to/"; done
for f in stk_numbers.py stk_give.py stk_history.py stk_counts.py; do \cp -p "$AD/$f" "$SCR/was/"; done
\cp -p "$AD"/*.py "$SCR/app/" 2>/dev/null; for f in $FILES; do \cp -p "$KDIR/$f" "$SCR/app/"; done
for f in "$SCR"/to/*.py "$KDIR/walk_s1646.py" "$KDIR/walk_s1642.py"; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$f" || stop "!! [2/6] $(basename "$f") does not compile - nothing installed"; done
say "[2/6] everything compiles"
WK=$(apy "$KDIR/walk_s1646.py" --live "$AD" --files "$SCR/to"); FK=$(echo "$WK" | fails)
[ "$FK" = 0 ] || { echo "$WK" | grep -E "^FAIL|Traceback|Error" | head -8 | cut -c1-220; stop "!! [3/6] the walk with the new files: $FK red - nothing installed. Send a photo of this screen to Claude."; }
FO=$(apy "$KDIR/walk_s1646.py" --live "$AD" --files "$SCR/was" | fails)
[ "$FO" != x ] && [ "$FO" -ge 1 ] || stop "!! [3/6] the control (the live files) fails ${FO} (at least 1 expected) - nothing installed"
W2=$(apy "$KDIR/walk_s1642.py" --live "$SCR/app" --files "$SCR/app" | fails)
[ "$W2" = 0 ] || stop "!! [3/6] S1642's walk on the new files: $W2 red - nothing installed. Send a photo of this screen to Claude."
say "[3/6] the walk on the real app: $(echo "$WK" | awk '/^FAILS /{print $4}' | tail -1) green with the new files; the live files (the control) ${FO} red; S1642's walk green"
"$APY" -W ignore -B -c "import sqlite3, sys; s = sqlite3.connect('file:' + sys.argv[1] + '?mode=ro', uri=True, timeout=30); d = sqlite3.connect(sys.argv[2]); s.backup(d); d.close()" "$DBL" "$SCR/look.db"
DD=$(cd "$SCR/app" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 300 "$APY" -W ignore -B stk_books.py --data "$SCR/look.db" --dry 2>&1 | tr '\n' ';' | cut -c1-600)
LK=$(cd "$SCR/app" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 300 "$APY" -W ignore -B stk_books.py --look "$SCR/look.db" "$FDB" 2>&1 | tail -1 | cut -c1-900)
rm -f "$SCR/look.db"
say "[4/6] on a copy of the live database (the live one untouched) -- the data step would: ${DD:-?}"
say "      the numbered rows on his page (old -> new): ${LK:-?}"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and the walks green; NOTHING written"; exit 0; fi
a0=$(hz "$A_PORT" /healthz); [ "$a0" = 200 ] || stop "!! [5/6] before the install scan app healthz $a0 - nothing installed"
for f in stk_numbers.py stk_give.py stk_history.py stk_counts.py; do
  B="$AD/$f.bak_S1646_${FROM[$f]:0:8}"; { \cp -p "$AD/$f" "$B" && [ "$(m5 "$B")" = "$(m5 "$AD/$f")" ]; } || stop "!! [5/6] could not write the backup of $f - nothing placed"; done
PLACING=1
place "$KDIR/stk_books.py" "$BF" "${TO[stk_books.py]}"
for f in stk_numbers.py stk_give.py stk_history.py stk_counts.py; do place "$KDIR/$f" "$AD/$f" "${TO[$f]}"; done
EN=$(inapp -c "import stationery, stk_books as b; print('loads:', b.VERSION)" | tail -1)
[ "$EN" = "loads: S1646" ] || restore "the new files do not load: $EN"
DATA=1; DS=$(inapp "$BF" --data "$DBL" | tr '\n' ';' | cut -c1-600)
case "$DS" in *Traceback*|*Error*|"") restore "the data step: ${DS:-no answer}";; esac
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red after the data step"
T0=$(date +%s); "$SYSTEMCTL" restart "$ASVC" || restore "the restart of $ASVC"
c2=$(wait200 "$A_PORT" /healthz); [ "$c2" = 200 ] || restore "scan app healthz $c2 after the restart"
o2=$(hz "$A_PORT" /stationery); case "$o2" in 302|401|403) ;; *) restore "/stationery answered $o2 after the restart";; esac
o3=$(hz "$A_PORT" /stationery/numbers/undo); case "$o3" in 302|401|403|405) ;; *) restore "/stationery/numbers/undo answered $o3 after the restart";; esac
sleep "${NAP:-3}"; bad=$(alog | awk '/Starting gunicorn/{buf=""} {buf=buf $0 "\n"} END{printf "%s", buf}' | grep -iE "NOT mounted|Traceback|S1646" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
PLACING=0
say "[5/6] stk_books.py ${TO[stk_books.py]:0:8} (new), stk_numbers ${TO[stk_numbers.py]:0:8} . stk_give ${TO[stk_give.py]:0:8} . stk_history ${TO[stk_history.py]:0:8} . stk_counts ${TO[stk_counts.py]:0:8} placed (backups .bak_S1646_*); $ASVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), healthz $c2, /stationery $o2, the undo door $o3, the log clean"
say "[6/6] the data step on the live database: $DS"
say "$KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash $KDIR/undo_s1646.sh"

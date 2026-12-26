#!/bin/bash
# =============================================================================
#  install_S1642_STATIONERY_COUNTS_RIGHT.sh · kit S1642 (26-Dec-2026, Scan App session 782) · S780's review, kit 1: the stationery
#   stock counts right. NEW /root/assetapp/stk_counts.py TO_C ; /root/assetapp/stationery.py 7cc31178 -> TO_S (one guarded block that
#   mounts it last). Then the data step on assets.db (once; its old values kept in stk_s1642_undo). stk_numbers.py 197bdc0a and
#   staff_jobs.py 62747d09 stay (their functions are re-bound at the mount, the files untouched).   (DRY=1: NOTHING written.)
# =============================================================================
set -u
KIT="S1642_STATIONERY_COUNTS_RIGHT"
FROM_S="7cc31178ae83075304356202f89def15"; TO_S="daae671171646bfc4585449a2596fcf1"; TO_C="5518094916e6e42e70e6accac15c5b6d"
SN_PIN="197bdc0a46069ce3d0b20b7d3b11ed00"; SJ_PIN="62747d09782d54b67a7a6f493de3d75a"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
ASVC="${ASVC:-assetapp}"; A_PORT="${A_PORT:-8030}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
AD="$ROOT/assetapp"; SF="$AD/stationery.py"; CF="$AD/stk_counts.py"; SN="$AD/stk_numbers.py"; SJ="$AD/staff_jobs.py"
DBL="${ASSETS_DB_LIVE:-$AD/assets.db}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1642_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; DATA=0
BS="$SF.bak_S1642_${FROM_S:0:8}"
say() { echo "$@"; }
m5() { md5sum "$1" 2>/dev/null | cut -d' ' -f1; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
alog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$ASVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { rm -f "$AD/.stationery.py.s1642" "$AD/.stk_counts.py.s1642"; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
apy() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 900 "$APY" -u -W ignore -B "$@" 2>&1); }
inapp() { (cd "$AD" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 300 "$APY" -W ignore -B "$@" 2>&1); }
walk() { apy "$KDIR/walk_s1642.py" --live "$AD" --files "$1"; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  if [ "$DATA" = 1 ]; then say "   the data step: $(inapp "$SCR/to/stk_counts.py" --undo "$DBL" | tail -1)"; fi
  [ -f "$BS" ] && \cp -p "$BS" "$SF"; [ -f "$CF" ] && mv -f "$CF" "$CF.off_S1642_$STAMP"; "$SYSTEMCTL" restart "$ASVC" || true
  say "   stationery.py $(m5 "$SF" | cut -c1-8) (expected ${FROM_S:0:8}); stk_counts.py set aside; scan app $(wait200 "$A_PORT" /healthz). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
place() { local src="$1" dst="$2" pin="$3" ref="$4" stg; stg="$AD/.$(basename "$dst").s1642"
  { cat "$src" > "$stg" && chmod --reference="$ref" "$stg" 2>/dev/null; chown --reference="$ref" "$stg" 2>/dev/null; [ "$(m5 "$stg")" = "$pin" ]; } || restore "staging $(basename "$dst")"
  mv -f "$stg" "$dst" && [ "$(m5 "$dst")" = "$pin" ] || restore "the read back of $(basename "$dst")"; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
[ "$(m5 "$KDIR/stationery.py")" = "$TO_S" ] && [ "$(m5 "$KDIR/stk_counts.py")" = "$TO_C" ] || { say "!! [1/6] the kit's files are not at their pins - nothing installed"; exit 1; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
LS=$(m5 "$SF"); LC=$(m5 "$CF")
if [ "$LS" = "$TO_S" ] && [ "$LC" = "$TO_C" ]; then say "$KIT: ALREADY INSTALLED (stationery.py ${TO_S:0:8}, stk_counts.py ${TO_C:0:8})"; exit 0; fi
[ "$LS" = "$FROM_S" ] || stop "!! [1/6] stationery.py ${LS:0:8}, expected ${FROM_S:0:8} (S1625's) - changed since. STOP, nothing installed. Tell Claude."
[ -e "$CF" ] && stop "!! [1/6] $CF is already there (${LC:0:8}) and is not this kit's. STOP, nothing installed. Tell Claude."
[ "$(m5 "$SN")" = "$SN_PIN" ] && [ "$(m5 "$SJ")" = "$SJ_PIN" ] || stop "!! [1/6] stk_numbers.py $(m5 "$SN" | cut -c1-8) / staff_jobs.py $(m5 "$SJ" | cut -c1-8), expected ${SN_PIN:0:8} / ${SJ_PIN:0:8}. STOP, nothing installed. Tell Claude."
[ -f "$DBL" ] || stop "!! [1/6] the database $DBL is not there. STOP, nothing installed."
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
mkdir -p "$SCR/to" "$SCR/was"
\cp -p "$KDIR/stationery.py" "$KDIR/stk_counts.py" "$SCR/to/"; \cp -p "$SF" "$SCR/was/"
for f in "$SCR/to/stationery.py" "$SCR/to/stk_counts.py" "$KDIR/walk_s1642.py"; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$f" || stop "!! [2/6] $(basename "$f") does not compile - nothing installed"; done
say "[2/6] everything compiles"
WK=$(walk "$SCR/to"); FK=$(echo "$WK" | awk '/^FAILS /{print $2}' | tail -1)
[ "${FK:-x}" = 0 ] || { echo "$WK" | grep -E "^FAIL|Traceback|Error" | head -8 | cut -c1-220; stop "!! [3/6] the walk with the new files: ${FK:-?} red - nothing installed. Send a photo of this screen to Claude."; }
FO=$(walk "$SCR/was" | awk '/^FAILS /{print $2}' | tail -1)
[ "${FO:-0}" -ge 1 ] || stop "!! [3/6] the control (the live files) fails ${FO:-?} (at least 1 expected) - nothing installed"
say "[3/6] the walk on the real app: $(echo "$WK" | awk '/^FAILS /{print $4}' | tail -1) green with the new files; the live files (the control) ${FO} red"
"$APY" -W ignore -B -c "import sqlite3, sys; s = sqlite3.connect('file:' + sys.argv[1] + '?mode=ro', uri=True, timeout=30); d = sqlite3.connect(sys.argv[2]); s.backup(d); d.close()" "$DBL" "$SCR/look.db" && (cd "$SCR/to" && \cp -p "$AD"/*.py . 2>/dev/null; \cp -p "$KDIR/stationery.py" "$KDIR/stk_counts.py" .)
\cp -p "$SCR/look.db" "$SCR/look2.db"
DD=$(cd "$SCR/to" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 300 "$APY" -W ignore -B stk_counts.py --data "$SCR/look2.db" 2>&1 | tr '\n' ';' | cut -c1-900)
LK=$(cd "$SCR/to" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 300 "$APY" -W ignore -B stk_counts.py --look "$SCR/look.db" --after "$SCR/look2.db" 2>&1 | tail -1)
rm -f "$SCR/look.db" "$SCR/look2.db"
say "[4/6] on a copy of the live database (the live one untouched) -- the data step would: ${DD:-?}"
say "      the stock that changes on his pages: ${LK:-?}"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and the walks green; NOTHING written"; exit 0; fi
a0=$(hz "$A_PORT" /healthz); [ "$a0" = 200 ] || stop "!! [5/6] before the install scan app healthz $a0 - nothing installed"
{ \cp -p "$SF" "$BS" && [ "$(m5 "$BS")" = "$FROM_S" ]; } || stop "!! [5/6] could not write the backup - nothing placed"
PLACING=1
place "$KDIR/stk_counts.py" "$CF" "$TO_C" "$SF"; place "$KDIR/stationery.py" "$SF" "$TO_S" "$BS"
EN=$(inapp -c "import stationery, stk_counts as c; print('loads:', c.VERSION)" | tail -1)
[ "$EN" = "loads: S1642" ] || restore "the new files do not load: $EN"
DATA=1; DS=$(inapp "$CF" --data "$DBL" | tr '\n' ';' | cut -c1-900)
case "$DS" in *Traceback*|*Error*|"") restore "the data step: ${DS:-no answer}";; esac
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red after the data step"
T0=$(date +%s); "$SYSTEMCTL" restart "$ASVC" || restore "the restart of $ASVC"
c2=$(wait200 "$A_PORT" /healthz); [ "$c2" = 200 ] || restore "scan app healthz $c2 after the restart"
o2=$(hz "$A_PORT" /stationery); case "$o2" in 302|401|403) ;; *) restore "/stationery answered $o2 after the restart";; esac
o3=$(hz "$A_PORT" /stationery/sort/save); case "$o3" in 302|401|403|405) ;; *) restore "/stationery/sort/save answered $o3 after the restart";; esac
sleep "${NAP:-3}"; bad=$(alog | awk '/Starting gunicorn/{buf=""} {buf=buf $0 "\n"} END{printf "%s", buf}' | grep -iE "NOT mounted|Traceback|S1642" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
PLACING=0
say "[5/6] stk_counts.py ${TO_C:0:8} (new), stationery.py ${TO_S:0:8} placed (backup .bak_S1642_${FROM_S:0:8}); $ASVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), healthz $c2, /stationery $o2, the sort save $o3, the log clean"
say "[6/6] the data step on the live database: $DS"
say "$KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash $KDIR/undo_s1642.sh"

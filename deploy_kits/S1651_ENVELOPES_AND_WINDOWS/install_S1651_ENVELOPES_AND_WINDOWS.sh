#!/bin/bash
# =============================================================================
#  install_S1651_ENVELOPES_AND_WINDOWS.sh · kit S1651 (26-Dec-2026, Scan App session 786) · S780's review C9 / C11 / C12:
#   the X-ray envelopes counted right (each study's newest film size, a study with no size counted small, Free X-rays, the count
#   day cut at the count's own moment), one 30-day window on every reader, the envelope history's 'In stock now' = the page's.
#   NEW /root/assetapp/stk_env.py (mounted from stk_sets.py, one guarded block) ; counted edits in stationery.py (3),
#   stk_sets.py (2), stk_give.py, stk_history.py, stk_numbers.py (1 each). No data step.   (DRY=1: NOTHING written.)
# =============================================================================
set -u
KIT="S1651_ENVELOPES_AND_WINDOWS"
FROM="stationery.py:4b37e1c059fbf85c2a68e54d8a1eb805 stk_sets.py:2cdd8ffcb3ff550d65a3376e05bf81a3 stk_give.py:777b0e901afca6114edf449d65125989 stk_history.py:2405bf7dd7191802a531f2e6f3ea4ec1 stk_numbers.py:d4ac9c1c6cf6b0191c3a70e011ad95b9"
NEWF="stk_env.py"
STAY="stk_books.py:f1d01d351a07dd70aa13b5fb011fe818 stk_counts.py:06072f943beb45e4abb140db06c77920"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
ASVC="${ASVC:-assetapp}"; A_PORT="${A_PORT:-8030}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
AD="$ROOT/assetapp"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1651_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
say() { echo "$@"; }
m5() { md5sum "$1" 2>/dev/null | cut -d' ' -f1; }
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/SUMS.md5"; }
bak() { local f="$1" h="$2"; echo "$AD/$f.bak_S1651_${h:0:8}"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
alog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$ASVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { rm -f "$AD"/.*.py.s1651; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
apy() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 900 "$APY" -u -W ignore -B "$@" 2>&1); }
inapp() { (cd "$AD" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 300 "$APY" -W ignore -B "$@" 2>&1); }
fails() { awk '/^FAILS /{n=$2} END{print (n==""?"x":n)}'; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  for p in $FROM; do f=${p%%:*}; b=$(bak "$f" "${p##*:}"); [ -f "$b" ] && \cp -p "$b" "$AD/$f"; done
  [ -f "$AD/$NEWF" ] && mv -f "$AD/$NEWF" "$AD/$NEWF.red_S1651_$STAMP"
  find "$AD" -maxdepth 2 \( -name "stationery*.pyc" -o -name "stk_*.pyc" \) -delete 2>/dev/null
  "$SYSTEMCTL" restart "$ASVC" || true
  say "   back: $(for p in $FROM; do printf '%s %s . ' "${p%%:*}" "$(m5 "$AD/${p%%:*}" | cut -c1-8)"; done)stk_env.py moved aside; scan app $(wait200 "$A_PORT" /healthz). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
place() { local src="$1" dst="$2" p="$3" ref="$4" stg; stg="$AD/.$(basename "$dst").s1651"
  { cat "$src" > "$stg" && chmod --reference="$ref" "$stg" 2>/dev/null; chown --reference="$ref" "$stg" 2>/dev/null; [ "$(m5 "$stg")" = "$p" ]; } || restore "staging $(basename "$dst")"
  mv -f "$stg" "$dst" && [ "$(m5 "$dst")" = "$p" ] || restore "the read back of $(basename "$dst")"; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
for p in $FROM; do [ -n "$(pin "${p%%:*}")" ] || { say "!! [1/6] SUMS.md5 has no pin for ${p%%:*} - nothing installed"; exit 1; }; done
[ -n "$(pin "$NEWF")" ] || { say "!! [1/6] SUMS.md5 has no pin for $NEWF - nothing installed"; exit 1; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
done_all=1; for p in $FROM; do [ "$(m5 "$AD/${p%%:*}")" = "$(pin "${p%%:*}")" ] || done_all=0; done; [ "$(m5 "$AD/$NEWF")" = "$(pin "$NEWF")" ] || done_all=0
if [ "$done_all" = 1 ]; then say "$KIT: ALREADY INSTALLED (stk_env.py $(pin "$NEWF" | cut -c1-8) and the five files)"; exit 0; fi
for p in $FROM; do [ "$(m5 "$AD/${p%%:*}")" = "${p##*:}" ] || stop "!! [1/6] ${p%%:*} $(m5 "$AD/${p%%:*}" | cut -c1-8), expected $(echo "${p##*:}" | cut -c1-8) - changed since. STOP, nothing installed. Tell Claude."; done
[ -e "$AD/$NEWF" ] && stop "!! [1/6] $AD/$NEWF is there already ($(m5 "$AD/$NEWF" | cut -c1-8)) - STOP, nothing installed. Tell Claude."
for p in $STAY; do [ "$(m5 "$AD/${p%%:*}")" = "${p##*:}" ] || stop "!! [1/6] ${p%%:*} $(m5 "$AD/${p%%:*}" | cut -c1-8), expected ${p##*:} (first 8) - changed since. STOP, nothing installed. Tell Claude."; done
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
mkdir -p "$SCR/to" "$SCR/app"
for p in $FROM; do \cp -p "$KDIR/${p%%:*}" "$SCR/to/"; done; \cp -p "$KDIR/$NEWF" "$SCR/to/"
\cp -p "$AD"/*.py "$AD"/*.js "$AD"/*.json "$SCR/app/" 2>/dev/null; \cp -p "$SCR"/to/*.py "$SCR/app/"
for f in "$SCR"/to/*.py "$KDIR"/walk_s16*.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$f" || stop "!! [2/6] $(basename "$f") does not compile - nothing installed"; done
say "[2/6] everything compiles"
WK=$(apy "$KDIR/walk_s1651.py" --live "$AD" --files "$SCR/to"); FK=$(echo "$WK" | fails)
[ "$FK" = 0 ] || { echo "$WK" | grep -E "^FAIL|Traceback|Error" | head -8 | cut -c1-220; stop "!! [3/6] the walk with the new files: $FK red - nothing installed. Send a photo of this screen to Claude."; }
WN=$(apy "$KDIR/walk_s1651.py" --live "$AD" --files "$SCR/to" --no-env | fails)
[ "$WN" = 0 ] || stop "!! [3/6] the walk without stk_env.py (everything as before): $WN red - nothing installed. Send a photo of this screen to Claude."
FO=$(apy "$KDIR/walk_s1651.py" --live "$AD" | fails)
[ "$FO" != x ] && [ "$FO" -ge 1 ] || stop "!! [3/6] the control (the live files) fails ${FO} (at least 1 expected) - nothing installed"
W0=$(apy "$KDIR/walk_s1649.py" --live "$SCR/app" --files "$SCR/app" | fails); W1=$(apy "$KDIR/walk_s1648.py" --live "$SCR/app" --files "$SCR/app" | fails)
W2=$(apy "$KDIR/walk_s1646.py" --live "$SCR/app" --files "$SCR/app" | fails); W3=$(apy "$KDIR/walk_s1642.py" --live "$SCR/app" --files "$SCR/app" | fails)
[ "$W0" = 0 ] && [ "$W1" = 0 ] && [ "$W2" = 0 ] && [ "$W3" = 0 ] || stop "!! [3/6] the earlier walks on the new files: S1649 $W0, S1648 $W1, S1646 $W2, S1642 $W3 red - nothing installed. Send a photo of this screen to Claude."
say "[3/6] the walk on the real app: green with the new files, green without stk_env.py; the live files (the control) ${FO} red; S1649's, S1648's, S1646's and S1642's walks green"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and the walks green; NOTHING written"; exit 0; fi
a0=$(hz "$A_PORT" /healthz); [ "$a0" = 200 ] || stop "!! [5/6] before the install scan app healthz $a0 - nothing installed"
for p in $FROM; do f=${p%%:*}; b=$(bak "$f" "${p##*:}"); { \cp -p "$AD/$f" "$b" && [ "$(m5 "$b")" = "${p##*:}" ]; } || stop "!! [5/6] could not write the backup of $f - nothing placed"; done
PLACING=1
place "$KDIR/$NEWF" "$AD/$NEWF" "$(pin "$NEWF")" "$AD/stk_sets.py"
for f in stk_give.py stk_history.py stk_numbers.py stationery.py stk_sets.py; do place "$KDIR/$f" "$AD/$f" "$(pin "$f")" "$(bak "$f" "$(echo "$FROM" | tr ' ' '\n' | awk -F: -v f="$f" '$1==f{print $2}')")"; done
EN=$(inapp -c "import stationery as s, stk_env as e; print('loads:', e.VERSION)" | tail -1)
[ "$EN" = "loads: S1651" ] || restore "the new files do not load: $EN"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red after placing"
T0=$(date +%s); "$SYSTEMCTL" restart "$ASVC" || restore "the restart of $ASVC"
c2=$(wait200 "$A_PORT" /healthz); [ "$c2" = 200 ] || restore "scan app healthz $c2 after the restart"
o2=$(hz "$A_PORT" /stationery); case "$o2" in 302|401|403) ;; *) restore "/stationery answered $o2 after the restart";; esac
o3=$(hz "$A_PORT" /stationery/history/1); case "$o3" in 302|401|403) ;; *) restore "/stationery/history answered $o3 after the restart";; esac
sleep "${NAP:-3}"; bad=$(alog | awk '/Starting gunicorn/{buf=""} {buf=buf $0 "\n"} END{printf "%s", buf}' | grep -iE "NOT mounted|Traceback|S1651" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
PLACING=0
say "[5/6] NEW stk_env.py $(pin "$NEWF" | cut -c1-8) . stationery.py $(pin stationery.py | cut -c1-8) . stk_sets.py $(pin stk_sets.py | cut -c1-8) . stk_give.py $(pin stk_give.py | cut -c1-8) . stk_history.py $(pin stk_history.py | cut -c1-8) . stk_numbers.py $(pin stk_numbers.py | cut -c1-8) placed (backups .bak_S1651_*); $ASVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), healthz $c2, /stationery $o2, history $o3, the log clean"
say "[6/6] no data step in this kit"
say "$KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash $KDIR/undo_s1651.sh"

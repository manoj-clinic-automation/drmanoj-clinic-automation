#!/bin/bash
# =============================================================================
#  install_S1667_RENEWALS_MAIL_NO_WORDS.sh · kit S1667 (26-Dec-2026, Scan App session 789) · D11's small item (the parent's S791):
#   a renewal mail in which none of the renewal words is found is never offered on 'Found in your mail' -- renewals_one.intake_mail
#   keeps it as 'no_words'; the data step sets today's open zero-word mails aside (their ids kept; --undo puts exactly those back).
#   /root/assetapp/renewals_one.py one counted edit.   (DRY=1: NOTHING written.)
# =============================================================================
set -u
KIT="S1667_RENEWALS_MAIL_NO_WORDS"
FROM="renewals_one.py:a5bc512f9be7bdb5dc295fb90c8bffb7"
STAY=""
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
ASVC="${ASVC:-assetapp}"; A_PORT="${A_PORT:-8030}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
AD="$ROOT/assetapp"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1667_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
say() { echo "$@"; }
m5() { md5sum "$1" 2>/dev/null | cut -d' ' -f1; }
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/SUMS.md5"; }
bak() { echo "$AD/$1.bak_S1667_${2:0:8}"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
alog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$ASVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { rm -f "$AD"/.*.py.s1667; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
apy() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 900 "$APY" -u -W ignore -B "$@" 2>&1); }
inapp() { (cd "$AD" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 300 "$APY" -W ignore -B "$@" 2>&1); }
fails() { awk '/^FAILS /{n=$2} END{print (n==""?"x":n)}'; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  b=$(bak renewals_one.py "${FROM##*:}"); [ -f "$b" ] && \cp -p "$b" "$AD/renewals_one.py"
  find "$AD" -maxdepth 2 -name "renewals_one*.pyc" -delete 2>/dev/null
  "$SYSTEMCTL" restart "$ASVC" || true
  say "   back: renewals_one.py $(m5 "$AD/renewals_one.py" | cut -c1-8) (expected a5bc512f); scan app $(wait200 "$A_PORT" /healthz). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
place() { local src="$1" dst="$2" p="$3" ref="$4" stg; stg="$AD/.$(basename "$dst").s1667"
  { cat "$src" > "$stg" && chmod --reference="$ref" "$stg" 2>/dev/null; chown --reference="$ref" "$stg" 2>/dev/null; [ "$(m5 "$stg")" = "$p" ]; } || restore "staging $(basename "$dst")"
  mv -f "$stg" "$dst" && [ "$(m5 "$dst")" = "$p" ] || restore "the read back of $(basename "$dst")"; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
[ -n "$(pin renewals_one.py)" ] && [ -n "$(pin walk_s1667.py)" ] || { say "!! [1/6] SUMS.md5 has no pin for renewals_one.py or the walk - nothing installed"; exit 1; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "$(m5 "$AD/renewals_one.py")" = "$(pin renewals_one.py)" ]; then
  DS=""; [ "${DRY:-0}" = 1 ] || DS=$( (cd /tmp && "$APY" -B "$KDIR/data_s1667.py" "$AD/assets.db") 2>&1 | tail -1)
  say "$KIT: ALREADY INSTALLED (renewals_one.py $(pin renewals_one.py | cut -c1-8)); the data step again: ${DS:-not run (dry)}"; exit 0; fi
[ "$(m5 "$AD/renewals_one.py")" = "${FROM##*:}" ] || stop "!! [1/6] renewals_one.py $(m5 "$AD/renewals_one.py" | cut -c1-8), expected a5bc512f - changed since. STOP, nothing installed. Tell Claude."
for p in $STAY; do [ "$(m5 "$AD/${p%%:*}")" = "${p##*:}" ] || stop "!! [1/6] ${p%%:*} $(m5 "$AD/${p%%:*}" | cut -c1-8), expected $(echo "${p##*:}" | cut -c1-8) - changed since. STOP, nothing installed. Tell Claude."; done
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
mkdir -p "$SCR/to" "$SCR/app" "$SCR/ctl"
\cp -p "$KDIR/renewals_one.py" "$SCR/to/"; 
\cp -p "$AD"/*.py "$AD"/*.js "$AD"/*.json "$SCR/app/" 2>/dev/null; \cp -p "$SCR/to/renewals_one.py" "$SCR/app/"
for f in "$SCR/to/renewals_one.py" "$KDIR"/walk_s16*.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$f" || stop "!! [2/6] $(basename "$f") does not compile - nothing installed"; done
say "[2/6] everything compiles"
WK=$(apy "$KDIR/walk_s1667.py" --live "$AD" --files "$SCR/to" --data "$KDIR/data_s1667.py"); FK=$(echo "$WK" | fails)
[ "$FK" = 0 ] || { echo "$WK" | grep -E "^FAIL|Traceback|Error" | head -8 | cut -c1-220; stop "!! [3/6] the walk with the new file: $FK red - nothing installed. Send a photo of this screen to Claude."; }
FO=$(apy "$KDIR/walk_s1667.py" --live "$AD" | fails)
[ "$FO" != x ] && [ "$FO" -ge 1 ] || stop "!! [3/6] the control (the live file) fails ${FO} (at least 1 expected) - nothing installed"
say "[3/6] the walk on the real app: green with the new file (the data step, its re-run and undo inside); the live file (the control) ${FO} red"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and the walks green; NOTHING written"; exit 0; fi
a0=$(hz "$A_PORT" /healthz); [ "$a0" = 200 ] || stop "!! [4/6] before the install scan app healthz $a0 - nothing installed"
b=$(bak renewals_one.py "${FROM##*:}"); { \cp -p "$AD/renewals_one.py" "$b" && [ "$(m5 "$b")" = "${FROM##*:}" ]; } || stop "!! [4/6] could not write the backup of renewals_one.py - nothing placed"
PLACING=1
place "$KDIR/renewals_one.py" "$AD/renewals_one.py" "$(pin renewals_one.py)" "$b"
EN=$(inapp -c "import renewals_one as s, inspect; print('loads:', 'no_words' in inspect.getsource(s.intake_mail))" | tail -1)
[ "$EN" = "loads: True" ] || restore "the new file does not load: $EN"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red after placing"
say "[4/6] renewals_one.py $(pin renewals_one.py | cut -c1-8) placed (backup $(basename "$b")); it loads"
T0=$(date +%s); "$SYSTEMCTL" restart "$ASVC" || restore "the restart of $ASVC"
c2=$(wait200 "$A_PORT" /healthz); [ "$c2" = 200 ] || restore "scan app healthz $c2 after the restart"
o2=$(hz "$A_PORT" /renewals); case "$o2" in 302|401|403) ;; *) restore "/renewals answered $o2 after the restart";; esac
o3=-
sleep "${NAP:-3}"; bad=$(alog | awk '/Starting gunicorn/{buf=""} {buf=buf $0 "\n"} END{printf "%s", buf}' | grep -iE "NOT mounted|Traceback|S1667" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
PLACING=0
say "[5/6] $ASVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), healthz $c2, /renewals $o2, the log clean"
DS=$( (cd /tmp && "$APY" -B "$KDIR/data_s1667.py" "$AD/assets.db") 2>&1 | tail -2)
case "$DS" in *"S1667 data step:"*) say "[6/6] $DS";; *) say "!! [6/6] the data step did not finish ($DS) - the code is in and harmless; run it again or send a photo to Claude"; release_lock; exit 1;; esac
say "$KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash $KDIR/undo_s1667.sh"

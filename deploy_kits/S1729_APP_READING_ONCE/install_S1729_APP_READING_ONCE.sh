#!/bin/bash
# =============================================================================
#  install_S1729_APP_READING_ONCE.sh · kit S1729 (30-Dec-2026, Scan App session 820) · plan card c2f, tidy-up 6 of 8:
#   /root/assetapp/asset_register.py 9dbadafe -> TO: the app's plain layers bound once (_s550_claude, _bg_extract but its S618 layer,
#   _dup_by_triple, _dup_after_ocr, _mark_maybe, _pass_s441, _create_intake_bill, _s601_asked, _s973_heal); the guarded layers,
#   ASSET_BILL_SCHEMA and _SSO_SECRET left as they are. NO behaviour change but F-2011: a placeholder name ('unreadable', '???',
#   'N/A') is never saved as an item. No data step. (DRY=1: NOTHING written.)
# =============================================================================
set -u
KIT="S1729_APP_READING_ONCE"
FROM="9dbadafe209ab22f6ae9a1cbedda815c"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
ASVC="${ASVC:-assetapp}"; A_PORT="${A_PORT:-8030}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
AD="$ROOT/assetapp"; SH="$ROOT/shared"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1729_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
say() { echo "$@"; }
m5() { md5sum "$1" 2>/dev/null | cut -d' ' -f1; }
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/SUMS.md5"; }
BAK="$AD/asset_register.py.bak_S1729_9dbadafe"
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
alog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD "$@"; else journalctl -u "$ASVC" -o cat --no-pager "$@" 2>/dev/null; fi; }
lastblock() { awk '/Starting gunicorn/{buf=""} {buf=buf $0 "\n"} END{printf "%s", buf}'; }
badlines() { grep -iE "NOT (mounted|installed|wrapped|on)|Traceback|Error:|failed" | sed -E 's/[0-9]+/N/g' | sort -u; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { rm -f "$AD"/.*.py.s1729; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
apy() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 900 "$APY" -u -W ignore -B "$@" 2>&1); }
fails() { awk '/^FAILS /{n=$2} END{print (n==""?"x":n)}'; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  [ -f "$BAK" ] && \cp -p "$BAK" "$AD/asset_register.py"
  find "$AD" -maxdepth 2 -name "asset_register*.pyc" -delete 2>/dev/null
  "$SYSTEMCTL" restart "$ASVC" || true
  say "   back: asset_register.py $(m5 "$AD/asset_register.py" | cut -c1-8) (expected 9dbadafe); scan app $(wait200 "$A_PORT" /healthz). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
place() { local src="$1" dst="$2" p="$3" ref="$4" stg; stg="$(dirname "$dst")/.$(basename "$dst").s1729"
  { cat "$src" > "$stg" && chmod --reference="$ref" "$stg" 2>/dev/null; chown --reference="$ref" "$stg" 2>/dev/null; [ "$(m5 "$stg")" = "$p" ]; } || restore "staging $(basename "$dst")"
  mv -f "$stg" "$dst" && [ "$(m5 "$dst")" = "$p" ] || restore "the read back of $(basename "$dst")"; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
for f in asset_register.py walk_s1729_app.py eq_s1729.py; do [ -n "$(pin $f)" ] || { say "!! [1/6] SUMS.md5 has no pin for $f - nothing installed"; exit 1; }; done
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "$(m5 "$AD/asset_register.py")" = "$(pin asset_register.py)" ]; then say "$KIT: ALREADY INSTALLED (asset_register.py $(pin asset_register.py | cut -c1-8))"; exit 0; fi
[ "$(m5 "$AD/asset_register.py")" = "$FROM" ] || stop "!! [1/6] asset_register.py $(m5 "$AD/asset_register.py" | cut -c1-8), expected 9dbadafe - changed since. STOP, nothing installed. Tell Claude."
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
mkdir -p "$SCR/to" "$SCR/old"
\cp -p "$KDIR/asset_register.py" "$SCR/to/"; \cp -p "$AD/asset_register.py" "$SCR/old/"
for f in "$SCR/to/asset_register.py" "$KDIR/walk_s1729_app.py" "$KDIR/eq_s1729.py"; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$f" || stop "!! [2/6] $(basename "$f") does not compile - nothing installed"; done
say "[2/6] everything compiles"
EQ=$(apy "$KDIR/eq_s1729.py" --app "$AD" --shared "$SH" --new "$SCR/to/asset_register.py" --allow _s1109_filter,_s1109_after \
        --newok S1729_PLACEHOLDER,s1729_placeholder_name,s1729_drop_name); FE=$(echo "$EQ" | fails)
[ "$FE" = 0 ] || { echo "$EQ" | grep -E "^FAIL|Traceback|Error" | head -6 | cut -c1-220; stop "!! [3/6] the code proof: $FE red - nothing installed. Send a photo of this screen to Claude."; }
NF=$(echo "$EQ" | sed -n 's/^PASS \([0-9]*\) functions with the same code.*/\1/p')
WA=$(apy "$KDIR/walk_s1729_app.py" --live "$AD" --shared "$SH" --files "$SCR/to" --fix); FA=$(echo "$WA" | fails)
[ "$FA" = 0 ] || { echo "$WA" | grep -E "^FAIL|Traceback|Error" | head -6 | cut -c1-220; stop "!! [3/6] the app's walk: $FA red - nothing installed. Send a photo of this screen to Claude."; }
NA=$(echo "$WA" | sed -n 's/^PASS the same \([0-9]*\) probes.*/\1/p')
FO=$(apy "$KDIR/walk_s1729_app.py" --live "$AD" --shared "$SH" --files "$SCR/old" --fix | fails)
[ "$FO" != x ] && [ "$FO" -ge 1 ] || stop "!! [3/6] the control (the live file, F-2011 not in it) fails ${FO} (at least 1 expected) - nothing installed"
say "[3/6] the code proof: ${NF} functions the same, every value the same, procroom's hook in the chain; the app's walk ${NA} answers as before but the placeholder paper's; the control ${FO} red"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and the walk green; NOTHING written"; exit 0; fi
a0=$(hz "$A_PORT" /healthz); [ "$a0" = 200 ] || stop "!! [4/6] before the install scan app healthz $a0 - nothing installed"
B0=$(alog -n 4000 | lastblock | badlines)
{ \cp -p "$AD/asset_register.py" "$BAK" && [ "$(m5 "$BAK")" = "$FROM" ]; } || stop "!! [4/6] could not write the backup of asset_register.py - nothing placed"
PLACING=1
place "$KDIR/asset_register.py" "$AD/asset_register.py" "$(pin asset_register.py)" "$BAK"
grep -q '^FOLDED = "S1729"' "$AD/asset_register.py" || restore "the placed file carries no FOLDED line"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red after placing"
say "[4/6] asset_register.py $(pin asset_register.py | cut -c1-8) placed (backup $(basename "$BAK"))"
T0=$(date +%s); "$SYSTEMCTL" restart "$ASVC" || restore "the restart of $ASVC"
c2=$(wait200 "$A_PORT" /healthz); [ "$c2" = 200 ] || restore "scan app healthz $c2 after the restart"
o2=$(hz "$A_PORT" /desk); case "$o2" in 302|401|403) ;; *) restore "/desk answered $o2 after the restart";; esac
o3=$(hz "$A_PORT" /bills); case "$o3" in 302|401|403) ;; *) restore "/bills answered $o3 after the restart";; esac
sleep "${NAP:-3}"; B1=$(alog --since "@$T0" | lastblock | badlines)
NEWBAD=$(comm -13 <(echo "$B0") <(echo "$B1") | sed '/^$/d' | head -3)
[ -z "$NEWBAD" ] || restore "the service log after the restart has a new line: $(echo "$NEWBAD" | head -1 | cut -c1-120)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
PLACING=0
say "[5/6] $ASVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), healthz $c2, /desk $o2, /bills $o3, no new line in the log"
say "[6/6] no data step in this kit"
say "$KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash $KDIR/undo_s1729.sh"

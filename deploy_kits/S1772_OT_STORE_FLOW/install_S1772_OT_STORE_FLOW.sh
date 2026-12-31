#!/bin/bash
# =============================================================================
#  install_S1772_OT_STORE_FLOW.sh · kit S1772 (31-Dec-2026, Scan App session 826) · his mock-up FINAL 15:46 (D1784)
#   NEW /root/assetapp/ot_flow.py: the OT store's new screens, laid over the old ones · /root/assetapp/asset_register.py 5a94a60a -> TO:
#   one guarded mount block at its end. The team's switch ots.flow stays OFF: their pages do not change. (DRY=1: NOTHING written.)
# =============================================================================
set -u
KIT="S1772_OT_STORE_FLOW"
FA="5a94a60aae35beaa6e1597c8e3c11af4"
PINS="ot_store.py:2bd5d19af5257f4900344076bb240447 ot_count.py:3814e33e7ce27c4b362419fb2cc1f30d ot_cases.py:9fd491073836deb694bd595dc5f1eaac"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
ASVC="${ASVC:-assetapp}"; A_PORT="${A_PORT:-8030}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
AD="$ROOT/assetapp"; SH="$ROOT/shared"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1772_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
say() { echo "$@"; }
m5() { md5sum "$1" 2>/dev/null | cut -d' ' -f1; }
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/SUMS.md5"; }
BA="$AD/asset_register.py.bak_S1772_5a94a60a"
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
alog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD "$@"; else journalctl -u "$ASVC" -o cat --no-pager "$@" 2>/dev/null; fi; }
lastblock() { awk '/Starting gunicorn/{buf=""} {buf=buf $0 "\n"} END{printf "%s", buf}'; }
badlines() { grep -iE "NOT (mounted|installed|wrapped|on|bound)|Traceback|Error:|failed" | sed -E 's/[0-9]+/N/g' | sort -u; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { rm -f "$AD"/.*.s1772; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
apy() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 900 "$APY" -u -W ignore -B "$@" 2>&1); }
fails() { awk '/^FAILS /{n=$2} END{print (n==""?"x":n)}'; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  [ -f "$BA" ] && \cp -p "$BA" "$AD/asset_register.py"; rm -f "$AD/ot_flow.py"
  find "$AD" -maxdepth 2 \( -name "asset_register*.pyc" -o -name "ot_flow*.pyc" \) -delete 2>/dev/null
  "$SYSTEMCTL" restart "$ASVC" || true
  say "   back: asset_register.py $(m5 "$AD/asset_register.py" | cut -c1-8) (expected 5a94a60a), ot_flow.py taken off; scan app $(wait200 "$A_PORT" /healthz). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
place() { local src="$1" dst="$2" p="$3" ref="$4" stg; stg="$(dirname "$dst")/.$(basename "$dst").s1772"
  { cat "$src" > "$stg" && chmod --reference="$ref" "$stg" 2>/dev/null; chown --reference="$ref" "$stg" 2>/dev/null; [ "$(m5 "$stg")" = "$p" ]; } || restore "staging $(basename "$dst")"
  mv -f "$stg" "$dst" && [ "$(m5 "$dst")" = "$p" ] || restore "the read back of $(basename "$dst")"; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
for f in asset_register.py ot_flow.py walk_s1772.py; do [ -n "$(pin $f)" ] || { say "!! [1/6] SUMS.md5 has no pin for $f - nothing installed"; exit 1; }; done
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "$(m5 "$AD/asset_register.py")" = "$(pin asset_register.py)" ] && [ "$(m5 "$AD/ot_flow.py")" = "$(pin ot_flow.py)" ]; then
  say "$KIT: ALREADY INSTALLED (asset_register.py $(pin asset_register.py | cut -c1-8))"; exit 0; fi
need() { [ "$(m5 "$AD/$1")" = "$2" ] || stop "!! [1/6] $1 $(m5 "$AD/$1" | cut -c1-8), expected $(echo "$2" | cut -c1-8) - changed since. STOP, nothing installed. Tell Claude."; }
need asset_register.py "$FA"
for x in $PINS; do need "${x%%:*}" "${x##*:}"; done
[ ! -e "$AD/ot_flow.py" ] || stop "!! [1/6] an ot_flow.py is already there and is not this kit's - STOP, nothing installed. Tell Claude."
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
mkdir -p "$SCR/to" "$SCR/old"
\cp -p "$KDIR/ot_flow.py" "$KDIR/asset_register.py" "$SCR/to/"; \cp -p "$AD/asset_register.py" "$SCR/old/"
for f in "$SCR/to/asset_register.py" "$SCR/to/ot_flow.py" "$KDIR/walk_s1772.py"; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$f" || stop "!! [2/6] $(basename "$f") does not compile - nothing installed"; done
say "[2/6] everything compiles"
WA=$(apy "$KDIR/walk_s1772.py" --live "$AD" --shared "$SH" --files "$SCR/to"); FF=$(echo "$WA" | fails)
[ "$FF" = 0 ] || { echo "$WA" | grep -E "^FAIL|Traceback|Error" | head -6 | cut -c1-220; stop "!! [3/6] the app's walk: $FF red - nothing installed. Send a photo of this screen to Claude."; }
FO=$(apy "$KDIR/walk_s1772.py" --live "$AD" --shared "$SH" --files "$SCR/old" | fails)
[ "$FO" != x ] && [ "$FO" -ge 20 ] || stop "!! [3/6] the control (the live files) fails ${FO} (at least 20 expected) - nothing installed"
say "[3/6] the walk green on made-up shelves: every Save whole and once; with the switch off the team's pages byte for byte as now; the control ${FO} red"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and the walk green; NOTHING written"; exit 0; fi
a0=$(hz "$A_PORT" /healthz); [ "$a0" = 200 ] || stop "!! [4/6] before the install scan app healthz $a0 - nothing installed"
B0=$(alog -n 4000 | lastblock | badlines)
{ \cp -p "$AD/asset_register.py" "$BA" && [ "$(m5 "$BA")" = "$FA" ]; } || stop "!! [4/6] could not write the backup - nothing placed"
PLACING=1
place "$KDIR/ot_flow.py" "$AD/ot_flow.py" "$(pin ot_flow.py)" "$BA"
place "$KDIR/asset_register.py" "$AD/asset_register.py" "$(pin asset_register.py)" "$BA"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red after placing"
say "[4/6] asset_register.py $(pin asset_register.py | cut -c1-8) . ot_flow.py $(pin ot_flow.py | cut -c1-8) (new) placed (backup .bak_S1772_)"
T0=$(date +%s); "$SYSTEMCTL" restart "$ASVC" || restore "the restart of $ASVC"
c2=$(wait200 "$A_PORT" /healthz); [ "$c2" = 200 ] || restore "scan app healthz $c2 after the restart"
o2=$(hz "$A_PORT" /intake); case "$o2" in 302|401|403) ;; *) restore "/intake answered $o2 after the restart";; esac
for u in /ot/store /ot/store/admin "/ot/store/place?p=main"; do
  o3=$(hz "$A_PORT" "$u"); case "$o3" in 302|401|403) ;; *) restore "$u answered $o3 without a sign-in (302 expected)";; esac; done
sleep "${NAP:-3}"; B1=$(alog --since "@$T0" | lastblock | badlines)
NEWBAD=$(comm -13 <(echo "$B0") <(echo "$B1") | sed '/^$/d' | head -3)
[ -z "$NEWBAD" ] || restore "the service log after the restart has a new line: $(echo "$NEWBAD" | head -1 | cut -c1-120)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
PLACING=0
say "[5/6] $ASVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), healthz $c2, /intake $o2, the OT pages shut without a sign-in ($o3), no new line in the log"
say "[6/6] no data step; you have the new screens now, the team when you turn the switch on"
say "$KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash $KDIR/undo_s1772.sh"

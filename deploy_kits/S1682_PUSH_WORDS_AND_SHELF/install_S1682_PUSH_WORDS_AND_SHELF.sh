#!/bin/bash
# install_S1682_PUSH_WORDS_AND_SHELF.sh -- S1682 (the parent, S799, 26-Dec-2026; D12_PARENT_REVIEW §3 B and H; F-2493).
#   FOUR of the parent's files:
#   /root/portal/callback_clock.py 450c0651 -> TO_PINS: send() answers a Sent -- the same (sent, failed, ntfy) as before for every
#     caller (unpacked, indexed, tuple(), JSON alike) and .bare, the logins nothing reached; words(res) says them.
#   /root/finance/evening_check.py e0ddb1c9 -> TO_PINS: its three outcome lines add ' · no device: <logins>' (_nodev).
#   /root/finance/register_push.py b7834202 -> TO_PINS: its outcome line the same (through the evening check's _nodev).
#   /root/portal/tile_grants.json 7b856a01 (v60) -> v61: arjundev masks 'Meri attendance' until D835 (his biometric enrolment).
#   The day check still reads every outcome line ('sent N, failed F, ntfy K' first). The Zerodha shelf part of D12's item 2 is NOT
#   in this kit (packs.py's identification needs the papers read first; a later session).
#   [1/6] kit sums  [2/6] the ground  [3/6] walk_s1682 green, the live files red; S1631's walk no worse on the new callback_clock
#   [4/6] backups, place, read back, compile / parse  [5/6] clinic-portal + clinic-finance restarted, health, the log, the doors
#   [6/6] the shape: send() with no pusher answers its numbers.   Any red after [4/6]: all four put back.   DRY=1: [1]-[3].
#   --undo: bash /root/deploy/repo/deploy_kits/S1682_PUSH_WORDS_AND_SHELF/install_S1682_PUSH_WORDS_AND_SHELF.sh --undo
set -u
KIT="S1682_PUSH_WORDS_AND_SHELF"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"; PD="${PD:-$ROOT/portal}"; SB="${SB:-$ROOT/state_backup}"
SPY="${SPY:-$ROOT/wa/venv/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
FPORT="${FPORT:-8106}"; FSVC="${FSVC:-clinic-finance}"; RPORT="${RPORT:-8099}"; RSVC="${RSVC:-clinic-portal}"
NAMES="callback_clock.py evening_check.py register_push.py tile_grants.json"
path_of() { case "$1" in callback_clock.py|tile_grants.json) echo "$PD/$1";; *) echo "$FD/$1";; esac; }
from_of() { case "$1" in callback_clock.py) echo 450c0651;; evening_check.py) echo e0ddb1c9;; register_push.py) echo b7834202;; tile_grants.json) echo 7b856a01;; esac; }
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1682_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
slog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$FSVC" -u "$RSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
swap_in() { local t="$(dirname "$3")/.$(basename "$3").s1682"; \cp "$1" "$t" && chmod --reference="$2" "$t" && chown --reference="$2" "$t" && mv -f "$t" "$3"; }
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-600}" "$SPY" -W ignore -B "$@" 2>&1); }
put_back() { local okk=0 n p f
  for n in $NAMES; do p="$(path_of "$n")"; f="$(from_of "$n")"
    [ "$(m8 "$p")" = "$f" ] && continue
    if [ "$(m8 "$p.bak_S1682_$f")" = "$f" ] && swap_in "$p.bak_S1682_$f" "$p.bak_S1682_$f" "$p" && [ "$(m8 "$p")" = "$f" ]; then say "   $n back: $f"
    else say "   !! $n NOT back: $(m8 "$p")"; okk=1; fi; done
  [ "$okk" = 0 ] && CHANGED=0; return $okk; }
restarts() { local x; for x in "$RSVC" "$FSVC"; do "$SYSTEMCTL" restart "$x" || true; done; }
healths() { echo "portal $(wait200 "$RPORT" /portal/health) . finance $(wait200 "$FPORT" /finance/healthz)"; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; restarts; say "   restarted: $(healths). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; restarts; fi
  release; rm -rf "${SCR:?}"; for n in $NAMES; do rm -f "$(dirname "$(path_of "$n")")/.$n.s1682"; done
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
on_sig() { say "!! interrupted"; exit 1; }
trap on_sig INT TERM HUP
allgreen() { local r; r="$(echo "$1" | grep -E '^RESULT ' | tail -1)"; [ -n "$r" ] || return 1
  echo "$r" | awk '{split($3,a,"/"); exit !(a[1]==a[2] && a[2]>0)}'; }
passed() { echo "$1" | grep -E '^RESULT ' | tail -1 | awk '{split($3,a,"/"); print a[1]+0}'; }
compile_ok() { case "$1" in *.json) py -c 'import json,sys; json.load(open(sys.argv[1], encoding="utf-8"))' "$1" >/dev/null;;
  *) py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$1" "$SCR/c.pyc" >/dev/null;; esac; }

if [ "${1:-}" = "--undo" ]; then
  n_in=0; for n in $NAMES; do [ "$(m8 "$(path_of "$n")")" = "$(from_of "$n")" ] || n_in=1; done
  [ "$n_in" = 0 ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  for n in $NAMES; do p="$(path_of "$n")"; f="$(from_of "$n")"; [ "$(m8 "$p")" = "$f" ] || [ "$(m8 "$p.bak_S1682_$f")" = "$f" ] \
    || stop "!! --undo: the backup of $n is not $f - not undoing. Tell Claude."; done
  take_lock "--undo:" undo; CHANGED=1; T0="$(date +%s)"
  put_back || { restarts; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  restarts; HH="$(healths)"; FINISHED=1; release
  echo "$HH" | grep -qE "(portal|finance) [^2]" && { say "!! --undo: put back but $HH - tell Claude"; exit 1; }
  say "$KIT: UNDONE (the four files back; $HH)."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/6] KIT_ID.txt names another kit - nothing installed"
for n in $NAMES; do [ -n "$(pin "$n")" ] && [ "$(m5 "$KDIR/to/$n")" = "$(pin "$n")" ] || stop "!! [1/6] to/$n is not as built - nothing installed"; done
say "   [1/6] kit sums ok"
[ -x "$SPY" ] || stop "!! [2/6] $SPY is not there - STOP. Tell Claude."
all_in=1; for n in $NAMES; do [ "$(m5 "$(path_of "$n")")" = "$(pin "$n")" ] || all_in=0; done
[ "$all_in" = 1 ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
for n in $NAMES; do [ "$(m8 "$(path_of "$n")")" = "$(from_of "$n")" ] || stop "!! [2/6] $(path_of "$n") is $(m8 "$(path_of "$n")"), not $(from_of "$n") - it changed after this kit was built. Nothing changed. Tell Claude."; done
say "   [2/6] the ground: callback_clock.py 450c0651 . evening_check.py e0ddb1c9 . register_push.py b7834202 . tile_grants.json 7b856a01"
for n in $NAMES; do compile_ok "$KDIR/to/$n" || stop "!! [3/6] to/$n does not compile / parse here - nothing installed"; done
mkdir -p "$SCR/pn" "$SCR/pl" "$SCR/fn" "$SCR/fl"
\cp -p "$PD"/*.py "$SCR/pn/" 2>/dev/null; \cp -p "$PD"/*.py "$SCR/pl/" 2>/dev/null; \cp -p "$FD"/*.py "$SCR/fn/" 2>/dev/null; \cp -p "$FD"/*.py "$SCR/fl/" 2>/dev/null
find "$SCR" -maxdepth 2 \( -iname '*config*' -o -iname '*secret*' -o -iname '*keys*' \) -type f ! -name 'portal_config.py' -delete
\cp "$KDIR/to/callback_clock.py" "$SCR/pn/"; \cp "$KDIR/to/evening_check.py" "$KDIR/to/register_push.py" "$SCR/fn/"
OLDS="$PD/callback_clock.py $FD/evening_check.py $FD/register_push.py $PD/tile_grants.json"
if [ -n "${WALK_CMD:-}" ]; then W="$($WALK_CMD new)"; WC="$($WALK_CMD old)"; R31="RESULT x 1/1"; R31o="$R31"; else
  W="$(py "$KDIR/walk_s1682.py" "$SCR/pn" "$SCR/fn" "$KDIR/to/tile_grants.json" $OLDS)"
  WC="$(py "$KDIR/walk_s1682.py" "$SCR/pl" "$SCR/fl" "$PD/tile_grants.json" $OLDS)"
  K="$KDIR/.."; [ -d "$K/S1631_WWW_CERT_AND_DROPINS" ] || K="${KITS:-/root/deploy/repo/deploy_kits}"
  [ -d "$K/S1631_WWW_CERT_AND_DROPINS" ] || stop "!! [3/6] the kit S1631_WWW_CERT_AND_DROPINS is not in $K - nothing installed. Tell Claude."
  mkdir -p "$SCR/w31n" "$SCR/w31o"
  for d in w31n w31o; do \cp "$K"/S1631_WWW_CERT_AND_DROPINS/to/*.py "$SCR/$d/"; \cp "$PD/presence.py" "$FD/job_marks.py" "$SCR/$d/"
    [ -f "$SB/clinic_state_backup.py" ] && \cp "$SB/clinic_state_backup.py" "$SCR/$d/"; done
  \cp "$KDIR/to/callback_clock.py" "$SCR/w31n/"; \cp "$PD/callback_clock.py" "$SCR/w31o/"
  R31="$(py "$K/S1631_WWW_CERT_AND_DROPINS/walk_s1631.py" "$SCR/w31n")"; R31o="$(py "$K/S1631_WWW_CERT_AND_DROPINS/walk_s1631.py" "$SCR/w31o")"
fi
allgreen "$W" || { echo "$W" | grep -E "FAIL" | head -6 | cut -c1-200; stop "!! [3/6] walk_s1682 is not all green here - nothing installed. Send a photo to Claude."; }
allgreen "$WC" && stop "!! [3/6] the control (walk_s1682 on the live files) did not go red - nothing installed"
[ "$(passed "$R31")" -ge "$(passed "$R31o")" ] && [ "$(passed "$R31o")" -gt 0 ] || stop "!! [3/6] S1631's walk passes fewer checks on the new callback_clock ($(passed "$R31")) than on the live one ($(passed "$R31o")) - nothing installed"
say "   [3/6] $(echo "$W" | grep '^RESULT' | tail -1) on the new files; control red ($(passed "$WC")); S1631 $(passed "$R31") (= or > live $(passed "$R31o"))"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/6]" install
for n in $NAMES; do p="$(path_of "$n")"; f="$(from_of "$n")"
  \cp -p "$p" "$p.bak_S1682_$f" && chmod 600 "$p.bak_S1682_$f" && [ "$(m8 "$p.bak_S1682_$f")" = "$f" ] || stop "!! [4/6] the backup of $n did not read back - nothing placed"; done
CHANGED=1
for n in $NAMES; do p="$(path_of "$n")"
  swap_in "$KDIR/to/$n" "$p" "$p" && [ "$(m5 "$p")" = "$(pin "$n")" ] || restore "[4/6] $n did not read back"
  compile_ok "$p" || restore "[4/6] $n does not compile / parse in place"; done
[ "${FORCE_KILL_AT:-}" = "4" ] && kill -TERM $$
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/6] forced red (rehearsal)"
say "   [4/6] placed and read back: callback_clock.py $(m8 "$PD/callback_clock.py") . evening_check.py $(m8 "$FD/evening_check.py") . register_push.py $(m8 "$FD/register_push.py") . tile_grants.json $(m8 "$PD/tile_grants.json") (backups .bak_S1682_*)"
T0="$(date +%s)"; restarts; HH="$(healths)"
echo "$HH" | grep -qE "(portal|finance) [^2]" && restore "[5/6] after the restart: $HH"
sleep "${NAP:-3}"
bad=$(slog | grep -iE "Traceback|NOT mounted|NOT loaded" | head -3)
[ -z "$bad" ] || restore "[5/6] the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
for d in "$RPORT /portal/health" "$FPORT /finance/healthz" "$FPORT /finance/console"; do
  c="$(hz $d)"; case "$c" in 404|5??|000) restore "[5/6] the door $d answers $c";; esac; done
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/6] forced red (rehearsal)"
SH="$(cd "$PD" && RING_PORTAL_DIR="$PD" TZ=Asia/Kolkata "$SPY" -B -c 'import callback_clock as C; r = C.send(None, [], "t", "b", "/x", "s1682"); print("SHAPE", tuple(r), type(r).__name__, repr(C.words(r)))' 2>&1 | tail -1)"
echo "$SH" | grep -q "^SHAPE (0, 0, 0) Sent ''" || restore "[6/6] the new send() did not answer its shape: ${SH:0:160}"
FINISHED=1; CHANGED=0; release
say "   [5/6] restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): $HH . the log clean . the doors answer"
say "   [6/6] ${SH}"
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_$KIT.sh --undo"

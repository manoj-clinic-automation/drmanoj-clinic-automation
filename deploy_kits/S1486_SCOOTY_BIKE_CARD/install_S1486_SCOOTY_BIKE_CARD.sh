#!/bin/bash
# install_S1486_SCOOTY_BIKE_CARD.sh -- S1486 (the parent, S738, 19-Dec-2026; his 'Build' 10:29). The petrol card of Shivani and Shavez by taps; the bike reading of 08-Dec removed
#   Phone or PC, in Termius:  publish S1486
#   After a double-click of PUBLISH_ALL.bat:  cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/S1486_SCOOTY_BIKE_CARD/install_S1486_SCOOTY_BIKE_CARD.sh
#   [1/5] kit sums  [2/5] the ground  [3/5] the walk on the real app, a made-up database  [4/5] backup, place, read back, compile  [5/5] both services restarted, health, log, the 08-Dec reading.
#   DRY=1: [1]-[3].   --undo at the end of the line: the files back (the 08-Dec reading stays removed).
set -u
KIT="S1486_SCOOTY_BIKE_CARD"; KDIR="$(cd "$(dirname "$0")" && pwd)"; N="S1486"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"; AD="${AD:-$ROOT/assetapp}"; ADB="${ADB:-$AD/assets.db}"; APY="${APY:-/usr/bin/python3}"
SPY="${SPY:-$ROOT/wa/venv/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
FPORT="${FPORT:-8106}"; FSVC="${FSVC:-clinic-finance}"; APORT="${APORT:-8030}"; ASVC="${ASVC:-assetapp}"
FILES="$AD/rm.py:5e1a4714 $FD/reception_home.py:e37fb917 $FD/shavez_home.py:f22d29a7"
SCR="$(mktemp -d "${TMPROOT:-/tmp}/$N.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
pin() { awk -v f="$(basename "$1")" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
slog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$FSVC" -u "$ASVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
tmpn() { echo "$(dirname "$1")/.$(basename "$1").$N"; }
swap_in() { local t; t="$(tmpn "$1")"; \cp "$2" "$t" && chmod --reference="$3" "$t" && chown --reference="$3" "$t" && mv -f "$t" "$1"; }
put_back() { local r=0 e f p b
  for e in $FILES; do f="${e%:*}"; p="${e##*:}"; b="$f.bak_${N}_$p"; [ "$(m8 "$f")" = "$p" ] && continue
    if [ "$(m8 "$b")" = "$p" ] && swap_in "$f" "$b" "$b" && [ "$(m8 "$f")" = "$p" ]; then say "   $(basename "$f") back: $p"; else say "   !! $(basename "$f") NOT back: $(m8 "$f")"; r=1; fi; done
  [ $r = 0 ] && CHANGED=0; return $r; }
restart() { "$SYSTEMCTL" restart "$ASVC" || true; "$SYSTEMCTL" restart "$FSVC" || true; }
both() { local a f; a="$(wait200 "$APORT" /healthz)"; f="$(wait200 "$FPORT" /finance/healthz)"; echo "scan app $a . finance $f"; }
GOOD="scan app 200 . finance 200"
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; restart; say "   restarted: $(both). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; restart; fi
  release; rm -rf "${SCR:?}"; for e in $FILES; do rm -f "$(tmpn "${e%:*}")"; done
  find "$KDIR" -maxdepth 1 -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
on_sig() { say "!! interrupted"; exit 1; }
trap on_sig INT TERM HUP
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-600}" "$SPY" -W ignore -B "$@" 2>&1); }
apy() { (cd "${ACWD:-$SCR}" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-600}" "$APY" -W ignore -B "$@" 2>&1); }

if [ "${1:-}" = "--undo" ]; then
  same=1; for e in $FILES; do f="${e%:*}"; p="${e##*:}"; h="$(m5 "$f")"; [ "${h:0:8}" = "$p" ] || same=0
    [ "${h:0:8}" = "$p" ] || [ "$h" = "$(pin "$f")" ] || stop "!! --undo: $(basename "$f") is ${h:0:8}, neither $N's nor the one before it (a later kit is on top) - not undoing. Tell Claude."; done
  [ $same = 1 ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  take_lock "--undo:" undo; CHANGED=1; put_back || { restart; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  restart; H="$(both)"; FINISHED=1; release
  [ "$H" = "$GOOD" ] || { say "!! --undo: files back but $H - tell Claude"; exit 1; }
  say "$KIT: UNDONE (the files back; $H)."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/5] KIT_ID.txt names another kit - nothing installed"
for e in $FILES; do [ -n "$(pin "${e%:*}")" ] || stop "!! [1/5] no pin for ${e%:*} - nothing installed"; done
say "   [1/5] kit sums ok"
{ "$SPY" -c 'import sys' && "$APY" -c 'import flask'; } >/dev/null 2>&1 || stop "!! [2/5] the two pythons do not answer - nothing changed. Tell Claude."
all=1; for e in $FILES; do [ "$(m5 "${e%:*}")" = "$(pin "${e%:*}")" ] || all=0; done
[ $all = 1 ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
for e in $FILES; do f="${e%:*}"; h="$(m8 "$f")"; [ "$h" = "${e##*:}" ] || stop "!! [2/5] $(basename "$f") is $h, not ${e##*:} - it changed after this kit was built. Nothing changed. Tell Claude."; done
[ -f "$ADB" ] || stop "!! [2/5] $ADB is not there - nothing changed. Tell Claude."
say "   [2/5] the ground: $(for e in $FILES; do printf '%s ' "$(basename "${e%:*}")"; done)at their pins"
mkdir -p "$SCR/new" "$SCR/from"
for e in $FILES; do n="$(basename "${e%:*}")"; \cp "$KDIR/$n" "$SCR/new/" && \cp "${e%:*}" "$SCR/from/"; [ "$(m5 "$SCR/new/$n")" = "$(pin "$n")" ] || stop "!! [3/5] $n is not as pinned - nothing installed"; done
M="$(py "$KDIR/make_s1486.py" "$SCR/from" "$KDIR" "$SCR/made" | grep -c '^MADE ')"
for e in $FILES; do n="$(basename "${e%:*}")"; cmp -s "$SCR/made/$n" "$SCR/new/$n" || M=0; done
[ "$M" = 3 ] || stop "!! [3/5] the files made again from the server's own do not equal the kit's - nothing installed. Tell Claude."
W="$(apy "$KDIR/walk_s1486.py" --live "$AD" --shared "$ROOT/shared" --files "$SCR/new")"
R="$(echo "$W" | grep '^FAILS ' | tail -1)"
[ "$R" = "FAILS 0 of 25" ] || { echo "$W" | grep -E "^RED|Error" | head -6 | cut -c1-200; stop "!! [3/5] the walk: ${R:-no result} - nothing installed. Send a photo of this screen to Claude."; }
C="$(apy "$KDIR/walk_s1486.py" --live "$AD" --shared "$ROOT/shared" --files "$SCR/from" | grep '^FAILS ' | tail -1 | awk '{print $2}')"
[ "${C:-0}" -ge 15 ] || stop "!! [3/5] the control (today's file) shows only ${C:-?} red - nothing installed. Tell Claude."
say "   [3/5] walk 25/25 on the real app (made-up rows); today's file $C red, as it must"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/5]" install
for e in $FILES; do f="${e%:*}"; p="${e##*:}"; b="$f.bak_${N}_$p"; \cp -p "$f" "$b" && chmod 600 "$b" && [ "$(m8 "$b")" = "$p" ] || stop "!! [4/5] the $(basename "$f") backup did not read back - nothing placed"; done
CHANGED=1
for e in $FILES; do f="${e%:*}"; n="$(basename "$f")"; swap_in "$f" "$SCR/new/$n" "$f" && [ "$(m5 "$f")" = "$(pin "$n")" ] || restore "[4/5] $n did not read back"
  py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$f" "$SCR/c.pyc" >/dev/null || restore "[4/5] $n does not compile in place"; done
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/5] forced red (rehearsal)"
say "   [4/5] placed and read back: $(for e in $FILES; do printf '%s %s . ' "$(basename "${e%:*}")" "$(m8 "${e%:*}")"; done)(backups .bak_${N}_*)"
T0="$(date +%s)"; restart; H="$(both)"
[ "$H" = "$GOOD" ] || restore "[5/5] after the restart: $H"
sleep "${NAP:-3}"; bad=$(slog | grep -iE "Traceback|NOT mounted|NOT opened|S1401 home_frame NOT" | head -3)
[ -z "$bad" ] || restore "[5/5] the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/5] forced red (rehearsal)"
FINISHED=1; CHANGED=0; release
say "   [5/5] restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): $H . the log clean"
ST="$(ACWD="$AD" apy -c 'import sys, rm; print("STEP " + rm.void_s1486(sys.argv[1]))' "$ADB" | grep '^STEP ' | tail -1)"
case "$ST" in "STEP bike reading"*) say "   ${ST#STEP }";; *) say "   !! the 08-Dec reading could not be removed (${ST:-no answer}); the card is in place - send a photo of this screen to Claude";; esac
say "$KIT: INSTALLED. Undo: the same line with --undo at its end"

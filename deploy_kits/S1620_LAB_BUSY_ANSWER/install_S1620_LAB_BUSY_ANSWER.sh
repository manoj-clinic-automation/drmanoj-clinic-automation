#!/bin/bash
# install_S1620_LAB_BUSY_ANSWER.sh -- S1620 (the parent, S773, 25-Dec-2026; the clinic doctor plan's D3, D1659, F-2427). The two lab 500s were
#   'database is locked': lab.db held by another writer for longer than a tap waits (13:42, 25-Dec). Now the lab doors answer in words:
#   * /root/finance/lab_msg.py e7ff6e1b (NK's, planned_S773_lab_busy) -> TO: the mobile's msg/next waits 4 s, then 'nothing now' ({}); BUSY logged.
#   * /root/finance/lab_journey_web.py 96dbc8cb (NK's, planned_S773_lab_busy) -> TO: a j/api tap on a busy lab.db -> 503 'abhi server vyast hai,
#     phir dabaayein' (Hindi); nothing saved, so pressing again is safe; BUSY logged. Every other error still rises as before.
#   * /root/portal/home_frame.py e52c1564 -> TO: a 5xx answered in the app's own words is written 'refused' (designed) in the refusal log.
#   * /root/finance/error_watch.py 67662a90 -> TO: such a 5xx is DESIGNED on his page, with its words.
#   No crontab change. The root (who holds lab.db > 20 s) is F-2432, for the NK deep review.
#   [1/6] kit sums  [2/6] the ground  [3/6] walk_s1620 green on the TO (a lab.db really held), RED on the live files for its named reasons;
#   walk_s1618 still green  [4/6] backup, place, read back, compile (both pythons)  [5/6] the three services restarted, health, logs clean,
#   the refusal log begun again, the doors  [6/6] the first run and the look-back.  Any red after [4/6]: all four files put back.
#   DRY=1: [1]-[3].  --undo: bash /root/deploy/repo/deploy_kits/S1620_LAB_BUSY_ANSWER/install_S1620_LAB_BUSY_ANSWER.sh --undo
set -u
KIT="S1620_LAB_BUSY_ANSWER"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"; PD="${PD:-$ROOT/portal}"
SPY="${SPY:-$ROOT/wa/venv/bin/python3}"; FPY="${FPY:-/usr/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
FPORT="${FPORT:-8106}"; PPORT="${PPORT:-8099}"; RPORT="${RPORT:-8044}"
FSVC="${FSVC:-clinic-finance}"; PSVC="${PSVC:-clinic-portal}"; RSVC="${RSVC:-staff-register}"; RL="$FD/logs/refused.log"
NAMES=(lab_msg.py lab_journey_web.py home_frame.py error_watch.py); FROMS=(e7ff6e1b 96dbc8cb e52c1564 67662a90)
pathof() { case "$1" in home_frame.py) echo "$PD/$1";; *) echo "$FD/$1";; esac; }
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1620_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
to5() { awk -v n="$1" '$2==n{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
py() { "$SPY" -B "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
slog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$FSVC" -u "$PSVC" -u "$RSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
swap_in() { local t="$(dirname "$3")/.$(basename "$3").s1620"; \cp "$1" "$t" && chmod --reference="$2" "$t" && chown --reference="$2" "$t" && mv -f "$t" "$3"; }
put_back() { local ok=0 i f fr
  for i in 0 1 2 3; do f="$(pathof "${NAMES[$i]}")"; fr="${FROMS[$i]}"
    if [ "$(m8 "$f")" != "$fr" ]; then
      if [ "$(m8 "$f.bak_S1620_$fr")" = "$fr" ] && swap_in "$f.bak_S1620_$fr" "$f.bak_S1620_$fr" "$f" && [ "$(m8 "$f")" = "$fr" ]; then say "   ${NAMES[$i]} back: $fr"; else say "   !! ${NAMES[$i]} NOT back: $(m8 "$f")"; ok=1; fi; fi; done
  [ "$ok" = 0 ] && CHANGED=0; return $ok; }
restarts() { "$SYSTEMCTL" restart "$FSVC" || true; "$SYSTEMCTL" restart "$PSVC" || true; "$SYSTEMCTL" restart "$RSVC" || true; }
healths() { echo "finance $(wait200 "$FPORT" /finance/healthz) portal $(wait200 "$PPORT" /portal/health) register $(wait200 "$RPORT" /register/health)"; }
unhealthy() { echo "$1" | grep -qE "(finance|portal|register) [^2]"; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; restarts; say "   restarted: $(healths). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; restarts; fi
  release; rm -rf "${SCR:?}"; for n in "${NAMES[@]}"; do rm -f "$(dirname "$(pathof "$n")")/.$n.s1620"; done; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT; trap 'exit 1' INT TERM HUP
allgreen() { local r; r="$(echo "$1" | grep '^RESULT' | tail -1)"; [ -n "$r" ] || return 1; local k="${r##* }"; [ "${k%%/*}" = "${k##*/}" ]; }
all_to() { local n; for n in "${NAMES[@]}"; do [ "$(m5 "$(pathof "$n")")" = "$(to5 "$n")" ] || return 1; done; return 0; }
all_from() { local i; for i in 0 1 2 3; do [ "$(m8 "$(pathof "${NAMES[$i]}")")" = "${FROMS[$i]}" ] || return 1; done; return 0; }

if [ "${1:-}" = "--undo" ]; then
  all_from && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  for i in 0 1 2 3; do f="$(pathof "${NAMES[$i]}")"; h="$(m5 "$f")"; fr="${FROMS[$i]}"
    [ "$h" = "$(to5 "${NAMES[$i]}")" ] || [ "${h:0:8}" = "$fr" ] || stop "!! --undo: ${NAMES[$i]} is ${h:0:8}, neither S1620's nor the one before it - not undoing. Tell Claude."
    [ "${h:0:8}" = "$fr" ] || [ "$(m8 "$f.bak_S1620_$fr")" = "$fr" ] || stop "!! --undo: the backup of ${NAMES[$i]} is not $fr - not undoing. Tell Claude."; done
  take_lock "--undo:" undo; CHANGED=1; T0="$(date +%s)"; put_back || { restarts; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  restarts; HH="$(healths)"; FINISHED=1; release
  unhealthy "$HH" && { say "!! --undo: the files back but $HH - tell Claude"; exit 1; }
  say "$KIT: UNDONE (the four files back: ${FROMS[*]}; $HH)."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/6] KIT_ID.txt names another kit - nothing installed"
for n in "${NAMES[@]}"; do [ -n "$(to5 "$n")" ] && [ "$(m5 "$KDIR/to/$n")" = "$(to5 "$n")" ] || stop "!! [1/6] the kit's $n is not as built - nothing installed"; done
say "   [1/6] kit sums ok"
[ -x "$SPY" ] || stop "!! [2/6] $SPY is not there - STOP. Tell Claude."
"$SPY" -c 'import flask' >/dev/null 2>&1 || stop "!! [2/6] $SPY does not answer with flask - nothing changed. Tell Claude."
[ -x "$FPY" ] || stop "!! [2/6] $FPY (the finance app's python) is not there - STOP. Tell Claude."
all_to && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
for i in 0 1 2 3; do f="$(pathof "${NAMES[$i]}")"
  [ "$(m8 "$f")" = "${FROMS[$i]}" ] || stop "!! [2/6] $f is $(m8 "$f"), not ${FROMS[$i]} - it changed after this kit was built. Nothing changed. Tell Claude."; done
say "   [2/6] the ground: lab_msg.py e7ff6e1b . lab_journey_web.py 96dbc8cb . home_frame.py e52c1564 . error_watch.py 67662a90"
for n in "${NAMES[@]}"; do for p in "$SPY" "$FPY"; do
  "$p" -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$KDIR/to/$n" "$SCR/c.pyc" >/dev/null 2>&1 || stop "!! [3/6] $n does not compile under $p - nothing installed"; done; done
mkdir -p "$SCR/new" "$SCR/old"
for n in "${NAMES[@]}"; do \cp "$KDIR/to/$n" "$SCR/new/"; \cp "$(pathof "$n")" "$SCR/old/"; done
if [ -n "${WALK_CMD:-}" ]; then W="$($WALK_CMD new)"; WC="$($WALK_CMD old)"; WR="$($WALK_CMD reg)"; else
  W="$(cd "$SCR" && timeout 300 "$SPY" -B "$KDIR/walk_s1620.py" "$SCR/new" "$FD" 2>/dev/null)"; WC="$(cd "$SCR" && timeout 300 "$SPY" -B "$KDIR/walk_s1620.py" "$SCR/old" "$FD" 2>/dev/null)"
  S18="$KDIR/../S1618_CAUSE_READER/walk_s1618.py"
  if [ -f "$S18" ]; then WR="$(cd "$SCR" && py "$S18" "$SCR/new" 2>/dev/null)"; else WR="RESULT S1618 (walk not in the repository) 1/1"; fi; fi
allgreen "$W" || { echo "$W" | grep -E "^FAIL" | head -6 | cut -c1-200; stop "!! [3/6] walk_s1620 is not all green here - nothing installed. Send a photo to Claude."; }
allgreen "$WC" && stop "!! [3/6] the control (walk_s1620 on the live files) did not go red - nothing installed"
for r in M02 J01 H01 E01; do echo "$WC" | grep -q "^FAIL $r" || stop "!! [3/6] the control went red, but not for its named reason $r - nothing installed"; done
allgreen "$WR" || { echo "$WR" | grep -E "^FAIL" | head -4 | cut -c1-200; stop "!! [3/6] walk_s1618 (the cause reader) is no longer green on the new files - nothing installed"; }
say "   [3/6] $(echo "$W" | grep '^RESULT' | tail -1) on the new files (a lab.db really held); control red (M02 J01 H01 E01: the live lab doors crash on a held lab.db); $(echo "$WR" | grep '^RESULT' | tail -1)"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/6]" install
for i in 0 1 2 3; do f="$(pathof "${NAMES[$i]}")"; fr="${FROMS[$i]}"
  \cp -p "$f" "$f.bak_S1620_$fr" && chmod 600 "$f.bak_S1620_$fr" && [ "$(m8 "$f.bak_S1620_$fr")" = "$fr" ] || { put_back >/dev/null 2>&1; stop "!! [4/6] the backup of ${NAMES[$i]} did not read back - nothing placed"; }; done
CHANGED=1
for n in "${NAMES[@]}"; do f="$(pathof "$n")"
  swap_in "$KDIR/to/$n" "$f" "$f" && [ "$(m5 "$f")" = "$(to5 "$n")" ] || restore "[4/6] $n did not read back"
  for p in "$SPY" "$FPY"; do "$p" -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$f" "$SCR/c.pyc" >/dev/null 2>&1 || restore "[4/6] $n does not compile in place under $p"; done; done
[ "${FORCE_KILL_AT:-}" = "4" ] && kill -TERM $$
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/6] forced red (rehearsal)"
say "   [4/6] placed and read back: $(for n in "${NAMES[@]}"; do printf '%s %s . ' "$n" "$(m8 "$(pathof "$n")")"; done)(backups .bak_S1620_<from>)"
mkdir -p "$FD/logs"; N0=0; [ -f "$RL" ] && N0="$(wc -l < "$RL")"
T0="$(date +%s)"; restarts; HH="$(healths)"
unhealthy "$HH" && restore "[5/6] after the restart: $HH"
sleep "${NAP:-3}"
bad=$(slog | grep -E "Traceback|home_frame NOT loaded" | head -3)
[ -z "$bad" ] || restore "[5/6] a service's log after the restart: $(echo "$bad" | head -1 | cut -c1-160)"
for d in "$FPORT /finance/packs/errors" "$FPORT /finance/lab/j/api" "$FPORT /finance/aaj" "$PPORT /portal/login" "$RPORT /register/login"; do
  c="$(hz $d)"; case "$c" in 404|5??|000) restore "[5/6] the door ${d#* } answers $c";; esac; done
for a in finance portal register; do
  [ -f "$RL" ] && tail -n +"$((N0 + 1))" "$RL" | grep -q "^started .* $a [0-9]*$" || restore "[5/6] the refusal log has no 'started' line from the $a app after the restart"; done
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/6] forced red (rehearsal)"
FINISHED=1; CHANGED=0; release
say "   [5/6] restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): $HH . the logs clean . the doors answer . the refusal log begun in finance, portal, register"
N1="$(cd "$FD" && TZ=Asia/Kolkata timeout 900 "$SPY" -B error_watch.py --nightly --first 2>&1 | tail -1)"
say "   [6/6] the first run: ${N1:0:300}"
(cd "$FD" && "$SPY" -B error_watch.py --report --saved 2>&1 | grep -A1 -E "lab/j/api|lab/msg/next" | head -8 | cut -c1-240 | sed 's/^/     /')
say "   ON: https://followup.dr-manoj.in/finance/packs/errors"
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_$KIT.sh --undo"

#!/bin/bash
# install_S1419_CALL_LIST_NEWEST_PROC.sh -- S1419 (the parent, S726, 16-Dec-2026; the owner 17:20 "the both fault you found, yes, fix them").
#   /root/followup_tracker/processor.py: the 120-call list's spare places go to the newest long-overdue patients (a patient sent back to staff keeps his place).
#   /root/portal/calls_staff.py: yesterday's procedure patients, a group of their own on Shavez's calls. No data, no cron. clinic-portal restarted.
#   [1/5] kit sums  [2/5] the ground  [3/5] walk 12/12 on made-up patients  [4/5] backup, place, read back, compile  [5/5] restart, health, log.
#   DRY=1: [1]-[3].   --undo: bash /root/deploy/repo/deploy_kits/S1419_CALL_LIST_NEWEST_PROC/install_S1419_CALL_LIST_NEWEST_PROC.sh --undo
set -u
KIT="S1419_CALL_LIST_NEWEST_PROC"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"; PD="${PD:-$ROOT/portal}"; FT="${FT:-$ROOT/followup_tracker}"
SPY="${SPY:-$ROOT/wa/venv/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
RPORT="${RPORT:-8099}"; RSVC="${RSVC:-clinic-portal}"
FILES="$FT/processor.py:64824680 $PD/calls_staff.py:5845d03b"
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1419_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
pin() { awk -v f="$(basename "$1")" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
slog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$RSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
tmpn() { echo "$(dirname "$1")/.$(basename "$1").s1419"; }
swap_in() { local t; t="$(tmpn "$1")"; \cp "$2" "$t" && chmod --reference="$3" "$t" && chown --reference="$3" "$t" && mv -f "$t" "$1"; }
put_back() { local r=0 e f p b
  for e in $FILES; do f="${e%:*}"; p="${e##*:}"; b="$f.bak_S1419_$p"; [ "$(m8 "$f")" = "$p" ] && continue
    if [ "$(m8 "$b")" = "$p" ] && swap_in "$f" "$b" "$b" && [ "$(m8 "$f")" = "$p" ]; then say "   $(basename "$f") back: $p"; else say "   !! $(basename "$f") NOT back: $(m8 "$f")"; r=1; fi; done
  [ $r = 0 ] && CHANGED=0; return $r; }
restarts() { "$SYSTEMCTL" restart "$RSVC" || true; }
healths() { echo "portal $(wait200 "$RPORT" /portal/health)"; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; restarts; say "   restarted: $(healths). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; restarts; fi
  release; rm -rf "${SCR:?}"; for e in $FILES; do rm -f "$(tmpn "${e%:*}")"; done
  find "$KDIR" -maxdepth 1 -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
on_sig() { say "!! interrupted"; exit 1; }
trap on_sig INT TERM HUP
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-600}" "$SPY" -W ignore -B "$@" 2>&1); }

if [ "${1:-}" = "--undo" ]; then
  same=1; for e in $FILES; do f="${e%:*}"; p="${e##*:}"; h="$(m5 "$f")"; [ "${h:0:8}" = "$p" ] || same=0
    [ "${h:0:8}" = "$p" ] || [ "$h" = "$(pin "$f")" ] || stop "!! --undo: $(basename "$f") is ${h:0:8}, neither S1419's nor the one before it - not undoing. Tell Claude."; done
  [ $same = 1 ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  take_lock "--undo:" undo; CHANGED=1; put_back || { restarts; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  restarts; H="$(healths)"; FINISHED=1; release
  echo "$H" | grep -qE "portal [^2]" && { say "!! --undo: files back but $H - tell Claude"; exit 1; }
  say "$KIT: UNDONE (the files back; $H)."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/5] KIT_ID.txt names another kit - nothing installed"
for e in $FILES; do [ -n "$(pin "${e%:*}")" ] || stop "!! [1/5] no pin for ${e%:*} - nothing installed"; done
say "   [1/5] kit sums ok"
[ -x "$SPY" ] || stop "!! [2/5] $SPY is not there - STOP. Tell Claude."
all=1; for e in $FILES; do [ "$(m5 "${e%:*}")" = "$(pin "${e%:*}")" ] || all=0; done
[ $all = 1 ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
for e in $FILES; do f="${e%:*}"; [ "$(m8 "$f")" = "${e##*:}" ] || stop "!! [2/5] $(basename "$f") is $(m8 "$f"), not ${e##*:} - it changed after this kit was built. Nothing changed. Tell Claude."; done
grep -q S1401_HOME_FRAME "$PD/home_frame.py" || stop "!! [2/5] home_frame.py is not there - nothing changed. Tell Claude."
say "   [2/5] the ground: processor.py and calls_staff.py (S1405) at their pins"
mkdir -p "$SCR/new" "$SCR/old"
for e in $FILES; do \cp -p "${e%:*}" "$SCR/old/"; \cp "${e%:*}" "$SCR/new/"; done
\cp "$KDIR/calls_staff.py" "$KDIR/processor.py" "$SCR/new/"
for n in calls_staff.py processor.py; do [ "$(m5 "$SCR/new/$n")" = "$(pin $n)" ] || stop "!! [3/5] $n is not as pinned - nothing installed"; done
W="$(py "$KDIR/walk_s1419.py" "$SCR/old/processor.py" "$SCR/new/processor.py" "$SCR/old/calls_staff.py" "$SCR/new/calls_staff.py" "$PD" "${WA:-$ROOT/wa}")"
r() { echo "$1" | grep -E '^RESULT ' | tail -1; }
[ "$(r "$W")" = "RESULT S1419 12/12" ] || { echo "$W" | grep -E "^FAIL|Error" | head -5 | cut -c1-200; stop "!! [3/5] the walk: $(r "$W") - nothing installed. Send a photo of this screen to Claude."; }
say "   [3/5] walk 12/12 . newest first into the spare places; yesterday's procedures on Shavez's calls; the other logins as before"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/5]" install
for e in $FILES; do f="${e%:*}"; p="${e##*:}"; b="$f.bak_S1419_$p"; \cp -p "$f" "$b" && chmod 600 "$b" && [ "$(m8 "$b")" = "$p" ] || stop "!! [4/5] the $(basename "$f") backup did not read back - nothing placed"; done
CHANGED=1
for e in $FILES; do f="${e%:*}"; n="$(basename "$f")"; swap_in "$f" "$SCR/new/$n" "$f" && [ "$(m5 "$f")" = "$(pin "$n")" ] || restore "[4/5] $n did not read back"
  case "$n" in *.py) :;; *) continue;; esac
  py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$f" "$SCR/c.pyc" >/dev/null || restore "[4/5] $n does not compile in place"; done
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/5] forced red (rehearsal)"
say "   [4/5] placed and read back: $(for e in $FILES; do printf '%s %s . ' "$(basename "${e%:*}")" "$(m8 "${e%:*}")"; done)(backups .bak_S1419_*)"
T0="$(date +%s)"; restarts; H="$(healths)"
echo "$H" | grep -qE "portal [^2]" && restore "[5/5] after the restart: $H"
sleep "${NAP:-3}"; bad=$(slog | grep -iE "Traceback|NOT mounted|home_frame NOT loaded" | head -3)
[ -z "$bad" ] || restore "[5/5] the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/5] forced red (rehearsal)"
FINISHED=1; CHANGED=0; release
X="$(py "$KDIR/lastday_s1419.py" "$FD/finance.db" | tail -1 | cut -c1-60)"
say "   [5/5] restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): $H . the log clean . the last clinic day ${X:-not read}"
say "   The call list itself is made again when tonight's Docterz reports come (after 9 pm)."
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_$KIT.sh --undo"

#!/bin/bash
# install_S1404_PLAN_CARD.sh -- S1404 (the parent, S722, 16-Dec-2026; his 'card final' 11:52): the Clean-up plan card on his Command console.
#   NEW /root/finance/cleanup_plan.py . /root/finance/owner_console.py (five lines more), owner_console.html (two lines more).
#   finance.db: three tables of its own (plan_step, plan_project, plan_log) . crontab + one line 07:15. clinic-finance restarted.
#   [1/5] kit sums  [2/5] the ground  [3/5] walk 16/16  [4/5] backups, place, read back, compile, the plan, the crontab  [5/5] restart, health, log, this step done.
#   DRY=1: [1]-[3].   The morning line alone off:  touch /root/finance/_off/S1404_PUSH
#   --undo: bash /root/deploy/repo/deploy_kits/S1404_PLAN_CARD/install_S1404_PLAN_CARD.sh --undo   (the plan's tables stay)
set -u
KIT="S1404_PLAN_CARD"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"; PD="${PD:-$ROOT/portal}"
SPY="${SPY:-$ROOT/wa/venv/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
FPORT="${FPORT:-8106}"; FSVC="${FSVC:-clinic-finance}"
CRON="${CRONTAB_CMD:-crontab}"; TAG="# S1404_PLAN_MORNING"; CRONB="$(dirname "$LOCK")/crontab_before_S1404_$(TZ=Asia/Kolkata date +%Y%m%d_%H%M%S).txt"
LINE="15 7 * * * cd /root/finance && TZ=Asia/Kolkata flock -n /tmp/s1404_plan.lock /root/wa/venv/bin/python3 -B cleanup_plan.py --morning >> /root/finance/cleanup_plan.log 2>&1 $TAG"
NEWF="$FD/cleanup_plan.py"
FILES="$FD/owner_console.py:6b2334de $FD/owner_console.html:2a5007ba"
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1404_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
pin() { awk -v f="$(basename "$1")" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
slog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$FSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
tmpn() { echo "$(dirname "$1")/.$(basename "$1").s1404"; }
swap_in() { local t; t="$(tmpn "$1")"; \cp "$2" "$t" && chmod --reference="$3" "$t" && chown --reference="$3" "$t" && mv -f "$t" "$1"; }
put_back() { local r=0 e f p b
  cron_off || { say "   !! the crontab line is still there"; r=1; }
  for e in $FILES; do f="${e%:*}"; p="${e##*:}"; b="$f.bak_S1404_$p"; [ "$(m8 "$f")" = "$p" ] && continue
    if [ "$(m8 "$b")" = "$p" ] && swap_in "$f" "$b" "$b" && [ "$(m8 "$f")" = "$p" ]; then say "   $(basename "$f") back: $p"; else say "   !! $(basename "$f") NOT back: $(m8 "$f")"; r=1; fi; done
  if [ $r = 0 ] && [ "$(m5 "$NEWF")" = "$(pin "$NEWF")" ]; then rm -f "${NEWF:?}"; say "   cleanup_plan.py taken away"; fi
  [ $r = 0 ] && CHANGED=0; return $r; }
restarts() { "$SYSTEMCTL" restart "$FSVC" || true; }
cronn() { $CRON -l 2>/dev/null | grep -cF "$TAG"; }
cron_off() { [ "$(cronn)" = 0 ] && return 0; $CRON -l 2>/dev/null | grep -vF "$TAG" > "$SCR/cron.off"; [ -s "$SCR/cron.off" ] && $CRON "$SCR/cron.off" && [ "$(cronn)" = 0 ] && say "   the morning line taken out of the crontab"; }
healths() { echo "finance $(wait200 "$FPORT" /finance/healthz)"; }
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
    [ "${h:0:8}" = "$p" ] || [ "$h" = "$(pin "$f")" ] || stop "!! --undo: $(basename "$f") is ${h:0:8}, neither S1404's nor the one before it - not undoing. Tell Claude."; done
  [ $same = 1 ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  take_lock "--undo:" undo; CHANGED=1; put_back || { restarts; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  restarts; H="$(healths)"; FINISHED=1; release
  echo "$H" | grep -qE "finance [^2]" && { say "!! --undo: files back but $H - tell Claude"; exit 1; }
  say "$KIT: UNDONE (the files back; $H)."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/5] KIT_ID.txt names another kit - nothing installed"
[ "$(m5 "$KDIR/cleanup_plan.py")" = "$(pin cleanup_plan.py)" ] || stop "!! [1/5] cleanup_plan.py is not as pinned - nothing installed"
for e in $FILES; do [ "$(m5 "$KDIR/$(basename "${e%:*}")")" = "$(pin "${e%:*}")" ] || stop "!! [1/5] $(basename "${e%:*}") is not as pinned - nothing installed"; done
say "   [1/5] kit sums ok"
[ -x "$SPY" ] || stop "!! [2/5] $SPY is not there - STOP. Tell Claude."
all=1; [ "$(m5 "$NEWF")" = "$(pin "$NEWF")" ] && [ "$(cronn)" = 1 ] || all=0; for e in $FILES; do [ "$(m5 "${e%:*}")" = "$(pin "${e%:*}")" ] || all=0; done
[ $all = 1 ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
for e in $FILES; do f="${e%:*}"; [ "$(m8 "$f")" = "${e##*:}" ] || stop "!! [2/5] $(basename "$f") is $(m8 "$f"), not ${e##*:} - it changed after this kit was built. Nothing changed. Tell Claude."; done
[ "$(m5 "$NEWF")" = ABSENT ] || [ "$(m5 "$NEWF")" = "$(pin "$NEWF")" ] || stop "!! [2/5] another cleanup_plan.py is there - nothing changed. Tell Claude."
[ -f "$FD/finance.db" ] || stop "!! [2/5] no finance.db - STOP. Tell Claude."
[ "$(cronn)" = 0 ] || stop "!! [2/5] the crontab already holds a $TAG line - nothing changed. Tell Claude."
say "   [2/5] the ground: the two files at their pins; the card not there yet"
mkdir -p "$SCR/new" "$SCR/old"
for e in $FILES; do f="${e%:*}"; \cp -p "$f" "$SCR/old/"; \cp "$KDIR/$(basename "$f")" "$SCR/new/"; done
\cp "$KDIR/cleanup_plan.py" "$SCR/new/"
W="$(py "$KDIR/walk_s1404.py" "$SCR/old" "$SCR/new")"
r() { echo "$1" | grep -E '^RESULT ' | tail -1; }
[ "$(r "$W")" = "RESULT S1404 16/16" ] || { echo "$W" | grep -E "^FAIL|Error" | head -5 | cut -c1-200; stop "!! [3/5] the walk: $(r "$W") - nothing installed. Send a photo of this screen to Claude."; }
say "   [3/5] walk 16/16 . the console with two lines more, nothing else changed"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/5]" install
for e in $FILES; do f="${e%:*}"; p="${e##*:}"; b="$f.bak_S1404_$p"; \cp -p "$f" "$b" && chmod 600 "$b" && [ "$(m8 "$b")" = "$p" ] || stop "!! [4/5] the $(basename "$f") backup did not read back - nothing placed"; done
CHANGED=1
swap_in "$NEWF" "$KDIR/cleanup_plan.py" "$FD/owner_console.py" && [ "$(m5 "$NEWF")" = "$(pin "$NEWF")" ] || restore "[4/5] cleanup_plan.py did not read back"
for e in $FILES; do f="${e%:*}"; n="$(basename "$f")"; swap_in "$f" "$SCR/new/$n" "$f" && [ "$(m5 "$f")" = "$(pin "$n")" ] || restore "[4/5] $n did not read back"
  case "$n" in *.py) :;; *) continue;; esac
  py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$f" "$SCR/c.pyc" >/dev/null || restore "[4/5] $n does not compile in place"; done
Y="$(PLAN_FINANCE_DB="$FD/finance.db" py "$NEWF" --seed | tail -1)"; echo "$Y" | grep -q " of 19 done" || restore "[4/5] the plan could not be written: $(echo "$Y" | cut -c1-120)"
$CRON -l > "$CRONB" 2>/dev/null; [ -s "$CRONB" ] || restore "[4/5] could not save the crontab"
{ cat "$CRONB"; echo "$LINE"; } > "$SCR/cron.new" && $CRON "$SCR/cron.new" && [ "$(cronn)" = 1 ] && [ "$($CRON -l | wc -l)" = "$(($(wc -l < "$CRONB") + 1))" ] || restore "[4/5] the crontab line"
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/5] forced red (rehearsal)"
say "   [4/5] placed and read back: $(for e in $FILES; do printf '%s %s . ' "$(basename "${e%:*}")" "$(m8 "${e%:*}")"; done)(backups .bak_S1404_*) the plan written; 07:15 in the crontab"
T0="$(date +%s)"; restarts; H="$(healths)"
echo "$H" | grep -qE "finance [^2]" && restore "[5/5] after the restart: $H"
sleep "${NAP:-3}"; bad=$(slog | grep -iE "Traceback|NOT mounted|NOT loaded" | head -3)
[ -z "$bad" ] || restore "[5/5] the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/5] forced red (rehearsal)"
FINISHED=1; CHANGED=0; release
X="$(PLAN_FINANCE_DB="$FD/finance.db" py "$NEWF" --done p1b --kit S1404 | tail -1 | cut -c1-80)"
say "   [5/5] restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): $H . the log clean . the plan: $X"
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_$KIT.sh --undo"

#!/bin/bash
# install_S1519_TASKS_REFINED.sh -- S1519 (the parent, S743, 20-Dec-2026; his "Final" 19:41). Tasks: his own lists, the jobs he gives, messages, with phone alerts.
#   NEW in /root/finance: task_desk.py . task_desk.html . task_staff.html . task_fonts/ (12 font files). CHANGED: aaj_kaam.py . aaj_kaam.html . aaj_panel.html . escalate.py .
#   home_foot.py . owner_console.py . /root/portal/portal.py (the Tasks tile). Tables of its own in finance.db (made if absent); aaj_task stays as it is. No crontab line.
#   [1/5] kit sums  [2/5] the ground  [3/5] the walk on made-up data, then the live jobs read on a private copy  [4/5] backup, place, read back, compile, tables
#   [5/5] both services restarted, health, doors, log.
#   DRY=1: [1]-[3].   --undo: bash /root/deploy/repo/deploy_kits/S1519_TASKS_REFINED/install_S1519_TASKS_REFINED.sh --undo   (the tables and what is in them stay)
set -u
KIT="S1519_TASKS_REFINED"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; PD="${PD:-$ROOT/portal}"; WA="${WA:-$ROOT/wa}"; RA="${RA:-$WA/recordings-archive}"
SPY="${SPY:-$ROOT/wa/venv/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
RPORT="${RPORT:-8099}"; RSVC="${RSVC:-clinic-portal}"
FPORT="${FPORT:-8106}"; FSVC="${FSVC:-clinic-finance}"; FD="${FD:-$ROOT/finance}"
FILES="$FD/task_desk.html:ABSENT $FD/task_staff.html:ABSENT $FD/task_desk.py:ABSENT $FD/aaj_kaam.html:4b24dd0a $FD/aaj_panel.html:6ea5fb34 $FD/aaj_kaam.py:e594de83 $FD/escalate.py:e57e96b8 $FD/home_foot.py:2c3a23c0 $FD/owner_console.py:df3ac225 $PD/portal.py:6679696c"
FONTS="$FD/task_fonts"; FONTS_NEW=0
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1519_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
pin() { awk -v f="$(basename "$1")" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
slog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$RSVC" -u "$FSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
tmpn() { echo "$(dirname "$1")/.$(basename "$1").s1519"; }
swap_in() { local t; t="$(tmpn "$1")"; \cp "$2" "$t" && { if [ -f "$3" ]; then chmod --reference="$3" "$t" && chown --reference="$3" "$t"; else chmod 600 "$t"; fi; } && mv -f "$t" "$1"; }
put_back() { local r=0 e f p b x=""
  for e in $FILES; do x="$e $x"; done                          # the callers first, then what they call
  for e in $x; do f="${e%:*}"; p="${e##*:}"; b="$f.bak_S1519_$p"; [ "$(m8 "$f")" = "$p" ] && continue
    if [ "$p" = ABSENT ]; then mv -f "$f" "$f.undone_S1519" && say "   $(basename "$f") taken away (kept as .undone_S1519)" || r=1; continue; fi
    if [ "$(m8 "$b")" = "$p" ] && swap_in "$f" "$b" "$b" && [ "$(m8 "$f")" = "$p" ]; then say "   $(basename "$f") back: $p"; else say "   !! $(basename "$f") NOT back: $(m8 "$f")"; r=1; fi; done
  [ "$FONTS_NEW" = 1 ] && [ -d "$FONTS" ] && mv "$FONTS" "$FONTS.undone_S1519.$(date +%s)"
  [ $r = 0 ] && CHANGED=0; return $r; }
restarts() { "$SYSTEMCTL" restart "$RSVC" || true; "$SYSTEMCTL" restart "$FSVC" || true; }
healths() { echo "portal $(wait200 "$RPORT" /portal/health) finance $(wait200 "$FPORT" /finance/healthz)"; }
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
    [ "${h:0:8}" = "$p" ] || [ "$h" = "$(pin "$f")" ] || stop "!! --undo: $(basename "$f") is ${h:0:8}, neither S1519's nor the one before it - not undoing. Tell Claude."; done
  [ $same = 1 ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  take_lock "--undo:" undo; CHANGED=1; FONTS_NEW=1; put_back || { restarts; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  restarts; H="$(healths)"; FINISHED=1; release
  echo "$H" | grep -qE "(portal|finance) [^2]" && { say "!! --undo: files back but $H - tell Claude"; exit 1; }
  say "$KIT: UNDONE (the files back; $H)."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/5] KIT_ID.txt names another kit - nothing installed"
for e in $FILES; do [ -n "$(pin "${e%:*}")" ] || stop "!! [1/5] no pin for ${e%:*} - nothing installed"; done
say "   [1/5] kit sums ok"
[ -x "$SPY" ] || stop "!! [2/5] $SPY is not there - STOP. Tell Claude."
"$SPY" -c 'import flask, requests' >/dev/null 2>&1 || stop "!! [2/5] $SPY does not answer with flask and requests - nothing changed. Tell Claude."
all=1; for e in $FILES; do [ "$(m5 "${e%:*}")" = "$(pin "${e%:*}")" ] || all=0; done
[ $all = 1 ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
for e in $FILES; do f="${e%:*}"; h="$(m8 "$f")"; [ "$h" = "${e##*:}" ] || stop "!! [2/5] $(basename "$f") is $h, not ${e##*:} - it changed after this kit was built. Nothing changed. Tell Claude."; done
say "   [2/5] the ground: seven files at their pins, three new names free"
mkdir -p "$SCR/new"
for e in $FILES; do n="$(basename "${e%:*}")"; \cp "$KDIR/$n" "$SCR/new/"; [ "$(m5 "$SCR/new/$n")" = "$(pin "$n")" ] || stop "!! [3/5] $n is not as pinned - nothing installed"; done
\cp -r "$KDIR/task_fonts" "$SCR/new/"
K="$(py "$KDIR/walk_s1519.py" "$SCR/new" | tail -4)"
case "$(echo "$K" | tail -1)" in "WALK OK"*) say "   [3/5] $(echo "$K" | tail -1), made-up people and jobs";; *) echo "$K" | cut -c1-200; stop "!! [3/5] the walk is red - nothing installed. Send a photo of this screen to Claude.";; esac
W="$(CLINIC_USERS_FILE="$PD/clinic_users.json" TASK_PORTAL_DIR="$PD" PYTHONPATH="$ROOT/shared" py "$KDIR/look_s1519.py" "$SCR/new" "$FD" "$FD/finance.db")"
echo "$W" | grep -E '^   ' | head -8 | cut -c1-200
[ "$(echo "$W" | tail -1)" = "LOOK OK" ] || { echo "$W" | grep -E "Error" | head -3 | cut -c1-200; stop "!! [3/5] $(echo "$W" | tail -1 | cut -c1-140) - nothing installed. Send a photo of this screen to Claude."; }
say "   [3/5] every live job is on the new page, read on a private copy"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/5]" install
for e in $FILES; do f="${e%:*}"; p="${e##*:}"; b="$f.bak_S1519_$p"; [ "$p" = ABSENT ] && continue; \cp -p "$f" "$b" && chmod 600 "$b" && [ "$(m8 "$b")" = "$p" ] || stop "!! [4/5] the $(basename "$f") backup did not read back - nothing placed"; done
CHANGED=1
[ -d "$FONTS" ] || { \cp -r "$KDIR/task_fonts" "$FONTS" && chmod 755 "$FONTS" && chmod 644 "$FONTS"/*.woff2 && FONTS_NEW=1; }
for w in "$KDIR"/task_fonts/*.woff2; do [ "$(m5 "$FONTS/$(basename "$w")")" = "$(m5 "$w")" ] || restore "[4/5] the fonts did not read back"; done
for e in $FILES; do f="${e%:*}"; n="$(basename "$f")"; swap_in "$f" "$SCR/new/$n" "$f" && [ "$(m5 "$f")" = "$(pin "$n")" ] || restore "[4/5] $n did not read back"
  case "$n" in *.py) :;; *) continue;; esac
  py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$f" "$SCR/c.pyc" >/dev/null || restore "[4/5] $n does not compile in place"; done
I="$(FINANCE_DB="$FD/finance.db" py "$FD/task_desk.py" --init | tail -1)"; [ "$I" = "tables ready" ] || restore "[4/5] the tables: $(echo "$I" | cut -c1-120)"
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/5] forced red (rehearsal)"
say "   [4/5] placed and read back: $(for e in $FILES; do printf '%s %s . ' "$(basename "${e%:*}")" "$(m8 "${e%:*}")"; done)(backups .bak_S1519_*)"
T0="$(date +%s)"; restarts; H="$(healths)"
echo "$H" | grep -qE "(portal|finance) [^2]" && restore "[5/5] after the restart: $H"
sleep "${NAP:-3}"; bad=$(slog | grep -iE "Traceback|NOT mounted|NOT loaded" | head -3)
[ -z "$bad" ] || restore "[5/5] the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
for _t in 1 2 3 4 5; do slog | grep -q "task_desk mounted S1519" && break; sleep "${NAP:-3}"; done
slog | grep -q "task_desk mounted S1519" || restore "[5/5] the log does not say that the Tasks page is mounted"
for d in "$RPORT /portal/console/api/feed" "$FPORT /finance/console/api/live" "$FPORT /finance/tasks/api/line" "$FPORT /finance/aaj"; do c="$(hz $d)"; case "$c" in 404|5??|000) restore "[5/5] the door ${d#* } answers $c";; esac; done
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/5] forced red (rehearsal)"
FINISHED=1; CHANGED=0; release
say "   [5/5] restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): $H . the log clean"
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_$KIT.sh --undo"
